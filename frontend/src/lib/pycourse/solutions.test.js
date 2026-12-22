// Python course (PLAN PY): every written problem's code really works. For each practice problem, assignment and grand
// assignment of a finished lesson or chapter, the reference solution passes every test (in python3, with the same
// harness the browser's Pyodide runs: lib/coding/harnessStdio.js for a whole program, harness.js for a function,
// compared by stdio.js), and the starter fails at least one test (a student cannot pass without writing code). A
// given-values problem (2.1 to 2.3, before input) runs with its values put in front of the first line (given.js).
// Chapter 0's picture exercises have no code; their answers are checked in content.test.js.
import { spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { HARNESS } from '../coding/harness';
import { HARNESS_STDIO } from '../coding/harnessStdio';
import { compareOutput } from '../coding/stdio';
import { isGiven, withGiven } from './given';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const COURSE_FILES = Object.entries(import.meta.glob('../../content/pycourse/lessons/*.json', { eager: true, import: 'default' }))
  .map(([p, x]) => [name(p), x]).filter(([, x]) => x.finished === true);
const GRAND = Object.entries(import.meta.glob('../../content/pycourse/grand/*.json', { eager: true, import: 'default' }))
  .map(([p, x]) => [name(p), x]).filter(([, x]) => x.finished === true);
const python = spawnSync('python3', ['--version']).status === 0;

const DRIVER = `${HARNESS}\n${HARNESS_STDIO}
import json as _j, sys as _s
_jobs = _j.loads(_s.stdin.read())
_res = []
for job in _jobs:
    if job["kind"] == "program":
        outs = []
        for t in job["tests"]:
            case = {"in": t["in"]}
            if t.get("files"): case["files"] = t["files"]
            if t.get("outFile"): case["outFile"] = t["outFile"]
            r = _j.loads(_nm7_stdio(t["code"], _j.dumps([case])))
            x = (r.get("tests") or [{}])[0]
            outs.append(None if r.get("error") or x.get("error") else x.get("out"))
        _res.append({"out": outs})
    else:
        r = _j.loads(_nm7_check(job["code"], job["fn"], _j.dumps(job["tests"])))
        _res.append({"error": r.get("error"), "ok": [bool(t.get("ok")) for t in r.get("tests", [])]})
print(_j.dumps(_res))
`;

/** A job: one piece of code against a problem's tests (a program's tests each carry the code to run). */
function jobOf(q, code) {
  if (q.type !== 'program') return { kind: 'function', fn: q.fn, tests: q.tests, code };
  return { kind: 'program', tests: q.tests.map((t) => ({ ...(isGiven(q) ? { code: withGiven(code, t.in), in: '' } : { code, in: t.in }), files: t.files || q.files || null, outFile: q.outFile || null })), want: q.tests.map((t) => t.out) };
}

export function runPython(jobs) {
  const r = spawnSync('python3', ['-I', '-c', DRIVER], { input: JSON.stringify(jobs), encoding: 'utf8', timeout: 120000, maxBuffer: 64 << 20 });
  if (r.status !== 0) throw new Error(r.stderr || 'python3 failed');
  return JSON.parse(r.stdout).map((res, k) => {
    const job = jobs[k];
    if (job.kind === 'program') return job.want.map((w, j) => res.out[j] != null && compareOutput(w, res.out[j]).ok);
    if (res.error) return job.tests.map(() => false);
    return job.tests.map((_, j) => res.ok[j] === true);
  });
}

const all = (oks) => oks.every(Boolean);
const coded = (qs) => qs.filter((q) => q.solution?.python);

function wrongOf(qs) {
  const jobs = coded(qs).flatMap((q) => [
    { id: q.id, what: 'solution', ...jobOf(q, q.solution.python) },
    ...(typeof q.starter?.python === 'string' ? [{ id: q.id, what: 'starter', ...jobOf(q, q.starter.python) }] : []),
  ]);
  const out = runPython(jobs);
  return jobs.map((j, k) => [j, out[k]]).filter(([j, oks]) => (j.what === 'solution' ? !all(oks) : all(oks)))
    .map(([j, oks]) => `${j.id} ${j.what}: ${j.what === 'solution' ? `fails test ${oks.indexOf(false) + 1}` : 'passes every test'}`);
}

describe.skipIf(!python || !COURSE_FILES.length).each(COURSE_FILES)('lesson %s', (_, file) => {
  it('every solution passes all its tests and every starter fails one', () => {
    expect(wrongOf(file.questions || [])).toEqual([]);
  });
});

describe.skipIf(!python || !GRAND.length).each(GRAND)('grand assignment %s', (_, g) => {
  it('the solution passes and the starter fails', () => {
    expect(wrongOf([g.problem])).toEqual([]);
  });
});

describe.skipIf(!python)('the runner here', () => {
  it('tells right from wrong for a program, a given-values program and a function', () => {
    const prog = { type: 'program', tests: [{ in: '3\n', out: '6' }] };
    const given = { type: 'program', given: ['a'], tests: [{ in: 'a = 4', out: '8' }] };
    const fn = { type: 'function', fn: 'add_two', tests: [[[1, 2], 3]] };
    const out = runPython([
      jobOf(prog, 'n = int(input())\nprint(n * 2)'), jobOf(prog, 'print(5)'),
      jobOf(given, '# a is given\nprint(a * 2)'), jobOf(given, 'print(a)'),
      jobOf(fn, 'def add_two(a, b):\n    return a + b\n'), jobOf(fn, 'def add_two(a, b):\n    return a\n'),
    ]);
    expect(out.map(all)).toEqual([true, false, true, false, true, false]);
  });

  it('gives a program its files (a test can give its own) and checks a file it writes', () => {
    const read = { type: 'program', files: { 'marks.txt': '1\n2\n' }, tests: [{ in: '', out: '3' }, { in: '', out: '10', files: { 'marks.txt': '10\n' } }] };
    const write = { type: 'program', outFile: 'out.txt', tests: [{ in: '4\n', out: '--- out.txt ---\n8' }] };
    const sum = 't = 0\nfor line in open("marks.txt"):\n    t = t + int(line)\nprint(t)';
    const out = runPython([
      jobOf(read, sum), jobOf(read, 'print(3)'),
      jobOf(write, 'n = int(input())\nf = open("out.txt", "w")\nf.write(str(n * 2))\nf.close()'), jobOf(write, 'print("--- out.txt ---")\nprint(8)'),
    ]);
    expect(out.map(all)).toEqual([true, false, true, false]);
  });
});
