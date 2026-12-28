// nm7 Courses, Excel for data analysts: judging a formula on the live sheet (a lesson's Try it and every practice
// task use this). A task says where the formula goes (cell), where it is filled to (fill, optional: down or right), the
// right formula (solution) and, optionally, functions the answer must use (needs). The student's formula is put in the
// cell, filled like the fill handle does, and every result cell is compared with the solution's result. It must be a
// formula that reads cells: a typed number, or a formula with no reference, is never right even when the number is.
// Hints: the first rule that fits, else the task's own hint.
//   when: { formula: 'regex' } (on my formula, case-insensitive) | { result: 'error' | 'first' | 'number' | 'norefs' }
//   'first': my first cell is right but a filled cell is not (the classic fill-down mistake).
// A formula that spills (SEQUENCE, TEXTSPLIT, FILTER, SORT, UNIQUE) is typed once and not filled: `spill` is the last
// cell of the block it must spill into ("E6"), and every cell from cell to spill is checked.
import { makeSheet } from './sheet.js';
import { functionsOf, isFormula, normalize, parse, readsCells, FormulaError } from './formula.js';
import { cellsIn, parseRange, parseRef, addr } from './refs.js';
import { isErr, numberFromText, tidy } from './values.js';

/** The names and tables a task's sheet defines (a formula that reads one of them reads the sheet). */
export const sheetNames = (task) => [...Object.keys(task?.sheet?.names || {}), ...Object.keys(task?.sheet?.tables || {})];

/** The cells a task checks: the formula's cell, then every cell it is filled (or spills) into. */
export function targetCells(task) {
  const end = task.fill || task.spill;
  if (!end) return [task.cell];
  const a = parseRef(task.cell);
  const b = parseRef(end);
  return cellsIn({ c1: a.col, r1: a.row, c2: b.col, r2: b.row });
}

export const fillRange = (task) => (task.fill ? `${task.cell}:${task.fill}` : null);
/** 'down', 'right' or null. */
export const fillWay = (task) => {
  if (!task.fill) return null;
  const a = parseRef(task.cell); const b = parseRef(task.fill);
  return b.row > a.row && b.col === a.col ? 'down' : b.col > a.col && b.row === a.row ? 'right' : 'both';
};

/** The sheet of a task with a formula in its cell, filled. */
export function sheetWith(task, formula, filled = true) {
  const s = makeSheet(task.sheet);
  s.put(task.cell, formula);
  if (filled && task.fill) s.fill(fillRange(task));
  return s;
}

const same = (a, b) => {
  if (typeof a === 'number' && typeof b === 'number') return Math.abs(tidy(a) - tidy(b)) <= 1e-9 * Math.max(1, Math.abs(b));
  if (isErr(a) || isErr(b)) return isErr(a) && isErr(b) && a.code === b.code;
  return a === b;
};

/** Can the formula be read? '' when yes, else why not. */
export function readable(formula) {
  try { parse(formula); return ''; } catch (e) { if (e instanceof FormulaError) return e.message; throw e; }
}

/** Judge my formula: { ok, reason, cells: [{ cell, got, want, ok, text, wantText }], hint }.
 *  reason: '' (right), 'empty', 'notFormula' (a typed value), 'norefs', 'unreadable', 'needs' (a function the task asks
 *  for is missing), 'wrong'. */
export function judge(task, formula) {
  const f = String(formula || '').trim();
  const res = (reason, extra = {}) => ({ ok: reason === '', reason, cells: [], hint: reason ? hintFor(task, f, reason, extra.cells || []) : '', ...extra });
  if (!f) return res('empty');
  if (!isFormula(f)) return res('notFormula');
  if (readable(f)) return res('unreadable', { why: readable(f) });
  if (!readsCells(f, sheetNames(task))) return res('norefs');
  const mine = sheetWith(task, normalize(f));
  const right = sheetWith(task, task.solution);
  const cells = targetCells(task).map((cell) => {
    const got = mine.value(cell); const want = right.value(cell);
    return { cell, got, want, ok: same(got, want), text: mine.text(cell), wantText: right.text(cell) };
  });
  const missing = (task.needs || []).filter((n) => !functionsOf(f).includes(n));
  if (cells.every((c) => c.ok)) return missing.length ? res('needs', { cells, missing }) : res('', { cells });
  return res('wrong', { cells });
}

/** The hint for a wrong answer. */
export function hintFor(task, formula, reason, cells = []) {
  for (const h of task.hints || []) {
    const w = h.when || {};
    if (w.formula && new RegExp(w.formula, 'i').test(formula)) return h.text;
    if (w.result === 'number' && reason === 'notFormula') return h.text;
    if (w.result === 'norefs' && reason === 'norefs') return h.text;
    if (w.result === 'error' && cells.some((c) => isErr(c.got))) return h.text;
    if (w.result === 'first' && cells.length > 1 && cells[0].ok && cells.some((c) => !c.ok)) return h.text;
  }
  return task.hint || '';
}

/** What the student typed is a plain number or text, not a formula ("324" instead of "=B2*C2*$F$1"). */
export const typedValue = (text) => !isFormula(String(text || '').trim()) && String(text || '').trim() !== '';
export const looksNumber = (text) => numberFromText(String(text || '')) !== null;

/** The task's cells as a printable list ("E2 to E6"). */
export function cellsText(task) {
  const t = targetCells(task);
  return t.length === 1 ? t[0] : `${t[0]} to ${t[t.length - 1]}`;
}

export { addr, parseRange };
