import csv
import sys

with open(sys.argv[1], newline="", encoding="utf-8") as handle:
    rows = sorted(csv.DictReader(handle), key=lambda row: row["occurred_at"])
seen = set()
created = {row["entity_id"] for row in rows if row["event_type"] == "created"}
for row in rows:
    if row["event_type"] == "created":
        seen.add(row["entity_id"])
    elif row["event_type"] == "updated" and row["entity_id"] in created and row["entity_id"] not in seen:
        print("BUGSEED:STATE_ORDER", file=sys.stderr)
        raise SystemExit(1)
