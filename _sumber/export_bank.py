"""Exports the bank to bank.json, consumed by the Node verifier.

Expectations travel as plain data (arrays, numbers, strings, null) computed by
qbank.py's Python loops. The Node side runs PostgreSQL and compares against
them, so neither engine is the other's oracle.
"""

import json
import pathlib

import db
import qbank

HERE = pathlib.Path(__file__).parent
OUT = HERE / "bank.json"

bank = {
    "schema": db.SCHEMA.strip(),
    "fixtures": {"A": db.script(db.rows_a()), "B": db.script(db.rows_b())},
    "big": db.big_script(),
    "counts": {
        "A": {"pelanggan": len(db.rows_a()["pelanggan"]), "produk": len(db.rows_a()["produk"]),
              "pesanan": len(db.rows_a()["pesanan"]), "item_pesanan": len(db.rows_a()["item"])},
        "B": {"pelanggan": len(db.rows_b()["pelanggan"]), "produk": len(db.rows_b()["produk"]),
              "pesanan": len(db.rows_b()["pesanan"]), "item_pesanan": len(db.rows_b()["item"])},
    },
    "questions": [],
}

_a, _b = db.rows_a(), db.rows_b()
bank["preview"] = {
    "A": {
        "pelanggan": [list(r) for r in _a["pelanggan"][:6]],
        "produk": [list(r) for r in _a["produk"][:6]],
        "pesanan": [list(r) for r in _a["pesanan"][:6]],
        "item_pesanan": [list(r) for r in _a["item"][:6]],
    },
    "B": {
        "pelanggan": [list(r) for r in _b["pelanggan"][:6]],
        "produk": [list(r) for r in _b["produk"][:6]],
        "pesanan": [list(r) for r in _b["pesanan"][:6]],
        "item_pesanan": [list(r) for r in _b["item"][:6]],
    },
}
bank["headers"] = {
    "pelanggan": ["id", "nama", "kota", "bergabung"],
    "produk": ["id", "nama", "kategori", "harga"],
    "pesanan": ["id", "pelanggan_id", "tanggal", "status", "total"],
    "item_pesanan": ["pesanan_id", "produk_id", "jumlah", "harga_satuan"],
}

for q in qbank.Q:
    bank["questions"].append({
        "id": q["id"],
        "level": q["level"],
        "judul": q["judul"],
        "tanya": q["tanya"],
        "kunci": q["kunci"].strip(),
        "sel": q.get("sel"),
        "hint": q["hint"],
        "verify": q["verify"],
        "expect_a": q["expect_a"],
        "expect_b": q["expect_b"],
        "perf": q.get("perf"),
    })

OUT.write_text(json.dumps(bank, ensure_ascii=False), encoding="utf-8")
print("wrote", OUT, "->", OUT.stat().st_size, "bytes")
print("questions:", len(bank["questions"]))
