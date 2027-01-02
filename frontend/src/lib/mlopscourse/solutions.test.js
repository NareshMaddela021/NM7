// MLOps course (built like lib/nlcourse/solutions.test.js): every program's model solution passes all its tests, its
// starter fails at least one (a student cannot pass without writing code), and a program that prints the first
// example's answer fails the hidden tests. Run in python3 with numpy, pandas and scikit-learn (the browser's Pyodide
// has them too) and the very harness and package setup the browser runs (lib/coding/harnessStdio.js HARNESS_STDIO and
// PACKAGE_SETUP), each test's input and CSV or JSON files given first, compared by stdio.js with the problem's
// tolerance. No cheat sheet example of a lesson solves one of its problems. Every step-through program prints exactly
// its answer. Skipped where python3 has no numpy, pandas and scikit-learn (the browser check is then the only one).
// MLflow, DVC, FastAPI, Docker, GitHub Actions and Evidently lines are comments to read (own computer), never run.
import { spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { HARNESS_STDIO, PACKAGE_SETUP } from '../coding/harnessStdio';
import { compareOutput } from '../coding/stdio';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const PROGRAMS = Object.entries(import.meta.glob('../../content/mlopscourse/lessons/*.json', { eager: true, import: 'default' }))
  .filter(([, f]) => f.finished === true)
  .flatMap(([p, f]) => f.questions.filter((q) => q.type === 'program').map((q) => [name(p), q]));
const EXTRAS = Object.fromEntries(Object.entries(import.meta.glob('../../content/courses/mlops/extras/*.json', { eager: true, import: 'default' })).map(([p, x]) => [name(p), x]));
const STEPS = Object.entries(import.meta.glob('../../content/courses/mlops/lessons/*.json', { eager: true, import: 'default' }))
  .flatMap(([p, l]) => l.steps.map((s, k) => [`${name(p)} step ${k + 1}`, s]));
const numpy = spawnSync('python3', ['-I', '-c', 'import numpy, pandas, sklearn.linear_model']).status === 0;
const DRIVER = `${PACKAGE_SETUP.pandas}
${PACKAGE_SETUP.numpy}
${PACKAGE_SETUP['scikit-learn']}
${HARNESS_STDIO}
import json as _j, sys as _s
_jobs = _j.loads(_s.stdin.read())
print(_j.dumps([_j.loads(_nm7_stdio(job["code"], _j.dumps(job["cases"]))) for job in _jobs]))
`;
const PROGRAM_TIMEOUT = 60000;

/** A test as the browser sends it (lib/dsacourse/run.js engineCases): its input and its own files, else the problem's. */
const caseOf = (q, t) => ({ in: t.in, files: t.files || q.files });

/** For each code, whether each test passes (numbers within the problem's tolerance, as in the browser). */
function passes(q, codes) {
  const cases = q.tests.map((t) => caseOf(q, t));
  const r = spawnSync('python3', ['-I', '-W', 'ignore', '-c', DRIVER], { input: JSON.stringify(codes.map((code) => ({ code, cases }))), encoding: 'utf8', timeout: 120000, env: { ...process.env, OMP_NUM_THREADS: '1' } });
  if (r.status !== 0) throw new Error(r.stderr);
  return JSON.parse(r.stdout).map((res) => q.tests.map((t, k) => !res.error && !res.tests[k].error && compareOutput(t.out, res.tests[k].out, { tolerance: q.tolerance }).ok));
}

describe.skipIf(!numpy || PROGRAMS.length === 0)('every finished lesson\'s programs', () => {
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

describe.skipIf(!numpy || STEPS.length === 0)('every step-through program prints exactly its answer', () => {
  it.each(STEPS)('%s', (_where, s) => {
    const r = spawnSync('python3', ['-I', '-W', 'ignore', '-c', s.prompt.join('\n')], { encoding: 'utf8', timeout: 60000, env: { ...process.env, OMP_NUM_THREADS: '1', PYTHONIOENCODING: 'utf-8' } });
    expect(r.stderr).toBe('');
    expect(r.stdout.replace(/\n$/, '').split('\n')).toEqual(s.answer);
  }, PROGRAM_TIMEOUT);
});
