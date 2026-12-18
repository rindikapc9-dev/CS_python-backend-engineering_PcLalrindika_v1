# Route plan

Written before the code. Every endpoint lists its inputs, its success response and every error case.
All errors have the body `{"detail": "<readable message>"}`. No known case returns 500, and an unexpected
error returns a clean 500 message with no stack trace.

| # | Method and path | Input | Success | Error cases |
|---|---|---|---|---|
| 0 | `GET /health` | none | `200` `{"status": "ok"}` | none |
| 1 | `GET /books` | optional `q` (part of a title, any letter case) | `200` list of `{id, title, total_copies, available}`; `[]` if nothing matches | none (an empty search is not an error) |
| 2 | `POST /loans` | JSON `{book_id, borrower_alias, checkout_day}` | `201` `{loan_id, book_id, borrower_alias, checkout_day, due_day}` where `due_day = checkout_day + 7` | `404` book does not exist; `409` no copies available; `409` alias already has this title; `422` missing/blank alias, `checkout_day` below 1 or not a number |
| 3 | `POST /loans/{loan_id}/return` | loan id in the path | `200` `{loan_id, message}` | `404` loan does not exist; `409` already returned |
| 4 | `GET /loans/overdue?current_day=N` | required `current_day` (whole number, 1 or more) | `200` list of `{loan_id, book_id, title, borrower_alias, checkout_day, due_day, days_overdue}`; `[]` if none | `422` current_day missing or below 1 |

## Order of checks inside `POST /loans`

1. Validate the input shape (FastAPI): missing alias, day below 1, wrong type give `422`.
2. Book exists? If not `404`.
3. Is a copy free (`total_copies` minus active loans is more than 0)? If not `409`.
4. Does this alias already hold this title? If so `409`.
5. Only now write the loan.

Refusals happen before the insert, inside one database transaction, so a refused request writes nothing.

## Order of checks inside `POST /loans/{id}/return`

1. Loan exists? If not `404`.
2. Already returned? If so `409` (the state is checked before it is changed, so stock cannot be inflated).
3. Set `returned = 1`.

## Why `current_day` is a parameter

Overdue depends on "today". Taking the day from the request means the report can be tested for any day (for
example day 10 and day 11) without waiting a week. Worked example: checkout day 1 is due day 8, not overdue on
day 8, first overdue on day 9.
