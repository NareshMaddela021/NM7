// DSA course mode (PLAN DSA-BEGINNER, DSA-0): the course order, from content/dsacourse/order.json. Start here comes
// before chapter 1; each chapter lists its lessons in order with the number students see ("3.2"). Lesson ids are the
// internal ids of content/courses/dsa/course.json and never change (progress, points and old links stay with their
// lesson): a reused slot keeps its old lesson's id (dsa-2-2, now 3.3 Max and min), a new lesson has a new id
// (dsa-b1-1, 1.1 print). `reuses` and `redirects` are internal only: nothing a student sees names them.
// order.test.js keeps this file, course.json and the backend's catalog the same.
import ORDER from '../../content/dsacourse/order.json';

export const COURSE_ID = 'dsa';
export const START_HERE = ORDER.startHere;
export const CHAPTERS = ORDER.chapters;
/** An old lesson id that was folded into another lesson: { old: new }. */
export const REDIRECTS = ORDER.redirects || {};
/** The Start here quick check: passing it marks Chapter 1 as skipped by the check (WRITING.md, "Quick check"). */
export const QUICK_CHECK_ID = 'dsa-start-check';
/** Chapter 1 is Python only (no language switch); the quick check skips it. */
export const PYTHON_CHAPTER = 1;

const LESSONS = CHAPTERS.flatMap((c) => c.lessons.map((l, k) => ({ ...l, chapter: c.n, k: k + 1 })));
const BY_ID = new Map(LESSONS.map((l) => [l.id, l]));

/** Every lesson in course order: [{ id, display, title, minutes, chapter, k, reuses? }]. */
export const lessonsInOrder = () => LESSONS;
/** The lesson entry for an id, or null. */
export const lessonEntry = (id) => BY_ID.get(id) || null;
/** The number students see ("3.3" for dsa-2-2), or ''. */
export const displayNumber = (id) => BY_ID.get(id)?.display || '';
/** A lesson's place in course order (0-based), -1 for an unknown id. */
export const positionOf = (id) => LESSONS.findIndex((l) => l.id === id);
/** The chapter a lesson sits in ({ n, id, title, lang, lessons }), or null. */
export function chapterOf(id) {
  const l = BY_ID.get(id);
  return l ? CHAPTERS.find((c) => c.n === l.chapter) || null : null;
}
/** The code languages a lesson's code panel offers: Python only in chapter 1, the four elsewhere. */
export const lessonLangs = (id) => (chapterOf(id)?.lang === 'python' ? ['python'] : ['python', 'javascript', 'java', 'cpp']);
/** Today's id for an old lesson id that moved into another lesson (else the id itself). */
export const redirectOf = (id) => REDIRECTS[id] || id;

/** { lessons, chapters, minutes } of the whole course. */
export function courseTotals() {
  const minutes = START_HERE.reduce((n, x) => n + x.minutes, 0) + LESSONS.reduce((n, l) => n + l.minutes, 0);
  return { lessons: LESSONS.length, chapters: CHAPTERS.length, minutes };
}
