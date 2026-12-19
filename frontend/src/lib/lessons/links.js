// nm7 Courses K3 (SQL), D3 (DSA, visually), E3 (Excel for data analysts), W3 (How the web works and APIs) and A3
// (Aptitude, visually): the connections between the courses and the rest of nm7 (Practice, Coding practice, Placement
// aptitude, the MS Office technical MCQs, the Networking and security MCQs, Daily practice, mock tests, the SQL
// Challenge, contests, Learning paths, Home, the coordinator page). Every link goes to a lesson by id through the course
// plan (content/courses/<course>/course.json lists every planned lesson) and only when that lesson is live (its file is
// in the app and Admin has not hidden it, lib/lessons): a lesson that isn't here yet is never linked; the caller shows
// nothing, or the course page, instead. I2 adds AI basics for everyone (Home, Daily practice, Learning paths; its own
// links, AI literacy questions and Prompt practice, are in lib/lessons/ai/links.js). G3 adds Git and GitHub basics
// (Home, Daily practice, Learning paths' Git steps; its Job Profile and Projects page nudges: lib/lessons/git/links.js).
import LINKS from '../../content/courses/sql/links.json';
import DSA_LINKS from '../../content/courses/dsa/links.json';
import DSA_COURSE_FILE from '../../content/courses/dsa/course.json';
import EXCEL_LINKS from '../../content/courses/excel/links.json';
import WEB_LINKS from '../../content/courses/web/links.json';
import APT_LINKS from '../../content/courses/aptitude/links.json';
import { courseById, coursePath, currentLesson, lessonPath, progressOf } from './index';

export const SQL = 'sql';
export const DSA = 'dsa';
export const EXCEL = 'excel';
export const WEB = 'web';
export const APTITUDE = 'aptitude';
export const AI = 'ai';
export const GIT = 'git';
/** The courses Home's Start and Continue cards look at (a lesson done in any of them counts). G3 adds Git. */
const HOME_COURSES = [SQL, DSA, EXCEL, WEB, APTITUDE, AI, GIT];
/** lesson id -> its SQL practice topic (content/sql/topics.json), for all 64 planned lessons. */
export const LESSON_TOPIC = LINKS.topic;
/** DSA lesson id -> its Coding practice topic (content/coding/topics.json), for every planned lesson: its chapter's
 *  topic (links.json chapterTopic) unless links.json topic names another for that lesson (kept small: it is in every
 *  course page's download). */
export const DSA_TOPIC = Object.fromEntries((DSA_COURSE_FILE.chapters || []).flatMap((ch) => ch.lessons.map((l) => [l.id, DSA_LINKS.topic?.[l.id] || DSA_LINKS.chapterTopic?.[ch.id]])));
/** Aptitude lesson id -> its Placement aptitude topic (content/aptitude/topics.json or a course-only set), all 46. */
export const APT_TOPIC = APT_LINKS.topic;
const TOPIC_OF = { [SQL]: LESSON_TOPIC, [DSA]: DSA_TOPIC, [APTITUDE]: APT_TOPIC };
/** MS Office aptitude question id -> the planned Excel lesson that teaches it (only questions that exist). */
export const MCQ_LESSON = EXCEL_LINKS.mcq;
/** The course of a lesson id (sql-1-1 -> sql, dsa-1-1 -> dsa, excel-9-1 -> excel, aptitude-0-1 -> aptitude). */
const courseOfId = (id) => String(id || '').split('-')[0];

const plain = (l, course = courseOfId(l?.id)) => (l ? { id: l.id, title: l.title, chapter: l.chapter, n: l.n, live: l.live, course, to: lessonPath(course, l.id) } : null);

/** Every planned lesson on a practice topic, in course order (live or not: { id, title, chapter, n, live, course, to }):
 *  an SQL practice topic, or with course DSA a Coding practice topic. A course with no topic links (Excel, Web) or
 *  no course (Aptitude, AI) gives none. */
export const topicLessons = (topic, course = SQL) => (courseById(course)?.lessons || []).filter((l) => (TOPIC_OF[course] || {})[l.id] === topic).map((l) => plain(l, course));
/** The DSA lessons on a Coding practice topic (its See how it works card). */
export const codingTopicLessons = (topic) => topicLessons(topic, DSA);
/** The Aptitude, visually lessons on a Placement aptitude topic (its See how it works card, a mock report's weak topic). */
export const aptTopicLessons = (topic) => topicLessons(topic, APTITUDE);

/** The live lessons of a list of ids (any course), in the order given (missing and hidden ones left out). */
export function liveLessons(ids) {
  return (ids || []).map((id) => courseById(courseOfId(id))?.lessons.find((l) => l.id === id)).filter((l) => l?.live).map((l) => plain(l));
}

/** The Excel lesson to review for an MS Office MCQ (its id), when that lesson is live; else null. */
export const mcqLesson = (qid) => liveLessons([MCQ_LESSON[qid]])[0] || null;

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

/** The lesson to review for a Coding practice problem ({ id, topic }): the live lesson that has it as a Practise
 *  problem, else the first live DSA lesson on its topic, else null. */
export function codingReviewLesson(problem) {
  if (!problem || problem.group === 'basics') return null;
  const [own] = liveLessons([DSA_LINKS.review[problem.id]]);
  return own || codingTopicLessons(problem.topic).find((l) => l.live) || null;
}

// Words in a Placement aptitude question and the Aptitude, visually lesson that teaches the idea, most specific first.
// Only lessons on the question's own topic are picked (so "average speed" sends a speed question to Average speed,
// while "average" in an averages question goes to Averages).
const APT_RULES = [
  [/\b(leaves|left|leaving)\b.*\b(finish|rest|remaining)|\bworked? for \d+ days\b/i, 'aptitude-4-2'],
  [/\b(pipe|tank|cistern|leak)/i, 'aptitude-4-3'],
  [/\b(wages?|paid|earn|share of the (money|payment))/i, 'aptitude-4-4'],
  [/\baverage speed\b/i, 'aptitude-5-2'],
  [/\b(train|platform|pole)\b/i, 'aptitude-5-4'],
  [/\b(upstream|downstream|stream|still water|boat)\b/i, 'aptitude-5-5'],
  [/\b(opposite directions?|same direction|towards each other|overtake|relative)\b/i, 'aptitude-5-3'],
  [/\bdifference between (the )?(compound|simple)|\b(ci|si) and (ci|si)\b/i, 'aptitude-6-3'],
  [/\bcompound/i, 'aptitude-6-2'],
  [/\bprobability|\bchance\b/i, 'aptitude-7-4'],
  [/\b(choose|chosen|select|selected|committee|team of|combinations?)\b/i, 'aptitude-7-3'],
  [/\b(arrange|arrangements?|permutations?|in a row|line up)\b/i, 'aptitude-7-2'],
  [/\bsuccessive|\bthen (increased|decreased|raised|reduced|falls|rises)/i, 'aptitude-2-3'],
  [/\b(discount|marked price|list price)/i, 'aptitude-2-5'],
  [/\b(increase|decrease|rise|fall|grew|growth|went up|went down)/i, 'aptitude-2-2'],
  [/\b(mixture|alligation|mixed|milk and water)/i, 'aptitude-3-5'],
  [/\b(years? ago|years? hence|after \d+ years|ages?|older|younger)\b/i, 'aptitude-3-4'],
  [/\b(divided|shared|distributed) (among|between|in the ratio)/i, 'aptitude-3-2'],
  [/\bpie\b|\bcentral angle|\bsector\b/i, 'aptitude-9-3'],
];
const APT_REVIEW = {};
for (const [id, topic] of Object.entries(APT_TOPIC)) (APT_REVIEW[topic] = APT_REVIEW[topic] || []).push(id);

/** The lesson to review for a Placement aptitude question ({ id, topic, text }): the most specific live lesson its
 *  words point to on its own topic, else the first live lesson of the topic, else null. */
export function aptReviewLesson(question) {
  if (!question) return null;
  const topic = question.topic || String(question.id || '').replace(/^apt-/, '').replace(/-[emh]\d+$/, '');
  const mine = APT_REVIEW[topic] || [];
  const hit = APT_RULES.filter(([re, id]) => mine.includes(id) && re.test(String(question.text || ''))).map(([, id]) => id);
  const [own] = liveLessons(hit);
  return own || aptTopicLessons(topic).find((l) => l.live) || null;
}

// Words in a coding explanation (a contest problem's solution notes) and the DSA lesson that teaches the idea, most
// specific first. Used for the contests' "Watch" links.
const DSA_RULES = [
  [/\bdijkstra\b/i, 'dsa-13-6'],
  [/\b(union[- ]find|disjoint set)/i, 'dsa-13-7'],
  [/\btopological\b/i, 'dsa-13-5'],
  [/\b(trie|prefix tree)\b/i, 'dsa-16-3'],
  [/\bxor\b/i, 'dsa-16-2'],
  [/\b(bitmask|bitwise|bit trick)/i, 'dsa-16-1'],
  [/\b(knapsack|longest common subsequence|lcs)\b/i, 'dsa-15-7'],
  [/\blongest increasing\b/i, 'dsa-15-5'],
  [/\b(memo(i[sz]ation|ise|ize)?|dynamic programming|dp table|\bdp\b)/i, 'dsa-15-1'],
  [/\bmerge (the )?intervals?\b|\boverlapping intervals?\b/i, 'dsa-14-3'],
  [/\bgreedy\b/i, 'dsa-14-1'],
  [/\b(heap|priority queue)\b/i, 'dsa-12-1'],
  [/\b(bfs|breadth[- ]first)\b/i, 'dsa-13-2'],
  [/\b(dfs|depth[- ]first)\b/i, 'dsa-13-3'],
  [/\bgraph\b/i, 'dsa-13-1'],
  [/\bbinary search\b/i, 'dsa-7-1'],
  [/\bsliding window\b/i, 'dsa-4-5'],
  [/\btwo pointers?\b/i, 'dsa-4-1'],
  [/\bprefix sums?\b/i, 'dsa-5-1'],
  [/\b(hash ?map|hash ?set|dictionary)\b/i, 'dsa-3-1'],
  [/\bstack\b/i, 'dsa-8-1'],
  [/\bsort(ed|ing)?\b/i, 'dsa-6-6'],
];

/** The planned DSA lesson ids an explanation's words point to, most specific first (no repeats). */
export function dsaLessonIdsForText(text) {
  const out = [];
  for (const [re, id] of DSA_RULES) if (re.test(String(text || '')) && !out.includes(id)) out.push(id);
  return out;
}
/** The live DSA lessons an explanation points to, at most `max`. */
export const dsaLessonsForText = (text, max = 2) => liveLessons(dsaLessonIdsForText(text)).slice(0, max);

/* ---------- How the web works and APIs (W3) ---------- */

/** The web lesson to review for a Networking and security question (by id): the first live lesson that lists it in its
 *  mcqs (content/courses/web/links.json review), else null. Shown under the question's explanation. */
export const mcqReviewLesson = (id) => liveLessons([WEB_LINKS.review[id]])[0] || null;

/** Lessons of another course that a lesson links to on its lesson page (SQL lesson 1 links to What happens when you
 *  type a URL): the live ones only. */
export const relatedLessons = (id) => liveLessons(WEB_LINKS.related[id] || []);

/* ---------- course progress ---------- */

/** "Continue your course": { course, lesson, done, total } for a student who has finished a lesson and has a live
 *  lesson left; null otherwise. With lessons done in more than one course (SQL, DSA, Excel, web, Aptitude, AI), the course of the latest one. */
export function continueCourse(done) {
  const last = (c) => Math.max(0, ...c.lessons.map((l) => Number(done?.[l.id]) || 0));
  const options = HOME_COURSES.map(courseById)
    .filter((c) => c && c.lessons.some((l) => done?.[l.id]) && currentLesson(c, done))
    .sort((a, b) => last(b) - last(a));
  const c = options[0];
  if (!c) return null;
  const p = progressOf(c.lessons, done);
  return { course: { id: c.id, title: c.title, to: coursePath(c.id) }, lesson: plain(currentLesson(c, done), c.id), done: p.done, total: p.total };
}

/** "Start the SQL course": { course, lesson, minutes } for a student who hasn't finished any lesson yet, in any course
 *  (SQL, DSA, Excel, web, Aptitude or AI): the first live lesson (Lesson 1 of chapter 1 today); null once a lesson is done (then
 *  "Continue your course", for the course of the latest one) or with none live. */
export function startCourse(done) {
  const c = courseById(SQL);
  if (!c || HOME_COURSES.some((id) => courseById(id)?.lessons.some((l) => done?.[l.id]))) return null;
  const first = c.lessons.find((l) => l.live);
  if (!first) return null;
  const ai = courseById(AI)?.lessons.find((l) => l.live); // I2: also offered, as a second way in, when it is live
  return { course: { id: c.id, title: c.title, to: coursePath(c.id) }, lesson: plain(first, SQL), minutes: first.minutes || c.minutesPerLesson || 5, ai: ai ? plain(ai, AI) : null };
}

/* ---------- Learning paths ---------- */

// A roadmap step about SQL, about data structures and algorithms, or about Excel (the Data Analyst path's "Excel & data
// fundamentals" and other roles' Excel steps) gets course tasks: one per block of chapters, shown once a lesson of the
// block is live.
export const COURSE_BLOCKS = [[1, 3], [4, 6], [7, 10]];
export const DSA_BLOCKS = [[1, 7], [8, 13], [14, 20]]; // PLAN DSA-BEGINNER: 20 chapters
export const EXCEL_BLOCKS = [[1, 4], [5, 8], [9, 11]];
/** How the web works and APIs on the Full Stack Developer path: the step titles (content/roadmaps/full-stack-developer.json)
 *  and the chapter blocks each one asks for. */
export const WEB_STEPS = {
  'How the web works, HTML and CSS': [[0, 3]],
  'Backend with Node.js and Express': [[4, 6]],
  'APIs, authentication and security': [[4, 6], [7, 9]],
  'Testing, deployment and DevOps basics': [[7, 9]],
};
const SQL_STEP = /\bSQL\b/;
const DSA_STEP = /\bDSA\b|\bdata structures and (algorithms|complexity)\b|\(data structures\)/i; // not "Python data structures"
const EXCEL_STEP = /\bExcel\b/;
export const isSqlStep = (step) => SQL_STEP.test(step?.title || '');
export const isDsaStep = (step) => DSA_STEP.test(step?.title || '');
export const isExcelStep = (step) => EXCEL_STEP.test(step?.title || '');
export const isWebStep = (step) => Object.prototype.hasOwnProperty.call(WEB_STEPS, step?.title || '');
// I2: an AI step (AI Engineer, Prompt Engineer and the other AI paths) gets the AI basics course tasks: chapters 1 to
// 4 (what AI is, LLMs, prompting, checking answers) on an LLM or prompting step, 5 to 8 (at work, safety, RAG and
// agents, interviews) on a RAG, agents, safety or guardrails step.
export const AI_BLOCKS = [[1, 4], [5, 8]];
const AI_STEP = /\bLLMs?\b|\bLLMOps\b|\bRAG\b|\bagents?\b|\bprompt(s|ing)?\b|\bguardrails?\b/i;
const AI_LATER = /\bRAG\b|\bagents?\b|\bsafety\b|\bguardrails?\b/i;
export const isAiStep = (step) => AI_STEP.test(step?.title || '');
/** G3: Git and GitHub basics on the paths' Git steps (content/roadmaps/*.json step titles) and the chapter blocks each
 *  asks for: the Full Stack Developer's Git step gets the whole course in 3 blocks. */
export const GIT_STEPS = {
  'Git, GitHub and the terminal': [[1, 4], [5, 7], [8, 10]],
  'Git, tooling and TypeScript': [[1, 4], [5, 7]],
  'Git, Linux, Docker and deployment': [[1, 4], [5, 7]],
  'Networking and Git': [[1, 4], [5, 7]],
  'Docs as code: Markdown, Git and static sites': [[1, 4], [8, 10]],
};
export const isGitStep = (step) => Object.prototype.hasOwnProperty.call(GIT_STEPS, step?.title || '');
export const isCourseStep = (step) => isSqlStep(step) || isDsaStep(step) || isExcelStep(step) || isWebStep(step) || isAiStep(step) || isGitStep(step);
const NAMES = { [SQL]: 'SQL', [DSA]: 'DSA', [EXCEL]: 'Excel', [WEB]: 'How the web works', [AI]: 'AI basics', [GIT]: 'Git and GitHub' };

function blockTasks(course, blocks, done) {
  const c = courseById(course);
  if (!c) return [];
  return blocks.map(([a, b]) => {
    const lessons = c.lessons.filter((l) => l.chapter >= a && l.chapter <= b);
    if (!lessons.some((l) => l.live)) return null;
    const p = progressOf(lessons, done);
    const next = lessons.find((l) => l.live && !done?.[l.id]);
    return { id: `${course}-ch${a}-${b}`, text: `Finish ${NAMES[course]} course chapters ${a} to ${b}`, done: p.done, total: p.total, finished: p.done === p.total, to: next ? lessonPath(course, next.id) : coursePath(course) };
  }).filter(Boolean);
}

/** The course tasks of a roadmap step: [{ id, text, done, total, finished, to }] (none for a step not about SQL, DSA,
 *  Excel, the web course or AI; an AI step gets one AI basics block, AI_BLOCKS). to: the first live lesson of the
 *  block not done, else the course page (never a missing lesson). */
export function courseTasks(step, done) {
  return [
    ...(isSqlStep(step) ? blockTasks(SQL, COURSE_BLOCKS, done) : []),
    ...(isDsaStep(step) ? blockTasks(DSA, DSA_BLOCKS, done) : []),
    ...(isExcelStep(step) ? blockTasks(EXCEL, EXCEL_BLOCKS, done) : []),
    ...(isWebStep(step) ? blockTasks(WEB, WEB_STEPS[step.title], done) : []),
    ...(isAiStep(step) ? blockTasks(AI, [AI_BLOCKS[AI_LATER.test(step.title) ? 1 : 0]], done) : []),
    ...(isGitStep(step) ? blockTasks(GIT, GIT_STEPS[step.title], done) : []),
  ];
}
