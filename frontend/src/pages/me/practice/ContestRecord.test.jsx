// @vitest-environment happy-dom
// Contest record (Contests C3): the rating card (1200 start, "Not rated" before a first rated contest), the badges
// (Top 10%, Top 100, 4-week contest streak), the past contests list with my own rank, rating change and badges and
// the final leaderboard and solutions links, "Show older contests", the "Show my contest rating" switch (off by
// default, with its consent line) and the card a shared Job Profile shows. Fake people and data only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
let pages;

vi.mock('../../../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    LIVE: true,
    http: vi.fn(async (url) => {
      calls.push(url);
      if (url.startsWith('/api/me/contest-record')) return pages(url);
      return {};
    }),
  };
});

const { default: ContestRecordPage, RatingSummary, PastContests } = await import('./ContestRecord');
const { ContestRatingView, ShowContestRating } = await import('../ContestRatingCard');
const CR = await import('../../../lib/contestRecord');
const { getJobProfile } = await import('../../../lib/profileStore');

const DEC13 = Date.UTC(2026, 11, 13, 14, 30);
const row = (id, startAt, mine = null, over = {}) => ({ id, title: `Weekly Coding Contest ${id}`, kind: 'coding', label: 'Weekly Coding Contest', startAt, rated: true, mine, ...over });
const ME = { rank: 3, total: 120, score: 12, solved: 3, time: 3600, disqualified: false, delta: 14, after: 1234, badges: ['top10', 'top100'] };
const RECORD = {
  rating: { rating: 1234, contests: 4, best: 1240, rated: true },
  history: [],
  badges: [],
  counts: { top10: 2, top100: 1, streak4: 1 },
  past: [row('coding-2026-12-13', DEC13, ME), row('coding-2026-12-06', DEC13 - 7 * 864e5, null)],
  more: true,
  showOnJobProfile: false,
};

let host; let root;
const q = (sel) => document.querySelector(sel);
const qa = (sel) => [...document.querySelectorAll(sel)];
const flush = async () => { await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const show = async () => { await act(async () => { root.render(<MemoryRouter><ContestRecordPage /></MemoryRouter>); }); await flush(); await flush(); };

beforeEach(() => {
  calls.length = 0;
  pages = (url) => (url.includes('before=') ? { ...RECORD, past: [row('coding-2026-11-29', DEC13 - 14 * 864e5, { ...ME, rank: null, disqualified: true, delta: null, after: null, badges: [] })], more: false } : RECORD);
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('contest record helpers', () => {
  it('formats rating changes, ranks and the rating line', () => {
    expect(CR.START).toBe(1200);
    expect([CR.deltaText(12), CR.deltaText(-7), CR.deltaText(0), CR.deltaText(null), CR.deltaText(undefined)]).toEqual(['+12', '-7', '0', '', '']);
    expect(CR.rankText(ME)).toBe('Rank 3 of 120');
    expect(CR.rankText({ rank: null, disqualified: true })).toBe('Not ranked');
    expect(CR.rankText(null)).toBe('');
    expect(CR.ratingLine({ rated: false })).toContain('Everyone starts at 1,200');
    expect(CR.ratingLine({ rated: true, contests: 1, best: 1220 })).toBe('After 1 rated contest, best 1,220');
    expect(CR.earned({ top10: 2, top100: 0, streak4: 1 })).toEqual([['top10', 'Top 10%', 2], ['streak4', '4-week contest streak', 1]]);
  });
  it('builds the links to the final leaderboard and solutions', () => {
    expect(CR.boardLink('coding-2026-12-13', 'coding')).toBe('/me/practice/contests/coding-2026-12-13#leaderboard');
    expect(CR.boardLink('x 1')).toBe('/me/practice/contests/x%201#leaderboard'); // unknown kind: the core contest page
    expect(CR.solutionsLink('coding-2026-12-13', 'coding')).toBe('/me/practice/contests/coding-2026-12-13#problems');
    expect(CR.PATH).toBe('/me/practice/contests/past');
  });
});

describe('past contests page', () => {
  it('shows my rating, badges and the past contests with my rank, rating change and badges', async () => {
    await show();
    expect(calls[0]).toBe('/api/me/contest-record');
    expect(q('[data-testid="cr-rating"]').textContent).toBe('1234');
    expect(q('[data-testid="cr-rating-line"]').textContent).toBe('After 4 rated contests, best 1,240');
    const chips = q('[data-testid="cr-badges"]').textContent;
    expect(chips).toContain('Top 10% x 2');
    expect(chips).toContain('Top 100');
    expect(chips).toContain('4-week contest streak');
    const rows = qa('[data-testid="cr-past-row"]');
    expect(rows).toHaveLength(2);
    expect(rows[0].querySelector('[data-testid="cr-rank"]').textContent).toBe('Rank 3 of 120');
    expect(rows[0].querySelector('[data-testid="cr-delta"]').textContent).toBe('Rating +14 (now 1234)');
    expect(rows[0].querySelector('[data-testid="cr-badge-top10"]')).toBeTruthy();
    expect(rows[0].querySelector('[data-testid="cr-board-link"]').getAttribute('href')).toBe('/me/practice/contests/coding-2026-12-13#leaderboard');
    expect(rows[0].querySelector('[data-testid="cr-solutions-link"]').getAttribute('href')).toBe('/me/practice/contests/coding-2026-12-13#problems');
    expect(rows[1].textContent).toContain('You didn’t take part.');
    expect(rows[1].querySelector('[data-testid="cr-board-link"]')).toBeTruthy(); // the archive links stay for everyone
  });

  it('loads older contests and shows a disqualified row without a rank or rating change', async () => {
    await show();
    await act(async () => { q('[data-testid="cr-more"]').click(); });
    await flush();
    expect(calls[1]).toBe(`/api/me/contest-record?before=${DEC13 - 7 * 864e5}`);
    const rows = qa('[data-testid="cr-past-row"]');
    expect(rows).toHaveLength(3);
    expect(rows[2].querySelector('[data-testid="cr-rank"]').textContent).toBe('Not ranked');
    expect(rows[2].querySelector('[data-testid="cr-delta"]')).toBeNull();
    expect(q('[data-testid="cr-more"]')).toBeNull();
  });

  it('says not rated yet and lists no badges before a first rated contest', () => {
    const out = renderToStaticMarkup(<RatingSummary record={{ rating: { rating: 1200, contests: 0, rated: false }, counts: { top10: 0, top100: 0, streak4: 0 } }} />);
    expect(out).toContain('Not rated');
    expect(out).toContain('Everyone starts at 1,200');
    expect(out).not.toContain('data-testid="cr-badges"');
    expect(renderToStaticMarkup(<MemoryRouter><PastContests rows={[]} /></MemoryRouter>)).toContain('No past contests yet');
  });

  it('marks unrated contests', () => {
    const out = renderToStaticMarkup(<MemoryRouter><PastContests rows={[row('beginner-2026-12-12', DEC13, null, { rated: false, label: 'Beginner Contest' })]} /></MemoryRouter>);
    expect(out).toContain('Beginner Contest · Unrated');
  });
});

describe('contest rating on the Job Profile', () => {
  it('is off by default, with its consent line', () => {
    expect(getJobProfile().privacy.contestRating).toBe(false); // signed out: the blank profile
    const off = renderToStaticMarkup(<ShowContestRating on={false} onChange={() => {}} />);
    expect(off).toContain('data-testid="pf-show-contest-rating"');
    expect(off).not.toContain('checked');
    expect(off).toContain('Off unless you turn it on.');
    expect(off).toContain('no contest names or ranks');
    expect(renderToStaticMarkup(<ShowContestRating on onChange={() => {}} />)).toContain('checked');
  });
  it('the shared card shows the rating and badge counts only after a rated contest', () => {
    expect(renderToStaticMarkup(<ContestRatingView rating={null} />)).toBe('');
    expect(renderToStaticMarkup(<ContestRatingView rating={{ rating: 1200, contests: 0 }} />)).toBe('');
    const out = renderToStaticMarkup(<ContestRatingView rating={{ rating: 1234, contests: 4, best: 1240, badges: { top10: 2, top100: 0, streak4: 1 } }} />);
    expect(out).toContain('Contest rating 1234');
    expect(out).toContain('After 4 rated Nm7 contests, best 1240.');
    expect(out).toContain('Top 10% x 2');
    expect(out).not.toContain('Top 100<');
    expect(out).toContain('not a verified skill check');
  });
});
