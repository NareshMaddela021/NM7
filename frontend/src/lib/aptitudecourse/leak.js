// Aptitude course (part 2): the cheat sheet leak rule for every kind of question (lib/lessons/cheatSheetLeak.test.js).
// A cheat sheet teaches with its own examples; it must never hand out a practice question or the assignment:
//   - equations: no equation a question asks to solve, also written another way (3.2's rule, equationLeaks);
//   - numbers: no single cheat sheet entry (an example with its note, a key point, a mistake) may hold every number of a
//     question's prompt together with its answer: that is the same sum, worked. Only numbers of two or more digits
//     (or with decimals) count, and the prompt needs two of them (single digits are everywhere); the equation
//     questions of 3.2 have the equation rule instead;
//   - sentences: no cheat sheet text may hold the sentence an English question asks about, or its corrected form.
import { equationLeaks } from '../lessons/cheatSheetLeak';
import { num } from './expr';
import { equationsIn, normalEquation, questionEquations } from './quad';
import { optionValue } from './solve';

const NUM = /\d+(?:\.\d+)?/g;
/** The numbers written in a text ("1,250" is one number), as strings without trailing zeros. */
export function numbersIn(text) {
  return [...new Set([...String(text || '').replace(/(\d),(?=\d{2,3}\b)/g, '$1').matchAll(NUM)].map((m) => String(Number(m[0]))))];
}
const words = (t) => String(t || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();

/** The entries of a cheat sheet, each one piece of text a student reads together. */
export function sheetEntries(sheet) {
  return [
    ...(sheet?.syntax || []).map((x) => `${x.code || ''}\n${x.note || ''}`),
    ...(sheet?.keyPoints || []),
    ...(sheet?.mistakes || []).map((m) => `${m.mistake || ''}\n${m.fix || ''}`),
  ].filter(Boolean);
}

/** The answer of a question as a number (null when it is not a number). */
function answerNumber(q) {
  if (q.type === 'number') return q.answer;
  const v = optionValue(q.options?.[q.answer] ?? '');
  return v === null ? null : num(v);
}

/** Every leak of one lesson: [{ question, title, kind, line, why }]. */
export function aptLeaks(sheet, questions) {
  const out = equationLeaks(sheet, questions, { equationsIn, equationsOf: (q) => questionEquations(q.solve || {}), normal: normalEquation });
  const entries = sheetEntries(sheet);
  for (const q of questions || []) {
    const given = numbersIn(`${q.prompt} ${(q.equations || []).join(' ')}`).filter((n) => n.length >= 2);
    const ans = answerNumber(q);
    if (!['compare', 'sum', 'coefficient'].includes(q.solve?.kind) && given.length >= 2 && ans !== null && Number.isFinite(ans)) {
      const a = String(Math.round(ans * 1e6) / 1e6);
      const hit = entries.find((e) => { const have = numbersIn(e); return have.includes(a) && given.every((n) => have.includes(n)); });
      if (hit) out.push({ question: q.display, title: q.title, kind: q.kind, line: hit, why: `the numbers ${given.join(', ')} and the answer ${a}` });
    }
    const s = q.solve || {};
    const sentences = [];
    if (s.kind === 'edit') sentences.push(s.parts.join(' '), s.fixed.join(' '));
    if (s.kind === 'fill') sentences.push(s.fixed);
    for (const sen of sentences.map(words).filter((x) => x.length >= 20)) {
      const hit = entries.find((e) => words(e).includes(sen));
      if (hit) out.push({ question: q.display, title: q.title, kind: q.kind, line: hit, why: 'the same sentence' });
    }
  }
  return out;
}
