// Aptitude methods for Time and work (chapter 4): people working together. Shortcut: the total work is the LCM of the
// days in units, each person's units a day, together add them. Long way: each person's share of the job per day as a
// fraction, added (exact fractions, so the two answers are compared exactly).
import { add, div, frac, fracText, lcmAll, show, value } from '../num.js';

/** Days for people working together: days = [6, 3], names = ['Ravi', 'Asha']. */
export function workTogether({ days, names = [] }) {
  const total = lcmAll(days);
  const rates = days.map((d) => total / d);
  const perDay = rates.reduce((s, r) => s + r, 0);
  const answer = total / perDay;
  const who = (k) => names[k] || String.fromCharCode(65 + k);
  const short = [
    `LCM(${days.join(', ')}) = ${total} units of work`,
    days.map((d, k) => `${who(k)} ${total} / ${d} = ${rates[k]} a day`).join(', '),
    `Together ${rates.join(' + ')} = ${perDay} a day: ${total} / ${perDay} = ${show(answer)} days`,
  ];
  const parts = days.map((d) => frac(1, d));
  const sum = parts.reduce((s, f) => add(s, f), frac(0, 1));
  const t = div(frac(1, 1), sum);
  const long = [
    `Each day: ${parts.map(fracText).join(' + ')} = ${fracText(sum)} of the job`,
    `Whole job: 1 / (${fracText(sum)}) = ${fracText(t)} days`,
  ];
  return { answer, unit: 'days', text: `${show(answer)} days`, short, long, check: value(t) };
}

export const METHODS = { workTogether };
