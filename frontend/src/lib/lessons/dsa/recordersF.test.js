// DSA course (PLAN DSA-BEGINNER): the recorders added for chapters 18 to 20 (recordersF.js). Every recorder and every
// classic-bug variant runs on a sample, gives only its own code line keys and known views, never lets the check count go
// down, and records what really happens.
import { describe, expect, it } from 'vitest';
import { RECORDERS, record } from './recorders';
import { F_RECORDERS } from './recordersF';

const VIEW_KINDS = ['array', 'buckets', 'stack', 'queue', 'list', 'tree', 'graph', 'grid', 'dp', 'calls', 'console'];
const SAMPLES = {
  toBinary: { n: 13 },
};
const lastVar = (f, name) => f.vars.find(([k]) => k === name)?.[1];

describe('chapters 18 to 20 recorders', () => {
  it('are all in RECORDERS and each has a sample here', () => {
    for (const k of Object.keys(F_RECORDERS)) expect(RECORDERS[k]).toBe(F_RECORDERS[k]);
    expect(Object.keys(SAMPLES).sort()).toEqual(Object.keys(F_RECORDERS).sort());
  });

  it.each(Object.keys(F_RECORDERS))('%s and its classic bugs record whole pictures', (algo) => {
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

  it('toBinary: divides by 2 until 0 and reads the remainders from the last box back', () => {
    const { trace } = record({ algo: 'toBinary', input: { n: 13 } });
    expect(trace.map((f) => f.line)).toEqual(['start', 'divide', 'divide', 'divide', 'divide', 'read', 'read', 'read', 'read', 'done']);
    expect(trace[4].views[0].items).toEqual([1, 0, 1, 1]);
    expect(lastVar(trace.at(-1), 'answer')).toBe('1101');
    for (const n of [1, 2, 6, 100, 1023]) {
      expect(lastVar(record({ algo: 'toBinary', input: { n } }).trace.at(-1), 'answer')).toBe(n.toString(2));
    }
    expect(lastVar(record({ algo: 'toBinary', input: { n: 13 }, variant: 'forwardOrder' }).trace.at(-1), 'answer')).toBe('1011');
    expect(RECORDERS.toBinary.cost({ n: 1000000 })).toEqual({ mine: 20, other: 1000000 });
    expect(() => record({ algo: 'toBinary', input: { n: 0 } })).toThrow();
  });
});
