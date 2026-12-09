// Aptitude methods for Percentages and money, Ratios and averages (chapters 2 and 3). Each works a question two ways
// (shortcut lines and a separately worked long way, compared in aptLessons.test.js). Amounts in rupees show as ₹.
import { gcd, rupees, show } from '../num.js';

const done = (answer, unit, short, long, check, text) => ({ answer, unit, text: text || (unit === '₹' ? rupees(answer) : `${show(answer)}${unit === '%' ? '%' : unit ? ` ${unit}` : ''}`), short, long, check });
const money = (x, unit) => (unit === '₹' ? rupees(x) : show(x));

/** pct% of a number: built from 10%, 5% and 1% pieces (shortcut) against of x pct / 100. */
export function percentOf({ pct, of: whole, unit = '' }) {
  const ten = whole / 10;
  const pieces = [];
  let left = pct;
  for (const [p, v] of [[50, whole / 2], [10, ten], [5, ten / 2], [1, whole / 100]]) {
    const n = Math.floor(left / p + 1e-9);
    if (n) { pieces.push([n, p, v]); left -= n * p; }
  }
  if (left > 1e-9) pieces.push([left, 1, whole / 100]);
  const answer = (pct * whole) / 100;
  const short = [`10% of ${money(whole, unit)} = ${money(ten, unit)}`, `${pct}% = ${pieces.map(([n, p]) => (n === 1 ? `${p}%` : `${show(n)} x ${p}%`)).join(' + ')}`, `= ${pieces.map(([n, , v]) => money(n * v, unit)).join(' + ')} = ${money(answer, unit)}`];
  const long = [`${money(whole, unit)} x ${pct} / 100 = ${money(answer, unit)}`];
  return done(answer, unit, short, long, (whole * pct) / 100);
}

/** Percent change: from -> to gives the percent; from and pct give the new value. */
export function percentChange({ from, to, pct, unit = '' }) {
  if (to !== undefined) {
    const diff = to - from;
    const p = (diff / from) * 100;
    const short = [`Change: ${money(to, unit)} - ${money(from, unit)} = ${money(diff, unit)}`, `Out of the old value: ${show(diff)} / ${show(from)} x 100 = ${show(p)}%`];
    const m = to / from;
    const long = [`New / old = ${show(to)} / ${show(from)} = ${show(m)}`, `${show(m)} - 1 = ${show(m - 1)}, that is ${show((m - 1) * 100)}%`];
    return done(Math.abs(p), '%', short, long, Math.abs((m - 1) * 100), `${show(Math.abs(p))}% ${p >= 0 ? 'up' : 'down'}`);
  }
  const m = 1 + pct / 100;
  const answer = from * m;
  const short = [`${pct >= 0 ? 'Up' : 'Down'} ${Math.abs(pct)}% means x ${show(m)}`, `${money(from, unit)} x ${show(m)} = ${money(answer, unit)}`];
  const part = (Math.abs(pct) * from) / 100;
  const long = [`${Math.abs(pct)}% of ${money(from, unit)} = ${money(part, unit)}`, `${money(from, unit)} ${pct >= 0 ? '+' : '-'} ${money(part, unit)} = ${money(from + Math.sign(pct) * part, unit)}`];
  return done(answer, unit, short, long, from + Math.sign(pct) * part);
}

/** Two changes one after the other: a + b + ab/100 (shortcut) against walking 100 through both. */
export function successive({ steps }) {
  const [a, b] = steps;
  const net = a + b + (a * b) / 100;
  const short = [`a + b + (a x b) / 100`, `${show(a)} + ${show(b)} + (${show(a)} x ${show(b)}) / 100 = ${show(net)}%`];
  let v = 100;
  const long = [`Start with 100`];
  for (const s of steps) { const nv = v * (1 + s / 100); long.push(`${s >= 0 ? '+' : ''}${show(s)}% of ${show(v)}: ${show(nv)}`); v = nv; }
  long.push(`${show(v)} - 100 = ${show(v - 100)}%`);
  return done(net, '%', short, long, v - 100, `${net >= 0 ? '+' : ''}${show(net)}%`);
}

/** Profit and loss: find the percent from the two prices, or the selling price from the cost and the percent, or the
 *  cost from the selling price and the percent (pct below 0 is a loss). */
export function profitLoss({ cp, sp, pct, find }) {
  const word = (p) => (p >= 0 ? 'profit' : 'loss');
  if (find === 'pct') {
    const p = ((sp - cp) / cp) * 100;
    const short = [`${word(p)}: ${rupees(sp)} - ${rupees(cp)} = ${rupees(Math.abs(sp - cp))}`, `Out of the cost price: ${show(Math.abs(sp - cp))} / ${show(cp)} x 100 = ${show(Math.abs(p))}%`];
    const long = [`Selling price / cost price = ${show(sp / cp)}`, `${show(sp / cp)} - 1 = ${show(sp / cp - 1)}, so ${show(Math.abs((sp / cp - 1) * 100))}% ${word(p)}`];
    return done(Math.abs(p), '%', short, long, Math.abs((sp / cp - 1) * 100), `${show(Math.abs(p))}% ${word(p)}`);
  }
  const m = 1 + pct / 100;
  if (find === 'sp') {
    const answer = cp * m;
    const short = [`${Math.abs(pct)}% ${word(pct)} means x ${show(m)}`, `${rupees(cp)} x ${show(m)} = ${rupees(answer)}`];
    const part = (Math.abs(pct) * cp) / 100;
    const long = [`${Math.abs(pct)}% of ${rupees(cp)} = ${rupees(part)}`, `${rupees(cp)} ${pct >= 0 ? '+' : '-'} ${rupees(part)} = ${rupees(cp + Math.sign(pct) * part)}`];
    return done(answer, '₹', short, long, cp + Math.sign(pct) * part);
  }
  const answer = sp / m;
  const short = [`The selling price is ${show(m * 100)}% of the cost price`, `${rupees(sp)} / ${show(m)} = ${rupees(answer)}`];
  const one = sp / (100 + pct);
  const long = [`${show(100 + pct)} parts = ${rupees(sp)}, so 1 part = ${rupees(one)}`, `Cost price = 100 parts = ${rupees(one * 100)}`];
  return done(answer, '₹', short, long, one * 100);
}

/** Discount: the price paid from the marked price and the discount, the discount percent from the two prices, or the
 *  marked price from the price paid and the discount. */
export function discount({ mp, sp, pct, find }) {
  if (find === 'pct') {
    const p = ((mp - sp) / mp) * 100;
    const short = [`Discount: ${rupees(mp)} - ${rupees(sp)} = ${rupees(mp - sp)}`, `Out of the marked price: ${show(mp - sp)} / ${show(mp)} x 100 = ${show(p)}%`];
    const long = [`Paid / marked = ${show(sp / mp)}`, `1 - ${show(sp / mp)} = ${show(1 - sp / mp)}, so ${show((1 - sp / mp) * 100)}% off`];
    return done(p, '%', short, long, (1 - sp / mp) * 100);
  }
  const m = 1 - pct / 100;
  if (find === 'sp') {
    const answer = mp * m;
    const short = [`${pct}% off means you pay ${show(100 - pct)}%`, `${rupees(mp)} x ${show(m)} = ${rupees(answer)}`];
    const off = (pct * mp) / 100;
    const long = [`${pct}% of ${rupees(mp)} = ${rupees(off)}`, `${rupees(mp)} - ${rupees(off)} = ${rupees(mp - off)}`];
    return done(answer, '₹', short, long, mp - off);
  }
  const answer = sp / m;
  const short = [`You pay ${show(100 - pct)}% of the marked price`, `${rupees(sp)} / ${show(m)} = ${rupees(answer)}`];
  const one = sp / (100 - pct);
  const long = [`${show(100 - pct)} parts = ${rupees(sp)}, 1 part = ${rupees(one)}`, `Marked price = 100 parts = ${rupees(one * 100)}`];
  return done(answer, '₹', short, long, one * 100);
}

/** a : b = c : x, find x (one part first, against cross multiplying). */
export function proportion({ a, b, c, unit = '' }) {
  const one = c / a;
  const answer = one * b;
  const short = [`${show(a)} parts = ${money(c, unit)}, so 1 part = ${money(one, unit)}`, `${show(b)} parts = ${show(b)} x ${money(one, unit)} = ${money(answer, unit)}`];
  const long = [`${show(a)} : ${show(b)} = ${show(c)} : x`, `${show(a)} x x = ${show(b)} x ${show(c)}, so x = ${show(b * c)} / ${show(a)} = ${show((b * c) / a)}`];
  return done(answer, unit, short, long, (b * c) / a);
}

/** A total shared in a ratio: one person's share. */
export function share({ total, parts, who = 0, unit = '' }) {
  const sum = parts.reduce((s, p) => s + p, 0);
  const one = total / sum;
  const answer = one * parts[who];
  const short = [`Parts: ${parts.join(' + ')} = ${sum}`, `1 part = ${money(total, unit)} / ${sum} = ${money(one, unit)}`, `${parts[who]} parts = ${money(answer, unit)}`];
  const long = [`Their share of the whole: ${parts[who]}/${sum}`, `${parts[who]}/${sum} x ${money(total, unit)} = ${money((parts[who] * total) / sum, unit)}`];
  return done(answer, unit, short, long, (parts[who] * total) / sum);
}

/** The average of a list: guess a middle value and fix it by the differences (shortcut) against sum / count. */
export function average({ values, guess }) {
  const g = guess === undefined ? values[Math.floor(values.length / 2)] : guess;
  const diffs = values.map((x) => x - g);
  const fix = diffs.reduce((s, d) => s + d, 0) / values.length;
  const short = [`Guess ${show(g)}. Differences: ${diffs.map((d) => (d >= 0 ? `+${show(d)}` : show(d))).join(', ')}`, `They add to ${show(diffs.reduce((s, d) => s + d, 0))}; / ${values.length} = ${show(fix)}`, `${show(g)} ${fix >= 0 ? '+' : '-'} ${show(Math.abs(fix))} = ${show(g + fix)}`];
  const sum = values.reduce((s, x) => s + x, 0);
  const long = [`${values.join(' + ')} = ${show(sum)}`, `${show(sum)} / ${values.length} = ${show(sum / values.length)}`];
  return done(g + fix, '', short, long, sum / values.length);
}

/** Two ages from their sum and difference: the older is (sum + difference) / 2. */
export function agesSumDiff({ sum, diff, older = 'the older one' }) {
  const answer = (sum + diff) / 2;
  const short = [`Older = (sum + gap) / 2`, `(${sum} + ${diff}) / 2 = ${show(answer)}`];
  const young = (sum - diff) / 2;
  const long = [`Take away the gap: ${sum} - ${diff} = ${sum - diff}, two equal ages`, `Younger = ${show(young)}, so ${older} = ${show(young)} + ${diff} = ${show(young + diff)}`];
  return done(answer, 'years', short, long, young + diff);
}

/** An age some years later or earlier: everyone moves by the same years. */
export function ageShift({ age, ago = 0, later = 0 }) {
  const now = age + ago;
  const answer = now + later;
  const short = [`Ages all move by the same years`, `${age} + ${ago} + ${later} = ${answer}`];
  const long = [`Now: ${age} + ${ago} = ${now}`, `Later: ${now} + ${later} = ${now + later}`];
  return done(answer, 'years', short, long, now + later);
}

/** Mixing two kinds: how much of the first kind in a total, by the cross (shortcut) or the long equation. */
export function alligation({ a, b, mean, total, unit = 'kg' }) {
  const da = Math.abs(b - mean);
  const db = Math.abs(mean - a);
  const g = gcd(Math.round(da * 100), Math.round(db * 100)) / 100;
  const answer = (total * da) / (da + db);
  const short = [`Cross: ${show(Math.max(b, mean))} - ${show(Math.min(b, mean))} = ${show(da)} and ${show(Math.max(a, mean))} - ${show(Math.min(a, mean))} = ${show(db)}`, `Mix ${show(da / g)} : ${show(db / g)}`, `${show(da / g)} of ${show((da + db) / g)} parts of ${show(total)} = ${show(answer)} ${unit}`];
  const x = (total * (b - mean)) / (b - a);
  const long = [`x of the first and ${show(total)} - x of the second`, `${show(a)}x + ${show(b)}(${show(total)} - x) = ${show(mean)} x ${show(total)}`, `x = ${show(total)} x (${show(b)} - ${show(mean)}) / (${show(b)} - ${show(a)}) = ${show(x)}`];
  return done(answer, unit, short, long, x);
}

export const METHODS = { percentOf, percentChange, successive, profitLoss, discount, proportion, share, average, agesSumDiff, ageShift, alligation };
