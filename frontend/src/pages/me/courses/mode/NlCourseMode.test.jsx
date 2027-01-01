// @vitest-environment happy-dom
// The NLP course in the course mode (/me/courses/nl/...), on the DSA course's screens like Deep learning
// (DlCourseMode.test.jsx): Start here with its three videos and no quick check (no "No coding before?" note, nothing
// to skip), Chapters 1 to 9 with Coding Practice in plain Python (numpy or scikit-learn where needed, a course CSV)
// and no Grand Assignment; all 27 lessons are written, and the Course exam follows Chapter 9.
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
        <Routes><Route path="/me/courses/nl/*" element={<CourseMode courseId="nl" />} /></Routes>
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

describe('the NLP course in the course mode', () => {
  it('the sidebar: Start here with three videos and no quick check, Chapters 1 to 9, no grand assignments', async () => {
    await show('/me/courses/nl/start/nl-start-what', 'cm-start-points');
    expect(q('cm-side-start')).toBeNull(); // no "No coding before? Start with Chapter 0." note
    expect(q('cm-start-check')).toBeNull();
    const text = host.textContent;
    expect(text).not.toContain('No coding before?');
    expect(text).not.toContain('Quick check');
    expect(text).toContain('Computers and our words');
    expect(text).toContain('NLP around you in India');
    expect(text).toContain('Your tools');
    expect(text).toContain('Chapter 1 · Cleaning text');
    expect(text).toContain('Chapter 6 · Search');
    expect(text).toContain('Chapter 9 · Projects and interviews');
    expect(text).not.toContain('Chapter 0');
    expect(text).not.toContain('Chapter 10');
    expect(text).not.toContain('Grand Assignment');
    expect(text).not.toContain('Prompt challenges');
  });

  it('Your tools: Colab, the six steps, plain Python practice in the browser', async () => {
    await show('/me/courses/nl/start/nl-start-tools', 'cm-start-reading');
    expect(host.textContent).toContain('Two places you work');
    expect(host.textContent).toContain('Every lesson has 6 steps');
    expect(host.textContent).toContain('How you practise here');
    expect(host.textContent).toContain('spaCy and Hugging Face models do not run in the browser practice here');
    expect(host.textContent).not.toContain('Take the quick check');
  });

  it('Chapters 1 to 3 are written: 1.1 lists its problems and 3.2 has its assignment', async () => {
    await show('/me/courses/nl/nl-1-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 1.1');
    expect(host.textContent).toContain('All the numbers in a message');
    await show('/me/courses/nl/nl-3-2?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
  });

  it('Chapters 4 to 6 are written: 4.1 lists its problems and 6.3 has its assignment', async () => {
    await show('/me/courses/nl/nl-4-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 4.1');
    expect(host.textContent).toContain("Look up each word's job");
    await show('/me/courses/nl/nl-6-3?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
  });

  it('Chapters 7 to 9 are written: 7.1 lists its problems, 9.4 has its new interview tasks and its assignment', async () => {
    await show('/me/courses/nl/nl-7-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 7.1');
    await show('/me/courses/nl/nl-9-4?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 9.4');
    expect(host.textContent).toContain('Tidy the phone numbers people type');
    await show('/me/courses/nl/nl-9-4?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
  });

  it('the Course exam is listed after Chapter 9 and locked until every chapter is complete', async () => {
    await show('/me/courses/nl/nl-2-2?part=practise', 'cm-sidebar');
    expect(q('cm-row-exam')).not.toBeNull();
    expect(q('cm-exam-locked').textContent).toBe('Locked');
    await show('/me/courses/nl/exam', 'cm-exam');
    await ready('ex-locked');
    expect(q('cm-title').textContent).toBe('Course exam');
    expect(q('ex-locked-progress').textContent).toBe('0 of 9 chapters complete');
  });

  it('the sample lesson 2.2: Coding Practice lists its 10 problems and the assignment', async () => {
    await show('/me/courses/nl/nl-2-2?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 2.2');
    expect(host.textContent).toContain('How common here: TF');
    expect(host.textContent).toContain('Rows of length one');
    expect(host.textContent).toContain('Key words of each team');
    await show('/me/courses/nl/nl-2-2?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
  });

  it('a 2.2 problem reads its input; a Hard one has its messages.csv under each example; the tolerance is given', async () => {
    await show('/me/courses/nl/nl-2-2?part=practise&q=2.2.4', 'cm-constraints');
    expect(q('cm-constraints').textContent).toContain('read the input with input()');
    expect(q('cm-constraints').textContent).toContain('Numbers are checked to within 0.01');
    await show('/me/courses/nl/nl-2-2?part=practise&q=2.2.10', 'cm-constraints');
    expect(host.querySelectorAll('[data-testid="cm-q-file"]').length).toBe(3);
    expect(host.textContent).toContain('File messages.csv');
    await show('/me/courses/nl/nl-2-2?part=practise&q=2.2.7', 'cm-constraints');
    expect(q('cm-constraints').textContent).toContain('Numbers are checked to within 0.001');
  });

  it('the course kit: Python only, no quick check, Coding Practice', async () => {
    const { kitOf } = await import('../../../../lib/dsacourse/kits');
    const kit = kitOf('nl');
    expect(kit.id).toBe('nl');
    expect(kit.brand).toBe('NLP, step by step');
    expect(kit.quickCheckId).toBeNull();
    expect(kit.skipChapter).toBeNull();
    expect(kit.onlyLang).toBe('python');
    expect(kit.pythonOnly).toBe(true);
    await show('/me/courses/nl/nl-2-2?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 2.2');
    expect(checks).toEqual([]);
  });
});
