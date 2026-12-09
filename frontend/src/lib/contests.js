// Contests (backend app/contests: rules.py, scoring.py, service.py, router.py). Live only: the preview build has no API.
// The Weekly Coding Contest runs every Sunday, 8:00 to 9:30 pm IST. Problems, tests and solutions live only on the
// server: this file and the pages hold no problem content. The timer is the server's (secondsToStart / secondsLeft
// come with every response; the page only counts down between reads and asks again at zero).
import { http } from '../services/http';

export const PATH = '/me/practice/contests';
export const contestPath = (cid) => `${PATH}/${encodeURIComponent(cid)}`;
export const problemPath = (cid, pid) => `${contestPath(cid)}/${encodeURIComponent(pid)}`;
/** The page of each contest kind. The Weekly Coding Contest ("coding") uses the pages here; a later kind (C2's
 * Aptitude Sprint and SQL Challenge, ...) adds its own: KIND_PAGES[kind] = (id) => path, or registerKindPage. */
export const KIND_PAGES = { coding: contestPath };
export const registerKindPage = (kind, page) => { KIND_PAGES[kind] = page; };
export const kindPage = (kind, id) => (KIND_PAGES[kind] || contestPath)(id);
export const REFRESH_SECONDS = 30;
export const PASTE_BLOCKED = 'Pasting is turned off in contests. Please type your code.';
export const LANGS = [['python', 'Python 3'], ['javascript', 'JavaScript'], ['java', 'Java'], ['cpp', 'C++']];
export const LEVEL_NAME = { easy: 'Easy', medium: 'Medium', hard: 'Hard' };
export const PHASE_NAME = { upcoming: 'Upcoming', live: 'Live now', ended: 'Ended, results soon', final: 'Final results', draft: 'Draft' };

const enc = encodeURIComponent;
export const getContests = () => http('/api/me/contests');
export const getContest = (cid) => http(`/api/me/contests/${enc(cid)}`);
export const register = (cid, anonymous = false) => http(`/api/me/contests/${enc(cid)}/register`, { method: 'POST', body: { anonymous: !!anonymous } });
export const unregister = (cid) => http(`/api/me/contests/${enc(cid)}/register`, { method: 'DELETE' });
export const setAnonymous = (cid, anonymous) => http(`/api/me/contests/${enc(cid)}/settings`, { method: 'PUT', body: { anonymous: !!anonymous } });
export const getProblem = (cid, pid) => http(`/api/me/contests/${enc(cid)}/problems/${enc(pid)}`);
export const runCode = (cid, pid, language, code) => http(`/api/me/contests/${enc(cid)}/problems/${enc(pid)}/run`, { method: 'POST', body: { language, code } });
export const submitCode = (cid, pid, language, code, mode = 'contest') => http(`/api/me/contests/${enc(cid)}/problems/${enc(pid)}/submit`, { method: 'POST', body: { language, code, mode } });
export const getBoard = (cid) => http(`/api/me/contests/${enc(cid)}/board`);
export const getShare = (cid) => http(`/api/me/contests/${enc(cid)}/share`);
export const honesty = (cid, kind) => http(`/api/me/contests/${enc(cid)}/honesty`, { method: 'POST', body: { kind } });

const two = (n) => String(n).padStart(2, '0');

/** A countdown: "2 days 4 h", "3 h 05 min", "12:04" (under an hour), "Starting now" at zero. */
export function countdown(seconds) {
  const s = Math.max(0, Math.floor(Number(seconds) || 0));
  if (s === 0) return 'Starting now';
  const d = Math.floor(s / 86400);
  const h = Math.floor((s % 86400) / 3600);
  const m = Math.floor((s % 3600) / 60);
  if (d) return `${d} ${d === 1 ? 'day' : 'days'} ${h} h`;
  if (h) return `${h} h ${two(m)} min`;
  return `${two(m)}:${two(s % 60)}`;
}

/** Time left in a live contest: "1:29:59" or "04:59". */
export function clock(seconds) {
  const s = Math.max(0, Math.floor(Number(seconds) || 0));
  const h = Math.floor(s / 3600);
  return h ? `${h}:${two(Math.floor((s % 3600) / 60))}:${two(s % 60)}` : `${two(Math.floor(s / 60))}:${two(s % 60)}`;
}

/** Total time with penalties on the board: "1 h 05 min", "35 min", "0 min". */
export function timeText(seconds) {
  const m = Math.floor(Math.max(0, Number(seconds) || 0) / 60);
  return m >= 60 ? `${Math.floor(m / 60)} h ${two(m % 60)} min` : `${m} min`;
}

export const rankLine = (rank, total) => (rank ? `Rank ${rank} of ${(Number(total) || 0).toLocaleString('en-IN')}` : 'Not ranked yet');

export const VERDICT = {
  accepted: 'Accepted', wrong: 'Wrong answer', compile_error: 'Did not compile', runtime_error: 'Stopped with an error',
  time_limit: 'Took too long', memory_limit: 'Used too much memory',
};

/** The line under Run / Submit. r: the server's answer. */
export function resultLine(r) {
  if (!r) return '';
  const what = VERDICT[r.verdict] || r.verdict;
  if (r.kind === 'run') return `${what}: ${r.passed} of ${r.total} sample tests passed`;
  if (r.practice) return `${what}: ${r.passed} of ${r.total} tests passed (practice, not ranked)`;
  return r.verdict === 'accepted' ? `Accepted: all ${r.total} tests passed` : `${what}: ${r.passed} of ${r.total} tests passed`;
}

/** Drafts stay in this browser only (the server keeps only what you submit). Every access may throw: private mode. */
const draftKey = (cid, pid, lang) => `nm7.contest.${cid}.${pid}.${lang}`;
export function loadDraft(cid, pid, lang, store = globalThis.localStorage) {
  try { return store?.getItem(draftKey(cid, pid, lang)) ?? null; } catch { return null; }
}
export function saveDraft(cid, pid, lang, code, store = globalThis.localStorage) {
  try { store?.setItem(draftKey(cid, pid, lang), code); } catch { /* not kept: fine */ }
}
