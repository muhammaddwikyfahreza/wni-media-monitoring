# Tahap 2: Menjalankan Pipeline Harian dengan Airflow (WSL)

DAG `wni_news_daily` mengambil berita Google News soal WNI tentara bayaran Rusia setiap hari pukul 07.00 WIB. Alurnya: membersihkan data, memberi klaster topik, mengecek kualitas, lalu memuat hasilnya ke MySQL.

```
crawl -> clean -> cluster -> quality_check -> load -> log_run
```

| Task | Isi |
|---|---|
| `crawl` | Google News RSS per kata kunci (`pipeline/crawl_news.py`), simpan `raw.csv` |
| `clean` | buang duplikat dan artikel tidak relevan (`pipeline/clean.py`), simpan `clean.csv` |
| `cluster` | klaster topik per kata kunci (`pipeline/cluster.py`), simpan `clusters.csv` |
| `quality_check` | `pipeline/quality.py`; data rusak = gagal langsung tanpa retry |
| `load` | `INSERT IGNORE` ke MySQL (`pipeline/load_mysql.py`); run ulang tidak membuat duplikat |
| `log_run` | selalu jalan (`trigger_rule="all_done"`), mencatat hasil ke tabel `pipeline_runs`; ikut gagal kalau MySQL mati |

File antar-task ada di `data/airflow/<run_id>/` (tidak masuk git). XCom hanya membawa angka.

## Prasyarat

- Windows 10 dengan WSL2 `Ubuntu-22.04`.
- MySQL 8 di Ubuntu (`sudo apt install mysql-server` kalau belum ada).
- Repo ini di `C:\Users\Administrator\Documents\wni-media-monitoring` (di WSL: `/mnt/c/Users/Administrator/Documents/wni-media-monitoring`).

## Setup (sekali saja)

**1. Python 3.12 dan Airflow 3.4.1.** Airflow 3.4.1 butuh Python ≥3.11, sedangkan bawaan Ubuntu 22.04 adalah 3.10, jadi Python dipasang lewat `uv` (tanpa sudo):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv venv --python 3.12 ~/venvs/airflow && source ~/venvs/airflow/bin/activate
C=https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.12.txt
uv pip install "apache-airflow==3.4.1" --constraint $C
uv pip install -r /mnt/c/Users/Administrator/Documents/wni-media-monitoring/requirements-airflow.txt --constraint $C
```

**2. Variabel lingkungan.** Simpan sebagai `~/airflow-env.sh`:

```bash
export AIRFLOW_HOME=~/airflow
export AIRFLOW__CORE__DAGS_FOLDER=/mnt/c/Users/Administrator/Documents/wni-media-monitoring/dags
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export PYTHONPATH=/mnt/c/Users/Administrator/Documents/wni-media-monitoring
source ~/venvs/airflow/bin/activate
```

`DAGS_FOLDER` menunjuk langsung ke folder `dags/` di repo (tanpa symlink), dan `PYTHONPATH` membuat `import pipeline` jalan.

**3. Database metadata Airflow dan DAG.**

```bash
source ~/airflow-env.sh
airflow db migrate
airflow dags reserialize
airflow dags unpause wni_news_daily   # DAG baru selalu dalam keadaan pause
```

**4. Database MySQL.** User `wni_etl` hanya punya hak ke database `wni_monitoring`:

```bash
read -s -p "Password MySQL baru: " P; echo   # tidak tampil di layar dan tidak masuk ~/.bash_history
sudo service mysql start
sudo mysql -e "CREATE DATABASE IF NOT EXISTS wni_monitoring CHARACTER SET utf8mb4; CREATE USER IF NOT EXISTS 'wni_etl'@'localhost' IDENTIFIED BY '$P'; GRANT ALL ON wni_monitoring.* TO 'wni_etl'@'localhost';"
```

Tabel dibuat otomatis oleh task `load` (`CREATE TABLE IF NOT EXISTS`).

**5. Airflow Connection.** Password disimpan di Airflow, bukan di kode atau git:

```bash
airflow connections add mysql_wni --conn-type mysql --conn-host localhost --conn-login wni_etl --conn-password "$P" --conn-schema wni_monitoring --conn-port 3306
unset P
```

Jalankan langkah 4 dan 5 di terminal yang sama, supaya `$P` masih ada.

## Menjalankan

```bash
source ~/airflow-env.sh
airflow standalone
```

- UI ada di http://localhost:8080. Login `admin`; passwordnya ada di `~/airflow/simple_auth_manager_passwords.json.generated`.
- Jadwal hanya jalan selama terminal ini terbuka, laptop menyala, dan WSL tidak dimatikan.
- Untuk menjalankan manual tanpa menunggu jadwal: `airflow dags trigger wni_news_daily`, atau tombol Trigger di UI.
- Satu run makan waktu beberapa menit, sebagian besar untuk mencoba mengambil teks artikel (yang hampir selalu gagal, lihat di bawah).

## Cek hasil

```sql
SELECT COUNT(*) FROM articles;
SELECT klaster, COUNT(*) FROM article_clusters GROUP BY klaster;
SELECT run_id, status, crawled, after_clean, inserted, warnings FROM pipeline_runs ORDER BY logged_at DESC;
```

## Hasil run nyata (25 Des 2026)

| Run | Status | Diambil | Setelah dibersihkan | Artikel baru |
|---|---|---|---|---|
| `manual__run2` | success | 284 | 252 | 252 |
| `manual__run3` (run ulang) | success | 284 | 252 | 1 |
| `scheduled__2026-12-25T00:00:00+00:00` (terjadwal 07.00 WIB) | success | 286 | 253 | 5 |

Run ulang hanya menambah 1 artikel, yaitu berita yang baru muncul. Setelah dua run, isinya 253 artikel dan 327 baris klaster.

Run terjadwal pertama mulai pukul 07.00 WIB (00.00 UTC) dan selesai sekitar 2,7 menit kemudian. Run ini menambah 5 artikel baru, jadi total menjadi 258 artikel dan 332 baris klaster.

`run1` adalah run percobaan saat skema masih salah (lihat troubleshooting) dan datanya sudah direset.

Semua run mencatat peringatan `N dari N artikel tanpa teks`. Ini keterbatasan yang sama dengan Tahap 1: link Google News berupa pengalihan, jadi teks penuh tidak terambil. Peringatan ini memang dirancang tidak menghentikan run.

## Uji kegagalan: MySQL mati (25 Des 2026)

MySQL dimatikan dengan `sudo service mysql stop`, lalu DAG dijalankan manual (`manual__run4`).

| Task | Hasil |
|---|---|
| crawl, clean, cluster, quality_check | success (tidak butuh MySQL) |
| load | failed setelah 3 percobaan (1 + 2 retry, jeda 5 menit) |
| log_run | jalan karena `all_done`, tapi failed setelah 3 percobaan |

Error di kedua task: `Can't connect to MySQL server on 'localhost' ([Errno 111] Connection refused)`. Run berstatus `failed` dan makan waktu sekitar 27 menit, sebagian besar untuk jeda retry. Isi `articles` tidak berubah (tetap 258) dan tidak ada data setengah jadi.

Keterbatasan: run ini tidak tercatat di `pipeline_runs`, karena tabel log berada di MySQL yang sama. Untuk kegagalan jenis ini, sumber catatannya adalah status run dan log task di Airflow. Setelah uji, MySQL dinyalakan lagi dengan `sudo service mysql start`.

## Troubleshooting

- **`1071 Specified key was too long`.** URL Google News bisa lebih dari 680 karakter, dan kunci utf8mb4 dibatasi 3072 byte. Karena itu tabel memakai kunci `url_hash` (SHA-256 dari URL).
- **`wsl: Failed to start the systemd user session`.** Aman diabaikan.
- **Port 8080 sudah terpakai.** Hentikan proses lain, atau jalankan dengan `AIRFLOW__API__PORT=8081 airflow standalone`.
- **`airflow dags list` kosong.** Jalankan `airflow dags reserialize`, lalu cek `airflow dags list-import-errors`.
- **Kode di `pipeline/` diubah.** Task berikutnya, termasuk retry, langsung memakai kode baru, karena Airflow membaca repo di `/mnt/c` saat task jalan.
- **Folder `/mnt/c` lambat dibaca.** DAG-nya kecil, jadi ini masih wajar. Kalau parsing terasa lambat, salin folder `dags/` ke `~/airflow/dags`.

- **Skema tabel diubah.** `CREATE TABLE IF NOT EXISTS` tidak mengubah tabel yang sudah ada. Pada database uji, hapus tabelnya (`DROP TABLE article_clusters, pipeline_runs, articles`) lalu jalankan DAG lagi.

## Status verifikasi

- Sudah terbukti di run nyata: run manual sukses, run ulang tidak membuat duplikat, run terjadwal pukul 07.00 WIB sukses, dan run gagal saat MySQL mati ditangani dengan retry lalu status `failed` (semua 25 Des 2026).
- Pencatatan kegagalan cek kualitas ke `pipeline_runs` baru dibuktikan lewat tes (`tests/test_dag.py`), belum lewat run nyata.

## Tes

- **Windows:** `pytest -q`. Tes DAG di-skip karena Airflow tidak ada.
- **WSL:** `source ~/airflow-env.sh && cd /mnt/c/Users/Administrator/Documents/wni-media-monitoring && PYTHONPATH=. pytest tests/test_dag.py tests/test_quality.py tests/test_load_mysql.py`
