# Domain diagram

Picture: [domain-diagram.png](domain-diagram.png) / [domain-diagram.svg](domain-diagram.svg) (blue = stored, dashed orange = derived).
The same diagram as text (GitHub draws this one automatically):

```mermaid
erDiagram
    BOOKS ||--o{ LOANS : "has many"
    BOOKS {
        text id PK "B1, B2, B3"
        text title
        int total_copies "original stock"
    }
    LOANS {
        int id PK "unique loan id"
        text book_id FK
        text borrower_alias "fictional"
        int checkout_day "1 or more"
        int due_day "checkout_day + 7"
        int returned "0 or 1"
    }
```

## Stored vs derived

| Value | Stored or derived | How it is worked out |
|---|---|---|
| Book id, title, total copies | Stored (`books`, seeded from `data/books.csv`) | A fact about the library |
| Loan: book, alias, checkout day, due day, returned | Stored (`loans`) | Facts about what happened |
| **Available copies** | **Derived** | `total_copies` minus the number of loans where `returned = 0`, computed on every read |
| **Overdue** | **Derived** | `current_day > due_day AND returned = 0`, with the day given in each request |

Neither `available` nor `is_overdue` exists as a column anywhere (see `schema.sql`; a test checks this).

## Why `total_copies` is a number and not a table of copies

The service never needs to tell two copies of the same title apart (a loan is for a title, not a barcode), so
a count gives the same answers with one fewer table. `total_copies` is the original stock and is never changed
by a loan or a return, which is why stock can never go negative or be inflated. If copies ever needed identity
(condition, barcode), a `copies` table would be the next step.

## Decisions the brief and kit left open or in tension

- **Returning twice:** the internship brief says the second return must be *refused*; the starter kit says a
  return "cannot increase stock twice". I refuse it with `409` and change nothing, which satisfies both.
- One alias may not hold two copies of the same title at once (`409`). Different titles are fine.
- Days are whole numbers starting at 1 (kit rule). Loan period is `LOAN_DAYS = 7` in `app.py`.
- Aliases are trimmed of surrounding spaces and limited to 40 characters.
