// @vitest-environment happy-dom
// nm7 Courses for colleges (PR L4), week-by-week chapter unlock on the student's pages: a chapter the college opens
// later says "Chapter N opens on <date>" on the course page and its lessons are not links; a lesson already finished
// stays open (a lock never takes progress away); the lesson page of a locked lesson shows the lock note instead of
// the lesson, and the lesson itself once it is done or when nothing is locked. Fake data only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, reload: vi.fn() };
const mine = { locks: {} };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
vi.mock('../../../lib/lessons/locks', async () => {
  const real = await vi.importActual('../../../lib/lessons/locks');
  return { ...real, useCourseLocks: () => mine.locks, loadMyCourses: async () => ({ courses: [], locks: mine.locks }) };
});
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => ({ solved: [] }) }));
vi.mock('./TryIt', () => ({ default: () => <div data-testid="tryit-mock" /> }));
vi.mock('./practise/InCoursePractise', () => ({ default: () => <div data-testid="practise-mock" /> }));
vi.mock('../MeLayout', () => ({ MeHead: ({ title }) => <header><h1>{title}</h1></header> }));

const { default: CoursePage } = await import('./CoursePage');
const { default: LessonPage } = await import('./LessonPage');
const { lockedOn, chapterOpensOn } = await vi.importActual('../../../lib/lessons/locks');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};
const show = async (path, sel) => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/courses/:course" element={<CoursePage />} />
          <Route path="/me/courses/:course/:lesson" element={<LessonPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};
const DAY = '2027-01-18';

beforeEach(() => {
  progress.done = {};
  mine.locks = { sql: { 3: DAY, 4: '2027-01-25' } };
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the lock rules', () => {
  it('a lesson already done is never locked; other lessons of a locked chapter are', () => {
    const locks = { sql: { 3: DAY } };
    expect(chapterOpensOn(locks, 'sql', 3)).toBe(DAY);
    expect(chapterOpensOn(locks, 'sql', 2)).toBe('');
    expect(chapterOpensOn(null, 'sql', 3)).toBe('');
    expect(lockedOn(locks, 'sql', 3, 'sql-3-2', {})).toBe(DAY);
    expect(lockedOn(locks, 'sql', 3, 'sql-3-2', { 'sql-3-2': 1 })).toBe('');
    expect(lockedOn(locks, 'dsa', 3, 'dsa-3-2', {})).toBe('');
  });
});

describe('the course page', () => {
  it('says when a locked chapter opens and keeps finished lessons open', async () => {
    progress.done = { 'sql-3-1': { at: 'x' } };
    await show('/me/courses/sql', '[data-testid="cx-cert"]');
    expect(q('cx-ch-3-opens').textContent).toBe('Chapter 3 opens on 18 Jan');
    expect(q('cx-ch-4-opens').textContent).toBe('Chapter 4 opens on 25 Jan');
    expect(q('cx-ch-2-opens')).toBeNull();
    expect(q('cx-lesson-sql-3-1').tagName).toBe('A'); // done before the lock: still open
    expect(q('cx-locked-sql-3-2')).toBeTruthy();
    expect(q('cx-lesson-sql-3-2')).toBeNull();
    expect(q('cx-lesson-sql-2-1').tagName).toBe('A');
    expect(q('cx-ch-3-count').textContent).toBe('1 of 7'); // progress still counted
  });
  it('shows nothing locked to a student outside the assignment', async () => {
    mine.locks = {};
    await show('/me/courses/sql', '[data-testid="cx-cert"]');
    expect(host.querySelector('[data-testid^="cx-locked-"]')).toBeNull();
    expect(host.querySelector('.cc-lock')).toBeNull();
  });
});

describe('the lesson page', () => {
  it('a locked lesson shows the lock note and a way back', async () => {
    await show('/me/courses/sql/sql-3-3', '[data-testid="cx-chapter-locked"], [data-testid="cx-crumbs"]');
    expect(q('cx-chapter-locked').textContent).toContain('Chapter 3 opens on 18 Jan');
    expect(q('cx-locked-back').getAttribute('href')).toBe('/me/courses/sql');
    expect(q('cx-crumbs')).toBeNull();
  });
  it('a lesson already done opens as usual', async () => {
    progress.done = { 'sql-3-3': { at: 'x' } };
    await show('/me/courses/sql/sql-3-3', '[data-testid="cx-chapter-locked"], [data-testid="cx-crumbs"]');
    expect(q('cx-chapter-locked')).toBeNull();
    expect(q('cx-crumbs')).toBeTruthy();
  });
  it('an open chapter opens as usual', async () => {
    await show('/me/courses/sql/sql-1-1', '[data-testid="cx-chapter-locked"], [data-testid="cx-crumbs"]');
    expect(q('cx-chapter-locked')).toBeNull();
  });
});

describe('the words', () => {
  it('opensText says the same as the college strings', async () => {
    const { opensText } = await import('../../../lib/lessons/locks');
    const { ct, ccDate } = await import('../../org/collegeCourseStrings');
    expect(opensText(3, '2027-01-04')).toBe(ct()('cc.locked', { n: 3, date: ccDate('2027-01-04') }));
  });
});
