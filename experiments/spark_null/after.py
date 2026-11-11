"""Refactored PySpark aggregation leaves an all-null group null."""

from pyspark.sql import functions as F


def transform(frame):
    return frame.groupBy("store_id").agg(F.sum("amount").alias("total"))
