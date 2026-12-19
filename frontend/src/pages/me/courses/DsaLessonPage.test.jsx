// @vitest-environment happy-dom
// nm7 Courses, DSA visually: a real DSA lesson on the same lesson page as SQL. The header, the step bar (Step through,
// Try it with "1 small function", Practise) and the right column with "x of 83 lessons"; Step through plays the
// recorded snapshots on the DSA scene with the code panel in the student's coding language, the tracker and the race
// bar; the Guess step blocks Next until answered and is checked against the recording; the cost step shows Where it's
// used; the Common mistake step marks the buggy line. Try it (stubbed here) opens Coding practice, which shows the 3
// Coding practice problems as Problem 1/2/3 tabs solved right there in the coding workspace (PR L7: never a link to
// Practice), and the lesson completes once every one of them is solved.
// Reduced motion is on, so every step shows its end state at once and no timers run.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { DEFAULTS, writePrefs } from '../../../lib/practicePrefs';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
const coding = { solved: [] };
const problemStore = { saved: { codes: {}, notes: '', submissions: [], solved: false }, setCode() {}, setNotes() {}, passed: vi.fn(), submitted: vi.fn(), sawSolution() {}, saving: false, error: '' };
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => coding, useProblem: () => problemStore }));
vi.mock('./CodeTryIt', () => ({ default: ({ lesson, onSolved }) => <div data-testid="codetry-mock">{lesson.tryIt.fn}<button type="button" data-testid="codetry-right" onClick={() => onSolved(0)}>right</button></div> }));
vi.mock('../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));

const { default: LessonPage } = await import('./LessonPage');
const { default: CoursePage } = await import('./CoursePage');
const { default: lesson } = await import('../../../content/courses/dsa/lessons/dsa-1-1.json');
const CONTENT = join(process.cwd(), 'src/content');
const readJson = (p) => JSON.parse(readFileSync(join(CONTENT, p), 'utf8'));
const DSA_CHAPTERS = readJson('courses/dsa/course.json').chapters;
const DSA_ORDER = DSA_CHAPTERS.flatMap((ch) => ch.lessons.map((l) => l.id));
// The first DSA lesson still on the old Coding practice (Try it and 3 problems): the beginner lessons move to course mode chapter by chapter.
const OLD_ID = DSA_ORDER.find((id) => !existsSync(join(CONTENT, `dsacourse/lessons/${id}.json`)) && existsSync(join(CONTENT, `courses/dsa/lessons/${id}.json`)) && readJson(`courses/dsa/lessons/${id}.json`).tryIt);
// (none once every chapter is written: then every lesson is in course mode, checked below)
const old = OLD_ID && readJson(`courses/dsa/lessons/${OLD_ID}.json`);
const oldFirst = old && readJson(`coding/problems/${old.practice[0].replace(/-[a-z]+\d+$/, '')}.json`).find((p) => p.id === old.practice[0]);
const itOld = OLD_ID ? it : it.skip;
const NO_QUIZ = DSA_CHAPTERS.findIndex((ch) => !ch.quiz) + 1; // a chapter whose quiz is not written yet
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
  it('lists the 20 chapters (PLAN DSA-BEGINNER): every chapter open', async () => {
    progress.done = { 'dsa-2-3': { at: 'x' } };
    await show('/me/courses/dsa', '[data-testid="cx-ch-1"]');
    expect(host.querySelectorAll('.cx-chapter')).toHaveLength(20);
    expect(q('cx-ch-3-count').textContent).toBe('1 of 7'); // dsa-2-3 is now 3.5 Reverse in place
    expect(q('cx-continue').getAttribute('href')).toBe('/me/courses/dsa/dsa-b1-1');
    expect(q('cx-lesson-dsa-5-3').getAttribute('href')).toBe('/me/courses/dsa/dsa-5-3');
    expect(q('cx-lesson-dsa-11-7').getAttribute('href')).toBe('/me/courses/dsa/dsa-11-7'); // D2: chapters 6 to 11
    expect(q('cx-lesson-dsa-12-1').getAttribute('href')).toBe('/me/courses/dsa/dsa-12-1'); // D3: chapters 12 to 16
    if (NO_QUIZ) expect(q(`cx-quiz-${NO_QUIZ}`).tagName).toBe('SPAN'); // a chapter quiz opens once its file is written
    DSA_CHAPTERS.forEach((ch, i) => { if (ch.quiz) expect(q(`cx-quiz-${i + 1}`).tagName, ch.id).toBe('BUTTON'); });
    expect(q('cx-quiz-1').tagName).toBe('BUTTON'); // chapter 1 has its quiz
  });
});

describe('a DSA lesson on the lesson page', () => {
  it('the same layout: crumbs, step bar, x of 109 lessons, key points', async () => {
    progress.done = { 'dsa-1-2': { at: 'x' } };
    await show('/me/courses/dsa/dsa-1-1');
    expect(host.querySelector('h1').textContent).toBe('What an algorithm is');
    expect([...q('cx-crumbs').querySelectorAll('li')].map((li) => li.textContent)).toEqual(['Courses', 'DSA, visually', 'Chapter 2', 'Lesson 1 of 5']);
    await ready('[data-testid="ls-playlist"] [aria-current="step"]');
    expect(q('cx-part-understand').textContent).toBe('Step-through5 min');
    expect(q('cx-part-practise').textContent).toBe('Coding practice15 min');
    expect(q('cx-part-watch')).toBeNull(); // no video: no Video row
    expect(q('cx-course-done').textContent).toBe('1 of 109 lessons');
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

  it('every lesson is on the old Coding practice (tested next) or has its course mode lesson file', () => {
    const files = DSA_ORDER.filter((id) => existsSync(join(CONTENT, `courses/dsa/lessons/${id}.json`)));
    const course = files.filter((id) => existsSync(join(CONTENT, `dsacourse/lessons/${id}.json`)));
    if (!OLD_ID) expect(course).toEqual(DSA_ORDER); // every chapter written: all 109 in course mode
    else expect(course.length).toBeLessThan(files.length);
  });

  itOld('Coding practice: Try it, then the 3 problems as tabs, solved in the coding workspace inside the lesson', async () => {
    marks(OLD_ID, { watched: true });
    await show(`/me/courses/dsa/${OLD_ID}`, '[data-testid="codetry-mock"]'); // it opens on Practise, the first step not done
    expect(q('codetry-mock').textContent).toContain(old.tryIt.fn);
    expect(q('ls-practise-sub').textContent).toBe('Try it: 1 small function. Practise: 3 nm7 problems.');
    await click('codetry-right');
    await ready('[data-testid="ip-tab-1"]');
    expect([1, 2, 3].map((n) => q(`ip-tab-${n}`).textContent)).toEqual(['Problem 1', 'Problem 2', 'Problem 3']);
    await ready('[data-testid="pp-desc"]');
    expect(q('pp-desc').textContent).toContain(oldFirst.title);
    expect(q('pp-submit')).toBeTruthy(); // the coding workspace's own Submit, the same as on the problem page
    expect(host.querySelector('a[href^="/me/practice"]')).toBeNull(); // solved here, never on a Practice page
    expect(store.finishLesson).not.toHaveBeenCalled();
  }, 20000); // the first visit loads the lesson's Coding practice pieces

  itOld('back from a solved Coding practice problem: the lesson completes with +5 points', async () => {
    marks(OLD_ID, { watched: true, tried: true, tries: 1 });
    coding.solved = [...old.practice]; // PR L7: every problem solved
    await show(`/me/courses/dsa/${OLD_ID}`, '[data-testid="cx-complete"]');
    expect(store.finishLesson).toHaveBeenCalledWith(OLD_ID, 1);
    expect(q('cx-complete-points').textContent).toBe('+5 points');
    expect(q('cx-next-lesson').getAttribute('href')).toBe(`/me/courses/dsa/${DSA_ORDER.slice(DSA_ORDER.indexOf(OLD_ID) + 1).find((id) => existsSync(join(CONTENT, `courses/dsa/lessons/${id}.json`)))}`); // the next written lesson
  }, 20000);
});
