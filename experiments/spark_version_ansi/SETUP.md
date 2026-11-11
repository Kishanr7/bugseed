# Cross-version replay setup

This case needs two separate Python environments because two PySpark releases cannot be installed together. Install `pyspark==3.5.7` in one environment and `pyspark==4.2.0` in another, then set:

- `BUGSEED_SPARK35_PYTHON` to the first environment's Python executable.
- `BUGSEED_SPARK42_PYTHON` to the second environment's Python executable.
- `JAVA_HOME` to a Java 17 or newer runtime and put its `bin` directory first on `PATH`.

`replay.py` inherits these variables. The scripts verify the active PySpark versions and use each environment's own Python for its Spark workers. They do not install dependencies or modify system configuration.

The selected witness is deliberately narrow: Spark 3.5.7 succeeds while casting a malformed string to integer and returns `NULL`; Spark 4.2.0 raises `CAST_INVALID_INPUT`. Any other success, error, version, timeout, or output disagreement is rejected as a different outcome.
