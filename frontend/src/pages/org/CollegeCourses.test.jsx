// @vitest-environment happy-dom
// nm7 Courses for colleges (PR L4), the Courses section of Student practice: the per-course numbers (started,
// average complete, quiz average, assignments, exam pass rate or "No exam yet"), the filters (sent to the server),
// the assigned courses with their behind counts, one assignment's students (behind first, expected by today),
// assigning a course with a deadline and week-by-week chapters (the body sent), viewers without the button, and the
// section hiding itself when the server says it is not for this viewer. Fake data only.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
let fail = null;
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return {
    ...real,
    http: (path, opts = {}) => {
      calls.push({ path, method: opts.method || 'GET', body: opts.body });
      if (fail) return Promise.reject(fail);
      return Promise.resolve(answer(path, opts));
    },
  };
});

const { default: CollegeCourses, AssignDetail, CollegeCoursesView, CourseTable, coursesQuery } = await import('./CollegeCourses');
const { ct } = await import('./collegeCourseStrings');
const t = ct('en');
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const TODAY = '2026-12-16';
const OVERVIEW = {
  today: TODAY,
  students: 48,
  options: { groups: [{ id: 'g1', name: 'B.Tech 2026' }, { id: 'g2', name: 'B.Tech 2027' }], batches: [2026, 2027], departments: ['CSE', 'ECE'] },
  courses: [
    { course: 'sql', name: 'SQL', lessons: 60, students: 48, started: 30, avgPct: 22, quizAvg: 74, quizStudents: 25, assignmentsSubmitted: 120, assignmentsPassed: 96, examTook: 8, examPassed: 6, examPassRate: 75 },
    { course: 'dsa', name: 'DSA', lessons: 83, students: 48, started: 4, avgPct: 2, quizAvg: null, quizStudents: 0, assignmentsSubmitted: 0, assignmentsPassed: 0, examTook: 0, examPassed: 0, examPassRate: null },
    { course: 'git', name: 'Git', lessons: 32, students: 48, started: 0, avgPct: 0, quizAvg: null, quizStudents: 0, assignmentsSubmitted: 0, assignmentsPassed: 0, examTook: 0, examPassed: 0, examPassRate: null },
  ],
  assignments: [{ id: 'a1', course: 'sql', name: 'SQL', start: '2026-12-01', deadline: '2027-01-31', status: 'running', weekly: { opens: '2026-12-01', perWeek: 1 }, unlock: { 1: '2026-12-01', 2: '2026-12-08' }, group: 'g1', groups: ['B.Tech 2026'], batch: 2026, dept: 'CSE', assigned: 30, avgPct: 18, behind: 7, finished: 1 }],
  catalog: [{ id: 'sql', name: 'SQL', lessons: 60, chapters: [1, 2] }, { id: 'dsa', name: 'DSA', lessons: 83, chapters: [1] }],
  canManage: true,
  rules: { minDays: 7, maxAhead: 365, maxPerWeek: 5, examPass: 85 },
};
const DETAIL = {
  ...OVERVIEW.assignments[0],
  today: TODAY,
  lessons: 60,
  canManage: true,
  stats: { quizAvg: 70, examTook: 2, examPassRate: 50 },
  students: [
    { id: 'm1', name: 'Student A', roll: '21A01', branch: 'CSE', group: 'B.Tech 2026', done: 3, total: 60, pct: 5, expected: 9, behind: true, overdue: false, finished: false, quizAvg: 60, assignments: 2, examPassed: null },
    { id: 'm2', name: 'Student B', roll: '21A02', branch: 'CSE', group: 'B.Tech 2026', done: 12, total: 60, pct: 20, expected: 9, behind: false, overdue: false, finished: false, quizAvg: 90, assignments: 8, examPassed: true },
  ],
};
let overview = OVERVIEW;
function answer(path, opts) {
  if (opts.method === 'POST') return { ...DETAIL, id: 'a2', assigned: 30, notice: { sent: 30 } };
  if (path.includes('/assignments/')) return DETAIL;
  return overview;
}

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const flush = async () => { for (let i = 0; i < 5; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const change = async (el, value) => {
  await act(async () => {
    const proto = el.tagName === 'SELECT' ? window.HTMLSelectElement.prototype : window.HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, el.type === 'checkbox' ? 'checked' : 'value').set.call(el, value);
    el.dispatchEvent(new window.Event(el.type === 'checkbox' ? 'click' : 'change', { bubbles: true }));
  });
};

beforeEach(() => {
  calls.length = 0;
  fail = null;
  overview = OVERVIEW;
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the numbers (pure)', () => {
  it('per course: started, average complete, quiz average, assignments and exam pass rate', () => {
    const html = renderToStaticMarkup(<CourseTable t={t} courses={OVERVIEW.courses} />);
    expect(html).toContain('30 of 48');
    expect(html).toContain('74%');
    expect(html).toContain('120');
    expect(html).toContain('96 passed');
    expect(html).toContain('75%');
    expect(html).toContain('6 of 8 passed');
    expect(html).toContain('No exam yet'); // DSA: nobody took it
    expect(html).not.toContain('data-testid="cc-course-git"'); // nobody started: folded away
  });
  it('the filter query leaves empty values out', () => {
    expect(coursesQuery({ group: 'g1', batch: '2026', dept: 'CSE' })).toBe('group=g1&batch=2026&dept=CSE');
    expect(coursesQuery({})).toBe('');
  });
  it('one assignment: behind first, expected by today, the chapter dates', () => {
    const html = renderToStaticMarkup(<AssignDetail t={t} d={DETAIL} onBack={() => {}} onEdit={() => {}} onDelete={() => {}} />);
    expect(html.indexOf('Student A')).toBeLessThan(html.indexOf('Student B'));
    expect(html).toContain('data-behind="true"');
    expect(html).toContain('On pace');
    expect(html).toContain('3 of 60');
    expect(html).toContain('Chapter 2: 8 Dec');
  });
  it('a viewer gets no Assign button', () => {
    const html = renderToStaticMarkup(<CollegeCoursesView t={t} d={{ ...OVERVIEW, canManage: false }} f={{ group: '', batch: '', dept: '' }} setF={() => {}} />);
    expect(html).not.toContain('data-testid="cc-new"');
    expect(html).toContain('data-testid="cc-behind-a1"');
  });
});

describe('the section', () => {
  it('loads, filters on the server, opens an assignment and assigns a course with weekly chapters', async () => {
    await act(async () => { root.render(<CollegeCourses orgId="org 1" />); });
    await flush();
    expect(calls[0].path).toBe('/api/org/org%201/courses');
    expect(q('cc-count').textContent).toBe('48 students in this view');
    expect(q('cc-behind-a1').textContent).toBe('7');
    await change(q('cc-dept'), 'ECE');
    await flush();
    expect(calls.at(-1).path).toBe('/api/org/org%201/courses?dept=ECE');
    // open an assignment
    await act(async () => { host.querySelector('.cc-pick').click(); });
    await flush();
    expect(calls.at(-1).path).toBe('/api/org/org%201/courses/assignments/a1');
    expect(q('cc-d-behind').textContent).toBe('7');
    await act(async () => { q('cc-back').click(); });
    // assign
    await act(async () => { q('cc-new').click(); });
    expect(q('cc-f-dept').textContent).toContain('ECE'); // the filter's department goes with it
    await change(q('cc-course'), 'dsa');
    await change(q('cc-deadline'), '2027-02-28');
    await act(async () => { q('cc-weekly').click(); });
    await change(q('cc-opens'), '2027-01-04');
    await change(q('cc-per-week'), '2');
    await act(async () => { q('cc-form').dispatchEvent(new window.Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    const post = calls.find((c) => c.method === 'POST');
    expect(post.path).toBe('/api/org/org%201/courses/assignments');
    expect(post.body).toEqual({ course: 'dsa', deadline: '2027-02-28', group: null, batch: null, dept: 'ECE', weekly: { opens: '2027-01-04', perWeek: 2 } });
  });
  it('hides itself when the server says it is not for this viewer', async () => {
    fail = Object.assign(new Error('Not found'), { status: 404 });
    await act(async () => { root.render(<CollegeCourses orgId="o1" />); });
    await flush();
    expect(host.innerHTML).toBe('');
  });
});
