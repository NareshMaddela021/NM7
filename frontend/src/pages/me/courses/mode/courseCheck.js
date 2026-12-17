// SQL course mode (PR CM1), pure: how a course coding question is checked (PLAN CM, CM4's contract). The model answer
// and the student's query run on a fresh copy of the question's database (lib/sql/run.js 'check'); the two results
// are then checked 3 ways: 1 the columns (how many and their names), 2 the number of rows, 3 the exact rows (in order
// when the question says order matters, the SQL practice judge's own rule, lib/sql/sqlcore sameResult). Each check
// passed gives points, 10 in all: 3 + 3 + 4. Solved when all 3 pass.
import { sameResult } from '../../../../lib/sql/sqlcore';

export const CHECK_NAMES = ['Columns: the same number and names', 'Rows: the same number of rows', 'Exact rows: the same values'];
const POINTS = [3, 3, 4];
const rowCount = (r) => (Number.isFinite(r?.total) ? r.total : r?.rows?.length || 0);

/** { passed: [bool, bool, bool], checks: 0-3, score: 0-10, verdict: 'accepted' | 'wrong' | 'error' }. */
export function checkResult(got, expected, ordered = false) {
  if (!got || got.error || !expected || expected.error) return { passed: [false, false, false], checks: 0, score: 0, verdict: got?.error ? 'error' : 'wrong' };
  const cols = got.columns.length === expected.columns.length && got.columns.every((c, k) => String(c).toLowerCase() === String(expected.columns[k]).toLowerCase());
  const count = rowCount(got) === rowCount(expected);
  const exact = sameResult(got, expected, !!ordered);
  const passed = [cols, count, exact];
  const checks = passed.filter(Boolean).length;
  return { passed, checks, score: passed.reduce((n, p, k) => n + (p ? POINTS[k] : 0), 0), verdict: checks === 3 ? 'accepted' : 'wrong' };
}

/** The SQL practice Compare view's `judged` (lib/sql judgeRuns' shape) for one run, with the course's verdict. */
export function judgedOf(run, check) {
  const ok = check.verdict === 'accepted';
  return { cases: [{ ...run, ok }], firstBad: ok ? -1 : 0, passed: ok ? 1 : 0, total: 1, verdict: check.verdict };
}

/** The table names a database's SQL creates (for Show tables without CM2's meta). */
export const tablesIn = (sql) => [...String(sql || '').matchAll(/CREATE TABLE\s+(?:IF NOT EXISTS\s+)?["`]?(\w+)/gi)].map((m) => m[1]);
