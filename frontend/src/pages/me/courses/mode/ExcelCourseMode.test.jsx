// @vitest-environment happy-dom
// The Excel course in the course mode (/me/courses/excel/..., PR EXCEL-L) on the DSA course's screens with its own
// Video and Practice screens: Start here (0.1, 0.2), Chapters 1 to 18 with the titles of the 73 videos, no Grand
// Assignment. The sample lesson 6.4 (XLOOKUP) is upgraded: its step-through on the live sheet with the new words in
// Telugu first, 10 practice tasks and the assignment, each a formula judged on nm7's sheet. A lesson of the first
// course not upgraded yet keeps its step-through and its 3 old tasks; every new lesson (12.1 to 18.2) is written, so
// none shows coming soon; a lesson finished before (old learners) shows every part done.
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
vi.mock('../../MeLayout', () => ({ MeHead: ({ title }) => <header><h1>{title}</h1></header> }));
const checks = [];
const sent = [];
vi.mock('../../../../lib/dsacourse/apiOf', () => ({ apiOf: (name) => ({
  loadStart: vi.fn(async () => null), loadMine: vi.fn(async () => null),
  sendResult: vi.fn(async (...a) => { sent.push([name, ...a]); return null; }), sendGrand: vi.fn(async () => null),
  sendCheck: vi.fn(async (...a) => { checks.push([name, ...a]); return null; }),
}) }));

const { default: CourseMode } = await import('./CourseMode');
const { _resetProgress, _resetLessonData } = await import('./progress');
const { _resetLocalCourse } = await import('./localStore');
const { _resetCourseLang } = await import('../../../../lib/dsacourse/lang');

let host; let root; let shown = 0;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const wait = async (fn, what) => {
  for (let i = 0; i < 1500 && !fn(); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 4)); });
  if (!fn()) throw new Error(`the page never showed ${what}`);
};
const ready = (id) => wait(() => q(id), id);
const show = async (path, sel = 'course-mode') => {
  await act(async () => {
    root.render(
      <MemoryRouter key={(shown += 1)} initialEntries={[path]}>
        <Routes><Route path="/me/courses/excel/*" element={<CourseMode courseId="excel" />} /></Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};

beforeEach(() => {
  progress.done = {}; progress.steps = {}; progress.quizzes = {};
  checks.length = 0; sent.length = 0;
  try { localStorage.clear(); } catch { /* none */ }
  _resetLocalCourse(); _resetProgress(); _resetLessonData(); _resetCourseLang();
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  window.IntersectionObserver = undefined;
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the Excel course in the course mode', () => {
  it('the sidebar: Start here, Chapters 1 to 18 with the video titles, no quick check and no grand assignments', async () => {
    await show('/me/courses/excel/start/excel-start-screen', 'cm-start-reading');
    const text = host.textContent;
    expect(text).toContain('Why Excel matters for every job');
    expect(text).toContain('The Excel screen in 5 minutes');
    expect(text).toContain('Chapter 1 · Spreadsheet basics');
    expect(text).toContain('Chapter 12 · Tables and names');
    expect(text).toContain('Chapter 18 · Capstone');
    expect(text).toContain('Every lesson has 6 steps');
    expect(text).not.toContain('Quick check');
    expect(text).not.toContain('Grand Assignment');
    expect(text).not.toContain('Chapter 19');
  });

  it('6.4 Video: the step-through on the live sheet, the guess, and the new words in Telugu first', async () => {
    await show('/me/courses/excel/excel-6-4?part=watch', 'dx-through');
    expect(q('xl-intro').textContent).toContain('XLOOKUP');
    expect(q('cx-scene')).not.toBeNull();
    let guard = 0;
    while (!q('dx-words') && guard < 10) {
      guard += 1;
      if (q('cx-guess') && !q('cx-guess-why')) await act(async () => { q('cx-opt-0').click(); });
      await act(async () => { q('dx-next').click(); });
    }
    const words = q('dx-words');
    expect(words).not.toBeNull();
    expect(words.querySelector('[lang="te"]').textContent).toBe('వెతికే విలువ');
    expect(words.textContent).toContain('lookup value');
  });

  it('6.4 Practise: the 10 tasks; a task opens in the one coding layout, Run marks the cells, Submit sends the result', async () => {
    await show('/me/courses/excel/excel-6-4?part=practise');
    await wait(() => host.textContent.includes('Product name from a code'), 'the practice tasks');
    expect(host.textContent).toContain('6.4.10');
    expect(host.textContent).not.toMatch(/coming soon/i);
    await show('/me/courses/excel/excel-6-4?part=practise&q=6.4.1', 'cm-workspace');
    expect(q('cm-q-title').textContent).toBe('6.4.1. Product name from a code');
    expect(host.querySelectorAll('[data-testid^="cl-example-"]')).toHaveLength(3);
    const input = q('cm-code');
    const { CHAPTERS } = await import('../../../../lib/excelcourse/order');
    expect(CHAPTERS).toHaveLength(18);
    const file = (await import('../../../../content/excelcourse/lessons/excel-6-4.json')).default;
    const q1 = file.questions.find((x) => x.id.endsWith('q1'));
    const type = async (v) => act(async () => {
      const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
      set.call(input, v);
      input.dispatchEvent(new window.Event('input', { bubbles: true }));
    });
    await type('="Pen"');
    await act(async () => { q('cl-run').click(); });
    expect(q('xl-ws-verdict').textContent).toMatch(/read the cells/i); // a typed answer does not pass
    await type(q1.solution);
    await act(async () => { q('cl-submit').click(); });
    await wait(() => q('cm-accepted'), 'Accepted');
    expect(q('xl-ws-verdict').textContent).toContain('Accepted');
    expect(sent.at(-1)[0]).toBe('excelcourse');
    expect(sent.at(-1)[2]).toMatchObject({ lang: 'excel', passed: true });
  });

  it('6.4 Cheat sheet and Quiz come from the lesson extras', async () => {
    await show('/me/courses/excel/excel-6-4?part=cheatsheet', 'cm-cheat');
    expect(host.querySelectorAll('[data-testid="cm-cheat-line"]').length).toBeGreaterThanOrEqual(3);
  });

  it('an old lesson (2.3) keeps its step-through and its 3 old practice tasks', async () => {
    await show('/me/courses/excel/excel-2-3?part=watch', 'dx-through');
    expect(host.textContent).toContain('Absolute references - lock a cell with $');
    await show('/me/courses/excel/excel-2-3?part=practise', 'cm-coding-list');
    expect(host.querySelectorAll('[data-testid^="cm-qrow-excel-"][data-testid$="-status"]')).toHaveLength(3);
  });

  it('13.1 Practise: a choice task (not a formula) shows its data, marks the option and sends the answer; then the worked solution', async () => {
    await show('/me/courses/excel/excel-13-1?part=practise');
    await wait(() => host.textContent.includes('Bring a CSV file in'), 'the 13.1 tasks');
    await show('/me/courses/excel/excel-13-1?part=practise&q=13.1.2', 'xl-exercise');
    expect(q('xl-ex-data')).not.toBeNull(); // the data on nm7's sheet, read only
    const file = (await import('../../../../content/excelcourse/lessons/excel-13-1.json')).default;
    const q2 = file.questions.find((x) => x.id === 'excel-13-1-q2');
    const wrong = (q2.answer + 1) % q2.options.length;
    await act(async () => { q(`xl-ex-opt-${wrong}`).click(); });
    await act(async () => { q('xl-ex-check').click(); });
    expect(q('xl-ex-wrong')).not.toBeNull();
    expect(q('xl-ex-solution').textContent).toContain('Worked solution');
    expect(sent.at(-1)[2]).toMatchObject({ lang: 'excel', passed: false, answer: String(wrong) });
    await act(async () => { q('xl-ex-again').click(); });
    await act(async () => { q(`xl-ex-opt-${q2.answer}`).click(); });
    await act(async () => { q('xl-ex-check').click(); });
    expect(q('xl-ex-right').textContent).toContain(q2.options[q2.answer]);
    expect(sent.at(-1)[2]).toMatchObject({ lang: 'excel', passed: true, answer: String(q2.answer) });
  });

  it('13.1 Practise: an order task starts mixed up; moving the steps into place is right', async () => {
    await show('/me/courses/excel/excel-13-1?part=practise&q=13.1.5', 'xl-exercise');
    const file = (await import('../../../../content/excelcourse/lessons/excel-13-1.json')).default;
    const q5 = file.questions.find((x) => x.id === 'excel-13-1-q5');
    const at = () => [...host.querySelectorAll('[data-testid^="xl-ex-step-"] .py-order-t')].map((e) => e.textContent);
    expect(at()).not.toEqual(q5.steps);
    // a simple sort with Up: move each step to its place
    for (let k = 0; k < q5.steps.length; k += 1) {
      let i = at().indexOf(q5.steps[k]);
      while (i > k) { await act(async () => { q(`xl-ex-up-${i}`).click(); }); i -= 1; }
    }
    expect(at()).toEqual(q5.steps);
    await act(async () => { q('xl-ex-check').click(); });
    expect(q('xl-ex-right')).not.toBeNull();
    expect(sent.at(-1)[2]).toMatchObject({ lang: 'excel', passed: true, answer: q5.steps.map((_, k) => k).join(',') });
  });

  it('14.1 (a new formula lesson) opens its LET tasks in the formula workspace', async () => {
    await show('/me/courses/excel/excel-14-1?part=practise&q=14.1.1', 'cm-workspace');
    expect(q('cm-q-title').textContent).toBe('14.1.1. Price with GST');
  });

  it('every new lesson is written now: 18.2, the last, lists its 10 tasks and the assignment, nothing coming soon', async () => {
    await show('/me/courses/excel/excel-18-2?part=practise');
    await wait(() => host.textContent.includes('Jump to the last bill'), 'the 18.2 tasks');
    expect(host.textContent).toContain('18.2.10');
    expect(host.textContent).not.toMatch(/coming soon/i);
  });

  it('old learners: a lesson finished before shows every part done, also 6.4 that has new parts now', async () => {
    progress.done = { 'excel-6-4': { at: 'x' }, 'excel-1-1': { at: 'x' } };
    await show('/me/courses/excel/excel-6-4?part=watch', 'dx-through');
    const row = (id) => host.querySelector(`[data-testid="cm-item-${id}"]`);
    await wait(() => row('excel-6-4:assignment'), 'the 6.4 items');
    for (const part of ['watch', 'cheatsheet', 'quiz', 'practise', 'assignment']) expect(row(`excel-6-4:${part}`).getAttribute('data-done'), part).toBe('true');
    expect(row('excel-6-3:watch').getAttribute('data-done')).toBe(null);
  });

  it('the course kit: Excel only, no quick check, Practice tasks', async () => {
    const { kitOf } = await import('../../../../lib/dsacourse/kits');
    const kit = kitOf('excel');
    expect(kit).toMatchObject({ id: 'excel', kind: 'excel', quickCheckId: null, skipChapter: null, listName: 'Practice tasks', onlyLang: 'excel' });
    expect(checks).toEqual([]);
  });
});
