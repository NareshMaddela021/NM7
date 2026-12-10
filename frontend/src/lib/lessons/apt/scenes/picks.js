// Aptitude scene for arrangements and groups: picks. Every ordered pick of r things from a list (no repeats) is listed
// here, so the count is counted, not typed in. With group: true the picks that hold the same things are put together:
// each group shows up r x (r - 1) x ... x 1 times, which is why groups = picks in order / that number.
import { show } from '../num.js';

function orders(items, r) {
  if (r === 0) return [[]];
  return items.flatMap((x) => orders(items.filter((y) => y !== x), r - 1).map((rest) => [x, ...rest]));
}
const fact = (n) => (n <= 1 ? 1 : n * fact(n - 1));

const picks = {
  compute(v) {
    const items = v.items || [];
    const r = v.r || items.length;
    const list = orders(items, r).map((o) => ({ label: o.join(', '), parts: o, key: [...o].sort().join('|') }));
    const keys = [...new Set(list.map((o) => o.key))];
    const groups = keys.map((k) => ({ key: k, label: k.split('|').join(' + '), picks: list.filter((o) => o.key === k).map((o) => o.label) }));
    const values = { orders: list.length, groups: groups.length, each: fact(r), r, n: items.length };
    const ways = Array.from({ length: r }, (_, k) => items.length - k);
    const tracker = [['In order', r > 1 ? `${ways.join(' x ')} = ${list.length}` : String(list.length)]];
    if (v.group) tracker.push(['Same group', `${show(fact(r))} orders each`], ['Groups', `${list.length} / ${fact(r)} = ${groups.length}`]);
    return { items, r, list, groups, group: !!v.group, values, tracker };
  },
  check(v) {
    const out = [];
    const items = v.items || [];
    if (items.length < 2 || items.length > 6) out.push('needs 2 to 6 items');
    if (new Set(items).size !== items.length) out.push('items must be different');
    const r = v.r || items.length;
    if (!(Number.isInteger(r) && r >= 1 && r <= items.length)) out.push('r is 1 to the number of items');
    let n = 1;
    for (let k = 0; k < r; k += 1) n *= items.length - k;
    if (n > 60) out.push('at most 60 picks (they are drawn)');
    return out;
  },
};

export const SCENES = { picks };
