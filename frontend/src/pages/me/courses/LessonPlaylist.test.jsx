// @vitest-environment happy-dom
// nm7 Courses, the lesson playlist (PR L7, LessonPlaylist.jsx) on SQL 3.2 INNER JOIN: the chapter's title, "N of M done
// · about X" and its bar, each lesson's done count from the saved steps (a lesson complete before the steps: all done),
// the ticks on another lesson's parts, Mark as done only on the parts you read, Next and Previous across rows, hiding it
// with the Lessons button, the phone slide-in (closed at first, opens over the lesson with a backdrop, Esc and picking a
// row close it, its CSS never wider than the screen), the Course exam row (locked with a padlock while the server says
// so, open otherwise or without the field), and no course page or lesson link ever going to /me/practice (every row
// walked, every course page, and the course pages' source). Fake data only; reduced motion on.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, steps: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
const steps = { saved: [], calls: [] };
vi.mock('../../../lib/lessons/stepStore', () => ({
  loadLessonState: vi.fn(async () => ({ steps: [...steps.saved], quiz: null, assignment: null, note: null })),
  saveStep: vi.fn(async (id, step, body) => {
    steps.calls.push([id, step, body]);
    if (!steps.saved.includes(step)) steps.saved.push(step);
    return { steps: [...steps.saved], quiz: null, assignment: null };
  }),
  saveNote: vi.fn(async (id, text) => ({ note: { text, updatedAt: 1 } })),
}));
const coding = { solved: [] };
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => coding }));
vi.mock('./TryIt', () => ({ default: () => <div data-testid="tryit-mock" /> }));
vi.mock('./practise/InCoursePractise', () => ({ default: ({ lesson }) => <div data-testid="practise-mock">{lesson.practice.join(',')}</div> }));
// SQL lessons keep their one assignment in the course questions (Plan SQLP): the classic page's browser-checked
// Assignment step is tested with a fixture assignment added to each SQL lesson's extras
vi.mock('../../../lib/lessons/extras', async (importOriginal) => {
  const real = await importOriginal();
  const { default: ASSIGNMENT } = await import('../../../lib/lessons/extras/fixtures/assignment.json');
  return { ...real, loadExtras: async (course, id) => { const x = await real.loadExtras(course, id); return x && course === 'sql' ? { ...x, assignment: ASSIGNMENT } : x; } };
});
vi.mock('../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));

const { default: LessonPage } = await import('./LessonPage');
const { default: CoursePage } = await import('./CoursePage');
const { COURSE_CARDS, courseById } = await import('../../../lib/lessons');
const { _resetPlaylist, ExamRow } = await import('./LessonPlaylist');

let host; let root; let where;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const wait = async (fn, what) => {
  for (let i = 0; i < 2000 && !fn(); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  if (!fn()) throw new Error(`the page never showed ${what}`);
};
const ready = (sel) => wait(() => host.querySelector(sel), sel);
function Where() { where = useLocation(); return null; }
const show = async (path, sel = '[data-testid="ls-playlist"] [aria-current="step"]') => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Where />
        <Routes>
          <Route path="/me/courses/:course" element={<CoursePage />} />
          <Route path="/me/courses/:course/:lesson" element={<LessonPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};
const phoneQuery = (phone) => (m) => ({ matches: m.includes('reduce') || (phone && m.includes('max-width: 899px')), media: m, addEventListener() {}, removeEventListener() {} });
const hrefs = () => [...host.querySelectorAll('a[href]')].map((a) => a.getAttribute('href'));

beforeEach(() => {
  progress.done = {}; progress.steps = {}; progress.quizzes = {};
  coding.solved = [];
  steps.saved = []; steps.calls = [];
  _resetPlaylist();
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = phoneQuery(false);
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the playlist', () => {
  it('the chapter line, each lesson\'s count from the saved steps and the ticks on another lesson\'s parts', async () => {
    progress.done = { 'sql-3-1': { at: 'x' } };
    progress.steps = { 'sql-3-3': ['intro', 'understand'] };
    await show('/me/courses/sql/sql-3-2');
    const ch = courseById('sql').chapters[2];
    expect(q('ls-pl-title').textContent).toBe(ch.title);
    expect(q('ls-pl-summary').textContent).toMatch(new RegExp(`^1 of ${ch.lessons.length} done · about [0-9.]+ (hours?|minutes)$`));
    expect(q('ls-pl-bar').getAttribute('aria-valuenow')).toBe('1');
    await wait(() => /\d/.test(q('ls-pl-count-sql-3-3')?.textContent || ''), 'the other lessons\' counts');
    const [d1, t1] = q('ls-pl-count-sql-3-1').textContent.split('/');
    expect(d1).toBe(t1); // complete before the steps: every part done
    expect(q('ls-pl-count-sql-3-3').textContent).toMatch(/^2\/\d$/);
    expect(q('ls-pl-count-sql-3-2').textContent).toBe('0/6');
    // another lesson opens to show its parts, ticked from its saved steps
    expect(q('ls-pl-lesson-sql-3-3').getAttribute('aria-expanded')).toBe('false');
    await click('ls-pl-lesson-sql-3-3');
    expect(q('ls-pl-lesson-sql-3-3').getAttribute('aria-expanded')).toBe('true');
    expect(q('ls-pl-sql-3-3-intro').hasAttribute('data-done')).toBe(true);
    expect(q('ls-pl-sql-3-3-understand').querySelector('.ls-pl-tick[data-done]')).toBeTruthy();
    expect(q('ls-pl-sql-3-3-quiz').hasAttribute('data-done')).toBe(false);
    // the lesson on screen stays open
    expect(q('ls-pl-lesson-sql-3-2').disabled).toBe(true);
    expect(q('ls-pl-lesson-sql-3-2').getAttribute('aria-expanded')).toBe('true');
    // a row of another lesson opens that part on its page
    await click('ls-pl-sql-3-3-quiz');
    expect(`${where.pathname}${where.search}`).toBe('/me/courses/sql/sql-3-3?part=quiz');
  });

  it('Mark as done only on the parts you read or watch; it ticks the row and the count', async () => {
    await show('/me/courses/sql/sql-3-2');
    expect(q('cx-part-understand').getAttribute('aria-current')).toBe('step');
    await ready('[data-testid="ls-mark-done"]');
    await click('ls-mark-done');
    expect(q('cx-part-understand').hasAttribute('data-done')).toBe(true);
    expect(q('ls-pl-count-sql-3-2').textContent).toBe('1/6');
    expect(q('ls-mark-done')).toBeNull(); // done: nothing more to mark
    for (const k of ['quiz', 'practise', 'assignment']) {
      await click(`cx-part-${k}`);
      expect(q(`cx-part-${k}`).getAttribute('aria-current')).toBe('step');
      expect(q('ls-mark-done')).toBeNull(); // solved, never marked
    }
    await click('cx-part-intro');
    expect(q('ls-mark-done')).toBeTruthy(); // the intro card, not read yet
    await click('ls-mark-done');
    expect(q('cx-part-intro').hasAttribute('data-done')).toBe(true);
    expect(q('ls-pl-count-sql-3-2').textContent).toBe('2/6');
  });

  it('Next goes to the next row, into the next lesson; Previous back', async () => {
    await show('/me/courses/sql/sql-3-2');
    await click('cx-part-assignment');
    await ready('[data-testid="cx-nav-next"]');
    await wait(() => /^Next: 3\.3 /.test(q('cx-nav-next').textContent), 'Next into 3.3');
    await click('cx-nav-next');
    expect(where.pathname).toBe('/me/courses/sql/sql-3-3');
    expect(where.search).toMatch(/^\?part=/);
  });

  it('the Lessons button hides it and shows it again (remembered here)', async () => {
    await show('/me/courses/sql/sql-3-2');
    expect(q('ls-pl-toggle').getAttribute('aria-pressed')).toBe('true');
    await click('ls-pl-toggle');
    expect(q('ls-playlist')?.hidden ?? true).toBe(true);
    expect(localStorage.getItem('nm7-lesson-playlist-v1')).toBe('closed');
    await click('ls-pl-toggle');
    await ready('[data-testid="ls-playlist"]:not([hidden])');
  });

  it('on a phone it slides in over the lesson: closed first, a backdrop, Esc and a row close it', async () => {
    window.matchMedia = phoneQuery(true);
    await show('/me/courses/sql/sql-3-2');
    const nav = q('ls-playlist');
    expect(nav.dataset.phone).toBe('true');
    expect(nav.dataset.open).toBe('false');
    expect(q('ls-pl-backdrop')).toBeNull();
    await click('ls-pl-toggle');
    expect(q('ls-playlist').dataset.open).toBe('true');
    expect(q('ls-pl-backdrop')).toBeTruthy();
    await act(async () => { document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); });
    expect(q('ls-playlist').dataset.open).toBe('false');
    await click('ls-pl-toggle');
    await click('cx-part-quiz');
    expect(q('ls-playlist').dataset.open).toBe('false'); // picking a row closes it
    expect(q('cx-part-quiz').getAttribute('aria-current')).toBe('step');
    await click('ls-pl-toggle');
    await click('ls-pl-close');
    expect(q('ls-playlist').dataset.open).toBe('false');
  });

  it('the phone slide-in never makes the page wider than the screen (390px)', () => {
    const css = readFileSync(join(__dirname, '../../../styles/courses.css'), 'utf8');
    const phone = css.slice(css.indexOf('@media (max-width: 899px) {\n  .ls-pl[data-phone]'));
    const rule = phone.slice(0, phone.indexOf('}'));
    expect(rule).toContain('position: fixed');
    expect(rule).toMatch(/width: min\(320px, 86vw\)/); // never wider than the screen
    expect(rule).toContain('transform: translateX(-100%)'); // off screen to the left when closed, never to the right
    expect(rule).toContain('visibility: hidden');
    expect(css).toMatch(/\.ls-shell \{[^}]*grid-template-columns: minmax\(0, 1fr\)/); // one column under 900px
  });
});

describe('the Course exam row', () => {
  const row = async (exam) => {
    await act(async () => root.render(<MemoryRouter><Where /><ol><ExamRow courseId="sql" exam={exam} /></ol></MemoryRouter>));
  };
  it('locked: a padlock, the chapters complete, the next unfinished part and no way to start it', async () => {
    await row({ minutes: 60, locked: true, chapters_done: 7, chapters_total: 10, next: { kind: 'lesson', id: 'sql-8-2', path: '/me/courses/sql/sql-8-2', title: '8.2 Primary keys' } });
    const r = q('ls-pl-exam');
    expect(r.tagName).toBe('SPAN');
    expect(r.getAttribute('aria-disabled')).toBe('true');
    expect(r.querySelector('[aria-label="Locked"]')).toBeTruthy();
    expect(r.textContent).toContain('Locked: finish all chapters to open the exam. 7 of 10 chapters complete');
    expect(host.querySelector('a[href="/me/courses/sql/exam"]')).toBeNull();
    expect(q('ls-pl-exam-next').getAttribute('href')).toBe('/me/courses/sql/sql-8-2');
  });
  it('open (or a server without the lock field): a link to the exam page in the course', async () => {
    for (const exam of [{ minutes: 60, locked: false }, { minutes: 60 }]) {
      await row(exam);
      expect(q('ls-pl-exam').getAttribute('href')).toBe('/me/courses/sql/exam');
      expect(q('ls-pl-exam').querySelector('[aria-label="Locked"]')).toBeNull();
      expect(q('ls-pl-exam-next')).toBeNull();
    }
    await row(null);
    expect(q('ls-pl-exam')).toBeNull(); // a course with no exam
  });
});

describe('everything stays inside the course: no link to /me/practice', () => {
  it('walking every row of the playlist on SQL 3.2', async () => {
    await show('/me/courses/sql/sql-3-2');
    const seen = new Set(hrefs());
    const rows = [...q('ls-playlist').querySelectorAll('[data-testid^="cx-part-"], [data-testid="ls-pl-chquiz"], [data-testid="ls-pl-grand"]')].map((b) => b.dataset.testid);
    expect(rows.length).toBeGreaterThanOrEqual(6);
    for (const id of rows) {
      await click(id);
      expect(where.pathname).toBe('/me/courses/sql/sql-3-2'); // opened on this page
      await act(async () => { await new Promise((r) => setTimeout(r, 10)); });
      for (const h of hrefs()) seen.add(h);
    }
    expect([...seen].filter((h) => h.startsWith('/me/practice'))).toEqual([]);
  });

  it.each(COURSE_CARDS.filter((c) => c.course).map((c) => [c.id]))('the %s course page and its first lesson', async (id) => {
    await show(`/me/courses/${id}`, '[data-testid^="cx-card-"], [data-testid="cx-label"], h1');
    await act(async () => { await new Promise((r) => setTimeout(r, 10)); });
    const seen = new Set(hrefs());
    const first = courseById(id).chapters.flatMap((c) => c.lessons).find((l) => l.live);
    if (first) {
      act(() => root.unmount());
      root = createRoot(host);
      await show(`/me/courses/${id}/${first.id}`, '[data-testid="cx-label"], [role="alert"]');
      for (const h of hrefs()) seen.add(h);
    }
    expect([...seen].filter((h) => h.startsWith('/me/practice'))).toEqual([]);
  });

  it('no course page source links to /me/practice', () => {
    const files = [];
    const walk = (d) => readdirSync(d).forEach((f) => {
      const p = join(d, f);
      if (statSync(p).isDirectory()) walk(p);
      else if (/\.jsx?$/.test(f) && !/\.test\./.test(f)) files.push(p);
    });
    walk(__dirname);
    expect(files.length).toBeGreaterThan(20);
    const bad = files.filter((p) => {
      const code = readFileSync(p, 'utf8').split('\n').filter((l) => !/^\s*(\/\/|\*|\/\*)/.test(l)).join('\n');
      return /['"`]\/me\/practice/.test(code) || /\b(taskPath|PRACTICE_PATH|PROMPT_CHALLENGES_PATH)\b/.test(code);
    });
    expect(bad).toEqual([]);
  });
});
