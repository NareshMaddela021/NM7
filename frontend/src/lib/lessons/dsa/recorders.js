// nm7 Courses, DSA visually: the algorithm recorders. Each one RUNS the real algorithm on a lesson's input and records a
// snapshot at every step that matters, so what a lesson shows (boxes, pointers, buckets, nodes, the highlighted code
// line, the live variables, the number of checks) is exactly what the algorithm did. Shared code per algorithm type,
// never code per lesson: a lesson's JSON names a recorder and its input (lesson.runs), the build script
// (frontend/scripts/dsa-steps.mjs) stores the snapshots in the lesson, and lib/lessons/dsa/dsaLessons.test.js runs the
// recorders again and checks every stored step matches. The browser never runs these: it plays the stored snapshots.
//
// A snapshot (frame): { line, vars: [[name, value], ...], checks, views: [view, ...] }
//   line    the key of the code line running now (lesson.code lines carry the same keys in every language)
//   vars    the tracker box, in order
//   checks  how many checks (or moves, swaps, steps: the lesson's race unit) so far: the race bar's "this way"
//   views   what is on the stage, one or more of (the DSA scene types, README "DSA scenes"):
//     array   { kind, name?, items, ptrs?: {name: index}, out?: [[from, to]], found?, scan?, swap?: [i, j], win?: [from, to],
//               marks?: {index: lit|ok|bad|dim}, addr?: {base, size} }
//     buckets { kind, name?, n, buckets: [[[key, value?], ...]], probe?, hit?: [b, j], found?: [b, j] }
//     stack   { kind, name?, items (bottom first), pushed?, popped? }
//     queue   { kind, name?, items (front first), deque?, in?: front|back, out?: front|back, popped? }
//     list    { kind, nodes: [{ id, v, next }], head, ptrs?: {name: id}, marks?: {id: mark} }
//     tree    { kind, nodes: [{ id, v, l, r }], root, cur?, order?: [ids], marks?: {id: mark} }
//     graph   { kind, nodes: [{ id, x, y }], edges: [[a, b]], directed?, cur?, order?: [ids], frontier?: [ids] }
//     grid    { kind, name?, cells: [[v]], cur?: [r, c], marks?: {"r,c": mark}, rowLabels?, colLabels? }
//     dp      { kind, name?, cells: [[v | null]], cur?: [r, c], from?: [[r, c]], rowLabels?, colLabels? }
//     calls   { kind, frames: [{ call, note? }] (bottom first), pushed?, popped? }
//     console { kind, name?, lines, cur?, error? } (the screen: chapter 1, recordersBasics.js)
// Every recorder: run(input, variant) -> { trace, other }  (other: the simple way's count for the same input, the race
// bar's second bar), cost(args) -> { mine, other } for a big input (the cost step's race: "about 20 checks for
// 1,000,000"), keys: every code line key it uses, variants: the classic bugs it can play (common mistake steps).

import { D3_RECORDERS } from './recordersD3.js';
import { BASICS_RECORDERS } from './recordersBasics.js';
import { RECURSION_RECORDERS } from './recordersRecursion.js';
import { STRINGS_RECORDERS } from './recordersStrings.js';
import { F_RECORDERS } from './recordersF.js';

const LIMIT = 400; // no run records more than this (a buggy variant that loops forever is cut off: see binarySearch)

const clean = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined));
const copy = (x) => JSON.parse(JSON.stringify(x));
const log2floor = (n) => (n < 1 ? 0 : Math.floor(Math.log2(n)));
const log2ceil = (n) => (n <= 1 ? 0 : Math.ceil(Math.log2(n)));
/** nm7's toy hash for the buckets scene: a whole number mod m (never negative), text: the sum of its letter codes mod m. */
export const bucketOf = (key, m) => (typeof key === 'number' ? ((key % m) + m) % m
  : [...String(key)].reduce((s, ch) => s + ch.charCodeAt(0), 0) % m);
const pairsBefore = (a, test) => { // brute force: every pair (i, j) in order until test(i, j): how many pairs it looked at
  let n = 0;
  for (let i = 0; i < a.length; i += 1) for (let j = i + 1; j < a.length; j += 1) { n += 1; if (test(i, j)) return n; }
  return n;
};
const earlierPairs = (a) => { // the simple way to find the first repeat: compare each item with every item before it
  let n = 0;
  for (let i = 1; i < a.length; i += 1) for (let j = 0; j < i; j += 1) { n += 1; if (a[i] === a[j]) return n; }
  return n;
};
const tri = (n) => (n * (n + 1)) / 2;

/* ---------- views ---------- */

export const arrayView = (items, o = {}) => clean({ kind: 'array', name: o.name, items: copy(items), ptrs: o.ptrs, out: o.out?.length ? copy(o.out) : undefined,
  found: o.found ?? undefined, scan: o.scan ?? undefined, swap: o.swap, win: o.win, marks: o.marks && Object.keys(o.marks).length ? { ...o.marks } : undefined, addr: o.addr });
export const bucketsView = (buckets, o = {}) => clean({ kind: 'buckets', name: o.name, n: buckets.length, buckets: copy(buckets), probe: o.probe ?? undefined, hit: o.hit, found: o.found });
const stackView = (items, o = {}) => clean({ kind: 'stack', name: o.name, items: copy(items), pushed: o.pushed, popped: o.popped });
const queueView = (items, o = {}) => clean({ kind: 'queue', name: o.name, items: copy(items), deque: o.deque, in: o.in, out: o.out, popped: o.popped });
const listView = (nodes, head, o = {}) => clean({ kind: 'list', name: o.name, nodes: copy(nodes), head, ptrs: o.ptrs, marks: o.marks && Object.keys(o.marks).length ? { ...o.marks } : undefined });
const treeView = (nodes, root, o = {}) => clean({ kind: 'tree', nodes: copy(nodes), root, cur: o.cur, order: o.order?.length ? [...o.order] : undefined, marks: o.marks && Object.keys(o.marks).length ? { ...o.marks } : undefined });
const graphView = (g, o = {}) => clean({ kind: 'graph', nodes: copy(g.nodes), edges: copy(g.edges), directed: g.directed || undefined, cur: o.cur, order: o.order?.length ? [...o.order] : undefined, frontier: o.frontier?.length ? [...o.frontier] : undefined });
const gridView = (cells, o = {}) => clean({ kind: 'grid', name: o.name, cells: copy(cells), cur: o.cur, marks: o.marks && Object.keys(o.marks).length ? { ...o.marks } : undefined, rowLabels: o.rowLabels, colLabels: o.colLabels });
const dpView = (cells, o = {}) => clean({ kind: 'dp', name: o.name, cells: copy(cells), cur: o.cur, from: o.from, rowLabels: o.rowLabels, colLabels: o.colLabels });
const callsView = (frames, o = {}) => clean({ kind: 'calls', frames: copy(frames), pushed: o.pushed, popped: o.popped });

/** Records snapshots: rec.snap(line, vars, ...views). rec.checks is the running count. */
function recorder() {
  const trace = [];
  const rec = {
    trace, checks: 0,
    snap(line, vars, ...views) {
      if (trace.length >= LIMIT) throw new Error('dsa recorder: too many steps');
      trace.push({ line, vars: copy(vars), checks: rec.checks, views });
    },
  };
  return rec;
}
const need = (cond, msg) => { if (!cond) throw new Error(`dsa recorder: ${msg}`); };
const nums = (a, what = 'a') => need(Array.isArray(a) && a.every((x) => Number.isFinite(x)), `${what} must be a list of numbers`);

/* ---------- searching ---------- */

/** One by one from the left; stops at the first match ("noStop": the common mistake of checking every item anyway). */
function linearSearch({ a, target }, variant) {
  nums(a);
  const r = recorder();
  r.snap('start', [['target', target]], arrayView(a));
  let at = -1;
  for (let i = 0; i < a.length; i += 1) {
    r.checks += 1;
    const out = i > 0 ? [[0, i - 1]] : undefined;
    r.snap('check', [['i', i], ['a[i]', a[i]], ['target', target]], arrayView(a, { ptrs: { i }, scan: i, out, found: at >= 0 ? at : undefined }));
    if (a[i] === target && at < 0) {
      at = i;
      r.snap('found', [['i', i], ['a[i]', a[i]], ['answer', i]], arrayView(a, { ptrs: { i }, found: i, out }));
      if (variant !== 'noStop') return { trace: r.trace, other: a.length };
    }
  }
  r.snap(at >= 0 ? 'found' : 'notfound', [['answer', at]], arrayView(a, { out: a.length ? [[0, a.length - 1]] : undefined, found: at >= 0 ? at : undefined }));
  return { trace: r.trace, other: a.length };
}

/** Binary search on a sorted list: low, mid, high; the half that cannot hold the target is thrown away (a greyed,
 *  dashed range); found pops green. Variants: "ltBug" (while low < high: a one-item list is never checked),
 *  "highMid" (high = mid: low and high stop moving, the loop runs forever; the recorder stops it after one repeat). */
function binarySearch({ a, target }, variant) {
  nums(a);
  const r = recorder();
  let low = 0;
  let high = a.length - 1;
  const out = [];
  const view = (o = {}) => arrayView(a, { ptrs: clean({ low, mid: o.mid, high }), out, found: o.found, scan: o.mid });
  r.snap('start', [['low', low], ['high', high]], view());
  const seen = new Set();
  for (;;) {
    const go = variant === 'ltBug' ? low < high : low <= high;
    if (!go) {
      r.snap('notfound', [['low', low], ['high', high], ['answer', -1]], view());
      break;
    }
    const key = `${low}:${high}`;
    if (seen.has(key)) { r.snap('stuck', [['low', low], ['high', high], ['loop', 'forever']], view()); break; }
    seen.add(key);
    const mid = Math.floor((low + high) / 2);
    r.checks += 1;
    r.snap('mid', [['low', low], ['high', high], ['mid', mid], ['a[mid]', a[mid]]], view({ mid }));
    if (a[mid] === target) {
      r.snap('found', [['low', low], ['high', high], ['mid', mid], ['a[mid]', a[mid]], ['answer', mid]], view({ mid, found: mid }));
      break;
    }
    if (a[mid] < target) {
      out.push([low, mid]);
      low = mid + 1;
      r.snap('right', [['low', low], ['high', high], ['mid', mid], ['a[mid]', a[mid]], ['thrown away', 'left half']], view());
    } else {
      out.push([variant === 'highMid' ? mid + 1 : mid, high]);
      high = variant === 'highMid' ? mid : mid - 1;
      if (out[out.length - 1][0] > out[out.length - 1][1]) out.pop();
      r.snap('left', [['low', low], ['high', high], ['mid', mid], ['a[mid]', a[mid]], ['thrown away', 'right half']], view());
    }
  }
  const i = a.indexOf(target);
  return { trace: r.trace, other: i >= 0 ? i + 1 : a.length };
}

/** Guess my number by halving: 1..n, keep the half that holds the target until one is left (always about log2 n
 *  questions). The simple way asks "is it 1? is it 2? ..." "toZero": goes on while one number is left and asks a
 *  question that cannot help (one question too many). */
function halving({ n, target }, variant) {
  need(Number.isInteger(n) && n >= 1 && n <= 64 && target >= 1 && target <= n, 'halving needs 1 <= target <= n <= 64');
  const r = recorder();
  const items = Array.from({ length: n }, (_, k) => k + 1);
  let low = 0;
  let high = n - 1;
  const out = [];
  const vars = (extra = []) => [['low', items[low]], ['high', items[high]], ['left', high - low + 1], ...extra];
  r.snap('start', vars(), arrayView(items, { ptrs: { low, high } }));
  while (low < high) {
    const mid = Math.floor((low + high) / 2);
    r.checks += 1;
    r.snap('mid', vars([['ask', `more than ${items[mid]}?`]]), arrayView(items, { ptrs: { low, mid, high }, out, scan: mid }));
    if (items[mid] < target) { out.push([low, mid]); low = mid + 1; r.snap('right', vars(), arrayView(items, { ptrs: { low, high }, out })); }
    else { out.push([mid + 1, high]); high = mid; r.snap('left', vars(), arrayView(items, { ptrs: { low, high }, out })); }
  }
  if (variant === 'toZero') {
    r.checks += 1;
    r.snap('mid', vars([['ask', `more than ${items[low]}?`]]), arrayView(items, { ptrs: { low, mid: low, high }, out, scan: low }));
  }
  r.snap('done', vars([['answer', items[low]]]), arrayView(items, { ptrs: { low }, out, found: low }));
  return { trace: r.trace, other: target };
}

/* ---------- counting steps and memory ---------- */

/** Adding 1..n with a loop, counting every step (the formula n(n+1)/2 takes one). */
function sumLoop({ n }) {
  need(Number.isInteger(n) && n >= 1 && n <= 12, 'sumLoop needs 1 <= n <= 12');
  const items = Array.from({ length: n }, (_, k) => k + 1);
  const r = recorder();
  let total = 0;
  r.checks = 1;
  r.snap('init', [['total', total], ['steps', r.checks]], arrayView(items));
  for (let i = 0; i < n; i += 1) {
    total += items[i];
    r.checks += 1;
    r.snap('add', [['i', i], ['a[i]', items[i]], ['total', total], ['steps', r.checks]], arrayView(items, { ptrs: { i }, win: [0, i] }));
  }
  r.snap('ret', [['total', total], ['steps', r.checks], ['formula', (n * (n + 1)) / 2]], arrayView(items, { win: [0, n - 1] }));
  return { trace: r.trace, other: 1 };
}

/** Is there a repeat? Every pair (i, j) is compared, and the pairs table fills one cell per check (n squared).
 *  "fromI": j starts at i, so the first check compares an item with itself (a false repeat). */
function allPairs({ a }, variant) {
  nums(a);
  const n = a.length;
  const r = recorder();
  const cells = Array.from({ length: n }, () => Array(n).fill(null));
  const labels = a.map(String);
  const grid = (o = {}) => gridView(cells, { name: 'pairs checked', rowLabels: labels, colLabels: labels, ...o });
  r.snap('start', [['n', n], ['checks', 0]], arrayView(a), grid());
  for (let i = 0; i < n; i += 1) {
    for (let j = variant === 'fromI' ? i : i + 1; j < n; j += 1) {
      r.checks += 1;
      cells[i][j] = r.checks;
      const same = a[i] === a[j];
      r.snap(same ? 'found' : 'compare', [['i', i], ['j', j], ['a[i]', a[i]], ['a[j]', a[j]], ['checks', r.checks]],
        arrayView(a, { ptrs: { i, j }, marks: same ? { [i]: 'ok', [j]: 'ok' } : undefined }), grid({ cur: [i, j], marks: same ? { [`${i},${j}`]: 'ok' } : undefined }));
      if (same) return { trace: r.trace, other: n };
    }
  }
  r.snap('none', [['checks', r.checks], ['answer', 'no repeat']], arrayView(a), grid());
  return { trace: r.trace, other: n };
}

/** Doubling every number into a NEW list (n extra boxes) or "inPlace" (0 extra boxes). checks = extra boxes used. */
function newList({ a }, variant) {
  nums(a);
  const r = recorder();
  const items = [...a];
  const b = [];
  if (variant === 'inPlace') {
    r.snap('ipStart', [['extra boxes', 0]], arrayView(items, { name: 'a' }));
    for (let i = 0; i < items.length; i += 1) {
      items[i] *= 2;
      r.snap('double', [['i', i], ['a[i]', items[i]], ['extra boxes', 0]], arrayView(items, { name: 'a', ptrs: { i }, scan: i }));
    }
    r.snap('ipRet', [['extra boxes', 0]], arrayView(items, { name: 'a' }));
    return { trace: r.trace, other: a.length };
  }
  r.snap('start', [['extra boxes', 0]], arrayView(items, { name: 'a' }), arrayView(b, { name: 'b' }));
  for (let i = 0; i < items.length; i += 1) {
    b.push(items[i] * 2);
    r.checks += 1;
    r.snap('copy', [['i', i], ['b[i]', b[i]], ['extra boxes', b.length]], arrayView(items, { name: 'a', ptrs: { i } }), arrayView(b, { name: 'b', scan: i }));
  }
  r.snap('ret', [['extra boxes', b.length]], arrayView(items, { name: 'a' }), arrayView(b, { name: 'b' }));
  return { trace: r.trace, other: 0 };
}

/* ---------- arrays and strings ---------- */

/** Reading a[k] jumps straight to its address: base + k x size (one step). "outside": k past the end. */
function indexAddress({ a, base, size, k }) {
  nums(a);
  const r = recorder();
  const addr = { base, size };
  r.snap('start', [['base', base], ['size', size]], arrayView(a, { addr }));
  const at = base + k * size;
  r.checks += 1;
  r.snap('calc', [['k', k], ['address', at]], arrayView(a, { addr, ptrs: { k } }));
  const inside = k >= 0 && k < a.length;
  r.snap(inside ? 'read' : 'outside', [['k', k], ['address', at], ['a[k]', inside ? a[k] : 'not in the list']],
    arrayView(a, { addr, ptrs: { k }, found: inside ? k : undefined }));
  return { trace: r.trace, other: Math.min(Math.max(k, 0), a.length - 1) + 1 };
}

/** The biggest number in one pass. "zeroStart": best starts at 0 (wrong when every number is negative). */
function findMax({ a }, variant) {
  nums(a);
  const r = recorder();
  let best = variant === 'zeroStart' ? 0 : a[0];
  let at = variant === 'zeroStart' ? null : 0;
  const view = (o = {}) => arrayView(a, { ptrs: o.ptrs, marks: at === null ? undefined : { [at]: 'ok' }, found: o.found });
  r.snap('init', [['best', best]], view({ ptrs: at === null ? undefined : { i: 0 } }));
  for (let i = variant === 'zeroStart' ? 0 : 1; i < a.length; i += 1) {
    r.checks += 1;
    r.snap('compare', [['i', i], ['a[i]', a[i]], ['best', best]], view({ ptrs: { i } }));
    if (a[i] > best) {
      best = a[i];
      at = i;
      r.snap('update', [['i', i], ['a[i]', a[i]], ['best', best]], view({ ptrs: { i } }));
    }
  }
  r.snap('ret', [['best', best]], view({ found: at === null ? undefined : at }));
  return { trace: r.trace, other: a.length * (a.length - 1) };
}

/** Reverse in place: swap the two ends and walk inwards until they meet. "fullLoop": swap for every i (each pair is
 *  swapped twice, so the list comes back unchanged: the loop "while left < n" with left++ and right--). checks = swaps. */
function reverseInPlace({ a }, variant) {
  nums(a);
  const r = recorder();
  const items = [...a];
  const n = items.length;
  r.snap('start', [['left', 0], ['right', n - 1]], arrayView(items, { ptrs: { left: 0, right: n - 1 } }));
  const swap = (i, j, names) => {
    [items[i], items[j]] = [items[j], items[i]];
    r.checks += 1;
    r.snap('swap', [[names[0], i], [names[1], j], ['swaps', r.checks]], arrayView(items, { ptrs: { [names[0]]: i, [names[1]]: j }, swap: [i, j] }));
  };
  if (variant === 'fullLoop') {
    for (let i = 0; i < n; i += 1) swap(i, n - 1 - i, ['left', 'right']);
  } else {
    let left = 0;
    let right = n - 1;
    while (left < right) { swap(left, right, ['left', 'right']); left += 1; right -= 1; }
    r.snap('done', [['left', left], ['right', right], ['swaps', r.checks]], arrayView(items, { ptrs: { left, right } }));
    return { trace: r.trace, other: n };
  }
  r.snap('done', [['swaps', r.checks]], arrayView(items));
  return { trace: r.trace, other: n };
}

/** Insert x at index k: every item from the end down to k moves one place right first. "leftShift": moving from the
 *  left copies a[k] over everything. checks = moves. */
function insertShift({ a, k, x }, variant) {
  nums(a);
  const r = recorder();
  const items = [...a, null];
  const n = a.length;
  r.snap('start', [['k', k], ['x', x]], arrayView(items, { ptrs: { k } }));
  const move = (i) => {
    items[i] = items[i - 1];
    r.checks += 1;
    r.snap('shift', [['i', i], ['a[i]', items[i]], ['moves', r.checks]], arrayView(items, { ptrs: { k, i }, marks: { [i]: 'lit' } }));
  };
  if (variant === 'leftShift') for (let i = k + 1; i <= n; i += 1) move(i);
  else for (let i = n; i > k; i -= 1) move(i);
  items[k] = x;
  r.snap('put', [['k', k], ['x', x], ['moves', r.checks]], arrayView(items, { ptrs: { k }, found: k }));
  return { trace: r.trace, other: 1 };
}

/** Palindrome: compare the two ends and walk inwards. "offByOne": right starts at len(s), one past the last letter. */
function palindrome({ s }, variant) {
  need(typeof s === 'string', 'palindrome needs s');
  const r = recorder();
  const ch = [...s];
  let left = 0;
  let right = variant === 'offByOne' ? ch.length : ch.length - 1;
  const at = (i) => (i >= 0 && i < ch.length ? ch[i] : 'nothing');
  r.snap('start', [['left', left], ['right', right]], arrayView(ch, { ptrs: { left, right } }));
  while (left < right) {
    r.checks += 1;
    const same = ch[left] === ch[right];
    r.snap('compare', [['left', left], ['right', right], ['s[left]', at(left)], ['s[right]', at(right)]],
      arrayView(ch, { ptrs: { left, right }, marks: { [left]: same ? 'ok' : 'bad', ...(right < ch.length ? { [right]: same ? 'ok' : 'bad' } : {}) } }));
    if (!same) {
      r.snap('no', [['left', left], ['right', right], ['answer', false]], arrayView(ch, { ptrs: { left, right }, marks: { [left]: 'bad' } }));
      return { trace: r.trace, other: ch.length };
    }
    left += 1;
    right -= 1;
  }
  r.snap('yes', [['left', left], ['right', right], ['answer', true]], arrayView(ch, { ptrs: { left, right } }));
  return { trace: r.trace, other: ch.length };
}

/** Counting with a list of counters: count[v] += 1 for each v (values 0..k-1), then the biggest count wins (the
 *  smallest value on a tie). The simple way scans every vote once per value. "tieLast": >= lets a later value with
 *  the same count win the tie. */
function countValues({ a, k }, variant) {
  nums(a);
  need(a.every((v) => Number.isInteger(v) && v >= 0 && v < k), 'countValues needs values 0..k-1');
  const r = recorder();
  const counts = Array(k).fill(0);
  r.snap('start', [['k', k]], arrayView(a, { name: 'votes' }), arrayView(counts, { name: 'count' }));
  for (let i = 0; i < a.length; i += 1) {
    counts[a[i]] += 1;
    r.checks += 1;
    r.snap('count', [['i', i], ['a[i]', a[i]], [`count[${a[i]}]`, counts[a[i]]]], arrayView(a, { name: 'votes', ptrs: { i }, scan: i }), arrayView(counts, { name: 'count', scan: a[i] }));
  }
  let best = 0;
  for (let v = 1; v < k; v += 1) if (variant === 'tieLast' ? counts[v] >= counts[best] : counts[v] > counts[best]) best = v;
  r.snap('best', [['winner', best], ['votes', counts[best]]], arrayView(a, { name: 'votes' }), arrayView(counts, { name: 'count', found: best }));
  return { trace: r.trace, other: a.length * k };
}

/* ---------- hashing ---------- */

/** Keys go into m buckets by key mod m; looking a key up checks only its own bucket. compare: "list" (the simple way
 *  is scanning the whole list for it) or "spread" (with no crowding, a lookup takes 1 check). "absMod": the bucket is
 *  abs(key) mod m, so a negative key lands in the wrong bucket (-1 in bucket 1 instead of 4 when m = 5). */
function hashBuckets({ keys, m, find, compare = 'list' }, variant) {
  const place = (key) => (variant === 'absMod' ? Math.abs(key) % m : bucketOf(key, m));
  need(Array.isArray(keys) && m >= 1, 'hashBuckets needs keys and m');
  const r = recorder();
  const buckets = Array.from({ length: m }, () => []);
  r.snap('start', [['m', m]], arrayView(keys, { name: 'keys' }), bucketsView(buckets));
  keys.forEach((key, i) => {
    const b = place(key);
    buckets[b].push([key]);
    r.snap('put', [['key', key], ['bucket', b]], arrayView(keys, { name: 'keys', scan: i }), bucketsView(buckets, { probe: b, hit: [b, buckets[b].length - 1] }));
  });
  const b = place(find);
  r.snap('look', [['find', find], ['bucket', b]], arrayView(keys, { name: 'keys' }), bucketsView(buckets, { probe: b }));
  let at = -1;
  for (let j = 0; j < buckets[b].length; j += 1) {
    r.checks += 1;
    const hit = buckets[b][j][0] === find;
    r.snap(hit ? 'found' : 'compare', [['find', find], ['bucket', b], ['checks', r.checks]], arrayView(keys, { name: 'keys' }),
      bucketsView(buckets, { probe: b, ...(hit ? { found: [b, j] } : { hit: [b, j] }) }));
    if (hit) { at = j; break; }
  }
  if (at < 0) r.snap('missing', [['find', find], ['answer', 'not there']], arrayView(keys, { name: 'keys' }), bucketsView(buckets, { probe: b }));
  const pos = keys.indexOf(find);
  return { trace: r.trace, other: compare === 'spread' ? 1 : pos >= 0 ? pos + 1 : keys.length };
}

/** Two Sum with a map: for each number, is (target - number) already seen? "insertFirst": the number is stored before
 *  the look-up, so it can pair with itself. */
function twoSum({ a, target, m = 5 }, variant) {
  nums(a);
  const r = recorder();
  const buckets = Array.from({ length: m }, () => []);
  const where = (v) => { const b = bucketOf(v, m); const j = buckets[b].findIndex((e) => e[0] === v); return j < 0 ? null : [b, j]; };
  const store = (v, i) => { const b = bucketOf(v, m); if (!where(v)) buckets[b].push([v, i]); return where(v); };
  r.snap('start', [['target', target]], arrayView(a), bucketsView(buckets, { name: 'seen' }));
  let answer = [-1, -1];
  for (let i = 0; i < a.length; i += 1) {
    const needV = target - a[i];
    if (variant === 'insertFirst') {
      const h = store(a[i], i);
      r.snap('store', [['i', i], ['a[i]', a[i]]], arrayView(a, { scan: i }), bucketsView(buckets, { name: 'seen', probe: h[0], hit: h }));
    }
    r.checks += 1;
    const w = where(needV);
    r.snap('need', [['i', i], ['a[i]', a[i]], ['need', needV]], arrayView(a, { scan: i }), bucketsView(buckets, { name: 'seen', probe: bucketOf(needV, m) }));
    if (w) {
      const j = buckets[w[0]][w[1]][1];
      answer = [j, i];
      r.snap('found', [['i', i], ['need', needV], ['answer', answer]], arrayView(a, { marks: { [j]: 'ok', [i]: 'ok' } }), bucketsView(buckets, { name: 'seen', probe: w[0], found: w }));
      break;
    }
    if (variant !== 'insertFirst') {
      const h = store(a[i], i);
      r.snap('store', [['i', i], ['a[i]', a[i]]], arrayView(a, { scan: i }), bucketsView(buckets, { name: 'seen', probe: h[0], hit: h }));
    }
  }
  if (answer[0] < 0) r.snap('none', [['answer', answer]], arrayView(a), bucketsView(buckets, { name: 'seen' }));
  return { trace: r.trace, other: pairsBefore(a, (i, j) => a[i] + a[j] === target) };
}

/** Anagram check with letter counts: +1 for each letter of s, -1 for each letter of t. "setCompare": compares only
 *  which letters appear (so "aab" and "abb" pass, wrongly). */
function anagram({ s, t, m = 5 }, variant) {
  const r = recorder();
  const sa = [...s];
  const ta = [...t];
  const buckets = Array.from({ length: m }, () => []);
  const entry = (c) => { const b = bucketOf(c, m); let j = buckets[b].findIndex((e) => e[0] === c); if (j < 0) { buckets[b].push(variant === 'setCompare' ? [c] : [c, 0]); j = buckets[b].length - 1; } return [b, j]; };
  const views = (o = {}) => [arrayView(sa, { name: 's', scan: o.si }), arrayView(ta, { name: 't', scan: o.ti, marks: o.tm }), bucketsView(buckets, { name: variant === 'setCompare' ? 'letters' : 'counts', probe: o.probe, hit: o.hit })];
  r.snap('start', [['length of s', sa.length], ['length of t', ta.length]], ...views());
  const end = (ok, line) => { r.snap(line, [['answer', ok]], ...views()); return { trace: r.trace, other: sa.length * ta.length }; };
  if (variant === 'setCompare') {
    sa.forEach((c, i) => { const h = entry(c); r.checks += 1; r.snap('add', [['s[i]', c]], ...views({ si: i, probe: h[0], hit: h })); });
    for (let i = 0; i < ta.length; i += 1) {
      const c = ta[i];
      const b = bucketOf(c, m);
      const j = buckets[b].findIndex((e) => e[0] === c);
      r.checks += 1;
      r.snap('sub', [['t[i]', c], ['in set', j >= 0]], ...views({ ti: i, probe: b, hit: j >= 0 ? [b, j] : undefined }));
      if (j < 0) return end(false, 'no');
    }
    return end(true, 'yes');
  }
  if (sa.length !== ta.length) return end(false, 'no');
  sa.forEach((c, i) => {
    const h = entry(c);
    buckets[h[0]][h[1]][1] += 1;
    r.checks += 1;
    r.snap('add', [['s[i]', c], [`count[${c}]`, buckets[h[0]][h[1]][1]]], ...views({ si: i, probe: h[0], hit: h }));
  });
  for (let i = 0; i < ta.length; i += 1) {
    const c = ta[i];
    const b = bucketOf(c, m);
    const j = buckets[b].findIndex((e) => e[0] === c);
    r.checks += 1;
    if (j < 0 || buckets[b][j][1] === 0) {
      r.snap('sub', [['t[i]', c], [`count[${c}]`, 0]], ...views({ ti: i, probe: b, tm: { [i]: 'bad' } }));
      return end(false, 'no');
    }
    buckets[b][j][1] -= 1;
    r.snap('sub', [['t[i]', c], [`count[${c}]`, buckets[b][j][1]]], ...views({ ti: i, probe: b, hit: [b, j] }));
  }
  return end(true, 'yes');
}

/** First repeat with a set: check, then add. "addFirst": add, then check (every number is "already seen"). */
function firstRepeat({ a, m = 5 }, variant) {
  nums(a);
  const r = recorder();
  const buckets = Array.from({ length: m }, () => []);
  const has = (v) => { const b = bucketOf(v, m); const j = buckets[b].findIndex((e) => e[0] === v); return j < 0 ? null : [b, j]; };
  const add = (v) => { if (!has(v)) buckets[bucketOf(v, m)].push([v]); return has(v); };
  r.snap('start', [['seen', 'empty']], arrayView(a), bucketsView(buckets, { name: 'seen' }));
  for (let i = 0; i < a.length; i += 1) {
    if (variant === 'addFirst') { const h = add(a[i]); r.snap('add', [['i', i], ['a[i]', a[i]]], arrayView(a, { scan: i }), bucketsView(buckets, { name: 'seen', probe: h[0], hit: h })); }
    r.checks += 1;
    const w = has(a[i]);
    r.snap('check', [['i', i], ['a[i]', a[i]], ['seen before', !!w]], arrayView(a, { scan: i }), bucketsView(buckets, { name: 'seen', probe: bucketOf(a[i], m), ...(w ? { found: w } : {}) }));
    if (w) {
      r.snap('found', [['answer', a[i]]], arrayView(a, { found: i }), bucketsView(buckets, { name: 'seen', probe: w[0], found: w }));
      return { trace: r.trace, other: earlierPairs(a) };
    }
    if (variant !== 'addFirst') { const h = add(a[i]); r.snap('add', [['i', i], ['a[i]', a[i]]], arrayView(a, { scan: i }), bucketsView(buckets, { name: 'seen', probe: h[0], hit: h })); }
  }
  r.snap('none', [['answer', -1]], arrayView(a), bucketsView(buckets, { name: 'seen' }));
  return { trace: r.trace, other: earlierPairs(a) };
}

/* ---------- two pointers and sliding window ---------- */

/** Pair sum on a sorted list: left and right walk towards each other. "lte": while left <= right (an item pairs with
 *  itself). */
function pairSum({ a, target }, variant) {
  nums(a);
  const r = recorder();
  let left = 0;
  let right = a.length - 1;
  const out = [];
  const view = (o = {}) => arrayView(a, { ptrs: { left, right }, out, marks: o.marks });
  r.snap('start', [['left', left], ['right', right], ['target', target]], view());
  const answer = [-1, -1];
  while (variant === 'lte' ? left <= right : left < right) {
    const sum = a[left] + a[right];
    r.checks += 1;
    const hit = sum === target;
    r.snap(hit ? 'found' : 'sum', [['left', left], ['right', right], ['sum', sum], ['target', target]], view({ marks: { [left]: hit ? 'ok' : 'lit', [right]: hit ? 'ok' : 'lit' } }));
    if (hit) return { trace: r.trace, other: pairsBefore(a, (i, j) => a[i] + a[j] === target) };
    if (sum < target) { out.push([left, left]); left += 1; r.snap('moveLeft', [['left', left], ['right', right], ['sum', sum]], view()); }
    else { out.push([right, right]); right -= 1; r.snap('moveRight', [['left', left], ['right', right], ['sum', sum]], view()); }
  }
  r.snap('ret', [['answer', answer]], view());
  return { trace: r.trace, other: pairsBefore(a, (i, j) => a[i] + a[j] === target) };
}

/** The middle with a slow pointer (1 step) and a fast one (2 steps). "ltN": while fast < n (one step too many). */
function middle({ a }, variant) {
  nums(a);
  const r = recorder();
  const n = a.length;
  let slow = 0;
  let fast = 0;
  r.snap('start', [['slow', slow], ['fast', fast], ['n', n]], arrayView(a, { ptrs: { slow, fast } }));
  while (variant === 'ltN' ? fast < n : fast + 1 < n) {
    slow += 1;
    fast += 2;
    r.checks += 1;
    r.snap('step', [['slow', slow], ['fast', fast]], arrayView(a, { ptrs: { slow, fast } }));
  }
  r.snap('ret', [['slow', slow], ['a[slow]', slow < n ? a[slow] : 'not in the list']], arrayView(a, { ptrs: { slow }, found: slow < n ? slow : undefined }));
  return { trace: r.trace, other: n + Math.floor(n / 2) };
}

/** Remove duplicates from a sorted list in place: write keeps the next free place, read walks on; returns how many
 *  are kept. "emptyBug": write starts at 1 even for an empty list. */
function removeDuplicates({ a }, variant) {
  nums(a);
  const r = recorder();
  const items = [...a];
  const n = items.length;
  if (n === 0 && variant !== 'emptyBug') {
    r.snap('empty', [['answer', 0]], arrayView(items));
    return { trace: r.trace, other: 0 };
  }
  let write = 1;
  r.snap('start', [['write', write]], arrayView(items, { ptrs: { write } }));
  for (let read = 1; read < n; read += 1) {
    r.checks += 1;
    const isNew = items[read] !== items[write - 1];
    r.snap('compare', [['read', read], ['write', write], ['a[read]', items[read]], ['a[write-1]', items[write - 1]]], arrayView(items, { ptrs: { read, write }, win: [0, write - 1], marks: { [read]: isNew ? 'ok' : 'dim' } }));
    if (isNew) {
      items[write] = items[read];
      write += 1;
      r.snap('write', [['read', read], ['write', write]], arrayView(items, { ptrs: { read, write }, win: [0, write - 1] }));
    }
  }
  r.snap('ret', [['answer', write]], arrayView(items, { ptrs: { write }, win: n ? [0, write - 1] : undefined }));
  return { trace: r.trace, other: (n * (n - 1)) / 2 };
}

/** The best sum of k numbers in a row: slide the window, add the new number, drop the old one. "stopEarly": the loop
 *  stops one window short. */
function fixedWindow({ a, k }, variant) {
  nums(a);
  const r = recorder();
  const n = a.length;
  let sum = 0;
  for (let i = 0; i < k; i += 1) sum += a[i];
  r.checks = k;
  let best = sum;
  let bestAt = 0;
  r.snap('first', [['window sum', sum], ['best', best]], arrayView(a, { win: [0, k - 1] }));
  const last = variant === 'stopEarly' ? n - 1 : n;
  for (let i = k; i < last; i += 1) {
    sum += a[i] - a[i - k];
    r.checks += 1;
    if (sum > best) { best = sum; bestAt = i - k + 1; }
    r.snap('slide', [['i', i], ['add', a[i]], ['drop', a[i - k]], ['window sum', sum], ['best', best]], arrayView(a, { ptrs: { i }, win: [i - k + 1, i], marks: { [i - k]: 'dim' } }));
  }
  r.snap('ret', [['best', best]], arrayView(a, { win: [bestAt, bestAt + k - 1] }));
  return { trace: r.trace, other: (n - k + 1) * k };
}

/** The shortest run with sum >= target: grow on the right, shrink from the left while it still holds. "ifShrink":
 *  shrinks only once per step. */
function minWindow({ a, target }, variant) {
  nums(a);
  const r = recorder();
  let left = 0;
  let sum = 0;
  let best = null;
  const v = (right) => [['left', left], ['right', right], ['sum', sum], ['best', best === null ? 'none yet' : best]];
  r.snap('start', [['target', target], ['best', 'none yet']], arrayView(a));
  for (let right = 0; right < a.length; right += 1) {
    sum += a[right];
    r.checks += 1;
    r.snap('grow', v(right), arrayView(a, { ptrs: { left, right }, win: [left, right] }));
    const shrink = () => {
      best = best === null ? right - left + 1 : Math.min(best, right - left + 1);
      sum -= a[left];
      left += 1;
      r.checks += 1;
      r.snap('shrink', v(right), arrayView(a, { ptrs: { left, right }, win: left <= right ? [left, right] : undefined }));
    };
    if (variant === 'ifShrink') { if (sum >= target) shrink(); } else while (sum >= target) shrink();
  }
  r.snap('ret', [['answer', best === null ? 0 : best]], arrayView(a));
  return { trace: r.trace, other: tri(a.length) };
}

/** Longest stretch with no repeated letter: remember where each letter was last seen; on a repeat inside the window,
 *  left jumps past it. "noMax": left = last[c] + 1 even when that is behind left (left jumps back). */
function longestUnique({ s, m = 5 }, variant) {
  const r = recorder();
  const ch = [...s];
  const buckets = Array.from({ length: m }, () => []);
  const at = (c) => { const b = bucketOf(c, m); const j = buckets[b].findIndex((e) => e[0] === c); return j < 0 ? null : [b, j]; };
  let left = 0;
  let best = 0;
  const views = (o) => [arrayView(ch, { ptrs: o.ptrs, win: o.win }), bucketsView(buckets, { name: 'last seen', probe: o.probe, hit: o.hit })];
  r.snap('start', [['left', 0], ['best', 0]], ...views({}));
  for (let right = 0; right < ch.length; right += 1) {
    const c = ch[right];
    const w = at(c);
    r.checks += 1;
    r.snap('look', [['right', right], ['s[right]', c], ['last seen', w ? buckets[w[0]][w[1]][1] : 'never'], ['left', left]], ...views({ ptrs: { left, right }, win: right > left ? [left, right - 1] : undefined, probe: bucketOf(c, m), hit: w || undefined }));
    if (w && (variant === 'noMax' || buckets[w[0]][w[1]][1] >= left)) {
      left = buckets[w[0]][w[1]][1] + 1;
      r.snap('jump', [['right', right], ['left', left]], ...views({ ptrs: { left, right }, probe: w[0], hit: w }));
    }
    if (w) buckets[w[0]][w[1]][1] = right; else buckets[bucketOf(c, m)].push([c, right]);
    best = Math.max(best, right - left + 1);
    const h = at(c);
    r.snap('store', [['right', right], ['left', left], ['length', right - left + 1], ['best', best]], ...views({ ptrs: { left, right }, win: [left, right], probe: h[0], hit: h }));
  }
  r.snap('ret', [['answer', best]], ...views({}));
  return { trace: r.trace, other: tri(ch.length) };
}

/* ---------- prefix sums ---------- */

/** Running totals: pre[i + 1] = pre[i] + a[i]. The simple way adds from the start again for every place.
 *  "startFirst": the total starts at a[0] and the loop adds a[0] again (every total too big by a[0]). */
function prefixBuild({ a }, variant) {
  nums(a);
  const r = recorder();
  const pre = [variant === 'startFirst' ? a[0] : 0];
  r.snap('start', [['pre[0]', pre[0]]], arrayView(a, { name: 'a' }), arrayView(pre, { name: 'pre' }));
  for (let i = 0; i < a.length; i += 1) {
    pre.push(pre[i] + a[i]);
    r.checks += 1;
    r.snap('add', [['i', i], ['a[i]', a[i]], [`pre[${i}]`, pre[i]], [`pre[${i + 1}]`, pre[i + 1]]], arrayView(a, { name: 'a', ptrs: { i }, win: [0, i] }), arrayView(pre, { name: 'pre', scan: i + 1, marks: { [i]: 'lit' } }));
  }
  r.snap('done', [['total', pre[a.length]]], arrayView(a, { name: 'a' }), arrayView(pre, { name: 'pre' }));
  return { trace: r.trace, other: tri(a.length) };
}

/** Range sums from the prefix list: sum of a[l..r] = pre[r + 1] - pre[l]. "offByOne": pre[r] - pre[l]. */
function rangeSums({ a, queries }, variant) {
  nums(a);
  const r = recorder();
  const pre = [0];
  for (let i = 0; i < a.length; i += 1) pre.push(pre[i] + a[i]);
  r.checks = a.length;
  r.snap('built', [['pre built', 'once']], arrayView(a, { name: 'a' }), arrayView(pre, { name: 'pre' }));
  const answers = [];
  for (const [l, rr] of queries) {
    const hi = variant === 'offByOne' ? rr : rr + 1;
    const sum = pre[hi] - pre[l];
    answers.push(sum);
    r.checks += 1;
    r.snap('query', [['l', l], ['r', rr], [`pre[${hi}]`, pre[hi]], [`pre[${l}]`, pre[l]], ['sum', sum]], arrayView(a, { name: 'a', win: [l, rr] }), arrayView(pre, { name: 'pre', marks: { [hi]: 'ok', [l]: 'bad' } }));
  }
  r.snap('ret', [['answers', answers]], arrayView(a, { name: 'a' }), arrayView(pre, { name: 'pre' }));
  return { trace: r.trace, other: queries.reduce((s, [l, rr]) => s + (rr - l + 1), 0) };
}

/** How many stretches add up to k: running sum, and a map of how often each running sum was seen (seeded with 0: 1).
 *  "noSeed": the map starts empty (stretches that start at index 0 are missed). */
function subarraySum({ a, k, m = 5 }, variant) {
  nums(a);
  const r = recorder();
  const buckets = Array.from({ length: m }, () => []);
  const at = (v) => { const b = bucketOf(v, m); const j = buckets[b].findIndex((e) => e[0] === v); return j < 0 ? null : [b, j]; };
  if (variant !== 'noSeed') buckets[0].push([0, 1]);
  let sum = 0;
  let count = 0;
  r.snap('start', [['sum', 0], ['count', 0]], arrayView(a), bucketsView(buckets, { name: 'sums seen' }));
  for (let i = 0; i < a.length; i += 1) {
    sum += a[i];
    const needV = sum - k;
    const w = at(needV);
    r.checks += 1;
    if (w) count += buckets[w[0]][w[1]][1];
    r.snap(w ? 'found' : 'need', [['i', i], ['sum', sum], ['need', needV], ['count', count]], arrayView(a, { scan: i, win: [0, i] }), bucketsView(buckets, { name: 'sums seen', probe: bucketOf(needV, m), ...(w ? { found: w } : {}) }));
    const h = at(sum);
    if (h) buckets[h[0]][h[1]][1] += 1; else buckets[bucketOf(sum, m)].push([sum, 1]);
    const h2 = at(sum);
    r.snap('store', [['i', i], ['sum', sum], ['count', count]], arrayView(a, { scan: i, win: [0, i] }), bucketsView(buckets, { name: 'sums seen', probe: h2[0], hit: h2 }));
  }
  r.snap('ret', [['answer', count]], arrayView(a), bucketsView(buckets, { name: 'sums seen' }));
  return { trace: r.trace, other: tri(a.length) };
}

/* ---------- the other scenes (chapters 8 to 15 build on these) ---------- */

/** Stack of plates: "push x" puts a plate on top, "pop" takes the top one (one step each). The simple way keeps the
 *  top at the front of a plain list, so every push or pop shifts all the others. "fromBottom": pop takes the bottom
 *  plate (the list's front: a queue, not a stack). */
function stackOps({ ops }, variant) {
  const r = recorder();
  const items = [];
  let shifts = 0;
  r.snap('start', [['size', 0]], stackView(items));
  for (const op of ops) {
    r.checks += 1;
    shifts += Math.max(0, op.startsWith('push ') ? items.length : items.length - 1);
    if (op.startsWith('push ')) {
      items.push(Number(op.slice(5)));
      r.snap('push', [['push', items[items.length - 1]], ['top', items[items.length - 1]], ['size', items.length]], stackView(items, { pushed: true }));
    } else {
      const x = variant === 'fromBottom' ? items.shift() : items.pop();
      r.snap('pop', [['pop', x ?? 'empty'], ['top', items.length ? items[items.length - 1] : 'empty'], ['size', items.length]], stackView(items, { popped: x ?? null }));
    }
  }
  return { trace: r.trace, other: shifts };
}

/** Queue (join at the back, leave from the front) or deque (both ends): ops push_back x, push_front x, pop_front,
 *  pop_back. */
function queueOps({ ops, deque = false }) {
  const r = recorder();
  const items = [];
  r.snap('start', [['size', 0]], queueView(items, { deque }));
  for (const op of ops) {
    r.checks += 1;
    const [name, arg] = op.split(' ');
    need(deque || name === 'push_back' || name === 'pop_front', `a queue cannot ${name}`);
    if (name === 'push_back') { items.push(Number(arg)); r.snap('push', [['size', items.length]], queueView(items, { deque, in: 'back' })); }
    else if (name === 'push_front') { items.unshift(Number(arg)); r.snap('push', [['size', items.length]], queueView(items, { deque, in: 'front' })); }
    else if (name === 'pop_front') { const x = items.shift(); r.snap('pop', [['popped', x ?? 'empty'], ['size', items.length]], queueView(items, { deque, out: 'front', popped: x ?? null })); }
    else { const x = items.pop(); r.snap('pop', [['popped', x ?? 'empty'], ['size', items.length]], queueView(items, { deque, out: 'back', popped: x ?? null })); }
  }
  return { trace: r.trace, other: ops.length };
}

/** Walk a linked list node by node from head (cur = cur.next) until the value is found. "nextCheck": the loop runs
 *  while cur.next is there, so the last node is never checked. */
function listWalk({ values, find }, variant) {
  nums(values, 'values');
  const r = recorder();
  const nodes = values.map((v, k) => ({ id: `n${k}`, v, next: k + 1 < values.length ? `n${k + 1}` : null }));
  const head = nodes.length ? 'n0' : null;
  r.snap('start', [['find', find]], listView(nodes, head, { ptrs: head ? { head, cur: head } : undefined }));
  for (const node of variant === 'nextCheck' ? nodes.slice(0, -1) : nodes) {
    r.checks += 1;
    const hit = node.v === find;
    r.snap(hit ? 'found' : 'check', [['cur.val', node.v], ['find', find]], listView(nodes, head, { ptrs: { head, cur: node.id }, marks: { [node.id]: hit ? 'ok' : 'lit' } }));
    if (hit) return { trace: r.trace, other: values.length };
  }
  const lastId = nodes.length ? nodes[nodes.length - 1].id : null;
  if (variant === 'nextCheck' && lastId) r.snap('notfound', [['cur.val', nodes[nodes.length - 1].v], ['cur.next', 'null']], listView(nodes, head, { ptrs: { head, cur: lastId } }));
  else r.snap('notfound', [['cur', 'null']], listView(nodes, head, { ptrs: head ? { head } : undefined }));
  return { trace: r.trace, other: values.length };
}

/** 12.2 Walk and length (PLAN DSA-BEGINNER): walk a linked list from the head, adding 1 to a counter for every node,
 *  until cur falls off the end (null). Keys: start, count (one node counted), done. "nextCheck": the loop runs while
 *  cur.next is not null, so it stops on the last node without counting it (one short). */
function listLength({ values }, variant) {
  nums(values, 'values');
  const r = recorder();
  const nodes = values.map((v, k) => ({ id: `n${k}`, v, next: k + 1 < values.length ? `n${k + 1}` : null }));
  const head = nodes.length ? 'n0' : null;
  const counted = {};
  r.snap('start', [['length', 0]], listView(nodes, head, { ptrs: head ? { head, cur: head } : undefined }));
  let length = 0;
  for (const node of variant === 'nextCheck' ? nodes.slice(0, -1) : nodes) {
    r.checks += 1;
    length += 1;
    counted[node.id] = 'ok';
    r.snap('count', [['cur.val', node.v], ['length', length]], listView(nodes, head, { ptrs: { head, cur: node.id }, marks: counted }));
  }
  const lastId = nodes.length ? nodes[nodes.length - 1].id : null;
  if (variant === 'nextCheck' && lastId) r.snap('done', [['cur.next', 'null'], ['length', length]], listView(nodes, head, { ptrs: { head, cur: lastId }, marks: counted }));
  else r.snap('done', [['cur', 'null'], ['length', length]], listView(nodes, head, { ptrs: head ? { head } : undefined, marks: counted }));
  return { trace: r.trace, other: values.length };
}

/** A tree from its level order ([8, 3, 10, null, 6]: null is no node), visited level by level (BFS) with a queue. */
function treeBfs({ values }) {
  const r = recorder();
  const nodes = values.map((v, k) => (v === null ? null : { id: `t${k}`, v, l: null, r: null }));
  let child = 1;
  nodes.forEach((nd) => {
    if (!nd) return;
    if (child < values.length) { nd.l = nodes[child]?.id ?? null; child += 1; }
    if (child < values.length) { nd.r = nodes[child]?.id ?? null; child += 1; }
  });
  const list = nodes.filter(Boolean);
  const root = list[0]?.id ?? null;
  const byId = Object.fromEntries(list.map((nd) => [nd.id, nd]));
  const queue = root ? [root] : [];
  const order = [];
  const name = (id) => byId[id].v;
  r.snap('start', [['queue', queue.map(name)]], treeView(list, root), queueView(queue.map(name), { name: 'queue' }));
  while (queue.length) {
    const id = queue.shift();
    order.push(id);
    r.checks += 1;
    for (const c of [byId[id].l, byId[id].r]) if (c) queue.push(c);
    r.snap('visit', [['visit', name(id)], ['queue', queue.map(name)]], treeView(list, root, { cur: id, order }), queueView(queue.map(name), { name: 'queue', out: 'front', popped: name(id) }));
  }
  r.snap('done', [['order', order.map(name)]], treeView(list, root, { order }), queueView([], { name: 'queue' }));
  return { trace: r.trace, other: list.length };
}

/** BFS on a graph from start: nodes leave the queue in visit order; their unvisited neighbours join the frontier. */
function graphBfs({ nodes, edges, start, directed = false }) {
  const r = recorder();
  const g = { nodes, edges, directed };
  const adj = Object.fromEntries(nodes.map((nd) => [nd.id, []]));
  for (const [a, b] of edges) { adj[a].push(b); if (!directed) adj[b].push(a); }
  Object.values(adj).forEach((l) => l.sort());
  const seen = new Set([start]);
  const queue = [start];
  const order = [];
  r.snap('start', [['queue', [...queue]]], graphView(g, { frontier: queue }));
  while (queue.length) {
    const u = queue.shift();
    order.push(u);
    r.checks += 1;
    for (const w of adj[u]) if (!seen.has(w)) { seen.add(w); queue.push(w); }
    r.snap('visit', [['visit', u], ['queue', [...queue]]], graphView(g, { cur: u, order, frontier: queue }));
  }
  r.snap('done', [['order', order]], graphView(g, { order }));
  return { trace: r.trace, other: nodes.length + edges.length };
}

/** Flood fill one island of 1s on a grid from start (up, down, left, right), with a stack. */
function gridFlood({ grid, start }) {
  const r = recorder();
  const cells = copy(grid);
  const marks = {};
  const todo = [start];
  r.snap('start', [['start', start]], gridView(cells, { marks }));
  while (todo.length) {
    const [y, x] = todo.pop();
    if (y < 0 || x < 0 || y >= cells.length || x >= cells[0].length || cells[y][x] !== 1 || marks[`${y},${x}`]) continue;
    marks[`${y},${x}`] = 'ok';
    r.checks += 1;
    r.snap('visit', [['cell', [y, x]], ['size', r.checks]], gridView(cells, { cur: [y, x], marks }));
    todo.push([y - 1, x], [y + 1, x], [y, x - 1], [y, x + 1]);
  }
  r.snap('done', [['island size', r.checks]], gridView(cells, { marks }));
  return { trace: r.trace, other: cells.length * cells[0].length };
}

/** Climbing stairs, the DP table filling cell by cell: ways[i] = ways[i - 1] + ways[i - 2]. */
function dpStairs({ n }) {
  need(Number.isInteger(n) && n >= 1 && n <= 15, 'dpStairs needs 1 <= n <= 15');
  const r = recorder();
  const row = Array(n + 1).fill(null);
  row[0] = 1;
  row[1] = 1;
  const cols = row.map((_, k) => String(k));
  r.snap('base', [['ways[0]', 1], ['ways[1]', 1]], dpView([row], { name: 'ways', colLabels: cols }));
  for (let i = 2; i <= n; i += 1) {
    row[i] = row[i - 1] + row[i - 2];
    r.checks += 1;
    r.snap('fill', [['i', i], [`ways[${i}]`, row[i]]], dpView([row], { name: 'ways', colLabels: cols, cur: [0, i], from: [[0, i - 1], [0, i - 2]] }));
  }
  const fibCount = (k) => (k <= 1 ? 1 : 1 + fibCount(k - 1) + fibCount(k - 2));
  const calls = fibCount(n); // the plain recursion's calls, for the race bar
  r.snap('ret', [['answer', row[n]]], dpView([row], { name: 'ways', colLabels: cols, cur: [0, n] }));
  return { trace: r.trace, other: calls };
}

/** fib(n) by plain recursion: the call stack grows with each call and shrinks as each one returns. */
function fibCalls({ n }) {
  need(Number.isInteger(n) && n >= 0 && n <= 5, 'fibCalls needs 0 <= n <= 5');
  const r = recorder();
  const frames = [];
  r.snap('start', [['n', n]], callsView(frames));
  const fib = (k) => {
    frames.push({ call: `fib(${k})` });
    r.checks += 1;
    r.snap('call', [['call', `fib(${k})`], ['depth', frames.length]], callsView(frames, { pushed: true }));
    const v = k <= 1 ? k : fib(k - 1) + fib(k - 2);
    frames[frames.length - 1].note = `= ${v}`;
    r.snap('return', [['return', v], ['depth', frames.length]], callsView(frames));
    frames.pop();
    return v;
  };
  const v = fib(n);
  r.snap('done', [['answer', v]], callsView(frames, { popped: `fib(${n}) = ${v}` }));
  return { trace: r.trace, other: n + 1 };
}

/* ---------- D2: sorting (chapter 6) ---------- */

const STOP = Symbol('stop'); // a buggy run that would never end is cut off with a "stuck" or "overflow" snapshot

/** Compare and move counts of the five sorts on a list (no snapshots): { bubble: [compares, moves], ... }. Moves:
 *  swaps (bubble, selection, quick), shifts (insertion), copies back (merge). */
export function sortCounts(a) {
  const out = {};
  let x = [...a];
  let c = 0;
  let m = 0;
  for (let i = 0; i < x.length - 1; i += 1) { // bubble, stopping after a pass with no swap
    let swapped = false;
    for (let j = 0; j < x.length - 1 - i; j += 1) { c += 1; if (x[j] > x[j + 1]) { [x[j], x[j + 1]] = [x[j + 1], x[j]]; m += 1; swapped = true; } }
    if (!swapped) break;
  }
  out.bubble = [c, m];
  x = [...a]; c = 0; m = 0;
  for (let i = 0; i < x.length - 1; i += 1) { // selection
    let best = i;
    for (let j = i + 1; j < x.length; j += 1) { c += 1; if (x[j] < x[best]) best = j; }
    if (best !== i) { [x[i], x[best]] = [x[best], x[i]]; m += 1; }
  }
  out.selection = [c, m];
  x = [...a]; c = 0; m = 0;
  for (let i = 1; i < x.length; i += 1) { // insertion
    const key = x[i];
    let j = i - 1;
    while (j >= 0) { c += 1; if (x[j] > key) { x[j + 1] = x[j]; m += 1; j -= 1; } else break; }
    x[j + 1] = key;
  }
  out.insertion = [c, m];
  x = [...a]; c = 0; m = 0;
  const merge = (lo, hi) => {
    if (lo >= hi) return;
    const mid = Math.floor((lo + hi) / 2);
    merge(lo, mid); merge(mid + 1, hi);
    const buf = [];
    let i = lo;
    let j = mid + 1;
    while (i <= mid && j <= hi) { c += 1; buf.push(x[i] <= x[j] ? x[i++] : x[j++]); }
    while (i <= mid) buf.push(x[i++]);
    while (j <= hi) buf.push(x[j++]);
    buf.forEach((v, k) => { x[lo + k] = v; m += 1; });
  };
  merge(0, x.length - 1);
  out.merge = [c, m];
  x = [...a]; c = 0; m = 0;
  const quick = (lo, hi) => {
    if (lo >= hi) return;
    const pivot = x[hi];
    let i = lo;
    for (let j = lo; j < hi; j += 1) { c += 1; if (x[j] < pivot) { [x[i], x[j]] = [x[j], x[i]]; m += 1; i += 1; } }
    [x[i], x[hi]] = [x[hi], x[i]]; m += 1;
    quick(lo, i - 1); quick(i + 1, hi);
  };
  quick(0, x.length - 1);
  out.quick = [c, m];
  return out;
}
const nlogn = (n) => n * log2ceil(n);
const sortedMarks = (from, to) => { const m = {}; for (let k = from; k <= to; k += 1) m[k] = 'ok'; return m; };

/** Bubble sort: compare each pair of neighbours and swap them when the left one is bigger; after pass p the biggest p
 *  numbers sit at the end (green). Stops after a pass with no swap. "noTemp": the swap a[j] = a[j + 1];
 *  a[j + 1] = a[j] with no temporary box (one number is lost, the other copied twice). checks = compares. */
function bubbleSort({ a }, variant) {
  nums(a);
  const r = recorder();
  const x = [...a];
  const n = x.length;
  let done = {};
  const view = (o = {}) => arrayView(x, { ptrs: o.ptrs, swap: o.swap, marks: { ...done, ...(o.marks || {}) } });
  r.snap('start', [['n', n]], view());
  for (let i = 0; i < n - 1; i += 1) {
    let swapped = 0;
    for (let j = 0; j < n - 1 - i; j += 1) {
      r.checks += 1;
      const ptrs = { j, 'j+1': j + 1 };
      r.snap('compare', [['pass', i + 1], ['j', j], ['a[j]', x[j]], ['a[j+1]', x[j + 1]]], view({ ptrs, marks: { [j]: 'lit', [j + 1]: 'lit' } }));
      if (x[j] > x[j + 1]) {
        if (variant === 'noTemp') { x[j] = x[j + 1]; x[j + 1] = x[j]; } else [x[j], x[j + 1]] = [x[j + 1], x[j]];
        swapped += 1;
        r.snap('swap', [['pass', i + 1], ['j', j], ['a[j]', x[j]], ['a[j+1]', x[j + 1]]], view({ ptrs, swap: [j, j + 1] }));
      }
    }
    done[n - 1 - i] = 'ok';
    r.snap('passEnd', [['pass', i + 1], ['swaps this pass', swapped]], view());
    if (!swapped) break;
  }
  done = sortedMarks(0, n - 1);
  r.snap('done', [['sorted', x], ['compares', r.checks]], view());
  return { trace: r.trace, other: sortCounts(a).merge[0] };
}

/** Selection sort: find the smallest number left and swap it into place, one place per pass. checks = swaps (at most
 *  one a pass). "minFromZero": each pass starts its search at box 0, not at i, so sorted numbers get pulled back. */
function selectionSort({ a }, variant) {
  nums(a);
  const r = recorder();
  const x = [...a];
  const n = x.length;
  const done = {};
  const view = (o = {}) => arrayView(x, { ptrs: o.ptrs, swap: o.swap, marks: { ...done, ...(o.marks || {}) } });
  r.snap('start', [['n', n], ['swaps', 0]], view());
  for (let i = 0; i < n - 1; i += 1) {
    let best = variant === 'minFromZero' ? 0 : i;
    r.snap('pass', [['i', i], ['min at', best], ['a[min]', x[best]], ['swaps', r.checks]], view({ ptrs: { i, min: best }, marks: { [best]: 'lit' } }));
    for (let j = i + 1; j < n; j += 1) {
      r.snap('compare', [['i', i], ['j', j], ['a[j]', x[j]], ['a[min]', x[best]]], view({ ptrs: { i, j, min: best }, marks: { [best]: 'lit' } }));
      if (x[j] < x[best]) {
        best = j;
        r.snap('newMin', [['i', i], ['j', j], ['min at', best], ['a[min]', x[best]]], view({ ptrs: { i, j, min: best }, marks: { [best]: 'lit' } }));
      }
    }
    if (best !== i) {
      [x[i], x[best]] = [x[best], x[i]];
      r.checks += 1;
      r.snap('swap', [['i', i], ['min at', best], ['a[i]', x[i]], ['swaps', r.checks]], view({ ptrs: { i, min: best }, swap: [i, best] }));
    }
    done[i] = 'ok';
  }
  r.snap('done', [['sorted', x], ['swaps', r.checks]], arrayView(x, { marks: sortedMarks(0, n - 1) }));
  return { trace: r.trace, other: sortCounts(a).bubble[1] };
}

/** Insertion sort: take the next number (key), slide every bigger number on its left one place right, drop the key
 *  into the gap. A nearly sorted list needs few compares. checks = compares. "jGtZero": the loop runs while j > 0,
 *  so box 0 is never compared and a small key never reaches the front. */
function insertionSort({ a }, variant) {
  nums(a);
  const r = recorder();
  const x = [...a];
  const n = x.length;
  const views = (key, o = {}) => [arrayView(x, { ptrs: o.ptrs, found: o.found, marks: o.marks }), arrayView(key === null ? [] : [key], { name: 'key' })];
  r.snap('start', [['n', n]], ...views(null, { marks: n ? { 0: 'ok' } : undefined }));
  for (let i = 1; i < n; i += 1) {
    const key = x[i];
    let j = i - 1;
    r.snap('pick', [['i', i], ['key', key]], ...views(key, { ptrs: { i }, marks: { [i]: 'lit' } }));
    while (variant === 'jGtZero' ? j > 0 : j >= 0) {
      r.checks += 1;
      r.snap('compare', [['i', i], ['j', j], ['a[j]', x[j]], ['key', key]], ...views(key, { ptrs: { i, j }, marks: { [j]: 'lit' } }));
      if (x[j] <= key) break;
      x[j + 1] = x[j];
      r.snap('shift', [['j', j], ['a[j+1]', x[j + 1]], ['key', key]], ...views(key, { ptrs: { i, j }, marks: { [j + 1]: 'lit' } }));
      j -= 1;
    }
    x[j + 1] = key;
    r.snap('place', [['key', key], ['at', j + 1], ['compares', r.checks]], ...views(null, { found: j + 1 }));
  }
  r.snap('done', [['sorted', x], ['compares', r.checks]], ...views(null, { marks: sortedMarks(0, n - 1) }));
  return { trace: r.trace, other: pairsCount(n) };
}
const pairsCount = (n) => (n * (n - 1)) / 2;

/** Merge sort: split the list in halves down to single numbers, then merge pairs of sorted halves by taking the
 *  smaller front number each time. checks = compares. "noRest": after the merge loop, the numbers left in one half are
 *  never copied (the bottom of each merge: they are lost and old numbers stay in their boxes). */
function mergeSort({ a }, variant) {
  nums(a);
  const r = recorder();
  const x = [...a];
  let buf = [];
  const views = (o = {}) => [arrayView(x, { win: o.win, ptrs: o.ptrs, marks: o.marks }), arrayView(buf, { name: 'merged', scan: o.scan })];
  r.snap('start', [['n', x.length]], ...views());
  const sort = (lo, hi) => {
    if (lo >= hi) return;
    const mid = Math.floor((lo + hi) / 2);
    buf = [];
    r.snap('split', [['lo', lo], ['mid', mid], ['hi', hi]], ...views({ win: [lo, hi], ptrs: { lo, mid, hi } }));
    sort(lo, mid);
    sort(mid + 1, hi);
    buf = [];
    let i = lo;
    let j = mid + 1;
    while (i <= mid && j <= hi) {
      r.checks += 1;
      const left = x[i] <= x[j];
      const took = left ? x[i] : x[j];
      buf.push(took);
      r.snap('take', [['a[i]', x[i]], ['a[j]', x[j]], ['take', took], ['compares', r.checks]], ...views({ win: [lo, hi], ptrs: { i, j }, marks: { [left ? i : j]: 'lit' }, scan: buf.length - 1 }));
      if (left) i += 1; else j += 1;
    }
    if (variant !== 'noRest' && (i <= mid || j <= hi)) {
      while (i <= mid) buf.push(x[i++]);
      while (j <= hi) buf.push(x[j++]);
      r.snap('rest', [['copied the rest', buf.length]], ...views({ win: [lo, hi] }));
    }
    buf.forEach((v, k) => { x[lo + k] = v; });
    r.snap('copy', [['lo', lo], ['hi', hi], ['now', x.slice(lo, hi + 1)]], ...views({ win: [lo, hi], marks: sortedMarks(lo, lo + buf.length - 1) }));
  };
  sort(0, x.length - 1);
  buf = [];
  r.snap('done', [['sorted', x], ['compares', r.checks]], ...views({ marks: sortedMarks(0, x.length - 1) }));
  return { trace: r.trace, other: pairsCount(x.length) };
}

/** Quick sort (last number as the pivot): every number smaller than the pivot is swapped to the left part, then the
 *  pivot drops in between and is in its final place for good; the two parts are sorted the same way. checks =
 *  compares. "keepPivot": the left part is sorted as quick(lo, p) instead of quick(lo, p - 1), so the pivot is sorted
 *  again and again with the same range (the recursion never ends; the recorder stops it the first time it repeats). */
function quickSort({ a }, variant) {
  nums(a);
  const r = recorder();
  const x = [...a];
  const placed = {};
  const view = (o = {}) => arrayView(x, { win: o.win, ptrs: o.ptrs, swap: o.swap, found: o.found, marks: { ...placed, ...(o.marks || {}) } });
  r.snap('start', [['n', x.length]], view());
  const path = [];
  const qs = (lo, hi) => {
    if (lo >= hi) { if (lo === hi) placed[lo] = 'ok'; return; }
    const parent = path[path.length - 1];
    if (parent && parent[0] === lo && parent[1] === hi) {
      r.snap('stuck', [['lo', lo], ['hi', hi], ['same range again', 'forever']], view({ win: [lo, hi], ptrs: { lo, hi } }));
      throw STOP;
    }
    path.push([lo, hi]);
    const pivot = x[hi];
    let i = lo;
    r.snap('pivot', [['lo', lo], ['hi', hi], ['pivot', pivot]], view({ win: [lo, hi], ptrs: { i, hi }, marks: { [hi]: 'lit' } }));
    for (let j = lo; j < hi; j += 1) {
      r.checks += 1;
      if (x[j] < pivot) {
        [x[i], x[j]] = [x[j], x[i]];
        r.snap('swap', [['j', j], ['a[j]', x[i]], ['pivot', pivot], ['i', i + 1]], view({ win: [lo, hi], ptrs: { i, j }, swap: i === j ? undefined : [i, j], marks: { [hi]: 'lit' } }));
        i += 1;
      } else {
        r.snap('compare', [['j', j], ['a[j]', x[j]], ['pivot', pivot], ['i', i]], view({ win: [lo, hi], ptrs: { i, j }, marks: { [hi]: 'lit' } }));
      }
    }
    [x[i], x[hi]] = [x[hi], x[i]];
    placed[i] = 'ok';
    r.snap('place', [['pivot', pivot], ['at', i], ['compares', r.checks]], view({ win: [lo, hi], swap: i === hi ? undefined : [i, hi], found: i }));
    qs(lo, variant === 'keepPivot' ? i : i - 1);
    qs(i + 1, hi);
    path.pop();
  };
  try { qs(0, x.length - 1); } catch (e) { if (e !== STOP) throw e; return { trace: r.trace, other: pairsCount(x.length) }; }
  r.snap('done', [['sorted', x], ['compares', r.checks]], view({ marks: sortedMarks(0, x.length - 1) }));
  return { trace: r.trace, other: pairsCount(x.length) };
}

/** Which sort to use when: the five sorts run on the same list, and a table fills one row per sort with its compares
 *  and moves. checks stays 0 while the table fills (checks never go down) and is the fewest compares at the end; the
 *  simple way's bar is every pair. */
function sortTable({ a }) {
  nums(a);
  const r = recorder();
  const counts = sortCounts(a);
  const names = [['bubble', 'Bubble'], ['selection', 'Selection'], ['insertion', 'Insertion'], ['merge', 'Merge'], ['quick', 'Quick']];
  const cells = names.map(() => [null, null]);
  const grid = (o = {}) => gridView(cells, { name: 'compares and moves', rowLabels: names.map(([, l]) => l), colLabels: ['compares', 'moves'], ...o });
  r.snap('start', [['n', a.length]], arrayView(a, { name: 'list' }), grid());
  let best = null;
  names.forEach(([k, label], row) => {
    const [c, m] = counts[k];
    cells[row] = [c, m];
    if (best === null || c < counts[best[0]][0]) best = [k, label];
    r.snap('run', [['sort', label], ['compares', c], ['moves', m]], arrayView(a, { name: 'list' }), grid({ cur: [row, 0] }));
  });
  const marks = { [`${names.findIndex(([k]) => k === best[0])},0`]: 'ok' };
  r.checks = counts[best[0]][0];
  r.snap('done', [['fewest compares', best[1]], ['compares', counts[best[0]][0]]], arrayView([...a].sort((p, q) => p - q), { name: 'sorted' }), grid({ marks }));
  return { trace: r.trace, other: pairsCount(a.length) };
}

/* ---------- D2: binary search (chapter 7) ---------- */

/** First (or last) position of a target in a sorted list with repeats: on a match, remember mid and keep searching
 *  the left half (side "first") or the right half (side "last"). "stopAtFound": stops at the first match it sees,
 *  which may be any copy of the target. */
function firstLast({ a, target, side = 'first' }, variant) {
  nums(a);
  const r = recorder();
  let low = 0;
  let high = a.length - 1;
  let ans = -1;
  const out = [];
  const view = (o = {}) => arrayView(a, { ptrs: clean({ low: low <= high ? low : undefined, mid: o.mid, high: low <= high ? high : undefined }), out, scan: o.mid, found: o.found, marks: ans >= 0 ? { [ans]: 'ok' } : undefined });
  r.snap('start', [['low', low], ['high', high], ['answer', ans]], view());
  while (low <= high) {
    const mid = Math.floor((low + high) / 2);
    r.checks += 1;
    r.snap('mid', [['low', low], ['high', high], ['mid', mid], ['a[mid]', a[mid]], ['answer', ans]], view({ mid }));
    if (a[mid] === target) {
      ans = mid;
      if (variant === 'stopAtFound') {
        r.snap('stop', [['mid', mid], ['answer', ans]], view({ found: mid }));
        return { trace: r.trace, other: a.length };
      }
      if (side === 'first') { if (mid + 1 <= high) out.push([mid + 1, high]); high = mid - 1; r.snap('recFirst', [['low', low], ['high', high], ['answer', ans]], view()); }
      else { if (low <= mid - 1) out.push([low, mid - 1]); low = mid + 1; r.snap('recLast', [['low', low], ['high', high], ['answer', ans]], view()); }
    } else if (a[mid] < target) {
      out.push([low, mid]);
      low = mid + 1;
      r.snap('right', [['low', low], ['high', high], ['answer', ans]], view());
    } else {
      out.push([mid, high]);
      high = mid - 1;
      r.snap('left', [['low', low], ['high', high], ['answer', ans]], view());
    }
  }
  r.snap('done', [['answer', ans]], view({ found: ans >= 0 ? ans : undefined }));
  const i = side === 'first' ? a.indexOf(target) : a.lastIndexOf(target);
  return { trace: r.trace, other: side === 'first' ? (i >= 0 ? i + 1 : a.length) : a.length };
}

/** Search on the answer: the smallest truck capacity that carries the parcels w (in this order) in at most `days`
 *  trips. Capacities from max(w) to sum(w) are a sorted list of answers: too small ones fail, big ones work, so binary
 *  search them. Each try packs the parcels once (the weights view shows each day's load in turn). "highMinus": a
 *  capacity that works sets high = mid - 1, so the answer itself can be thrown away. checks = capacities tried. */
function answerSearch({ w, days }, variant) {
  nums(w, 'w');
  need(w.length > 0 && days >= 1, 'answerSearch needs parcels and days');
  const r = recorder();
  const min = Math.max(...w);
  const max = w.reduce((s, v) => s + v, 0);
  const caps = Array.from({ length: max - min + 1 }, (_, k) => min + k);
  const pack = (cap) => { // days needed and each parcel's day
    let d = 1;
    let load = 0;
    const day = w.map((v) => { if (load + v > cap) { d += 1; load = 0; } load += v; return d; });
    return { d, day };
  };
  let lo = min;
  let hi = max;
  const out = [];
  const views = (o = {}) => [
    arrayView(caps, { name: 'capacities', ptrs: clean({ low: lo <= hi ? lo - min : undefined, mid: o.mid === undefined ? undefined : o.mid - min, high: lo <= hi ? hi - min : undefined }), out, scan: o.mid === undefined ? undefined : o.mid - min, found: o.found === undefined ? undefined : o.found - min }),
    arrayView(w, { name: 'parcels', marks: o.day ? Object.fromEntries(o.day.map((dd, k) => [k, dd % 2 ? 'lit' : 'dim'])) : undefined }),
  ];
  r.snap('start', [['low', lo], ['high', hi], ['days', days]], ...views());
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    const { d, day } = pack(mid);
    r.checks += 1;
    r.snap('try', [['low', lo], ['high', hi], ['mid', mid], ['days needed', d]], ...views({ mid, day }));
    if (d <= days) {
      if (mid + 1 <= hi) out.push([mid + 1 - min, hi - min]);
      hi = variant === 'highMinus' ? mid - 1 : mid;
      if (variant === 'highMinus') out.push([mid - min, mid - min]);
      r.snap('fits', [['low', lo], ['high', hi], ['mid', mid], ['fits', 'yes']], ...views());
    } else {
      out.push([lo - min, mid - min]);
      lo = mid + 1;
      r.snap('tooSmall', [['low', lo], ['high', hi], ['mid', mid], ['fits', 'no']], ...views());
    }
  }
  const ans = lo;
  r.snap('done', [['answer', ans], ['days needed', pack(ans).d]], ...views({ found: ans >= min && ans <= max ? ans : undefined, day: pack(ans).day }));
  let simple = 0;
  for (let c = min; c <= max; c += 1) { simple += 1; if (pack(c).d <= days) break; }
  return { trace: r.trace, other: simple };
}

/** Search a sorted list that was rotated (cut and swapped: 15 18 22 30 2 5 9 12). At every mid one half is still in
 *  order: if the target fits inside that half, search there, else search the other half (left2 / right2: the moves
 *  when the right half is the sorted one). "ltSorted": tests
 *  a[low] < a[mid] for "the left half is sorted", which is wrong when low == mid (a one-number left half). */
function rotatedSearch({ a, target }, variant) {
  nums(a);
  const r = recorder();
  let low = 0;
  let high = a.length - 1;
  const out = [];
  const view = (o = {}) => arrayView(a, { ptrs: clean({ low: low <= high ? low : undefined, mid: o.mid, high: low <= high ? high : undefined }), out, scan: o.mid, found: o.found, marks: o.marks });
  const range = (p, q) => sortedMarks(p, q);
  r.snap('start', [['low', low], ['high', high]], view());
  while (low <= high) {
    const mid = Math.floor((low + high) / 2);
    r.checks += 1;
    r.snap('mid', [['low', low], ['high', high], ['mid', mid], ['a[mid]', a[mid]]], view({ mid }));
    if (a[mid] === target) {
      r.snap('found', [['mid', mid], ['a[mid]', a[mid]], ['answer', mid]], view({ mid, found: mid }));
      return { trace: r.trace, other: a.indexOf(target) + 1 };
    }
    const leftSorted = variant === 'ltSorted' ? a[low] < a[mid] : a[low] <= a[mid];
    if (leftSorted) {
      const inside = a[low] <= target && target < a[mid];
      r.snap('leftSorted', [['low', low], ['mid', mid], ['sorted half', 'left'], ['target inside', inside]], view({ mid, marks: range(low, mid) }));
      if (inside) { out.push([mid, high]); high = mid - 1; r.snap('left', [['low', low], ['high', high]], view()); }
      else { out.push([low, mid]); low = mid + 1; r.snap('right', [['low', low], ['high', high]], view()); }
    } else {
      const inside = a[mid] < target && target <= a[high];
      r.snap('rightSorted', [['mid', mid], ['high', high], ['sorted half', 'right'], ['target inside', inside]], view({ mid, marks: range(mid, high) }));
      if (inside) { out.push([low, mid]); low = mid + 1; r.snap('right2', [['low', low], ['high', high]], view()); }
      else { out.push([mid, high]); high = mid - 1; r.snap('left2', [['low', low], ['high', high]], view()); }
    }
  }
  r.snap('notfound', [['answer', -1]], view());
  const i = a.indexOf(target);
  return { trace: r.trace, other: i >= 0 ? i + 1 : a.length };
}

/** Lower bound: the first index whose number is >= x (where x would be inserted), with low = 0 and high = n (one past
 *  the end, since the answer can be n). "highLast": high starts at n - 1, so an x bigger than every number gets n - 1. */
function lowerBound({ a, x }, variant) {
  nums(a);
  const r = recorder();
  let low = 0;
  let high = variant === 'highLast' ? a.length - 1 : a.length;
  const out = [];
  const view = (o = {}) => arrayView(a, { ptrs: clean({ low, mid: o.mid, high: o.done ? undefined : high }), out, scan: o.mid, found: o.found });
  r.snap('start', [['low', low], ['high', high], ['x', x]], view());
  while (low < high) {
    const mid = Math.floor((low + high) / 2);
    r.checks += 1;
    r.snap('mid', [['low', low], ['high', high], ['mid', mid], ['a[mid]', a[mid]]], view({ mid }));
    if (a[mid] < x) { out.push([low, mid]); low = mid + 1; r.snap('right', [['low', low], ['high', high]], view()); }
    else { if (mid + 1 <= high - 1) out.push([mid + 1, high - 1]); high = mid; r.snap('left', [['low', low], ['high', high]], view()); }
  }
  r.snap('done', [['answer', low]], view({ done: true, found: low < a.length ? low : undefined }));
  const i = a.findIndex((v) => v >= x);
  return { trace: r.trace, other: i >= 0 ? i + 1 : a.length };
}

/* ---------- D2: stack and queue (chapter 8) ---------- */

const PAIRS = { ')': '(', ']': '[', '}': '{' };

/** Valid brackets with a stack: an opening bracket is pushed; a closing one must match the top, which is popped; at
 *  the end the stack must be empty. "noEmptyCheck": says "valid" at the end without checking that the stack is empty
 *  (so "((" passes). checks = letters looked at; the simple way removes "()" pairs again and again. */
function brackets({ s }, variant) {
  need(typeof s === 'string', 'brackets needs s');
  const r = recorder();
  const ch = [...s];
  const st = [];
  const views = (o = {}) => [arrayView(ch, { ptrs: o.i === undefined ? undefined : { i: o.i }, scan: o.i, marks: o.marks }), stackView(st, { pushed: o.pushed, popped: o.popped })];
  let simple = 0; // the simple way: delete a matching pair next to each other, scan again, until none is left
  for (let t = s; ;) { simple += t.length; const u = t.replace(/\(\)|\[\]|\{\}/, ''); if (u === t) break; t = u; }
  r.snap('start', [['s', s]], ...views());
  for (let i = 0; i < ch.length; i += 1) {
    const c = ch[i];
    r.checks += 1;
    if (!PAIRS[c]) {
      st.push(c);
      r.snap('push', [['i', i], ['char', c], ['stack', st.join(' ')]], ...views({ i, pushed: true }));
    } else if (!st.length || st[st.length - 1] !== PAIRS[c]) {
      r.snap('bad', [['i', i], ['char', c], ['top', st.length ? st[st.length - 1] : 'empty'], ['answer', false]], ...views({ i, marks: { [i]: 'bad' } }));
      return { trace: r.trace, other: simple };
    } else {
      const x = st.pop();
      r.snap('match', [['i', i], ['char', c], ['popped', x], ['stack', st.join(' ') || 'empty']], ...views({ i, popped: x, marks: { [i]: 'ok' } }));
    }
  }
  if (variant === 'noEmptyCheck' || !st.length) r.snap('yes', [['left on stack', st.length], ['answer', true]], ...views());
  else r.snap('left', [['left on stack', st.length], ['answer', false]], ...views());
  return { trace: r.trace, other: simple };
}

/** Next greater number to the right with a monotonic stack: the stack keeps indexes whose answer is not known yet, so
 *  their numbers go down from bottom to top; a bigger number pops every smaller one (it is their answer) and then
 *  waits itself. checks = pushes and pops (each index once each: at most 2n). "ifNotWhile": pops at most one number
 *  per step (if, not while), so some answers stay -1. */
function nextGreater({ a }, variant) {
  nums(a);
  const r = recorder();
  const ans = a.map(() => -1);
  const st = [];
  const views = (o = {}) => [arrayView(a, { ptrs: o.i === undefined ? undefined : { i: o.i }, scan: o.i, marks: o.marks }), stackView(st.map((k) => a[k]), { name: 'waiting (stack)', pushed: o.pushed, popped: o.popped }), arrayView(ans, { name: 'next greater', scan: o.set })];
  let simple = 0;
  a.forEach((v, i) => { for (let j = i + 1; j < a.length; j += 1) { simple += 1; if (a[j] > v) break; } });
  r.snap('start', [['n', a.length]], ...views());
  for (let i = 0; i < a.length; i += 1) {
    r.snap('look', [['i', i], ['a[i]', a[i]], ['stack', st.map((k) => a[k])]], ...views({ i }));
    let pops = 0;
    while (st.length && a[st[st.length - 1]] < a[i] && (variant !== 'ifNotWhile' || pops === 0)) {
      const k = st.pop();
      ans[k] = a[i];
      pops += 1;
      r.checks += 1;
      r.snap('pop', [['i', i], ['a[i]', a[i]], ['popped', a[k]], [`answer[${k}]`, a[i]]], ...views({ i, popped: a[k], set: k, marks: { [k]: 'ok' } }));
    }
    st.push(i);
    r.checks += 1;
    r.snap('push', [['i', i], ['pushed', a[i]], ['stack', st.map((k) => a[k])]], ...views({ i, pushed: true }));
  }
  r.snap('done', [['answer', ans]], ...views());
  return { trace: r.trace, other: simple };
}

/** Round robin at a counter: people wait in a queue; the front person gets one turn, and joins the back again if they
 *  still need more turns. t[k]: turns person k needs. checks = turns given. The simple way walks the whole line once a
 *  round. "joinFront": the person goes back to the front, so they are served again at once (a stack, not a queue). */
function roundRobin({ t }, variant) {
  nums(t, 't');
  const r = recorder();
  const left = [...t];
  const q = t.map((_, k) => k);
  const order = [];
  const views = (o = {}) => [queueView(q, { name: 'queue (person)', in: o.in, out: o.out, popped: o.popped }), arrayView(left, { name: 'turns left', scan: o.k, marks: Object.fromEntries(order.map((k) => [k, 'ok'])) })];
  r.snap('start', [['queue', [...q]]], ...views());
  while (q.length) {
    const k = q.shift();
    left[k] -= 1;
    r.checks += 1;
    if (left[k] > 0) {
      if (variant === 'joinFront') q.unshift(k); else q.push(k);
      r.snap('back', [['served', k], ['turns left', left[k]], ['queue', [...q]]], ...views({ k, in: variant === 'joinFront' ? 'front' : 'back' }));
    } else {
      order.push(k);
      r.snap('finish', [['served', k], ['turns left', 0], ['finished', [...order]]], ...views({ k, out: 'front', popped: k }));
    }
  }
  r.snap('done', [['order', order]], ...views());
  return { trace: r.trace, other: t.length * Math.max(0, ...t) };
}

/** Rotate a list right by k with a deque: take the number at the back and put it at the front, k % n times. checks =
 *  moves; the simple way shifts every number of a plain list one place for each step. "wrongEnd": takes from the
 *  front and puts at the back (a left rotation). */
function dequeRotate({ a, k }, variant) {
  nums(a);
  const r = recorder();
  const dq = [...a];
  const n = dq.length;
  const steps = n ? k % n : 0;
  r.snap('start', [['k', k], ['k % n', steps]], queueView(dq, { deque: true }));
  for (let s = 0; s < steps; s += 1) {
    r.checks += 1;
    if (variant === 'wrongEnd') { const x = dq.shift(); dq.push(x); r.snap('move', [['step', s + 1], ['moved', x]], queueView(dq, { deque: true, in: 'back' })); }
    else { const x = dq.pop(); dq.unshift(x); r.snap('move', [['step', s + 1], ['moved', x]], queueView(dq, { deque: true, in: 'front' })); }
  }
  r.snap('done', [['answer', dq]], queueView(dq, { deque: true }));
  return { trace: r.trace, other: steps * n };
}

/** Window maximum with a deque of indexes whose numbers go down from front to back: drop the front when it leaves the
 *  window, drop smaller numbers from the back (they can never be a maximum again), add i; the front is the maximum.
 *  checks = deque moves (each index joins and leaves once). "offByOne": the front leaves only when front < i - k, one
 *  step late, so a number from outside the window can be the "maximum". */
function windowMax({ a, k }, variant) {
  nums(a);
  need(k >= 1, 'windowMax needs k >= 1');
  const r = recorder();
  const dq = [];
  const res = [];
  const views = (i, o = {}) => [
    arrayView(a, { ptrs: i === undefined ? undefined : { i }, win: i === undefined ? undefined : [Math.max(0, i - k + 1), i], marks: o.marks }),
    queueView(dq.map((j) => a[j]), { name: 'deque (numbers)', deque: true, in: o.in, out: o.out, popped: o.popped }),
    arrayView(res, { name: 'maximums', scan: o.rec ? res.length - 1 : undefined }),
  ];
  r.snap('start', [['k', k]], ...views());
  for (let i = 0; i < a.length; i += 1) {
    if (dq.length && (variant === 'offByOne' ? dq[0] < i - k : dq[0] <= i - k)) {
      const j = dq.shift();
      r.checks += 1;
      r.snap('dropOld', [['i', i], ['left the window', a[j]]], ...views(i, { out: 'front', popped: a[j] }));
    }
    while (dq.length && a[dq[dq.length - 1]] <= a[i]) {
      const j = dq.pop();
      r.checks += 1;
      r.snap('dropSmall', [['i', i], ['a[i]', a[i]], ['dropped', a[j]]], ...views(i, { out: 'back', popped: a[j] }));
    }
    dq.push(i);
    r.checks += 1;
    r.snap('push', [['i', i], ['a[i]', a[i]], ['deque', dq.map((j) => a[j])]], ...views(i, { in: 'back' }));
    if (i >= k - 1) {
      res.push(a[dq[0]]);
      r.snap('record', [['window', `${i - k + 1} to ${i}`], ['max', a[dq[0]]]], ...views(i, { rec: true, marks: { [dq[0]]: 'ok' } }));
    }
  }
  r.snap('done', [['answer', res]], ...views());
  return { trace: r.trace, other: Math.max(0, a.length - k + 1) * k };
}

/* ---------- D2: linked lists (chapter 9) ---------- */

const chain = (values, prefix = 'n') => values.map((v, k) => ({ id: `${prefix}${k}`, v, next: k + 1 < values.length ? `${prefix}${k + 1}` : null }));

/** Insert x at position pos, or delete the node at position pos, walking prev from a dummy node in front of the head
 *  (so position 0 is like any other). Insert links node.next = prev.next first, then prev.next = node. checks = nodes
 *  walked; the simple way is a plain list, where every later number shifts one place. "noHeadCase": delete with no dummy: prev starts at the head and walks pos - 1 steps, so deleting position 0
 *  removes the second node instead. */
function listEdit({ values, op, pos, x }, variant) {
  nums(values, 'values');
  need(op === 'insert' || op === 'delete', 'listEdit op is insert or delete');
  const r = recorder();
  const nodes = chain(values);
  const byId = Object.fromEntries(nodes.map((nd) => [nd.id, nd]));
  const dummy = variant === 'noHeadCase' ? null : { id: 'd', v: 'dummy', next: nodes.length ? 'n0' : null };
  if (dummy) { nodes.unshift(dummy); byId.d = dummy; }
  let head = dummy ? 'd' : nodes.length ? 'n0' : null;
  const list = (ptrs, extra = []) => [listView(nodes, head, { ptrs, marks: Object.fromEntries(extra.map((id) => [id, 'lit'])) })];
  let prev = head;
  r.snap('start', [['op', op], ['pos', pos], ...(op === 'insert' ? [['x', x]] : [])], ...list(prev ? { prev } : undefined));
  const walk = variant === 'noHeadCase' ? pos - 1 : pos;
  for (let s = 0; s < walk && prev && byId[prev].next; s += 1) {
    prev = byId[prev].next;
    r.checks += 1;
    r.snap('walk', [['step', s + 1], ['prev', byId[prev].v]], ...list({ prev }));
  }
  if (op === 'insert') {
    const node = { id: 'new', v: x, next: byId[prev].next };
    nodes.push(node);
    byId.new = node;
    r.snap('link1', [['node', x], ['node.next', node.next ? byId[node.next].v : 'null']], ...list({ prev }), listView(nodes, 'new', { name: 'new node', ptrs: { node: 'new' } }));
    byId[prev].next = 'new';
    r.snap('link2', [['prev', byId[prev].v], ['prev.next', x]], ...list({ prev, node: 'new' }, ['new']));
  } else {
    const gone = prev ? byId[prev].next : null;
    if (gone) {
      byId[prev].next = byId[gone].next;
      r.snap('unlink', [['prev', byId[prev].v], ['removed', byId[gone].v]], ...list({ prev }));
    }
  }
  if (dummy) head = dummy.next;
  const left = [];
  for (let id = head, g = 0; id && g < nodes.length; id = byId[id].next, g += 1) left.push(byId[id].v);
  r.snap('done', [['list', left]], ...list(head ? { head } : undefined));
  return { trace: r.trace, other: Math.max(0, op === 'insert' ? values.length - pos : values.length - pos - 1) };
}

/** Reverse a linked list by turning every arrow round: save next, point cur back at prev, step prev and cur on. Two
 *  views: the part already reversed (from prev) and the part still to do (from cur). checks = arrows turned; the simple
 *  way copies the values out and builds a new list (2n). "noSave": turns the arrow before saving cur.next, so the rest
 *  of the list is lost after the first node. */
function listReverse({ values }, variant) {
  nums(values, 'values');
  const r = recorder();
  const nodes = chain(values);
  const byId = Object.fromEntries(nodes.map((nd) => [nd.id, nd]));
  let prev = null;
  let cur = nodes.length ? 'n0' : null;
  const v = (id) => (id ? byId[id].v : 'null');
  const views = (nxt) => [
    listView(nodes, prev, { name: 'reversed so far', ptrs: prev ? { prev } : undefined }),
    listView(nodes, cur, { name: 'still to do', ptrs: clean({ cur: cur || undefined, next: nxt && nxt !== cur ? nxt : undefined }) }),
  ];
  r.snap('start', [['prev', 'null'], ['cur', v(cur)]], ...views());
  while (cur) {
    let nxt = null;
    if (variant !== 'noSave') {
      nxt = byId[cur].next;
      r.snap('save', [['prev', v(prev)], ['cur', v(cur)], ['next', v(nxt)]], ...views(nxt));
    }
    byId[cur].next = prev;
    r.checks += 1;
    r.snap('flip', [['cur', v(cur)], ['cur.next', v(prev)]], ...views(nxt));
    prev = cur;
    cur = variant === 'noSave' ? byId[cur].next : nxt;
    r.snap('move', [['prev', v(prev)], ['cur', v(cur)]], ...views());
  }
  const out = [];
  for (let id = prev, g = 0; id && g < nodes.length; id = byId[id].next, g += 1) out.push(byId[id].v);
  r.snap('done', [['new head', v(prev)], ['list', out]], listView(nodes, prev, { name: 'reversed', ptrs: prev ? { head: prev } : undefined }));
  return { trace: r.trace, other: 2 * values.length };
}

/** Is there a loop? The tail's arrow goes back to node `pos` (-1: no loop). slow moves 1 node a step, fast 2; if they
 *  ever meet there is a loop, if fast reaches null there is none. Uses no extra memory: checks stays 0 (extra boxes),
 *  against a set of seen nodes (n boxes). "checkFirst": compares slow and fast before moving them, and they both start
 *  at the head, so it always says "loop". */
function floydCycle({ values, pos }, variant) {
  nums(values, 'values');
  const r = recorder();
  const nodes = chain(values);
  if (nodes.length && pos >= 0) nodes[nodes.length - 1].next = `n${pos}`;
  const byId = Object.fromEntries(nodes.map((nd) => [nd.id, nd]));
  const head = nodes.length ? 'n0' : null;
  let slow = head;
  let fast = head;
  let steps = 0;
  const view = (o = {}) => listView(nodes, head, { ptrs: clean({ slow: slow || undefined, fast: fast || undefined }), marks: o.marks });
  const v = (id) => (id ? byId[id].v : 'null');
  r.snap('start', [['slow', v(slow)], ['fast', v(fast)]], view());
  if (variant === 'checkFirst' && head) {
    r.snap('meet', [['slow', v(slow)], ['fast', v(fast)], ['answer', true]], view({ marks: { [slow]: 'bad' } }));
    return { trace: r.trace, other: values.length };
  }
  while (fast && byId[fast].next) {
    slow = byId[slow].next;
    fast = byId[byId[fast].next].next;
    steps += 1;
    r.snap('step', [['step', steps], ['slow', v(slow)], ['fast', v(fast)]], view());
    if (slow === fast) {
      r.snap('meet', [['step', steps], ['slow', v(slow)], ['fast', v(fast)], ['answer', true]], view({ marks: { [slow]: 'ok' } }));
      return { trace: r.trace, other: values.length };
    }
  }
  r.snap('end', [['fast', 'reached null'], ['answer', false]], view());
  return { trace: r.trace, other: values.length };
}

/** Merge two sorted linked lists: a tail pointer starts at a dummy node; attach the smaller front node of a and b,
 *  then whatever is left of the other list in one link. checks = compares. "noRest": the leftover nodes are never
 *  attached, so they are lost. */
function listMerge({ a, b }, variant) {
  nums(a);
  nums(b, 'b');
  const r = recorder();
  const A = chain(a, 'a');
  const B = chain(b, 'b');
  const all = [...A, ...B];
  const byId = Object.fromEntries(all.map((nd) => [nd.id, nd]));
  let p = A.length ? 'a0' : null;
  let q = B.length ? 'b0' : null;
  const merged = []; // ids attached after the dummy, in order
  const shown = () => { // the merged list from the dummy up to the tail
    const ns = [{ id: 'd', v: 'dummy', next: merged[0] || null }, ...merged.map((id, k) => ({ id, v: byId[id].v, next: merged[k + 1] || null }))];
    return listView(ns, 'd', { name: 'merged', ptrs: { tail: merged.length ? merged[merged.length - 1] : 'd' } });
  };
  const views = () => [listView(A, p, { name: 'list a', ptrs: p ? { p } : undefined }), listView(B, q, { name: 'list b', ptrs: q ? { q } : undefined }), shown()];
  r.snap('start', [['a', a], ['b', b]], ...views());
  while (p && q) {
    r.checks += 1;
    const takeA = byId[p].v <= byId[q].v;
    r.snap('compare', [['p.val', byId[p].v], ['q.val', byId[q].v], ['take', takeA ? byId[p].v : byId[q].v]], ...views());
    if (takeA) { merged.push(p); p = byId[p].next; r.snap('takeA', [['attached', byId[merged[merged.length - 1]].v]], ...views()); }
    else { merged.push(q); q = byId[q].next; r.snap('takeB', [['attached', byId[merged[merged.length - 1]].v]], ...views()); }
  }
  if (variant !== 'noRest' && (p || q)) {
    for (let id = p || q; id; id = byId[id].next) merged.push(id);
    p = null;
    q = null;
    r.snap('rest', [['attached the rest', merged.length]], ...views());
  }
  r.snap('done', [['merged', merged.map((id) => byId[id].v)]], ...views());
  return { trace: r.trace, other: nlogn(a.length + b.length) };
}

/* ---------- D2: recursion and backtracking (chapter 10) ---------- */

/** fact(n) = n * fact(n - 1), with fact(0) = 1: every call waits on the call stack for the one above it to return.
 *  checks = calls; the simple way is a loop with n multiplications. "baseOne": the base case is n == 1, so fact(0)
 *  calls fact(-1), fact(-2) ... until the stack overflows (the recorder stops at depth n + 5). */
function factCalls({ n }, variant) {
  need(Number.isInteger(n) && n >= 0 && n <= 8, 'factCalls needs 0 <= n <= 8');
  const r = recorder();
  const frames = [];
  r.snap('start', [['n', n]], callsView(frames));
  const fact = (k) => {
    frames.push({ call: `fact(${k})` });
    r.checks += 1;
    if (frames.length > n + 5) {
      r.snap('overflow', [['call', `fact(${k})`], ['depth', frames.length], ['error', 'stack overflow']], callsView(frames, { pushed: true }));
      throw STOP;
    }
    r.snap('call', [['call', `fact(${k})`], ['depth', frames.length]], callsView(frames, { pushed: true }));
    let v;
    if (variant === 'baseOne' ? k === 1 : k === 0) {
      v = 1;
      frames[frames.length - 1].note = '= 1';
      r.snap('base', [['call', `fact(${k})`], ['return', 1]], callsView(frames));
    } else {
      const sub = fact(k - 1);
      v = k * sub;
      frames[frames.length - 1].note = `= ${k} * ${sub} = ${v}`;
      r.snap('return', [['call', `fact(${k})`], ['return', v], ['depth', frames.length]], callsView(frames));
    }
    frames.pop();
    return v;
  };
  try {
    const v = fact(n);
    r.snap('done', [['answer', v], ['calls', r.checks]], callsView(frames, { popped: `fact(${n}) = ${v}` }));
  } catch (e) { if (e !== STOP) throw e; }
  return { trace: r.trace, other: n };
}

const fibValue = (k) => { let p = 0; let q = 1; for (let i = 0; i < k; i += 1) [p, q] = [q, p + q]; return p; };

/** The tree of calls of plain recursive fib(n): each call fib(k) is a node showing k, with its two calls below it; a
 *  call that has returned turns green, and a call for a number already worked out elsewhere is red (repeated work). checks = calls; the simple way is a loop (n - 1 additions).
 *  "returnOne": the base case returns 1 for n <= 1, so fib(0) is 1 and every answer is one place off. */
function fibTree({ n }, variant) {
  need(Number.isInteger(n) && n >= 1 && n <= 5, 'fibTree needs 1 <= n <= 5');
  const r = recorder();
  const nodes = [];
  const marks = {};
  const seen = new Set();
  let root = null;
  const view = (cur) => treeView(nodes, root, { cur, marks });
  const fib = (k, parent, side) => {
    const id = `c${nodes.length}`;
    nodes.push({ id, v: k, l: null, r: null });
    if (parent) nodes.find((nd) => nd.id === parent)[side] = id; else root = id;
    if (seen.has(k)) marks[id] = 'bad';
    seen.add(k);
    r.checks += 1;
    r.snap('call', [['call', `fib(${k})`], ['calls', r.checks]], view(id));
    if (k <= 1) {
      const v = variant === 'returnOne' ? 1 : k;
      if (!marks[id]) marks[id] = 'ok';
      r.snap('base', [['call', `fib(${k})`], ['return', v]], view(id));
      return v;
    }
    const x = fib(k - 1, id, 'l');
    const y = fib(k - 2, id, 'r');
    if (!marks[id]) marks[id] = 'ok';
    r.snap('add', [['call', `fib(${k})`], ['return', `${x} + ${y} = ${x + y}`]], view(id));
    return x + y;
  };
  const v = fib(n, null, null);
  r.snap('done', [['answer', v], ['calls', r.checks], ['repeated calls', Object.values(marks).filter((m) => m === 'bad').length]], view(undefined));
  return { trace: r.trace, other: Math.max(0, n - 1) };
}
const fibCallsCount = (n) => 2 * fibValue(n + 1) - 1;

const choose = (n, k) => { let v = 1; for (let i = 1; i <= k; i += 1) v = (v * (n - k + i)) / i; return Math.round(v); };

/** Grid paths with memoization: paths(r, c) = paths(r - 1, c) + paths(r, c - 1), 1 on the first row or column. Each
 *  answer is stored in the memo table the first time and read back after that. checks = calls; the simple way is the
 *  same recursion with no memo. "rowKey": the memo key is only r, so paths(2, 3) reads the answer stored for (2, 2). */
function pathsMemo({ r: rows, c: cols }, variant) {
  need(Number.isInteger(rows) && Number.isInteger(cols) && rows >= 1 && cols >= 1 && rows <= 5 && cols <= 6, 'pathsMemo needs a grid up to 5 x 6');
  const r = recorder();
  const cells = Array.from({ length: rows }, () => Array(cols).fill(null));
  const frames = [];
  const memo = new Map();
  const views = (o = {}) => [dpView(cells, { name: 'memo', cur: o.cur, from: o.from, rowLabels: cells.map((_, k) => `r${k + 1}`), colLabels: cells[0].map((_, k) => `c${k + 1}`) }), callsView(frames, { pushed: o.pushed })];
  r.snap('start', [['r', rows], ['c', cols]], ...views());
  const paths = (i, j) => {
    frames.push({ call: `paths(${i}, ${j})` });
    r.checks += 1;
    r.snap('call', [['call', `paths(${i}, ${j})`], ['calls', r.checks]], ...views({ cur: [i - 1, j - 1], pushed: true }));
    let v;
    const key = variant === 'rowKey' ? `${i}` : `${i},${j}`;
    if (i === 1 || j === 1) {
      v = 1;
      cells[i - 1][j - 1] = 1;
      r.snap('base', [['call', `paths(${i}, ${j})`], ['return', 1]], ...views({ cur: [i - 1, j - 1] }));
    } else if (memo.has(key)) {
      v = memo.get(key);
      r.snap('hit', [['call', `paths(${i}, ${j})`], ['memo key', key], ['return', v]], ...views({ cur: [i - 1, j - 1] }));
    } else {
      v = paths(i - 1, j) + paths(i, j - 1);
      memo.set(key, v);
      cells[i - 1][j - 1] = v;
      r.snap('store', [['call', `paths(${i}, ${j})`], ['memo key', key], ['return', v]], ...views({ cur: [i - 1, j - 1], from: [[i - 2, j - 1], [i - 1, j - 2]] }));
    }
    frames.pop();
    return v;
  };
  const v = paths(rows, cols);
  r.snap('done', [['answer', v], ['calls', r.checks]], ...views());
  return { trace: r.trace, other: 2 * choose(rows + cols - 2, rows - 1) - 1 };
}

const label = (xs) => (xs.length ? xs.join(',') : '[]');

/** Every subset by backtracking: record the path, then for each later number choose it, go deeper, and undo the
 *  choice. checks = calls (2^n); the simple way checks n bits for each of the 2^n masks. "noUndo": the choice is never
 *  undone (no pop), so the path keeps growing and the later subsets are wrong. */
function subsets({ a }, variant) {
  nums(a);
  need(a.length <= 4, 'subsets needs at most 4 numbers');
  const r = recorder();
  const path = [];
  const picked = [];
  const res = [];
  const frames = [];
  const views = (o = {}) => [arrayView(a, { ptrs: o.i === undefined ? undefined : { i: o.i }, marks: Object.fromEntries(picked.map((k) => [k, 'ok'])) }), arrayView(res.map(label), { name: 'subsets', scan: o.rec ? res.length - 1 : undefined }), callsView(frames, { pushed: o.pushed })];
  r.snap('start', [['n', a.length]], ...views());
  const dfs = (start) => {
    frames.push({ call: `dfs(${start}, [${path.join(', ')}])` });
    r.checks += 1;
    res.push([...path]);
    r.snap('record', [['start', start], ['path', [...path]], ['found', res.length]], ...views({ rec: true, pushed: true }));
    for (let i = start; i < a.length; i += 1) {
      path.push(a[i]);
      picked.push(i);
      r.snap('choose', [['i', i], ['path', [...path]]], ...views({ i }));
      dfs(i + 1);
      if (variant !== 'noUndo') {
        path.pop();
        picked.pop();
        r.snap('undo', [['i', i], ['path', [...path]]], ...views({ i }));
      }
    }
    frames.pop();
  };
  dfs(0);
  r.snap('done', [['subsets', res.length]], ...views());
  return { trace: r.trace, other: a.length * 2 ** a.length };
}

/** Every order (permutation) by backtracking: fill the next place with each number not used yet, go deeper, then undo:
 *  take it off the path and mark it unused again. checks = calls; the simple way tries every list of n picks with
 *  repeats (n^n) and throws the bad ones away. "noUnmark": the number is taken off the path but stays marked used, so
 *  most orders are never made. */
function permutations({ a }, variant) {
  nums(a);
  need(a.length <= 3, 'permutations needs at most 3 numbers');
  const r = recorder();
  const used = a.map(() => false);
  const path = [];
  const res = [];
  const frames = [];
  const views = (o = {}) => [arrayView(a, { ptrs: o.i === undefined ? undefined : { i: o.i }, marks: Object.fromEntries(used.map((u, k) => [k, u ? 'dim' : undefined]).filter(([, m]) => m)) }), arrayView(res.map(label), { name: 'orders', scan: o.rec ? res.length - 1 : undefined }), callsView(frames, { pushed: o.pushed })];
  r.snap('start', [['n', a.length]], ...views());
  const dfs = () => {
    frames.push({ call: `dfs([${path.join(', ')}])` });
    r.checks += 1;
    if (path.length === a.length) {
      res.push([...path]);
      r.snap('record', [['path', [...path]], ['found', res.length]], ...views({ rec: true, pushed: true }));
      frames.pop();
      return;
    }
    r.snap('call', [['path', [...path]], ['calls', r.checks]], ...views({ pushed: true }));
    for (let i = 0; i < a.length; i += 1) {
      if (used[i]) continue;
      used[i] = true;
      path.push(a[i]);
      r.snap('choose', [['i', i], ['path', [...path]]], ...views({ i }));
      dfs();
      path.pop();
      if (variant !== 'noUnmark') used[i] = false;
      r.snap('undo', [['i', i], ['path', [...path]], ['used', used.map((u, k) => (u ? a[k] : null)).filter((x) => x !== null)]], ...views({ i }));
    }
    frames.pop();
  };
  dfs();
  r.snap('done', [['orders', res.length]], ...views());
  return { trace: r.trace, other: a.length ** a.length };
}
const permCalls = (n) => { let s = 0; let t = 1; for (let k = 0; k <= n; k += 1) { s += t; t *= n - k; } return s; };

/** N-Queens: place one queen per row, trying each column; a square is safe when no queen shares its column or either
 *  diagonal; after the last row, count a solution, then take the queen back and try the next column (backtracking).
 *  checks = squares tried; the simple way tries every layout with one queen per row (n^n). "noDiag": checks columns
 *  only, so queens that attack along a diagonal are counted as safe. */
function nQueens({ n }, variant) {
  need(Number.isInteger(n) && n >= 1 && n <= 4, 'nQueens shows boards up to 4 x 4');
  const r = recorder();
  const cells = Array.from({ length: n }, () => Array(n).fill(''));
  const cols = new Set();
  const d1 = new Set();
  const d2 = new Set();
  let count = 0;
  const view = (o = {}) => gridView(cells, { name: 'board', cur: o.cur, marks: o.marks, rowLabels: cells.map((_, k) => `row ${k}`), colLabels: cells.map((_, k) => `${k}`) });
  r.snap('start', [['n', n], ['solutions', 0]], view());
  const place = (row) => {
    if (row === n) {
      count += 1;
      const marks = {};
      cells.forEach((line, y) => line.forEach((q, x) => { if (q) marks[`${y},${x}`] = 'ok'; }));
      r.snap('found', [['solutions', count]], view({ marks }));
      return;
    }
    for (let col = 0; col < n; col += 1) {
      r.checks += 1;
      const clash = cols.has(col) || (variant !== 'noDiag' && (d1.has(row - col) || d2.has(row + col)));
      if (clash) {
        r.snap('clash', [['row', row], ['col', col], ['safe', false]], view({ cur: [row, col], marks: { [`${row},${col}`]: 'bad' } }));
        continue;
      }
      cells[row][col] = 'Q';
      cols.add(col); d1.add(row - col); d2.add(row + col);
      r.snap('place', [['row', row], ['col', col], ['safe', true]], view({ cur: [row, col] }));
      place(row + 1);
      cells[row][col] = '';
      cols.delete(col); d1.delete(row - col); d2.delete(row + col);
      r.snap('remove', [['row', row], ['col', col], ['solutions', count]], view({ cur: [row, col] }));
    }
  };
  place(0);
  r.snap('done', [['solutions', count], ['tried', r.checks]], view());
  return { trace: r.trace, other: n ** n };
}
const queensTries = (n) => { // squares tried by the backtracking for all solutions (no snapshots)
  let tries = 0;
  const cols = new Set(); const d1 = new Set(); const d2 = new Set();
  const place = (row) => {
    if (row === n) return;
    for (let col = 0; col < n; col += 1) {
      tries += 1;
      if (cols.has(col) || d1.has(row - col) || d2.has(row + col)) continue;
      cols.add(col); d1.add(row - col); d2.add(row + col);
      place(row + 1);
      cols.delete(col); d1.delete(row - col); d2.delete(row + col);
    }
  };
  place(0);
  return tries;
};

/* ---------- D2: trees and BST (chapter 11) ---------- */

/** A binary tree from its level order (null: no node): { list, root, byId } (the same rule as treeBfs). */
function buildTree(values) {
  const nodes = values.map((v, k) => (v === null ? null : { id: `t${k}`, v, l: null, r: null }));
  let child = 1;
  nodes.forEach((nd) => {
    if (!nd) return;
    if (child < values.length) { nd.l = nodes[child]?.id ?? null; child += 1; }
    if (child < values.length) { nd.r = nodes[child]?.id ?? null; child += 1; }
  });
  const list = nodes.filter(Boolean);
  return { list, root: list[0]?.id ?? null, byId: Object.fromEntries(list.map((nd) => [nd.id, nd])) };
}

/** Tree words: visit every node from the root down (pre-order) and say what it is: the root, a leaf (no children) or
 *  an inside node, with its depth. checks = nodes visited. "leftOnly": a node counts as a leaf when it has no left
 *  child, so a node with only a right child is counted too. */
function treeWords({ values }, variant) {
  const r = recorder();
  const { list, root, byId } = buildTree(values);
  const marks = {};
  let leaves = 0;
  let height = 0;
  const view = (cur) => treeView(list, root, { cur, marks });
  r.snap('start', [['root', root ? byId[root].v : 'none'], ['nodes', list.length]], view(root || undefined));
  const walk = (id, depth) => {
    if (!id) return;
    const nd = byId[id];
    r.checks += 1;
    height = Math.max(height, depth);
    const leaf = variant === 'leftOnly' ? !nd.l : !nd.l && !nd.r;
    if (leaf) { leaves += 1; marks[id] = 'ok'; }
    r.snap(leaf ? 'leaf' : 'inner', [['node', nd.v], ['depth', depth], ['children', [nd.l, nd.r].filter(Boolean).length], ['leaves', leaves]], view(id));
    walk(nd.l, depth + 1);
    walk(nd.r, depth + 1);
  };
  walk(root, 0);
  r.snap('done', [['leaves', leaves], ['height', height]], view(undefined));
  return { trace: r.trace, other: list.length };
}

/** Depth-first walk that writes all three orders at once: pre-order when it arrives at a node, in-order between its
 *  left and right subtrees, post-order when it leaves. checks = nodes visited. "inEarly": the in-order line is above
 *  the left call, so the "in-order" list comes out as pre-order. */
function treeDfs({ values }, variant) {
  const r = recorder();
  const { list, root, byId } = buildTree(values);
  const pre = [];
  const ino = [];
  const post = [];
  const views = (cur, o = {}) => [treeView(list, root, { cur }), arrayView(pre, { name: 'pre-order', scan: o.k === 'pre' ? pre.length - 1 : undefined }), arrayView(ino, { name: 'in-order', scan: o.k === 'in' ? ino.length - 1 : undefined }), arrayView(post, { name: 'post-order', scan: o.k === 'post' ? post.length - 1 : undefined })];
  r.snap('start', [['root', root ? byId[root].v : 'none']], ...views(undefined));
  const walk = (id) => {
    if (!id) return;
    const nd = byId[id];
    r.checks += 1;
    pre.push(nd.v);
    r.snap('pre', [['node', nd.v], ['pre-order', [...pre]]], ...views(id, { k: 'pre' }));
    if (variant === 'inEarly') { ino.push(nd.v); r.snap('in', [['node', nd.v], ['in-order', [...ino]]], ...views(id, { k: 'in' })); }
    walk(nd.l);
    if (variant !== 'inEarly') { ino.push(nd.v); r.snap('in', [['node', nd.v], ['in-order', [...ino]]], ...views(id, { k: 'in' })); }
    walk(nd.r);
    post.push(nd.v);
    r.snap('post', [['node', nd.v], ['post-order', [...post]]], ...views(id, { k: 'post' }));
  };
  walk(root);
  r.snap('done', [['pre', pre], ['in', ino], ['post', post]], ...views(undefined));
  return { trace: r.trace, other: list.length };
}

/** Level by level with a queue: count the queue (size) at the start of a level, take exactly that many nodes off the
 *  front and add their children at the back. checks = nodes visited. "liveSize": the loop compares with the queue's
 *  length as it changes, so children join the level they were found in. */
function treeLevels({ values }, variant) {
  const r = recorder();
  const { list, root, byId } = buildTree(values);
  const q = root ? [root] : [];
  const levels = [];
  const order = [];
  const name = (id) => byId[id].v;
  const views = (cur, o = {}) => [treeView(list, root, { cur, order }), queueView(q.map(name), { name: 'queue', out: o.out, popped: o.popped }), arrayView(levels.map(label), { name: 'levels', scan: o.rec ? levels.length - 1 : undefined })];
  r.snap('start', [['queue', q.map(name)]], ...views(undefined));
  while (q.length) {
    const size = q.length;
    const level = [];
    r.snap('level', [['level', levels.length], ['size', size], ['queue', q.map(name)]], ...views(undefined));
    for (let i = 0; variant === 'liveSize' ? i < q.length : i < size; i += 1) {
      const id = q.shift();
      order.push(id);
      level.push(name(id));
      r.checks += 1;
      for (const c of [byId[id].l, byId[id].r]) if (c) q.push(c);
      r.snap('visit', [['visit', name(id)], ['this level', [...level]], ['queue', q.map(name)]], ...views(id, { out: 'front', popped: name(id) }));
    }
    levels.push(level);
    r.snap('store', [['level', levels.length - 1], ['nodes', level]], ...views(undefined, { rec: true }));
  }
  r.snap('done', [['levels', levels]], ...views(undefined));
  return { trace: r.trace, other: list.length };
}

/** Height and diameter in one walk from the leaves up: a node's height is 1 + the taller child's height (an empty
 *  child is 0), and the longest path that turns at this node has height(left) + height(right) edges; the diameter is
 *  the best of those. checks = nodes visited; the simple way works out the height again from every node (the sum of
 *  all subtree sizes). "onlyRoot": the path through the root is the only one tried, so a longer path lower down is
 *  missed. */
function treeHeight({ values }, variant) {
  const r = recorder();
  const { list, root, byId } = buildTree(values);
  const marks = {};
  const frames = [];
  let best = 0;
  const views = (cur, o = {}) => [treeView(list, root, { cur, marks }), callsView(frames, { pushed: o.pushed })];
  r.snap('start', [['root', root ? byId[root].v : 'none']], ...views(undefined));
  let simple = 0;
  const size = (id) => (id ? 1 + size(byId[id].l) + size(byId[id].r) : 0);
  list.forEach((nd) => { simple += size(nd.id); });
  const h = (id) => {
    if (!id) return 0;
    const nd = byId[id];
    frames.push({ call: `height(${nd.v})` });
    r.checks += 1;
    r.snap('call', [['node', nd.v], ['depth', frames.length]], ...views(id, { pushed: true }));
    const hl = h(nd.l);
    const hr = h(nd.r);
    if (variant !== 'onlyRoot' || id === root) best = Math.max(best, hl + hr);
    const height = 1 + Math.max(hl, hr);
    marks[id] = 'ok';
    frames[frames.length - 1].note = `= ${height}`;
    r.snap('combine', [['node', nd.v], ['left h', hl], ['right h', hr], ['height', height], ['diameter', best]], ...views(id));
    frames.pop();
    return height;
  };
  const height = h(root);
  r.snap('done', [['height', height], ['diameter', best]], ...views(undefined));
  return { trace: r.trace, other: simple };
}

/** Binary search tree: insert each number by walking down (smaller: left, bigger: right) to an empty spot and linking
 *  the new node there; then search for `find` the same way. checks = nodes looked at in the search; the simple way
 *  scans the numbers one by one. "notLinked": the new node is made but never linked to its parent, so the tree never
 *  grows past the root. */
function bstInsert({ insert, find }, variant) {
  nums(insert, 'insert');
  const r = recorder();
  const list = [];
  let root = null;
  const byId = {};
  const view = (cur, marks) => treeView(list, root, { cur, marks });
  r.snap('start', [['insert', insert], ['find', find]], view(undefined));
  insert.forEach((x, k) => {
    const node = { id: `t${k}`, v: x, l: null, r: null };
    if (!root) {
      root = node.id; list.push(node); byId[node.id] = node;
      r.snap('place', [['insert', x], ['placed', 'as the root']], view(node.id));
      return;
    }
    let cur = root;
    for (;;) {
      const nd = byId[cur];
      const side = x < nd.v ? 'l' : 'r';
      r.snap('cmp', [['insert', x], ['at', nd.v], ['go', side === 'l' ? 'left' : 'right']], view(cur));
      if (nd[side]) { cur = nd[side]; continue; }
      if (variant !== 'notLinked') { nd[side] = node.id; list.push(node); byId[node.id] = node; }
      r.snap('place', [['insert', x], ['placed', `${side === 'l' ? 'left' : 'right'} of ${nd.v}`]], view(variant === 'notLinked' ? cur : node.id));
      break;
    }
  });
  let cur = root;
  while (cur) {
    const nd = byId[cur];
    r.checks += 1;
    if (nd.v === find) {
      r.snap('found', [['find', find], ['at', nd.v], ['answer', true]], view(cur, { [cur]: 'ok' }));
      const i = insert.indexOf(find);
      return { trace: r.trace, other: i >= 0 ? i + 1 : insert.length };
    }
    r.snap('look', [['find', find], ['at', nd.v], ['go', find < nd.v ? 'left' : 'right']], view(cur));
    cur = find < nd.v ? nd.l : nd.r;
  }
  r.snap('missing', [['find', find], ['answer', false]], view(undefined));
  return { trace: r.trace, other: insert.length };
}

/** Is it a valid BST? Every node must be inside the range its ancestors allow (low, high): going left makes the node
 *  the new high, going right the new low. checks = nodes checked; the simple way compares each node with every node
 *  below it. "parentOnly": each node is compared only with its own two children, so a number deeper down on the wrong
 *  side of a grandparent is missed. */
function bstValidate({ values }, variant) {
  const r = recorder();
  const { list, root, byId } = buildTree(values);
  const marks = {};
  const view = (cur) => treeView(list, root, { cur, marks });
  let simple = 0;
  const size = (id) => (id ? 1 + size(byId[id].l) + size(byId[id].r) : 0);
  list.forEach((nd) => { simple += size(nd.id) - 1; });
  r.snap('start', [['root', root ? byId[root].v : 'none']], view(undefined));
  const check = (id, lo, hi) => {
    if (!id) return true;
    const nd = byId[id];
    r.checks += 1;
    let ok;
    let vars;
    if (variant === 'parentOnly') {
      ok = (!nd.l || byId[nd.l].v < nd.v) && (!nd.r || byId[nd.r].v > nd.v);
      vars = [['node', nd.v], ['left child', nd.l ? byId[nd.l].v : null], ['right child', nd.r ? byId[nd.r].v : null]];
    } else {
      ok = (lo === null || nd.v > lo) && (hi === null || nd.v < hi);
      vars = [['node', nd.v], ['low', lo], ['high', hi]];
    }
    marks[id] = ok ? 'ok' : 'bad';
    r.snap(ok ? 'check' : 'bad', [...vars, ['ok', ok]], view(id));
    if (!ok) return false;
    return check(nd.l, lo, nd.v) && check(nd.r, nd.v, hi);
  };
  const ok = check(root, null, null);
  r.snap(ok ? 'yes' : 'no', [['answer', ok]], view(undefined));
  return { trace: r.trace, other: simple };
}

/** Lowest common ancestor in a BST: from the root, if p and q are both smaller go left, both bigger go right;
 *  otherwise they split here (or one of them is here), and this node is the answer. checks = nodes looked at; the
 *  simple way walks the whole tree to find both paths (n). "lte": uses <= and >=, so when a node equals p or q the
 *  walk goes on past the answer. */
function bstLca({ values, p, q }, variant) {
  const r = recorder();
  const { list, root, byId } = buildTree(values);
  const marks = {};
  list.forEach((nd) => { if (nd.v === p || nd.v === q) marks[nd.id] = 'lit'; });
  const view = (cur, o = {}) => treeView(list, root, { cur, marks: { ...marks, ...o } });
  r.snap('start', [['p', p], ['q', q]], view(undefined));
  let cur = root;
  while (cur) {
    const nd = byId[cur];
    r.checks += 1;
    const left = variant === 'lte' ? p <= nd.v && q <= nd.v : p < nd.v && q < nd.v;
    const right = variant === 'lte' ? p >= nd.v && q >= nd.v : p > nd.v && q > nd.v;
    if (left) { r.snap('left', [['node', nd.v], ['p', p], ['q', q], ['go', 'left']], view(cur)); cur = nd.l; }
    else if (right) { r.snap('right', [['node', nd.v], ['p', p], ['q', q], ['go', 'right']], view(cur)); cur = nd.r; }
    else {
      r.snap('split', [['node', nd.v], ['p', p], ['q', q], ['answer', nd.v]], view(cur, { [cur]: 'ok' }));
      return { trace: r.trace, other: list.length };
    }
  }
  r.snap('none', [['answer', 'none']], view(undefined));
  return { trace: r.trace, other: list.length };
}

/* ---------- the catalogue ---------- */

const pairsN = ({ n }) => (n * (n - 1)) / 2;

/** name -> { run, cost, keys, variants }. keys: every code line key the recorder can give (a lesson's code must have
 *  each key it shows). */
export const RECORDERS = {
  ...D3_RECORDERS, // chapters 12 to 16 (recordersD3.js)
  ...BASICS_RECORDERS, // PLAN DSA-BEGINNER chapter 1, Coding basics in Python (recordersBasics.js)
  ...RECURSION_RECORDERS, // PLAN DSA-BEGINNER chapter 8, the new recursion lessons 8.2 and 8.3 (recordersRecursion.js)
  ...STRINGS_RECORDERS, // PLAN DSA-BEGINNER new lessons of chapters 4 and 5 (recordersStrings.js)
  ...F_RECORDERS, // PLAN DSA-BEGINNER chapters 18 to 20 (recordersF.js)
  linearSearch: { run: linearSearch, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'check', 'found', 'notfound'], variants: ['noStop'] },
  binarySearch: { run: binarySearch, cost: ({ n }) => ({ mine: log2floor(n) + 1, other: n }), keys: ['start', 'mid', 'found', 'right', 'left', 'notfound', 'stuck'], variants: ['ltBug', 'highMid'] },
  halving: { run: halving, cost: ({ n }) => ({ mine: log2ceil(n), other: n }), keys: ['start', 'mid', 'right', 'left', 'done'], variants: ['toZero'] },
  sumLoop: { run: sumLoop, cost: ({ n }) => ({ mine: n + 1, other: 1 }), keys: ['init', 'add', 'ret'], variants: [] },
  allPairs: { run: allPairs, cost: ({ n }) => ({ mine: pairsN({ n }), other: n }), keys: ['start', 'compare', 'found', 'none'], variants: ['fromI'] },
  newList: { run: newList, cost: ({ n }) => ({ mine: n, other: 0 }), keys: ['start', 'copy', 'ret', 'ipStart', 'double', 'ipRet'], variants: ['inPlace'] },
  indexAddress: { run: indexAddress, cost: ({ n }) => ({ mine: 1, other: n }), keys: ['start', 'calc', 'read', 'outside'], variants: [] },
  findMax: { run: findMax, cost: ({ n }) => ({ mine: n - 1, other: n * (n - 1) }), keys: ['init', 'compare', 'update', 'ret'], variants: ['zeroStart'] },
  reverseInPlace: { run: reverseInPlace, cost: ({ n }) => ({ mine: Math.floor(n / 2), other: n }), keys: ['start', 'swap', 'done'], variants: ['fullLoop'] },
  insertShift: { run: insertShift, cost: ({ n }) => ({ mine: n, other: 1 }), keys: ['start', 'shift', 'put'], variants: ['leftShift'] },
  palindrome: { run: palindrome, cost: ({ n }) => ({ mine: Math.floor(n / 2), other: n }), keys: ['start', 'compare', 'no', 'yes'], variants: ['offByOne'] },
  countValues: { run: countValues, cost: ({ n, k }) => ({ mine: n + k, other: n * k }), keys: ['start', 'count', 'best'], variants: ['tieLast'] },
  hashBuckets: { run: hashBuckets, cost: ({ n, m, compare }) => ({ mine: Math.ceil(n / (m || 1)), other: compare === 'spread' ? 1 : n }), keys: ['start', 'put', 'look', 'compare', 'found', 'missing'], variants: ['absMod'] },
  twoSum: { run: twoSum, cost: ({ n }) => ({ mine: n, other: pairsN({ n }) }), keys: ['start', 'need', 'found', 'store', 'none'], variants: ['insertFirst'] },
  anagram: { run: anagram, cost: ({ n }) => ({ mine: 2 * n, other: n * n }), keys: ['start', 'add', 'sub', 'no', 'yes'], variants: ['setCompare'] },
  firstRepeat: { run: firstRepeat, cost: ({ n }) => ({ mine: n, other: pairsN({ n }) }), keys: ['start', 'check', 'found', 'add', 'none'], variants: ['addFirst'] },
  pairSum: { run: pairSum, cost: ({ n }) => ({ mine: n - 1, other: pairsN({ n }) }), keys: ['start', 'sum', 'found', 'moveLeft', 'moveRight', 'ret'], variants: ['lte'] },
  middle: { run: middle, cost: ({ n }) => ({ mine: Math.floor(n / 2), other: n + Math.floor(n / 2) }), keys: ['start', 'step', 'ret'], variants: ['ltN'] },
  removeDuplicates: { run: removeDuplicates, cost: ({ n }) => ({ mine: n - 1, other: pairsN({ n }) }), keys: ['empty', 'start', 'compare', 'write', 'ret'], variants: ['emptyBug'] },
  fixedWindow: { run: fixedWindow, cost: ({ n, k }) => ({ mine: n, other: (n - k + 1) * k }), keys: ['first', 'slide', 'ret'], variants: ['stopEarly'] },
  minWindow: { run: minWindow, cost: ({ n }) => ({ mine: 2 * n, other: tri(n) }), keys: ['start', 'grow', 'shrink', 'ret'], variants: ['ifShrink'] },
  longestUnique: { run: longestUnique, cost: ({ n }) => ({ mine: n, other: tri(n) }), keys: ['start', 'look', 'jump', 'store', 'ret'], variants: ['noMax'] },
  prefixBuild: { run: prefixBuild, cost: ({ n }) => ({ mine: n, other: tri(n) }), keys: ['start', 'add', 'done'], variants: ['startFirst'] },
  rangeSums: { run: rangeSums, cost: ({ n, q }) => ({ mine: n + q, other: n * q }), keys: ['built', 'query', 'ret'], variants: ['offByOne'] },
  subarraySum: { run: subarraySum, cost: ({ n }) => ({ mine: n, other: tri(n) }), keys: ['start', 'need', 'found', 'store', 'ret'], variants: ['noSeed'] },
  stackOps: { run: stackOps, cost: ({ n }) => ({ mine: n, other: pairsCount(n) }), keys: ['start', 'push', 'pop'], variants: ['fromBottom'] },
  queueOps: { run: queueOps, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'push', 'pop'], variants: [] },
  listWalk: { run: listWalk, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'check', 'found', 'notfound'], variants: ['nextCheck'] },
  listLength: { run: listLength, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'count', 'done'], variants: ['nextCheck'] },
  treeBfs: { run: treeBfs, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'visit', 'done'], variants: [] },
  graphBfs: { run: graphBfs, cost: ({ n, e }) => ({ mine: n + e, other: n + e }), keys: ['start', 'visit', 'done'], variants: [] },
  gridFlood: { run: gridFlood, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'visit', 'done'], variants: [] },
  dpStairs: { run: dpStairs, cost: ({ n }) => ({ mine: n - 1, other: 2 ** n }), keys: ['base', 'fill', 'ret'], variants: [] },
  fibCalls: { run: fibCalls, cost: ({ n }) => ({ mine: n + 1, other: 2 ** n }), keys: ['start', 'call', 'return', 'done'], variants: [] },
  // D2: chapters 6 to 11
  bubbleSort: { run: bubbleSort, cost: ({ n }) => ({ mine: pairsCount(n), other: nlogn(n) }), keys: ['start', 'compare', 'swap', 'passEnd', 'done'], variants: ['noTemp'] },
  selectionSort: { run: selectionSort, cost: ({ n }) => ({ mine: n - 1, other: pairsCount(n) }), keys: ['start', 'pass', 'compare', 'newMin', 'swap', 'done'], variants: ['minFromZero'] },
  insertionSort: { run: insertionSort, cost: ({ n }) => ({ mine: n - 1, other: pairsCount(n) }), keys: ['start', 'pick', 'compare', 'shift', 'place', 'done'], variants: ['jGtZero'] },
  mergeSort: { run: mergeSort, cost: ({ n }) => ({ mine: nlogn(n), other: pairsCount(n) }), keys: ['start', 'split', 'take', 'rest', 'copy', 'done'], variants: ['noRest'] },
  quickSort: { run: quickSort, cost: ({ n }) => ({ mine: nlogn(n), other: pairsCount(n) }), keys: ['start', 'pivot', 'compare', 'swap', 'place', 'done', 'stuck'], variants: ['keepPivot'] },
  sortTable: { run: sortTable, cost: ({ n }) => ({ mine: nlogn(n), other: pairsCount(n) }), keys: ['start', 'run', 'done'], variants: [] },
  firstLast: { run: firstLast, cost: ({ n }) => ({ mine: 2 * (log2floor(n) + 1), other: n }), keys: ['start', 'mid', 'recFirst', 'recLast', 'stop', 'right', 'left', 'done'], variants: ['stopAtFound'] },
  answerSearch: { run: answerSearch, cost: ({ n }) => ({ mine: log2ceil(n), other: n }), keys: ['start', 'try', 'fits', 'tooSmall', 'done'], variants: ['highMinus'] },
  rotatedSearch: { run: rotatedSearch, cost: ({ n }) => ({ mine: log2floor(n) + 1, other: n }), keys: ['start', 'mid', 'found', 'leftSorted', 'rightSorted', 'left', 'right', 'left2', 'right2', 'notfound'], variants: ['ltSorted'] },
  lowerBound: { run: lowerBound, cost: ({ n }) => ({ mine: log2floor(n) + 1, other: n }), keys: ['start', 'mid', 'right', 'left', 'done'], variants: ['highLast'] },
  brackets: { run: brackets, cost: ({ n }) => ({ mine: n, other: (n * (n + 2)) / 4 }), keys: ['start', 'push', 'match', 'bad', 'left', 'yes'], variants: ['noEmptyCheck'] },
  nextGreater: { run: nextGreater, cost: ({ n }) => ({ mine: 2 * n, other: pairsCount(n) }), keys: ['start', 'look', 'pop', 'push', 'done'], variants: ['ifNotWhile'] },
  roundRobin: { run: roundRobin, cost: ({ n }) => ({ mine: tri(n), other: n * n }), keys: ['start', 'back', 'finish', 'done'], variants: ['joinFront'] },
  dequeRotate: { run: dequeRotate, cost: ({ n, k }) => ({ mine: k % n, other: (k % n) * n }), keys: ['start', 'move', 'done'], variants: ['wrongEnd'] },
  windowMax: { run: windowMax, cost: ({ n, k }) => ({ mine: 2 * n, other: (n - k + 1) * k }), keys: ['start', 'dropOld', 'dropSmall', 'push', 'record', 'done'], variants: ['offByOne'] },
  listEdit: { run: listEdit, cost: ({ n }) => ({ mine: 0, other: n }), keys: ['start', 'walk', 'link1', 'link2', 'unlink', 'done'], variants: ['noHeadCase'] },
  listReverse: { run: listReverse, cost: ({ n }) => ({ mine: n, other: 2 * n }), keys: ['start', 'save', 'flip', 'move', 'done'], variants: ['noSave'] },
  floydCycle: { run: floydCycle, cost: ({ n }) => ({ mine: 0, other: n }), keys: ['start', 'step', 'meet', 'end'], variants: ['checkFirst'] },
  listMerge: { run: listMerge, cost: ({ n }) => ({ mine: n - 1, other: nlogn(n) }), keys: ['start', 'compare', 'takeA', 'takeB', 'rest', 'done'], variants: ['noRest'] },
  factCalls: { run: factCalls, cost: ({ n }) => ({ mine: n + 1, other: n }), keys: ['start', 'call', 'base', 'return', 'done', 'overflow'], variants: ['baseOne'] },
  fibTree: { run: fibTree, cost: ({ n }) => ({ mine: fibCallsCount(n), other: n - 1 }), keys: ['call', 'base', 'add', 'done'], variants: ['returnOne'] },
  pathsMemo: { run: pathsMemo, cost: ({ n }) => ({ mine: 1 + 2 * (n - 1) * (n - 1), other: 2 * choose(2 * n - 2, n - 1) - 1 }), keys: ['start', 'call', 'base', 'hit', 'store', 'done'], variants: ['rowKey'] },
  subsets: { run: subsets, cost: ({ n }) => ({ mine: 2 ** n, other: n * 2 ** n }), keys: ['start', 'record', 'choose', 'undo', 'done'], variants: ['noUndo'] },
  permutations: { run: permutations, cost: ({ n }) => ({ mine: permCalls(n), other: n ** n }), keys: ['start', 'call', 'record', 'choose', 'undo', 'done'], variants: ['noUnmark'] },
  nQueens: { run: nQueens, cost: ({ n }) => ({ mine: queensTries(n), other: n ** n }), keys: ['start', 'clash', 'place', 'remove', 'found', 'done'], variants: ['noDiag'] },
  treeWords: { run: treeWords, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'leaf', 'inner', 'done'], variants: ['leftOnly'] },
  treeDfs: { run: treeDfs, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'pre', 'in', 'post', 'done'], variants: ['inEarly'] },
  treeLevels: { run: treeLevels, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'level', 'visit', 'store', 'done'], variants: ['liveSize'] },
  treeHeight: { run: treeHeight, cost: ({ n }) => ({ mine: n, other: tri(n) }), keys: ['start', 'call', 'combine', 'done'], variants: ['onlyRoot'] },
  bstInsert: { run: bstInsert, cost: ({ n }) => ({ mine: log2floor(n) + 1, other: n }), keys: ['start', 'cmp', 'place', 'look', 'found', 'missing'], variants: ['notLinked'] },
  bstValidate: { run: bstValidate, cost: ({ n }) => ({ mine: n, other: pairsCount(n) }), keys: ['start', 'check', 'bad', 'yes', 'no'], variants: ['parentOnly'] },
  bstLca: { run: bstLca, cost: ({ n }) => ({ mine: log2floor(n) + 1, other: n }), keys: ['start', 'left', 'right', 'split', 'none'], variants: ['lte'] },
};

/** Runs one of a lesson's runs: { algo, input, variant? } -> { trace, other }. */
export function record(run) {
  const R = RECORDERS[run?.algo];
  if (!R) throw new Error(`dsa recorder: no recorder "${run?.algo}"`);
  if (run.variant !== undefined && !R.variants.includes(run.variant)) throw new Error(`dsa recorder: ${run.algo} has no variant "${run.variant}"`);
  return R.run(copy(run.input || {}), run.variant);
}
