# Pedoman Coding Sentimen Manual

Dipakai untuk melabeli 200 komentar sampel di `data/labels/sampel_manual.csv`, kolom `label_manual`.

## Yang diukur

**Nada keseluruhan komentar**, yaitu perasaan yang terbaca dari komentar itu secara utuh. Yang diukur bukan sikap komentator terhadap pihak tertentu (rekrutan, perekrut, pemerintah, atau Rusia).

Alasannya: model IndoBERT yang dipakai juga mengukur nada. Kalau definisinya berbeda, akurasi model akan rendah karena salah ukur, bukan karena modelnya buruk.

## Tiga label

Tulis persis salah satu: `positif`, `negatif`, `netral`.

| Label | Artinya |
|---|---|
| `positif` | Nada senang, kagum, bangga, mendukung, berharap baik, berterima kasih |
| `negatif` | Nada sedih, marah, kecewa, takut, mengejek, mengkritik, menyalahkan |
| `netral` | Informasi, pertanyaan biasa, atau tidak ada nada yang jelas |

## Aturan khusus

1. **Sarkasme dan ejekan = `negatif`**, walaupun kata-katanya terdengar positif atau lucu.
2. **Komentar campur**: pilih nada yang dominan. Kalau benar-benar seimbang, pilih `netral`.
3. **Simpati atau doa untuk korban** ("semoga cepat pulang") = `positif` kalau nadanya berharap, `negatif` kalau nadanya sedih atau menyalahkan. Ikuti kata yang paling kuat.
4. **Pertanyaan**: `netral`, kecuali jelas mengejek (ikuti aturan 1).
5. **Jangan melihat label model** sebelum selesai melabeli. Label manual harus independen.
6. Ragu lebih dari 10 detik? Pilih yang paling masuk akal, lalu tulis komentar itu di catatan. Jumlah komentar yang meragukan juga dilaporkan.

## Contoh (dari riset 22 Des 2026)

| Komentar | Label | Alasan |
|---|---|---|
| "Apapun itu keputusan anda masuk kesana....satu hal yg pasti adalah anda punya nyali..!" | positif | Kagum |
| "Tentang nyali, Di negeri sendiri anda di ragukan,, di negeri orang anda di andalkan" | positif | Nada memuji, walau ada kritik tersirat; pujian dominan |
| "Lebih gacor dari tni ini mah udh batle profen beneran" | positif | Kagum (slang "gacor" = hebat) |
| "SAKING SUSAHNYA CARI KERJAAN DI INDONESIA. JUTAAN PENGANGGURAN..." | negatif | Marah, mengkritik |
| "kasihan keluarganya, pemerintah lalai" | negatif | Sedih dan menyalahkan |
| "dulu Kamboja skrng Rusia😹 besok apalagi" | negatif | Sarkasme (aturan 1) |
| "Daftar lewat KDMP bisa ga min?" | netral | Pertanyaan, tanpa nada jelas (kalau terbaca menyindir: negatif) |
| "46 WNI terdeteksi gabung militer Rusia menurut Kemlu" | netral | Informasi |
| "Dirusia cuma jadi tumbal rudal Ukraina" | negatif | Nada sinis dan pesimis |
