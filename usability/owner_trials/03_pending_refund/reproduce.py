"""Detect a fictional pipeline that includes pending refunds in net balance."""

import csv
import sys


def read(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    payments, refunds = read(sys.argv[1]), read(sys.argv[2])
    captured = {row["payment_id"] for row in payments if row["status"] == "captured"}
    for refund in refunds:
        if refund["payment_id"] not in captured:
            continue
        if refund["state"] == "pending":
            print("BUGSEED:PENDING_REFUND_INCLUDED", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
