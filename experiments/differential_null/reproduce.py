"""Compare original and refactored SQLite transformations on the same input."""

import csv
import sqlite3
import sys


def outputs(path):
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    with sqlite3.connect(":memory:") as database:
        database.execute("CREATE TABLE transactions (store_id TEXT, amount REAL)")
        database.executemany(
            "INSERT INTO transactions VALUES (?, ?)",
            [(row["store_id"], None if row["amount"] == "" else float(row["amount"]))
             for row in rows],
        )
        original = database.execute(
            "SELECT store_id, COALESCE(SUM(amount), 0) FROM transactions GROUP BY store_id"
        ).fetchall()
        refactored = database.execute(
            "SELECT store_id, SUM(amount) FROM transactions GROUP BY store_id"
        ).fetchall()
    return sorted(original), sorted(refactored)


if __name__ == "__main__":
    before, after = outputs(sys.argv[1])
    if before != after:
        print("BUGSEED:DIFFERENTIAL_NULL_AGGREGATE", file=sys.stderr)
        raise SystemExit(1)
