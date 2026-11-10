import csv
from decimal import Decimal
import sys

with open(sys.argv[1], newline="", encoding="utf-8") as handle:
    rows = list(csv.DictReader(handle))
amounts = [row["amount"] for row in rows]
if len(amounts) >= 2 and sum(float(x) for x in amounts) != float(sum(Decimal(x) for x in amounts)):
    print("BUGSEED:FLOAT_TOTAL", file=sys.stderr)
    raise SystemExit(1)
