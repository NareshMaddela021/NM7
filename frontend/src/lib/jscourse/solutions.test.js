// JavaScript course: every written problem's code really works, the twin of lib/pycourse/solutions.test.js. For each
// practice problem, assignment and grand assignment of a finished lesson or chapter, the reference solution passes
// every test and the starter fails at least one (a student cannot pass without writing code). A whole program runs
// with the same harness the browser runs (lib/coding/harnessStdioJs.js: prompt() reads the test's input, console.log
// is the output), compared by stdio.js; a function is called with each test's arguments, as engine-coding-js.js does.
// Chapter 0's picture exercises have no code; their answers are checked in content.test.js.
import { describe, expect, it } from 'vitest';
import { runJsStdio } from '../coding/harnessStdioJs';
import { compareOutput } from '../coding/stdio';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const COURSE_FILES = Object.entries(import.meta.glob('../../content/jscourse/lessons/*.json', { eager: true, import: 'default' }))
  .map(([p, x]) => [name(p), x]).filter(([, x]) => x.finished === true);
const GRAND = Object.entries(import.meta.glob('../../content/jscourse/grand/*.json', { eager: true, import: 'default' }))
  .map(([p, x]) => [name(p), x]).filter(([, x]) => x.finished === true);

const near = (a, b) => {
  if (typeof a === 'number' && typeof b === 'number') return Number.isInteger(a) && Number.isInteger(b) ? a === b : Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(a), Math.abs(b));
  if (Array.isArray(a) && Array.isArray(b)) return a.length === b.length && a.every((x, k) => near(x, b[k]));
  return JSON.stringify(a) === JSON.stringify(b);
};

/** One piece of code against a problem's tests: [ok per test]. */
export function runJs(q, code) {
  if (q.type === 'program') {
    const r = runJsStdio(code, q.tests.map((t) => ({ in: t.in })));
    if (r.error) return q.tests.map(() => false);
    return q.tests.map((t, k) => !r.tests[k].error && compareOutput(t.out, r.tests[k].out).ok);
  }
  let fn;
  try { fn = new Function(`${code}\nreturn ${q.fn};`)(); } catch { return q.tests.map(() => false); }
  return q.tests.map(([args, want]) => {
    try { return near(fn(...structuredClone(args)), want); } catch { return false; }
  });
}

const all = (oks) => oks.every(Boolean);

function wrongOf(qs) {
  const wrong = [];
  for (const q of qs.filter((x) => x.solution?.javascript)) {
    const sol = runJs(q, q.solution.javascript);
    if (!all(sol)) wrong.push(`${q.id} solution: fails test ${sol.indexOf(false) + 1}`);
    if (typeof q.starter?.javascript === 'string' && all(runJs(q, q.starter.javascript))) wrong.push(`${q.id} starter: passes every test`);
  }
  return wrong;
}

describe.skipIf(!COURSE_FILES.length).each(COURSE_FILES.length ? COURSE_FILES : [['none', {}]])('lesson %s', (_, file) => {
  it('every solution passes all its tests and every starter fails one', () => {
    expect(wrongOf(file.questions || [])).toEqual([]);
  });
});

describe.skipIf(!GRAND.length).each(GRAND.length ? GRAND : [['none', {}]])('grand assignment %s', (_, g) => {
  it('the solution passes and the starter fails', () => {
    expect(wrongOf([g.problem])).toEqual([]);
  });
});

describe('the runner here', () => {
  it('tells right from wrong for a program that reads with prompt() and for a function', () => {
    const prog = { type: 'program', tests: [{ in: '3\n', out: '6' }, { in: '10\n', out: '20' }] };
    const fn = { type: 'function', fn: 'addTwo', tests: [[[1, 2], 3], [[0, 0], 0]] };
    expect(all(runJs(prog, 'const n = Number(prompt());\nconsole.log(n * 2);'))).toBe(true);
    expect(all(runJs(prog, 'console.log(6);'))).toBe(false);
    expect(all(runJs(fn, 'function addTwo(a, b) {\n  return a + b;\n}'))).toBe(true);
    expect(all(runJs(fn, 'const addTwo = (a, b) => a;'))).toBe(false);
    expect(wrongOf([{ id: 'x', ...prog, solution: { javascript: 'console.log(6);' }, starter: { javascript: '' } }])).toEqual(['x solution: fails test 2']);
  });
});
