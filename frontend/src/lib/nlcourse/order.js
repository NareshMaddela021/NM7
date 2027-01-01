// NLP course: the course order, from content/nlcourse/order.json. Start here (0.1 to 0.3, three videos: Chapter 0 of
// the syllabus) comes before Chapter 1; then chapters 1 to 9. There is no Chapter 0 of lessons and no quick check.
// Lesson ids are nl-<chapter>-<n> and never change; lesson titles match the video files. content.test.js keeps this
// file, course.json and the backend catalog the same.
import ORDER from '../../content/nlcourse/order.json';

export const COURSE_ID = 'nl';
export const START_HERE = ORDER.startHere;
export const CHAPTERS = ORDER.chapters;
/** No quick check in this course (nothing to skip). */
export const QUICK_CHECK_ID = null;

const LESSONS = CHAPTERS.flatMap((c) => c.lessons.map((l, k) => ({ ...l, chapter: c.n, k: k + 1 })));
const BY_ID = new Map(LESSONS.map((l) => [l.id, l]));

export const lessonsInOrder = () => LESSONS;
export const lessonEntry = (id) => BY_ID.get(id) || null;
export const positionOf = (id) => LESSONS.findIndex((l) => l.id === id);
export const chapterOf = (id) => { const l = BY_ID.get(id); return l ? CHAPTERS.find((c) => c.n === l.chapter) || null : null; };
/** A lesson's name as students see it: "2.2 TF-IDF". */
export const lessonName = (id) => { const l = BY_ID.get(id); return l ? `${l.display} ${l.title}` : id; };

export function courseTotals() {
  const minutes = START_HERE.reduce((n, x) => n + (x.minutes || 0), 0) + LESSONS.reduce((n, l) => n + l.minutes, 0);
  return { lessons: LESSONS.length, chapters: CHAPTERS.length, minutes };
}
