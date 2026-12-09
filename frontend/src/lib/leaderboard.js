// Leaderboards (backend app/social/leaderboards.py, rules in ranking.py). Live only: the preview build has no API.
// - My college's board: This week (Monday to today, India time) / This month / All time, branch and year filters
//   (ranked within the filter), my own row pinned. Only verified members of my college who turned off "Hide me from
//   leaderboards" are on it; a row shows only name, college, branch and year, with the rank and points.
// - All colleges: average points per active student over 30 days; a college needs 20 active students to be ranked.
// - "Hide me from leaderboards": on until I turn it off (that is my consent, kept with the words I agreed to).
import { http } from '../services/http';

export const PATH = '/me/practice/leaderboard';
export const PERIODS = [['week', 'This week'], ['month', 'This month'], ['all', 'All time']];
export const PERIOD_KEYS = PERIODS.map(([k]) => k);

/** The board's query string from the chosen period and filters ('' parts are left out). */
export function boardQuery({ period = 'week', branch = '', year = '' } = {}) {
  const q = new URLSearchParams();
  q.set('period', PERIOD_KEYS.includes(period) ? period : 'week');
  if (branch) q.set('branch', branch);
  if (year !== '' && year !== null && year !== undefined && Number.isFinite(Number(year))) q.set('year', String(year));
  return q.toString();
}

export const getBoard = (opts) => http(`/api/me/leaderboard?${boardQuery(opts)}`);
export const getColleges = () => http('/api/me/leaderboard/colleges');
export const getSettings = () => http('/api/me/leaderboard/settings');
export const saveSettings = (hidden) => http('/api/me/leaderboard/settings', { method: 'PUT', body: { hidden: !!hidden } });

const en = (n) => (Number(n) || 0).toLocaleString('en-IN');

/** "CSE · 2027": branch and year of passing, whichever is known. */
export function branchYear(r) {
  return [r?.branch, r?.year].filter((x) => x !== null && x !== undefined && x !== '').join(' · ');
}

/** The line on my pinned row. d: the board response. */
export function pinnedLine(d, periodLabel = 'this week') {
  const me = d?.me;
  if (!me) return '';
  if (d.hidden) return `You are hidden. Only you see your ${en(me.points)} points.`;
  if (me.rank == null) {
    return me.points > 0 ? 'Not in this filter. Clear the filters to see your rank.' : `No points ${periodLabel} yet. Practise to get on the board.`;
  }
  return `Rank ${me.rank} of ${en(d.total)}`;
}

/** My college's line in the all-colleges ranking. */
export function collegeLine(mine, minActive = 20) {
  if (!mine) return '';
  if (mine.rank != null) return `${mine.college} is ranked ${mine.rank} with ${en(mine.active)} active students.`;
  const need = Math.max(0, Number(mine.needed) || 0);
  return `${mine.college} has ${en(mine.active)} active ${mine.active === 1 ? 'student' : 'students'}. It needs ${minActive} to be ranked${need ? `: ${need} more` : ''}.`;
}

export const points = (n) => `${en(n)} ${Number(n) === 1 ? 'point' : 'points'}`;
export const average = (n) => (Number(n) || 0).toLocaleString('en-IN', { maximumFractionDigits: 1 });
