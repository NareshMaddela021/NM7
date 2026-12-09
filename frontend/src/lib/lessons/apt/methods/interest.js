// Aptitude methods for Interest (chapter 6): simple interest, compound interest and the gap between them. Each works a
// question two ways (shortcut lines and a separately worked long way), compared in aptLessons.test.js. Amounts are in
// rupees and show as ₹ with Indian grouping.
import { grouped, rupees, show } from '../num.js';

const r2 = (x) => Math.round(x * 100) / 100;
const done = (answer, short, long, check) => ({ answer: r2(answer), unit: '₹', text: rupees(answer), short, long, check: r2(check) });

/** Simple interest: the same interest every year, on the first money only. find: 'interest' (default) or 'amount'. */
export function simpleInterest({ principal, rate, years, find = 'interest' }) {
  const one = principal / 100;
  const perYear = one * rate;
  const si = perYear * years;
  const answer = find === 'amount' ? principal + si : si;
  const short = [`1% of ${rupees(principal)} = ${rupees(one)}, so ${show(rate)}% = ${rupees(perYear)} a year`, `${show(years)} years: ${show(years)} x ${rupees(perYear)} = ${rupees(si)}`];
  if (find === 'amount') short.push(`Amount: ${rupees(principal)} + ${rupees(si)} = ${rupees(answer)}`);
  const f = (principal * rate * years) / 100;
  const long = [`SI = P x R x T / 100`, `${grouped(principal)} x ${show(rate)} x ${show(years)} / 100 = ${rupees(f)}`];
  if (find === 'amount') long.push(`${rupees(principal)} + ${rupees(f)} = ${rupees(principal + f)}`);
  return done(answer, short, long, find === 'amount' ? principal + f : f);
}

/** Compound interest, added once a year: the percent for all the years in one go (two changes at a time with
 *  a + b + ab/100) against walking the money year by year. find: 'interest' (default) or 'amount'. */
export function compoundInterest({ principal, rate, years, find = 'interest' }) {
  let pct = 0;
  const short = [];
  for (let y = 1; y <= years; y += 1) {
    if (y === 1) { pct = rate; continue; }
    const next = pct + rate + (pct * rate) / 100;
    short.push(`${show(pct)} + ${show(rate)} + (${show(pct)} x ${show(rate)}) / 100 = ${show(next)}%`);
    pct = next;
  }
  if (!short.length) short.push(`One year: ${show(rate)}%`);
  const ci = (principal * pct) / 100;
  short.push(`${show(pct)}% of ${rupees(principal)} = ${rupees(ci)}`);
  const answer = find === 'amount' ? principal + ci : ci;
  if (find === 'amount') short.push(`Amount: ${rupees(principal)} + ${rupees(ci)} = ${rupees(answer)}`);
  let m = principal;
  const long = [];
  for (let y = 1; y <= years; y += 1) {
    const add = (m * rate) / 100;
    long.push(`Year ${y}: ${rupees(m)} + ${show(rate)}% (${rupees(add)}) = ${rupees(m + add)}`);
    m += add;
  }
  if (find !== 'amount') long.push(`Interest: ${rupees(m)} - ${rupees(principal)} = ${rupees(m - principal)}`);
  return done(answer, short, long, find === 'amount' ? m : m - principal);
}

/** Compound interest minus simple interest on the same money: 2 years P x (R/100)^2, 3 years P x (R/100)^2 x (3 + R/100)
 *  (shortcut) against working out both and taking one from the other. */
export function ciSiDiff({ principal, rate, years }) {
  const r = rate / 100;
  const answer = years === 3 ? principal * r * r * (3 + r) : principal * r * r;
  const short = years === 3
    ? ['3 years: P x (R/100) x (R/100) x (3 + R/100)', `${rupees(principal)} x ${show(r)} x ${show(r)} x ${show(3 + r)} = ${rupees(answer)}`]
    : ['2 years: P x (R/100) x (R/100), the interest on the first year\'s interest', `${rupees(principal)} x ${show(r)} x ${show(r)} = ${rupees(answer)}`];
  const si = (principal * rate * years) / 100;
  const amount = principal * (1 + r) ** years;
  const ci = amount - principal;
  const long = [`Simple: ${grouped(principal)} x ${show(rate)} x ${years} / 100 = ${rupees(si)}`, `Compound: ${rupees(principal)} x ${show(1 + r)}${years === 3 ? ` x ${show(1 + r)}` : ''} x ${show(1 + r)} = ${rupees(amount)}, interest ${rupees(ci)}`, `${rupees(ci)} - ${rupees(si)} = ${rupees(ci - si)}`];
  return done(answer, short, long, ci - si);
}

export const METHODS = { simpleInterest, compoundInterest, ciSiDiff };
