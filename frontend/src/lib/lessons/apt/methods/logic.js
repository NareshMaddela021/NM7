// Aptitude methods for logical reasoning (chapter 8, A3), each worked two ways (compared in aptLessons.test.js):
//   relationOf  walk the sentence link by link on the family tree, against a tree built from the sentence's links only;
//   walkHome    east-west and north-south totals, against walking every leg on a grid;
//   seatSolve   clues in a smart order, each leaving fewer orders, against trying every order with all the clues;
//   syllogism   the pictures (parts of the circles with members) that fit the statements, against every way five
//               people can belong to the groups.
import { show } from '../num.js';
import { COMPASS_NAMES, familyGraph, relation } from '../scenes/reasoning.js';
import { judge, sayStatement, VERDICT } from '../scenes/venn.js';

const done = (answer, unit, short, long, check, text) => ({ answer, unit, text: text ?? `${show(answer)}${unit ? ` ${unit}` : ''}`, short, long, check });
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);

/* ---------- blood relations ---------- */
const LINK = {
  father: ['up', 'm'], mother: ['up', 'f'], son: ['down', 'm'], daughter: ['down', 'f'], brother: ['side', 'm'],
  sister: ['side', 'f'], husband: ['wed', 'm'], wife: ['wed', 'f'], 'only son': ['down', 'm', true], 'only daughter': ['down', 'f', true],
};

/** A tree with only the links of a sentence: start, then each link word ("father", "only son") from the last person. */
export function chainTree(startSex, chain) {
  const people = [{ id: 'p0', name: 'p0', sex: startSex }];
  const couples = [];
  const kids = [];
  const parentOf = {};
  let cur = 'p0';
  let came = null; // the person we stepped up from (an "only son" going back down is that same person)
  chain.forEach((word, k) => {
    const [dir, sex, only] = LINK[word];
    const id = `p${k + 1}`;
    if (dir === 'down' && only && came && people.find((p) => p.id === came).sex === sex) { cur = came; came = null; return; }
    people.push({ id, name: id, sex });
    if (dir === 'up') { kids.push([id, cur]); parentOf[cur] = id; came = cur; } else if (dir === 'down') { kids.push([cur, id]); parentOf[id] = cur; came = null; } else if (dir === 'wed') { couples.push([cur, id]); came = null; } else {
      if (!parentOf[cur]) { const hid = `h${k}`; people.push({ id: hid, name: hid, sex: 'm' }); kids.push([hid, cur]); parentOf[cur] = hid; }
      kids.push([parentOf[cur], id]); parentOf[id] = parentOf[cur]; came = null;
    }
    cur = id;
  });
  return { view: { people, couples, kids }, start: 'p0', end: cur };
}

/** How `who` is related to `of` on a tree, with the sentence's links from `of` (chain) worked the second way. */
export function relationOf({ people, couples = [], kids = [], of, who, chain }) {
  const view = { people, couples, kids };
  const g = familyGraph(view);
  const name = (id) => g.people[id]?.name || id;
  const answer = relation(view, of, who) || 'not related';
  const short = [`Start at ${name(of)}`];
  let cur = of;
  for (const word of chain) {
    const [dir, sex] = LINK[word];
    const pool = dir === 'up' ? g.par(cur) : dir === 'down' ? g.kids(cur) : dir === 'side' ? g.sibs(cur) : [g.spouse[cur]];
    const next = pool.filter(Boolean).find((x) => g.people[x]?.sex === sex);
    short.push(`${name(cur)}'s ${word}: ${name(next)}`);
    cur = next;
  }
  short.push(`So ${name(who)} is ${name(of)}'s ${answer}`);
  const t = chainTree(g.people[of].sex, chain);
  const check = relation(t.view, t.start, t.end) || 'not related';
  const long = [`Draw only the links in the sentence: ${name(of)}, then ${chain.join(', then ')}`, `Read the small tree: the last person is ${name(of)}'s ${check}`];
  return done(answer, '', short, long, check, cap(answer));
}

/* ---------- directions ---------- */
const ORDER = ['N', 'E', 'S', 'W'];
const STEP = { N: [0, 1], E: [1, 0], S: [0, -1], W: [-1, 0] };
const FULL = { N: 'north', E: 'east', S: 'south', W: 'west' };

function walk(start, moves) {
  let face = start || 'N';
  let x = 0;
  let y = 0;
  for (const m of moves) {
    if (m.go) face = m.go;
    else if (m.turn === 'right') face = ORDER[(ORDER.indexOf(face) + 1) % 4];
    else if (m.turn === 'left') face = ORDER[(ORDER.indexOf(face) + 3) % 4];
    else if (m.turn === 'back') face = ORDER[(ORDER.indexOf(face) + 2) % 4];
    x += STEP[face][0] * m.km;
    y += STEP[face][1] * m.km;
  }
  return { x, y, face };
}
const sideOf = (x, y) => {
  if (!x && !y) return 'start';
  const ang = (Math.atan2(x, y) * 180) / Math.PI;
  return COMPASS_NAMES[['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'][Math.round(((ang + 360) % 360) / 45) % 8]];
};

/** Where a walk ends: want 'distance' (straight back, km) or 'from' (which way the end is from the start). */
export function walkHome({ start = 'N', moves, want = 'distance', unit = 'km' }) {
  const { x, y } = walk(start, moves);
  const d = Math.hypot(x, y);
  const ew = `${show(Math.abs(x))} ${unit} ${x >= 0 ? 'east' : 'west'}`;
  const ns = `${show(Math.abs(y))} ${unit} ${y >= 0 ? 'north' : 'south'}`;
  const short = [`East-west: ${ew}`, `North-south: ${ns}`];
  // the long way: every leg on a grid, one point after another
  let face = start;
  let px = 0;
  let py = 0;
  const long = moves.map((m, k) => {
    if (m.go) face = m.go;
    else face = ORDER[(ORDER.indexOf(face) + { right: 1, left: 3, back: 2, none: 0 }[m.turn]) % 4];
    px += STEP[face][0] * m.km;
    py += STEP[face][1] * m.km;
    return `Leg ${k + 1}: ${show(m.km)} ${unit} ${FULL[face]}, now at (${show(px)}, ${show(py)})`;
  });
  if (want === 'from') {
    const side = sideOf(x, y);
    short.push(`The end is ${side} of the start`);
    const check = sideOf(px, py);
    long.push(`(${show(px)}, ${show(py)}) from (0, 0): ${check}`);
    return done(side, '', short, long, check, side);
  }
  short.push(`Straight line: square root of (${show(Math.abs(x))} x ${show(Math.abs(x))} + ${show(Math.abs(y))} x ${show(Math.abs(y))}) = ${show(d)} ${unit}`);
  const check = Math.sqrt(px * px + py * py);
  long.push(`From (0, 0) to (${show(px)}, ${show(py)}): square root of ${show(px * px + py * py)} = ${show(check)} ${unit}`);
  return done(d, unit, short, long, check);
}

/* ---------- seating ---------- */
function perms(list) {
  if (list.length <= 1) return [list];
  return list.flatMap((x, k) => perms([...list.slice(0, k), ...list.slice(k + 1)]).map((p) => [x, ...p]));
}
/** All orders of the names (a round table: the first name stays in seat 1, as turning the table changes nothing). */
const orders = (names, round) => (round ? perms(names.slice(1)).map((p) => [names[0], ...p]) : perms(names));

export function sayClue(c) {
  const [k, a, b, x] = c;
  return {
    at: `${a} in seat ${b} from your left`, left: `${a} immediately left of ${b}`, right: `${a} immediately right of ${b}`,
    end: `${a} at an end`, notEnd: `${a} not at an end`, next: `${a} next to ${b}`, notNext: `${a} not next to ${b}`,
    between: `${a} between ${b} and ${x}`, gap: `${x} between ${a} and ${b}`, opposite: `${a} opposite ${b}`,
  }[k];
}

/** Does an order fit a clue? left: the seat step to a person's left (+1 or -1). */
function fits(order, c, round, left) {
  const n = order.length;
  const at = (x) => order.indexOf(x);
  const wrap = (k) => (round ? ((k % n) + n) % n : k);
  const dist = (p, q) => { const d = Math.abs(p - q); return round ? Math.min(d, n - d) : d; };
  const [kind, a, b, x] = c;
  if (kind === 'at') return at(a) === b - 1;
  if (kind === 'left') return wrap(at(b) + left) === at(a);
  if (kind === 'right') return wrap(at(b) - left) === at(a);
  if (kind === 'end') return !round && (at(a) === 0 || at(a) === n - 1);
  if (kind === 'notEnd') return !round && at(a) !== 0 && at(a) !== n - 1;
  if (kind === 'next') return dist(at(a), at(b)) === 1;
  if (kind === 'notNext') return dist(at(a), at(b)) !== 1;
  if (kind === 'between') return dist(at(a), at(b)) === 1 && dist(at(a), at(x)) === 1;
  if (kind === 'gap') return dist(at(a), at(b)) - 1 === x;
  if (kind === 'opposite') return round && dist(at(a), at(b)) === n / 2;
  return false;
}
const leftStepOf = (shape, facing) => (shape === 'round' ? (facing === 'out' ? -1 : 1) : facing === 'south' ? 1 : -1);

/** Who sits n seats to the left or right of someone, once the clues fix the order. */
export function seatSolve({ names, shape = 'row', facing = 'north', clues, ask }) {
  const round = shape === 'round';
  const L = leftStepOf(shape, facing);
  const all = orders(names, round);
  const short = [];
  let left = all;
  for (const c of clues) {
    left = left.filter((o) => fits(o, c, round, L));
    short.push(`${sayClue(c)}: ${left.length} ${left.length === 1 ? 'order' : 'orders'} left`);
  }
  const seatOf = (order) => {
    const n = order.length;
    let k = order.indexOf(ask.who) + (ask.side === 'left' ? L : -L) * (ask.n || 1);
    if (round) k = ((k % n) + n) % n;
    return order[k] || 'nobody';
  };
  const answer = left.length === 1 ? seatOf(left[0]) : 'cannot be told';
  const where = `${ask.n > 1 ? `${ask.n} seats ` : 'immediately '}${ask.side} of ${ask.who}`;
  short.push(`${round ? 'Round the table' : 'From your left'}: ${left[0] ? left[0].join(', ') : 'none'}; ${where}: ${answer}`);
  const every = all.filter((o) => clues.every((c) => fits(o, c, round, L)));
  const check = every.length === 1 ? seatOf(every[0]) : 'cannot be told';
  const long = [`Try all ${all.length} orders against every clue`, `${every.length} ${every.length === 1 ? 'fits' : 'fit'}: ${every.map((o) => o.join(', ')).join(' / ') || 'none'}`, `${cap(where)}: ${check}`];
  return done(answer, '', short, long, check, answer);
}

/* ---------- syllogisms ---------- */
const SAY_TWO = { '11': 'Both follow', '10': 'Only I follows', '01': 'Only II follows', '00': 'Neither follows' };
const worldCache = new Map();

/** For each conclusion, true when it holds in every way 5 people can belong to the groups (each group has someone). */
function byWorlds(sets, statements, tests) {
  const key = JSON.stringify([sets, statements, tests]);
  if (worldCache.has(key)) return worldCache.get(key);
  const idx = Object.fromEntries(sets.map((s, k) => [s, k]));
  const kinds = 1 << sets.length;
  const people = 5;
  const ok = tests.map(() => true);
  const truth = (s, w) => {
    const a = 1 << idx[s.a];
    const b = 1 << idx[s.b];
    if (s.q === 'all') return w.every((p) => !(p & a) || p & b);
    if (s.q === 'no') return !w.some((p) => p & a && p & b);
    if (s.q === 'some') return w.some((p) => p & a && p & b);
    return w.some((p) => p & a && !(p & b));
  };
  for (let m = 0; m < kinds ** people; m += 1) {
    const w = [];
    let r = m;
    for (let k = 0; k < people; k += 1) { w.push(r % kinds); r = Math.floor(r / kinds); }
    if (!sets.every((_, k) => w.some((p) => p & (1 << k)))) continue;
    if (!statements.every((s) => truth(s, w))) continue;
    tests.forEach((t, k) => { if (!truth(t, w)) ok[k] = false; });
  }
  worldCache.set(key, ok);
  return ok;
}

/** Which conclusions follow from the statements (one conclusion: Follows / Does not follow; two: Only I follows ...). */
export function syllogism({ sets, statements, tests }) {
  const verdicts = tests.map((t) => judge(sets, statements, t));
  const say = (flags) => (tests.length === 1 ? (flags[0] ? VERDICT.yes : VERDICT.no) : SAY_TWO[flags.map((f) => (f ? 1 : 0)).join('')]);
  const label = (k) => (tests.length === 1 ? 'The conclusion' : ['I', 'II'][k]);
  const short = [`Draw the statements: ${statements.map(sayStatement).join('; ')}`];
  verdicts.forEach((j, k) => short.push(`${label(k)} (${sayStatement(tests[k])}): ${j.follows ? 'true in every picture that fits' : 'one picture fits and breaks it'}`));
  const answer = say(verdicts.map((j) => j.follows));
  const ok = byWorlds(sets, statements, tests);
  const long = [`Fill the groups with 5 people in every possible way that keeps the statements true`];
  ok.forEach((f, k) => long.push(`${label(k)}: ${f ? 'true every time' : 'false at least once'}`));
  const check = say(ok);
  return done(answer, '', short, long, check, answer);
}

export const METHODS = { relationOf, walkHome, seatSolve, syllogism };
