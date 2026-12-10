// Aptitude scene for counting and chance: count. A counting tree (every choice branches into the next), two dice
// (the 36 pairs in a grid), a pack of 52 cards, or coins (every heads / tails line). The scene lists every outcome
// itself and marks the ones the rule asks for, so the total and the count of good ones are counted, not typed in.
import { frac, fracText } from '../num.js';

const SUITS = [['hearts', 'red'], ['diamonds', 'red'], ['clubs', 'black'], ['spades', 'black']];
const RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K'];
const FACES = ['J', 'Q', 'K'];

function outcomes(v) {
  if (v.mode === 'tree') {
    let paths = [[]];
    for (const lv of v.levels || []) paths = paths.flatMap((p) => lv.items.map((x) => [...p, x]));
    return paths.map((p) => ({ label: p.join(' '), parts: p }));
  }
  if (v.mode === 'dice') {
    let rolls = [[]];
    for (let k = 0; k < (v.dice || 1); k += 1) rolls = rolls.flatMap((r) => [1, 2, 3, 4, 5, 6].map((x) => [...r, x]));
    return rolls.map((r) => ({ label: r.join(','), parts: r, sum: r.reduce((s, x) => s + x, 0) }));
  }
  if (v.mode === 'cards') return SUITS.flatMap(([suit, color]) => RANKS.map((rank) => ({ label: `${rank} ${suit}`, suit, color, rank })));
  let lines = [[]];
  for (let k = 0; k < (v.coins || 1); k += 1) lines = lines.flatMap((l) => ['H', 'T'].map((x) => [...l, x]));
  return lines.map((l) => ({ label: l.join(''), parts: l, heads: l.filter((x) => x === 'H').length }));
}

function good(v, o) {
  const r = v.rule;
  if (!r) return false;
  if (v.mode === 'dice') {
    if (r.sum !== undefined) return o.sum === r.sum;
    if (r.atLeast !== undefined) return o.sum >= r.atLeast;
    if (r.double) return o.parts.every((x) => x === o.parts[0]);
    if (r.face !== undefined) return o.parts.includes(r.face);
  }
  if (v.mode === 'cards') {
    if (r.suit) return o.suit === r.suit;
    if (r.color) return o.color === r.color;
    if (r.rank) return o.rank === r.rank;
    if (r.face) return FACES.includes(o.rank);
  }
  if (v.mode === 'coins') {
    if (r.heads !== undefined) return o.heads === r.heads;
    if (r.atLeast !== undefined) return o.heads >= r.atLeast;
  }
  if (v.mode === 'tree' && r.has) return o.parts.includes(r.has);
  return false;
}

const count = {
  compute(v) {
    const all = outcomes(v).map((o) => ({ ...o, good: good(v, o) }));
    const fav = all.filter((o) => o.good).length;
    const values = { total: all.length };
    const tracker = [['All outcomes', all.length]];
    if (v.mode === 'tree') tracker[0] = ['Ways', (v.levels || []).map((l) => l.items.length).join(' x ') + ` = ${all.length}`];
    if (v.rule) {
      values.favourable = fav;
      values.probability = fav / all.length;
      tracker.push(['Wanted', fav]);
      if (v.chance) tracker.push(['Chance', fracText(frac(fav, all.length))]);
    }
    return { mode: v.mode, all, fav, levels: v.levels || [], depth: v.depth === undefined ? (v.levels || []).length : v.depth, values, tracker };
  },
  check(v) {
    const out = [];
    if (!['tree', 'dice', 'cards', 'coins'].includes(v.mode)) return ['mode is tree, dice, cards or coins'];
    if (v.mode === 'tree') {
      if (!Array.isArray(v.levels) || !v.levels.length) out.push('a tree needs levels');
      for (const lv of v.levels || []) if (!lv.name || !Array.isArray(lv.items) || !lv.items.length) out.push('each level needs a name and items');
      if (outcomes(v).length > 48) out.push('a tree has at most 48 leaves (they are drawn)');
    }
    if (v.mode === 'dice' && ![1, 2].includes(v.dice || 1)) out.push('1 or 2 dice');
    if (v.mode === 'coins' && !(v.coins >= 1 && v.coins <= 4)) out.push('1 to 4 coins');
    return out;
  },
};

export const SCENES = { count };
export const CARD_RANKS = RANKS;
