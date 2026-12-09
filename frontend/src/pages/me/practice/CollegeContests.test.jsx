// @vitest-environment happy-dom
// Practice > College contests (C4), the student side: the list, an upcoming contest (outline and rules only, the
// privacy line, Register with Anonymous), a live contest (timer, problems, paste off, Run and Submit bodies, the tab
// switch counter sent to the server, the board with my row), after the end (practice submits, the explanation), the
// Practice home card, and the small helpers. Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
let detail = null;
vi.mock('../../../services/http', async () => {
  const real = await vi.importActual('../../../services/http');
  return {
    ...real,
    LIVE: true,
    http: (path, opts = {}) => {
      calls.push([opts.method || 'GET', path, opts.body]);
      if (path === '/api/me/college-contests') return Promise.resolve({ contests: [CARD] });
      if (path.endsWith('/run') || path.endsWith('/submit')) return Promise.resolve({ verdict: 'accepted', passed: 4, total: 4, samples: [], error: '', counted: detail.phase === 'live' });
      if (path.endsWith('/honesty')) return Promise.resolve({ tabSwitches: 1, fullscreenExits: 0 });
      if (path.endsWith('/register')) { detail = { ...detail, registered: true, canRegister: false }; return Promise.resolve({ registered: true }); }
      return Promise.resolve(detail);
    },
  };
});

const { default: Page, Board, ContestCards, CollegeContestRoom } = await import('./CollegeContests');
const { default: Card } = await import('./CollegeContestsCard');
const { clock, timeText, problemBody, emptyProblem, publishError, settingsBody, STUDENT_PRIVACY } = await import('../../../lib/collegeContests');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const CARD = { id: 'cc1', title: 'Mid-sem contest', college: 'JNTU Anantapur', formatLabel: 'Coding', phase: 'upcoming', when: 'Sun 13 Dec, 6:00 pm IST', minutes: 90, problems: 2, registered: false };
const PROBLEM = { id: 'p1', letter: 'A', level: 'easy', points: 3, title: 'Sum of two', statement: 'Print a + b.', inputFormat: 'Two numbers', outputFormat: 'Their sum', samples: [{ stdin: '1 2', expected: '3', note: '' }], languages: [{ key: 'python', label: 'Python', starter: 'import sys\n' }], hiddenCount: 3 };
const UPCOMING = { ...CARD, anonymous: false, secondsToStart: 3725, secondsLeft: 0, canRegister: true, points: false, outline: [{ id: 'p1', letter: 'A', level: 'easy', points: 3 }, { id: 'p2', letter: 'B', level: 'hard', points: 7 }], problemList: [], board: null, honesty: { tabSwitches: 0, fullscreenExits: 0 } };
const LIVE_D = { ...UPCOMING, phase: 'live', registered: true, canRegister: false, secondsToStart: 0, secondsLeft: 1800, problemList: [PROBLEM],
  board: { rows: [{ rank: 1, name: 'Anonymous', college: '', score: 10, solved: 3, time: 2000, me: false }], me: { rank: 4, name: 'Asha Rao', college: 'JNTU Anantapur', score: 3, solved: 1, time: 600, me: true }, total: 9 } };

let root; let host;
beforeEach(() => { calls.length = 0; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); vi.useRealTimers(); });
const flush = async () => { for (let i = 0; i < 6; i += 1) await act(async () => { await Promise.resolve(); }); };
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
const room = async () => {
  await act(async () => root.render(createElement(MemoryRouter, { initialEntries: ['/me/practice/college-contests/cc1'] },
    createElement(Routes, null, createElement(Route, { path: '/me/practice/college-contests/:id', element: createElement(CollegeContestRoom) })))));
  await flush();
};

describe('a college contest, for a student', () => {
  it('before the start: the outline and rules only, then Register (with Anonymous)', async () => {
    detail = UPCOMING;
    await room();
    expect(calls[0]).toEqual(['GET', '/api/me/college-contests/cc1', undefined]);
    expect($('ccs-upcoming').textContent).toContain('Starts in 1:02:05');
    expect($('ccs-upcoming').textContent).toContain('A (easy, 3 points), B (hard, 7 points)');
    expect(host.textContent).not.toContain('Print a + b.');
    expect($('ccs-privacy').textContent).toContain(STUDENT_PRIVACY);
    expect(STUDENT_PRIVACY).toMatch(/coordinators see your name/);
    await act(async () => { host.querySelector('input[type="checkbox"]').click(); });
    await click($('ccs-register'));
    expect(calls.find(([m]) => m === 'POST')).toEqual(['POST', '/api/me/college-contests/cc1/register', { anonymous: true }]);
    expect($('ccs-registered')).toBeTruthy();
  });

  it('while live: the timer, the problem, paste off, Run and Submit, the tab counter and my board row', async () => {
    detail = LIVE_D;
    await room();
    expect($('ccs-timer').textContent).toContain('30:00');
    expect($('ccs-problem').textContent).toContain('Print a + b.');
    // paste is blocked while live
    const ev = new Event('paste', { bubbles: true, cancelable: true });
    await act(async () => { $('ccs-code').dispatchEvent(ev); });
    expect(ev.defaultPrevented).toBe(true);
    await click($('ccs-run'));
    expect(calls.find(([, p]) => p.endsWith('/run'))[2]).toEqual({ pid: 'p1', language: 'python', code: 'import sys\n' });
    await click($('ccs-submit'));
    expect(calls.find(([, p]) => p.endsWith('/submit'))[1]).toBe('/api/me/college-contests/cc1/submit');
    expect($('ccs-verdict').textContent).toContain('4 of 4 tests passed');
    expect($('ccs-verdict').textContent).not.toContain('practice');
    // a tab switch is counted on the server
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });
    await act(async () => { document.dispatchEvent(new Event('visibilitychange')); });
    await flush();
    expect(calls.find(([, p]) => p.endsWith('/honesty'))[2]).toEqual({ event: 'tab' });
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' });
    // the board: my row pinned on top, anonymous names kept
    const rows = [...$('ccs-board').querySelectorAll('tbody tr')];
    expect(rows[0].dataset.testid).toBe('ccs-me');
    expect(rows[0].textContent).toContain('Asha Rao (you)');
    expect(rows[1].textContent).toContain('Anonymous');
  });

  it('after the end: practice submits and the explanation', async () => {
    detail = { ...LIVE_D, phase: 'ended', secondsLeft: 0, problemList: [{ ...PROBLEM, explanation: 'Add them.', solutions: { python: 'print(1)' } }] };
    await room();
    expect($('ccs-over')).toBeTruthy();
    expect($('ccs-explanation').textContent).toContain('Add them.');
    expect($('ccs-submit').textContent).toBe('Submit for practice');
    const ev = new Event('paste', { bubbles: true, cancelable: true });
    await act(async () => { $('ccs-code').dispatchEvent(ev); });
    expect(ev.defaultPrevented).toBe(false);
    await click($('ccs-submit'));
    expect($('ccs-verdict').textContent).toContain('practice, not counted');
  });
});

describe('the list, the Practice home card and helpers', () => {
  it('lists my college contests and shows the card only when there is one', async () => {
    await act(async () => root.render(createElement(MemoryRouter, null, createElement(Page))));
    await flush();
    expect(host.textContent).toContain('Mid-sem contest');
    expect(host.textContent).toContain('JNTU Anantapur');
    expect(host.querySelector('a[href="/me/practice/college-contests/cc1"]')).toBeTruthy();
    expect(renderToStaticMarkup(createElement(ContestCards, { contests: [] }))).toContain('No college contests yet.');
    await act(async () => root.render(createElement(MemoryRouter, null, createElement(Card))));
    await flush();
    expect($('px-college-contests')).toBeTruthy();
    expect(renderToStaticMarkup(createElement(Board, { board: null }))).toBe('');
  });

  it('helpers', () => {
    expect(clock(3725)).toBe('1:02:05');
    expect(clock(65)).toBe('1:05');
    expect(clock(-3)).toBe('0:00');
    expect(timeText(600)).toBe('10 min');
    expect(timeText(3900)).toBe('1 h 05 min');
    const body = problemBody({ ...emptyProblem(), title: ' T ', statement: ' S ', samples: [{ stdin: '1', expected: '1' }, { stdin: '', expected: '' }], reference: { python: 'x', cpp: ' ' } });
    expect(body.title).toBe('T');
    expect(body.samples).toEqual([{ stdin: '1', expected: '1' }]);
    expect(body.hidden).toEqual([]);
    expect(body.reference).toEqual({ python: 'x' });
    expect(settingsBody({ title: ' A ', format: 'coding', day: '2026-12-20', time: '18:00', minutes: '45' })).toEqual({ title: 'A', format: 'coding', day: '2026-12-20', time: '18:00', minutes: 45 });
    expect(publishError({ message: 'Nope.', code: 'lead' })).toBe('Nope.');
    expect(publishError({ message: 'Fix these.', code: 'problem_check', details: { checks: { p1: ['x'] } } }, [{ id: 'p1', letter: 'A' }])).toBe('Fix these. Problem A.');
  });
});
