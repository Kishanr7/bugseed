"""Detect a fictional unsupported nested event-routing combination."""

import json
import sys


def main():
    with open(sys.argv[1], encoding="utf-8") as handle:
        events = [json.loads(line) for line in handle if line.strip()]
    for event in events:
        metadata = event.get("metadata", {})
        payload = event.get("payload", {})
        if (event.get("event_type") == "refund"
                and metadata.get("route") == "legacy"
                and payload.get("schema_version") == 3):
            print("BUGSEED:UNSUPPORTED_LEGACY_ROUTE", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
