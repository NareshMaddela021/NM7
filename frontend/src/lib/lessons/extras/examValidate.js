// nm7 Courses (PR L3): the rules a course exam bank (content/courses/<course>/exam.json) and a chapter's grand
// assignment (content/courses/<course>/grand/<chapter>.json) must keep (content/courses/EXTRAS.md). Used by
// exam.test.js on every file; returns a list of problems (empty when the file is fine). No app code imports the files
// themselves: the server sends their questions without the answers (backend app/lessons/exams.py).
import { ASSIGNMENT_ENGINES } from './index';
import { SQL_CHECK_TYPES } from './sqlChecks';

export const BANK_MIN = 40;
export const BANK_MAX = 60;
export const MIN_MINUTES = 60;
export const MAX_MINUTES = 90;
export const PASS_MARK = 85; // backend app/lessons/exam_rules.py PASS_MARK

const text = (v) => typeof v === 'string' && v.trim().length > 0;
const list = (v) => Array.isArray(v) && v.length > 0;
const int = (v, lo, hi) => Number.isInteger(v) && v >= lo && v <= hi;

/** A task checked by the engine (a practical question or a grand assignment): problems, each prefixed with `where`. */
export function validateTask(t, where) {
  const bad = [];
  if (!ASSIGNMENT_ENGINES.includes(t?.engine)) bad.push(`${where}.engine: one of ${ASSIGNMENT_ENGINES.join(', ')}`);
  if (!text(t?.prompt)) bad.push(`${where}.prompt`);
  if (typeof t?.starter !== 'string') bad.push(`${where}.starter`);
  if (!text(t?.solution)) bad.push(`${where}.solution`);
  const tablesOk = list(t?.tables) && t.tables.every((x) => text(x?.name) && list(x?.columns)
    && x.columns.every((c) => Array.isArray(c) && text(c[0])) && Array.isArray(x?.rows)
    && x.rows.every((r) => Array.isArray(r) && r.length === x.columns.length));
  if (!tablesOk) bad.push(`${where}.tables: [{ name, columns: [[name, type]], rows }]`);
  if (!list(t?.checks)) bad.push(`${where}.checks: 1 or more`);
  (t?.checks || []).forEach((c, k) => {
    const w = `${where}.checks[${k}]`;
    if (!text(c?.label)) bad.push(`${w}.label`);
    if (t.engine === 'sql' && !SQL_CHECK_TYPES.includes(c?.type)) bad.push(`${w}.type`);
    if (c?.type === 'columns' && !list(c.columns)) bad.push(`${w}.columns`);
    if (c?.type === 'rowCount' && !int(c.n, 0, 1e6)) bad.push(`${w}.n`);
    if (c?.type === 'uses' || c?.type === 'avoids') {
      let ok = text(c.pattern);
      try { new RegExp(c.pattern, 'i'); } catch { ok = false; }
      if (!ok) bad.push(`${w}.pattern`);
    }
  });
  return bad;
}

/** A grand assignment: { chapter, title, engine, prompt, tables, starter, solution, checks }. */
export function validateGrand(x, chapterId, chapterIds = []) {
  if (!x || typeof x !== 'object') return ['not an object'];
  const bad = [];
  if (x.chapter !== chapterId) bad.push(`chapter must be "${chapterId}"`);
  if (chapterIds.length && !chapterIds.includes(chapterId)) bad.push(`no chapter ${chapterId} in course.json`);
  const known = ['chapter', 'title', 'engine', 'prompt', 'tables', 'starter', 'solution', 'checks'];
  for (const k of Object.keys(x)) if (!known.includes(k)) bad.push(`unknown key ${k}`);
  if (!text(x.title)) bad.push('title');
  return [...bad, ...validateTask(x, 'grand')];
}

/** A course exam bank: { course, settings: { minutes, count, practicalMarks, mix }, questions }. */
export function validateBank(x, course, chapterIds = []) {
  if (!x || typeof x !== 'object') return ['not an object'];
  const bad = [];
  if (x.course !== course) bad.push(`course must be "${course}"`);
  for (const k of Object.keys(x)) if (!['_note', 'course', 'settings', 'questions'].includes(k)) bad.push(`unknown key ${k}`);
  const qs = Array.isArray(x.questions) ? x.questions : [];
  if (qs.length < BANK_MIN || qs.length > BANK_MAX) bad.push(`questions: ${BANK_MIN} to ${BANK_MAX}`);
  const ids = new Set();
  qs.forEach((q, k) => {
    const w = `questions[${k}]`;
    if (!text(q?.id) || q.id.length > 80) bad.push(`${w}.id`);
    else if (ids.has(q.id)) bad.push(`${w}.id: no two the same`);
    else ids.add(q.id);
    if (!text(q?.chapter) || (chapterIds.length && !chapterIds.includes(q.chapter))) bad.push(`${w}.chapter: a chapter of the course`);
    if (q?.type === 'mcq') {
      if (!text(q.q)) bad.push(`${w}.q`);
      if (!Array.isArray(q.options) || q.options.length < 2 || q.options.length > 5 || !q.options.every(text)) bad.push(`${w}.options: 2 to 5`);
      else if (new Set(q.options.map((o) => o.trim().toLowerCase())).size !== q.options.length) bad.push(`${w}.options: no two the same`);
      // exactly one right answer: a single whole-number index into the options (never a list)
      if (!int(q.answer, 0, (q.options?.length || 0) - 1)) bad.push(`${w}.answer: one option index`);
    } else if (q?.type === 'practical') {
      bad.push(...validateTask(q, w));
    } else bad.push(`${w}.type: mcq or practical`);
  });
  const s = x.settings || {};
  if (!int(s.minutes, MIN_MINUTES, MAX_MINUTES)) bad.push(`settings.minutes: ${MIN_MINUTES} to ${MAX_MINUTES}`);
  if (!int(s.practicalMarks, 1, 5)) bad.push('settings.practicalMarks: 1 to 5');
  if (!int(s.count, 10, BANK_MAX) || s.count >= qs.length) bad.push('settings.count: 10 or more, fewer than the bank');
  if (!list(s.mix)) bad.push('settings.mix: 1 or more rules');
  if ('since' in s) bad.push('settings.since: not used (the server stores when the exam goes live)');
  const seen = new Set();
  let sum = 0;
  (s.mix || []).forEach((r, k) => {
    const w = `settings.mix[${k}]`;
    if (!list(r?.chapters)) { bad.push(`${w}.chapters`); return; }
    for (const ch of r.chapters) {
      if (seen.has(ch)) bad.push(`${w}: ${ch} is in two rules`);
      seen.add(ch);
      if (chapterIds.length && !chapterIds.includes(ch)) bad.push(`${w}: no chapter ${ch}`);
    }
    for (const kind of ['mcq', 'practical']) {
      const need = r[kind] ?? 0;
      if (!int(need, 0, BANK_MAX)) { bad.push(`${w}.${kind}`); continue; }
      sum += need;
      const pool = qs.filter((q) => r.chapters.includes(q.chapter) && q.type === kind).length;
      // a new try must be able to get a different mix: more questions in the pool than a paper takes
      if (need > 0 && pool <= need) bad.push(`${w}.${kind}: needs more than ${need} in the bank (has ${pool})`);
    }
  });
  if (s.count !== sum) bad.push(`settings.mix: adds up to ${sum}, not settings.count ${s.count}`);
  for (const q of qs) if (q?.chapter && !seen.has(q.chapter)) { bad.push(`questions: ${q.chapter} is in no mix rule`); break; }
  return bad;
}
