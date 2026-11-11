"""Keep one Spark 4.2 session alive for before/after candidate checks."""

import csv
import json
import sys

import pyspark
from pyspark.sql import SparkSession
from pyspark.sql.types import DoubleType, StringType, StructField, StructType

from before import transform as original
from after import transform as refactored
from differential import compare


def envelope(frame):
    return ([[field.name, field.dataType.simpleString()] for field in frame.schema.fields],
            [list(row) for row in frame.collect()])


def evaluate(spark: SparkSession, path: str) -> dict:
    with open(path, newline="", encoding="utf-8") as handle:
        source = list(csv.DictReader(handle))
    schema = StructType([StructField("store_id", StringType(), True),
                         StructField("amount", DoubleType(), True)])
    frame = spark.createDataFrame([
        (row["store_id"], None if row["amount"] == "" else float(row["amount"]))
        for row in source
    ], schema=schema)
    return compare(envelope(original(frame)), envelope(refactored(frame)))


def main() -> int:
    if pyspark.__version__ != "4.2.0":
        return 2
    spark = (SparkSession.builder.master("local[1]").appName("bugseed-spark-null-worker")
             .config("spark.ui.enabled", "false")
             .config("spark.sql.shuffle.partitions", "1")
             .config("spark.sql.session.timeZone", "UTC").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    try:
        for line in sys.stdin:
            request = json.loads(line)
            if request.get("stop") is True:
                break
            try:
                result = evaluate(spark, request["path"])
                response = {"pyspark_version": pyspark.__version__, "result": result}
            except Exception as error:
                response = {"worker_error": type(error).__name__}
            finally:
                spark.catalog.clearCache()
            print(json.dumps(response, separators=(",", ":")), flush=True)
    finally:
        spark.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
