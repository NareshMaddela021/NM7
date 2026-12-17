// nm7 Courses, PR L6-SQL: the topic intro (one per chapter) and the lesson intro card (one per lesson), in the
// extras system (format: content/courses/EXTRAS.md, "Topic intro and lesson intro"). One JSON file each in
// content/courses/<course>/intros/: <chapter id>.json (sql-ch3) and <lesson id>.json (sql-3-2). Each file is its own
// small chunk, loaded only when its lesson or topic page opens. A picture is data, drawn by the SQL scene engine
// (picture.js), never an image per lesson.
import { courseById } from '../index';

const FILES = import.meta.glob('../../../content/courses/*/intros/*.json', { import: 'default' });
const pathOf = (course, id) => `../../../content/courses/${course}/intros/${id}.json`;
const cache = new Map();

/** Is there an intro file (a chapter's topic intro or a lesson's intro card)? (No loading.) */
export const hasIntroFile = (course, id) => !!FILES[pathOf(course, id)];

/** The intro file, or null when there is none. Never throws: a file that fails to load counts as none. */
export function loadIntro(course, id) {
  const p = pathOf(course, id);
  if (!FILES[p]) return Promise.resolve(null);
  if (!cache.has(p)) cache.set(p, FILES[p]().then((x) => x || null, () => { cache.delete(p); return null; }));
  return cache.get(p);
}

/** The chapter (from course.json) a lesson opens, when it is the chapter's first lesson; else null. */
export function chapterOpenedBy(courseId, lessonId) {
  const course = courseById(courseId);
  const ch = course?.chapters.find((c) => c.lessons[0]?.id === lessonId);
  return ch || null;
}

/** A lesson's reading steps: { lessonIntro, topicIntro } (topicIntro only on a chapter's first lesson), each null when
 *  there is none. Merge into the lesson's extras ({ ...extras, ...intros }) so lib/lessons/steps.js sees them. */
export async function loadLessonIntros(courseId, lessonId) {
  const ch = chapterOpenedBy(courseId, lessonId);
  const [lessonIntro, topicIntro] = await Promise.all([loadIntro(courseId, lessonId), ch ? loadIntro(courseId, ch.id) : null]);
  return { lessonIntro, topicIntro };
}

/** The 'What is X?' card's reading time in words (about a minute; the validator keeps it to MAX_CARD_WORDS). */
export const words = (s) => String(s || '').trim().split(/\s+/).filter(Boolean).length;
export const cardWords = (x) => ['name', 'definition', 'when', 'example', 'usedIn'].reduce((n, k) => n + words(x?.[k]), 0)
  + words(x?.picture?.caption);
