// GenAI engineering course: every program's model solution passes all its tests, and its starter fails at least one
// (a student cannot pass without writing code). Run in python3 with the very harness the browser's Pyodide runs
// (lib/coding/harnessStdio.js, with its ask_ai() stub and the problem's or test's files, .py stub modules included),
// compared by stdio.js. No cheat sheet example of a lesson solves one of its problems.
import { spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { HARNESS_STDIO } from '../coding/harnessStdio';
import { compareOutput } from '../coding/stdio';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const PROGRAMS = Object.entries(import.meta.glob('../../content/gecourse/lessons/*.json', { eager: true, import: 'default' }))
  .filter(([, f]) => f.finished === true)
  .flatMap(([p, f]) => f.questions.filter((q) => q.type === 'program').map((q) => [name(p), q]));
const EXTRAS = Object.fromEntries(Object.entries(import.meta.glob('../../content/courses/ge/extras/*.json', { eager: true, import: 'default' })).map(([p, x]) => [name(p), x]));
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

describe.skipIf(!python)('the harness runs a program with a stub module and ask_ai (a made-up problem)', () => {
  it('imports the stub from files, uses a test\'s own files and ai', () => {
    const q = {
      files: { 'llm.py': 'def chat(messages):\n    return "ok: " + messages[-1]["content"]\n' },
      ai: [{ when: ['hello'], say: 'Hi there' }],
      tests: [
        { in: 'hello\n', out: 'ok: hello\nHi there' },
        { in: 'hello\n', out: 'stub2: hello\nHi there', files: { 'llm.py': 'def chat(messages):\n    return "stub2: " + messages[-1]["content"]\n' } },
        { in: 'hello\n', out: 'ok: hello\nYo', ai: [{ when: ['hello'], say: 'Yo' }] },
      ],
    };
    const code = 'from llm import chat\nq = input()\nprint(chat([{"role": "user", "content": q}]))\nprint(ask_ai(q))\n';
    const [ok, bad] = passes(q, [code, 'print("ok: hello")\nprint("Hi there")\n']);
    expect(ok).toEqual([true, true, true]);
    expect(bad).toEqual([true, false, false]);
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
