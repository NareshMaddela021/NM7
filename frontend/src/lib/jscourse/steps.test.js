// JavaScript course: the step-through shows what JavaScript really does. Every lesson file's frames are what running
// its example programs statement by statement gives today (scripts/js-steps.mjs writes them; run it after changing a
// program or a step's trace range). The recorder itself is checked on small programs, twice each: the same every run.
import { describe, expect, it } from 'vitest';
import { bugOf, fillJsLesson, instrumentJs, jsLessonText, jsValue, recordJs } from './trace';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const RAW = Object.entries(import.meta.glob('../../content/courses/js/lessons/*.json', { eager: true, query: '?raw', import: 'default' })).map(([p, x]) => [name(p), x]);
const lines = (r) => r.frames.map((f) => f.line);
const twice = async (...a) => { const one = await recordJs(...a); expect(await recordJs(...a)).toEqual(one); return one; };

describe('the recorder', () => {
  it('records each top-level line with the names and the screen; prompt() reads the input and prints nothing', async () => {
    const { frames } = await twice('const name = prompt("Name: ");\nlet x = 2;\nx = x + 3;\nconsole.log(name, x);\n', 'Asha\n');
    expect(frames.map((f) => f.line)).toEqual(['L1', 'L2', 'L3', 'L4']);
    expect(frames[2].vars).toEqual([['name', 'Asha'], ['x', 5]]);
    expect(frames[2]).toEqual({ line: 'L3', vars: [['name', 'Asha'], ['x', 5]], checks: 0, views: [{ kind: 'console', name: 'screen', lines: [] }] });
    expect(frames[3].views[0]).toEqual({ kind: 'console', name: 'screen', lines: ['Asha 5'], cur: 0 });
  });
  it('stops on an error with the line and the message (inside a function: the line there)', async () => {
    const r = await twice('console.log("a");\nconsle.log("b");\n');
    expect(r.frames.at(-1).views[0].error).toBe('Line 2: ReferenceError: consle is not defined');
    const f = await twice('function f(a) {\n  return a.b.c;\n}\nf({});\n');
    expect(f.frames.at(-1).views[0].error).toBe("Line 2: TypeError: Cannot read properties of undefined (reading 'c')");
    const s = await twice('let x = ;\n');
    expect(s.frames).toHaveLength(1);
    expect(s.frames[0].views[0].error).toBe("Line 1: SyntaxError: Unexpected token ';'");
  });
  it('steps loops the way Python does: the header each time round, a function call as one step', async () => {
    const r = await twice('let total = 0;\nfor (let i = 0; i < 3; i++) {\n  total += i;\n}\nconsole.log(total);\n');
    expect(lines(r)).toEqual(['L1', 'L2', 'L3', 'L2', 'L3', 'L2', 'L3', 'L2', 'L5']);
    expect(r.frames[4].vars).toEqual([['total', 1], ['i', 1]]); // the body's line keeps its own i
    expect(r.frames.at(-1).vars).toEqual([['total', 3]]); // i is gone after the loop (block scope)
    const w = await twice('let n = 2;\nwhile (n > 0) {\n  n--;\n}\nfor (const ch of "ab") {\n  console.log(ch);\n}\n');
    expect(lines(w)).toEqual(['L1', 'L2', 'L3', 'L2', 'L3', 'L2', 'L5', 'L6', 'L6']);
    const f = await twice('function sq(x) {\n  let y = x * x;\n  return y;\n}\nconst a = sq(3);\n');
    expect(lines(f)).toEqual(['L1', 'L5']);
    expect(f.frames[1].vars).toEqual([['a', 9]]); // functions are not names in the tracker
    const c = await twice('const x = 5;\nif (x > 10) {\n  console.log("big");\n} else if (x > 3) {\n  console.log("mid");\n}\ntry {\n  null.y;\n} catch (e) {\n  console.log(e.message);\n}\n');
    expect(lines(c)).toEqual(['L1', 'L2', 'L4', 'L5', 'L7', 'L8', 'L9', 'L10']);
    expect(c.frames.at(-1).vars).toEqual([['x', 5], ['e', "TypeError: Cannot read properties of null (reading 'y')"]]);
  });
  it('shows values the same every run', async () => {
    expect(jsValue([1, 'a', [true]])).toEqual([1, 'a', [true]]);
    expect([null, undefined, NaN, -0, Infinity].map((v) => jsValue(v))).toEqual(['null', 'undefined', 'NaN', '-0', 'Infinity']);
    expect(jsValue({ a: 1, b: 'x' })).toBe("{ a: 1, b: 'x' }");
    expect(jsValue(new Map([['k', 1]]))).toBe("Map(1) { 'k' => 1 }");
    expect(jsValue(new Set([1, 2]))).toBe('Set(2) { 1, 2 }');
    expect(jsValue(new RangeError('no'))).toBe('RangeError: no');
    const r = await twice('const r = Math.random();\nconst d = new Date().getFullYear();\nconsole.log(Date.now());\n');
    expect(r.frames.at(-1).vars[1]).toEqual(['d', 2026]);
    expect(r.frames.at(-1).views[0].lines).toEqual(['1767225600000']);
  });
  it('with a page (Chapter 12): document works and each snapshot shows the page as it is then', async () => {
    const r = await twice('const h = document.querySelector("h1");\nh.textContent = "Hello";\nh.classList.add("big");\nconsole.log(h);\n', '', { page: '<h1>Hi</h1><p>x</p>' });
    expect(r.frames.map((f) => f.views[1])).toEqual([
      { kind: 'console', name: 'page', lines: ['<h1>Hi</h1>', '<p>x</p>'] },
      { kind: 'console', name: 'page', lines: ['<h1>Hello</h1>', '<p>x</p>'] },
      { kind: 'console', name: 'page', lines: ['<h1 class="big">Hello</h1>', '<p>x</p>'] },
      { kind: 'console', name: 'page', lines: ['<h1 class="big">Hello</h1>', '<p>x</p>'] },
    ]);
    expect(r.frames[3].views[0].lines).toEqual(['<h1.big>']);
    expect(r.frames[0].vars).toEqual([['h', '<h1>']]);
  });
  it('runs timers on a pretend clock, awaits at the top level and fetches only from the program\'s own answers', async () => {
    const code = 'const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));\nsetTimeout(() => console.log("late"), 50);\nconsole.log("a");\nawait wait(10);\nconsole.log("b");\nconst res = await fetch("https://api.test/u");\nconst user = await res.json();\nconsole.log(user.name);\n';
    const r = await twice(code, '', { fetch: { 'https://api.test/u': { name: 'Asha' } } });
    expect(r.frames.at(-1).views[0].lines).toEqual(['a', 'b', 'Asha', 'late']);
    const bad = await twice('const res = await fetch("https://other.test");\n');
    expect(bad.frames.at(-1).views[0].error).toBe('Line 1: TypeError: Failed to fetch');
  });
  it('gives up on a program that never ends', async () => {
    await expect(recordJs('let i = 0;\nwhile (true) {\n  i++;\n}\n')).rejects.toThrow(/too many steps/);
    await expect(recordJs('function f() {\n  while (true) {}\n}\nf();\n')).rejects.toThrow(/never ends/);
  });
  it('keeps the line numbers: every call goes on its statement\'s own line', () => {
    const code = 'let a = 1;\nif (a) a++;\nfor (const x of [1]) a += x;\ndo { a--; } while (a > 0);\n';
    expect(instrumentJs(code).split('\n')).toHaveLength(code.split('\n').length);
  });
  it('finds the one wrong line of a trap program', () => {
    expect(bugOf('let a = 1;\nconsole.log(a);', 'let a = 1;\nconsole.log("a");')).toEqual({ key: 'L2', text: { javascript: 'console.log("a");' } });
    expect(() => bugOf('let a = 1;', 'let a = 2;\nlet b = 3;')).toThrow();
  });
  it('fills a lesson from its programs', async () => {
    const lesson = { id: 'js-x-1', programs: { main: { code: 'let a = 1;\nconsole.log(a);\n' }, trap: { code: 'let a = 1;\nconsole.log("a");\n' } },
      steps: [{ title: 'one', trace: [0, 1] }, { title: 'mistake', run: 'trap', trace: [1, 1] }] };
    const out = await fillJsLesson(lesson);
    expect(out.code).toEqual({ javascript: [['L1', 'let a = 1;'], ['L2', 'console.log(a);']] });
    expect(out.steps[0].frames).toHaveLength(2);
    expect(out.steps[1].bug).toEqual({ key: 'L2', text: { javascript: 'console.log("a");' } });
    await expect(fillJsLesson({ ...lesson, steps: [{ trace: [0, 9] }] })).rejects.toThrow(/outside the run/);
  });
});

describe.skipIf(!RAW.length).each(RAW.length ? RAW : [['none', '']])('lesson %s', (_, raw) => {
  it('its frames are what its programs give (run node scripts/js-steps.mjs)', async () => {
    expect(raw).toBe(jsLessonText(await fillJsLesson(JSON.parse(raw))));
  });
});
