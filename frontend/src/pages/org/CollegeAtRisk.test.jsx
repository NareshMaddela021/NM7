// @vitest-environment happy-dom
// College Dashboard at-risk list (Plan C, C3): the nine columns and reason chips, most urgent first as the server
// sends them, "Show all", Remind (email only: the requests go to …/readiness/remind, never to the WhatsApp / SMS
// reminders), "Send reminder to all" with a confirm dialog showing the count and the page's filters, Assign plan for
// one or all, plan progress, and the readiness card a name opens (5 scores, Overall, points, streak, where points came
// from, plan progress, last active). Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return { ...real, API_BASE: '', http: (path, opts = {}) => { calls.push({ path, method: opts.method || 'GET', body: opts.body }); return Promise.resolve(answer(path, opts)); } };
});

const { default: AtRisk, AtRiskView, CardView, atRiskUrl, viewBody, lastActiveText, resultText } = await import('./CollegeAtRisk');
const { at } = await import('./collegeAtRiskStrings');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const t = at();

const row = (id, over = {}) => ({
  id, name: `Student ${id}`, dept: 'CSE', group: 'B.Tech 2026', nm7Id: `NM7-26-${id}`, overall: 32, band: 'starting', label: 'Getting started',
  points: 1240, weekPoints: 15, lastActive: '2026-12-01', inactiveDays: 9,
  reasons: [{ key: 'inactive', days: 9, label: 'Inactive 9 days' }, { key: 'weak', skill: 'sql', score: 28, label: 'SQL 28' }, { key: 'no_resume', label: 'No resume' }, { key: 'mock_missed', label: 'Mock test missed' }],
  urgency: 40, plan: null, remindedAt: null, canRemind: true, ...over,
});
function list(over = {}) {
  return {
    today: '2026-12-10', filters: { group: null, batch: null, dept: null }, total: 30,
    rows: [row('m1'), row('m2', { overall: null, band: 'no_data', inactiveDays: null, reasons: [{ key: 'inactive', days: null, label: 'No activity yet' }], canRemind: false, remindedAt: Date.UTC(2026, 11, 9), plan: { id: 'p2', kind: 'catchup', pct: 35, day: 5, status: 'active', end: '2026-12-19' } })],
    can: { remind: true, assign: true },
    rules: { atRiskBelow: 40, inactiveDays: 7, remindGapDays: 3, planDays: 14, show: 25 },
    ...over,
  };
}
const CARD = {
  id: 'm1', name: 'Student m1', dept: 'CSE', group: 'B.Tech 2026', roll: '21A01', nm7Id: 'NM7-26-m1', lastActive: '2026-12-01', inactiveDays: 9, weekPoints: 15,
  remindedAt: null, canRemind: true, atRisk: true, reasons: [{ key: 'weak', skill: 'sql', score: 28, label: 'SQL 28' }],
  readiness: {
    day: '2026-12-10',
    skills: [['aptitude', 'Aptitude', 45, 'building'], ['coding', 'Coding', 38, 'starting'], ['sql', 'SQL', 28, 'starting'], ['resume', 'Resume', 62, 'on_track'], ['interview', 'Interview', null, 'no_data']].map(([key, name, score, band]) => ({ key, name, score, band, label: 'x' })),
    overall: { score: 43, band: 'building', label: 'Building up' }, points: { total: 1240, week: 15 }, streak: { current: 0 },
    sources: [{ source: 'coding', points: 800 }, { source: 'mcq', points: 440 }, { source: 'essay', points: 0 }],
  },
  points: { total: 1240, week: 15 }, streak: 2,
  plan: { id: 'p1', kind: 'catchup', title: '14-day catch-up plan: SQL and Coding', skills: [], start: '2026-12-06', end: '2026-12-19', status: 'active', pct: 21, tasks: { done: 2, total: 14 }, daily: { done: 4, total: 14 }, day: 5, days: [], dailyPath: '/me/practice/daily' },
};

let state = list();
function answer(path, opts) {
  if (opts.method === 'POST' && path.endsWith('/remind')) return { sent: 1, queued: 0, skipped: 0, reasons: {}, quiet: false };
  if (opts.method === 'POST' && path.endsWith('/remind-all')) return { sent: 28, queued: 0, skipped: 2, reasons: {}, quiet: false, count: 30 };
  if (opts.method === 'POST' && path.includes('/plans')) return { assigned: 29, skipped: 1, reasons: {}, ids: [] };
  if (opts.method === 'DELETE') return { id: 'p1', status: 'stopped' };
  if (path.includes('/students/')) return CARD;
  if (path.includes('/at-risk')) return state;
  return {};
}

let root; let host;
beforeEach(() => { calls.length = 0; state = list(); host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const flush = async () => { for (let i = 0; i < 6; i += 1) await act(async () => { await Promise.resolve(); }); };
const $ = (id) => document.querySelector(`[data-testid="${id}"]`);
const click = async (el) => { await act(async () => { el.dispatchEvent(new MouseEvent('click', { bubbles: true })); }); await flush(); };
const posts = () => calls.filter((c) => c.method !== 'GET');

describe('at-risk list', () => {
  it('draws the nine columns, the reason chips and the actions', () => {
    const div = document.createElement('div');
    div.innerHTML = renderToStaticMarkup(createElement(AtRiskView, { d: list() }));
    const table = div.querySelector('[data-testid="ar-table"]');
    expect([...table.querySelectorAll('thead th')].map((th) => th.textContent)).toEqual(['Student', 'Department', 'nm7 ID', 'Readiness', 'Total points', 'This week', 'Last active', 'Why', 'Actions']);
    const first = div.querySelector('[data-testid="ar-row-m1"]');
    const cells = [...first.querySelectorAll('td')].map((td) => td.textContent);
    expect(first.querySelector('th').textContent).toContain('Student m1');
    expect(cells.slice(0, 6)).toEqual(['CSE', 'NM7-26-m1', '32', '1,240', '15', '9 days ago']);
    expect(first.querySelector('.ar-score').dataset.band).toBe('starting');
    expect([...first.querySelectorAll('.ar-chips li')].map((li) => li.textContent)).toEqual(['Inactive 9 days', 'SQL 28', 'No resume', 'Mock test missed']);
    expect(first.querySelector('[data-testid="ar-remind-m1"]')).not.toBeNull();
    expect(first.querySelector('[data-testid="ar-assign-m1"]')).not.toBeNull();
    const second = div.querySelector('[data-testid="ar-row-m2"]');
    expect(second.textContent).toContain('Not enough data');
    expect(second.textContent).toContain('Never');
    expect(second.querySelector('[data-testid="ar-reminded-m2"]').textContent).toBe('Reminded');
    expect(second.querySelector('[data-testid="ar-plan-m2"]').textContent).toBe('Plan 35%');
    expect(second.querySelector('[data-testid="ar-assign-m2"]')).toBeNull();
    expect(div.querySelector('[data-testid="ar-total"]').textContent).toBe('30 students');
    expect(div.querySelector('[data-testid="ar-show-all"]').textContent).toBe('Show all 30');
    expect(div.querySelector('[data-testid="ar-email-only"]').textContent).toContain('by email only');
  });

  it('a viewer sees the list without actions; nobody at risk says so', () => {
    const viewer = renderToStaticMarkup(createElement(AtRiskView, { d: list({ can: { remind: false, assign: false } }) }));
    expect(viewer).not.toContain('ar-remind-m1');
    expect(viewer).not.toContain('ar-remind-all');
    expect(viewer).not.toContain('ar-assign');
    const none = renderToStaticMarkup(createElement(AtRiskView, { d: list({ total: 0, rows: [] }) }));
    expect(none).toContain('Nobody is at risk in this view.');
    expect(none).not.toContain('ar-remind-all');
  });

  it('helpers: request address, body, last active and the result line', () => {
    expect(atRiskUrl('/api/org/o1', { group: 'g1', batch: '2026', dept: 'CSE' })).toBe('/api/org/o1/readiness/at-risk?group=g1&batch=2026&dept=CSE');
    expect(atRiskUrl('/api/org/o1', {}, true)).toBe('/api/org/o1/readiness/at-risk?limit=5000');
    expect(viewBody({ group: '', batch: '2027', dept: 'ECE' })).toEqual({ group: null, batch: 2027, dept: 'ECE' });
    expect(lastActiveText(t, 0)).toBe('Today'); expect(lastActiveText(t, 1)).toBe('Yesterday'); expect(lastActiveText(t, null)).toBe('Never');
    expect(resultText(t, { sent: 3, skipped: 1, queued: 0 })).toBe('Sent 3. Skipped 1.');
    expect(resultText(t, { sent: 0, skipped: 0, queued: 4 })).toBe('Queued 4 for 9 AM. Skipped 0.');
    expect(resultText(t, { assigned: 2, skipped: 1 })).toBe('Assigned 2. Skipped 1.');
  });
});

describe('actions on the Dashboard', () => {
  const filters = { group: 'g1', batch: '2026', dept: 'CSE' };

  it('Remind sends one email reminder; never the WhatsApp / SMS reminders', async () => {
    await act(async () => root.render(createElement(AtRisk, { base: '/api/org/o1', filters })));
    await flush();
    expect(calls[0].path).toBe('/api/org/o1/readiness/at-risk?group=g1&batch=2026&dept=CSE');
    await click($('ar-remind-m1'));
    expect(posts()).toEqual([{ path: '/api/org/o1/readiness/remind', method: 'POST', body: { ids: ['m1'] } }]);
    expect(calls.some((c) => c.path.includes('wa-reminders'))).toBe(false);
  });

  it('Send reminder to all asks first, showing the count, then sends with the page filters', async () => {
    await act(async () => root.render(createElement(AtRisk, { base: '/api/org/o1', filters })));
    await flush();
    await click($('ar-remind-all'));
    expect(posts()).toEqual([]);
    expect($('ar-confirm-text').textContent).toContain('This emails 30 students in this view');
    expect($('ar-confirm-ok').textContent).toBe('Send to 30');
    await click($('ar-confirm-ok'));
    expect(posts()).toEqual([{ path: '/api/org/o1/readiness/remind-all', method: 'POST', body: { group: 'g1', batch: 2026, dept: 'CSE' } }]);
    expect($('ar-confirm-text')).toBeNull();
    expect(calls.some((c) => c.path.includes('wa-reminders'))).toBe(false);
  });

  it('Assign plan for one and for all, each after a confirm', async () => {
    await act(async () => root.render(createElement(AtRisk, { base: '/api/org/o1', filters })));
    await flush();
    await click($('ar-assign-m1'));
    expect($('ar-confirm-text').textContent).toContain('14-day plan of nm7 lessons and practice');
    await click($('ar-confirm-ok'));
    await click($('ar-assign-all'));
    expect($('ar-confirm-ok').textContent).toBe('Assign to 30');
    await click($('ar-confirm-ok'));
    expect(posts()).toEqual([
      { path: '/api/org/o1/readiness/plans', method: 'POST', body: { ids: ['m1'] } },
      { path: '/api/org/o1/readiness/plans/all', method: 'POST', body: { group: 'g1', batch: 2026, dept: 'CSE' } },
    ]);
  });

  it('Show all asks for every row', async () => {
    await act(async () => root.render(createElement(AtRisk, { base: '/api/org/o1', filters: {} })));
    await flush();
    await click($('ar-show-all'));
    expect(calls.at(-1).path).toBe('/api/org/o1/readiness/at-risk?limit=5000');
  });

  it('a name opens the readiness card; a plan can be stopped', async () => {
    await act(async () => root.render(createElement(AtRisk, { base: '/api/org/o1', filters: {} })));
    await flush();
    await click($('ar-open-m1'));
    expect(calls.some((c) => c.path === '/api/org/o1/readiness/students/m1')).toBe(true);
    expect($('ar-card')).not.toBeNull();
    await click($('ar-stop'));
    expect(posts()).toEqual([{ path: '/api/org/o1/readiness/plans/p1', method: 'DELETE', body: undefined }]);
  });
});

describe('readiness card for the TPO', () => {
  it('shows the 5 scores, Overall, points, streak, where points came from, plan progress and last active', () => {
    const div = document.createElement('div');
    div.innerHTML = renderToStaticMarkup(createElement(CardView, { c: CARD, canStop: true, onStop: () => {} }));
    const q = (id) => div.querySelector(`[data-testid="${id}"]`).textContent;
    expect(q('ar-card-overall')).toContain('43');
    expect(q('ar-card-aptitude')).toContain('45'); expect(q('ar-card-coding')).toContain('38'); expect(q('ar-card-sql')).toContain('28');
    expect(q('ar-card-resume')).toContain('62'); expect(q('ar-card-interview')).toContain('Not enough data');
    expect(q('ar-card-points')).toContain('1,240'); expect(q('ar-card-week')).toContain('15'); expect(q('ar-card-streak')).toContain('2 days');
    expect(q('ar-card-sources')).toContain('Coding800'); expect(q('ar-card-sources')).toContain('Aptitude and technical MCQs440');
    expect(q('ar-card-sources')).not.toContain('Essays');
    expect(q('ar-card-plan')).toContain('14-day catch-up plan: SQL and Coding');
    expect(q('ar-card-plan')).toContain('Day 5 of 14 · 2 of 14 tasks done · Daily practice on 4 of 14 days');
    expect(div.textContent).toContain('Last active: 9 days ago');
    expect(div.textContent).toContain('NM7-26-m1');
    expect(div.querySelector('[data-testid="ar-stop"]')).not.toBeNull();
    const none = renderToStaticMarkup(createElement(CardView, { c: { ...CARD, readiness: null, plan: null } }));
    expect(none).toContain('No readiness snapshot yet.');
    expect(none).toContain('No plan assigned.');
  });
});
