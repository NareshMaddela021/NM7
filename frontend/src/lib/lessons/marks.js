// nm7 Courses: where I got to inside a lesson I have not finished yet, kept in this browser only (a convenience, never
// the record: the lesson's done state, points and streak are the server's, app/lessons/router.py). Practise sends me
// to the normal SQL problem page; when I come back, Step through and Try it stay done, so Practise is still open and
// the lesson can complete. Blocked or cleared storage just means starting the lesson's steps again.
import { storedId } from './renumber';

const KEY = 'nm7-lesson-steps-v1'; // per lesson, under its stored id (renumber.js), so a moved lesson keeps its marks

function read() {
  try {
    const v = JSON.parse(localStorage.getItem(KEY) || '{}');
    return v && typeof v === 'object' ? v : {};
  } catch { return {}; }
}

/** { watched, tried, tries, topic, intro } for a lesson (false / 0 when not saved). tries: Try it runs before the right
 *  one; topic and intro: the reading steps (PR L6-SQL), kept here too so they show as read at once. */
export function getMarks(id) {
  const m = read()[storedId(id)] || {};
  return { watched: m.watched === true, tried: m.tried === true, tries: Number.isInteger(m.tries) && m.tries >= 0 ? m.tries : 0,
    topic: m.topic === true, intro: m.intro === true };
}

/** Save `watched` and/or `tried` (true only: a step once done stays done) and `tries` (a whole number). */
export function setMark(id, patch) {
  try {
    const all = read();
    const key = storedId(id);
    const was = all[key] || {};
    all[key] = { ...was, ...Object.fromEntries(Object.entries(patch).filter(([k, v]) => v === true || (k === 'tries' && Number.isInteger(v) && v >= 0))) };
    localStorage.setItem(KEY, JSON.stringify(all));
  } catch { /* storage blocked: the page still works, this lesson's steps are not remembered */ }
}
