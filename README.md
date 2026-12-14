# Proyek UAS Analisis Big Data: Docker, Hadoop, Spark, Kafka, & Cassandra

Pipeline big data end-to-end (jalur wajib batch + jalur lanjutan streaming) menggunakan Docker Compose. Mendukung arsitektur `amd64` (laptop/PC) maupun `arm64` (Raspberry Pi 16 GB).

## Struktur Folder
```text
proyek-uas/
├── docker-compose.yml       # Definisi klaster Hadoop, Spark, Kafka, Cassandra
├── config                   # Konfigurasi Hadoop (HDFS & YARN)
├── data/                    # Dataset mentah (file besar di-ignore oleh Git)
│   └── sample_events.jsonl  # Contoh event untuk uji coba Kafka
└── jobs/
    ├── analisis_batch.py    # Skrip PySpark jalur batch
    └── streaming.py         # Skrip Spark Structured Streaming -> Cassandra
```

## Persiapan Khusus Raspberry Pi (16 GB)
1. Pastikan OS 64-bit (`uname -m` menghasilkan `aarch64`).
2. Jika memakai **Raspberry Pi 5** dengan Raspberry Pi OS, tambahkan `kernel=kernel8.img` di `/boot/firmware/config.txt` lalu reboot agar memory page size menjadi **4 KB** (mencegah error jemalloc pada Cassandra).
3. Karena image resmi `apache/hadoop:3.4.2` hanya tersedia untuk `amd64`, instal `qemu-user-static` di Raspberry Pi:
   ```bash
   sudo apt-get update && sudo apt-get install -y qemu-user-static
   ```
4. Jalankan klaster di Raspberry Pi menggunakan override `docker-compose.rpi.yml`:
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.rpi.yml up -d
   ```
5. Disarankan menggunakan SSD (NVMe/USB 3.0) dan pendingin aktif.

## Cara Menjalankan

### 1. Jalankan Klaster
```bash
docker compose up -d
docker compose ps
```
Web UI:
- HDFS NameNode: `http://localhost:9870` (atau ganti `localhost` dengan IP Raspberry Pi)
- YARN ResourceManager: `http://localhost:8088`
- Spark Master: `http://localhost:8080`

### 2. Uji MapReduce & Muat Dataset ke HDFS
```bash
docker compose exec resourcemanager yarn jar /opt/hadoop/share/hadoop/mapreduce/hadoop-mapreduce-examples-3.4.2.jar pi 10 15

docker compose exec namenode hdfs dfs -mkdir -p /user/hadoop/raw
docker compose exec namenode hdfs dfs -put /data/nama_file_dataset.csv /user/hadoop/raw/
docker compose exec namenode hdfs dfs -ls -h /user/hadoop/raw
```

### 3. Jalankan Job Spark Batch
```bash
docker compose exec spark-master /opt/spark/bin/spark-submit \
  --master spark://spark-master:7077 --executor-memory 1g \
  /opt/jobs/analisis_batch.py
```
Ambil hasil ekspor CSV ke folder `data/`:
```bash
docker compose exec namenode hdfs dfs -get /user/hadoop/output/kategori_teratas /data/
```

### 4. Jalankan Jalur Lanjutan (Kafka + Cassandra)
*(Opsional: hentikan YARN sementara dengan `docker compose stop resourcemanager nodemanager` untuk menghemat RAM.)*

1. Buat topic Kafka & tunggu Cassandra siap (`nodetool status` menampilkan `UN`):
   ```bash
   docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --create --topic transaksi \
     --bootstrap-server kafka:9092 --partitions 3 --replication-factor 1

   docker compose exec cassandra nodetool status
   ```
2. Buat keyspace & tabel di Cassandra (`docker compose exec cassandra cqlsh`):
   ```sql
   CREATE KEYSPACE uas WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};
   CREATE TABLE uas.ringkasan_per_menit (
     kategori text,
     waktu_mulai timestamp,
     jumlah bigint,
     total double,
     PRIMARY KEY ((kategori), waktu_mulai)
   );
   ```
3. Jalankan job streaming:
   ```bash
   docker compose exec spark-master /opt/spark/bin/spark-submit \
     --master spark://spark-master:7077 --total-executor-cores 1 \
     --conf spark.jars.ivy=/tmp/.ivy2 \
     --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.9,com.datastax.spark:spark-cassandra-connector_2.12:3.5.1 \
     /opt/jobs/streaming.py
   ```
4. Kirim event uji coba di terminal lain dan cek hasil di `cqlsh`:
   ```bash
   docker compose exec -T kafka /opt/kafka/bin/kafka-console-producer.sh \
     --bootstrap-server kafka:9092 --topic transaksi < data/sample_events.jsonl
   ```
   Lalu di `cqlsh`:
   ```sql
   SELECT * FROM uas.ringkasan_per_menit LIMIT 20;
   ```
