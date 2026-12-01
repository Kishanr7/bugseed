# Spark 3.5.7 → 4.2.0 ANSI-default proof

> **Note:** This was written while the repository was private. Where it calls the project or repository private, or says not to publish or share it, that is out of date. Everything else describes the project as it was then.

This private experiment turns an official Spark migration change into a reducible upgrade counterexample. Spark 3.5.7 has `spark.sql.ansi.enabled=false` by default; Spark 4.0 and later enable it by default. A malformed string-to-integer cast therefore succeeds with `NULL` in the old default and raises `CAST_INVALID_INPUT` in the new default.

The source fixture mixes valid and malformed values. BugSeed must retain only the malformed row while preserving that exact success-to-error transition. `compare_versions.py` treats the engine exception as a structured observed outcome; inability to launch Spark, a timeout, a wrong version, malformed output, or another engine difference is a runner failure and cannot satisfy the oracle.

See `SETUP.md` for the two-environment replay contract. The committed result is produced by `run.py` with task-local Java 17 and an isolated Spark 3.5.7 environment. This is assistant-authored technical evidence, not an independent case or product adoption.
