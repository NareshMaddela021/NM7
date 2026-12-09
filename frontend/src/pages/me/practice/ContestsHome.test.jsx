// @vitest-environment happy-dom
// Contests home (/me/practice/contests): the next contest with the server's countdown, Register (free, until the
// start), Show as Anonymous, Cancel registration, closed after the start, the 10-minute site notice, the rules, this
// week's list (letter, level and points only before the start) and past contests with my rank. Fake data only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
let overview;
let beginner = () => ({ contest: null });
let record = () => ({});

const NEXT = {
  id: 'coding-2026-12-13', kind: 'coding', title: 'Weekly Coding Contest', when: 'Sun 13 Dec, 8:00 pm IST', minutes: 90,
  phase: 'upcoming', secondsToStart: 2 * 86400 + 4 * 3600 + 30, secondsLeft: 0, registered: false, anonymous: false, canRegister: true, registeredCount: 1240,
};
const OUTLINE = [
  { id: 'coding-2026-12-13:p1', letter: 'A', level: 'easy', points: 3 },
  { id: 'coding-2026-12-13:p2', letter: 'B', level: 'medium', points: 4 },
];
const RULES = ['Solve as many problems as you can in 90 minutes.', 'Pasting is turned off in the contest editor.'];
const base = (over = {}) => ({
  rules: RULES, schedule: 'Every Sunday, 8:00 to 9:30 pm IST', next: NEXT, thisWeek: OUTLINE, alert: null,
  past: [{ id: 'coding-2026-12-06', title: 'Weekly Coding Contest', when: 'Sun 6 Dec, 8:00 pm IST', myRank: 12, myScore: 7 }], ...over,
});

vi.mock('../../../services/http', async (real) => ({
  ...(await real()),
  LIVE: true,
  http: vi.fn(async (url, opts = {}) => {
    calls.push({ url, method: opts.method || 'GET', body: opts.body });
    if (url === '/api/me/contests') return overview();
    if (url === '/api/contests/beginner') return beginner();
    if (url.startsWith('/api/me/contest-record')) return record();
    return {};
  }),
}));

const { default: ContestsHome } = await import('./ContestsHome');

let host; let root;
const q = (sel) => document.querySelector(sel);
const qa = (sel) => [...document.querySelectorAll(sel)];
const flush = async () => { await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const click = async (sel) => { await act(async () => { q(sel).click(); }); await flush(); await flush(); };
const show = async () => { await act(async () => { root.render(<MemoryRouter><ContestsHome /></MemoryRouter>); }); await flush(); await flush(); };

beforeEach(() => {
  calls.length = 0;
  overview = () => base();
  record = () => ({});
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Contests home', () => {
  it('shows the next contest with the countdown, the rules and this week\'s outline only', async () => {
    await show();
    expect(q('[data-testid="ct-next"]').textContent).toContain('Sun 13 Dec, 8:00 pm IST');
    expect(q('[data-testid="ct-countdown"]').textContent).toBe('Starts in 2 days 4 h');
    expect(q('[data-testid="ct-next"]').textContent).toContain('1,240 registered');
    const rows = qa('[data-testid="ct-prow"]');
    expect(rows.map((r) => r.textContent)).toEqual(['AEasy problemEasy3 points', 'BMedium problemMedium4 points']);
    expect(rows[0].querySelector('a')).toBeNull();
    expect(qa('[data-testid="ct-rules"] li').map((l) => l.textContent)).toEqual(RULES);
    expect(q('[data-testid="ct-past-row"]').textContent).toContain('Your rank: 12');
    expect(q('[data-testid="ct-past-row"]').getAttribute('href')).toBe('/me/practice/contests/coding-2026-12-06');
  });

  it('registers for free, then offers Show as Anonymous and Cancel registration', async () => {
    await show();
    overview = () => base({ next: { ...NEXT, registered: true } });
    await click('[data-testid="ct-register"]');
    expect(calls.find((c) => c.method === 'POST')).toEqual({ url: '/api/me/contests/coding-2026-12-13/register', method: 'POST', body: { anonymous: false } });
    expect(q('[data-testid="ct-registered"]').textContent).toContain('email you an hour before');
    await click('[data-testid="ct-anon"]');
    expect(calls.find((c) => c.method === 'PUT')).toEqual({ url: '/api/me/contests/coding-2026-12-13/settings', method: 'PUT', body: { anonymous: true } });
    await click('[data-testid="ct-unregister"]');
    expect(calls.some((c) => c.method === 'DELETE' && c.url === '/api/me/contests/coding-2026-12-13/register')).toBe(true);
  });

  it('closes registration at the start and shows the site notice 10 minutes before', async () => {
    overview = () => base({
      next: { ...NEXT, phase: 'live', secondsToStart: 0, secondsLeft: 3600, canRegister: false },
      alert: { contest: 'coding-2026-12-13', text: 'Your contest starts in 10 minutes.' },
    });
    await show();
    expect(q('[data-testid="ct-register"]')).toBeNull();
    expect(q('[data-testid="ct-closed"]').textContent).toContain('Registration closed');
    expect(q('[data-testid="ct-countdown"]').textContent).toBe('Ends in 1 h 00 min');
    expect(q('[data-testid="ct-alert"]').textContent).toContain('starts in 10 minutes');
    expect(q('[data-testid="ct-alert"] a').getAttribute('href')).toBe('/me/practice/contests/coding-2026-12-13');
  });

  it('shows the Beginner Contest card, which links to its own page', async () => {
    beginner = () => ({ contest: { id: 'beginner-2026-12-12', title: 'Beginner Contest, 12 Dec 2026', startAt: Date.UTC(2026, 11, 12, 12, 30), endAt: Date.UTC(2026, 11, 12, 13, 30),
      minutes: 60, phase: 'upcoming', secondsToStart: 3 * 86400, secondsLeft: 0, eligible: true, registered: false, canRegister: true, outline: [], problems: [] } });
    await show();
    expect(calls.some((c) => c.url === '/api/contests/beginner')).toBe(true);
    expect(q('[data-testid="bc-title"]').textContent).toBe('Beginner Contest, 12 Dec 2026');
    expect(q('[data-testid="bc-open"]').getAttribute('href')).toBe('/me/practice/contests/beginner');
    expect(q('[data-testid="bc-register"]')).not.toBeNull();
    beginner = () => ({ contest: null });
  });

  it('shows my own contest rating and badges with a link to my past contests (C3)', async () => {
    record = () => ({ rating: { rating: 1243, contests: 3, best: 1250, rated: true }, counts: { top10: 2, top100: 0, streak4: 1 }, past: [], more: false });
    await show();
    expect(calls.some((c) => c.url === '/api/me/contest-record')).toBe(true);
    expect(q('[data-testid="cr-rating"]').textContent).toBe('1243');
    expect(q('[data-testid="cr-badges"]').textContent).toContain('Top 10% x 2');
    expect(q('[data-testid="ct-record-link"]').getAttribute('href')).toBe('/me/practice/contests/past');
  });

  it('says when no contest is planned', async () => {
    overview = () => base({ next: null, thisWeek: [], past: [] });
    await show();
    expect(q('[data-testid="ct-none"]').textContent).toContain('Every Sunday, 8:00 to 9:30 pm IST');
    expect(q('[data-testid="ct-past"]').textContent).toContain('No past contests yet');
  });

  it('opens an Aptitude Sprint and an SQL Challenge on their own pages (C2 registers them on load)', async () => {
    overview = () => base({
      next: { ...NEXT, id: 'aptitude-2026-12-16', kind: 'aptitude', title: 'Aptitude Sprint', phase: 'live', secondsLeft: 600, registered: true },
      alert: { contest: 'aptitude-2026-12-16', kind: 'aptitude', phase: 'live', text: 'Your contest has started. Good luck!' },
      past: [{ id: 'sql-2026-12-05', kind: 'sql', title: 'SQL Challenge', when: 'Sat 5 Dec, 8:00 pm IST', myRank: 3, myScore: 9 },
        { id: 'coding-2026-12-06', kind: 'coding', title: 'Weekly Coding Contest', when: 'Sun 6 Dec, 8:00 pm IST', myRank: 12, myScore: 7 }],
    });
    await show();
    expect(q('[data-testid="ct-open"]').getAttribute('href')).toBe('/me/practice/contests/aptitude-2026-12-16/sprint');
    expect(q('.ct-alert-go').getAttribute('href')).toBe('/me/practice/contests/aptitude-2026-12-16/sprint');
    expect(qa('[data-testid="ct-past-row"]').map((a) => a.getAttribute('href'))).toEqual(['/me/practice/contests/sql-2026-12-05/sql', '/me/practice/contests/coding-2026-12-06']);
  });
});
