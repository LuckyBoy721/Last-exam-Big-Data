from pyspark.sql import SparkSession, functions as F

HDFS = "hdfs://namenode:8020/user/hadoop"
spark = SparkSession.builder.appName("UAS-Analisis-Batch-NYC-Taxi").getOrCreate()

# 1. Membaca data mentah dari HDFS (NYC TLC Yellow Taxi Jan 2024 + Zone Lookup)
df = spark.read.parquet(f"{HDFS}/raw/yellow_tripdata_2024-01.parquet")
zones = (
    spark.read.option("header", True)
    .option("inferSchema", True)
    .csv(f"{HDFS}/raw/taxi_zone_lookup.csv")
)

df.printSchema()
print("Jumlah baris mentah:", df.count())

# 2. Pembersihan data: duplikat, nilai kosong, tipe/rentang tanggal, dan nilai tidak wajar
bersih = (
    df.dropDuplicates()
    .dropna(
        subset=[
            "tpep_pickup_datetime",
            "tpep_dropoff_datetime",
            "PULocationID",
            "passenger_count",
            "trip_distance",
            "fare_amount",
            "total_amount",
        ]
    )
    .withColumn("tanggal", F.to_date("tpep_pickup_datetime"))
    .filter(
        (F.col("tanggal") >= F.lit("2024-01-01"))
        & (F.col("tanggal") <= F.lit("2024-01-31"))
        & (F.col("passenger_count") > 0)
        & (F.col("trip_distance") > 0)
        & (F.col("fare_amount") > 0)
        & (F.col("total_amount") > 0)
    )
)
print("Jumlah baris bersih:", bersih.count())
bersih.write.mode("overwrite").parquet(f"{HDFS}/clean/data_bersih")

# 3. Analisis 1 (DataFrame API): Tren perjalanan & pendapatan harian
harian = (
    bersih.groupBy("tanggal")
    .agg(
        F.count("*").alias("jumlah_perjalanan"),
        F.round(F.sum("total_amount"), 2).alias("total_pendapatan"),
        F.round(F.avg("trip_distance"), 2).alias("rata_rata_jarak_mil"),
        F.round(F.avg("total_amount"), 2).alias("rata_rata_tarif"),
    )
    .orderBy("tanggal")
)
harian.write.mode("overwrite").parquet(f"{HDFS}/output/ringkasan_harian")
harian.coalesce(1).write.mode("overwrite").option("header", True).csv(
    f"{HDFS}/output/ringkasan_harian_csv"
)

# 4. Analisis 2 (Spark SQL): Top 10 zona penjemputan dengan pendapatan tertinggi
bersih.createOrReplaceTempView("trips")
zones.createOrReplaceTempView("zones")

zona_teratas = spark.sql(
    """
    SELECT
        z.Borough,
        z.Zone,
        COUNT(*) AS jumlah_perjalanan,
        ROUND(SUM(t.total_amount), 2) AS total_pendapatan,
        ROUND(AVG(t.total_amount), 2) AS rata_rata_tarif
    FROM trips t
    JOIN zones z ON t.PULocationID = z.LocationID
    GROUP BY z.Borough, z.Zone
    ORDER BY total_pendapatan DESC
    LIMIT 10
    """
)
zona_teratas.show(truncate=False)
zona_teratas.write.mode("overwrite").parquet(f"{HDFS}/output/zona_teratas")
zona_teratas.coalesce(1).write.mode("overwrite").option("header", True).csv(
    f"{HDFS}/output/zona_teratas_csv"
)

# 5. Analisis 3 (DataFrame API): Distribusi metode pembayaran & rata-rata tip
pembayaran = (
    bersih.withColumn(
        "metode_pembayaran",
        F.when(F.col("payment_type") == 1, "Credit Card")
        .when(F.col("payment_type") == 2, "Cash")
        .when(F.col("payment_type") == 3, "No Charge")
        .when(F.col("payment_type") == 4, "Dispute")
        .otherwise("Other"),
    )
    .groupBy("metode_pembayaran")
    .agg(
        F.count("*").alias("jumlah_transaksi"),
        F.round(F.sum("total_amount"), 2).alias("total_pendapatan"),
        F.round(F.avg("tip_amount"), 2).alias("rata_rata_tip"),
    )
    .orderBy(F.desc("jumlah_transaksi"))
)
pembayaran.show(truncate=False)
pembayaran.write.mode("overwrite").parquet(f"{HDFS}/output/metode_pembayaran")
pembayaran.coalesce(1).write.mode("overwrite").option("header", True).csv(
    f"{HDFS}/output/metode_pembayaran_csv"
)

spark.stop()
