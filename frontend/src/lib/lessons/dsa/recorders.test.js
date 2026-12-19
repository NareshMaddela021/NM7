// nm7 Courses, DSA visually: the algorithm recorders themselves. The binary-search array scene is checked on the
// reference list of Plan D (the chapter 7 lesson comes in D2 and uses exactly this): low, mid and high, the thrown-away
// half greyed (dashed outline), the found box popping green, 3 checks against 6 one by one, about 20 checks for
// 1,000,000, and the two classic bugs (while low < high misses a one-item list; high = mid loops forever). Every
// recorder and every classic-bug variant runs on a sample, gives only its own code line keys and known scene views, and
// never lets the check count go down; the scene recorders for later chapters (stack, queue and deque, linked list,
// tree, graph, grid, DP table, call stack) record the right pictures.
import { describe, expect, it } from 'vitest';
import { RECORDERS, bucketOf, record } from './recorders';
import { D3_RECORDERS } from './recordersD3';
import { BASICS_RECORDERS } from './recordersBasics';
import { RECURSION_RECORDERS } from './recordersRecursion';
import { STRINGS_RECORDERS } from './recordersStrings';
import { F_RECORDERS } from './recordersF';

const REF = [3, 8, 12, 15, 21, 26, 30, 37, 41, 45, 52, 58, 63, 70, 77];
const VIEW_KINDS = ['array', 'buckets', 'stack', 'queue', 'list', 'tree', 'graph', 'grid', 'dp', 'calls'];
// Chapters 12 to 16 have their own samples and scene checks in recordersD3.test.js, and the new course's chapter 1
// (Coding basics in Python) in recordersBasics.test.js, the new lessons of chapters 4 and 5 in recordersStrings.test.js,
// chapter 8 lessons 8.2 and 8.3 in recordersRecursion.test.js, and chapters 18 to 20 in recordersF.test.js.
const OWN = Object.keys(RECORDERS).filter((k) => ![D3_RECORDERS, BASICS_RECORDERS, STRINGS_RECORDERS, RECURSION_RECORDERS, F_RECORDERS].some((r) => k in r));
const vars = (f) => Object.fromEntries(f.vars);
const view = (f, kind) => f.views.find((v) => v.kind === kind);

const SAMPLES = {
  linearSearch: { a: [4, 9, 2], target: 2 },
  binarySearch: { a: REF, target: 26 },
  halving: { n: 16, target: 11 },
  sumLoop: { n: 4 },
  allPairs: { a: [1, 2, 1] },
  newList: { a: [1, 2] },
  indexAddress: { a: [5, 6, 7], base: 100, size: 4, k: 1 },
  findMax: { a: [3, -1, 9] },
  reverseInPlace: { a: [1, 2, 3, 4] },
  insertShift: { a: [1, 2, 3], k: 1, x: 9 },
  palindrome: { s: 'abba' },
  countValues: { a: [1, 0, 1], k: 2 },
  hashBuckets: { keys: [1, 6, 2], m: 5, find: 6 },
  twoSum: { a: [2, 7, 11], target: 9 },
  anagram: { s: 'ab', t: 'ba' },
  firstRepeat: { a: [1, 2, 1] },
  pairSum: { a: [1, 2, 4, 7], target: 9 },
  middle: { a: [1, 2, 3, 4, 5] },
  removeDuplicates: { a: [1, 1, 2] },
  fixedWindow: { a: [1, 3, 2, 5], k: 2 },
  minWindow: { a: [1, 4, 2], target: 5 },
  longestUnique: { s: 'abca' },
  prefixBuild: { a: [1, 2, 3] },
  rangeSums: { a: [1, 2, 3], queries: [[0, 1]] },
  subarraySum: { a: [1, 2, 3], k: 3 },
  stackOps: { ops: ['push 4', 'push 7', 'pop'] },
  queueOps: { ops: ['push_back 1', 'push_back 2', 'pop_front'] },
  listWalk: { values: [4, 7, 1], find: 1 },
  listLength: { values: [4, 7, 1] },
  treeBfs: { values: [8, 3, 10, null, 6] },
  graphBfs: { nodes: [{ id: 'A', x: 0, y: 0 }, { id: 'B', x: 1, y: 0 }, { id: 'C', x: 0, y: 1 }, { id: 'D', x: 1, y: 1 }], edges: [['A', 'B'], ['A', 'C'], ['B', 'D']], start: 'A' },
  gridFlood: { grid: [[1, 1, 0], [0, 1, 0], [1, 0, 1]], start: [0, 0] },
  dpStairs: { n: 5 },
  fibCalls: { n: 3 },
  // D2: chapters 6 to 11
  bubbleSort: { a: [5, 1, 4, 2, 8] },
  selectionSort: { a: [5, 1, 4, 2, 8] },
  insertionSort: { a: [5, 1, 4, 2, 8] },
  mergeSort: { a: [5, 1, 4, 2, 8] },
  quickSort: { a: [5, 1, 4, 2, 8] },
  sortTable: { a: [5, 1, 4, 2, 8] },
  firstLast: { a: [1, 3, 5, 5, 5, 8], target: 5 },
  answerSearch: { w: [6, 3, 4], days: 2 },
  rotatedSearch: { a: [22, 30, 2, 5, 9, 12], target: 9 },
  lowerBound: { a: [10, 20, 20, 30], x: 25 },
  brackets: { s: '{[()]}' },
  nextGreater: { a: [5, 4, 3, 2, 1, 6] },
  roundRobin: { t: [2, 1, 3] },
  dequeRotate: { a: [1, 2, 3, 4, 5], k: 2 },
  windowMax: { a: [1, 3, -1, -3, 5, 3, 6, 7], k: 3 },
  listEdit: { values: [3, 5, 8], op: 'insert', pos: 1, x: 4 },
  listReverse: { values: [1, 2, 3] },
  floydCycle: { values: [3, 1, 4, 7, 5, 9], pos: 2 },
  listMerge: { a: [1, 4, 6], b: [2, 3, 8, 9] },
  factCalls: { n: 3 },
  fibTree: { n: 4 },
  pathsMemo: { r: 3, c: 4 },
  subsets: { a: [1, 2, 3] },
  permutations: { a: [1, 2, 3] },
  nQueens: { n: 4 },
  treeWords: { values: [8, 3, 10, 1, 6, null, 14] },
  treeDfs: { values: [4, 2, 6, 1, 3] },
  treeLevels: { values: [3, 9, 20, null, null, 15, 7] },
  treeHeight: { values: [1, 2, null, 3, 4, 5, null, null, 6] },
  bstInsert: { insert: [8, 3, 10, 1, 6, 14], find: 6 },
  bstValidate: { values: [8, 3, 10, 1, 9] },
  bstLca: { values: [6, 2, 8, 0, 4, 7, 9, null, null, 3, 5], p: 2, q: 4 },
};
// The cost race of the exponential recorders is shown for a small n (the lessons use these sizes too).
const COST_N = { pathsMemo: 16, permutations: 10, nQueens: 8 };

describe('binary search on the reference list (the scene D2 uses)', () => {
  const { trace, other } = record({ algo: 'binarySearch', input: { a: REF, target: 26 } });
  it('looks at the middle, throws away half, and finds 26 in 3 checks (one by one takes 6)', () => {
    expect(trace.map((f) => f.line)).toEqual(['start', 'mid', 'left', 'mid', 'right', 'mid', 'found']);
    expect(vars(trace[0])).toEqual({ low: 0, high: 14 });
    expect(vars(trace[1])).toMatchObject({ low: 0, high: 14, mid: 7, 'a[mid]': 37 });
    expect(vars(trace[2])).toMatchObject({ high: 6 });
    expect(vars(trace[3])).toMatchObject({ mid: 3, 'a[mid]': 15 });
    expect(vars(trace[4])).toMatchObject({ low: 4, high: 6 });
    expect(vars(trace[6])).toMatchObject({ mid: 5, 'a[mid]': 26, answer: 5 });
    expect(trace[6].checks).toBe(3);
    expect(other).toBe(6);
  });
  it('draws the pointers, the greyed halves and the found pop', () => {
    expect(view(trace[1], 'array').ptrs).toEqual({ low: 0, mid: 7, high: 14 });
    expect(view(trace[1], 'array').scan).toBe(7);
    expect(view(trace[2], 'array').out).toEqual([[7, 14]]);
    expect(view(trace[4], 'array').out).toEqual([[7, 14], [0, 3]]);
    expect(view(trace[4], 'array').ptrs).toEqual({ low: 4, high: 6 });
    expect(view(trace[6], 'array').found).toBe(5);
    expect(view(trace[6], 'array').items).toEqual(REF);
  });
  it('costs about 20 checks for 1,000,000 numbers', () => {
    expect(RECORDERS.binarySearch.cost({ n: 1000000 })).toEqual({ mine: 20, other: 1000000 });
  });
  it('the classic bugs: while low < high misses a one-item list, high = mid never ends', () => {
    const one = record({ algo: 'binarySearch', input: { a: [26], target: 26 }, variant: 'ltBug' }).trace;
    expect(one.map((f) => f.line)).toEqual(['start', 'notfound']);
    expect(vars(one[1]).answer).toBe(-1);
    expect(record({ algo: 'binarySearch', input: { a: [26], target: 26 } }).trace.at(-1).line).toBe('found');
    const empty = record({ algo: 'binarySearch', input: { a: [], target: 5 } }).trace;
    expect(empty.at(-1).line).toBe('notfound');
    const stuck = record({ algo: 'binarySearch', input: { a: [3, 8, 12], target: 1 }, variant: 'highMid' }).trace;
    expect(stuck.at(-1).line).toBe('stuck');
    expect(vars(stuck.at(-1))).toMatchObject({ low: 0, high: 0, loop: 'forever' });
  });
});

describe('every recorder', () => {
  it('has a sample here', () => {
    expect(Object.keys(SAMPLES).sort()).toEqual([...OWN].sort());
  });
  it.each(OWN)('%s and its classic bugs record whole pictures', (algo) => {
    const R = RECORDERS[algo];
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
    const big = R.cost({ n: COST_N[algo] || 1000, k: 10, m: 100, q: 10, e: 10 });
    expect(Number.isFinite(big.mine) && Number.isFinite(big.other)).toBe(true);
  });
  it('refuses an unknown recorder or variant', () => {
    expect(() => record({ algo: 'nope' })).toThrow(/no recorder/);
    expect(() => record({ algo: 'linearSearch', input: SAMPLES.linearSearch, variant: 'nope' })).toThrow(/no variant/);
  });
});

describe('the scenes for later chapters', () => {
  const end = (algo, input) => record({ algo, input }).trace.at(-1);
  it('stack: plates on top, pop takes the top one', () => {
    const t = record({ algo: 'stackOps', input: SAMPLES.stackOps }).trace;
    expect(view(t[2], 'stack')).toMatchObject({ items: [4, 7], pushed: true });
    expect(view(t[3], 'stack')).toMatchObject({ items: [4], popped: 7 });
  });
  it('queue leaves from the front; a deque uses both ends', () => {
    expect(view(end('queueOps', SAMPLES.queueOps), 'queue')).toMatchObject({ items: [2], out: 'front', popped: 1 });
    const d = end('queueOps', { ops: ['push_back 1', 'push_front 2', 'pop_back'], deque: true });
    expect(view(d, 'queue')).toMatchObject({ items: [2], deque: true, out: 'back', popped: 1 });
    expect(() => record({ algo: 'queueOps', input: { ops: ['push_front 1'] } })).toThrow(/cannot/);
  });
  it('linked list: walks node by node along the arrows', () => {
    const f = end('listWalk', SAMPLES.listWalk);
    const v = view(f, 'list');
    expect(v.nodes.map((n) => n.next)).toEqual(['n1', 'n2', null]);
    expect(f.line).toBe('found');
    expect(f.checks).toBe(3);
  });
  it('tree: level by level', () => {
    expect(vars(end('treeBfs', SAMPLES.treeBfs)).order).toEqual([8, 3, 10, 6]);
  });
  it('graph: visit order from the start', () => {
    expect(view(end('graphBfs', SAMPLES.graphBfs), 'graph').order).toEqual(['A', 'B', 'C', 'D']);
  });
  it('grid: flood fills one island', () => {
    const f = end('gridFlood', SAMPLES.gridFlood);
    expect(vars(f)['island size']).toBe(3);
    expect(Object.keys(view(f, 'grid').marks).sort()).toEqual(['0,0', '0,1', '1,1']);
  });
  it('DP table: fills cell by cell', () => {
    const f = end('dpStairs', { n: 5 });
    expect(vars(f).answer).toBe(8);
    expect(view(f, 'dp').cells[0].every((c) => c !== null)).toBe(true);
  });
  it('call stack: grows with each call and is empty at the end', () => {
    const t = record({ algo: 'fibCalls', input: { n: 3 } }).trace;
    expect(Math.max(...t.map((f) => view(f, 'calls').frames.length))).toBe(3);
    expect(vars(t.at(-1)).answer).toBe(2);
  });
  it('buckets: the toy hash never gives a negative bucket', () => {
    expect(bucketOf(-1, 5)).toBe(4);
    expect(bucketOf(12, 5)).toBe(2);
    expect(bucketOf('ab', 5)).toBe((97 + 98) % 5);
  });
});

describe('D2: the recorders of chapters 6 to 11', () => {
  const run = (algo, input, variant) => record({ algo, input, ...(variant ? { variant } : {}) }).trace;
  const end = (algo, input, variant) => vars(run(algo, input, variant).at(-1));
  it('every sort ends sorted, and each classic bug shows on its sample', () => {
    for (const algo of ['bubbleSort', 'selectionSort', 'insertionSort', 'mergeSort', 'quickSort']) {
      expect(end(algo, { a: [5, 1, 4, 2, 8] }).sorted, algo).toEqual([1, 2, 4, 5, 8]);
      expect(end(algo, { a: [] }).sorted, algo).toEqual([]);
    }
    expect(end('mergeSort', { a: [38, 27, 43, 3] }, 'noRest').sorted).not.toEqual([3, 27, 38, 43]);
    expect(run('quickSort', { a: [7, 2, 9, 4, 3, 8] }, 'keepPivot').at(-1).line).toBe('stuck');
  });
  it('binary search family: first and last, the answer search, rotated and lower bound', () => {
    expect(end('firstLast', { a: [1, 3, 5, 5, 5, 8], target: 5, side: 'first' }).answer).toBe(2);
    expect(end('firstLast', { a: [1, 3, 5, 5, 5, 8], target: 5, side: 'last' }).answer).toBe(4);
    expect(end('answerSearch', { w: [6, 3, 4], days: 2 }).answer).toBe(7);
    expect(end('rotatedSearch', { a: [22, 30, 2, 5, 9, 12], target: 9 }).answer).toBe(4);
    expect(end('lowerBound', { a: [10, 20, 20, 30], x: 25 }).answer).toBe(3);
  });
  it('stacks, queues and deques', () => {
    expect(end('brackets', { s: '(()' }).answer).toBe(false);
    expect(end('brackets', { s: '(()' }, 'noEmptyCheck').answer).toBe(true);
    expect(end('roundRobin', { t: [2, 1, 3] }).order).toEqual([1, 0, 2]);
    expect(end('roundRobin', { t: [2, 1, 3] }, 'joinFront').order).toEqual([0, 1, 2]);
    expect(end('dequeRotate', { a: [1, 2, 3, 4, 5], k: 7 }).answer).toEqual([4, 5, 1, 2, 3]);
    expect(end('windowMax', { a: [1, 3, -1, -3, 5, 3, 6, 7], k: 3 }).answer).toEqual([3, 3, 5, 5, 6, 7]);
  });
  it('linked lists: edit, reverse, cycle and merge', () => {
    expect(end('listEdit', { values: [3, 5, 8], op: 'delete', pos: 0 }).list).toEqual([5, 8]);
    expect(end('listEdit', { values: [3, 5, 8], op: 'delete', pos: 0 }, 'noHeadCase').list).toEqual([3, 8]);
    expect(end('listReverse', { values: [1, 2, 3] }).list).toEqual([3, 2, 1]);
    expect(end('listReverse', { values: [1, 2, 3] }, 'noSave').list).toEqual([1]);
    expect(end('floydCycle', { values: [3, 1, 4, 7, 5, 9], pos: 2 }).answer).toBe(true);
    expect(end('floydCycle', { values: [3, 1, 4, 7], pos: -1 }).answer).toBe(false);
    expect(end('floydCycle', { values: [3, 1, 4, 7], pos: -1 }, 'checkFirst').answer).toBe(true);
    expect(end('listMerge', { a: [1, 4, 6], b: [2, 3, 8, 9] }).merged).toEqual([1, 2, 3, 4, 6, 8, 9]);
  });
  it('recursion and backtracking count right', () => {
    expect(end('factCalls', { n: 3 }).answer).toBe(6);
    expect(run('factCalls', { n: 0 }, 'baseOne').at(-1).line).toBe('overflow');
    expect(end('fibTree', { n: 4 }).answer).toBe(3);
    expect(end('fibTree', { n: 4 }, 'returnOne').answer).toBe(5);
    expect(end('pathsMemo', { r: 3, c: 4 }).answer).toBe(10);
    expect(end('pathsMemo', { r: 3, c: 4 }, 'rowKey').answer).toBe(13);
    expect(end('subsets', { a: [1, 2, 3] }).subsets).toBe(8);
    expect(end('permutations', { a: [1, 2, 3] }).orders).toBe(6);
    expect(end('permutations', { a: [1, 2, 3] }, 'noUnmark').orders).toBe(1);
    expect(end('nQueens', { n: 4 }).solutions).toBe(2);
    expect(end('nQueens', { n: 4 }, 'noDiag').solutions).toBe(24);
  });
  it('trees and BSTs', () => {
    expect(end('treeWords', { values: [8, 3, 10, 1, 6, null, 14] })).toMatchObject({ leaves: 3, height: 2 });
    expect(end('treeDfs', { values: [4, 2, 6, 1, 3] }).in).toEqual([1, 2, 3, 4, 6]);
    expect(end('treeLevels', { values: [3, 9, 20, null, null, 15, 7] }).levels).toEqual([[3], [9, 20], [15, 7]]);
    expect(end('treeHeight', { values: [1, 2, null, 3, 4, 5, null, null, 6] })).toMatchObject({ height: 4, diameter: 4 });
    expect(end('bstInsert', { insert: [8, 3, 10, 1, 6, 14], find: 6 }).answer).toBe(true);
    expect(end('bstInsert', { insert: [8, 3, 10, 1, 6, 14], find: 6 }, 'notLinked').answer).toBe(false);
    expect(end('bstValidate', { values: [8, 3, 10, 1, 9] }).answer).toBe(false);
    expect(end('bstValidate', { values: [8, 3, 10, 1, 9] }, 'parentOnly').answer).toBe(true);
    expect(end('bstLca', { values: [6, 2, 8, 0, 4, 7, 9, null, null, 3, 5], p: 2, q: 4 }).answer).toBe(2);
    expect(end('bstLca', { values: [6, 2, 8, 0, 4, 7, 9, null, null, 3, 5], p: 2, q: 4 }, 'lte').answer).toBe(3);
  });
});
