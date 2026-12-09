// My contest record (backend app/contests/record.py, rating.py, badges.py). Live only: the preview build has no API.
// - Contest rating: Elo-style from 1200, updated once per rated contest when its results are final, about 15 minutes
//   after the end. Only public contests of a rated kind count (never college or org contests, never drafts).
// - Badges: Top 10% and Top 100 (per contest), 4-week contest streak (the Weekly Coding Contest 4 weeks in a row,
//   India time weeks from Monday).
// - Past contests: every final public contest, newest first, with my own rank, rating change and badges, and links
//   to its final leaderboard and its problems with solutions on the contest's own page (lib/contests.js kindPage:
//   #leaderboard and #problems on that page).
// - "Show my contest rating" on the Job Profile: privacy.contestRating, off unless I turn it on.
import { useEffect, useState } from 'react';
import { LIVE, http } from '../services/http';
import { PATH as CONTESTS_HOME, kindPage } from './contests';

export const CONTESTS_PATH = CONTESTS_HOME;
export const PATH = `${CONTESTS_PATH}/past`;
export const START = 1200;
export const BADGES = { top10: 'Top 10%', top100: 'Top 100', streak4: '4-week contest streak' };
export const BADGE_KEYS = Object.keys(BADGES);
export const BADGE_HELP = {
  top10: 'Finished in the top 10% of a contest (at least 10 ranked, one problem solved).',
  top100: 'Finished in the top 100 of a contest with more than 100 ranked.',
  streak4: 'Took part in the Weekly Coding Contest 4 weeks in a row.',
};

/** GET /api/me/contest-record (before: a contest start in ms, for the next page of past contests). */
export function getRecord({ before, limit } = {}) {
  const q = new URLSearchParams();
  if (limit) q.set('limit', String(limit));
  if (before) q.set('before', String(before));
  const s = q.toString();
  return http(`/api/me/contest-record${s ? `?${s}` : ''}`);
}

/** The record, loaded once (nothing in the preview build). */
export function useContestRecord(on = true) {
  const [state, setState] = useState({ loading: LIVE && on, data: null, error: '', preview: !LIVE });
  useEffect(() => {
    if (!LIVE || !on) return undefined;
    let live = true;
    getRecord().then((data) => live && setState({ loading: false, data, error: '', preview: false }),
      (e) => live && setState({ loading: false, data: null, error: e.message, preview: false }));
    return () => { live = false; };
  }, [on]);
  return [state, setState];
}

const en = (n) => (Number(n) || 0).toLocaleString('en-IN');

/** "+12", "-7", "0", or '' when there was no rating change (unrated contest, not taken, disqualified). */
export function deltaText(d) {
  if (d === null || d === undefined || !Number.isFinite(Number(d))) return '';
  const n = Number(d);
  return n > 0 ? `+${n}` : String(n);
}

/** "Rank 3 of 120", "Not ranked" (left out of the final results), or '' when I did not take part. */
export function rankText(mine) {
  if (!mine) return '';
  if (mine.disqualified || mine.rank === null || mine.rank === undefined) return 'Not ranked';
  return mine.total ? `Rank ${mine.rank} of ${en(mine.total)}` : `Rank ${mine.rank}`;
}

/** "1,240 after 3 rated contests" or "Not rated yet". */
export function ratingLine(r) {
  if (!r?.rated) return `Not rated yet. Everyone starts at ${en(START)}; take a Weekly Coding Contest to get a rating.`;
  return `After ${r.contests} rated ${r.contests === 1 ? 'contest' : 'contests'}${r.best ? `, best ${en(r.best)}` : ''}`;
}

/** The contest's own page (its kind's page, else C1's contest page) at its final leaderboard / problems and solutions. */
export const boardLink = (id, kind) => `${kindPage(kind, id)}#leaderboard`;
export const solutionsLink = (id, kind) => `${kindPage(kind, id)}#problems`;

/** "13 Dec 2026" for a time in ms (or ''). */
export function day(ms) {
  try { return ms ? new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'Asia/Kolkata' }) : ''; } catch { return ''; }
}

/** Badge counts in the fixed order, only those earned: [[key, label, count]]. */
export function earned(counts) {
  return BADGE_KEYS.filter((k) => (counts?.[k] || 0) > 0).map((k) => [k, BADGES[k], counts[k]]);
}
