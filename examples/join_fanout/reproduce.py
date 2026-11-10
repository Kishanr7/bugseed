"""A fictional join fanout bug used to exercise BugSeed."""

import csv
import sqlite3
import sys


def read(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    orders, profiles = read(sys.argv[1]), read(sys.argv[2])
    with sqlite3.connect(":memory:") as db:
        db.executescript("""
            CREATE TABLE orders(order_id TEXT, customer_id TEXT, amount_cents INTEGER);
            CREATE TABLE profiles(profile_id TEXT, customer_id TEXT, contact TEXT);
        """)
        db.executemany("INSERT INTO orders VALUES (:order_id, :customer_id, :amount_cents)", orders)
        db.executemany("INSERT INTO profiles VALUES (:profile_id, :customer_id, :contact)", profiles)
        missing = db.execute("""
            SELECT COUNT(*) FROM orders o WHERE NOT EXISTS
            (SELECT 1 FROM profiles p WHERE p.customer_id = o.customer_id)
        """).fetchone()[0]
        expected = db.execute("SELECT COALESCE(SUM(amount_cents), 0) FROM orders").fetchone()[0]
        actual = db.execute("""
            SELECT COALESCE(SUM(o.amount_cents), 0) FROM orders o
            JOIN profiles p ON p.customer_id = o.customer_id
        """).fetchone()[0]
    if missing:
        print("BUGSEED:MISSING_PROFILE", file=sys.stderr)
        return 1
    if actual > expected:
        print("BUGSEED:JOIN_FANOUT", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
