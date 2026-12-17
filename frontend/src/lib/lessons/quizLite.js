// nm7 Courses: what the course page needs of the chapter quizzes, without the map of every quiz file (quiz.js
// QUIZ_FILES, which loads with the quiz itself). QUIZ_RANGES lists, per course, the first and last quiz number of its
// quiz files (content/courses/<course>/quizzes/<course>-q<n>.json, every number in between); quiz.test.js checks it
// against the files, so add a course's quizzes here when its files arrive.
const QUIZ_RANGES = { ai: [1, 8], aptitude: [0, 10], dsa: [1, 16], excel: [1, 11], git: [1, 10], sql: [1, 10], web: [0, 9] };

export const POINTS_PER_QUIZ = 10; // backend points_rules.COURSE_QUIZ

/** Is the quiz in the app (its question file exists)? The same answer as quiz.js hasQuiz. */
export function quizListed(course, id) {
  const r = QUIZ_RANGES[course];
  const m = r && new RegExp(`^${course}-q(0|[1-9]\\d*)$`).exec(typeof id === 'string' ? id : '');
  return !!m && Number(m[1]) >= r[0] && Number(m[1]) <= r[1];
}

/** Every quiz id QUIZ_RANGES lists (for quiz.test.js). */
export const listedQuizzes = () => Object.entries(QUIZ_RANGES).flatMap(([c, [a, b]]) => Array.from({ length: b - a + 1 }, (_, i) => `${c}-q${a + i}`));

/** { done, total } of a course's chapter quizzes passed. */
export function quizProgress(course, quizzes) {
  const ids = (course?.chapters || []).map((c) => c.quiz).filter(Boolean);
  return { done: ids.filter((q) => quizzes?.[q]?.passed).length, total: ids.length };
}

/** "8 Dec 2026" for a time in ms (or ''). */
export const certDate = (ms) => { try { return ms ? new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : ''; } catch { return ''; } };
