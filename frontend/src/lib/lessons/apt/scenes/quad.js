// Aptitude scene for the long-format course's lesson 3.2 Quadratic equations, bank style (PR APT-L): quad. Two
// equations, I in x and II in y ([a, b, c] each, lib/aptitudecourse/quad.js), their roots on one number line (x above,
// y below) and, once shown, every x-y pair with its sign and the bank-style answer. `show` lists what is on screen:
// 'x', 'y' and 'pairs'; `wrong` also marks the roots a student gets by flipping the signs (the common mistake), with
// what they really give.
import { RELATIONS, equationText, relationOf, rootsOf, rootsText } from '../../../aptitudecourse/quad.js';
import { fracText, value } from '../num.js';

const SHOW = ['x', 'y', 'pairs'];
const okEq = (e) => Array.isArray(e) && e.length === 3 && e.every(Number.isInteger) && (e[0] !== 0 || e[1] !== 0);
const sym = (x, y) => { const s = value(x) - value(y); return s > 0 ? '>' : s < 0 ? '<' : '='; };

const quad = {
  compute(v) {
    const show = v.show || [];
    const xs = rootsOf(v.x);
    const ys = rootsOf(v.y);
    const rel = RELATIONS[relationOf(xs, ys)];
    const pairs = xs.flatMap((x) => ys.map((y) => ({ x: fracText(x), y: fracText(y), sign: sym(x, y) })));
    const all = [...xs, ...ys].map(value);
    const wrong = v.wrong ? xs.map((r) => ({ at: -value(r), gives: v.x[0] * value(r) ** 2 - v.x[1] * value(r) + v.x[2] })) : [];
    const ends = [...all, ...wrong.map((w) => w.at)];
    const lo = Math.floor(Math.min(...ends, 0)) - 1;
    const hi = Math.ceil(Math.max(...ends, 0)) + 1;
    const tracker = [['Equation I', equationText(v.x, 'x')], ['Equation II', equationText(v.y, 'y')]];
    if (show.includes('x')) tracker.push(['x', rootsText(xs)]);
    if (show.includes('y')) tracker.push(['y', rootsText(ys)]);
    if (show.includes('pairs')) tracker.push(['Pairs', pairs.map((p) => `${p.x} ${p.sign} ${p.y}`).join(', ')], ['So', rel]);
    for (const w of wrong) tracker.push([`Not x = ${w.at}`, `it gives ${w.gives}, not 0`]);
    return {
      xs: xs.map(value), ys: ys.map(value), xText: xs.map(fracText), yText: ys.map(fracText), pairs, lo, hi, show, wrong,
      eqX: equationText(v.x, 'x'), eqY: equationText(v.y, 'y'),
      values: { relation: rel, x: rootsText(xs), y: rootsText(ys) },
      tracker,
    };
  },
  check(v) {
    const out = [];
    if (!okEq(v.x) || !okEq(v.y)) out.push('x and y: [a, b, c], whole numbers, a or b not 0');
    else if (!rootsOf(v.x) || !rootsOf(v.y)) out.push('both equations need rational roots (a perfect square under the root)');
    if (!Array.isArray(v.show) || v.show.some((s) => !SHOW.includes(s))) out.push(`show: some of ${SHOW.join(', ')}`);
    return out;
  },
};

export const SCENES = { quad };
