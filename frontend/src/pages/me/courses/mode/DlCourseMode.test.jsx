// @vitest-environment happy-dom
// The Deep learning course in the course mode (/me/courses/dl/...), on the DSA course's screens like Machine learning
// (MlCourseMode.test.jsx): Start here with its four videos and no quick check (no "No coding before?" note, nothing
// to skip), Chapters 1 to 17 with Coding Practice in Python (numpy, pandas for a course CSV) and no Grand Assignment;
// every lesson is written (13.2 was the sample) and the Course exam comes after Chapter 17, locked until every
// chapter is complete.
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
vi.mock('../../../../lib/dsacourse/apiOf', () => ({ apiOf: (name) => ({
  loadStart: vi.fn(async () => null), loadMine: vi.fn(async () => null),
  sendResult: vi.fn(async () => null), sendGrand: vi.fn(async () => null),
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
        <Routes><Route path="/me/courses/dl/*" element={<CourseMode courseId="dl" />} /></Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};

beforeEach(() => {
  progress.done = {}; progress.steps = {}; progress.quizzes = {};
  checks.length = 0;
  try { localStorage.clear(); } catch { /* none */ }
  _resetLocalCourse(); _resetProgress(); _resetLessonData(); _resetCourseLang();
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  window.IntersectionObserver = undefined;
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the Deep learning course in the course mode', () => {
  it('the sidebar: Start here with four videos and no quick check, Chapters 1 to 17, no grand assignments', async () => {
    await show('/me/courses/dl/start/dl-start-what', 'cm-start-points');
    expect(q('cm-side-start')).toBeNull(); // no "No coding before? Start with Chapter 0." note
    expect(q('cm-start-check')).toBeNull();
    const text = host.textContent;
    expect(text).not.toContain('No coding before?');
    expect(text).not.toContain('Quick check');
    expect(text).toContain('Many small steps, stacked');
    expect(text).toContain('Deep learning vs machine learning');
    expect(text).toContain('Deep learning around you in India');
    expect(text).toContain('Your tools - Colab and PyTorch');
    expect(text).toContain('Chapter 1 · Maths you need');
    expect(text).toContain('Chapter 13 · Attention and transformers');
    expect(text).toContain('Chapter 17 · Projects and interviews');
    expect(text).not.toContain('Chapter 0');
    expect(text).not.toContain('Chapter 18');
    expect(text).not.toContain('Grand Assignment');
    expect(text).not.toContain('Prompt challenges');
  });

  it('Your tools: Colab and PyTorch, the six steps, numpy practice in the browser', async () => {
    await show('/me/courses/dl/start/dl-start-tools', 'cm-start-reading');
    expect(host.textContent).toContain('Two places you work');
    expect(host.textContent).toContain('Every lesson has 6 steps');
    expect(host.textContent).toContain('How you practise here');
    expect(host.textContent).toContain('PyTorch does not run in the browser practice here');
    expect(host.textContent).not.toContain('Take the quick check');
  });

  it('Chapters 1 to 12: 1.1, 8.5 and 12.3 list their problems, 4.4, 5.1 and 9.1 have their assignments', async () => {
    await show('/me/courses/dl/dl-1-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 1.1');
    expect(host.textContent).toContain('Pixels into a grid');
    await show('/me/courses/dl/dl-4-4?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
    await show('/me/courses/dl/dl-8-5?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 8.5');
    expect(host.textContent).toContain('Shift a digit right');
    await show('/me/courses/dl/dl-5-1?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
    await show('/me/courses/dl/dl-12-3?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 12.3');
    expect(host.textContent).toContain('From the last state to a label');
    await show('/me/courses/dl/dl-9-1?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
  });

  it('every lesson is written: 13.1 and 17.4 list their problems, 17.3 has its assignment, nothing is coming soon', async () => {
    const order = (await import('../../../../content/dlcourse/order.json')).default;
    const files = import.meta.glob('../../../../content/dlcourse/lessons/*.json', { eager: true, import: 'default' });
    const ids = order.chapters.flatMap((c) => c.lessons.map((l) => l.id));
    expect(ids.length).toBe(67);
    for (const id of ids) expect(files[`../../../../content/dlcourse/lessons/${id}.json`]?.finished, id).toBe(true);
    await show('/me/courses/dl/dl-13-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 13.1');
    expect(host.textContent).toContain('Query against keys');
    expect(q('cm-soon')).toBeNull();
    await show('/me/courses/dl/dl-17-4?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 17.4');
    expect(host.textContent).toContain('Stable softmax');
    await show('/me/courses/dl/dl-17-3?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
  });

  it('the Course exam is listed after Chapter 17 and locked until every chapter is complete', async () => {
    await show('/me/courses/dl/dl-17-4?part=practise', 'cm-sidebar');
    expect(q('cm-row-exam')).not.toBeNull();
    expect(q('cm-exam-locked').textContent).toBe('Locked');
    await show('/me/courses/dl/exam', 'cm-exam');
    await ready('ex-locked');
    expect(q('cm-title').textContent).toBe('Course exam');
    expect(q('ex-locked-progress').textContent).toBe('0 of 17 chapters complete');
  });

  it('the sample lesson 13.2: Coding Practice lists its 10 problems and the assignment', async () => {
    await show('/me/courses/dl/dl-13-2?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 13.2');
    expect(host.textContent).toContain('The first word\'s scores');
    expect(host.textContent).toContain('Every word at once');
    expect(host.textContent).toContain('Same word, different neighbours');
  });

  it('a 13.2 problem reads its input; a Hard one has its reviews.csv under each example; the tolerance is given', async () => {
    await show('/me/courses/dl/dl-13-2?part=practise&q=13.2.4', 'cm-constraints');
    expect(q('cm-constraints').textContent).toContain('read the input with input()');
    expect(q('cm-constraints').textContent).toContain('Numbers are checked to within 0.01');
    await show('/me/courses/dl/dl-13-2?part=practise&q=13.2.9', 'cm-constraints');
    expect(host.querySelectorAll('[data-testid="cm-q-file"]').length).toBe(3);
    expect(host.textContent).toContain('File reviews.csv');
    expect(q('cm-constraints').textContent).toContain('Numbers are checked to within 0.001');
  });

  it('the course kit: Python only, no quick check, Coding Practice', async () => {
    const { kitOf } = await import('../../../../lib/dsacourse/kits');
    const kit = kitOf('dl');
    expect(kit.id).toBe('dl');
    expect(kit.quickCheckId).toBeNull();
    expect(kit.skipChapter).toBeNull();
    expect(kit.onlyLang).toBe('python');
    expect(kit.pythonOnly).toBe(true);
    await show('/me/courses/dl/dl-13-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 13.1');
    expect(checks).toEqual([]);
  });
});
