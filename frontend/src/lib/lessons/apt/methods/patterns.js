// Aptitude methods for series and codes (chapter 8, A3). nextTerm: the gaps (shortcut) against a formula for the term
// at each place (long way). codeWord: the rule read off the example and used letter by letter (shortcut) against
// writing out every letter place and working the rule on the numbers (long way).
import { show } from '../num.js';
import { encode, letterAt, placeOf, seriesRule } from '../scenes/patterns.js';

const done = (answer, unit, short, long, check, text) => ({ answer, unit, text: text ?? `${show(answer)}${unit ? ` ${unit}` : ''}`, short, long, check });
const signed = (x) => (x >= 0 ? `+${show(x)}` : show(x));

/** The next term of a number series (terms) or a letter series (letters). */
export function nextTerm({ terms, letters }) {
  const isLetters = Array.isArray(letters);
  const nums = isLetters ? letters.map(placeOf) : terms;
  const N = nums.length;
  const r = seriesRule(nums);
  const gaps = nums.slice(1).map((x, k) => x - nums[k]);
  const last = nums[N - 1];
  const short = [];
  if (isLetters) short.push(`Letter places: ${letters.map((c, k) => `${c} ${nums[k]}`).join(', ')}`);
  let long;
  let check;
  if (r.rule === 'gap') {
    short.push(`Gaps: ${gaps.map(signed).join(', ')}: the same every time`, `${show(last)} ${r.gap >= 0 ? '+' : '-'} ${show(Math.abs(r.gap))} = ${show(r.next)}`);
    check = nums[0] + r.gap * N;
    long = [`Term at place n = ${show(nums[0])} + ${show(r.gap)} x (n - 1)`, `Place ${N + 1}: ${show(nums[0])} + ${show(r.gap)} x ${N} = ${show(check)}`];
  } else if (r.rule === 'gaps2') {
    const lastGap = gaps[gaps.length - 1];
    short.push(`Gaps: ${gaps.map(signed).join(', ')}: they grow by ${show(r.step)}`, `Next gap ${show(lastGap)} + ${show(r.step)} = ${show(lastGap + r.step)}`, `${show(last)} + ${show(lastGap + r.step)} = ${show(r.next)}`);
    const [t1, t2, t3] = nums;
    const a = (t3 - 2 * t2 + t1) / 2;
    const b = t2 - t1 - 3 * a;
    const c = t1 - a - b;
    const n = N + 1;
    check = a * n * n + b * n + c;
    long = [`Fit a x n x n + b x n + c to places 1, 2, 3: a = ${show(a)}, b = ${show(b)}, c = ${show(c)}`, `Check it on every term, then place ${n}: ${show(a)} x ${n} x ${n} + ${show(b)} x ${n} + ${show(c)} = ${show(check)}`];
  } else if (r.rule === 'times') {
    short.push(`Each term is ${show(r.ratio)} times the one before`, `${show(last)} x ${show(r.ratio)} = ${show(r.next)}`);
    check = nums[0] * r.ratio ** N;
    long = [`Term at place n = ${show(nums[0])} x ${show(r.ratio)} multiplied in (n - 1) times`, `Place ${N + 1}: ${show(nums[0])} x ${show(r.ratio)} x ... (${N} times) = ${show(check)}`];
  } else {
    const nextGap = gaps[gaps.length - 1] * r.ratio;
    short.push(`Gaps: ${gaps.map(signed).join(', ')}: each gap is ${show(r.ratio)} times the one before`, `Next gap ${show(gaps[gaps.length - 1])} x ${show(r.ratio)} = ${show(nextGap)}`, `${show(last)} + ${show(nextGap)} = ${show(r.next)}`);
    const all = [...gaps, nextGap];
    check = nums[0] + all.reduce((s, x) => s + x, 0);
    long = [`Write every gap up to the next one: ${all.map(show).join(', ')}`, `First term plus all the gaps: ${show(nums[0])} + ${all.map(show).join(' + ')} = ${show(check)}`];
  }
  if (isLetters) {
    short.push(`${show(r.next)} is the letter ${letterAt(r.next)}`);
    long.push(`Count ${show(check)} places from A: ${letterAt(check)}`);
    return done(letterAt(r.next), '', short, long, letterAt(check), letterAt(r.next));
  }
  return done(r.next, '', short, long, check);
}

/** The rule an example shows: { rule, by }. */
export function ruleOf([from, to]) {
  const f = String(from).toUpperCase();
  const t = String(to).toUpperCase();
  if (/^\d+(-\d+)*$/.test(t)) return { rule: 'number', by: 0 };
  if (t === f.split('').reverse().join('') && t !== f) return { rule: 'reverse', by: 0 };
  if (f.split('').every((c, k) => placeOf(t[k]) === 27 - placeOf(c))) return { rule: 'opposite', by: 0 };
  let by = (((placeOf(t[0]) - placeOf(f[0])) % 26) + 26) % 26;
  if (by > 13) by -= 26;
  return { rule: 'shift', by };
}

/** A word in the code an example shows (example: ['TRAIN', 'USBJO']). */
export function codeWord({ example, word }) {
  const { rule, by } = ruleOf(example);
  const w = String(word).toUpperCase();
  const e = encode(w, rule, by);
  const [f, t] = example.map((x) => String(x).toUpperCase());
  const short = [];
  let long;
  let check;
  if (rule === 'shift') {
    short.push(`${f} to ${t}: ${f[0]} to ${t[0]} is ${signed(by)}, ${f[1]} to ${t[1]} is ${signed(by)}: every letter ${signed(by)}`, `${e.letters.map((l) => `${l.from} ${signed(by)} = ${l.to}`).join(', ')}`);
    const places = w.split('').map(placeOf);
    const moved = places.map((p) => { let q = p + by; while (q > 26) q -= 26; while (q < 1) q += 26; return q; });
    check = moved.map((q) => 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[q - 1]).join('');
    long = [`Letter places of ${w}: ${places.join(', ')}`, `${signed(by)} each (past 26 start again at 1): ${moved.join(', ')}`, `Back to letters: ${check.split('').join(' ')}`];
  } else if (rule === 'reverse') {
    short.push(`${f} to ${t}: the same letters back to front`, `${w} back to front: ${e.code}`);
    let out = '';
    for (let k = w.length - 1; k >= 0; k -= 1) out += w[k];
    check = out;
    long = [`Number the letters of ${w}: ${w.split('').map((c, k) => `${k + 1} ${c}`).join(', ')}`, `Write them from ${w.length} down to 1: ${out}`];
  } else if (rule === 'opposite') {
    short.push(`${f} to ${t}: each letter swaps with its opposite (A and Z, B and Y)`, `${e.letters.map((l) => `${l.from} to ${l.to}`).join(', ')}`);
    const places = w.split('').map(placeOf);
    check = places.map((p) => 'ZYXWVUTSRQPONMLKJIHGFEDCBA'[p - 1]).join('');
    long = [`Letter places of ${w}: ${places.join(', ')}`, `27 minus each place: ${places.map((p) => 27 - p).join(', ')}`, `Back to letters: ${check.split('').join(' ')}`];
  } else {
    short.push(`${f} is ${t}: each letter is its place in the alphabet`, `${e.letters.map((l) => `${l.from} = ${l.to}`).join(', ')}`);
    check = w.split('').map((c) => 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.indexOf(c) + 1).join('-');
    long = [`Count along the alphabet for each letter of ${w}`, `${check}`];
  }
  return done(e.code, '', short, long, check, e.code);
}

export const METHODS = { nextTerm, codeWord };
