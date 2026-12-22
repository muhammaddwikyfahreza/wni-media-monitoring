# Media Monitoring "WNI Tentara Bayaran Rusia" — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pipeline Python yang mengumpulkan komentar YouTube dan berita online tentang WNI tentara bayaran Rusia, membersihkan, memberi label sentimen (IndoBERT + validasi 200 label manual), mengelompokkan topik, lalu mengirim tabel ringkasan ke Google Sheets untuk dashboard Looker Studio dan laporan insight untuk Kemlu (klien fiktif).

**Architecture:** Satu skrip `.py` per tahap di folder `pipeline/`. Setiap skrip punya fungsi murni yang dites dan fungsi `main()` tipis untuk I/O. `run_all.ipynb` di Colab memanggil skrip berurutan. Data mentah ada di `data/` (gitignored). Tahap 2 nanti memakai fungsi yang sama dari DAG Airflow.

**Tech Stack:** Python ≥3.10 (Colab), pandas, google-api-python-client (YouTube Data API v3), feedparser, trafilatura, transformers + torch (IndoBERT), scikit-learn (metrik), gspread + google-auth (Sheets), pytest.

**Spec:** `docs/superpowers/specs/2026-12-22-wni-media-monitoring-design.md`

## Global Constraints

- Rentang data: `2026-11-01` sampai tanggal crawling.
- Target: 1.000-3.000 komentar YouTube dari 10-20 video, dan 50-100 artikel berita.
- Label sentimen hanya `positif` | `negatif` | `netral`, yang mengukur nada keseluruhan komentar.
- Sampel manual: 200 komentar, seed `42`.
- Klaster (urutan dan nama persis): `penipuan_tppo`, `korban_keluarga`, `respons_pemerintah`, `garis_depan`, `kritik_ekonomi`, serta `lainnya` untuk item tanpa klaster. Satu item boleh masuk lebih dari satu klaster.
- Tidak menyimpan nama atau id akun komentator di data apa pun: field `authorDisplayName` dan `authorChannelId` tidak diambil.
- Teks artikel penuh tidak dikirim ke Sheets publik, hanya metadata.
- `data/` dan secrets masuk `.gitignore`. API key dibaca dari env `YOUTUBE_API_KEY` atau Colab `userdata`, tidak pernah di-hardcode.
- Semua komentar kode dan dokumen berbahasa Indonesia, supaya mudah dipelajari kandidat.
- Kuota YouTube: `search.list` = 100 unit, `commentThreads.list`/`videos.list` = 1 unit. Total satu run harus < 10.000 unit.

## Review Focus

1. **Kata "gacor", "slot" dan sejenisnya dipakai warganet secara wajar** ("Lebih gacor dari tni"). Aturan spam hanya membuang komentar dengan pola promosi (link, nomor WA, nama situs atau "daftar sekarang"), bukan sekadar kata slang. Dites di Task 3.
2. **Link Google News RSS adalah URL redirect** (`news.google.com/rss/articles/...`), dan ekstraksi teks bisa gagal atau situsnya memblokir. Artikel tetap disimpan dengan `text=None` dan dicatat di log, bukan crash. Dites di Task 2.
3. **Video dengan komentar dimatikan** (HTTP 403 `commentsDisabled`) dilewati dan dicatat, run tetap berlanjut. Dites di Task 1.
4. **Label manual kosong atau salah eja** ("Negatif", "neg") dinormalisasi atau ditolak dengan pesan jelas sebelum akurasi dihitung. Akurasi dihitung hanya dari baris yang valid, dan jumlahnya dilaporkan. Dites di Task 4.
5. **Komentar hanya emoji atau sangat pendek** dibuang di tahap bersih, dan tidak dikirim ke IndoBERT. Teks lebih dari 512 token dipotong (truncation), bukan error. Dites di Task 3 dan Task 4.

---

## File Structure

```
wni-media-monitoring/
├─ pipeline/
│  ├─ __init__.py
│  ├─ config.py          # kata kunci, tanggal, batas, klaster: satu sumber nilai
│  ├─ crawl_youtube.py   # Task 1
│  ├─ crawl_news.py      # Task 2
│  ├─ clean.py           # Task 3
│  ├─ sentiment.py       # Task 4
│  ├─ cluster.py         # Task 5
│  └─ export_sheets.py   # Task 6
├─ tests/ (test_*.py per modul, fixtures/ untuk JSON/XML contoh)
├─ data/                 # gitignored: raw/, clean/, labels/, out/
├─ run_all.ipynb         # Task 6
├─ docs/PEDOMAN_CODING.md, docs/DASHBOARD.md, docs/laporan/  # Task 4, 7, 8
├─ README.md, CATATAN_BELAJAR.md   # Task 8
├─ requirements.txt, .gitignore, pytest.ini   # Task 0
```

---

### Task 0: Kerangka repo dan config

**Files:** Create `pipeline/__init__.py`, `pipeline/config.py`, `requirements.txt`, `.gitignore`, `pytest.ini`, `tests/test_config.py`

**Interfaces:**
- Produces: `config.KEYWORDS: list[str]`, `config.DATE_FROM = "2026-11-01"`, `config.MAX_VIDEOS = 20`, `config.MAX_COMMENTS_PER_VIDEO = 300`, `config.SAMPLE_SIZE = 200`, `config.SEED = 42`, `config.LABELS = ("positif", "negatif", "netral")`, `config.CLUSTERS: dict[str, list[str]]` (5 kunci klaster dari Global Constraints → daftar kata kunci huruf kecil), `config.DATA_DIR: pathlib.Path`.

- [ ] **Step 1:** `git init`. Buat `.gitignore` berisi `data/`, `.env`, `*.json` kredensial (`service_account*.json`), `__pycache__/`, `.ipynb_checkpoints/`.
- [ ] **Step 2: Write test** `test_clusters_complete`: `list(config.CLUSTERS) == ["penipuan_tppo","korban_keluarga","respons_pemerintah","garis_depan","kritik_ekonomi"]` dan setiap daftar tidak kosong dan semuanya huruf kecil. Tambahkan `test_keywords_nonempty`.
- [ ] **Step 3:** Run `pytest tests/test_config.py -v` → FAIL (module not found).
- [ ] **Step 4:** Tulis `config.py`. Kata kunci awal: `["tentara bayaran rusia wni", "wni tentara rusia", "wni direkrut militer rusia", "tppo tentara rusia"]`. Isi kata kunci klaster dari temuan riset, misalnya penipuan_tppo: lowongan, tertipu, penipuan, tppo, gaji, iming; respons_pemerintah: kemlu, imigrasi, polri, polisi, dpr, pemerintah, pemulangan; dan seterusnya. Isi `requirements.txt` dengan versi minimum.
- [ ] **Step 5:** Run `pytest -v` → PASS.
- [ ] **Step 6: Commit** `chore: kerangka repo dan config`

### Task 1: Crawl komentar YouTube

**Files:** Create `pipeline/crawl_youtube.py`, `tests/test_crawl_youtube.py`, `tests/fixtures/yt_search.json`, `tests/fixtures/yt_comments.json`

**Interfaces:**
- Consumes: `config.KEYWORDS`, `DATE_FROM`, `MAX_VIDEOS`, `MAX_COMMENTS_PER_VIDEO`
- Produces:
  - `search_videos(youtube, keywords: list[str], published_after: str, max_videos: int) -> pd.DataFrame` dengan kolom `video_id, title, channel, published_at, view_count`, dedup per `video_id`, urut `view_count` turun, dipotong `max_videos`.
  - `fetch_comments(youtube, video_id: str, max_comments: int) -> list[dict]` dengan key `comment_id, video_id, text, like_count, published_at`. Tanpa field author.
  - `main(api_key: str, out_csv: Path) -> dict` menulis CSV komentar yang sudah digabung dengan info video (kolom `comment_id, video_id, video_title, channel, text, like_count, published_at`) dan mengembalikan ringkasan `{videos, comments, skipped_videos: list[str], quota_used: int}`.
  - `youtube` = objek dari `googleapiclient.discovery.build("youtube","v3",developerKey=...)`. Di tes diganti fake object dengan method berantai yang sama.

- [ ] **Step 1: Write tests:**
  - `test_search_dedups_and_sorts`: fixture berisi video yang sama dari 2 kata kunci, sehingga hasil unik dan urut `view_count`.
  - `test_fetch_comments_paginates`: fake 2 halaman dengan `nextPageToken`. Hasil berhenti di `max_comments` dan tidak ada key `author`.
  - `test_comments_disabled_skipped`: fake melempar `HttpError` 403 dengan reason `commentsDisabled`, sehingga `fetch_comments` mengembalikan `[]` dan `main` mencatat video di `skipped_videos`.
- [ ] **Step 2:** Run `pytest tests/test_crawl_youtube.py -v` → FAIL.
- [ ] **Step 3:** Implement. `search.list(q, type="video", publishedAfter=f"{date}T00:00:00Z", relevanceLanguage="id", regionCode="ID", maxResults=50)`, lalu `videos.list(part="statistics")` untuk `view_count`. Komentar memakai `commentThreads.list(part="snippet", textFormat="plainText", maxResults=100, order="relevance")`. Teks diambil dari `textOriginal`. Hitung `quota_used`.
- [ ] **Step 4:** Run tes → PASS.
- [ ] **Step 5: Commit** `feat: crawl komentar youtube`

### Task 2: Crawl berita (Google News RSS)

**Files:** Create `pipeline/crawl_news.py`, `tests/test_crawl_news.py`, `tests/fixtures/gnews.xml`

**Interfaces:**
- Produces:
  - `build_rss_url(keyword: str) -> str`, berupa `https://news.google.com/rss/search?q=<quoted keyword>&hl=id&gl=ID&ceid=ID:id`.
  - `parse_rss(xml_text: str) -> pd.DataFrame` dengan kolom `title, media, published_at, url`. `media` diambil dari elemen `<source>`, dan suffix " - Media" dibuang dari judul.
  - `fetch_text(url: str) -> str | None` (trafilatura, timeout, `None` kalau gagal).
  - `main(out_csv: Path, date_from: str) -> dict` berisi `{articles, with_text, failed_urls: list[str]}`. Artikel di luar rentang tanggal dibuang, dedup per judul ternormalisasi.

- [ ] **Step 1: Write tests:**
  - `test_build_rss_url_encodes`: spasi di-encode, ada `hl=id`.
  - `test_parse_rss_extracts_media`: dari fixture, judul tanpa suffix media dan `media` terisi.
  - `test_fetch_failure_keeps_row` (Review Focus 2): `fetch_text` di-monkeypatch mengembalikan `None`, sehingga baris tetap ada dengan `text` NaN dan URL masuk `failed_urls`.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Implement dengan `feedparser.parse`. `fetch_text` memakai `trafilatura.fetch_url` + `extract`. Kalau URL redirect Google tidak bisa di-resolve, kembalikan `None`. Jangan menambah decoder pihak ketiga.
- [ ] **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** `feat: crawl berita google news rss`

### Task 3: Verifikasi dan pembersihan

**Files:** Create `pipeline/clean.py`, `tests/test_clean.py`

**Interfaces:**
- Consumes: CSV dari Task 1 dan Task 2, serta `config.KEYWORDS`
- Produces:
  - `normalize_text(s: str) -> str`: huruf kecil, URL dibuang, spasi dirapikan. Teks asli tidak diubah.
  - `is_spam(text: str) -> bool`
  - `clean_comments(df) -> tuple[pd.DataFrame, list[dict]]`: menambah kolom `text_norm`. Log berbentuk `[{"aturan": str, "sebelum": int, "sesudah": int}]` berurutan: duplikat, kosong/emoji, terlalu pendek (< 3 kata), spam.
  - `clean_articles(df, keywords: list[str]) -> tuple[pd.DataFrame, list[dict]]`: buang duplikat dan artikel yang judul maupun teksnya tidak memuat "rusia" dan salah satu dari "wni"/"indonesia"/"tentara".
  - `main(raw_dir: Path, clean_dir: Path) -> None`, menulis CSV bersih + `log_pembersihan.csv`.

- [ ] **Step 1: Write tests:**
  - `test_spam_promo_removed`: "slot gacor daftar sekarang wa 0812xxxx" → True.
  - `test_slang_not_spam` (Review Focus 1): "Lebih gacor dari tni ini mah" → False.
  - `test_emoji_only_dropped` (Review Focus 5): "😹😹😹" dan "" dibuang.
  - `test_log_counts_consistent`: `sesudah` setiap aturan = `sebelum` aturan berikutnya, dan baris terakhir = `len(df)`.
  - `test_irrelevant_article_dropped`: artikel tentang Kamboja tanpa Rusia dibuang.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Implement. Spam = regex untuk URL/domain, nomor telepon (`\b08\d{8,}`), atau frasa promosi (`daftar sekarang|link di bio|cek bio|wa\.me`). Kata slang sendirian bukan spam.
- [ ] **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** `feat: pembersihan dan log kualitas data`

### Task 4: Sentimen, sampel manual dan akurasi

**Files:** Create `pipeline/sentiment.py`, `tests/test_sentiment.py`, `docs/PEDOMAN_CODING.md`

**Interfaces:**
- Consumes: komentar bersih (`comment_id, text, text_norm`), `config.SAMPLE_SIZE`, `SEED`, `LABELS`
- Produces:
  - `draw_sample(df, n: int = 200, seed: int = 42) -> pd.DataFrame` dengan kolom `comment_id, text, label_manual` (kosong). Ditulis ke `data/labels/sampel_manual.csv`.
  - `normalize_label(raw) -> str | None`: memetakan variasi ("Negatif", "neg", "negative") ke `LABELS`. Yang tidak dikenal menjadi `None`.
  - `map_model_label(raw: str) -> str`: memetakan label keluaran checkpoint ke `LABELS`.
  - `predict(texts: list[str], model_name: str, batch_size: int = 32) -> list[str]`: memakai pipeline `transformers` dengan `truncation=True, max_length=512`.
  - `evaluate(manual: pd.Series, predicted: pd.Series) -> dict` berisi `{"n_valid": int, "n_invalid": int, "accuracy": float, "confusion": pd.DataFrame}` (baris = manual, kolom = prediksi, urutan `LABELS`).
  - `MODEL_NAME: str`: checkpoint sentimen Indonesia 3 kelas dari Hugging Face, dipilih builder (spec §6). Alasan pilihannya dicatat di `CATATAN_BELAJAR.md`.

- [ ] **Step 1: Write tests:**
  - `test_sample_reproducible`: dua panggilan dengan seed 42 menghasilkan `comment_id` yang sama dan panjang `min(200, len(df))`.
  - `test_normalize_label_variants` (Review Focus 4): "Negatif"→"negatif", "neg"→"negatif", ""→None, "bingung"→None.
  - `test_evaluate_ignores_invalid`: 4 baris, 1 label manual None, sehingga `n_valid==3`, `n_invalid==1`, dan akurasi dihitung dari 3 baris.
  - `test_long_text_truncated` (Review Focus 5): `predict` dengan pipeline di-monkeypatch memastikan argumen `truncation=True` diteruskan.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Implement. Metrik memakai `sklearn.metrics.accuracy_score` + `confusion_matrix(labels=LABELS)`.
- [ ] **Step 4:** Run → PASS.
- [ ] **Step 5:** Tulis `docs/PEDOMAN_CODING.md`: definisi 3 label sebagai nada keseluruhan komentar, aturan sarkasme dan ejekan (= negatif), komentar campur (pilih nada dominan; kalau seimbang = netral), serta 9 contoh dari riset, 3 per label, termasuk "kasihan keluarganya, pemerintah lalai" = negatif.
- [ ] **Step 6: Commit** `feat: sentimen indobert dan evaluasi label manual`

### Task 5: Klaster topik dan framing berita

**Files:** Create `pipeline/cluster.py`, `tests/test_cluster.py`

**Interfaces:**
- Consumes: `config.CLUSTERS`, `text_norm` dari Task 3, `sentimen` dari Task 4
- Produces:
  - `assign_clusters(text_norm: str) -> list[str]`: urutan mengikuti `CLUSTERS`. Kalau tidak cocok sama sekali, `["lainnya"]`.
  - `explode_clusters(df) -> pd.DataFrame`: satu baris per (item, klaster), dipakai untuk hitungan.
  - `sentiment_by_cluster(df) -> pd.DataFrame` dengan kolom `klaster, sentimen, n`.
  - `article_framing(df) -> pd.DataFrame` dengan kolom `media, klaster, n`.

- [ ] **Step 1: Write tests:**
  - `test_multi_cluster`: "kemlu pulangkan korban penipuan lowongan" → berisi `penipuan_tppo` dan `respons_pemerintah`.
  - `test_no_match_lainnya`: "mantap bang" → `["lainnya"]`.
  - `test_word_boundary`: kata kunci "dpr" tidak cocok di dalam kata lain. Pencocokan memakai batas kata `\b`.
  - `test_framing_counts`: 2 artikel Kompas + 1 Detik menghasilkan hitungan per media yang benar.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Implement dengan regex `\b(kata1|kata2)\b` per klaster, dikompilasi sekali.
- [ ] **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** `feat: klaster topik dan framing berita`

### Task 6: Ekspor ke Google Sheets dan notebook pemanggil

**Files:** Create `pipeline/export_sheets.py`, `tests/test_export_sheets.py`, `run_all.ipynb`

**Interfaces:**
- Consumes: semua output Task 1-5
- Produces:
  - `build_tables(comments, articles, eval_result: dict, clean_log: list[dict]) -> dict[str, pd.DataFrame]`. Kunci tab persis: `komentar` (`comment_id, video_title, channel, tanggal, like_count, sentimen, klaster, text`), `artikel` (`title, media, tanggal, url, klaster`, tanpa `text`), `tren_harian` (`tanggal, n_komentar, n_artikel`), `sentimen_klaster`, `framing_media`, `kpi` (`total_komentar, total_artikel, persen_negatif, akurasi_indobert`), `log_kualitas`.
  - `assert_no_private(tables) -> None`: melempar `ValueError` kalau ada kolom yang mengandung `author` atau kolom `text` di tab `artikel`.
  - `write_tables(tables, spreadsheet_name: str, gc) -> str` (URL spreadsheet). `gc` = client `gspread`.

- [ ] **Step 1: Write tests:**
  - `test_tab_names_exact`: kunci hasil `build_tables` sama persis dengan daftar di atas.
  - `test_article_text_rejected`: tab `artikel` yang diberi kolom `text` membuat `assert_no_private` melempar `ValueError`.
  - `test_kpi_values`: data kecil buatan menghasilkan `persen_negatif` dan `akurasi_indobert` yang benar (dibulatkan 1 desimal, dalam persen).
  - `test_daily_trend_fills_zero`: tanggal tanpa artikel bernilai `n_artikel = 0`, bukan hilang.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Implement. `write_tables` memanggil `assert_no_private` lebih dulu. Satu worksheet per tab, ditimpa setiap run (`clear` lalu `update`).
- [ ] **Step 4:** Run → PASS.
- [ ] **Step 5:** Buat `run_all.ipynb` dengan sel berurutan:
  1. clone repo dan `pip install -r requirements.txt`
  2. ambil `YOUTUBE_API_KEY` dari `google.colab.userdata`
  3. crawl YouTube → crawl berita
  4. bersihkan
  5. `draw_sample`, lalu **berhenti**: sel markdown meminta kandidat mengisi `label_manual` di Sheets atau CSV
  6. jalankan IndoBERT dan evaluasi
  7. klaster
  8. `auth.authenticate_user()` + `gspread`, lalu `write_tables`

  Setiap sel diawali penjelasan singkat dalam bahasa Indonesia.
- [ ] **Step 6:** Jalankan ujung ke ujung di Colab dengan data sungguhan. Expected: ringkasan menunjukkan ≥1.000 komentar bersih dan ≥50 artikel. Kalau kurang, tambah kata kunci di `config.py` dan catat alasannya.
- [ ] **Step 7: Commit** `feat: ekspor sheets dan notebook run_all`

### Task 7: Dashboard Looker Studio

**Files:** Create `docs/DASHBOARD.md`

- [ ] **Step 1:** Tulis langkah membuat dashboard dari Sheets dengan tata letak dari spec §5.6:
  - baris KPI dari tab `kpi`
  - grafik garis dari `tren_harian`
  - bar `sentimen_klaster`
  - bar `framing_media`
  - tabel 10 komentar dengan like terbanyak dari `komentar`

  Sertakan juga warna sentimen yang konsisten (negatif, netral, positif) dan langkah membagikan link "siapa saja yang memiliki link dapat melihat".
- [ ] **Step 2:** Kandidat membuat dashboard mengikuti dokumen itu. Verifikasi: link dibuka di jendela incognito, kelima elemen tampil, dan tidak ada nama akun.
- [ ] **Step 3: Commit** `docs: panduan dashboard looker studio`

### Task 8: Laporan insight dan dokumentasi

**Files:** Create `docs/laporan/laporan-insight-kemlu.md` (lalu diekspor ke PDF), `README.md`, `CATATAN_BELAJAR.md`

- [ ] **Step 1:** Tulis laporan 2-3 halaman untuk klien fiktif Kemlu, dengan kalimat penanda di bawah judul: "Proyek portofolio, bukan laporan resmi Kemlu". Bagiannya:
  1. ringkasan eksekutif
  2. metodologi dan kualitas data (dari `log_kualitas`, akurasi IndoBERT)
  3. temuan: sentimen per klaster, framing media vs reaksi publik
  4. catatan angka WNI yang bertentangan (8/15/46/48/292) beserta sumbernya
  5. rekomendasi komunikasi Kemlu: pencegahan penipuan rekrutmen dan respons isu

  Semua angka diambil dari tab Sheets, tidak ada yang dikarang.
- [ ] **Step 2:** `README.md`: tujuan, cara menjalankan di Colab, sumber data, batasan, link dashboard.
- [ ] **Step 3:** `CATATAN_BELAJAR.md`: penjelasan setiap modul dan keputusan dalam bahasa sederhana (kenapa YouTube dan berita, kenapa sampel manual, kenapa aturan kata kunci, kenapa data mentah tidak di GitHub, pilihan checkpoint IndoBERT), serta 10 pertanyaan wawancara beserta jawabannya.
- [ ] **Step 4:** Verifikasi: `pytest -v` semuanya PASS, dan `git status` tidak menunjukkan apa pun dari `data/` atau kredensial.
- [ ] **Step 5: Commit** `docs: laporan insight, readme, catatan belajar`

Setelah selesai (di luar repo ini): tambahkan proyek ke CV lewat `/career-ops add`, dengan konfirmasi kandidat.
