// @vitest-environment happy-dom
// The JavaScript course in the course mode (/me/courses/js/...), on the DSA course's screens like the Python course
// (PyCourseMode.test.jsx): the sidebar's Start here with "No coding before? Start with Chapter 0" and the quick check,
// Chapter 0 to 14, a lesson not written yet shows coming soon, and the quick check that skips Chapter 0. The lesson
// tests (exercises, step-through, workspace) join PyCourseMode's once the first chapters are written.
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
const CHECK = (await import('../../../../content/jscourse/start/js-start-check.json')).default;

let host; let root; let shown = 0;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { const el = q(id); if (!el) throw new Error(`no ${id}`); await act(async () => { el.click(); }); };
const wait = async (fn, what) => {
  for (let i = 0; i < 1500 && !fn(); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 4)); });
  if (!fn()) throw new Error(`the page never showed ${what}`);
};
const ready = (id) => wait(() => q(id), id);
const show = async (path, sel = 'course-mode') => {
  await act(async () => {
    root.render(
      <MemoryRouter key={(shown += 1)} initialEntries={[path]}>
        <Routes><Route path="/me/courses/js/*" element={<CourseMode courseId="js" />} /></Routes>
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

describe('the JavaScript course in the course mode', () => {
  it('the sidebar: Start here with the Chapter 0 note and the quick check, Chapter 0 to 14', async () => {
    await show('/me/courses/js/start/js-start-what', 'cm-start-points');
    expect(q('cm-side-start').textContent).toContain('No coding before? Start with Chapter 0.');
    expect(q('cm-start-ch0').getAttribute('href')).toBe('/me/courses/js/js-0-3');
    expect(q('cm-start-check').getAttribute('href')).toBe('/me/courses/js/start/js-start-check');
    const text = host.textContent;
    expect(text).toContain('Chapter 0 · Before you code (no JavaScript yet)');
    expect(text).toContain('Chapter 14 · Placement practice');
    expect(text).not.toContain('Python');
  });

  it('How to learn this course: the six steps, with JavaScript in the browser', async () => {
    await show('/me/courses/js/start/js-start-how', 'cm-start-reading');
    expect(host.textContent).toContain('No coding before? Start with Chapter 0');
    expect(host.textContent).not.toContain('Python');
  });

  it('a lesson not written yet shows coming soon', async () => {
    await show('/me/courses/js/js-12-2', 'course-mode');
    await wait(() => /coming soon/i.test(host.textContent), 'coming soon');
  });

  it('the quick check: a pass makes Chapter 0 count as done', async () => {
    await show('/me/courses/js/start/js-start-check', 'cm-quick-check');
    await click('cm-mcq-start');
    for (let k = 0; k < CHECK.quiz.length; k += 1) await click(`cm-q-${k + 1}-${CHECK.quiz[k].answer}`);
    await click('cm-mcq-submit');
    await ready('cm-check-passed');
    expect(host.textContent).toContain('Chapter 0 counts as done for you');
    expect(checks).toEqual([]); // marked here in a build with the key; a live build asks the server
    expect(localStorage.getItem('nm7-jscourse-v1')).toContain('js-start-check'); // the JavaScript course's own store
  });
});
