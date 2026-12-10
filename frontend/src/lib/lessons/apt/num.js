// nm7 Courses, Aptitude visually: small exact number helpers shared by the scenes and the methods (lib/lessons/apt).
// Fractions are kept exact as [numerator, denominator] so a shortcut and the long way can be compared without rounding
// errors; numbers are shown the way students write them (6, 4.5, 12.5, never 4.500000001).
// Plain module (explicit .js imports) so node scripts can import it too.

export const gcd = (a, b) => {
  let x = Math.abs(Math.round(a));
  let y = Math.abs(Math.round(b));
  while (y) [x, y] = [y, x % y];
  return x || 1;
};
export const lcm = (a, b) => Math.abs(Math.round(a) * Math.round(b)) / gcd(a, b);
export const lcmAll = (list) => list.reduce((m, x) => lcm(m, x), 1);
export const hcfAll = (list) => list.reduce((g, x) => gcd(g, x), list[0] || 1);

/** An exact fraction [n, d], reduced, with a positive denominator. */
export function frac(n, d = 1) {
  if (!d) throw new Error('frac: zero denominator');
  if (!Number.isInteger(n) || !Number.isInteger(d)) {
    // a decimal like 0.125: scale it to whole numbers first
    const k = 10 ** Math.max(places(n), places(d));
    return frac(Math.round(n * k), Math.round(d * k));
  }
  const g = gcd(n, d) * (d < 0 ? -1 : 1);
  return [n / g, d / g];
}
const places = (x) => (String(x).split('.')[1] || '').length;
export const add = (a, b) => frac(a[0] * b[1] + b[0] * a[1], a[1] * b[1]);
export const sub = (a, b) => frac(a[0] * b[1] - b[0] * a[1], a[1] * b[1]);
export const mul = (a, b) => frac(a[0] * b[0], a[1] * b[1]);
export const div = (a, b) => frac(a[0] * b[1], a[1] * b[0]);
export const value = (f) => f[0] / f[1];
/** "3/8", or "2" when the denominator is 1. */
export const fracText = (f) => (f[1] === 1 ? String(f[0]) : `${f[0]}/${f[1]}`);

/** A number as people write it: at most 4 decimal places, no trailing zeros (6, 4.5, 0.125, 33.3333). */
export function show(x) {
  if (typeof x !== 'number' || !Number.isFinite(x)) return String(x);
  const r = Math.round(x * 10000) / 10000;
  return String(Object.is(r, -0) ? 0 : r);
}
/** Indian digit grouping for money and big numbers: 125000 -> "1,25,000". */
export const grouped = (x) => (Number.isInteger(x) ? x.toLocaleString('en-IN') : show(x));
export const rupees = (x) => `₹${grouped(Math.round(x * 100) / 100)}`;

/** Two numbers are the same answer (exact for fractions, 1e-6 for decimals). */
export const same = (a, b) => typeof a === 'number' && typeof b === 'number' && Math.abs(a - b) < 1e-6;

/** Every whole-number factor of n, smallest first. */
export function factors(n) {
  const out = [];
  for (let k = 1; k <= n; k += 1) if (n % k === 0) out.push(k);
  return out;
}
/** Prime factors of n with repeats: 12 -> [2, 2, 3]. */
export function primeFactors(n) {
  const out = [];
  let x = n;
  for (let p = 2; p * p <= x; p += 1) while (x % p === 0) { out.push(p); x /= p; }
  if (x > 1) out.push(x);
  return out;
}
export const digitSum = (n) => String(Math.abs(n)).split('').reduce((s, c) => s + Number(c), 0);
