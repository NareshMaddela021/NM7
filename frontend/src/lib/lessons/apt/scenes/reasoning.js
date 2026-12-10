// Aptitude scenes for logical reasoning: family (a family tree from couples and children; the asked relation is
// worked out from the links), compass (a walk with turns; where you end up, how far from the start and which way you
// face), seats (people in a row or round a table; who sits to someone's left or right, from the order and the way they
// face). The answers shown come from the view's own data, never typed in.
import { show } from '../num.js';

/* ---------- family ---------- */
const WORD = {
  spouse: ['husband', 'wife'], parent: ['father', 'mother'], child: ['son', 'daughter'], sibling: ['brother', 'sister'],
  grandparent: ['grandfather', 'grandmother'], grandchild: ['grandson', 'granddaughter'], pibling: ['uncle', 'aunt'],
  nibling: ['nephew', 'niece'], cousin: ['cousin', 'cousin'], parentInLaw: ['father-in-law', 'mother-in-law'],
  siblingInLaw: ['brother-in-law', 'sister-in-law'], childInLaw: ['son-in-law', 'daughter-in-law'],
};

export function familyGraph(v) {
  const people = Object.fromEntries((v.people || []).map((p) => [p.id, p]));
  const spouse = {};
  for (const [a, b] of v.couples || []) { spouse[a] = b; spouse[b] = a; }
  const parents = {};
  for (const [p, c] of v.kids || []) {
    parents[c] = parents[c] || new Set();
    parents[c].add(p);
    if (spouse[p]) parents[c].add(spouse[p]);
  }
  const par = (x) => [...(parents[x] || [])];
  const kids = (x) => Object.keys(parents).filter((c) => parents[c].has(x));
  const sibs = (x) => [...new Set(par(x).flatMap(kids))].filter((s) => s !== x);
  return { people, spouse, par, kids, sibs };
}

/** How `who` is related to `of` ("Asha is Ravi's sister": relation(of = Ravi, who = Asha) = sister), or null. */
export function relation(v, of, who) {
  const g = familyGraph(v);
  const sex = g.people[who]?.sex === 'f' ? 1 : 0;
  const is = (kind) => WORD[kind][sex];
  const inList = (list) => list.includes(who);
  if (g.spouse[of] === who) return is('spouse');
  if (inList(g.par(of))) return is('parent');
  if (inList(g.kids(of))) return is('child');
  if (inList(g.sibs(of))) return is('sibling');
  if (inList(g.par(of).flatMap(g.par))) return is('grandparent');
  if (inList(g.kids(of).flatMap(g.kids))) return is('grandchild');
  const piblings = g.par(of).flatMap(g.sibs);
  if (inList(piblings) || inList(piblings.map((x) => g.spouse[x]).filter(Boolean))) return is('pibling');
  const nibs = [...g.sibs(of), ...(g.spouse[of] ? g.sibs(g.spouse[of]) : [])].flatMap(g.kids);
  if (inList(nibs)) return is('nibling');
  if (inList(piblings.flatMap(g.kids))) return is('cousin');
  if (g.spouse[of] && inList(g.par(g.spouse[of]))) return is('parentInLaw');
  if (inList(g.sibs(of).map((x) => g.spouse[x]).filter(Boolean)) || (g.spouse[of] && inList(g.sibs(g.spouse[of])))) return is('siblingInLaw');
  if (inList(g.kids(of).map((x) => g.spouse[x]).filter(Boolean))) return is('childInLaw');
  return null;
}

const family = {
  compute(v) {
    const g = familyGraph(v);
    // generation: 0 for people with no parents in the tree (and their spouses), then one more per level down
    const gen = {};
    const setGen = (id, n) => {
      if (gen[id] !== undefined && gen[id] >= n) return;
      gen[id] = n;
      if (g.spouse[id] !== undefined && (gen[g.spouse[id]] === undefined || gen[g.spouse[id]] < n)) setGen(g.spouse[id], n);
      for (const c of g.kids(id)) setGen(c, n + 1);
    };
    for (const p of v.people || []) if (!g.par(p.id).length) setGen(p.id, gen[p.id] || 0);
    const rows = [];
    for (const p of v.people || []) (rows[gen[p.id] || 0] = rows[gen[p.id] || 0] || []).push(p);
    const values = {};
    const tracker = [['People', (v.people || []).length], ['Generations', rows.length]];
    if (v.ask) {
      const r = relation(v, v.ask.of, v.ask.who);
      values.relation = r;
      tracker.push([`${g.people[v.ask.who]?.name} to ${g.people[v.ask.of]?.name}`, r || 'not related here']);
    }
    return { rows: rows.filter(Boolean), gen, couples: v.couples || [], kids: v.kids || [], values, tracker, lit: v.ask ? [v.ask.of, v.ask.who] : [] };
  },
  check(v) {
    const out = [];
    const ids = new Set((v.people || []).map((p) => p.id));
    if (ids.size < 2 || ids.size > 12) out.push('needs 2 to 12 people');
    for (const p of v.people || []) if (!p.id || !p.name || !['m', 'f'].includes(p.sex)) out.push('each person needs id, name and sex m or f');
    for (const pair of [...(v.couples || []), ...(v.kids || [])]) if (!pair.every((x) => ids.has(x))) out.push(`${pair.join(', ')} names someone not in people`);
    if (v.ask && !(ids.has(v.ask.of) && ids.has(v.ask.who))) out.push('ask names someone not in people');
    return out;
  },
};

/* ---------- compass ---------- */
const DIRS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];
const NAME = { N: 'north', NE: 'north-east', E: 'east', SE: 'south-east', S: 'south', SW: 'south-west', W: 'west', NW: 'north-west' };
const VEC = { N: [0, 1], E: [1, 0], S: [0, -1], W: [-1, 0] };
const TURN = { right: 2, left: -2, back: 4, none: 0 };

const compass = {
  compute(v) {
    let facing = v.start || 'N';
    let x = 0;
    let y = 0;
    const moves = v.moves || [];
    const upto = v.upto === undefined ? moves.length : v.upto;
    const points = [[0, 0]];
    moves.slice(0, upto).forEach((m) => {
      if (m.go) facing = m.go;
      else if (m.turn) facing = DIRS[(DIRS.indexOf(facing) + TURN[m.turn] + 8) % 8];
      const [dx, dy] = VEC[facing];
      x += dx * m.km;
      y += dy * m.km;
      points.push([x, y]);
    });
    const distance = Math.hypot(x, y);
    let from = 'start';
    if (x || y) {
      const ang = (Math.atan2(x, y) * 180) / Math.PI; // 0 = north, clockwise
      from = NAME[DIRS[Math.round(((ang + 360) % 360) / 45) % 8]];
    }
    const values = { distance, x, y, facing: NAME[facing], from };
    const tracker = [['Steps walked', `${upto} of ${moves.length}`], ['Facing', NAME[facing]], ['From the start', `${show(Math.abs(x))} ${x >= 0 ? 'east' : 'west'}, ${show(Math.abs(y))} ${y >= 0 ? 'north' : 'south'}`]];
    if (upto === moves.length && v.straight !== false) tracker.push(['Straight back', `${show(distance)} km`]);
    return { points, facing, values, tracker };
  },
  check(v) {
    const out = [];
    if (!Array.isArray(v.moves) || !v.moves.length || v.moves.length > 8) out.push('needs 1 to 8 moves');
    for (const m of v.moves || []) {
      if (!(m.km > 0)) out.push('each move needs km > 0');
      if (m.go && !VEC[m.go]) out.push('go is N, E, S or W');
      if (m.turn && TURN[m.turn] === undefined) out.push('turn is left, right, back or none');
      if (!m.go && !m.turn) out.push('a move needs go or turn');
    }
    if (v.start && !VEC[v.start]) out.push('start is N, E, S or W');
    return out;
  },
};

/* ---------- seats ---------- */
const seats = {
  compute(v) {
    const list = v.seats || [];
    const n = list.length;
    const upto = v.upto === undefined ? n : v.upto;
    const shown = list.map((name, k) => (k < upto ? name : null));
    // a row facing north (away from you): their left is your left; facing south (towards you): their left is your
    // right. Round a table facing the centre (seats listed clockwise from above): their left is the next seat clockwise.
    const leftStep = v.shape === 'round' ? (v.facing === 'out' ? -1 : 1) : v.facing === 'south' ? 1 : -1;
    const values = {};
    const tracker = [['Seats', n], ['Placed', upto]];
    if (v.ask) {
      const at = list.indexOf(v.ask.who);
      const step = (v.ask.side === 'left' ? leftStep : -leftStep) * (v.ask.n || 1);
      let k = at + step;
      if (v.shape === 'round') k = ((k % n) + n) % n;
      const answer = k >= 0 && k < n ? list[k] : null;
      values.answer = answer;
      tracker.push([`${v.ask.n > 1 ? `${v.ask.n} seats ` : ''}${v.ask.side} of ${v.ask.who}`, answer || 'nobody (end of the row)']);
    }
    for (const [k, name] of list.entries()) values[`pos.${name}`] = k + 1;
    return { shape: v.shape || 'row', shown, facing: v.facing || (v.shape === 'round' ? 'centre' : 'north'), lit: v.ask ? [v.ask.who, values.answer] : [], values, tracker };
  },
  check(v) {
    const out = [];
    if (!Array.isArray(v.seats) || v.seats.length < 3 || v.seats.length > 10) out.push('needs 3 to 10 seats');
    if (new Set(v.seats || []).size !== (v.seats || []).length) out.push('every seat needs a different name');
    if (!['row', 'round'].includes(v.shape || 'row')) out.push('shape is row or round');
    if (v.ask && !(v.seats || []).includes(v.ask.who)) out.push('ask.who is not seated');
    if (v.ask && !['left', 'right'].includes(v.ask.side)) out.push('ask.side is left or right');
    return out;
  },
};

export const SCENES = { family, compass, seats };
export const COMPASS_NAMES = NAME;
