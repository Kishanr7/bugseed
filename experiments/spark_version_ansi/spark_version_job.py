"""Run one deterministic cast under the active PySpark installation."""

import csv
import json
import sys

import pyspark
from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import StringType, StructField, StructType


def error_class(error: Exception) -> str:
    for name in ("getCondition", "getErrorClass"):
        method = getattr(error, name, None)
        if method:
            value = method()
            if value:
                return str(value)
    return type(error).__name__


def main(path: str, expected_version: str) -> int:
    if pyspark.__version__ != expected_version:
        print(json.dumps({"status": "runner_error", "reason": "unexpected_pyspark_version",
                          "expected": expected_version, "actual": pyspark.__version__}))
        return 2
    with open(path, newline="", encoding="utf-8") as handle:
        source = list(csv.DictReader(handle))
    schema = StructType([
        StructField("record_id", StringType(), False),
        StructField("raw_value", StringType(), True),
    ])
    spark = (SparkSession.builder.master("local[1]")
             .appName("bugseed-spark-version-proof")
             .config("spark.ui.enabled", "false")
             .config("spark.sql.shuffle.partitions", "1")
             .config("spark.sql.session.timeZone", "UTC")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    try:
        ansi = spark.conf.get("spark.sql.ansi.enabled")
        frame = spark.createDataFrame(
            [(row["record_id"], row["raw_value"]) for row in source], schema=schema)
        projected = frame.select("record_id", F.col("raw_value").cast("int").alias("parsed_value"))
        try:
            rows = sorted([[row["record_id"], row["parsed_value"]]
                           for row in projected.collect()], key=lambda row: row[0])
            outcome = {"status": "ok", "schema": [["record_id", "string"],
                                                       ["parsed_value", "int"]], "rows": rows}
        except Exception as error:  # Spark exposes engine failures through several Python exception types.
            outcome = {"status": "error", "error_class": error_class(error)}
    finally:
        spark.stop()
    print(json.dumps({"pyspark_version": pyspark.__version__, "ansi_enabled": ansi,
                      "outcome": outcome}, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], sys.argv[2]))
