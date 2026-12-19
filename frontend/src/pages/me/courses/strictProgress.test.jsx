// @vitest-environment happy-dom
// SCF-3: the SQL course counts a lesson as finished only when every part is really done. The server works that out
// (backend app/lessons/finished.py) and sends it as GET /api/me/lessons `done`; the Courses list progress bar and its
// Continue, and Home's Continue your course card with its Next lesson, count from `done` only, never from the parts
// a lesson has started (`steps`). Fake data only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const reply = { current: null };
vi.mock('../../../services/http', () => ({
  LIVE: true,
  http: vi.fn(async (path) => (path === '/api/me/lessons' ? reply.current : { hidden: [], text: {} })),
}));
vi.mock('../MeLayout', () => ({ MeHead: ({ title }) => <header><h1>{title}</h1></header> }));

const { default: CoursesHome } = await import('./CoursesHome');
const { default: ContinueCourse } = await import('./LessonLinks');
const { courseById } = await import('../../../lib/lessons');
const { resetOverrides } = await import('../../../lib/lessons/store');

const SQL = courseById('sql');
const [L1, L2, L3] = SQL.lessons;
const PARTS = ['understand', 'watch', 'cheatsheet', 'quiz', 'practise', 'assignment'];

let host; let root;
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); resetOverrides(); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

const show = async (el, sel) => {
  await act(async () => { root.render(<MemoryRouter>{el}</MemoryRouter>); });
  for (let i = 0; i < 400 && !host.querySelector(sel); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};

// lesson 1 really finished; lessons 2 and 3 have some parts done (an old record no longer counts: not in done)
const strict = () => ({ done: { [L1.id]: 1700000000000 }, steps: { [L1.id]: PARTS, [L2.id]: ['understand', 'cheatsheet'], [L3.id]: ['quiz', 'practise'] }, quizzes: {}, certificates: {} });

describe('the counts follow the server\'s strict done', () => {
  it('Courses list: 1 lesson done and Continue opens lesson 2', async () => {
    reply.current = strict();
    await show(<CoursesHome />, '[data-testid="cx-continue"]');
    const card = host.querySelector('[data-testid="cx-card-sql"]');
    expect(card.querySelector('[role="progressbar"]').getAttribute('aria-valuenow')).toBe('1');
    expect(card.querySelector('[data-testid="cx-continue"]').getAttribute('href')).toBe(`/me/courses/sql/${L2.id}`);
  });
  it('Home: Continue your course says 1 of the lessons, Next lesson 2', async () => {
    reply.current = strict();
    await show(<ContinueCourse />, '[data-testid="home-course"]');
    const card = host.querySelector('[data-testid="home-course"]');
    expect(card.textContent).toContain(`1 of ${SQL.total} lessons done. Next: ${L2.title}.`);
    expect(card.querySelector('[data-testid="home-course-go"]').getAttribute('href')).toContain(L2.id);
  });
  it('Home: parts started but no lesson really finished is still Start the SQL course', async () => {
    reply.current = { ...strict(), done: {} };
    await show(<ContinueCourse />, '[data-testid="home-course-start"]');
    expect(host.querySelector('[data-testid="home-course"]')).toBeNull();
  });
});
