// SQL course mode (PLAN SQL-COURSE-FIX E18): the SQL a student is writing follows them to their other devices: each
// course coding question's editor (the Assignment too) and the SQL playground beside a lesson's video. It is saved to
// the account (PUT /api/me/sqlcourse/code/<lesson> { key, sql }, backend app/lessons/sqlcourse.py: the latest copy, a
// moment after typing stops, last write wins, at most MAX characters) and kept in this browser too: the copy used
// offline, before the account answers, and the only copy in the preview build (no server). Opening an editor shows the
// newer of the two; a browser copy newer than the account's (typed offline) is sent up. The playground beside the
// Start here video has no lesson: it is kept in this browser only.
// Only the course's own questions: Practice code is never read or written here.
import { LIVE, http } from '../../../../services/http';

const KEY = 'nm7-sqlcourse-code-v1'; // { "<lesson>|<key>": { sql, at } }
export const WAIT = 1200; // ms after the last keystroke before the copy goes to the account
export const MAX = 5000; // the server's limit (sqlcourse.MAX_SQL)
export const PLAYGROUND = 'playground';
const START = 'start'; // the Start here video's playground: this browser only

const readAll = () => { try { const v = JSON.parse(localStorage.getItem(KEY) || '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; } };
const id = (lesson, key) => `${lesson || START}|${key}`;
const fromServer = (lesson) => LIVE && !!lesson;

/** This browser's copy: { sql, at } or null. */
export const localCode = (lesson, key) => readAll()[id(lesson, key)] || null;
function keepLocal(lesson, key, sql, at) {
  const all = readAll();
  all[id(lesson, key)] = { sql, at };
  try { localStorage.setItem(KEY, JSON.stringify(all)); } catch { /* not kept in this browser */ }
}

const loaded = new Map(); // lesson -> Promise<{ questions, playground } | null> (the account's copies, this visit)
const accountCopy = (lesson) => {
  if (!loaded.has(lesson)) loaded.set(lesson, http(`/api/me/sqlcourse/code/${encodeURIComponent(lesson)}`).catch(() => { loaded.delete(lesson); return null; }));
  return loaded.get(lesson);
};

const timers = new Map(); // "<lesson>|<key>" -> { timer, send }
function send(lesson, key, sql) {
  if (!fromServer(lesson) || sql.length > MAX) return Promise.resolve(null);
  return http(`/api/me/sqlcourse/code/${encodeURIComponent(lesson)}`, { method: 'PUT', body: { key, sql } }).catch(() => null);
}

/** The SQL to show when an editor opens: the newer of the account's copy and this browser's, or null (the starter).
 *  A browser copy newer than the account's is sent up. */
export async function loadCode(lesson, key) {
  const mine = localCode(lesson, key);
  if (!fromServer(lesson)) return mine;
  const r = await accountCopy(lesson);
  const theirs = key === PLAYGROUND ? r?.playground : r?.questions?.[key];
  if (!r) return mine; // offline or not answered: this browser's copy
  if (mine && (!theirs || (mine.at || 0) > (theirs.at || 0))) {
    if (mine.sql !== theirs?.sql) send(lesson, key, mine.sql);
    return mine;
  }
  return theirs ? { sql: theirs.sql, at: theirs.at } : null;
}

/** The student typed: keep it in this browser now and on the account a moment after typing stops. */
export function keepCode(lesson, key, sql) {
  const text = String(sql ?? '');
  const at = Date.now();
  keepLocal(lesson, key, text, at);
  const k = id(lesson, key);
  if (!fromServer(lesson)) return;
  // the account's copy of this visit is stale now: the next open compares with this browser's newer copy
  if (loaded.has(lesson)) loaded.get(lesson).then((r) => {
    if (!r) return;
    const at2 = { sql: text, at };
    if (key === PLAYGROUND) r.playground = at2; else r.questions = { ...(r.questions || {}), [key]: at2 };
  });
  clearTimeout(timers.get(k)?.timer);
  const go = () => { timers.delete(k); return send(lesson, key, text); };
  timers.set(k, { timer: setTimeout(go, WAIT), go });
}

/** Sends every copy still waiting (an editor closes, the page is hidden). */
export function flushCode() {
  const jobs = [...timers.values()];
  timers.forEach((t) => clearTimeout(t.timer));
  return Promise.all(jobs.map((t) => t.go()));
}
if (typeof document !== 'undefined') document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') flushCode(); });

/** For tests: forget what was loaded and what waits. */
export const _resetCode = () => { loaded.clear(); timers.forEach((t) => clearTimeout(t.timer)); timers.clear(); };
