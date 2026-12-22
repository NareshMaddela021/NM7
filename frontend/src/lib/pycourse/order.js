// Python course (PLAN PY): the course order, from content/pycourse/order.json. Start here (0.1, 0.2 and the quick
// check) comes before Chapter 0 (Before you code, lessons 0.3 to 0.7, no Python); then chapters 1 to 14. Lesson ids
// are py-<chapter>-<n> and never change. order.test.js keeps this file, course.json and the backend catalog the same.
import ORDER from '../../content/pycourse/order.json';

export const COURSE_ID = 'py';
export const START_HERE = ORDER.startHere;
export const CHAPTERS = ORDER.chapters;
export const QUICK_CHECK_ID = 'py-start-check';
/** Chapter 0 has no Python: picture exercises (0.3 to 0.6) and typing tasks (0.7); the quick check skips it. */
export const NO_CODE_CHAPTER = 0;

const LESSONS = CHAPTERS.flatMap((c) => c.lessons.map((l, k) => ({ ...l, chapter: c.n, k: k + 1 })));
const BY_ID = new Map(LESSONS.map((l) => [l.id, l]));

export const lessonsInOrder = () => LESSONS;
export const lessonEntry = (id) => BY_ID.get(id) || null;
export const positionOf = (id) => LESSONS.findIndex((l) => l.id === id);
export const chapterOf = (id) => { const l = BY_ID.get(id); return l ? CHAPTERS.find((c) => c.n === l.chapter) || null : null; };
/** A lesson's name as students see it: "4.2 for and range". */
export const lessonName = (id) => { const l = BY_ID.get(id); return l ? `${l.display} ${l.title}` : id; };

export function courseTotals() {
  const minutes = START_HERE.reduce((n, x) => n + (x.minutes || 0), 0) + LESSONS.reduce((n, l) => n + l.minutes, 0);
  return { lessons: LESSONS.length, chapters: CHAPTERS.length, minutes };
}
