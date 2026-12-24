// Statistics course (built like lib/gecourse/solutions.test.js): every program's model solution passes all its tests,
// and its starter fails at least one (a student cannot pass without writing code). Run in python3 with the very harness
// the browser's Pyodide runs (lib/coding/harnessStdio.js), compared by stdio.js. No cheat sheet example of a lesson
// solves one of its problems, and no program imports numpy or pandas (only the standard library and its statistics
// module).
import { spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { HARNESS_STDIO } from '../coding/harnessStdio';
import { compareOutput } from '../coding/stdio';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const PROGRAMS = Object.entries(import.meta.glob('../../content/stcourse/lessons/*.json', { eager: true, import: 'default' }))
  .filter(([, f]) => f.finished === true)
  .flatMap(([p, f]) => f.questions.filter((q) => q.type === 'program').map((q) => [name(p), q]));
const EXTRAS = Object.fromEntries(Object.entries(import.meta.glob('../../content/courses/st/extras/*.json', { eager: true, import: 'default' })).map(([p, x]) => [name(p), x]));
const python = spawnSync('python3', ['--version']).status === 0;
const DRIVER = `${HARNESS_STDIO}
import json as _j, sys as _s
_jobs = _j.loads(_s.stdin.read())
print(_j.dumps([_j.loads(_nm7_stdio(job["code"], _j.dumps(job["cases"]))) for job in _jobs]))
`;

/** A test as the browser sends it (lib/dsacourse/run.js engineCases): its own files and ai, else the problem's. */
const caseOf = (q, t) => {
  const files = t.files || q.files;
  const ai = t.ai || q.ai;
  return { in: t.in, ...(files ? { files } : {}), ...(ai ? { ai } : {}) };
};

/** For each code, whether each test passes. */
function passes(q, codes) {
  const cases = q.tests.map((t) => caseOf(q, t));
  const r = spawnSync('python3', ['-I', '-c', DRIVER], { input: JSON.stringify(codes.map((code) => ({ code, cases }))), encoding: 'utf8', timeout: 60000 });
  if (r.status !== 0) throw new Error(r.stderr);
  return JSON.parse(r.stdout).map((res) => q.tests.map((t, k) => !res.error && !res.tests[k].error && compareOutput(t.out, res.tests[k].out).ok));
}

describe.skipIf(!python)('the harness runs a plain statistics program on input data (a made-up problem)', () => {
  it('reads the numbers from input, uses the statistics module, and other data gives other answers', () => {
    const q = { tests: [{ in: '4 8 6\n', out: '6' }, { in: '1 2 3 10\n', out: '2.5' }, { in: '7\n', out: '7' }] };
    const code = 'import statistics\nnums = [float(x) for x in input().split()]\nm = statistics.median(nums)\nprint(int(m) if m == int(m) else m)\n';
    const [ok, bad] = passes(q, [code, 'print(6)\n']);
    expect(ok).toEqual([true, true, true]);
    expect(bad).toEqual([true, false, false]);
  });
});

describe('every finished lesson\'s programs use plain Python', () => {
  it.each(PROGRAMS.map(([l, q]) => [q.id, l, q]))('%s: no numpy, no pandas, no files', (id, _l, q) => {
    for (const code of [q.solution.python, q.starter.python]) expect(code, id).not.toMatch(/\b(numpy|pandas|scipy)\b/);
    expect(q.files, id).toBeUndefined();
  });
});

describe.skipIf(!python || PROGRAMS.length === 0)('every finished lesson\'s programs', () => {
  it.each(PROGRAMS.map(([l, q]) => [q.id, l, q]))('%s: the solution passes every test, the starter does not', (id, _l, q) => {
    const [sol, start] = passes(q, [q.solution.python, q.starter.python]);
    expect(sol, `${id}: the solution fails test(s) ${sol.map((ok, k) => (ok ? null : k)).filter((k) => k !== null)}`).toEqual(sol.map(() => true));
    expect(start.every(Boolean), `${id}: the starter passes every test`).toBe(false);
  });

  it.each(PROGRAMS.map(([l, q]) => [q.id, l, q]))('%s: no cheat sheet example of its lesson passes it (the cheat sheet never gives an answer away)', (id, l, q) => {
    const codes = (EXTRAS[l]?.cheatSheet?.syntax || []).map((x) => x.code);
    if (codes.length === 0) return;
    for (const [k, oks] of passes(q, codes).entries()) expect(oks.every(Boolean), `${id} is answered by cheat sheet example ${k + 1}`).toBe(false);
  });
});
