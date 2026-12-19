// nm7 Courses, lesson extras: the rules every extras file must keep (content/courses/EXTRAS.md). Used by
// extras.test.js on every file; returns a list of problems (empty when the file is fine).
import { ASSIGNMENT_ENGINES } from './index';
import { SQL_CHECK_TYPES } from './sqlChecks';

export const QUIZ_SIZE = 5;
const text = (v) => typeof v === 'string' && v.trim().length > 0;
const list = (v) => Array.isArray(v) && v.length > 0;
/** A cheat sheet query's result: { columns, rows (each as wide as columns), total (at least the rows kept) }. */
const resultOk = (r) => list(r?.columns) && r.columns.every((c) => typeof c === 'string') && Array.isArray(r.rows)
  && r.rows.every((row) => Array.isArray(row) && row.length === r.columns.length) && Number.isInteger(r.total) && r.total >= r.rows.length;

export function validateExtras(x, lessonId) {
  const bad = [];
  if (!x || typeof x !== 'object') return ['not an object'];
  if (x.lesson !== lessonId) bad.push(`lesson must be "${lessonId}"`);
  const known = ['lesson', 'cheatSheet', 'quiz', 'assignment'];
  for (const k of Object.keys(x)) if (!known.includes(k)) bad.push(`unknown key ${k}`);
  const c = x.cheatSheet;
  if (c !== undefined) {
    if (!list(c.keyPoints) || !c.keyPoints.every(text)) bad.push('cheatSheet.keyPoints: 1 or more lines');
    if (!list(c.syntax) || !c.syntax.every((s) => text(s?.code) && (s.note === undefined || text(s.note)) && (s.result === undefined || resultOk(s.result)))) bad.push('cheatSheet.syntax: [{ code, note, result }]');
    if (!list(c.mistakes) || !c.mistakes.every((m) => text(m?.mistake) && text(m?.fix))) bad.push('cheatSheet.mistakes: [{ mistake, fix }]');
  }
  const q = x.quiz;
  if (q !== undefined) {
    if (!Array.isArray(q) || q.length !== QUIZ_SIZE) bad.push(`quiz: exactly ${QUIZ_SIZE} questions`);
    (Array.isArray(q) ? q : []).forEach((it, k) => {
      const where = `quiz[${k}]`;
      if (!text(it?.q)) bad.push(`${where}.q`);
      if (!Array.isArray(it?.options) || it.options.length < 2 || it.options.length > 5 || !it.options.every(text)) bad.push(`${where}.options: 2 to 5`);
      else if (new Set(it.options.map((o) => o.trim().toLowerCase())).size !== it.options.length) bad.push(`${where}.options: no two the same`);
      // exactly one right answer: a single whole-number index into the options (never a list)
      if (!Number.isInteger(it?.answer) || it.answer < 0 || it.answer >= (it?.options?.length || 0)) bad.push(`${where}.answer: one option index`);
      if (!text(it?.explain)) bad.push(`${where}.explain`);
    });
  }
  const a = x.assignment;
  if (a !== undefined) {
    if (!ASSIGNMENT_ENGINES.includes(a?.engine)) bad.push(`assignment.engine: one of ${ASSIGNMENT_ENGINES.join(', ')}`);
    if (!text(a?.prompt)) bad.push('assignment.prompt');
    if (typeof a?.starter !== 'string') bad.push('assignment.starter');
    if (!text(a?.solution)) bad.push('assignment.solution');
    if (!list(a?.checks)) bad.push('assignment.checks: 1 or more');
    (a?.checks || []).forEach((c, k) => {
      if (!text(c?.label)) bad.push(`assignment.checks[${k}].label`);
      if (a.engine === 'sql' && !SQL_CHECK_TYPES.includes(c?.type)) bad.push(`assignment.checks[${k}].type`);
      if (c?.type === 'columns' && !list(c.columns)) bad.push(`assignment.checks[${k}].columns`);
      if (c?.type === 'rowCount' && !(Number.isInteger(c.n) && c.n >= 0)) bad.push(`assignment.checks[${k}].n`);
      if ((c?.type === 'uses' || c?.type === 'avoids')) {
        try { new RegExp(c.pattern, 'i'); } catch { bad.push(`assignment.checks[${k}].pattern`); }
        if (!text(c.pattern)) bad.push(`assignment.checks[${k}].pattern`);
      }
    });
  }
  return bad;
}
