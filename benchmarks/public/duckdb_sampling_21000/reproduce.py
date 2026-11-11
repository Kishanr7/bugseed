"""Adapted from public DuckDB issue 21000; requires duckdb==1.4.4."""

import sys
import duckdb

try:
    with duckdb.connect(":memory:") as db:
        db.execute("SELECT * FROM read_csv(?)", [sys.argv[1]]).fetchall()
except duckdb.InvalidInputException as error:
    message = str(error)
    if "Expected Number of Columns: 2 Found: 3" in message and "quote = (empty)" in message:
        print("BUGSEED:DUCKDB_CSV_SNIFFER", file=sys.stderr)
        raise SystemExit(1)
    print("BUGSEED:OTHER_DUCKDB_ERROR", file=sys.stderr)
    raise SystemExit(1)
