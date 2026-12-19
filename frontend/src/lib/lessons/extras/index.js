// nm7 Courses, lesson extras (PR L1, the 6-step lesson): a lesson's Cheat sheet, Quiz and Assignment, one JSON file
// per lesson in content/courses/<course>/extras/<lesson>.json (format: content/courses/EXTRAS.md). Each file is its
// own small chunk, loaded when its lesson opens; a lesson with no file has no extras yet, and those steps show as
// "Coming soon" and are skipped for completion (lib/lessons/steps.js).
// The DSA course's loaders are in dsaFiles.js, a chunk loaded with the first DSA lesson's extras (the lesson page budget).
const FILES = import.meta.glob(['../../../content/courses/*/extras/*.json', '!../../../content/courses/dsa/extras/*.json'], { import: 'default' });
const LAZY = { dsa: () => import('./dsaFiles.js').then((m) => m.DSA_FILES) };
const pathOf = (course, id) => `../../../content/courses/${course}/extras/${id}.json`;
const cache = new Map();
let lazyFiles = {};

/** Does this lesson have an extras file? (No loading; for a course whose loaders load lazily (DSA), only once one of
 *  its lessons' extras has been asked for: use loadExtras.) */
export const hasExtrasFile = (course, id) => !!(FILES[pathOf(course, id)] || lazyFiles[course]?.[pathOf(course, id)]);

const filesOf = async (course) => {
  if (!LAZY[course]) return FILES;
  if (!lazyFiles[course]) lazyFiles = { ...lazyFiles, [course]: await LAZY[course]() };
  return lazyFiles[course];
};

/** The lesson's extras ({ cheatSheet, quiz, assignment }, any of them may be missing), or null when it has none yet.
 *  Never throws: a file that fails to load counts as none (the lesson still works). */
export function loadExtras(course, id) {
  const p = pathOf(course, id);
  if (!LAZY[course] && !FILES[p]) return Promise.resolve(null);
  if (!cache.has(p)) {
    const got = filesOf(course).then((files) => (files[p] ? files[p]() : null));
    cache.set(p, got.then((x) => x || null, () => { cache.delete(p); return null; }));
  }
  return cache.get(p);
}

/** The engines an Assignment can be checked in today. A new engine adds its checker here (and in validate.js). */
export const ASSIGNMENT_ENGINES = ['sql'];

/** Which extras this lesson really has, as the steps see them (PR L6-SQL: topic and intro, the reading steps). */
export function extrasParts(extras) {
  return {
    topic: !!extras?.topicIntro,
    intro: !!extras?.lessonIntro,
    cheatsheet: !!extras?.cheatSheet,
    quiz: Array.isArray(extras?.quiz) && extras.quiz.length > 0,
    assignment: !!extras?.assignment && ASSIGNMENT_ENGINES.includes(extras.assignment.engine),
  };
}
