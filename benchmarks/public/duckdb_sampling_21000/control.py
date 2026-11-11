"""The issue's sample_size=-1 workaround should parse the same file."""

import sys
import duckdb

with duckdb.connect(":memory:") as db:
    assert db.execute("SELECT COUNT(*) FROM read_csv(?, sample_size=-1)", [sys.argv[1]]).fetchone()[0] >= 1
