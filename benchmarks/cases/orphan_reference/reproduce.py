import csv
import sys

with open(sys.argv[1], newline="", encoding="utf-8") as handle:
    payments = list(csv.DictReader(handle))
with open(sys.argv[2], newline="", encoding="utf-8") as handle:
    accounts = {row["account_id"] for row in csv.DictReader(handle)}
for payment in payments:
    if payment["account_id"] not in accounts:
        print("BUGSEED:ORPHAN_PAYMENT", file=sys.stderr)
        raise SystemExit(1)
