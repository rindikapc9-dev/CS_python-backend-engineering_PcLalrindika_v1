# Evidence log

Every case below was produced by `python scripts/capture_evidence.py`, which starts the real server
(`uvicorn`), sends real HTTP requests to it and records the real responses. Nothing here is typed by hand.
Re-run the script to regenerate this file and `evidence-log.csv`. Each case follows: given -> expected result ->
actual result -> captured request and response -> conclusion.

**Summary: 23 of 23 cases matched the expected result.**

The four rules from the brief are cases 7 (rule 1), 14 and 15 (rule 2), 19 (rule 3) and 8 (rule 4).
The kit's "restart preserves data" check is case 23.

### 1. Health check

- **Given:** server just started
- **Expected:** 200, status ok
- **Actual:** 200
- **Result:** PASS

Request:
```
GET /health
```
Response:
```json
{
  "status": "ok"
}
```

### 2. List all books

- **Given:** fresh seed, no loans
- **Expected:** 200, 3 books, available 2, 1, 3
- **Actual:** 200
- **Result:** PASS

Request:
```
GET /books
```
Response:
```json
[
  {
    "id": "B1",
    "title": "Python Basics",
    "total_copies": 2,
    "available": 2
  },
  {
    "id": "B2",
    "title": "Design Notes",
    "total_copies": 1,
    "available": 1
  },
  {
    "id": "B3",
    "title": "Data Stories",
    "total_copies": 3,
    "available": 3
  }
]
```

### 3. Search by title, any letter case

- **Given:** fresh seed
- **Expected:** 200, only Python Basics (B1)
- **Actual:** 200
- **Result:** PASS

Request:
```
GET /books?q=PYTHON
```
Response:
```json
[
  {
    "id": "B1",
    "title": "Python Basics",
    "total_copies": 2,
    "available": 2
  }
]
```

### 4. Search with no match

- **Given:** fresh seed
- **Expected:** 200, empty list
- **Actual:** 200
- **Result:** PASS

Request:
```
GET /books?q=zzz
```
Response:
```json
[]
```

### 5. Borrow the only copy of Design Notes

- **Given:** B2 available 1
- **Expected:** 201, loan 1, due_day 10
- **Actual:** 201
- **Result:** PASS

Request:
```
POST /loans
{"book_id": "B2", "borrower_alias": "finch", "checkout_day": 3}
```
Response:
```json
{
  "loan_id": 1,
  "book_id": "B2",
  "borrower_alias": "finch",
  "checkout_day": 3,
  "due_day": 10
}
```

### 6. Availability after borrowing (derived, nothing stored)

- **Given:** finch holds B2
- **Expected:** 200, Design Notes available 0
- **Actual:** 200
- **Result:** PASS

Request:
```
GET /books?q=design
```
Response:
```json
[
  {
    "id": "B2",
    "title": "Design Notes",
    "total_copies": 1,
    "available": 0
  }
]
```

### 7. RULE 1: borrow a second copy of the one-copy book

- **Given:** B2 available 0
- **Expected:** 409, refused with a clear message
- **Actual:** 409
- **Result:** PASS

Request:
```
POST /loans
{"book_id": "B2", "borrower_alias": "robin", "checkout_day": 4}
```
Response:
```json
{
  "detail": "No copies of 'Design Notes' are available"
}
```
**Database check:** rows in loans table -> `1`


### 8. RULE 4: borrow a book that does not exist

- **Given:** no book B99
- **Expected:** 404, refused, nothing written
- **Actual:** 404
- **Result:** PASS

Request:
```
POST /loans
{"book_id": "B99", "borrower_alias": "finch", "checkout_day": 4}
```
Response:
```json
{
  "detail": "Book B99 does not exist"
}
```
**Database check:** rows in loans table -> `1`


### 9. Missing alias

- **Given:** 1 loan exists
- **Expected:** 422, refused, nothing written
- **Actual:** 422
- **Result:** PASS

Request:
```
POST /loans
{"book_id": "B1", "checkout_day": 4}
```
Response:
```json
{
  "detail": "borrower_alias: Field required"
}
```
**Database check:** rows in loans table -> `1`


### 10. Blank alias

- **Given:** 1 loan exists
- **Expected:** 422, refused, nothing written
- **Actual:** 422
- **Result:** PASS

Request:
```
POST /loans
{"book_id": "B1", "borrower_alias": "   ", "checkout_day": 4}
```
Response:
```json
{
  "detail": "borrower_alias: must not be blank"
}
```
**Database check:** rows in loans table -> `1`


### 11. Day 0 (days start at 1)

- **Given:** 1 loan exists
- **Expected:** 422, refused, nothing written
- **Actual:** 422
- **Result:** PASS

Request:
```
POST /loans
{"book_id": "B1", "borrower_alias": "finch", "checkout_day": 0}
```
Response:
```json
{
  "detail": "checkout_day: Input should be greater than or equal to 1"
}
```
**Database check:** rows in loans table -> `1`


### 12. Borrow Python Basics as swan

- **Given:** B1 available 2
- **Expected:** 201, loan 2, due_day 11
- **Actual:** 201
- **Result:** PASS

Request:
```
POST /loans
{"book_id": "B1", "borrower_alias": "swan", "checkout_day": 4}
```
Response:
```json
{
  "loan_id": 2,
  "book_id": "B1",
  "borrower_alias": "swan",
  "checkout_day": 4,
  "due_day": 11
}
```

### 13. Same alias borrows the same title again (documented rule)

- **Given:** swan holds B1
- **Expected:** 409, refused
- **Actual:** 409
- **Result:** PASS

Request:
```
POST /loans
{"book_id": "B1", "borrower_alias": "swan", "checkout_day": 5}
```
Response:
```json
{
  "detail": "'swan' already has a copy of 'Python Basics'"
}
```
**Database check:** rows in loans table -> `2`


### 14. RULE 2: overdue on day 10 (the due day itself)

- **Given:** finch due day 10
- **Expected:** 200, empty list: 10 > 10 is false
- **Actual:** 200
- **Result:** PASS

Request:
```
GET /loans/overdue?current_day=10
```
Response:
```json
[]
```

### 15. RULE 2: overdue on day 11

- **Given:** finch due day 10
- **Expected:** 200, finch listed, days_overdue 1
- **Actual:** 200
- **Result:** PASS

Request:
```
GET /loans/overdue?current_day=11
```
Response:
```json
[
  {
    "loan_id": 1,
    "book_id": "B2",
    "title": "Design Notes",
    "borrower_alias": "finch",
    "checkout_day": 3,
    "due_day": 10,
    "days_overdue": 1
  }
]
```

### 16. Overdue on day 12

- **Given:** finch due 10, swan due 11
- **Expected:** 200, both loans listed
- **Actual:** 200
- **Result:** PASS

Request:
```
GET /loans/overdue?current_day=12
```
Response:
```json
[
  {
    "loan_id": 1,
    "book_id": "B2",
    "title": "Design Notes",
    "borrower_alias": "finch",
    "checkout_day": 3,
    "due_day": 10,
    "days_overdue": 2
  },
  {
    "loan_id": 2,
    "book_id": "B1",
    "title": "Python Basics",
    "borrower_alias": "swan",
    "checkout_day": 4,
    "due_day": 11,
    "days_overdue": 1
  }
]
```

### 17. Overdue without current_day

- **Given:** any
- **Expected:** 422, refused with readable message
- **Actual:** 422
- **Result:** PASS

Request:
```
GET /loans/overdue
```
Response:
```json
{
  "detail": "current_day: Field required"
}
```

### 18. Return loan 1

- **Given:** finch holds B2
- **Expected:** 200, Returned
- **Actual:** 200
- **Result:** PASS

Request:
```
POST /loans/1/return
```
Response:
```json
{
  "loan_id": 1,
  "message": "Returned"
}
```

### 19. RULE 3: return loan 1 a second time

- **Given:** loan 1 already returned
- **Expected:** 409, refused, not silently ignored
- **Actual:** 409
- **Result:** PASS

Request:
```
POST /loans/1/return
```
Response:
```json
{
  "detail": "Loan 1 was already returned"
}
```

### 20. Return a loan that does not exist

- **Given:** no loan 999
- **Expected:** 404, refused
- **Actual:** 404
- **Result:** PASS

Request:
```
POST /loans/999/return
```
Response:
```json
{
  "detail": "Loan 999 does not exist"
}
```

### 21. Stock after double return is not inflated

- **Given:** loan 1 returned twice (second refused)
- **Expected:** 200, Design Notes available 1, not 2
- **Actual:** 200
- **Result:** PASS

Request:
```
GET /books?q=design
```
Response:
```json
[
  {
    "id": "B2",
    "title": "Design Notes",
    "total_copies": 1,
    "available": 1
  }
]
```

### 22. Returned loans are never overdue

- **Given:** finch returned, swan not
- **Expected:** 200, only swan listed on day 12
- **Actual:** 200
- **Result:** PASS

Request:
```
GET /loans/overdue?current_day=12
```
Response:
```json
[
  {
    "loan_id": 2,
    "book_id": "B1",
    "title": "Python Basics",
    "borrower_alias": "swan",
    "checkout_day": 4,
    "due_day": 11,
    "days_overdue": 1
  }
]
```

### 23. RESTART: data survives a server restart

- **Given:** server stopped and started again
- **Expected:** 200, Python Basics available 1 (swan's loan kept)
- **Actual:** 200
- **Result:** PASS

Request:
```
GET /books?q=python
```
Response:
```json
[
  {
    "id": "B1",
    "title": "Python Basics",
    "total_copies": 2,
    "available": 1
  }
]
```

## Conclusion

All 23 captured cases behaved as expected: the four required refusals return a correct status code and a
readable message, refused requests wrote nothing (database checks on cases 7-11 and 13), the day-10 versus day-11
overdue boundary holds, and data survives a restart. `available` and `is_overdue` are not columns anywhere in
`schema.sql`; they are recomputed by the queries in `app.py` on every request.

## What this evidence does NOT establish

- It runs on one machine (Python 3.12) with SQLite. I did not test other Python versions or operating systems.
- The automated suite (`tests/test_api.py`) and this log were written with AI assistance; they check the behaviour
  I understood from the brief and the starter kit, so a misreading of either would not be caught by them.
- Two clients sending requests at the same instant is handled with SQLite write locks (`BEGIN IMMEDIATE`) but I did
  not load-test it.
- There is no authentication: aliases are trusted labels, as the brief intends for a local, fictional service.
