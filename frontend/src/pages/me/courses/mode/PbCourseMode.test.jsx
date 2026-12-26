// @vitest-environment happy-dom
// The Power BI course in the course mode (/me/courses/pb/...), on the DSA course's screens like the AI product
// management course (PmCourseMode.test.jsx): Start here with its two videos and no quick check (nothing to skip), the
// sample dataset linked from 0.2, Chapters 1 to 6 with Practice tasks and no Grand Assignment; the sample lesson 3.3
// is written (its DAX tasks and the dataset links), Chapters 1 to 3 are written, and a lesson not written yet (Chapters
// 4 to 6) shows "coming soon".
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
        <Routes><Route path="/me/courses/pb/*" element={<CourseMode courseId="pb" />} /></Routes>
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

describe('the Power BI course in the course mode', () => {
  it('the sidebar: Start here with two videos and no quick check, Chapters 1 to 6, no grand assignments', async () => {
    await show('/me/courses/pb/start/pb-start-what', 'cm-start-points');
    expect(q('cm-side-start')).toBeNull();
    expect(q('cm-start-check')).toBeNull();
    const text = host.textContent;
    expect(text).not.toContain('Quick check');
    expect(text).toContain('What Power BI is');
    expect(text).toContain('Install and first report');
    expect(text).toContain('Chapter 1 · Getting data');
    expect(text).toContain('Chapter 3 · DAX');
    expect(text).toContain('Chapter 6 · Capstone');
    expect(text).not.toContain('Chapter 0');
    expect(text).not.toContain('Chapter 7');
    expect(text).not.toContain('Grand Assignment');
  });

  it('Install and first report: the sample dataset to download, the six steps and how a practice task works', async () => {
    await show('/me/courses/pb/start/pb-start-install', 'cm-start-reading');
    expect(host.textContent).toContain('Download the sample dataset');
    const links = [...q('cm-start-downloads').querySelectorAll('a')];
    expect(links.map((a) => a.getAttribute('href'))).toEqual(['/downloads/pb/Sales.csv', '/downloads/pb/Products.csv', '/downloads/pb/Stores.csv', '/downloads/pb/Dates.csv']);
    expect(links.every((a) => a.hasAttribute('download'))).toBe(true);
    expect(host.textContent).toContain('Every lesson has 6 steps');
    expect(host.textContent).toContain('4 easy, 4 medium and 2 hard');
  });

  it('the sample lesson (3.3): its Practise lists the 10 practice tasks under the dataset links', async () => {
    await show('/me/courses/pb/pb-3-3?part=practise');
    await wait(() => host.textContent.includes('Hyderabad Sales'), 'the practice tasks');
    expect(host.textContent).toContain('Fix the blank: two cities');
    expect(host.textContent).toContain('3.3.10');
    expect(host.textContent).toContain('Practice tasks');
    expect(q('cm-downloads').querySelectorAll('a')).toHaveLength(4);
    expect(host.textContent).not.toMatch(/coming soon/i);
  });

  it('Chapters 1 to 3 are written: 3.4 lists its 10 practice tasks; a lesson not written yet (4.1) shows coming soon', async () => {
    await show('/me/courses/pb/pb-3-4?part=practise');
    await wait(() => host.textContent.includes('3.4.10'), 'the practice tasks of 3.4');
    expect(host.textContent).not.toMatch(/coming soon/i);
    await show('/me/courses/pb/pb-4-1?part=practise');
    await wait(() => /coming soon/i.test(host.textContent), 'coming soon');
  });

  it('the course kit has no quick check, names its practice Practice tasks and carries the dataset', async () => {
    const { kitOf } = await import('../../../../lib/dsacourse/kits');
    const kit = kitOf('pb');
    expect(kit.id).toBe('pb');
    expect(kit.kind).toBe('pb');
    expect(kit.quickCheckId).toBeNull();
    expect(kit.skipChapter).toBeNull();
    expect(kit.listName).toBe('Practice tasks');
    expect(kit.downloads.map((d) => d.href)).toEqual(['/downloads/pb/Sales.csv', '/downloads/pb/Products.csv', '/downloads/pb/Stores.csv', '/downloads/pb/Dates.csv']);
    expect(checks).toEqual([]);
  });
});
