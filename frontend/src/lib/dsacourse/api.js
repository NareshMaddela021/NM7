// DSA course (PLAN DSA-BEGINNER), browser side of /api/me/dsacourse (backend app/lessons/dsacourse.py). The browser
// runs a Python or JavaScript answer against the problem's tests and reports the result; the server keeps it and
// completes Coding practice and the Assignment. Java and C++ never reach the server from here: they will run on the
// code runner later (no runner is called now, nothing is spent). The Start here quick check is marked on the server.
// Without a server (the preview build) every call answers null and the screens keep the result in this browser.
import { LIVE, http } from '../../services/http';

const enc = encodeURIComponent;
const quiet = (p) => p.catch(() => null);

/** { check: { passed, best, tries, total, pass } | null, skips: [lesson ids chapter 1 has] } or null. */
export const loadStart = () => (LIVE ? quiet(http('/api/me/dsacourse/start')) : Promise.resolve(null));
/** Mark the quick check: { right, total, passed, results, key (once passed), why, check } or null. */
export const sendCheck = (answers) => (LIVE ? http('/api/me/dsacourse/start/check', { method: 'POST', body: { answers } }) : Promise.resolve(null));
/** A lesson's course problems solved on the account: { questions: { id: { solved, tries } }, practiceDone, ... }. */
export const loadMine = (lesson) => (LIVE ? quiet(http(`/api/me/dsacourse/lessons/${enc(lesson)}`)) : Promise.resolve(null));
/** One problem's result from this browser: { lang, passed, passedTests, totalTests } -> { solved, progress }. */
export const sendResult = (qid, body) => (LIVE ? http(`/api/me/dsacourse/questions/${enc(qid)}/result`, { method: 'POST', body }) : Promise.resolve(null));
/** A chapter's grand assignment result -> { passed, first, points }. */
export const sendGrand = (chapter, body) => (LIVE ? http(`/api/me/dsacourse/grand/${enc(chapter)}/result`, { method: 'POST', body }) : Promise.resolve(null));
