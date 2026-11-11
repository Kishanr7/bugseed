"""Adapted from public DuckDB issue 22153; requires duckdb==1.5.1."""

import sys
import duckdb

try:
    with duckdb.connect(":memory:") as db:
        db.execute("CREATE TABLE t (x VARCHAR, y VARCHAR, z VARCHAR)")
        db.execute("COPY t FROM ? (FORMAT csv, HEADER true, AUTO_DETECT false)", [sys.argv[1]])
except duckdb.InvalidInputException as error:
    if "unterminated quote" in str(error).lower():
        print("BUGSEED:DUCKDB_UNTERMINATED_QUOTE", file=sys.stderr)
        raise SystemExit(1)
    print("BUGSEED:OTHER_DUCKDB_ERROR", file=sys.stderr)
    raise SystemExit(1)
