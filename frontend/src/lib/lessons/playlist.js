// nm7 Courses, the lesson playlist (PR L7), pure. The left panel on every lesson page lists the chapter as rows, in the
// order a student does them:
//   Topic intro          the chapter's topic intro (a step of the chapter's first lesson), where the course has one
//   each lesson          "3.2 INNER JOIN 4/6": its parts done of the parts it has; open, it lists its parts as rows:
//     Intro card, Video (only with a video), Step-through, Cheat sheet, Quiz, Coding practice, Assignment
//     (only the parts the lesson really has, lib/lessons/steps.js), each with a tick and its time
//   Grand assignment     the chapter's bigger task (when the chapter has one)
//   Chapter quiz         the chapter's 5 questions (when the chapter has one)
// Next always goes to the next row, Previous to the row before. Mark as done is only for the parts you read or watch.
// The rows are worked out from what is known (the lesson on screen, the other lessons' extras, the saved steps); a
// lesson finished before the steps existed shows every part done (lib/lessons/steps.js keeps that rule).
import { STEPS, applicableSteps } from './steps';

/** About how long each part takes, in minutes (shown on the row and added up for the chapter). */
export const PART_MINUTES = { topic: 3, intro: 1, watch: 5, understand: 5, cheatsheet: 2, quiz: 3, practise: 15, assignment: 10, grand: 20, chquiz: 5 };
/** The parts you read or watch: Mark as done is offered for them (the others are done by solving). */
export const READ_PARTS = ['topic', 'intro', 'watch', 'understand', 'cheatsheet'];
/** The parts that belong to the chapter, not to one lesson: they open on the lesson page too. */
export const CHAPTER_PARTS = ['grand', 'chquiz'];

/** The parts a lesson shows in the playlist, in order: only the parts it really has (lib/lessons/steps.js
 *  applicableSteps). Topic is the chapter's own row, so it is left out here. */
export const lessonParts = (lesson, extras) => applicableSteps(lesson || {}, extras).filter((k) => k !== 'topic');

/** { done, total } for one lesson: its counted parts done. A lesson complete before the steps: all done. */
export function lessonDoneCount(parts, doneSet, complete = false) {
  const total = parts.length;
  return { done: complete ? total : parts.filter((k) => doneSet.has(k)).length, total };
}

/** Minutes of a lesson's parts. */
export const partsMinutes = (parts) => parts.reduce((n, k) => n + (PART_MINUTES[k] || 0), 0);

/** "about 1.5 hours", "about 2 hours", "about 45 minutes": the chapter's time, rounded to half hours (or 5 minutes
 *  under an hour). */
export function aboutTime(minutes) {
  const m = Math.max(0, Math.round(minutes || 0));
  if (m < 60) return `about ${Math.max(5, Math.round(m / 5) * 5)} minutes`;
  const h = Math.round(m / 30) / 2;
  return `about ${h} ${h === 1 ? 'hour' : 'hours'}`;
}

/** The chapter's rows, flat and in order: { id, kind: 'topic' | 'part' | 'grand' | 'chquiz', lesson, part }. `info`:
 *  { [lessonId]: { parts } } for the chapter's live lessons; `topicOf`: the lesson whose Topic step is the topic intro
 *  (or null); `grand` / `chquiz`: does the chapter have them. */
export function chapterRows({ lessons, info, topicOf = null, grand = false, chquiz = false }) {
  const rows = [];
  if (topicOf) rows.push({ id: `${topicOf}:topic`, kind: 'topic', lesson: topicOf, part: 'topic' });
  for (const l of lessons) {
    if (!l.live) continue;
    for (const k of info[l.id]?.parts || []) rows.push({ id: `${l.id}:${k}`, kind: 'part', lesson: l.id, part: k });
  }
  if (grand) rows.push({ id: 'grand', kind: 'grand', lesson: null, part: 'grand' });
  if (chquiz) rows.push({ id: 'chquiz', kind: 'chquiz', lesson: null, part: 'chquiz' });
  return rows;
}

/** The row on screen: the part open on this lesson (a chapter part is the chapter's row). */
export const rowIdOf = (lessonId, part) => (CHAPTER_PARTS.includes(part) ? part : `${lessonId}:${part}`);

/** The row after / before the one on screen (null at the end / start). */
export function nextRow(rows, id) {
  const i = rows.findIndex((r) => r.id === id);
  return i < 0 ? rows[0] || null : rows[i + 1] || null;
}
export function prevRow(rows, id) {
  const i = rows.findIndex((r) => r.id === id);
  return i <= 0 ? null : rows[i - 1];
}

/** Is `k` a part this page can open: a lesson step or a chapter part. */
export const isPart = (k) => [...STEPS, 'topic', 'intro', ...CHAPTER_PARTS].includes(k);
