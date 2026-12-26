// @vitest-environment happy-dom
// nm7 Courses, Aptitude visually: the reference lesson (Chapter 4, lesson 1: Time and work, two people, one wall) on
// the same lesson page as SQL and DSA. The header with New words and Chapter 4 counted from 0; Step through's 8 steps
// with the wall and its badges, the Work done tracker, the Guess (4.5 / 9 / 2 / 3, answer 2) that blocks Next, the
// Shortcut vs long way panel, the Common mistake step and Where it's used; Try it with the clock, the averaged-days and
// added-days feedback, the shortcut working after 6, and Practise opening with 3 Placement aptitude questions linked to
// the topic page; the lesson completes once one of them is answered right. Courses page card. Reduced motion is on, so every
// step shows its end state at once.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
vi.mock('../../../../lib/codingStore', () => ({ useCoding: () => ({ solved: [] }) }));
const apt = { solved: [] };
vi.mock('./useAptSolved', () => ({ default: (ids) => (ids ? apt.solved : []) }));
vi.mock('../../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));

const { default: LessonPage } = await import('../LessonPage');
const { default: CoursesHome } = await import('../CoursesHome');
const { default: lesson } = await import('../../../../content/courses/aptitude/lessons/aptitude-4-1.json');
const store = await import('../../../../lib/lessons/store');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
/** Waits until the course's own pieces (scene, Try it, Practise: loaded per course) have arrived. */
const settle = async () => {
  for (let i = 0; i < 2000 && host.querySelector('.cx-wait-part'); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
};
const click = async (id) => { await act(async () => { q(id).click(); }); await settle(); };
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
  await settle();
};
const show = async (path, sel = '[data-testid="cx-label"], [role="alert"]') => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/courses" element={<CoursesHome />} />
          <Route path="/me/courses/:course/:lesson" element={<LessonPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};
const type = async (id, value) => {
  await act(async () => {
    const el = q(id);
    Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set.call(el, value);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  });
};
const marks = (id, m) => localStorage.setItem('nm7-lesson-steps-v1', JSON.stringify({ [id]: m }));
const tracker = () => Object.fromEntries([...q('ax-tracker').querySelectorAll('.ax-var')].map((d) => [d.querySelector('dt').textContent, d.querySelector('dd').textContent]));
const PATH = '/me/courses/aptitude/aptitude-4-1';

beforeEach(() => {
  progress.done = {};
  apt.solved = [];
  store.finishLesson.mockClear();
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Courses page', () => {
  it('has the Aptitude, visually card with Start', async () => {
    await show('/me/courses', '[data-testid="cx-card-aptitude"]');
    const card = q('cx-card-aptitude');
    expect(card.textContent).toContain('Aptitude, visually');
    expect(card.textContent).toContain('0 of 120'); // PR APT-L: the long-format course
    const start = card.querySelector('[data-testid="cx-continue"]');
    expect(start.textContent).toContain('Start');
    expect(start.getAttribute('href')).toMatch(/^\/me\/courses\/aptitude\/aptitude-n?\d+-\d+$/);
  });
});

describe('the reference lesson', () => {
  it('header: crumbs with Chapter 4, New words, the step bar', async () => {
    await show(PATH);
    expect(host.querySelector('h1').textContent).toBe('Two people, one wall'); // PR APT-L: its title as 7.1
    expect([...q('cx-crumbs').querySelectorAll('li')].map((li) => li.textContent)).toEqual(['Courses', 'Aptitude, visually', 'Chapter 7', 'Lesson 1 of 4']);
    expect([...q('ax-newwords').querySelectorAll('dt')].map((d) => d.textContent)).toEqual(['Rate', 'Units of work', 'Total work']);
    await ready('[data-testid="ls-playlist"] [aria-current="step"]');
    expect(q('cx-part-practise').textContent).toBe('Practice15 min');
    expect(q('cx-course-done').textContent).toBe('0 of 120 lessons');
  });

  it('Step through: 8 steps, badges, tracker, the Guess, the Shortcut panel, the Common mistake and Where it is used', async () => {
    await show(PATH);
    expect(host.querySelectorAll('.cx-chip')).toHaveLength(8);
    expect(q('ax-badge-Ravi').textContent).toContain('Ravi: 1 strip a day');
    expect(tracker()).toMatchObject({ Day: '6', 'Work done': '6 of 6 units' });
    await click('cx-next');
    expect(q('ax-badge-Asha').textContent).toContain('Asha: 2 strips a day');
    expect(tracker()).toMatchObject({ Day: '3', 'Work done': '6 of 6 units' });
    await click('cx-next');
    expect(q('cx-label').textContent).toBe('Your guess');
    expect([0, 1, 2, 3].map((k) => q(`cx-opt-${k}`).textContent)).toEqual(['4.5 days', '9 days', '2 days', '3 days']);
    expect(q('cx-next').disabled).toBe(true);
    await click('cx-opt-2');
    expect(q('cx-feedback').textContent).toContain('Right');
    expect(tracker()).toMatchObject({ Day: '2', 'Work done': '6 of 6 units', 'Finished in': '2 days' });
    await click('cx-next');
    expect(q('ax-shortcut').textContent).toContain('LCM(6, 3) = 6 units of work');
    expect(q('ax-same').textContent).toBe('Same answer both ways: 2 days');
    await click('cx-next');
    await click('cx-next');
    expect(q('ax-shortcut').textContent).toContain('1/6 + 1/3 = 1/2 of the job');
    await click('cx-next');
    expect(q('cx-label').textContent).toBe('Common mistake');
    expect(q('ax-trap').textContent).toContain('4.5 days');
    await click('cx-next');
    expect([...q('dx-where').querySelectorAll('li')].map((li) => li.textContent)).toEqual(lesson.steps[7].where);
    expect(q('ax-trap')).toBeNull();
    expect(q('cx-recap')).toBeTruthy();
  });

  it('Practise starts with Try it: the clock, averaged and added days get their own feedback, 6 shows the working', async () => {
    marks('aptitude-4-1', { watched: true });
    await show(PATH, '[data-testid="ax-question"]'); // it opens on Practise, the first step not done
    expect(q('ls-practise-sub').textContent).toContain('Try it: 1 timed question.');
    expect(q('ax-question').textContent).toContain('A can build a wall in 10 days');
    expect(q('ax-clock').textContent).toBe('0:00 of 0:45');
    await type('ax-input', '12.5');
    await click('ax-check');
    expect(q('ax-feedback').textContent).toContain('12.5 is the average of 10 and 15');
    await type('ax-input', '25');
    await click('ax-check');
    expect(q('ax-feedback').textContent).toContain('25 adds the days');
    await type('ax-input', '7');
    await click('ax-check');
    expect(q('ax-feedback').textContent).toContain(lesson.tryIt.hint);
    await type('ax-input', '6 days');
    await click('ax-check');
    expect(q('ax-right').textContent).toContain('6 days');
    expect([...q('ax-working').querySelectorAll('li')].map((li) => li.textContent)).toEqual([
      'LCM(10, 15) = 30 units of work', 'A 30 / 10 = 3 a day, B 30 / 15 = 2 a day', 'Together 3 + 2 = 5 a day: 30 / 5 = 6 days',
    ]);
    expect(q('ax-clock')).toBeNull();
    // PR L7: the 3 questions as tabs, answered right here (never a link to Practice)
    await ready('[data-testid="ip-solve-1"] [data-testid="ip1-opt-0"]');
    expect(q('ip-solve-1').textContent).toContain('Ravi can whitewash a classroom');
    expect([1, 2, 3].map((n) => q(`ip-tab-${n}`).textContent)).toEqual(['Problem 1', 'Problem 2', 'Problem 3']);
    expect(host.querySelector('a[href^="/me/practice"]')).toBeNull();
    expect(store.finishLesson).not.toHaveBeenCalled();
  });

  it('back from a question answered right: the lesson completes with +5 points', async () => {
    marks('aptitude-4-1', { watched: true, tried: true, tries: 2 });
    apt.solved = [...lesson.practice]; // PR L7: every question answered right
    await show(PATH, '[data-testid="cx-complete"]');
    expect(store.finishLesson).toHaveBeenCalledWith('aptitude-4-1', 2);
    expect(q('cx-complete-points').textContent).toBe('+5 points');
  });
});
