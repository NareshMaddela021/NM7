// nm7 Courses, an SQL Assignment's checks (pure). The query runs in the same SQLite as Try it (lib/sql/run.js, mode
// 'check': the lesson's tables, the reference solution and the student's query, in a worker); this file only judges.
// Check types (content/courses/EXTRAS.md):
//   { type: 'result', ordered? }   the rows are the reference solution's (the SQL practice judge's rule, sameResult)
//   { type: 'columns', columns }   the result's column names, in order (case does not matter)
//   { type: 'rowCount', n }        exactly n rows
//   { type: 'uses', pattern }      the query text matches the pattern (a regular expression, case-insensitive)
//   { type: 'avoids', pattern }    the query text does not match it
import { sameResult } from '../../sql/sqlcore';

export const SQL_CHECK_TYPES = ['result', 'columns', 'rowCount', 'uses', 'avoids'];
const sameNames = (a, b) => a.length === b.length && a.every((c, k) => String(c).toLowerCase() === String(b[k]).toLowerCase());
const matches = (pattern, sql) => { try { return new RegExp(pattern, 'i').test(String(sql || '')); } catch { return false; } };

/** One check: true or false. got / expected: { columns, rows } | { error }. */
export function sqlCheck(check, { sql, got, expected }) {
  const ok = !!got && !got.error && Array.isArray(got.rows);
  switch (check?.type) {
    case 'result': return ok && sameResult(got, expected, !!check.ordered);
    case 'columns': return ok && sameNames(got.columns, check.columns || []);
    case 'rowCount': return ok && got.rows.length === check.n;
    case 'uses': return matches(check.pattern, sql);
    case 'avoids': return !matches(check.pattern, sql);
    default: return false;
  }
}

/** Every check of an Assignment: [{ label, pass }], in the file's order. */
export const runSqlChecks = (checks, run) => (checks || []).map((c) => ({ label: c.label, pass: sqlCheck(c, run) }));
