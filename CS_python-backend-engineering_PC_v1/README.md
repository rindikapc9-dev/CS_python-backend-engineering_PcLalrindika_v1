# Lending API: a library service that knows what is overdue

CareerSwami Python & Backend Engineering, Project 1.
A small local API for a lending library: list/search books, borrow, return, and report what is overdue.

**The one design decision that matters:** `available` and `overdue` are **never stored**. They are calculated
from the loan records on every request, so they cannot go stale or disagree with the data.

| Derived value | Rule | Where in the code |
|---|---|---|
| Available copies | `total_copies` minus loans where `returned = 0` | `BOOKS_SQL` in `app.py` |
| Overdue | `current_day > due_day` and not returned (the due day itself is NOT overdue) | `overdue()` in `app.py` |

Books (from `data/books.csv`): B1 Python Basics (2 copies), B2 Design Notes (1), B3 Data Stories (3), so 6 copies.
Loan period: 7 project days, so a checkout on day 1 is due day 8 and first overdue on day 9.
Days are whole numbers from 1, not calendar dates. Borrowers are fictional aliases only.

## Setup (tested on Python 3.12.3; any Python 3.10 or newer should work)

Check your version first: `python --version` (on Mac/Linux you may need `python3`).

**Windows (PowerShell):**
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python seed.py
uvicorn app:app --reload
```

**Mac / Linux:**
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python seed.py
uvicorn app:app --reload
```

You should see `Seeded 3 books, 6 copies.` and then the server starting. Check **http://127.0.0.1:8000/health**
(returns `{"status":"ok"}`), then open **http://127.0.0.1:8000/docs**: FastAPI gives you a page where you can click
"Try it out" on every endpoint. Nothing is hosted publicly; no account, secrets or credentials are needed.
Pinned versions are in `requirements.txt` (fastapi 0.168.0, uvicorn 0.56.0).

**Reset** to the untouched seed data at any time: stop the server, run `python seed.py`, start the server again.
**Restart:** data lives in the file `library.db`, so stopping and starting the server keeps all loans.

## Try it in 2 minutes (second terminal, or use /docs)

```
curl "http://127.0.0.1:8000/books?q=design"
curl -X POST http://127.0.0.1:8000/loans -H "Content-Type: application/json" -d "{\"book_id\": \"B2\", \"borrower_alias\": \"finch\", \"checkout_day\": 3}"
curl "http://127.0.0.1:8000/loans/overdue?current_day=10"     # empty: the due day itself is not overdue
curl "http://127.0.0.1:8000/loans/overdue?current_day=11"     # finch's loan is listed
curl -X POST http://127.0.0.1:8000/loans/1/return
curl -X POST http://127.0.0.1:8000/loans/1/return             # refused: 409 already returned
```
(On Mac/Linux use single quotes around the JSON: `-d '{"book_id": "B2", "borrower_alias": "finch", "checkout_day": 3}'`.)

## Endpoints

| Method and path | What it does | Errors |
|---|---|---|
| `GET /health` | Is the server up? | none |
| `GET /books?q=text` | List books with derived `available`; `q` searches titles (any letter case) | none |
| `POST /loans` | Borrow: `{book_id, borrower_alias, checkout_day}`; `due_day = checkout_day + 7` | 404 unknown book, 409 no copies, 409 alias already has the title, 422 bad input |
| `POST /loans/{id}/return` | Return a loan | 404 unknown loan, 409 already returned |
| `GET /loans/overdue?current_day=N` | Overdue loans as of day N | 422 missing or invalid day |

Every error returns `{"detail": "<readable message>"}`. Full detail: [docs/route-plan.md](docs/route-plan.md).

## The four rules from the brief, and the proof

| Rule | Behaviour | Test | Captured evidence |
|---|---|---|---|
| Second copy of a one-copy book | `409`, nothing written | `test_rule1_...` | case 7 |
| Overdue is computed, never stored | day 10 not overdue, day 11 overdue | `test_rule2_...` | cases 14, 15 |
| Returning twice | `409`, stock unchanged | `test_rule3_...` | cases 19, 21 |
| Unknown book | `404`, nothing written | `test_rule4_...` | case 8 |

## How it works (short)

1. **Borrow:** open a database transaction, check the book exists (404), check a copy is free (409), check the alias
   does not already hold this title (409), insert the loan with `due_day = checkout_day + 7`, commit. A refused
   request never reaches the insert, and the transaction lock stops two borrowers taking the last copy at once.
2. **Return:** find the loan (404), refuse if already returned (409), set `returned = 1`.
3. **Overdue:** select loans where `returned = 0 AND current_day > due_day`; `days_overdue = current_day - due_day`.
4. **Available:** `total_copies - COUNT(active loans)` in the same query that lists the books.
5. **Errors and logging:** expected refusals return a readable message and log one line (status and path only, never
   the alias). An unexpected error returns a clean `500` with no stack trace.

Cost: each request is a few lookups plus a count over that book's loans (`loans.book_id` is indexed), so it is
fast for a library this size and grows only with the number of loans.

## Decisions where the brief and starter kit left room or disagreed

- **Returning twice:** the brief says the second return must be refused; the starter kit says a return is idempotent
  and cannot raise stock twice. I refuse it with `409` and change nothing, which satisfies both (stock stays correct).
- One alias cannot hold two copies of the same title at once (`409`). Different titles are allowed.
- `total_copies` is a count on each book, not one row per physical copy (reasoning in [docs/domain-diagram.md](docs/domain-diagram.md)).
- Aliases are trimmed and limited to 40 characters.

## Tests and evidence

```
pip install -r requirements-dev.txt
python -m pytest -q                      # 23 automated tests
python scripts/capture_evidence.py       # starts the real server, regenerates docs/evidence-log.md (23 cases) and evidence-log.csv
```

Read [docs/evidence-log.md](docs/evidence-log.md) for real request/response pairs, including every refusal and a
server restart, and for what the evidence does not establish.

## What to open first (for reviewers)

1. This README
2. [docs/domain-diagram.png](docs/domain-diagram.png) (also `.svg` and `.md`) and [docs/route-plan.md](docs/route-plan.md): the Week 1 planning
3. `schema.sql`, `seed.py`, `data/books.csv`, `app.py`: the Week 2 build
4. [docs/evidence-log.md](docs/evidence-log.md) and `evidence-log.csv`: the proof
5. `file-index.csv` lists every file; `worksheets/` holds the starter kit's worksheets filled in

## Project layout

```
app.py                  the API (queries that derive availability and overdue, controlled errors, logging)
schema.sql, seed.py     tables, and a script that loads the untouched data/books.csv
data/books.csv          untouched seed data from the starter kit
tests/test_api.py       23 automated tests
scripts/                capture_evidence.py (generates the evidence log)
docs/                   domain diagram, route plan, evidence log
worksheets/, *.csv      starter-kit worksheets, evidence-log.csv, file-index.csv
requirements*.txt       pinned versions
```

## AI assistance disclosure

I used an AI assistant (Claude) to help plan this project, draft the code, tests and documents, and to explain the
design. What I did myself and checked: ADD YOUR OWN LINES HERE, for example: ran the setup on a clean folder,
ran every test and the evidence script, read each query and can explain why `available` and `overdue` are
derived. The test results and captured evidence in this repository come from actually running the code.

## Limitations and next step

One limitation: it is a single-file SQLite service tested on one machine, with no authentication and no load testing.
Next step: split `app.py` into database, queries and routes modules if it grows, and add a loan-history endpoint per
alias (not built; not part of the required work).
