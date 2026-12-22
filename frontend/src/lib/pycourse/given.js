// Python course (PLAN PY): "given values" problems. Lessons 2.1 to 2.3 come before input() (2.4), so a program there
// cannot read anything; to still have 3 examples and hidden tests, such a problem (q.given: the names it is given)
// lists in each test's `in` the values the test gives, one per line ("price = 40\nqty = 3"). The runner puts them in
// front of the student's first line, so the student's line numbers in an error message stay their own. In the browser
// all tests run in one Python (oneRun): each test's values come in as its first input line and a short reader in front
// of line 1 runs them; solutions.test.js puts the values themselves in front (withGiven), which is the same. The Testcase panel shows the same lines, so Add case
// works (change a value, run again). lib/pycourse/solutions.test.js runs the reference solutions the same way.

/** One given line: name = a number or a quoted text. */
export const GIVEN_LINE = /^([a-z_][a-z0-9_]*) = (-?\d+(\.\d+)?|"[^"\n]*"|'[^'\n]*')$/;

/** The given lines of a test's `in` (empty lines left out). */
export const givenLines = (text) => String(text || '').split('\n').map((l) => l.trim()).filter(Boolean);

/** The student's code with the given values put in front of its first line. */
export function withGiven(code, text) {
  const pre = givenLines(text).join('; ');
  if (!pre) return String(code || '');
  const lines = String(code || '').split('\n');
  lines[0] = `${pre}; ${lines[0]}`;
  return lines.join('\n');
}

/** Is this problem a given-values one? */
export const isGiven = (q) => Array.isArray(q?.given) && q.given.length > 0;

/** The reader put in front of line 1 when every test runs in one Python: it runs the test's values (its first input
 *  line) in the program's own names, then the student's line 1 goes on. */
export const GIVEN_READER = 'exec(__import__("sys").stdin.readline()); ';

/** All tests of a given-values problem as one stdio run: { code, cases } with each case's values as one input line. */
export function oneRun(code, cases) {
  const lines = String(code || '').split('\n');
  lines[0] = `${GIVEN_READER}${lines[0]}`;
  return { code: lines.join('\n'), cases: cases.map((c) => ({ ...c, args: [`${givenLines(c.args[0]).join('; ')}\n`] })) };
}
