import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    rows = handle.read().splitlines()[1:]
if any(row.endswith(',""') for row in rows) and any(row.endswith(',') for row in rows):
    print("BUGSEED:QUOTED_EMPTY_LOST", file=sys.stderr)
    raise SystemExit(1)
