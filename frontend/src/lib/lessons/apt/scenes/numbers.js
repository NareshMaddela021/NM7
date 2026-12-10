// Aptitude scenes for numbers, parts and averages: bars (fraction / decimal / percent shading), ratio (one bar split
// into parts), change (a value after percent changes), numbers (multiples, factors, groups, unit digit cycles, digit
// sums, the area model, dot squares), levels (averages), ages and alligation. Each scene works out every number it
// shows from the view's own data (compute), so what the student sees can never be wrong; aptLessons.test.js runs
// compute and check on every step of every lesson.
import { digitSum, factors, frac, fracText, gcd, hcfAll, lcmAll, show } from '../num.js';

const need = (v, keys) => keys.filter((k) => v[k] === undefined || v[k] === null).map((k) => `needs ${k}`);
const posInt = (x) => Number.isInteger(x) && x > 0;

/* ---------- bars: shaded parts of a whole ---------- */
const BAR_SHOW = ['fraction', 'decimal', 'percent', 'amount'];
function barRow(r) {
  const f = frac(r.shaded, r.parts);
  return {
    label: r.label || '', parts: r.parts, shaded: r.shaded, of: r.of,
    fraction: fracText(f), decimal: show(r.shaded / r.parts), percent: show((100 * r.shaded) / r.parts),
    amount: r.of === undefined ? undefined : show((r.of * r.shaded) / r.parts),
  };
}
const bars = {
  compute(v) {
    const shown = v.show || ['fraction'];
    const rows = (v.rows || []).map(barRow);
    const values = {};
    rows.forEach((r, k) => {
      const p = k === 0 ? '' : `r${k + 1}.`;
      values[`${p}shaded`] = r.shaded;
      values[`${p}fraction`] = r.shaded / r.parts;
      values[`${p}decimal`] = r.shaded / r.parts;
      values[`${p}percent`] = (100 * r.shaded) / r.parts;
      if (r.of !== undefined) values[`${p}amount`] = (r.of * r.shaded) / r.parts;
    });
    const names = { fraction: 'Fraction', decimal: 'Decimal', percent: 'Percent', amount: 'Amount' };
    const tracker = rows.flatMap((r) => [
      [r.label || 'Shaded', `${r.shaded} of ${r.parts}`],
      ...shown.filter((s) => r[s] !== undefined).map((s) => [names[s], s === 'percent' ? `${r.percent}%` : r[s]]),
    ]);
    return { rows, shown, values, tracker };
  },
  check(v) {
    const out = [];
    if (!Array.isArray(v.rows) || !v.rows.length) out.push('needs rows');
    for (const r of v.rows || []) {
      if (!posInt(r.parts) || r.parts > 100) out.push('a row needs parts 1..100');
      if (!Number.isInteger(r.shaded) || r.shaded < 0 || r.shaded > r.parts) out.push('a row needs shaded 0..parts');
    }
    for (const s of v.show || []) if (!BAR_SHOW.includes(s)) out.push(`show ${s} is not one of ${BAR_SHOW.join(', ')}`);
    return out;
  },
};

/* ---------- ratio: one bar split into parts per person ---------- */
const ratio = {
  compute(v) {
    const people = v.people || [];
    const parts = people.reduce((s, p) => s + p.parts, 0);
    let one;
    if (v.total !== undefined) one = v.total / parts;
    else if (v.known) one = v.known.value / (people.find((p) => p.name === v.known.name)?.parts || 1);
    const total = one === undefined ? undefined : one * parts;
    const g = hcfAll(people.map((p) => p.parts));
    const simple = people.map((p) => p.parts / g).join(' : ');
    const shares = people.map((p) => ({ ...p, share: one === undefined ? undefined : one * p.parts }));
    const values = { parts, simple: people.length === 2 ? people[0].parts / g / (people[1].parts / g) : undefined };
    if (one !== undefined) { values.one = one; values.total = total; }
    for (const p of shares) if (p.share !== undefined) values[`share.${p.name}`] = p.share;
    const u = v.unit || '';
    const tracker = [['Parts', `${people.map((p) => p.parts).join(' + ')} = ${parts}`]];
    if (v.stage !== 'parts' && one !== undefined) {
      tracker.push(['One part', `${u}${show(one)}`]);
      for (const p of shares) tracker.push([p.name, `${p.parts} x ${u}${show(one)} = ${u}${show(p.share)}`]);
    }
    if (g > 1 && v.simplify) tracker.push(['Simplest', simple]);
    return { people: shares, parts, one, total, values, tracker };
  },
  check(v) {
    const out = [];
    if (!Array.isArray(v.people) || v.people.length < 2) out.push('needs 2+ people');
    for (const p of v.people || []) if (!posInt(p.parts) || !p.name) out.push('each person needs a name and whole parts');
    if ((v.people || []).reduce((s, p) => s + p.parts, 0) > 40) out.push('at most 40 parts in all (they are drawn)');
    if (v.known && !(v.people || []).some((p) => p.name === v.known.name)) out.push('known names nobody');
    return out;
  },
};

/* ---------- change: a value after one or more percent changes ---------- */
const change = {
  compute(v) {
    const upto = v.upto === undefined ? (v.steps || []).length : v.upto;
    const points = [{ label: v.label || 'Start', value: v.start }];
    let cur = v.start;
    (v.steps || []).forEach((s, k) => {
      const pct = s.pct !== undefined ? s.pct : ((s.to - cur) / cur) * 100;
      const next = s.to !== undefined ? s.to : cur * (1 + pct / 100);
      if (k < upto) points.push({ label: s.label || `${pct >= 0 ? '+' : ''}${show(pct)}%`, value: next, pct });
      cur = next;
    });
    const end = points[points.length - 1].value;
    const values = { end, net: ((end - v.start) / v.start) * 100, change: end - v.start };
    points.slice(1).forEach((p, k) => { values[`v${k + 1}`] = p.value; values[`pct${k + 1}`] = p.pct; });
    const u = v.unit || '';
    const tracker = points.map((p) => [p.label, `${u}${show(p.value)}`]);
    if (points.length > 2 && v.overall !== false) tracker.push(['Overall change', `${values.net >= 0 ? '+' : ''}${show(values.net)}%`]);
    return { points, max: Math.max(...points.map((p) => p.value)), values, tracker };
  },
  check(v) {
    const out = need(v, ['start']);
    if (!(v.start > 0)) out.push('start must be above 0');
    if (!Array.isArray(v.steps)) out.push('needs steps');
    for (const s of v.steps || []) if (s.pct === undefined && s.to === undefined) out.push('a step needs pct or to');
    return out;
  },
};

/* ---------- numbers: the number system's pictures ---------- */
const MODES = {
  multiples(v) {
    const count = v.count || 10;
    const list = (a) => Array.from({ length: count }, (_, k) => a * (k + 1));
    const rows = [v.a, v.b, v.c].filter(Boolean).map((a) => ({ n: a, items: list(a) }));
    const common = rows[0].items.filter((x) => rows.every((r) => r.items.includes(x)));
    const lcm = lcmAll(rows.map((r) => r.n));
    return {
      rows, lit: common, values: { lcm, first: common[0] },
      tracker: [...rows.map((r) => [`${r.n} x 1, 2, 3...`, `${r.items.slice(0, 5).join(', ')}...`]), ['First in every row', common.length ? common[0] : 'not yet']],
    };
  },
  factors(v) {
    const rows = [v.a, v.b, v.c].filter(Boolean).map((a) => ({ n: a, items: factors(a) }));
    const common = rows[0].items.filter((x) => rows.every((r) => r.items.includes(x)));
    const hcf = Math.max(...common);
    return { rows, lit: common, values: { hcf, common: common.length }, tracker: [...rows.map((r) => [`Divides ${r.n}`, r.items.join(', ')]), ['In every row', common.join(', ')], ['Biggest shared', hcf]] };
  },
  groups(v) {
    const q = Math.floor(v.n / v.size);
    const r = v.n - q * v.size;
    return { q, r, values: { quotient: q, remainder: r, n: v.n }, tracker: [['Things', v.n], [`Groups of ${v.size}`, q], ['Left over', r]] };
  },
  cycle(v) {
    const digits = [];
    let d = v.base % 10;
    for (let k = 1; k <= 4; k += 1) { digits.push(d); d = (d * v.base) % 10; }
    let len = 4;
    for (const L of [1, 2, 4]) if (digits.every((x, k) => x === digits[k % L])) { len = L; break; }
    const cyc = digits.slice(0, len);
    const at = v.power ? ((v.power - 1) % len) : -1;
    const values = { length: len };
    if (v.power) values.unit = cyc[at];
    return { cyc, at, values, tracker: [[`Last digit of ${v.base} x ${v.base} x ...`, cyc.join(', ')], ['Repeats every', len], ...(v.power ? [[`Power ${v.power}`, `place ${at + 1} in the cycle: ${cyc[at]}`]] : [])] };
  },
  digits(v) {
    const s = digitSum(v.n);
    const ok = v.n % v.by === 0;
    return { digits: String(v.n).split('').map(Number), sum: s, ok, values: { digitSum: s, ok: ok ? 1 : 0 }, tracker: [['Digits', String(v.n).split('').join(' + ')], ['Digit sum', s], [`Splits into ${v.by}s exactly?`, ok ? 'yes' : 'no']] };
  },
  area(v) {
    const [a1, a2] = v.split || [Math.floor(v.a / 10) * 10, v.a % 10];
    const p1 = a1 * v.b;
    const p2 = a2 * v.b;
    return { a1, a2, p1, p2, values: { product: p1 + p2, p1, p2 }, tracker: [[`${a1} x ${v.b}`, p1], [`${a2} x ${v.b}`, p2], ['Together', p1 + p2]] };
  },
  grid(v) {
    return { values: { square: v.n * v.n, cube: v.n ** 3, side: v.n }, tracker: [['Side', v.n], ['Dots', `${v.n} x ${v.n} = ${v.n * v.n}`], ...(v.cube ? [['Layers of it', `${v.n} x ${v.n} x ${v.n} = ${v.n ** 3}`]] : [])] };
  },
};
const numbers = {
  compute(v) {
    const r = MODES[v.mode](v);
    return { mode: v.mode, ...r };
  },
  check(v) {
    if (!MODES[v.mode]) return [`mode must be one of ${Object.keys(MODES).join(', ')}`];
    const keys = { multiples: ['a', 'b'], factors: ['a', 'b'], groups: ['n', 'size'], cycle: ['base'], digits: ['n', 'by'], area: ['a', 'b'], grid: ['n'] }[v.mode];
    const out = need(v, keys);
    for (const k of keys) if (!posInt(v[k])) out.push(`${k} must be a whole number above 0`);
    if (v.mode === 'grid' && v.n > 12) out.push('grid n at most 12');
    if (v.mode === 'groups' && v.n > 60) out.push('groups n at most 60 (they are drawn)');
    if (v.mode === 'area' && v.split && v.split[0] + v.split[1] !== v.a) out.push('split must add up to a');
    return out;
  },
};

/* ---------- levels: averages as columns made level ---------- */
const levels = {
  compute(v) {
    const vals = (v.values || []).map((x) => x.v);
    const sum = vals.reduce((s, x) => s + x, 0);
    const avg = sum / Math.max(1, vals.length);
    const tracker = [['Total', `${vals.join(' + ')} = ${show(sum)}`], ['How many', vals.length]];
    if (v.level) tracker.push(['Average', `${show(sum)} / ${vals.length} = ${show(avg)}`]);
    return { items: v.values || [], max: Math.max(...vals, avg), avg, level: !!v.level, values: { sum, count: vals.length, avg }, tracker };
  },
  check(v) {
    const out = [];
    if (!Array.isArray(v.values) || v.values.length < 2 || v.values.length > 12) out.push('needs 2 to 12 values');
    for (const x of v.values || []) if (typeof x.v !== 'number' || x.v < 0 || !x.label) out.push('each value needs a label and a number >= 0');
    return out;
  },
};

/* ---------- ages: everyone's age moves by the same years ---------- */
const ages = {
  compute(v) {
    const shift = v.shift || 0;
    const people = (v.people || []).map((p) => ({ ...p, at: p.age + shift }));
    const when = shift === 0 ? 'Now' : shift > 0 ? `In ${shift} years` : `${-shift} years ago`;
    const values = { sum: people.reduce((s, p) => s + p.at, 0) };
    for (const p of people) values[`age.${p.name}`] = p.at;
    if (people.length >= 2) values.diff = Math.abs(people[0].at - people[1].at);
    if (people.length >= 2 && people[1].at) values.times = people[0].at / people[1].at;
    return { people, when, max: Math.max(...people.map((p) => Math.max(p.age, p.at))), values, tracker: [['When', when], ...people.map((p) => [p.name, p.at]), ...(people.length >= 2 ? [['Gap', values.diff]] : [])] };
  },
  check(v) {
    const out = [];
    if (!Array.isArray(v.people) || v.people.length < 2) out.push('needs 2+ people');
    for (const p of v.people || []) if (!p.name || !Number.isInteger(p.age) || p.age + (v.shift || 0) < 0) out.push('each person needs a name and an age that stays >= 0');
    return out;
  },
};

/* ---------- alligation: the cross for mixing two prices ---------- */
const alligation = {
  compute(v) {
    const cheap = Math.min(v.a.v, v.b.v);
    const dear = Math.max(v.a.v, v.b.v);
    const da = Math.abs(v.b.v - v.mean); // parts of a
    const db = Math.abs(v.mean - v.a.v); // parts of b
    const g = gcd(da * 1000, db * 1000) / 1000;
    const values = { partsA: da / g, partsB: db / g, ratio: da / db };
    if (v.total !== undefined) { values.amountA = (v.total * da) / (da + db); values.amountB = (v.total * db) / (da + db); }
    const gap = (x, y) => `${show(Math.max(x, y))} - ${show(Math.min(x, y))}`;
    const tracker = [[`${v.a.label} parts`, `${gap(v.b.v, v.mean)} = ${show(da)}`], [`${v.b.label} parts`, `${gap(v.mean, v.a.v)} = ${show(db)}`], ['Mix them', `${show(da / g)} : ${show(db / g)}`]];
    if (v.total !== undefined) tracker.push([`Of ${show(v.total)}`, `${show(values.amountA)} and ${show(values.amountB)}`]);
    return { cheap, dear, da, db, values, tracker };
  },
  check(v) {
    const out = need(v, ['a', 'b', 'mean']);
    if (out.length) return out;
    const lo = Math.min(v.a.v, v.b.v);
    const hi = Math.max(v.a.v, v.b.v);
    if (!(v.mean > lo && v.mean < hi)) out.push('mean must sit between the two');
    if (!v.a.label || !v.b.label) out.push('a and b need labels');
    return out;
  },
};

export const SCENES = { bars, ratio, change, numbers, levels, ages, alligation };
