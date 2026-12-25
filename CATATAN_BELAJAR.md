# Catatan Belajar

Bahan untuk memahami proyek ini dan latihan wawancara. Baca berurutan sambil membuka file yang disebut.

## Gambaran besar

Pertanyaan yang dijawab: **bagaimana media memberitakan kasus WNI tentara bayaran Rusia, dan bagaimana publik bereaksi?**

Alurnya: kumpulkan data → bersihkan dan catat apa yang dibuang → beri label sentimen dan cek akurasinya → kelompokkan topik → tampilkan di dashboard → tulis insight.

## Modul per modul

### `pipeline/config.py`
Satu tempat untuk semua angka dan kata kunci. Kalau ingin menambah kata kunci atau mengubah tanggal, ubah di sini saja. Prinsipnya: jangan menaruh "angka ajaib" yang tersebar di banyak file.

### `pipeline/crawl_youtube.py`
- Memakai **YouTube Data API v3**, jalur resmi dan gratis. Scraping halaman tidak dipakai karena rapuh dan melanggar aturan.
- Langkahnya: `search.list` per kata kunci (100 unit kuota), lalu `videos.list` untuk jumlah tonton (1 unit), pilih 20 video terbanyak, lalu `commentThreads.list` per video (1 unit per 100 komentar).
- **Kuota:** 4 kata kunci × 100 + sekitar 20-80 = kurang dari 500 unit, jauh di bawah batas 10.000 per hari.
- Video bermasalah (komentar dimatikan, video dihapus) dilewati dan dicatat beserta alasannya di `skipped_videos`, bukan membuat program berhenti. Kalau kuota habis, komentar yang sudah terkumpul disimpan dulu baru program berhenti.
- Judul dan nama channel di-*unescape* (`&quot;` jadi `"`), dan video yang judulnya tidak membahas WNI/Indonesia + Rusia dibuang sebelum diurutkan.
- **Privasi:** nama dan id akun tidak diambil sama sekali. Data yang tidak dibutuhkan lebih baik tidak dikumpulkan.

### `pipeline/crawl_news.py`
- Google News RSS memberi daftar artikel per kata kunci (judul, media, tanggal, link).
- Judul dari Google berakhiran " - NamaMedia", kadang dobel, jadi dibuang dengan regex.
- **Keterbatasan nyata:** link dari Google adalah redirect, sehingga teks artikel sering tidak terambil. Artikel tetap disimpan dan dicatat di `failed_urls`. Framingnya dinilai dari judul. Ini ditulis jujur di laporan.

### `pipeline/clean.py`
Empat aturan untuk komentar, dijalankan berurutan, dan masing-masing dicatat jumlah data sebelum dan sesudahnya:
1. duplikat (teks sama persis setelah dirapikan)
2. kosong atau hanya emoji
3. terlalu pendek (kurang dari 3 kata)
4. spam

**Kenapa "gacor" tidak dianggap spam?** Warganet memakainya dengan arti "hebat" ("lebih gacor dari tni"). Spam dikenali dari pola **promosi** (link, nomor WA, "cek bio"), bukan dari kata slang. Domain berita seperti `detik.com` juga tidak dianggap spam karena warganet sering mengutipnya. Ada tes khusus untuk ini.

Komentar dihitung panjangnya dari kata berisi huruf/angka saja, jadi "👍 👍 mantap" tetap terhitung 1 kata dan dibuang.

Log artikel juga mencatat `teks_tersedia`: berapa artikel yang teks penuhnya berhasil diambil. Angka ini dipakai di laporan untuk menjelaskan keterbatasan framing.

Artikel dibuang kalau tidak menyebut "rusia" dan salah satu dari wni/indonesia/tentara.

**Log pembersihan** adalah bukti kontrol kualitas data. Ini yang membedakan proyek ini dari sekadar mengambil data.

### `pipeline/sentiment.py`
- **Apa yang diukur:** nada keseluruhan komentar, bukan sikap terhadap pihak tertentu. Alasannya: model IndoBERT mengukur nada, jadi perbandingannya adil.
- **Model:** `w11wo/indonesian-roberta-base-sentiment-classifier`, model RoBERTa bahasa Indonesia yang sudah dilatih untuk sentimen 3 kelas pada dataset SmSA (ulasan berbahasa Indonesia). Labelnya positive/neutral/negative, dan sudah dicek dari `config.json` model.
- **Kenapa tidak percaya model begitu saja:** 200 komentar acak (seed 42, jadi bisa diulang) dilabeli mengikuti `docs/PEDOMAN_CODING.md`, lalu dibandingkan dengan label model. Draf labelnya dibuat AI (Claude) di kolom `draf_ai` dan ditandai `ragu` kalau meragukan, lalu setiap baris ditinjau manual. Karena itu laporan menyebut "draf AI, ditinjau manual", bukan "label manual murni": draf bisa membuat peninjau ikut setuju (bias jangkar), jadi jumlah koreksi ikut dilaporkan.
- **Akurasi** = persen label model yang sama dengan label manual.
- **Confusion matrix** = tabel 3×3: baris = label manual, kolom = label model. Angka di luar diagonal menunjukkan jenis kesalahan, misalnya sarkasme yang dibaca positif.
- Label manual yang kosong atau salah ketik tidak ikut dihitung, dan jumlahnya dilaporkan (`n_invalid`).
- Komentar yang sangat panjang dipotong ke 512 token, batas input model.

### `pipeline/cluster.py`
- 5 klaster, masing-masing punya daftar kata kunci di `config.py`.
- Pencocokan **per kata utuh** (`\b` di regex): "dpr" cocok di "dpr harus", tapi tidak di "kudpro".
- Satu komentar bisa masuk beberapa klaster. Kalau tidak cocok sama sekali, masuk "lainnya".
- **Kenapa tidak memakai topic modeling (LDA/BERTopic)?** Aturan kata kunci bisa dijelaskan baris per baris, hasilnya stabil, dan cukup untuk 5 tema yang sudah diketahui dari riset awal. Kekurangannya: komentar yang memakai kata lain bisa terlewat.
- **Framing berita** = klaster mana yang muncul di tiap artikel, dihitung per media.

### `pipeline/export_sheets.py`
- Menyusun 7 tab: komentar, artikel, tren_harian, sentimen_klaster, framing_media, kpi, log_kualitas.
- Sebelum menulis, `assert_no_private` memastikan tidak ada kolom akun dan tidak ada teks artikel penuh, karena dashboard dibuka publik.

### `run_all.ipynb`
Menjalankan semua tahap di Colab. Notebook berhenti setelah membuat sampel supaya kamu bisa melabeli manual. Isinya dibuat ulang lewat `python tools/make_notebook.py`.

### `tests/`
Setiap modul punya tes (`pytest`). Tes memakai tiruan API, jadi tidak butuh internet atau API key. Contohnya tes untuk "gacor bukan spam", "label manual salah ketik", dan "komentar dimatikan".

## Kenapa data mentah tidak di GitHub?
Ada tiga alasan:
1. Ketentuan API YouTube melarang menyebarkan ulang data API.
2. Teks berita dilindungi hak cipta.
3. Komentar bisa dilacak ke penulisnya.

Repo cukup berisi kode yang bisa membuat ulang data.

## Latihan pertanyaan wawancara

1. **Kenapa memilih YouTube dan berita, bukan X?**
   Riset awal menunjukkan percakapan isu ini ramai di YouTube dan TikTok, sementara X sepi. YouTube punya API resmi, dan berita memberi sudut pandang media untuk dibandingkan dengan reaksi publik.

2. **Bagaimana kamu memastikan kualitas data?**
   Ada 4 aturan pembersihan, dan setiap aturan dicatat jumlah data sebelum dan sesudahnya. Hasilnya ada di tab `log_kualitas`. Aturan spam dirancang supaya tidak membuang komentar slang yang wajar.

3. **Seberapa akurat model sentimennya?**
   [Isi dari hasil.] Akurasi diukur terhadap 200 label manual, dan kesalahan yang paling sering terlihat di confusion matrix.

4. **Kalau akurasinya rendah, bagaimana?**
   Tetap dilaporkan jujur, lalu dijelaskan sumber kesalahannya (misalnya sarkasme atau slang). Langkah berikutnya bisa melatih ulang model dengan data berlabel, atau memeriksa manual klaster yang penting.

5. **Apa itu confusion matrix?**
   Tabel yang membandingkan label manual (baris) dengan label model (kolom). Diagonal = benar. Sel di luar diagonal menunjukkan jenis kesalahannya.

6. **Kenapa sentimen diukur sebagai nada, bukan sikap?**
   Supaya sesuai dengan apa yang diukur model. Kalau berbeda, akurasi rendah karena salah definisi, bukan karena modelnya.

7. **Bagaimana pengelompokan topiknya?**
   Aturan kata kunci per klaster, dicocokkan per kata utuh. Dipilih karena mudah dijelaskan dan diaudit.

8. **Angka WNI di media berbeda-beda (8, 15, 46, 48, 292). Bagaimana menyikapinya?**
   Ditelusuri sumber dan definisinya: ada klaim Ukraina, korban satu sindikat, angka terkonfirmasi Kemlu, dan yang dicegah berangkat. Angka-angka itu tidak dicampur.

9. **Apa keterbatasan proyek ini?**
   Komentar YouTube tidak mewakili seluruh publik. Teks banyak artikel tidak terambil. Klaster kata kunci bisa meleset. Model tidak dilatih ulang.

10. **Kalau diberi waktu lebih, apa yang akan ditambah?**
    Data X dan pelatihan ulang model dengan label manual yang lebih banyak. Otomatisasi harian sudah dibuat di Tahap 2 (Airflow + MySQL, lihat bagian di bawah).

## Tahap 2: Airflow

Pipeline berita dibungkus DAG Airflow `wni_news_daily` yang jalan tiap hari pukul 07.00 WIB di Ubuntu WSL. Hasilnya dimuat ke MySQL. Panduan lengkap ada di `docs/AIRFLOW.md`.

1. **Apa itu DAG?**
   Directed Acyclic Graph: daftar task dengan urutan ketergantungan, tanpa putaran balik. Di sini: `crawl -> clean -> cluster -> quality_check -> load -> log_run`.

2. **Apa beda task dan operator? Kenapa pakai `@task`?**
   Operator adalah templat (misalnya BashOperator), dan task adalah satu langkah di DAG. `@task` (TaskFlow API) mengubah fungsi Python biasa menjadi task. Cocok di sini karena fungsi di `pipeline/` sudah ada dan sudah dites.

3. **Apa tugas scheduler?**
   Membuat run sesuai jadwal (`0 7 * * *`, zona Asia/Jakarta) dan menjalankan task yang semua syaratnya sudah terpenuhi. `catchup=False`: tanggal yang terlewat tidak dijalankan ulang. RSS hanya memberi berita terbaru, jadi run untuk tanggal lama tidak ada gunanya.

4. **Retry atau langsung gagal?**
   `retries=2` dengan jeda 5 menit untuk gangguan sementara, misalnya jaringan putus atau MySQL sempat mati. Data rusak (url kosong, tanggal di luar rentang) tidak membaik kalau diulang, jadi `quality_check` memakai `AirflowFailException` untuk gagal langsung tanpa retry.

5. **Kenapa `log_run` memakai `trigger_rule="all_done"`?**
   Supaya tetap jalan walaupun task sebelumnya gagal. Run yang gagal ikut tercatat di `pipeline_runs` dengan status `failed`, dan kalau penyebabnya cek kualitas, pesan error-nya ikut disimpan. Inilah bagian monitoring-nya: riwayat semua run bisa dicek dengan satu query. Catatan jujur: pencatatan kegagalan cek kualitas baru dibuktikan lewat tes. Uji nyata dengan MySQL dimatikan (25 Des 2026) menunjukkan batasnya: `log_run` tetap jalan, tapi ikut gagal karena tabel `pipeline_runs` ada di MySQL yang sama. Kegagalan seperti itu hanya tercatat di status run dan log task Airflow.

6. **Kenapa data antar-task lewat file, bukan XCom?**
   XCom disimpan di database metadata Airflow dan dimaksudkan untuk data kecil. DataFrame ratusan artikel ditulis ke CSV per run (`data/airflow/<run_id>/`), dan XCom hanya membawa angka seperti jumlah artikel dan lokasi folder.

7. **Bagaimana kalau DAG dijalankan dua kali?**
   Tidak ada duplikat (idempoten). Kunci tabel adalah hash URL, dan load memakai `INSERT IGNORE`, jadi URL yang sudah ada dilewati. Terbukti di run nyata: run ulang hanya menambah 1 artikel, yaitu berita yang baru muncul.

8. **Kenapa kuncinya hash URL, bukan URL langsung?**
   Run pertama gagal dengan `1071 Specified key was too long`. URL Google News bisa lebih dari 680 karakter, sedangkan kunci MySQL utf8mb4 dibatasi 3072 byte. Kolom `url_hash CHAR(64)` dihitung otomatis oleh MySQL dengan `SHA2(url, 256)`.

9. **Di mana password MySQL disimpan?**
   Di Airflow Connection `mysql_wni`, bukan di kode atau git. DAG membacanya dengan `Connection.get("mysql_wni")`. User `wni_etl` hanya punya hak ke database `wni_monitoring`.

10. **Kenapa tidak pakai Docker?**
    Airflow dijalankan langsung di Ubuntu WSL lewat virtualenv. Docker menambah satu lapisan (5–6 container) yang tidak dibutuhkan untuk satu DAG kecil di laptop. Konsep Airflow-nya tetap sama.

11. **Kenapa tanggal run diambil dari jam, bukan `ds`?**
    Di Airflow 3, run yang di-trigger manual bisa tidak punya tanggal logis. Tanggal run diambil dari jam Asia/Jakarta saat `crawl` jalan, dan tes memastikan DAG tidak memakai `ds`.
