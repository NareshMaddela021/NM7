// @vitest-environment happy-dom
// nm7 Courses pages, rendered: the Courses page (SQL card with Continue, the later courses locked), the course page
// (chapters, the lesson ticks, the quiz and certificate rows waiting for K2) and the lesson page's Watch rules on a
// real lesson (step label, only reached chips clickable, Guess blocks Next until answered and says right or wrong,
// Back, Start again, the recap and the Try it part once Watch is done). Reduced motion is on, so every step shows its
// end state at once (the same steps, no movement) and no timers run.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
vi.mock('./TryIt', () => ({ default: ({ lesson }) => <div data-testid="tryit-mock">{lesson.tryIt.task}</div> }));
vi.mock('./Practise', () => ({ default: ({ lesson }) => <div data-testid="practise-mock">{lesson.practice.join(',')}</div> }));
vi.mock('../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));

const { default: CoursesHome } = await import('./CoursesHome');
const { default: CoursePage } = await import('./CoursePage');
const { default: LessonPage } = await import('./LessonPage');
const { default: lesson11 } = await import('../../../content/courses/sql/lessons/sql-1-1.json');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
// Wait for the page to be ready by its own state (a lesson loads through a dynamic import), never for a fixed number of
// ticks: under a loaded full run a fixed count can end before the import resolves.
// Each round is its own act(), so React renders what the import resolved before the next look.
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};
const show = async (path, sel = '[data-testid="cx-label"], [role="alert"], [data-testid^="cx-card-"], [data-testid="cx-cert"]') => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/courses" element={<CoursesHome />} />
          <Route path="/me/courses/:course" element={<CoursePage />} />
          <Route path="/me/courses/:course/:lesson" element={<LessonPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};

beforeEach(() => {
  progress.done = {};
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Courses page', () => {
  it('shows SQL with Start on lesson 1, and the later courses locked', async () => {
    await show('/me/courses');
    expect(q('cx-card-sql').textContent).toContain('SQL');
    expect(q('cx-continue').getAttribute('href')).toBe('/me/courses/sql/sql-1-1');
    expect(q('cx-card-dsa').querySelector('a')).toBeNull();
  });
  it('Continue points at the first lesson not done', async () => {
    progress.done = { 'sql-1-1': { at: 'x' }, 'sql-1-2': { at: 'x' } };
    await show('/me/courses');
    expect(q('cx-continue').getAttribute('href')).toBe('/me/courses/sql/sql-1-3');
    expect(q('cx-card-sql').textContent).toContain('2 of 60');
  });
});

describe('Course page', () => {
  it('lists chapters with their lessons, the quiz row and the certificate row', async () => {
    progress.done = { 'sql-3-3': { at: 'x' } };
    await show('/me/courses/sql');
    expect(q('cx-ch-3-count').textContent).toBe('1 of 7');
    expect(q('cx-lesson-sql-3-3')).toBeTruthy();
    expect(q('cx-quiz-1')).toBeTruthy();
    expect(q('cx-cert')).toBeTruthy();
  });
});

describe('Lesson page: Watch', () => {
  it('LEFT JOIN: labels, chips, the Guess blocking Next, right or wrong, Back, Start again, recap', async () => {
    await show('/me/courses/sql/sql-3-3');
    expect(host.querySelector('h1').textContent).toBe('LEFT JOIN');
    expect(q('cx-label').textContent).toBe('Concept');
    expect(q('cx-chip-1').disabled).toBe(true); // the step on screen
    expect(q('cx-chip-2').disabled).toBe(true); // not reached yet
    expect(q('cx-back').disabled).toBe(true);
    expect(q('cx-part-try').disabled).toBe(true);
    expect(host.querySelectorAll('.cx-tbl, [data-testid="cx-scene"] [role="table"]').length).toBeGreaterThan(0);

    await click('cx-next');
    await click('cx-next');
    expect(q('cx-label').textContent).toBe('Your guess');
    expect(q('cx-next').disabled).toBe(true);
    expect(q('cx-wait')).toBeTruthy();
    expect(q('cx-chip-1').disabled).toBe(false);
    expect(q('cx-chip-4').disabled).toBe(true);

    await click('cx-opt-0'); // wrong: Ravi gets 1 row
    expect(q('cx-feedback').textContent).toMatch(/^Not quite/);
    expect(q('cx-opt-1').getAttribute('data-state')).toBe('right');
    expect(q('cx-next').disabled).toBe(false);

    await click('cx-chip-1');
    expect(q('cx-label').textContent).toBe('Concept');
    await click('cx-chip-3');
    expect(q('cx-feedback')).toBeTruthy(); // the first answer stays
    await click('cx-next');
    await click('cx-next');
    await click('cx-next');
    expect(q('cx-label').textContent).toBe('Trap');
    expect(q('cx-next').disabled).toBe(true);
    expect(q('cx-recap')).toBeTruthy();
    expect(q('cx-count').textContent).toBe('0 rows'); // = NULL: nothing comes back
    expect(q('cx-part-try').disabled).toBe(false);

    await click('cx-to-try');
    expect(q('tryit-mock').textContent).toContain('have not submitted');

    await click('cx-part-watch');
    await click('cx-restart');
    expect(q('cx-label').textContent).toBe('Concept');
    expect(q('cx-chip-6').disabled).toBe(false); // reached steps stay reachable
  });

  it('lesson 1: the right answer says so', async () => {
    await show('/me/courses/sql/sql-1-1');
    const at = lesson11.steps.findIndex((s) => s.guess);
    for (let i = 0; i < at; i += 1) await click('cx-next');
    expect(q('cx-label').textContent).toBe('Your guess');
    expect(host.querySelectorAll('.cx-option').length).toBeGreaterThan(1);
    await click(`cx-opt-${lesson11.steps[at].guess.answer}`);
    expect(q('cx-feedback').textContent).toMatch(/^Right/);
  });

  it('an unknown lesson says it is not here yet', async () => {
    await show('/me/courses/sql/sql-9-9');
    expect(host.textContent).toContain("isn't here yet");
  });
});
