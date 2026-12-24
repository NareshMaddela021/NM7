// @vitest-environment happy-dom
// The AI product management course in the course mode (/me/courses/pm/...), on the DSA course's screens like the
// Prompt engineering course (PeCourseMode.test.jsx): Start here with its two videos and no quick check (no "No coding
// before?" note, nothing to skip), Chapters 1 to 9 with Practice tasks and no Grand Assignment; every lesson is
// written, so none shows "coming soon".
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
        <Routes><Route path="/me/courses/pm/*" element={<CourseMode courseId="pm" />} /></Routes>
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

describe('the AI product management course in the course mode', () => {
  it('the sidebar: Start here with two videos and no quick check, Chapters 1 to 9, no grand assignments', async () => {
    await show('/me/courses/pm/start/pm-start-what', 'cm-start-points');
    expect(q('cm-side-start')).toBeNull(); // no "No coding before? Start with Chapter 0." note
    expect(q('cm-start-check')).toBeNull();
    const text = host.textContent;
    expect(text).not.toContain('No coding before?');
    expect(text).not.toContain('Quick check');
    expect(text).toContain('What an AI product manager does');
    expect(text).toContain('AI PM and a normal PM');
    expect(text).toContain('Chapter 1 · AI basics for managers');
    expect(text).toContain('Chapter 3 · Designing the AI feature');
    expect(text).toContain('Chapter 9 · Capstone');
    expect(text).not.toContain('Chapter 0');
    expect(text).not.toContain('Chapter 10');
    expect(text).not.toContain('Grand Assignment');
    expect(text).not.toContain('Prompt engineering');
  });

  it('AI PM and a normal PM: what changes with AI, the six steps and how a practice task works', async () => {
    await show('/me/courses/pm/start/pm-start-how', 'cm-start-reading');
    expect(host.textContent).toContain('What is different with AI');
    expect(host.textContent).toContain('Every lesson has 6 steps');
    expect(host.textContent).toContain('How a practice task works');
    expect(host.textContent).toContain('4 easy, 4 medium and 2 hard');
    expect(host.textContent).not.toContain('Take the quick check');
  });

  it('the last lesson (9.2) is written: its Practise is named Practice tasks and lists its tasks', async () => {
    await show('/me/courses/pm/pm-9-2?part=practise');
    await wait(() => host.textContent.includes('Ask before you answer: clarifying questions'), 'the practice tasks');
    expect(host.textContent).toContain('Practice tasks');
    expect(host.textContent).toContain('9.2.10');
    expect(host.textContent).not.toContain('Prompt challenges');
    expect(host.textContent).not.toMatch(/coming soon/i);
  });

  it('a written lesson (3.2): its Practise lists the 10 practice tasks', async () => {
    await show('/me/courses/pm/pm-3-2?part=practise');
    await wait(() => host.textContent.includes('Not sure message: bank chatbot'), 'the practice tasks');
    expect(host.textContent).toContain('Decide what officers check: crop app');
    expect(host.textContent).toContain('3.2.10');
    expect(host.textContent).not.toMatch(/coming soon/i);
  });

  it('the course kit has no quick check and names its practice Practice tasks', async () => {
    const { kitOf } = await import('../../../../lib/dsacourse/kits');
    const kit = kitOf('pm');
    expect(kit.id).toBe('pm');
    expect(kit.kind).toBe('pm');
    expect(kit.quickCheckId).toBeNull();
    expect(kit.skipChapter).toBeNull();
    expect(kit.listName).toBe('Practice tasks');
    expect(checks).toEqual([]);
  });
});
