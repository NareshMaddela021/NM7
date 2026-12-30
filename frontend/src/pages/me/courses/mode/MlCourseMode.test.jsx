// @vitest-environment happy-dom
// The Machine learning course in the course mode (/me/courses/ml/...), on the DSA course's screens like Statistics
// (StCourseMode.test.jsx): Start here with its four videos and no quick check (no "No coding before?" note,
// nothing to skip), Chapters 1 to 20 with Coding Practice in Python (numpy, pandas, scikit-learn) and no Grand
// Assignment; every lesson is written (3.3 was the sample) and the Course exam comes after Chapter 20, locked until
// every chapter is complete.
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
        <Routes><Route path="/me/courses/ml/*" element={<CourseMode courseId="ml" />} /></Routes>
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

describe('the Machine learning course in the course mode', () => {
  it('the sidebar: Start here with four videos and no quick check, Chapters 1 to 20, no grand assignments', async () => {
    await show('/me/courses/ml/start/ml-start-what', 'cm-start-points');
    expect(q('cm-side-start')).toBeNull(); // no "No coding before? Start with Chapter 0." note
    expect(q('cm-start-check')).toBeNull();
    const text = host.textContent;
    expect(text).not.toContain('No coding before?');
    expect(text).not.toContain('Quick check');
    expect(text).toContain('Rules written by people, or rules learned from data');
    expect(text).toContain('How a model learns');
    expect(text).toContain('ML around you in India');
    expect(text).toContain('Your tools');
    expect(text).toContain('Chapter 1 · ML foundations');
    expect(text).toContain('Chapter 3 · Linear regression');
    expect(text).toContain('Chapter 20 · Projects and interviews');
    expect(text).not.toContain('Chapter 0');
    expect(text).not.toContain('Chapter 21');
    expect(text).not.toContain('Grand Assignment');
    expect(text).not.toContain('Prompt challenges');
  });

  it('Your tools: the three libraries, the six steps, practice in the browser', async () => {
    await show('/me/courses/ml/start/ml-start-tools', 'cm-start-reading');
    expect(host.textContent).toContain('The three libraries');
    expect(host.textContent).toContain('Every lesson has 6 steps');
    expect(host.textContent).toContain('How you practise here');
    expect(host.textContent).toContain('numpy, pandas and scikit-learn');
    expect(host.textContent).not.toContain('Take the quick check');
  });

  it('Chapters 1 to 16: 1.1 lists its problems and 3.7, 7.4, 11.5 and 16.4 have their assignments', async () => {
    await show('/me/courses/ml/ml-1-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 1.1');
    expect(host.textContent).toContain('Count the examples and the features');
    await show('/me/courses/ml/ml-3-7?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
    await show('/me/courses/ml/ml-7-4?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
    await show('/me/courses/ml/ml-11-5?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
    await show('/me/courses/ml/ml-16-4?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
  });

  it('every lesson is written: 17.1 and 20.4 list their problems, 20.5 has its assignment, nothing is coming soon', async () => {
    const order = (await import('../../../../content/mlcourse/order.json')).default;
    const files = import.meta.glob('../../../../content/mlcourse/lessons/*.json', { eager: true, import: 'default' });
    const ids = order.chapters.flatMap((c) => c.lessons.map((l) => l.id));
    expect(ids.length).toBe(92);
    for (const id of ids) expect(files[`../../../../content/mlcourse/lessons/${id}.json`]?.finished, id).toBe(true);
    await show('/me/courses/ml/ml-17-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 17.1');
    expect(q('cm-soon')).toBeNull();
    await show('/me/courses/ml/ml-20-4?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 20.4');
    expect(host.textContent).toContain('Does hierarchical clustering agree?');
    await show('/me/courses/ml/ml-20-5?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
  });

  it('the Course exam is listed after Chapter 20 and locked until every chapter is complete', async () => {
    await show('/me/courses/ml/ml-20-5?part=practise', 'cm-sidebar');
    expect(q('cm-row-exam')).not.toBeNull();
    expect(q('cm-exam-locked').textContent).toBe('Locked');
    await show('/me/courses/ml/exam', 'cm-exam');
    await ready('ex-locked');
    expect(q('cm-title').textContent).toBe('Course exam');
    expect(q('ex-locked-progress').textContent).toBe('0 of 20 chapters complete');
  });

  it('the sample lesson 3.3: Coding Practice lists its 10 problems and the assignment', async () => {
    await show('/me/courses/ml/ml-3-3?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 3.3');
    expect(host.textContent).toContain('One step downhill');
    expect(host.textContent).toContain('Is the learning rate too big?');
    expect(host.textContent).toContain('Pick the learning rate on test data');
  });

  it('a 3.3 problem: its flats.csv under each example, and the constraints give the file and the tolerance', async () => {
    await show('/me/courses/ml/ml-3-3?part=practise&q=3.3.1', 'cm-constraints');
    expect(host.querySelectorAll('[data-testid="cm-q-file"]').length).toBe(3);
    expect(host.textContent).toContain('File flats.csv');
    expect(q('cm-constraints').textContent).toContain('read the data from flats.csv');
    expect(q('cm-constraints').textContent).toContain('Numbers are checked to within 0.01');
  });

  it('the course kit: Python only, no quick check, Coding Practice', async () => {
    const { kitOf } = await import('../../../../lib/dsacourse/kits');
    const kit = kitOf('ml');
    expect(kit.id).toBe('ml');
    expect(kit.quickCheckId).toBeNull();
    expect(kit.skipChapter).toBeNull();
    expect(kit.onlyLang).toBe('python');
    expect(kit.pythonOnly).toBe(true);
    await show('/me/courses/ml/ml-20-5?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 20.5');
    expect(checks).toEqual([]);
  });
});
