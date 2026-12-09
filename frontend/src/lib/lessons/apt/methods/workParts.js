// Aptitude methods for the rest of Time and work (chapter 4): someone leaves part way, pipes and a leak, and pay shared
// by work done. Shortcut: the total work is the LCM of the days (or hours) in units, so every rate is a whole number.
// Long way: each one's share of the job in one day as an exact fraction (lib/lessons/apt/num.js), worked separately, so
// aptLessons.test.js can check that both ways give the same answer.
import { add, div, frac, fracText, lcmAll, mul, rupees, show, sub, value } from '../num.js';

const nameOf = (names, k) => names[k] || String.fromCharCode(65 + k);
const sumF = (list) => list.reduce((s, f) => add(s, f), frac(0, 1));

/** Two people start together; one leaves after `after` days. How many more days does the other need?
 *  days = [10, 15], leaves = 0 (the index of the one who leaves), after = 4. */
export function workLeaves({ days, names = [], leaves = 0, after }) {
  const stays = leaves === 0 ? 1 : 0;
  const total = lcmAll(days);
  const rates = days.map((d) => total / d);
  const perDay = rates[0] + rates[1];
  const doneTogether = perDay * after;
  const left = total - doneTogether;
  const answer = left / rates[stays];
  const short = [
    `LCM(${days.join(', ')}) = ${total} units: ${days.map((d, k) => `${nameOf(names, k)} ${rates[k]} a day`).join(', ')}`,
    `${after} days together: ${after} x ${perDay} = ${doneTogether} units done, ${left} left`,
    `${nameOf(names, stays)} alone: ${left} / ${rates[stays]} = ${show(answer)} more days`,
  ];
  const both = add(frac(1, days[0]), frac(1, days[1]));
  const done = mul(frac(after, 1), both);
  const rest = sub(frac(1, 1), done);
  const more = div(rest, frac(1, days[stays]));
  const long = [
    `Each day together: 1/${days[0]} + 1/${days[1]} = ${fracText(both)} of the job`,
    `In ${after} days: ${after} x ${fracText(both)} = ${fracText(done)}, so ${fracText(rest)} is left`,
    `${nameOf(names, stays)} does 1/${days[stays]} a day: (${fracText(rest)}) / (1/${days[stays]}) = ${fracText(more)} days`,
  ];
  return { answer, unit: 'days', text: `${show(answer)} more days`, short, long, check: value(more) };
}

/** Pipes that fill and pipes (or a leak) that empty, all open together: hours to fill the empty tank.
 *  hours = [6, 12, 8], out = [false, false, true]. */
export function pipesNet({ hours, out = [], names = [] }) {
  const cap = lcmAll(hours);
  const rates = hours.map((h, k) => (out[k] ? -1 : 1) * (cap / h));
  const net = rates.reduce((s, r) => s + r, 0);
  const answer = cap / net;
  const signed = rates.map((r, k) => (k === 0 ? `${r}` : r < 0 ? `- ${-r}` : `+ ${r}`)).join(' ');
  const short = [
    `Tank = LCM(${hours.join(', ')}) = ${cap} units`,
    hours.map((h, k) => `${nameOf(names, k)} ${out[k] ? '-' : '+'}${cap / h} an hour`).join(', '),
    `Each hour ${signed} = ${net} ${net === 1 ? 'unit' : 'units'}: ${cap} / ${net} = ${show(answer)} hours`,
  ];
  const parts = hours.map((h, k) => frac(out[k] ? -1 : 1, h));
  const sum = sumF(parts);
  const t = div(frac(1, 1), sum);
  const long = [
    `Each hour: ${parts.map((f, k) => (k === 0 ? fracText(f) : f[0] < 0 ? `- ${fracText([-f[0], f[1]])}` : `+ ${fracText(f)}`)).join(' ')} = ${fracText(sum)} of the tank`,
    `Whole tank: 1 / (${fracText(sum)}) = ${fracText(t)} hours`,
  ];
  return { answer, unit: 'hours', text: `${show(answer)} hours`, short, long, check: value(t) };
}

/** Pay for a job done together, shared by the work each one did: one person's share.
 *  days = [6, 12], pay = 3600, who = 0. */
export function wagesShare({ days, pay, names = [], who = 0 }) {
  const total = lcmAll(days);
  const rates = days.map((d) => total / d);
  const perDay = rates.reduce((s, r) => s + r, 0);
  const answer = (pay * rates[who]) / perDay;
  const short = [
    `LCM(${days.join(', ')}) = ${total} units: ${days.map((d, k) => `${nameOf(names, k)} ${rates[k]} a day`).join(', ')}`,
    `They work the same days, so the work done is in the ratio ${rates.join(' : ')}`,
    `${nameOf(names, who)}: ${rates[who]} of ${perDay} parts of ${rupees(pay)} = ${rupees(answer)}`,
  ];
  const parts = days.map((d) => frac(1, d));
  const sum = sumF(parts);
  const mine = div(parts[who], sum);
  const long = [
    `Each day: ${parts.map(fracText).join(' + ')} = ${fracText(sum)} of the job`,
    `${nameOf(names, who)} does ${fracText(parts[who])} of it, that is (${fracText(parts[who])}) / (${fracText(sum)}) = ${fracText(mine)} of the work`,
    `${fracText(mine)} x ${rupees(pay)} = ${rupees(value(mine) * pay)}`,
  ];
  return { answer, unit: '₹', text: rupees(answer), short, long, check: value(mine) * pay };
}

export const METHODS = { workLeaves, pipesNet, wagesShare };
