# Panduan Dashboard Looker Studio

Sumber data: spreadsheet **WNI Media Monitoring** yang dibuat `run_all.ipynb` (7 tab).

## Tata letak (satu halaman)

```
[ Total komentar | Total artikel | % negatif | Akurasi IndoBERT ]
[ Kotak temuan utama (teks tebal, latar #fdecf3)               ]
[ Komentar per hari (garis)   | Artikel per hari (garis)       ]
[ Sentimen per topik (bar)    | Framing berita per media (bar) ]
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
   - Ganti nama kolom di layar sumber data supaya label grafik rapi: `n_komentar` jadi "Komentar", `n_artikel` jadi "Artikel", `n` jadi "Komentar" atau "Artikel", `text` jadi "Komentar", `like_count` jadi "Suka", `channel` jadi "Kanal".
   - Di `sentimen_klaster`, `framing_media`, dan `komentar`, tambahkan kolom kalkulasi **Topik**:
     `CASE klaster WHEN "kritik_ekonomi" THEN "Kritik ekonomi" WHEN "respons_pemerintah" THEN "Respons pemerintah" WHEN "penipuan_tppo" THEN "Penipuan/TPPO" WHEN "garis_depan" THEN "Garis depan" WHEN "korban_keluarga" THEN "Korban & keluarga" ELSE "Lainnya" END`

### Baris KPI (sumber `kpi`)
5. **Insert → Scorecard**, buat 4 buah: `total_komentar`, `total_artikel`, `persen_negatif`, `akurasi_indobert`. Agregasinya **Sum** (tabelnya hanya satu baris).

### Tren harian (sumber `tren_harian`)
6. **Insert → Time series**, dua buah berdampingan dengan dimension `tanggal`: satu metric Komentar (garis `#257de0`), satu metric Artikel (garis `#f47230`). Jangan pakai dua sumbu Y dalam satu grafik, karena skala keduanya jauh berbeda. Sembunyikan legenda (satu seri) dan tulis judul berisi temuan, contoh "Komentar YouTube per hari: puncak 14 Nov (239) dan 7 Des (204)".

### Sentimen per klaster (sumber `sentimen_klaster`)
7. **Insert → Bar chart (100% stacked)**. Dimension `Topik`, breakdown `sentimen`, metric `n`. Urutkan dengan kolom kalkulasi `SUM(CASE WHEN Sentimen = "negatif" THEN Komentar ELSE 0 END) / SUM(Komentar)` menurun, lalu urutan sekunder `Sentimen` menaik (negatif, netral, positif).
8. Warna tetap per nilai, diatur sekali di **Resource → Manage dimension value colors**: negatif `#ec4647`, netral `#b0b0b0`, positif `#257de0` (pasangan divergen merah-biru, aman untuk buta warna). Topik: Respons pemerintah `#6a4ce2`, Penipuan/TPPO `#f47230`, Garis depan `#00b894`, Korban & keluarga `#f2a600`, Kritik ekonomi `#ee7fac`, Lainnya `#b0b0b0`.

### Framing berita per media (sumber `framing_media`)
9. **Insert → Bar chart (stacked, horizontal)**. Dimension `media`, breakdown `Topik`, metric `n`. Sort dari `n` terbesar, dan tampilkan 10 media teratas. Matikan *Group the rest as "Others"* pada breakdown: nilai "Lainnya" dari `Topik` bentrok dengan opsi itu dan membuat grafik error.

### Tabel komentar teratas (sumber `komentar`)
10. **Insert → Table**. Dimensions `text`, `sentimen`, `Topik`, `channel`, metric `like_count` (Sum). Sort `like_count` turun, rows per page 10.
11. Jangan tambahkan kolom lain. Data memang tidak memuat nama akun komentator, dan ini disengaja demi privasi.

### Judul dan catatan
12. Tambahkan teks judul: "Media Monitoring: WNI Tentara Bayaran Rusia (1 Nov - 22 Des 2026)".
13. Di bawah baris KPI, tambahkan kotak teks temuan utama: "Temuan utama: kritik ekonomi adalah topik komentar paling negatif (87,8%), tetapi hanya disinggung 3 dari 253 artikel berita."
14. Tambahkan teks kecil di bawah judul: "Proyek portofolio. Sumber: komentar YouTube dan Google News. Sentimen: IndoBERT, divalidasi 196 label (draf AI yang ditinjau manual), akurasi 69,9%."

## Berbagi
15. **Share → Manage access → Anyone with the link → Viewer**.
16. Spreadsheet sumbernya **tidak** perlu dibagikan. Looker memakai kredensial pemilik (Data credentials: *Owner's*).

## Cek sebelum dipakai di lamaran
Buka link dashboard di jendela incognito. Kelima elemen harus tampil, dan tidak boleh ada nama akun komentator.
