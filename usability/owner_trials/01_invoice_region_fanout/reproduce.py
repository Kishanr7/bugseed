"""Detect a fictional fanout caused by duplicate active reference matches."""

import csv
import sys


def read(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    invoices, regions = read(sys.argv[1]), read(sys.argv[2])
    active_counts = {}
    for region in regions:
        if region["active"].lower() == "true":
            account = region["account_id"]
            active_counts[account] = active_counts.get(account, 0) + 1
    for invoice in invoices:
        if invoice["status"] != "posted":
            continue
        count = active_counts.get(invoice["account_id"], 0)
        if count == 0:
            print("BUGSEED:MISSING_ACTIVE_REGION", file=sys.stderr)
            return 1
        if count > 1:
            print("BUGSEED:ACTIVE_REGION_FANOUT", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
