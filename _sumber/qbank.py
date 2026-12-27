"""Question bank, written in PostgreSQL.

Every question carries:
  kunci      the reference answer
  sel        the column names a correct answer should produce (checked
             case-insensitively; alias drift is a real habit to fix)
  verify     how the answer is judged:
               scalar   one cell
               rows     a result set, ordered True/False
               script   run the learner's script, then run expect_query
               struct   run the script, then check structure (index, constraint)
  expect_a   the right answer on fixture A, computed here with plain Python
  expect_b   same for fixture B   (perf questions have no counter-test)

The Python expectations are written as loops, NOT by running the reference
SQL. That independence is the point: verify.py runs the reference through a
separate engine and fails loudly when the two disagree.
"""

import db as _db

# ------------------------------------------------------------------ fixtures

def _load(rows):
    return {
        "pelanggan": {r[0]: {"id": r[0], "nama": r[1], "kota": r[2], "bergabung": r[3]} for r in rows["pelanggan"]},
        "produk": {r[0]: {"id": r[0], "nama": r[1], "kategori": r[2], "harga": r[3]} for r in rows["produk"]},
        "pesanan": [{"id": r[0], "cid": r[1], "tanggal": r[2], "status": r[3], "total": r[4]} for r in rows["pesanan"]],
        "item": [{"pid": r[0], "prodid": r[1], "jumlah": r[2], "harga": r[3]} for r in rows["item"]],
    }

A = _load(_db.rows_a())
B = _load(_db.rows_b())

NO_KOTA = "Belum diisi"


def _mo(d):
    return d[:7]


def _add_months(key, n):
    y, m = int(key[:4]), int(key[5:7]) + n
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return "%04d-%02d" % (y, m)


def _months_between(lo, hi):
    out, k = [], lo
    while k <= hi:
        out.append(k)
        k = _add_months(k, 1)
    return out


# --------------------------------------------------------------- level 1

def e_distinct_kota(f):
    return sorted({(p["kota"],) for p in f["pelanggan"].values()},
                  key=lambda t: (t[0] is not None, t[0] or ""))


def e_kopi(f):
    return sorted([(p["nama"], float(p["harga"])) for p in f["produk"].values() if "Kopi" in p["nama"]],
                  key=lambda t: (-t[1], t[0]))


def e_bukan_selesai(f):
    return (sum(1 for o in f["pesanan"] if o["status"] != "selesai"),)


def e_kota_kosong(f):
    return (sum(1 for p in f["pelanggan"].values() if p["kota"] is None),)


def e_urutan_pesanan(f):
    return sorted([(o["tanggal"], int(o["total"])) for o in f["pesanan"] if o["total"] >= 400000],
                  key=lambda t: (-t[1], t[0]))


def e_desember(f):
    return (sum(1 for o in f["pesanan"] if "2025-12-01" <= o["tanggal"] <= "2025-12-31"),)


def e_pelanggan_kota(f):
    g = {}
    for p in f["pelanggan"].values():
        k = p["kota"] if p["kota"] is not None else NO_KOTA
        g[k] = g.get(k, 0) + 1
    return sorted([(k, v) for k, v in g.items()], key=lambda t: (-t[1], t[0]))


def e_kutip(f):
    return sorted([(p["nama"],) for p in f["pelanggan"].values() if "'" in p["nama"]])


# --------------------------------------------------------------- level 2

def e_ringkas_kota(f):
    g = {}
    for o in f["pesanan"]:
        k = f["pelanggan"][o["cid"]]["kota"] or NO_KOTA
        cur = g.setdefault(k, [0, 0])
        cur[0] += 1
        cur[1] += o["total"]
    return sorted([(k, v[0], int(v[1])) for k, v in g.items()], key=lambda t: (-t[2], t[0]))


def e_tanpa_pesanan(f):
    punya = {o["cid"] for o in f["pesanan"]}
    return sorted([(p["id"], p["nama"]) for p in f["pelanggan"].values() if p["id"] not in punya])


def e_aktif(f):
    g = {}
    for o in f["pesanan"]:
        g[o["cid"]] = g.get(o["cid"], 0) + 1
    return sorted([(f["pelanggan"][c]["nama"], n) for c, n in g.items() if n >= 2],
                  key=lambda t: (-t[1], t[0]))


def e_harga_item(f):
    return (len(f["item"]), sum(1 for it in f["item"] if it["harga"] is not None))


def e_upper_kota(f):
    g = {}
    for p in f["pelanggan"].values():
        if p["kota"]:
            g[p["kota"].upper()] = g.get(p["kota"].upper(), 0) + 1
    return sorted(g.items())


def e_jual_kategori(f):
    g = {}
    for it in f["item"]:
        if it["harga"] is None:
            continue
        if next(o for o in f["pesanan"] if o["id"] == it["pid"])["status"] != "selesai":
            continue
        kat = f["produk"][it["prodid"]]["kategori"]
        g[kat] = g.get(kat, 0) + it["jumlah"] * float(it["harga"])
    return sorted([(k, float(v)) for k, v in g.items()])


def e_union(f):
    s = {(p["id"], p["nama"]) for p in f["pelanggan"].values()
         if p["kota"] == "Medan" or p["bergabung"] >= "2025-10-01"}
    return sorted(s, key=lambda t: t[1])


def e_stringagg(f):
    g = {}
    for p in f["pelanggan"].values():
        k = p["kota"] or NO_KOTA
        g.setdefault(k, []).append(p["nama"])
    return sorted([(k, ", ".join(sorted(v))) for k, v in g.items()])


def e_filter(f):
    return (len(f["pesanan"]),
            sum(1 for o in f["pesanan"] if o["status"] == "selesai"),
            sum(1 for o in f["pesanan"] if o["status"] == "batal"))


# --------------------------------------------------------------- level 3

def _bulanan(f):
    g = {}
    for o in f["pesanan"]:
        g[_mo(o["tanggal"])] = g.get(_mo(o["tanggal"]), 0) + o["total"]
    return g


def e_berjalan(f):
    g, tot, out = _bulanan(f), 0, []
    for k in sorted(g):
        tot += g[k]
        out.append((k, int(g[k]), int(tot)))
    return out


def e_tumbuh(f):
    g = _bulanan(f)
    ks, out = sorted(g), []
    for i, k in enumerate(ks):
        beda = None if i == 0 else g[k] - g[ks[i - 1]]
        out.append((k, int(g[k]), None if beda is None else int(beda)))
    return out


def e_row_number(f):
    rows = sorted(f["pesanan"], key=lambda o: (-o["total"], o["id"]))
    return [(o["id"], int(o["total"]), i + 1) for i, o in enumerate(rows)]


def e_dedup(f):
    best = {}
    for o in f["pesanan"]:
        cur = best.get(o["cid"])
        if cur is None or (o["tanggal"], o["id"]) > (cur["tanggal"], cur["id"]):
            best[o["cid"]] = o
    return sorted([(o["cid"], o["id"], o["tanggal"], int(o["total"])) for o in best.values()])


def e_eksis(f):
    g = {}
    for o in f["pesanan"]:
        g[o["cid"]] = g.get(o["cid"], 0) + 1
    return sorted([(f["pelanggan"][c]["nama"], n) for c, n in g.items()], key=lambda t: (-t[1], t[0]))


def e_berderet(f):
    ada = {_mo(o["tanggal"]) for o in f["pesanan"]}
    lo = min(o["tanggal"] for o in f["pesanan"])
    hi = max(o["tanggal"] for o in f["pesanan"])
    return [(k,) for k in _months_between(_mo(lo), _mo(hi)) if k not in ada]


def e_kohort(f):
    first = {}
    for o in f["pesanan"]:
        c = o["cid"]
        first[c] = min(first.get(c, "9999-99"), _mo(o["tanggal"]))
    g = {}
    for o in f["pesanan"]:
        ko = first[o["cid"]]
        p = (_mo(o["tanggal"])[:4], _mo(o["tanggal"])[5:7])
        q = (ko[:4], ko[5:7])
        per = (int(p[0]) - int(q[0])) * 12 + (int(p[1]) - int(q[1]))
        g.setdefault(ko, {}).setdefault(per, set()).add(o["cid"])
    out = []
    for ko in sorted(g):
        for per in sorted(g[ko]):
            out.append((ko, per, len(g[ko][per])))
    return out


def e_keranjang(f):
    lint = {}
    for it in f["item"]:
        lint.setdefault(it["pid"], set()).add(it["prodid"])
    g = {}
    for ps in lint.values():
        ps = sorted(ps)
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                g[(ps[i], ps[j])] = g.get((ps[i], ps[j]), 0) + 1
    rows = [(f["produk"][a]["nama"], f["produk"][b]["nama"], n) for (a, b), n in g.items() if n >= 2]
    return sorted(rows, key=lambda t: (-t[2], t[0], t[1]))


def e_kueri_dua_kali(f):
    g = {}
    for o in f["pesanan"]:
        g[o["cid"]] = g.get(o["cid"], 0) + 1
    if not g:
        return []
    rata = sum(g.values()) / len(g)
    return sorted([(f["pelanggan"][c]["nama"], n) for c, n in g.items() if n > rata],
                  key=lambda t: (-t[1], t[0]))


# --------------------------------------------------------------- level 4

def e_tipe_kolom(f):
    return [("harga", "numeric"), ("id", "integer"), ("kategori", "text"), ("nama", "text")]


def e_terlalu_baru(f):
    return sorted([(o["id"], o["tanggal"]) for o in f["pesanan"] if o["tanggal"] > "2026-07-01"])


def e_view(f):
    g = {}
    for it in f["item"]:
        if it["harga"] is None:
            continue
        kat = f["produk"][it["prodid"]]["kategori"]
        g[kat] = g.get(kat, 0) + it["jumlah"] * float(it["harga"])
    return sorted([(k, float(v)) for k, v in g.items()], key=lambda t: (-t[1], t[0]))


def e_total_baris(f):
    return (len(f["pesanan"]), int(sum(o["total"] for o in f["pesanan"])))


def e_kolom_baru(f):
    return (len(f["pelanggan"]),)


# --------------------------------------------------------------- level 6

def e_hierarki(f):
    anak = {}
    for p in f["pelanggan"].values():
        if p["kota"]:
            anak.setdefault(p["kota"], []).append(p["nama"])
    out = []
    for kota in sorted(anak):
        out.append((kota, 1, kota))
        for nama in sorted(anak[kota]):
            out.append((nama, 2, kota))
    return out


def e_median(f):
    g = {}
    for o in f["pesanan"]:
        g.setdefault(o["cid"], []).append(o["total"])
    out = []
    for c in sorted(g):
        v = sorted(g[c])
        n = len(v)
        med = v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2
        out.append((c, float(med)))
    return out


def e_item_lengkap(f):
    punya = {(it["pid"], it["prodid"]) for it in f["item"]}
    perlu = {(o["id"], p["id"]) for o in f["pesanan"] for p in f["produk"].values()}
    return [(a, b) for a, b in sorted(perlu - punya)]


def e_json(f):
    return (sum(1 for o in f["pesanan"] if o["tanggal"][:4] == "2026"),)


# --------------------------------------------------------------------- bank

Q = [

# ===================== LEVEL 1
dict(id="l1-kota-pelanggan", level=1, judul="Kota mana saja yang terpakai?",
     tanya="Tampilkan setiap kota tempat pelanggan berada, masing-masing sekali. Pelanggan yang kotanya belum diisi tetap ikut.",
     sel=["kota"],
     kunci="SELECT DISTINCT kota FROM pelanggan",
     verify=dict(kind="rows", ordered=False),
     expect_a=e_distinct_kota(A), expect_b=e_distinct_kota(B),
     hint=["Kolomnya `kota` di tabel `pelanggan`.",
           "Satu kota muncul berkali-kali kalau tidak ada yang membuang kembar.",
           "`DISTINCT` membuang baris kembar. Baris yang isinya `NULL` tetap ikut dan muncul sekali."]),

dict(id="l1-kopi", level=1, judul="Produk kopi, termahal dulu",
     tanya="Tampilkan `nama` dan `harga` produk yang namanya mengandung kata \"Kopi\", diurutkan dari harga tertinggi.",
     sel=["nama", "harga"],
     kunci="SELECT nama, harga FROM produk WHERE nama LIKE '%Kopi%' ORDER BY harga DESC",
     verify=dict(kind="rows", ordered=True),
     expect_a=e_kopi(A), expect_b=e_kopi(B),
     hint=["Pencarian pola memakai `LIKE`, dengan `%` sebagai pengganti apa pun.",
           "Pola \"mengandung Kopi\" adalah `'%Kopi%'`. Di Postgres ada juga `ILIKE` yang mengabaikan besar-kecil huruf.",
           "Urutkan turun: `ORDER BY harga DESC`."]),

dict(id="l1-bukan-selesai", level=1, judul="Berapa pesanan yang tidak selesai?",
     tanya="Hitung banyaknya pesanan yang statusnya bukan 'selesai'. Jawaban: satu angka.",
     sel=["jumlah"],
     kunci="SELECT COUNT(*) AS jumlah FROM pesanan WHERE status <> 'selesai'",
     verify=dict(kind="scalar"),
     expect_a=e_bukan_selesai(A), expect_b=e_bukan_selesai(B),
     hint=["Saring dulu dengan `WHERE`, baru hitung.",
           "\"Tidak sama dengan\" ditulis `<>` (boleh juga `!=`).",
           "Semua status terisi, jadi tidak ada baris kosong yang perlu dikhawatirkan di sini."]),

dict(id="l1-kota-kosong", level=1, judul="Pelanggan tanpa kota",
     tanya="Hitung berapa pelanggan yang kolom kotanya belum diisi. Jawaban: satu angka.",
     sel=["jumlah"],
     kunci="SELECT COUNT(*) AS jumlah FROM pelanggan WHERE kota IS NULL",
     verify=dict(kind="scalar"),
     expect_a=e_kota_kosong(A), expect_b=e_kota_kosong(B),
     hint=["\"Belum diisi\" bukan teks kosong dan bukan angka nol. Nilainya `NULL`.",
           "`= NULL` tidak pernah benar. Pakai `IS NULL`."]),

dict(id="l1-urutan-pesanan", level=1, judul="Pesanan besar, terbesar dulu",
     tanya="Tampilkan `tanggal` dan `total` pesanan yang totalnya minimal 400000, dari total terbesar.",
     sel=["tanggal", "total"],
     kunci="SELECT tanggal, total FROM pesanan WHERE total >= 400000 ORDER BY total DESC",
     verify=dict(kind="rows", ordered=True),
     expect_a=e_urutan_pesanan(A), expect_b=e_urutan_pesanan(B),
     hint=["Bandingkan kolom `total` dengan 400000 memakai `>=`.",
           "Kolom `tanggal` bertipe `date`, jadi bisa dibandingkan sebagai tanggal, bukan teks."]),

dict(id="l1-bulan-desember", level=1, judul="Pesanan Desember 2025",
     tanya="Hitung pesanan yang tanggalnya di bulan Desember 2025. Jawaban: satu angka.",
     sel=["jumlah"],
     kunci=("SELECT COUNT(*) AS jumlah FROM pesanan "
            "WHERE tanggal BETWEEN DATE '2025-12-01' AND DATE '2025-12-31'"),
     verify=dict(kind="scalar"),
     expect_a=e_desember(A), expect_b=e_desember(B),
     hint=["`tanggal` bertipe `date`; tulis tanggalnya sebagai `DATE '2025-12-01'`.",
           "`BETWEEN a AND b` sama dengan `>= a AND <= b`."]),

dict(id="l1-pelanggan-kota", level=1, judul="Sebaran pelanggan per kota",
     tanya=("Hitung jumlah pelanggan per kota. Yang kotanya belum diisi tetap dihitung, dengan nama kota "
            "'Belum diisi'. Urutkan dari jumlah terbanyak lalu nama kota menaik."),
     sel=["kota", "jumlah"],
     kunci=("SELECT COALESCE(kota, 'Belum diisi') AS kota, COUNT(*) AS jumlah\n"
            "FROM pelanggan GROUP BY kota ORDER BY jumlah DESC, kota ASC"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_pelanggan_kota(A), expect_b=e_pelanggan_kota(B),
     hint=["Hitung per kelompok dengan `GROUP BY kota` dan `COUNT(*)`.",
           "`COALESCE(kota, 'Belum diisi')` mengganti nilai kosong dengan teks pengganti.",
           "`ORDER BY jumlah DESC, kota ASC` mengurutkan memakai hasil hitungannya."]),

dict(id="l1-teks-kutip", level=1, judul="Nama yang mengandung tanda kutip",
     tanya="Tampilkan nama pelanggan yang namanya mengandung tanda kutip tunggal ('). Urut menaik.",
     sel=["nama"],
     kunci="SELECT nama FROM pelanggan WHERE nama LIKE '%''%' ORDER BY nama",
     verify=dict(kind="rows", ordered=True),
     expect_a=e_kutip(A), expect_b=e_kutip(B),
     hint=["Di dalam teks yang dibatasi kutip tunggal, satu kutip tunggal ditulis dua kali.",
           "Jadi polanya menjadi `'%''%'`."]),

# ===================== LEVEL 2
dict(id="l2-ringkas-kota", level=2, judul="Jumlah dan nilai pesanan per kota",
     tanya=("Untuk tiap kota pelanggan, tampilkan banyak pesanan dan jumlah nilainya. Pelanggan tanpa kota masuk "
            "kelompok 'Belum diisi'. Ikutkan semua status. Urutkan dari nilai terbesar."),
     sel=["kota", "jumlah_pesanan", "nilai"],
     kunci=("SELECT COALESCE(p.kota, 'Belum diisi') AS kota,\n"
            "       COUNT(*) AS jumlah_pesanan,\n"
            "       SUM(o.total) AS nilai\n"
            "FROM pelanggan p JOIN pesanan o ON o.pelanggan_id = p.id\n"
            "GROUP BY p.kota ORDER BY nilai DESC, kota ASC"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_ringkas_kota(A), expect_b=e_ringkas_kota(B),
     hint=["Gabungkan `pelanggan` dengan `pesanan` memakai `JOIN ... ON`.",
           "`JOIN` biasa hanya menyisakan pasangan yang cocok.",
           "`SUM(o.total)` menjumlahkan kolom dari tabel pesanan."]),

dict(id="l2-tanpa-pesanan", level=2, judul="Pelanggan yang belum pernah memesan",
     tanya="Tampilkan `id` dan `nama` pelanggan yang belum punya satu pun pesanan, urut menurut id.",
     sel=["id", "nama"],
     kunci=("SELECT p.id, p.nama FROM pelanggan p\n"
            "LEFT JOIN pesanan o ON o.pelanggan_id = p.id\n"
            "WHERE o.id IS NULL ORDER BY p.id"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_tanpa_pesanan(A), expect_b=e_tanpa_pesanan(B),
     hint=["`JOIN` biasa menyembunyikan pelanggan tanpa pesanan — justru itu yang dicari.",
           "`LEFT JOIN` menyisakan semua baris kiri; yang tanpa pasangan mendapat `NULL` di kolom kanan.",
           "Saring dengan `WHERE o.id IS NULL`."]),

dict(id="l2-pelanggan-aktif", level=2, judul="Pelanggan dengan dua pesanan atau lebih",
     tanya="Tampilkan `nama` pelanggan dan banyaknya pesanan, hanya yang pesanannya dua atau lebih. Urut dari terbanyak.",
     sel=["nama", "jumlah"],
     kunci=("SELECT p.nama, COUNT(*) AS jumlah FROM pelanggan p\n"
            "JOIN pesanan o ON o.pelanggan_id = p.id\n"
            "GROUP BY p.id, p.nama HAVING COUNT(*) >= 2 ORDER BY jumlah DESC, p.nama ASC"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_aktif(A), expect_b=e_aktif(B),
     hint=["Urutan kerja: `WHERE` dulu, lalu `GROUP BY`, lalu `HAVING`.",
           "Syarat pada hasil hitungan tidak boleh di `WHERE`; tempatnya di `HAVING`."]),

dict(id="l2-harga-item", level=2, judul="Baris item: semua, dan yang harganya tercatat",
     tanya=("Dari `item_pesanan`, tampilkan dua angka: banyaknya baris seluruhnya, dan banyaknya baris yang harga "
            "satuannya tercatat."),
     sel=["baris", "ada_harga"],
     kunci="SELECT COUNT(*) AS baris, COUNT(harga_satuan) AS ada_harga FROM item_pesanan",
     verify=dict(kind="scalar", cols=2),
     expect_a=e_harga_item(A), expect_b=e_harga_item(B),
     hint=["`COUNT(*)` menghitung baris, termasuk yang sebagian kolomnya kosong.",
           "`COUNT(kolom)` menghitung hanya baris di mana kolom itu ada isinya.",
           "Selisih keduanya adalah jumlah baris yang harganya belum tercatat."]),

dict(id="l2-upper-kota", level=2, judul="Nama kota dalam huruf besar",
     tanya=("Tampilkan nama kota dalam huruf besar beserta jumlah pelanggannya. Pelanggan tanpa kota tidak diikutkan. "
            "Urut menurut nama kota."),
     sel=["kota", "jumlah"],
     kunci=("SELECT UPPER(kota) AS kota, COUNT(*) AS jumlah FROM pelanggan\n"
            "WHERE kota IS NOT NULL GROUP BY kota ORDER BY kota ASC"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_upper_kota(A), expect_b=e_upper_kota(B),
     hint=["`UPPER(kota)` mengubah teks jadi huruf besar.",
           "Buang pelanggan tanpa kota sebelum mengelompokkan."]),

dict(id="l2-jual-kategori", level=2, judul="Nilai penjualan per kategori",
     tanya=("Hitung nilai penjualan tiap kategori produk dari pesanan berstatus 'selesai'. Nilai satu baris item = "
            "jumlah kali harga satuan. Baris yang harga satuannya kosong tidak ikut dihitung. Urut menurut kategori."),
     sel=["kategori", "nilai"],
     kunci=("SELECT pr.kategori, SUM(it.jumlah * it.harga_satuan) AS nilai\n"
            "FROM item_pesanan it\n"
            "JOIN produk pr ON pr.id = it.produk_id\n"
            "JOIN pesanan o ON o.id = it.pesanan_id\n"
            "WHERE o.status = 'selesai' GROUP BY pr.kategori ORDER BY pr.kategori ASC"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_jual_kategori(A), expect_b=e_jual_kategori(B),
     hint=["Butuh tiga tabel: item menentukan jumlah, produk menentukan kategori, pesanan menentukan status.",
           "Nilai baris = `jumlah * harga_satuan`. Kalau harganya kosong, hasil kalinya kosong dan `SUM` melewatinya.",
           "`harga_satuan` bertipe `numeric`, jadi hasilnya pecahan yang presisi."]),

dict(id="l2-union-pelanggan", level=2, judul="Gabungan dua kelompok pelanggan",
     tanya=("Tampilkan `id` dan `nama` pelanggan yang kotanya Medan, digabung dengan yang bergabung pada 2025-10-01 "
            "atau setelahnya. Tiap orang muncul sekali, urut menurut nama."),
     sel=["id", "nama"],
     kunci=("SELECT id, nama FROM pelanggan WHERE kota = 'Medan'\n"
            "UNION\n"
            "SELECT id, nama FROM pelanggan WHERE bergabung >= DATE '2025-10-01'\n"
            "ORDER BY nama ASC"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_union(A), expect_b=e_union(B),
     hint=["Dua hasil disatukan dengan `UNION`.",
           "`UNION` membuang baris kembar; `UNION ALL` membiarkannya.",
           "Satu `ORDER BY` di akhir mengurutkan hasil gabungannya."]),

dict(id="l2-stringagg", level=2, judul="Daftar nama per kota dalam satu baris",
     tanya=("Tampilkan tiap kota dan daftar nama pelanggannya dipisah koma, nama-nama itu urut menaik di dalam "
            "daftarnya. Pelanggan tanpa kota masuk 'Belum diisi'. Urut menurut nama kota."),
     sel=["kota", "anggota"],
     kunci=("SELECT COALESCE(kota, 'Belum diisi') AS kota,\n"
            "       string_agg(nama, ', ' ORDER BY nama) AS anggota\n"
            "FROM pelanggan GROUP BY kota ORDER BY kota ASC"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_stringagg(A), expect_b=e_stringagg(B),
     hint=["`string_agg(nama, ', ')` menggabungkan teks beberapa baris menjadi satu.",
           "Di dalam kurung boleh ada `ORDER BY` supaya isi daftarnya juga terurut."]),

dict(id="l2-filter", level=2, judul="Tiga hitungan dalam satu query",
     tanya=("Tampilkan tiga angka dalam satu baris: seluruh pesanan, yang berstatus 'selesai', dan yang 'batal'."),
     sel=["semua", "selesai", "batal"],
     kunci=("SELECT COUNT(*) AS semua,\n"
            "       COUNT(*) FILTER (WHERE status = 'selesai') AS selesai,\n"
            "       COUNT(*) FILTER (WHERE status = 'batal') AS batal\n"
            "FROM pesanan"),
     verify=dict(kind="scalar", cols=3),
     expect_a=e_filter(A), expect_b=e_filter(B),
     hint=["Menghitung dengan syarat bisa ditulis sebagai `COUNT(*) FILTER (WHERE syarat)`.",
           "Cara lain memakai `SUM(CASE WHEN ... THEN 1 ELSE 0 END)`, tetapi `FILTER` lebih terbaca."]),

# ===================== LEVEL 3
dict(id="l3-berjalan", level=3, judul="Total berjalan per bulan",
     tanya=("Hitung total pesanan tiap bulan, lalu jumlahkan berjalan dari bulan pertama. Urut menurut bulan "
            "menaik. Nama bulan berformat 'YYYY-MM'."),
     sel=["bulan", "nilai_bulan", "total_berjalan"],
     kunci=("WITH bulanan AS (\n"
            "  SELECT to_char(tanggal, 'YYYY-MM') AS bulan, SUM(total) AS nilai\n"
            "  FROM pesanan GROUP BY 1\n"
            ")\n"
            "SELECT bulan, nilai AS nilai_bulan,\n"
            "       SUM(nilai) OVER (ORDER BY bulan) AS total_berjalan\n"
            "FROM bulanan ORDER BY bulan"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_berjalan(A), expect_b=e_berjalan(B),
     hint=["`to_char(tanggal, 'YYYY-MM')` mengubah tanggal jadi teks bulan.",
           "Hitung total per bulan di dalam `WITH ... AS (...)`, baru jumlahkan berjalan.",
           "`SUM(nilai) OVER (ORDER BY bulan)` menjumlahkan dari baris pertama sampai baris ini."]),

dict(id="l3-tumbuh", level=3, judul="Selisih terhadap bulan sebelumnya",
     tanya=("Tampilkan total pesanan tiap bulan dan selisihnya terhadap bulan sebelumnya. Bulan pertama selisihnya "
            "kosong. Nama bulan berformat 'YYYY-MM', urut menaik."),
     sel=["bulan", "nilai", "selisih"],
     kunci=("WITH bulanan AS (\n"
            "  SELECT to_char(tanggal, 'YYYY-MM') AS bulan, SUM(total) AS nilai\n"
            "  FROM pesanan GROUP BY 1\n"
            ")\n"
            "SELECT bulan, nilai, nilai - LAG(nilai) OVER (ORDER BY bulan) AS selisih\n"
            "FROM bulanan ORDER BY bulan"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_tumbuh(A), expect_b=e_tumbuh(B),
     hint=["`LAG(kolom)` mengambil nilai dari baris sebelumnya di dalam urutan jendela.",
           "Bulan pertama tidak punya baris sebelumnya, jadi `LAG` menghasilkan `NULL`."]),

dict(id="l3-peringkat-pesanan", level=3, judul="Nomor urut pesanan terbesar",
     tanya=("Beri nomor urut semua pesanan, dari total terbesar. Kalau totalnya sama, id yang lebih kecil dulu."),
     sel=["id", "total", "peringkat"],
     kunci=("SELECT id, total,\n"
            "       ROW_NUMBER() OVER (ORDER BY total DESC, id ASC) AS peringkat\n"
            "FROM pesanan ORDER BY peringkat"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_row_number(A), expect_b=e_row_number(B),
     hint=["Fungsi jendela memakai `OVER (...)`.",
           "`ROW_NUMBER()` selalu memberi nomor berbeda; `RANK()` memberi nomor sama untuk nilai sama.",
           "Susunan di dalam `OVER` menentukan urutannya."]),

dict(id="l3-dedup", level=3, judul="Pesanan terakhir tiap pelanggan",
     tanya=("Ambil satu pesanan terakhir untuk tiap pelanggan. Kalau ada dua di tanggal yang sama, ambil id yang "
            "lebih besar. Urut menurut id pelanggan."),
     sel=["pelanggan_id", "id", "tanggal", "total"],
     kunci=("WITH bernomor AS (\n"
            "  SELECT pelanggan_id, id, tanggal, total,\n"
            "         ROW_NUMBER() OVER (PARTITION BY pelanggan_id\n"
            "                            ORDER BY tanggal DESC, id DESC) AS rn\n"
            "  FROM pesanan\n"
            ")\n"
            "SELECT pelanggan_id, id, tanggal, total FROM bernomor WHERE rn = 1\n"
            "ORDER BY pelanggan_id"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_dedup(A), expect_b=e_dedup(B),
     hint=["Beri nomor di dalam tiap pelanggan, lalu ambil nomor satu.",
           "`PARTITION BY pelanggan_id ORDER BY tanggal DESC, id DESC` menaruh yang terbaru di nomor satu.",
           "Fungsi jendela tidak bisa disaring langsung di `WHERE`; bungkus dulu jadi CTE."]),

dict(id="l3-eksis", level=3, judul="Pelanggan yang pernah memesan",
     tanya=("Tampilkan nama pelanggan yang punya paling sedikit satu pesanan beserta banyaknya pesanan. Urut dari "
            "terbanyak, lalu nama."),
     sel=["nama", "jumlah"],
     kunci=("SELECT p.nama,\n"
            "       (SELECT COUNT(*) FROM pesanan o WHERE o.pelanggan_id = p.id) AS jumlah\n"
            "FROM pelanggan p\n"
            "WHERE EXISTS (SELECT 1 FROM pesanan o WHERE o.pelanggan_id = p.id)\n"
            "ORDER BY jumlah DESC, p.nama ASC"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_eksis(A), expect_b=e_eksis(B),
     hint=["`EXISTS` bernilai benar kalau subkueri mengembalikan paling sedikit satu baris.",
           "Subkueri di `WHERE` boleh menyebut kolom dari tabel luar.",
           "`EXISTS` berhenti begitu menemukan satu baris; `IN` harus menyusun seluruh daftarnya."]),

dict(id="l3-berderet", level=3, judul="Bulan yang tidak punya pesanan",
     tanya=("Buat deret bulan dari bulan pesanan paling awal sampai paling akhir, lalu tampilkan bulan-bulan yang "
            "tidak punya satu pun pesanan. Format 'YYYY-MM', urut menaik."),
     sel=["bulan"],
     kunci=("SELECT to_char(g, 'YYYY-MM') AS bulan\n"
            "FROM generate_series(\n"
            "       (SELECT date_trunc('month', MIN(tanggal)) FROM pesanan),\n"
            "       (SELECT date_trunc('month', MAX(tanggal)) FROM pesanan),\n"
            "       interval '1 month') AS g\n"
            "WHERE to_char(g, 'YYYY-MM') NOT IN (SELECT to_char(tanggal, 'YYYY-MM') FROM pesanan)\n"
            "ORDER BY bulan"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_berderet(A), expect_b=e_berderet(B),
     hint=["Bulan tidak muncul di tabel karena memang tidak ada barisnya, jadi barisnya harus dibuat dulu.",
           "`generate_series` di Postgres bisa membangkitkan deret tanggal dengan langkah `interval '1 month'`.",
           "`date_trunc('month', tanggal)` membulatkan tanggal ke awal bulannya."]),

dict(id="l3-kohort", level=3, judul="Retensi kohort",
     tanya=("Untuk tiap kohort (bulan pesanan pertama seorang pelanggan), hitung berapa pelanggan kohort itu yang "
            "punya pesanan pada bulan ke-0, ke-1, dan seterusnya. Tampilkan bulan kohort, jarak bulan (periode), dan "
            "jumlah pelanggan unik. Urut menurut kohort lalu periode."),
     sel=["kohort", "periode", "jumlah"],
     kunci=("WITH kohort AS (\n"
            "  SELECT pelanggan_id, MIN(date_trunc('month', tanggal)) AS bulan_kohort\n"
            "  FROM pesanan GROUP BY pelanggan_id\n"
            "),\n"
            "aktivitas AS (\n"
            "  SELECT k.bulan_kohort,\n"
            "         ((EXTRACT(YEAR  FROM o.tanggal) - EXTRACT(YEAR  FROM k.bulan_kohort)) * 12\n"
            "        + (EXTRACT(MONTH FROM o.tanggal) - EXTRACT(MONTH FROM k.bulan_kohort)))::int AS periode,\n"
            "         o.pelanggan_id\n"
            "  FROM pesanan o JOIN kohort k ON k.pelanggan_id = o.pelanggan_id\n"
            ")\n"
            "SELECT to_char(bulan_kohort, 'YYYY-MM') AS kohort, periode,\n"
            "       COUNT(DISTINCT pelanggan_id) AS jumlah\n"
            "FROM aktivitas GROUP BY 1, 2 ORDER BY 1, 2"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_kohort(A), expect_b=e_kohort(B),
     hint=["Kohort ditentukan sekali per pelanggan: bulan pesanan pertamanya.",
           "Periode = selisih bulan antara tanggal pesanan dan bulan kohort: `(tahun2-tahun1)*12 + (bulan2-bulan1)`.",
           "`COUNT(DISTINCT pelanggan_id)` menghitung orang, bukan baris, karena satu orang bisa pesan berkali-kali."]),

dict(id="l3-keranjang", level=3, judul="Produk yang sering dibeli bersama",
     tanya=("Cari pasangan produk berbeda yang muncul dalam pesanan yang sama, minimal dua kali. Tampilkan nama "
            "kedua produk dan frekuensinya. Urut dari tersering, lalu nama pertama, lalu nama kedua."),
     sel=["produk_1", "produk_2", "frekuensi"],
     kunci=("WITH pasangan AS (\n"
            "  SELECT a.produk_id AS p1, b.produk_id AS p2\n"
            "  FROM item_pesanan a JOIN item_pesanan b\n"
            "    ON a.pesanan_id = b.pesanan_id AND a.produk_id < b.produk_id\n"
            ")\n"
            "SELECT pr1.nama AS produk_1, pr2.nama AS produk_2, COUNT(*) AS frekuensi\n"
            "FROM pasangan\n"
            "JOIN produk pr1 ON pr1.id = pasangan.p1\n"
            "JOIN produk pr2 ON pr2.id = pasangan.p2\n"
            "GROUP BY pasangan.p1, pasangan.p2, pr1.nama, pr2.nama HAVING COUNT(*) >= 2\n"
            "ORDER BY frekuensi DESC, produk_1 ASC, produk_2 ASC"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_keranjang(A), expect_b=e_keranjang(B),
     hint=["Gabungkan tabel item dengan dirinya sendiri: satu sisi jadi produk pertama, sisi lain produk kedua.",
           "`a.produk_id < b.produk_id` mencegah pasangan terhitung dua kali.",
           "Hitung hanya pasangan yang muncul minimal dua kali dengan `HAVING`."]),

dict(id="l3-kueri-dua-kali", level=3, judul="Pelanggan di atas rata-rata jumlah pesanan",
     tanya=("Hitung rata-rata banyaknya pesanan per pelanggan, lalu tampilkan pelanggan yang jumlah pesanannya di "
            "atas rata-rata itu. Urut dari pesanan terbanyak, lalu nama."),
     sel=["nama", "jumlah"],
     kunci=("WITH per_pelanggan AS (\n"
            "  SELECT pelanggan_id, COUNT(*) AS jumlah FROM pesanan GROUP BY pelanggan_id\n"
            "),\n"
            "rata AS (SELECT AVG(jumlah) AS nilai FROM per_pelanggan)\n"
            "SELECT p.nama, pp.jumlah\n"
            "FROM per_pelanggan pp\n"
            "JOIN pelanggan p ON p.id = pp.pelanggan_id\n"
            "CROSS JOIN rata\n"
            "WHERE pp.jumlah > rata.nilai\n"
            "ORDER BY pp.jumlah DESC, p.nama ASC"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_kueri_dua_kali(A), expect_b=e_kueri_dua_kali(B),
     hint=["Satu CTE berisi hitungan per pelanggan, CTE lain berisi rata-ratanya.",
           "Rata-rata di sini adalah rata-rata banyaknya pesanan per pelanggan, bukan rata-rata nilai pesanan.",
           "`CROSS JOIN` menyilangkan hasil rata-rata ke setiap baris supaya bisa dibandingkan."]),

# ===================== LEVEL 4
dict(id="l4-tipe-kolom", level=4, judul="Tipe data yang dipilih",
     tanya=("Tampilkan nama kolom dan tipe datanya untuk tabel `produk`, urut menurut nama kolom."),
     sel=["column_name", "data_type"],
     kunci=("SELECT column_name, data_type FROM information_schema.columns\n"
            "WHERE table_name = 'produk' ORDER BY column_name"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_tipe_kolom(A), expect_b=e_tipe_kolom(B),
     hint=["Postgres menyimpan metadata kolom di `information_schema.columns`.",
           "`harga` bertipe `numeric`, bukan `float`: uang tidak boleh kehilangan presisi.",
           "Urutkan menurut `column_name`."]),

dict(id="l4-view-kategori", level=4, judul="Simpan ringkasan sebagai view",
     tanya=("Buat view bernama `v_kategori` berisi kategori produk dan nilai penjualannya (hanya baris yang harga "
            "satuannya tercatat). Pemeriksa akan menanyakan isi view itu sendiri."),
     sel=["kategori", "nilai"],
     kunci=("CREATE VIEW v_kategori AS\n"
            "SELECT pr.kategori AS kategori, SUM(it.jumlah * it.harga_satuan) AS nilai\n"
            "FROM item_pesanan it JOIN produk pr ON pr.id = it.produk_id\n"
            "WHERE it.harga_satuan IS NOT NULL GROUP BY pr.kategori"),
     verify=dict(kind="script", ordered=True,
                 expect_query="SELECT kategori, nilai FROM v_kategori ORDER BY nilai DESC, kategori ASC"),
     expect_a=e_view(A), expect_b=e_view(B),
     hint=["View adalah query tersimpan yang bisa dipanggil seperti tabel.",
           "Bentuknya `CREATE VIEW nama AS SELECT ...`.",
           "Tulis view-nya saja; pemeriksa yang akan menjalankan `SELECT` ke atasnya."]),

dict(id="l4-jebakan-tanggal", level=4, judul="Transaksi bertanggal masa depan",
     tanya=("Sebagian transaksi bertanggal setelah 1 Juli 2026, yang biasanya berarti kesalahan saat memuat data. "
            "Tampilkan `id` dan `tanggal` pesanan seperti itu, urut menurut tanggal."),
     sel=["id", "tanggal"],
     kunci="SELECT id, tanggal FROM pesanan WHERE tanggal > DATE '2026-07-01' ORDER BY tanggal",
     verify=dict(kind="rows", ordered=True),
     expect_a=e_terlalu_baru(A), expect_b=e_terlalu_baru(B),
     hint=["\"Setelah 1 Juli 2026\" berarti `>`.",
           "Pemeriksaan sederhana seperti ini sebaiknya dijalankan setiap kali data baru masuk."]),

dict(id="l4-transaksi", level=4, judul="Transaksi yang membatalkan dirinya sendiri",
     tanya=("Jalankan satu transaksi: masukkan satu pesanan (id 999) untuk pelanggan id 1, tanggal '2026-04-05', "
            "status 'proses', total 100000, lalu batalkan seluruh transaksi itu. Setelah itu tampilkan banyaknya "
            "seluruh baris `pesanan` dan jumlah seluruh totalnya."),
     sel=["jumlah", "nilai"],
     kunci=("BEGIN;\n"
            "INSERT INTO pesanan (id, pelanggan_id, tanggal, status, total)\n"
            "VALUES (999, 1, DATE '2026-04-05', 'proses', 100000);\n"
            "ROLLBACK;"),
     verify=dict(kind="script", expect_query="SELECT COUNT(*) AS jumlah, SUM(total) AS nilai FROM pesanan"),
     expect_a=e_total_baris(A), expect_b=e_total_baris(B),
     hint=["`BEGIN` membuka transaksi; `COMMIT` menyimpan; `ROLLBACK` membatalkan.",
           "Kalau kamu memakai `COMMIT`, pesanan baru ikut tersimpan dan jumlah barisnya bertambah.",
           "Yang diuji: tabel `pesanan` harus kembali persis seperti semula."]),

dict(id="l4-kolom-baru", level=4, judul="Menambah kolom dengan aman",
     tanya=("Tambahkan kolom `aktif` bertipe `boolean`, wajib diisi, dengan nilai bawaan `true`, ke tabel "
            "`pelanggan`. Lalu tampilkan berapa pelanggan yang aktif."),
     sel=["jumlah"],
     kunci=("ALTER TABLE pelanggan ADD COLUMN aktif boolean NOT NULL DEFAULT true;\n"
            "SELECT COUNT(*) AS jumlah FROM pelanggan WHERE aktif;"),
     verify=dict(kind="script", expect_query="SELECT COUNT(*) AS jumlah FROM pelanggan WHERE aktif"),
     expect_a=e_kolom_baru(A), expect_b=e_kolom_baru(B),
     hint=["`ALTER TABLE ... ADD COLUMN` menambah kolom.",
           "Memberi `DEFAULT` penting saat menambah kolom wajib ke tabel yang sudah berisi data.",
           "Setelah menambah kolom, tampilkan hitungannya."]),

dict(id="l4-batas-nilai", level=4, judul="Batas nilai yang dijaga basis data",
     tanya=("Tabel `item_pesanan` sudah punya batas `jumlah > 0`. Buktikan batas itu bekerja: coba sisipkan satu "
            "baris item dengan `jumlah` 0 untuk pesanan 1 dan produk 1, dan biarkan pernyataan itu gagal. Setelah itu "
            "tampilkan jumlah baris di `item_pesanan` dan jumlah kendala CHECK yang ada di tabel itu."),
     sel=["baris", "kendala"],
     kunci=("INSERT INTO item_pesanan (pesanan_id, produk_id, jumlah, harga_satuan)\n"
            "VALUES (1, 1, 0, 1000);\n"
            "SELECT (SELECT COUNT(*) FROM item_pesanan) AS baris,\n"
            "       (SELECT COUNT(*) FROM pg_constraint c\n"
            "          JOIN pg_class t ON t.oid = c.conrelid\n"
            "         WHERE t.relname = 'item_pesanan' AND c.contype = 'c') AS kendala;"),
     verify=dict(kind="script", expect_query=(
            "SELECT (SELECT COUNT(*) FROM item_pesanan) AS baris,"
            "       (SELECT COUNT(*) FROM pg_constraint c"
            "          JOIN pg_class t ON t.oid = c.conrelid"
            "         WHERE t.relname = 'item_pesanan' AND c.contype = 'c') AS kendala")),
     expect_a=(len(A["item"]), 1), expect_b=(len(B["item"]), 1),
     hint=["Baris yang melanggar `CHECK` ditolak basis data, bukan oleh aplikasi.",
           "Pernyataan yang gagal tidak menghentikan sisanya; tulis pernyataan berikutnya di baris terpisah.",
           "Kendala tabel tersimpan di katalog `pg_constraint`; kolom `contype` bernilai 'c' untuk CHECK."]),
]

# ===================== LEVEL 5
# These run against the big dataset (about 6k orders) and are judged on the
# execution plan, not on a result set: create the right index and the plan for
# the evidence query must switch to an index scan.

PERF_BIG = "big"

Q += [
dict(id="l5-index-dasar", level=5, judul="Indeks pertama",
     tanya=("Buat indeks bernama `idx_pesanan_status` pada kolom `status` pada tabel besar supaya pencarian pesanan "
            "berstatus 'batal' memakai indeks. Pemeriksa akan melihat rencana eksekusi "
            "`SELECT * FROM pesanan WHERE status = 'batal'`."),
     sel=None,
     kunci="CREATE INDEX idx_pesanan_status ON pesanan (status);",
     verify=dict(kind="struct", perf=PERF_BIG,
                 index=["idx_pesanan_status"],
                 plan=[dict(label="status='batal'", expect="index",
                            sql="SELECT * FROM pesanan WHERE status = 'batal'")]),
     expect_a=None, expect_b=None,
     hint=["Indeks mempercepat pencarian pada kolom yang sering dipakai di `WHERE`.",
           "Bentuknya `CREATE INDEX nama_indeks ON tabel (kolom)`.",
           "Setelah indeks dibuat, perencana Postgres memutuskan sendiri apakah memakainya; dengan 6000 baris dan satu nilai yang jarang, ia akan memilih indeks."]),

dict(id="l5-index-komposit", level=5, judul="Indeks komposit dan aturan kolom paling kiri",
     tanya=("Buat indeks bernama `idx_pesan_pel_tanggal` pada `pesanan (pelanggan_id, tanggal)`. Buktikan dua hal: "
            "query yang menyaring `pelanggan_id` dan `tanggal` memakai indeks itu, sedangkan query yang menyaring "
            "`tanggal` saja tidak memakainya."),
     sel=None,
     kunci="CREATE INDEX idx_pesan_pel_tanggal ON pesanan (pelanggan_id, tanggal);",
     verify=dict(kind="struct", perf=PERF_BIG,
                 index=["idx_pesan_pel_tanggal"],
                 plan=[dict(label="dengan kolom paling kiri", expect="index",
                            sql="SELECT * FROM pesanan WHERE pelanggan_id = 1234 AND tanggal >= DATE '2024-01-01'")],
                 plan_not=[dict(label="tanpa kolom paling kiri", expect="seq",
                                sql="SELECT * FROM pesanan WHERE tanggal >= DATE '2024-01-01'")]),
     expect_a=None, expect_b=None,
     hint=["Indeks komposit berguna bila query menyebut kolomnya dari kiri ke kanan.",
           "Urutan kolom di dalam indeks menentukan: `(a, b)` berbeda dari `(b, a)`.",
           "Indeks `(pelanggan_id, tanggal)` bisa dipakai untuk saringan pada `pelanggan_id`, atau `pelanggan_id` dan `tanggal`; tetapi tidak untuk `tanggal` saja."]),

dict(id="l5-index-ekspresi", level=5, judul="Indeks ekspresi",
     tanya=("Laporan sering menyaring memakai `EXTRACT(YEAR FROM tanggal) = 2023`, dan saringan itu belum memakai "
            "indeks. Buat indeks bernama `idx_pesanan_tahun` yang membuat saringan tersebut bisa memakai indeks."),
     sel=None,
     kunci="CREATE INDEX idx_pesanan_tahun ON pesanan (EXTRACT(YEAR FROM tanggal));",
     verify=dict(kind="struct", perf=PERF_BIG,
                 index=["idx_pesanan_tahun"],
                 plan=[dict(label="EXTRACT(YEAR ...)", expect="index",
                            sql="SELECT * FROM pesanan WHERE EXTRACT(YEAR FROM tanggal) = 2023")]),
     expect_a=None, expect_b=None,
     hint=["Fungsi yang membungkus kolom membuat indeks biasa tidak terpakai.",
           "Jalan keluarnya: indeks yang berisi ekspresi itu sendiri, bukan kolom mentahnya.",
           "Tulis persis ekspresi yang sama seperti di query: `ON pesanan (EXTRACT(YEAR FROM tanggal))`."]),

dict(id="l5-indeks-tak-terpakai", level=5, judul="Kenapa indeksnya tidak dipakai",
     tanya=("Buat indeks biasa bernama `idx_pesanan_tanggal` pada kolom `tanggal`. Lalu buktikan bahwa saringan "
            "`EXTRACT(YEAR FROM tanggal) = 2023` tetap tidak memakainya, karena kolomnya terbungkus fungsi."),
     sel=None,
     kunci="CREATE INDEX idx_pesanan_tanggal ON pesanan (tanggal);",
     verify=dict(kind="struct", perf=PERF_BIG,
                 index=["idx_pesanan_tanggal"],
                 plan_not=[dict(label="EXTRACT tetap seq scan", expect="seq",
                                sql="SELECT * FROM pesanan WHERE EXTRACT(YEAR FROM tanggal) = 2023")]),
     expect_a=None, expect_b=None,
     hint=["Indeks pada `tanggal` tidak membantu bila query menulis `EXTRACT(YEAR FROM tanggal)`.",
           "Perencana hanya memakai indeks bila bentuk saringannya cocok dengan yang diindeks.",
           "Perbaikannya: ubah saringan jadi rentang tanggal (`tanggal >= '2023-01-01' AND tanggal < '2024-01-01'`), atau buat indeks ekspresi."]),
]

# ===================== LEVEL 6
Q += [
dict(id="l6-hierarki", level=6, judul="Kota lalu pelanggannya, satu daftar",
     tanya=("Buat daftar berjenjang: satu baris untuk tiap kota, lalu satu baris untuk tiap pelanggan di kota itu. "
            "Tingkat 1 untuk kota, tingkat 2 untuk pelanggan; kolom induk berisi nama kota. Pelanggan tanpa kota "
            "tidak diikutkan. Urut menurut nama kota, kota dulu baru pelanggan."),
     sel=["label", "tingkat", "induk"],
     kunci=("WITH RECURSIVE pohon(label, tingkat, induk, urut_kota, urut_nama) AS (\n"
            "  SELECT DISTINCT kota, 1, kota, kota, ''\n"
            "  FROM pelanggan WHERE kota IS NOT NULL\n"
            "  UNION ALL\n"
            "  SELECT p.nama, 2, p.kota, p.kota, p.nama\n"
            "  FROM pelanggan p\n"
            "  JOIN pohon ON pohon.tingkat = 1 AND pohon.label = p.kota\n"
            ")\n"
            "SELECT label, tingkat, induk FROM pohon\n"
            "ORDER BY urut_kota, tingkat, urut_nama"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_hierarki(A), expect_b=e_hierarki(B),
     hint=["Struktur berjenjang dibuat dengan `WITH RECURSIVE`: satu bagian awal, lalu bagian yang mengulang.",
           "Bagian pertama menghasilkan baris kota; bagian kedua menghasilkan baris pelanggan.",
           "Simpan kolom bantu untuk mengurutkan; kolom itu tidak harus ikut ditampilkan."]),

dict(id="l6-median", level=6, judul="Median nilai pesanan per pelanggan",
     tanya=("Tampilkan `pelanggan_id` dan median nilai pesanannya. Urut menurut id pelanggan. Bila jumlah pesanan "
            "genap, median adalah rata-rata dua nilai tengah."),
     sel=["pelanggan_id", "median"],
     kunci=("SELECT pelanggan_id,\n"
            "       percentile_cont(0.5) WITHIN GROUP (ORDER BY total) AS median\n"
            "FROM pesanan GROUP BY pelanggan_id ORDER BY pelanggan_id"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_median(A), expect_b=e_median(B),
     hint=["Median bukan rata-rata; ia butuh nilai yang sudah terurut.",
           "Postgres punya `percentile_cont(0.5) WITHIN GROUP (ORDER BY kolom)` untuk itu.",
           "Bandingkan hasilnya dengan `AVG` untuk melihat bedanya."]),

dict(id="l6-item-lengkap", level=6, judul="Item yang belum ada di pesanannya",
     tanya=("Seharusnya setiap pesanan memuat setiap produk, tetapi tidak begitu kenyataannya. Cari pasangan "
            "pesanan dan produk yang belum tercatat di `item_pesanan`. Urut menurut id pesanan lalu id produk."),
     sel=["pesanan_id", "produk_id"],
     kunci=("SELECT o.id AS pesanan_id, pr.id AS produk_id\n"
            "FROM pesanan o CROSS JOIN produk pr\n"
            "WHERE NOT EXISTS (\n"
            "  SELECT 1 FROM item_pesanan it\n"
            "  WHERE it.pesanan_id = o.id AND it.produk_id = pr.id)\n"
            "ORDER BY o.id, pr.id"),
     verify=dict(kind="rows", ordered=True),
     expect_a=e_item_lengkap(A), expect_b=e_item_lengkap(B),
     hint=["`CROSS JOIN` memasangkan setiap baris kiri dengan setiap baris kanan — daftar lengkap kemungkinan.",
           "`NOT EXISTS` menyaring pasangan yang sudah ada.",
           "Ini pola pemeriksaan kelengkapan: bandingkan yang seharusnya ada dengan yang benar-benar ada."]),

dict(id="l6-json", level=6, judul="Menyimpan data setengah terstruktur",
     tanya=("Tambahkan kolom `meta` bertipe `jsonb` ke tabel `pesanan`. Isi kolom itu untuk semua pesanan tahun "
            "2026 dengan `{\"kanal\": \"web\"}`. Lalu tampilkan berapa pesanan yang nilai `kanal`-nya 'web'."),
     sel=["jumlah"],
     kunci=("ALTER TABLE pesanan ADD COLUMN meta jsonb;\n"
            "UPDATE pesanan SET meta = jsonb_build_object('kanal', 'web')\n"
            "WHERE to_char(tanggal, 'YYYY') = '2026';\n"
            "SELECT COUNT(*) AS jumlah FROM pesanan WHERE meta ->> 'kanal' = 'web';"),
     verify=dict(kind="script", expect_query="SELECT COUNT(*) AS jumlah FROM pesanan WHERE meta ->> 'kanal' = 'web'"),
     expect_a=e_json(A), expect_b=e_json(B),
     hint=["`jsonb` menyimpan JSON dalam bentuk yang sudah diurai, jadi bisa ditanyakan.",
           "`->>` mengambil nilai sebagai teks; `->` mengambilnya sebagai JSON.",
           "Kolom `jsonb` tepat untuk data yang bentuknya belum pasti, tetapi jangan dipakai untuk menggantikan kolom biasa."]),

dict(id="l6-kendala-asal", level=6, judul="Menjaga keutuhan dengan kunci asing",
     tanya=("Coba masukkan satu pesanan (id 998) untuk pelanggan id 777 yang tidak ada, dan biarkan gagal. Setelah "
            "itu tampilkan banyaknya seluruh pesanan dan banyaknya kunci asing yang menunjuk ke `pelanggan`."),
     sel=["pesanan", "kunci_asing"],
     kunci=("INSERT INTO pesanan (id, pelanggan_id, tanggal, status, total)\n"
            "VALUES (998, 777, DATE '2026-04-01', 'proses', 1000);\n"
            "SELECT (SELECT COUNT(*) FROM pesanan) AS pesanan,\n"
            "       (SELECT COUNT(*) FROM information_schema.table_constraints\n"
            "         WHERE constraint_type = 'FOREIGN KEY'\n"
            "           AND table_name IN ('pesanan','item_pesanan')) AS kunci_asing;"),
     verify=dict(kind="script", expect_query=(
            "SELECT (SELECT COUNT(*) FROM pesanan) AS pesanan,"
            "       (SELECT COUNT(*) FROM information_schema.table_constraints"
            "         WHERE constraint_type='FOREIGN KEY'"
            "           AND table_name IN ('pesanan','item_pesanan')) AS kunci_asing")),
     expect_a=(len(A["pesanan"]), 3), expect_b=(len(B["pesanan"]), 3),
     hint=["Kunci asing menolak baris yang menunjuk pelanggan yang tidak ada.",
           "Yang ditolak basis data tidak perlu lagi dijaga di kode aplikasi.",
           "`information_schema.table_constraints` mencatat semua kendala beserta jenisnya."]),
]

BY_ID = {q["id"]: q for q in Q}


def levels():
    out = {}
    for q in Q:
        out.setdefault(q["level"], []).append(q)
    return out


if __name__ == "__main__":
    lv = levels()
    for k in sorted(lv):
        print("Level %d: %2d soal  (%s)" % (k, len(lv[k]), ", ".join(q["id"] for q in lv[k])))
    print("Total:", len(Q))
