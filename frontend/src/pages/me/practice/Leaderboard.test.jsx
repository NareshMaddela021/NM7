// @vitest-environment happy-dom
// Leaderboard (/me/practice/leaderboard): the This week / This month / All time tabs ask the server for that period,
// the branch and year filters go to the server too, my own row is pinned on top (with its rank, or without one when
// hidden), rows show only name, college, branch and year with rank and points, the "Hide me from leaderboards" tick
// saves the setting with its consent line, not-verified and no-college states show no names, and the all-colleges
// ranking says what my college still needs. Fake people only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
let board;
let settings;
const CONSENT = 'Show me on Nm7 leaderboards: my name, college, branch, year of passing and practice points are shown.';
const ROWS = [
  { rank: 1, name: 'Ravi Kumar', college: 'Fake Engineering College', branch: 'Mechanical', year: 2027, points: 50, me: false },
  { rank: 2, name: 'Asha Rao', college: 'Fake Engineering College', branch: 'Computer Science (CSE)', year: 2027, points: 30, me: true },
  { rank: 2, name: 'Kiran Das', college: 'Fake Engineering College', branch: 'Computer Science (CSE)', year: 2028, points: 30, me: false },
];
const okBoard = (over = {}) => ({
  state: 'ok', college: { id: 'org-1', name: 'Fake Engineering College' }, period: 'week', start: '2026-12-07', end: '2026-12-08',
  hidden: false, consentText: CONSENT, rows: ROWS, me: ROWS[1], total: 3, branches: ['Computer Science (CSE)', 'Mechanical'],
  years: [2027, 2028], filters: { branch: null, year: null }, lastWeek: null, ...over,
});

vi.mock('../../../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    LIVE: true,
    http: vi.fn(async (url, opts = {}) => {
      calls.push({ url, method: opts.method || 'GET', body: opts.body });
      if (url.startsWith('/api/me/leaderboard?')) return board(url);
      if (url === '/api/me/leaderboard/colleges') {
        return { start: '2026-11-09', end: '2026-12-08', minActive: 20, days: 30, rows: [{ rank: 1, college: 'Other Fake College', active: 31, average: 84.5 }], mine: { rank: null, college: 'Fake Engineering College', active: 12, average: 40, needed: 8 } };
      }
      if (url === '/api/me/leaderboard/settings' && opts.method === 'PUT') { settings = { hidden: opts.body.hidden, consentText: CONSENT }; return settings; }
      if (url === '/api/me/leaderboard/settings') return settings;
      return {};
    }),
  };
});

const { default: Leaderboard } = await import('./Leaderboard');
const L = await import('../../../lib/leaderboard');

let host; let root;
const q = (sel) => document.querySelector(sel);
const qa = (sel) => [...document.querySelectorAll(sel)];
const flush = async () => { await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const click = async (el) => { await act(async () => { (typeof el === 'string' ? q(el) : el).click(); }); await flush(); };
const choose = async (sel, value) => {
  const el = q(sel);
  await act(async () => {
    Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set.call(el, value);
    el.dispatchEvent(new Event('change', { bubbles: true }));
  });
  await flush();
};
const show = async () => { await act(async () => { root.render(<MemoryRouter><Leaderboard /></MemoryRouter>); }); await flush(); await flush(); };
const boardCalls = () => calls.filter((c) => c.url.startsWith('/api/me/leaderboard?')).map((c) => c.url);

beforeEach(() => {
  calls.length = 0;
  settings = { hidden: false, consentText: CONSENT };
  board = () => okBoard();
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Leaderboard page', () => {
  it('shows my college board with my own row pinned on top, and rows with only name, college, branch and year', async () => {
    await show();
    expect(boardCalls()[0]).toBe('/api/me/leaderboard?period=week');
    const pinned = q('[data-testid="lb-pinned"]');
    expect(pinned.textContent).toContain('Asha Rao');
    expect(pinned.textContent).toContain('You');
    expect(pinned.dataset.me).toBe('true');
    expect(q('[data-testid="lb-pinned-line"]').textContent).toBe('Rank 2 of 3');
    const rows = qa('[data-testid="lb-row"]');
    expect(rows.map((r) => r.querySelector('.lb-rank').textContent)).toEqual(['1', '2', '2']);
    expect(rows[0].textContent).toBe('1Ravi KumarFake Engineering College · Mechanical · 202750 points');
  });

  it('the tabs ask for this month and all time', async () => {
    await show();
    expect(q('[data-testid="lb-tab-week"]').getAttribute('aria-selected')).toBe('true');
    await click('[data-testid="lb-tab-month"]');
    expect(q('[data-testid="lb-tab-month"]').getAttribute('aria-selected')).toBe('true');
    await click('[data-testid="lb-tab-all"]');
    expect(boardCalls()).toEqual(['/api/me/leaderboard?period=week', '/api/me/leaderboard?period=month', '/api/me/leaderboard?period=all']);
  });

  it('the branch and year filters go to the server, and a pinned row outside the filter has no rank', async () => {
    await show();
    board = (url) => (url.includes('branch=') ? okBoard({ rows: [ROWS[0]], me: { ...ROWS[1], rank: null }, total: 1 }) : okBoard());
    await choose('[data-testid="lb-branch"]', 'Mechanical');
    expect(boardCalls().at(-1)).toBe('/api/me/leaderboard?period=week&branch=Mechanical');
    expect(qa('[data-testid="lb-row"]')).toHaveLength(1);
    expect(q('[data-testid="lb-pinned"] .lb-rank').textContent).toBe('-');
    expect(q('[data-testid="lb-pinned-line"]').textContent).toMatch(/Not in this filter/);
    await choose('[data-testid="lb-year"]', '2027');
    expect(boardCalls().at(-1)).toBe('/api/me/leaderboard?period=week&branch=Mechanical&year=2027');
  });

  it('Hide me from leaderboards saves the setting with the consent line and reloads the board', async () => {
    await show();
    expect(q('[data-testid="lb-consent"]').textContent).toContain(CONSENT);
    const toggle = q('[data-testid="lb-hide-toggle"]');
    expect(toggle.checked).toBe(false);
    board = () => okBoard({ hidden: true, rows: [ROWS[0], { ...ROWS[2], rank: 2 }], me: { ...ROWS[1], rank: null }, total: 2 });
    await click(toggle);
    expect(calls.find((c) => c.method === 'PUT')).toEqual({ url: '/api/me/leaderboard/settings', method: 'PUT', body: { hidden: true } });
    expect(q('[data-testid="lb-hide-toggle"]').checked).toBe(true);
    expect(q('[data-testid="lb-pinned-line"]').textContent).toBe('You are hidden. Only you see your 30 points.');
    expect(qa('[data-testid="lb-row"]').map((r) => r.textContent).join()).not.toContain('Asha Rao');
  });

  it('a student who has not chosen yet is hidden, and unticking agrees to be shown', async () => {
    settings = { hidden: true, consentText: CONSENT };
    await show();
    expect(q('[data-testid="lb-hide-toggle"]').checked).toBe(true);
    expect(q('[data-testid="lb-consent"]').textContent).toMatch(/^You are hidden/);
    await click('[data-testid="lb-hide-toggle"]');
    expect(calls.find((c) => c.method === 'PUT').body).toEqual({ hidden: false });
  });

  it('no college and not verified show no names', async () => {
    board = () => okBoard({ state: 'unverified', rows: [], me: null, total: 0 });
    await show();
    expect(q('[data-testid="lb-unverified"]').textContent).toContain('Fake Engineering College');
    expect(qa('[data-testid="lb-row"]')).toHaveLength(0);
    act(() => root.unmount());
    root = createRoot(host);
    board = () => okBoard({ state: 'no_college', college: null, rows: [], me: null, total: 0 });
    await show();
    expect(q('[data-testid="lb-no-college"]')).not.toBeNull();
  });

  it('the all-colleges ranking says what my college still needs', async () => {
    await show();
    expect(q('[data-testid="lb-college-rows"]').textContent).toContain('Other Fake College');
    expect(q('[data-testid="lb-my-college"]').textContent).toBe('Fake Engineering College has 12 active students. It needs 20 to be ranked: 8 more.');
  });

  it('shows last week’s top from the snapshot', async () => {
    board = () => okBoard({ lastWeek: { start: '2026-11-30', end: '2026-12-06', rows: [{ ...ROWS[0], rank: 1 }] } });
    await show();
    expect(q('[data-testid="lb-last-week"]').textContent).toContain('Ravi Kumar');
  });
});

describe('lib/leaderboard', () => {
  it('builds the query and lines', () => {
    expect(L.boardQuery({ period: 'nope', branch: '', year: '' })).toBe('period=week');
    expect(L.boardQuery({ period: 'all', branch: 'Civil', year: 2026 })).toBe('period=all&branch=Civil&year=2026');
    expect(L.branchYear({ branch: 'Civil', year: null })).toBe('Civil');
    expect(L.collegeLine({ rank: 3, college: 'Fake College', active: 25 })).toBe('Fake College is ranked 3 with 25 active students.');
    expect(L.pinnedLine({ me: { rank: null, points: 0 }, hidden: false }, 'this month')).toBe('No points this month yet. Practise to get on the board.');
    expect(L.points(1)).toBe('1 point');
  });
});
