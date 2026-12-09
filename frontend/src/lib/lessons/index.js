// nm7 Courses: the course list, each course's chapters and lessons, and the lesson files (content/courses/, format
// in content/courses/README.md). A course lists every planned lesson by id and title; a lesson is live when its
// file content/courses/<course>/lessons/<id>.json is in the app (lesson files load only when opened).
import COURSES_FILE from '../../content/courses/courses.json';
import SQL_COURSE from '../../content/courses/sql/course.json';
import DSA_COURSE from '../../content/courses/dsa/course.json';
import { sameResult } from '../sql/sqlcore';

const LESSON_FILES = import.meta.glob('../../content/courses/*/lessons/*.json', { import: 'default' });
const pathOf = (course, id) => `../../content/courses/${course}/lessons/${id}.json`;
const COURSE_FILES = { sql: SQL_COURSE, dsa: DSA_COURSE };

export const POINTS_PER_LESSON = 5; // backend app/seek/points_rules.py LESSON
export const BASE = '/me/courses';
export const lessonPath = (course, id) => `${BASE}/${course}/${id}`;
export const coursePath = (course) => `${BASE}/${course}`;

function buildCourse(file) {
  let n = 0;
  const chapters = file.chapters.map((ch, ci) => ({
    ...ch,
    n: ci + 1,
    lessons: ch.lessons.map((l, li) => ({ ...l, n: li + 1, chapter: ci + 1, index: n++, live: !!LESSON_FILES[pathOf(file.id, l.id)] })),
  }));
  const lessons = chapters.flatMap((c) => c.lessons);
  return { ...file, chapters, lessons, total: lessons.length, live: lessons.filter((l) => l.live).length, minutes: lessons.length * (file.minutesPerLesson || 5) };
}

const BUILT = Object.fromEntries(Object.entries(COURSE_FILES).map(([id, f]) => [id, buildCourse(f)]));
export const courseById = (id) => BUILT[id] || null;

/** The Courses page's cards, in order: [{ id, title, line, status: 'live' | 'next' | 'later', course }]. Only a live
 *  course opens; 'next' says Coming next and 'later' says Later. */
export const COURSE_CARDS = COURSES_FILE.courses.map((c) => ({ ...c, course: c.status === 'live' ? courseById(c.id) : null }));

export function lessonInfo(courseId, id) {
  const c = courseById(courseId);
  return c?.lessons.find((l) => l.id === id) || null;
}

const cache = new Map();
/** The lesson's JSON (null when it is not in the app). */
export function loadLesson(courseId, id) {
  const p = pathOf(courseId, id);
  if (!LESSON_FILES[p]) return Promise.resolve(null);
  if (!cache.has(p)) cache.set(p, LESSON_FILES[p]().catch((e) => { cache.delete(p); throw e; }));
  return cache.get(p);
}

/** The next live lesson after `id` in the course (null after the last one). */
export function nextLesson(courseId, id) {
  const c = courseById(courseId);
  const i = c ? c.lessons.findIndex((l) => l.id === id) : -1;
  return i < 0 ? null : c.lessons.slice(i + 1).find((l) => l.live) || null;
}
export function prevLesson(courseId, id) {
  const c = courseById(courseId);
  const i = c ? c.lessons.findIndex((l) => l.id === id) : -1;
  return i <= 0 ? null : [...c.lessons.slice(0, i)].reverse().find((l) => l.live) || null;
}

/** The lesson to continue with: the first live lesson not done (null when every live lesson is done). */
export function currentLesson(course, done) {
  return course?.lessons.find((l) => l.live && !done?.[l.id]) || null;
}

/** { done, total } for a course or one chapter (total counts every planned lesson). */
export function progressOf(lessons, done) {
  return { done: lessons.filter((l) => done?.[l.id]).length, total: lessons.length };
}

/* ---------- Try it ---------- */

const sameNames = (a, b) => a.length === b.length && a.every((c, k) => String(c).toLowerCase() === String(b[k]).toLowerCase());
/** Is my result the expected one? The SQL practice judge's own rule (lib/sql/sqlcore sameResult); with `names` (the
 *  Aliases lesson) the column names must match too. */
export const tryItRight = (tryIt, got, expected) => !!got && !got.error && sameResult(got, expected, !!tryIt?.ordered)
  && (!tryIt?.names || sameNames(got.columns, expected.columns));

/** The hint for a wrong Try it: the first rule that fits, else the lesson's default hint.
 *  when: { sql: 'regex' } (matches my SQL, case-insensitive) | { result: 'error' | 'empty' | 'columns' | 'rows' | 'names' }. */
export function hintFor(tryIt, code, got, expected) {
  const text = String(code || '');
  for (const h of tryIt?.hints || []) {
    const w = h.when || {};
    if (w.sql && new RegExp(w.sql, 'i').test(text)) return h.text;
    if (w.result === 'error' && got?.error) return h.text;
    if (got && !got.error && expected) {
      if (w.result === 'empty' && got.rows.length === 0 && expected.rows.length > 0) return h.text;
      if (w.result === 'columns' && got.columns.length !== expected.columns.length) return h.text;
      if (w.result === 'rows' && got.rows.length !== expected.rows.length) return h.text;
      if (w.result === 'names' && !sameNames(got.columns, expected.columns)) return h.text;
    }
  }
  return tryIt?.hint || 'Compare your rows with the expected ones and try again.';
}
