// Contest PR C2: the Aptitude Sprint and the SQL Challenge. Their API (backend/app/contests/c2_router.py), what the
// Contests page needs to list them and open the right page for each kind (C2_KINDS, kindPage), and small helpers the
// two pages share. The server keeps the questions, the answers and the clock, so the preview build (no API) cannot run
// a contest; the pages say so. This file sits beside lib/contests.js, never in a lib/contests/ folder, so an import of
// '../lib/contests' can only mean the core's file.
import { LIVE, http } from '../services/http';
import { registerKindPage } from './contests';

let call = LIVE ? http : null;

/** True when a contest can run (the real site, signed in). */
export const contestsAvailable = () => !!call;

/** Tests only: a fake server in place of the API (null: none). */
export function _setApiForTests(fn) { call = fn; }

const enc = encodeURIComponent;
const req = (path, opts) => call(`/api/me/contests${path}`, opts);

/** The Sprint sheet: the outline before the start; the questions and my answers while live; the results after. */
export const getSprint = (id) => req(`/${enc(id)}/sprint`);
/** { pid, choice } (choice null clears it). The reply never says whether the answer is right. */
export const saveSprintAnswer = (id, pid, choice) => req(`/${enc(id)}/sprint/answers`, { method: 'PUT', body: { pid, choice } });
/** Submit early: my sheet locks. Returns the sheet. */
export const finishSprint = (id) => req(`/${enc(id)}/sprint/finish`, { method: 'POST' });
/** The SQL Challenge: the outline before the start; the problems and my verdicts while live or after the end. */
export const getSqlContest = (id) => req(`/${enc(id)}/sql`);
/** Run on the sample datasets (not stored). */
export const runSql = (id, pid, code) => req(`/${enc(id)}/sql/${enc(pid)}/run`, { method: 'POST', body: { code } });
/** Submit: every dataset, judged on the server. */
export const submitSql = (id, pid, code) => req(`/${enc(id)}/sql/${enc(pid)}/submit`, { method: 'POST', body: { code } });
/** A tab switch or a full-screen exit (a warning only). page: 'sprint' | 'sql'. */
export const sendContestHonesty = (id, page, kind) => req(`/${enc(id)}/${page}/honesty`, { method: 'POST', body: { kind } });

/** The two kinds as the Contests page lists them: name, when, the scoring line and the page each one opens. */
export const C2_KINDS = {
  aptitude: {
    label: 'Aptitude Sprint',
    when: 'Every Wednesday, 8:00-8:30 pm IST',
    what: '30 aptitude questions in 30 minutes, on the mock-test screen.',
    scoring: '+4 for a right answer, -1 for a wrong one, 0 for a skipped one. Ties go to the faster finisher.',
    page: 'sprint',
  },
  sql: {
    label: 'SQL Challenge',
    when: 'Every 2nd Saturday, 8:00-9:00 pm IST',
    what: '4 SQL problems in 60 minutes (SQLite), checked on the Nm7 server.',
    scoring: 'Points for each solved problem, no partial credit. Ties go to less total time; each wrong submit on a problem you solve adds 5 minutes.',
    page: 'sql',
  },
};

/** The page that runs a contest of this kind, or '' when the kind isn't one of C2's. */
export function kindPage(kind, id) {
  const k = C2_KINDS[kind];
  return k ? `/me/practice/contests/${enc(id)}/${k.page}` : '';
}

// The Contests page (lib/contests.js kindPage) opens these kinds on their own pages. This runs when the module loads:
// App.jsx and ContestsHome.jsx import this file, so the links are right from the first render.
Object.keys(C2_KINDS).forEach((kind) => registerKindPage(kind, (id) => kindPage(kind, id)));

/** "+12", "-3", "0" */
export const signed = (n) => (n > 0 ? `+${n}` : String(n));

/** 1:05:09 or 5:09 for a time in seconds. */
export function duration(seconds) {
  const s = Math.max(0, Math.round(Number(seconds) || 0));
  const h = Math.floor(s / 3600); const m = Math.floor((s % 3600) / 60); const r = s % 60;
  const two = (x) => String(x).padStart(2, '0');
  return h ? `${h}:${two(m)}:${two(r)}` : `${m}:${two(r)}`;
}

/** The Sprint's questions in the shape the mock test's question pieces take (McqSection: qid, topic, level, text...). */
export const sprintQuestions = (sheet) => (sheet?.questions || []).map((q) => ({ ...q }));

/** The Sprint's answers as the mock test's palette items. */
export const sprintItems = (sheet) => (sheet?.items || []).map((x) => ({ qid: x.qid, choice: x.choice ?? null, visited: x.choice !== null && x.choice !== undefined, flagged: false, seconds: 0 }));

/** A phase line for the top of either page. */
export function phaseLine(sheet) {
  if (!sheet) return '';
  if (sheet.phase === 'upcoming') return 'This contest has not started yet. The questions open at the start time.';
  if (sheet.phase === 'live' && !sheet.registered) return 'Registration closed when the contest started. You can practise its problems after it ends.';
  if (sheet.phase === 'ended' || sheet.phase === 'final') return 'This contest has ended. Answers and explanations are open; anything you try now is practice and is not ranked.';
  return '';
}
