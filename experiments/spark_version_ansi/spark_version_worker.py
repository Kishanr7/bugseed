"""Keep one Spark version alive and evaluate JSON-line fixture requests."""

import csv
import json
import sys

import pyspark
from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import StringType, StructField, StructType

from spark_version_job import error_class


def evaluate(spark: SparkSession, path: str) -> dict:
    with open(path, newline="", encoding="utf-8") as handle:
        source = list(csv.DictReader(handle))
    schema = StructType([
        StructField("record_id", StringType(), False),
        StructField("raw_value", StringType(), True),
    ])
    frame = spark.createDataFrame(
        [(row["record_id"], row["raw_value"]) for row in source], schema=schema)
    projected = frame.select("record_id", F.col("raw_value").cast("int").alias("parsed_value"))
    try:
        rows = sorted([[row["record_id"], row["parsed_value"]]
                       for row in projected.collect()], key=lambda row: row[0])
        return {"status": "ok", "schema": [["record_id", "string"],
                                               ["parsed_value", "int"]], "rows": rows}
    except Exception as error:
        return {"status": "error", "error_class": error_class(error)}


def main(expected_version: str) -> int:
    if pyspark.__version__ != expected_version:
        return 2
    spark = (SparkSession.builder.master("local[1]")
             .appName("bugseed-spark-version-worker")
             .config("spark.ui.enabled", "false")
             .config("spark.sql.shuffle.partitions", "1")
             .config("spark.sql.session.timeZone", "UTC")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    ansi = spark.conf.get("spark.sql.ansi.enabled")
    try:
        for line in sys.stdin:
            request = json.loads(line)
            if request.get("stop") is True:
                break
            try:
                outcome = evaluate(spark, request["path"])
                response = {"pyspark_version": pyspark.__version__,
                            "ansi_enabled": ansi, "outcome": outcome}
            except Exception as error:
                response = {"worker_error": type(error).__name__}
            print(json.dumps(response, separators=(",", ":")), flush=True)
    finally:
        spark.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
