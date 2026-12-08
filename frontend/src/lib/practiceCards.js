// Practice home (/me/practice) cards and the Today's set strip: pure functions, no React, no content imports.
// - The cards in order: Programming basics, Coding practice, SQL & data, Placement aptitude, Mock company tests.
//   Once a student has 20+ coding problems solved, or all basics topics done, Programming basics moves to the end
//   as "Revise basics" (orderCards).
// - Card names come from the Dashboard menu editor (lib/meMenu.js): an nm7 shortcut Admin added for the card's page
//   gives its name; else the page's default label in TARGETS ("Practice: SQL & data" -> "SQL & data").
// - Programming basics progress comes from the basics topics (lib/basics.js BASICS_TOPICS, passed in), my solved
//   problem ids (the coding store) and my checkpoints (GET /api/me/basics): a topic is done when its checkpoint is
//   passed (its badge) or every one of its problems is solved. With no topics it shows 0 of the planned 25 topics and
//   471 problems, and never counts as all done.
import { TARGETS } from './meMenu';

export const BASICS_TO = '/me/practice/basics';
export const BASICS_PLAN = { topics: 25, problems: 471 };
export const REVISE_AFTER = 20; // coding problems solved
export const NEW_DAYS = 14;
/** The day the Programming basics card first shows (its New tag lasts NEW_DAYS days from here). */
export const BASICS_SINCE = '2026-12-08';

const DATE = /^\d{4}-\d{2}-\d{2}$/;

/** The three streaks a student sees around Practice, each with one name and a short hint (shown as a grey line or
 * a title), so they are never mixed up:
 * - daily:     the Today's set strip and the Daily practice page (GET /api/me/daily streak: all 5 items done).
 * - challenge: the card next to Today's challenge (the coding store's days: a coding or SQL problem accepted).
 * - activity:  the small note after a right answer (the server's activity streak: any practice that day). */
export const STREAKS = {
  daily: { name: 'Daily practice streak', hint: 'Days in a row with all 5 Daily practice items done.' },
  challenge: { name: 'Today’s challenge streak', hint: 'Days in a row with at least one coding or SQL problem solved.' },
  activity: { name: 'Activity streak', hint: 'Days in a row with any practice.' },
};

/** The weekly goal line: "This week: N of 10 solved" before the goal, "Goal reached: N solved this week" from it. */
export function weekGoalText(week, goal) {
  const n = Math.max(0, Number(week) || 0);
  const g = Math.max(1, Number(goal) || 0);
  return n >= g ? `Goal reached: ${n} solved this week` : `This week: ${n} of ${g} solved`;
}

/** True from `since` for `days` days (since counts as day 1). Dates are YYYY-MM-DD; anything else is not new. */
export function isNewCard(since, today, days = NEW_DAYS) {
  if (!DATE.test(String(since || '')) || !DATE.test(String(today || ''))) return false;
  const diff = Math.round((Date.parse(`${today}T00:00:00Z`) - Date.parse(`${since}T00:00:00Z`)) / 86400000);
  return diff >= 0 && diff < days;
}

/** A card's name: Admin's nm7 shortcut to the same page, else the menu editor's default label, else `fallback`. */
export function cardName(menu, to, fallback) {
  const own = (Array.isArray(menu?.items) ? menu.items : []).find((i) => i && !i.external && i.to === to && typeof i.name === 'string' && i.name.trim());
  if (own) return own.name;
  const t = TARGETS.find((x) => x.to === to);
  return t ? t.label.replace(/^Practice: /, '') : fallback;
}

/** { topicsDone, topicsTotal, solved, total, allDone, ids } from the basics topics ([{ id, problems: [{ id }] }]),
 * my solved ids and my checkpoints ({ topic: { passed } }). A topic is done when its checkpoint is passed (the badge)
 * or every one of its problems is solved; allDone (every topic done) moves the card to "Revise basics". */
export function basicsProgress(topics, solved, checkpoints = {}) {
  const list = (Array.isArray(topics) ? topics : []).filter((t) => t && t.id);
  const have = new Set(Array.isArray(solved) ? solved : []);
  const ids = new Set(list.flatMap((t) => (t.problems || []).map((p) => p.id)));
  const done = (t) => checkpoints?.[t.id]?.passed === true || ((t.problems || []).length > 0 && t.problems.every((p) => have.has(p.id)));
  const topicsDone = list.filter(done).length;
  return {
    topicsDone,
    topicsTotal: list.length || BASICS_PLAN.topics,
    solved: [...ids].filter((id) => have.has(id)).length,
    total: ids.size || BASICS_PLAN.problems,
    allDone: list.length > 0 && topicsDone === list.length,
    ids,
  };
}

/** Coding problems solved: ids that are coding problems (isCoding) and not Programming basics ones. */
export const codingSolvedCount = (solved, isCoding, basicsIds = new Set()) =>
  new Set((Array.isArray(solved) ? solved : []).filter((id) => isCoding(id) && !basicsIds.has(id))).size;

/** True when Programming basics moves to the end as "Revise basics". */
export const shouldRevise = ({ codingSolved = 0, basicsAllDone = false } = {}) => codingSolved >= REVISE_AFTER || basicsAllDone === true;

/** The cards in order ([{ id }], basics first): basics moves to the end, renamed "Revise basics" and without its tag
 * or New badge, once shouldRevise. */
export function orderCards(cards, progress) {
  const list = Array.isArray(cards) ? cards : [];
  if (!shouldRevise(progress)) return list;
  const basics = list.find((c) => c.id === 'basics');
  if (!basics) return list;
  return [...list.filter((c) => c.id !== 'basics'), { ...basics, name: 'Revise basics', tag: '', isNew: false, revise: true }];
}

/** The Today's set strip from GET /api/me/daily ({ done, total, streak: { current } }), or null while it is not known.
 * Day N: the streak day today is (the current streak counts today only once all are done, so add today until then).
 * { state: 'none' | 'todo' | 'done', done, total, day } */
export function dailyStrip(d) {
  if (!d || typeof d !== 'object') return { state: 'none', done: 0, total: 5, day: 0 };
  const total = Number.isFinite(d.total) && d.total > 0 ? d.total : 5;
  const done = Math.max(0, Math.min(total, Number(d.done) || 0));
  const current = Math.max(0, Number(d.streak?.current) || 0);
  const all = done >= total;
  return { state: all ? 'done' : 'todo', done, total, day: all ? Math.max(1, current) : current + 1 };
}
