// nm7 Courses, DSA visually: the algorithm recorders for chapters 12 to 16 (heaps, graphs, greedy, dynamic programming,
// bits and tries). Same contract as recorders.js (read its header): each recorder RUNS the real algorithm on a lesson's
// input and records a snapshot { line, vars, checks, views } at every step that matters; recorders.js merges these into
// RECORDERS, so lessons, the build script and the tests use them like any other. The snapshot helpers below are a small
// copy of the ones in recorders.js (this file is imported by recorders.js, so it cannot import from it) and give the
// same view shapes. The browser never loads this file: it plays the stored snapshots.
//
// Extra view fields used here (DsaScene draws them): graph nodes may carry `label` (shown instead of the id), graph
// edges may carry a third item, the weight ([a, b, w]), and a graph view may have `marks` {id: mark}.

const LIMIT = 400;
const clean = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined));
const copy = (x) => JSON.parse(JSON.stringify(x));
const some = (o) => (o && Object.keys(o).length ? { ...o } : undefined);
const log2ceil = (n) => (n <= 1 ? 0 : Math.ceil(Math.log2(n)));
const INF = '∞';
const show = (d) => (d === Infinity ? INF : d);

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

const arrayView = (items, o = {}) => clean({ kind: 'array', name: o.name, items: copy(items), ptrs: some(o.ptrs), out: o.out?.length ? copy(o.out) : undefined,
  found: o.found ?? undefined, scan: o.scan ?? undefined, swap: o.swap, win: o.win, marks: some(o.marks) });
const bucketsView = (buckets, o = {}) => clean({ kind: 'buckets', name: o.name, n: buckets.length, buckets: copy(buckets), probe: o.probe ?? undefined, hit: o.hit, found: o.found });
const queueView = (items, o = {}) => clean({ kind: 'queue', name: o.name, items: copy(items), in: o.in, out: o.out, popped: o.popped });
const treeView = (nodes, root, o = {}) => clean({ kind: 'tree', nodes: copy(nodes), root, cur: o.cur, order: o.order?.length ? [...o.order] : undefined, marks: some(o.marks) });
const graphView = (g, o = {}) => clean({ kind: 'graph', nodes: copy(g.nodes), edges: copy(g.edges), directed: g.directed || undefined, cur: o.cur ?? undefined,
  order: o.order?.length ? [...o.order] : undefined, frontier: o.frontier?.length ? [...o.frontier] : undefined, marks: some(o.marks) });
const gridView = (cells, o = {}) => clean({ kind: 'grid', name: o.name, cells: copy(cells), cur: o.cur, marks: some(o.marks), rowLabels: o.rowLabels, colLabels: o.colLabels });
const dpView = (cells, o = {}) => clean({ kind: 'dp', name: o.name, cells: copy(cells), cur: o.cur, from: o.from?.length ? copy(o.from) : undefined, rowLabels: o.rowLabels, colLabels: o.colLabels });
const callsView = (frames, o = {}) => clean({ kind: 'calls', frames: copy(frames), pushed: o.pushed, popped: o.popped });

/** fib-style call counts in floating point (the plain recursion's calls for f(n) = f(n-1) + f(n-2)): 2F(n+1) - 1. */
const plainCalls = (n) => { let a = 1; let b = 1; for (let k = 2; k <= n; k += 1) [a, b] = [b, a + b + 1]; return n <= 1 ? 1 : b; };

/* ---------- heaps ---------- */

/** A heap drawn as the tree it stands for: box k has children 2k + 1 and 2k + 2. */
const heapTree = (a, o = {}) => treeView(a.map((v, k) => ({ id: `h${k}`, v, l: 2 * k + 1 < a.length ? `h${2 * k + 1}` : null, r: 2 * k + 2 < a.length ? `h${2 * k + 2}` : null })),
  a.length ? 'h0' : null, { cur: o.cur === undefined ? undefined : `h${o.cur}`, marks: o.marks ? Object.fromEntries(Object.entries(o.marks).map(([k, m]) => [`h${k}`, m])) : undefined });

/** Heap as an array: the smallest is box 0 (one read), and every box is at least its parent, parent(i) = (i - 1) / 2
 *  rounded down. "halfParent": parent(i) = i / 2 (the formula for lists counted from 1), so a real heap looks broken. */
function heapCheck({ a }, variant) {
  nums(a);
  need(a.length >= 1, 'heapCheck needs a box');
  const r = recorder();
  const views = (o = {}) => [heapTree(a, { cur: o.i, marks: o.p === undefined ? undefined : { [o.p]: 'lit' } }), arrayView(a, { name: 'the same heap as a list', ptrs: o.p === undefined ? undefined : { parent: o.p, i: o.i } })];
  r.snap('start', [['n', a.length]], ...views());
  r.checks = 1;
  r.snap('min', [['smallest', a[0]], ['at', 0]], heapTree(a, { cur: 0 }), arrayView(a, { name: 'the same heap as a list', found: 0 }));
  for (let i = 1; i < a.length; i += 1) {
    const p = variant === 'halfParent' ? Math.floor(i / 2) : Math.floor((i - 1) / 2);
    r.snap('compare', [['i', i], ['parent', p], ['a[parent]', a[p]], ['a[i]', a[i]]], ...views({ i, p }));
    if (a[p] > a[i]) {
      r.snap('bad', [['i', i], ['parent', p], ['answer', false]], ...views({ i, p }));
      return { trace: r.trace, other: a.length };
    }
  }
  r.snap('ok', [['answer', true], ['smallest', a[0]]], ...views());
  return { trace: r.trace, other: a.length };
}

/** A min-heap: push adds at the end and swaps up past bigger parents; pop takes box 0, moves the last box to the top
 *  and swaps it down with its SMALLER child. "leftOnly": swaps down with the left child only. The race: the same ops
 *  on a list kept sorted (each push shifts the bigger items one place). */
function heapOps({ ops }, variant) {
  const r = recorder();
  const a = [];
  const sorted = [];
  let other = 0;
  const views = (o = {}) => [heapTree(a, { cur: o.cur, marks: o.marks }), arrayView(a, { name: 'heap as a list', swap: o.swap, scan: o.cur })];
  const top = () => (a.length ? a[0] : 'empty');
  r.snap('start', [['size', 0]], ...views());
  for (const op of ops) {
    if (op.startsWith('push ')) {
      const x = Number(op.slice(5));
      other += sorted.filter((y) => y > x).length + 1;
      sorted.push(x);
      sorted.sort((p, q) => p - q);
      a.push(x);
      let i = a.length - 1;
      r.snap('push', [['push', x], ['at', i], ['size', a.length]], ...views({ cur: i }));
      while (i > 0) {
        const p = Math.floor((i - 1) / 2);
        r.checks += 1;
        r.snap('up', [['i', i], ['parent', p], ['a[i]', a[i]], ['a[parent]', a[p]]], ...views({ cur: i, marks: { [p]: 'lit' } }));
        if (a[p] <= a[i]) break;
        [a[p], a[i]] = [a[i], a[p]];
        r.snap('swapUp', [['swap', `${a[p]} up`], ['i', p]], ...views({ cur: p, swap: [p, i] }));
        i = p;
      }
    } else {
      need(a.length > 0, 'pop on an empty heap');
      const x = a[0];
      other += 1;
      sorted.shift();
      const last = a.pop();
      if (a.length) a[0] = last;
      r.snap('pop', [['pop', x], ['top', top()], ['size', a.length]], ...views({ cur: a.length ? 0 : undefined }));
      let i = 0;
      for (;;) {
        const l = 2 * i + 1;
        if (l >= a.length) break;
        let c = l;
        if (variant !== 'leftOnly' && l + 1 < a.length && a[l + 1] < a[l]) c = l + 1;
        r.checks += 1;
        r.snap('down', [['i', i], ['child', c], ['a[i]', a[i]], ['a[child]', a[c]]], ...views({ cur: i, marks: { [c]: 'lit' } }));
        if (a[i] <= a[c]) break;
        [a[i], a[c]] = [a[c], a[i]];
        r.snap('swapDown', [['swap', `${a[c]} down`], ['i', c]], ...views({ cur: c, swap: [i, c] }));
        i = c;
      }
    }
  }
  r.snap('done', [['top', top()], ['size', a.length], ['heap', [...a]]], ...views());
  return { trace: r.trace, other };
}

/** Restores a min-heap after the top changed: swaps it down with its smaller child; counts each look. */
function siftDown(h, r) {
  let i = 0;
  for (;;) {
    const l = 2 * i + 1;
    if (l >= h.length) return;
    const c = l + 1 < h.length && h[l + 1] < h[l] ? l + 1 : l;
    r.checks += 1;
    if (h[i] <= h[c]) return;
    [h[i], h[c]] = [h[c], h[i]];
    i = c;
  }
}

/** The k biggest numbers: keep a min-heap of the best k so far; a new number goes in only when it beats the smallest of
 *  them (box 0). "alwaysReplace": replaces box 0 without comparing, so a small late number throws out a big one. */
function topK({ a, k }, variant) {
  nums(a);
  need(Number.isInteger(k) && k >= 1, 'topK needs k >= 1');
  const r = recorder();
  const h = [];
  const views = (i, o = {}) => [arrayView(a, { name: 'numbers', scan: i, out: i > 0 ? [[0, i - 1]] : undefined }), heapTree(h, { cur: o.cur })];
  r.snap('start', [['k', k], ['heap', []]], ...views(undefined));
  for (let i = 0; i < a.length; i += 1) {
    const x = a[i];
    if (h.length < k) {
      h.push(x);
      for (let j = h.length - 1; j > 0;) {
        const p = Math.floor((j - 1) / 2);
        r.checks += 1;
        if (h[p] <= h[j]) break;
        [h[p], h[j]] = [h[j], h[p]];
        j = p;
      }
      r.snap('add', [['x', x], ['heap', [...h]], ['smallest kept', h[0]]], ...views(i, { cur: 0 }));
      continue;
    }
    r.checks += 1;
    r.snap('compare', [['x', x], ['smallest kept', h[0]]], ...views(i, { cur: 0 }));
    if (variant === 'alwaysReplace' || x > h[0]) {
      h[0] = x;
      siftDown(h, r);
      r.snap('replace', [['x', x], ['heap', [...h]], ['smallest kept', h[0]]], ...views(i, { cur: 0 }));
    } else {
      r.snap('skip', [['x', x], ['smallest kept', h[0]]], ...views(i));
    }
  }
  const answer = [...h].sort((p, q) => q - p);
  r.snap('ret', [['answer', answer]], ...views(undefined));
  return { trace: r.trace, other: a.length * log2ceil(a.length) };
}

/* ---------- graphs ---------- */

const adjOf = (nodes, edges, directed) => {
  const adj = Object.fromEntries(nodes.map((nd) => [nd.id, []]));
  for (const [a, b, w] of edges) { adj[a].push(w === undefined ? b : [b, w]); if (!directed) adj[b].push(w === undefined ? a : [a, w]); }
  const key = (x) => (Array.isArray(x) ? x[0] : x);
  Object.values(adj).forEach((l) => l.sort((p, q) => (key(p) < key(q) ? -1 : key(p) > key(q) ? 1 : 0)));
  return adj;
};

/** Adjacency list: one list per node (a bucket per node, numbered 0 to n - 1); each road is added to both ends. Then
 *  the neighbours of `query` are read straight from its list. "oneWay": adds each road to its first end only. The race:
 *  reading one node's neighbours, list against a table of n by n. */
function adjList({ nodes, edges, query }, variant) {
  const n = nodes.length;
  need(nodes.every((nd, k) => nd.id === k), 'adjList nodes are numbered 0 to n - 1');
  const r = recorder();
  const lists = nodes.map(() => []);
  const g = { nodes, edges };
  const view = (o = {}) => [graphView(g, { cur: o.cur, frontier: o.lit }), bucketsView(lists, { name: 'neighbours of each node', probe: o.probe, hit: o.hit })];
  r.snap('start', [['nodes', n], ['roads', edges.length]], ...view());
  for (const [a, b] of edges) {
    lists[a].push([b]);
    r.snap('add', [['road', `${a} - ${b}`], [`list ${a}`, lists[a].map((e) => e[0])]], ...view({ cur: a, probe: a, hit: [a, lists[a].length - 1] }));
    if (variant !== 'oneWay') {
      lists[b].push([a]);
      r.snap('addBack', [['road', `${a} - ${b}`], [`list ${b}`, lists[b].map((e) => e[0])]], ...view({ cur: b, probe: b, hit: [b, lists[b].length - 1] }));
    }
  }
  const got = [];
  r.snap('query', [['query', query]], ...view({ cur: query, probe: query }));
  lists[query].forEach(([w], j) => {
    r.checks += 1;
    got.push(w);
    r.snap('read', [['query', query], ['neighbour', w], ['so far', [...got]]], ...view({ cur: query, lit: [...got], probe: query, hit: [query, j] }));
  });
  r.snap('ret', [['answer', [...got].sort((p, q) => p - q)]], ...view({ cur: query, lit: got }));
  return { trace: r.trace, other: n };
}

/** BFS for the fewest roads from start to goal: a queue; a node is marked seen when it JOINS the queue, so it joins
 *  once. "markOnPop": marks a node only when it leaves the queue, so a node can wait in the queue twice. The race: the
 *  simple way relaxes every road n times (n times e looks). */
function bfsPath({ nodes, edges, start, goal }, variant) {
  const r = recorder();
  const g = { nodes, edges };
  const adj = adjOf(nodes, edges, false);
  const dist = { [start]: 0 };
  const seen = new Set([start]);
  const done = new Set();
  const queue = [start];
  const order = [];
  const views = (o = {}) => [graphView(g, { cur: o.cur, order, frontier: queue }), queueView(queue, { name: 'queue', in: o.in, out: o.out, popped: o.popped })];
  r.snap('start', [['queue', [...queue]], ['goal', goal]], ...views());
  while (queue.length) {
    const u = queue.shift();
    if (variant === 'markOnPop') {
      if (done.has(u)) { r.snap('skip', [['take', u], ['seen', 'already']], ...views({ out: 'front', popped: u })); continue; }
      done.add(u);
    }
    order.push(u);
    r.checks += 1;
    r.snap('visit', [['take', u], ['hops', dist[u]], ['queue', [...queue]]], ...views({ cur: u, out: 'front', popped: u }));
    if (u === goal) {
      r.snap('found', [['goal', goal], ['answer', dist[u]]], ...views({ cur: u }));
      return { trace: r.trace, other: nodes.length * edges.length };
    }
    for (const w of adj[u]) {
      const isNew = variant === 'markOnPop' ? !done.has(w) : !seen.has(w);
      if (!isNew) continue;
      seen.add(w);
      if (dist[w] === undefined) dist[w] = dist[u] + 1;
      queue.push(w);
      r.snap('push', [['from', u], ['add', w], ['hops', dist[w]], ['queue', [...queue]]], ...views({ cur: u, in: 'back' }));
    }
  }
  r.snap('done', [['answer', -1]], ...views());
  return { trace: r.trace, other: nodes.length * edges.length };
}

/** DFS by recursion: go deep along the first unseen road, come back when stuck (the call stack shows the path).
 *  "noSeen": never remembers who was visited, so on a loop it goes round and round (the recorder stops it). The
 *  race: the same walk on a table of n by n (each node reads its whole row). */
function graphDfs({ nodes, edges, start }, variant) {
  const r = recorder();
  const g = { nodes, edges };
  const adj = adjOf(nodes, edges, false);
  const seen = new Set();
  const order = [];
  const frames = [];
  const path = [];
  const STOP = {};
  const views = (o = {}) => [graphView(g, { cur: o.cur, order }), callsView(frames, { pushed: o.pushed })];
  r.snap('start', [['start', start]], ...views());
  const dfs = (u) => {
    if (frames.length >= nodes.length + 2) { r.snap('stuck', [['visit', u], ['depth', frames.length], ['loop', 'forever']], ...views({ cur: u })); throw STOP; }
    frames.push({ call: `dfs(${u})` });
    path.push(u);
    if (variant !== 'noSeen') seen.add(u);
    order.push(u);
    r.checks += 1;
    r.snap('call', [['visit', u], ['depth', frames.length], ['order', [...order]]], ...views({ cur: u, pushed: true }));
    for (const w of adj[u]) {
      if (seen.has(w)) { r.snap('look', [['at', u], ['next', w], ['seen', 'yes']], ...views({ cur: u })); continue; }
      r.snap('look', [['at', u], ['next', w], ['seen', 'no']], ...views({ cur: u }));
      dfs(w);
    }
    frames.pop();
    path.pop();
    r.snap('back', [['done with', u], ['depth', frames.length]], ...views({ cur: path[path.length - 1] }));
  };
  try { dfs(start); } catch (e) { if (e !== STOP) throw e; return { trace: r.trace, other: nodes.length * nodes.length }; }
  r.snap('done', [['order', [...order]]], ...views());
  return { trace: r.trace, other: nodes.length * nodes.length };
}

/** Islands on a grid of 1 (land) and 0 (water): scan every cell; new land starts an island, and a flood (a stack, up,
 *  down, left, right) sinks all of it so it is counted once. Each island's cells get its letter. "noSink": counts
 *  every land cell as a new island. The race: flooding again from every land cell. */
function islands({ grid }, variant) {
  const R = grid.length;
  const C = grid[0]?.length || 0;
  need(R > 0 && C > 0 && grid.every((row) => row.length === C && row.every((x) => x === 0 || x === 1)), 'islands needs a grid of 0 and 1');
  const r = recorder();
  const cells = copy(grid);
  const marks = {};
  let count = 0;
  let other = 0;
  const view = (cur) => gridView(cells, { cur, marks });
  r.snap('start', [['islands', 0]], view());
  for (let y = 0; y < R; y += 1) {
    for (let x = 0; x < C; x += 1) {
      r.checks += 1;
      if (cells[y][x] !== 1) continue;
      count += 1;
      const name = String.fromCharCode(64 + Math.min(count, 26));
      r.snap('new', [['cell', [y, x]], ['islands', count]], view([y, x]));
      if (variant === 'noSink') continue;
      const todo = [[y, x]];
      let size = 0;
      while (todo.length) {
        const [cy, cx] = todo.pop();
        if (cy < 0 || cx < 0 || cy >= R || cx >= C || cells[cy][cx] !== 1) continue;
        cells[cy][cx] = name;
        marks[`${cy},${cx}`] = count % 2 ? 'ok' : 'lit';
        size += 1;
        r.checks += 1;
        r.snap('sink', [['island', name], ['cell', [cy, cx]], ['size', size]], view([cy, cx]));
        todo.push([cy - 1, cx], [cy + 1, cx], [cy, cx - 1], [cy, cx + 1]);
      }
      other += size * size;
    }
  }
  r.snap('ret', [['answer', count]], view());
  return { trace: r.trace, other: R * C + other };
}

/** Topological sort (Kahn): count the arrows into each node; nodes with none can go first; taking one removes its
 *  arrows. If some node never reaches 0 there is a loop and there is no order (answer []). "noCheck": returns the
 *  part it got without checking every node was placed. The race: scanning every arrow again to find each next node. */
function topoSort({ nodes, edges }, variant) {
  const r = recorder();
  const g = { nodes, edges, directed: true };
  const ids = nodes.map((nd) => nd.id);
  const adj = adjOf(nodes, edges, true);
  const indeg = Object.fromEntries(ids.map((id) => [id, 0]));
  const queue = [];
  const order = [];
  const views = (o = {}) => [graphView(g, { cur: o.cur, order, frontier: queue }), dpView([ids.map((id) => indeg[id])], { name: 'arrows in', colLabels: ids, cur: o.col === undefined ? undefined : [0, o.col] }),
    queueView(queue, { name: 'ready', in: o.in, out: o.out, popped: o.popped })];
  r.snap('start', [['nodes', ids.length]], ...views());
  for (const [, b] of edges) indeg[b] += 1;
  r.checks += edges.length;
  ids.forEach((id) => { if (indeg[id] === 0) queue.push(id); });
  r.snap('count', [['ready', [...queue]]], ...views());
  while (queue.length) {
    const u = queue.shift();
    order.push(u);
    r.snap('take', [['take', u], ['order', [...order]]], ...views({ cur: u, out: 'front', popped: u }));
    for (const w of adj[u]) {
      indeg[w] -= 1;
      r.checks += 1;
      const ready = indeg[w] === 0;
      if (ready) queue.push(w);
      r.snap('drop', [['arrow', `${u} to ${w}`], [`in ${w}`, indeg[w]], ['ready', [...queue]]], ...views({ cur: u, col: ids.indexOf(w), in: ready ? 'back' : undefined }));
    }
  }
  if (order.length < ids.length && variant !== 'noCheck') {
    r.snap('loop', [['placed', order.length], ['nodes', ids.length], ['answer', []]], ...views());
  } else {
    r.snap('ret', [['answer', [...order]]], ...views());
  }
  return { trace: r.trace, other: ids.length * edges.length };
}

/** Dijkstra: always finish the closest node not finished yet (a min-heap of [distance, node]), then try each road out of
 *  it; a stale heap entry is skipped. "firstReach": keeps the first distance a node gets, as BFS would, so a longer but
 *  cheaper way is missed. The race: Bellman-Ford relaxes every road n times. */
function dijkstra({ nodes, edges, start }, variant) {
  const r = recorder();
  const g = { nodes, edges };
  const ids = nodes.map((nd) => nd.id);
  const adj = adjOf(nodes, edges, false);
  const dist = Object.fromEntries(ids.map((id) => [id, Infinity]));
  const done = new Set();
  const pq = [];
  const order = [];
  const sortPq = () => pq.sort((p, q) => p[0] - q[0] || (p[1] < q[1] ? -1 : p[1] > q[1] ? 1 : 0));
  const views = (o = {}) => [graphView(g, { cur: o.cur, order, frontier: pq.map((e) => e[1]).filter((id, k, l) => l.indexOf(id) === k && !done.has(id)) }),
    dpView([ids.map((id) => show(dist[id]))], { name: 'distance', colLabels: ids, cur: o.col === undefined ? undefined : [0, o.col] }),
    arrayView(pq.map(([d, id]) => `${id}:${d}`), { name: 'heap (node:distance), smallest first', scan: o.scan })];
  dist[start] = 0;
  pq.push([0, start]);
  r.snap('start', [['start', start], ['heap', pq.map(([d, id]) => `${id}:${d}`)]], ...views({ col: ids.indexOf(start) }));
  while (pq.length) {
    sortPq();
    const [d, u] = pq.shift();
    if (done.has(u) || d > dist[u]) { r.snap('stale', [['take', `${u}:${d}`], ['best', show(dist[u])]], ...views({ cur: u })); continue; }
    done.add(u);
    order.push(u);
    r.snap('take', [['take', u], ['distance', d]], ...views({ cur: u, col: ids.indexOf(u) }));
    for (const [w, wt] of adj[u]) {
      if (done.has(w)) continue;
      r.checks += 1;
      const nd = d + wt;
      const better = variant === 'firstReach' ? dist[w] === Infinity : nd < dist[w];
      if (better) { dist[w] = nd; pq.push([nd, w]); sortPq(); }
      r.snap('relax', [['road', `${u} to ${w} (${wt})`], ['new', nd], [`dist ${w}`, show(dist[w])]], ...views({ cur: u, col: ids.indexOf(w) }));
    }
  }
  r.snap('done', [['answer', ids.map((id) => show(dist[id]))]], ...views());
  return { trace: r.trace, other: ids.length * edges.length };
}

/** Union-find: each node points to a parent; a root points to itself and names its group. find walks up to the root
 *  (and points the nodes it passed straight at it); union joins two roots. "noFind": parent[a] = b without finding the
 *  roots, which can split a group. Drawn as arrows from each node to its parent. The race: relabelling the whole group
 *  on every union (n per union). */
function unionFind({ n, edges }, variant) {
  need(Number.isInteger(n) && n >= 1 && n <= 12, 'unionFind needs 1 <= n <= 12');
  const r = recorder();
  const parent = Array.from({ length: n }, (_, k) => k);
  const depth = (x) => { let d = 0; for (let y = x; parent[y] !== y && d <= n; y = parent[y]) d += 1; return d; };
  const views = (o = {}) => {
    const nodes = parent.map((_, k) => ({ id: k, x: Math.round(8 + (84 * k) / Math.max(1, n - 1)), y: 82 - Math.min(depth(k), 3) * 22 }));
    const marks = Object.fromEntries(parent.map((p, k) => [k, p === k ? 'ok' : undefined]).filter(([, m]) => m));
    return [graphView({ nodes, edges: parent.map((p, k) => [k, p]).filter(([k, p]) => k !== p), directed: true }, { cur: o.cur, marks }),
      arrayView(parent, { name: 'parent', ptrs: o.ptrs, scan: o.cur })];
  };
  const find = (x) => {
    let root = x;
    while (parent[root] !== root) { r.checks += 1; root = parent[root]; }
    r.checks += 1;
    r.snap('find', [['find', x], ['root', root]], ...views({ cur: root }));
    for (let y = x; parent[y] !== root && y !== root;) { const next = parent[y]; parent[y] = root; y = next; }
    return root;
  };
  const groups = () => parent.filter((p, k) => p === k).length;
  r.snap('start', [['groups', n]], ...views());
  for (const [a, b] of edges) {
    r.snap('pair', [['join', `${a} and ${b}`]], ...views({ ptrs: { a, b } }));
    if (variant === 'noFind') {
      parent[a] = b;
      r.checks += 1;
      r.snap('join', [['parent of', a], ['now', b], ['groups', groups()]], ...views({ cur: a }));
      continue;
    }
    const ra = find(a);
    const rb = find(b);
    if (ra === rb) { r.snap('same', [['root', ra], ['groups', groups()]], ...views({ cur: ra })); continue; }
    parent[ra] = rb;
    r.snap('join', [['parent of', ra], ['now', rb], ['groups', groups()]], ...views({ cur: rb }));
  }
  r.snap('ret', [['answer', groups()]], ...views());
  return { trace: r.trace, other: edges.length * n };
}

/* ---------- greedy ---------- */

const span = ([s, e]) => `${s}-${e}`;

/** Activity selection: sort by END time and take each one that starts after the last one taken ends. "byStart": sorts
 *  by start time instead (an early long one blocks many short ones). The race: checking each one against every one
 *  already taken. */
function activities({ items }, variant) {
  need(Array.isArray(items) && items.every((x) => Array.isArray(x) && x.length === 2 && x[0] < x[1]), 'activities needs [start, end] pairs');
  const r = recorder();
  const list = copy(items).sort(variant === 'byStart' ? (p, q) => p[0] - q[0] || p[1] - q[1] : (p, q) => p[1] - q[1] || p[0] - q[0]);
  const marks = {};
  const picked = [];
  let other = 0;
  let lastEnd = -Infinity;
  const view = (i) => arrayView(list.map(span), { name: variant === 'byStart' ? 'sorted by start' : 'sorted by end', scan: i, marks });
  r.snap('sort', [['activities', list.length]], view());
  list.forEach(([s, e], i) => {
    r.checks += 1;
    other += Math.max(1, picked.length);
    if (s >= lastEnd) {
      picked.push(span([s, e]));
      lastEnd = e;
      marks[i] = 'ok';
      r.snap('take', [['next', span([s, e])], ['last end', e], ['taken', picked.length]], view(i));
    } else {
      marks[i] = 'dim';
      r.snap('skip', [['next', span([s, e])], ['last end', lastEnd], ['taken', picked.length]], view(i));
    }
  });
  r.snap('ret', [['answer', picked.length], ['taken', [...picked]]], view());
  return { trace: r.trace, other };
}

/** Coins, largest first: for each coin from the biggest, take as many as fit. At the end the fewest coins possible
 *  (worked out by trying every amount, the DP way) is shown next to it. "unsorted": uses the coins in the order given,
 *  without sorting them biggest first. The race: the DP way looks at every coin for every amount. */
function greedyCoins({ coins, amount }, variant) {
  nums(coins, 'coins');
  need(coins.every((c) => Number.isInteger(c) && c > 0) && Number.isInteger(amount) && amount >= 0 && amount <= 200, 'greedyCoins needs whole coins and 0 <= amount <= 200');
  const r = recorder();
  const order = variant === 'unsorted' ? [...coins] : [...coins].sort((p, q) => q - p);
  const used = [];
  let left = amount;
  const view = (i) => arrayView(order, { name: variant === 'unsorted' ? 'coins as given' : 'coins, biggest first', scan: i, marks: Object.fromEntries(order.map((c, k) => [k, used.includes(c) ? 'ok' : undefined]).filter(([, m]) => m)) });
  r.snap('start', [['amount', amount]], view());
  order.forEach((c, i) => {
    r.checks += 1;
    const t = Math.floor(left / c);
    for (let k = 0; k < t; k += 1) used.push(c);
    left -= t * c;
    r.snap(t ? 'take' : 'skip', [['coin', c], ['take', t], ['left', left], ['coins', used.length]], view(i));
  });
  const best = Array(amount + 1).fill(Infinity);
  best[0] = 0;
  for (let x = 1; x <= amount; x += 1) for (const c of coins) if (c <= x) best[x] = Math.min(best[x], best[x - c] + 1);
  r.snap('ret', [['answer', left ? -1 : used.length], ['used', [...used]], ['best possible', best[amount] === Infinity ? -1 : best[amount]]], view());
  return { trace: r.trace, other: amount * coins.length };
}

/** Merge intervals: sort by start; each one either overlaps the last merged one (start <= its end: stretch its end to
 *  the bigger of the two) or starts a new one. "noMax": sets the end to the new one's end, so a long interval that
 *  swallows a short one gets cut. The race: comparing every pair again and again. */
function mergeIntervals({ items }, variant) {
  need(Array.isArray(items) && items.every((x) => Array.isArray(x) && x.length === 2 && x[0] <= x[1]), 'mergeIntervals needs [start, end] pairs');
  const r = recorder();
  const list = copy(items).sort((p, q) => p[0] - q[0] || p[1] - q[1]);
  const out = [];
  const views = (i) => [arrayView(list.map(span), { name: 'sorted by start', scan: i, out: i > 0 ? [[0, i - 1]] : undefined }), arrayView(out.map(span), { name: 'merged', scan: out.length ? out.length - 1 : undefined })];
  r.snap('sort', [['intervals', list.length]], ...views());
  list.forEach(([s, e], i) => {
    r.checks += 1;
    const last = out[out.length - 1];
    if (last && s <= last[1]) {
      last[1] = variant === 'noMax' ? e : Math.max(last[1], e);
      r.snap('merge', [['next', span([s, e])], ['merged into', span(last)]], ...views(i));
    } else {
      out.push([s, e]);
      r.snap('new', [['next', span([s, e])], ['merged', out.length]], ...views(i));
    }
  });
  r.snap('ret', [['answer', out.map(span)]], ...views());
  return { trace: r.trace, other: list.length * list.length };
}

/* ---------- dynamic programming ---------- */

/** fib(n) with a memo: each answer is saved the first time, and a call for a saved one returns at once. The call stack
 *  and the memo row show it. "noMemo": never saves, so the same calls happen again and again. */
function fibMemo({ n }, variant) {
  need(Number.isInteger(n) && n >= 0 && n <= 6, 'fibMemo needs 0 <= n <= 6');
  const r = recorder();
  const memo = Array(n + 1).fill(null);
  const frames = [];
  const cols = memo.map((_, k) => String(k));
  const views = (o = {}) => [callsView(frames, { pushed: o.pushed }), dpView([memo], { name: 'memo', colLabels: cols, cur: o.cur === undefined ? undefined : [0, o.cur] })];
  r.snap('start', [['n', n]], ...views());
  const fib = (k) => {
    frames.push({ call: `fib(${k})` });
    r.checks += 1;
    r.snap('call', [['call', `fib(${k})`], ['calls', r.checks]], ...views({ pushed: true }));
    if (memo[k] !== null) {
      frames[frames.length - 1].note = `saved ${memo[k]}`;
      r.snap('hit', [['call', `fib(${k})`], ['saved', memo[k]]], ...views({ cur: k }));
      frames.pop();
      return memo[k];
    }
    const v = k <= 1 ? k : fib(k - 1) + fib(k - 2);
    if (variant !== 'noMemo') memo[k] = v;
    frames[frames.length - 1].note = `= ${v}`;
    r.snap('store', [['call', `fib(${k})`], ['return', v], ['calls', r.checks]], ...views({ cur: k }));
    frames.pop();
    return v;
  };
  const v = fib(n);
  r.snap('ret', [['answer', v], ['calls', r.checks]], ...views());
  return { trace: r.trace, other: plainCalls(n) };
}

/** Climbing stairs, 1 or 2 steps at a time: ways[i] = ways[i - 1] + ways[i - 2], ways[0] = ways[1] = 1, filled left
 *  to right. "stopEarly": the loop stops before n and gives ways[n - 1]. The race: the plain recursion's calls. */
function climbStairs({ n }, variant) {
  need(Number.isInteger(n) && n >= 1 && n <= 15, 'climbStairs needs 1 <= n <= 15');
  const r = recorder();
  const row = Array(n + 1).fill(null);
  row[0] = 1;
  row[1] = 1;
  const cols = row.map((_, k) => String(k));
  const view = (o = {}) => dpView([row], { name: 'ways', colLabels: cols, cur: o.cur, from: o.from });
  r.snap('base', [['ways[0]', 1], ['ways[1]', 1]], view());
  const last = variant === 'stopEarly' ? n - 1 : n;
  for (let i = 2; i <= last; i += 1) {
    row[i] = row[i - 1] + row[i - 2];
    r.checks += 1;
    r.snap('fill', [['i', i], [`ways[${i - 1}]`, row[i - 1]], [`ways[${i - 2}]`, row[i - 2]], [`ways[${i}]`, row[i]]], view({ cur: [0, i], from: [[0, i - 1], [0, i - 2]] }));
  }
  r.snap('ret', [['answer', row[last]]], view({ cur: [0, last] }));
  return { trace: r.trace, other: plainCalls(n) };
}

/** House robber: best[i] = the most money from houses 0..i with no two side by side = max(skip house i: best[i - 1],
 *  rob it: best[i - 2] + a[i]). "prevOnly": max(best[i - 1], a[i]), forgetting the money from before. The race: trying
 *  every pick of houses (2 to the n). */
function houseRobber({ a }, variant) {
  nums(a);
  need(a.length >= 1 && a.length <= 12, 'houseRobber needs 1 to 12 houses');
  const r = recorder();
  const best = Array(a.length).fill(null);
  const cols = a.map((_, k) => String(k));
  const views = (o = {}) => [arrayView(a, { name: 'money in each house', scan: o.i }), dpView([best], { name: 'best', colLabels: cols, cur: o.i === undefined ? undefined : [0, o.i], from: o.from })];
  best[0] = a[0];
  r.checks = 1;
  r.snap('base', [['best[0]', best[0]]], ...views({ i: 0 }));
  for (let i = 1; i < a.length; i += 1) {
    const skip = best[i - 1];
    const rob = variant === 'prevOnly' ? a[i] : (i >= 2 ? best[i - 2] : 0) + a[i];
    best[i] = Math.max(skip, rob);
    r.checks += 1;
    r.snap('fill', [['i', i], ['skip', skip], ['rob', rob], [`best[${i}]`, best[i]]], ...views({ i, from: i >= 2 ? [[0, i - 1], [0, i - 2]] : [[0, i - 1]] }));
  }
  r.snap('ret', [['answer', best[a.length - 1]]], ...views());
  return { trace: r.trace, other: 2 ** a.length };
}

/** Fewest coins for every amount from 0 up: best[x] = 1 + the smallest best[x - c] over the coins c <= x; best[0] = 0,
 *  every other starts at infinity (not possible yet). "zeroInit": starts every amount at 0, so every answer is 0. The
 *  race: the plain recursion that tries every coin at every step. */
function coinChange({ coins, amount }, variant) {
  nums(coins, 'coins');
  need(Number.isInteger(amount) && amount >= 0 && amount <= 16 && coins.length <= 4, 'coinChange needs 0 <= amount <= 16 and up to 4 coins');
  const r = recorder();
  const best = Array(amount + 1).fill(variant === 'zeroInit' ? 0 : Infinity);
  best[0] = 0;
  const cols = best.map((_, k) => String(k));
  const view = (o = {}) => dpView([best.map(show)], { name: 'fewest coins', colLabels: cols, cur: o.x === undefined ? undefined : [0, o.x], from: o.from });
  r.snap('start', [['coins', [...coins]], ['amount', amount]], view({ x: 0 }));
  for (let x = 1; x <= amount; x += 1) {
    for (const c of coins) {
      if (c > x) continue;
      r.checks += 1;
      const cand = best[x - c] + 1;
      if (cand < best[x]) best[x] = cand;
      r.snap('try', [['amount', x], ['coin', c], [`best[${x - c}] + 1`, show(cand)], [`best[${x}]`, show(best[x])]], view({ x, from: [[0, x - c]] }));
    }
    r.snap('fill', [['amount', x], [`best[${x}]`, show(best[x])]], view({ x }));
  }
  r.snap('ret', [['answer', best[amount] === Infinity ? -1 : best[amount]]], view({ x: amount }));
  return { trace: r.trace, other: coinCalls(coins, amount) };
}
/** The plain recursion's calls for fewest coins: calls(x) = 1 + the calls of every x - c (floating point). */
function coinCalls(coins, amount) {
  const calls = [1];
  for (let x = 1; x <= amount; x += 1) calls.push(1 + coins.filter((c) => c <= x).reduce((s, c) => s + calls[x - c], 0));
  return calls[amount];
}

/** Longest increasing subsequence (O(n squared)): len[i] = 1 + the biggest len[j] with j < i and a[j] < a[i]; the
 *  answer is the biggest len anywhere. "lastOnly": gives len[n - 1], the best run that ENDS at the last number. The
 *  race: trying every pick (2 to the n). */
function lis({ a }, variant) {
  nums(a);
  need(a.length >= 1 && a.length <= 10, 'lis needs 1 to 10 numbers');
  const r = recorder();
  const len = Array(a.length).fill(null);
  const cols = a.map((_, k) => String(k));
  const views = (o = {}) => [arrayView(a, { ptrs: o.ptrs, scan: o.i }), dpView([len], { name: 'longest ending here', colLabels: cols, cur: o.i === undefined ? undefined : [0, o.i], from: o.j === undefined ? undefined : [[0, o.j]] })];
  r.snap('start', [['n', a.length]], ...views());
  for (let i = 0; i < a.length; i += 1) {
    len[i] = 1;
    r.snap('init', [['i', i], [`len[${i}]`, 1]], ...views({ i, ptrs: { i } }));
    for (let j = 0; j < i; j += 1) {
      r.checks += 1;
      if (a[j] < a[i] && len[j] + 1 > len[i]) {
        len[i] = len[j] + 1;
        r.snap('grow', [['i', i], ['j', j], ['a[j]', a[j]], ['a[i]', a[i]], [`len[${i}]`, len[i]]], ...views({ i, j, ptrs: { j, i } }));
      }
    }
  }
  const answer = variant === 'lastOnly' ? len[a.length - 1] : Math.max(...len);
  r.snap('ret', [['answer', answer]], ...views());
  return { trace: r.trace, other: 2 ** a.length };
}

/** Paths from the top-left to the bottom-right moving right or down, around blocked cells: ways = from above + from
 *  the left; the top row and left column have 1 way each until a block, then 0. "edgeOnes": puts 1 in the whole top
 *  row and left column, even past a block. The race: walking every path. */
function gridPaths({ rows, cols, blocked = [] }, variant) {
  need(Number.isInteger(rows) && Number.isInteger(cols) && rows >= 1 && cols >= 1 && rows * cols <= 30, 'gridPaths needs at most 30 cells');
  const r = recorder();
  const isBlocked = (y, x) => blocked.some(([by, bx]) => by === y && bx === x);
  const cells = Array.from({ length: rows }, () => Array(cols).fill(null));
  const view = (o = {}) => dpView(cells, { name: 'ways to reach', cur: o.cur, from: o.from, rowLabels: cells.map((_, k) => String(k)), colLabels: cells[0].map((_, k) => String(k)) });
  for (const [by, bx] of blocked) cells[by][bx] = 'X';
  r.snap('start', [['rows', rows], ['cols', cols]], view());
  for (let y = 0; y < rows; y += 1) {
    for (let x = 0; x < cols; x += 1) {
      r.checks += 1;
      if (isBlocked(y, x)) { cells[y][x] = 0; r.snap('block', [['cell', [y, x]], ['ways', 0]], view({ cur: [y, x] })); continue; }
      if (y === 0 || x === 0) {
        const prev = y === 0 && x === 0 ? 1 : y === 0 ? cells[0][x - 1] : cells[y - 1][0];
        cells[y][x] = variant === 'edgeOnes' ? 1 : prev;
        r.snap('edge', [['cell', [y, x]], ['ways', cells[y][x]]], view({ cur: [y, x], from: y === 0 && x === 0 ? undefined : [y === 0 ? [0, x - 1] : [y - 1, 0]] }));
        continue;
      }
      cells[y][x] = cells[y - 1][x] + cells[y][x - 1];
      r.snap('fill', [['cell', [y, x]], ['from above', cells[y - 1][x]], ['from left', cells[y][x - 1]], ['ways', cells[y][x]]], view({ cur: [y, x], from: [[y - 1, x], [y, x - 1]] }));
    }
  }
  const walk = (y, x) => (y >= rows || x >= cols || isBlocked(y, x) ? 0 : y === rows - 1 && x === cols - 1 ? 1 : walk(y + 1, x) + walk(y, x + 1));
  r.snap('ret', [['answer', cells[rows - 1][cols - 1]]], view({ cur: [rows - 1, cols - 1] }));
  return { trace: r.trace, other: Math.max(1, walk(0, 0)) * (rows + cols - 2) };
}

/** Longest common subsequence: a table of (len(s) + 1) by (len(t) + 1); same letters: 1 + the cell up and to the left;
 *  different: the bigger of up and left. "upPlus": same letters take 1 + the cell ABOVE, so one letter can count twice.
 *  The race: trying every pick of s (2 to the n), each checked along t. */
function lcs({ s, t }, variant) {
  need(typeof s === 'string' && typeof t === 'string' && s.length <= 6 && t.length <= 6, 'lcs needs two words of up to 6 letters');
  const r = recorder();
  const cells = Array.from({ length: s.length + 1 }, (_, i) => Array.from({ length: t.length + 1 }, (_, j) => (i === 0 || j === 0 ? 0 : null)));
  const view = (o = {}) => dpView(cells, { name: 'common length', cur: o.cur, from: o.from, rowLabels: ['', ...s], colLabels: ['', ...t] });
  r.snap('start', [['s', s], ['t', t]], view());
  for (let i = 1; i <= s.length; i += 1) {
    for (let j = 1; j <= t.length; j += 1) {
      r.checks += 1;
      if (s[i - 1] === t[j - 1]) {
        cells[i][j] = 1 + (variant === 'upPlus' ? cells[i - 1][j] : cells[i - 1][j - 1]);
        r.snap('match', [['s[i]', s[i - 1]], ['t[j]', t[j - 1]], ['cell', cells[i][j]]], view({ cur: [i, j], from: [variant === 'upPlus' ? [i - 1, j] : [i - 1, j - 1]] }));
      } else {
        cells[i][j] = Math.max(cells[i - 1][j], cells[i][j - 1]);
        r.snap('skip', [['s[i]', s[i - 1]], ['t[j]', t[j - 1]], ['cell', cells[i][j]]], view({ cur: [i, j], from: [[i - 1, j], [i, j - 1]] }));
      }
    }
  }
  r.snap('ret', [['answer', cells[s.length][t.length]]], view({ cur: [s.length, t.length] }));
  return { trace: r.trace, other: 2 ** s.length * t.length };
}

/** 0/1 knapsack: a row per item, a column per capacity; each cell is the best value: leave the item (the cell above)
 *  or take it (its value + the cell above, weight columns to the left). The race: trying every pick (2 to the n). */
function knapsack({ w, v, cap }) {
  nums(w, 'w');
  nums(v, 'v');
  need(w.length === v.length && w.length <= 4 && Number.isInteger(cap) && cap >= 0 && cap <= 8, 'knapsack needs up to 4 items and capacity up to 8');
  const r = recorder();
  const cells = Array.from({ length: w.length + 1 }, (_, i) => Array.from({ length: cap + 1 }, () => (i === 0 ? 0 : null)));
  const view = (o = {}) => dpView(cells, { name: 'best value', cur: o.cur, from: o.from, rowLabels: ['none', ...w.map((x, k) => `${x}kg ${v[k]}`)], colLabels: cells[0].map((_, k) => String(k)) });
  r.snap('kstart', [['items', w.length], ['capacity', cap]], view());
  for (let i = 1; i <= w.length; i += 1) {
    for (let c = 0; c <= cap; c += 1) {
      r.checks += 1;
      const leave = cells[i - 1][c];
      const take = w[i - 1] <= c ? v[i - 1] + cells[i - 1][c - w[i - 1]] : -1;
      cells[i][c] = Math.max(leave, take);
      if (take > leave) r.snap('ktake', [['capacity', c], ['leave', leave], ['take', take], ['best', cells[i][c]]], view({ cur: [i, c], from: [[i - 1, c - w[i - 1]]] }));
      else r.snap('kleave', [['capacity', c], ['leave', leave], ['take', take < 0 ? 'too heavy' : take], ['best', cells[i][c]]], view({ cur: [i, c], from: [[i - 1, c]] }));
    }
  }
  r.snap('kret', [['answer', cells[w.length][cap]]], view({ cur: [w.length, cap] }));
  return { trace: r.trace, other: 2 ** w.length };
}

/* ---------- bits and tries ---------- */

const bitsOf = (x, width) => Array.from({ length: width }, (_, k) => (x >> (width - 1 - k)) & 1);
const bitMarks = (x, width) => Object.fromEntries(bitsOf(x, width).map((b, k) => [k, b ? 'ok' : undefined]).filter(([, m]) => m));

/** Counting the 1 bits: n & (n - 1) clears the lowest 1 bit, so the loop runs once per 1 bit. "countAll": shifts
 *  right and counts every step, so it counts every bit up to the highest 1, zeros too. The race: looking at every bit. */
function popCount({ n, width = 8 }, variant) {
  need(Number.isInteger(n) && n >= 0 && n < 2 ** width && width <= 16, 'popCount needs 0 <= n < 2 ** width');
  const r = recorder();
  let x = n;
  let count = 0;
  const view = () => arrayView(bitsOf(x, width), { name: `n = ${x} in bits`, marks: bitMarks(x, width) });
  r.snap('start', [['n', n], ['bits', bitsOf(n, width).join('')]], view());
  while (x) {
    r.checks += 1;
    r.snap('look', [['n', x], ['bits', bitsOf(x, width).join('')], ['count', count]], view());
    x = variant === 'countAll' ? x >> 1 : x & (x - 1);
    count += 1;
    r.snap('clear', [['n', x], ['bits', bitsOf(x, width).join('')], ['count', count]], view());
  }
  r.snap('ret', [['answer', count]], view());
  return { trace: r.trace, other: width };
}

/** The one number without a pair: XOR everything (x ^ x = 0 and x ^ 0 = x), so the pairs cancel and the single one
 *  is left. "startFirst": starts acc at a[0] and then XORs a[0] in again, cancelling it. The race: comparing every
 *  pair. */
function xorSingle({ a, width = 4 }, variant) {
  nums(a);
  need(a.every((x) => Number.isInteger(x) && x >= 0 && x < 2 ** width), 'xorSingle needs small whole numbers');
  const r = recorder();
  let acc = variant === 'startFirst' ? a[0] : 0;
  const views = (i) => [arrayView(a, { name: 'numbers', scan: i, out: i > 0 ? [[0, i - 1]] : undefined }), arrayView(bitsOf(acc, width), { name: `acc = ${acc} in bits`, marks: bitMarks(acc, width) })];
  r.snap('start', [['acc', acc]], ...views());
  a.forEach((x, i) => {
    const was = acc;
    acc ^= x;
    r.checks += 1;
    r.snap('xor', [['x', x], ['bits', `${bitsOf(was, width).join('')} ^ ${bitsOf(x, width).join('')}`], ['acc', acc]], ...views(i));
  });
  r.snap('ret', [['answer', acc]], ...views());
  return { trace: r.trace, other: (a.length * (a.length - 1)) / 2 };
}

/** A trie: one node per prefix, one letter per arrow, a mark where a word ends. Insert walks the word's letters,
 *  adding the missing nodes; search walks them and says yes only at a word end. "noEnd": search says yes at the end of
 *  any path, so a prefix of a word counts as a word. The race: comparing the word with every stored word, letter by
 *  letter. */
function trie({ words, find }, variant) {
  need(Array.isArray(words) && words.length <= 6 && words.every((w) => /^[a-z]{1,6}$/.test(w)) && /^[a-z]{1,6}$/.test(find), 'trie needs up to 6 short lowercase words');
  const r = recorder();
  const kids = { '': [] };
  const ends = new Set();
  const views = (o = {}) => {
    const ids = Object.keys(kids);
    const depth = (id) => id.length;
    const leaves = [];
    const walk = (id) => { if (!kids[id].length) leaves.push(id); [...kids[id]].sort().forEach(walk); };
    walk('');
    const x = {};
    const place = (id) => {
      if (!kids[id].length) { x[id] = leaves.indexOf(id); return x[id]; }
      const xs = [...kids[id]].sort().map(place);
      x[id] = (xs[0] + xs[xs.length - 1]) / 2;
      return x[id];
    };
    place('');
    const maxD = Math.max(1, ...ids.map(depth));
    const W = Math.max(1, leaves.length - 1);
    const nodes = ids.map((id) => ({ id: id || 'root', label: id ? id[id.length - 1] : '*', x: leaves.length === 1 ? 50 : Math.round(10 + (80 * x[id]) / W), y: Math.round(10 + (80 * depth(id)) / maxD) }));
    const edges = ids.flatMap((id) => kids[id].map((k) => [id || 'root', k]));
    const marks = Object.fromEntries([...ends].map((id) => [id, 'ok']));
    if (o.bad) marks[o.bad] = 'bad';
    return [graphView({ nodes, edges, directed: true }, { cur: o.cur === undefined ? undefined : o.cur || 'root', marks, frontier: o.path })];
  };
  r.snap('start', [['words', [...words]]], ...views());
  for (const w of words) {
    let id = '';
    for (const ch of w) {
      const next = id + ch;
      if (kids[next]) {
        r.snap('walk', [['word', w], ['letter', ch], ['node', 'already there']], ...views({ cur: next }));
      } else {
        kids[next] = [];
        kids[id].push(next);
        r.snap('add', [['word', w], ['letter', ch], ['node', 'new']], ...views({ cur: next }));
      }
      id = next;
    }
    ends.add(id);
    r.snap('end', [['word', w], ['end mark', 'yes']], ...views({ cur: id }));
  }
  let id = '';
  const path = [];
  for (const ch of find) {
    const next = id + ch;
    r.checks += 1;
    if (!kids[next]) {
      r.snap('no', [['find', find], ['letter', ch], ['answer', false]], ...views({ cur: id, path }));
      return { trace: r.trace, other: words.reduce((s, w) => s + Math.min(w.length, find.length), 0) };
    }
    id = next;
    path.push(id);
    r.snap('look', [['find', find], ['letter', ch], ['word ends here', ends.has(id) ? 'yes' : 'no']], ...views({ cur: id, path }));
  }
  const yes = variant === 'noEnd' ? true : ends.has(id);
  r.snap(yes ? 'yes' : 'no', [['find', find], ['answer', yes]], ...views({ cur: id, path, bad: yes ? undefined : id }));
  return { trace: r.trace, other: words.reduce((s, w) => s + Math.min(w.length, find.length), 0) };
}

/* ---------- the catalogue (merged into RECORDERS by recorders.js) ---------- */

const nlogn = (n) => n * log2ceil(n);

export const D3_RECORDERS = {
  heapCheck: { run: heapCheck, cost: ({ n }) => ({ mine: 1, other: n }), keys: ['start', 'min', 'compare', 'bad', 'ok'], variants: ['halfParent'] },
  heapOps: { run: heapOps, cost: ({ n }) => ({ mine: 2 * nlogn(n), other: (n * (n + 1)) / 2 + n }), keys: ['start', 'push', 'up', 'swapUp', 'pop', 'down', 'swapDown', 'done'], variants: ['leftOnly'] },
  topK: { run: topK, cost: ({ n, k }) => ({ mine: n * (1 + log2ceil(k || 10)), other: nlogn(n) }), keys: ['start', 'add', 'compare', 'replace', 'skip', 'ret'], variants: ['alwaysReplace'] },
  adjList: { run: adjList, cost: ({ n, e }) => ({ mine: Math.ceil((2 * (e || n)) / n), other: n }), keys: ['start', 'add', 'addBack', 'query', 'read', 'ret'], variants: ['oneWay'] },
  bfsPath: { run: bfsPath, cost: ({ n, e }) => ({ mine: n + (e || n), other: n * (e || n) }), keys: ['start', 'visit', 'push', 'skip', 'found', 'done'], variants: ['markOnPop'] },
  graphDfs: { run: graphDfs, cost: ({ n, e }) => ({ mine: n + (e || n), other: n * n }), keys: ['start', 'call', 'look', 'back', 'done', 'stuck'], variants: ['noSeen'] },
  islands: { run: islands, cost: ({ n }) => ({ mine: 2 * n, other: n + n * n }), keys: ['start', 'new', 'sink', 'ret'], variants: ['noSink'] },
  topoSort: { run: topoSort, cost: ({ n, e }) => ({ mine: n + (e || n), other: n * (e || n) }), keys: ['start', 'count', 'take', 'drop', 'loop', 'ret'], variants: ['noCheck'] },
  dijkstra: { run: dijkstra, cost: ({ n, e }) => ({ mine: (n + (e || n)) * log2ceil(n), other: n * (e || n) }), keys: ['start', 'take', 'relax', 'stale', 'done'], variants: ['firstReach'] },
  unionFind: { run: unionFind, cost: ({ n, e }) => ({ mine: 4 * (e || n), other: (e || n) * n }), keys: ['start', 'pair', 'find', 'same', 'join', 'ret'], variants: ['noFind'] },
  activities: { run: activities, cost: ({ n }) => ({ mine: nlogn(n) + n, other: (n * (n + 1)) / 2 }), keys: ['sort', 'take', 'skip', 'ret'], variants: ['byStart'] },
  greedyCoins: { run: greedyCoins, cost: ({ n, k }) => ({ mine: k || 4, other: n * (k || 4) }), keys: ['start', 'take', 'skip', 'ret'], variants: ['unsorted'] },
  mergeIntervals: { run: mergeIntervals, cost: ({ n }) => ({ mine: nlogn(n) + n, other: n * n }), keys: ['sort', 'merge', 'new', 'ret'], variants: ['noMax'] },
  fibMemo: { run: fibMemo, cost: ({ n }) => ({ mine: 2 * n - 1, other: plainCalls(n) }), keys: ['start', 'call', 'hit', 'store', 'ret'], variants: ['noMemo'] },
  climbStairs: { run: climbStairs, cost: ({ n }) => ({ mine: n - 1, other: plainCalls(n) }), keys: ['base', 'fill', 'ret'], variants: ['stopEarly'] },
  houseRobber: { run: houseRobber, cost: ({ n }) => ({ mine: n, other: 2 ** n }), keys: ['base', 'fill', 'ret'], variants: ['prevOnly'] },
  coinChange: { run: coinChange, cost: ({ n, coins = [1, 2, 5] }) => ({ mine: n * coins.length, other: coinCalls(coins, n) }), keys: ['start', 'try', 'fill', 'ret'], variants: ['zeroInit'] },
  lis: { run: lis, cost: ({ n }) => ({ mine: (n * (n - 1)) / 2, other: 2 ** n }), keys: ['start', 'init', 'grow', 'ret'], variants: ['lastOnly'] },
  gridPaths: { run: gridPaths, cost: ({ n }) => { const side = Math.max(2, Math.round(Math.sqrt(n))); let paths = 1; for (let k = 1; k < side; k += 1) paths = (paths * (side - 1 + k)) / k; return { mine: side * side, other: Math.round(paths) * (2 * side - 2) }; }, keys: ['start', 'block', 'edge', 'fill', 'ret'], variants: ['edgeOnes'] },
  lcs: { run: lcs, cost: ({ n }) => ({ mine: n * n, other: 2 ** n * n }), keys: ['start', 'match', 'skip', 'ret'], variants: ['upPlus'] },
  knapsack: { run: knapsack, cost: ({ n, k }) => ({ mine: n * (k || 100), other: 2 ** n }), keys: ['kstart', 'ktake', 'kleave', 'kret'], variants: [] },
  popCount: { run: popCount, cost: ({ n }) => { let ones = 0; for (let x = n; x; x &= x - 1) ones += 1; return { mine: ones, other: Math.floor(Math.log2(Math.max(1, n))) + 1 }; }, keys: ['start', 'look', 'clear', 'ret'], variants: ['countAll'] },
  xorSingle: { run: xorSingle, cost: ({ n }) => ({ mine: n, other: (n * (n - 1)) / 2 }), keys: ['start', 'xor', 'ret'], variants: ['startFirst'] },
  trie: { run: trie, cost: ({ n, k }) => ({ mine: k || 8, other: n * (k || 8) }), keys: ['start', 'walk', 'add', 'end', 'look', 'no', 'yes'], variants: ['noEnd'] },
};
