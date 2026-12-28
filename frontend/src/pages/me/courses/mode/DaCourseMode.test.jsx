// @vitest-environment happy-dom
// The Data analysis course in the course mode (/me/courses/da/...), on the DSA course's screens like the Agentic AI
// course (AgCourseMode.test.jsx): Start here with its two videos and no quick check (no "No coding before?" note,
// nothing to skip), Chapters 1 to 7 with Coding Practice in Python (with pandas) and no Grand Assignment, Chapters 1
// to 3 written, and a lesson not written yet shows "coming soon".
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
        <Routes><Route path="/me/courses/da/*" element={<CourseMode courseId="da" />} /></Routes>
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

describe('the Data analysis course in the course mode', () => {
  it('the sidebar: Start here with two videos and no quick check, Chapters 1 to 7, no grand assignments', async () => {
    await show('/me/courses/da/start/da-start-what', 'cm-start-points');
    expect(q('cm-side-start')).toBeNull(); // no "No coding before? Start with Chapter 0." note
    expect(q('cm-start-check')).toBeNull();
    const text = host.textContent;
    expect(text).not.toContain('No coding before?');
    expect(text).not.toContain('Quick check');
    expect(text).toContain('What an analyst does with Python');
    expect(text).toContain('Notebooks and setup');
    expect(text).toContain('Chapter 1 · pandas basics');
    expect(text).toContain('Chapter 3 · Summarising');
    expect(text).toContain('Chapter 7 · Capstone');
    expect(text).not.toContain('Chapter 0');
    expect(text).not.toContain('Grand Assignment');
    expect(text).not.toContain('Prompt challenges');
  });

  it('Notebooks and setup: notebooks, the six steps, practice with pandas in the browser', async () => {
    await show('/me/courses/da/start/da-start-setup', 'cm-start-reading');
    expect(host.textContent).toContain('Where analysts write Python');
    expect(host.textContent).toContain('Every lesson has 6 steps');
    expect(host.textContent).toContain('How you practise here: nothing to install');
    expect(host.textContent).not.toContain('Take the quick check');
  });

  it('Chapters 1 to 3 are written: 1.1 lists its problems and 3.3 has its assignment', async () => {
    await show('/me/courses/da/da-1-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 1.1');
    expect(host.textContent).toContain('How big is the file?');
    await show('/me/courses/da/da-3-3?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
  });

  it('a lesson not written yet is coming soon', async () => {
    await show('/me/courses/da/da-4-1?part=practise', 'cm-soon');
    expect(q('cm-soon').textContent).toContain('coming soon');
    await show('/me/courses/da/da-7-2?part=assignment', 'cm-soon');
    expect(q('cm-soon').textContent).toContain('coming soon');
  });

  it('the sample lesson 3.1: Coding Practice lists its 10 problems and the assignment', async () => {
    await show('/me/courses/da/da-3-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 3.1');
    expect(host.textContent).toContain('Total sales by item');
    expect(host.textContent).toContain('Month by month sales');
  });

  it('a 3.1 problem: its CSV file under each example, and the constraints say the data is in the file', async () => {
    await show('/me/courses/da/da-3-1?part=practise&q=3.1.1', 'cm-constraints');
    expect(host.querySelectorAll('[data-testid="cm-q-file"]').length).toBe(3);
    expect(host.textContent).toContain('File sales.csv');
    expect(q('cm-constraints').textContent).toContain('read the data from sales.csv');
    expect(q('cm-constraints').textContent).toContain('the hidden tests use other rows');
  });

  it('the course kit: Python only, no quick check, Coding Practice', async () => {
    const { kitOf } = await import('../../../../lib/dsacourse/kits');
    const kit = kitOf('da');
    expect(kit.id).toBe('da');
    expect(kit.quickCheckId).toBeNull();
    expect(kit.skipChapter).toBeNull();
    expect(kit.onlyLang).toBe('python');
    expect(kit.pythonOnly).toBe(true);
    await show('/me/courses/da/da-4-2?part=practise', 'cm-soon');
    expect(host.textContent).toContain('Coding Practice · 4.2');
    expect(checks).toEqual([]);
  });
});
