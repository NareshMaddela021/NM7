// @vitest-environment happy-dom
// The Statistics course in the course mode (/me/courses/st/...), on the DSA course's screens like the GenAI engineering
// course (GeCourseMode.test.jsx): Start here with its two videos and no quick check (no "No coding before?" note,
// nothing to skip), Chapters 1 to 8 with Coding Practice in Python and no Grand Assignment, Chapters 1 to 3
// written, and a lesson not written yet shows "coming soon".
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
        <Routes><Route path="/me/courses/st/*" element={<CourseMode courseId="st" />} /></Routes>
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

describe('the Statistics course in the course mode', () => {
  it('the sidebar: Start here with two videos and no quick check, Chapters 1 to 8, no grand assignments', async () => {
    await show('/me/courses/st/start/st-start-why', 'cm-start-points');
    expect(q('cm-side-start')).toBeNull(); // no "No coding before? Start with Chapter 0." note
    expect(q('cm-start-check')).toBeNull();
    const text = host.textContent;
    expect(text).not.toContain('No coding before?');
    expect(text).not.toContain('Quick check');
    expect(text).toContain('Why analysts need statistics');
    expect(text).toContain('Numbers and categories');
    expect(text).toContain('Chapter 1 · Describing data');
    expect(text).toContain('Chapter 6 · Testing ideas');
    expect(text).toContain('Chapter 8 · Capstone');
    expect(text).not.toContain('Chapter 0');
    expect(text).not.toContain('Chapter 9');
    expect(text).not.toContain('Grand Assignment');
    expect(text).not.toContain('Prompt challenges');
  });

  it('Numbers and categories: the two kinds of data, the six steps, plain Python practice', async () => {
    await show('/me/courses/st/start/st-start-kinds', 'cm-start-reading');
    expect(host.textContent).toContain('Two kinds of data');
    expect(host.textContent).toContain('Every lesson has 6 steps');
    expect(host.textContent).toContain('How you practise here');
    expect(host.textContent).toContain('No numpy or pandas');
    expect(host.textContent).not.toContain('Take the quick check');
  });

  it('Chapters 1 to 3 are written: 1.2 lists its problems and 3.3 has its assignment', async () => {
    await show('/me/courses/st/st-1-2?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 1.2');
    expect(host.textContent).toContain('The range of bus delays');
    await show('/me/courses/st/st-3-3?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-open').textContent).toContain('Open the assignment');
    expect(q('cm-soon')).toBeNull();
  });

  it('a lesson not written yet is coming soon', async () => {
    await show('/me/courses/st/st-4-1?part=practise', 'cm-soon');
    expect(q('cm-soon').textContent).toContain('coming soon');
    await show('/me/courses/st/st-8-1?part=assignment', 'cm-soon');
    expect(q('cm-soon').textContent).toContain('coming soon');
  });

  it('the sample lesson 1.1: Coding Practice lists its 10 problems and the assignment', async () => {
    await show('/me/courses/st/st-1-1?part=practise', 'cm-coding-list');
    expect(host.textContent).toContain('Coding Practice · 1.1');
    expect(host.textContent).toContain('Average canteen bill');
    expect(host.textContent).toContain('Fix the broken median');
    expect(host.textContent).toContain('Running mean and median');
  });

  it('the course kit: Python only, no quick check, Coding Practice', async () => {
    const { kitOf } = await import('../../../../lib/dsacourse/kits');
    const kit = kitOf('st');
    expect(kit.id).toBe('st');
    expect(kit.quickCheckId).toBeNull();
    expect(kit.skipChapter).toBeNull();
    expect(kit.onlyLang).toBe('python');
    expect(kit.pythonOnly).toBe(true);
    await show('/me/courses/st/st-5-2?part=practise', 'cm-soon');
    expect(host.textContent).toContain('Coding Practice · 5.2');
    expect(checks).toEqual([]);
  });
});
