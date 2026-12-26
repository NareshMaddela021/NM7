// Aptitude course: the course order, from content/aptitudecourse/order.json. No Start here and no Chapter 0: Chapters 1
// to 22, 120 lessons, one video each. The 46 lessons of Aptitude, visually keep their ids (aptitude-0-1 is 1.1), the new
// ones are aptitude-n<chapter>-<n>; ids never change. Each lesson lists the exams it is asked in (exams: placements,
// banking, ssc, railways), which the course menu filters by. content.test.js keeps this file, course.json and the
// backend catalog the same.
import ORDER from '../../content/aptitudecourse/order.json';

export const COURSE_ID = 'aptitude';
export const START_HERE = ORDER.startHere;
export const CHAPTERS = ORDER.chapters;
/** The exams a lesson can be tagged with: [{ id, name }]. */
export const EXAMS = ORDER.exams;
/** No quick check in this course (nothing to skip). */
export const QUICK_CHECK_ID = null;

const LESSONS = CHAPTERS.flatMap((c) => c.lessons.map((l, k) => ({ ...l, chapter: c.n, k: k + 1 })));
const BY_ID = new Map(LESSONS.map((l) => [l.id, l]));

export const lessonsInOrder = () => LESSONS;
export const lessonEntry = (id) => BY_ID.get(id) || null;
export const positionOf = (id) => LESSONS.findIndex((l) => l.id === id);
export const chapterOf = (id) => { const l = BY_ID.get(id); return l ? CHAPTERS.find((c) => c.n === l.chapter) || null : null; };
/** A lesson's name as students see it: "3.2 Quadratic equations, bank style". */
export const lessonName = (id) => { const l = BY_ID.get(id); return l ? `${l.display} ${l.title}` : id; };

export function courseTotals() {
  const minutes = START_HERE.reduce((n, x) => n + (x.minutes || 0), 0) + LESSONS.reduce((n, l) => n + l.minutes, 0);
  return { lessons: LESSONS.length, chapters: CHAPTERS.length, minutes };
}
