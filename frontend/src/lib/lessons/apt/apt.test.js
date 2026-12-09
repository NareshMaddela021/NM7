// nm7 Courses, Aptitude visually: the engine. Exact number helpers; every scene kind works out its numbers from its
// data (wall, tank, trains and boats, SI vs CI, counting, family tree, compass, seats, charts, bars, ratio, change,
// numbers, averages, ages, alligation); every method gives the same answer by its shortcut and its long way; the
// player's states and frames; Try it's number reading and feedback for listed wrong answers.
import { describe, expect, it } from 'vitest';
import { APT_PLAYER, METHODS, SCENES, aptStates, judgeTry, methodOf, playViews, rangeOf, readNumber, sceneOf, setPath, shortcutOf, stepBase } from './index';
import { frac, fracText, gcd, lcm, lcmAll, rupees, same, show } from './num';
import { relation } from './scenes/reasoning';

const vals = (view) => sceneOf(view).values;

describe('numbers', () => {
  it('keeps fractions exact and shows numbers as people write them', () => {
    expect(gcd(12, 18)).toBe(6);
    expect(lcm(6, 3)).toBe(6);
    expect(lcmAll([10, 15])).toBe(30);
    expect(fracText(frac(375, 1000))).toBe('3/8');
    expect(fracText(frac(0.125))).toBe('1/8');
    expect(show(4.5)).toBe('4.5');
    expect(show(1 / 3)).toBe('0.3333');
    expect(show(0.1 + 0.2)).toBe('0.3');
    expect(rupees(125000)).toBe('₹1,25,000');
    expect(same(0.1 + 0.2, 0.3)).toBe(true);
  });
});

describe('scenes work out their own numbers', () => {
  it('has every kind the plan names', () => {
    for (const k of ['bars', 'ratio', 'change', 'numbers', 'levels', 'ages', 'alligation', 'wall', 'tank', 'move', 'money', 'count', 'family', 'compass', 'seats', 'chart']) {
      expect(SCENES[k], k).toBeTruthy();
    }
  });
  it('wall: LCM strips, a badge per person, days together', () => {
    const v = { kind: 'wall', workers: [{ name: 'Ravi', days: 6 }, { name: 'Asha', days: 3 }], day: 1 };
    const d = sceneOf(v);
    expect(d.values).toMatchObject({ total: 6, 'rate.Ravi': 1, 'rate.Asha': 2, together: 3, days: 2, done: 3 });
    expect(d.owner).toEqual(['Ravi', 'Asha', 'Asha']);
    expect(d.tracker).toContainEqual(['Work done', '3 of 6 units']);
    expect(vals({ ...v, who: 'Ravi', day: 4 }).done).toBe(4);
    expect(vals({ ...v, trap: 'average' }).trapDays).toBe(4.5);
    expect(vals({ ...v, trap: 'add' }).trapDays).toBe(9);
    expect(SCENES.wall.check({ ...v, workers: [{ name: 'A', days: 7 }, { name: 'B', days: 9 }] })).toContain('at most 60 units (they are drawn as strips)');
  });
  it('tank: a leak is a minus rate', () => {
    const d = sceneOf({ kind: 'tank', pipes: [{ name: 'A', hours: 4 }, { name: 'Leak', hours: 12, out: true }], hour: 3 });
    expect(d.values).toMatchObject({ capacity: 12, 'rate.A': 3, 'rate.Leak': -1, net: 2, hours: 6, level: 6 });
  });
  it('move: opposite trains add speeds, same way takes the difference, km/h to m/s, boats with a stream', () => {
    const t = vals({ kind: 'move', mode: 'train', kmh: true, a: { name: 'A', speed: 54, length: 120 }, b: { name: 'B', speed: 36, length: 130, dir: 'opposite' } });
    expect(t.rel).toBe(25);
    expect(t.distance).toBe(250);
    expect(t.time).toBe(10);
    const s = vals({ kind: 'move', mode: 'road', a: { name: 'Car', speed: 60 }, b: { name: 'Bus', speed: 40, dir: 'same' }, gap: 30 });
    expect(s).toMatchObject({ rel: 20, time: 1.5 });
    const p = vals({ kind: 'move', mode: 'train', kmh: true, a: { name: 'Train', speed: 72, length: 200 }, b: { name: 'Platform', speed: 0, length: 300, dir: 'same' } });
    expect(p).toMatchObject({ rel: 20, time: 25 });
    const b = vals({ kind: 'move', mode: 'boat', a: { name: 'Boat', speed: 10 }, stream: 2, dir: 'up', gap: 24 });
    expect(b).toMatchObject({ up: 8, down: 12, time: 3 });
  });
  it('money: simple grows by the same step, compound on itself', () => {
    const m = vals({ kind: 'money', principal: 10000, rate: 10, years: 2 });
    expect(m.si).toBe(2000);
    expect(m.ci).toBeCloseTo(2100, 6);
    expect(m.diff).toBeCloseTo(100, 6);
  });
  it('count: lists and counts every outcome', () => {
    expect(vals({ kind: 'count', mode: 'dice', dice: 2, rule: { sum: 7 } })).toMatchObject({ total: 36, favourable: 6 });
    expect(vals({ kind: 'count', mode: 'cards', rule: { face: true } })).toMatchObject({ total: 52, favourable: 12 });
    expect(vals({ kind: 'count', mode: 'coins', coins: 3, rule: { heads: 2 } })).toMatchObject({ total: 8, favourable: 3 });
    expect(vals({ kind: 'count', mode: 'tree', levels: [{ name: 'Shirt', items: ['Red', 'Blue'] }, { name: 'Size', items: ['S', 'M', 'L'] }] }).total).toBe(6);
  });
  it('family: relations from the links', () => {
    const v = {
      kind: 'family',
      people: [{ id: 'g', name: 'Mohan', sex: 'm' }, { id: 'gw', name: 'Lata', sex: 'f' }, { id: 'f', name: 'Ravi', sex: 'm' }, { id: 'u', name: 'Kiran', sex: 'm' }, { id: 'm', name: 'Sita', sex: 'f' }, { id: 'c', name: 'Asha', sex: 'f' }, { id: 'n', name: 'Dev', sex: 'm' }],
      couples: [['g', 'gw'], ['f', 'm']],
      kids: [['g', 'f'], ['g', 'u'], ['f', 'c'], ['u', 'n']],
    };
    expect(relation(v, 'c', 'g')).toBe('grandfather');
    expect(relation(v, 'c', 'u')).toBe('uncle');
    expect(relation(v, 'u', 'c')).toBe('niece');
    expect(relation(v, 'c', 'n')).toBe('cousin');
    expect(relation(v, 'gw', 'm')).toBe('daughter-in-law');
    expect(relation(v, 'm', 'u')).toBe('brother-in-law');
    const d = sceneOf({ ...v, ask: { of: 'c', who: 'gw' } });
    expect(d.values.relation).toBe('grandmother');
    expect(d.rows).toHaveLength(3);
  });
  it('compass: where you end up and how far', () => {
    const c = vals({ kind: 'compass', moves: [{ go: 'N', km: 3 }, { turn: 'right', km: 4 }] });
    expect(c).toMatchObject({ distance: 5, x: 4, y: 3, facing: 'east', from: 'north-east' });
    expect(vals({ kind: 'compass', moves: [{ go: 'N', km: 5 }, { turn: 'back', km: 5 }] }).distance).toBe(0);
  });
  it('seats: left and right from the way people face', () => {
    expect(vals({ kind: 'seats', shape: 'row', facing: 'north', seats: ['A', 'B', 'C'], ask: { who: 'B', side: 'left' } }).answer).toBe('A');
    expect(vals({ kind: 'seats', shape: 'row', facing: 'south', seats: ['A', 'B', 'C'], ask: { who: 'B', side: 'left' } }).answer).toBe('C');
    expect(vals({ kind: 'seats', shape: 'round', seats: ['A', 'B', 'C', 'D'], ask: { who: 'A', side: 'left' } }).answer).toBe('B');
    expect(vals({ kind: 'seats', shape: 'round', seats: ['A', 'B', 'C', 'D'], ask: { who: 'A', side: 'right', n: 2 } }).answer).toBe('C');
  });
  it('chart: totals, shares and pie angles', () => {
    const c = vals({ kind: 'chart', type: 'pie', title: 'Spend', labels: ['Rent', 'Food', 'Other'], series: [{ name: 'Spend', values: [50, 30, 20] }] });
    expect(c).toMatchObject({ total: 100, 'share.Food': 30, 'angle.Rent': 180 });
  });
  it('bars, ratio, change, numbers, levels, ages and alligation', () => {
    expect(vals({ kind: 'bars', rows: [{ parts: 8, shaded: 3, of: 40 }] })).toMatchObject({ percent: 37.5, amount: 15 });
    expect(vals({ kind: 'ratio', total: 720, people: [{ name: 'Anil', parts: 5 }, { name: 'Bina', parts: 3 }] })).toMatchObject({ one: 90, 'share.Anil': 450 });
    expect(vals({ kind: 'ratio', known: { name: 'B', value: 54 }, people: [{ name: 'A', parts: 4 }, { name: 'B', parts: 3 }] })['share.A']).toBe(72);
    expect(vals({ kind: 'change', start: 100, steps: [{ pct: 10 }, { pct: -10 }] }).net).toBeCloseTo(-1, 9);
    expect(vals({ kind: 'change', start: 400, steps: [{ to: 460 }] }).pct1).toBe(15);
    expect(vals({ kind: 'numbers', mode: 'multiples', a: 4, b: 6 })).toMatchObject({ lcm: 12, first: 12 });
    expect(vals({ kind: 'numbers', mode: 'factors', a: 12, b: 18 }).hcf).toBe(6);
    expect(vals({ kind: 'numbers', mode: 'groups', n: 17, size: 5 })).toMatchObject({ quotient: 3, remainder: 2 });
    expect(vals({ kind: 'numbers', mode: 'cycle', base: 7, power: 23 })).toMatchObject({ length: 4, unit: 3 });
    expect(vals({ kind: 'numbers', mode: 'digits', n: 7425, by: 9 })).toMatchObject({ digitSum: 18, ok: 1 });
    expect(vals({ kind: 'numbers', mode: 'area', a: 23, b: 14 }).product).toBe(322);
    expect(vals({ kind: 'levels', values: [{ label: 'a', v: 4 }, { label: 'b', v: 8 }, { label: 'c', v: 9 }] }).avg).toBe(7);
    expect(vals({ kind: 'ages', shift: 5, people: [{ name: 'A', age: 31 }, { name: 'B', age: 10 }] })).toMatchObject({ 'age.A': 36, diff: 21, times: 2.4 });
    expect(vals({ kind: 'alligation', a: { label: 'Cheap', v: 40 }, b: { label: 'Dear', v: 55 }, mean: 45, total: 30 })).toMatchObject({ partsA: 2, partsB: 1, amountA: 20 });
  });
});

describe('methods: the shortcut and the long way agree', () => {
  const cases = [
    ['fractionOf', { num: 3, den: 8, whole: 40 }, 15],
    ['compareFractions', { a: [3, 5], b: [5, 8] }, 5 / 8],
    ['decimalToFraction', { decimal: 0.375 }, 0.375],
    ['percentOfWhole', { part: 9, whole: 20 }, 45],
    ['percentOfWhole', { part: 42, whole: 60 }, 70],
    ['multiplyTrick', { a: 43, b: 11, trick: 'x11' }, 473],
    ['multiplyTrick', { a: 87, b: 11, trick: 'x11' }, 957],
    ['multiplyTrick', { a: 35, b: 35, trick: 'end5' }, 1225],
    ['multiplyTrick', { a: 98, b: 97, trick: 'near100' }, 9506],
    ['multiplyTrick', { a: 23, b: 14, trick: 'split' }, 322],
    ['squareRoot', { n: 1764 }, 42],
    ['squareRoot', { n: 4489 }, 67],
    ['divisibleBy', { n: 7425, by: 9 }, 1],
    ['divisibleBy', { n: 7426, by: 3 }, 0],
    ['divisibleBy', { n: 9152, by: 8 }, 1],
    ['divisibleBy', { n: 2728, by: 11 }, 1],
    ['hcfLcm', { a: 12, b: 18, want: 'lcm' }, 36],
    ['hcfLcm', { a: 12, b: 18, want: 'hcf' }, 6],
    ['remainderOf', { terms: [47, 38], by: 5 }, 0],
    ['remainderOf', { terms: [23, 19], by: 6, op: 'product' }, 5],
    ['unitDigit', { base: 7, power: 23 }, 3],
    ['unitDigit', { base: 4, power: 10 }, 6],
    ['percentOf', { pct: 15, of: 360 }, 54],
    ['percentOf', { pct: 2.5, of: 4800 }, 120],
    ['percentChange', { from: 96, to: 102 }, 6.25],
    ['percentChange', { from: 12000, pct: 5 }, 12600],
    ['successive', { steps: [10, 10] }, 21],
    ['successive', { steps: [20, -20] }, -4],
    ['profitLoss', { cp: 400, sp: 460, find: 'pct' }, 15],
    ['profitLoss', { cp: 1250, pct: -8, find: 'sp' }, 1150],
    ['profitLoss', { sp: 690, pct: 15, find: 'cp' }, 600],
    ['discount', { mp: 1500, pct: 12, find: 'sp' }, 1320],
    ['discount', { mp: 1200, sp: 1020, find: 'pct' }, 15],
    ['discount', { sp: 552, pct: 8, find: 'mp' }, 600],
    ['proportion', { a: 4, b: 3, c: 72 }, 54],
    ['share', { total: 720, parts: [5, 3] }, 450],
    ['average', { values: [45, 60, 30, 85, 50] }, 54],
    ['agesSumDiff', { sum: 40, diff: 6 }, 23],
    ['ageShift', { age: 20, ago: 5, later: 7 }, 32],
    ['alligation', { a: 40, b: 55, mean: 45, total: 30 }, 20],
    ['workTogether', { days: [6, 3] }, 2],
    ['workTogether', { days: [10, 15] }, 6],
  ];
  it.each(cases)('%s %j', (name, args, want) => {
    const r = METHODS[name](args);
    expect(same(r.answer, want), `${r.answer}`).toBe(true);
    expect(same(r.check, want), `long way ${r.check}`).toBe(true);
    expect(r.short.length).toBeGreaterThan(0);
    expect(r.long.length).toBeGreaterThan(0);
    expect(r.text).toBeTruthy();
  });
  it('a step shortcut carries its seconds', () => {
    const sc = shortcutOf({ shortcut: { name: 'workTogether', args: { days: [6, 3] }, short: 10, long: 40 } });
    expect(sc).toMatchObject({ answer: 2, text: '2 days', shortSeconds: 10, longSeconds: 40 });
    expect(sc.short[0]).toBe('LCM(6, 3) = 6 units of work');
    expect(sc.long.join(' ')).toContain('1/6 + 1/3 = 1/2');
    expect(methodOf({ name: 'nothing' })).toBeNull();
  });
});

describe('player', () => {
  const lesson = {
    steps: [
      { label: 'concept', view: { kind: 'wall', workers: [{ name: 'R', days: 6 }], day: 0 }, play: { day: [1, 3] } },
      { label: 'guess', view: { day: 0 }, guess: { question: 'q', options: ['1', '2'], answer: 0 }, reveal: { play: { day: [1, 2] } } },
      { label: 'concept', view: { kind: 'bars', rows: [{ parts: 4, shaded: 1 }] } },
    ],
  };
  it('plays ranges, lays a view over the one before and starts fresh with a new kind', () => {
    expect(rangeOf([1, 3])).toEqual([1, 2, 3]);
    expect(rangeOf([0, 1, 0.5])).toEqual([0, 0.5, 1]);
    expect(setPath({ rows: [{ shaded: 0 }] }, 'rows.0.shaded', 2).rows[0].shaded).toBe(2);
    expect(stepBase({ kind: 'wall', day: 3, who: 'R' }, { day: 0 })).toEqual({ kind: 'wall', day: 0, who: 'R' });
    expect(playViews({ kind: 'x' }, { day: [1, 2] }).map((v) => v.day)).toEqual([1, 2]);
    const st = aptStates(lesson);
    expect(st[0].pre.day).toBe(3);
    expect(st[1].before.day).toBe(3);
    expect(st[1].pre.day).toBe(0);
    expect(st[1].end.day).toBe(2);
    expect(st[2].end.kind).toBe('bars');
    expect(APT_PLAYER.frames(st[1].before, lesson.steps[1], false)).toHaveLength(1);
    expect(APT_PLAYER.frames(st[1].before, lesson.steps[1], true).map((f) => f.s.day)).toEqual([0, 1, 2]);
    expect(APT_PLAYER.reveal(st[1].pre, lesson.steps[1]).map((f) => f.s.day)).toEqual([1, 2]);
  });
});

describe('Try it', () => {
  const tr = { answer: 6, wrong: [{ value: 12.5, text: 'averaged' }, { value: 25, text: 'added' }], hint: 'hint' };
  it('reads numbers the way students type them', () => {
    expect(readNumber('6')).toBe(6);
    expect(readNumber(' 6 days ')).toBe(6);
    expect(readNumber('12.5')).toBe(12.5);
    expect(readNumber('1/2')).toBe(0.5);
    expect(readNumber('₹1,200')).toBe(1200);
    expect(readNumber('45%')).toBe(45);
    expect(readNumber('six')).toBeNull();
  });
  it('says right, or the listed wrong answer feedback, or the hint', () => {
    expect(judgeTry(tr, '6')).toEqual({ right: true, feedback: null });
    expect(judgeTry(tr, '6.0 days').right).toBe(true);
    expect(judgeTry(tr, '12.5').feedback).toBe('averaged');
    expect(judgeTry(tr, '25').feedback).toBe('added');
    expect(judgeTry(tr, '7').feedback).toBe('hint');
    expect(judgeTry(tr, 'abc').notNumber).toBe(true);
    const opt = { options: ['a', 'b', 'c'], answer: 1, wrong: [{ option: 0, text: 'not a' }], hint: 'h' };
    expect(judgeTry(opt, 1).right).toBe(true);
    expect(judgeTry(opt, 0).feedback).toBe('not a');
    expect(judgeTry(opt, 2).feedback).toBe('h');
  });
});
