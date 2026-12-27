// Excel course (slug excel): judging one practice task or assignment of the course mode on nm7's own spreadsheet
// engine (lib/excel/judge.js, the same judge as the Excel practice tasks and Try it). A task is one formula for one
// cell, filled down or right like the fill handle (cell, fill), compared cell by cell with the model formula
// (solution). Run judges it on the sheet the student sees. Submit judges it there and on every hidden check: a copy of
// the sheet with some cells changed (checks: [{ name, set: { "E2": "R105", "C5": 59 } }]: another code to look up, a
// code that is missing, other prices). A typed number, a formula that reads no cell, or a formula that only gives the
// right answers for the cells on screen never passes. `needs` names functions the formula must use (XLOOKUP).
// `fixes` are the hints for classic mistakes ({ when: { formula: 'regex' } | { result: 'error' | 'first' | ... },
// text }), the first that fits is shown. Plain module (explicit .js imports): node scripts and the tests use it too.
import { judge } from '../excel/judge.js';
import { parseRef } from '../excel/refs.js';

/** A copy of a sheet spec with some cells set ({ "E2": "R105", "C5": 59 }; null empties a cell). */
export function sheetWithSet(sheet, set = {}) {
  const rows = (sheet?.rows || []).map((r) => [...(r || [])]);
  for (const [cell, v] of Object.entries(set || {})) {
    const r = parseRef(cell);
    if (!r) throw new Error(`bad cell ${cell}`);
    while (rows.length <= r.row) rows.push([]);
    const row = rows[r.row];
    while (row.length <= r.col) row.push(null);
    row[r.col] = v;
  }
  return { ...sheet, rows };
}

/** The judge's task for a question, on its own sheet or on a hidden check's copy. */
export const taskOf = (q, check = null) => ({
  sheet: check ? sheetWithSet(q.sheet, check.set) : q.sheet,
  cell: q.cell,
  fill: q.fill,
  spill: q.spill || null,
  solution: q.solution,
  needs: q.needs || [],
  hints: q.fixes || [],
  hint: '',
});

/** Run: the formula on the sheet the student sees (lib/excel/judge.js judge(): { ok, reason, cells, hint }). */
export const runSheet = (q, formula) => judge(taskOf(q), formula);

/** Submit: the sheet the student sees, then every hidden check. { ok, passed, total, first: the visible sheet's
 *  judge result, checks: [{ name, ok, reason, hint }], hint: the first failing part's hint }. */
export function submitSheet(q, formula) {
  const first = runSheet(q, formula);
  const checks = (q.checks || []).map((c) => {
    const r = judge(taskOf(q, c), formula);
    return { name: c.name, ok: r.ok, reason: r.reason, hint: r.hint };
  });
  const passed = (first.ok ? 1 : 0) + checks.filter((c) => c.ok).length;
  const total = 1 + checks.length;
  const hint = first.ok ? checks.find((c) => !c.ok)?.hint || '' : first.hint;
  return { ok: passed === total, passed, total, first, checks, hint };
}

/** What a cell shows when the model formula runs on the sheet (or on a hidden check's copy): the examples' answers. */
export function answerAt(q, cell, check = null) {
  const r = judge(taskOf(q, check), q.solution);
  const c = r.cells.find((x) => x.cell === cell);
  return c ? c.wantText : '';
}
