"""Lending API. Availability and overdue are DERIVED on every read, never stored."""
import logging
import os
import sqlite3

from fastapi import FastAPI, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

LOAN_DAYS = 7
log = logging.getLogger("lending")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
app = FastAPI(title="Lending API", description="Borrow, return and overdue report. Days are whole numbers from 1.")


def db():
    con = sqlite3.connect(os.environ.get("LIBRARY_DB", "library.db"), isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


# DERIVED: available = total_copies - loans not yet returned
BOOKS_SQL = """
SELECT b.id, b.title, b.total_copies, b.total_copies - COUNT(l.id) AS available
FROM books b LEFT JOIN loans l ON l.book_id = b.id AND l.returned = 0
"""


class BorrowRequest(BaseModel):
    book_id: str = Field(min_length=1, max_length=20, description="e.g. B2")
    borrower_alias: str = Field(min_length=1, max_length=40, description="fictional alias")
    checkout_day: int = Field(ge=1, description="Project day the book goes out (1 or more)")


# ---- controlled errors: readable body for the client, short log line for us, no stack trace, no alias ----
@app.exception_handler(StarletteHTTPException)
async def controlled_error(request, exc):
    log.info("controlled_error status=%s path=%s", exc.status_code, request.url.path)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(RequestValidationError)
async def bad_input(request, exc):
    log.info("controlled_error status=422 path=%s", request.url.path)
    parts = [f"{'.'.join(str(p) for p in e['loc'][1:]) or 'request'}: {e['msg']}" for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": "; ".join(parts)})


@app.exception_handler(Exception)
async def unexpected(request, exc):
    log.error("unexpected_error type=%s path=%s", type(exc).__name__, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal error. Nothing was changed."})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/books")
def list_books(q: str = ""):
    """List all books, or search by part of the title (case-insensitive)."""
    con = db()
    try:
        rows = con.execute(BOOKS_SQL + " WHERE instr(lower(b.title), lower(?)) > 0 GROUP BY b.id", (q.strip(),))
        return [dict(r) for r in rows]
    finally:
        con.close()


@app.post("/loans", status_code=201)
def borrow(req: BorrowRequest):
    alias, book_id = req.borrower_alias.strip(), req.book_id.strip()
    if not alias:
        raise HTTPException(422, "borrower_alias: must not be blank")
    con = db()
    try:
        con.execute("BEGIN IMMEDIATE")  # lock so two borrowers cannot take the last copy together
        book = con.execute(BOOKS_SQL + " WHERE b.id = ? GROUP BY b.id", (book_id,)).fetchone()
        if book is None:
            raise HTTPException(404, f"Book {book_id} does not exist")
        if book["available"] <= 0:
            raise HTTPException(409, f"No copies of '{book['title']}' are available")
        held = con.execute(
            "SELECT 1 FROM loans WHERE book_id = ? AND borrower_alias = ? AND returned = 0", (book_id, alias)
        ).fetchone()
        if held:
            raise HTTPException(409, f"'{alias}' already has a copy of '{book['title']}'")
        due = req.checkout_day + LOAN_DAYS
        cur = con.execute(
            "INSERT INTO loans (book_id, borrower_alias, checkout_day, due_day) VALUES (?, ?, ?, ?)",
            (book_id, alias, req.checkout_day, due),
        )
        con.execute("COMMIT")
        return {"loan_id": cur.lastrowid, "book_id": book_id, "borrower_alias": alias,
                "checkout_day": req.checkout_day, "due_day": due}
    finally:
        con.close()  # closing without COMMIT rolls back: a refused request writes nothing


@app.post("/loans/{loan_id}/return")
def return_loan(loan_id: int):
    con = db()
    try:
        con.execute("BEGIN IMMEDIATE")
        loan = con.execute("SELECT returned FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if loan is None:
            raise HTTPException(404, f"Loan {loan_id} does not exist")
        if loan["returned"]:  # check the state BEFORE changing it: stock cannot be inflated twice
            raise HTTPException(409, f"Loan {loan_id} was already returned")
        con.execute("UPDATE loans SET returned = 1 WHERE id = ?", (loan_id,))
        con.execute("COMMIT")
        return {"loan_id": loan_id, "message": "Returned"}
    finally:
        con.close()


@app.get("/loans/overdue")
def overdue(current_day: int = Query(ge=1, description="Project day to evaluate against")):
    """DERIVED on every call: overdue means current_day > due_day and not returned."""
    con = db()
    try:
        rows = con.execute(
            """SELECT l.id AS loan_id, l.book_id, b.title, l.borrower_alias, l.checkout_day, l.due_day,
                      ? - l.due_day AS days_overdue
               FROM loans l JOIN books b ON b.id = l.book_id
               WHERE l.returned = 0 AND ? > l.due_day ORDER BY l.due_day, l.id""",
            (current_day, current_day),
        )
        return [dict(r) for r in rows]
    finally:
        con.close()
