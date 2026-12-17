// SQL course mode (PR CM4): the course's own coding questions, 3 practice questions and 1 assignment per lesson, in
// content/sqlcourse/questions/<lessonId>.json. A separate set from Practice > SQL: nothing here reads or writes
// Practice problems or Practice progress. Each file loads only when its lesson's coding screen opens.
//   { lesson, questions: [{ id: "<lessonId>-q1", display: "3.2.1", kind: "practice" | "assignment", title,
//     level: "Easy" | "Medium" | "Hard", db, tables, prompt, examples: [{ input, output, why }] (exactly 3), hints,
//     tutorial: { steps, why, answer }, solution, orderMatters, starter, mistake: { sql, why } }] }
const FILES = import.meta.glob(['../../content/sqlcourse/questions/*.json', '!**/*.test.*'], { import: 'default' });
const pathOf = (lessonId) => `../../content/sqlcourse/questions/${lessonId}.json`;
const cache = new Map();

/** The lesson ids that have course coding questions. */
export const lessonsWithQuestions = () => Object.keys(FILES).map((p) => p.split('/').pop().replace(/\.json$/, ''));

/** True when the lesson has a course questions file. */
export const hasQuestions = (lessonId) => Boolean(FILES[pathOf(lessonId)]);

/** The lesson's questions file ({ lesson, questions }), or null when the lesson has none. */
export function loadQuestions(lessonId) {
  const p = pathOf(lessonId);
  if (!FILES[p]) return Promise.resolve(null);
  if (!cache.has(p)) cache.set(p, FILES[p]().then((x) => x, (e) => { cache.delete(p); throw e; }));
  return cache.get(p);
}

/** The lesson's practice questions (kind "practice"), in file order. */
export const practiceOf = (file) => (file?.questions || []).filter((q) => q.kind === 'practice');
/** The lesson's assignment (kind "assignment"), or null. */
export const assignmentOf = (file) => (file?.questions || []).find((q) => q.kind === 'assignment') || null;

/** One question by its id ("sql-3-2-q1"): loads its lesson's file. */
export async function loadQuestion(id) {
  const lessonId = String(id).replace(/-q\d+$/, '');
  const file = await loadQuestions(lessonId);
  return file?.questions.find((q) => q.id === id) || null;
}
