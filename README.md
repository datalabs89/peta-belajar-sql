# Peta Belajar SQL

Panduan belajar SQL berbahasa Indonesia, dari pemula sampai mahir, dalam satu halaman HTML mandiri.

Bagian dari **DATALABS** — bersama [Latihan SQL](README-game.md) sebagai tempat berlatihnya.

**Buka langsung:** <https://datalabs89.github.io/peta-belajar-sql/> · atau berkas [index.html](index.html) di repo ini.

## Isi

| Bagian | Keterangan |
|---|---|
| Enam tingkat | Fondasi → Agregasi & JOIN → Analisis (window) → Pemodelan data → Performa → Mahir, masing-masing dengan tanda selesai yang objektif |
| Contoh query | Satu tabel contoh yang sama dipakai di tiap tingkat, dari `SELECT` dasar sampai `EXPLAIN ANALYZE` |
| Daftar centang | 72 butir keterampilan dengan penghitung kemajuan; progres tersimpan di peramban (localStorage) |
| Sepuluh jebakan | Kesalahan yang tetap "jalan tanpa galat" tapi memberi angka salah |
| Rencana 16 minggu | Sekitar 130 jam, dengan hasil konkret per minggu |
| Empat proyek portofolio | Penjualan ritel, kohort/retensi, penyetelan performa, dan data layanan publik Indonesia |
| Direktori sumber | 106 sumber dalam 8 kategori: latihan interaktif, kursus, dokumentasi, blog & newsletter, kanal YouTube, buku, dataset (termasuk BPS dan Satu Data Indonesia), sertifikasi & komunitas |

## Berkas

- `index.html` — halaman panduan (versi yang disajikan GitHub Pages)
- `peta-belajar-sql.html` — berkas yang sama dengan nama asli; untuk dibuka langsung dari cakram lokal
- `latihan-sql.html` — **game latihan SQL**: 41 soal, jawaban ditulis sebagai query sungguhan lalu dijalankan di **PostgreSQL** di dalam peramban (PGlite). Lihat [README-game.md](README-game.md)
- `index-game.html` — game yang sama, untuk disajikan GitHub Pages
- `_sumber/` — sumber pembangun game (bank soal, kunci jawaban, penguji)

Keduanya berisi konten identik. Halaman tidak punya dependensi luar selain Google Fonts, jadi bisa dibuka tanpa koneksi internet (font jatuh ke sistem).

## Catatan

- Halaman tidak menyimpan apa pun ke server. Satu-satunya penyimpanan adalah localStorage untuk centang progres dan tab terakhir, dan itu hanya ada di peramban masing-masing.
- Beberapa tautan sumber mengarah ke platform pihak ketiga yang pernah mengubah atau menghentikan materinya. Kalau satu tautan tidak lagi sesuai, telusuri nama sumbernya.
- Tema mengikuti pengaturan sistem (terang/gelap).

## Lisensi

Bebas dipakai dan diubah untuk keperluan belajar.
