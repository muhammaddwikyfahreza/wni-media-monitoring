# Tahap 2: Pipeline Berita Harian dengan Airflow (Desain)

Tanggal: 2026-12-24. Lanjutan dari `2026-12-22-wni-media-monitoring-design.md` (Tahap 1).

## 1. Maksud

Tahap 2 adalah proyek kecil untuk lamaran **Data Engineer Intern DANA** (`career-ops/reports/008`). Form lamaran DANA punya pertanyaan wajib: "Are you familiar with the usage of Apache Airflow?". Laporan evaluasi DANA juga mencatat gap Linux, Git, dan monitoring pipeline. Proyek ini harus benar-benar dijalankan kandidat, supaya jawaban "Yes" jujur dan proyeknya bisa masuk `cv.md` lewat mode `add`.

Isinya: fungsi di `pipeline/` dari Tahap 1 dibungkus DAG Airflow yang jalan tiap hari. Alurnya: ambil berita Google News, bersihkan, beri klaster topik, cek kualitas data, lalu muat ke MySQL.

## 2. Sasaran, bukan sasaran, anti-sasaran

**Sasaran**
- DAG `wni_news_daily` jalan sukses di Airflow, di Ubuntu WSL, minimal sekali lewat trigger manual dan sekali lewat jadwal.
- Data artikel masuk ke MySQL tanpa duplikat walaupun DAG dijalankan berulang (idempoten).
- Cek kualitas data yang menghentikan load kalau data rusak, plus tabel log tiap run. Ini bukti "monitoring pipeline".
- Panduan setup (`docs/AIRFLOW.md`) yang bisa diikuti ulang dari Ubuntu kosong, dan catatan belajar konsep Airflow untuk wawancara.

**Bukan sasaran**
- Komentar YouTube. Butuh API key di WSL, sedangkan key sekarang hanya ada di Colab Secrets.
- IndoBERT di DAG harian, karena terlalu berat untuk CPU laptop.
- Docker, cloud, notifikasi email/Telegram.
- Menghubungkan Looker Studio ke MySQL. Dashboard tetap dari Google Sheets Tahap 1.

**Anti-sasaran** (gagal walaupun kodenya jalan)
- Kandidat tidak bisa menjelaskan DAG, task, scheduler, retry, idempotensi, dan Connection.
- Password MySQL masuk git.
- Pipeline Tahap 1 (Colab) atau tes yang ada jadi rusak.
- CV mengklaim lebih dari yang benar-benar dijalankan.

## 3. Batasan

- Windows 10 + WSL2 `Ubuntu-22.04` (sudah ada). Docker tidak dipakai. RAM 15 GB.
- Python 3.12 lewat `uv` di virtualenv terpisah (Airflow 3.4.1 butuh Python ≥3.11; bawaan Ubuntu 22.04 hanya 3.10). Python 3.15 di Windows tidak dipakai.
- MySQL 8.0.46 sudah terpasang di WSL (sisa proyek EPrints), jadi tidak perlu dipasang ulang.
- Airflow hanya jalan saat WSL dan `airflow standalone` hidup. Jadwal harian jalan kalau laptop menyala.
- Perintah `sudo` (apt, MySQL) dijalankan kandidat sendiri di terminal Ubuntu, karena butuh password.
- Google News RSS memberi sekitar 100 item terbaru per kata kunci, jadi tiap run mengambil berita terbaru, bukan seluruh arsip.

## 4. Pendekatan yang dipertimbangkan

1. **Airflow langsung di Ubuntu WSL** (pip + virtualenv, MySQL lewat apt, `airflow standalone`). **Dipilih kandidat.** Paling ringan, semua langkah Linux murni, dan tiap langkah bisa dijelaskan.
2. Docker Engine di WSL + `docker-compose.yaml` resmi Airflow. Dapat kata kunci Docker, tapi ada 5–6 container (sekitar 4 GB) dan satu lapisan lagi untuk di-debug. JD DANA tidak meminta Docker.
3. Docker Desktop di Windows. Sama dengan nomor 2 tapi lebih berat dipasang (admin, restart).

## 5. Yang sudah diputuskan

**Kandidat yang memutuskan:** data lanjutan proyek WNI (berita Google News saja), Airflow langsung di Ubuntu WSL, YouTube dan IndoBERT di luar cakupan.

**Keputusan Claude** (boleh dikoreksi):
- **Repo yang sama** (`wni-media-monitoring`), supaya DAG memakai ulang `pipeline/` dan ceritanya satu proyek dua tahap. File baru:
  - `dags/wni_news_daily.py`
  - `pipeline/quality.py`
  - `pipeline/load_mysql.py`
  - `requirements-airflow.txt`
  - `docs/AIRFLOW.md`
  - tes di `tests/`
- **Lokasi di WSL:**
  - virtualenv `~/venvs/airflow`
  - `AIRFLOW_HOME=~/airflow`
  - `dags_folder` menunjuk ke folder `dags/` repo lewat `/mnt/c/...`, dan repo dimasukkan ke `PYTHONPATH` supaya `import pipeline` jalan.
- **Versi Airflow:** 3.4.1 (rilis stabil terbaru per 25 Des 2026), dipasang dengan constraints file resmi untuk Python 3.12.
- **DAG `wni_news_daily`** (TaskFlow API):
  - Jadwal harian pukul 07.00 WIB, `catchup=False`, `retries=2`, `retry_delay=5 menit`.
  - Task: `crawl` → `clean` → `cluster` → `quality_check` → `load` → `log_run`.
  - Data antar-task lewat file CSV di `data/airflow/{tanggal run}/`, bukan XCom, karena DataFrame tidak cocok untuk XCom. XCom hanya membawa jumlah baris.
- **Cek kualitas** (`quality.py`, fungsi murni yang mengembalikan daftar pelanggaran):
  - **Gagal, dan load dihentikan:** 0 artikel; `url` atau `title` kosong; `url` duplikat; `published_at` di luar `[DATE_FROM, tanggal run + 1]`; `media` kosong.
  - **Peringatan, hanya dicatat:** lebih dari 50% artikel tanpa teks.
- **MySQL 8** yang sudah ada di WSL. Database `wni_monitoring` memakai user khusus `wni_etl` dengan hak hanya ke database itu. Kredensial disimpan sebagai **Airflow Connection `mysql_wni`**, bukan di kode atau git. Akses lewat `pymysql`. Tabel:
  - `articles`: `url` sebagai kunci unik, `title`, `media`, `published_at`, `text`, `first_seen`.
  - `article_clusters`: `url`, `klaster`, dengan kunci unik gabungan.
  - `pipeline_runs`: `run_id`, `run_date`, jumlah per tahap, artikel baru, hasil cek, `status`.
  - Load pakai `INSERT IGNORE`, jadi run ulang tidak membuat duplikat.
- **Tes:**
  - pytest untuk `quality.py` dan fungsi pembentuk baris/SQL di `load_mysql.py`, jalan di Windows seperti tes lama.
  - Tes import DAG (DagBag tanpa error) hanya di venv WSL.
  - Tes lama harus tetap hijau.
- **Belajar:** kode ditulis lengkap oleh Claude lalu dipelajari kandidat, sama seperti Tahap 1. Ditambah bagian "Airflow" di `CATATAN_BELAJAR.md` berisi tanya-jawab konsep untuk wawancara.

## 6. Diserahkan ke pembangun

- Isi persis `docs/AIRFLOW.md` dan urutan perintah setup.
- Pemetaan kolom CSV Tahap 1 ke tabel MySQL, dan tipe kolomnya.
- Penamaan task dan pesan log.
- Cara menyalin `dags/` kalau symlink ke `/mnt/c` bermasalah. Pilih yang paling sederhana dan catat di `AIRFLOW.md`.
