"""Documented explicit ESCAPE setting should avoid issue 22153's failure."""

import sys
import duckdb

with duckdb.connect(":memory:") as db:
    db.execute("CREATE TABLE t (x VARCHAR, y VARCHAR, z VARCHAR)")
    db.execute("COPY t FROM ? (FORMAT csv, HEADER true, AUTO_DETECT false, ESCAPE '\"')", [sys.argv[1]])
    assert db.execute("SELECT COUNT(*) FROM t").fetchone()[0] >= 1
