// Aptitude course (PR APT-L), lesson 3.2 Quadratic equations, bank style: the exact maths behind its step-through scene,
// its practice questions and its checks. An equation is [a, b, c] for a·v² + b·v + c = 0 (a = 0: the linear b·v + c = 0,
// like "y = √81", which is y - 9 = 0). Roots are exact fractions [n, d] (lib/lessons/apt/num.js), so 1/2 and 0.5 are the
// same root and no rounding ever decides a comparison. The bank-style answer compares every root of x with every root
// of y (backend tests/test_aptitudecourse.py solves them again in Python). Plain module (explicit .js imports) so node
// scripts and the tests can import it.
import { frac, fracText, value } from '../lessons/apt/num.js';

/** The five answers of a bank-style comparison, in the order IBPS and SBI papers print them. */
export const RELATIONS = ['x > y', 'x < y', 'x ≥ y', 'x ≤ y', 'x = y or the relation cannot be established'];

const isqrt = (n) => { if (n < 0) return null; const r = Math.round(Math.sqrt(n)); return r * r === n ? r : null; };

/** The distinct real roots of [a, b, c], smallest first, as fractions; null when they are not rational (a bank
 *  question never has such roots) or the equation has none. */
export function rootsOf([a, b, c]) {
  if (![a, b, c].every(Number.isInteger)) return null;
  if (a === 0) return b === 0 ? null : [frac(-c, b)];
  const s = isqrt(b * b - 4 * a * c);
  if (s === null) return null;
  const r = [frac(-b - s, 2 * a), frac(-b + s, 2 * a)].sort((p, q) => value(p) - value(q));
  return value(r[0]) === value(r[1]) ? [r[0]] : r;
}

const cmp = (p, q) => Math.sign(p[0] * q[1] - q[0] * p[1]); // exact: denominators are positive

/** The bank-style answer for the roots of x and of y: an index into RELATIONS. */
export function relationOf(xs, ys) {
  const signs = xs.flatMap((x) => ys.map((y) => cmp(x, y)));
  if (signs.every((s) => s === 0)) return 4; // x = y
  if (signs.every((s) => s > 0)) return 0;
  if (signs.every((s) => s < 0)) return 1;
  if (signs.every((s) => s >= 0)) return 2;
  if (signs.every((s) => s <= 0)) return 3;
  return 4; // some pairs one way, some the other
}

/** Signs of the roots read from the signs of b and c (a > 0), without solving: 'negative' (b, c both +), 'positive'
 *  (b -, c +), 'mixed' (c -), or null when this rule says nothing (a zero b or c, a linear equation). */
export function signRule([a, b, c]) {
  if (a <= 0 || b === 0 || c === 0) return null;
  if (c < 0) return 'mixed';
  return b > 0 ? 'negative' : 'positive';
}

/** "2x² - 7x + 3 = 0" (1 and 0 left out, minus as a plain hyphen). */
export function equationText([a, b, c], v = 'x') {
  const parts = [];
  const term = (k, t) => {
    if (!k) return;
    const mag = Math.abs(k) === 1 && t ? '' : String(Math.abs(k));
    const sign = k < 0 ? '-' : '+';
    parts.push(parts.length ? `${sign} ${mag}${t}` : `${k < 0 ? '-' : ''}${mag}${t}`);
  };
  term(a, `${v}²`);
  term(b, v);
  term(c, '');
  return `${parts.join(' ') || '0'} = 0`;
}

/** Roots as students write them: "3 or 4", "1/2 or 3", "5". */
export const rootsText = (rs) => (rs || []).map(fracText).join(' or ');

/** A value a coefficient may hold: a number, or a linear form in named values ({ c: 1, p: -1 } is 1 - p). */
export function valueOf(form, vars = {}) {
  if (typeof form === 'number') return form;
  return Object.entries(form || {}).reduce((s, [k, n]) => s + n * (k === 'c' ? 1 : vars[k]), 0);
}

/** The named values a question works out first: { p: { hcf: [42, 56] } }, { q: { linear: [[4, -9], [1, 15]] } }
 *  (4q - 9 = q + 15). Only what chapters 1 and 2 and lesson 3.1 teach. */
export function paramsOf(params = {}) {
  const g = (a, b) => { let x = Math.abs(a); let y = Math.abs(b); while (y) [x, y] = [y, x % y]; return x; };
  const out = {};
  for (const [k, spec] of Object.entries(params)) {
    if (spec.hcf) out[k] = spec.hcf.reduce(g);
    else if (spec.lcm) out[k] = spec.lcm.reduce((m, x) => (m * x) / g(m, x));
    else if (spec.linear) { const [[a1, b1], [a2, b2]] = spec.linear; out[k] = (b2 - b1) / (a1 - a2); }
    else if (spec.square) out[k] = spec.square * spec.square;
    else throw new Error(`unknown value ${k}`);
  }
  return out;
}

/** What a question's `solve` asks for, worked out: { answer (an option index, or a number), xs, ys, vars }. Kinds:
 *  compare (the bank-style answer for x and y), sum (the sum of the roots of x), coefficient (the value of a letter in
 *  the equation that makes `root` a root: { eq: [a, { k: -1 }, c], root, find: 'k' }). */
export function solveQuestion(spec) {
  const vars = paramsOf(spec.params);
  const eq = (e) => e.map((f) => valueOf(f, vars));
  if (spec.kind === 'compare') {
    const xs = rootsOf(eq(spec.x));
    const ys = rootsOf(eq(spec.y));
    if (!xs || !ys) throw new Error('the roots are not rational');
    return { answer: relationOf(xs, ys), xs, ys, vars, x: eq(spec.x), y: eq(spec.y) };
  }
  if (spec.kind === 'sum') {
    const xs = rootsOf(eq(spec.x));
    if (!xs) throw new Error('the roots are not rational');
    const all = xs.length === 1 ? [xs[0], xs[0]] : xs;
    return { answer: value(all.reduce((s, r) => frac(s[0] * r[1] + r[0] * s[1], s[1] * r[1]), [0, 1])), xs, vars };
  }
  if (spec.kind === 'coefficient') {
    const at = (k) => { const [a, b, c] = spec.eq.map((f) => valueOf(f, { ...vars, [spec.find]: k })); return a * spec.root ** 2 + b * spec.root + c; };
    const f0 = at(0);
    const slope = at(1) - f0;
    if (!slope) throw new Error('the letter does not change the equation');
    const k = -f0 / slope;
    const xs = rootsOf(spec.eq.map((f) => valueOf(f, { ...vars, [spec.find]: k })));
    return { answer: k, xs, vars: { ...vars, [spec.find]: k } };
  }
  throw new Error(`unknown kind ${spec.kind}`);
}

/** Every equation a question shows, normalised so the same equation written another way (times 2, or sides swapped)
 *  matches: [[a, b, c] divided by their HCF, first non-zero positive]. */
export function normalEquation([a, b, c]) {
  const g = [a, b, c].reduce((m, x) => { let p = Math.abs(m); let q = Math.abs(x); while (q) [p, q] = [q, p % q]; return p; }, 0) || 1;
  const s = (a || b || c) < 0 ? -1 : 1;
  return [a, b, c].map((x) => (s * x) / g + 0);
}

/** An equation as written ("x² - 5x + 6 = 0", "x² = 81", "y = √81", "2x² + 5x = 12"): [a, b, c] in the letter v, or
 *  null when it is not a quadratic or linear equation in one letter. Square roots must be of perfect squares. */
export function parseEquation(text, v) {
  const s = String(text).replace(/^\s*(I|II)\.\s*/, '').replace(/\s+/g, '');
  const sides = s.split('=');
  if (sides.length !== 2) return null;
  const side = (t) => {
    const out = [0, 0, 0];
    if (!t) return null;
    const terms = t.replace(/-/g, '+-').split('+').filter(Boolean);
    for (const term of terms) {
      let m = new RegExp(`^(-?)(\\d*)${v}²$`).exec(term);
      if (m) { out[0] += (m[1] ? -1 : 1) * (m[2] ? Number(m[2]) : 1); continue; }
      m = new RegExp(`^(-?)(\\d*)${v}$`).exec(term);
      if (m) { out[1] += (m[1] ? -1 : 1) * (m[2] ? Number(m[2]) : 1); continue; }
      m = /^(-?)√(\d+)$/.exec(term);
      if (m) { const r = isqrt(Number(m[2])); if (r === null) return null; out[2] += (m[1] ? -1 : 1) * r; continue; }
      m = /^(-?\d+)$/.exec(term);
      if (m) { out[2] += Number(m[1]); continue; }
      return null;
    }
    return out;
  };
  const l = side(sides[0]);
  const r = side(sides[1]);
  if (!l || !r) return null;
  return [l[0] - r[0], l[1] - r[1], l[2] - r[2]];
}

/** Every equation a question's solve spec uses, with its numbers worked out ([a, b, c] each): the ones a student
 *  solves (cheatSheetLeak.js compares them with the cheat sheet's examples). */
export function questionEquations(spec) {
  const vars = paramsOf(spec.params);
  const eq = (e) => e.map((f) => valueOf(f, vars));
  if (spec.kind === 'compare') return [eq(spec.x), eq(spec.y)];
  if (spec.kind === 'sum') return [eq(spec.x)];
  if (spec.kind === 'coefficient') { const { vars: v } = solveQuestion(spec); return [spec.eq.map((f) => valueOf(f, v))]; }
  return [];
}

const EQ_TEXT = [/-?\d*([a-z])²(?:\s*[+-]\s*\d*\1(?![a-z²]))?(?:\s*[+-]\s*\d+(?![a-z²\d]))?\s*=\s*-?(?:\d+|√\d+)/g, /\b([a-z])\s*=\s*√\d+/g];
/** The equations written in some text ("x² - 8x + 15 = 0", "x² = 49", "y = √49"), as [a, b, c]. */
export function equationsIn(text) {
  const out = [];
  for (const re of EQ_TEXT) {
    for (const m of String(text || '').matchAll(re)) {
      const e = parseEquation(m[0], m[1]);
      if (e) out.push(e);
    }
  }
  return out;
}
