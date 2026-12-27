/**
 * Verifies the performance questions (level 5).
 *
 * These have no expected result set: they are judged on the execution plan.
 * Each question says which indexes must exist and whether the plan for its
 * evidence query must (or must not) contain an index scan. The plans are read
 * from PostgreSQL itself, so the expectation is not a guess about what the
 * planner does.
 */

import { readFileSync } from 'node:fs'
import { PGlite } from '@electric-sql/pglite'

const bank = JSON.parse(readFileSync(new URL('../bank.json', import.meta.url), 'utf8'))
const perf = bank.questions.filter(q => q.verify.kind === 'struct' && q.verify.perf === 'big')

function splitScript(sql) {
  const out = []
  let buf = '', inStr = false
  for (const c of sql) {
    if (c === "'") inStr = !inStr
    buf += c
    if (c === ';' && !inStr) { out.push(buf.trim()); buf = '' }
  }
  if (buf.trim()) out.push(buf.trim())
  return out.filter(Boolean)
}

async function plan(db, sql) {
  const r = await db.query('EXPLAIN ' + sql)
  return r.rows.map(x => Object.values(x)[0]).join('\n').toLowerCase()
}

function planKind(text, mode) {
  const hasIndex = text.includes('index scan') || text.includes('index only scan') || text.includes('bitmap')
  return mode === 'index' ? hasIndex : !hasIndex
}

const failures = []
console.log(`performance questions: ${perf.length}\n`)

for (const q of perf) {
  const db = await PGlite.create()
  await db.exec(bank.schema)
  await db.exec(bank.fixtures.A)
  await db.exec(bank.big)

  const v = q.verify
  const notes = []
  let ok = true

  // the plan must be the wrong shape BEFORE the learner's answer runs
  for (const p of (v.plan || [])) {
    const before = await plan(db, p.sql)
    const badBefore = planKind(before, p.expect)
    notes.push(`sebelum[${p.label}]=${badBefore ? 'sudah benar?' : 'seq'}`)
    if (badBefore) { ok = false; notes.push('!! soal tidak menguji apa pun') }
  }
  for (const p of (v.plan_not || [])) {
    const before = await plan(db, p.sql)
    notes.push(`sebelum[${p.label}]=${planKind(before, p.expect) ? 'seq' : 'index?'}`)
    if (!planKind(before, p.expect)) { ok = false; notes.push('!! soal tidak menguji apa pun') }
  }

  for (const stmt of splitScript(q.kunci)) {
    try { await db.exec(stmt) } catch (e) { notes.push('GAGAL: ' + e.message.slice(0, 60)); ok = false }
  }

  for (const idx of (v.index || [])) {
    const r = await db.query('SELECT 1 FROM pg_indexes WHERE indexname = $1', [idx])
    const hit = r.rows.length > 0
    notes.push(`${idx}=${hit ? 'ada' : 'TIDAK ADA'}`)
    ok = ok && hit
  }
  for (const p of (v.plan || [])) {
    const after = await plan(db, p.sql)
    const hit = planKind(after, p.expect)
    notes.push(`sesudah[${p.label}]=${hit ? 'index' : 'SEQ'}`)
    ok = ok && hit
  }
  for (const p of (v.plan_not || [])) {
    const after = await plan(db, p.sql)
    const hit = planKind(after, p.expect)
    notes.push(`sesudah[${p.label}]=${hit ? 'seq' : 'INDEX? (seharusnya seq)'}`)
    ok = ok && hit
  }

  await db.close()
  if (!ok) failures.push(q.id)
  console.log(`${q.id.padEnd(24)} ${ok ? 'ok  ' : 'FAIL'}  ${notes.join(' | ')}`)
}

console.log('\nkegagalan:', failures.length, failures.join(',') || '')
process.exit(failures.length ? 1 : 0)
