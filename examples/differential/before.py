"""Original transformation: all-null groups become zero."""

import csv
import json
import sqlite3
import sys

with open(sys.argv[1], newline="", encoding="utf-8") as handle:
    source = list(csv.DictReader(handle))
with sqlite3.connect(":memory:") as database:
    database.execute("CREATE TABLE transactions (store_id TEXT, amount REAL)")
    database.executemany("INSERT INTO transactions VALUES (?, ?)", [
        (row["store_id"], None if row["amount"] == "" else float(row["amount"]))
        for row in source
    ])
    rows = database.execute(
        "SELECT store_id, COALESCE(SUM(amount), 0) FROM transactions GROUP BY store_id"
    ).fetchall()
print(json.dumps({"schema": [["store_id", "text"], ["total", "number"]],
                  "rows": [list(row) for row in rows]}))
