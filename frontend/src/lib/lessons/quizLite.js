// nm7 Courses: what the course page needs of the chapter quizzes, without the map of every quiz file (quiz.js
// QUIZ_FILES, which loads with the quiz itself). QUIZ_RANGES lists, per course, the first and last quiz number of its
// quiz files (content/courses/<course>/quizzes/<course>-q<n>.json, every number in between); quiz.test.js checks it
// against the files, so add a course's quizzes here when its files arrive. The DSA course (PLAN DSA-BEGINNER) is
// written chapter by chapter, so its quizzes are the ones its course.json names (a chapter names its quiz, dsa-q<20+n>,
// when the file arrives; quiz.test.js checks both match).
import DSA from '../../content/courses/dsa/course.json';
import PY from '../../content/courses/py/course.json';
import JS from '../../content/courses/js/course.json';
import PE from '../../content/courses/pe/course.json';
import GE from '../../content/courses/ge/course.json';
import AG from '../../content/courses/ag/course.json';
import PM from '../../content/courses/pm/course.json';
import DA from '../../content/courses/da/course.json';
import APT from '../../content/courses/aptitude/course.json';
import ST from '../../content/courses/st/course.json';
import PB from '../../content/courses/pb/course.json';
import ML from '../../content/courses/ml/course.json';
import DL from '../../content/courses/dl/course.json';
import NL from '../../content/courses/nl/course.json';
import MLOPS from '../../content/courses/mlops/course.json';

const QUIZ_RANGES = { ai: [1, 8], excel: [1, 18], git: [1, 10], sql: [1, 10], web: [0, 9] };
// PLAN PY: the Python course the same way (py-q<n>, chapter n's quiz, named in course.json when its file arrives), and
// the JavaScript course (js-q<n>), the Prompt engineering course (pe-q<n>) the GenAI engineering course (ge-q<n>),
// the Agentic AI course (ag-q<n>), the AI product management course (pm-q<n>) and the Data analysis course (da-q<n>),
// and the Machine learning course (ml-q<n>) and the Deep learning course (dl-q<n>).
// PR APT-L: the Aptitude course too: every chapter names its 15-question quiz (aptitude-q<20 + n>); the 11 old
// 5-question quizzes (aptitude-q0 to aptitude-q10) keep their files, so they stay listed (a pass is still counted).
const named = (course) => new Set(course.chapters.map((c) => c.quiz).filter(Boolean));
const APT_OLD = Array.from({ length: 11 }, (_, n) => `aptitude-q${n}`);
const QUIZ_SETS = { dsa: named(DSA), py: named(PY), js: named(JS), pe: named(PE), ge: named(GE), ag: named(AG), pm: named(PM), da: named(DA), st: named(ST), pb: named(PB), ml: named(ML), dl: named(DL), nl: named(NL), mlops: named(MLOPS), aptitude: new Set([...APT_OLD, ...named(APT)]) };

export const POINTS_PER_QUIZ = 10; // backend points_rules.COURSE_QUIZ
export const QUIZ_QUESTIONS = 5;
export const QUIZ_PASS = 4; // backend catalog.QUIZ_PASS
/** PR APT-L: the long-format Aptitude course's chapter quizzes (aptitude-q21 to aptitude-q42, chapter n's is
 *  aptitude-q<20 + n>) have 15 questions and 12 right pass (backend catalog.LONG_QUIZZES and quiz_size). */
export const LONG_QUIZ = { questions: 15, pass: 12 };
const LONG = /^aptitude-q(2[1-9]|3\d|4[0-2])$/;
/** { questions, pass } of a chapter quiz. */
export const quizSize = (id) => (LONG.test(String(id || '')) ? LONG_QUIZ : { questions: QUIZ_QUESTIONS, pass: QUIZ_PASS });

/** Is the quiz in the app (its question file exists)? The same answer as quiz.js hasQuiz. */
export function quizListed(course, id) {
  if (QUIZ_SETS[course]) return typeof id === 'string' && QUIZ_SETS[course].has(id);
  const r = QUIZ_RANGES[course];
  const m = r && new RegExp(`^${course}-q(0|[1-9]\\d*)$`).exec(typeof id === 'string' ? id : '');
  return !!m && Number(m[1]) >= r[0] && Number(m[1]) <= r[1];
}

/** Every quiz id QUIZ_RANGES lists (for quiz.test.js). */
export const listedQuizzes = () => [
  ...Object.entries(QUIZ_RANGES).flatMap(([c, [a, b]]) => Array.from({ length: b - a + 1 }, (_, i) => `${c}-q${a + i}`)),
  ...Object.values(QUIZ_SETS).flatMap((s) => [...s]),
];

/** { done, total } of a course's chapter quizzes passed. */
export function quizProgress(course, quizzes) {
  const ids = (course?.chapters || []).map((c) => c.quiz).filter(Boolean);
  return { done: ids.filter((q) => quizzes?.[q]?.passed).length, total: ids.length };
}

/** "8 Dec 2026" for a time in ms (or ''). */
export const certDate = (ms) => { try { return ms ? new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : ''; } catch { return ''; } };
