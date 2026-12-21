// @vitest-environment happy-dom
// SQL course mode (PR CM1): the course sidebar (its rows, counts, Completed and the locked exam; rows open and close,
// several at once), one item per screen with the bottom bar (Previous, Mark as complete only on what you watch or read,
// Next unit), every screen drawing (Video, Cheat sheet, the readings, the syllabus, the Introduction, MCQ practice,
// Coding practice, the workspace, the Assignment, the Grand assignment, the Chapter quiz, the Course exam), the MCQ
// attempts panel and its all-correct rule, the coding list table, the workspace's tabs and a wrong Submit opening
// Compare, the sidebar hiding by itself on a Video, the Video's layout buttons and the drag handle's limits, the phone
// layout (the sidebar slides in; the CSS never wider than the screen; the dashboard menu hidden) and no course link
// ever going to /me/practice. CM2-CM4's contracts come from fake fixtures here (the order, the questions, a database).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.setConfig({ testTimeout: 40_000 });
// A2: the readings' end mark is seen by an IntersectionObserver; here it fires only when a test scrolls to the end
const seen = new Set();
class FakeIO { constructor(fn) { this.fn = fn; } observe(el) { this.el = el; seen.add(this); } disconnect() { seen.delete(this); } }
const seeEnd = async () => { await act(async () => { [...seen].forEach((o) => o.fn([{ isIntersecting: true, target: o.el }])); }); };
const progress = { loading: false, done: {}, steps: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
const steps = { saved: {}, calls: [] };
vi.mock('../../../../lib/lessons/stepStore', () => ({
  loadLessonState: vi.fn(async (id) => ({ steps: [...(steps.saved[id] || [])], quiz: steps.quiz || null, assignment: null, note: null })),
  saveStep: vi.fn(async (id, step, body, mark) => {
    steps.calls.push([id, step, body]);
    const list = steps.saved[id] || (steps.saved[id] = []);
    const ok = step !== 'quiz' || (mark && mark.right === mark.total);
    if (ok && !list.includes(step)) list.push(step);
    if (step === 'quiz') steps.quiz = { attempts: [...(steps.quiz?.attempts || []), { at: 1, right: mark.right, total: mark.total, results: mark.results }] };
    return { steps: [...list], quiz: steps.quiz || null, assignment: null };
  }),
  saveNote: vi.fn(async (id, text) => ({ note: { text, updatedAt: 1 } })),
}));
const exam = { summary: null, page: null };
vi.mock('../../../../lib/lessons/exam', async (orig) => ({ ...(await orig()), loadExams: vi.fn(async () => (exam.summary ? { exams: { sql: exam.summary } } : null)), loadGrandList: vi.fn(async () => null), loadExam: vi.fn(async () => exam.page), loadGrand: vi.fn(async () => null) }));
vi.mock('../../../playground/CodeEditor', () => ({
  default: ({ files, onChange, label }) => <textarea data-testid="editor-stub" aria-label={label} value={files[0].text} onChange={(e) => onChange(files[0].name, e.target.value)} />,
}));
// the old long page's parts: never drawn in the course mode
vi.mock('../TryIt', () => ({ default: () => <div data-testid="old-long-page" /> }));
vi.mock('../practise/InCoursePractise', () => ({ default: () => <div data-testid="old-long-page" /> }));
vi.mock('../Assignment', () => ({ default: () => <div data-testid="old-long-page" /> }));
vi.mock('../../MeLayout', () => ({ MeHead: ({ title }) => <header><h1>{title}</h1></header> }));
// the SQL engine: the model answer's rows, and the student's (WRONG in the query: one row short)
const ROWS = { columns: ['name', 'dept'], rows: [['Ananya', 'CSE'], ['Ravi', 'ECE']] };
vi.mock('../../../../lib/sql/run', () => ({
  runSql: vi.fn((job) => ({
    stop() {},
    done: Promise.resolve(job.mode === 'preview'
      ? { status: 'preview', tables: [{ name: 'students', columns: ['id', 'name', 'dept'], types: ['INTEGER', 'TEXT', 'TEXT'], rows: [[1, 'Ananya', 'CSE']] }] }
      : { status: 'ok', runs: [{ got: /WRONG/.test(job.user) ? { columns: ['name', 'dept'], rows: [['Ananya', 'CSE']] } : ROWS, expected: ROWS }] }),
  })),
}));
// CM2-CM4 fixtures: CM3's order (an old order file's New and Moved labels, which students never see: SCF-2), CM4's questions for 3.2, CM2's College database
const fixtures = { questions: {} };
vi.mock('./sources', async (orig) => {
  const real = await orig();
  return {
    ...real,
    loadOrder: vi.fn(async () => {
      const o = real.orderFromCatalog();
      o.chapters[0].lessons[2] = { ...o.chapters[0].lessons[2], badge: 'new' };
      o.chapters[1].lessons[0] = { ...o.chapters[1].lessons[0], badge: 'moved' };
      fixtures.badges = [o.chapters[0].lessons[2].id, o.chapters[1].lessons[0].id];
      return real.validOrder({ ...o, startHere: real.START_HERE_DEFAULT });
    }),
    loadCourseQuestions: vi.fn(async (id) => fixtures.questions[id] || null),
    loadDatabase: vi.fn(async (id) => (id === 'college' ? { sql: 'CREATE TABLE students (id INTEGER, name TEXT, dept TEXT);', meta: { id: 'college', title: 'College', description: 'A college with students and departments.', rules: ['A department has many students'], tables: [{ name: 'students', columns: [{ name: 'id', type: 'INTEGER', pk: true }, { name: 'name', type: 'TEXT' }, { name: 'dept', type: 'TEXT' }] }], links: [{ from: 'students.dept', to: 'departments.code' }] } } : null)),
    chapterDbs: vi.fn(async (n, fromOrder) => fromOrder || []),
    loadDatabaseBox: vi.fn(async () => null),
    loadShowTables: vi.fn(async () => null),
  };
});

const q3 = (n, kind = 'practice') => ({
  id: `sql-3-2-${kind === 'assignment' ? 'a1' : `q${n}`}`, display: kind === 'assignment' ? '3.2.A' : `3.2.${n}`, kind, title: kind === 'assignment' ? 'Students with their departments' : `Join question ${n}`, level: n === 3 ? 'Medium' : 'Easy', db: 'college', tables: ['students'],
  prompt: 'Show each student name and department.', examples: [1, 2, 3].map((k) => (k === 1 ? { input: 'students\nstudent_id | name\n1 | Asha', output: 'name\nAsha', why: 'because 1' } : { input: `students row ${k}`, output: `row ${k}`, why: `because ${k}` })),
  hints: ['Start with FROM students.', 'Pick two columns.'], tutorial: { steps: ['Read the table', 'Pick the columns'], why: 'SELECT picks columns.', answer: 'SELECT name, dept FROM students;' },
  solution: 'SELECT name, dept FROM students;', orderMatters: false,
});
const SET = { lesson: 'sql-3-2', questions: [q3(1), q3(2), q3(3), q3(1, 'assignment')] };

const { default: CourseMode } = await import('./CourseMode');
const { _resetProgress, _resetLessonData } = await import('./progress');
const { _resetLocalCourse } = await import('./localStore');
const { _resetCode } = await import('./codeStore');
const items = await import('./items');
const sources = await import('./sources');
const { courseById } = await import('../../../../lib/lessons');

let host; let root; let where; let shown = 0;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const all = (sel) => [...host.querySelectorAll(sel)];
const click = async (id) => { const el = typeof id === 'string' ? q(id) : id; if (!el) throw new Error(`no ${id}`); await act(async () => { el.click(); }); };
const wait = async (fn, what) => {
  for (let i = 0; i < 1500 && !fn(); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 4)); });
  if (!fn()) throw new Error(`the page never showed ${what}`);
};
const ready = (id) => wait(() => q(id), id);
function Where() { where = useLocation(); return null; }
const show = async (path, sel = 'course-mode') => {
  await act(async () => {
    root.render(
      <MemoryRouter key={(shown += 1)} initialEntries={[path]}>
        <Where />
        <Routes><Route path="/me/courses/sql/*" element={<CourseMode />} /></Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};
const media = (phone) => (m) => ({ matches: m.includes('reduce') || (phone && /max-width: (899|760)px/.test(m)), media: m, addEventListener() {}, removeEventListener() {} });
const hrefs = () => all('a[href]').map((a) => a.getAttribute('href'));
const type = async (text) => {
  const ed = q('editor-stub');
  const set = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  await act(async () => { set.call(ed, text); ed.dispatchEvent(new Event('input', { bubbles: true })); });
};

beforeEach(() => {
  progress.done = {}; progress.steps = {}; progress.quizzes = {}; progress.loading = false;
  steps.saved = {}; steps.calls = []; steps.quiz = null;
  exam.summary = null; exam.page = null;
  fixtures.questions = { 'sql-3-2': SET };
  try { localStorage.clear(); } catch { /* none */ }
  _resetLocalCourse(); _resetProgress(); _resetLessonData(); _resetCode();
  window.matchMedia = media(false);
  window.IntersectionObserver = FakeIO; seen.clear();
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('items and sources (pure)', () => {
  it('without order.json the order comes from the catalog, with Start here first and the exam last', async () => {
    const o = sources.orderFromCatalog();
    expect(o.fallback).toBe(true);
    expect(o.chapters).toHaveLength(10);
    expect(o.startHere.map((s) => s.kind)).toEqual(['video', 'reading', 'syllabus', 'quiz']);
    const list = items.buildItems(o, courseById('sql'));
    expect(list[0].key).toBe('start:what-is-sql');
    expect(list.at(-1).key).toBe('exam');
    const ch3 = list.filter((i) => i.chapter === 3);
    expect(ch3[0].part).toBe('topic');
    expect(ch3.slice(1, 6).map((i) => i.part)).toEqual(['watch', 'cheatsheet', 'quiz', 'practise', 'assignment']);
    expect(ch3.slice(-2).map((i) => i.part)).toEqual(['grand', 'chquiz']);
    expect(sources.validOrder({ chapters: [] })).toBe(null);
    expect(sources.validOrder({ chapters: [{ n: 1, title: 'A', lessons: [{ id: 'x', display: '1.1', title: 'X', badge: 'new' }] }] }).startHere).toEqual(sources.START_HERE_DEFAULT);
  });
  it('addresses: old lesson links, ?part= names from the lesson page, the topic, grand, quiz and exam pages', () => {
    const list = items.buildItems(sources.orderFromCatalog(), courseById('sql'));
    const at = (p, s) => items.itemOfLocation(p, s, list);
    expect(at('/me/courses/sql')).toEqual({ root: true });
    expect(at('/me/courses/sql/sql-3-2')).toEqual({ lesson: 'sql-3-2' });
    expect(at('/me/courses/sql/sql-3-2', '?part=quiz').key).toBe('sql-3-2:quiz');
    expect(at('/me/courses/sql/sql-3-2', '?part=understand').key).toBe('sql-3-2:watch');
    expect(at('/me/courses/sql/sql-3-2', '?part=practise&q=abc')).toEqual({ key: 'sql-3-2:practise', q: 'abc' });
    expect(at('/me/courses/sql/sql-3-2', '?part=grand').key).toBe('grand:3');
    expect(at('/me/courses/sql/topic/sql-ch3').key).toBe('topic:3');
    expect(at('/me/courses/sql/grand/sql-ch3').key).toBe('grand:3');
    expect(at('/me/courses/sql/quiz/sql-ch3').key).toBe('chquiz:3');
    expect(at('/me/courses/sql/exam').key).toBe('exam');
    expect(at('/me/courses/sql/nope').key).toBe(null);
  });
});

describe('the course sidebar', () => {
  it('rows with time and x/y done or Completed, the exam locked, rows open and close and several stay open', async () => {
    // A1: sql-1-1's parts really done (its records); sql-1-2 only complete on the old rule: none of its parts is Done
    progress.done = { 'sql-1-1': 1, 'sql-1-2': 1 };
    progress.steps = { 'sql-1-1': ['topic', 'understand', 'cheatsheet', 'quiz', 'practise', 'assignment'] };
    await show('/me/courses/sql/start/syllabus', 'cm-sidebar');
    const rows = all('.cm-topic').map((b) => b.getAttribute('data-testid'));
    expect(rows).toEqual(['cm-row-start', ...Array.from({ length: 10 }, (_, k) => `cm-row-ch:${k + 1}`), 'cm-row-exam']);
    // Introduction + the chapter's lessons x 5 + Grand + Chapter quiz; the Introduction and sql-1-1's 5 parts
    const ch1 = 3 + courseById('sql').chapters[0].lessons.length * 5;
    expect(q('cm-row-status-ch:1').textContent).toBe(`6/${ch1} done`);
    expect(q('cm-row-ch:1').textContent).toMatch(/\d+ hrs?|\d+ mins?/);
    expect(q('cm-row-start').textContent).toContain('Start here · What is SQL?');
    expect(q('cm-row-status-start').textContent).toBe('Begin with this');
    expect(q('cm-row-exam').textContent).toContain('Locked');
    expect(q('cm-summary').textContent).toMatch(/^6 of \d+ done · 10 chapters · \d+ hrs( \d+ mins?)?$/);
    // Start here is open (it holds the item on screen); open chapter 1 and chapter 2 too: all three stay open
    expect(q('cm-items-start')).toBeTruthy();
    await click('cm-row-ch:1');
    await click('cm-row-ch:2');
    expect(q('cm-items-start') && q('cm-items-ch:1') && q('cm-items-ch:2')).toBeTruthy();
    expect(q('cm-row-ch:1').getAttribute('aria-expanded')).toBe('true');
    await click('cm-row-ch:1');
    expect(q('cm-items-ch:1')).toBe(null);
    expect(q('cm-items-ch:2')).toBeTruthy();
    // ticks and type icons; no internal New / Moved labels (SCF-2), even from an order file that still has them
    await click('cm-row-ch:1');
    expect(q('cm-item-sql-1-1:watch').getAttribute('data-done')).toBe('true');
    for (const part of items.LESSON_PARTS) expect(q(`cm-item-sql-1-2:${part}`).getAttribute('data-done'), part).toBe(null);
    expect(q(`cm-item-${fixtures.badges[0]}:watch`).getAttribute('data-done')).toBe(null);
    expect(q(`cm-item-${fixtures.badges[0]}:watch`).textContent).not.toMatch(/\bNew\b/);
    expect(q(`cm-item-${fixtures.badges[1]}:watch`).textContent).not.toMatch(/\bMoved\b/);
    expect(q('cm-sidebar').querySelector('.cm-badge')).toBe(null);
    expect(q('cm-sidebar').textContent).not.toMatch(/\bMoved\b/);
    expect(q('cm-items-ch:1').querySelectorAll('.cm-type').length).toBe(ch1);
    // the exam row says Locked and opens to the locked Course exam item
    expect(q('cm-exam-locked').textContent).toBe('Locked');
    await click('cm-row-exam');
    expect(q('cm-item-exam').className).toContain('cm-item-lock');
  });
  it('a chapter with every item done says Completed; the server\'s exam lock wins', async () => {
    const ch1 = courseById('sql').chapters[0];
    progress.done = Object.fromEntries(ch1.lessons.map((l) => [l.id, 1]));
    progress.steps = Object.fromEntries(ch1.lessons.map((l, k) => [l.id, [...(k ? [] : ['topic']), 'understand', 'cheatsheet', 'quiz', 'practise', 'assignment']]));
    progress.quizzes = { 'sql-q1': { passed: true } };
    localStorage.setItem('nm7-sqlcourse-v1', JSON.stringify({ intro: {} }));
    const { loadGrandList } = await import('../../../../lib/lessons/exam');
    loadGrandList.mockResolvedValueOnce({ chapters: { 'sql-ch1': { passed: true } } });
    exam.summary = { locked: true, chapters_done: 1, chapters_total: 10, passed: false };
    await show('/me/courses/sql/start/syllabus', 'cm-sidebar');
    await wait(() => q('cm-row-status-ch:1')?.textContent === 'Completed', 'chapter 1 Completed');
    expect(q('cm-exam-locked').textContent).toBe('Locked');
  });
  it('the title button hides and shows the sidebar: one choice, remembered, the same on a Video (D11)', async () => {
    await show('/me/courses/sql/sql-3-2?part=cheatsheet', 'cm-cheat');
    expect(q('course-mode').getAttribute('data-side')).toBe('open');
    await click('cm-side-toggle');
    expect(q('course-mode').getAttribute('data-side')).toBe('closed');
    expect(localStorage.getItem('nm7-sqlcourse-side')).toBe('1');
    await click('cm-side-toggle');
    expect(q('course-mode').getAttribute('data-side')).toBe('open');
    // picking a lesson's Video keeps the menu open (it used to hide by itself and Next unit brought it back)
    await click(q('cm-item-sql-3-2:watch'));
    await ready('cm-video-screen');
    expect(q('course-mode').getAttribute('data-side')).toBe('open');
    expect(q('cm-sidebar').hidden).toBe(false);
    await click('cm-next');
    await ready('cm-cheat');
    expect(q('course-mode').getAttribute('data-side')).toBe('open');
    // hidden on the Video: it stays hidden on the next item too
    await click(q('cm-item-sql-3-2:watch'));
    await ready('cm-video-screen');
    await click('cm-side-toggle');
    expect(q('course-mode').getAttribute('data-side')).toBe('closed');
    await click('cm-next');
    await ready('cm-cheat');
    expect(q('course-mode').getAttribute('data-side')).toBe('closed');
  });
  it('SCF-2: a narrow computer window hides it by itself; shown again there it stays for the session; the saved choice is kept', async () => {
    const { NARROW_QUERY } = await import('../../../../lib/courseFit');
    try { sessionStorage.clear(); } catch { /* none */ }
    window.matchMedia = (m) => ({ matches: m === NARROW_QUERY || m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
    await show('/me/courses/sql/sql-3-2?part=watch', 'cm-video-screen');
    expect(q('course-mode').getAttribute('data-side')).toBe('closed'); // saved: open (nothing saved yet)
    expect(q('course-mode').hasAttribute('data-phone')).toBe(false);
    await click('cm-side-toggle');
    expect(q('course-mode').getAttribute('data-side')).toBe('open');
    expect(localStorage.getItem('nm7-sqlcourse-side')).toBe(null); // the saved choice is not touched
    expect(sessionStorage.getItem('nm7-sqlcourse-side-narrow')).toBe('1');
    await click('cm-next');
    await ready('cm-cheat');
    expect(q('course-mode').getAttribute('data-side')).toBe('open');
    await show('/me/courses/sql/sql-3-3?part=watch', 'cm-video-screen'); // a reload in the same session
    expect(q('course-mode').getAttribute('data-side')).toBe('open');
    await click('cm-side-toggle');
    expect(q('course-mode').getAttribute('data-side')).toBe('closed');
    expect(sessionStorage.getItem('nm7-sqlcourse-side-narrow')).toBe('0');
    // a wide window: the saved choice again
    window.matchMedia = media(false);
    await show('/me/courses/sql/sql-3-3?part=watch', 'cm-video-screen');
    expect(q('course-mode').getAttribute('data-side')).toBe('open');
    sessionStorage.clear();
  });
  it('chapter rows keep the student\'s choice while moving through items, remembered per course (D11)', async () => {
    await show('/me/courses/sql/sql-3-2?part=watch', 'cm-sidebar');
    // the chapter of the item on screen is open; Start here (not on screen) is not
    expect(q('cm-items-ch:3')).toBeTruthy();
    expect(q('cm-items-start')).toBe(null);
    expect(q('cm-item-sql-3-2:watch').getAttribute('aria-current')).toBe('page');
    // open chapter 1 by hand, then pick items in chapter 3 and walk with Next unit: chapter 1 and 3 stay open
    await click('cm-row-ch:1');
    await click(q('cm-item-sql-3-2:cheatsheet'));
    await ready('cm-cheat');
    expect(q('cm-items-ch:1') && q('cm-items-ch:3')).toBeTruthy();
    await click('cm-next');
    await ready('cm-mcq');
    expect(q('cm-items-ch:1') && q('cm-items-ch:3')).toBeTruthy();
    // close chapter 3 (the one on screen): picking and Next unit inside it never reopen it
    await click('cm-row-ch:3');
    expect(q('cm-items-ch:3')).toBe(null);
    await click('cm-next');
    await ready('cm-coding-list');
    expect(q('cm-items-ch:3')).toBe(null);
    expect(q('cm-row-ch:3').getAttribute('aria-expanded')).toBe('false');
    // remembered in this browser for the course: a new visit in chapter 4 keeps chapter 1 open and chapter 3 closed,
    // and opens chapter 4 (the item on screen)
    expect(JSON.parse(localStorage.getItem('nm7-sqlcourse-rows'))).toEqual({ 'ch:1': true, 'ch:3': false });
    await show('/me/courses/sql/topic/sql-ch4', 'cm-sidebar');
    expect(q('cm-items-ch:1') && q('cm-items-ch:4')).toBeTruthy();
    expect(q('cm-items-ch:3')).toBe(null);
    // arriving back in chapter 3 (Previous: its Chapter quiz) opens it again
    await click('cm-prev');
    await ready('cm-chquiz');
    expect(q('cm-items-ch:3')).toBeTruthy();
    expect(q('cm-item-chquiz:3').getAttribute('aria-current')).toBe('page');
    await show('/me/courses/sql/sql-3-2?part=watch', 'cm-sidebar');
    expect(q('cm-items-ch:3')).toBeTruthy();
    // a broken saved value is ignored
    localStorage.setItem('nm7-sqlcourse-rows', '[1');
    await show('/me/courses/sql/sql-3-2?part=watch', 'cm-sidebar');
    expect(q('cm-items-ch:3')).toBeTruthy();
  });
  it('the menu opens scrolled to the item on screen, only when it is out of sight (D11)', async () => {
    const { scrollToCurrent } = await import('./CourseSidebar');
    const box = (top, height) => ({ getBoundingClientRect: () => ({ top, bottom: top + height, height }) });
    const list = { ...box(0, 600), scrollTop: 0 };
    scrollToCurrent(list, box(900, 40)); // below the fold: centred
    expect(list.scrollTop).toBe(900 - (600 - 40) / 2);
    const still = { ...box(0, 600), scrollTop: 50 };
    scrollToCurrent(still, box(200, 40)); // in sight: no jump
    expect(still.scrollTop).toBe(50);
    scrollToCurrent(null, null); // nothing there: nothing happens
    await show('/me/courses/sql/sql-9-1?part=practise', 'cm-sidebar');
    expect(q('cm-sidebar').querySelector('[aria-current="page"]').getAttribute('data-testid')).toBe('cm-item-sql-9-1:practise');
  });
});

describe('one item per screen and the bottom bar', () => {
  it('the course address opens the first item not done; Next unit and Previous walk the items; one screen at a time', async () => {
    await show('/me/courses/sql', 'cm-video-screen');
    expect(where.pathname).toBe('/me/courses/sql/start/what-is-sql');
    expect(all('[data-testid="cm-screen"] > *').length).toBe(1);
    expect(q('cm-prev')).toBe(null);
    expect(q('cm-next').getAttribute('href')).toBe('/me/courses/sql/start/sql-in-real-life');
    await click('cm-next');
    await ready('cm-real-life');
    expect(q('cm-video-screen')).toBe(null);
    expect(q('cm-prev').getAttribute('href')).toBe('/me/courses/sql/start/what-is-sql');
    await click('cm-next'); await ready('cm-syllabus');
    await click('cm-next'); await ready('cm-mcq');
    await click('cm-next'); await ready('cm-intro');
    expect(where.pathname).toBe('/me/courses/sql/topic/sql-ch1');
    await click('cm-next'); await ready('cm-video-screen');
    expect(where.search).toBe('?part=watch');
  });
  it('Mark as complete only on Video, readings and the Introduction; it records the steps and ticks the item', async () => {
    await show('/me/courses/sql/start/sql-in-real-life', 'cm-real-life');
    // A2: not before the reading is scrolled to its end
    expect(q('cm-mark').disabled).toBe(true);
    expect(q('cm-mark').title).toBe('Read to the end to mark it complete');
    await click('cm-mark');
    expect(q('cm-item-start:sql-in-real-life').getAttribute('data-done')).toBe(null);
    await seeEnd();
    expect(q('cm-mark').disabled).toBe(false);
    await click('cm-mark');
    expect(q('cm-mark')).toBe(null);
    expect(q('cm-marked').textContent).toBe('Marked as complete');
    expect(q('cm-item-start:sql-in-real-life').getAttribute('data-done')).toBe('true');
    // a lesson's Video records its reading and watching steps
    await show('/me/courses/sql/sql-3-2?part=watch', 'cm-video-screen');
    await wait(() => q('cm-inthis'), 'in this video');
    await click('cm-mark');
    await wait(() => steps.calls.some(([id, s]) => id === 'sql-3-2' && s === 'understand'), 'understand recorded');
    expect(steps.calls.filter(([id]) => id === 'sql-3-2').map(([, s]) => s)).toContain('intro');
    expect(steps.calls.some(([, s]) => s === 'watch')).toBe(false); // A1: watched only with real play time
    await wait(() => !q('cm-mark'), 'mark gone');
    // the Cheat sheet: marked once read to the end; MCQ practice, Coding practice, Assignment: no Mark as complete
    await show('/me/courses/sql/sql-3-2?part=cheatsheet', 'cm-cheat');
    expect(q('cm-mark').disabled).toBe(true);
    await seeEnd();
    await click('cm-mark');
    expect(steps.calls.some(([, s]) => s === 'cheatsheet')).toBe(true);
    for (const part of ['quiz', 'practise', 'assignment']) {
      await show(`/me/courses/sql/sql-3-2?part=${part}`, 'cm-bottom');
      expect(q('cm-mark')).toBe(null);
      expect(q('cm-prev')).toBeTruthy();
      expect(q('cm-next')).toBeTruthy();
    }
  });
});

describe('the screens', () => {
  it('a) Video: the Video coming soon card, Download cheat sheet, In this video and the playground; nothing that does not work', async () => {
    await show('/me/courses/sql/sql-3-2?part=watch', 'cm-video-screen');
    await ready('cm-video-soon');
    // B5 / B7: no video yet: no controls and no made-up length (no 0:00 / 6:00, no "6 mins")
    expect(q('cm-video-soon').textContent).toContain('Video coming soon');
    expect(q('cm-video-soon').textContent).toContain('Lesson 3.2');
    for (const id of ['cm-play', 'cm-time', 'cm-seek', 'cm-video-full', 'cm-lay-full', 'cm-vlen']) expect(q(id), id).toBeNull();
    expect(q('cm-video-screen').textContent).not.toMatch(/\d+ mins?|0:00/);
    // C8: no Slides, CC, Telugu / English, Captions or a second speed button; Download cheat sheet (the lesson's PDF)
    for (const id of ['cm-cc', 'cm-cc-te', 'cm-cc-en', 'cm-cc-chip', 'cm-speed-chip', 'cm-slides', 'cm-notes-pdf']) expect(q(id), id).toBeNull();
    expect(q('cm-video-screen').textContent).not.toMatch(/Slides|Captions|Telugu|English|Download notes/);
    expect(q('cm-sheet-pdf').textContent).toBe('Download cheat sheet');
    expect(q('cm-inthis').textContent).toContain('JOIN');
    // C9: the SQL playground only: no Notes or Discuss tabs, no "Try it while you watch."
    for (const id of ['cm-pg-tab-notes', 'cm-pg-tab-discuss', 'cm-discuss', 'cm-notes-none']) expect(q(id), id).toBeNull();
    expect(q('cm-pg').textContent).not.toMatch(/Notes|Discuss|Try it while you watch/);
    expect(q('cm-playground')).toBeTruthy();
    // a lesson without a video can still be marked complete
    expect(q('cm-mark').disabled).toBe(false);
    // the Start here video: no player until it is uploaded (B7); the playground starts with the first query
    await show('/me/courses/sql/start/what-is-sql', 'cm-video-screen');
    await ready('editor-stub');
    expect(q('cm-player')).toBeNull();
    expect(q('cm-video-soon')).toBeNull();
    expect(q('cm-video-screen').textContent).not.toMatch(/coming soon|\d+ mins?/);
    expect(q('editor-stub').value).toBe('SELECT name, dept FROM students;');
    expect(q('cm-inthis').textContent).toContain('train tickets');
    expect(q('cm-sheet-pdf')).toBeNull();
  });
  it('a) layout buttons: Video + playground, Video only, Full screen; the drag handle stops at its limits', async () => {
    await show('/me/courses/sql/sql-3-2?part=watch', 'cm-video-screen');
    await ready('cm-vdivider');
    const d = q('cm-vdivider');
    expect([d.getAttribute('aria-valuemin'), d.getAttribute('aria-valuemax')]).toEqual(['35', '80']);
    for (let i = 0; i < 40; i += 1) await act(async () => { q('cm-vdivider').dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true })); });
    expect(q('cm-vdivider').getAttribute('aria-valuenow')).toBe('80');
    for (let i = 0; i < 40; i += 1) await act(async () => { q('cm-vdivider').dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true })); });
    expect(q('cm-vdivider').getAttribute('aria-valuenow')).toBe('35');
    await click('cm-lay-video');
    expect(q('cm-video-screen').getAttribute('data-layout')).toBe('video');
    expect(q('cm-pg')).toBe(null);
    expect(q('cm-vdivider')).toBe(null);
    await click('cm-lay-split');
    expect(q('cm-pg')).toBeTruthy();
    expect(q('cm-lay-full')).toBeNull(); // Full screen only with a video (VideoScreen.test.jsx)
  });
  it('b) Cheat sheet, SQL in real life, the syllabus with databases (no internal labels), the Introduction', async () => {
    await show('/me/courses/sql/sql-3-2?part=cheatsheet', 'cm-cheat');
    expect(q('cm-cheat').querySelector('h1').textContent).toBeTruthy();
    expect(q('cm-mistakes').textContent).toContain('Common mistakes');
    await show('/me/courses/sql/start/sql-in-real-life', 'cm-real-life');
    expect(q('cm-real-life').textContent).toContain('Food delivery');
    expect(q('cm-real-life').textContent).toContain('Cricket league');
    await show('/me/courses/sql/start/syllabus', 'cm-syllabus');
    expect(q('cm-syl-ch-1').textContent).toContain('· College');
    expect(q('cm-syllabus').textContent).not.toMatch(/\bNew\b|\bMoved\b|to be added|moved from another chapter/);
    expect(q('cm-syllabus').querySelector('.cm-badge')).toBe(null);
    expect(q('cm-syl-exam').textContent).toContain('85%');
    await show('/me/courses/sql/topic/sql-ch3', 'cm-intro');
    await ready('ix-topic');
  });
  it('c) MCQ practice: instructions, Start, Submit with explanations, the attempts panel and the all-correct rule', async () => {
    await show('/me/courses/sql/start/quick-check', 'cm-mcq');
    expect(q('cm-mcq-count').textContent).toBe('5');
    expect(q('cm-mcq-intro').textContent).toContain('No negative marks');
    expect(q('cm-attempts')).toBe(null); // E16: no Attempts heading before the first attempt
    expect(q('cm-mcq').textContent).not.toMatch(/JOIN/);
    await click('cm-mcq-start');
    // 4 right and one left out: needs improvement, not complete
    for (const [k, j] of [[1, 1], [2, 0], [3, 1], [4, 1]]) await click(`cm-q-${k}-${j}`);
    await click('cm-mcq-submit');
    expect(q('cm-q-1').getAttribute('data-right')).toBe('true');
    expect(q('cm-q-5-explain').textContent).toContain('Not answered');
    // E16: right or wrong only; the answers and explanations wait for a pass or the 3rd attempt
    expect(q('cm-q-5-explain').textContent).not.toContain('The answer is');
    expect(host.querySelector('[data-answer]')).toBe(null);
    expect(q('cm-mcq-later')).toBeTruthy();
    expect(q('cm-att-1-state').textContent).toBe('Needs improvement');
    expect(q('cm-att-1-score').textContent).toBe('4/5');
    expect(q('cm-att-1').textContent).toContain('Passing score (5)');
    expect(q('cm-att-1').querySelector('.cm-cwu').textContent).toBe('4Correct0Wrong1Unanswered');
    await click('cm-att-1-review');
    expect(q('cm-att-1-mistakes').textContent).toContain('Why is SQL worth learning');
    expect(q('cm-att-1-later')).toBeTruthy();
    expect(q('cm-item-start:quick-check').getAttribute('data-done')).toBe(null);
    // Try again, all right: complete
    await click('cm-mcq-again');
    for (const [k, j] of [[1, 1], [2, 0], [3, 1], [4, 1], [5, 1]]) await click(`cm-q-${k}-${j}`);
    await click('cm-mcq-submit');
    expect(q('cm-att-2-state').textContent).toBe('Completed');
    expect(q('cm-q-1-explain').textContent).toMatch(/^Right\. ./); // a pass shows the explanations
    expect(host.querySelectorAll('[data-answer]')).toHaveLength(5);
    expect(q('cm-att-1-later')).toBe(null); // the open Review mistakes now has the answers
    expect(q('cm-att-1-mistakes').textContent).toMatch(/Why is SQL worth learning.*\..+/);
    expect(q('cm-item-start:quick-check').getAttribute('data-done')).toBe('true');
    // a lesson's quiz goes to the account (the server keeps the attempts)
    await show('/me/courses/sql/sql-3-2?part=quiz', 'cm-mcq');
    await click('cm-mcq-start');
    await click('cm-mcq-submit');
    await wait(() => steps.calls.some(([, s]) => s === 'quiz'), 'quiz recorded');
    await wait(() => q('cm-att-1'), 'the attempt');
    expect(q('cm-att-1-state').textContent).toBe('Needs improvement');
    expect(q('cm-att-1').querySelector('.cm-cwu').textContent).toContain('5Unanswered');
  });
  it('c) a lesson MCQ completed before attempts were kept: the Attempts panel says Completed earlier, not empty', async () => {
    // done on the old lesson page at full marks (the server keeps the step only then): the step, no attempts stored
    progress.steps = { 'sql-3-2': ['quiz'] };
    await show('/me/courses/sql/sql-3-2?part=quiz', 'cm-mcq');
    await ready('cm-mcq-done');
    expect(q('cm-mcq-done').textContent).toBe('Completed. You can practise again any time.');
    expect(q('cm-att-earlier').textContent).toBe('Completed earlier');
    expect(q('cm-attempts').querySelectorAll('li')).toHaveLength(0);
    // a new attempt shows as Attempt 01 and the line goes
    await click('cm-mcq-start');
    await click('cm-mcq-submit');
    await wait(() => q('cm-att-1'), 'the attempt');
    expect(q('cm-att-earlier')).toBe(null);
    // not complete and no attempts: no line
    progress.steps = {};
    await show('/me/courses/sql/start/quick-check', 'cm-mcq');
    expect(q('cm-att-earlier')).toBe(null);
  });
  it('d) the coding list: question, difficulty, checks x/3, score x/10, status, open arrow and the database line', async () => {
    await show('/me/courses/sql/sql-3-2?part=practise', 'cm-coding-list');
    const rows = all('.cm-qt tbody tr');
    expect(rows).toHaveLength(3); // the assignment is not in the list
    // C10: no 'Open' column heading (each arrow has its own label) and no helper line under the table
    expect(all('.cm-qt thead tr > *').map((th) => th.textContent)).toEqual(['Question', 'Difficulty', 'Checks passed', 'Score', 'Status', '']);
    expect(q('cm-coding-list').textContent).not.toMatch(/Open a question|Back returns here|Next unit moves on/);
    expect(q('cm-qrow-sql-3-2-q1-open').getAttribute('aria-label')).toBe('Open question 3.2.1 Join question 1');
    expect(rows[0].textContent).toContain('Join question 1');
    expect(q('cm-qrow-sql-3-2-q1-checks').textContent).toBe('0/3');
    expect(q('cm-qrow-sql-3-2-q1-score').textContent).toBe('0/10');
    expect(q('cm-qrow-sql-3-2-q1-status').textContent).toBe('Not started');
    expect(q('cm-qrow-sql-3-2-q3').textContent).toContain('Medium');
    await wait(() => q('cm-dbline').textContent.includes('College'), 'the database line');
    expect(q('cm-dbline').textContent).toMatch(/^Databases in this chapter: College/);
    expect(q('cm-dbline').textContent).toContain('Company'); // chapter 3: College and Company
    // E17: the address names the question by the number the student sees
    expect(q('cm-qrow-sql-3-2-q1-open').getAttribute('href')).toBe('/me/courses/sql/sql-3-2?part=practise&q=3.2.1');
    expect(q('course-mode').getAttribute('data-side')).toBe('open'); // the list keeps the sidebar
    await click(q('cm-qrow-sql-3-2-q1-open'));
    await ready('cm-workspace');
    expect(q('course-mode').getAttribute('data-side')).toBe('closed'); // an open question: it steps aside
    expect(where.search).toBe('?part=practise&q=3.2.1');
  });
  it('e) opening a question: a clear loading line (the SQL editor and the database) until the workspace is there', async () => {
    let release;
    sources.loadCourseQuestions.mockImplementationOnce(() => new Promise((r) => { release = r; }));
    await show('/me/courses/sql/sql-3-2?part=practise&q=sql-3-2-q1', 'cm-ws-loading');
    expect(q('cm-ws-loading').textContent).toBe('Loading the SQL editor and the College database...');
    expect(q('cm-ws-loading').getAttribute('aria-busy')).toBe('true');
    expect(q('cm-ws-loading').querySelector('[role="status"]')).toBeTruthy();
    await act(async () => { release(SET); });
    await ready('cm-workspace');
    expect(q('cm-ws-loading')).toBe(null);
    // the workspace's own loading (its chunk) shows the same line, never an empty box
    const src = readFileSync(join(import.meta.dirname, 'CodingScreen.jsx'), 'utf8');
    expect(src.match(/<Suspense fallback=\{<WsLoading /g)).toHaveLength(2);
  });
  it('the workspace never loads SqlProblem (its chunk carries the coding catalogs, several MB)', () => {
    for (const f of readdirSync(import.meta.dirname).filter((x) => /\.jsx?$/.test(x) && !x.includes('.test.'))) {
      expect(readFileSync(join(import.meta.dirname, f), 'utf8'), f).not.toMatch(/from '[^']*\/SqlProblem'/);
    }
  });
  it('d) a lesson without course questions: a clean coming soon card in the course layout, never the old long page', async () => {
    fixtures.questions = {};
    for (const part of ['practise', 'assignment']) {
      await show(`/me/courses/sql/sql-3-2?part=${part}`, 'cm-q-soon');
      expect(q('cm-q-soon').textContent).toContain('coming soon');
      expect(q('cm-bottom')).toBeTruthy();
      expect(q('old-long-page')).toBe(null);
    }
  });
  it('the course mode never renders the old long page (Try it, the in-course Practise, the old Assignment)', async () => {
    for (const qs of [{ 'sql-3-2': SET }, {}]) {
      fixtures.questions = qs;
      for (const part of ['practise', 'assignment']) {
        await show(`/me/courses/sql/sql-3-2?part=${part}`, 'cm-bottom');
        await act(async () => { await new Promise((r) => setTimeout(r, 30)); });
        expect(q('old-long-page'), part).toBe(null);
      }
    }
    for (const f of readdirSync(import.meta.dirname).filter((x) => /\.jsx?$/.test(x) && !x.includes('.test.'))) {
      expect(readFileSync(join(import.meta.dirname, f), 'utf8'), f).not.toMatch(/import\([^)]*(TryIt|InCoursePractise|\/Assignment)['"]/);
    }
  });
  it('e) the workspace: the one coding layout: tabs, 3 examples, constraints, the Database box, the tables, Run, a wrong Submit opens Compare, a right one solves', async () => {
    await show('/me/courses/sql/sql-3-2?part=practise&q=sql-3-2-q1', 'cm-workspace');
    expect(all('.cl-left [role="tab"]').map((b) => b.textContent)).toEqual(['Description', 'Tutorial', 'Hints', 'Discuss', 'My submissions']);
    expect(q('cm-q-title').textContent).toBe('3.2.1. Join question 1');
    expect(q('cm-q-level').textContent).toBe('Easy');
    expect(all('[data-testid^="cl-example-"]')).toHaveLength(3);
    expect(q('cl-example-1').textContent).toContain('Input');
    expect(q('cl-example-1').textContent).toContain('Output');
    expect(q('cl-example-1').textContent).toContain('Explanation');
    expect(q('cm-constraints').textContent).toContain('SQLite');
    // Input and Output are small tables (a header row and the rows), each scrolling sideways in its own box
    expect(q('cl-example-1').querySelectorAll('.cm-ex-scroll > table.cm-ex-tbl').length).toBeGreaterThanOrEqual(2);
    expect(q('cl-example-1').querySelector('.cm-ex-tbl thead th').textContent).toBe('student_id');
    expect(q('cl-example-2').querySelector('pre.cl-pre').textContent).toBe('students row 2'); // text that is not a table shows as it is
    await ready('cm-dbbox');
    await wait(() => q('cm-dbbox-uses'), 'the tables it uses');
    expect(q('cm-dbbox').textContent).toContain('A department has many students');
    expect(q('cl-divider')).toBeTruthy();
    expect(q('cl-divider-y')).toBeTruthy();
    expect(q('cm-ws-back').getAttribute('href')).toBe('/me/courses/sql/sql-3-2?part=practise');
    expect(q('cm-ws-next').getAttribute('href')).toBe('/me/courses/sql/sql-3-2?part=practise&q=3.2.2');
    expect(q('cm-ws-prev').textContent).toBe('Previous'); // the first question: Previous goes to the course unit before
    expect(q('cl-lang-fixed').textContent).toBe('SQLite'); // the one database the course runs on; no disabled coming soon ones (SCF-2)
    expect(q('cm-workspace').textContent).not.toMatch(/MySQL|Pandas \(coming soon\)/);
    for (const id of ['cl-more', 'cm-resetdb', 'cl-saved', 'cl-debug', 'cl-run', 'cl-submit']) expect(q(id), id).toBeTruthy();
    await click('cl-more');
    for (const id of ['cl-format', 'cl-copy', 'cl-reset', 'cl-full', 'cl-shortcuts', 'cl-font', 'cl-tabsize', 'cl-theme', 'cl-autocomplete', 'cl-wrap']) expect(q(id), id).toBeTruthy();
    await click('cl-more');
    expect(q('cm-bottom')).toBe(null); // the open question: no crumb, no bottom bar
    expect(q('cm-title').closest('header').hidden).toBe(true);
    // Testcase: the sample tables the query runs on (a tab per table, View schema, Back to rows)
    expect(q('cl-btab-cases').getAttribute('aria-selected')).toBe('true');
    await ready('cm-tables');
    await click('cm-schema-open');
    expect(q('cm-schema').textContent).toContain('Primary key');
    await click('cm-schema-back');
    expect(q('cm-schema')).toBe(null);
    // Tutorial (the full answer waits until solved) and Hints (one at a time)
    await click('cl-tab-tutorial');
    expect(q('cl-tutorial').textContent).toContain('Pick the columns');
    await click('cl-solution-show');
    await click('cl-solution-yes');
    expect(q('cm-answer').textContent).toContain('SELECT name, dept FROM students;');
    await click('cl-tab-hints');
    await click('cl-hint-next');
    expect(q('cl-hint-1')).toBeTruthy();
    await click('cl-tab-desc');
    // Run: Test result opens
    await type('SELECT name, dept FROM students WHERE WRONG;');
    await click('cl-run');
    expect(q('cl-btab-result').getAttribute('aria-selected')).toBe('true');
    expect(all('[role="tablist"][aria-label="Result"] .pp-case').map((b) => b.textContent)).toEqual(['Result', 'Compare']);
    // a wrong Submit: Compare opens
    await click('cl-submit');
    await wait(() => q('sq-compare'), 'Compare');
    expect(q('cm-wrong')).toBeTruthy();
    expect(q('cm-rtab-compare').getAttribute('aria-selected')).toBe('true');
    await click('cm-rtab-result');
    expect(q('cm-score').textContent).toBe('1/3 checks · 3/10');
    expect(q('cm-check-2').getAttribute('data-ok')).toBe(null);
    // a right one: Accepted, solved, the list shows it
    await type('SELECT name, dept FROM students;');
    await click('cl-submit');
    await wait(() => q('cm-verdict')?.textContent === 'Accepted', 'Accepted');
    expect(q('cm-accepted').textContent).toContain('All 3 checks passed');
    expect(q('cm-q-solved')).toBeTruthy();
    await click('cl-tab-subs');
    expect(q('cl-subs').querySelectorAll('.cl-sub')).toHaveLength(2);
    expect(q('cl-sub-1').textContent).toContain('Accepted'); // newest first
    await click('cm-ws-back');
    await ready('cm-coding-list');
    expect(q('cm-qrow-sql-3-2-q1-status').textContent).toBe('Solved');
    expect(q('cm-qrow-sql-3-2-q1-score').textContent).toBe('10/10');
  });
  it('e) the Assignment opens in the same workspace, with Previous / Next on top (never Back)', async () => {
    await show('/me/courses/sql/sql-3-2?part=assignment', 'cm-asg-card');
    expect(q('cm-bottom')).toBeTruthy();
    expect(q('cm-asg-open').getAttribute('href')).toBe('/me/courses/sql/sql-3-2?part=assignment&q=3.2.a');
    expect(q('cm-asg-card').textContent).not.toMatch(/same full-screen editor|each check shown/); // C10
    await click('cm-asg-open');
    await ready('cm-workspace');
    expect(q('cm-q-title').textContent).toContain('3.2.A');
    expect(q('cm-ws-back').getAttribute('href')).toBe('/me/courses/sql/sql-3-2?part=assignment');
    expect(q('cm-ws-prev').textContent).toBe('Previous');
    expect(q('cm-ws-next').textContent).toBe('Next');
    expect(q('cm-ws-prev').getAttribute('href')).toBe('/me/courses/sql/sql-3-2?part=practise');
    expect(q('cm-workspace').textContent).not.toMatch(/>Back</);
    expect(q('cm-ws-list')).toBe(null);
  });
  it('the Grand assignment, the Chapter quiz and f) the Course exam (locked)', async () => {
    await show('/me/courses/sql/grand/sql-ch3', 'cm-grand');
    await show('/me/courses/sql/quiz/sql-ch3', 'cm-chquiz');
    await show('/me/courses/sql/exam', 'cm-exam');
    await ready('ex-locked');
    // one crumb: "Course exam", never "Course exam > Course Exam"
    expect(q('cm-title').textContent).toBe('Course exam');
    expect(q('cm-kicker')).toBe(null);
    expect(q('cm-title').closest('header').querySelector('.cm-crumb-sep')).toBe(null);
    expect(q('cm-title').closest('header').textContent).not.toMatch(/Course Exam/);
    expect(q('ex-locked-progress').textContent).toBe('0 of 10 chapters complete');
    expect(q('ex-locked-next').getAttribute('href')).toBe('/me/courses/sql/start/what-is-sql');
    // with the server: #593's page
    exam.page = { course: 'sql', title: 'SQL', count: 30, minutes: 75, passMark: 85, practicalMarks: 2, tries: 3, used: 0, waitHours: 24, canStart: false, locked: true, chapters_done: 2, chapters_total: 10, results: [], next: { kind: 'lesson', id: 'sql-3-1', chapter: 'sql-ch3', path: '/me/courses/sql/sql-3-1', title: null } };
    await show('/me/courses/sql/exam', 'ex-locked');
    expect(q('ex-locked-progress').textContent).toBe('2 of 10 chapters complete');
    expect(q('cm-exam').textContent).toContain('Course exam is locked');
  });
});

describe('phones and links', () => {
  it('390 px: the sidebar is closed and slides in over the page; Esc and a pick close it', async () => {
    window.matchMedia = media(true);
    await show('/me/courses/sql/start/syllabus', 'cm-syllabus');
    expect(q('cm-sidebar').getAttribute('data-open')).toBe('false');
    expect(q('course-mode').getAttribute('data-phone')).toBe('true');
    await click('cm-side-toggle');
    expect(q('cm-sidebar').getAttribute('data-open')).toBe('true');
    expect(q('cm-backdrop')).toBeTruthy();
    await act(async () => { document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); });
    expect(q('cm-sidebar').getAttribute('data-open')).toBe('false');
    await click('cm-side-toggle');
    await click(q('cm-item-start:quick-check'));
    await ready('cm-mcq');
    expect(q('cm-sidebar').getAttribute('data-open')).toBe('false');
    // the Video stacks: the layout buttons (Full screen with a video), no drag handle; the playground under the video, then In this video
    await show('/me/courses/sql/sql-3-2?part=watch', 'cm-video-screen');
    expect(q('cm-lay-split') && q('cm-lay-video')).toBeTruthy();
    expect(q('cm-vdivider')).toBe(null);
    await ready('cm-pg');
    expect(q('cm-pg').compareDocumentPosition(q('cm-inthis')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    await click('cm-lay-video');
    expect(q('cm-pg')).toBe(null);
    expect(q('cm-inthis')).toBeTruthy();
  });
  it('the phone CSS: everything stacks, the sidebar is a slide-in no wider than the screen; the dashboard menu is hidden', () => {
    const css = readFileSync(join(import.meta.dirname, 'mode.css'), 'utf8');
    const phone = css.slice(css.indexOf('@media (max-width: 899px)'));
    expect(phone).toMatch(/\.cm-bottom-right \{ flex-wrap: nowrap;/); // Previous, Mark as complete and Next unit on one row
    expect(phone).toMatch(/\.cm \{ display: block; height: auto;/);
    expect(phone).toMatch(/\.cm-side \{ position: fixed;[^}]*width: min\(300px, 88vw\)/);
    expect(phone).toMatch(/\.cm-vrow, \.cm-vscreen\[data-layout="split"\] \.cm-vrow \{ grid-template-columns: minmax\(0, 1fr\)/);
    expect(css).toMatch(/\.cm-mcq \{ flex-direction: column; align-items: stretch; \}/);
    const shell = readFileSync(join(import.meta.dirname, '../../../../styles/app-shell.css'), 'utf8');
    expect(shell).toMatch(/\.app-shell\[data-phone="none"\] \.app-side \{ display: none; \}/);
    const layout = readFileSync(join(import.meta.dirname, '../../MeLayout.jsx'), 'utf8');
    expect(layout).toMatch(/phone="none"/);
    expect(layout).toMatch(/\{!courseMode && <nav aria-label="My dashboard \(tabs\)"/);
  });
  it('375 px: the question tabs scroll sideways with a fade at the edge, and a picked tab comes into sight (D13)', async () => {
    const { fadeOf, showTab } = await import('./edgeFade');
    expect(fadeOf({ scrollWidth: 300, clientWidth: 300, scrollLeft: 0 })).toBe('');
    expect(fadeOf({ scrollWidth: 480, clientWidth: 340, scrollLeft: 0 })).toBe('end');
    expect(fadeOf({ scrollWidth: 480, clientWidth: 340, scrollLeft: 70 })).toBe('start end');
    expect(fadeOf({ scrollWidth: 480, clientWidth: 340, scrollLeft: 140 })).toBe('start');
    const row = { scrollLeft: 0, getBoundingClientRect: () => ({ left: 0, right: 340 }) };
    showTab({ parentElement: row, getBoundingClientRect: () => ({ left: 380, right: 480 }) });
    expect(row.scrollLeft).toBe(156);
    const css = readFileSync(join(import.meta.dirname, 'mode.css'), 'utf8');
    expect(css).toMatch(/\.cm-tabs \{[^}]*overflow-x: auto/);
    for (const f of ['end', 'start', 'start end']) expect(css).toContain(`.cm-tabs[data-fade="${f}"] { -webkit-mask-image`);
    window.matchMedia = media(true);
    await show('/me/courses/sql/sql-3-2?part=practise&q=3.2.1', 'cm-workspace');
    expect(all('.cl-left .cl-tab').map((b) => b.textContent).pop()).toBe('My submissions');
    const lcss = readFileSync(join(import.meta.dirname, '../../../../styles/codingLayout.css'), 'utf8');
    expect(lcss).toMatch(/\.cl-tabs \{[^}]*overflow-x: auto/);
  });
  it('the coding list has one scroll area: its table never scrolls up and down by itself (D12)', () => {
    const css = readFileSync(join(import.meta.dirname, 'mode.css'), 'utf8');
    expect(css).toMatch(/\.cm-table-wrap \{ max-width: 100%; overflow-x: auto; overflow-y: hidden; \}/);
  });
  it('phones: the course top bar keeps the dashboard menu button, and its menu holds every section (D13)', () => {
    const layout = readFileSync(join(import.meta.dirname, '../../MeLayout.jsx'), 'utf8');
    expect(layout).toMatch(/<Header variant="me" minimal left=\{phoneMenu && <MenuButton phone more=\{more\} onMore=\{\(\) => setMore\(true\)\} \/>\}/);
    expect(layout).toMatch(/keys\.filter\(\(k\) => courseMode \|\| !TABS\.includes\(k\)\)/);
  });
  it('no course link goes to /me/practice: every item walked, and the course mode\'s source', async () => {
    const seen = new Set();
    const paths = ['/me/courses/sql/start/what-is-sql', '/me/courses/sql/start/sql-in-real-life', '/me/courses/sql/start/syllabus', '/me/courses/sql/start/quick-check', '/me/courses/sql/topic/sql-ch3',
      ...items.LESSON_PARTS.map((p) => `/me/courses/sql/sql-3-2?part=${p}`), '/me/courses/sql/sql-3-2?part=practise&q=sql-3-2-q1', '/me/courses/sql/sql-3-2?part=assignment&q=sql-3-2-a1', '/me/courses/sql/grand/sql-ch3', '/me/courses/sql/quiz/sql-ch3', '/me/courses/sql/exam'];
    for (const p of paths) {
      await show(p, p.includes('&q=') ? 'cm-workspace' : 'cm-bottom');
      await act(async () => { await new Promise((r) => setTimeout(r, 30)); });
      hrefs().forEach((h) => seen.add(h));
    }
    expect(seen.size).toBeGreaterThan(40);
    expect([...seen].filter((h) => h.startsWith('/me/practice'))).toEqual([]);
    for (const f of readdirSync(import.meta.dirname).filter((x) => /\.(jsx?|css)$/.test(x) && !x.includes('.test.'))) {
      expect(readFileSync(join(import.meta.dirname, f), 'utf8'), f).not.toMatch(/['"`]\/me\/practice/);
    }
  });
});

describe('question numbers in links (E17)', () => {
  it('the number the student sees, the assignment as <lesson>.a; old links by internal id still open and move to the number', async () => {
    expect(items.questionSlug({ id: 'sql-1-4-q5', display: '1.5.1', kind: 'practice' })).toBe('1.5.1');
    expect(items.questionSlug({ id: 'sql-1-4-q4', display: 'Assignment 1.5', kind: 'assignment' })).toBe('1.5.a');
    expect(items.questionSlug({ id: 'sql-x-q1', display: '', kind: 'practice' })).toBe('sql-x-q1'); // no number: the id
    const list = [{ id: 'sql-1-4-q5', display: '1.5.1', kind: 'practice' }, { id: 'sql-1-4-q6', display: '1.5.2', kind: 'practice' }];
    expect(items.questionOf(list, '1.5.2').id).toBe('sql-1-4-q6');
    expect(items.questionOf(list, 'sql-1-4-q5').id).toBe('sql-1-4-q5');
    expect(items.questionOf(list, '9.9.9')).toBe(null);
    expect(items.questionPath({ lessonId: 'sql-1-4', part: 'practise' }, list[0])).toBe('/me/courses/sql/sql-1-4?part=practise&q=1.5.1');
    // an old link opens the same question and the address becomes its number
    await show('/me/courses/sql/sql-3-2?part=practise&q=sql-3-2-q2', 'cm-workspace');
    expect(q('cm-q-title').textContent).toBe('3.2.2. Join question 2');
    expect(where.search).toBe('?part=practise&q=3.2.2');
    await show('/me/courses/sql/sql-3-2?part=assignment&q=sql-3-2-a1', 'cm-workspace');
    expect(where.search).toBe('?part=assignment&q=3.2.a');
    await show('/me/courses/sql/sql-3-2?part=assignment&q=3.2.a', 'cm-workspace');
    expect(q('cm-q-title').textContent).toContain('3.2.A');
    // an unknown number shows the list
    await show('/me/courses/sql/sql-3-2?part=practise&q=3.2.99', 'cm-coding-list');
  });
  it('every real question has a number of its own in its lesson, never another question\'s id', () => {
    const bad = [];
    for (const [f, file] of Object.entries(QUESTION_FILES)) {
      const slugs = file.questions.map((x) => items.questionSlug(x));
      if (new Set(slugs).size !== slugs.length) bad.push(`${f}: two questions share a number`);
      file.questions.forEach((x, k) => {
        if (slugs[k] === x.id) bad.push(`${f}: ${x.id} has no number`);
        if (file.questions.some((y) => y.id === slugs[k] && y !== x)) bad.push(`${f}: ${slugs[k]} is another question's id`);
      });
    }
    expect(bad).toEqual([]);
  });
});

describe('the SQL being written follows the student (E18)', () => {
  it('a question\'s code is kept (this browser in the preview build) and opens again; the playground\'s too', async () => {
    await show('/me/courses/sql/sql-3-2?part=practise&q=3.2.1', 'cm-workspace');
    await type('SELECT name FROM students;');
    expect(JSON.parse(localStorage.getItem('nm7-sqlcourse-code-v1'))['sql-3-2|sql-3-2-q1'].sql).toBe('SELECT name FROM students;');
    await show('/me/courses/sql/sql-3-2?part=practise&q=3.2.1', 'cm-workspace');
    expect(q('editor-stub').value).toBe('SELECT name FROM students;');
    // the playground beside the video
    await show('/me/courses/sql/sql-3-2?part=watch', 'cm-video-screen');
    await ready('cm-pg');
    await type('SELECT 42;');
    await show('/me/courses/sql/sql-3-2?part=watch', 'cm-video-screen');
    await ready('cm-pg');
    expect(q('editor-stub').value).toBe('SELECT 42;');
    expect(JSON.parse(localStorage.getItem('nm7-sqlcourse-code-v1'))['sql-3-2|playground'].sql).toBe('SELECT 42;');
  });
});

// CM4's question files and CM3's order, when they are in the app: every SQL lesson in the order has its questions,
// so no lesson ever shows the coming soon card once all four PRs are live
const QUESTION_FILES = import.meta.glob('../../../../content/sqlcourse/questions/*.json', { import: 'default', eager: true });
const ORDER_FILE = import.meta.glob('../../../../content/sqlcourse/order.json', { import: 'default', eager: true });
describe('the contract files', () => {
  it('SCF-2: no internal course-building labels in the course mode (New / Moved badges, "to be added", disabled coming soon databases)', () => {
    for (const f of readdirSync(import.meta.dirname).filter((x) => /\.(jsx?|css)$/.test(x) && !x.includes('.test.'))) {
      const src = readFileSync(join(import.meta.dirname, f), 'utf8');
      expect(src, f).not.toMatch(/cm-badge|'Moved'|to be added|MySQL \(coming soon\)|Pandas \(coming soon\)/);
    }
    const shared = readFileSync(join(import.meta.dirname, '../ResultTable.jsx'), 'utf8');
    expect(shared).not.toMatch(/coming soon`|\(coming soon\)/);
  });
  it.skipIf(!Object.keys(QUESTION_FILES).length)('every SQL lesson in the order has a question file with practice questions and an assignment', () => {
    const raw = Object.values(ORDER_FILE)[0];
    const order = (raw && sources.validOrder(raw)) || sources.orderFromCatalog();
    const byLesson = Object.fromEntries(Object.entries(QUESTION_FILES).map(([f, d]) => [f.split('/').pop().replace(/\.json$/, ''), d]));
    const missing = [];
    for (const ch of order.chapters) for (const l of ch.lessons) {
      const qs = byLesson[l.id]?.questions || [];
      if (!qs.some((x) => x.kind !== 'assignment') || !qs.some((x) => x.kind === 'assignment')) missing.push(l.id);
    }
    expect(missing).toEqual([]);
  });
});
