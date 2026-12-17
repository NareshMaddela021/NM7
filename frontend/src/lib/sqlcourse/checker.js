// SQL course mode (PR CM4): checking a course coding question. The student's SQL and the question's solution each run
// on their own fresh copy of the lesson's sample database (the SQL Practice SQLite worker, lib/sql/run.js), and the
// two results are compared in 3 checks:
//   1. columns: the same number of columns, with the same names (case does not matter);
//   2. rows: the same number of rows;
//   3. exact: every row matches (in order when the question's orderMatters is true).
// Score out of 10: 0, 3, 6 or 10 for 0 to 3 checks passed. Nothing here is saved: course progress follows the course
// rules, and Practice > SQL progress is never touched.
import { runSql } from '../sql/run';
import { sameResult } from '../sql/sqlcore';

export const CHECKS = [
  { id: 'columns', label: 'Same columns' },
  { id: 'rows', label: 'Same number of rows' },
  { id: 'exact', label: 'Same rows' },
];

const SCORES = [0, 3, 6, 10];
const names = (r) => (r?.columns || []).map((c) => String(c).trim().toLowerCase());

/** Score out of 10 for a number of checks passed (0 to 3). */
export const scoreFor = (passed) => SCORES[Math.max(0, Math.min(3, passed | 0))];

/** Compares the student's result with the solution's. expected/got: { columns, rows } | { error }.
 *  -> { checks: [{ id, label, ok }], passed, score, solved, error } (error: the student's SQL error, if any). */
export function grade(expected, got, orderMatters = false) {
  if (!expected || expected.error) throw new Error(`The solution did not run: ${expected?.error || 'no result'}`);
  const bad = !got || Boolean(got.error);
  const a = names(expected); const b = names(got);
  const ok = {
    columns: !bad && a.length === b.length && a.every((n, i) => n === b[i]),
    rows: !bad && got.rows.length === expected.rows.length,
    exact: !bad && sameResult(got, expected, Boolean(orderMatters)),
  };
  ok.exact = ok.exact && ok.columns;
  const checks = CHECKS.map((c) => ({ ...c, ok: ok[c.id] }));
  const passed = checks.filter((c) => c.ok).length;
  return { checks, passed, score: scoreFor(passed), solved: passed === 3, error: bad ? (got?.error || 'No result') : null };
}

/** Runs the student's SQL and the question's solution on fresh copies of the database built by `setup` (the
 *  database's CREATE and INSERT script) and grades them.
 *  -> { status: 'ok', expected, got, ...grade } | { status: 'timeout' | 'loadfail' | 'stopped' | 'error', error }. */
export async function checkQuestion(question, sql, setup, { run = runSql } = {}) {
  const { done } = run({ mode: 'check', dialect: 'sqlite', setups: [setup], answer: question.solution, user: sql });
  const r = await done;
  if (r.status !== 'ok') return { status: r.status, error: r.error || null };
  const { expected, got } = r.runs[0] || {};
  return { status: 'ok', expected, got, ...grade(expected, got, question.orderMatters) };
}
