// nm7 Courses, DSA visually: the recorders for chapters 12 to 16 (recordersD3.js). Every recorder and classic-bug
// variant runs on a small sample, gives only its own code line keys and known scene views, never lets the check count
// go down, and costs a finite number for a big input; then the key pictures are checked: a heap is a tree and a list,
// BFS finds the fewest hops, Dijkstra's distances, union-find groups, the DP tables, the bits and the trie's end marks.
// The lessons themselves re-run these recorders against their stored steps in dsaLessons.test.js.
import { describe, expect, it } from 'vitest';
import { record } from './recorders';
import { D3_RECORDERS } from './recordersD3';

const VIEW_KINDS = ['array', 'buckets', 'stack', 'queue', 'list', 'tree', 'graph', 'grid', 'dp', 'calls'];
const vars = (f) => Object.fromEntries(f.vars);
const view = (f, kind) => f.views.find((v) => v.kind === kind);
const node = (id, x, y) => ({ id, x, y });
const G4 = { nodes: [node('A', 10, 50), node('B', 40, 20), node('C', 40, 80), node('D', 80, 50)], edges: [['A', 'B'], ['A', 'C'], ['B', 'D'], ['C', 'D']] };
const W4 = { nodes: G4.nodes, edges: [['A', 'B', 4], ['A', 'C', 1], ['C', 'B', 2], ['B', 'D', 1]] };
const DAG = { nodes: G4.nodes, edges: [['A', 'B'], ['A', 'C'], ['B', 'D'], ['C', 'D']] };
const NUM = { nodes: [node(0, 10, 50), node(1, 40, 20), node(2, 40, 80), node(3, 80, 50)], edges: [[0, 1], [0, 2], [1, 3]] };

const SAMPLES = {
  heapCheck: { a: [2, 5, 3, 9, 6] },
  heapOps: { ops: ['push 5', 'push 3', 'push 8', 'pop'] },
  topK: { a: [4, 9, 1, 7, 3], k: 2 },
  adjList: { ...NUM, query: 0 },
  bfsPath: { ...G4, start: 'A', goal: 'D' },
  graphDfs: { ...G4, start: 'A' },
  islands: { grid: [[1, 0, 1], [1, 0, 0], [0, 1, 1]] },
  topoSort: DAG,
  dijkstra: { ...W4, start: 'A' },
  unionFind: { n: 4, edges: [[0, 1], [2, 3], [1, 3]] },
  activities: { items: [[1, 4], [3, 5], [0, 6], [5, 7]] },
  greedyCoins: { coins: [1, 3, 4], amount: 6 },
  mergeIntervals: { items: [[1, 3], [2, 6], [8, 10]] },
  fibMemo: { n: 4 },
  climbStairs: { n: 5 },
  houseRobber: { a: [2, 7, 9, 3, 1] },
  coinChange: { coins: [1, 3, 4], amount: 6 },
  lis: { a: [3, 1, 8, 2, 5] },
  gridPaths: { rows: 2, cols: 3, blocked: [[0, 1]] },
  lcs: { s: 'ABC', t: 'AC' },
  knapsack: { w: [1, 3], v: [15, 20], cap: 4 },
  popCount: { n: 44 },
  xorSingle: { a: [4, 1, 1] },
  trie: { words: ['car', 'cat'], find: 'ca' },
};
const end = (algo, input, variant) => record({ algo, input, ...(variant ? { variant } : {}) }).trace.at(-1);
const answer = (algo, input, variant) => vars(end(algo, input, variant)).answer;

describe('every chapter 12 to 16 recorder', () => {
  it('has a sample here', () => {
    expect(Object.keys(SAMPLES).sort()).toEqual(Object.keys(D3_RECORDERS).sort());
  });
  it.each(Object.keys(D3_RECORDERS))('%s and its classic bugs record whole pictures', (algo) => {
    const R = D3_RECORDERS[algo];
    for (const variant of [undefined, ...R.variants]) {
      const { trace, other } = record({ algo, input: SAMPLES[algo], ...(variant ? { variant } : {}) });
      expect(trace.length).toBeGreaterThan(1);
      expect(Number.isFinite(other)).toBe(true);
      let checks = 0;
      for (const f of trace) {
        expect(R.keys, `${algo} ${variant || ''}`).toContain(f.line);
        expect(f.checks).toBeGreaterThanOrEqual(checks);
        checks = f.checks;
        expect(f.views.length).toBeGreaterThan(0);
        for (const v of f.views) expect(VIEW_KINDS).toContain(v.kind);
      }
    }
    const big = R.cost({ n: 1000, k: 10, e: 10 });
    expect(Number.isFinite(big.mine) && Number.isFinite(big.other)).toBe(true);
  });
});

describe('the chapter 12 to 16 pictures', () => {
  it('heaps: a tree and the same list; the parent formula bug calls a real heap broken', () => {
    const f = end('heapCheck', { a: [2, 5, 3, 9, 6, 4, 8] });
    expect(f.line).toBe('ok');
    expect(view(f, 'tree').root).toBe('h0');
    expect(view(f, 'array').items).toEqual([2, 5, 3, 9, 6, 4, 8]);
    expect(end('heapCheck', { a: [2, 5, 3, 9, 6, 4, 8] }, 'halfParent').line).toBe('bad');
    expect(vars(end('heapOps', { ops: ['push 5', 'push 3', 'push 8', 'push 1', 'pop'] })).top).toBe(3);
    expect(answer('topK', { a: [4, 9, 1, 7, 3, 8, 2, 6], k: 3 })).toEqual([9, 8, 7]);
  });
  it('graphs: BFS fewest hops, Dijkstra distances, a cycle stops topological sort, union-find groups', () => {
    expect(answer('bfsPath', { ...G4, start: 'A', goal: 'D' })).toBe(2);
    expect(answer('dijkstra', { ...W4, start: 'A' })).toEqual([0, 3, 1, 4]);
    expect(answer('dijkstra', { ...W4, start: 'A' }, 'firstReach')).toEqual([0, 4, 1, 5]);
    expect(answer('islands', { grid: [[1, 0, 1], [1, 0, 0], [0, 1, 1]] })).toBe(3);
    expect(end('topoSort', { nodes: G4.nodes.slice(0, 2), edges: [['A', 'B'], ['B', 'A']] }).line).toBe('loop');
    expect(answer('unionFind', { n: 4, edges: [[0, 1], [2, 3], [1, 3]] })).toBe(1);
    const g = view(end('dijkstra', { ...W4, start: 'A' }), 'graph');
    expect(g.edges[0]).toEqual(['A', 'B', 4]);
  });
  it('greedy: earliest finish wins, largest coin first can lose, merged intervals', () => {
    expect(answer('activities', { items: [[1, 4], [3, 5], [0, 6], [5, 7]] })).toBe(2);
    expect(answer('greedyCoins', { coins: [1, 3, 4], amount: 6 })).toBe(3);
    expect(answer('mergeIntervals', { items: [[1, 3], [2, 6], [8, 10]] })).toEqual(['1-6', '8-10']);
  });
  it('dynamic programming: memo calls, tables and their classic bugs', () => {
    expect(vars(end('fibMemo', { n: 5 }))).toEqual({ answer: 5, calls: 9 });
    expect(vars(end('fibMemo', { n: 5 }, 'noMemo'))).toEqual({ answer: 5, calls: 15 });
    expect(answer('climbStairs', { n: 6 })).toBe(13);
    expect(answer('houseRobber', { a: [2, 7, 9, 3, 1] })).toBe(12);
    expect(answer('coinChange', { coins: [1, 3, 4], amount: 6 })).toBe(2);
    expect(answer('coinChange', { coins: [2], amount: 3 })).toBe(-1);
    expect(answer('lis', { a: [3, 1, 8, 2, 5, 9, 4] })).toBe(4);
    expect(answer('gridPaths', { rows: 3, cols: 4, blocked: [[0, 2], [2, 1]] })).toBe(4);
    expect(answer('gridPaths', { rows: 3, cols: 4, blocked: [[0, 2], [2, 1]] }, 'edgeOnes')).toBe(5);
    expect(answer('lcs', { s: 'STONE', t: 'TONES' })).toBe(4);
    expect(answer('lcs', { s: 'TOO', t: 'TO' }, 'upPlus')).toBe(3);
    expect(answer('knapsack', { w: [1, 3, 4], v: [15, 20, 30], cap: 4 })).toBe(35);
    const dp = view(end('lcs', { s: 'AB', t: 'B' }), 'dp');
    expect(dp.cells).toEqual([[0, 0], [0, 0], [0, 1]]);
    expect(dp.rowLabels).toEqual(['', 'A', 'B']);
  });
  it('bits and tries: one loop per 1 bit, pairs cancel, end marks', () => {
    expect(answer('popCount', { n: 44 })).toBe(3);
    expect(answer('popCount', { n: 44 }, 'countAll')).toBe(6);
    expect(answer('xorSingle', { a: [4, 1, 2, 1, 2] })).toBe(4);
    expect(answer('xorSingle', { a: [4, 1, 2, 1, 2] }, 'startFirst')).toBe(0);
    const f = end('trie', { words: ['car', 'card'], find: 'car' });
    expect(f.line).toBe('yes');
    const g = view(f, 'graph');
    expect(g.directed).toBe(true);
    expect(g.nodes.find((n) => n.id === 'car').label).toBe('r');
    expect(g.marks).toMatchObject({ car: 'ok', card: 'ok' });
    expect(answer('trie', { words: ['car'], find: 'ca' })).toBe(false);
    expect(answer('trie', { words: ['car'], find: 'ca' }, 'noEnd')).toBe(true);
  });
  it('refuses inputs a lesson could not draw', () => {
    expect(() => record({ algo: 'fibMemo', input: { n: 40 } })).toThrow(/fibMemo/);
    expect(() => record({ algo: 'trie', input: { words: ['Car'], find: 'c' } })).toThrow(/trie/);
  });
});
