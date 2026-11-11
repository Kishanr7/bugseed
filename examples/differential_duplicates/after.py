"""Refactor accidentally drops DISTINCT and emits repeated customers."""

import csv
import json
import sys

with open(sys.argv[1], newline="", encoding="utf-8") as handle:
    rows = list(csv.DictReader(handle))
print(json.dumps({"schema": [["customer_id", "text"]],
                  "rows": [[row["customer_id"]] for row in rows]}))
