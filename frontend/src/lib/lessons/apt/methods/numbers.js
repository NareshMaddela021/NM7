// Aptitude methods for Number basics and Number system (chapters 0 and 1). A method works one kind of question two
// ways from its arguments: the shortcut (short: the lines shown in the Shortcut panel and after a right Try it) and the
// long way, worked out separately (long, and its result in `check`). aptLessons.test.js asserts both give the same
// answer for every step and Try it that uses a method, so the panel can never show two different answers.
import { add, digitSum, frac, fracText, gcd, lcm, primeFactors, show, value } from '../num.js';

const done = (answer, unit, short, long, check, text) => ({ answer, unit, text: text || `${show(answer)}${unit ? ` ${unit}` : ''}`, short, long, check });

/** A fraction of a whole: 3/8 of 40. */
export function fractionOf({ num, den, whole, unit = '' }) {
  const one = whole / den;
  const short = [`One part: ${show(whole)} / ${den} = ${show(one)}`, `${num} parts: ${num} x ${show(one)} = ${show(one * num)}`];
  const total = (whole * num) / den;
  const long = [`${num} x ${show(whole)} = ${show(num * whole)}`, `${show(num * whole)} / ${den} = ${show(total)}`];
  return done(one * num, unit, short, long, total);
}

/** Two fractions compared by making the bottoms the same: which is bigger, a/b or c/d? Answer: the bigger one's value. */
export function compareFractions({ a, b }) {
  const [an, ad] = a;
  const [bn, bd] = b;
  const common = lcm(ad, bd);
  const x = an * (common / ad);
  const y = bn * (common / bd);
  const big = x >= y ? a : b;
  const short = [`Make both out of ${common} parts`, `${an}/${ad} = ${x}/${common}, ${bn}/${bd} = ${y}/${common}`, `${x >= y ? `${an}/${ad}` : `${bn}/${bd}`} is bigger`];
  const long = [`${an} / ${ad} = ${show(an / ad)}`, `${bn} / ${bd} = ${show(bn / bd)}`];
  return done(big[0] / big[1], '', short, long, Math.max(an / ad, bn / bd), `${big[0]}/${big[1]}`);
}

/** A decimal as a fraction in its simplest form: 0.375 = 3/8. */
export function decimalToFraction({ decimal }) {
  const digits = (String(decimal).split('.')[1] || '');
  const top = Math.round(decimal * 10 ** digits.length);
  const bottom = 10 ** digits.length;
  const g = gcd(top, bottom);
  const short = [`${decimal} = ${top}/${bottom}`, `Divide top and bottom by ${g}: ${top / g}/${bottom / g}`];
  let sum = frac(0, 1);
  const parts = [];
  digits.split('').forEach((d, k) => {
    if (d === '0') return;
    sum = add(sum, frac(Number(d), 10 ** (k + 1)));
    parts.push(`${d}/${10 ** (k + 1)}`);
  });
  const whole = Math.floor(decimal);
  if (whole) sum = add(sum, frac(whole, 1));
  const long = [`Place by place: ${whole ? `${whole} + ` : ''}${parts.join(' + ')}`, `= ${fracText(sum)}`];
  return done(top / bottom, '', short, long, value(sum), fracText(frac(top, bottom)));
}

/** A part of a whole as a percent: 9 out of 20 = 45%. */
export function percentOfWhole({ part, whole }) {
  const k = 100 / whole;
  const short = Number.isInteger(k)
    ? [`${whole} x ${k} = 100, so make it out of 100`, `${part} x ${k} = ${show(part * k)}, so ${show(part * k)}%`]
    : [`Out of 100: ${part} x 100 / ${whole}`, `= ${show((part * 100) / whole)}%`];
  const d = part / whole;
  const long = [`${part} / ${whole} = ${show(d)}`, `${show(d)} x 100 = ${show(d * 100)}%`];
  return done((part * 100) / whole, '%', short, long, d * 100, `${show((part * 100) / whole)}%`);
}

/** Quick multiplication: x11, two numbers ending in 5 with the same first digit, numbers just under 100, or a split. */
export function multiplyTrick({ a, b, trick }) {
  const product = a * b;
  let short;
  if (trick === 'x11') {
    const s = String(a);
    const mid = Number(s[0]) + Number(s[1]);
    short = [`Write ${s[0]} and ${s[1]} with a gap: ${s[0]} _ ${s[1]}`, `In the gap put ${s[0]} + ${s[1]} = ${mid}${mid > 9 ? ` (write ${mid % 10}, carry 1)` : ''}`, `${product}`];
  } else if (trick === 'end5') {
    const t = Math.floor(a / 10);
    short = [`First digit ${t} x next number ${t + 1} = ${t * (t + 1)}`, `Write 25 after it: ${t * (t + 1)}25`];
  } else if (trick === 'near100') {
    const da = 100 - a;
    const db = 100 - b;
    short = [`${a} is ${da} under 100, ${b} is ${db} under 100`, `${a} - ${db} = ${a - db}`, `${da} x ${db} = ${String(da * db).padStart(2, '0')}`, `Put them side by side: ${a - db}${String(da * db).padStart(2, '0')}`];
  } else {
    const t = Math.floor(a / 10) * 10;
    short = [`Split ${a} into ${t} + ${a - t}`, `${t} x ${b} = ${t * b}, ${a - t} x ${b} = ${(a - t) * b}`, `${t * b} + ${(a - t) * b} = ${product}`];
  }
  // the long way: column multiplication, digit by digit of b
  const rows = String(b).split('').reverse().map((d, k) => a * Number(d) * 10 ** k);
  const long = [...rows.map((r, k) => `${a} x ${String(b).split('').reverse()[k]}${'0'.repeat(k)} = ${r}`), `Add: ${rows.join(' + ')} = ${rows.reduce((s, r) => s + r, 0)}`];
  return done(product, '', short, long, rows.reduce((s, r) => s + r, 0));
}

const ROOT_ENDS = { 0: [0], 1: [1, 9], 4: [2, 8], 5: [5], 6: [4, 6], 9: [3, 7] };
/** The square root of a perfect square from its last digit and the squares of tens around it. */
export function squareRoot({ n }) {
  const last = n % 10;
  const tens = Math.floor(Math.sqrt(n / 100));
  const ends = ROOT_ENDS[last] || [];
  const mid = (tens * 10 + 5) ** 2;
  const pick = ends.length === 1 ? ends[0] : n < mid ? ends[0] : ends[1];
  const root = tens * 10 + pick;
  const short = [`Ends in ${last}, so the root ends in ${ends.join(' or ')}`, `${tens * 10} x ${tens * 10} = ${(tens * 10) ** 2} and ${tens * 10 + 10} x ${tens * 10 + 10} = ${(tens * 10 + 10) ** 2}: the root is in the ${tens * 10}s`, ...(ends.length > 1 ? [`${tens}5 x ${tens}5 = ${mid}; ${n} is ${n < mid ? 'below' : 'above'} it, so ${root}`] : [`So ${root}`])];
  // the long way: square the numbers from the tens up until one gives n
  const tries = [];
  let k = tens * 10;
  while (k * k < n) { tries.push(`${k} x ${k} = ${k * k}`); k += 1; }
  const long = [...tries.slice(-3), `${k} x ${k} = ${k * k}`];
  return done(root, '', short, long, k * k === n ? k : NaN);
}

/** Can n be split into groups of `by` with nothing left over? Digit sum for 3 and 9, last digits for 2, 4, 5, 8, 10. */
export function divisibleBy({ n, by }) {
  const s = String(n);
  let short;
  let ok;
  if (by === 3 || by === 9) { const d = digitSum(n); ok = d % by === 0; short = [`Digit sum: ${s.split('').join(' + ')} = ${d}`, `${d} ${ok ? 'splits' : 'does not split'} into ${by}s, so ${ok ? 'yes' : 'no'}`]; }
  else if (by === 4) { const t = n % 100; ok = t % 4 === 0; short = [`Last two digits: ${String(t).padStart(2, '0')}`, `${t} ${ok ? 'splits' : 'does not split'} into 4s, so ${ok ? 'yes' : 'no'}`]; }
  else if (by === 8) { const t = n % 1000; ok = t % 8 === 0; short = [`Last three digits: ${String(t).padStart(3, '0')}`, `${t} ${ok ? 'splits' : 'does not split'} into 8s, so ${ok ? 'yes' : 'no'}`]; }
  else if (by === 6) { const d = digitSum(n); ok = n % 2 === 0 && d % 3 === 0; short = [`Even? ${n % 2 === 0 ? 'yes' : 'no'}`, `Digit sum ${d} splits into 3s? ${d % 3 === 0 ? 'yes' : 'no'}`, `Both yes is needed: ${ok ? 'yes' : 'no'}`]; }
  else if (by === 11) { const digits = s.split('').map(Number); const alt = digits.reduce((t, x, k) => t + (k % 2 === 0 ? x : -x), 0); ok = alt % 11 === 0; short = [`Add and take away in turn: ${digits.map((x, k) => (k ? `${k % 2 ? '-' : '+'} ${x}` : `${x}`)).join(' ')} = ${alt}`, `${alt} ${ok ? 'is 0 or splits into 11s' : 'does not split into 11s'}, so ${ok ? 'yes' : 'no'}`]; }
  else { const last = n % 10; ok = n % by === 0; short = [`Last digit: ${last}`, `${ok ? 'yes' : 'no'}`]; }
  const q = Math.floor(n / by);
  const left = n - q * by;
  const long = [`${n} / ${by} = ${q}${left ? `, with ${left} left over` : ' exactly'}`];
  return done(ok ? 1 : 0, '', short, long, left === 0 ? 1 : 0, ok ? 'yes' : 'no');
}

/** HCF or LCM of two numbers: prime factors (shortcut) against listing (long way). */
export function hcfLcm({ a, b, want }) {
  const pa = primeFactors(a);
  const pb = primeFactors(b);
  const primes = [...new Set([...pa, ...pb])].sort((x, y) => x - y);
  const cnt = (list, p) => list.filter((x) => x === p).length;
  const pick = want === 'lcm' ? Math.max : Math.min;
  const parts = primes.flatMap((p) => Array(pick(cnt(pa, p), cnt(pb, p))).fill(p));
  const answer = parts.reduce((s, x) => s * x, 1);
  const short = [`${a} = ${pa.join(' x ')}, ${b} = ${pb.join(' x ')}`, `${want === 'lcm' ? 'Every prime, the most times it shows' : 'Only shared primes, the fewest times'}: ${parts.join(' x ') || '1'} = ${answer}`];
  let long;
  let check;
  if (want === 'lcm') {
    const big = Math.max(a, b);
    const small = Math.min(a, b);
    let m = big;
    const tried = [big];
    while (m % small) { m += big; tried.push(m); }
    long = [`Count in ${big}s: ${tried.join(', ')}`, `${m} is the first that ${small} also splits into`];
    check = m;
  } else {
    let g = Math.min(a, b);
    while (a % g || b % g) g -= 1;
    long = [`Try from ${Math.min(a, b)} down: the first number that splits both ${a} and ${b} is ${g}`];
    check = g;
  }
  return done(answer, '', short, long, check);
}

/** The remainder of a sum or a product: work with the remainders only. */
export function remainderOf({ terms, by, op = 'sum' }) {
  const rs = terms.map((t) => t % by);
  const combined = op === 'sum' ? rs.reduce((s, r) => s + r, 0) : rs.reduce((p, r) => p * r, 1);
  const answer = combined % by;
  const sign = op === 'sum' ? ' + ' : ' x ';
  const short = [`Remainders by ${by}: ${terms.map((t, k) => `${t} gives ${rs[k]}`).join(', ')}`, `${rs.join(sign)} = ${combined}`, `${combined} by ${by} leaves ${answer}`];
  const full = op === 'sum' ? terms.reduce((s, t) => s + t, 0) : terms.reduce((p, t) => p * t, 1);
  const q = Math.floor(full / by);
  const long = [`${terms.join(sign)} = ${full}`, `${full} = ${by} x ${q} + ${full - q * by}`];
  return done(answer, '', short, long, full - q * by);
}

/** The unit digit of base to a power, from the cycle of last digits. */
export function unitDigit({ base, power }) {
  const cyc = [];
  let d = base % 10;
  while (!cyc.includes(d)) { cyc.push(d); d = (d * base) % 10; }
  const at = (power - 1) % cyc.length;
  const short = [`Last digits of ${base}, ${base} x ${base}, ...: ${cyc.join(', ')}, then it repeats`, `Cycle of ${cyc.length}: ${power} leaves ${((power - 1) % cyc.length) + 1 === cyc.length ? `0 (use the last place)` : `${power % cyc.length}`} when split into ${cyc.length}s`, `Place ${at + 1} of the cycle: ${cyc[at]}`];
  let last = 1;
  for (let k = 0; k < power; k += 1) last = (last * base) % 10;
  const long = [`Multiply ${power} times, keeping only the last digit each time`, `The last digit ends as ${last}`];
  return done(cyc[at], '', short, long, last);
}

export const METHODS = { fractionOf, compareFractions, decimalToFraction, percentOfWhole, multiplyTrick, squareRoot, divisibleBy, hcfLcm, remainderOf, unitDigit };
