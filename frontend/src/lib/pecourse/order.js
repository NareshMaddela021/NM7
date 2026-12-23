// Prompt engineering course: the course order, from content/pecourse/order.json. Start here (0.1 and 0.2, two videos)
// comes before Chapter 1; then chapters 1 to 10. There is no Chapter 0 and no quick check. Lesson ids are
// pe-<chapter>-<n> and never change. content.test.js keeps this file, course.json and the backend catalog the same.
import ORDER from '../../content/pecourse/order.json';

export const COURSE_ID = 'pe';
export const START_HERE = ORDER.startHere;
export const CHAPTERS = ORDER.chapters;
/** No quick check in this course (nothing to skip). */
export const QUICK_CHECK_ID = null;
/** The chapter whose practice is Python in the browser (with a stub ask_ai()); every other chapter's is prompts. */
export const PYTHON_CHAPTER = 7;

const LESSONS = CHAPTERS.flatMap((c) => c.lessons.map((l, k) => ({ ...l, chapter: c.n, k: k + 1 })));
const BY_ID = new Map(LESSONS.map((l) => [l.id, l]));

export const lessonsInOrder = () => LESSONS;
export const lessonEntry = (id) => BY_ID.get(id) || null;
export const positionOf = (id) => LESSONS.findIndex((l) => l.id === id);
export const chapterOf = (id) => { const l = BY_ID.get(id); return l ? CHAPTERS.find((c) => c.n === l.chapter) || null : null; };
/** A lesson's name as students see it: "2.1 The four parts of a good prompt". */
export const lessonName = (id) => { const l = BY_ID.get(id); return l ? `${l.display} ${l.title}` : id; };

export function courseTotals() {
  const minutes = START_HERE.reduce((n, x) => n + (x.minutes || 0), 0) + LESSONS.reduce((n, l) => n + l.minutes, 0);
  return { lessons: LESSONS.length, chapters: CHAPTERS.length, minutes };
}
