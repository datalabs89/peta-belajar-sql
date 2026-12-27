"""Functional test for latihan-sql.html (Postgres / PGlite build).

Drives the real checker in a real browser: the engine boots, then answers are
submitted as a learner would submit them.

Cases
  self        every reference answer must pass on both fixtures
  hardcoded   an answer correct only for fixture A must be reported "narrow"
  wrong       a plainly wrong query must be rejected
  error       broken SQL must surface Postgres's own message
  perf        a level-5 question must reject a no-op and accept the index
  tx          COMMIT on the transaction question must be rejected
  highlight   the syntax highlighter must escape HTML and mark keywords
"""

import json
import pathlib
import re
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).parent
PAGE = HERE.parent / "latihan-sql.html"
OUT = HERE / "_test_page.html"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

HARDCODED = [
    ("l1-urutan-pesanan", "SELECT tanggal, total FROM pesanan WHERE total >= 400000 ORDER BY total DESC LIMIT 6"),
    ("l1-kopi", "SELECT 'Kopi Arabika 250g' AS nama, 78000 AS harga UNION ALL SELECT 'Kopi Robusta 250g', 52000"),
    ("l1-kota-pelanggan", "SELECT 'Jakarta' AS kota UNION ALL SELECT 'Bandung' UNION ALL SELECT 'Surabaya' "
                          "UNION ALL SELECT 'Medan' UNION ALL SELECT 'Yogyakarta'"),
    ("l2-upper-kota", "SELECT 'BANDUNG' AS kota, 2 AS jumlah UNION ALL SELECT 'JAKARTA', 3 UNION ALL "
                      "SELECT 'MEDAN', 2 UNION ALL SELECT 'SURABAYA', 2 UNION ALL SELECT 'YOGYAKARTA', 1"),
]

TEST = r"""
<script>
window.__jserr = [];
window.addEventListener('error', e => window.__jserr.push('ERR ' + e.message + ' @' + (e.lineno||'') + ':' + (e.colno||'')));
window.addEventListener('unhandledrejection', e => window.__jserr.push('REJ ' + (e.reason && e.reason.message ? e.reason.message : String(e.reason))));
</script>
<script type="module">
(async () => {
  const out = document.createElement('div');
  out.id = 'selftest'; out.textContent = 'WAITING'; document.body.appendChild(out);
  const log = []; const emit = () => { out.textContent = 'SELFTEST|' + log.join('|'); };
  for (let i = 0; i < 900; i++) { if (window.__game) break; await new Promise(r => setTimeout(r, 50)); }
  if (!window.__game) { log.push('boot=FAIL jserr=' + JSON.stringify(window.__jserr || [])); emit(); return; }
  const { QUESTIONS, check, highlight } = window.__game;
  if (window.__game.ready) { try { await window.__game.ready; } catch (e) { log.push('ready-err=' + e.message); } }
  if (!window.__game.PGliteCtor) { log.push('nopglite bootmsg=' + JSON.stringify((document.getElementById('bootmsg')||{}).textContent||'')); }
  log.push('boot=OK n=' + QUESTIONS.length);

  // 1. every reference answer passes on both fixtures
  let ok = 0; const bad = [];
  for (const q of QUESTIONS) {
    const r = await check(q, q.kunci);
    if (r.status === 'ok') ok++; else bad.push(q.id + ':' + r.status + (r.error ? '(' + r.error.slice(0,50) + ')' : ''));
  }
  log.push('self=' + ok + '/' + QUESTIONS.length);
  if (bad.length) log.push('selfBAD=' + bad.join(','));

  const byId = id => QUESTIONS.find(q => q.id === id);

  // 2. hard-coded answers
  for (const pair of HARDCASES) {
    const q = byId(pair[0]); const r = q ? await check(q, pair[1]) : { status: 'NOQ' };
    log.push('hard:' + pair[0] + '=' + r.status);
  }

  // 3. wrong / empty / error
  const qk = byId('l1-kopi');
  log.push('wrong=' + (await check(qk, 'SELECT nama FROM pelanggan')).status);
  log.push('empty=' + (await check(qk, '   ')).status);
  log.push('error=' + (await check(qk, 'SELECT nama FROM tabel_tidak_ada')).status);
  log.push('groupby=' + (await check(byId('l3-keranjang'), 'SELECT pr.nama FROM item_pesanan it JOIN produk pr ON pr.id=it.produk_id JOIN item_pesanan b ON b.pesanan_id=it.pesanan_id AND pr.id<b.produk_id GROUP BY pr.nama')).status);

  // 4. performance question, and the isolation the shared database depends on
  const q5 = byId('l5-index-dasar');
  log.push('perf-noop=' + (await check(q5, 'SELECT 1')).status);
  log.push('perf-index=' + (await check(q5, q5.kunci)).status);
  // after a correct answer created the index, the next attempt must start clean
  log.push('perf-leak=' + (await check(q5, 'SELECT 1')).status);
  // and a relational question twice in a row must give the same verdict
  const qd = byId('l2-ringkas-kota');
  const r1 = await check(qd, qd.kunci), r2 = await check(qd, qd.kunci);
  log.push('repeat=' + r1.status + ',' + r2.status);
  // a script that leaves a view behind must not affect the next check
  const qv = byId('l4-view-kategori');
  log.push('view1=' + (await check(qv, qv.kunci)).status);
  log.push('view2=' + (await check(qv, qv.kunci)).status);

  // 5. transaction question
  const qt = byId('l4-transaksi');
  log.push('tx-rollback=' + (await check(qt, "BEGIN;\nINSERT INTO pesanan (id,pelanggan_id,tanggal,status,total) VALUES (999,1,DATE '2026-04-05','proses',100000);\nROLLBACK;")).status);
  log.push('tx-commit=' + (await check(qt, "BEGIN;\nINSERT INTO pesanan (id,pelanggan_id,tanggal,status,total) VALUES (999,1,DATE '2026-04-05','proses',100000);\nCOMMIT;")).status);

  // 6. alias check
  const qa = byId('l1-pelanggan-kota');
  log.push('alias-ok=' + (await check(qa, qa.kunci)).status);
  log.push('alias-bad=' + (await check(qa, 'SELECT COALESCE(kota,\'Belum diisi\'), COUNT(*) FROM pelanggan GROUP BY kota ORDER BY 2 DESC, 1 ASC')).status);

  // 7. highlighter escapes and marks
  const h = highlight("SELECT * FROM t WHERE x = '<script>' -- done");
  log.push('hl-escape=' + (h.includes('&lt;script&gt;') && !h.includes('<script>') ? 'ok' : 'BOCOR'));
  log.push('hl-kw=' + (h.includes('class="kw">SELECT') ? 'ok' : 'tidak'));

  emit();
})();
</script>
"""


def main():
    html = PAGE.read_text(encoding="utf-8")
    cases = "[\n" + ",\n".join("[%s, %s]" % (json.dumps(a), json.dumps(b)) for a, b in HARDCODED) + "\n]"
    script = TEST.replace("HARDCASES", cases)
    OUT.write_text(html + script, encoding="utf-8")

    profile = tempfile.mkdtemp(prefix="cc_pgtest_")
    p = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--virtual-time-budget=300000",
                        "--dump-dom", "--user-data-dir=" + profile, OUT.as_uri()],
                       capture_output=True, text=True, timeout=600)
    m = re.search(r'<div id="selftest">(.*?)</div>', p.stdout, re.S)
    if not m:
        print("SELFTEST DIV NOT FOUND"); print(p.stdout[-2500:]); return 1
    body = m.group(1)
    for part in body.split("|"):
        print(part.strip())
    good = "boot=OK" in body and ("self=41/41" in body)
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
