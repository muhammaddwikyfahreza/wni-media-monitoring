# Design: Media Monitoring "WNI Tentara Bayaran Rusia" (Tahap 1)

Tanggal: 2026-12-22 · Status: draf final, menunggu persetujuan kandidat

## 1. Tujuan dan alasan

Proyek portofolio pribadi (dikerjakan sendiri, bukan tugas kuliah) untuk memperkuat lamaran **Media Monitoring Intern di Kompas** (deadline lamaran 2027-01-06, target proyek selesai 2027-01-03).

Lamaran Kompas sebelumnya kurang bukti visualisasi dan kualitas data, dan kandidat pernah gagal di tahap wawancara Kompas (posisi lain). Proyek ini harus:

- menunjukkan alur kerja media monitoring lengkap seperti tugas di JD Kompas: verifikasi dan kurasi data berita dan media sosial, pengelompokan topik, identifikasi sentimen, analisis, dan visualisasi untuk laporan bulanan;
- bisa dijelaskan kandidat dengan yakin saat wawancara. Kode ditulis lengkap oleh Claude, lalu dipelajari kandidat;
- menjadi fondasi **Tahap 2** (lamaran Data Engineer Intern DANA): skrip yang sama nanti dibungkus DAG Airflow di Docker, ditambah quality check dan load ke MySQL. Tahap 2 di luar cakupan dokumen ini.

Isu: **WNI yang direkrut menjadi tentara bayaran Rusia** dalam perang Rusia-Ukraina. Isu ini masih berkembang pada Desember 2026: Kemlu mengonfirmasi 46 WNI bergabung, Imigrasi mencegah 48 WNI berangkat pada 21 Des 2026, dan ada kasus TPPO. Riset last30days (22 Des) menunjukkan percakapan publik paling ramai di YouTube dan TikTok, sedangkan X sepi (10 post).

## 2. Sasaran, bukan sasaran, anti-sasaran

**Sasaran**
- Dataset bersih: komentar YouTube (target 1.000-3.000) dan artikel berita online (target 50-100), dengan log jumlah data yang dibuang per alasan.
- Label sentimen untuk semua komentar, beserta angka akurasi model terhadap label manual.
- Klaster topik untuk komentar dan framing untuk artikel.
- Dashboard Looker Studio satu halaman, dengan link yang bisa dibuka publik.
- Laporan insight PDF 2-3 halaman.
- Repo rapi untuk GitHub, dengan README dan `CATATAN_BELAJAR.md`.

**Bukan sasaran**
- Data X/Twitter dan TikTok. X bisa ditambahkan belakangan kalau sempat. TikTok dilewati karena scraping-nya rapuh dan rawan melanggar aturan platform.
- Melatih ulang (fine-tune) IndoBERT.
- Topic modeling otomatis (BERTopic/LDA).
- Airflow, Docker dan MySQL (Tahap 2).
- Dashboard banyak halaman atau aplikasi web.

**Anti-sasaran** (proyek gagal kalau ini terjadi, walaupun kodenya jalan)
- Kandidat tidak bisa menjelaskan keputusan dan kode di wawancara.
- Angka disajikan tanpa sumber, atau angka yang saling bertentangan (8/15/46/48/292 WNI) disajikan seolah pasti.
- Melewati deadline 3 Jan.
- Mengumpulkan atau memublikasikan data pribadi berlebihan: nama akun komentator tidak perlu ditampilkan di dashboard publik.
- Melanggar ketentuan layanan YouTube atau situs berita.

## 3. Batasan

- Kandidat terbiasa dengan Python di Google Colab, Pandas, tweet-harvest, IndoBERT, Looker Studio dan Power BI.
- Kode dijalankan di **Google Colab** (gratis). IndoBERT butuh GPU Colab atau cukup CPU untuk 3.000 komentar.
- Penyimpanan: Google Sheets, sebagai sumber data Looker Studio. CSV juga disimpan di repo sebagai arsip.
- YouTube Data API v3 punya kuota gratis 10.000 unit per hari. `commentThreads.list` memakai 1 unit per request, `search.list` 100 unit.
- Folder proyek: `C:\Users\Administrator\Documents\wni-media-monitoring`, repo git sendiri, di luar career-ops.
- Bahasa: data berbahasa Indonesia. Laporan dan dashboard berbahasa Indonesia.

## 4. Pendekatan yang dipertimbangkan

**Sumber data** (dipilih: B)
- A. X saja dengan tweet-harvest: alat sudah dikuasai, tapi data tipis dan mirip proyek kuliah lama.
- **B. Komentar YouTube + berita online**: data melimpah, YouTube punya API resmi, berita dekat dengan dunia Kompas. Butuh alat baru.
- C. Gabungan A+B: insight paling kuat, tapi beban kerja hampir dua kali dan berisiko melewati deadline.

**Metode sentimen** (dipilih: C)
- A. Manual semua: akurat, tapi tidak akan selesai.
- B. IndoBERT saja: cepat, tapi salah membaca sarkasme.
- **C. Sampel manual 200 komentar, lalu IndoBERT untuk semua komentar, lalu ukur akurasi IndoBERT terhadap sampel manual**: menunjukkan sikap verifikasi, dan ada angka akurasi.

**Struktur kode** (dipilih: B)
- A. Satu notebook besar: mudah, tapi harus ditulis ulang untuk Airflow.
- **B. Skrip `.py` per tahap + satu notebook pemanggil**: bisa dipakai ulang di Tahap 2.
- C. Notebook per tahap: sama masalahnya dengan A.

## 5. Yang sudah diputuskan

### 5.1 Pengumpulan data
**YouTube** (`crawl_youtube.py`)
- Cari video dengan beberapa kata kunci, misalnya "tentara bayaran Rusia WNI", "WNI tentara Rusia", "WNI direkrut militer Rusia". Rentang: 2026-11-01 sampai tanggal crawling.
- Pilih 10-20 video teratas berdasarkan jumlah tonton yang relevan dengan isu. Video yang muncul di riset: Baku Hantam, Tribunnews, tvOne.
- Ambil komentar utama (top-level) dengan field: id komentar, id video, judul video, channel, teks, jumlah like, tanggal.
- API key dibaca dari environment atau Colab secrets, tidak pernah ditulis di kode atau repo.

**Berita** (`crawl_news.py`)
- Ambil daftar artikel dari Google News RSS dengan kata kunci yang sama.
- Ambil teks artikel dari setiap URL dengan field: judul, media, tanggal, URL, teks.
- Fokus pada media nasional, misalnya Kompas, Detik, Tempo, CNN Indonesia, Tribun, Antara.

### 5.2 Verifikasi dan pembersihan (`clean.py`)
- Buang duplikat, spam, promosi atau judi online, komentar kosong atau hanya emoji, dan artikel yang tidak membahas isu ini.
- Normalisasi teks untuk model, tapi teks asli tetap disimpan.
- Catat log jumlah data sebelum dan sesudah setiap aturan. Log ini ditampilkan sebagai bukti kontrol kualitas.

### 5.3 Sentimen (`sentiment.py`)
- Ambil 200 komentar acak dengan seed tetap, lalu ekspor untuk dilabeli kandidat secara manual (positif, negatif, netral) mengikuti **pedoman coding tertulis**, termasuk aturan untuk sarkasme.
- IndoBERT sentimen siap pakai (tanpa fine-tune) melabeli semua komentar.
- Hitung akurasi dan confusion matrix IndoBERT terhadap 200 label manual. Hasil apa adanya: akurasi rendah tetap dilaporkan jujur.

- *Keputusan Claude:* sentimen = **nada keseluruhan komentar**, bukan sikap terhadap pihak tertentu (rekrutan, perekrut, pemerintah). Alasannya, IndoBERT siap pakai mengukur nada, sehingga akurasinya bisa dibandingkan secara adil. Contoh: "kasihan keluarganya, pemerintah lalai" = negatif. Pedoman coding disusun Claude, lalu dibaca dan dipakai kandidat.

### 5.4 Klaster topik dan framing (`cluster.py`)
Aturan kata kunci untuk 5 klaster, berlaku untuk komentar dan artikel:
1. Penipuan kerja/TPPO
2. Kisah korban dan keluarga
3. Respons pemerintah (Kemlu, Imigrasi, Polri, DPR)
4. Kesaksian di garis depan
5. Kritik ekonomi dan pengangguran

Satu item bisa masuk lebih dari satu klaster atau tidak masuk klaster mana pun ("lainnya").

*Keputusan Claude:* "framing berita" = klaster mana yang ditonjolkan setiap artikel, dihitung per media. Tidak ada label nada atau sentimen untuk artikel, supaya jadwal aman.

### 5.4a Data dan privasi
*Keputusan Claude:*
- Data mentah (komentar dan teks artikel) tidak masuk repo publik. Folder `data/` masuk `.gitignore`, dan skrip bisa membuat ulang data.
- Repo hanya memuat agregat dan kode.
- Teks artikel penuh tidak dipublikasikan. Yang ditampilkan hanya metadata (judul, media, tanggal, URL).
- Sheet di balik dashboard publik tidak memuat nama akun atau id komentator.
- Alasannya: ketentuan API YouTube, hak cipta berita, dan privasi komentator.

### 5.5 Notebook pemanggil
`run_all.ipynb` menjalankan skrip berurutan di Colab dan menulis hasil ke Google Sheets.

### 5.6 Dashboard Looker Studio, satu halaman
```
[ Total komentar | Total artikel | % negatif | Akurasi IndoBERT ]
[ Tren harian: komentar vs artikel (garis)                     ]
[ Sentimen per klaster (bar)  | Framing berita per media (bar) ]
[ Tabel: komentar paling banyak like + labelnya                ]
```

### 5.7 Laporan insight
PDF 2-3 halaman, ditulis untuk **klien fiktif Kementerian Luar Negeri (Kemlu)** (keputusan kandidat, 2026-12-22). Isinya: temuan utama, perbandingan framing media dengan reaksi publik, catatan kualitas data (termasuk angka WNI yang bertentangan), dan rekomendasi komunikasi untuk Kemlu: pencegahan penipuan rekrutmen dan respons isu. Formatnya meniru laporan bulanan media monitoring, dan laporan diberi tanda jelas sebagai proyek portofolio, bukan laporan resmi untuk Kemlu.

### 5.8 Dokumentasi
- `README.md`: tujuan, cara menjalankan, sumber data, batasan.
- `CATATAN_BELAJAR.md`: penjelasan setiap tahap dan keputusan dalam bahasa sederhana, plus contoh pertanyaan wawancara dan jawabannya.

### 5.9 Jadwal
| Tanggal | Pekerjaan |
|---|---|
| 23-24 Des | Crawling dan pembersihan |
| 25-26 Des | Coding manual 200 sampel, IndoBERT, akurasi |
| 27-29 Des | Klaster dan dashboard |
| 30 Des-2 Jan | Laporan insight dan dokumentasi |
| 3 Jan | Selesai, dan proyek ditambahkan ke CV lewat `/career-ops add` dengan konfirmasi kandidat |

## 6. Diserahkan ke builder

- Model IndoBERT yang tepat (checkpoint sentimen Indonesia di Hugging Face) dan cara memetakan labelnya.
- Library scraping artikel (misalnya `newspaper3k`/`trafilatura`) dan cara menangani situs yang memblokir.
- Daftar kata kunci per klaster dan aturan spam secara rinci.
- Skema kolom Google Sheets dan cara autentikasi Sheets dari Colab.
- Struktur folder repo, versi library di `requirements.txt`, dan test kecil untuk fungsi pembersihan dan klaster.
