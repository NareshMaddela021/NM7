// Aptitude scene for interest: money. The same money growing year by year two ways: simple interest (the same amount
// every year, worked out on the first money only) and compound interest (each year's interest also earns). Each year's
// two bars come from the view's principal, rate and years.
import { rupees, show } from '../num.js';

const money = {
  compute(v) {
    const years = v.years;
    const upto = v.year === undefined ? years : v.year;
    const shown = v.show || ['si', 'ci'];
    const rows = [];
    for (let y = 0; y <= years; y += 1) {
      const si = v.principal * (1 + (v.rate * y) / 100);
      const ci = v.principal * (1 + v.rate / 100) ** y;
      rows.push({ year: y, si: Math.round(si * 100) / 100, ci: Math.round(ci * 100) / 100, on: y <= upto });
    }
    const last = rows[years];
    const values = { amountSI: last.si, amountCI: last.ci, si: last.si - v.principal, ci: last.ci - v.principal, diff: last.ci - last.si, year: upto };
    const now = rows[Math.min(upto, years)];
    const tracker = [['Year', upto]];
    if (shown.includes('si')) tracker.push(['Simple', rupees(now.si)]);
    if (shown.includes('ci')) tracker.push(['Compound', rupees(now.ci)]);
    if (shown.length === 2 && upto > 0) tracker.push(['Gap', rupees(now.ci - now.si)]);
    return { rows, shown, max: Math.max(last.si, last.ci), values, tracker, rateText: `${show(v.rate)}%` };
  },
  check(v) {
    const out = [];
    if (!(v.principal > 0)) out.push('needs principal > 0');
    if (!(v.rate > 0 && v.rate <= 50)) out.push('rate 0..50');
    if (!Number.isInteger(v.years) || v.years < 1 || v.years > 10) out.push('years 1..10');
    for (const s of v.show || []) if (!['si', 'ci'].includes(s)) out.push('show is si and / or ci');
    return out;
  },
};

export const SCENES = { money };
