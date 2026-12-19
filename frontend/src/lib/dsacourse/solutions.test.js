// DSA course (PLAN DSA-BEGINNER): every written problem's code really works. For each practice problem, assignment
// and grand assignment of a finished lesson or chapter:
//   - the Python reference solution passes every test (in python3, with the same harness the browser's Pyodide runs:
//     lib/coding/harness.js for a function, harnessStdio.js for a whole program, compared by stdio.js);
//   - the JavaScript reference solution passes every test (run here like engine-coding-js.js runs it);
//   - every starter (Python and JavaScript) fails at least one test, so a student cannot pass without writing code.
// Java and C++ are shown, not run here (they will run on the code runner later; WRITING.md says how to check them).
import { spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { HARNESS } from '../coding/harness';
import { HARNESS_STDIO } from '../coding/harnessStdio';
import { compareOutput } from '../coding/stdio';
import { camel } from '../coding/langs';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const COURSE_FILES = Object.entries(import.meta.glob('../../content/dsacourse/lessons/*.json', { eager: true, import: 'default' }))
  .map(([p, x]) => [name(p), x]).filter(([, x]) => x.finished === true);
const GRAND = Object.entries(import.meta.glob('../../content/dsacourse/grand/*.json', { eager: true, import: 'default' }))
  .map(([p, x]) => [name(p), x]).filter(([, x]) => x.finished === true);
const python = spawnSync('python3', ['--version']).status === 0;

// one python3 per lesson: every job's code against its tests -> [[ok per test]]
const DRIVER = `${HARNESS}\n${HARNESS_STDIO}
import json as _j, sys as _s
_jobs = _j.loads(_s.stdin.read())
_res = []
for job in _jobs:
    if job["kind"] == "program":
        r = _j.loads(_nm7_stdio(job["code"], _j.dumps([{"in": t["in"]} for t in job["tests"]])))
        _res.append({"error": r.get("error"), "out": [t["out"] if not t["error"] else None for t in r.get("tests", [])]})
    else:
        r = _j.loads(_nm7_check(job["code"], job["fn"], _j.dumps(job["tests"])))
        _res.append({"error": r.get("error"), "ok": [bool(t.get("ok")) for t in r.get("tests", [])]})
print(_j.dumps(_res))
`;

function runPython(jobs) {
  const r = spawnSync('python3', ['-I', '-c', DRIVER], { input: JSON.stringify(jobs), encoding: 'utf8', timeout: 120000, maxBuffer: 64 << 20 });
  if (r.status !== 0) throw new Error(r.stderr || 'python3 failed');
  return JSON.parse(r.stdout).map((res, k) => {
    const job = jobs[k];
    if (res.error) return job.tests.map(() => false);
    if (job.kind === 'program') return job.tests.map((t, j) => res.out[j] !== null && res.out[j] !== undefined && compareOutput(t.out, res.out[j]).ok);
    return job.tests.map((_, j) => res.ok[j] === true);
  });
}

const near = (a, b) => {
  if (typeof a === 'number' && typeof b === 'number') return Number.isInteger(a) && Number.isInteger(b) ? a === b : Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(a), Math.abs(b));
  if (Array.isArray(a) && Array.isArray(b)) return a.length === b.length && a.every((x, k) => near(x, b[k]));
  return JSON.stringify(a) === JSON.stringify(b);
};

/** The JavaScript code of a function problem on every test: [ok]. */
function runJs(q, code) {
  let fn;
  try { fn = new Function(`${code}\nreturn ${camel(q.fn)};`)(); } catch { return q.tests.map(() => false); }
  return q.tests.map(([args, want]) => {
    try { return near(fn(...structuredClone(args)), want); } catch { return false; }
  });
}

const problemsOf = (f) => f.questions || [];
const all = (oks) => oks.every(Boolean);

describe.skipIf(!python).each(COURSE_FILES)('lesson %s', (_, file) => {
  it('every Python solution passes all its tests and every Python starter fails one', () => {
    const qs = problemsOf(file).filter((q) => q.solution?.python);
    const jobs = qs.flatMap((q) => [
      { id: q.id, what: 'solution', kind: q.type, fn: q.fn, tests: q.tests, code: q.solution.python },
      ...(typeof q.starter?.python === 'string' ? [{ id: q.id, what: 'starter', kind: q.type, fn: q.fn, tests: q.tests, code: q.starter.python }] : []),
    ]);
    const out = runPython(jobs);
    const wrong = jobs.map((j, k) => [j, out[k]]).filter(([j, oks]) => (j.what === 'solution' ? !all(oks) : all(oks)))
      .map(([j, oks]) => `${j.id} ${j.what}: ${j.what === 'solution' ? `fails test ${oks.indexOf(false) + 1}` : 'passes every test'}`);
    expect(wrong).toEqual([]);
  });

  it('every JavaScript solution passes all its tests and every JavaScript starter fails one', () => {
    const wrong = [];
    for (const q of problemsOf(file).filter((x) => x.type === 'function' && x.solution?.javascript)) {
      const good = runJs(q, q.solution.javascript);
      if (!all(good)) wrong.push(`${q.id} solution: fails test ${good.indexOf(false) + 1}`);
      if (typeof q.starter?.javascript === 'string' && all(runJs(q, q.starter.javascript))) wrong.push(`${q.id} starter: passes every test`);
    }
    expect(wrong).toEqual([]);
  });
});

describe.skipIf(!python).each(GRAND)('grand assignment %s', (_, g) => {
  it('the Python and JavaScript solutions pass and the starters fail', () => {
    const q = g.problem;
    const jobs = [{ what: 'solution', kind: q.type, fn: q.fn, tests: q.tests, code: q.solution.python }];
    if (typeof q.starter?.python === 'string') jobs.push({ what: 'starter', kind: q.type, fn: q.fn, tests: q.tests, code: q.starter.python });
    const out = runPython(jobs);
    expect(all(out[0]), 'Python solution').toBe(true);
    if (out[1]) expect(all(out[1]), 'Python starter must fail a test').toBe(false);
    if (q.type === 'function' && q.solution.javascript) {
      expect(all(runJs(q, q.solution.javascript)), 'JavaScript solution').toBe(true);
      if (typeof q.starter?.javascript === 'string') expect(all(runJs(q, q.starter.javascript)), 'JavaScript starter must fail a test').toBe(false);
    }
  });
});

describe.skipIf(!python)('the runner here', () => {
  it('tells a right program from a wrong one, and a right function from a wrong one', () => {
    const prog = { kind: 'program', tests: [{ in: '', out: 'Hello' }] };
    const fn = { kind: 'function', fn: 'add_two', tests: [[[1, 2], 3], [[5, 5], 10]] };
    const [a, b, c, d] = runPython([
      { ...prog, code: 'print("Hello")' }, { ...prog, code: 'print("hello")' },
      { ...fn, code: 'def add_two(a, b):\n    return a + b\n' }, { ...fn, code: 'def add_two(a, b):\n    return a\n' },
    ]);
    expect([all(a), all(b), all(c), all(d)]).toEqual([true, false, true, false]);
    expect(all(runJs({ fn: 'add_two', tests: fn.tests }, 'function addTwo(a, b) { return a + b; }'))).toBe(true);
    expect(all(runJs({ fn: 'add_two', tests: fn.tests }, 'function addTwo(a, b) { return a; }'))).toBe(false);
  });
});
