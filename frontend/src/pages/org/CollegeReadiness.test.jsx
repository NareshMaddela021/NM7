// @vitest-environment happy-dom
// College Dashboard readiness parts (Plan C, C2): the six key numbers, the department x skill grid (band colours with
// the number and a legend, "Not enough data" cells shown neutrally, a department picked filters the page), the ready
// bar, the 8-week trend line and its table, the small-group note; and on Org > Dashboard the extended "Showing"
// picker (batch, department) kept in the page address and sent to the server. Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return { ...real, API_BASE: '', http: (path) => { calls.push(path); return Promise.resolve(answer(path)); } };
});

const { ReadinessView, readinessQuery, filtersFrom, keyNumbers, changeText, trendPath } = await import('./CollegeReadiness');
const { ct } = await import('./collegeReadinessStrings');
const { default: Placement } = await import('./Placement');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const t = ct();

const cell = (score, band, label, n = 3) => ({ score, band, label, n });
const NONE = { score: null, band: 'no_data', label: 'Not enough data yet', n: 0 };
const row = (dept, n, scores, points, filter = dept) => ({
  dept, n, filter, points,
  cells: Object.fromEntries(['aptitude', 'coding', 'sql', 'resume', 'interview', 'overall'].map((k, i) => [k, scores[i] == null ? NONE : cell(scores[i], scores[i] >= 75 ? 'ready' : scores[i] >= 60 ? 'on_track' : scores[i] >= 40 ? 'building' : 'starting', 'x')])),
});
const DAYS = ['2026-10-22', '2026-10-29', '2026-11-05', '2026-11-12', '2026-11-19', '2026-11-26', '2026-12-03', '2026-12-10'];
function data(over = {}) {
  return {
    today: '2026-12-10',
    filters: { group: null, batch: null, dept: null },
    options: { groups: [{ id: 'g1', name: 'B.Tech 2026' }], batches: [2026, 2027, 2028], departments: ['CSE', 'ECE'] },
    numbers: { joined: 48, seats: 500, active: 31, avg: 61, avgOf: 44, avgChange: 3, ready: 12, atRisk: 9, weekPoints: 4820 },
    bar: [{ key: 'ready', label: 'Ready', n: 10 }, { key: 'almost', label: 'Almost', n: 14 }, { key: 'needs_work', label: 'Needs work', n: 12 }, { key: 'at_risk', label: 'At risk', n: 9 }, { key: 'no_data', label: 'Not enough data', n: 3 }],
    grid: {
      columns: [['aptitude', 'Aptitude'], ['coding', 'Coding'], ['sql', 'SQL'], ['resume', 'Resume'], ['interview', 'Interview'], ['overall', 'Overall']].map(([key, name]) => ({ key, name })),
      rows: [row('CSE', 28, [72, 80, 65, 78, null, 74], 940), row('ECE', 20, [55, 38, 50, 61, null, 52], 610)],
      total: row('All departments', 48, [65, 62, 58, 71, null, 64], 800, null),
    },
    trend: DAYS.map((day, i) => ({ day, avg: i === 0 ? null : 50 + i * 1.5, n: i === 0 ? 0 : 44 })),
    small: false,
    rules: { smallGroup: 3, atRiskBelow: 40, inactiveDays: 7, trendWeeks: 8, bands: [] },
    ...over,
  };
}
const TILES = { joined: 48, invited: 60, shared: 30, sharedPct: 63, approved: 20, ready: 25, atsAvg: 71, atsBands: { low: 5, mid: 10, high: 15 }, linkedinReady: 22, linkedinReadyPct: 46, printed: 18, readyNotPrinted: 7, shortlisted: 4 };
function answer(path) {
  if (path.includes('/readiness/dashboard')) {
    const q = new URLSearchParams(path.split('?')[1] || '');
    if (q.get('dept') === 'ECE') return data({ grid: { ...data().grid, rows: [data().grid.rows[1]], total: data().grid.rows[1] }, numbers: { ...data().numbers, joined: 20 } });
    return data();
  }
  return { tiles: TILES, insights: false, role: 'owner', group: null, groups: [{ id: 'g1', name: 'B.Tech 2026' }, { id: 'g2', name: 'B.Tech 2027' }] };
}

let root; let host; let where = '';
beforeEach(() => { calls.length = 0; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const flush = async () => { for (let i = 0; i < 6; i += 1) await act(async () => { await Promise.resolve(); }); };
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const pick = async (el, value) => { await act(async () => { el.value = value; el.dispatchEvent(new Event('change', { bubbles: true })); }); await flush(); };
const click = async (el) => { await act(async () => { el.dispatchEvent(new MouseEvent('click', { bubbles: true })); }); await flush(); };
function Where() { where = useLocation().search; return null; }
const readinessCalls = () => calls.filter((c) => c.includes('/readiness/dashboard'));

describe('readiness parts', () => {
  it('shows the six key numbers with seats, weekly change and the at-risk rule', () => {
    const html = renderToStaticMarkup(createElement(ReadinessView, { d: data() }));
    const div = document.createElement('div'); div.innerHTML = html;
    const n = (id) => div.querySelector(`[data-testid="${id}-n"]`).textContent;
    expect(n('cr-joined')).toBe('48');
    expect(div.querySelector('[data-testid="cr-joined"]').textContent).toContain('of 500 licence seats');
    expect(n('cr-active')).toBe('31');
    expect(div.querySelector('[data-testid="cr-active"]').textContent).toContain('65% of joined');
    expect(n('cr-avg')).toBe('61/100');
    expect(div.querySelector('[data-testid="cr-avg"]').textContent).toContain('Up 3 from last week');
    expect(n('cr-ready')).toBe('12');
    expect(n('cr-risk')).toBe('9');
    expect(div.querySelector('[data-testid="cr-risk"]').textContent).toContain('Below 40, or inactive 7+ days');
    expect(n('cr-points')).toBe('4,820');
    expect(changeText(t, -2)).toBe('Down 2 from last week');
    expect(changeText(t, 0)).toBe('Same as last week');
    expect(changeText(t, null)).toBe('No scores from a week ago to compare');
    expect(keyNumbers(t, { ...data().numbers, seats: null, avg: null })[0][3]).toBe('no seat limit on your plan');
    expect(keyNumbers(t, { ...data().numbers, avg: null })[2][2]).toBe('–');
  });

  it('draws the department x skill grid: numbers in band colours, a legend and neutral "Not enough data" cells', () => {
    const div = document.createElement('div');
    div.innerHTML = renderToStaticMarkup(createElement(ReadinessView, { d: data(), onDept: () => {} }));
    const table = div.querySelector('[data-testid="cr-table"]');
    expect([...table.querySelectorAll('thead th')].map((th) => th.textContent)).toEqual(['Department', 'Aptitude', 'Coding', 'SQL', 'Resume', 'Interview', 'Overall', 'Avg points']);
    const cse = table.querySelectorAll('tbody tr')[0].querySelectorAll('td');
    expect(cse[0].textContent).toBe('72'); expect(cse[0].dataset.band).toBe('on_track');
    expect(cse[1].textContent).toBe('80'); expect(cse[1].dataset.band).toBe('ready');
    expect(cse[4].textContent).toBe('Not enough data'); expect(cse[4].dataset.band).toBe('no_data');
    expect(cse[4].getAttribute('aria-label')).toBe('CSE, Interview: not enough data');
    expect(cse[0].getAttribute('aria-label')).toContain('CSE, Aptitude: 72');
    expect(cse[6].textContent).toBe('940');
    const ece = table.querySelectorAll('tbody tr')[1].querySelectorAll('td');
    expect(ece[1].dataset.band).toBe('starting'); expect(ece[0].dataset.band).toBe('building');
    expect(table.querySelector('tfoot').textContent).toContain('All departments');
    expect(table.querySelector('tfoot button')).toBeNull(); // the total row is not a filter
    const legend = div.querySelector('[data-testid="cr-legend"]').textContent;
    for (const s of ['Below 40', '40–59', '60–74', '75+', 'Not enough data']) expect(legend).toContain(s);
    expect(div.querySelector('[data-testid="cr-dept-CSE"]').getAttribute('aria-label')).toBe('Show only CSE');
  });

  it('a department picked in the grid is handed up (and picked again, cleared)', async () => {
    const got = [];
    await act(async () => root.render(createElement(ReadinessView, { d: data(), onDept: (v) => got.push(v) })));
    await click($('cr-dept-ECE'));
    expect(got).toEqual(['ECE']);
    await act(async () => root.render(createElement(ReadinessView, { d: data(), dept: 'ECE', onDept: (v) => got.push(v) })));
    expect($('cr-dept-ECE').getAttribute('aria-pressed')).toBe('true');
    await click($('cr-dept-ECE'));
    expect(got).toEqual(['ECE', '']);
  });

  it('ready bar counts with words, the trend line and its table, and the small-group note', async () => {
    await act(async () => root.render(createElement(ReadinessView, { d: data({ small: true }) })));
    expect($('cr-st-ready').textContent).toContain('Ready'); expect($('cr-st-ready').textContent).toContain('10');
    expect($('cr-st-at_risk').textContent).toContain('At risk'); expect($('cr-st-at_risk').textContent).toContain('9');
    expect($('cr-st-no_data').textContent).toContain('3');
    expect($('cr-bar').querySelector('[role="img"]').getAttribute('aria-label')).toBe('Ready 10, Almost 14, Needs work 12, At risk 9, Not enough data 3');
    const line = $('cr-trend-line').getAttribute('d');
    expect(line.startsWith('M')).toBe(true);
    expect((line.match(/[ML]/g) || []).length).toBe(7); // the first week had no snapshots: a gap, not a zero
    expect($('cr-small').textContent).toBe('Fewer than 3 students in this view, so these numbers describe very few people.');
    await click([...$('cr-trend').querySelectorAll('button')].find((b) => b.textContent === 'Table'));
    expect($('cr-trend-table').querySelectorAll('tbody tr').length).toBe(8);
    const p = trendPath([{ avg: 100 }, { avg: null }, { avg: 0 }]);
    expect(p.d).toBe('M34.0 10.0 M628.0 156.0');
  });

  it('empty view and no trend yet', () => {
    const d = data({ numbers: { joined: 0, seats: 50, active: 0, avg: null, avgOf: 0, avgChange: null, ready: 0, atRisk: 0, weekPoints: 0 }, grid: { ...data().grid, rows: [], total: null }, trend: DAYS.map((day) => ({ day, avg: null, n: 0 })) });
    const html = renderToStaticMarkup(createElement(ReadinessView, { d }));
    expect(html).toContain('No students who share with your college in this view yet.');
    expect(html).toContain('No snapshots in these 8 weeks yet.');
  });

  it('builds the query and reads the filters from the address', () => {
    expect(readinessQuery({ group: 'g1', batch: '2026', dept: 'CSE' })).toBe('?group=g1&batch=2026&dept=CSE');
    expect(readinessQuery({})).toBe('');
    expect(filtersFrom(new URLSearchParams('batch=2027&dept=ECE&org=x'))).toEqual({ group: '', batch: '2027', dept: 'ECE' });
  });
});

describe('on Org > Dashboard', () => {
  const page = (url, props = {}) => createElement(MemoryRouter, { initialEntries: [url] },
    createElement(Routes, null, createElement(Route, { path: '/org/:orgId/dashboard', element: createElement('div', null, createElement(Placement, { base: '/api/org/o1', role: 'owner', canManage: true, ...props }), createElement(Where)) })));

  it('keeps the existing parts, adds readiness, and the filters live in the address', async () => {
    await act(async () => root.render(page('/org/o1/dashboard?group=g1&batch=2026')));
    await flush();
    expect(calls).toContain('/api/org/o1/placement?group=g1');
    expect(readinessCalls()).toEqual(['/api/org/o1/readiness/dashboard?group=g1&batch=2026']);
    expect($('placement')).not.toBeNull(); expect($('pl-joined')).not.toBeNull(); expect($('pl-upgrade')).not.toBeNull();
    expect($('cr-grid')).not.toBeNull(); expect($('cr-bar')).not.toBeNull(); expect($('cr-trend')).not.toBeNull();
    expect($('pl-batch').value).toBe('2026');
    expect([...$('pl-batch').options].map((o) => o.textContent)).toEqual(['All batches', '2026', '2027', '2028']);
    expect($('pl-follow').textContent).toContain('the resume numbers further down follow the group');
    await pick($('pl-dept'), 'ECE');
    expect(where).toBe('?group=g1&batch=2026&dept=ECE');
    expect(readinessCalls().at(-1)).toBe('/api/org/o1/readiness/dashboard?group=g1&batch=2026&dept=ECE');
    expect($('cr-joined-n').textContent).toBe('20');
    await click($('pl-clear'));
    expect(where).toBe('');
    expect(readinessCalls().at(-1)).toBe('/api/org/o1/readiness/dashboard');
  });

  it('a department clicked in the grid filters the whole page', async () => {
    await act(async () => root.render(page('/org/o1/dashboard')));
    await flush();
    await click($('cr-dept-ECE'));
    expect(where).toBe('?dept=ECE');
    expect(readinessCalls().at(-1)).toBe('/api/org/o1/readiness/dashboard?dept=ECE');
    expect($('pl-dept').value).toBe('ECE');
    expect(host.querySelectorAll('[data-testid="cr-table"] tbody tr').length).toBe(1);
  });

  it('not a college: no readiness request and no new pickers', async () => {
    await act(async () => root.render(page('/org/o1/dashboard', { college: false })));
    await flush();
    expect(readinessCalls()).toEqual([]);
    expect($('cr')).toBeNull(); expect($('pl-batch')).toBeNull(); expect($('pl-joined')).not.toBeNull();
  });
});
