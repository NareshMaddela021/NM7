// Code playground STEP D: timed coding rounds (backend app/playground/coding.py and rounds.py). The server keeps the
// clock and the score: this file only shows them. A practice run in the browser (Python, with the playground's own
// Pyodide engine) checks the VISIBLE samples; its number is sent as clientScore and never used by the server.
import { http } from '../../services/http';

export const BASE = '/api/me/playground/rounds';
const enc = encodeURIComponent;

export const problems = () => http(`${BASE}/problems`);
export const startMock = (problem, minutes) => http(`${BASE}/mock`, { method: 'POST', body: { problem, minutes } });
export const myRounds = () => http(BASE).then((r) => r.rounds);
export const getRound = (id) => http(`${BASE}/${enc(id)}`);
export const saveDraft = (id, language, source) => http(`${BASE}/${enc(id)}/draft`, { method: 'PUT', body: { language, source } });
export const runSamples = (id, language, source) => http(`${BASE}/${enc(id)}/run`, { method: 'POST', body: { language, source }, timeout: 70_000 });
export const submitRound = (id, body) => http(`${BASE}/${enc(id)}/submit`, { method: 'POST', body, timeout: 120_000 });
/** Can timed rounds run now? Nm7's code runner answers GET /api/runner/status {state, ready}; while it is not set
 *  up the mock interview says "open soon" instead of a Start button that would fail. */
export const sandboxReady = () => http('/api/runner/status').then((r) => r?.ready === true);
export const saveReview = (id, body) => http(`${BASE}/${enc(id)}/review`, { method: 'PUT', body });

/** The file name the editor gets for a language (it picks the highlighting). */
export const FILE = { python: 'main.py', javascript: 'main.js', java: 'Main.java', cpp: 'main.cpp', sql: 'query.sql' };
/** Languages the browser can run for practice (the server always grades). */
export const BROWSER = new Set(['python']);

/** Milliseconds left on the server's clock, from a round's endsAt and serverNow and when it was fetched. */
export function leftMs(round, fetchedAt, at = Date.now()) {
  if (!round) return 0;
  const skew = (round.serverNow || fetchedAt) - fetchedAt; // the server's clock minus this device's
  return Math.max(0, round.endsAt - (at + skew));
}

/** "12:05" (or "1:02:05") for a number of milliseconds. */
export function clock(ms) {
  const s = Math.ceil(Math.max(0, ms) / 1000);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const ss = String(s % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${ss}` : `${m}:${ss}`;
}

/** Same output, as the server compares it: trailing spaces on each line and trailing blank lines don't matter. */
export function sameOutput(got, want) {
  const norm = (s) => {
    const lines = String(s || '').replace(/\r\n/g, '\n').split('\n').map((l) => l.trimEnd());
    while (lines.length && !lines[lines.length - 1]) lines.pop();
    return lines.join('\n');
  };
  return norm(got) === norm(want);
}

/** The share of visible samples passed in a browser practice run, 0-100 (only ever a hint: the server re-runs). */
export const practiceScore = (results) => (results?.length ? Math.round((100 * results.filter((r) => r.passed).length) / results.length) : null);
