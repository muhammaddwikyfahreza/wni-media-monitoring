# Laporan Media Monitoring: WNI Tentara Bayaran Rusia

**Klien (fiktif):** Kementerian Luar Negeri RI, Direktorat Pelindungan WNI
**Periode:** 1 November 2026 - 22 Desember 2026
**Disusun oleh:** Muhammad Dwiky Fahreza

> *Proyek portofolio, bukan laporan resmi Kemlu.* Klien fiktif dipakai untuk meniru format laporan media monitoring.

## 1. Ringkasan eksekutif

Selama 1 November-22 Desember 2026 terkumpul 2.260 komentar dari 19 video YouTube dan 253 artikel berita. Sentimen komentar didominasi negatif (73,2%), walaupun angka ini kemungkinan terlalu tinggi karena model cenderung menebak negatif. Di luar komentar yang tidak masuk klaster spesifik (49,6%), klaster terbesar adalah respons pemerintah (438 komentar, 19,4%). Temuan paling penting untuk Kemlu: kritik ekonomi adalah klaster paling negatif (87,8%), tetapi hampir tidak diberitakan (3 dari 253 artikel). Publik membaca kasus ini sebagai masalah lapangan kerja, sedangkan media membingkainya sebagai penipuan dan respons pemerintah.

## 2. Metodologi dan kualitas data

- **Sumber:** komentar YouTube dari 19 video teratas, dan 253 artikel berita dari Google News.
- **Pembersihan:** dari 2.514 komentar, tersisa 2.260 setelah membuang komentar dari video yang tidak membahas WNI, duplikat, komentar kosong atau emoji, komentar terlalu pendek, dan spam.
- **Sentimen:** nada keseluruhan komentar (positif, negatif, netral), dilabeli model IndoBERT (`w11wo/indonesian-roberta-base-sentiment-classifier`). Model divalidasi dengan 200 komentar acak; 4 di antaranya berasal dari video yang kemudian dibuang, sehingga akurasi dihitung dari 196 komentar. Label pembandingnya dibuat dalam dua langkah: draf label dari AI (Claude), lalu setiap baris ditinjau dan dikoreksi manual mengikuti pedoman coding; 24 dari 200 draf (12%) dikoreksi, 17 di antaranya baris yang sudah ditandai ragu oleh draf AI. **Akurasi: 69,9%.** Kesalahan terbanyak: model cenderung menebak negatif; 25 dari 35 komentar netral dan 18 dari 43 komentar positif terbaca negatif, sementara 108 dari 118 komentar negatif tertebak benar. Akibatnya, porsi sentimen negatif di dashboard (73,2%) kemungkinan lebih tinggi dari kenyataan.
- **Topik:** 5 klaster berbasis kata kunci. Satu komentar bisa masuk lebih dari satu klaster.
- **Keterbatasan:** komentar YouTube tidak mewakili seluruh publik. Teks penuh tidak terambil untuk satu pun dari 253 artikel (tautan Google News berupa pengalihan), sehingga framing seluruh artikel dinilai dari judulnya. Satu video hasil pencarian (93 komentar mentah) ternyata membahas warga Filipina, bukan WNI, dan dibuang saat pembersihan. Data X/TikTok tidak dicakup.

## 3. Temuan

### 3.1 Volume dan tren
Ada tiga puncak komentar. Puncak tertinggi pada 14 November (239 komentar), sehari setelah puncak pemberitaan 13 November (15 artikel) tentang polisi yang membongkar sindikat TPPO perekrut 15 WNI; komentar hari itu terutama ada di video Liputan6 "Tergiur Gaji Besar, WNI Jadi Tentara Bayaran Rusia". Puncak kedua pada 7 Desember (204 komentar), dan 201 di antaranya berasal dari satu video kesaksian "Pengakuan WNI yang Jadi Tentara Rusia dan Selesaikan Kontrak 1 Tahun" (kanal Baku Hantam), tanpa lonjakan berita (1 artikel). Artinya, percakapan di YouTube juga bisa digerakkan oleh kreator konten, bukan hanya oleh media. Puncak ketiga pada 21-22 Desember (185 komentar) di video Tribunnews tentang warga Tegal yang ingin pulang, bersamaan dengan puncak pemberitaan 21 Desember (28 artikel) setelah Kemlu mengumumkan 46 WNI (17 Desember) dan Imigrasi mengumumkan 48 WNI yang dicegah berangkat.

### 3.2 Sentimen per klaster
Klaster dengan porsi negatif tertinggi adalah kritik ekonomi (166 dari 189 komentar, 87,8%), disusul respons pemerintah (365 dari 438, 83,3%). Komentar di klaster kritik ekonomi menghubungkan kasus ini dengan pengangguran dan prioritas anggaran, misalnya "SAKING SUSAHNYA CARI KERJAAN DI INDONESIA. JUTAAN PENGANGGURAN ... AKHIRNYA NEKAD JADI TENTARA RUSIA" (58 suka) dan "Seandainya dana mbg dan dana kopdes dialihkan utk membuka banyak pabrik ... ini semua kasus tentara bayaran tidak akan pernah terjadi" (23 suka). Karena model cenderung menebak negatif, persentase per klaster ini dibaca sebagai urutan, bukan angka pasti.

### 3.3 Framing media vs reaksi publik
Ya. Media membingkai isu ini terutama sebagai respons pemerintah (140 artikel, 55,3%) dan penipuan/TPPO (80 artikel, 31,6%). Hanya 3 artikel (1,2%) yang menyinggung ekonomi dan 16 (6,3%) yang membahas kondisi di garis depan. Di komentar, porsinya lebih merata: respons pemerintah 19,4%, garis depan 16,8%, penipuan/TPPO 13,2%, korban dan keluarga 10,4%, kritik ekonomi 8,4%. Jadi publik lebih banyak membicarakan kondisi perang dan alasan ekonomi di balik keputusan berangkat, dua hal yang jarang muncul di judul berita.

## 4. Catatan verifikasi: angka WNI yang beredar

Angka jumlah WNI yang beredar di media saling berbeda, karena sumber dan cakupannya berbeda:

| Angka | Sumber | Konteks |
|---|---|---|
| 8 WNI | Intelijen Ukraina (FISU), Agustus 2026 | Daftar nama, belum diverifikasi Kemlu |
| 15 WNI | Polres Metro Jakarta Barat | Korban satu sindikat |
| 46 WNI | Kemlu, 17 Desember 2026 | Terkonfirmasi bergabung, 2 meninggal |
| 48 WNI | Ditjen Imigrasi, 21 Desember 2026 | Dicegah berangkat, bukan yang sudah bergabung |
| 292 WNI | Proyek Ukraina "I Want to Live" | Klaim pihak Ukraina, masih didalami Kemlu |

Tidak: hanya 1 dari 2.260 komentar yang menyebut salah satu angka jumlah WNI (58, dari judul video Tribunnews), sehingga perbedaan angka lebih menjadi masalah di pemberitaan daripada di percakapan publik.

## 5. Rekomendasi komunikasi untuk Kemlu

1. **Respons pemerintah adalah klaster spesifik terbesar dan sangat negatif (83,3%)** → terbitkan pembaruan berkala tentang status pemulangan dan pendampingan keluarga, agar kritik "pemerintah lalai" dijawab dengan data.
2. **Kritik ekonomi paling negatif tetapi hampir tidak diberitakan** → koordinasikan pesan dengan Kemnaker dan BP2MI: setiap peringatan bahaya disertai jalur kerja luar negeri yang resmi, bukan hanya larangan.
3. **Modus yang berulang di berita adalah tawaran kerja pabrik dengan gaji Rp50-110 juta** → kampanye ciri-ciri lowongan palsu di YouTube dan media sosial, tempat penonton video-video ini berada.
4. **Komentar yang paling banyak disukai justru memuji "nyali" rekrutan ("Lebih gacor dari tni", 320 suka)** → narasi tandingan berbasis kisah korban dan keluarga, seperti video warga Tegal yang ingin pulang (180 komentar).
