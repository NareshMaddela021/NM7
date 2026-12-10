// nm7 Courses, Aptitude visually, chapters 4 to 7: the scenes (shifts, legs, picks) work out their own numbers, and
// every method gives the same answer both ways for typical and edge inputs. Fake data only.
import { describe, expect, it } from 'vitest';
import { METHODS, SCENES, methodOf, sceneOf } from './index';
import { same } from './num';

const both = (name, args) => {
  const r = methodOf({ name, args });
  expect(r, name).toBeTruthy();
  expect(same(r.answer, r.check), `${name}: ${r.answer} vs ${r.check}`).toBe(true);
  expect(r.short.length && r.long.length).toBeTruthy();
  return r;
};

describe('shifts scene', () => {
  const v = { kind: 'shifts', workers: [{ name: 'Arjun', days: 10 }, { name: 'Neha', days: 15 }], phases: [{ who: ['Arjun', 'Neha'], days: 4 }, { who: ['Neha'] }] };
  it('works the stages out from the days', () => {
    expect(SCENES.shifts.check(v)).toEqual([]);
    const d = sceneOf({ ...v, day: 4 });
    expect(d.values).toMatchObject({ total: 30, days: 9, more: 5, done: 20, left: 10, 'units.Arjun': 12, 'units.Neha': 18 });
    expect(d.owner).toHaveLength(20);
    expect(sceneOf({ ...v, day: 9 }).tracker).toContainEqual(['Finished in', '9 days']);
  });
  it('shares pay by the units each one did', () => {
    const d = sceneOf({ kind: 'shifts', workers: [{ name: 'Ramu', days: 6 }, { name: 'Somu', days: 12 }], pay: 3600, day: 4 });
    expect(d.values['pay.Ramu']).toBe(2400);
    expect(d.tracker).toContainEqual(["Somu's pay", '₹1,200']);
  });
  it('catches bad data', () => {
    expect(SCENES.shifts.check({ workers: [{ name: 'A', days: 7 }, { name: 'B', days: 11 }] })).not.toEqual([]);
    expect(SCENES.shifts.check({ ...v, phases: [{ who: ['Zara'] }] })).not.toEqual([]);
    expect(SCENES.shifts.check({ ...v, phases: [{ who: ['Neha'] }, { who: ['Arjun'], days: 2 }] })).not.toEqual([]);
  });
});

describe('legs scene', () => {
  it('gives total over total, not the middle of the speeds', () => {
    const v = { kind: 'legs', legs: [{ label: 'Going', km: 120, speed: 60 }, { label: 'Back', km: 120, speed: 40 }] };
    expect(SCENES.legs.check(v)).toEqual([]);
    expect(sceneOf(v).values).toMatchObject({ distance: 240, time: 5, average: 48, mean: 50 });
    expect(sceneOf({ ...v, upto: 1 }).tracker).toEqual([['Distance', '120 km'], ['Time', '2 hours']]);
    expect(SCENES.legs.check({ legs: [] })).not.toEqual([]);
  });
});

describe('picks scene', () => {
  it('lists the picks in order and groups them', () => {
    const v = { kind: 'picks', items: ['Ravi', 'Sita', 'Arun', 'Meena'], r: 2, group: true };
    expect(SCENES.picks.check(v)).toEqual([]);
    const d = sceneOf(v);
    expect(d.values).toMatchObject({ orders: 12, groups: 6, each: 2 });
    expect(d.groups.every((g) => g.picks.length === 2)).toBe(true);
    expect(sceneOf({ ...v, r: 3 }).values.groups).toBe(4);
    expect(SCENES.picks.check({ items: ['a', 'b', 'c', 'd', 'e', 'f'], r: 4 })).not.toEqual([]);
  });
});

describe('chapter 4 to 7 methods agree both ways', () => {
  it('time and work', () => {
    expect(both('workLeaves', { days: [10, 15], leaves: 0, after: 4 }).answer).toBe(5);
    expect(both('workLeaves', { days: [20, 30], leaves: 0, after: 6 }).answer).toBe(15);
    expect(both('workLeaves', { days: [12, 18], leaves: 1, after: 3 }).answer).toBe(7);
    expect(both('pipesNet', { hours: [6, 12, 8], out: [false, false, true] }).answer).toBe(8);
    expect(both('pipesNet', { hours: [12, 15, 20], out: [false, false, true] }).answer).toBe(10);
    expect(both('wagesShare', { days: [10, 15], pay: 1800 }).answer).toBe(1080);
    expect(both('wagesShare', { days: [10, 15], pay: 1800, who: 1 }).text).toBe('₹720');
  });
  it('speed, distance and time', () => {
    expect(both('sdt', { distance: 240, speed: 60, find: 'time' }).answer).toBe(4);
    expect(both('sdt', { distance: 7, speed: 3, find: 'time' }).answer).toBeCloseTo(7 / 3);
    expect(both('sdt', { speed: 36, time: 25 / 60, find: 'distance' }).answer).toBeCloseTo(15);
    expect(both('sdt', { distance: 330, time: 5.5, find: 'speed' }).answer).toBe(60);
    expect(both('speedUnits', { kmh: 72 }).answer).toBe(20);
    expect(both('speedUnits', { ms: 15 }).answer).toBe(54);
    expect(both('averageSpeed', { speeds: [60, 40] }).answer).toBe(48);
    expect(both('relativeMeet', { speeds: [4, 5], gap: 18 }).answer).toBe(2);
    expect(both('relativeMeet', { speeds: [60, 40], gap: 20, dir: 'same' }).text).toBe('1 hour');
    expect(both('trainCross', { length: 150, speed: 54, platform: 250 }).answer).toBeCloseTo(80 / 3);
    expect(both('trainCross', { length: 100, speed: 72, other: { length: 150, speed: 54, dir: 'same' } }).answer).toBe(50);
    expect(both('boatSpeeds', { boat: 8, stream: 2, km: 15, dir: 'up' }).answer).toBe(2.5);
    expect(both('boatSpeeds', { down: 18, up: 12, want: 'boat' }).answer).toBe(15);
  });
  it('interest', () => {
    expect(both('simpleInterest', { principal: 5000, rate: 8, years: 3 }).answer).toBe(1200);
    expect(both('simpleInterest', { principal: 15000, rate: 10, years: 0.75 }).answer).toBe(1125);
    expect(both('compoundInterest', { principal: 10000, rate: 10, years: 2 }).answer).toBe(2100);
    expect(both('compoundInterest', { principal: 15000, rate: 7, years: 1 }).answer).toBe(1050);
    expect(both('compoundInterest', { principal: 5000, rate: 20, years: 2, find: 'amount' }).answer).toBe(7200);
    expect(both('ciSiDiff', { principal: 20000, rate: 5, years: 2 }).answer).toBe(50);
    expect(both('ciSiDiff', { principal: 8000, rate: 5, years: 3 }).answer).toBe(61);
  });
  it('counting and chance', () => {
    expect(both('countWays', { choices: [3, 4] }).answer).toBe(12);
    expect(both('permutations', { n: 5, r: 5 }).answer).toBe(120);
    expect(both('permutations', { n: 10, r: 3 }).answer).toBe(720);
    expect(both('combinations', { n: 12, r: 2 }).answer).toBe(66);
    expect(both('chance', { view: { mode: 'cards', rule: { rank: 'K' } } }).text).toBe('1/13');
    expect(both('chance', { view: { mode: 'coins', coins: 3, rule: { atLeast: 1 } } }).text).toBe('7/8');
  });
  it('every chapter 4 to 7 method is registered', () => {
    for (const n of ['workLeaves', 'pipesNet', 'wagesShare', 'sdt', 'speedUnits', 'averageSpeed', 'relativeMeet', 'trainCross', 'boatSpeeds', 'simpleInterest', 'compoundInterest', 'ciSiDiff', 'countWays', 'permutations', 'combinations', 'chance']) expect(typeof METHODS[n], n).toBe('function');
  });
});
