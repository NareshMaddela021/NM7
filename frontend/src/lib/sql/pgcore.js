// SQL Practice in PostgreSQL: the practice tables for PostgreSQL, and running a query on them in PGlite (in the
// browser's worker, or in node for the content builder). No browser APIs here.
//
// The datasets are written for SQLite (dates as text, REAL for money). pgSchema() gives PostgreSQL its usual types:
// columns named *_date / *_on become DATE, *_time / *_at (and PG_TIMESTAMPS) become TIMESTAMP, and REAL becomes NUMERIC (so
// ROUND(x, 2) works as people expect). The rows load unchanged. Each run happens inside a transaction that is rolled
// back, so one database serves every run (creating a database is slow; PostgreSQL rolls back CREATE TABLE too).

/** Columns named like dates that hold a date and a time (checked by sqlTopics.test.js against the rows). */
export const PG_TIMESTAMPS = ['added_on'];

export const pgSchema = (schema) => String(schema || '')
  .replace(/\bREAL\b/g, 'NUMERIC')
  .replace(/\b(\w+)\s+TEXT\b/g, (m, col) => (PG_TIMESTAMPS.includes(col) || /_(?:time|at)$/.test(col) ? `${col} TIMESTAMP` : /_(?:date|on)$/.test(col) ? `${col} DATE` : m));

/** PGlite parsers that keep dates, timestamps, NUMERIC and BIGINT as the text PostgreSQL prints (no time zones, no
 *  rounding). `types` is PGlite's type-id table. */
export function pgParsers(types) {
  const raw = (v) => v;
  return { [types.DATE]: raw, [types.TIMESTAMP]: raw, [types.TIMESTAMPTZ]: raw, [types.NUMERIC]: raw, [types.INT8]: raw, [types.TIME]: raw, [types.INTERVAL]: raw };
}

const cell = (v) => {
  if (typeof v === 'boolean') return v ? 1 : 0; // like SQLite, so the expected answers compare
  if (typeof v === 'bigint') return String(v);
  if (v instanceof Date) return v.toISOString().slice(0, v.getUTCHours() || v.getUTCMinutes() || v.getUTCSeconds() ? 19 : 10).replace('T', ' ');
  if (v instanceof Uint8Array) return `[${v.length} bytes]`;
  if (v !== null && typeof v === 'object') return JSON.stringify(v);
  return v;
};
const table = (r) => ({ columns: r.fields.map((f) => f.name), rows: r.rows.map((row) => (Array.isArray(row) ? row : r.fields.map((f) => row[f.name])).map(cell)) });

// A transaction statement: at the start or after a ';', then the keyword alone (CASE ... END on its own line is fine).
const TX = /(?:^|;)\s*(?:begin|commit|rollback|end|abort|start\s+transaction|savepoint\s+\w+|release(?:\s+savepoint)?\s+\w+)\s*(?:;|$|\s+(?:transaction|work)\b)/i;

/** A PostgreSQL error as people read it: "Line 2: column "nme" does not exist", with the tables to pick from when a
 *  table is unknown. position is PostgreSQL's 1-based character position in the SQL. */
export function pgFriendlyError(sql, e, tables = []) {
  let msg = String(e?.message || e || 'Something went wrong.').replace(/^error:\s*/i, '');
  if (/relation "[^"]*" does not exist/i.test(msg) && tables.length) msg += `. Tables here: ${tables.join(', ')}`;
  if (/column "[^"]*" does not exist/i.test(msg)) msg += '. Check the spelling and which table the column is in';
  const pos = Number(e?.position);
  const line = pos > 0 ? String(sql || '').slice(0, pos - 1).split('\n').length : 0;
  return line ? `Line ${line}: ${msg}` : msg;
}

/** Runs setup, then sql (the last statement that returns columns is the result), then after (a SELECT, for statement
 *  problems), and rolls everything back. -> { columns, rows } | { error }. */
export async function pgRunAll(db, setup, sql, after, { parsers, tables = [] } = {}) {
  if (TX.test(sql || '')) return { error: 'No BEGIN, COMMIT or ROLLBACK needed here: each run starts from fresh tables.' };
  const opts = { rowMode: 'array', parsers };
  await db.exec('BEGIN');
  try {
    try { await db.exec(setup); } catch (e) { return { error: `The practice tables did not load: ${e?.message || e}` }; }
    let last = null;
    try {
      for (const r of await db.exec(sql, opts)) if (r.fields?.length) last = table(r);
    } catch (e) { return { error: pgFriendlyError(sql, e, tables) }; }
    if (after) {
      try {
        for (const r of await db.exec(after, opts)) if (r.fields?.length) last = table(r);
      } catch (e) { return { error: pgFriendlyError('', e, tables) }; }
    }
    if (!last) return { error: 'Your SQL ran but gave no table to compare. End with a SELECT.' };
    return last;
  } finally {
    try { await db.exec('ROLLBACK'); } catch { /* already rolled back */ }
  }
}
