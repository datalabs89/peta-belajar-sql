# DATALABS · Latihan SQL

Game latihan SQL berbahasa Indonesia dalam satu berkas HTML, dengan **PostgreSQL sungguhan** di dalam peramban (lewat PGlite). Soal dikerjakan dengan menulis query, lalu dijalankan dan dinilai di mesin Postgres asli.

Bagian dari **DATALABS** — bersama [Peta Belajar SQL](README.md) sebagai kurikulumnya.

**Buka:** berkas `latihan-sql.html` (dua kali klik) — atau [index-game.html](index-game.html) bila repo ini disajikan lewat GitHub Pages.

Tidak perlu memasang apa pun, tidak perlu akun, tidak ada data yang dikirim ke mana pun.

## Yang membuatnya berbeda

Setiap jawaban diperiksa **dua kali**, pada dua basis data yang isinya berbeda:

| Hasil | Artinya |
|---|---|
| Lolos di dua-duanya | Query-nya benar-benar menghitung dari kolom |
| Lolos di satu saja | Ada angka, nama, atau tanggal yang ditulis langsung (hardcode) |
| Tidak lolos | Hasilnya belum sesuai |

Basis data kedua tidak ditampilkan di panel mana pun, jadi query yang "kebetulan benar" ketahuan. Untuk soal performa (tingkat 5), penilaiannya berbeda: yang diperiksa bukan hasil query, melainkan **rencana eksekusi** — apakah indeks yang kamu buat benar-benar dipakai Postgres.

## Isi

- **41 soal** dalam 6 tingkat: Fondasi (8), Agregasi & gabungan (9), Analisis (9), Pemodelan data (6), Performa (4), Mahir (5).
- Soal performa berjalan di basis data besar (~6.000 pesanan) yang dibangkitkan saat dibuka, supaya indeks dan `EXPLAIN` bermakna.
- Tingkat berikutnya terbuka setelah semua soal tingkat sebelumnya selesai.
- Petunjuk bertingkat (3 tingkat per soal), kunci jawaban yang bisa dibuka sendiri, dan tombol **Jalankan saja** untuk mencoba query tanpa dinilai.
- Editor dengan penyorot sintaks SQL, `Ctrl+Enter` untuk memeriksa, `Tab` menyisipkan spasi.
- Panel kamus data: skema, cuplikan isi tabel, dan tombol menukar tampilan ke basis data kedua.
- Kemajuan, draf jawaban, dan tingkat yang terbuka disimpan di peramban (localStorage).

### Rancangan antarmuka

- Target sentuh minimal 44 px di daftar soal; di layar sempit bilah tombol (Periksa, Petunjuk, …) menempel di tepi bawah supaya tidak perlu menggulir jauh.
- Di ponsel urutannya editor → daftar soal → tabel contoh: berpindah soal lebih sering dipakai daripada melihat data.
- Hasil pemeriksaan diumumkan ke pembaca layar (`aria-live`), status soal punya teks tersembunyi ("selesai"/"dikerjakan") di samping warnanya, dan setiap kontrol punya cincin fokus yang terlihat.
- Kontras teks 5,5:1 dan tombol 7,9:1, di atas ambang WCAG AA (4,5:1). Tema terang dan gelap dua-duanya diperiksa.
- Baris tabel berselang-seling warna dan tajuknya menempel saat tabel lebar digulir mendatar.
- Tidak ada emoji sebagai ikon; lambang gembok digambar sebagai SVG agar tidak berubah bentuk antarplatform dan tidak dibacakan aneh oleh pembaca layar.

## Mesin

[PGlite](https://pglite.dev) 0.6.3 — PostgreSQL asli yang dikompilasi ke WebAssembly — dimuat sebagai modul dari jsDelivr. Versinya dipatok, dan berkasnya diunduh browser saat halaman dibuka, jadi halaman perlu koneksi internet. Basis datanya berjalan di dalam tab; tidak ada server yang terlibat.

### Isolasi dan kecepatan

Basis data disimpan selama halaman terbuka, satu per kumpulan data. Ini aman karena **setiap percobaan dijalankan di dalam transaksi yang selalu dibatalkan**: pernyataanmu jalan, jawabannya dibaca, lalu `ROLLBACK`. Indeks yang kamu buat untuk soal performa karena itu hilang kembali, dan soal berikutnya tidak lulus gratis. Efeknya terukur: lima pemeriksaan soal performa 27 ms, sedangkan membangun ulang basis data besar tiap kali 4.480 ms — sekitar 90 kali lebih cepat dengan hasil yang sama.

### Batas yang perlu diketahui

Query yang sangat berat **membekukan tab** selama berjalan, dan batas waktu bawaan Postgres (`statement_timeout`) **tidak menolong** di PGlite: WebAssembly berjalan satu utas, jadi timer tidak bisa menyela eksekusi yang sedang berjalan. Terukur: cross join yang menghasilkan 400 juta baris tetap jalan 29 detik meski batasnya 500 ms, dan selama itu halaman tidak merender sama sekali.

Obatnya adalah **Web Worker yang bisa dimatikan dari luar** (worker dimatikan dari utas utama, jadi satu-satunya cara menghentikan query liar). Sudah diuji: di dalam worker, query liar mati dalam 6 detik dan halaman tetap merender — tetapi worker **hanya bisa dibuat bila halaman disajikan lewat http(s)**. Dibuka langsung dari cakram (`file://`), origin-nya "null" dan semua bentuk worker ditolak browser (blob klasik, blob modul, maupun `data:` URL), sehingga query liar tetap membekukan tab. Selama belum ada worker, jangan biarkan halaman ini terbuka dengan jawaban yang berisi `CROSS JOIN` antar tabel besar.

Untuk pengembangan lebih lanjut, keterbatasan ini bisa dipetakan sebagai berikut:

| Kemampuan | `file://` (buka dua kali klik) | http(s) (GitHub Pages) |
|---|---|---|
| Seluruh soal dan penilaian | jalan | jalan |
| Soal performa (indeks, `EXPLAIN`) | jalan | jalan |
| Verdict batas waktu (TLE) | belum | bisa, dengan worker |
| Tab tetap responsif saat query berat | belum | bisa, dengan worker |

## Berkas

| Berkas | Isi |
|---|---|
| `latihan-sql.html` | Halaman game (versi untuk dibuka langsung dari cakram) |
| `index-game.html` | Berkas yang sama, untuk disajikan lewat GitHub Pages |
| `index.html`, `peta-belajar-sql.html` | Peta belajar SQL (panduan kurikulum 6 tingkat) |
| `_sumber/` | Sumber pembangun game — lihat di bawah |

Versi sebelumnya memakai SQLite (`sql.js`); versi sekarang memakai PostgreSQL supaya SQL-nya sesuai dengan yang dipakai di pekerjaan nyata.

## Membangun ulang dan memverifikasi

Bank soal **tidak ditulis langsung ke HTML**: ia hidup di `_sumber/qbank.py`, diverifikasi lawan PostgreSQL, lalu diekspor ke `bank.json` dan disusun jadi halaman oleh `_sumber/generator.py`.

```
python _sumber/export_bank.py                 # qbank.py -> bank.json
cd _sumber/node && npm install                # sekali saja (PGlite untuk Node)
node verify_bank.mjs                          # semua kunci vs nilai harapan, Postgres asli
node verify_perf.mjs                          # soal performa: rencana eksekusi sebelum/sesudah
cd .. && python generator.py                  # bank.json -> latihan-sql.html + index-game.html
python test_page.py                           # uji fungsional di peramban (Chrome headless)
```

- `db.py` — skema dan dua set data (A yang dikerjakan, B untuk uji hardcode) plus basis data besar untuk soal performa.
- `qbank.py` — bank soal, kunci jawaban, dan nilai harapan yang dihitung dengan loop Python, terpisah dari query SQL-nya.
- `node/verify_bank.mjs` — menjalankan setiap kunci di PostgreSQL dan membandingkan dengan nilai harapan Python; juga memastikan nama kolom sesuai dan jawabannya deterministis.
- `node/verify_perf.mjs` — untuk soal performa, memastikan rencana eksekusi **berubah** setelah indeks dibuat (dan memastikan sebelum dijawab memang belum memakai indeks, supaya soal itu benar-benar menguji sesuatu).
- `generator.py` — menyatukan `bank.json` jadi satu berkas HTML mandiri.
- `test_page.py` — menguji halaman di peramban sungguhan: mesin menyala, 41 kunci lulus, jawaban hardcode ditolak, `COMMIT` pada soal transaksi ditolak, indeks diterima sedangkan query kosong ditolak, dan penyorot sintaks tidak membocorkan HTML.

Verifikasi berjalan di **dua mesin yang terpisah**: nilai harapan dihitung Python tanpa SQL, lalu query-nya dijalankan di PostgreSQL. Kalau keduanya berbeda, soalnya dianggap rusak dan prosesnya gagal.

## Catatan

- Datanya fiktif: penjualan ritel kecil (13 pelanggan, 8 produk, 22 pesanan). Beberapa hal sengaja cacat agar bisa jadi bahan soal, misalnya satu pelanggan tanpa kota, dua baris item tanpa harga satuan, dua pesanan yang totalnya tidak sama dengan jumlah barisnya, dan pesanan bertanggal masa depan.
- Setiap jawaban dijalankan di salinan basis data sekali pakai, jadi tabel tidak pernah berubah walau kamu menulis `COMMIT`.
- Tema mengikuti pengaturan sistem (terang/gelap).

## Lisensi

Bebas dipakai dan diubah untuk keperluan belajar.
