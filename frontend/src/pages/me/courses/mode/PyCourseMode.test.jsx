// @vitest-environment happy-dom
// PLAN PY: the Python course in the course mode (/me/courses/py/...), on the DSA course's screens: the sidebar's
// Start here with "No coding before? Start with Chapter 0" and the quick check, Chapter 0 to 14 (Chapter 0 has
// Exercises and no assignment or grand assignment), a Chapter 0 picture exercise checked in the browser and reported,
// the step-through with its New words (Telugu first), Python only in the workspace, and the quick check that skips
// Chapter 0.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.setConfig({ testTimeout: 40_000 });
const progress = { loading: false, done: {}, steps: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
vi.mock('../../../../lib/lessons/stepStore', () => ({
  loadLessonState: vi.fn(async () => ({ steps: [], quiz: null, assignment: null, note: null })),
  saveStep: vi.fn(async () => ({ steps: [] })),
  saveNote: vi.fn(async () => ({})),
}));
vi.mock('../../../../lib/lessons/exam', async (orig) => ({ ...(await orig()), loadExams: vi.fn(async () => null), loadGrandList: vi.fn(async () => null), loadExam: vi.fn(async () => null) }));
vi.mock('../../../playground/CodeEditor', () => ({
  default: ({ files, onChange, label }) => <textarea data-testid="editor-stub" aria-label={label} value={files[0].text} onChange={(e) => onChange(files[0].name, e.target.value)} />,
}));
vi.mock('../../MeLayout', () => ({ MeHead: ({ title }) => <header><h1>{title}</h1></header> }));
// the browser engines: Python's answer is right when the code prints the expected words
const runs = [];
vi.mock('../../../../lib/coding/run', async (orig) => ({
  ...(await orig()),
  runCases: vi.fn(({ lang, code, cases }) => {
    runs.push(lang);
    const out = /print\("Hello"\)/.test(code) ? 'Hello\nWelcome to class' : 'Hello\nWelcome to class';
    return { stop() {}, done: Promise.resolve({ status: 'ok', printed: '', cases: cases.map((c) => ({ ok: c.expected === out, input: '', expected: c.expected, got: out, out, error: '' })) }) };
  }),
}));
const sent = [];
vi.mock('../../../../lib/dsacourse/apiOf', () => ({ apiOf: () => ({
  loadStart: vi.fn(async () => null), loadMine: vi.fn(async () => null),
  sendResult: vi.fn(async (qid, body) => { sent.push([qid, body]); return null; }),
  sendGrand: vi.fn(async () => null), sendCheck: vi.fn(async () => null),
}) }));

const { default: CourseMode } = await import('./CourseMode');
const { _resetProgress, _resetLessonData } = await import('./progress');
const { _resetLocalCourse } = await import('./localStore');
const { _resetCourseLang } = await import('../../../../lib/dsacourse/lang');
const CHECK = (await import('../../../../content/pycourse/start/py-start-check.json')).default;

let host; let root; let shown = 0;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const all = (sel) => [...host.querySelectorAll(sel)];
const click = async (id) => { const el = typeof id === 'string' ? q(id) : id; if (!el) throw new Error(`no ${id}`); await act(async () => { el.click(); }); };
const wait = async (fn, what) => {
  for (let i = 0; i < 1500 && !fn(); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 4)); });
  if (!fn()) throw new Error(`the page never showed ${what}`);
};
const ready = (id) => wait(() => q(id), id);
const show = async (path, sel = 'course-mode') => {
  await act(async () => {
    root.render(
      <MemoryRouter key={(shown += 1)} initialEntries={[path]}>
        <Routes><Route path="/me/courses/py/*" element={<CourseMode courseId="py" />} /></Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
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

const EX = (await import('../../../../content/pycourse/lessons/py-0-4.json')).default;

describe('the Python course in the course mode', () => {
  it('the sidebar: Start here with the Chapter 0 note and the quick check, Chapter 0 to 14', async () => {
    await show('/me/courses/py/start/py-start-what', 'cm-start-points');
    expect(q('cm-side-start').textContent).toContain('No coding before? Start with Chapter 0.');
    expect(q('cm-start-ch0').getAttribute('href')).toBe('/me/courses/py/py-0-3');
    expect(q('cm-start-check').getAttribute('href')).toBe('/me/courses/py/start/py-start-check');
    const text = host.textContent;
    expect(text).toContain('Chapter 0 · Before you code (no Python yet)');
    expect(text).toContain('Chapter 14 · Placement practice');
  });

  it('Chapter 0: Exercises and no assignment; a picture exercise is checked here and reported', async () => {
    await show('/me/courses/py/py-0-4?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Exercises');
    expect(host.textContent).not.toContain('Assignment 0.4');
    const ex = EX.questions.find((x) => x.type === 'missing');
    await show(`/me/courses/py/py-0-4?part=practise&q=${ex.display}`, 'py-exercise');
    const wrong = (ex.answer + 1) % ex.options.length;
    await click(`py-opt-${wrong}`);
    await click('py-ex-check');
    await ready('py-ex-wrong');
    await click(`py-opt-${ex.answer}`);
    await click('py-ex-check');
    await ready('py-ex-right');
    expect(sent.at(-1)).toEqual([ex.id, expect.objectContaining({ lang: 'python', passed: true })]);
    expect(q('py-ex-prev') || q('py-ex-next')).toBeTruthy();
    expect(q('py-ex-back').textContent).toBe('Exercises 0.4');
  });

  it('an order exercise starts mixed up and is right once moved into order', async () => {
    const ex = EX.questions.find((x) => x.type === 'order');
    await show(`/me/courses/py/py-0-4?part=practise&q=${ex.display}`, 'py-exercise');
    const shownOrder = () => all('[data-testid^="py-order-"] .py-order-t').map((el) => el.textContent);
    expect(shownOrder()).not.toEqual(ex.steps);
    // a simple sort with the Up buttons
    for (let pass = 0; pass < ex.steps.length; pass += 1) {
      for (let k = 1; k < ex.steps.length; k += 1) {
        const now = shownOrder();
        if (ex.steps.indexOf(now[k]) < ex.steps.indexOf(now[k - 1])) await click(`py-up-${k}`);
      }
    }
    expect(shownOrder()).toEqual(ex.steps);
    await click('py-ex-check');
    await ready('py-ex-right');
  });

  it('the step-through shows the New words, Telugu first', async () => {
    await show('/me/courses/py/py-1-1?part=watch', 'dx-through');
    while (q('dx-next') && !q('dx-words')) await click('dx-next');
    expect(q('dx-words')).toBeTruthy();
    expect(q('dx-words').querySelector('[lang="te"]').textContent).toMatch(/[\u0C00-\u0C7F]/);
  });

  it('a coding problem offers Python only', async () => {
    await show('/me/courses/py/py-1-1?part=practise&q=1.1.1', 'cm-workspace');
    expect(runs).toEqual([]);
    expect(host.textContent).not.toContain('JavaScript');
  });

  it('the quick check: a pass makes Chapter 0 count as done', async () => {
    await show('/me/courses/py/start/py-start-check', 'cm-quick-check');
    await click('cm-mcq-start');
    for (let k = 0; k < CHECK.quiz.length; k += 1) await click(`cm-q-${k + 1}-${CHECK.quiz[k].answer}`);
    await click('cm-mcq-submit');
    await ready('cm-check-passed');
    expect(host.textContent).toContain('Chapter 0 counts as done for you');
  });
});
