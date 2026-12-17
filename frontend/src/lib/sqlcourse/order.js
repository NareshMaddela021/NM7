// SQL course mode (PR CM3): the course order, from content/sqlcourse/order.json (the shared contract of PLAN CM).
// Start here comes before chapter 1; each chapter lists its lessons in order with the number students see ("3.2"), a
// New or Moved badge and the chapter's database(s). Lesson ids are the internal ids of content/courses/sql/course.json
// and never change (progress, points and old links stay with their lesson); order.test.js keeps both files the same.
import ORDER from '../../content/sqlcourse/order.json';

export const START_HERE = ORDER.startHere;
export const CHAPTERS = ORDER.chapters;

const LESSONS = CHAPTERS.flatMap((c) => c.lessons.map((l) => ({ ...l, chapter: c.n })));
const BY_ID = new Map(LESSONS.map((l) => [l.id, l]));

/** Every lesson in course order: [{ id, display, title, badge, minutes, chapter }]. */
export const lessonsInOrder = () => LESSONS;

/** The number students see for a lesson id ("2.7" for sql-1-7, CASE basics), or '' for an unknown id. */
export const displayNumber = (id) => BY_ID.get(id)?.display || '';

/** The chapter a lesson sits in ({ n, title, db, lessons }), or null for an unknown id. */
export function chapterOf(id) {
  const l = BY_ID.get(id);
  return l ? CHAPTERS.find((c) => c.n === l.chapter) || null : null;
}

/** A chapter by its number (1 to 10), or null. */
export const chapterByNumber = (n) => CHAPTERS.find((c) => c.n === Number(n)) || null;

/** The lesson after / before `id` in course order (null at the ends or for an unknown id). */
export function nextInOrder(id) {
  const i = LESSONS.findIndex((l) => l.id === id);
  return i < 0 ? null : LESSONS[i + 1] || null;
}
export function prevInOrder(id) {
  const i = LESSONS.findIndex((l) => l.id === id);
  return i <= 0 ? null : LESSONS[i - 1];
}

/** { lessons, minutes } of the whole course: Start here plus every lesson. */
export function courseTotals() {
  const minutes = START_HERE.reduce((n, x) => n + x.minutes, 0) + LESSONS.reduce((n, l) => n + l.minutes, 0);
  return { lessons: LESSONS.length, chapters: CHAPTERS.length, minutes };
}
