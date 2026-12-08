// Nm7 Practice: coding problems. 20 topics x 50 problems are planned (20 Easy, 20 Medium, 10 Hard); a topic is live
// once its file is in content/coding/problems/<topic>.json. A problem: { id, level, title, text, example,
// constraints, hint, fn, sig, tests } where tests is the RAW JSON text of [[args, expected], ...]: some expected
// values are bigger than 2^53, so the tests are never parsed in JavaScript; Python reads them (see lib/coding/).
import TOPICS_FILE from '../content/coding/topics.json';
import { BASICS_TOPICS, basicsProblemById, basicsTopicById } from './basics';

const FILES = import.meta.glob('../content/coding/problems/*.json', { eager: true, import: 'default' });

export const LEVELS = ['easy', 'medium', 'hard'];
export const LEVEL_NAME = { easy: 'Easy', medium: 'Medium', hard: 'Hard' };
export const PLAN = TOPICS_FILE.plan; // { easy: 20, medium: 20, hard: 10 }
export const PLAN_PER_TOPIC = PLAN.easy + PLAN.medium + PLAN.hard;

const byTopic = Object.fromEntries(Object.entries(FILES).map(([path, list]) => [path.split('/').pop().replace(/\.json$/, ''), list]));

export const TOPICS = TOPICS_FILE.topics.map((t) => {
  const problems = (byTopic[t.id] || []).map((p) => ({ ...p, topic: t.id }));
  return { ...t, problems, live: problems.length > 0 };
});
export const PLANNED = TOPICS.length * PLAN_PER_TOPIC;
export const PROBLEMS = TOPICS.flatMap((t) => t.problems);
const INDEX = Object.fromEntries(PROBLEMS.map((p, i) => [p.id, i]));

export const topicById = (id) => TOPICS.find((t) => t.id === id) || null;
/** A coding problem, or a Programming basics problem (lib/basics.js: same page and engine, its own list). */
export const problemById = (id) => (id in INDEX ? PROBLEMS[INDEX[id]] : basicsProblemById(id));
/** The topic a problem is in, from its own group (a basics topic id may match a coding topic id). */
export const topicOf = (p) => (!p ? null : p.group === 'basics' ? basicsTopicById(p.topic) : topicById(p.topic));
const topicsOf = (p) => (p?.group === 'basics' ? BASICS_TOPICS : TOPICS);

/** The problems before and after this one in its topic (for Previous / Next). */
export function neighbours(id) {
  const p = problemById(id);
  if (!p) return { prev: null, next: null };
  const list = topicOf(p).problems;
  const i = list.findIndex((x) => x.id === id);
  return { prev: list[i - 1] || null, next: list[i + 1] || null };
}

/** At the last problem of a topic: the first Easy problem of the next topic, or null when the next topic is still
 *  Soon (no problems yet) or this is the last topic. Not the last problem -> null too (Next covers it). */
export function nextTopicStart(id) {
  const p = problemById(id);
  if (!p || neighbours(id).next) return null;
  const all = topicsOf(p);
  const t = all[all.findIndex((x) => x.id === p.topic) + 1];
  if (!t || !t.live) return null;
  return t.problems.find((x) => x.level === 'easy') || t.problems[0];
}

export const starter = (p) => `def ${p.fn}(${p.sig}):\n    pass\n`;

/* ---------- Practice problem page 2.0: the parts of a problem (older problems have one example and one hint) ---------- */

/** "n = 7 -> \"Odd\"" or "880 -> 6 (500 + 200 + ...)" -> { input, output, explanation }; anything else is shown as it is. */
export function readExample(text) {
  const parts = String(text || '').split(' -> ');
  if (parts.length !== 2) return { input: '', output: '', explanation: '', text: String(text || '') };
  const m = /^(.*?)\s*\((.+)\)$/.exec(parts[1].trim());
  return { input: parts[0].trim(), output: (m ? m[1] : parts[1]).trim(), explanation: m ? m[2].trim() : '', text: '' };
}

/** Example 1..n: { input, output, explanation, text } (text = an older example that isn't "input -> output"). */
export const examplesOf = (p) => (p.examples?.length ? p.examples.map((e) => ({ input: e.input || '', output: e.output || '', explanation: e.explanation || '', text: '' })) : p.example ? [readExample(p.example)] : []);
/** Hint 1..3. */
export const hintsOf = (p) => (p.hints?.length ? p.hints : p.hint ? [p.hint] : []).slice(0, 3);
/** Similar questions that are on the site. */
export const similarOf = (p) => (p.similar || []).map(problemById).filter(Boolean);
/** The written solution in a language, if there is one. `solution` is { python, javascript, java?, cpp?, how?, time?,
 * space?, commonMistake? }: code per language, then one explanation, the time / space cost and a common mistake. */
export const solutionOf = (p, lang) => (p.solution && typeof p.solution === 'object' && typeof p.solution[lang] === 'string' ? p.solution[lang] : '');
/** { how, time, space, commonMistake } that go with the solution ('' for any the problem doesn't have). */
export const solutionNotes = (p, lang) => {
  const out = Object.fromEntries(['how', 'time', 'space', 'commonMistake'].map((k) => [k, String(p.solution?.[k] || '')]));
  if (lang && p.solution?.howBy) out.how = String(p.solution.howBy[lang] || ''); // Programming basics: notes per language
  if (lang && p.solution?.mistakeBy?.[lang]) out.commonMistake = String(p.solution.mistakeBy[lang]);
  return out;
};

const norm = (s) => String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();

/** Problems in a topic (or all topics) that match the level and the words typed (title, id or topic name). */
export function filterProblems({ topic = '', level = 'all', q = '', list = PROBLEMS } = {}) {
  const words = norm(q).split(' ').filter(Boolean);
  return list.filter((p) => {
    if (topic && p.topic !== topic) return false;
    if (level !== 'all' && p.level !== level) return false;
    if (!words.length) return true;
    const hay = norm(`${p.code || p.id} ${p.title} ${topicOf(p)?.name || ''}`);
    return words.every((w) => hay.includes(w));
  });
}

/** Solved per level for a list of problems: { easy: { done, total }, ... }. */
export function levelProgress(problems, solved) {
  const set = solved instanceof Set ? solved : new Set(solved);
  return Object.fromEntries(LEVELS.map((l) => {
    const of = problems.filter((p) => p.level === l);
    return [l, { done: of.filter((p) => set.has(p.id)).length, total: of.length }];
  }));
}

const dayNumber = (day) => Math.floor(Date.parse(`${day}T00:00:00Z`) / 86400000);
const dayOf = (n) => new Date(n * 86400000).toISOString().slice(0, 10);

/** Today's challenge: one Easy or Medium problem a day, the same for everyone on that (IST) day. */
export function todaysChallenge(day) {
  const pool = PROBLEMS.filter((p) => p.level !== 'hard');
  const list = pool.length ? pool : PROBLEMS;
  if (!list.length) return null;
  const n = dayNumber(day);
  return list[((n % list.length) + list.length) % list.length];
}

/** Days in a row with a solve, ending today (or yesterday, when today has none yet). */
export function streak(days, today) {
  const set = new Set(days);
  let n = dayNumber(today);
  if (!set.has(dayOf(n))) n -= 1;
  let count = 0;
  while (set.has(dayOf(n))) { count += 1; n -= 1; }
  return count;
}

/** The last 7 days ending today: [{ day, done, today }]. */
export function lastWeek(days, today) {
  const set = new Set(days);
  const t = dayNumber(today);
  return Array.from({ length: 7 }, (_, i) => { const d = dayOf(t - 6 + i); return { day: d, done: set.has(d), today: i === 6 }; });
}

/** The IST calendar day (YYYY-MM-DD) in this browser, for the preview build (the server sends its own). */
export const istToday = (at = Date.now()) => new Date(at + 330 * 60000).toISOString().slice(0, 10);
