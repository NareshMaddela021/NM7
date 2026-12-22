// Code courses in course mode (PLAN DSA-BEGINNER, PLAN PY): the browser side of /api/me/<name> (backend
// app/lessons/codecourse.py): dsacourse for the DSA course (lib/dsacourse/api.js), pycourse for the Python course.
// Without a server (the preview build) every call answers null and the screens keep the result in this browser.
import { LIVE, http } from '../../services/http';

const enc = encodeURIComponent;
const quiet = (p) => p.catch(() => null);

/** PLAN PY: the same calls for any code course (name: dsacourse or pycourse, the server's /api/me/<name>). */
export function apiOf(name) {
  const base = `/api/me/${name}`;
  return {
    /** { check: { passed, best, tries, total, pass } | null, skips: [lesson ids the check skips] } or null. */
    loadStart: () => (LIVE ? quiet(http(`${base}/start`)) : Promise.resolve(null)),
    /** Mark the quick check: { right, total, passed, results, key (once passed), why, check } or null. */
    sendCheck: (answers) => (LIVE ? http(`${base}/start/check`, { method: 'POST', body: { answers } }) : Promise.resolve(null)),
    /** A lesson's course problems solved on the account: { questions: { id: { solved, tries } }, practiceDone, ... }. */
    loadMine: (lesson) => (LIVE ? quiet(http(`${base}/lessons/${enc(lesson)}`)) : Promise.resolve(null)),
    /** One problem's result from this browser: { lang, passed, passedTests, totalTests } -> { solved, progress }. */
    sendResult: (qid, body) => (LIVE ? http(`${base}/questions/${enc(qid)}/result`, { method: 'POST', body }) : Promise.resolve(null)),
    /** A chapter's grand assignment result -> { passed, first, points }. */
    sendGrand: (chapter, body) => (LIVE ? http(`${base}/grand/${enc(chapter)}/result`, { method: 'POST', body }) : Promise.resolve(null)),
  };
}

