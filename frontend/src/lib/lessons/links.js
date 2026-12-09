// nm7 Courses K3: the connections between the courses and the rest of nm7 (Practice, Daily practice, mock tests,
// the SQL Challenge, Learning paths, Home, the coordinator page). Every link goes to a lesson by id through the course
// plan (content/courses/sql/course.json lists all 60) and only when that lesson is live (its file is in the app and
// Admin has not hidden it, lib/lessons): a lesson that isn't here yet is never linked; the caller shows nothing, or
// the course page, instead. I2 adds AI basics for everyone (Home, Daily practice, Learning paths; its own links, AI
// literacy questions and Prompt practice, are in lib/lessons/ai/links.js).
import LINKS from '../../content/courses/sql/links.json';
import { courseById, coursePath, currentLesson, lessonPath, progressOf } from './index';

export const SQL = 'sql';
export const AI = 'ai';
/** The courses Home's Start and Continue card and the lesson links know (lesson ids start with the course id). */
export const LINKED_COURSES = [SQL, AI];
/** lesson id -> its SQL practice topic (content/sql/topics.json), for all 60 planned lessons. */
export const LESSON_TOPIC = LINKS.topic;

const sqlCourse = () => courseById(SQL);
/** The course of a lesson id (sql-1-1: sql, ai-5-4: ai). */
const courseOfId = (id) => String(id || '').split('-')[0];
const plain = (l) => (l ? { id: l.id, title: l.title, chapter: l.chapter, n: l.n, live: l.live, course: courseOfId(l.id), to: lessonPath(courseOfId(l.id), l.id) } : null);

/** Every planned lesson on an SQL practice topic, in course order (live or not: { id, title, chapter, n, live, to }). */
export const topicLessons = (topic) => (sqlCourse()?.lessons || []).filter((l) => LESSON_TOPIC[l.id] === topic).map(plain);

/** The live lessons of a list of ids (any course), in the order given (missing and hidden ones left out). */
export function liveLessons(ids) {
  return (ids || []).map((id) => courseById(courseOfId(id))?.lessons.find((l) => l.id === id)).filter((l) => l?.live).map(plain);
}

/* ---------- which lessons a query uses ---------- */

// What a query shows, most specific first, and the lesson that teaches it. Used for the SQL Challenge's explanations
// and to pick a problem's Review lesson.
const RULES = [
  [/\bWITH\s+RECURSIVE\b/i, 'sql-5-4'],
  [/\bWITH\s+\w+\s*(\([^)]*\))?\s*AS\s*\(/i, 'sql-5-3'],
  [/\b(ROW_NUMBER|DENSE_RANK|RANK)\s*\(/i, 'sql-6-3'],
  [/\b(LAG|LEAD)\s*\(/i, 'sql-6-6'],
  [/\bOVER\s*\([^)]*ORDER\s+BY[^)]*\)/i, 'sql-6-5'],
  [/\bPARTITION\s+BY\b/i, 'sql-6-2'],
  [/\bOVER\s*\(/i, 'sql-6-1'],
  [/\bUNION\b/i, 'sql-5-5'],
  [/\b(INTERSECT|EXCEPT)\b/i, 'sql-5-6'],
  [/\bEXISTS\s*\(/i, 'sql-3-7'],
  [/\bLEFT\s+(OUTER\s+)?JOIN\b[\s\S]*\bWHERE\b[\s\S]*\bIS\s+NULL\b/i, 'sql-3-3'],
  [/\bLEFT\s+(OUTER\s+)?JOIN\b/i, 'sql-3-3'],
  [/\b(RIGHT|FULL)\s+(OUTER\s+)?JOIN\b/i, 'sql-3-5'],
  [/\bFROM\s+(\w+)\s+(AS\s+)?\w+\s+(INNER\s+)?JOIN\s+\1\b/i, 'sql-3-6'],
  [/\bJOIN\b/i, 'sql-3-2'],
  [/\(\s*SELECT\b/i, 'sql-5-1'],
  [/\bHAVING\b/i, 'sql-4-3'],
  [/\bGROUP\s+BY\b/i, 'sql-4-2'],
  [/\bCOUNT\s*\(\s*\w+\s*\)/i, 'sql-4-5'],
  [/\b(COUNT|SUM|AVG|MIN|MAX)\s*\(/i, 'sql-4-1'],
  [/\b(STRFTIME|JULIANDAY|DATE|DATETIME)\s*\(/i, 'sql-7-1'],
  [/\b(COALESCE|IFNULL)\s*\(/i, 'sql-7-5'],
  [/\bCASE\b/i, 'sql-7-4'],
  [/\b(UPPER|LOWER|TRIM|SUBSTR|REPLACE|LENGTH|INSTR)\s*\(/i, 'sql-7-3'],
  [/\bIS\s+(NOT\s+)?NULL\b/i, 'sql-2-6'],
  [/\bLIKE\b/i, 'sql-2-4'],
  [/\b(IN\s*\(|BETWEEN\b)/i, 'sql-2-3'],
  [/\bWHERE\b[\s\S]*\b(AND|OR)\b/i, 'sql-2-2'],
  [/\bWHERE\b/i, 'sql-2-1'],
  [/\bDISTINCT\b/i, 'sql-1-5'],
  [/\b(ORDER\s+BY|LIMIT)\b/i, 'sql-1-4'],
  [/\b(INSERT|UPDATE|DELETE)\b/i, 'sql-8-1'],
  [/\bSELECT\b/i, 'sql-1-3'],
];

/** The planned lesson ids a query uses, most specific first (no repeats). */
export function lessonIdsForSql(sql) {
  const text = String(sql || '').replace(/--[^\n]*/g, ' ');
  const out = [];
  for (const [re, id] of RULES) if (re.test(text) && !out.includes(id)) out.push(id);
  return out;
}

/** The live lessons a query uses, most specific first, at most `max`. */
export const lessonsForSql = (sql, max = 2) => liveLessons(lessonIdsForSql(sql)).slice(0, max);

/** The lesson to review for an SQL practice problem ({ topic, answer }): the most specific live lesson its answer
 *  uses on the problem's own topic, else the most specific live one it uses, else the first live lesson of the topic. */
export function reviewLesson(problem, topic = problem?.topic) {
  const used = liveLessons(lessonIdsForSql(problem?.answer));
  return used.find((l) => LESSON_TOPIC[l.id] === topic) || used[0] || topicLessons(topic).find((l) => l.live) || null;
}

/* ---------- course progress ---------- */

/** "Continue your course": { course, lesson, done, total, to } for a student who has finished a lesson and has a
 *  live lesson left; null otherwise. With lessons done in more than one course, the course of the latest one. */
export function continueCourse(done) {
  const last = (c) => Math.max(0, ...c.lessons.map((l) => Number(done?.[l.id]) || 0));
  const c = LINKED_COURSES.map(courseById)
    .filter((x) => x && x.lessons.some((l) => done?.[l.id]) && currentLesson(x, done))
    .sort((a, b) => last(b) - last(a))[0];
  if (!c) return null;
  const next = currentLesson(c, done);
  const p = progressOf(c.lessons, done);
  return { course: { id: c.id, title: c.title, to: coursePath(c.id) }, lesson: plain(next), done: p.done, total: p.total };
}

/** "Start the SQL course": { course, lesson, minutes } for a student who hasn't finished any lesson yet: the first live
 *  lesson (Lesson 1 of chapter 1 today); null once a lesson is done (then "Continue your course") or with none live. */
export function startCourse(done) {
  const c = sqlCourse();
  if (!c || LINKED_COURSES.some((id) => courseById(id)?.lessons.some((l) => done?.[l.id]))) return null;
  const first = c.lessons.find((l) => l.live);
  if (!first) return null;
  const ai = courseById(AI)?.lessons.find((l) => l.live); // I2: also offered, as a second way in, when it is live
  return { course: { id: c.id, title: c.title, to: coursePath(c.id) }, lesson: plain(first), minutes: first.minutes || c.minutesPerLesson || 5, ai: plain(ai) };
}

/* ---------- Learning paths ---------- */

// A roadmap step about SQL gets course tasks: one per block of chapters, shown once a lesson of the block is live.
export const COURSE_BLOCKS = [[1, 3], [4, 6], [7, 10]];
const SQL_STEP = /\bSQL\b/;
export const isSqlStep = (step) => SQL_STEP.test(step?.title || '');
// I2: an AI step (AI Engineer, Prompt Engineer and the other AI paths) gets the AI basics course tasks: chapters 1 to
// 4 (what AI is, LLMs, prompting, checking answers) on an LLM or prompting step, 5 to 8 (at work, safety, RAG and
// agents, interviews) on a RAG, agents, safety or guardrails step.
export const AI_BLOCKS = [[1, 4], [5, 8]];
const AI_STEP = /\bLLMs?\b|\bLLMOps\b|\bRAG\b|\bagents?\b|\bprompt(s|ing)?\b|\bguardrails?\b/i;
const AI_LATER = /\bRAG\b|\bagents?\b|\bsafety\b|\bguardrails?\b/i;
export const isAiStep = (step) => AI_STEP.test(step?.title || '');
export const isCourseStep = (step) => isSqlStep(step) || isAiStep(step);

/** The AI basics course task of an AI roadmap step (one block), or null. */
function aiTask(step, done) {
  const c = courseById(AI);
  if (!c || !isAiStep(step)) return null;
  const [a, b] = AI_BLOCKS[AI_LATER.test(step.title) ? 1 : 0];
  const lessons = c.lessons.filter((l) => l.chapter >= a && l.chapter <= b);
  if (!lessons.some((l) => l.live)) return null;
  const p = progressOf(lessons, done);
  const next = lessons.find((l) => l.live && !done?.[l.id]);
  return { id: `ai-ch${a}-${b}`, text: `Finish AI basics course chapters ${a} to ${b}`, done: p.done, total: p.total, finished: p.done === p.total, to: next ? lessonPath(AI, next.id) : coursePath(AI) };
}

/** The course tasks of a roadmap step: [{ id, text, done, total, finished, to }] (none for a step not about SQL).
 *  to: the first live lesson of the block not done, else the course page (never a missing lesson). */
export function courseTasks(step, done) {
  const ai = aiTask(step, done);
  if (ai) return [ai];
  const c = sqlCourse();
  if (!c || !isSqlStep(step)) return [];
  return COURSE_BLOCKS.map(([a, b]) => {
    const lessons = c.lessons.filter((l) => l.chapter >= a && l.chapter <= b);
    if (!lessons.some((l) => l.live)) return null;
    const p = progressOf(lessons, done);
    const next = lessons.find((l) => l.live && !done?.[l.id]);
    return { id: `sql-ch${a}-${b}`, text: `Finish SQL course chapters ${a} to ${b}`, done: p.done, total: p.total, finished: p.done === p.total, to: next ? lessonPath(SQL, next.id) : coursePath(SQL) };
  }).filter(Boolean);
}
