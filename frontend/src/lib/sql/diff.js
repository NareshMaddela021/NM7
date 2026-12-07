// SQL Practice Compare: how your result differs from the expected one, row by row. Built only on the judge's own
// helpers in sqlcore (sameCell, sameRow, sameResult: the 1e-6 tolerance, NULL rules and numeric text), so it never
// disagrees with the verdict: it reports no differences exactly when sameResult says the two results are the same.
import { asNum, sameCell, sameResult, sameRow } from './sqlcore';

/** At most this many differences are listed; the rest are counted ("and 12 more"). */
export const DIFF_CAP = 50;

const s = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

/** "You returned 3 columns; 2 are expected (name, city)." ("1 column", "1 is expected" when there is one.) */
export const columnsMessage = (n, expected) => `You returned ${s(n, 'column')}; ${expected.length} ${expected.length === 1 ? 'is' : 'are'} expected (${expected.join(', ')}).`;

/** The ORDER BY of the model answer's outer query ("age DESC, patient_id"), or '' when it can't be read safely
 *  (no ORDER BY, only one inside brackets such as OVER (...), or something long). */
export function orderColumns(sql) {
  const text = String(sql || '').replace(/--[^\n]*/g, ' ').replace(/\/\*[\s\S]*?\*\//g, ' ').replace(/'(?:[^']|'')*'/g, "''");
  const all = [...text.matchAll(/\border\s+by\b/gi)];
  const m = all[all.length - 1];
  if (!m) return '';
  const depth = (str) => {
    let d = 0;
    for (const ch of str) { if (ch === '(') d += 1; else if (ch === ')') { d -= 1; if (d < 0) return -1; } }
    return d;
  };
  if (depth(text.slice(0, m.index)) !== 0) return '';
  const rest = text.slice(m.index + m[0].length).split(/;|\blimit\b|\boffset\b/i)[0];
  if (depth(rest) !== 0) return '';
  const cols = rest.replace(/\s+/g, ' ').trim();
  return cols && cols.length <= 80 ? cols : '';
}

// Rows with exactly the same cells (numbers compared as numbers) share a key; sameCell is true for every such pair.
const exactKey = (row) => row.map((v) => {
  if (v == null) return 'N';
  const n = asNum(v);
  return n !== null ? `n${n}` : `s${String(v)}`;
}).join('\u0001');

/** Matches the rows as multisets with the judge's sameRow. -> { missing: [expected row index], extra: [your row index] } */
export function matchRows(got, exp) {
  const used = new Array(got.length).fill(false);
  const paired = new Array(exp.length).fill(false);
  const buckets = new Map();
  got.forEach((r, i) => { const k = exactKey(r); if (!buckets.has(k)) buckets.set(k, []); buckets.get(k).push(i); });
  exp.forEach((r, j) => {
    const list = buckets.get(exactKey(r));
    if (list?.length) { used[list.shift()] = true; paired[j] = true; }
  });
  const left = got.map((_, i) => i).filter((i) => !used[i]);
  exp.forEach((r, j) => {
    if (paired[j]) return;
    const at = left.findIndex((i) => sameRow(got[i], r));
    if (at >= 0) { used[left[at]] = true; paired[j] = true; left.splice(at, 1); }
  });
  return { missing: exp.map((_, j) => j).filter((j) => !paired[j]), extra: left };
}

const text = (v) => (v == null ? 'NULL' : String(v));
/** How one of your cells differs from the expected one: same, null (NULL against ''), near (numbers close), other. */
function cellHint(g, e) {
  if (sameCell(g, e)) return 'same';
  if ((g == null && e === '') || (g === '' && e == null)) return 'null';
  const x = asNum(g); const y = asNum(e);
  if (x !== null && y !== null) {
    const d = Math.abs(x - y);
    if (d < 1 || d <= 0.01 * Math.max(Math.abs(x), Math.abs(y))) return 'near';
  }
  return 'other';
}

/** Notes from a missing row and an extra row that differ only by rounding or by NULL against ''. */
function hints(got, exp, missing, extra) {
  let near = ''; let nul = false;
  for (const j of missing.slice(0, DIFF_CAP)) {
    for (const i of extra.slice(0, DIFF_CAP)) {
      const kinds = got[i].map((v, c) => cellHint(v, exp[j][c]));
      if (kinds.includes('other')) continue;
      const c = kinds.indexOf('near');
      if (c >= 0 && !near) near = `Values differ: ${text(got[i][c])} (yours) vs ${text(exp[j][c])} (expected), check ROUND.`;
      if (kinds.includes('null')) nul = true;
      if (near && nul) break;
    }
    if (near && nul) break;
  }
  const notes = [];
  if (near) notes.push(near);
  if (nul) notes.push("One side has NULL where the other has an empty string (''). They are different values: NULL means no value at all. Check COALESCE, NULLIF or how the column is filled.");
  return notes;
}

/** Compares your result with the expected one by the judge's rules.
 *  -> { same, kind: 'same' | 'error' | 'columns' | 'order' | 'rows' | 'values', message, notes, gotMarks, expMarks,
 *       items: [{ type: 'missing' | 'extra', row, index }] (at most DIFF_CAP), more, total, at }
 *  gotMarks / expMarks: per row '' (matched), 'extra' (only in yours) or 'missing' (only in the expected result). */
export function diffResults(got, exp, { ordered = false, orderBy = '' } = {}) {
  const out = { same: false, kind: 'error', message: '', notes: [], gotMarks: [], expMarks: [], items: [], more: 0, total: 0, at: -1 };
  if (!got || !exp) return { ...out, message: 'Nothing to compare yet.' };
  if (got.error) return { ...out, message: 'Your query stopped with an error, so there is no result to compare yet. Fix the error first.' };
  if (exp.error) return { ...out, message: `The model answer failed here: ${exp.error}` };
  const plain = { gotMarks: got.rows.map(() => ''), expMarks: exp.rows.map(() => '') };
  if (got.columns.length !== exp.columns.length) return { ...out, ...plain, kind: 'columns', message: columnsMessage(got.columns.length, exp.columns) };
  if (sameResult(got, exp, ordered)) return { ...out, ...plain, same: true, kind: 'same', message: ordered ? 'Same rows, in the same order. No differences.' : 'Same rows. No differences.' };
  const { missing, extra } = matchRows(got.rows, exp.rows);
  if (!missing.length && !extra.length) {
    if (ordered) {
      const at = got.rows.findIndex((r, k) => !sameRow(r, exp.rows[k]));
      const marks = { gotMarks: plain.gotMarks.map((_, k) => (k === at ? 'extra' : '')), expMarks: plain.expMarks.map((_, k) => (k === at ? 'missing' : '')) };
      const need = orderBy ? `This question needs ORDER BY ${orderBy}.` : 'This question needs the rows in a set order: check your ORDER BY.';
      return { ...out, ...marks, kind: 'order', at, message: `Same rows, wrong order. ${need}`, notes: at >= 0 ? [`The first row out of place is row ${at + 1}.`] : [] };
    }
    return { ...out, ...plain, kind: 'values', message: 'Same size, but some values are different.' };
  }
  const gotMarks = plain.gotMarks.slice(); const expMarks = plain.expMarks.slice();
  for (const i of extra) gotMarks[i] = 'extra';
  for (const j of missing) expMarks[j] = 'missing';
  const all = [...missing.map((j) => ({ type: 'missing', row: exp.rows[j], index: j })), ...extra.map((i) => ({ type: 'extra', row: got.rows[i], index: i }))];
  const g = got.rows.length; const e = exp.rows.length;
  const size = g === e ? `You returned ${s(g, 'row')}, as expected, but some of them differ.` : `You returned ${s(g, 'row')}; ${e} ${e === 1 ? 'is' : 'are'} expected.`;
  const parts = [missing.length ? `${s(missing.length, 'expected row')} ${missing.length === 1 ? 'is' : 'are'} missing` : '', extra.length ? `${s(extra.length, 'row')} ${extra.length === 1 ? 'is' : 'are'} extra` : ''].filter(Boolean);
  return {
    ...out, kind: 'rows', gotMarks, expMarks, total: all.length, items: all.slice(0, DIFF_CAP), more: Math.max(0, all.length - DIFF_CAP),
    message: `${size} ${parts.join(' and ')}.`.replace(/^./, (c) => c.toUpperCase()), notes: hints(got.rows, exp.rows, missing, extra),
  };
}
