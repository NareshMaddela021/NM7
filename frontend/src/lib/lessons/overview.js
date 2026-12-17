// nm7 Courses, the course page's overview (PR L2), pure: what each lesson has without loading it, the 6 step dots per
// lesson, total hours (and how they are worked out) and "This course includes". Nothing here is typed in by hand: it
// comes from the lesson files and their extras, read at build time (vite.config.js __NM7_LESSON_META__: per lesson its
// minutes when not the course's usual, a video, a cheat sheet, a quiz, the assignment's engine). The step rules are the
// 6-step lesson's (lib/lessons/steps.js stepMissing), written again here so the course page does not carry the lesson
// player; overview.test.js checks both give the same steps on every lesson file. About this course and What you'll
// learn are each course's content/courses/<course>/overview.json, loaded only by the course page (loadCourseWords).

import { hasQuiz } from './quiz';

/* global __NM7_LESSON_META__ */
const META = typeof __NM7_LESSON_META__ === 'object' && __NM7_LESSON_META__ ? __NM7_LESSON_META__ : {};

/** The 6 steps, in order (lib/lessons/steps.js STEPS). */
export const STEPS = ['watch', 'understand', 'cheatsheet', 'quiz', 'practise', 'assignment'];
/** The engines an Assignment can be checked in (lib/lessons/extras ASSIGNMENT_ENGINES; the test keeps them equal). */
export const DOT_ENGINES = ['sql'];

const WORDS = import.meta.glob('../../content/courses/*/overview.json', { import: 'default' });
const words = new Map();
/** A course's { intro, learn: [5 or 6 points] }, or null when it has none. Never throws. */
export function loadCourseWords(id) {
  const p = `../../content/courses/${id}/overview.json`;
  if (!WORDS[p]) return Promise.resolve(null);
  if (!words.has(p)) words.set(p, WORDS[p]().then((x) => x || null, () => { words.delete(p); return null; }));
  return words.get(p);
}

/** The minutes each extra takes, for total hours (estimates, shown on the page next to the total). */
export const EST = { cheatSheet: 3, quiz: 5, assignment: 15, chapterQuiz: 10 };

/** What a lesson has: { minutes, video, cheatSheet, quiz, assignment } (assignment: its engine, or ''). Every function
 *  here reads the build's lesson index; `meta` (same shape) is for a course page shown with other data. */
export function lessonMeta(course, lesson, meta = META) {
  const m = meta[`${course.id}/${lesson.id}`] || {};
  return {
    minutes: Number.isFinite(m.m) ? m.m : course.minutesPerLesson || 5,
    video: !!m.v,
    cheatSheet: !!m.c,
    quiz: !!m.q,
    assignment: typeof m.a === 'string' ? m.a : '',
  };
}

/** The steps a lesson has (the ones the lesson page counts), in order: Understand and Practise always, Watch with a
 *  video, Cheat sheet, Quiz and Assignment with their extras (an Assignment only in an engine the page can check). */
export function lessonSteps(course, lesson, meta = META) {
  const m = lessonMeta(course, lesson, meta);
  const has = { watch: m.video, understand: true, cheatsheet: m.cheatSheet, quiz: m.quiz, practise: true, assignment: DOT_ENGINES.includes(m.assignment) };
  return STEPS.filter((k) => has[k]);
}

/** A lesson's 6 dots: [{ step, has, done }]. `saved` is the server's record of the steps done (GET /api/me/lessons
 *  steps[lesson]). A lesson finished before the 6 steps (`complete` with nothing saved) did Step through and Practise
 *  under the old rule, so those two show done; nothing else is assumed. A step the lesson does not have is a hollow dot. */
export function lessonDots(course, lesson, saved = [], complete = false, meta = META) {
  const has = new Set(lessonSteps(course, lesson, meta));
  const done = new Set(Array.isArray(saved) ? saved : []);
  if (complete && !done.size) { done.add('understand'); done.add('practise'); }
  return STEPS.map((step) => ({ step, has: has.has(step), done: has.has(step) && done.has(step) }));
}

/** "This course includes", counted from the files: only what exists (a 0 is left out). Lessons, videos, cheat sheets,
 *  quizzes and assignments count live lessons; chapter quizzes the ones in the app; exam and certificate are yes / no. */
export function courseIncludes(course, meta = META) {
  const live = course.lessons.filter((l) => l.live);
  const metas = live.map((l) => lessonMeta(course, l, meta));
  const rows = [
    ['lessons', live.length],
    ['videos', metas.filter((m) => m.video).length],
    ['cheatSheets', metas.filter((m) => m.cheatSheet).length],
    ['quizzes', metas.filter((m) => m.quiz).length],
    ['assignments', live.filter((l) => lessonSteps(course, l, meta).includes('assignment')).length],
    ['chapterQuizzes', course.chapters.filter((ch) => hasQuiz(course.id, ch.quiz)).length],
    ['exam', course.exam ? 1 : 0],
    ['certificate', course.certificate ? 1 : 0],
  ];
  return rows.filter(([, n]) => n > 0).map(([key, n]) => ({ key, n }));
}

/** Total hours, and how: { minutes, hours, parts: [{ key, n, each, minutes }] }. Lessons add their own minutes (live
 *  lessons, from the lesson files); each cheat sheet, lesson quiz, assignment and chapter quiz adds its EST minutes.
 *  hours is rounded to the nearest half hour (never below half an hour when there is anything). */
export function courseHours(course, meta = META) {
  const live = course.lessons.filter((l) => l.live);
  const metas = live.map((l) => lessonMeta(course, l, meta));
  const lessonMin = metas.reduce((a, m) => a + m.minutes, 0);
  const inc = Object.fromEntries(courseIncludes(course, meta).map((r) => [r.key, r.n]));
  const parts = [
    { key: 'lessons', n: live.length, each: live.length ? Math.round((lessonMin / live.length) * 10) / 10 : 0, minutes: lessonMin },
    ...['cheatSheet', 'quiz', 'assignment', 'chapterQuiz'].map((k) => {
      const n = inc[{ cheatSheet: 'cheatSheets', quiz: 'quizzes', assignment: 'assignments', chapterQuiz: 'chapterQuizzes' }[k]] || 0;
      return { key: k, n, each: EST[k], minutes: n * EST[k] };
    }),
  ].filter((p) => p.n > 0);
  const minutes = parts.reduce((a, p) => a + p.minutes, 0);
  const hours = minutes ? Math.max(0.5, Math.round(minutes / 30) / 2) : 0;
  return { minutes, hours, parts };
}

/** A chapter's lessons that have a cheat sheet (live ones only), in order. */
export const chapterSheets = (course, ch, meta = META) => ch.lessons.filter((l) => l.live && lessonMeta(course, l, meta).cheatSheet);

/** { done, total } of the steps across the course (the step dots), for "x of y steps". */
export function stepTotals(course, steps = {}, done = {}) {
  let d = 0; let n = 0;
  for (const l of course.lessons) {
    if (!l.live) continue;
    for (const dot of lessonDots(course, l, steps[l.id], !!done[l.id])) { if (dot.has) { n += 1; if (dot.done) d += 1; } }
  }
  return { done: d, total: n };
}
