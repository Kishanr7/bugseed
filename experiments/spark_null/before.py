"""Original PySpark aggregation normalizes an all-null group to zero."""

from pyspark.sql import functions as F


def transform(frame):
    return frame.groupBy("store_id").agg(F.coalesce(F.sum("amount"), F.lit(0.0)).alias("total"))
