# Panduan Dashboard Looker Studio

Sumber data: spreadsheet **WNI Media Monitoring** yang dibuat `run_all.ipynb` (7 tab).

## Tata letak (satu halaman)

```
[ Total komentar | Total artikel | % negatif | Akurasi IndoBERT ]
[ Tren harian: komentar vs artikel (garis)                     ]
[ Sentimen per klaster (bar)  | Framing berita per media (bar) ]
[ Tabel: 10 komentar paling banyak like + labelnya             ]
```

## Langkah

1. Buka lookerstudio.google.com, lalu **Create → Report**.
2. Pilih **Google Sheets**, lalu spreadsheet *WNI Media Monitoring*, tab `kpi`, lalu **Add**.
3. Tambahkan sumber data lain lewat **Resource → Manage added data sources → Add a data source**. Tambahkan satu per satu: tab `tren_harian`, `sentimen_klaster`, `framing_media`, `komentar`.
4. Setelah menambahkan tab, cek tipe kolomnya di layar sumber data:
   - `tanggal` di `tren_harian` dan `komentar`: **Date (YYYYMMDD)**. Sumbernya teks `2026-12-01`, dan Looker biasanya mengenalinya otomatis. Kalau tidak, ubah manual.
   - `n`, `n_komentar`, `n_artikel`, `like_count`, `total_*`: **Number**.
   - `persen_negatif` dan `akurasi_indobert`: **Number**. Nilainya sudah dalam persen (contoh: 73.2), jadi tambahkan akhiran " %" di gaya scorecard.

### Baris KPI (sumber `kpi`)
5. **Insert → Scorecard**, buat 4 buah: `total_komentar`, `total_artikel`, `persen_negatif`, `akurasi_indobert`. Agregasinya **Sum** (tabelnya hanya satu baris).

### Tren harian (sumber `tren_harian`)
6. **Insert → Time series**. Dimension `tanggal`, metric `n_komentar` dan `n_artikel`. Di panel Style, aktifkan **Right Y-axis** untuk `n_artikel`, karena jumlah artikel jauh lebih kecil dari jumlah komentar.

### Sentimen per klaster (sumber `sentimen_klaster`)
7. **Insert → Bar chart (stacked)**. Dimension `klaster`, breakdown dimension `sentimen`, metric `n`.
8. Warna tetap per label, dipakai di semua grafik: **negatif = merah (#D9534F), netral = abu (#9E9E9E), positif = hijau (#5CB85C)**. Caranya di Style → *Color by: Dimension values*.

### Framing berita per media (sumber `framing_media`)
9. **Insert → Bar chart (stacked, horizontal)**. Dimension `media`, breakdown `klaster`, metric `n`. Sort dari `n` terbesar, dan tampilkan 10 media teratas.

### Tabel komentar teratas (sumber `komentar`)
10. **Insert → Table**. Dimensions `text`, `sentimen`, `klaster`, `channel`, metric `like_count` (Sum). Sort `like_count` turun, rows per page 10.
11. Jangan tambahkan kolom lain. Data memang tidak memuat nama akun komentator, dan ini disengaja demi privasi.

### Judul dan catatan
12. Tambahkan teks judul: "Media Monitoring: WNI Tentara Bayaran Rusia (1 Nov - 22 Des 2026)".
13. Tambahkan teks kecil di bawahnya: "Proyek portofolio. Sumber: komentar YouTube dan Google News. Sentimen: IndoBERT, divalidasi 196 label (draf AI yang ditinjau manual), akurasi 69,9%."

## Berbagi
14. **Share → Manage access → Anyone with the link → Viewer**.
15. Spreadsheet sumbernya **tidak** perlu dibagikan. Looker memakai kredensial pemilik (Data credentials: *Owner's*).

## Cek sebelum dipakai di lamaran
Buka link dashboard di jendela incognito. Kelima elemen harus tampil, dan tidak boleh ada nama akun komentator.
