"""Original transformation returns one row per customer."""

import csv
import json
import sys

with open(sys.argv[1], newline="", encoding="utf-8") as handle:
    rows = list(csv.DictReader(handle))
customers = sorted({row["customer_id"] for row in rows})
print(json.dumps({"schema": [["customer_id", "text"]],
                  "rows": [[customer] for customer in customers]}))
