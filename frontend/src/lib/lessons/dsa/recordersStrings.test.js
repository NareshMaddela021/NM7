// DSA course (PLAN DSA-BEGINNER): the recorders of the new lessons in chapters 4 and 5 (recordersStrings.js). Every
// recorder and every classic-bug variant runs on a sample, gives only its own code line keys and known views, never
// lets the check count go down, and records what really happens.
import { describe, expect, it } from 'vitest';
import { RECORDERS, record } from './recorders';
import { STRINGS_RECORDERS } from './recordersStrings';

const VIEW_KINDS = ['array', 'buckets', 'stack', 'queue', 'list', 'tree', 'graph', 'grid', 'dp', 'calls', 'console'];
const SAMPLES = {
  charWalk: { s: 'Chennai', find: 'n' },
  reverseString: { s: 'Ravi' },
  countVowels: { s: 'Asha Rao' },
  joinWords: { words: ['Asha', 'Ravi', 'Priya'], sep: '-' },
  dictOps: { ops: [['put', 'Asha', 82], ['put', 'Ravi', 75], ['get', 'Asha'], ['put', 'Asha', 90], ['get', 'Priya']] },
  dictCount: { s: 'banana' },
};
const vars = (f) => Object.fromEntries(f.vars);
const run = (algo, input, variant) => record({ algo, input: input || SAMPLES[algo], ...(variant ? { variant } : {}) }).trace;

describe('chapter 4 and 5 recorders', () => {
  it('are all in RECORDERS and each has a sample here', () => {
    for (const k of Object.keys(STRINGS_RECORDERS)) expect(RECORDERS[k]).toBe(STRINGS_RECORDERS[k]);
    expect(Object.keys(SAMPLES).sort()).toEqual(Object.keys(STRINGS_RECORDERS).sort());
  });

  it.each(Object.keys(STRINGS_RECORDERS))('%s and its classic bugs record whole pictures', (algo) => {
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

  it('charWalk stops at the first match by index, or says -1; going one past the last index is an error', () => {
    expect(vars(run('charWalk').at(-1)).answer).toBe(3);
    expect(vars(run('charWalk', { s: 'Pune', find: 'z' }).at(-1)).answer).toBe(-1);
    const past = run('charWalk', { s: 'Pune', find: 'z' }, 'pastEnd').at(-1);
    expect(past.line).toBe('error');
    expect(vars(past).i).toBe(4);
  });

  it('reverseString builds the word backwards; stopping at index 1 loses the first letter', () => {
    expect(vars(run('reverseString').at(-1))['new word']).toBe('ivaR');
    expect(vars(run('reverseString', null, 'stopAtOne').at(-1))['new word']).toBe('iva');
    expect(vars(run('reverseString', { s: 'madam' }).at(-1))['same as s']).toBe(true);
  });

  it('countVowels counts small and capital vowels; the small-only bug misses capitals', () => {
    expect(vars(run('countVowels').at(-1)).answer).toBe(4);
    expect(vars(run('countVowels', null, 'smallOnly').at(-1)).answer).toBe(3);
  });

  it('joinWords puts the separator only between words; the bug leaves one at the end', () => {
    expect(vars(run('joinWords').at(-1)).result).toBe('Asha-Ravi-Priya');
    expect(vars(run('joinWords', null, 'sepAfterEach').at(-1)).result).toBe('Asha-Ravi-Priya-');
  });

  it('dictOps adds, replaces and reads pairs; a missing key is not found, or an error without the check', () => {
    const t = run('dictOps');
    expect(t.map((f) => f.line)).toEqual(['start', 'put', 'put', 'get', 'update', 'missing', 'done']);
    expect(t.at(-1).views[1].items).toEqual([90, 75]);
    expect(run('dictOps', null, 'noCheck').at(-1).line).toBe('error');
  });

  it('dictCount counts every letter; without a start count the first letter stops it', () => {
    const t = run('dictCount');
    expect(t.at(-1).views[1].items).toEqual(['b', 'a', 'n']);
    expect(t.at(-1).views[2].items).toEqual([1, 3, 2]);
    expect(run('dictCount', null, 'noStart').at(-1).line).toBe('error');
  });

  it('refuses inputs the scene cannot show', () => {
    expect(() => run('charWalk', { s: '', find: 'a' })).toThrow();
    expect(() => run('joinWords', { words: [], sep: '-' })).toThrow();
  });
});
