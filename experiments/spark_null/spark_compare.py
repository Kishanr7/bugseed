"""Small local PySpark before/after proof with explicit schema and settings."""

import csv
import json
import sys

from pyspark.sql import SparkSession
from pyspark.sql.types import DoubleType, StringType, StructField, StructType

from before import transform as original
from after import transform as refactored
from differential import compare


def envelope(frame):
    schema = [[field.name, field.dataType.simpleString()] for field in frame.schema.fields]
    rows = [list(row) for row in frame.collect()]
    return schema, rows


def main(path):
    with open(path, newline="", encoding="utf-8") as handle:
        source = list(csv.DictReader(handle))
    schema = StructType([StructField("store_id", StringType(), True),
                         StructField("amount", DoubleType(), True)])
    spark = (SparkSession.builder.master("local[1]").appName("bugseed-differential-proof")
             .config("spark.ui.enabled", "false")
             .config("spark.sql.shuffle.partitions", "1")
             .config("spark.sql.session.timeZone", "UTC")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    try:
        frame = spark.createDataFrame([
            (row["store_id"], None if row["amount"] == "" else float(row["amount"]))
            for row in source
        ], schema=schema)
        result = compare(envelope(original(frame)), envelope(refactored(frame)))
    finally:
        spark.stop()
    print(json.dumps(result))
    if result["kind"] != "equal":
        print("BUGSEED:OUTPUT_DIFFERENCE:" + result["kind"], file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
