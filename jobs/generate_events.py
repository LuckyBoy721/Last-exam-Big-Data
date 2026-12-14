from pyspark.sql import SparkSession, functions as F

HDFS = "hdfs://namenode:8020/user/hadoop"
spark = SparkSession.builder.appName("Generate-100k-Events").getOrCreate()

trips = spark.read.parquet(f"{HDFS}/clean/data_bersih")
zones = (
    spark.read.option("header", True)
    .option("inferSchema", True)
    .csv(f"{HDFS}/raw/taxi_zone_lookup.csv")
)

events = (
    trips.join(zones, trips.PULocationID == zones.LocationID, "left")
    .select(
        F.monotonically_increasing_id().cast("string").alias("id_transaksi"),
        F.date_format("tpep_pickup_datetime", "yyyy-MM-dd'T'HH:mm:ss").alias("waktu"),
        F.coalesce(F.col("Borough"), F.lit("Unknown")).alias("kategori"),
        F.col("total_amount").cast("double").alias("nilai"),
    )
    .limit(100000)
)

events.coalesce(1).write.mode("overwrite").json(f"{HDFS}/output/events_100k_json")
spark.stop()
