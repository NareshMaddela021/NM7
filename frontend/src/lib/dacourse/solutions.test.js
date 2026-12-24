// Data analysis course (built like lib/agcourse/solutions.test.js): every program's model solution passes all its
// tests, its starter fails at least one (a student cannot pass without writing code), and a program that prints the
// first example's answer fails the hidden tests. Run in python3 with pandas 3 (the browser's Pyodide has pandas 3.0)
// and the very harness and display options the browser runs (lib/coding/harnessStdio.js HARNESS_STDIO and
// PACKAGE_SETUP), each test's CSV files written first, compared by stdio.js. No cheat sheet example of a lesson solves
// one of its problems. Skipped where python3 has no pandas 3 (the browser check is then the only one).
import { spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { HARNESS_STDIO, PACKAGE_SETUP } from '../coding/harnessStdio';
import { compareOutput } from '../coding/stdio';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const PROGRAMS = Object.entries(import.meta.glob('../../content/dacourse/lessons/*.json', { eager: true, import: 'default' }))
  .filter(([, f]) => f.finished === true)
  .flatMap(([p, f]) => f.questions.filter((q) => q.type === 'program').map((q) => [name(p), q]));
const EXTRAS = Object.fromEntries(Object.entries(import.meta.glob('../../content/courses/da/extras/*.json', { eager: true, import: 'default' })).map(([p, x]) => [name(p), x]));
const pandas3 = spawnSync('python3', ['-I', '-c', 'import pandas, sys; sys.exit(0 if pandas.__version__.startswith("3.") else 1)']).status === 0;
const DRIVER = `${PACKAGE_SETUP.pandas}
${HARNESS_STDIO}
import json as _j, sys as _s
_jobs = _j.loads(_s.stdin.read())
print(_j.dumps([_j.loads(_nm7_stdio(job["code"], _j.dumps(job["cases"]))) for job in _jobs]))
`;

/** A test as the browser sends it (lib/dsacourse/run.js engineCases): its own files, else the problem's. */
const caseOf = (q, t) => ({ in: t.in, files: t.files || q.files });

/** For each code, whether each test passes. */
function passes(q, codes) {
  const cases = q.tests.map((t) => caseOf(q, t));
  const r = spawnSync('python3', ['-I', '-c', DRIVER], { input: JSON.stringify(codes.map((code) => ({ code, cases }))), encoding: 'utf8', timeout: 120000 });
  if (r.status !== 0) throw new Error(r.stderr);
  return JSON.parse(r.stdout).map((res) => q.tests.map((t, k) => !res.error && !res.tests[k].error && compareOutput(t.out, res.tests[k].out).ok));
}

describe.skipIf(!pandas3)('the harness runs a pandas program on a test\'s own CSV file (a made-up problem)', () => {
  it('reads the file each test writes, and prints a table the same way every time', () => {
    const q = {
      files: { 'bills.csv': 'item,amount\ntea,10\ncoffee,15\ntea,10\n' },
      tests: [
        { in: '', out: 'item\ncoffee    15\ntea       20' },
        { in: '', out: 'item\ndosa    40', files: { 'bills.csv': 'item,amount\ndosa,40\n' } },
      ],
    };
    const code = 'import pandas as pd\nbills = pd.read_csv("bills.csv")\nprint(bills.groupby("item")["amount"].sum().to_string())\n';
    const [ok, fixed] = passes(q, [code, 'print("item")\nprint("coffee    15")\nprint("tea       20")\n']);
    expect(ok).toEqual([true, true]);
    expect(fixed).toEqual([true, false]);
  });
});

describe.skipIf(!pandas3 || PROGRAMS.length === 0)('every finished lesson\'s programs', () => {
  it.each(PROGRAMS.map(([l, q]) => [q.id, l, q]))('%s: the solution passes every test; the starter and a printed answer do not', (id, _l, q) => {
    const printed = `print(${JSON.stringify(q.tests[0].out)})\n`;
    const [sol, start, fixed] = passes(q, [q.solution.python, q.starter.python, printed]);
    expect(sol, `${id}: the solution fails test(s) ${sol.map((ok, k) => (ok ? null : k)).filter((k) => k !== null)}`).toEqual(sol.map(() => true));
    expect(start.every(Boolean), `${id}: the starter passes every test`).toBe(false);
    expect(fixed.every(Boolean), `${id}: printing the first answer passes every test`).toBe(false);
  });

  it.each(PROGRAMS.map(([l, q]) => [q.id, l, q]))('%s: no cheat sheet example of its lesson passes it (the cheat sheet never gives an answer away)', (id, l, q) => {
    const codes = (EXTRAS[l]?.cheatSheet?.syntax || []).map((x) => x.code);
    if (codes.length === 0) return;
    for (const [k, oks] of passes(q, codes).entries()) expect(oks.every(Boolean), `${id} is answered by cheat sheet example ${k + 1}`).toBe(false);
  });
});
