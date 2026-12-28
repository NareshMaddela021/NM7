// Aptitude methods for the long-format course (part 2), each worked two ways (compared in aptLessons.test.js):
//   simplify    the writer's smart working, line by line (every line must have the same value), against plain
//               BODMAS done one operation at a time by the script;
//   errorSpot   test the likely rule first and go straight to the part that breaks it, against reading every part;
//   figurePick  the rule of the change (mirror, water, turn) and one clue, against checking every line of every choice.
import { evaluate, num, parse, sameValue } from '../../../aptitudecourse/expr.js';
import { figKey, sameFigure } from '../../../aptitudecourse/fig.js';
import { LETTERS, opWords } from '../scenes/figure.js';
import { show } from '../num.js';

const done = (answer, unit, short, long, check, text) => ({ answer, unit, text: text ?? `${show(answer)}${unit ? ` ${unit}` : ''}`, short, long, check });

/* ---------- simplification: BODMAS one step at a time ---------- */
const PREC = { '+': 1, '-': 1, '*': 2, '/': 2, '//': 2, '%': 2, '**': 4 };
const SIGN = { '*': '×', '/': '÷' };
const numText = (v) => {
  if (typeof v === 'object') {
    if (v.d === 1n) return String(v.n);
    const x = Number(v.n) / Number(v.d);
    return Number.isInteger(x * 10000) ? show(x) : `${v.n}/${v.d}`;
  }
  return show(v);
};
const leaf = (v) => ({ num: numText(v), value: v });

/** An expression tree as students write it: × and ÷ signs, brackets only where they are needed. */
export function sayExpr(t, parent = 0, right = false) {
  if (t.num !== undefined) return t.num.startsWith('-') && parent ? `(${t.num})` : t.num;
  if (t.neg) return `-${sayExpr(t.neg, 3)}`;
  if (t.call) return `${t.call}(${t.args.map((a) => sayExpr(a)).join(', ')})`;
  const p = PREC[t.op];
  if (t.op === '**') { const e = t.b.num; const sup = { 2: '²', 3: '³' }[e]; return sup ? `${sayExpr(t.a, 5)}${sup}` : `${sayExpr(t.a, 5)}^${sayExpr(t.b, 5)}`; }
  const s = `${sayExpr(t.a, p)} ${SIGN[t.op] || t.op} ${sayExpr(t.b, p, true)}`;
  return p < parent || (p === parent && right) ? `(${s})` : s;
}

/** The lines of plain BODMAS: brackets first, then ÷ and × from the left, then + and - from the left; one operation
 *  per line, the value at the end. */
export function bodmasLines(src) {
  let t = parse(src);
  const lines = [sayExpr(t)];
  const isLeaf = (n) => n.num !== undefined;
  const value = (n) => (n.value !== undefined ? n.value : evaluate(n.num));
  // one step: the first operation (from the left) whose two sides are plain numbers
  const step = (n) => {
    if (isLeaf(n)) return null;
    if (n.neg) { if (isLeaf(n.neg)) return leaf(evaluate('0 - x', { x: value(n.neg) })); const s = step(n.neg); return s && { neg: s }; }
    if (n.call) { if (n.args.every(isLeaf)) return leaf(evaluate(`${n.call}(${n.args.map((_, k) => `a${k}`).join(', ')})`, Object.fromEntries(n.args.map((a, k) => [`a${k}`, value(a)])))); return null; }
    if (isLeaf(n.a) && isLeaf(n.b)) return leaf(evaluate(`a ${n.op} b`, { a: value(n.a), b: value(n.b) }));
    const sa = step(n.a);
    if (sa) return { ...n, a: sa };
    const sb = step(n.b);
    return sb && { ...n, b: sb };
  };
  for (let k = 0; k < 30 && !isLeaf(t); k += 1) {
    const next = step(t);
    if (!next) break;
    t = next;
    lines.push(sayExpr(t));
  }
  return { lines, value: value(t) };
}

/** A simplification: the writer's smart working (`steps`, each line an expression with the same value) against plain
 *  BODMAS on `expr`. A line with another value makes the answer NaN, so the test fails. */
export function simplify({ expr, steps = [] }) {
  const long = bodmasLines(expr);
  const vals = steps.map((s) => evaluate(s));
  const ok = vals.every((v) => sameValue(v, long.value));
  const short = steps.map((s) => sayExpr(parse(s)));
  return done(ok ? num(vals[vals.length - 1] ?? long.value) : NaN, '', short.length ? short : long.lines.slice(-1), long.lines, num(long.value), numText(long.value));
}

/* ---------- error spotting ---------- */
/** Error spotting: { parts, fixed, rule }. The answer is the label of the part that changes ("No error" if none). */
export function errorSpot({ parts, fixed, rule }) {
  const k = parts.findIndex((p, i) => p.trim() !== fixed[i].trim());
  const answer = k < 0 ? 'No error' : LETTERS[k];
  const short = [`Test this rule first: ${rule}.`, k < 0 ? 'No part breaks it, and the other parts read correctly.' : `Part ${LETTERS[k]} breaks it: "${parts[k]}" should be "${fixed[k]}".`];
  const long = parts.map((p, i) => `${LETTERS[i]} ${p}: ${p.trim() === fixed[i].trim() ? 'correct' : `wrong, should be "${fixed[i]}"`}`);
  const wrong = parts.map((p, i) => (p.trim() !== fixed[i].trim() ? LETTERS[i] : null)).filter(Boolean);
  return done(answer, '', short, long, wrong.length === 1 ? wrong[0] : wrong.length ? 'several' : 'No error', answer);
}

/* ---------- figures ---------- */
/** Which choice is the figure after a change: { fig, op, choices, clue }. */
export function figurePick({ fig, op, choices, clue }) {
  const moved = { w: fig.w, h: fig.h, items: [{ g: fig.items, t: op }] };
  const k = choices.findIndex((c) => sameFigure(moved, c));
  const answer = k < 0 ? 'none' : LETTERS[k];
  const short = [`Rule: ${opWords(op)}.`, clue, `Only ${answer} fits.`];
  const key = JSON.stringify(figKey(moved));
  const each = choices.map((c) => JSON.stringify(figKey(c)) === key);
  const long = choices.map((c, i) => `${LETTERS[i]}: ${each[i] ? 'every line and letter is where the rule puts it' : 'at least one line or letter is not where the rule puts it'}`);
  const hits = each.map((x, i) => (x ? LETTERS[i] : null)).filter(Boolean);
  return done(answer, '', short, long, hits.length === 1 ? hits[0] : 'none', answer);
}

export const METHODS = { simplify, errorSpot, figurePick };
