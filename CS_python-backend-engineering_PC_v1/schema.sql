-- Only FACTS are stored. "available" and "overdue" are NOT columns: they are derived by queries in app.py.
DROP TABLE IF EXISTS loans;
DROP TABLE IF EXISTS books;

CREATE TABLE books (
    id           TEXT    PRIMARY KEY,                -- B1, B2, B3 (from data/books.csv)
    title        TEXT    NOT NULL UNIQUE,
    total_copies INTEGER NOT NULL CHECK (total_copies > 0)   -- original stock, never changed by loans
);

CREATE TABLE loans (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,         -- unique loan id
    book_id        TEXT    NOT NULL REFERENCES books(id),
    borrower_alias TEXT    NOT NULL CHECK (length(borrower_alias) > 0),
    checkout_day   INTEGER NOT NULL CHECK (checkout_day >= 1),
    due_day        INTEGER NOT NULL,                          -- checkout_day + 7, fixed when the loan is made
    returned       INTEGER NOT NULL DEFAULT 0 CHECK (returned IN (0, 1))
);
CREATE INDEX idx_loans_book ON loans(book_id);
