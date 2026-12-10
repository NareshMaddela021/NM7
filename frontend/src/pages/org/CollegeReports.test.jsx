// @vitest-environment happy-dom
// Reports and exports on the college Dashboard (Plan C, C5): the PDF and CSV buttons follow what the server allows
// (viewers get the PDF and numbers, not the student CSV), the NAAC / NIRF-friendly numbers are counts only and say
// they are nm7 activity data, the downloads carry the page's group, batch and department, the Monday email switch
// shows only for staff who get it, and the card sits on Org > Dashboard for colleges only. Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
let reportsAnswer;
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return { ...real, API_BASE: '', http: (path, opts = {}) => { calls.push([path, opts.method || 'GET', opts.body]); return answer(path, opts); } };
});

const { ReportsView, reportFiles, statRows, default: CollegeReports } = await import('./CollegeReports');
const { rp, RP_STRINGS } = await import('./collegeReportStrings');
const { default: Placement } = await import('./Placement');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const t = rp();
const STATS = {
  students: 42, seats: 100, active: 30, activePct: 71, ready: 9, readyPct: 21,
  bands: [
    { key: 'ready', label: 'Placement ready', n: 9, pct: 21 }, { key: 'on_track', label: 'On track', n: 12, pct: 29 },
    { key: 'building', label: 'Building up', n: 10, pct: 24 }, { key: 'starting', label: 'Getting started', n: 6, pct: 14 },
    { key: 'no_data', label: 'Not enough data yet', n: 5, pct: 12 },
  ],
  departments: [{ dept: 'CSE', students: 30, active: 22, ready: 8, readyPct: 27, avg: 61 }, { dept: 'ECE', students: 12, active: 8, ready: 1, readyPct: 8, avg: 49 }],
  activities: { recent: 640, year: 5120, days: 1800, plans: 7, sprints: 60 },
  note: 'nm7 activity data, not official placement figures.',
};
const data = (over = {}) => ({
  today: '2026-12-10', filters: { group: null, batch: null, dept: null },
  can: { pdf: true, csv: true, stats: true }, stats: STATS,
  weekly: { eligible: true, on: true, when: 'Mondays from 9 AM IST', lastSent: '2026-12-07T03:45:00+00:00' }, ...over,
});

function answer(path, opts = {}) {
  if (path.includes('/readiness/weekly-email')) return Promise.resolve({ ...data().weekly, on: opts.body.on });
  if (path.includes('/readiness/reports')) return reportsAnswer();
  if (path.includes('/readiness/dashboard')) return Promise.resolve(null);
  if (path.includes('/readiness/at-risk') || path.endsWith('/sprints')) return Promise.reject(Object.assign(new Error('x'), { status: 404 }));
  return Promise.resolve({ tiles: { joined: 48, invited: 60, shared: 30, sharedPct: 63, approved: 20, ready: 25, atsAvg: 71, atsBands: { low: 5, mid: 10, high: 15 }, linkedinReady: 22, linkedinReadyPct: 46, printed: 18, readyNotPrinted: 7, shortlisted: 4 }, insights: false, role: 'owner', group: null, groups: [] });
}

let root; let host; let fetched;
beforeEach(() => {
  calls.length = 0; fetched = [];
  reportsAnswer = () => Promise.resolve(data());
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  globalThis.fetch = vi.fn(async (url) => { fetched.push(url); return { ok: true, blob: async () => new Blob(['x']) }; });
  URL.createObjectURL = vi.fn(() => 'blob:x'); URL.revokeObjectURL = vi.fn();
});
afterEach(() => { act(() => root.unmount()); host.remove(); });
const flush = async () => { for (let i = 0; i < 6; i += 1) await act(async () => { await Promise.resolve(); }); };
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const text = (html) => html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
const draw = (el) => renderToStaticMarkup(createElement(MemoryRouter, null, el));
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
const ready = async (sel) => { for (let i = 0; i < 20 && !host.querySelector(sel); i += 1) await flush(); return host.querySelector(sel); };

describe('the Reports card', () => {
  it('shows the PDF and CSV buttons, the counts-only numbers with their label, and the Monday email switch', () => {
    const html = draw(createElement(ReportsView, { d: data() }));
    const words = text(html);
    for (const id of ['rp-pdf', 'rp-csv', 'rp-stats-csv', 'rp-measures', 'rp-depts', 'rp-weekly-switch', 'rp-weekly-last']) expect(html).toContain(`data-testid="${id}"`);
    expect(words).toContain('Download PDF');
    expect(words).toContain('Export CSV');
    expect(words).toContain('nm7 activity data, not official placement figures');
    expect(words).toContain('42 of 100 seats');
    expect(words).toContain('9 (21%)');
    expect(words).toContain('Readiness: Getting started 6 (14%)');
    expect(words).toContain('Drive prep sprint places, this academic year 60');
    expect(words).toContain('CSE 30 22 8 (27%) 61');
    expect(words).toContain('Email only');
  });

  it('a viewer gets the PDF and numbers but not the student CSV; no switch for staff who do not get the email', () => {
    const html = draw(createElement(ReportsView, { d: data({ can: { pdf: true, csv: false, stats: true }, weekly: { eligible: false, on: false } }) }));
    expect(html).toContain('data-testid="rp-pdf"');
    expect(html).not.toContain('data-testid="rp-csv"');
    expect(html).not.toContain('data-testid="rp-weekly"');
    expect(html).toContain('data-testid="rp-stats-csv"');
  });

  it('no students in the view: says so, with zero counts', () => {
    const empty = { ...STATS, students: 0, active: 0, activePct: 0, ready: 0, readyPct: 0, departments: [], bands: STATS.bands.map((b) => ({ ...b, n: 0, pct: 0 })) };
    const html = draw(createElement(ReportsView, { d: data({ stats: empty }) }));
    expect(text(html)).toContain(t('rp.noStudents'));
    expect(html).not.toContain('data-testid="rp-depts"');
  });

  it('the download paths carry the group, batch and department', () => {
    const f = reportFiles('/api/org/o1', { group: 'g1', batch: '2027', dept: 'CSE' }, '2026-12-10');
    expect(f.pdf).toEqual(['/api/org/o1/readiness/report.pdf?group=g1&batch=2027&dept=CSE', 'readiness_report_2026-12-10.pdf']);
    expect(f.csv[0]).toBe('/api/org/o1/readiness/export.csv?group=g1&batch=2027&dept=CSE');
    expect(f.stats[1]).toBe('readiness_stats_2026-12-10.csv');
    expect(reportFiles('/api/org/o1', {}, 'd').csv[0]).toBe('/api/org/o1/readiness/export.csv');
    expect(statRows(t, STATS).map((r) => r[0]).slice(0, 3)).toEqual(['students', 'active', 'ready']);
  });

  it('downloads the PDF and CSV for the page filters and turns the Monday email off', async () => {
    await act(async () => root.render(createElement(CollegeReports, { base: '/api/org/o1', filters: { group: 'g1', batch: '2027', dept: 'CSE' } })));
    expect(await ready('[data-testid="rp-pdf"]')).not.toBeNull();
    expect(calls[0][0]).toBe('/api/org/o1/readiness/reports?group=g1&batch=2027&dept=CSE');
    await click($('rp-pdf'));
    expect(fetched).toContain('/api/org/o1/readiness/report.pdf?group=g1&batch=2027&dept=CSE');
    await click($('rp-csv'));
    expect(fetched).toContain('/api/org/o1/readiness/export.csv?group=g1&batch=2027&dept=CSE');
    await click($('rp-stats-csv'));
    expect(fetched).toContain('/api/org/o1/readiness/stats.csv?group=g1&batch=2027&dept=CSE');
    reportsAnswer = () => Promise.resolve(data({ weekly: { ...data().weekly, on: false } }));
    await click($('rp-weekly-switch'));
    expect(calls.find((c) => c[1] === 'PUT')).toEqual(['/api/org/o1/readiness/weekly-email', 'PUT', { on: false }]);
    expect($('rp-weekly-switch').checked).toBe(false);
  });

  it('not a college (404): nothing is drawn', async () => {
    reportsAnswer = () => Promise.reject(Object.assign(new Error('no'), { status: 404 }));
    await act(async () => root.render(createElement(CollegeReports, { base: '/api/org/o1', filters: {} })));
    await flush();
    expect($('rp')).toBeNull();
    expect(host.querySelector('[role="alert"]')).toBeNull();
  });

  it('Placement asks for reports only for a college', async () => {
    const page = (props) => createElement(MemoryRouter, { initialEntries: ['/org/o1/dashboard?dept=CSE'] },
      createElement(Routes, null, createElement(Route, { path: '/org/:orgId/dashboard', element: createElement(Placement, { base: '/api/org/o1', role: 'owner', canManage: true, ...props }) })));
    await act(async () => root.render(page({ college: false })));
    await flush();
    expect(calls.map((c) => c[0]).filter((p) => p.includes('/readiness/reports'))).toEqual([]);
    expect($('rp')).toBeNull();
    expect($('pl-joined')).not.toBeNull();
  });

  it('English strings only, Telugu and Hindi fall back', () => {
    expect(RP_STRINGS.te).toEqual({}); expect(RP_STRINGS.hi).toEqual({});
    expect(rp('te')('rp.title')).toBe('Reports and exports');
  });
});
