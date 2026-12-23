// @vitest-environment happy-dom
// The GenAI engineering course in the course mode (/me/courses/ge/...), on the DSA course's screens like the Python
// and Prompt engineering courses (PeCourseMode.test.jsx): Start here with its two videos and no quick check (no "No
// coding before?" note, nothing to skip), Chapters 1 to 11 with Coding Practice in Python and no Grand Assignment, and
// a lesson not written yet shows "coming soon".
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
        <Routes><Route path="/me/courses/ge/*" element={<CourseMode courseId="ge" />} /></Routes>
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

describe('the GenAI engineering course in the course mode', () => {
  it('the sidebar: Start here with two videos and no quick check, Chapters 1 to 11, no grand assignments', async () => {
    await show('/me/courses/ge/start/ge-start-what', 'cm-start-points');
    expect(q('cm-side-start')).toBeNull(); // no "No coding before? Start with Chapter 0." note
    expect(q('cm-start-check')).toBeNull();
    const text = host.textContent;
    expect(text).not.toContain('No coding before?');
    expect(text).not.toContain('Quick check');
    expect(text).toContain('What a GenAI engineer builds');
    expect(text).toContain('Tools, keys and setup');
    expect(text).toContain('Chapter 1 · LLMs for builders');
    expect(text).toContain('Chapter 7 · RAG');
    expect(text).toContain('Chapter 11 · Capstone');
    expect(text).not.toContain('Chapter 0');
    expect(text).not.toContain('Grand Assignment');
    expect(text).not.toContain('Prompt challenges');
  });

  it('Tools, keys and setup: the six steps, practice with no key, a key kept out of code', async () => {
    await show('/me/courses/ge/start/ge-start-how', 'cm-start-reading');
    expect(host.textContent).toContain('Every lesson has 6 steps');
    expect(host.textContent).toContain('How you practise here: no key needed');
    expect(host.textContent).toContain('never in your code');
    expect(host.textContent).not.toContain('Take the quick check');
  });

  it('a lesson not written yet is coming soon', async () => {
    await show('/me/courses/ge/ge-4-1?part=practise', 'cm-soon');
    expect(q('cm-soon').textContent).toContain('coming soon');
    await show('/me/courses/ge/ge-11-1?part=assignment', 'cm-soon');
    expect(q('cm-soon').textContent).toContain('coming soon');
  });

  it('the course kit: Python only, no quick check, Coding Practice', async () => {
    const { kitOf } = await import('../../../../lib/dsacourse/kits');
    const kit = kitOf('ge');
    expect(kit.id).toBe('ge');
    expect(kit.quickCheckId).toBeNull();
    expect(kit.skipChapter).toBeNull();
    expect(kit.onlyLang).toBe('python');
    expect(kit.pythonOnly).toBe(true);
    await show('/me/courses/ge/ge-7-3?part=practise', 'cm-soon');
    expect(host.textContent).toContain('Coding Practice · 7.3');
    expect(checks).toEqual([]);
  });
});
