// @vitest-environment happy-dom
// Org > Test hall (PR T): the set-up form (adding and removing sections moves the live totals; a level the bank can't
// fill is named), Live (the counts, one row per student, the refresh every 30 seconds, extra time for one student),
// Results (the ranked rows the server sends, Export Excel through the browser writer, Share scores) and a viewer who
// can look but not act. The server decides which students show (only those who share). Fake data only.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
let shared = false;
let manage = true;
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return { ...real, API_BASE: '', http: (path, opts = {}) => { calls.push([path, opts.method || 'GET', opts.body]); return Promise.resolve(answer(path, opts)); } };
});

const { SetupForm, LiveView, ResultsView } = await import('./TestHall');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const CATALOG = [
  { key: 'quant', name: 'Quantitative aptitude', marks: 1, minutesEach: 1, max: 50, bank: { easy: 30, medium: 30, hard: 30 } },
  { key: 'logical', name: 'Logical reasoning', marks: 1, minutesEach: 1, max: 50, bank: { easy: 30, medium: 30, hard: 2 } },
  { key: 'coding', name: 'Coding', marks: 10, minutesEach: 20, max: 4, bank: { easy: 6, medium: 4, hard: 0 } },
];
const DATA = {
  catalog: CATALOG, canManage: true, canExport: true,
  levels: [{ key: 'easy', name: 'Easy' }, { key: 'medium', name: 'Medium' }, { key: 'hard', name: 'Hard' }, { key: 'mixed', name: 'Mixed' }],
  options: { groups: [{ id: 'g1', name: 'B.Tech 2026' }, { id: 'g2', name: 'B.Tech 2027' }], batches: [2026, 2027], departments: ['CSE', 'ECE'] },
  rules: { minMinutes: 10, maxMinutes: 300, tabLimits: [3, 5] },
};
const LIVE = {
  counts: { started: 2, submitted: 1, inProgress: 1, flagged: 1, notStarted: 3 }, refreshSeconds: 30, canManage: true,
  rows: [
    { id: 'm1', name: 'Asha Rao', roll: '21A01', group: 'B.Tech 2026', status: 'in_progress', seconds: 600, tab: 2, flagged: true, flags: [{ label: 'Left the tab 2 times' }] },
    { id: 'm2', name: 'Ravi Kumar', roll: '21A02', group: 'B.Tech 2026', status: 'submitted', seconds: 1500, tab: 0, flagged: false, flags: [] },
  ],
};
const results = () => ({
  canManage: manage, test: { shared }, columns: [{ key: 'quant', name: 'Quantitative aptitude' }, { key: 'coding', name: 'Coding' }],
  stats: { average: 15, averagePct: 50, highest: 24, highestPct: 80, cutoff: 40, clearedPct: 50, flagged: 1, submitted: 2, invited: 5 },
  rows: [
    { id: 'm2', rank: 1, name: 'Ravi Kumar', roll: '21A02', dept: 'CSE', score: 24, max: 30, pct: 80, seconds: 1500, flags: [], sections: [{ key: 'quant', score: 4, max: 10 }, { key: 'coding', score: 20, max: 20 }] },
    { id: 'm1', rank: 2, name: 'Asha Rao', roll: '21A01', dept: 'CSE', score: 6, max: 30, pct: 20, seconds: 1700, flags: [{ label: 'Left the tab 3 times' }], sections: [{ key: 'quant', score: 6, max: 10 }, { key: 'coding', score: 0, max: 20 }] },
  ],
});
const EXPORT = { name: 'Mid-term', head: ['Rank', 'Name'], rows: [[1, "'=cmd"]] };

function answer(path, opts) {
  if (path.endsWith('/live')) return LIVE;
  if (path.endsWith('/extra-time')) return { ok: true };
  if (path.endsWith('/export')) return EXPORT;
  if (path.endsWith('/share')) { shared = opts.body.on; return { shared }; }
  if (path.endsWith('/results')) return results();
  return null;
}

let root; let host;
beforeEach(() => { calls.length = 0; shared = false; manage = true; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const flush = async () => { for (let i = 0; i < 6; i += 1) await act(async () => { await Promise.resolve(); }); };
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const $$ = (id) => host.querySelectorAll(`[data-testid="${id}"]`);
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
const pick = async (el, v) => {
  await act(async () => {
    const proto = el.tagName === 'SELECT' ? window.HTMLSelectElement.prototype : window.HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, v);
    el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true }));
  });
  await flush();
};
const show = async (el) => { await act(async () => { root.render(el); }); await flush(); };
const tot = () => ['sections', 'questions', 'time', 'marks'].map((k) => $(`th-tot-${k}`).textContent);

describe('set up', () => {
  it('adding and removing sections moves the live totals; the saved body has the sections', async () => {
    const onSave = vi.fn();
    await show(<SetupForm data={DATA} onSave={onSave} />);
    expect(tot()).toEqual(['2', '20', '20 min', '20']);
    expect($('th-sec-logical')).toBeTruthy();
    await click($('th-add-section'));
    expect($('th-sec-coding')).toBeTruthy();
    expect(tot()).toEqual(['3', '24', '100 min', '60']);
    await pick($('th-sec-count-2'), '2');
    expect(tot()).toEqual(['3', '22', '60 min', '40']);
    expect($('th-add-section')).toBeNull();
    await click($('th-sec-remove-0'));
    expect(tot()).toEqual(['2', '12', '50 min', '30']);
    await pick($('th-name'), 'Mid-term');
    await act(async () => { $('th-form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    expect(onSave.mock.calls[0][0].sections).toEqual([{ key: 'logical', count: 10, level: 'mixed' }, { key: 'coding', count: 2, level: 'mixed' }]);
  });

  it('names a level the bank cannot fill', async () => {
    await show(<SetupForm data={DATA} onSave={() => {}} />);
    await pick($('th-sec-level-1'), 'hard');
    expect($('th-short-logical').textContent).toContain('2');
    expect($('th-short-quant')).toBeNull();
  });
});

describe('live', () => {
  it('shows the counts and rows, refreshes every 30 seconds, gives one student extra time', async () => {
    let tick = null; let every = 0;
    const timer = (fn, ms) => { tick = fn; every = ms; return 1; };
    const toast = vi.fn();
    await show(<LiveView orgId="o1" testId="t1" toast={toast} timer={timer} />);
    expect($('th-n-started').textContent).toContain('2');
    expect($('th-n-flagged').textContent).toContain('1');
    expect($$('th-live-row')).toHaveLength(2);
    expect(host.textContent).toContain('Left the tab 2 times');
    expect(every).toBe(30000);
    const before = calls.filter(([p]) => p.endsWith('/live')).length;
    await act(async () => { tick(); });
    await flush();
    expect(calls.filter(([p]) => p.endsWith('/live')).length).toBe(before + 1);
    expect($('th-extra-m2')).toBeNull();
    await click($('th-extra-m1'));
    await pick($('th-extra-minutes'), '15');
    await act(async () => { $('th-extra-give').closest('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    expect(calls.find(([p]) => p.endsWith('/extra-time'))).toEqual(['/api/org/o1/test-hall/t1/extra-time', 'POST', { id: 'm1', minutes: 15 }]);
    expect(toast).toHaveBeenCalled();
  });
});

describe('results', () => {
  it('shows the ranked rows with section scores and flags; Export Excel and Share scores', async () => {
    const save = vi.fn(() => Promise.resolve());
    await show(<ResultsView orgId="o1" testId="t1" toast={() => {}} canExport save={save} />);
    const rows = $$('th-res-row');
    expect(rows).toHaveLength(2);
    expect(rows[0].textContent).toContain('Ravi Kumar');
    expect(rows[0].textContent).toContain('20/20');
    expect(rows[1].textContent).toContain('Left the tab 3 times');
    expect($('th-n-cleared').textContent).toContain('50%');
    await click($('th-export'));
    expect(save).toHaveBeenCalledWith(EXPORT);
    await click($('th-share'));
    expect(calls.find(([p]) => p.endsWith('/share'))).toEqual(['/api/org/o1/test-hall/t1/share', 'POST', { on: true }]);
    expect($('th-shared').textContent).toMatch(/shared/i);
  });

  it('a viewer sees the results but cannot export or share', async () => {
    manage = false;
    const save = vi.fn();
    await show(<ResultsView orgId="o1" testId="t1" toast={() => {}} canExport={false} save={save} />);
    expect($$('th-res-row')).toHaveLength(2);
    expect($('th-export')).toBeNull();
    expect($('th-share')).toBeNull();
    expect(calls.every(([, m]) => m === 'GET')).toBe(true);
  });
});
