// @vitest-environment happy-dom
// nm7 Courses pages, rendered: the Courses page (SQL card with Continue, the later courses locked), the course page
// (chapters, the lesson ticks, the quiz and certificate rows waiting for K2) and the lesson page's Watch rules on a
// real lesson (step label, only reached chips clickable, Guess blocks Next until answered and says right or wrong,
// Back, Start again, the recap and Practise once Understand is done), and the approved layout: breadcrumb and chips,
// the playlist (PR L7: this lesson's parts, only those it has; the chapter's other lessons with their counts), the right column (progress, the chapter's lessons, Key points), Next always going on, and the lesson
// completing only once a practice problem is solved. Reduced motion is on, so every step shows its end state at once (the same steps, no
// movement) and no timers run.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
const coding = { solved: [] };
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => coding }));
vi.mock('./TryIt', () => ({ default: ({ lesson, onSolved }) => <div data-testid="tryit-mock">{lesson.tryIt.task}<button type="button" data-testid="tryit-right" onClick={() => onSolved(1)}>right</button></div> }));
vi.mock('./practise/InCoursePractise', () => ({ default: ({ lesson }) => <div data-testid="practise-mock">{lesson.practice.join(',')}</div> }));
vi.mock('../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));
// These tests cover the page with and without extras as they were in PR L1, when only SQL 1.1 and 3.2 had them; keep
// that so here. Every SQL lesson has its extras since PR L5-SQL (checked in lib/lessons/extras and LessonSteps.test).
vi.mock('../../../lib/lessons/extras', async (real) => {
  const x = await real();
  const L1 = ['sql-1-1', 'sql-3-2'];
  return { ...x, hasExtrasFile: (c, id) => L1.includes(id) && x.hasExtrasFile(c, id), loadExtras: (c, id) => (L1.includes(id) ? x.loadExtras(c, id) : Promise.resolve(null)) };
});

const { default: CoursesHome } = await import('./CoursesHome');
const { default: CoursePage } = await import('./CoursePage');
const { default: LessonPage } = await import('./LessonPage');
const { default: lesson11 } = await import('../../../content/courses/sql/lessons/sql-1-1.json');
const { default: lesson33 } = await import('../../../content/courses/sql/lessons/sql-3-3.json');
const { default: dsaCourse } = await import('../../../content/courses/dsa/course.json');
const store = await import('../../../lib/lessons/store');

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
const until = async (fn) => {
  for (let i = 0; i < 400 && !fn(); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  if (!fn()) throw new Error('the page never got there');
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
  // a lesson page: its playlist is its own chunk
  if (/^\/me\/courses\/[^/]+\/[^/?]+/.test(path) && !host.querySelector('[role="alert"]')) await ready('[data-testid="ls-playlist"] [aria-current="step"]');
};

beforeEach(() => {
  progress.done = {};
  progress.quizzes = {};
  coding.solved = [];
  store.finishLesson.mockClear();
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Courses page', () => {
  it('shows SQL, DSA, Python, JavaScript, Prompt engineering, GenAI engineering, Agentic AI, AI product management, Data analysis, Statistics and Power BI with Start on lesson 1', async () => {
    await show('/me/courses');
    expect(q('cx-card-sql').textContent).toContain('SQL');
    expect(q('cx-continue').getAttribute('href')).toBe('/me/courses/sql/sql-1-1');
    const dsa = q('cx-card-dsa');
    expect(dsa.textContent).toContain('DSA, visually');
    expect(dsa.textContent).toContain('0 of 109');
    expect(dsa.querySelector('[data-testid="cx-continue"]').getAttribute('href')).toBe('/me/courses/dsa/dsa-b1-1');
    expect(dsa.querySelector('[data-testid="cx-continue"]').textContent).toContain('Start');
    expect(q('cx-card-py').textContent).toContain('Python, step by step'); // PLAN PY: live, in the course mode
    expect(q('cx-card-js').textContent).toContain('JavaScript, step by step'); // live, in the course mode like Python
    expect(q('cx-card-pe').textContent).toContain('Prompt engineering, step by step'); // live, in the course mode too
    expect(q('cx-card-ge').textContent).toContain('GenAI engineering, step by step'); // and GenAI engineering
    expect(q('cx-card-ag').textContent).toContain('Agentic AI, step by step'); // and Agentic AI
    expect(q('cx-card-pm').textContent).toContain('AI product management, step by step'); // and AI product management
    expect(q('cx-card-da').textContent).toContain('Data analysis with Python, step by step'); // and Data analysis
    expect(q('cx-card-st').textContent).toContain('Statistics, step by step'); // and Statistics
    expect(q('cx-card-pb').textContent).toContain('Power BI, step by step'); // and Power BI
    expect(q('cx-card-ml').textContent).toContain('Machine learning, step by step'); // and Machine learning
    expect(q('cx-card-dl').textContent).toContain('Deep learning, step by step'); // and Deep learning
    expect(q('cx-card-nl').textContent).toContain('NLP, step by step'); // and NLP
    expect(q('cx-card-mlops').textContent).toContain('MLOps, step by step'); // and MLOps
  });
  it('Continue points at the first lesson not done', async () => {
    progress.done = { 'sql-1-1': { at: 'x' }, 'sql-1-2': { at: 'x' } };
    await show('/me/courses');
    expect(q('cx-continue').getAttribute('href')).toBe('/me/courses/sql/sql-1-types');
    expect(q('cx-card-sql').textContent).toContain('2 of 64');
  });
  it('shows Excel with Start on its first lesson and progress out of 71 (PR EXCEL-L: 18 chapters)', async () => {
    await show('/me/courses');
    const card = q('cx-card-excel');
    expect(card.textContent).toContain('Excel for data analysts');
    expect(card.textContent).toContain('0 of 71');
    expect(card.querySelector('[data-testid="cx-continue"]').getAttribute('href')).toBe('/me/courses/excel/excel-1-1');
    expect(card.querySelector('[data-testid="cx-open-course"]').getAttribute('href')).toBe('/me/courses/excel');
  });
});

describe('Course page', () => {
  it('lists chapters with their lessons, the quiz row and the certificate row', async () => {
    progress.done = { 'sql-3-3': { at: 'x' } };
    await show('/me/courses/sql');
    expect(q('cx-ch-3-count').textContent).toBe('1 of 6');
    expect(q('cx-lesson-sql-3-3')).toBeTruthy();
    expect(q('cx-quiz-1')).toBeTruthy();
    expect(q('cx-cert')).toBeTruthy();
    expect(q('cx-basics-first')).toBeNull(); // the Programming basics note is for DSA only
  });
  it('DSA: every chapter has its quiz, the certificate row, and Programming basics suggested (never forced) with no coding solves', async () => {
    await show('/me/courses/dsa');
    // PLAN DSA-BEGINNER: a chapter quiz opens once its file is written ("quiz" in course.json), else it says Coming soon
    for (const ch of dsaCourse.chapters) {
      expect(q(`cx-quiz-${Number(ch.id.replace('dsa-ch', ''))}`).tagName, ch.id).toBe(ch.quiz ? 'BUTTON' : 'SPAN');
    }
    expect(q('cx-cert')).toBeTruthy();
    expect(q('cx-basics-first').textContent).toContain('Programming basics');
    expect(q('cx-basics-go')).toBeNull(); // PR L7: a note only, no course page sends students to Practice
    expect(q('cx-continue').getAttribute('href')).toBe('/me/courses/dsa/dsa-b1-1'); // the course still opens
  });
  it('DSA: no Programming basics note once the student has solved a coding problem', async () => {
    coding.solved = ['arrays-e1'];
    await show('/me/courses/dsa');
    expect(q('cx-basics-first')).toBeNull();
  });
});

describe('Lesson page: Watch', () => {
  it('LEFT JOIN: labels, chips, the Guess blocking Next, right or wrong, Back, Start again, recap', async () => {
    await show('/me/courses/sql/sql-3-3');
    expect(host.querySelector('h1').textContent).toBe('LEFT JOIN');
    expect(q('cx-label').textContent).toBe('Concept');
    expect(q('cx-chip-1').disabled).toBe(true); // the step on screen
    expect(q('cx-chip-2').disabled).toBe(true); // not reached yet
    // each chip shows its step's own title (shortened on screen by CSS), full in the title and the accessible name
    const stepTitle = q('cx-step-title') || host.querySelector('#cx-step-title');
    expect(q('cx-chip-1').querySelector('.cx-chip-l').textContent).toBe(stepTitle.textContent);
    expect(q('cx-chip-1').getAttribute('title')).toBe(stepTitle.textContent);
    const chipWords = [...host.querySelectorAll('.cx-chip-l')].map((x) => x.textContent);
    expect(chipWords.every((w) => w.length > 0)).toBe(true);
    expect(chipWords.filter((w) => ['Concept', 'Result', 'Your guess', 'Common mistake'].includes(w))).toEqual([]);
    expect(new Set(chipWords).size).toBe(chipWords.length);
    expect(q('cx-back').disabled).toBe(true);
    expect(q('cx-part-practise').getAttribute('aria-disabled')).toBeNull(); // Next always goes on: nothing is locked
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
    expect(q('cx-label').textContent).toBe('Common mistake');
    expect(q('cx-next').disabled).toBe(true);
    expect(q('cx-recap')).toBeTruthy();
    expect(host.querySelector('.cx-watch [data-testid="cx-count"]').textContent).toBe('0 rows'); // = NULL: nothing comes back
    expect(q('cx-part-understand').hasAttribute('data-done')).toBe(true);

    expect(q('cx-nav-next').textContent).toBe('Next: Coding practice'); // no extras yet: no Cheat sheet and Quiz rows
    await click('cx-nav-next');
    expect(q('tryit-mock').textContent).toContain(lesson33.tryIt.task.slice(0, 30));

    await click('cx-part-understand');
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

const marks = (id, m) => localStorage.setItem('nm7-lesson-steps-v1', JSON.stringify({ [id]: m }));

describe('Lesson page: the approved layout', () => {
  it('header, the playlist and the right column', async () => {
    progress.done = { 'sql-3-1': { at: 'x' }, 'sql-1-1': { at: 'x' } };
    await show('/me/courses/sql/sql-3-3');
    const crumbs = [...q('cx-crumbs').querySelectorAll('li')].map((li) => li.textContent);
    expect(crumbs).toEqual(['Courses', 'SQL, step by step', 'Chapter 3', 'Lesson 3 of 6']);
    expect(q('cx-crumbs').querySelector('[aria-current="page"]').textContent).toBe('Lesson 3 of 6');
    expect([...q('cx-head-chips').children].map((c) => c.textContent)).toEqual(['Beginner', '5 min', '+5 points']);
    // PR L7, the playlist: this lesson open with only the parts it has (no video, no extras here), each with its time
    expect(q('cx-part-topic')).toBeNull(); // the topic intro is the chapter's own row, a step of its first lesson
    expect(q('cx-part-intro').textContent).toBe('Intro card1 min'); // the intro card (PR L6-SQL) comes first
    expect(q('ix-card')).toBeTruthy();
    for (const k of ['watch', 'cheatsheet', 'quiz', 'assignment', 'guess']) expect(q(`cx-part-${k}`), k).toBeNull();
    expect(q('cx-part-understand').textContent).toBe('Step-through5 min');
    expect(q('cx-part-practise').textContent).toBe('Coding practice15 min');
    expect(q('ls-pl-count-sql-3-3').textContent).toBe('0/3');
    expect(q('ls-pl-title').textContent).toBe('Joins');
    expect(q('ls-pl-summary').textContent).toMatch(/^1 of 6 done · about [\d.]+ hours?$/);
    expect(q('ls-pl-bar').getAttribute('aria-valuenow')).toBe('1');
    await ready('[data-testid="ls-pl-topic"]'); // the chapter's other lessons load after this one
    expect(q('ls-pl-count-sql-3-1').textContent).toMatch(/^(\d+)\/\1$/); // finished before: every part done
    expect(q('ls-pl-lesson-sql-3-1').getAttribute('aria-expanded')).toBe('false'); // only the lesson on screen is open
    await click('ls-pl-lesson-sql-3-1');
    expect(q('ls-pl-sql-3-1-understand')).toBeTruthy();
    expect(q('cx-steps-done').textContent).toBe('0 of 3 steps in this lesson');
    expect(q('cx-course-done').textContent).toBe('2 of 64 lessons');
    expect(q('cx-side-lessons').querySelectorAll('li')).toHaveLength(7); // 6 lessons and the quiz row
    expect(q('cx-side-sql-3-3').closest('li').hasAttribute('data-current')).toBe(true);
    expect(q('cx-side-sql-3-3').getAttribute('aria-current')).toBe('page');
    expect(q('cx-side-sql-3-1').closest('li').hasAttribute('data-done')).toBe(true);
    expect(q('cx-side-sql-3-4').getAttribute('href')).toBe('/me/courses/sql/sql-3-4');
    expect(q('cx-side-quiz')).toBeTruthy();
    expect([...q('cx-keypoints').querySelectorAll('li')].map((li) => li.textContent)).toEqual(lesson33.keyPoints);
    expect(q('cx-nav-back').textContent).toBe('Previous: Intro card'); // the intro card is the row before Step-through
    expect(q('cx-nav-next').disabled).toBe(false); // Next always goes on, even before Step through is done
    expect(q('ls-count').textContent).toContain('0 of 3 steps done');
  });

  it('Practise is Try it and the problems; the lesson waits for a solved practice problem', async () => {
    marks('sql-3-3', { watched: true });
    await show('/me/courses/sql/sql-3-3', '[data-testid="tryit-mock"]'); // it opens on the first step not done
    expect(q('cx-part-understand').hasAttribute('data-done')).toBe(true);
    expect(q('cx-part-practise').getAttribute('aria-current')).toBe('step');
    expect(q('cx-steps-done').textContent).toBe('1 of 3 steps in this lesson');
    expect(q('tryit-mock')).toBeTruthy();
    expect(q('practise-mock').textContent).toBe(lesson33.practice.join(','));
    await until(() => q('ls-pl-count-sql-3-4')?.textContent);
    expect(q('cx-nav-next').textContent).toBe('Next: 3.4 Intro card'); // the lesson's last part: Next is the next row
    await click('tryit-right');
    expect(q('cx-part-practise').hasAttribute('data-done')).toBe(false); // every problem must be solved too (PR L7)
    expect(q('cx-complete')).toBeNull();
    expect(store.finishLesson).not.toHaveBeenCalled();
    expect(q('cx-nav-back').textContent).toBe('Previous: Step-through');
    await click('cx-nav-back');
    expect(q('cx-label')).toBeTruthy();
    expect(JSON.parse(localStorage.getItem('nm7-lesson-steps-v1'))['sql-3-3']).toMatchObject({ watched: true, tried: true, tries: 1 });
  });

  it('back from a solved practice problem: the lesson completes once, with +5 points and the streak', async () => {
    marks('sql-3-3', { intro: true, watched: true, tried: true, tries: 2 }); // the intro card read too
    coding.solved = [...lesson33.practice]; // PR L7: Coding practice is done when every problem is solved
    await show('/me/courses/sql/sql-3-3', '[data-testid="cx-complete"]');
    expect(store.finishLesson).toHaveBeenCalledTimes(1);
    expect(store.finishLesson).toHaveBeenCalledWith('sql-3-3', 2);
    expect(q('cx-complete').textContent).toContain('Lesson complete');
    expect(q('cx-complete-points').textContent).toBe('+5 points');
    expect(q('cx-complete').textContent).toContain('streak kept');
    expect(q('cx-next-lesson').getAttribute('href')).toBe('/me/courses/sql/sql-3-4');
    expect(q('cx-back-course').textContent).toBe('Back to course');
    expect(q('cx-part-practise').getAttribute('data-done')).toBe('true');
    expect(q('cx-steps-done').textContent).toBe('3 of 3 steps in this lesson');
  });

  it('chapter 4 and later: the right column lists the chapter with its quiz row, opened on the course page', async () => {
    progress.quizzes = { 'sql-q4': { passed: true, best: 5, tries: 1 } };
    await show('/me/courses/sql/sql-4-2');
    expect([...q('cx-crumbs').querySelectorAll('li')].map((li) => li.textContent).slice(2)).toEqual(['Chapter 4', 'Lesson 2 of 6']);
    expect(q('cx-side-lessons').querySelectorAll('li')).toHaveLength(7); // 6 lessons and the quiz row
    expect(q('cx-side-quiz').getAttribute('href')).toBe('/me/courses/sql');
    expect(q('cx-side-quiz').closest('li').hasAttribute('data-done')).toBe(true);
    expect(q('cx-keypoints').querySelectorAll('li').length).toBeGreaterThanOrEqual(2);
  });
});

describe('Lesson page: Step through fits the step on screen', () => {
  it('the box takes the height of the step on screen, measured again on every step, resize and full screen change; nothing is reserved', async () => {
    const RO = globalThis.ResizeObserver;
    const rect = Element.prototype.getBoundingClientRect;
    // a fake layout: the step's body is as tall as its words are long (plus `extra`, a narrower window)
    let extra = 0;
    const tall = (el) => 100 + Math.round(el.textContent.length / 10) + extra;
    const seen = []; // the observers: `noticed()` is the browser seeing a size change (the fake layout has no events)
    globalThis.ResizeObserver = class { constructor(cb) { this.cb = cb; seen.push(this); } observe() { this.cb([]); } disconnect() {} };
    const noticed = () => act(async () => { seen.forEach((o) => o.cb([])); });
    Element.prototype.getBoundingClientRect = function box() {
      const h = this.classList?.contains('cx-step-body') ? tall(this) : 0;
      return { width: 600, height: h, top: 0, left: 0, right: 600, bottom: h, x: 0, y: 0 };
    };
    try {
      await show('/me/courses/sql/sql-3-3');
      await ready('[data-testid="cx-fit"][style*="height"]');
      await noticed(); // the scene finished drawing
      const first = tall(q('cx-step-body'));
      expect(q('cx-fit').style.height).toBe(`${first}px`);
      expect(q('cx-fit').contains(q('cx-step-body'))).toBe(true);
      expect(q('cx-step-body').style.minHeight).toBe(''); // no reserved height
      expect(document.querySelector('.cx-measure')).toBeNull(); // no off-screen copies of every step any more
      expect(host.querySelectorAll('[data-testid="cx-label"]')).toHaveLength(1);
      await click('cx-next');
      await noticed();
      const second = tall(q('cx-step-body'));
      expect(second).not.toBe(first); // the steps differ, and so does the box
      expect(q('cx-fit').style.height).toBe(`${second}px`);
      extra = 40; // the window got narrower: the words take more lines
      await act(async () => { window.dispatchEvent(new Event('resize')); });
      expect(q('cx-fit').style.height).toBe(`${second + 40}px`);
      extra = 10; // full screen on or off
      await act(async () => { document.dispatchEvent(new Event('fullscreenchange')); });
      expect(q('cx-fit').style.height).toBe(`${second + 10}px`);
      expect(q('cx-fit').hasAttribute('data-moving')).toBe(false); // reduced motion: the height just changes
    } finally {
      globalThis.ResizeObserver = RO;
      Element.prototype.getBoundingClientRect = rect;
    }
  });
});

describe('Course pages: no wrong numbers while progress loads', () => {
  it('the course page and the Courses list show skeletons, never "0 of 64" and Start, until progress arrives', async () => {
    progress.loading = true;
    progress.done = { 'sql-1-1': { at: 'x' } }; // whatever is there while loading must not show
    try {
      await show('/me/courses/sql', '[data-testid="cx-progress-loading"]');
      expect(q('cx-continue')).toBeNull();
      expect(q('cx-continue-loading')).toBeTruthy();
      expect(host.textContent).not.toMatch(/\d+ of 64 done/);
      expect(q('cx-ch-1-count').textContent).toMatch(/lessons$/);
      expect(q('cx-cert-needs')).toBeNull();
      expect(host.querySelector('[data-current]')).toBeNull();
      await show('/me/courses', '[data-testid="cx-progress-loading"]');
      expect(q('cx-continue')).toBeNull();
      expect(host.textContent).not.toMatch(/Start:|Continue:/);
      progress.loading = false;
      await show('/me/courses/sql', '[data-testid="cx-continue"]');
      expect(q('cx-progress-loading')).toBeNull();
      expect(q('cx-continue').textContent).toMatch(/^Continue/);
      expect(host.textContent).toMatch(/1 of 64 done/);
    } finally {
      progress.loading = false;
    }
  });
});
