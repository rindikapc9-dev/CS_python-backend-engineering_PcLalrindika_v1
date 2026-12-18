"""Reset library.db: create the tables from schema.sql, then load the untouched seed data/books.csv."""
import csv
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))


def seed(path=None):
    path = path or os.environ.get("LIBRARY_DB", "library.db")
    with open(os.path.join(HERE, "data", "books.csv"), newline="", encoding="utf-8-sig") as f:
        books = [(r["id"], r["title"], int(r["total_copies"])) for r in csv.DictReader(f)]
    con = sqlite3.connect(path)
    with open(os.path.join(HERE, "schema.sql")) as f:
        con.executescript(f.read())
    con.executemany("INSERT INTO books (id, title, total_copies) VALUES (?, ?, ?)", books)
    con.commit()
    con.close()
    return books


if __name__ == "__main__":
    books = seed()
    print(f"Seeded {len(books)} books, {sum(b[2] for b in books)} copies.")
