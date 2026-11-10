import csv
import json
import sys

with open(sys.argv[1], newline="", encoding="utf-8") as handle:
    rows = list(csv.DictReader(handle))
for row in rows:
    payload = json.loads(row["payload"])
    if any(isinstance(item, dict) and item.get("value", 1) is None for item in payload.get("items", [])):
        print("BUGSEED:NESTED_NULL", file=sys.stderr)
        raise SystemExit(1)
