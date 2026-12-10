// Aptitude methods for Counting and chance (chapter 7). Each works a question two ways (shortcut lines and a separately
// worked long way), compared in aptLessons.test.js. Chance uses the count scene's own list of outcomes, so the dice,
// cards and coins are counted, never typed in.
import { frac, fracText, show, sub, value } from '../num.js';
import { SCENES } from '../scenes/count.js';

const done = (answer, unit, short, long, check, text) => ({ answer, unit, text: text || `${show(answer)}${unit ? ` ${unit}` : ''}`, short, long, check });
const fact = (n) => (n <= 1 ? 1 : n * fact(n - 1));
const downFrom = (n, r) => Array.from({ length: r }, (_, k) => n - k);
const timesText = (list) => list.join(' x ');

/** The counting principle: one choice from each list, every pair goes, so multiply. choices = [4, 3, 2]. */
export function countWays({ choices, names = [] }) {
  const answer = choices.reduce((p, c) => p * c, 1);
  const short = [`One from each: ${timesText(choices)} = ${answer} ways`];
  // the long way: for each first choice, count what can follow, and add
  const rest = choices.slice(1).reduce((p, c) => p * c, 1);
  const first = names[0] || 'first choice';
  const long = [
    `For each ${first} there are ${choices.length > 1 ? `${timesText(choices.slice(1))} = ` : ''}${rest} ways to go on`,
    `${Array(choices[0]).fill(rest).join(' + ')} = ${choices[0] * rest}`,
  ];
  return done(answer, 'ways', short, long, Array(choices[0]).fill(rest).reduce((s, x) => s + x, 0));
}

/** Arrangements where order matters, no repeats: r places from n (nPr). */
export function permutations({ n, r }) {
  const terms = downFrom(n, r);
  const answer = terms.reduce((p, x) => p * x, 1);
  const short = [`Place 1: ${n} choices, then one fewer each place`, `${timesText(terms)} = ${answer}`];
  const long = r === n
    ? [`${n}! = ${timesText(downFrom(n, n))} = ${fact(n)}`]
    : [`nPr = n! / (n - r)! = ${n}! / ${n - r}!`, `${fact(n)} / ${fact(n - r)} = ${fact(n) / fact(n - r)}`];
  return done(answer, 'ways', short, long, fact(n) / fact(n - r));
}

/** Groups where order does not matter: r from n (nCr). */
export function combinations({ n, r }) {
  const top = downFrom(n, r);
  const bottom = downFrom(r, r);
  const orders = top.reduce((p, x) => p * x, 1);
  const answer = orders / fact(r);
  const short = [`In order: ${timesText(top)} = ${orders}`, `Each group shows up ${timesText(bottom)} = ${fact(r)} times: ${orders} / ${fact(r)} = ${answer}`];
  const long = [`nCr = n! / (r! x (n - r)!) = ${n}! / (${r}! x ${n - r}!)`, `${fact(n)} / (${fact(r)} x ${fact(n - r)}) = ${fact(n) / (fact(r) * fact(n - r))}`];
  return done(answer, 'ways', short, long, fact(n) / (fact(r) * fact(n - r)));
}

/** Chance from a count scene view (dice, cards or coins with a rule): wanted / all (shortcut) against
 *  1 - chance of not (long way). */
export function chance({ view, what = 'wanted' }) {
  const d = SCENES.count.compute({ kind: 'count', ...view });
  const total = d.all.length;
  const fav = d.fav;
  const p = frac(fav, total);
  const short = [`All outcomes: ${total}; ${what}: ${fav}`, `${fav} / ${total} = ${fracText(p)}`];
  const not = frac(total - fav, total);
  const long = [`Not ${what}: ${total - fav} of ${total} = ${fracText(not)}`, `1 - ${fracText(not)} = ${fracText(sub(frac(1, 1), not))}`];
  return done(value(p), '', short, long, value(sub(frac(1, 1), not)), fracText(p));
}

export const METHODS = { countWays, permutations, combinations, chance };
