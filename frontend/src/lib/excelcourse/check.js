// Excel course (slug excel): the rules every written piece of a finished lesson keeps (content/courses/excel/WRITING.md).
// A finished lesson has a step-through (content/courses/excel/lessons/<id>.json, played on nm7's own sheet by
// lib/excel/recorder.js), extras (a cheat sheet and 5 MCQs, content/courses/excel/extras/<id>.json) and a course file
// (content/excelcourse/lessons/<id>.json: the intro card, 10 practice tasks and 1 assignment). A practice item is one
// formula the student types into a small sheet ("type": "sheet"), judged by nm7's own spreadsheet engine on the sheet on
// screen and on hidden checks (lib/excelcourse/judge.js), so a typed answer never passes. A lesson about something
// Excel does through its menus (ACTION_LESSONS: Power Query, pivots, charts, what-if, macros...) may also have choice
// and order tasks (lib/excelcourse/answer.js), marked in the browser and again on the server. content.test.js runs
// these.
// A lesson of the first Excel course that is not upgraded yet keeps its old file and old rules
// (lib/excel/excelLessons.test.js); nothing here applies to it.
import { extrasProblems as peExtrasProblems, introProblems, wordsProblems, LEVELS } from '../pecourse/check';
import { functionsOf, isFormula, readsCells, tokenize } from '../excel/formula.js';
import { readable, sheetNames } from '../excel/judge.js';
import { FUNCTIONS } from '../excel/functions.js';
import { parseRef } from '../excel/refs.js';
import { CHAPTERS, lessonEntry } from './order';

export { LEVELS, wordsProblems };
export const PRACTICE = LEVELS.length;
export const LABELS = ['concept', 'result', 'guess', 'mistake'];
const text = (v, max = 2000) => typeof v === 'string' && v.trim().length > 0 && v.length <= max;
const NO_LINKS = /https?:|www\.|\.com\b/i;
const ORDER_IDS = () => CHAPTERS.flatMap((c) => c.lessons.map((l) => l.id));
const shown = (id) => id.replace(/^excel-(\d+)-(\d+)$/, '$1.$2');

/**
 * The lesson that teaches each function (the course order in order.json). A formula may use a function only at or
 * after its lesson: lesson 6.4 may use XLOOKUP and what comes before it, never IFERROR (6.5), COUNTIF (7.1) or FILTER
 * (11.1). A function not listed is not taught in this course and is never used. Add a line when a lesson brings one.
 */
export const TEACHES = {
  'excel-3-1': ['SUM', 'AVERAGE', 'MIN', 'MAX', 'COUNT'],
  'excel-3-2': ['COUNTA', 'COUNTBLANK'],
  'excel-3-3': ['ROUND', 'ROUNDUP', 'ROUNDDOWN'],
  'excel-3-4': ['IF'],
  'excel-3-5': ['AND', 'OR', 'NOT'],
  'excel-3-6': ['IFS'],
  'excel-4-1': ['LEFT', 'RIGHT', 'MID', 'LEN'],
  'excel-4-2': ['TRIM', 'UPPER', 'LOWER', 'PROPER'],
  'excel-4-3': ['CONCAT', 'CONCATENATE', 'TEXTJOIN'],
  'excel-4-4': ['FIND', 'SEARCH', 'SUBSTITUTE'],
  'excel-5-1': ['DATE', 'YEAR', 'MONTH', 'DAY'],
  'excel-5-2': ['TODAY', 'DATEDIF', 'EOMONTH', 'EDATE'],
  'excel-5-3': ['WEEKDAY', 'TEXT'],
  'excel-6-1': ['VLOOKUP', 'COLUMN'],
  'excel-6-3': ['INDEX', 'MATCH'],
  'excel-6-4': ['XLOOKUP'],
  'excel-6-5': ['IFERROR', 'IFNA'],
  'excel-7-1': ['COUNTIF', 'SUMIF', 'AVERAGEIF'],
  'excel-7-2': ['COUNTIFS', 'SUMIFS', 'AVERAGEIFS', 'MAXIFS', 'MINIFS'],
  'excel-8-2': ['ISBLANK', 'ISNUMBER', 'ISTEXT', 'ISERROR', 'NA'],
  'excel-8-3': ['TEXTBEFORE', 'TEXTAFTER'],
  'excel-8-4': ['VALUE'],
  'excel-10-4': ['SUMPRODUCT'],
  'excel-11-1': ['FILTER', 'SORT', 'SORTBY', 'UNIQUE', 'TAKE', 'ROWS'],
  'excel-14-1': ['LET'],
  'excel-14-2': ['LAMBDA'],
  'excel-14-3': ['SEQUENCE', 'TEXTSPLIT', 'XMATCH'],
  'excel-14-4': ['RANK', 'RANK.EQ', 'MEDIAN', 'PERCENTILE', 'PERCENTILE.INC', 'QUARTILE', 'QUARTILE.INC', 'LARGE', 'SMALL'],
  'excel-15-4': ['FORECAST', 'FORECAST.LINEAR'],
  'excel-16-2': ['PMT'],
  'excel-16-3': ['NPV', 'IRR'],
};
/**
 * The lessons about something Excel does through its menus, not a formula: their practice may use choice and order
 * tasks (lib/excelcourse/answer.js) beside formula tasks. Every other lesson's tasks are all formulas ("type": "sheet").
 */
export const ACTION_LESSONS = [
  'excel-1-3', 'excel-1-4', 'excel-1-5', 'excel-7-3', 'excel-7-4', 'excel-9-1', 'excel-9-2', 'excel-9-3', 'excel-9-4',
  'excel-9-5', 'excel-10-1', 'excel-10-2', 'excel-10-3', 'excel-10-4', 'excel-11-2', 'excel-11-3', 'excel-12-1',
  'excel-13-1', 'excel-13-2', 'excel-13-3', 'excel-15-1', 'excel-15-2', 'excel-15-3', 'excel-15-4', 'excel-17-1',
  'excel-17-2', 'excel-17-3', 'excel-18-2',
];
const TAUGHT_IN = Object.fromEntries(Object.entries(TEACHES).flatMap(([l, fs]) => fs.map((f) => [f, l])));

/** The functions a formula uses before (or without) the lesson that teaches them (empty: all fine). `own`: names the
 *  task's sheet defines (a named LAMBDA like GST(B2) is the sheet's own, not a function of Excel). */
export function earlyFunctions(lessonId, formula, own = []) {
  if (!isFormula(String(formula || '')) || readable(formula)) return [];
  const o = ORDER_IDS();
  const at = o.indexOf(lessonId);
  const mine = new Set(own.map((x) => String(x).toUpperCase()));
  // from 14.2 a name that is not an Excel function is a LAMBDA of your own (Name Manager), like GST(B2)
  if (at >= o.indexOf('excel-14-2')) for (const f of functionsOf(formula)) if (!FUNCTIONS[f]) mine.add(f);
  return functionsOf(formula).filter((f) => !mine.has(f)).filter((f) => !TAUGHT_IN[f] || o.indexOf(TAUGHT_IN[f]) > at)
    .map((f) => (TAUGHT_IN[f] ? `${f} (taught in ${shown(TAUGHT_IN[f])})` : `${f} (not taught in this course)`));
}
/** The same for every formula in a text (cheat sheet examples, steps): each "=..." up to the end of the line. */
const earlyIn = (lessonId, s) => [...new Set(String(s || '').split('\n').flatMap((l) => earlyFunctions(lessonId, l.trim())))];

const cellOk = (c) => typeof c === 'string' && !!parseRef(c);
const sheetOk = (s) => Array.isArray(s?.rows) && s.rows.length >= 2 && s.rows.length <= 16 && s.rows.every((r) => Array.isArray(r) && r.length <= 12)
  && Object.keys(s).every((k) => ['rows', 'cells', 'fmt', 'today', 'names', 'tables'].includes(k));
// names and tables come in at lessons 12.1 (tables) and 12.3 (named ranges)
const sheetPartsProblems = (s, lessonId) => {
  const o = ORDER_IDS();
  const bad = [];
  if (s?.tables && o.indexOf(lessonId) < o.indexOf('excel-12-1')) bad.push('sheet.tables: Excel Tables come in 12.1');
  if (s?.names && o.indexOf(lessonId) < o.indexOf('excel-12-3')) bad.push('sheet.names: named ranges come in 12.3');
  return bad;
};

/** One practice task or the assignment. ctx: { lessonId, kind }. */
export function sheetTaskProblems(q, { lessonId, kind }) {
  const bad = [];
  const at = (m) => bad.push(`${q?.id}: ${m}`);
  const keys = ['id', 'display', 'kind', 'level', 'type', 'title', 'prompt', 'sheet', 'cell', 'fill', 'spill', 'solution', 'starter', 'needs', 'checks', 'examples', 'hints', 'fixes', 'tutorial', 'mistake'];
  for (const k of Object.keys(q || {})) if (!keys.includes(k)) at(`unknown key ${k}`);
  if (q?.type !== 'sheet') at('type: "sheet" (a formula judged on nm7\'s sheet)');
  if (q?.kind !== kind) at(`kind: ${kind}`);
  if (!['Easy', 'Medium', 'Hard'].includes(q?.level)) at('level: Easy, Medium or Hard');
  if (!text(q?.title, 60)) at('title: short');
  if (!text(q?.prompt, kind === 'assignment' ? 900 : 600)) at('prompt: the task in plain words');
  if (!sheetOk(q?.sheet)) at('sheet: { rows } of 2 to 16 rows, at most 12 columns');
  if (!cellOk(q?.cell)) at('cell: where the formula goes, like F2');
  if (q?.fill !== null && q?.fill !== undefined && !cellOk(q.fill)) at('fill: the last cell it is filled to, or null');
  if (q?.spill !== undefined && (!cellOk(q.spill) || q.fill)) at('spill: the last cell the formula spills into (and fill null)');
  // a table reference before 12.2, a sheet name before 12.3
  const o = ORDER_IDS();
  const toks = tokenize(String(q?.solution || ''));
  if (toks.some((t) => t.t === 'sref') && o.indexOf(lessonId) < o.indexOf('excel-12-2')) at('solution: structured references come in 12.2');
  if (toks.some((t) => t.t === 'name' && Object.keys(q?.sheet?.names || {}).some((n) => n.toUpperCase() === t.v)) && o.indexOf(lessonId) < o.indexOf('excel-12-3')) at('solution: named ranges come in 12.3');
  if (!isFormula(String(q?.solution || '')) || readable(q.solution) || !readsCells(q.solution, sheetNames(q))) at('solution: a formula that reads cells');
  sheetPartsProblems(q?.sheet, lessonId).forEach(at);
  if (typeof q?.starter !== 'string' || !q.starter.startsWith('=')) at('starter: what the cell holds at first, starting with =');
  // a lesson with no function of its own (12.2 structured references, 12.3 named ranges, 16.1 percent change) may ask
  // for none: needs is then [] and the hidden checks do the work
  const own = TEACHES[lessonId] || [];
  if (!Array.isArray(q?.needs) || (own.length && !q.needs.length) || !q.needs.every((f) => functionsOf(q.solution || '').includes(f))) at('needs: the functions the task asks for, each in the solution');
  if (kind === 'practice' && own.length && !own.some((f) => q?.needs?.includes(f))) at(`needs: one of the lesson's own functions (${own.join(', ')})`);
  if (kind === 'assignment' && (q?.needs || []).filter((f) => TAUGHT_IN[f] && TAUGHT_IN[f] !== lessonId).length < 1) at('needs: an assignment joins this lesson with an earlier one');
  const early = earlyFunctions(lessonId, q?.solution, sheetNames(q));
  if (early.length) at(`solution uses what is not taught by ${shown(lessonId)}: ${early.join(', ')}`);
  const checks = Array.isArray(q?.checks) ? q.checks : [];
  if (checks.length < 2 || checks.length > 5) at('checks: 2 to 5 hidden checks');
  for (const c of checks) {
    if (!text(c?.name, 60) || !c.set || typeof c.set !== 'object' || !Object.keys(c.set).length || !Object.keys(c.set).every(cellOk)) at('checks: { name, set: { cell: value } }');
  }
  const ex = Array.isArray(q?.examples) ? q.examples : [];
  if (ex.length !== 3) at('examples: exactly 3');
  for (const e of ex) {
    if (!cellOk(e?.cell) || !text(e?.why, 300)) at('examples: { cell, set?, why }');
    if (e?.set !== undefined && (!e.set || !Object.keys(e.set).every(cellOk))) at('examples: set is { cell: value }');
  }
  const h = q?.hints;
  if (!h || !['idea', 'approach', 'outline'].every((k) => text(h[k], 400)) || Object.keys(h).length !== 3) at('hints: { idea, approach, outline }');
  if (!Array.isArray(q?.fixes) || !q.fixes.every((f) => text(f?.text, 300) && f.when && typeof f.when === 'object')) at('fixes: [{ when, text }], hints for the classic mistakes');
  if (!Array.isArray(q?.tutorial?.steps) || q.tutorial.steps.length < 2 || q.tutorial.steps.length > 6 || !text(q?.tutorial?.why, 400)) at('tutorial: { steps (2 to 6), why }');
  if (!text(q?.mistake?.text, 300) || !text(q?.mistake?.why, 300)) at('mistake: { text, why }');
  return bad;
}

/** A choice or order task (an action lesson): { id, display, kind, level, type, title, prompt, sheet?, hint, solution,
 *  options + answer (choice) or steps (order) }. solution is the worked explanation shown after answering, 2 to 6
 *  lines. An assignment of this kind names an earlier lesson it joins, like "(9.2)", in its prompt. */
export function actionTaskProblems(q, { lessonId, kind }) {
  const bad = [];
  const at = (m) => bad.push(`${q?.id}: ${m}`);
  const keys = ['id', 'display', 'kind', 'level', 'type', 'title', 'prompt', 'sheet', 'hint', 'solution', ...(q?.type === 'choice' ? ['options', 'answer'] : ['steps'])];
  for (const k of Object.keys(q || {})) if (!keys.includes(k)) at(`unknown key ${k}`);
  if (!ACTION_LESSONS.includes(lessonId)) at(`type: ${lessonId} is a formula lesson, so every task is "sheet" (ACTION_LESSONS lists the others)`);
  if (q?.kind !== kind) at(`kind: ${kind}`);
  if (!['Easy', 'Medium', 'Hard'].includes(q?.level)) at('level: Easy, Medium or Hard');
  if (!text(q?.title, 60)) at('title: short');
  if (!text(q?.prompt, kind === 'assignment' ? 900 : 600)) at('prompt: the task in plain words');
  if (q?.sheet !== undefined && !sheetOk(q.sheet)) at('sheet: { rows } of 2 to 16 rows, at most 12 columns (the data shown, read only)');
  sheetPartsProblems(q?.sheet, lessonId).forEach(at);
  if (!text(q?.hint, 300)) at('hint: a nudge, not the answer');
  if (!Array.isArray(q?.solution) || q.solution.length < 2 || q.solution.length > 6 || !q.solution.every((l) => text(l, 300))) at('solution: the worked explanation, 2 to 6 lines');
  if (q?.type === 'choice') {
    const low = (q.options || []).map((o) => String(o).trim().toLowerCase());
    if (!Array.isArray(q.options) || low.length < 3 || low.length > 4 || new Set(low).size !== low.length || !q.options.every((o) => text(o, 200))) at('options: 3 or 4, all different');
    if (!Number.isInteger(q.answer) || q.answer < 0 || q.answer >= low.length) at('answer: the index of the right option');
  } else {
    const st = q?.steps || [];
    if (!Array.isArray(st) || st.length < 4 || st.length > 7 || new Set(st).size !== st.length || !st.every((x) => text(x, 160))) at('steps: 4 to 7 different steps, in the right order');
  }
  if (kind === 'assignment') {
    const o = ORDER_IDS();
    const earlier = [...String(q?.prompt || '').matchAll(/\((\d+)\.(\d+)\)/g)].map((m) => `excel-${m[1]}-${m[2]}`)
      .filter((id) => o.includes(id) && o.indexOf(id) < o.indexOf(lessonId));
    if (!earlier.length) at('prompt: an assignment names an earlier lesson it joins, like (9.2)');
  }
  return bad;
}

const taskProblems = (q, ctx) => (['choice', 'order'].includes(q?.type) ? actionTaskProblems(q, ctx) : sheetTaskProblems(q, ctx));

/** A finished lesson's course file: { lesson, finished, intro, questions } with 10 practice tasks and 1 assignment. */
export function courseFileProblems(file, lessonId) {
  const bad = [];
  const entry = lessonEntry(lessonId);
  if (!entry) return [`${lessonId}: not in order.json`];
  if (file?.lesson !== lessonId) bad.push(`lesson must be "${lessonId}"`);
  for (const k of Object.keys(file || {})) if (!['_note', 'lesson', 'finished', 'intro', 'questions'].includes(k)) bad.push(`unknown key ${k}`);
  bad.push(...introProblems(file?.intro));
  const qs = Array.isArray(file?.questions) ? file.questions : [];
  const practice = qs.filter((q) => q?.kind === 'practice');
  const assignment = qs.filter((q) => q?.kind === 'assignment');
  if (new Set(qs.map((q) => q?.id)).size !== qs.length) bad.push('questions: ids are unique');
  if (practice.length !== PRACTICE) bad.push(`questions: exactly ${PRACTICE} practice tasks (now ${practice.length})`);
  if (assignment.length !== 1 || qs[qs.length - 1]?.kind !== 'assignment') bad.push('questions: exactly 1 assignment, last');
  if (JSON.stringify(practice.map((q) => q.level)) !== JSON.stringify(LEVELS)) bad.push(`questions: levels ${LEVELS.join(', ')}`);
  const idRe = new RegExp(`^${lessonId}-q\\d+$`);
  practice.forEach((q, i) => {
    if (!idRe.test(q?.id || '')) bad.push(`${q?.id}: the id is ${lessonId}-q<n>`);
    if (q?.display !== `${entry.display}.${i + 1}`) bad.push(`${q?.id}: display is ${entry.display}.${i + 1}`);
    bad.push(...taskProblems(q, { lessonId, kind: 'practice' }));
  });
  assignment.forEach((q) => {
    if (!idRe.test(q?.id || '')) bad.push(`${q?.id}: the id is ${lessonId}-q<n>`);
    if (q?.display !== `Assignment ${entry.display}`) bad.push(`${q?.id}: display is "Assignment ${entry.display}"`);
    bad.push(...taskProblems(q, { lessonId, kind: 'assignment' }));
  });
  const tasks = qs.map((q) => String(q?.prompt || '').trim().toLowerCase());
  if (new Set(tasks).size !== tasks.length) bad.push('questions: no two with the same task');
  const sols = qs.map((q) => JSON.stringify(q?.solution));
  if (new Set(sols).size !== sols.length) bad.push('questions: no two with the same model formula or worked solution');
  if (NO_LINKS.test(JSON.stringify(file))) bad.push('no links out of nm7');
  return bad;
}

/** A finished lesson's step-through (the upgraded format): its title as order.json, the new words (Telugu first), 4 to
 *  7 steps with exactly one guess and at least one common mistake, and no function before its lesson. The frames are
 *  checked by lib/excel/excelLessons.test.js (node scripts/excel-steps.mjs). */
export function stepsProblems(lesson, lessonId) {
  const bad = [];
  const entry = lessonEntry(lessonId);
  if (lesson?.id !== lessonId) bad.push(`id must be ${lessonId}`);
  if (lesson?.title !== entry?.title) bad.push(`title: "${entry?.title}" (as order.json)`);
  bad.push(...wordsProblems(lesson?.words));
  const steps = lesson?.steps || [];
  if (steps.length < 4 || steps.length > 7) bad.push(`steps: 4 to 7 (now ${steps.length})`);
  if (steps.filter((s) => s.label === 'guess').length !== 1) bad.push('steps: exactly one guess');
  if (!steps.some((s) => s.label === 'mistake')) bad.push('steps: a common mistake');
  const formulas = steps.flatMap((s) => [...(s.do || []), ...(s.reveal || [])]).map((a) => a.type).filter((x) => typeof x === 'string');
  const used = earlyIn(lessonId, formulas.join('\n'));
  if (used.length) bad.push(`steps: a formula uses what comes later: ${used.join('; ')}`);
  if (NO_LINKS.test(JSON.stringify(lesson))) bad.push('no links out of nm7');
  return bad;
}

/** A finished lesson's extras: a one-page cheat sheet (key points, 1 to 5 example formulas, common mistakes) and 5
 *  MCQs, and no example formula uses a function before its lesson. */
export const extrasProblems = (x, lessonId) => peExtrasProblems(x, lessonId, earlyIn);
