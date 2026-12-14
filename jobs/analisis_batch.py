from pyspark.sql import SparkSession, functions as F

HDFS = "hdfs://namenode:8020/user/hadoop"
spark = SparkSession.builder.appName("UAS-Analisis-Batch").getOrCreate()

# 1. Membaca data mentah dari HDFS (ganti nama_file_dataset.csv sesuai dataset Anda)
df = (
    spark.read.option("header", True)
    .option("inferSchema", True)
    .csv(f"{HDFS}/raw/nama_file_dataset.csv")
)
df.printSchema()
print("Jumlah baris:", df.count())

# 2. Pembersihan data (sesuaikan nama kolom)
bersih = (
    df.dropDuplicates()
    .dropna(subset=["kolom_waktu", "kolom_kategori", "kolom_nilai"])
    .withColumn("tanggal", F.to_date("kolom_waktu"))
    .filter(F.col("kolom_nilai") > 0)
)
bersih.write.mode("overwrite").parquet(f"{HDFS}/clean/data_bersih")

# 3. Agregasi dengan DataFrame API
harian = bersih.groupBy("tanggal", "kolom_kategori").agg(
    F.count("*").alias("jumlah"),
    F.sum("kolom_nilai").alias("total"),
    F.avg("kolom_nilai").alias("rata_rata"),
)
harian.write.mode("overwrite").parquet(f"{HDFS}/output/ringkasan_harian")

# 4. Analisis dengan Spark SQL
bersih.createOrReplaceTempView("data")
teratas = spark.sql(
    """
    SELECT kolom_kategori, SUM(kolom_nilai) AS total
    FROM data
    GROUP BY kolom_kategori
    ORDER BY total DESC
    LIMIT 10
    """
)
teratas.show(truncate=False)

# 5. Ekspor hasil kecil ke CSV untuk visualisasi
teratas.coalesce(1).write.mode("overwrite").option("header", True).csv(
    f"{HDFS}/output/kategori_teratas"
)

spark.stop()
