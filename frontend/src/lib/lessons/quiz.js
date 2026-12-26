// nm7 Courses: chapter quizzes and the course certificate (browser side). A quiz is 5 questions per chapter
// (content/courses/<course>/quizzes/<id>.json: questions and options only). The answers live only on the server
// (backend app/lessons/quiz_keys.json), which marks the answers sent to POST /api/me/lessons/quizzes/<id>: 4 of 5 right
// passes and the first pass gives 10 points once. Only that reply carries the right options and the explanations.
// The certificate is earned with every lesson done and every chapter quiz passed (server: catalog.certificate).
import { LIVE, http } from '../../services/http';

export { POINTS_PER_QUIZ, certDate, quizProgress } from './quizLite'; // the course page imports quizLite.js itself

const QUIZ_FILES = import.meta.glob('../../content/courses/*/quizzes/*.json', { import: 'default' });
const pathOf = (course, id) => `../../content/courses/${course}/quizzes/${id}.json`;

export const QUIZ_QUESTIONS = 5;
export const QUIZ_PASS = 4; // backend catalog.QUIZ_PASS
/** PR APT-L: the long-format Aptitude course's chapter quizzes (aptitude-q21 to aptitude-q42, chapter n's is
 *  aptitude-q<20 + n>) have 15 questions and 12 right pass (backend catalog.LONG_QUIZZES and quiz_size). */
export const LONG_QUIZ = { questions: 15, pass: 12 };
const LONG = /^aptitude-q(2[1-9]|3\d|4[0-2])$/;
/** { questions, pass } of a chapter quiz. */
export const quizSize = (id) => (LONG.test(String(id || '')) ? LONG_QUIZ : { questions: QUIZ_QUESTIONS, pass: QUIZ_PASS });

/** Is the quiz in the app (its question file exists)? */
export const hasQuiz = (course, id) => !!(id && QUIZ_FILES[pathOf(course, id)]);

/** The quiz questions: { id, title, questions: [{ q, code?, options }] } (null when it is not in the app). */
export function loadQuiz(course, id) {
  const p = pathOf(course, id);
  return QUIZ_FILES[p] ? QUIZ_FILES[p]() : Promise.resolve(null);
}

/** Marks my answers on the server: { results, right, total, passed, first, points, key, why, quizzes, certificates }.
 *  The preview build has no server, so it cannot mark a quiz (the answers are not in the app). */
export async function submitQuiz(id, answers) {
  if (!LIVE) throw new Error('Quizzes are marked on the nm7 server. Sign in on nm7 to take this quiz.');
  return http(`/api/me/lessons/quizzes/${encodeURIComponent(id)}`, { method: 'POST', body: { answers } });
}
