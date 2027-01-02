// @vitest-environment happy-dom
// The MLOps course in the course mode (/me/courses/mlops/...), on the DSA course's screens like NLP
// (NlCourseMode.test.jsx): Start here with its three videos and no quick check (no "No coding before?" note, nothing
// to skip), Chapters 1 to 10 with Coding Practice in plain Python, numpy and pandas (course CSV files) and no Grand
// Assignment; all 37 lessons are written, every chapter has its quiz, and the Course exam follows Chapter 10.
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
        <Routes><Route path="/me/courses/mlops/*" element={<CourseMode courseId="mlops" />} /></Routes>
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

describe('the MLOps course in the course mode', () => {
  it('the sidebar: Start here with three videos and no quick check, Chapters 1 to 10, no grand assignments', async () => {
    await show('/me/courses/mlops/start/mlops-start-what', 'cm-start-points');
    expect(q('cm-side-start')).toBeNull(); // no "No coding before? Start with Chapter 0." note
    expect(q('cm-start-check')).toBeNull();
    const text = host.textContent;
    expect(text).not.toContain('No coding before?');
    expect(text).not.toContain('Quick check');
    expect(text).toContain('A model that must keep working');
    expect(text).toContain('MLOps around you in India');
    expect(text).toContain('Your tools');
    expect(text).toContain('Chapter 1 · From notebook to project');
    expect(text).toContain('Chapter 7 · Watching a live model');
    expect(text).toContain('Chapter 10 · Projects and interviews');
    expect(text).not.toContain('Chapter 0');
    expect(text).not.toContain('Chapter 11');
    expect(text).not.toContain('Grand Assignment');
    expect(text).not.toContain('Prompt challenges');
  });

  it('Your tools: the seven tools, your own computer, the six steps, plain Python practice in the browser', async () => {
    await show('/me/courses/mlops/start/mlops-start-tools', 'cm-start-reading');
    expect(host.textContent).toContain('Seven free tools, one job each');
    expect(host.textContent).toContain('Two places you work');
    expect(host.textContent).toContain('3.19.0');
    expect(host.textContent).toContain('Every lesson has 6 steps');
    expect(host.textContent).toContain('How you practise here');
    expect(host.textContent).toContain('These tools do not run in the browser practice here');
    expect(host.textContent).not.toContain('Take the quick check');
  });

  it('Chapters 1 to 6 are written: 1.1 and 4.1 list their problems, 3.3 and 6.4 have their assignments', async () => {
    await show('/me/courses/mlops/mlops-1-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 1.1');
    expect(host.textContent).toContain('The order you click');
    await show('/me/courses/mlops/mlops-3-3?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    await show('/me/courses/mlops/mlops-4-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 4.1');
    expect(host.textContent).toContain('Live or overnight?');
    await show('/me/courses/mlops/mlops-6-4?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
  });

  it('Chapters 7 to 10 are written: 7.1 and 10.1 list their problems, 10.3 has its assignment', async () => {
    await show('/me/courses/mlops/mlops-7-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 7.1');
    await show('/me/courses/mlops/mlops-10-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 10.1');
    expect(host.textContent).toContain('Keep the path in one place');
    await show('/me/courses/mlops/mlops-10-3?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
  });

  it('the Course exam is listed after Chapter 10 and locked until every chapter is complete', async () => {
    await show('/me/courses/mlops/mlops-7-3?part=practise', 'cm-sidebar');
    expect(q('cm-row-exam')).not.toBeNull();
    expect(q('cm-exam-locked').textContent).toBe('Locked');
    await show('/me/courses/mlops/exam', 'cm-exam');
    await ready('ex-locked');
    expect(q('cm-title').textContent).toBe('Course exam');
    expect(q('ex-locked-progress').textContent).toBe('0 of 10 chapters complete');
  });

  it('the sample lesson 7.3: Coding Practice lists its 10 problems and the assignment', async () => {
    await show('/me/courses/mlops/mlops-7-3?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 7.3');
    expect(host.textContent).toContain('Counts to shares');
    expect(host.textContent).toContain('An empty box');
    expect(host.textContent).toContain('Every column, and the square metres check');
    await show('/me/courses/mlops/mlops-7-3?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
  });

  it('a 7.3 problem reads its input; a Hard one has its flats.csv and months.csv under each example; the tolerance is given', async () => {
    await show('/me/courses/mlops/mlops-7-3?part=practise&q=7.3.1', 'cm-constraints');
    expect(q('cm-constraints').textContent).toContain('read the input with input()');
    expect(q('cm-constraints').textContent).toContain('Numbers are checked to within 0.01');
    await show('/me/courses/mlops/mlops-7-3?part=practise&q=7.3.10', 'cm-constraints');
    expect(host.querySelectorAll('[data-testid="cm-q-file"]').length).toBeGreaterThanOrEqual(3);
    expect(host.textContent).toContain('File months.csv');
    await show('/me/courses/mlops/mlops-7-3?part=practise&q=7.3.3', 'cm-constraints');
    expect(q('cm-constraints').textContent).toContain('Numbers are checked to within 0.001');
  });

  it('7.3 new words: the English term is the heading (PSI, distribution), with its meaning and no Telugu heading', async () => {
    await show('/me/courses/mlops/mlops-7-3?part=cheatsheet', 'cm-cheat');
    await ready('cm-words');
    const terms = [...q('cm-words').querySelectorAll('dt')].map((d) => d.textContent);
    expect(terms).toContain('PSI');
    expect(terms).toContain('distribution');
    expect(terms.join(' ')).not.toMatch(/[\u0C00-\u0C7F]/);
    expect(q('cm-words').querySelector('[lang="te"]')).toBeNull();
    expect(q('cm-words').textContent).toContain('Population Stability Index');
  });

  it('the course kit: Python only, no quick check, Coding Practice', async () => {
    const { kitOf } = await import('../../../../lib/dsacourse/kits');
    const kit = kitOf('mlops');
    expect(kit.id).toBe('mlops');
    expect(kit.brand).toBe('MLOps, step by step');
    expect(kit.quickCheckId).toBeNull();
    expect(kit.skipChapter).toBeNull();
    expect(kit.onlyLang).toBe('python');
    expect(kit.pythonOnly).toBe(true);
    await show('/me/courses/mlops/mlops-7-3?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 7.3');
    expect(checks).toEqual([]);
  });
});
