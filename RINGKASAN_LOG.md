# Ringkasan Log Eksekusi & Verifikasi Klaster (Raspberry Pi 16 GB)

Dokumen ini merangkum hasil eksekusi nyata seluruh pipeline Big Data (jalur wajib & jalur lanjutan) pada **Raspberry Pi 16 GB (`aarch64`)** pada tanggal **14 Desember 2026**.

## 1. Spesifikasi Lingkungan Pengujian
- **Perangkat**: Raspberry Pi (`aarch64`, Debian GNU/Linux 6.12)
- **Page Size**: `4096` bytes (4 KB — kompatibel dengan Cassandra / `jemalloc`)
- **RAM & Swap**: 15 GiB RAM + 11 GiB Swap
- **Penyimpanan**: NVMe SSD (`/dev/nvme0n1p2`, 66 GB tersedia)
- **Container Runtime**: Docker `20.10.24` & `docker-compose 1.29.2`

## 2. Kendala & Solusi (ARM64)
- **Kendala**: Image resmi `apache/hadoop:3.4.2` di Docker Hub hanya tersedia untuk arsitektur `linux/amd64` sehingga sempat gagal (`exec format error`, lalu `sudo: effective uid is not 0` saat dijalankan via QEMU).
- **Solusi**:
  1. Menginstal `qemu-user-static` di Raspberry Pi.
  2. Menambahkan override `docker-compose.rpi.yml` (`user: root` untuk 4 service Hadoop) tanpa mengubah `docker-compose.yml` utama agar tetap portabel di laptop `amd64`.
  3. Mengatur izin HDFS `/user/hadoop` agar `spark-master` (`HADOOP_USER_NAME: hadoop`) dapat menulis hasil Parquet/CSV.

## 3. Ringkasan Waktu Eksekusi

| Tahap | Waktu Mulai – Selesai (WIB) | Durasi | Catatan |
|---|---|---|---|
| Pull 4 image Docker & `docker-compose up -d` | `18:56:09` – `19:03:55` | ~7 menit 46 detik | `hadoop:3.4.2`, `spark:3.5.9-python3`, `kafka:latest`, `cassandra:5.0` |
| MapReduce `pi 2 5` & `wordcount` (YARN) | `20:04:24` – `20:15:08` | ~10 menit 44 detik | Berjalan melalui emulasi QEMU `x86_64` |
| Spark Batch (`analisis_batch.py`) | `20:23:50` – `20:26:19` | ~2,5 menit | Native ARM64 (~2,96 juta baris Parquet) |
| Generate & kirim 100.000 event ke Kafka | `20:28:49` – `20:31:06` | ~2 menit 17 detik | `kafka-console-producer.sh` hanya ~34 detik |
| Spark Streaming → Cassandra | `20:31:12` – `20:34:27` | ~3 menit | ~2 menit unduh Maven jars, ~1 menit proses & tulis |

## 4. Hasil Verifikasi Setiap Komponen

### A. Infrastruktur & HDFS
- Seluruh 8 container berstatus `Up` (`namenode`, `datanode`, `resourcemanager`, `nodemanager`, `spark-master`, `spark-worker`, `kafka`, `cassandra`).
- HDFS `Live datanodes (1)` dengan kapasitas `178.05 GB`.
- Pemakaian RAM saat seluruh klaster aktif: `4.6 GiB` dari `15 GiB` (`10 GiB` tersedia).

### B. MapReduce (YARN)
- `pi 2 5` (`job_1797252921488_0001`): selesai sukses (`Estimated value of Pi is 3.60000000000000000000`).
- `wordcount` pada `/user/hadoop/raw/taxi_zone_lookup.csv` (`job_1797252921488_0002`): selesai sukses (`Map input records=266`, `Reduce output records=425`, tersimpan di `/user/hadoop/output/mr_wordcount`).

### C. Spark Batch (`jobs/analisis_batch.py`)
- **Dataset**: NYC TLC Yellow Taxi Trip Data Januari 2024 (`yellow_tripdata_2024-01.parquet`, 47,6 MB) + `taxi_zone_lookup.csv` (12,0 KB).
- **Output HDFS Parquet**: `/user/hadoop/clean/data_bersih`, `/user/hadoop/output/ringkasan_harian`, `/user/hadoop/output/zona_teratas`, `/user/hadoop/output/metode_pembayaran`.
- **Ringkasan Temuan**:
  - **Tren Harian**: Puncak perjalanan pada 27 Jan 2024 (`102.260` trip), terendah pada 7 Jan 2024 (`62.408` trip), pendapatan harian tertinggi pada 25 Jan 2024 (`$2.828.993,99`).
  - **Top 3 Zona Penjemputan (Spark SQL)**: `JFK Airport` (`136.959` trip, `$11.078.523,20`), `LaGuardia Airport` (`86.561` trip, `$5.746.376,71`), `Midtown Center` (`134.965` trip, `$3.234.939,54`).
  - **Metode Pembayaran**: `Credit Card` (`2.273.570` transaksi, rata-rata tip `$4,16`), `Cash` (`417.806` transaksi, tip `$0,00`), `Dispute` (`22.607`), `No Charge` (`9.805`).

### D. Jalur Lanjutan (Kafka + Spark Structured Streaming + Cassandra)
- **Kafka**: Topic `transaksi` (3 partisi) menerima **100.000 event JSON Lines** (`data/events_100k.jsonl`) dari `jobs/generate_events.py`.
- **Cassandra**: Node berstatus `UN`. Tabel `uas.ringkasan_per_menit` terisi **`24.368` baris** hasil agregasi per jendela waktu 1 menit.
