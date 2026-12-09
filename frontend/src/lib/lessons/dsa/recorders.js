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
// Every recorder: run(input, variant) -> { trace, other }  (other: the simple way's count for the same input, the race
// bar's second bar), cost(args) -> { mine, other } for a big input (the cost step's race: "about 20 checks for
// 1,000,000"), keys: every code line key it uses, variants: the classic bugs it can play (trap steps).

import { D3_RECORDERS } from './recordersD3.js';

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
const listView = (nodes, head, o = {}) => clean({ kind: 'list', nodes: copy(nodes), head, ptrs: o.ptrs, marks: o.marks && Object.keys(o.marks).length ? { ...o.marks } : undefined });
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

/** One by one from the left; stops at the first match ("noStop": the trap of checking every item anyway). */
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
      r.snap('right', [['low', low], ['high', high], ['mid', mid], ['a[mid]', a[mid]]], view());
    } else {
      out.push([variant === 'highMid' ? mid + 1 : mid, high]);
      high = variant === 'highMid' ? mid : mid - 1;
      if (out[out.length - 1][0] > out[out.length - 1][1]) out.pop();
      r.snap('left', [['low', low], ['high', high], ['mid', mid], ['a[mid]', a[mid]]], view());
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
  r.snap('start', [['len(s)', sa.length], ['len(t)', ta.length]], ...views());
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

/** Stack of plates: "push x" puts a plate on top, "pop" takes the top one. */
function stackOps({ ops }) {
  const r = recorder();
  const items = [];
  r.snap('start', [['size', 0]], stackView(items));
  for (const op of ops) {
    r.checks += 1;
    if (op.startsWith('push ')) {
      items.push(Number(op.slice(5)));
      r.snap('push', [['push', items[items.length - 1]], ['top', items[items.length - 1]], ['size', items.length]], stackView(items, { pushed: true }));
    } else {
      const x = items.pop();
      r.snap('pop', [['pop', x ?? 'empty'], ['top', items.length ? items[items.length - 1] : 'empty'], ['size', items.length]], stackView(items, { popped: x ?? null }));
    }
  }
  return { trace: r.trace, other: ops.length };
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

/** Walk a linked list node by node from head (cur = cur.next) until the value is found. */
function listWalk({ values, find }) {
  nums(values, 'values');
  const r = recorder();
  const nodes = values.map((v, k) => ({ id: `n${k}`, v, next: k + 1 < values.length ? `n${k + 1}` : null }));
  const head = nodes.length ? 'n0' : null;
  r.snap('start', [['find', find]], listView(nodes, head, { ptrs: head ? { head, cur: head } : undefined }));
  for (const node of nodes) {
    r.checks += 1;
    const hit = node.v === find;
    r.snap(hit ? 'found' : 'check', [['cur.val', node.v], ['find', find]], listView(nodes, head, { ptrs: { head, cur: node.id }, marks: { [node.id]: hit ? 'ok' : 'lit' } }));
    if (hit) return { trace: r.trace, other: values.length };
  }
  r.snap('notfound', [['cur', 'null']], listView(nodes, head, { ptrs: head ? { head } : undefined }));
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

/* ---------- the catalogue ---------- */

const pairsN = ({ n }) => (n * (n - 1)) / 2;

/** name -> { run, cost, keys, variants }. keys: every code line key the recorder can give (a lesson's code must have
 *  each key it shows). */
export const RECORDERS = {
  ...D3_RECORDERS, // chapters 12 to 16 (recordersD3.js)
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
  stackOps: { run: stackOps, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'push', 'pop'], variants: [] },
  queueOps: { run: queueOps, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'push', 'pop'], variants: [] },
  listWalk: { run: listWalk, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'check', 'found', 'notfound'], variants: [] },
  treeBfs: { run: treeBfs, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'visit', 'done'], variants: [] },
  graphBfs: { run: graphBfs, cost: ({ n, e }) => ({ mine: n + e, other: n + e }), keys: ['start', 'visit', 'done'], variants: [] },
  gridFlood: { run: gridFlood, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'visit', 'done'], variants: [] },
  dpStairs: { run: dpStairs, cost: ({ n }) => ({ mine: n - 1, other: 2 ** n }), keys: ['base', 'fill', 'ret'], variants: [] },
  fibCalls: { run: fibCalls, cost: ({ n }) => ({ mine: n + 1, other: 2 ** n }), keys: ['start', 'call', 'return', 'done'], variants: [] },
};

/** Runs one of a lesson's runs: { algo, input, variant? } -> { trace, other }. */
export function record(run) {
  const R = RECORDERS[run?.algo];
  if (!R) throw new Error(`dsa recorder: no recorder "${run?.algo}"`);
  if (run.variant !== undefined && !R.variants.includes(run.variant)) throw new Error(`dsa recorder: ${run.algo} has no variant "${run.variant}"`);
  return R.run(copy(run.input || {}), run.variant);
}
