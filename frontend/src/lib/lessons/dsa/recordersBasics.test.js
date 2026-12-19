// DSA course (PLAN DSA-BEGINNER): the chapter 1 recorders (Coding basics in Python, recordersBasics.js). Every
// recorder and every classic-bug variant runs on a sample, gives only its own code line keys and the console view (or
// another known view), never lets the check count go down, and records what really happens on the screen.
import { describe, expect, it } from 'vitest';
import { RECORDERS, record } from './recorders';
import { BASICS_RECORDERS } from './recordersBasics';

const VIEW_KINDS = ['array', 'buckets', 'stack', 'queue', 'list', 'tree', 'graph', 'grid', 'dp', 'calls', 'console'];
const SAMPLES = {
  printLines: { lines: ['Hello', 'I am Asha', 'I am learning to code'] },
};
const view = (f, kind) => f.views.find((v) => v.kind === kind);

describe('chapter 1 recorders', () => {
  it('are all in RECORDERS and each has a sample here', () => {
    for (const k of Object.keys(BASICS_RECORDERS)) expect(RECORDERS[k]).toBe(BASICS_RECORDERS[k]);
    expect(Object.keys(SAMPLES).sort()).toEqual(Object.keys(BASICS_RECORDERS).sort());
  });

  it.each(Object.keys(BASICS_RECORDERS))('%s and its classic bugs record whole pictures', (algo) => {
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
        for (const v of f.views) expect(VIEW_KINDS).toContain(v.kind);
      }
    }
  });

  it('printLines: each print adds one line under the ones before; no quote marks shows an error and nothing', () => {
    const { trace } = record({ algo: 'printLines', input: SAMPLES.printLines });
    expect(trace.map((f) => f.line)).toEqual(['start', 'p1', 'p2', 'p3', 'done']);
    expect(view(trace[0], 'console').lines).toEqual([]);
    expect(view(trace[2], 'console')).toMatchObject({ lines: ['Hello', 'I am Asha'], cur: 1 });
    expect(view(trace.at(-1), 'console').lines).toEqual(SAMPLES.printLines.lines);
    const bad = record({ algo: 'printLines', input: SAMPLES.printLines, variant: 'noQuotes' }).trace;
    expect(view(bad.at(-1), 'console')).toMatchObject({ lines: [] });
    expect(view(bad.at(-1), 'console').error).toMatch(/Hello/);
    expect(() => record({ algo: 'printLines', input: { lines: [] } })).toThrow();
  });
});
