"""Builds latihan-sql.html: the single-file Postgres practice game.

Reads bank.json (produced by export_bank.py) and emits one HTML file that
carries the schema, both fixtures, the big performance dataset, and the whole
question bank inline. The page imports PGlite from a CDN at runtime, so the
file itself stays small while the SQL engine is real PostgreSQL.
"""

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
OUT = HERE.parent
BANK = HERE / "bank.json"

if not BANK.exists():
    sys.exit("bank.json missing - run export_bank.py first")

bank = json.loads(BANK.read_text(encoding="utf-8"))


def js(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


TEMPLATE = r"""<title>Latihan SQL · DATALABS</title>
<meta name="claude:viewport-fit-sides" content="cover">
<meta name="claude:search" content="DATALABS · Latihan SQL: game latihan SQL berbahasa Indonesia dengan PostgreSQL sungguhan di dalam peramban. 41 soal dijawab dengan menulis query, dari SELECT dan WHERE sampai fungsi jendela, CTE rekursif, indeks, EXPLAIN, dan jsonb. Setiap jawaban dijalankan pada dua basis data contoh yang isinya berbeda, jadi query yang menempel angka atau nama langsung akan ketahuan. Ada tabel contoh penjualan ritel, basis data besar untuk soal performa, petunjuk bertingkat, kunci jawaban, dan kemajuan yang tersimpan di peramban. Mirip latihan interaktif seperti SQLZoo atau mode latihan DataCamp, tetapi berbahasa Indonesia, memakai Postgres, dan tanpa perlu memasang apa pun.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans+Condensed:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&display=swap">

<style>
/* ==========================================================================
   DATALABS · Latihan SQL
   Layout : tiga kolom kerja (daftar soal, ruang tulis, kamus data) yang
            runtuh jadi satu kolom di layar sempit; area tulis bergaya editor.
   Palet  : netral abu-biru, aksen teal, penanda kuning-oker, plus warna
            status ok/warn/bad untuk hasil periksa.
   ========================================================================== */
:root{
  --bg:#F4F6F7; --surface:#FFFFFF; --surface-2:#E8EEF1; --fg:#111A1F; --muted:#57666F;
  --line:#D3DBDF; --line-strong:#B3C0C6;
  --accent:#8F5406; --accent-soft:#F6E7CE;
  --cool:#0E5A66; --cool-soft:#DBEAEC;
  --ok:#14603E; --ok-soft:#DAEDE1;
  --warn:#83560A; --warn-soft:#F5E9D3;
  --bad:#99291F; --bad-soft:#F6E2DF;
  --code-bg:#0F191F; --code-band:#19242B; --code-fg:#D8E3E9; --code-line:#3E525C;
  --kw:#F0AC4E; --st:#8ACEA4; --cm:#7A8E9A; --fn:#79B8D6; --nu:#E39A9A;
  --shadow:0 1px 2px rgba(15,25,31,.06), 0 6px 18px -12px rgba(15,25,31,.28);
  --display:"IBM Plex Sans Condensed", ui-sans-serif, system-ui, sans-serif;
  --body:"IBM Plex Sans", ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  --mono:"IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  --step--1:.8rem; --step-0:1rem; --step-1:1.15rem; --step-2:1.4rem; --step-3:1.85rem;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --bg:#0C1418; --surface:#131D23; --surface-2:#1A262D; --fg:#E4EBEF; --muted:#9AAAAF;
    --line:#26353D; --line-strong:#3A4C55;
    --accent:#E5A648; --accent-soft:#38290F; --cool:#6FC3CF; --cool-soft:#10333A;
    --ok:#79C79C; --ok-soft:#12301F; --warn:#E0B45F; --warn-soft:#33270E;
    --bad:#E98878; --bad-soft:#381A16;
    --code-bg:#0A1216; --code-band:#16222A; --code-line:#2C3E49;
    --shadow:0 1px 2px rgba(0,0,0,.4), 0 8px 22px -14px rgba(0,0,0,.7);
    color-scheme:dark;
  }
}
:root[data-theme="dark"]{
  --bg:#0C1418; --surface:#131D23; --surface-2:#1A262D; --fg:#E4EBEF; --muted:#9AAAAF;
  --line:#26353D; --line-strong:#3A4C55;
  --accent:#E5A648; --accent-soft:#38290F; --cool:#6FC3CF; --cool-soft:#10333A;
  --ok:#79C79C; --ok-soft:#12301F; --warn:#E0B45F; --warn-soft:#33270E;
  --bad:#E98878; --bad-soft:#381A16;
  --code-bg:#0A1216; --code-band:#16222A; --code-line:#2C3E49;
  --shadow:0 1px 2px rgba(0,0,0,.4), 0 8px 22px -14px rgba(0,0,0,.7);
  color-scheme:dark;
}
*{box-sizing:border-box}
body{
  margin:0; background:var(--bg); color:var(--fg); font-family:var(--body);
  font-size:var(--step-0); line-height:1.6;
  padding-left:max(16px, env(safe-area-inset-left, 0px));
  padding-right:max(16px, env(safe-area-inset-right, 0px));
  padding-block:0 3rem;
}
h1,h2,h3,h4{font-family:var(--display); margin:0; line-height:1.18; letter-spacing:-.01em; text-wrap:balance}
p{margin:0}
code{font-family:var(--mono); font-size:.92em}
button{font:inherit; color:inherit; cursor:pointer}
:focus-visible{outline:2px solid var(--cool); outline-offset:2px}

.topbar{position:sticky; top:env(safe-area-inset-top, 0px); z-index:20; background:var(--bg); border-bottom:1px solid var(--line); padding-block:.7rem .75rem}
.topbar-in{display:flex; align-items:center; gap:1rem; flex-wrap:wrap; max-width:110rem; margin:0 auto}
.brand{display:flex; align-items:baseline; gap:.5rem; min-width:0; flex-wrap:wrap}
.brand h1{font-size:var(--step-2); font-weight:700; letter-spacing:.02em}
.brand .tag{font-family:var(--mono); font-size:var(--step--1); color:var(--cool); background:var(--cool-soft); border-radius:999px; padding:.1rem .5rem; white-space:nowrap}
.brand .tag.engine{color:var(--accent); background:var(--accent-soft)}
.spacer{flex:1 1 auto}
.progwrap{display:flex; align-items:center; gap:.55rem; min-width:11rem}
.progbar{position:relative; flex:1 1 auto; height:7px; background:var(--surface-2); border-radius:999px; overflow:hidden; min-width:5rem}
.progfill{position:absolute; inset:0 auto 0 0; width:0; background:var(--cool); border-radius:999px; transition:width .3s}
.prognum{font-family:var(--mono); font-size:var(--step--1); color:var(--muted); font-variant-numeric:tabular-nums; white-space:nowrap}
.ghost{background:var(--surface); border:1px solid var(--line-strong); border-radius:8px; padding:.35rem .7rem; font-size:var(--step--1); color:var(--muted)}
.ghost:hover{border-color:var(--cool); color:var(--cool)}
a.linklike{text-decoration:none; white-space:nowrap; display:inline-block}

.shell{max-width:110rem; margin:0 auto; display:grid; gap:1.15rem; align-items:start; grid-template-columns:17rem minmax(0,1fr) 26rem; padding-top:1.15rem}
@media (max-width:1340px){.shell{grid-template-columns:15rem minmax(0,1fr)} .datapanel{grid-column:1 / -1}}
/* On a phone the question list is how you move through the game, so it comes
   first, right under the editor; the reference tables can wait at the bottom. */
@media (max-width:880px){.shell{grid-template-columns:minmax(0,1fr)} .stage{order:1} .rail{order:2} .datapanel{order:3} .rail{max-height:none}}

.panel{background:var(--surface); border:1px solid var(--line); border-radius:12px; box-shadow:var(--shadow)}
.panel-head{padding:.6rem .85rem; border-bottom:1px solid var(--line); font-family:var(--display); font-weight:600; font-size:var(--step--1); text-transform:uppercase; letter-spacing:.06em; color:var(--muted)}

.rail{padding:.5rem; display:flex; flex-direction:column; gap:.4rem; max-height:calc(100vh - 7rem); overflow-y:auto}
.lv{border-radius:9px; overflow:hidden; border:1px solid transparent}
.lv.locked{opacity:.55}
.lv-head{display:flex; align-items:center; gap:.5rem; width:100%; text-align:left; background:var(--surface-2); border:0; border-radius:8px; padding:.5rem .55rem; min-height:2.4rem}
.lv-head .num{font-family:var(--mono); font-size:var(--step--1); color:var(--cool)}
.lv-head .nm{font-family:var(--display); font-weight:600; font-size:.95rem; flex:1 1 auto; min-width:0}
.lv-head .cnt{font-family:var(--mono); font-size:.72rem; color:var(--muted); font-variant-numeric:tabular-nums; display:flex; align-items:center; gap:.3rem}
.lv-body{display:flex; flex-direction:column; gap:2px; padding:.3rem 0 .35rem}
/* Comfortable tap targets: the row is 2.75rem tall (44px) on touch. */
.qbtn{display:flex; align-items:center; gap:.55rem; width:100%; text-align:left; background:none; border:0; border-radius:8px; padding:.55rem .5rem; min-height:2.75rem; font-size:.86rem; color:var(--muted); line-height:1.3}
.qbtn:hover{background:var(--surface-2); color:var(--fg)}
.qbtn.sel{background:var(--cool-soft); color:var(--fg); font-weight:500}
.dot{width:.6rem; height:.6rem; border-radius:999px; border:1.5px solid var(--line-strong); flex:0 0 auto}
.dot.ok{background:var(--ok); border-color:var(--ok)}
.dot.try{background:var(--warn); border-color:var(--warn)}
.qbtn .lbl{flex:1 1 auto; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap}

.stage{padding:0; overflow:hidden}
.qhead{padding:.9rem 1.1rem .7rem; border-bottom:1px solid var(--line); display:flex; gap:.7rem; align-items:flex-start; flex-wrap:wrap}
.lvchip{font-family:var(--mono); font-size:.72rem; letter-spacing:.04em; text-transform:uppercase; color:var(--accent); background:var(--accent-soft); border-radius:999px; padding:.18rem .55rem; white-space:nowrap}
.qhead h2{font-size:var(--step-2); font-weight:700; flex:1 1 14rem; min-width:0}
.qtext{padding:.85rem 1.1rem 0; max-width:52rem}
.cols{margin-top:.5rem; font-family:var(--mono); font-size:var(--step--1); color:var(--muted); display:flex; gap:.45rem; flex-wrap:wrap; align-items:center}
.note{font-size:.84rem; color:var(--muted); display:flex; gap:.35rem; align-items:flex-start; margin-top:.4rem}
.editor{padding:.85rem 1.1rem 0}
.codewrap{position:relative; background:var(--code-bg); border-radius:10px; border:1px solid var(--code-line); overflow:hidden}
.codebar{display:flex; align-items:center; gap:.6rem; padding:.35rem .6rem; background:var(--code-band); border-bottom:1px solid var(--code-line)}
.codebar .t{font-family:var(--mono); font-size:.72rem; color:#8FA3AD; letter-spacing:.04em; text-transform:uppercase; white-space:nowrap}
.codebar .hint{overflow:hidden; text-overflow:ellipsis; min-width:0}
.codebar .sp{flex:1 1 auto}
.codestack{position:relative}
/* The highlighter and the textarea must lay text out identically, or the
   caret drifts away from the characters. Same box, same wrap, same metrics;
   only the textarea scrolls, and the highlighter follows it. */
pre.hl{margin:0; position:absolute; inset:0; pointer-events:none; overflow:auto; scrollbar-width:none;
  font-family:var(--mono); font-size:.94rem; line-height:1.6; padding:.85rem .9rem; tab-size:2;
  white-space:pre-wrap; overflow-wrap:break-word; word-break:normal; color:var(--code-fg)}
pre.hl::-webkit-scrollbar{width:0; height:0}
pre.hl .kw{color:var(--kw)} pre.hl .st{color:var(--st)} pre.hl .cm{color:var(--cm); font-style:italic}
pre.hl .fn{color:var(--fn)} pre.hl .nu{color:var(--nu)}
textarea#sql{position:relative; display:block; width:100%; min-height:10rem; resize:vertical; background:transparent;
  color:transparent; caret-color:var(--code-fg); border:0; outline:0;
  font-family:var(--mono); font-size:.94rem; line-height:1.6; padding:.85rem .9rem; tab-size:2; z-index:1;
  white-space:pre-wrap; overflow-wrap:break-word; word-break:normal}
textarea#sql::placeholder{color:#5D727C}
textarea#sql::selection{background:rgba(111,195,207,.32)}
/* Primary action leads. The keys hint sits with the secondary buttons as a
   quiet chip instead of being pushed to the far edge by a spacer. */
.actions{display:flex; gap:.55rem; flex-wrap:wrap; align-items:center; padding:.7rem 1.1rem 1rem}
.btn{border-radius:9px; border:1px solid transparent; padding:.6rem 1.15rem; min-height:2.6rem; font-weight:500; font-size:.94rem; background:var(--cool); color:#fff}
.btn:hover{filter:brightness(1.08)}
.btn.sec{background:var(--surface); color:var(--fg); border-color:var(--line-strong)}
.btn.sec:hover{border-color:var(--cool); color:var(--cool); filter:none}
.btn:disabled{opacity:.5; cursor:not-allowed; filter:none}
.kb{font-family:var(--mono); font-size:.72rem; color:var(--muted); border:1px solid var(--line); border-radius:999px; padding:.2rem .55rem; background:var(--surface-2)}
@media (max-width:880px){
  /* Keep the actions reachable: a sticky bar along the bottom edge, padded
     clear of the phone's own bar. */
  .actions{position:sticky; bottom:0; z-index:5; background:var(--surface); border-top:1px solid var(--line);
    padding:.6rem max(1.1rem, env(safe-area-inset-right, 0px)) calc(.6rem + env(safe-area-inset-bottom, 0px)) max(1.1rem, env(safe-area-inset-left, 0px))}
  .btn{flex:1 1 7rem}
  .actions .kb{flex:1 1 100%; order:9; text-align:center}
}

.result{margin:0 1.1rem 1rem; border-left:4px solid var(--line-strong); background:var(--surface-2); border-radius:0 10px 10px 0; padding:.75rem .9rem}
.result h3{font-size:1rem; display:flex; align-items:center; gap:.5rem; margin-bottom:.4rem}
.result p{font-size:.92rem; color:var(--muted); max-width:52rem}
.result.ok{border-color:var(--ok); background:var(--ok-soft)}
.result.warn{border-color:var(--warn); background:var(--warn-soft)}
.result.bad{border-color:var(--bad); background:var(--bad-soft)}
.result pre{margin:.55rem 0 0; background:var(--code-bg); color:var(--code-fg); border-radius:8px; padding:.6rem .7rem; overflow-x:auto; font-family:var(--mono); font-size:.85rem; white-space:pre-wrap}
.tblwrap{overflow-x:auto; margin-top:.6rem; border:1px solid var(--line); border-radius:9px; background:var(--surface)}
table.res{border-collapse:collapse; font-family:var(--mono); font-size:.84rem; width:100%}
table.res th,table.res td{padding:.3rem .6rem; text-align:left; border-bottom:1px solid var(--line); white-space:nowrap}
/* Wide tables scroll, so the header row stays in view. */
table.res thead th{position:sticky; top:0; z-index:1}
table.res th{background:var(--surface-2); color:var(--muted); font-weight:600; text-transform:uppercase; font-size:.7rem; letter-spacing:.05em}
table.res td.num{text-align:right; font-variant-numeric:tabular-nums}
table.res tbody tr.alt td{background:var(--surface-2)}
table.res tbody tr:hover td{background:var(--cool-soft)}
table.res tr:last-child td{border-bottom:0}
svg.ico{vertical-align:-1px; color:var(--muted)}
.sr{position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); white-space:nowrap}
.nul{color:var(--muted); font-style:italic}
.cap{font-size:.8rem; color:var(--muted); font-family:var(--mono); margin-top:.3rem}
.plan{margin:.5rem 0 0; background:var(--code-bg); color:var(--code-fg); border-radius:8px; padding:.6rem .7rem; overflow-x:auto; font-family:var(--mono); font-size:.82rem; white-space:pre}

.datapanel{display:flex; flex-direction:column; gap:.7rem}
.dsec{padding:.7rem .85rem}
.dsec h3{font-size:.95rem; font-family:var(--display); display:flex; align-items:center; gap:.45rem}
.dsec h3 .rowsof{font-family:var(--mono); font-size:.72rem; color:var(--muted); font-weight:400}
.schema{margin:.5rem 0 0; background:var(--code-bg); color:var(--code-fg); border-radius:8px; padding:.6rem .7rem; overflow-x:auto; font-family:var(--mono); font-size:.72rem; line-height:1.5; max-height:15rem; white-space:pre}
.tabs{display:flex; gap:.3rem; flex-wrap:wrap; margin-top:.5rem}
.tab{background:var(--surface-2); border:1px solid transparent; border-radius:7px; padding:.2rem .5rem; font-family:var(--mono); font-size:.74rem; color:var(--muted)}
.tab.on{background:var(--cool-soft); border-color:var(--cool); color:var(--fg)}
details.note2{border:1px solid var(--line); border-radius:9px; padding:.5rem .7rem; background:var(--surface-2)}
details.note2 summary{cursor:pointer; font-family:var(--display); font-weight:600; font-size:.92rem}
details.note2 p{font-size:.85rem; color:var(--muted); margin-top:.45rem}
details.note2 ul{margin:.45rem 0 0; padding-left:1.1rem; font-size:.85rem; color:var(--muted)}
details.note2 li{margin-bottom:.25rem}

.footer{max-width:110rem; margin:1.6rem auto 0; font-size:.82rem; color:var(--muted); display:flex; gap:.8rem; flex-wrap:wrap}
.footer code{color:var(--fg)}
.toast{position:fixed; left:50%; bottom:1.2rem; transform:translateX(-50%) translateY(200%); background:var(--fg); color:var(--bg); border-radius:10px; padding:.6rem 1rem; font-size:.9rem; box-shadow:var(--shadow); transition:transform .28s, opacity .28s; z-index:40; max-width:min(90vw,32rem); opacity:0; visibility:hidden; pointer-events:none}
.toast.on{transform:translateX(-50%) translateY(0); opacity:1; visibility:visible}
@media (prefers-reduced-motion: reduce){*{transition:none!important; animation:none!important}}
</style>

<header class="topbar">
  <div class="topbar-in">
    <div class="brand"><h1>DATALABS</h1><span class="tag">Latihan SQL</span><span class="tag engine">PostgreSQL</span></div>
    <div class="spacer"></div>
    <a class="ghost linklike" href="peta-belajar-sql.html">Peta belajar</a>
    <div class="progwrap">
      <div class="progbar"><div class="progfill" id="progfill"></div></div>
      <span class="prognum" id="prognum">0 / 41</span>
    </div>
    <button class="ghost" id="btnreset" type="button">Ulangi dari awal</button>
  </div>
</header>

<main class="shell">
  <nav class="rail panel is-rail" aria-label="Daftar soal">
    <div class="panel-head">Daftar soal</div>
    <div id="railbody" style="display:flex;flex-direction:column;gap:.4rem"></div>
  </nav>

  <section class="stage panel" id="stage">
    <div class="editor" style="padding-top:1.1rem"><p class="kb" id="bootmsg">Menyiapkan PostgreSQL di peramban…</p></div>
  </section>

  <aside class="datapanel">
    <div class="panel">
      <div class="panel-head">Tabel contoh</div>
      <div class="dsec">
        <h3>Skema <span class="rowsof" id="rowcounts"></span></h3>
        <pre class="schema" id="schema"></pre>
        <div class="tabs" id="tabs"></div>
        <div class="tblwrap" id="preview"></div>
        <p class="cap" id="previewcap"></p>
      </div>
    </div>
    <details class="note2">
      <summary>Kenapa jawabanku diperiksa dua kali?</summary>
      <p>Setiap kali kamu menekan Periksa, query-mu dijalankan pada dua basis data berbeda: yang kamu lihat di samping, dan satu lagi yang datanya sudah diubah (kota dipindah, harga naik, bulan bergeser, satu pelanggan ditambah).</p>
      <ul>
        <li><b>Lolos dua-duanya</b> — query-nya benar-benar menghitung.</li>
        <li><b>Lolos satu saja</b> — kemungkinan besar ada angka, nama, atau tanggal yang ditulis langsung, padahal seharusnya diambil dari kolom.</li>
        <li><b>Tidak lolos dua-duanya</b> — hasilnya belum sesuai. Bandingkan dengan tabel harapan yang muncul.</li>
      </ul>
    </details>
    <details class="note2">
      <summary>Aturan main</summary>
      <ul>
        <li>Basis datanya fiktif: penjualan ritel kecil, 13 pelanggan, 8 produk.</li>
        <li>Soal tingkat 5 berjalan di basis data besar (sekitar 6.000 pesanan) supaya indeks dan rencana eksekusi bermakna.</li>
        <li>Setiap jawaban dijalankan di salinan sekali pakai, jadi tabel tidak pernah berubah walau kamu menulis <code>COMMIT</code>.</li>
        <li>Kemajuan disimpan di peramban ini saja. Tingkat berikutnya terbuka setelah semua soal tingkat itu selesai.</li>
      </ul>
    </details>
  </aside>
</main>

<div class="footer">
  <span><b>DATALABS</b> · Latihan SQL. Mesin: <code>PostgreSQL</code> lewat <code>PGlite</code>, dijalankan di peramban.</span>
  <span id="footverify"></span>
</div>

<div class="toast" id="toast" role="status"></div>

<script type="module">
const BANK = @@BANK@@;
const CDN = "https://cdn.jsdelivr.net/npm/@electric-sql/pglite@0.6.3/dist/index.js";
const STORE_KEY = "latihansql.pg.v1";

const LEVELS = [
  {n:1, nama:"Fondasi"},
  {n:2, nama:"Agregasi & gabungan"},
  {n:3, nama:"Analisis"},
  {n:4, nama:"Pemodelan data"},
  {n:5, nama:"Performa"},
  {n:6, nama:"Mahir"},
];
const PH = {
  pokok: "Ketikan query-nya di sini, lalu tekan Periksa.",
  baris: "Urutan barisnya tidak diperiksa untuk soal ini.",
  urut: "Urutan baris ikut diperiksa, jadi sertakan ORDER BY.",
  script: "Soal ini dinilai dari keadaan tabel setelah skripmu berjalan.",
  struct: "Soal ini dinilai dari rencana eksekusi, bukan dari hasil query.",
};
const levelNama = n => (LEVELS.find(l => l.n === n) || {}).nama || ("Tingkat " + n);
const QUESTIONS = BANK.questions;

/* ------------------------------------------------------------- storage */
function load(){ try{ const r = localStorage.getItem(STORE_KEY); return r ? JSON.parse(r) : null; }catch(e){ return null; } }
function save(){ try{ localStorage.setItem(STORE_KEY, JSON.stringify({progress:state.progress, unlocked:state.unlocked, drafts:state.drafts, cur:state.cur})); }catch(e){} }
const blank = () => ({progress:{}, unlocked:1, drafts:{}, cur:QUESTIONS[0].id, results:{}});
let state = blank();

/* -------------------------------------------------------------- engine */
let PGliteCtor = null;

/* One database per fixture for the lifetime of the page. The big fixture costs
   about 900 ms to build, so rebuilding it on every keystroke-check would make
   the performance questions feel broken; sharing one instance is safe because
   every answer runs inside a transaction that is always rolled back. */
const pools = new Map();
function pooled(kind){
  if(!pools.has(kind)){
    pools.set(kind, (async () => {
      const db = await PGliteCtor.create();
      await db.exec(BANK.schema);
      await db.exec(kind === "big" ? BANK.big : BANK.fixtures[kind]);
      return db;
    })());
  }
  return pools.get(kind);
}

const read = r => ({fields: r.fields.map(f => f.name), rows: r.rows.map(o => Object.values(o))});

function splitScript(sql){
  const out = []; let buf = "", inStr = false;
  for(const c of sql){
    if(c === "'") inStr = !inStr;
    buf += c;
    if(c === ";" && !inStr){ out.push(buf.trim()); buf = ""; }
  }
  if(buf.trim()) out.push(buf.trim());
  return out.filter(Boolean);
}

/* Isolate one attempt inside a transaction.
   The learner's statements run first; several of them are meant to fail (an
   INSERT that violates a CHECK, for instance), and in Postgres a failed
   statement poisons the transaction, so any abort clears the error and
   continues. `fn` then reads the result and everything is rolled back, which
   makes each check independent again (and, measured, about 90x faster than
   rebuilding the database). */
async function inAttempt(kind, sql, fn){
  const db = await pooled(kind);
  let inTxn = false;
  const abort = async () => { try{ await db.exec("ROLLBACK"); }catch(e){} inTxn = false; };
  try{
    await db.exec("BEGIN"); inTxn = true;
    for(const stmt of splitScript(sql)){
      try{ await db.exec(stmt); }
      catch(e){ await abort(); await db.exec("BEGIN"); inTxn = true; }   /* a failing statement is part of the answer */
    }
    return await fn(db);
  } finally {
    if(inTxn) await abort();
  }
}

/* Run one answer and return either rows (with columns) or a plan verdict.
   Performance questions always run on the big dataset, whatever fixture the
   caller names, because an index only pays off at scale. */
async function runAnswer(kind, q, sql){
  const dataset = q.verify.perf === "big" ? "big" : kind;
  const v = q.verify;
  if(v.kind === "script" || v.kind === "struct"){
    return inAttempt(dataset, sql, async db => {
      if(v.kind === "struct"){
        const notes = []; let ok = true;
        for(const idx of (v.index || [])){
          const r = await db.query("SELECT 1 FROM pg_indexes WHERE indexname = $1", [idx]);
          const hit = r.rows.length > 0; notes.push({idx, hit}); ok = ok && hit;
        }
        for(const p of (v.plan || [])){
          const r = await db.query("EXPLAIN " + p.sql);
          const text = r.rows.map(x => Object.values(x)[0]).join("\n");
          const hasIdx = /Index Scan|Bitmap/i.test(text);
          const hit = p.expect === "index" ? hasIdx : !hasIdx;
          notes.push({plan:p.label, hit, text}); ok = ok && hit;
        }
        for(const p of (v.plan_not || [])){
          const r = await db.query("EXPLAIN " + p.sql);
          const text = r.rows.map(x => Object.values(x)[0]).join("\n");
          const hasIdx = /Index Scan|Bitmap/i.test(text);
          const hit = p.expect === "seq" ? !hasIdx : hasIdx;
          notes.push({plan:p.label, hit, text}); ok = ok && hit;
        }
        return {struct:{ok, notes}};
      }
      return read(await db.query(v.expect_query));
    });
  }
  return inAttempt(dataset, "", async db => read(await db.query(sql)));
}

/* ------------------------------------------------------------ comparing */
const norm = v => {
  if(typeof v === "number") return Math.round(v*1e6)/1e6;
  if(typeof v === "string" && /^-?\d+(\.\d+)?$/.test(v)) return Math.round(Number(v)*1e6)/1e6;
  if(v instanceof Date) return v.toISOString().slice(0,10);
  if(typeof v === "object" && v !== null) return JSON.stringify(v);
  return v;
};
const normRow = r => r.map(norm);
const keyOf = r => JSON.stringify(normRow(r));
const sortRows = rows => rows.map(normRow).slice().sort((a,b)=> keyOf(a) < keyOf(b) ? -1 : 1);
function eqRow(a,b){
  if(a.length !== b.length) return false;
  for(let i=0;i<a.length;i++){
    const x = norm(a[i]), y = norm(b[i]);
    if(typeof x === "number" && typeof y === "number"){ if(Math.abs(x-y) > 1e-6) return false; }
    else if(String(x) !== String(y)) return false;
  }
  return true;
}
function cmp(q, got, want){
  const v = q.verify;
  if(v.kind === "struct") return got.struct.ok;
  const g = (got.rows || []).map(normRow);
  const asRows = w => (Array.isArray(w) && w.length && !Array.isArray(w[0]) ? [w] : w);
  const w = asRows(v.kind === "scalar" ? [want] : want).map(normRow);
  if(v.ordered){ if(g.length !== w.length) return false; for(let i=0;i<g.length;i++) if(!eqRow(g[i], w[i])) return false; return true; }
  if(v.kind === "scalar"){ if(g.length !== 1 || w.length !== 1) return false; return eqRow(g[0], w[0]); }
  return JSON.stringify(sortRows(g)) === JSON.stringify(sortRows(w));
}
function colsOk(q, cols){
  if(!q.sel) return true;
  return JSON.stringify(cols.map(c=>c.toLowerCase())) === JSON.stringify(q.sel.map(c=>c.toLowerCase()));
}
function diagnose(got, want, ordered){
  const g = (got.rows||[]).length, w = (want||[]).length;
  if(g > w) return "Kamu mengembalikan lebih banyak baris daripada seharusnya. Periksa syarat penyaringan, atau apakah ada baris kembar yang perlu dibuang.";
  if(g < w) return "Kamu mengembalikan lebih sedikit baris. Mungkin ada syarat yang terlalu ketat, atau gabungan yang membuang baris tanpa pasangan.";
  const seen = new Set(), dup = (got.rows||[]).some(r => { const k = keyOf(r); if(seen.has(k)) return true; seen.add(k); return false; });
  if(dup) return "Jumlah barisnya pas, tetapi ada baris kembar. Ingat ada `DISTINCT`.";
  return "Jumlah barisnya sudah sama, tetapi ada nilai yang berbeda. Bandingkan hasilmu dengan tabel harapan di bawah.";
}

async function check(q, sql){
  if(!sql.trim()) return {status:"empty"};
  let a, b;
  try{ a = await runAnswer("A", q, sql); }
  catch(e){ return {status:"error", stage:"A", error:(e.message||String(e)).trim()}; }
  try{ b = await runAnswer("B", q, sql); }
  catch(e){ return {status:"error", stage:"B", error:(e.message||String(e)).trim()}; }

  const passA = cmp(q, a, q.expect_a);
  const passB = cmp(q, b, q.expect_b);
  const badCols = !colsOk(q, a.fields || []);

  if(q.verify.kind === "struct"){
    return passA && passB ? {status:"ok", got:a} : {status:"plan", got:a, gotb:b, want:q.verify};
  }
  if(passA && passB && !badCols) return {status:"ok", got:a};
  if(passA && passB && badCols) return {status:"alias", got:a, sel:q.sel};
  if(passA && !passB) return {status:"narrow", got:a, gotb:b};
  return {status:"wrong", got:a, want:q.expect_a, why:diagnose(a, q.expect_a, q.verify.ordered)};
}

/* --------------------------------------------------------------- view */
const fmt = new Intl.NumberFormat("id-ID", {maximumFractionDigits:3});
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function cell(v){
  if(v === null || v === undefined) return '<td class="nul">NULL</td>';
  if(typeof v === "number" || (typeof v === "string" && /^-?\d+(\.\d+)?$/.test(v))) return '<td class="num">' + esc(v) + "</td>";
  return "<td>" + esc(v) + "</td>";
}
/* An inline padlock, drawn rather than typed: an emoji renders differently on
   every platform and reads oddly to a screen reader. */
const ICON_LOCK = '<svg class="ico" viewBox="0 0 24 24" width="12" height="12" aria-hidden="true" focusable="false"><path fill="currentColor" d="M12 2a4 4 0 0 0-4 4v2H7a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-8a2 2 0 0 0-2-2h-1V6a4 4 0 0 0-4-4Zm-2 6V6a2 2 0 1 1 4 0v2H10Z"/></svg>';
function table(cols, rows, cap){
  if(!cols || !cols.length) return '<p class="cap">(tidak ada hasil)</p>';
  let h = '<div class="tblwrap"><table class="res"><thead><tr>' + cols.map(c=>"<th>"+esc(c)+"</th>").join("") + "</tr></thead><tbody>";
  for(let i = 0; i < rows.length; i++) h += '<tr class="' + (i % 2 ? "alt" : "") + '">' + rows[i].map(cell).join("") + "</tr>";
  h += "</tbody></table></div>";
  if(cap) h += '<p class="cap">' + esc(cap) + (rows ? " · " + rows.length + " baris" : "") + "</p>";
  return h;
}
const done = () => QUESTIONS.filter(q => state.progress[q.id] === "ok").length;
const levelDone = n => QUESTIONS.filter(q => q.level === n).every(q => state.progress[q.id] === "ok");
function renderTop(){
  document.getElementById("prognum").textContent = done() + " / " + QUESTIONS.length;
  document.getElementById("progfill").style.width = (100*done()/QUESTIONS.length).toFixed(1) + "%";
}
function renderRail(){
  let h = "";
  for(const lv of LEVELS){
    const qs = QUESTIONS.filter(q => q.level === lv.n);
    const d = qs.filter(q => state.progress[q.id] === "ok").length;
    const locked = lv.n > state.unlocked;
    h += '<div class="lv' + (locked ? " locked" : "") + '"><div class="lv-head"><span class="num">' +
         String(lv.n).padStart(2,"0") + '</span><span class="nm">' + esc(lv.nama) +
         '</span><span class="cnt">' + d + "/" + qs.length + (locked ? " " + ICON_LOCK : "") + "</span></div>";
    if(!locked){
      h += '<div class="lv-body">';
      for(const q of qs){
        const st = state.progress[q.id];
        const cls = st === "ok" ? "ok" : (st ? "try" : "");
        h += '<button type="button" class="qbtn' + (q.id === state.cur ? " sel" : "") + '" data-q="' + q.id +
             '"' + (q.id === state.cur ? ' aria-current="true"' : "") +
             '><span class="dot ' + cls + '" aria-hidden="true"></span><span class="lbl">' + esc(q.judul) +
             '<span class="sr">' + (st === "ok" ? " (selesai)" : st ? " (dikerjakan)" : "") + "</span></span></button>";
      }
      h += "</div>";
    }
    h += "</div>";
  }
  const box = document.getElementById("railbody");
  box.innerHTML = h;
  box.querySelectorAll("[data-q]").forEach(b => b.addEventListener("click", () => select(b.dataset.q, b)));
}

/* --------------------------------------------------- syntax highlight */
const KW = new Set(("select from where group by having order limit offset join inner left right full outer cross on as and or not null is in like ilike between distinct count sum avg min max case when then else end with recursive union all exists insert into values update set delete create table view index unique primary key foreign references check default constraint alter add column drop begin commit rollback union over partition rows range preceding following current row lag lead row_number rank dense_rank filter within group percentile_cont generate_series date_trunc extract to_char coalesce cast using natural if").split(" "));
const FN = new Set(("count sum avg min max round upper lower trim substring replace coalesce date_trunc to_char string_agg jsonb_build_object percentile_cont row_number rank dense_rank lag lead generate_series array_agg jsonb_agg now").split(" "));
function highlight(src){
  let out = "", i = 0;
  const isWord = c => /[A-Za-z0-9_]/.test(c);
  while(i < src.length){
    const c = src[i];
    if(c === "-" && src[i+1] === "-"){ let j = i; while(j < src.length && src[j] !== "\n") j++; out += '<span class="cm">' + esc(src.slice(i,j)) + "</span>"; i = j; continue; }
    if(c === "'"){ let j = i+1; while(j < src.length && !(src[j] === "'" && src[j+1] !== "'")) j++; j = Math.min(j+1, src.length); out += '<span class="st">' + esc(src.slice(i,j)) + "</span>"; i = j; continue; }
    if(isWord(c)){
      let j = i; while(j < src.length && isWord(src[j])) j++;
      const w = src.slice(i,j), lw = w.toLowerCase();
      if(KW.has(lw)) out += '<span class="kw">' + esc(w) + "</span>";
      else if(FN.has(lw)) out += '<span class="fn">' + esc(w) + "</span>";
      else if(/^\d+$/.test(w)) out += '<span class="nu">' + esc(w) + "</span>";
      else out += esc(w);
      i = j; continue;
    }
    out += esc(c); i++;
  }
  return out + "\n";
}

/* -------------------------------------------------------------- stage */
function renderStage(){
  const q = QUESTIONS.find(x => x.id === state.cur) || QUESTIONS[0];
  const draft = state.drafts[q.id] || "";
  const ph = q.verify.kind === "script" ? PH.script : q.verify.kind === "struct" ? PH.struct
           : (q.verify.kind === "rows" && q.verify.ordered) ? PH.urut : q.verify.kind === "rows" ? PH.baris : PH.pokok;
  let h = "";
  h += '<div class="qhead"><span class="lvchip">Tingkat ' + String(q.level).padStart(2,"0") + " · " + esc(levelNama(q.level)) +
       '</span><h2>' + esc(q.judul) + "</h2></div>";
  h += '<div class="qtext"><p>' + esc(q.tanya) + "</p>";
  h += '<div class="cols"><span>' + esc(ph) + "</span></div>";
  if(q.sel) h += '<div class="cols"><span>Nama kolom:</span>' + q.sel.map(s => '<span class="tagcol">' + esc(s) + "</span>").join("") + "</div>";
  if(q.verify.kind === "struct") h += '<div class="note"><span>Soal ini memakai basis data besar (~6.000 pesanan). Pemeriksaannya lewat rencana eksekusi, bukan hasil query.</span></div>';
  h += "</div>";

  h += '<div class="editor"><div class="codewrap">';
  h += '<div class="codebar"><span class="t">' + (q.verify.kind === "script" || q.verify.kind === "struct" ? "skrip SQL" : "query") +
       '</span><span class="sp"></span><span class="t hint">Ctrl+Enter memeriksa · Tab = spasi</span></div>';
  h += '<div class="codestack"><pre class="hl" id="hl" aria-hidden="true"></pre>';
  h += '<textarea id="sql" spellcheck="false" autocomplete="autocorrect-off" autocapitalize="off" placeholder="-- tulis SQL di sini"></textarea></div>';
  h += "</div></div>";

  h += '<div class="actions">';
  h += '<button type="button" class="btn" id="btnrun">Periksa</button>';
  h += '<button type="button" class="btn sec" id="btnexec">Jalankan saja</button>';
  h += '<button type="button" class="btn sec" id="btnclear">Bersihkan</button>';
  h += '<button type="button" class="btn sec" id="btnhint" data-step="0">Petunjuk</button>';
  h += '<button type="button" class="btn sec" id="btnkey">Kunci jawaban</button>';
  h += '<span class="kb" id="stat">' + (state.progress[q.id] === "ok" ? "sudah selesai" : "Ctrl+Enter") + "</span>";
  h += '</div><div id="resultbox" role="status" aria-live="polite"></div>';

  document.getElementById("stage").innerHTML = h;

  const ta = document.getElementById("sql");
  const hl = document.getElementById("hl");
  const paint = () => { hl.innerHTML = highlight(ta.value); };
  ta.value = draft; paint();
  const sync = () => { hl.scrollTop = ta.scrollTop; hl.scrollLeft = ta.scrollLeft; };
  /* Keep the highlighted layer lined up with the real text: both layers share
     the same box, wrap rules and tab width, and the highlighter follows the
     textarea's scroll after any edit that could change layout. */
  ta.addEventListener("input", () => { state.drafts[q.id] = ta.value; paint(); requestAnimationFrame(sync); scheduleSave(); });
  ta.addEventListener("scroll", sync);
  window.addEventListener("resize", sync);
  ta.addEventListener("keydown", e => {
    if((e.ctrlKey || e.metaKey) && e.key === "Enter"){ e.preventDefault(); doCheck(true); }
    if(e.key === "Tab"){ e.preventDefault(); const s = ta.selectionStart, en = ta.selectionEnd; ta.value = ta.value.slice(0,s) + "  " + ta.value.slice(en); ta.selectionStart = ta.selectionEnd = s + 2; paint(); }
  });
  document.getElementById("btnrun").addEventListener("click", () => doCheck(true));
  document.getElementById("btnexec").addEventListener("click", () => doExec());
  document.getElementById("btnclear").addEventListener("click", () => { ta.value = ""; state.drafts[q.id] = ""; paint(); document.getElementById("resultbox").innerHTML = ""; save(); ta.focus(); });
  document.getElementById("btnhint").addEventListener("click", e => {
    const b = e.currentTarget; let step = parseInt(b.dataset.step || "0", 10);
    if(step < q.hint.length){ showHint(q, step); step++; b.dataset.step = String(step); b.textContent = step < q.hint.length ? "Petunjuk lagi" : "Petunjuk habis"; if(step >= q.hint.length) b.disabled = true; }
  });
  document.getElementById("btnkey").addEventListener("click", () => showKey(q));
}

function showHint(q, i){
  const box = document.getElementById("resultbox");
  const old = box.querySelector(".hintbox");
  const div = document.createElement("div");
  div.className = "result warn hintbox";
  div.innerHTML = "<h3>Petunjuk " + (i+1) + " dari " + q.hint.length + "</h3><p>" + md(q.hint[i]) + "</p>";
  if(old) old.replaceWith(div); else box.prepend(div);
}
function showKey(q){
  const okYet = state.progress[q.id] === "ok";
  const box = document.getElementById("resultbox");
  const old = box.querySelector(".keybox"); if(old) old.remove();
  const div = document.createElement("div");
  div.className = "result keybox" + (okYet ? "" : " warn");
  div.innerHTML = "<h3>Kunci jawaban</h3><p>" +
    (okYet ? "Kamu sudah menyelesaikannya sendiri. Bandingkan dengan cara ini." : "Coba dulu sampai menyerah. Setelah membaca, tutup dan tulis ulang dari ingatan.") +
    "</p><pre>" + esc(q.kunci) + "</pre>";
  box.prepend(div);
}
const md = s => esc(s).replace(/`([^`]+)`/g, "<code>$1</code>");

function planBlock(got){
  if(!got || !got.struct) return "";
  let h = '<div class="tblwrap"><table class="res"><thead><tr><th>Pemeriksaan</th><th>Hasil</th></tr></thead><tbody>';
  for(const n of got.struct.notes){
    h += "<tr><td>" + esc(n.idx || n.plan) + '</td><td>' + (n.hit ? "terpenuhi" : "belum") + "</td></tr>";
  }
  h += "</tbody></table></div>";
  const last = got.struct.notes.filter(n => n.text).slice(-1)[0];
  if(last) h += '<p class="cap">Rencana eksekusi terakhir</p><pre class="plan">' + esc(last.text) + "</pre>";
  return h;
}

function paintResult(q, res){
  const box = document.getElementById("resultbox");
  const old = box.querySelector(".runbox"); if(old) old.remove();
  const div = document.createElement("div");
  div.className = "result runbox";
  let h = "";
  if(res.status === "ok"){
    div.classList.add("ok");
    h += "<h3>Benar · lolos di dua basis data</h3>";
    h += "<p>" + (q.verify.kind === "struct" ? "Rencana eksekusinya sekarang memakai indeks yang tepat. Postgres memilih jalan termurah, dan kamu berhasil membuat jalannya tersedia."
         : q.verify.kind === "script" ? "Skripnya berjalan dan meninggalkan basis data persis seperti semula."
         : "Hasilnya cocok dengan harapan, dan tetap cocok ketika datanya diubah.") + "</p>";
    if(q.verify.kind === "struct") h += planBlock(res.got); else h += table(res.got.fields, res.got.rows, "Hasil kamu");
  }else if(res.status === "plan"){
    div.classList.add("bad");
    h += "<h3>Rencananya belum berubah</h3><p>Query pembuktian itu masih memindai seluruh tabel. Bandingkan daftar pemeriksaan di bawah dengan soal.</p>";
    h += planBlock(res.got);
  }else if(res.status === "alias"){
    div.classList.add("warn");
    h += "<h3>Nilainya benar, nama kolomnya belum</h3><p>Isinya sudah tepat, tetapi kolom yang dihasilkan belum bernama seperti yang diminta soal. Beri nama dengan <code>AS</code>.</p>";
    h += '<div class="cols">' + (res.sel||[]).map(s=>'<span class="tagcol">'+esc(s)+"</span>").join("") + "</div>";
    h += table(res.got.fields, res.got.rows, "Hasil kamu");
  }else if(res.status === "narrow"){
    div.classList.add("warn");
    h += "<h3>Benar untuk data ini, salah untuk data lain</h3><p>Query-mu cocok di tabel yang kamu lihat, tetapi meleset ketika isi datanya diubah. Gejala paling umum: ada angka, nama kota, atau tanggal yang ditulis langsung, padahal seharusnya diambil dari kolom.</p>";
    h += table(res.got.fields, res.got.rows, "Hasilmu di data yang kamu lihat");
  }else if(res.status === "wrong"){
    div.classList.add("bad");
    h += "<h3>Belum cocok</h3><p>" + esc(res.why) + "</p>";
    h += table(res.got.fields, res.got.rows, "Hasil kamu");
    const wc = q.sel || (res.got.fields || []);
    h += table(wc, res.want, "Harapan");
  }else if(res.status === "error"){
    div.classList.add("bad");
    h += "<h3>Query-nya gagal dijalankan</h3><p>PostgreSQL menolaknya sebelum sempat membandingkan hasil. Pesannya:</p><pre>" + esc(res.error) + "</pre>";
    h += "<p>Periksa ejaan nama tabel dan kolom, jumlah tanda kurung, serta koma antar kolom. Nama kolom yang benar ada di panel Skema. Ingat bahwa Postgres menuntut kolom di <code>SELECT</code> ikut disebut di <code>GROUP BY</code>.</p>";
  }else{
    h += "<h3>Masih kosong</h3><p>Tulis query dulu, lalu tekan Periksa.</p>";
  }
  div.innerHTML = h;
  box.prepend(div);
  const r = box.querySelector(".runbox"); if(r) r.scrollIntoView({block:"nearest", behavior:"smooth"});
}

async function doCheck(updateProgress){
  const q = QUESTIONS.find(x => x.id === state.cur);
  const ta = document.getElementById("sql");
  const btn = document.getElementById("btnrun");
  const busy = q.verify.kind === "struct" || q.verify.kind === "script";
  if(busy){ btn.disabled = true; btn.textContent = "Memeriksa…"; }
  const res = await check(q, ta ? ta.value : "");
  btn.disabled = false; btn.textContent = "Periksa";
  if(updateProgress){
    if(res.status === "ok"){
      const first = state.progress[q.id] !== "ok";
      state.progress[q.id] = "ok";
      if(first){
        const L = q.level;
        if(levelDone(L) && state.unlocked === L && L < LEVELS.length){ state.unlocked = L + 1; toast("Tingkat " + L + " selesai. Tingkat " + (L+1) + " · " + levelNama(L+1) + " terbuka."); }
        else toast("Tepat. Satu soal selesai.");
        renderRail();
      }
    }else if(res.status !== "empty"){
      if(state.progress[q.id] !== "ok") state.progress[q.id] = "try";
      renderRail();
    }
  }
  paintResult(q, res); renderTop(); save();
}

async function doExec(){
  const q = QUESTIONS.find(x => x.id === state.cur);
  const ta = document.getElementById("sql");
  const box = document.getElementById("resultbox");
  const old = box.querySelector(".execbox"); if(old) old.remove();
  const div = document.createElement("div");
  div.className = "result execbox";
  let h = "<h3>Dijalankan tanpa dinilai</h3>";
  try{
    if(q.verify.kind === "script" || q.verify.kind === "struct"){
      const r = await runAnswer("A", q, ta.value);
      h += "<p>Skripnya berjalan tanpa galat.</p>";
      if(r.struct) h += planBlock(r);
    }else{
      const r = await runAnswer("A", q, ta.value);
      h += "<p>Query berjalan. " + (r.rows||[]).length + " baris.</p>" + table(r.fields, r.rows, "Hasil");
    }
  }catch(e){ h += "<p>Galat:</p><pre>" + esc((e.message||String(e)).trim()) + "</pre>"; }
  div.innerHTML = h; box.prepend(div);
}

let saveTimer = null;
const scheduleSave = () => { clearTimeout(saveTimer); saveTimer = setTimeout(save, 400); };
function select(id, origin){
  state.cur = id; state.results = {}; save(); renderRail(); renderStage();
  /* renderStage rebuilds the editor, so focus would be lost. Give it back to
     the same question button, which still exists in the rebuilt rail. */
  if(origin){ const again = document.querySelector('[data-q="' + id + '"]'); if(again) again.focus({preventScroll:true}); }
  else window.scrollTo({top:0, behavior:"smooth"});
}
let toastTimer = null;
function toast(msg){
  const t = document.getElementById("toast"); t.textContent = msg; t.classList.add("on");
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove("on"), 4200);
}

/* ----------------------------------------------------------- data panel */
let previewTable = "pesanan", previewWhich = "A";
function renderData(){
  document.getElementById("schema").textContent = BANK.schema;
  const c = BANK.counts[previewWhich];
  document.getElementById("rowcounts").textContent = Object.keys(c).map(k => k + " " + c[k]).join(" · ");
  const tabs = document.getElementById("tabs");
  tabs.innerHTML = Object.keys(BANK.headers).map(t => '<button type="button" class="tab' + (t === previewTable ? " on" : "") + '" data-t="' + t + '">' + t + "</button>").join("") +
    '<button type="button" class="tab" data-swap="1">lihat data ' + (previewWhich === "A" ? "kedua" : "pertama") + "</button>";
  tabs.querySelectorAll("[data-t]").forEach(b => b.addEventListener("click", () => { previewTable = b.dataset.t; renderData(); }));
  tabs.querySelector("[data-swap]").addEventListener("click", () => { previewWhich = previewWhich === "A" ? "B" : "A"; renderData(); });
  const cols = BANK.headers[previewTable], rows = BANK.preview[previewWhich][previewTable];
  document.getElementById("preview").innerHTML = table(cols, rows, null);
  document.getElementById("previewcap").textContent = "6 baris pertama dari " + BANK.counts[previewWhich][previewTable] +
    " baris · " + (previewWhich === "A" ? "data yang kamu kerjakan" : "data uji kedua");
}

/* ---------------------------------------------------------------- boot */
async function start(){
  if(window.__booted) return; window.__booted = true;
  state = Object.assign(blank(), load() || {});
  if(!QUESTIONS.some(q => q.id === state.cur)) state.cur = QUESTIONS[0].id;
  state.drafts = state.drafts || {}; state.progress = state.progress || {}; state.results = {};
  const msg = document.getElementById("bootmsg");
  try{
    const mod = await import(CDN);
    PGliteCtor = mod.PGlite;
    const probe = await PGliteCtor.create();
    const v = await probe.query("SELECT version()");
    await probe.close();
    document.getElementById("footverify").textContent =
      "Bank soal sudah diverifikasi ulang di PostgreSQL native sebelum dimuat ke halaman ini.";
    msg.textContent = "";
    renderRail(); renderStage(); renderTop(); renderData();
  }catch(e){
    msg.innerHTML = "<b>PostgreSQL tidak bisa disiapkan.</b> " + esc((e.message||String(e)).trim()) +
      "<br>Muat ulang halaman. Kalau tetap gagal, kemungkinan jaringan memblokir penyedia pustaka.";
  }
  try{ window.claude?.hot?.snapshot?.(() => ({state})); }catch(e){}
  return true;
}

let resetArmed = false;
document.getElementById("btnreset").addEventListener("click", () => {
  const b = document.getElementById("btnreset");
  if(!resetArmed){ resetArmed = true; b.textContent = "Tekan sekali lagi untuk menghapus"; setTimeout(() => { resetArmed = false; b.textContent = "Ulangi dari awal"; }, 4000); return; }
  resetArmed = false; b.textContent = "Ulangi dari awal"; state = blank(); save(); renderRail(); renderStage(); renderTop(); toast("Kemajuan dikosongkan.");
});

const bootPromise = window.claude?.hot?.ready ? window.claude.hot.ready(start) : start();

/* small debug surface, also used by the functional test */
window.__game = { QUESTIONS, BANK, check, runAnswer, get state(){ return state; }, highlight, ready: bootPromise, get PGliteCtor(){ return PGliteCtor; } };
</script>
"""

html = TEMPLATE.replace("@@BANK@@", js(bank))
target = OUT / "latihan-sql.html"
target.write_text(html, encoding="utf-8")
(OUT / "index-game.html").write_text(html, encoding="utf-8")

print("wrote", target)
print("bytes   :", len(html.encode("utf-8")))
print("soal    :", len(bank["questions"]))
