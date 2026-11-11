"""Check the selected Spark witness and a repaired-input control."""

from pyspark.sql import SparkSession
from pyspark.sql.types import DoubleType, StringType, StructField, StructType

from before import transform as original
from after import transform as refactored


def main():
    spark = (SparkSession.builder.master("local[1]").appName("bugseed-spark-control")
             .config("spark.ui.enabled", "false")
             .config("spark.sql.shuffle.partitions", "1")
             .config("spark.sql.session.timeZone", "UTC").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    schema = StructType([StructField("store_id", StringType(), True),
                         StructField("amount", DoubleType(), True)])
    try:
        witness = spark.createDataFrame([("C", None)], schema=schema)
        before = original(witness).collect()[0]["total"]
        after = refactored(witness).collect()[0]["total"]
        assert before == 0.0 and after is None, (before, after)
        repaired = spark.createDataFrame([("C", 4.0)], schema=schema)
        before_fixed = original(repaired).collect()[0]["total"]
        after_fixed = refactored(repaired).collect()[0]["total"]
        assert before_fixed == after_fixed == 4.0, (before_fixed, after_fixed)
    finally:
        spark.stop()
    print("Null witness and repaired-input control passed")


if __name__ == "__main__":
    main()
