// @vitest-environment happy-dom
// nm7 Courses, Aptitude visually: every scene kind draws from its data (bars, ratio, change, numbers, levels, ages,
// alligation, wall with badges, tank with a leak, trains and boats, SI vs CI money, counting tree / dice / cards /
// coins, family tree, compass, seats, charts); the tracker shows the scene's own values and the Shortcut panel shows
// both ways with the same answer. New words list. Fake data only.
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import AptScene, { VIEWS } from './AptScene';
import NewWords from './NewWords';
import { SCENES } from '../../../../lib/lessons/apt';
import { ct } from '../../../../lib/lessons/strings';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const t = ct('en');
let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const draw = (frame, step = {}) => act(() => { root.render(<AptScene frame={frame} step={step} t={t} />); });
const tracker = () => Object.fromEntries([...q('ax-tracker').querySelectorAll('.ax-var')].map((d) => [d.querySelector('dt').textContent, d.querySelector('dd').textContent]));

beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

const SAMPLES = {
  bars: [{ kind: 'bars', rows: [{ label: 'Pizza', parts: 8, shaded: 3 }], show: ['fraction'] }, 'ax-bar'],
  ratio: [{ kind: 'ratio', total: 720, people: [{ name: 'Anil', parts: 5 }, { name: 'Bina', parts: 3 }], unit: '₹' }, 'ax-ratio'],
  change: [{ kind: 'change', start: 200, unit: '₹', steps: [{ pct: 10 }, { pct: -10 }] }, 'ax-change'],
  numbers: [{ kind: 'numbers', mode: 'groups', n: 17, size: 5 }, 'ax-groups'],
  levels: [{ kind: 'levels', values: [{ label: 'Mon', v: 4 }, { label: 'Tue', v: 8 }, { label: 'Wed', v: 9 }], level: true }, 'ax-levels'],
  ages: [{ kind: 'ages', shift: 5, people: [{ name: 'Ravi', age: 30 }, { name: 'Sita', age: 10 }] }, 'ax-ages'],
  alligation: [{ kind: 'alligation', a: { label: 'Rice A', v: 40 }, b: { label: 'Rice B', v: 55 }, mean: 45 }, 'ax-alligation'],
  wall: [{ kind: 'wall', workers: [{ name: 'Ravi', days: 6 }, { name: 'Asha', days: 3 }], day: 1 }, 'ax-wall'],
  tank: [{ kind: 'tank', pipes: [{ name: 'A', hours: 4 }, { name: 'Leak', hours: 12, out: true }], hour: 3 }, 'ax-tank'],
  move: [{ kind: 'move', mode: 'train', kmh: true, a: { name: 'Express', speed: 54, length: 120 }, b: { name: 'Goods', speed: 36, length: 130 }, t: 4 }, 'ax-move'],
  money: [{ kind: 'money', principal: 10000, rate: 10, years: 3, year: 2 }, 'ax-money'],
  count: [{ kind: 'count', mode: 'dice', dice: 2, rule: { sum: 7 }, chance: true }, 'ax-dice'],
  family: [{ kind: 'family', people: [{ id: 'a', name: 'Mohan', sex: 'm' }, { id: 'b', name: 'Lata', sex: 'f' }, { id: 'c', name: 'Asha', sex: 'f' }], couples: [['a', 'b']], kids: [['a', 'c']], ask: { of: 'c', who: 'b' } }, 'ax-family'],
  compass: [{ kind: 'compass', moves: [{ go: 'N', km: 3 }, { turn: 'right', km: 4 }] }, 'ax-compass'],
  seats: [{ kind: 'seats', shape: 'round', seats: ['A', 'B', 'C', 'D', 'E'], ask: { who: 'A', side: 'left' } }, 'ax-seats'],
  chart: [{ kind: 'chart', type: 'pie', title: 'Spend', labels: ['Rent', 'Food', 'Other'], series: [{ name: 'Spend', values: [50, 30, 20] }], focus: 'Food' }, 'ax-chart'],
};

describe('every scene kind draws', () => {
  it('has a drawing for every scene kind', () => {
    expect(Object.keys(VIEWS).sort()).toEqual(Object.keys(SCENES).sort());
  });
  it.each(Object.entries(SAMPLES))('%s', (kind, [frame, testid]) => {
    expect(SCENES[kind].check(frame)).toEqual([]);
    draw(frame);
    expect(q(testid), testid).toBeTruthy();
    expect(q('ax-tracker')).toBeTruthy();
  });
  it('shows the values the scene works out', () => {
    draw(SAMPLES.wall[0]);
    expect(tracker()).toMatchObject({ Day: '1', 'Work done': '3 of 6 units', Together: '3 units a day' });
    expect(q('ax-badge-Asha').textContent).toContain('Asha: 2 strips a day');
    expect(host.querySelectorAll('.ax-strip[data-on]')).toHaveLength(3);
    draw(SAMPLES.tank[0]);
    expect(tracker()).toMatchObject({ Water: '6 of 12 units', 'Each hour': '+2 units' });
    draw(SAMPLES.count[0]);
    expect(host.querySelectorAll('.ax-die[data-on]')).toHaveLength(6);
    expect(tracker()).toMatchObject({ 'All outcomes': '36', Wanted: '6', Chance: '1/6' });
    draw(SAMPLES.compass[0]);
    expect(tracker()['Straight back']).toBe('5 km');
    draw(SAMPLES.seats[0]);
    expect(tracker()['left of A']).toBe('B');
    draw(SAMPLES.chart[0]);
    expect(q('ax-chart').textContent).toContain('Food: 30%');
    draw(SAMPLES.move[0]);
    expect(tracker()['Closing speed']).toBe('15 + 10 = 25 m/s');
    draw(SAMPLES.family[0]);
    expect(tracker()['Lata to Asha']).toBe('mother');
  });
  it('shows the Shortcut vs long way panel with the same answer both ways', () => {
    draw(SAMPLES.wall[0], { shortcut: { name: 'workTogether', args: { days: [6, 3], names: ['Ravi', 'Asha'] }, short: 10, long: 40 } });
    const p = q('ax-shortcut');
    expect(p.textContent).toContain('LCM(6, 3) = 6 units of work');
    expect(p.textContent).toContain('1/6 + 1/3 = 1/2');
    expect(p.textContent).toContain('about 10 s');
    expect(q('ax-same').textContent).toBe('Same answer both ways: 2 days');
  });
  it('lists New words', () => {
    act(() => { root.render(<NewWords words={[{ word: 'Rate', means: 'Work in one day.' }]} t={t} />); });
    expect(q('ax-newwords').textContent).toContain('Rate');
    expect(q('ax-newwords').textContent).toContain('Work in one day.');
  });
});
