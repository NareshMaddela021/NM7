// SQL Practice: running a query on one dataset (a sql.js Database, in the browser's worker or in node for the
// content builder) and comparing two results. No browser APIs here.

const NUM = /^\s*[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?\s*$/;
const cell = (v) => (v instanceof Uint8Array ? `[${v.length} bytes]` : typeof v === 'bigint' ? Number(v) : v);

/** A number for a cell that is a number or numeric text, else null. */
export function asNum(v) {
  if (typeof v === 'number') return Number.isFinite(v) ? v : null;
  if (typeof v === 'string' && NUM.test(v)) return Number(v);
  return null;
}

/** Two cells match: both NULL; both numbers (or numeric text) within 1e-6; else the same text. */
export function sameCell(a, b) {
  if (a == null || b == null) return a == null && b == null;
  const x = asNum(a); const y = asNum(b);
  if (x !== null && y !== null) return Math.abs(x - y) <= 1e-6 * Math.max(1, Math.abs(x), Math.abs(y));
  return String(a) === String(b);
}

/** The judge's sort key for a row: unordered results are sorted by it before their rows are matched. */
export const sortKey = (row) => row.map((v) => {
  if (v == null) return '0';
  const n = asNum(v);
  return n !== null ? `1${Number(n.toPrecision(6))}` : `2${String(v)}`;
}).join('\u0001');

/** Two rows match: the same length and every cell matches (sameCell). */
export const sameRow = (a, b) => a.length === b.length && a.every((v, j) => sameCell(v, b[j]));

/** Same result: the same number of columns and rows, and every cell matches; row order counts only if ordered. */
export function sameResult(got, exp, ordered = false) {
  if (!got || !exp || got.error || exp.error) return false;
  if (got.columns.length !== exp.columns.length || got.rows.length !== exp.rows.length) return false;
  const g = ordered ? got.rows : [...got.rows].sort((a, b) => (sortKey(a) < sortKey(b) ? -1 : sortKey(a) > sortKey(b) ? 1 : 0));
  const e = ordered ? exp.rows : [...exp.rows].sort((a, b) => (sortKey(a) < sortKey(b) ? -1 : sortKey(a) > sortKey(b) ? 1 : 0));
  return g.every((row, k) => sameRow(row, e[k]));
}

/** The line of a SQLite error in the person's SQL: near "X" -> the line of the last X; incomplete input -> the last line. */
export function errorLine(sql, message) {
  const text = String(sql || '');
  const near = /near "([^"]*)"/.exec(message || '');
  if (near && near[1]) {
    const tok = near[1].replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const word = /^\w/.test(near[1]) ? `(?<![\\w])${tok}(?![\\w])` : tok; // a whole word, not "t" inside "SELECT"
    const all = [...text.matchAll(new RegExp(word, 'gi'))]; // the last one: the parser stops at the first token it can't use,
    const m = all[all.length - 1]; //                         and earlier copies of the same word were read fine
    if (m) return text.slice(0, m.index).split('\n').length;
  }
  if (/incomplete input/i.test(message || '')) return text.replace(/\s+$/, '').split('\n').length;
  return 0;
}

/** A SQLite error as people read it: "Line 2: near "FORM": syntax error", and the tables to pick from when a
 *  table or column is unknown. */
export function friendlyError(sql, message, tables = []) {
  let msg = String(message || 'Something went wrong.').replace(/^Error:\s*/, '');
  const line = errorLine(sql, msg);
  if (/no such table/i.test(msg) && tables.length) msg += `. Tables here: ${tables.join(', ')}`;
  if (/no such column/i.test(msg)) msg += '. Check the spelling and which table the column is in';
  return line ? `Line ${line}: ${msg}` : msg;
}

export function tableNames(db) {
  const r = db.exec("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name");
  return r.length ? r[0].values.map((v) => v[0]) : [];
}

/** Runs setup (schema + rows), then sql (the last statement that returns rows is the result), then after (a SELECT
 *  for statement problems). -> { columns, rows } | { error } (the error of the person's SQL, with its line). */
function runStatements(db, sql) {
  let last = null;
  for (const st of db.iterateStatements(sql)) {
    try {
      const columns = st.getColumnNames();
      const rows = [];
      while (st.step()) rows.push(st.get().map(cell));
      if (columns.length) last = { columns, rows }; // a SELECT with no rows still counts as a result
    } finally { st.free(); }
  }
  return last;
}

/** Runs setup (schema + rows), then sql (the last statement that returns columns is the result, even with no rows),
 *  then after (a SELECT, for statement problems). -> { columns, rows } | { error } (with the line in the person's SQL). */
export function runAll(db, setup, sql, after) {
  db.exec(setup);
  let last;
  try { last = runStatements(db, sql); } catch (e) { return { error: friendlyError(sql, e?.message || String(e), tableNames(db)) }; }
  if (after) {
    try { last = runStatements(db, after); } catch (e) { return { error: friendlyError('', e?.message || String(e), tableNames(db)) }; }
  }
  if (!last) return { error: 'Your SQL ran but gave no table to compare. End with a SELECT.' };
  return last;
}

const NOT_A_QUERY = /syntax error|incomplete input|unrecognized token/i;

/** Run selected and Run a CTE (SQL Debug, part 2): setup, then one read-only SELECT (PRAGMA query_only, so nothing
 *  can change the tables). -> { columns, rows } | { error }. kind 'selection': a syntax error means the selection is
 *  not a whole query, so it says notQuery instead; ctes: the editor's CTE names, so a selection that reads one of
 *  them says to use Run a CTE. kind 'cte': the error as SQLite gave it, without a line (the query is built). */
export function runPart(db, setup, sql, { kind = 'selection', notQuery = 'Select a full SELECT to run.', ctes = [] } = {}) {
  db.exec(setup);
  db.exec('PRAGMA query_only = ON');
  let last;
  try { last = runStatements(db, sql); } catch (e) {
    const msg = String(e?.message || e).replace(/^Error:\s*/, '');
    if (kind === 'selection' && NOT_A_QUERY.test(msg)) return { error: notQuery };
    const cte = /no such table: (\S+)/i.exec(msg)?.[1];
    const hit = cte && ctes.find((n) => n.toLowerCase() === cte.toLowerCase());
    if (kind === 'selection' && hit) return { error: `${hit} is a CTE of your query: pick it in Run a CTE to see its rows.` };
    return { error: kind === 'cte' ? friendlyError('', msg, tableNames(db)).replace(/^Line \d+: /, '') : friendlyError(sql, msg, tableNames(db)) };
  }
  if (!last) return { error: notQuery };
  return last;
}
