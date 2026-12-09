// @vitest-environment happy-dom
// One contest (/me/practice/contests/:cid): the live leaderboard asks the server again every 30 seconds with my own
// row pinned on top, rows show only rank, name, college, score, solved and time (an Anonymous row shows no name or
// college), and once final my result says "Rank N of M" with Share and Send to nm7 friends (the share card sheet with
// { kind: 'contest', item }). An entry under review or removed shows no rank and no Share. Fake people only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
let detail;
let board;
const sheet = vi.hoisted(() => ({ props: null }));

const CID = 'coding-2026-12-06';
const card = (over = {}) => ({
  id: CID, kind: 'coding', title: 'Weekly Coding Contest', when: 'Sun 6 Dec, 8:00 pm IST', minutes: 90, phase: 'live',
  secondsToStart: 0, secondsLeft: 3000, registered: true, anonymous: false, canRegister: false, registeredCount: 40, ...over,
});
const ROWS = [
  { rank: 1, name: 'Ravi Kumar', college: 'Fake Engineering College', score: 19, solved: 4, time: 3900, me: false },
  { rank: 2, name: 'Anonymous', college: '', score: 12, solved: 3, time: 2700, me: false },
  { rank: 3, name: 'Asha Rao', college: 'Other Fake College', score: 7, solved: 2, time: 2100, me: true },
];

vi.mock('../../../services/http', async (real) => ({
  ...(await real()),
  LIVE: true,
  http: vi.fn(async (url, opts = {}) => {
    calls.push({ url, method: opts.method || 'GET' });
    if (url === `/api/me/contests/${CID}`) return detail();
    if (url === `/api/me/contests/${CID}/board`) return board();
    return {};
  }),
}));
vi.mock('../../../components/ShareCardSheet', () => ({
  default: (props) => { sheet.props = props; return <div data-testid="share-sheet">{props.start || 'card'}</div>; },
}));

const { default: ContestPage } = await import('./ContestPage');

let host; let root;
const q = (sel) => document.querySelector(sel);
const qa = (sel) => [...document.querySelectorAll(sel)];
const flush = async () => { await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const click = async (sel) => { await act(async () => { q(sel).click(); }); await flush(); await flush(); };
const show = async (hash = '') => {
  await act(async () => {
    root.render(<MemoryRouter initialEntries={[`/me/practice/contests/${CID}${hash}`]}><Routes><Route path="/me/practice/contests/:cid" element={<ContestPage />} /></Routes></MemoryRouter>);
  });
  await flush(); await flush(); await flush();
};
const boardCalls = () => calls.filter((c) => c.url.endsWith('/board')).length;

beforeEach(() => {
  calls.length = 0;
  sheet.props = null;
  detail = () => ({ contest: card(), problems: [{ id: `${CID}:p1`, letter: 'A', level: 'easy', points: 3, title: 'First problem', mine: { solved: true, tries: 1 } }], rules: ['Rule one.'], result: null, practice: false });
  board = () => ({ rows: ROWS, me: ROWS[2], total: 3, phase: 'live', final: false, refreshSeconds: 30 });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { vi.useRealTimers(); act(() => root.unmount()); host.remove(); });

describe('Contest page', () => {
  it('opens at the leaderboard or the problems from a Past contests link (#leaderboard, #problems)', async () => {
    const seen = [];
    const spy = vi.spyOn(globalThis.Element.prototype, 'scrollIntoView').mockImplementation(function scroll() { seen.push(this.id); });
    try {
      await show('#leaderboard');
      expect(q('#leaderboard').getAttribute('data-testid')).toBe('ct-board');
      expect(q('#problems').getAttribute('data-testid')).toBe('ct-problems');
      expect(seen).toContain('leaderboard');
    } finally { spy.mockRestore(); }
  });

  it('pins my own row on top of the live board and shows only rank, name, college, score, solved and time', async () => {
    await show();
    expect(q('[data-testid="ct-timeleft"]').textContent).toBe('Time left 50:00');
    const pinned = q('[data-testid="ct-pinned"]');
    expect(pinned.textContent).toContain('Asha Rao');
    expect(pinned.textContent).toContain('You');
    expect(q('[data-testid="ct-rankline"]').textContent).toBe('Rank 3 of 3');
    const rows = qa('[data-testid="ct-brow"]');
    expect(rows.map((r) => r.querySelector('.lb-rank').textContent)).toEqual(['1', '2', '3']);
    expect(rows[0].textContent).toBe('1Ravi KumarFake Engineering College19 pts · 4 solved · 1 h 05 min');
    expect(rows[1].textContent).toBe('2Anonymous12 pts · 3 solved · 45 min');
    expect(q('[data-testid="ct-board"]').textContent).not.toMatch(/@/);
    expect(q('[data-testid="ct-prow"] a').getAttribute('href')).toBe(`/me/practice/contests/${CID}/${encodeURIComponent(`${CID}:p1`)}`);
    expect(q('[data-testid="ct-prow"]').textContent).toContain('Solved');
  });

  it('asks the server for the board again every 30 seconds while live', async () => {
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] });
    await show();
    const first = boardCalls();
    await act(async () => { vi.advanceTimersByTime(30_000); });
    await flush();
    expect(boardCalls()).toBe(first + 1);
  });

  it('shows my final result as Rank N of M and opens the share card or Send to nm7 friends', async () => {
    detail = () => ({ contest: card({ phase: 'final', secondsLeft: 0 }), problems: [], rules: [], practice: true,
      result: { rank: 3, total: 40, score: 7, solved: 2, time: 2100, points: 20, underReview: false, disqualified: false } });
    board = () => ({ rows: ROWS, me: ROWS[2], total: 40, phase: 'final', final: true, refreshSeconds: 30 });
    await show();
    expect(q('[data-testid="ct-result-line"]').textContent).toBe('Rank 3 of 40');
    expect(q('[data-testid="ct-result"]').textContent).toContain('+20 activity points');
    expect(q('[data-testid="ct-practice"]').textContent).toContain('nothing you submit now changes ranks or points');
    await click('[data-testid="ct-share"]');
    expect(sheet.props.what).toEqual({ kind: 'contest', item: CID });
    expect(sheet.props.start).toBeUndefined();
    await act(async () => { sheet.props.onClose(); });
    await click('[data-testid="ct-send-friends"]');
    expect(sheet.props.start).toBe('friends');
  });

  it('shows no rank and no Share while my result is under review or after it was removed', async () => {
    detail = () => ({ contest: card({ phase: 'final', secondsLeft: 0 }), problems: [], rules: [], practice: true,
      result: { rank: 3, total: 40, score: 7, solved: 2, time: 2100, points: 0, underReview: true, disqualified: false } });
    board = () => ({ rows: [], me: null, total: 0, phase: 'final', final: true, refreshSeconds: 30 });
    await show();
    expect(q('[data-testid="ct-result-line"]').textContent).toContain('being checked');
    expect(q('[data-testid="ct-share"]')).toBeNull();
  });

  it('offers Register before the start and keeps the problems unlinked', async () => {
    detail = () => ({ contest: card({ phase: 'upcoming', secondsToStart: 7200, secondsLeft: 0, registered: false, canRegister: true }), problems: [{ id: 'x1', letter: 'A', level: 'easy', points: 3 }], rules: [], result: null, practice: false });
    board = () => ({ rows: [], me: null, total: 0, phase: 'upcoming', refreshSeconds: 30 });
    await show();
    expect(q('[data-testid="ct-countdown"]').textContent).toBe('Starts in 2 h 00 min');
    expect(q('[data-testid="ct-register"]')).not.toBeNull();
    expect(q('[data-testid="ct-prow"] a')).toBeNull();
    expect(q('[data-testid="ct-board"]').textContent).toContain('starts with the contest');
  });
});
