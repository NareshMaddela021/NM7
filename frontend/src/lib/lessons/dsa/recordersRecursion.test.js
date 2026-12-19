// DSA course (PLAN DSA-BEGINNER): the chapter 8 recorders of the new lessons 8.2 Base case and 8.3 Factorial and sum
// of a list (recordersRecursion.js). Every recorder and classic-bug variant runs on a sample, gives only its own code
// line keys and known views, never lets the check count go down, and records what really happens.
import { describe, expect, it } from 'vitest';
import { RECORDERS, record } from './recorders';
import { RECURSION_RECORDERS } from './recordersRecursion';

const VIEW_KINDS = ['array', 'buckets', 'stack', 'queue', 'list', 'tree', 'graph', 'grid', 'dp', 'calls', 'console'];
const SAMPLES = {
  countDown: { n: 3 },
  sumCalls: { a: [4, 2, 7] },
};
const view = (f, kind) => f.views.find((v) => v.kind === kind);
const vars = (f) => Object.fromEntries(f.vars);

describe('chapter 8 recorders', () => {
  it('are all in RECORDERS and each has a sample here', () => {
    for (const k of Object.keys(RECURSION_RECORDERS)) expect(RECORDERS[k]).toBe(RECURSION_RECORDERS[k]);
    expect(Object.keys(SAMPLES).sort()).toEqual(Object.keys(RECURSION_RECORDERS).sort());
  });

  it.each(Object.keys(RECURSION_RECORDERS))('%s and its classic bugs record whole pictures', (algo) => {
    const R = RECORDERS[algo];
    for (const variant of [undefined, ...R.variants]) {
      const { trace, other } = record({ algo, input: SAMPLES[algo], ...(variant ? { variant } : {}) });
      expect(trace.length).toBeGreaterThan(1);
      expect(Number.isFinite(other)).toBe(true);
      let checks = 0;
      for (const f of trace) {
        expect(R.keys).toContain(f.line);
        expect(f.checks).toBeGreaterThanOrEqual(checks);
        checks = f.checks;
        expect(f.views.length).toBeGreaterThan(0);
        for (const v of f.views) expect(VIEW_KINDS).toContain(v.kind);
      }
    }
  });

  it('countDown: shows 3, 2, 1 and Go with 4 calls waiting, then the calls come off from the top', () => {
    const { trace } = record({ algo: 'countDown', input: { n: 3 } });
    expect(trace.map((f) => f.line)).toEqual(['start', 'call', 'show', 'call', 'show', 'call', 'show', 'call', 'base', 'back', 'back', 'back', 'back', 'done']);
    expect(view(trace[8], 'console').lines).toEqual(['3', '2', '1', 'Go']);
    expect(view(trace[8], 'calls').frames).toHaveLength(4);
    expect(view(trace[12], 'calls').frames).toHaveLength(0);
    expect(vars(trace[13])).toEqual({ calls: 4, 'lines on screen': 4 });
  });

  it('countDown with no base case counts below zero until the stack is full', () => {
    const { trace } = record({ algo: 'countDown', input: { n: 2 }, variant: 'noBase' });
    expect(trace.at(-1).line).toBe('overflow');
    expect(view(trace.at(-1), 'console').lines).toEqual(['2', '1', '0', '-1', '-2', '-3']);
    expect(view(trace.at(-1), 'console').error).toMatch(/too many calls/);
  });

  it('sumCalls: 4 + 2 + 7 = 13, the empty list gives 0, and the answers come back from the top', () => {
    const { trace } = record({ algo: 'sumCalls', input: { a: [4, 2, 7] } });
    expect(trace.map((f) => f.line)).toEqual(['start', 'call', 'call', 'call', 'call', 'base', 'return', 'return', 'return', 'done']);
    expect(vars(trace[5])).toMatchObject({ call: 'sum of nothing', return: 0 });
    expect(vars(trace[6])).toMatchObject({ first: 7, rest: 0, return: 7 });
    expect(vars(trace[8])).toMatchObject({ first: 4, rest: 9, return: 13 });
    expect(view(trace[2], 'array')).toMatchObject({ win: [1, 2], out: [[0, 0]], ptrs: { first: 1 } });
    expect(vars(trace[9])).toEqual({ answer: 13, calls: 4 });
  });

  it('sumCalls passing the same list again never gets smaller and overflows', () => {
    const { trace } = record({ algo: 'sumCalls', input: { a: [4, 2, 7] }, variant: 'sameList' });
    expect(trace.at(-1).line).toBe('overflow');
    expect(vars(trace.at(-1)).call).toBe('sum of 4 2 7');
  });
});
