// @vitest-environment happy-dom
// PLAN DSA-BEGINNER: the DSA course in the course mode (/me/courses/dsa/...), the same layout as SQL: the sidebar's
// Start here, 20 chapters and the Course exam (no chapter Introduction, no database), the Video's step-through with the
// code panel (Python only in chapter 1: no language switch; four languages later, one choice remembered), the cheat
// sheet, the coding list and the workspace (Python runs in the browser engine; Java and C++ say they run later and
// nothing is run or sent), the quick check that skips chapter 1, and an old folded lesson id opening its new lesson.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.setConfig({ testTimeout: 40_000 });
const progress = { loading: false, done: {}, steps: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
vi.mock('../../../../../lib/lessons/stepStore', () => ({
  loadLessonState: vi.fn(async () => ({ steps: [], quiz: null, assignment: null, note: null })),
  saveStep: vi.fn(async () => ({ steps: [] })),
  saveNote: vi.fn(async () => ({})),
}));
vi.mock('../../../../../lib/lessons/exam', async (orig) => ({ ...(await orig()), loadExams: vi.fn(async () => null), loadGrandList: vi.fn(async () => null), loadExam: vi.fn(async () => null) }));
vi.mock('../../../../playground/CodeEditor', () => ({
  default: ({ files, onChange, label }) => <textarea data-testid="editor-stub" aria-label={label} value={files[0].text} onChange={(e) => onChange(files[0].name, e.target.value)} />,
}));
vi.mock('../../../MeLayout', () => ({ MeHead: ({ title }) => <header><h1>{title}</h1></header> }));
// the browser engines: Python's answer is right when the code prints the expected words
const runs = [];
vi.mock('../../../../../lib/coding/run', async (orig) => ({
  ...(await orig()),
  runCases: vi.fn(({ lang, code, cases }) => {
    runs.push(lang);
    const out = /print\("Namaste"\)/.test(code) ? 'Namaste\nWelcome to class' : 'Hello\nWelcome to class';
    return { stop() {}, done: Promise.resolve({ status: 'ok', printed: '', cases: cases.map((c) => ({ ok: c.expected === out, input: '', expected: c.expected, got: out, out, error: '' })) }) };
  }),
}));
const sent = [];
vi.mock('../../../../../lib/dsacourse/api', () => ({
  loadStart: vi.fn(async () => null), loadMine: vi.fn(async () => null),
  sendResult: vi.fn(async (qid, body) => { sent.push([qid, body]); return null; }),
  sendGrand: vi.fn(async () => null), sendCheck: vi.fn(async () => null),
}));

const { default: CourseMode } = await import('../CourseMode');
const { _resetProgress, _resetLessonData } = await import('../progress');
const { _resetLocalCourse } = await import('../localStore');
const { _resetCourseLang } = await import('../../../../../lib/dsacourse/lang');
const CHECK = (await import('../../../../../content/dsacourse/start/dsa-start-check.json')).default;

let host; let root; let where; let shown = 0;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const all = (sel) => [...host.querySelectorAll(sel)];
const click = async (id) => { const el = typeof id === 'string' ? q(id) : id; if (!el) throw new Error(`no ${id}`); await act(async () => { el.click(); }); };
const wait = async (fn, what) => {
  for (let i = 0; i < 1500 && !fn(); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 4)); });
  if (!fn()) throw new Error(`the page never showed ${what}`);
};
const ready = (id) => wait(() => q(id), id);
function Where() { where = useLocation(); return null; }
const show = async (path, sel = 'course-mode') => {
  await act(async () => {
    root.render(
      <MemoryRouter key={(shown += 1)} initialEntries={[path]}>
        <Where />
        <Routes><Route path="/me/courses/dsa/*" element={<CourseMode courseId="dsa" />} /></Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};
const type = async (text) => {
  const ed = q('editor-stub');
  const set = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  await act(async () => { set.call(ed, text); ed.dispatchEvent(new Event('input', { bubbles: true })); });
};

beforeEach(() => {
  progress.done = {}; progress.steps = {}; progress.quizzes = {};
  runs.length = 0; sent.length = 0;
  try { localStorage.clear(); } catch { /* none */ }
  _resetLocalCourse(); _resetProgress(); _resetLessonData(); _resetCourseLang();
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  window.IntersectionObserver = undefined;
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the DSA course in the course mode', () => {
  it('the sidebar: Start here, 20 chapters and the Course exam; no chapter Introduction', async () => {
    await show('/me/courses/dsa/start/dsa-start-what', 'cm-start-points');
    expect(q('cm-title').textContent).toBe('What is DSA, where it is used and why');
    const text = host.textContent;
    expect(text).toContain('Start here · What is DSA?');
    expect(text).toContain('Chapter 1 · Coding basics in Python');
    expect(text).toContain('Chapter 20 ·');
    expect(text).not.toMatch(/Introduction:|Database|SQLite/);
    expect(document.title).toMatch(/\| DSA, visually$/);
  });

  it('1.1 print: the step-through without a video, Python only (no switch), plain words; Mark as complete', async () => {
    await show('/me/courses/dsa/dsa-b1-1?part=watch', 'dx-through');
    expect(q('dx-stage').textContent).toBe('Picture');
    expect(q('dx-code')).toBeTruthy();
    expect(q('dx-lang').closest('label').hidden).toBe(true); // chapter 1: Python only
    expect(q('dx-langs')).toBeNull();
    await click('dx-next');
    expect(q('dx-stage').textContent).toBe('Animation');
    expect(q('cm-mark')).toBeTruthy();
    expect(q('cm-mark').disabled).toBe(false);
  });

  it('a later chapter: the code panel offers Python, JavaScript, Java and C++; the choice is remembered', async () => {
    await show('/me/courses/dsa/dsa-3-1?part=watch', 'dx-through');
    const pick = q('dx-lang');
    expect([...pick.options].map((o) => o.value)).toEqual(['python', 'javascript', 'java', 'cpp']);
    await act(async () => { pick.value = 'java'; pick.dispatchEvent(new Event('change', { bubbles: true })); });
    expect(q('dx-lang').value).toBe('java');
    _resetCourseLang();
    await show('/me/courses/dsa/dsa-3-2?part=watch', 'dx-through');
    expect(q('dx-lang').value).toBe('java');
  });

  it('the cheat sheet with its outputs and the PDF button', async () => {
    await show('/me/courses/dsa/dsa-b1-1?part=cheatsheet', 'cm-cheat');
    expect(q('cm-sheet-pdf')).toBeTruthy();
    expect(all('[data-testid="cm-cheat-line"]').length).toBe(5);
  });

  it('coding practice: 10 problems; Python runs in the browser and a pass is reported', async () => {
    await show('/me/courses/dsa/dsa-b1-1?part=practise', 'cm-coding-list');
    expect(all('[data-testid^="cm-qrow-"][data-testid$="-open"]').length).toBe(10);
    await show('/me/courses/dsa/dsa-b1-1?part=practise&q=1.1.1', 'cm-workspace');
    expect(q('dx-langs')).toBeNull(); // chapter 1
    await type('print("Namaste")\nprint("Welcome to class")\n');
    // the one coding layout: the five tabs, the examples (a chapter 1 print program has one test, so one example) and
    // the constraints
    expect(all('.cl-left [role="tab"]').map((b) => b.textContent)).toEqual(['Description', 'Tutorial', 'Hints', 'Discuss', 'My submissions']);
    expect(all('[data-testid^="cl-example-"]').length).toBe(1);
    expect(q('cm-constraints')).toBeTruthy();
    await click('cl-submit');
    await ready('cm-accepted');
    expect(q('cl-btab-result').getAttribute('aria-selected')).toBe('true');
    expect(runs).toEqual(['python']);
    expect(sent[0][0]).toBe('dsa-b1-1-q1');
    expect(sent[0][1]).toMatchObject({ lang: 'python', passed: true });
    // the hints: idea, approach, outline, one at a time
    await click('cl-tab-hints');
    await click('cl-hint-next'); await click('cl-hint-next');
    expect(q('cl-hint-3')).toBeNull();
    await click('cl-hint-next');
    expect(q('cl-hint-3').textContent).toContain('the outline');
    expect(q('cl-hint-next')).toBeNull();
    // the Tutorial ends with the full answer (open once solved)
    await click('cl-tab-tutorial');
    expect(q('cm-answer-code').textContent).toContain('print(');
    await click('cl-tab-subs');
    expect(q('cl-sub-1').textContent).toContain('Accepted');
  });

  it('Java and C++ show as coming soon and cannot be picked: a saved Java choice opens in Python', async () => {
    await show('/me/courses/dsa/dsa-3-1?part=watch', 'dx-through');
    const { setCourseLang } = await import('../../../../../lib/dsacourse/lang');
    setCourseLang('java');
    const { default: Ws } = await import('./DsaWorkspace');
    const fnQ = { id: 'x-q3', display: '3.1.3', kind: 'practice', level: 'Easy', title: 'Add two', prompt: 'Add them.', type: 'function', fn: 'add_two',
      params: [{ name: 'a', type: 'int' }, { name: 'b', type: 'int' }], returns: 'int', tests: [[[1, 2], 3], [[2, 2], 4], [[0, 0], 0], [[5, 1], 6]],
      examples: [{ test: 0, why: 'a' }, { test: 1, why: 'b' }, { test: 2, why: 'c' }], hints: { idea: 'i', approach: 'a', outline: 'o' }, tutorial: { steps: ['x', 'y'], why: 'w' },
      solution: { python: 'def add_two(a, b):\n    return a + b\n', javascript: 'function addTwo(a, b) { return a + b; }\n', java: 'class Solution { int addTwo(int a, int b) { return a + b; } }', cpp: 'int addTwo(int a, int b) { return a + b; }' } };
    await act(async () => {
      root.render(<MemoryRouter><Ws q={fnQ} langs={['python', 'javascript', 'java', 'cpp']} lang="java" setLang={() => {}} back={null} onResult={async (b) => { sent.push(['x', b]); }} /></MemoryRouter>);
    });
    await ready('cm-workspace');
    expect(all('[data-testid^="cl-example-"]').length).toBe(3);
    expect(q('cm-constraints').textContent).toContain('a is a whole number. Values from 0 to 5.');
    const pick = q('cl-lang');
    expect(pick.value).toBe('python');
    expect([...pick.options].map((o) => [o.textContent, o.disabled])).toEqual([['Python', false], ['JavaScript', false], ['Java (coming soon)', true], ['C++ (coming soon)', true]]);
    expect(q('editor-stub').value).toMatch(/def add_two/);
    await click('cl-run');
    expect(runs).toEqual(['python']);
  });

  it('the quick check: a pass makes chapter 1 count as done; chapter 1 can still be opened', async () => {
    await show('/me/courses/dsa/start/dsa-start-check', 'cm-quick-check');
    await click('cm-mcq-start');
    for (let k = 0; k < CHECK.quiz.length; k += 1) await click(`cm-q-${k + 1}-${CHECK.quiz[k].answer}`);
    await click('cm-mcq-submit');
    await ready('cm-check-passed');
    await show('/me/courses/dsa/dsa-b1-1?part=watch', 'dx-through');
    expect(q('cm-marked')).toBeTruthy(); // skipped by the check: done
  });

  it('an old lesson id folded into another opens that lesson', async () => {
    await show('/me/courses/dsa/dsa-3-5?part=watch', 'dx-through');
    expect(q('cm-title').textContent).toMatch(/^5\.6 How hashing works inside/); // dsa-3-1 is 5.6 in the new order
    expect(where.search).toBe('?part=watch');
  });
});
