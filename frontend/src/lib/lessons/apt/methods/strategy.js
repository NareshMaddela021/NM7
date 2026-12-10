// Aptitude methods for test strategy (chapter 10, A3), each worked two ways:
//   backSolve       try the options in the condition (shortcut) against solving it the usual way;
//   lastDigitCheck  only the last digits multiplied, to cross out options, against the full multiplication;
//   guessValue      the marks a guess is worth from the chances, against counting a run of guesses;
//   timePlan        seconds per question from the working minutes, against minutes per question times 60.
import { show } from '../num.js';

const done = (answer, unit, short, long, check, text) => ({ answer, unit, text: text ?? `${show(answer)}${unit ? ` ${unit}` : ''}`, short, long, check });

/** A small sum with x in it ("x * 1.2", "x - (50 - x)", "(50 + 14) / 2"): + - * / and brackets only. */
export function evaluate(expr, x = 0) {
  const s = String(expr).replace(/\s+/g, '');
  let i = 0;
  const num = () => {
    if (s[i] === '(') { i += 1; const v = sum(); i += 1; return v; }
    if (s[i] === '-') { i += 1; return -num(); }
    if (s[i] === 'x') { i += 1; return x; }
    const m = /^\d+(\.\d+)?/.exec(s.slice(i));
    if (!m) throw new Error(`evaluate: cannot read ${s}`);
    i += m[0].length;
    return Number(m[0]);
  };
  const prod = () => { let v = num(); while (s[i] === '*' || s[i] === '/') { const op = s[i]; i += 1; const w = num(); v = op === '*' ? v * w : v / w; } return v; };
  function sum() { let v = prod(); while (s[i] === '+' || s[i] === '-') { const op = s[i]; i += 1; const w = prod(); v = op === '+' ? v + w : v - w; } return v; }
  const v = sum();
  if (i !== s.length) throw new Error(`evaluate: cannot read ${s}`);
  return v;
}
const says = (expr, x) => String(expr).replace(/x/g, typeof x === 'number' ? show(x) : x).replace(/\*/g, 'x');

/** The option that makes f equal the target, trying from the middle options out; the long way solves for x. */
export function backSolve({ options, f, target, solve }) {
  const mid = (options.length - 1) / 2;
  const order = options.map((o, k) => [o, k]).sort((a, b) => Math.abs(a[1] - mid) - Math.abs(b[1] - mid) || a[1] - b[1]).map(([o]) => o);
  const short = [];
  let answer = null;
  for (const o of order) {
    const got = evaluate(f, o);
    const ok = Math.abs(got - target) < 1e-9;
    short.push(`Try ${show(o)}: ${says(f, o)} = ${show(got)}${ok ? ': yes' : `, not ${show(target)}`}`);
    if (ok) { answer = o; break; }
  }
  const check = evaluate(solve);
  const long = [`Call the answer n: ${says(f, 'n')} = ${show(target)}`, `Solve for n: n = ${says(solve, 'n')} = ${show(check)}`];
  return done(answer, '', short, long, check);
}

/** a x b picked from options by the last digit only. */
export function lastDigitCheck({ a, b, options }) {
  const d = ((a % 10) * (b % 10)) % 10;
  const fit = options.filter((o) => o % 10 === d);
  const short = [`Last digits: ${a % 10} x ${b % 10} = ${(a % 10) * (b % 10)}, so the answer ends in ${d}`, fit.length === 1 ? `Only ${fit[0]} ends in ${d}` : `${fit.join(' and ')} end in ${d}: work those out`];
  const tens = b - (b % 10);
  const long = [`${a} x ${b} = ${a} x ${tens} + ${a} x ${b % 10}`, `= ${a * tens} + ${a * (b % 10)} = ${a * b}`];
  return done(fit.length === 1 ? fit[0] : null, '', short, long, a * b);
}

/** The marks a guess among the options left is worth: right `plus`, wrong `minus` taken off. */
export function guessValue({ options, crossed = 0, plus = 1, minus = 0 }) {
  const left = options - crossed;
  const worth = (plus - minus * (left - 1)) / left;
  const short = [`${left} options left: right 1 time in ${left}`, `${show(plus)} x 1/${left} - ${show(minus)} x ${left - 1}/${left} = ${show(worth)} marks`];
  const n = left * 4;
  const right = n / left;
  const wrong = n - right;
  const marks = right * plus - wrong * minus;
  const long = [`In ${n} such guesses: about ${right} right and ${wrong} wrong`, `${show(right * plus)} - ${show(wrong * minus)} = ${show(marks)} marks over ${n} guesses = ${show(marks / n)} each`];
  return done(worth, 'marks', short, long, marks / n);
}

/** Seconds per question once review time is kept back. */
export function timePlan({ minutes, questions, reserve = 0 }) {
  const work = minutes - reserve;
  const per = (work * 60) / questions;
  const short = [`Working time: ${show(minutes)} - ${show(reserve)} = ${show(work)} min = ${show(work * 60)} s`, `${show(work * 60)} / ${show(questions)} = ${show(per)} s a question`];
  const m = work / questions;
  const long = [`Minutes a question: ${show(work)} / ${show(questions)} = ${show(m)}`, `${show(m)} x 60 = ${show(m * 60)} s`];
  return done(per, 's', short, long, m * 60);
}

export const METHODS = { backSolve, lastDigitCheck, guessValue, timePlan };
