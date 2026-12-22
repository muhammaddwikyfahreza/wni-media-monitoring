"""Membuat run_all.ipynb dari daftar sel di bawah (jalankan: python tools/make_notebook.py).

Notebook ditulis lewat skrip supaya isinya mudah ditinjau di git.
"""
import json
from pathlib import Path

REPO_URL = "https://github.com/USERNAME/wni-media-monitoring.git"  # ganti setelah repo di-push

CELLS = [
    ("md", "# Media Monitoring: WNI Tentara Bayaran Rusia\n\n"
           "Notebook ini menjalankan seluruh pipeline secara berurutan. "
           "Jalankan sel satu per satu dari atas. Penjelasan setiap tahap ada di `CATATAN_BELAJAR.md`."),
    ("md", "## 0. Siapkan kode dan library\n"
           "Mengambil kode dari GitHub lalu memasang library di `requirements.txt`."),
    ("code", f"![ -d /content/repo ] || git clone {REPO_URL} /content/repo\n%cd /content/repo\n!pip install -q -r requirements.txt"),
    ("md", "## 0b. Simpan data di Google Drive\n"
           "Data Colab hilang kalau runtime mati (misalnya saat kamu melabeli manual berjam-jam). "
           "Semua data disimpan di Drive supaya aman, dan crawling tidak perlu diulang."),
    ("code", "from pathlib import Path\nfrom google.colab import drive\nfrom pipeline import config\n"
             "drive.mount('/content/drive')\n"
             "config.DATA_DIR = Path('/content/drive/MyDrive/wni-media-monitoring/data')\n"
             "config.DATA_DIR.mkdir(parents=True, exist_ok=True)\nconfig.DATA_DIR"),
    ("md", "## 1. API key YouTube\n"
           "Simpan key di menu **Secrets** Colab (ikon kunci di kiri) dengan nama `YOUTUBE_API_KEY`. "
           "Key tidak pernah ditulis di notebook."),
    ("code", "from google.colab import userdata\nYOUTUBE_API_KEY = userdata.get('YOUTUBE_API_KEY')"),
    ("md", "## 2. Crawling\n"
           "Komentar YouTube (tanpa nama akun) dan berita dari Google News RSS. "
           "Ringkasan menunjukkan jumlah data, video yang dilewati, dan kuota API yang terpakai."),
    ("code", "from pipeline import crawl_youtube, crawl_news\n"
             "RAW = config.DATA_DIR / 'raw'\n"
             "print(crawl_youtube.main(YOUTUBE_API_KEY, RAW / 'comments.csv'))\n"
             "news = crawl_news.main(RAW / 'articles.csv', config.DATE_FROM)\n"
             "news['failed_urls'] = len(news['failed_urls'])  # jumlah saja, daftar URL-nya panjang\n"
             "print(news)"),
    ("md", "## 3. Verifikasi dan pembersihan\n"
           "Membuang duplikat, komentar kosong/emoji, komentar terlalu pendek, spam, "
           "dan artikel yang tidak relevan. Setiap aturan dicatat di `log_pembersihan.csv`."),
    ("code", "import pandas as pd\nfrom pipeline import clean\n"
             "CLEAN = config.DATA_DIR / 'clean'\n"
             "clean.main(RAW, CLEAN)\n"
             "pd.read_csv(CLEAN / 'log_pembersihan.csv')"),
    ("md", "## 4. Sampel untuk label manual\n"
           "Mengambil 200 komentar acak (seed 42) ke `data/labels/sampel_manual.csv`."),
    ("code", "from pipeline import sentiment\n"
             "LABELS = config.DATA_DIR / 'labels'\n"
             "sentiment.main_sample(CLEAN / 'comments.csv', LABELS / 'sampel_manual.csv')"),
    ("md", "## ⏸ BERHENTI DI SINI\n"
           "File ada di Drive: `MyDrive/wni-media-monitoring/data/labels/sampel_manual.csv`. "
           "Buka dengan Google Sheets (jangan Excel), isi kolom `label_manual` "
           "(`positif` / `negatif` / `netral`) mengikuti `docs/PEDOMAN_CODING.md`, "
           "lalu File > Download > CSV dan simpan ke folder yang sama dengan nama `sampel_manual_terisi.csv`. "
           "Kalau runtime sempat mati, jalankan ulang sel 0 dan 0b saja, lalu lanjut ke sel 5. "
           "Jangan jalankan sel berikutnya sebelum selesai."),
    ("md", "## 5. IndoBERT dan akurasi\n"
           "Model memberi label ke semua komentar, lalu dibandingkan dengan label manualmu. "
           "Pakai GPU: menu Runtime → Change runtime type → T4 GPU."),
    ("code", "import pandas as pd\nfrom pipeline import sentiment\n"
             "CLEAN, LABELS = config.DATA_DIR / 'clean', config.DATA_DIR / 'labels'\n"
             "ev = sentiment.main_predict(CLEAN / 'comments.csv',\n"
             "                           LABELS / 'sampel_manual_terisi.csv',\n"
             "                           CLEAN / 'comments_sentimen.csv')\n"
             "print('valid:', ev['n_valid'], '| tidak valid:', ev['n_invalid'], '| tidak cocok:', ev['n_unmatched'], '| akurasi:', round(ev['accuracy'] * 100, 1), '%')\n"
             "ev['confusion']"),
    ("md", "## 6. Klaster dan ekspor ke Google Sheets\n"
           "Menyusun 7 tabel ringkasan, lalu menulisnya ke spreadsheet yang menjadi sumber dashboard Looker Studio."),
    ("code", "import gspread\nfrom google.colab import auth\nfrom google.auth import default\n"
             "from pipeline import export_sheets\n"
             "auth.authenticate_user()\n"
             "creds, _ = default()\n"
             "gc = gspread.authorize(creds)\n"
             "tables = export_sheets.build_tables(\n"
             "    pd.read_csv(CLEAN / 'comments_sentimen.csv', dtype={'comment_id': str}),\n"
             "    pd.read_csv(CLEAN / 'articles.csv'),\n"
             "    ev,\n"
             "    pd.read_csv(CLEAN / 'log_pembersihan.csv').to_dict('records'),\n"
             ")\n"
             "print(export_sheets.write_tables(tables, 'WNI Media Monitoring', gc))"),
]


def build() -> dict:
    cells = []
    for kind, src in CELLS:
        cell = {"cell_type": "markdown" if kind == "md" else "code",
                "metadata": {}, "source": src.splitlines(keepends=True)}
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)
    return {"cells": cells, "nbformat": 4, "nbformat_minor": 5,
            "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
                         "language_info": {"name": "python"}}}


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "run_all.ipynb"
    out.write_text(json.dumps(build(), indent=1, ensure_ascii=False), encoding="utf-8")
    print(out)
