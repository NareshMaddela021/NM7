// nm7 Courses: the course list, each course's chapters and lessons, and the lesson files (content/courses/, format
// in content/courses/README.md). A course lists every planned lesson by id and title; a lesson is live when its
// file content/courses/<course>/lessons/<id>.json is in the app (lesson files load only when opened).
import COURSES_FILE from '../../content/courses/courses.json';
import SQL_COURSE from '../../content/courses/sql/course.json';
import DSA_COURSE from '../../content/courses/dsa/course.json';
import EXCEL_COURSE from '../../content/courses/excel/course.json';
import WEB_COURSE from '../../content/courses/web/course.json';
import APTITUDE_COURSE from '../../content/courses/aptitude/course.json';
import AI_COURSE from '../../content/courses/ai/course.json';
import GIT_COURSE from '../../content/courses/git/course.json';
import PY_COURSE from '../../content/courses/py/course.json';
import JS_COURSE from '../../content/courses/js/course.json';
import PE_COURSE from '../../content/courses/pe/course.json';
import GE_COURSE from '../../content/courses/ge/course.json';
import AG_COURSE from '../../content/courses/ag/course.json';
import PM_COURSE from '../../content/courses/pm/course.json';
import DA_COURSE from '../../content/courses/da/course.json';
import ST_COURSE from '../../content/courses/st/course.json';
import PB_COURSE from '../../content/courses/pb/course.json';
import ML_COURSE from '../../content/courses/ml/course.json';
import DL_COURSE from '../../content/courses/dl/course.json';
import NL_COURSE from '../../content/courses/nl/course.json';
import MLOPS_COURSE from '../../content/courses/mlops/course.json';
import { sameResult } from '../sql/sqlcore';

/* global __NM7_LESSON_FILES__ */
// Which lesson files are in the app, as "course/lesson-id", or "course/*" when every lesson the course plans has its
// file (written in by vite.config.js). The lessons themselves load through lib/lessons/load.js, which only the lesson
// page uses, so the course pages don't carry a loader per lesson. Asked only about a lesson the course plans.
const LESSON_FILES = new Set(__NM7_LESSON_FILES__);
export const hasLessonFile = (course, id) => LESSON_FILES.has(`${course}/*`) || LESSON_FILES.has(`${course}/${id}`);
const COURSE_FILES = { sql: SQL_COURSE, dsa: DSA_COURSE, excel: EXCEL_COURSE, web: WEB_COURSE, aptitude: APTITUDE_COURSE, ai: AI_COURSE, git: GIT_COURSE, py: PY_COURSE, js: JS_COURSE, pe: PE_COURSE, ge: GE_COURSE, ag: AG_COURSE, pm: PM_COURSE, da: DA_COURSE, st: ST_COURSE, pb: PB_COURSE, ml: ML_COURSE, dl: DL_COURSE, nl: NL_COURSE, mlops: MLOPS_COURSE };

export const POINTS_PER_LESSON = 5; // backend app/seek/points_rules.py LESSON
export const BASE = '/me/courses';
export const lessonPath = (course, id) => `${BASE}/${course}/${id}`;
export const coursePath = (course) => `${BASE}/${course}`;

/* ---------- Admin overrides (K3) ----------
 * Admin -> Practice -> Courses lays a hidden flag and edited words over the lesson files by id (backend
 * app/lessons/overrides.py, GET /api/me/lessons/overrides; store.js loadOverrides sets them here). A hidden lesson is
 * not live anywhere (course page, links, Daily practice) and progress on it is kept. Edited words replace only the
 * words at TEXT_PATH, and only where the lesson already has words: never the SQL, tables, Guess options or Try it's
 * expected rows, so what lessons.test.js checked stays true. */
const OVERRIDES = { hidden: new Set(), text: {} };
export function setOverrides(o) {
  OVERRIDES.hidden = new Set(Array.isArray(o?.hidden) ? o.hidden : []);
  OVERRIDES.text = o?.text && typeof o.text === 'object' ? o.text : {};
}
export const isHidden = (id) => OVERRIDES.hidden.has(id);
export const TEXT_PATH = /^(title|goal|recap\.\d{1,2}|keyPoints\.\d{1,2}|steps\.\d{1,2}\.(title|text)|steps\.\d{1,2}\.guess\.(question|right|wrong)|tryIt\.(task|hint)|tryIt\.hints\.\d{1,2}\.text)$/;

/** The lesson with edited words laid over it (a copy; the file's object is never changed). A path counts only when
 *  it is a TEXT_PATH and the lesson already has words (a string) there. */
export function applyText(lesson, text) {
  if (!lesson || !text || typeof text !== 'object') return lesson;
  const out = JSON.parse(JSON.stringify(lesson));
  for (const [path, words] of Object.entries(text)) {
    if (!TEXT_PATH.test(path) || typeof words !== 'string' || !words.trim()) continue;
    const parts = path.split('.');
    const last = parts.pop();
    let cur = out;
    for (const k of parts) cur = cur && typeof cur === 'object' ? cur[k] : undefined;
    if (cur && typeof cur === 'object' && typeof cur[last] === 'string') cur[last] = words.trim();
  }
  return out;
}

/** Every word field of a lesson an admin may edit, in lesson order: [{ path, value }] (Admin -> Practice -> Courses). */
export function textFields(lesson) {
  const out = [];
  const walk = (x, path) => {
    if (typeof x === 'string') { if (TEXT_PATH.test(path)) out.push({ path, value: x }); return; }
    if (Array.isArray(x)) x.forEach((v, i) => walk(v, `${path}.${i}`));
    else if (x && typeof x === 'object') Object.entries(x).forEach(([k, v]) => walk(v, path ? `${path}.${k}` : k));
  };
  walk(lesson, '');
  return out;
}

/** A loaded lesson as students see it: null when hidden, else with its edited words. */
export const withOverrides = (lesson) => (!lesson || isHidden(lesson.id) ? null : applyText(lesson, OVERRIDES.text[lesson.id]));

/** A course.json lesson entry: live (its file is in the app and it is not hidden) and title (edited or planned) are
 *  read when asked, so they follow the overrides. */
function entry(l, file) {
  const planned = l.title;
  return Object.defineProperties(l, {
    file: { value: file, enumerable: true },
    live: { get: () => file && !OVERRIDES.hidden.has(l.id), enumerable: true },
    hidden: { get: () => OVERRIDES.hidden.has(l.id), enumerable: true },
    title: { get: () => OVERRIDES.text[l.id]?.title || planned, enumerable: true },
  });
}

/** A course's chapters are numbered from `chapterBase` (1, or 0 for How the web works and APIs and Aptitude, visually,
 *  whose first chapters are Starting from zero and Number basics); chapterOf finds a chapter by that number. */
export const chapterOf = (course, n) => course?.chapters.find((c) => c.n === n) || null;

function buildCourse(file) {
  let n = 0;
  const base = Number.isInteger(file.chapterBase) ? file.chapterBase : 1;
  const chapters = file.chapters.map((ch, ci) => ({
    ...ch,
    n: ci + base,
    lessons: ch.lessons.map((l, li) => entry({ ...l, n: li + 1, chapter: ci + base, index: n++ }, hasLessonFile(file.id, l.id))),
  }));
  const lessons = chapters.flatMap((c) => c.lessons);
  const course = { ...file, chapters, lessons, total: lessons.length, minutes: lessons.length * (file.minutesPerLesson || 5) };
  return Object.defineProperty(course, 'live', { get: () => lessons.filter((l) => l.live).length, enumerable: true });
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
