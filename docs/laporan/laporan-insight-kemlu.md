# Laporan Media Monitoring: WNI Tentara Bayaran Rusia

**Klien (fiktif):** Kementerian Luar Negeri RI, Direktorat Pelindungan WNI
**Periode:** 1 November 2026 - [TANGGAL CRAWLING]
**Disusun oleh:** [NAMA]

> *Proyek portofolio, bukan laporan resmi Kemlu.* Klien fiktif dipakai untuk meniru format laporan media monitoring.

> **Cara mengisi:** setiap `[ISI: ...]` diganti dengan angka dari tab Google Sheets yang disebut. Jangan menulis angka yang tidak ada di data. Hapus kotak ini sebelum diekspor ke PDF.

## 1. Ringkasan eksekutif

[ISI: 3-4 kalimat. Volume percakapan, sentimen dominan, klaster terbesar, dan satu temuan paling penting untuk Kemlu.]

## 2. Metodologi dan kualitas data

- **Sumber:** komentar YouTube dari [ISI: jumlah video, tab `komentar`] video teratas, dan [ISI: tab `kpi` → total_artikel] artikel berita dari Google News.
- **Pembersihan:** dari [ISI: tab `log_kualitas`, baris pertama komentar → sebelum] komentar, tersisa [ISI: baris terakhir → sesudah] setelah membuang duplikat, komentar kosong atau emoji, komentar terlalu pendek, dan spam.
- **Sentimen:** nada keseluruhan komentar (positif, negatif, netral), dilabeli model IndoBERT (`w11wo/indonesian-roberta-base-sentiment-classifier`). Model divalidasi dengan 200 komentar acak. Label pembandingnya dibuat dalam dua langkah: draf label dari AI (Claude), lalu setiap baris ditinjau dan dikoreksi manual mengikuti pedoman coding; [ISI: jumlah baris yang `label_manual`-nya berbeda dari `draf_ai`] dari 200 draf dikoreksi. **Akurasi: [ISI: tab `kpi` → akurasi_indobert]%.** [ISI: satu kalimat tentang kesalahan model yang paling sering, dari confusion matrix. Misalnya sarkasme terbaca positif.]
- **Topik:** 5 klaster berbasis kata kunci. Satu komentar bisa masuk lebih dari satu klaster.
- **Keterbatasan:** komentar YouTube tidak mewakili seluruh publik. Teks penuh hanya terambil untuk [ISI: tab `log_kualitas` → teks_tersedia, sesudah] dari [ISI: sebelum] artikel, sehingga framing artikel lainnya dinilai dari judulnya. Data X/TikTok tidak dicakup.

## 3. Temuan

### 3.1 Volume dan tren
[ISI: tab `tren_harian`. Puncak percakapan pada tanggal berapa, dan peristiwa apa yang memicunya.]

### 3.2 Sentimen per klaster
[ISI: tab `sentimen_klaster`. Klaster dengan persentase negatif tertinggi, dan contoh 1-2 komentar dari tab `komentar`.]

### 3.3 Framing media vs reaksi publik
[ISI: tab `framing_media` dibandingkan dengan `sentimen_klaster`. Contoh pertanyaan yang dijawab: apakah media lebih banyak membingkai isu sebagai penipuan atau TPPO, sementara publik lebih banyak membahas ekonomi dan pengangguran?]

## 4. Catatan verifikasi: angka WNI yang beredar

Angka jumlah WNI yang beredar di media saling berbeda, karena sumber dan cakupannya berbeda:

| Angka | Sumber | Konteks |
|---|---|---|
| 8 WNI | Intelijen Ukraina (FISU), Agustus 2026 | Daftar nama, belum diverifikasi Kemlu |
| 15 WNI | Polres Metro Jakarta Barat | Korban satu sindikat |
| 46 WNI | Kemlu, 17 Desember 2026 | Terkonfirmasi bergabung, 2 meninggal |
| 48 WNI | Ditjen Imigrasi, 21 Desember 2026 | Dicegah berangkat, bukan yang sudah bergabung |
| 292 WNI | Proyek Ukraina "I Want to Live" | Klaim pihak Ukraina, masih didalami Kemlu |

[ISI: satu kalimat. Apakah komentar publik mencampuradukkan angka-angka ini?]

## 5. Rekomendasi komunikasi untuk Kemlu

[ISI: 3-4 rekomendasi yang masing-masing berangkat dari temuan di atas. Format: temuan → rekomendasi. Contoh arah, sesuaikan dengan data:
1. Kalau klaster penipuan dominan → kampanye ciri-ciri lowongan palsu di platform tempat lowongan itu beredar.
2. Kalau angka yang beredar membingungkan → rilis satu angka resmi berkala dengan definisi yang jelas.
3. Kalau ada kekaguman pada "nyali" rekrutan → narasi tandingan berbasis kisah keluarga korban.]
