// @vitest-environment happy-dom
// Org > Student practice (PR E): the overview tiles, the combined college grid, weakest topics and mock averages,
// the students table and its filters (sent to the server), paging, the CSV button (same filters), the privacy line,
// and the flag gating (Campus feature, colleges, not viewers). Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
const saved = [];
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return { ...real, API_BASE: '', http: (path) => { calls.push(path); return Promise.resolve(answer(path)); } };
});
vi.mock('../builder/resumePdf', () => ({ savePdf: (blob, name) => { saved.push(name); return Promise.resolve('saved'); } }));

const { default: StudentPractice, Overview, PRIVACY_LINE, practiceQuery, showsPractice, StudentsTable } = await import('./StudentPractice');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const TODAY = '2026-12-08';
const add = (day, n) => new Date(Date.parse(`${day}T00:00:00Z`) + n * 864e5).toISOString().slice(0, 10);
function grid() {
  const start = add(TODAY, -1 - 52 * 7);
  const weeks = Array.from({ length: 53 }, (_, w) => Array.from({ length: 7 }, (_, d) => {
    const date = add(start, w * 7 + d);
    if (date > TODAY) return null;
    return date === TODAY ? { date, count: 40, points: 380, level: 3, students: 12, sources: [{ source: 'mcq', count: 40, points: 80 }] } : { date, count: 0, points: 0, level: 0, students: 0 };
  }));
  return { start, end: TODAY, weeks, months: [{ week: 4, label: 'Jan' }] };
}
const OVERVIEW = {
  today: TODAY,
  overview: { joined: 48, activeWeek: 21, totalPoints: 15420, placementReady: 9, quiet: 11, withMock: 30 },
  grid: grid(),
  weakTopics: [{ key: 'aptitude:time-work', label: 'Aptitude: Time and work', pct: 31, students: 14, answered: 120, right: 37 }],
  mocks: [{ testId: 'tcs-nqt', name: 'TCS NQT-style test', students: 22, average: 57.4, ready: 8 }],
  branches: ['CSE', 'ECE'],
  groups: [{ id: 'g1', name: 'B.Tech 2026' }, { id: 'g2', name: 'B.Tech 2027' }],
  rules: { readyPct: 60, quietDays: 14 },
  courses: { students: 12, avgLessons: 4.5, hardest: [{ lesson: 'sql-3-3', students: 5, avgTries: 3.2 }, { lesson: 'sql-9-9', students: 3, avgTries: 1 }, { lesson: 'excel-9-1', students: 4, avgTries: 2.5 }, { lesson: 'dsa-13-6', students: 4, avgTries: 2.4 }, { lesson: 'web-8-3', students: 3, avgTries: 2 }] },
  privacy: 'from the server',
};
const ROWS = [
  { id: 'm1', name: 'Asha Rao', roll: '21A01', branch: 'CSE', group: 'B.Tech 2026', points: 1240, weekPoints: 90, streak: 6, lastActive: TODAY, mockAvg: 72, mockTests: 2, strongest: { key: 'sql:joins', label: 'SQL: Joins', pct: 90 }, weakest: { key: 'coding:graphs-bfs-dfs', label: 'Coding: Graphs (BFS and DFS)', pct: 20 }, lessons: 4, ready: true, quiet: false, active: true },
  { id: 'm2', name: 'Ravi Kumar', roll: '21A02', branch: 'ECE', group: 'B.Tech 2026', points: 0, weekPoints: 0, streak: 0, lastActive: null, mockAvg: null, mockTests: 0, strongest: null, weakest: null, ready: false, quiet: true, active: false },
];
function answer(path) {
  if (path.includes('/students?')) {
    const q = new URLSearchParams(path.split('?')[1]);
    const rows = q.get('status') === 'quiet' ? ROWS.filter((r) => r.quiet) : ROWS;
    return { rows, total: rows.length === 2 ? 60 : rows.length, page: Number(q.get('page') || 1), size: 25, pages: rows.length === 2 ? 3 : 1 };
  }
  return OVERVIEW;
}

let root; let host;
beforeEach(() => { calls.length = 0; saved.length = 0; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); vi.useRealTimers(); });
const flush = async () => { for (let i = 0; i < 5; i += 1) await act(async () => { await Promise.resolve(); }); };
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const pick = async (id, value) => {
  const el = $(id);
  await act(async () => { el.value = value; el.dispatchEvent(new Event('change', { bubbles: true })); });
  await flush();
};
const students = () => calls.filter((c) => c.includes('/students?'));

describe('student practice page', () => {
  it('shows the overview, the college grid, weakest topics, mock averages and the privacy line', async () => {
    await act(async () => root.render(createElement(StudentPractice, { orgId: 'org1' })));
    await flush();
    expect(calls[0]).toBe('/api/org/org1/practice-insights');
    expect($('sp-joined').textContent).toBe('48');
    expect($('sp-active').textContent).toBe('21');
    expect($('sp-points').textContent).toBe('15,420');
    expect($('sp-ready').textContent).toBe('9');
    expect($('sp-quiet').textContent).toBe('11');
    expect($('sp-overview').textContent).toContain('Mock average 60% or more');
    expect($('sp-overview').textContent).toContain('Quiet for 14+ days');
    // the combined grid: 53 weeks, today's square shaded by the share of students active
    const g = $('activity-grid');
    expect(g.getAttribute('aria-label')).toBe('College practice activity in the last year');
    expect(g.querySelector(`[data-date="${TODAY}"]`).dataset.level).toBe('3');
    expect($('sp-weak').textContent).toContain('Aptitude: Time and work');
    expect($('sp-weak').textContent).toContain('31%');
    expect($('sp-mocks').textContent).toContain('TCS NQT-style test');
    expect($('sp-mocks').textContent).toContain('57%');
    expect($('sp-privacy').textContent).toContain(PRIVACY_LINE);
    expect(PRIVACY_LINE).toMatch(/Practice data only/);
    expect(PRIVACY_LINE).toMatch(/Never resumes, applications, email addresses/);
    // the table: practice columns only
    const head = [...$('sp-table').querySelectorAll('th')].map((th) => th.textContent);
    expect(head).toEqual(['Name', 'Points', 'Streak', 'Last active', 'Mock avg', 'Strongest topic', 'Weakest topic', 'Lessons']);
    expect([...$('sp-table').querySelectorAll('[data-label="Lessons"]')].map((td) => td.textContent)).toEqual(['4', '—']);
    // nm7 Courses: students in a course and the hardest lessons by name (an unknown id shows as it is)
    expect($('sp-course-line').textContent).toBe('12 students in a course · 4.5 lessons finished on average');
    const hard = [...$('sp-hardest').querySelectorAll('li')].map((li) => li.textContent);
    expect(hard[0]).toBe('SQL 3.3 LEFT JOIN3.2 runs · 5 students');
    expect(hard[1]).toContain('sql-9-9');
    expect(hard[2]).toBe('Excel 9.1 What a pivot does2.5 runs · 4 students'); // E3: Excel lessons too
    expect(hard[3]).toBe('DSA 13.6 Dijkstra2.4 runs · 4 students'); // DSA, visually lessons too
    expect(hard[4]).toBe('Web 8.3 XSS2 runs · 3 students'); // How the web works and APIs lessons too (W3)
    expect(host.textContent).not.toMatch(/@|resume link|Applications/);
    expect($('sp-table').textContent).toContain('SQL: Joins (90%)');
    expect($('sp-table').textContent).toContain('Never');
  });

  it('sends the filters to the server and pages through the table', async () => {
    await act(async () => root.render(createElement(StudentPractice, { orgId: 'org1' })));
    await flush();
    expect(students()[0]).toBe('/api/org/org1/practice-insights/students?page=1&size=25');
    expect($('sp-pager').textContent).toContain('Page 1 of 3');
    await act(async () => { host.querySelector('[data-testid="sp-pager"] button:last-child').click(); });
    await flush();
    expect(students().at(-1)).toContain('page=2');
    await pick('sp-status', 'quiet');
    expect(students().at(-1)).toBe('/api/org/org1/practice-insights/students?status=quiet&page=1&size=25');
    expect([...host.querySelectorAll('[data-testid="sp-row"]')].length).toBe(1);
    await pick('sp-branch', 'ECE');
    await pick('sp-sort', 'mockAvg');
    expect(students().at(-1)).toBe('/api/org/org1/practice-insights/students?branch=ECE&status=quiet&sort=mockAvg&page=1&size=25');
  });

  it('the CSV button downloads with the same filters', async () => {
    const fetched = [];
    globalThis.fetch = vi.fn((url) => { fetched.push(url); return Promise.resolve({ ok: true, blob: () => Promise.resolve(new Blob(['Name\n'])) }); });
    await act(async () => root.render(createElement(StudentPractice, { orgId: 'org1' })));
    await flush();
    await pick('sp-status', 'ready');
    await act(async () => { $('sp-csv').click(); });
    await flush();
    expect(fetched).toEqual(['/api/org/org1/practice-insights/students.csv?status=ready']);
    expect(saved[0]).toMatch(/^student_practice_\d{4}-\d{2}-\d{2}\.csv$/);
  });
});

describe('pieces', () => {
  it('overview tiles and an empty table', () => {
    const html = renderToStaticMarkup(createElement(Overview, { o: OVERVIEW.overview, rules: OVERVIEW.rules }));
    expect(html).toContain('Placement-ready');
    expect(html).toContain('Includes never practised');
    expect(renderToStaticMarkup(createElement(StudentsTable, { rows: [] }))).toContain('No students match.');
  });

  it('builds the query with only the filters set', () => {
    expect(practiceQuery({})).toBe('');
    expect(practiceQuery({ group: 'g1', q: ' asha ', branch: 'CSE', status: 'all', sort: 'points' })).toBe('group=g1&q=asha&branch=CSE');
    expect(practiceQuery({ status: 'ready', sort: 'name', page: 2, size: 25 })).toBe('status=ready&sort=name&page=2&size=25');
  });

  it('flag gating: only colleges with the feature on, never viewers', () => {
    const home = { type: 'college', role: 'coordinator', features: { practiceInsights: true } };
    expect(showsPractice(home)).toBe(true);
    expect(showsPractice({ ...home, role: 'owner' })).toBe(true);
    expect(showsPractice({ ...home, type: 'institute' })).toBe(true);
    expect(showsPractice({ ...home, features: { practiceInsights: false } })).toBe(false);
    expect(showsPractice({ ...home, features: {} })).toBe(false);
    expect(showsPractice({ ...home, type: 'skill_centre' })).toBe(false);
    expect(showsPractice({ ...home, role: 'viewer' })).toBe(false);
    expect(showsPractice(null)).toBe(false);
  });
});
