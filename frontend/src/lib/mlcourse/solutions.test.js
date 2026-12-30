// Machine learning course (built like lib/dacourse/solutions.test.js): every program's model solution passes all its
// tests, its starter fails at least one (a student cannot pass without writing code), and a program that prints the
// first example's answer fails the hidden tests. Run in python3 with numpy, pandas and scikit-learn (the browser's
// Pyodide has numpy 2.4, pandas 3.0 and scikit-learn 1.8) and the very harness and package setup the browser runs
// (lib/coding/harnessStdio.js HARNESS_STDIO and PACKAGE_SETUP), each test's CSV files written first, compared by
// stdio.js with the problem's tolerance. No cheat sheet example of a lesson solves one of its problems. Skipped where
// python3 has no scikit-learn (the browser check is then the only one).
import { spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { HARNESS_STDIO, PACKAGE_SETUP } from '../coding/harnessStdio';
import { compareOutput } from '../coding/stdio';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const PROGRAMS = Object.entries(import.meta.glob('../../content/mlcourse/lessons/*.json', { eager: true, import: 'default' }))
  .filter(([, f]) => f.finished === true)
  .flatMap(([p, f]) => f.questions.filter((q) => q.type === 'program').map((q) => [name(p), q]));
const EXTRAS = Object.fromEntries(Object.entries(import.meta.glob('../../content/courses/ml/extras/*.json', { eager: true, import: 'default' })).map(([p, x]) => [name(p), x]));
const sklearn = spawnSync('python3', ['-I', '-c', 'import numpy, pandas, sklearn, sys; sys.exit(0 if pandas.__version__.startswith("3.") else 1)']).status === 0;
const DRIVER = `${PACKAGE_SETUP.numpy}
${PACKAGE_SETUP.pandas}
${PACKAGE_SETUP['scikit-learn']}
${HARNESS_STDIO}
import json as _j, sys as _s
_jobs = _j.loads(_s.stdin.read())
print(_j.dumps([_j.loads(_nm7_stdio(job["code"], _j.dumps(job["cases"]))) for job in _jobs]))
`;

/** A test as the browser sends it (lib/dsacourse/run.js engineCases): its input and its own files, else the problem's. */
const caseOf = (q, t) => ({ in: t.in, files: t.files || q.files });

// One python3 run per problem trains several models per test (forests, boosting, searches with cross-validation in
// Chapters 10 and 11), which takes far longer than vitest's default 5 seconds on a busy machine. OMP_NUM_THREADS=1
// below stops HistGradientBoosting's thread pool from stalling for minutes when the cores are shared.
const PROGRAM_TIMEOUT = 120000;

/** For each code, whether each test passes (numbers within the problem's tolerance, as in the browser). */
function passes(q, codes) {
  const cases = q.tests.map((t) => caseOf(q, t));
  const r = spawnSync('python3', ['-I', '-W', 'ignore', '-c', DRIVER], { input: JSON.stringify(codes.map((code) => ({ code, cases }))), encoding: 'utf8', timeout: 240000, env: { ...process.env, OMP_NUM_THREADS: '1' } });
  if (r.status !== 0) throw new Error(r.stderr);
  return JSON.parse(r.stdout).map((res) => q.tests.map((t, k) => !res.error && !res.tests[k].error && compareOutput(t.out, res.tests[k].out, { tolerance: q.tolerance }).ok));
}

describe('a number within the problem\'s tolerance passes (lib/coding/stdio.js)', () => {
  it('a last digit that differs passes with a tolerance and fails without one; words and line counts still count', () => {
    expect(compareOutput('w = 12.35\nb = 4.10', 'w = 12.34\nb = 4.11', { tolerance: 0.01 }).ok).toBe(true);
    expect(compareOutput('w = 12.35', 'w = 12.34').ok).toBe(false);
    expect(compareOutput('w = 12.35', 'w = 12.33', { tolerance: 0.01 }).ok).toBe(false);
    expect(compareOutput('w = 12.35', 'b = 12.35', { tolerance: 0.01 }).ok).toBe(false);
    expect(compareOutput('800 sqft: 48.3 lakh', '800 sqft: 48.4 lakh', { tolerance: 0.1 }).ok).toBe(true);
    expect(compareOutput('a 1.0\nb 2.0', 'a 1.0', { tolerance: 0.1 }).ok).toBe(false);
    expect(compareOutput('0.1 ok', '0.1 too big', { tolerance: 0.01 }).ok).toBe(false);
  });
});

describe.skipIf(!sklearn)('the harness runs a scikit-learn program on a test\'s own CSV file (a made-up problem)', () => {
  it('reads the file each test writes; another file gives another answer', () => {
    const q = {
      tolerance: 0.01,
      files: { 'flats.csv': 'area_sqft,price_lakh\n1000,50\n2000,100\n' },
      tests: [
        { in: '', out: '50.00' },
        { in: '', out: '25.00', files: { 'flats.csv': 'area_sqft,price_lakh\n1000,25\n2000,50\n' } },
      ],
    };
    const code = 'import pandas as pd\nfrom sklearn.linear_model import LinearRegression\nflats = pd.read_csv("flats.csv")\nm = LinearRegression().fit(flats[["area_sqft"]], flats["price_lakh"])\nprint(f"{m.coef_[0] * 1000:.2f}")\n';
    const [ok, fixed] = passes(q, [code, 'print("50.00")\n']);
    expect(ok).toEqual([true, true]);
    expect(fixed).toEqual([true, false]);
  });
});

describe.skipIf(!sklearn || PROGRAMS.length === 0)('every finished lesson\'s programs', () => {
  it.each(PROGRAMS.map(([l, q]) => [q.id, l, q]))('%s: the solution passes every test; the starter and a printed answer do not', (id, _l, q) => {
    const printed = `print(${JSON.stringify(q.tests[0].out)})\n`;
    const [sol, start, fixed] = passes(q, [q.solution.python, q.starter.python, printed]);
    expect(sol, `${id}: the solution fails test(s) ${sol.map((ok, k) => (ok ? null : k)).filter((k) => k !== null)}`).toEqual(sol.map(() => true));
    expect(start.every(Boolean), `${id}: the starter passes every test`).toBe(false);
    expect(fixed.every(Boolean), `${id}: printing the first answer passes every test`).toBe(false);
  }, PROGRAM_TIMEOUT);

  it.each(PROGRAMS.map(([l, q]) => [q.id, l, q]))('%s: no cheat sheet example of its lesson passes it (the cheat sheet never gives an answer away)', (id, l, q) => {
    const codes = (EXTRAS[l]?.cheatSheet?.syntax || []).map((x) => x.code);
    if (codes.length === 0) return;
    for (const [k, oks] of passes(q, codes).entries()) expect(oks.every(Boolean), `${id} is answered by cheat sheet example ${k + 1}`).toBe(false);
  }, PROGRAM_TIMEOUT);
});
