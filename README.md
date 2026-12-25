# Media Monitoring: WNI Tentara Bayaran Rusia

Proyek portofolio media monitoring. Isinya: crawling komentar YouTube dan berita online tentang WNI yang direkrut menjadi tentara bayaran Rusia, verifikasi dan pembersihan data, sentimen dengan IndoBERT yang divalidasi label manual, pengelompokan topik, dashboard Looker Studio, dan laporan insight.

- **Dashboard:** [Looker Studio](https://lookerstudio.google.com/reporting/16fef843-25e6-4612-853b-56d0984d8655)
- **Laporan:** `docs/laporan/laporan-insight-kemlu.pdf`

## Alur

```
crawl_youtube.py ─┐
                  ├─> clean.py ─> sentiment.py ─> cluster.py ─> export_sheets.py ─> Looker Studio
crawl_news.py   ──┘              (+200 label manual)
```

| Tahap | File | Hasil |
|---|---|---|
| Crawling | `pipeline/crawl_youtube.py`, `pipeline/crawl_news.py` | `data/raw/comments.csv`, `articles.csv` |
| Pembersihan | `pipeline/clean.py` | `data/clean/*.csv`, `log_pembersihan.csv` |
| Sentimen | `pipeline/sentiment.py` | label per komentar, akurasi dan confusion matrix |
| Topik | `pipeline/cluster.py` | 5 klaster, framing per media |
| Ekspor | `pipeline/export_sheets.py` | 7 tab Google Sheets |

Semua nilai yang bisa diatur (kata kunci, tanggal, batas, klaster) ada di `pipeline/config.py`.

## Menjalankan

1. Buat API key **YouTube Data API v3** di Google Cloud Console (gratis, kuota 10.000 unit per hari).
2. Buka `run_all.ipynb` di Google Colab. Simpan key di menu Secrets dengan nama `YOUTUBE_API_KEY`.
3. Jalankan sel berurutan. Notebook berhenti setelah membuat sampel. Isi label manual mengikuti `docs/PEDOMAN_CODING.md`, lalu lanjutkan.
4. Buat dashboard mengikuti `docs/DASHBOARD.md`.

Tes lokal:
```
pip install -r requirements.txt
pytest
```

## Tahap 2: pipeline harian (Airflow + MySQL)

Bagian berita dijadwalkan jalan tiap hari pukul 07.00 WIB oleh DAG Airflow `dags/wni_news_daily.py`, di Ubuntu WSL. Run terjadwal pertama sudah jalan sukses pada 25 Des 2026 pukul 07.00 WIB:

```
crawl -> clean -> cluster -> quality_check -> load (MySQL) -> log_run
```

- `quality_check` (`pipeline/quality.py`) menghentikan run kalau data rusak.
- `load` (`pipeline/load_mysql.py`) memakai `INSERT IGNORE`, jadi run ulang tidak membuat duplikat.
- `log_run` mencatat setiap run ke tabel `pipeline_runs`, termasuk yang gagal di tahap lain. Pengecualian: kalau MySQL sendiri mati, catatan ini ikut gagal, dan kegagalannya hanya terlihat di status run dan log task Airflow (sudah diuji 25 Des 2026).

Run nyata 25 Des 2026:
- Run pertama memuat 252 artikel (284 diambil, 252 lolos pembersihan).
- Run ulang di hari yang sama hanya menambah 1 artikel baru.
- Run terjadwal pukul 07.00 WIB menambah 5 artikel baru (286 diambil, 253 lolos pembersihan).

Panduan setup ada di `docs/AIRFLOW.md`.

## Data dan privasi

- Data mentah (`data/`) **tidak** disimpan di repo. Skrip bisa membuat ulang data, dan ini sesuai ketentuan API YouTube dan hak cipta berita.
- Nama dan id akun komentator tidak diambil sama sekali.
- Dashboard publik hanya menampilkan metadata artikel (judul, media, tanggal, URL), tanpa teks penuh.

## Batasan

- Komentar YouTube tidak mewakili seluruh publik Indonesia.
- Link Google News berupa redirect, sehingga teks penuh sebagian besar artikel tidak terambil. Framing artikel seperti itu dinilai dari judulnya.
- Klaster berbasis kata kunci: mudah dijelaskan, tapi bisa meleset untuk komentar yang memakai kata lain.
- IndoBERT tidak dilatih ulang. Akurasinya dilaporkan apa adanya.
