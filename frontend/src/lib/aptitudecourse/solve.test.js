// Aptitude course (part 2): the generic verifier itself (./solve.js), its expression language (./expr.js) and its
// figures (./fig.js), tested on small cases worked by hand, including the mistakes it must refuse.
import { describe, expect, it } from 'vitest';
import { evaluate, num } from './expr';
import { countShapes, figProblems, sameFigure } from './fig';
import { arrangements, optionValue, show, solveSpec } from './solve';
import { visualProblems } from './visual';
import { bodmasLines, simplify } from '../lessons/apt/methods/course2';

const val = (e, n) => show(evaluate(e, n));
const choice = (options, extra = {}) => ({ type: 'choice', options, ...extra });

describe('the expression language: Python syntax, exact fractions', () => {
  it('works out sums exactly, with Python\'s order and meaning', () => {
    expect(val('0.1 + 0.2 == 0.3')).toBe('1');
    expect(val('3/8 * 40')).toBe('15');
    expect(val('-2**2')).toBe('-4');
    expect(val('2**-2')).toBe('0.25');
    expect(val('-7 // 2')).toBe('-4');
    expect(val('-7 % 3')).toBe('2');
    expect(val('18 + 24 / 6 * 2 - 5')).toBe('21');
    expect(val('1 < x <= 5', { x: 5 })).toBe('1');
    expect(val('not 0 and (1 or 0)')).toBe('1');
    expect(val('1/3')).toBe('1/3');
  });
  it('has the functions aptitude needs', () => {
    expect(val('sqrt(49/4) + cbrt(27)')).toBe('6.5');
    expect(val('nCr(9, 2) + nPr(5, 2) + fact(5)')).toBe('176');
    expect(val('gcd(42, 56) + lcm(4, 6, 10)')).toBe('74');
    expect(val('rnd(2.345, 2)')).toBe('2.35'); // half away from zero, never Python's banker's round
    expect(val('rnd(-2.5)')).toBe('-3');
    expect(val('log(1/9, 3) + log(1000, 10)')).toBe('1');
    expect(val('8 ** (2/3)')).toBe('4');
    expect(val('10000 * (1 + 10/100)**3')).toBe('13310');
    expect(num(evaluate('sqrt(2)'))).toBeCloseTo(1.41421356, 6);
  });
  it('refuses anything outside the language', () => {
    for (const bad of ['x = 2', 'import os', '2 +', 'f(2)', '2 ^ 3', '"a"', 'a.b', '1/0']) expect(() => evaluate(bad, { x: 1, a: 1 }), bad).toThrow();
  });
});

describe('options read as numbers', () => {
  it('reads money, fractions, mixed numbers, percentages, surds and units', () => {
    const got = ['15', '₹1,250', 'Rs. 400', '3/8', '2 1/2', '12.5%', '√2', '45 km/h', '2,40,000', 'x > y', 'Cannot be determined'].map((o) => { const v = optionValue(o); return v === null ? null : show(v); });
    expect(got).toEqual(['15', '1250', '400', '0.375', '2.5', '12.5', '1.414214', '45', '240000', null, null]);
    expect(num(optionValue('4√3 cm'))).toBeCloseTo(6.9282, 3);
  });
});

describe('the verifier', () => {
  it('expr: the number, or the one option with that value', () => {
    expect(solveSpec({ kind: 'expr', expr: '3/8 * 40' }, { type: 'number' }).answer).toBe(15);
    expect(solveSpec({ kind: 'expr', vars: { cp: '400', sp: 'cp * 1.25' }, expr: 'sp' }, choice(['₹450', '₹500', '₹525', '₹550'])).answer).toBe(1);
    expect(() => solveSpec({ kind: 'expr', expr: '7' }, choice(['5', '6', '8', '9']))).toThrow(/no option/);
    expect(() => solveSpec({ kind: 'expr', expr: '7' }, choice(['7', '14/2', '8', '9']))).toThrow(/several options/);
  });
  it('expr reads the question\'s own table and chart', () => {
    const q = { type: 'number', visuals: [{ table: { head: ['Year', 'A', 'B'], rows: [['2021', 120, 80], ['2022', 150, 90]] } }, { chart: { type: 'bar', title: 'T', labels: ['P', 'Q'], series: [{ name: 'S', values: [30, 45] }] } }] };
    expect(solveSpec({ kind: 'expr', expr: '(cell(1, 1) - cell(0, 1)) / cell(0, 1) * 100' }, q).answer).toBe(25);
    expect(solveSpec({ kind: 'expr', expr: 'pt(0, 1) - pt(0, 0)' }, q).answer).toBe(15);
    expect(() => solveSpec({ kind: 'expr', expr: 'cell(5, 1)' }, q)).toThrow(/not a number/);
  });
  it('each: the largest, smallest, true or false option', () => {
    const q = choice(['3/4', '5/8', '7/12', '2/3']);
    expect(solveSpec({ kind: 'each', of: ['3/4', '5/8', '7/12', '2/3'], want: 'max' }, q).answer).toBe(0);
    expect(solveSpec({ kind: 'each', of: ['3/4', '5/8', '7/12', '2/3'], want: 'min' }, q).answer).toBe(2);
    expect(() => solveSpec({ kind: 'each', of: ['1', '1', '0', '0'], want: 'true' }, q)).toThrow(/2 options/);
  });
  it('arrange: exactly one placement keeps every rule, or it says how many do', () => {
    const spec = { kind: 'arrange', sets: { p: ['A', 'B', 'C', 'D', 'E'] }, rules: ['A == 1', 'near(B, A)', 'C - D == 2', 'E != 5'], of: ['C == 3', 'C == 4', 'C == 5', 'D == 4'], want: 'true' };
    expect(solveSpec(spec, choice(['3', '4', '5', 'D 4'])).answer).toBe(2);
    expect(() => solveSpec({ ...spec, rules: ['A == 1'] }, choice(['3', '4', '5', 'D 4']))).toThrow(/24 placements/);
    // a circle of 4 facing the centre: cw counts seats clockwise
    const circle = arrangements({ sets: { p: ['P', 'Q', 'R', 'S'] }, circle: true, rules: ['P == 1', 'cw(P, Q) == 1', 'not near(P, R)'] });
    expect(circle.list).toHaveLength(1);
    expect(num(circle.list[0].R)).toBe(3);
    // two sets: people on floors and the colour each likes
    const floors = arrangements({ sets: { p: ['Asha', 'Ravi', 'Kiran'], c: ['red', 'blue', 'green'] }, rules: ['Asha == 3', 'Ravi == red', 'blue == 2', 'Kiran != 1'] });
    expect(floors.list).toHaveLength(1);
  });
  it('count: triangles, rectangles and squares made by the lines', () => {
    const q = (items) => ({ type: 'number', visuals: [{ fig: { items } }] });
    expect(solveSpec({ kind: 'count', shape: 'triangle' }, q([{ rect: [10, 10, 80, 80] }, { line: [10, 10, 90, 90] }, { line: [90, 10, 10, 90] }])).answer).toBe(8);
    expect(solveSpec({ kind: 'count', shape: 'triangle' }, q([{ poly: [50, 10, 10, 90, 90, 90] }, { line: [50, 10, 30, 90] }, { line: [50, 10, 70, 90] }, { line: [30, 50, 70, 50] }])).answer).toBe(12);
    const grid = q([{ rect: [0, 0, 100, 100] }, { line: [50, 0, 50, 100] }, { line: [0, 50, 100, 50] }]);
    expect([solveSpec({ kind: 'count', shape: 'rectangle' }, grid).answer, solveSpec({ kind: 'count', shape: 'square' }, grid).answer]).toEqual([9, 5]);
  });
  it('fig: the one option figure that is the question figure after the change', () => {
    const F = { items: [{ path: [30, 20, 30, 80] }, { path: [30, 20, 70, 20] }, { path: [30, 50, 60, 50] }] };
    const mirror = { items: [{ path: [70, 20, 70, 80] }, { path: [70, 20, 30, 20] }, { path: [70, 50, 40, 50] }] };
    const water = { items: [{ path: [30, 80, 30, 20] }, { path: [30, 80, 70, 80] }, { path: [30, 50, 60, 50] }] };
    const turned = { items: [{ g: F.items, t: { turn: 90 } }] };
    const q = { type: 'choice', options: ['(a)', '(b)', '(c)', '(d)'], visuals: [{ fig: F }], optionFigs: [water, F, mirror, turned] };
    expect(solveSpec({ kind: 'fig', op: { flip: 'lr' } }, q).answer).toBe(2);
    expect(solveSpec({ kind: 'fig', op: { flip: 'tb' } }, q).answer).toBe(0);
    expect(solveSpec({ kind: 'fig', op: { turn: 90 } }, q).answer).toBe(3);
    expect(() => solveSpec({ kind: 'fig', op: { turn: 180 } }, q)).toThrow(/0 option figures/);
    // a mirrored letter is not the letter: text flips with the figure
    expect(sameFigure({ items: [{ text: 'R', at: [50, 50] }] }, { items: [{ text: 'R', at: [50, 50] }] }, { flip: 'lr' })).toBe(false);
    expect(sameFigure({ items: [{ text: 'A', at: [30, 50] }] }, { items: [{ text: 'A', at: [70, 50], t: { flip: 'lr', about: [70, 50] } }] }, { flip: 'lr' })).toBe(true);
    // a clock in a mirror shows 12:00 minus its time: 3:40 shows 8:20
    expect(sameFigure({ items: [{ clock: [50, 50, 40], time: '3:40' }] }, { items: [{ clock: [50, 50, 40], time: '8:20' }] }, { flip: 'lr' })).toBe(true);
  });
  it('edit, fill, order and key: English and judgement answers, tied to the option text', () => {
    const parts = ['Each of the boys', 'have done', 'the homework', 'on time.'];
    const q = choice([...parts, 'No error']);
    expect(solveSpec({ kind: 'edit', parts, fixed: ['Each of the boys', 'has done', 'the homework', 'on time.'] }, q).answer).toBe(1);
    expect(solveSpec({ kind: 'edit', parts, fixed: parts }, q).answer).toBe(4);
    expect(() => solveSpec({ kind: 'edit', parts, fixed: ['Each of the boy', 'has done', 'the homework', 'on time.'] }, q)).toThrow(/only one part/);
    expect(solveSpec({ kind: 'fill', text: 'She has lived here ___ 2019.', fixed: 'She has lived here since 2019.' }, choice(['for', 'since', 'from', 'by'])).answer).toBe(1);
    expect(solveSpec({ kind: 'fill', text: 'He ___ to school daily.', orig: 'go', none: 'No improvement', fixed: 'He goes to school daily.' }, choice(['goes', 'going', 'gone', 'No improvement'])).answer).toBe(0);
    expect(solveSpec({ kind: 'order', fixed: 'QPSR' }, choice(['PQRS', 'QPSR', 'SRQP', 'QSPR'])).answer).toBe(1);
    expect(solveSpec({ kind: 'key', answer: 'Brave', why: 'Valiant means showing courage.' }, choice(['Brave', 'Weak', 'Clever', 'Rich'])).answer).toBe(0);
    expect(() => solveSpec({ kind: 'key', answer: 'Brave' }, choice(['Brave', 'Weak', 'Clever', 'Rich']))).toThrow(/why/);
  });
  it('the 3.2 kinds still go to the quadratic solver', () => {
    expect(solveSpec({ kind: 'compare', x: [1, 5, 6], y: [1, -11, 30] }).answer).toBe(1);
  });
});

describe('figures and visuals are checked', () => {
  it('refuses a figure with a bad shape, style or change', () => {
    expect(figProblems({ items: [{ line: [0, 0, 10] }] })).toHaveLength(1);
    expect(figProblems({ items: [{ circle: [5, 5, 4], fill: 'red' }] })[0]).toMatch(/fill/);
    expect(figProblems({ items: [{ rect: [0, 0, 5, 5], t: { flip: 'up' } }] })[0]).toMatch(/flip/);
    expect(figProblems({ items: [{ clock: [50, 50, 40], time: '13:00' }] })[0]).toMatch(/time/);
    expect(figProblems({ items: [{ text: 'A', at: [1, 2] }, { g: [{ dot: [3, 4] }], t: { turn: 90 } }] })).toEqual([]);
  });
  it('a visual is one table, chart or figure', () => {
    expect(visualProblems({ table: { head: ['Year', 'A'], rows: [['2021', 10]] } })).toEqual([]);
    expect(visualProblems({ chart: { type: 'mixed', title: 'T', labels: ['a', 'b'], series: [{ name: 'x', values: [1, 2] }, { name: 'y', values: [2, 1] }] } })).toEqual([]);
    expect(visualProblems({ chart: { type: 'mixed', title: 'T', labels: ['a', 'b'], series: [{ name: 'x', values: [1, 2] }] } })).toHaveLength(1);
    expect(visualProblems({ table: { head: ['Year', 'A'], rows: [['2021']] } })).toHaveLength(1);
    expect(visualProblems({ table: {}, fig: {} })).toHaveLength(1);
  });
  it('counts shapes only from straight lines', () => {
    expect(countShapes({ items: [{ circle: [50, 50, 40] }] }, 'triangle')).toBe(0);
  });
});

describe('the simplification method', () => {
  it('does plain BODMAS one operation at a time', () => {
    expect(bodmasLines('18 + 24 / 6 * 2 - 5').lines).toEqual(['18 + 24 ÷ 6 × 2 - 5', '18 + 4 × 2 - 5', '18 + 8 - 5', '26 - 5', '21']);
    expect(bodmasLines('(36 - 6 * 4) / 3 + 2**3').lines.slice(-3)).toEqual(['4 + 2³', '4 + 8', '12']);
  });
  it('checks every line of the smart working', () => {
    expect(simplify({ expr: '25 * 17 * 4', steps: ['25 * 4 * 17', '100 * 17', '1700'] }).answer).toBe(1700);
    expect(Number.isNaN(simplify({ expr: '25 * 17 * 4', steps: ['25 * 4 * 17', '100 * 18'] }).answer)).toBe(true);
  });
});
