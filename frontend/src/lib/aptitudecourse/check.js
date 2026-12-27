// Aptitude course (id aptitude, PR APT-L): the format of a finished lesson's course file
// (content/aptitudecourse/lessons/<id>.json; content/courses/aptitude/WRITING.md): the intro card, 10 practice
// questions (4 Easy, 4 Medium, 2 Hard) and 1 assignment, each a test question answered by one option ("choice") or a
// number ("number"), with a hint, a full worked solution and, where it helps, the speed trick. Part 2: a question may
// also show a reading passage, tables, charts and figures (./visual.js), a figure per option and a figure with its
// solution. Every answer is the one its `solve` spec works out (./solve.js, the generic verifier; solutions.test.js and
// the backend test work them out again). The cheat sheet and the 5 MCQs (extras) and the new words follow the
// Statistics course's rules (lib/gecourse/check.js extrasProblems and wordsProblems).
import { introProblems } from '../gecourse/check';
import { lessonEntry } from './order';
import { RELATIONS } from './quad';
import { solveSpec } from './solve';
import { visualProblems } from './visual';

export { extrasProblems, wordsProblems } from '../gecourse/check';
export const LEVELS = ['Easy', 'Easy', 'Easy', 'Easy', 'Medium', 'Medium', 'Medium', 'Medium', 'Hard', 'Hard'];
const TYPES = ['choice', 'number'];
const KEYS = ['id', 'display', 'kind', 'level', 'type', 'title', 'prompt', 'passage', 'equations', 'visuals', 'options', 'optionFigs', 'answer', 'tolerance', 'solve', 'hint', 'solution', 'solutionVisual', 'trick'];
const text = (x, max) => typeof x === 'string' && x.trim().length > 0 && x.length <= max;

/** Everything wrong with one question (empty when it is fine). */
export function questionProblems(q, where) {
  const bad = [];
  for (const k of Object.keys(q || {})) if (!KEYS.includes(k)) bad.push(`${where}: unknown key ${k}`);
  if (!TYPES.includes(q?.type)) return [...bad, `${where}.type: choice or number`];
  if (!text(q.title, 60) || !text(q.prompt, 700) || !text(q.hint, 300)) bad.push(`${where}: title, prompt and hint`);
  if (q.equations !== undefined && (!Array.isArray(q.equations) || !q.equations.every((e) => text(e, 80)))) bad.push(`${where}.equations: lines of text`);
  if (!Array.isArray(q.solution) || q.solution.length < 2 || q.solution.length > 12 || !q.solution.every((l) => text(l, 300))) bad.push(`${where}.solution: 2 to 12 lines, the full working`);
  if (q.trick !== undefined && !text(q.trick, 300)) bad.push(`${where}.trick: one line`);
  if (q.type === 'choice') {
    const low = (q.options || []).map((o) => String(o).trim().toLowerCase());
    if (!Array.isArray(q.options) || q.options.length < 4 || q.options.length > 5 || new Set(low).size !== low.length) bad.push(`${where}.options: 4 or 5, all different`);
    if (!Number.isInteger(q.answer) || q.answer < 0 || q.answer >= (q.options?.length || 0)) bad.push(`${where}.answer: an option's index`);
    if (q.tolerance !== undefined) bad.push(`${where}: no tolerance on a choice`);
  } else {
    if (!Number.isFinite(q.answer)) bad.push(`${where}.answer: a number`);
    if (!(Number.isFinite(q.tolerance) && q.tolerance >= 0)) bad.push(`${where}.tolerance: 0 or more`);
    if (q.options !== undefined) bad.push(`${where}: no options on a number answer`);
  }
  if (q.passage !== undefined && !text(q.passage, 3000)) bad.push(`${where}.passage: up to 3000 characters`);
  if (q.visuals !== undefined) {
    if (!Array.isArray(q.visuals) || !q.visuals.length || q.visuals.length > 3) bad.push(`${where}.visuals: 1 to 3 tables, charts or figures`);
    else q.visuals.forEach((v, k) => bad.push(...visualProblems(v, `${where}.visuals.${k}`)));
  }
  if (q.solutionVisual !== undefined) bad.push(...visualProblems(q.solutionVisual, `${where}.solutionVisual`));
  if (q.optionFigs !== undefined) {
    if (q.type !== 'choice' || !Array.isArray(q.optionFigs) || q.optionFigs.length !== (q.options || []).length) bad.push(`${where}.optionFigs: one figure per option`);
    else q.optionFigs.forEach((f, k) => bad.push(...visualProblems({ fig: f }, `${where}.optionFigs.${k}`)));
  }
  try {
    const got = solveSpec(q.solve || {}, q);
    if (q.solve.kind === 'compare' && JSON.stringify(q.options) !== JSON.stringify(RELATIONS)) bad.push(`${where}.options: the five bank-style answers, in order`);
    const same = q.type === 'choice' ? got.answer === q.answer : Math.abs(got.answer - q.answer) <= (q.tolerance || 0) + 1e-9;
    if (!same) bad.push(`${where}.answer: ${q.answer}, but solving gives ${got.answer}`);
  } catch (e) {
    bad.push(`${where}.solve: ${e.message}`);
  }
  return bad;
}

/** A finished lesson's course file: { lesson, finished, intro, questions } with 10 questions and 1 assignment. */
export function courseFileProblems(file, lessonId) {
  const l = lessonEntry(lessonId);
  if (!l) return [`${lessonId}: not in order.json`];
  const bad = [];
  if (file?.lesson !== lessonId) bad.push(`lesson must be "${lessonId}"`);
  if (file?.finished !== true) bad.push('finished: true');
  bad.push(...introProblems(file?.intro));
  const qs = file?.questions || [];
  const practice = qs.filter((q) => q.kind === 'practice');
  const asg = qs.filter((q) => q.kind === 'assignment');
  if (practice.length !== 10 || asg.length !== 1 || qs.length !== 11) bad.push('questions: 10 practice and 1 assignment');
  practice.forEach((q, k) => {
    if (q.id !== `${lessonId}-q${k + 1}` || q.display !== `${l.display}.${k + 1}`) bad.push(`practice ${k + 1}: id ${lessonId}-q${k + 1}, display ${l.display}.${k + 1}`);
    if (q.level !== LEVELS[k]) bad.push(`practice ${k + 1}: level ${LEVELS[k]} (4 Easy, 4 Medium, 2 Hard)`);
    bad.push(...questionProblems(q, `practice ${k + 1}`));
  });
  for (const q of asg) {
    if (q.id !== `${lessonId}-q11` || q.display !== `Assignment ${l.display}`) bad.push(`assignment: id ${lessonId}-q11, display Assignment ${l.display}`);
    bad.push(...questionProblems(q, 'assignment'));
  }
  return bad;
}
