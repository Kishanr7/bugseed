# Local PySpark null-aggregate proof

The fresh-process case compares two assistant-authored PySpark 4.2 aggregation functions and reduces the fixture while preserving a `0.0` versus `NULL` output difference. `run.py` records the authoritative baseline measurement and a repaired-input control.

`run_persistent.py` is a separate optimization experiment. It keeps one Spark 4.2 session alive for candidate checks, clears its cache after each request, runs a null → repaired → null result-control sequence, and still relies on BugSeed's ordinary fresh-process final verification. Its committed result is not a general safety or speed claim.

These are controlled local engineering proofs. They are not external user cases, scale benchmarks, or evidence of demand.
