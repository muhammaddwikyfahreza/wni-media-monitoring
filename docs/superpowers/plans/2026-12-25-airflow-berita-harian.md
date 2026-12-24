# Tahap 2: Pipeline Berita Harian dengan Airflow (Rencana Kerja)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** DAG Airflow `wni_news_daily` yang tiap hari mengambil berita Google News soal WNI tentara bayaran Rusia, membersihkan, memberi klaster, mengecek kualitas, lalu memuatnya ke MySQL tanpa duplikat.

**Architecture:**
- Logika baru ditulis sebagai fungsi murni yang dites di Windows: `pipeline/quality.py` dan `pipeline/load_mysql.py`.
- DAG di `dags/` hanya merangkai fungsi Tahap 1 (`crawl_news.main`, `clean.clean_articles`, `cluster.explode_clusters`) dengan fungsi baru. Antar-task, data dioper lewat CSV per run; XCom hanya membawa angka.
- Airflow dan MySQL berjalan di Ubuntu WSL dan membaca repo lewat `/mnt/c`.

**Tech Stack:**
- Apache Airflow 3.4.1 dengan constraints `constraints-3.4.1/constraints-3.12.txt`.
- Python 3.12, lewat `uv` di WSL. Python 3.10 bawaan Ubuntu tidak cukup, karena Airflow 3.4.1 butuh ≥3.11.
- MySQL 8.0.46, sudah terpasang di WSL.
- PyMySQL, pandas, feedparser, trafilatura, pytest.

**Spec:** `docs/superpowers/specs/2026-12-24-airflow-berita-harian-design.md`

## Global Constraints

- **Platform:**
  - WSL2 distro `Ubuntu-22.04`, user `dwiky`.
  - Repo di WSL: `/mnt/c/Users/Administrator/Documents/wni-media-monitoring`.
  - Docker tidak dipakai.
- **Lokasi Airflow:** virtualenv `~/venvs/airflow`, `AIRFLOW_HOME=~/airflow`.
- **DAG `wni_news_daily`:**
  - jadwal `0 7 * * *` zona `Asia/Jakarta`
  - `catchup=False`, `retries=2`, `retry_delay=5 menit`
- **Urutan task:** `crawl` → `clean` → `cluster` → `quality_check` → `load` → `log_run`.
- **File antar-task:** `data/airflow/<run_id yang disanitasi>/`. Folder `data/` sudah gitignored.
- **MySQL:**
  - database `wni_monitoring`
  - user `wni_etl`, dengan hak hanya ke database itu
  - Airflow Connection `mysql_wni`
  - charset `utf8mb4`
- **Kredensial:** tidak boleh ada di kode, git, atau log.
- **Load:** `INSERT IGNORE`, jadi run ulang tidak membuat duplikat.
- **Tahap 1 tetap utuh:**
  - Tes lama (`pytest` di Windows) tetap hijau.
  - `requirements.txt` dan `run_all.ipynb` tidak diubah.
- **Gaya repo:** komentar dan docstring berbahasa Indonesia, pesan commit `feat:`/`docs:`/`test:` berbahasa Indonesia.
- **Branch:** kerjakan di `tahap2-airflow`. Merge ke `main` dan push hanya kalau kandidat meminta.

## Review Focus

1. **Google News kosong atau jaringan putus:** `crawl` gagal setelah 2 retry, dan `log_run` tetap mencatat baris `status='failed'`. Dites di Task 3 lewat `trigger_rule`.
2. **DAG dijalankan dua kali di hari yang sama:** jumlah baris `articles` tidak bertambah dua kali lipat. Dites di Task 2 (`INSERT IGNORE` + kunci unik).
3. **`text` kosong (NaN) dari pandas:** harus dikirim ke MySQL sebagai `NULL`, bukan string `'nan'` atau error PyMySQL. Dites di Task 2.
4. **Trigger manual di Airflow 3 punya `logical_date` None:** DAG tidak boleh bergantung pada `ds`. Tanggal run diambil dari jam Asia/Jakarta saat `crawl`. Dites di Task 3 (DAG tidak memakai `ds`/`logical_date`).
5. **MySQL mati atau Connection salah:** `load` gagal dengan pesan jelas tanpa membocorkan password, dan `log_run` mencatat `failed` kalau MySQL hidup lagi. Dicek manual di Task 4.

---

### Task 1: Cek kualitas data

**Files:**
- Create: `pipeline/quality.py`
- Test: `tests/test_quality.py`

**Interfaces:**
- Consumes: DataFrame artikel hasil `clean.clean_articles`, berkolom `title, media, published_at, url, text, text_norm`.
- Produces:
  - `check_articles(df: pd.DataFrame, run_date: str, date_from: str) -> tuple[list[str], list[str]]`
  - Mengembalikan `(errors, warnings)`. `errors` tidak kosong berarti load harus dihentikan.

- [ ] **Step 1: Tulis tes yang gagal** di `tests/test_quality.py`. Buat DataFrame contoh dua artikel valid dengan `published_at` `"2026-12-20"`, panggil `run_date="2026-12-25"` dan `date_from="2026-11-01"`, lalu:

```python
def test_data_valid_tidak_ada_error(): errors, warnings = check_articles(df_ok, "2026-12-25", "2026-11-01"); assert errors == [] and warnings == []
def test_kosong_error(): assert check_articles(df_ok.iloc[0:0], ...)[0] == ["0 artikel"]
def test_url_kosong_error(): df.loc[0, "url"] = ""            -> any("url kosong" in e for e in errors)
def test_title_kosong_error(): df.loc[0, "title"] = None      -> any("title kosong" in e ...)
def test_media_kosong_error(): df.loc[0, "media"] = ""        -> any("media kosong" in e ...)
def test_url_duplikat_error(): df.loc[1, "url"] = df.loc[0, "url"] -> any("url duplikat" in e ...)
def test_tanggal_sebelum_date_from_error(): published_at="2026-10-31" -> any("di luar rentang" in e ...)
def test_tanggal_besok_masih_boleh(): published_at="2026-12-26" -> errors == []   # zona waktu RSS
def test_tanggal_lusa_error(): published_at="2026-12-27" -> any("di luar rentang" in e ...)
def test_teks_hilang_lebih_dari_separuh_warning(): kedua text=NaN -> errors == [] and any("tanpa teks" in w for w in warnings)
```

- [ ] **Step 2: Jalankan tes, pastikan gagal.** Run: `pytest tests/test_quality.py -v`. Expected: FAIL `ModuleNotFoundError: pipeline.quality`.
- [ ] **Step 3: Implementasi `check_articles`.**
  - Setiap pesan error menyebut jumlah baris, contoh `"2 baris url kosong"`.
  - String kosong dan NaN sama-sama dihitung kosong.
  - Batas atas tanggal adalah `run_date + 1 hari`.
  - Warning muncul kalau lebih dari 50% `text` kosong.
- [ ] **Step 4: Jalankan tes, pastikan lolos.** Run: `pytest -q`. Expected: semua tes lolos, termasuk tes lama.
- [ ] **Step 5: Commit.** `git checkout -b tahap2-airflow`, lalu `git add pipeline/quality.py tests/test_quality.py`, lalu `git commit -m "feat: cek kualitas artikel sebelum load"`.

### Task 2: Load ke MySQL

**Files:**
- Create: `pipeline/load_mysql.py`
- Test: `tests/test_load_mysql.py`

**Interfaces:**
- Consumes: DataFrame artikel (Task 1), DataFrame hasil `cluster.explode_clusters` (kolom `url, klaster`).
- Produces:
  - `SCHEMA_SQL: list[str]`: tiga `CREATE TABLE IF NOT EXISTS`.
  - `article_rows(df, first_seen: str) -> list[tuple]`: urutan kolom `(url, title, media, published_at, text, first_seen)`, NaN jadi `None`.
  - `cluster_rows(df) -> list[tuple]`: `(url, klaster)`, unik.
  - `ensure_schema(conn) -> None`
  - `load(conn, articles: pd.DataFrame, clusters: pd.DataFrame, first_seen: str) -> int`: jumlah artikel **baru**; commit sekali di akhir.
  - `log_run(conn, row: dict) -> None`: kunci `row` sama dengan kolom `pipeline_runs`.
  - `conn` adalah objek mirip PyMySQL (`cursor()`, `commit()`). Modul ini tidak membuat koneksi sendiri.
- **Skema:**
  - `articles`: `url VARCHAR(768) PRIMARY KEY`, `title TEXT`, `media VARCHAR(255)`, `published_at DATE`, `text MEDIUMTEXT NULL`, `first_seen DATE`.
  - `article_clusters`: `url VARCHAR(768)`, `klaster VARCHAR(64)`, `PRIMARY KEY(url, klaster)`.
  - `pipeline_runs`: `run_id VARCHAR(250) PRIMARY KEY`, `run_date DATE`, `crawled INT`, `after_clean INT`, `inserted INT NULL`, `errors TEXT NULL`, `warnings TEXT NULL`, `status VARCHAR(16)`, `logged_at DATETIME DEFAULT CURRENT_TIMESTAMP`.
  - Semua tabel memakai `ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`.
  - `log_run` memakai `REPLACE INTO`, supaya run yang di-retry menimpa baris lamanya.

- [ ] **Step 1: Tulis tes yang gagal.** Pakai `FakeConn`/`FakeCursor` di file tes. `FakeCursor` menyimpan `(sql, rows)` dari `execute`/`executemany` dan mensimulasikan `INSERT IGNORE` dengan sebuah `set` URL, supaya `rowcount` hanya menghitung URL baru.

```python
def test_article_rows_nan_jadi_none(): rows = article_rows(df_dengan_text_nan, "2026-12-25"); assert rows[0][4] is None
def test_article_rows_urutan_kolom(): assert rows[0] == ("https://a", "Judul", "Kompas.com", "2026-12-20", "isi", "2026-12-25")
def test_cluster_rows_unik(): assert cluster_rows(df_url_klaster_dobel) == [("https://a", "respons_pemerintah")]
def test_load_pakai_insert_ignore(): load(conn, ...); assert all("INSERT IGNORE" in sql for sql, _ in cursor.calls if "INSERT" in sql)
def test_load_dua_kali_tidak_menambah(): assert load(conn, arts, cl, "2026-12-25") == 2 and load(conn, arts, cl, "2026-12-26") == 0
def test_load_commit_sekali(): assert conn.commits == 1
def test_schema_utf8mb4(): assert all("utf8mb4" in s for s in SCHEMA_SQL) and len(SCHEMA_SQL) == 3
def test_log_run_replace(): log_run(conn, row); assert cursor.calls[-1][0].startswith("REPLACE INTO pipeline_runs")
```

- [ ] **Step 2: Jalankan tes, pastikan gagal.** Run: `pytest tests/test_load_mysql.py -v`. Expected: FAIL `ModuleNotFoundError`.
- [ ] **Step 3: Implementasi `pipeline/load_mysql.py`** sesuai Interfaces.
  - `load` menjumlahkan `cursor.rowcount` dari `executemany` artikel.
  - `load` tidak meng-import `pymysql`, supaya tes di Windows tidak butuh paket itu.
- [ ] **Step 4: Jalankan tes, pastikan lolos.** Run: `pytest -q`. Expected: semua lolos.
- [ ] **Step 5: Commit.** `git add pipeline/load_mysql.py tests/test_load_mysql.py`, lalu `git commit -m "feat: load artikel dan klaster ke MySQL dengan INSERT IGNORE"`.

### Task 3: DAG `wni_news_daily`

**Files:**
- Create:
  - `dags/wni_news_daily.py`
  - `requirements-airflow.txt`
  - `tests/test_dag.py`
- Modify: `pytest.ini` hanya jika perlu, untuk menandai `test_dag.py` sebagai tes yang di-skip tanpa Airflow.

**Interfaces:**
- Consumes:
  - `crawl_news.main(out_csv: Path, date_from: str) -> dict`, yang mengembalikan kunci `articles`, `with_text`, `failed_urls`.
  - `clean.clean_articles(df, keywords) -> (df, log)`
  - `cluster.explode_clusters(df) -> df`
  - `quality.check_articles` (Task 1)
  - `load_mysql.ensure_schema`, `load_mysql.load`, `load_mysql.log_run` (Task 2)
  - `config.DATE_FROM`, `config.KEYWORDS`, `config.DATA_DIR`
- Produces: DAG id `wni_news_daily` dengan task id persis `crawl, clean, cluster, quality_check, load, log_run`.

**Isi `requirements-airflow.txt`** (paket di luar Airflow; Airflow dipasang terpisah dengan constraints):

```
pandas
feedparser
trafilatura
PyMySQL
pytest
```

**Perilaku task:**
- `crawl`:
  - `run_date = pendulum.now("Asia/Jakarta").to_date_string()`
  - folder kerja `config.DATA_DIR / "airflow" / re.sub(r"[^A-Za-z0-9_.-]", "_", run_id)`
  - memanggil `crawl_news.main(folder/"raw.csv", config.DATE_FROM)`
  - XCom: `{"run_date", "folder", "crawled"}`
- `clean`: `clean_articles` lalu tulis `clean.csv`; mengembalikan jumlah baris.
- `cluster`: `explode_clusters` lalu tulis `clusters.csv` (kolom `url, klaster`).
- `quality_check`:
  - ada `errors` → `raise AirflowFailException("; ".join(errors))`, supaya tidak di-retry
  - mengembalikan `warnings`
- `load`:
  - koneksi `pymysql.connect(...)` dari `Connection.get("mysql_wni")` (`from airflow.sdk import Connection`), dengan `charset="utf8mb4"`
  - lalu `ensure_schema` dan `load`; mengembalikan jumlah artikel baru
- `log_run`:
  - `trigger_rule="all_done"`
  - membaca XCom yang ada; `status="success"` kalau XCom `load` ada, selain itu `"failed"`
  - menulis lewat `log_run`
  - kalau MySQL juga tidak bisa dihubungi, task ini gagal; itu yang diharapkan
- **Larangan:** tidak memakai `ds`, `logical_date`, atau `data_interval_*`.

- [ ] **Step 1: Tulis tes yang gagal** di `tests/test_dag.py`:

```python
airflow = pytest.importorskip("airflow")
def test_dag_tanpa_import_error(): bag = DagBag(dag_folder=REPO/"dags", include_examples=False); assert bag.import_errors == {}
def test_urutan_task(): assert [t.task_id for t in dag.topological_sort()] == ["crawl","clean","cluster","quality_check","load","log_run"]   # atau cek upstream tiap task
def test_retry_dan_jadwal(): assert dag.default_args["retries"] == 2 and dag.catchup is False and str(dag.timetable.summary) == "0 7 * * *"
def test_log_run_all_done(): assert dag.get_task("log_run").trigger_rule == "all_done"
def test_tidak_pakai_ds(): src = (REPO/"dags/wni_news_daily.py").read_text(); assert not re.search(r"\b(ds|logical_date|data_interval_\w+)\b", src)
```

- [ ] **Step 2: Pastikan tes di-skip di Windows.** Run: `pytest -q`. Expected: tes lama lolos, `test_dag.py` skipped.
- [ ] **Step 3: Siapkan venv Airflow di WSL** (tanpa sudo):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv venv --python 3.12 ~/venvs/airflow && source ~/venvs/airflow/bin/activate
uv pip install "apache-airflow==3.4.1" --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.12.txt
uv pip install -r /mnt/c/Users/Administrator/Documents/wni-media-monitoring/requirements-airflow.txt --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.12.txt
python -c "from airflow.sdk import dag, task, Connection; from airflow.exceptions import AirflowFailException; print('ok')"
```

  - Expected: `ok`.
  - Kalau `Connection` atau `AirflowFailException` tidak ada di path itu, cari path yang benar untuk 3.4.1, pakai di DAG, dan catat sebagai Ruling.
- [ ] **Step 4: Jalankan tes DAG di WSL, pastikan gagal.** Run: `cd /mnt/c/.../wni-media-monitoring && PYTHONPATH=. pytest tests/test_dag.py -v`. Expected: FAIL, karena folder `dags/` belum ada.
- [ ] **Step 5: Implementasi `dags/wni_news_daily.py`** dengan TaskFlow (`@dag`, `@task`) sesuai perilaku di atas.
  - `start_date=pendulum.datetime(2026, 12, 25, tz="Asia/Jakarta")`.
  - `tags=["wni", "tahap2"]`.
  - Docstring DAG menjelaskan alur dalam bahasa Indonesia.
- [ ] **Step 6: Jalankan tes, pastikan lolos.**
  - WSL: `PYTHONPATH=. pytest tests/test_dag.py tests/test_quality.py tests/test_load_mysql.py -v`. Expected: semua lolos.
  - Windows: `pytest -q`. Expected: semua lolos, dan `test_dag.py` skipped.
- [ ] **Step 7: Commit.** `git add dags requirements-airflow.txt tests/test_dag.py`, lalu `git commit -m "feat: DAG Airflow wni_news_daily"`.

### Task 4: Setup MySQL + Airflow, run nyata, panduan

**Files:**
- Create: `docs/AIRFLOW.md`
- Modify: `.gitignore`, hanya jika `data/airflow/` belum tercakup.

**Interfaces:**
- Consumes: semua task sebelumnya.
- Produces: baris di `articles` dan `pipeline_runs` dari run nyata, serta panduan yang bisa diulang.

- [ ] **Step 1: Kandidat menjalankan bagian `sudo`** di terminal Ubuntu. Claude menyiapkan perintahnya; kandidat memilih passwordnya sendiri dan tidak menempelkannya ke chat.

```bash
sudo service mysql start
sudo mysql -e "CREATE DATABASE IF NOT EXISTS wni_monitoring CHARACTER SET utf8mb4; CREATE USER IF NOT EXISTS 'wni_etl'@'localhost' IDENTIFIED BY '<password pilihan kandidat>'; GRANT ALL ON wni_monitoring.* TO 'wni_etl'@'localhost';"
```

  - Expected: `mysql -u wni_etl -p wni_monitoring -e "SELECT 1"` mencetak `1`.
- [ ] **Step 2: Konfigurasi Airflow.** Buat `~/airflow-env.sh` berisi:

```bash
export AIRFLOW_HOME=~/airflow
export AIRFLOW__CORE__DAGS_FOLDER=/mnt/c/Users/Administrator/Documents/wni-media-monitoring/dags
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export PYTHONPATH=/mnt/c/Users/Administrator/Documents/wni-media-monitoring
source ~/venvs/airflow/bin/activate
```

  - Kandidat menambah Connection sendiri, supaya password tidak lewat Claude: `airflow connections add mysql_wni --conn-type mysql --conn-host localhost --conn-login wni_etl --conn-password '<password>' --conn-schema wni_monitoring --conn-port 3306`.
  - Expected: `airflow connections get mysql_wni` menampilkan host `localhost`.
- [ ] **Step 3: Jalankan Airflow.** `source ~/airflow-env.sh && airflow standalone`.
  - Expected: UI di `http://localhost:8080`.
  - Password admin ada di file `simple_auth_manager_passwords.json.generated` di `~/airflow/`.
  - `airflow dags list` memuat `wni_news_daily`, dan `airflow dags list-import-errors` kosong.
- [ ] **Step 4: Trigger manual dan verifikasi.** Run: `airflow dags trigger wni_news_daily`, tunggu sampai run selesai.
  - Expected:
    - semua task hijau di Grid view
    - `SELECT COUNT(*) FROM articles;` > 0
    - `SELECT status, inserted FROM pipeline_runs ORDER BY logged_at DESC LIMIT 1;` memberi `success`
- [ ] **Step 5: Cek idempoten.** Trigger sekali lagi. Expected: `COUNT(*)` di `articles` sama atau hanya bertambah sebanyak berita baru, dan `inserted` run kedua bernilai ≈ 0.
- [ ] **Step 6: Cek kegagalan** (Review Focus 5). Matikan MySQL dengan `sudo service mysql stop`, lalu trigger.
  - Expected: `load` merah setelah retry, dan log task tidak memuat password.
  - Hidupkan MySQL lagi.
  - Catat di `AIRFLOW.md` bahwa `log_run` run itu ikut gagal karena MySQL mati, dan itu disengaja.
- [ ] **Step 7: Tulis `docs/AIRFLOW.md`.**
  - Isinya: prasyarat, langkah 1–6 di atas, cara menjalankan tiap pagi (`source ~/airflow-env.sh && airflow standalone`), query cek hasil, dan troubleshooting.
  - Troubleshooting mencakup: `/mnt/c` lambat, `wsl` gagal memulai systemd user session (aman diabaikan), dan port 8080 terpakai.
  - Kalau symlink atau `DAGS_FOLDER` ke `/mnt/c` bermasalah, pakai cara yang berhasil dan tulis cara itu.
- [ ] **Step 8: Commit.** `git add docs/AIRFLOW.md .gitignore`, lalu `git commit -m "docs: panduan setup dan menjalankan Airflow di WSL"`.
- [ ] **Step 9: Jadwal nyata** (berjalan di luar sesi). Biarkan `airflow standalone` hidup melewati pukul 07.00 WIB satu kali. Kandidat mengonfirmasi ada run dengan `run_id` diawali `scheduled__` yang sukses. Sasaran spec: minimal sekali lewat jadwal.

### Task 5: Catatan belajar dan README

**Files:**
- Modify:
  - `CATATAN_BELAJAR.md`
  - `README.md`

**Interfaces:**
- Consumes: hasil Task 4, yaitu angka run nyata dan screenshot Grid view kalau kandidat mau menambahkannya.
- Produces: bahan wawancara.

- [ ] **Step 1: Tambah bagian "Tahap 2: Airflow" di `CATATAN_BELAJAR.md`.**
  - Isinya tanya-jawab singkat soal: DAG, task, operator vs TaskFlow, scheduler, `catchup`, retry vs `AirflowFailException`, `trigger_rule="all_done"`, XCom vs file antar-task, idempotensi (`INSERT IGNORE`), Connection untuk kredensial, dan kenapa tidak memakai Docker.
  - Ganti kalimat di pertanyaan 10 ("sedang dikerjakan sebagai tahap berikutnya") supaya sesuai kondisi sekarang.
- [ ] **Step 2: Tambah bagian singkat "Tahap 2: pipeline harian (Airflow + MySQL)" di `README.md`.** Isinya: diagram alur 6 task dalam teks, tautan ke `docs/AIRFLOW.md`, dan angka dari run nyata Task 4. Hanya angka yang benar-benar keluar dari run; tidak ada angka karangan.
- [ ] **Step 3: Verifikasi.** Run: `pytest -q`. Expected: semua lolos. Lalu cek dengan `grep -n "sedang dikerjakan" CATATAN_BELAJAR.md`. Expected: tidak ada hasil.
- [ ] **Step 4: Commit.** `git add CATATAN_BELAJAR.md README.md`, lalu `git commit -m "docs: catatan belajar dan README Tahap 2 Airflow"`.
