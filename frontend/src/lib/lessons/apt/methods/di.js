// Aptitude methods for pie charts (chapter 9, A3): a sector's central angle from its share (1% of the pie is 3.6
// degrees) against the exact fraction of 360, and a sector's amount from its angle against the fraction of the total.
import { frac, fracText, grouped, mul, rupees, show, value } from '../num.js';

const done = (answer, unit, short, long, check, text) => ({ answer, unit, text: text ?? `${show(answer)}${unit ? ` ${unit}` : ''}`, short, long, check });
const amount = (x, unit) => (unit === '₹' ? rupees(x) : grouped(x));

/** A sector's central angle in degrees: from its share (per cent) or from its value out of the total. */
export function pieAngle({ share, value: v, total }) {
  const pct = share ?? (100 * v) / total;
  const angle = pct * 3.6;
  const short = [`1% of the pie = 360 / 100 = 3.6 degrees`, `${show(pct)} x 3.6 = ${show(angle)} degrees`];
  const f = share !== undefined ? frac(share, 100) : frac(v, total);
  const a = mul(f, frac(360, 1));
  const long = share !== undefined
    ? [`${show(share)}% is ${fracText(f)} of the pie`, `${fracText(f)} of 360 = ${show(value(a))} degrees`]
    : [`${grouped(v)} out of ${grouped(total)} = ${fracText(f)} of the pie`, `${fracText(f)} of 360 = ${show(value(a))} degrees`];
  return done(angle, 'degrees', short, long, value(a));
}

/** A sector's amount from its central angle and the pie's total. */
export function pieValue({ angle, total, unit = '' }) {
  const pct = angle / 3.6;
  const answer = (pct * total) / 100;
  const short = [`${show(angle)} / 3.6 = ${show(pct)}% of the pie`, `${show(pct)}% of ${amount(total, unit)} = ${amount(answer, unit)}`];
  const f = frac(angle, 360);
  const v = value(mul(f, frac(total, 1)));
  const long = [`${show(angle)} out of 360 = ${fracText(f)} of the pie`, `${fracText(f)} x ${amount(total, unit)} = ${amount(v, unit)}`];
  return done(answer, unit === '₹' ? '₹' : unit, short, long, v, amount(answer, unit));
}

export const METHODS = { pieAngle, pieValue };
