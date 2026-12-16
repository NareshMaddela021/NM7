// @vitest-environment happy-dom
// nm7 Courses, DSA visually: a real DSA lesson on the same lesson page as SQL. The header, the step bar (Step through,
// Try it with "1 small function", Practise) and the right column with "x of 83 lessons"; Step through plays the
// recorded snapshots on the DSA scene with the code panel in the student's coding language, the tracker and the race
// bar; the Guess step blocks Next until answered and is checked against the recording; the cost step shows Where it's
// used; the Common mistake step marks the buggy line. Try it (stubbed here) opens Practise, which lists the 3 Coding practice
// problems with Solve opening the normal coding problem page, and the lesson completes once one of them is solved.
// Reduced motion is on, so every step shows its end state at once and no timers run.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { DEFAULTS, writePrefs } from '../../../lib/practicePrefs';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
const coding = { solved: [] };
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => coding }));
vi.mock('./CodeTryIt', () => ({ default: ({ lesson, onSolved }) => <div data-testid="codetry-mock">{lesson.tryIt.fn}<button type="button" data-testid="codetry-right" onClick={() => onSolved(0)}>right</button></div> }));
vi.mock('../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));

const { default: LessonPage } = await import('./LessonPage');
const { default: CoursePage } = await import('./CoursePage');
const { default: lesson } = await import('../../../content/courses/dsa/lessons/dsa-1-1.json');
const store = await import('../../../lib/lessons/store');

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
          <Route path="/me/courses/:course" element={<CoursePage />} />
          <Route path="/me/courses/:course/:lesson" element={<LessonPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};
const marks = (id, m) => localStorage.setItem('nm7-lesson-steps-v1', JSON.stringify({ [id]: m }));
const tracker = () => Object.fromEntries([...q('dx-tracker').querySelectorAll('.dx-var')].map((d) => [d.querySelector('dt').textContent, d.querySelector('dd').textContent]));

beforeEach(() => {
  progress.done = {};
  coding.solved = [];
  store.finishLesson.mockClear();
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the DSA course page', () => {
  it('lists the 16 chapters: every chapter open, every chapter quiz open', async () => {
    progress.done = { 'dsa-2-3': { at: 'x' } };
    await show('/me/courses/dsa', '[data-testid="cx-ch-1"]');
    expect(host.querySelectorAll('.cx-chapter')).toHaveLength(16);
    expect(q('cx-ch-2-count').textContent).toBe('1 of 6');
    expect(q('cx-continue').getAttribute('href')).toBe('/me/courses/dsa/dsa-1-1');
    expect(q('cx-lesson-dsa-5-3').getAttribute('href')).toBe('/me/courses/dsa/dsa-5-3');
    expect(q('cx-lesson-dsa-11-7').getAttribute('href')).toBe('/me/courses/dsa/dsa-11-7'); // D2: chapters 6 to 11
    expect(q('cx-lesson-dsa-12-1').getAttribute('href')).toBe('/me/courses/dsa/dsa-12-1'); // D3: chapters 12 to 16
    expect(q('cx-quiz-1').tagName).toBe('BUTTON'); // the 16 chapter quizzes: D3
  });
});

describe('a DSA lesson on the lesson page', () => {
  it('the same layout: crumbs, step bar, x of 83 lessons, key points', async () => {
    progress.done = { 'dsa-1-2': { at: 'x' } };
    await show('/me/courses/dsa/dsa-1-1');
    expect(host.querySelector('h1').textContent).toBe('What an algorithm is');
    expect([...q('cx-crumbs').querySelectorAll('li')].map((li) => li.textContent)).toEqual(['Courses', 'DSA, visually', 'Chapter 1', 'Lesson 1 of 5']);
    expect(q('cx-part-understand').textContent).toBe('2Understandstep through');
    expect(q('cx-part-practise').textContent).toBe('5PractiseTry it and problems');
    expect(q('cx-part-watch').textContent).toBe('1WatchNo video');
    expect(q('cx-course-done').textContent).toBe('1 of 83 lessons');
    expect([...q('cx-keypoints').querySelectorAll('li')].map((li) => li.textContent)).toEqual(lesson.keyPoints);
    expect(q('cx-scene').dataset.scene).toBe('dsa');
  });

  it('Step through: my coding language, the tracker, the Guess, Where it is used and the Common mistake', async () => {
    writePrefs({ ...DEFAULTS, lang: 'java' });
    await show('/me/courses/dsa/dsa-1-1');
    expect(q('dx-lang').value).toBe('java');
    expect(q('dx-hl').textContent.trim()).toBe('long findFirst(long[] a, long target) {');
    await act(async () => { const sel = q('dx-lang'); sel.value = 'plain'; sel.dispatchEvent(new Event('change', { bubbles: true })); });
    expect(q('dx-lang').value).toBe('plain');
    expect(q('dx-hl').textContent.trim()).toBe('Start at the first box (index 0)');
    await click('cx-next');
    expect(tracker()).toEqual({ i: '3', 'a[i]': '23', target: '61' });
    await click('cx-next');
    expect(q('cx-label').textContent).toBe('Your guess');
    expect(q('cx-next').disabled).toBe(true);
    expect(q('cx-wait')).toBeTruthy();
    await click('cx-opt-0');
    expect(q('cx-feedback').textContent).toContain(lesson.steps[2].guess.right);
    expect(tracker().answer).toBe('4'); // the answer plays on after the guess
    expect(q('cx-next').disabled).toBe(false);
    await click('cx-next');
    await click('cx-next');
    expect([...q('dx-where').querySelectorAll('li')].map((li) => li.textContent)).toEqual(lesson.steps[4].where);
    expect(q('dx-race-mine').textContent).toBe('10,00,000');
    await click('cx-next');
    expect(q('cx-label').textContent).toBe('Common mistake');
    expect(q('dx-bugnote')).toBeTruthy();
    expect(host.querySelector('[data-bug]').textContent.trim()).toBe('Yes: write down i but keep going');
    expect(q('dx-where')).toBeNull();
  });

  it('Practise: Try it, then 3 Coding practice problems; one solved completes the lesson', async () => {
    marks('dsa-1-1', { watched: true });
    await show('/me/courses/dsa/dsa-1-1', '[data-testid="codetry-mock"]'); // it opens on Practise, the first step not done
    expect(q('codetry-mock').textContent).toContain('find_first');
    expect(q('ls-practise-sub').textContent).toBe('Try it: 1 small function. Practise: 3 nm7 problems.');
    await click('codetry-right');
    await ready('[data-testid^="cx-solve-"]');
    expect(lesson.practice.map((id) => q(`cx-solve-${id}`).getAttribute('href'))).toEqual(lesson.practice.map((id) => `/me/practice/coding/${id}`));
    expect(q(`cx-problem-${lesson.practice[0]}`).textContent).toContain('Find the first position');
    expect(store.finishLesson).not.toHaveBeenCalled();
  });

  it('back from a solved Coding practice problem: the lesson completes with +5 points', async () => {
    marks('dsa-1-1', { watched: true, tried: true, tries: 1 });
    coding.solved = [lesson.practice[2]];
    await show('/me/courses/dsa/dsa-1-1', '[data-testid="cx-complete"]');
    expect(store.finishLesson).toHaveBeenCalledWith('dsa-1-1', 1);
    expect(q('cx-complete-points').textContent).toBe('+5 points');
    expect(q('cx-next-lesson').getAttribute('href')).toBe('/me/courses/dsa/dsa-1-2');
  });
});
