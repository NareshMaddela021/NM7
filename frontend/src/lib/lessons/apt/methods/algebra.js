// Aptitude methods for Algebra (the long-format course's chapter 3, PR APT-L), worked two ways (compared in
// aptLessons.test.js):
//   quadCompare  the bank-style answer for two quadratic equations. Short: the signs of b and c settle it when every x
//                and every y have opposite signs; otherwise split the middle term (two numbers that multiply to a x c
//                and add to b). Long: the quadratic formula for each root, then every pair.
import { RELATIONS, equationText, relationOf, rootsOf, rootsText, signRule } from '../../../aptitudecourse/quad.js';
import { frac } from '../num.js';

/** The roots by splitting the middle term: m and n with m x n = a x c and m + n = b give -m/a and -n/a. */
function splitRoots([a, b, c]) {
  const ac = a * c;
  for (let m = -Math.abs(ac) - Math.abs(b); m <= Math.abs(ac) + Math.abs(b); m += 1) {
    const n = b - m;
    if (m * n === ac && m <= n) {
      const r = [frac(-n, a), frac(-m, a)].sort((p, q) => p[0] / p[1] - q[0] / q[1]);
      return { m, n, roots: r[0][0] * r[1][1] === r[1][0] * r[0][1] ? [r[0]] : r };
    }
  }
  return null;
}

const SIGNS = { negative: 'both negative', positive: 'both positive', mixed: 'one positive, one negative' };

export function quadCompare({ x, y }) {
  const sx = signRule(x);
  const sy = signRule(y);
  const short = [`I: ${equationText(x, 'x')}, signs say ${SIGNS[sx] || 'solve it'}`, `II: ${equationText(y, 'y')}, signs say ${SIGNS[sy] || 'solve it'}`];
  let answer;
  if (sx === 'negative' && sy === 'positive') { answer = RELATIONS[1]; short.push('Every x is negative, every y positive'); }
  else if (sx === 'positive' && sy === 'negative') { answer = RELATIONS[0]; short.push('Every x is positive, every y negative'); }
  else {
    const px = splitRoots(x);
    const py = splitRoots(y);
    answer = RELATIONS[relationOf(px.roots, py.roots)];
    short.push(`Split: ${px.m} and ${px.n} give x = ${rootsText(px.roots)}`, `Split: ${py.m} and ${py.n} give y = ${rootsText(py.roots)}`);
  }
  const xs = rootsOf(x);
  const ys = rootsOf(y);
  const check = RELATIONS[relationOf(xs, ys)];
  const long = [`x = (-b ± √(b² - 4ac)) / 2a = ${rootsText(xs)}`, `y = ${rootsText(ys)} the same way`, `Every pair compared: ${check}`];
  return { answer, unit: '', text: answer, short: [...short, `So ${answer}`], long, check };
}

export const METHODS = { quadCompare };
