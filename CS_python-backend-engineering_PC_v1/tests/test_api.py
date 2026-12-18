"""Run with: python -m pytest -q   (each test gets a fresh seeded database)"""
import pytest
from fastapi.testclient import TestClient

import seed


@pytest.fixture()
def client(tmp_path, monkeypatch):
    path = str(tmp_path / "test.db")
    monkeypatch.setenv("LIBRARY_DB", path)
    seed.seed(path)
    import app
    return TestClient(app.app)


def borrow(c, book_id="B2", alias="finch", day=3):
    return c.post("/loans", json={"book_id": book_id, "borrower_alias": alias, "checkout_day": day})


def available(c):
    return {b["id"]: b["available"] for b in c.get("/books").json()}


def test_seed_gives_three_books_six_copies(client):
    books = client.get("/books").json()
    assert [b["total_copies"] for b in books] == [2, 1, 3]
    assert [b["available"] for b in books] == [2, 1, 3]


def test_search_is_case_insensitive_and_can_be_empty(client):
    assert [b["id"] for b in client.get("/books?q=PYTHON").json()] == ["B1"]
    assert client.get("/books?q=zzz").json() == []


def test_borrow_sets_due_day_and_reduces_availability(client):
    r = borrow(client)
    assert r.status_code == 201 and r.json()["due_day"] == 10
    assert available(client)["B2"] == 0


def test_rule1_second_copy_of_one_copy_book_refused(client):
    borrow(client, alias="finch")
    r = borrow(client, alias="robin")
    assert r.status_code == 409 and "available" in r.json()["detail"]


def test_rule2_overdue_boundary_day10_no_day11_yes(client):
    borrow(client)  # checkout 3, due 10
    assert client.get("/loans/overdue?current_day=10").json() == []
    late = client.get("/loans/overdue?current_day=11").json()
    assert len(late) == 1 and late[0]["borrower_alias"] == "finch" and late[0]["days_overdue"] == 1


def test_rule2_overdue_is_never_stored(client):
    borrow(client)
    import sqlite3, os
    cols = [c[1] for c in sqlite3.connect(os.environ["LIBRARY_DB"]).execute("PRAGMA table_info(loans)")]
    assert "is_overdue" not in cols and "available" not in cols


def test_rule3_double_return_refused_and_count_stays_right(client):
    loan = borrow(client).json()["loan_id"]
    assert client.post(f"/loans/{loan}/return").status_code == 200
    r = client.post(f"/loans/{loan}/return")
    assert r.status_code == 409 and "already returned" in r.json()["detail"]
    assert available(client)["B2"] == 1  # not 2: the failed return changed nothing


def test_rule4_unknown_book_404_and_nothing_written(client):
    r = borrow(client, book_id="B99")
    assert r.status_code == 404
    assert client.get("/loans/overdue?current_day=999").json() == []
    assert available(client) == {"B1": 2, "B2": 1, "B3": 3}


def test_return_unknown_loan_404(client):
    assert client.post("/loans/999/return").status_code == 404


@pytest.mark.parametrize("body", [
    {"book_id": "B1", "checkout_day": 1},
    {"book_id": "B1", "borrower_alias": "", "checkout_day": 1},
    {"book_id": "B1", "borrower_alias": "   ", "checkout_day": 1},
    {"book_id": "B1", "borrower_alias": "finch", "checkout_day": 0},
    {"book_id": "B1", "borrower_alias": "finch", "checkout_day": "abc"},
])
def test_bad_borrow_input_is_422_and_writes_nothing(client, body):
    r = client.post("/loans", json=body)
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)
    assert available(client) == {"B1": 2, "B2": 1, "B3": 3}


def test_same_alias_cannot_hold_two_copies_of_one_title(client):
    borrow(client, book_id="B1", alias="swan")
    assert borrow(client, book_id="B1", alias="swan").status_code == 409
    assert borrow(client, book_id="B3", alias="swan").status_code == 201  # other titles are fine


def test_returned_copy_can_be_borrowed_again(client):
    loan = borrow(client).json()["loan_id"]
    client.post(f"/loans/{loan}/return")
    assert borrow(client, alias="robin").status_code == 201


def test_returned_loan_is_not_overdue(client):
    loan = borrow(client).json()["loan_id"]
    client.post(f"/loans/{loan}/return")
    assert client.get("/loans/overdue?current_day=50").json() == []


def test_overdue_needs_a_valid_day(client):
    assert client.get("/loans/overdue").status_code == 422
    assert client.get("/loans/overdue?current_day=0").status_code == 422


def test_kit_example_day1_checkout_due_day8_overdue_day9(client):
    assert borrow(client, day=1).json()["due_day"] == 8
    assert client.get("/loans/overdue?current_day=8").json() == []
    assert len(client.get("/loans/overdue?current_day=9").json()) == 1


def test_health_endpoint(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_data_survives_restart(client):
    borrow(client)
    import app, os, sqlite3  # a brand new connection, as after a server restart, still sees the loan
    n = sqlite3.connect(os.environ["LIBRARY_DB"]).execute("SELECT COUNT(*) FROM loans").fetchone()[0]
    assert n == 1 and available(client)["B2"] == 0


def test_seed_is_deterministic_reset(client):
    borrow(client)
    seed.seed()  # re-seed resets to the untouched data
    assert available(client) == {"B1": 2, "B2": 1, "B3": 3}


def test_unexpected_error_returns_clean_500_without_trace(client, monkeypatch):
    import app
    monkeypatch.setattr(app, "db", lambda: (_ for _ in ()).throw(RuntimeError("boom secret")))
    c = TestClient(app.app, raise_server_exceptions=False)
    r = c.get("/books")
    assert r.status_code == 500 and "boom" not in r.text and "Traceback" not in r.text
