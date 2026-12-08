// The Testcase panel's cases and Submit's tests. A problem's `tests` (raw JSON text [[args, expected], ...]): the first
// `visible` of them (3 unless the problem says) are Case 1..3, which the person can edit (up to 6 cases in all).
// `hidden` (optional, the same format, 10-15 per problem) are only checked on Submit, with every test in `tests`.
// A case the person changed has no known answer unless it matches one of the problem's tests.
import { readArg, splitTests } from './rawjson';
import { stdioAll, stdioAnswers, stdioCases } from './stdio';

export const MAX_CASES = 6;

export const testRows = (p) => splitTests(p.tests || '[]');
export const hiddenRows = (p) => splitTests(p.hidden || '[]');
export const visibleCount = (p) => { const n = testRows(p).length; return Math.min(n, p.visible ?? 3); };

/** Case 1..3 as the Testcase panel starts: [{ args: [text], expected }]. */
export const startCases = (p) => (p.kind === 'stdio' ? stdioCases(p) : testRows(p).slice(0, visibleCount(p)).map((r) => ({ args: r.args, expected: r.expected })));
/** Every test (visible and hidden), for Submit. */
export const allCases = (p) => (p.kind === 'stdio' ? stdioAll(p) : [...testRows(p), ...hiddenRows(p)].map((r) => ({ args: r.args, expected: r.expected })));
/** How many tests Submit checks. */
export const testCount = (p) => (p.kind === 'stdio' ? (p.tests || []).length : testRows(p).length + hiddenRows(p).length);

const key = (args) => args.map(readArg).join('\u0000');

/** The cases the person has in the panel, each with its known answer (or null when it is their own case). */
export function withAnswers(p, cases) {
  if (p.kind === 'stdio') return stdioAnswers(p, cases);
  const known = new Map([...testRows(p), ...hiddenRows(p)].map((r) => [key(r.args), r.expected]));
  return cases.map((c) => ({ args: c.args, expected: known.get(key(c.args)) ?? null }));
}
