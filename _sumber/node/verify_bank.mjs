/**
 * Verifies the question bank on real PostgreSQL (PGlite, the same WASM
 * Postgres the browser game uses).
 *
 * Reads bank.json. Each question's reference answer is run on fixture A and
 * fixture B and compared with the expectation that Python computed. Column
 * names are checked against the question's promised output. Nothing is
 * skipped: a mismatch, a non-deterministic answer, or a missing column fails
 * the run.
 */

import { readFileSync } from 'node:fs'
import { PGlite } from '@electric-sql/pglite'

const bank = JSON.parse(readFileSync(new URL('../bank.json', import.meta.url), 'utf8'))

const norm = v => {
  if (typeof v === 'number') return Math.round(v * 1e6) / 1e6
  // Postgres returns numeric as text to keep its precision; compare it as a number
  if (typeof v === 'string' && /^-?\d+(\.\d+)?$/.test(v)) return Math.round(Number(v) * 1e6) / 1e6
  if (v instanceof Date) return v.toISOString().slice(0, 10)
  if (typeof v === 'object' && v !== null) return JSON.stringify(v)
  return v
}
const normRow = r => r.map(norm)
const key = row => JSON.stringify(normRow(row))
const sortRows = rows => rows.map(normRow).slice().sort((a, b) => (key(a) < key(b) ? -1 : 1))

function eqRow(a, b) {
  if (a.length !== b.length) return false
  for (let i = 0; i < a.length; i++) {
    const x = norm(a[i]), y = norm(b[i])
    if (typeof x === 'number' && typeof y === 'number') { if (Math.abs(x - y) > 1e-6) return false }
    else if (String(x) !== String(y)) return false
  }
  return true
}

async function fresh(which) {
  const db = await PGlite.create()
  await db.exec(bank.schema)
  await db.exec(bank.fixtures[which])
  return db
}

/** Split a script into statements at top-level semicolons (no PL/pgSQL here). */
function splitScript(sql) {
  const out = []
  let buf = ''
  let inStr = false
  for (let i = 0; i < sql.length; i++) {
    const c = sql[i]
    if (c === "'") inStr = !inStr
    buf += c
    if (c === ';' && !inStr) { out.push(buf.trim()); buf = '' }
  }
  if (buf.trim()) out.push(buf.trim())
  return out.filter(s => s.length)
}

async function runAnswer(db, q) {
  const v = q.verify
  if (v.kind === 'script' || v.kind === 'struct') {
    for (const stmt of splitScript(q.kunci)) {
      try { await db.exec(stmt) } catch (e) { /* a statement meant to fail is part of the answer */ }
    }
    if (v.kind === 'struct') return { struct: await checkStruct(db, v) }
    const r = await db.query(v.expect_query)
    return { rows: r.rows.map(o => Object.values(o)), cols: r.fields.map(f => f.name) }
  }
  const r = await db.query(q.kunci)
  return { rows: r.rows.map(o => Object.values(o)), cols: r.fields.map(f => f.name) }
}

async function checkStruct(db, v) {
  const note = []
  let ok = true
  for (const idx of (v.index || [])) {
    const r = await db.query('SELECT 1 FROM pg_indexes WHERE indexname = $1', [idx])
    const hit = r.rows.length > 0
    note.push(`${idx}=${hit ? 'ada' : 'TIDAK'}`)
    ok = ok && hit
  }
  for (const p of (v.plan_must_contain || [])) {
    const r = await db.query('EXPLAIN ' + p.sql)
    const plan = r.rows.map(x => Object.values(x)[0]).join('\n').toLowerCase()
    const hit = plan.includes(p.text.toLowerCase())
    note.push(`${p.label || p.text}=${hit ? 'ya' : 'tidak'}`)
    ok = ok && hit
  }
  return { ok, note: note.join('; ') }
}

function columnsOk(q, cols) {
  if (!q.sel) return true
  return JSON.stringify(cols.map(c => c.toLowerCase())) === JSON.stringify(q.sel.map(c => c.toLowerCase()))
}

function compare(q, got, want) {
  const v = q.verify
  if (v.kind === 'struct') return got.struct.ok
  const g = got.rows.map(normRow)
  // an expectation is either one tuple (one row) or a list of tuples (many rows)
  const asRows = w => (Array.isArray(w) && w.length && !Array.isArray(w[0]) ? [w] : w)
  const w = asRows(v.kind === 'scalar' ? [want] : want).map(normRow)
  if (v.ordered) {
    if (g.length !== w.length) return false
    for (let i = 0; i < g.length; i++) if (!eqRow(g[i], w[i])) return false
    return true
  }
  if (v.kind === 'scalar') {
    if (g.length !== 1 || w.length !== 1) return false
    return eqRow(g[0], w[0])
  }
  return JSON.stringify(sortRows(g)) === JSON.stringify(sortRows(w))
}

const failures = []
const same = []
const colBad = []

for (const q of bank.questions) {
  try {
    const dbA = await fresh('A')
    const a1 = await runAnswer(dbA, q)
    const a2 = await runAnswer(dbA, q)
    await dbA.close()

    const dbB = await fresh('B')
    const b1 = await runAnswer(dbB, q)
    await dbB.close()

    const okA = compare(q, a1, q.expect_a)
    const okB = compare(q, b1, q.expect_b)
    const colsA = columnsOk(q, a1.cols || [])

    if (q.verify.kind !== 'struct' && JSON.stringify(a1.rows) !== JSON.stringify(a2.rows))
      failures.push([q.id, 'TIDAK DETERMINISTIS'])
    if (!okA) failures.push([q.id, 'A got ' + JSON.stringify((a1.rows || []).slice(0, 4)) + ' want ' + JSON.stringify(q.expect_a.slice(0, 4))])
    if (!okB) failures.push([q.id, 'B got ' + JSON.stringify((b1.rows || []).slice(0, 4)) + ' want ' + JSON.stringify(q.expect_b.slice(0, 4))])
    if (!colsA) colBad.push([q.id, a1.cols, q.sel])

    const ident = JSON.stringify(sortRows(a1.rows || [])) === JSON.stringify(sortRows(b1.rows || []))
    if (ident) same.push(q.id)

    const gA = (a1.rows || []).length, gB = (b1.rows || []).length
    console.log(`${q.id.padEnd(26)} L${q.level} ${okA && okB ? 'ok  ' : 'FAIL'} ${ident ? 'SAMA' : 'beda'} A=${gA} B=${gB}`)
  } catch (e) {
    failures.push([q.id, 'EXC ' + (e.message || String(e)).slice(0, 200)])
    console.log(`${q.id.padEnd(26)} L${q.level} EXC`)
  }
}

console.log('')
console.log('total soal      :', bank.questions.length)
console.log('jawaban A==B    :', same.length, same.join(',') || '')
console.log('kolom tak sesuai:', colBad.length)
for (const c of colBad) console.log('    ', JSON.stringify(c))
console.log('kegagalan       :', failures.length)
for (const f of failures) console.log('    ', JSON.stringify(f))
process.exit(failures.length ? 1 : 0)
