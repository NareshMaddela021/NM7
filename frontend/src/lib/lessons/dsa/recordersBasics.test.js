// DSA course (PLAN DSA-BEGINNER): the chapter 1 recorders (Coding basics in Python, recordersBasics.js). Every
// recorder and every classic-bug variant runs on a sample, gives only its own code line keys and the console view (or
// another known view), never lets the check count go down, and records what really happens on the screen.
import { describe, expect, it } from 'vitest';
import { RECORDERS, record } from './recorders';
import { BASICS_RECORDERS } from './recordersBasics';

const VIEW_KINDS = ['array', 'buckets', 'stack', 'queue', 'list', 'tree', 'graph', 'grid', 'dp', 'calls', 'console'];
const SAMPLES = {
  printLines: { lines: ['Hello', 'I am Asha', 'I am learning to code'] },
  variables: { steps: [{ set: 'name', value: 'Asha' }, { show: ['Hello', '@name'] }, { set: 'name', value: 'Ravi' }, { show: ['Hello', '@name'] }] },
  shareSweets: { total: 17, per: 5 },
  addInputs: { a: '12', b: '30' },
  textBasics: { word: 'Asha' },
  ifChain: { value: 80, rules: [{ at: 75, out: 'A' }, { at: 60, out: 'B' }], other: 'C' },
  forRange: { start: 1, end: 6, times: 7 },
  countdown: { from: 3 },
  listBasics: { items: [72, 85, 90], ops: [{ read: 1 }, { change: [0, 75] }, { add: 64 }, { length: true }, { read: 9 }] },
  functionCalls: { fn: { name: 'area', params: ['length', 'width'], op: 'times' }, calls: [[4, 3], [5, 2]] },
  dryRunTable: { a: [5, 3, 8] },
  sumList: { a: [4, 7, 1, 3] },
  searchList: { a: [42, 17, 88, 23], target: 88 },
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

  const run = (algo, input = SAMPLES[algo], variant) => record({ algo, input: input || SAMPLES[algo], ...(variant ? { variant } : {}) }).trace;
  const end = (t) => Object.fromEntries(t.at(-1).vars);

  it('variables: a box keeps its newest value; quote marks around the name show the name', () => {
    const t = run('variables');
    expect(view(t.at(-1), 'console').lines).toEqual(['Hello Asha', 'Hello Ravi']);
    expect(end(t)).toEqual({ name: 'Ravi' });
    expect(view(run('variables', null, 'quoted').at(-1), 'console').lines).toEqual(['Hello name', 'Hello name']);
  });

  it('shareSweets: 17 sweets, 5 a packet, make 3 packets and 2 left over; / gives 3.4', () => {
    expect(end(run('shareSweets'))).toEqual({ packets: 3, 'left over': 2 });
    expect(end(run('shareSweets', null, 'slash')).answer).toBe(3.4);
  });

  it('addInputs: numbers add up, texts join', () => {
    expect(end(run('addInputs')).total).toBe(42);
    expect(end(run('addInputs', null, 'asText')).total).toBe('1230');
  });

  it('textBasics: counts the characters and makes capitals; not saving keeps the old text', () => {
    const t = run('textBasics');
    expect(end(t)).toEqual({ word: 'ASHA', length: 4 });
    expect(t.filter((f) => f.line === 'count')).toHaveLength(4);
    expect(end(run('textBasics', null, 'noSave')).word).toBe('Asha');
  });

  it('ifChain: the first true rule wins; separate ifs show every true rule', () => {
    expect(view(run('ifChain').at(-1), 'console').lines).toEqual(['A']);
    expect(view(run('ifChain', { ...SAMPLES.ifChain, value: 40 }).at(-1), 'console').lines).toEqual(['C']);
    expect(view(run('ifChain', null, 'separateIfs').at(-1), 'console').lines).toEqual(['A', 'B']);
  });

  it('forRange: the end is not included', () => {
    expect(view(run('forRange').at(-1), 'console').lines).toEqual(['7 x 1 = 7', '7 x 2 = 14', '7 x 3 = 21', '7 x 4 = 28', '7 x 5 = 35']);
    expect(view(run('forRange', null, 'stopShort').at(-1), 'console').lines).toHaveLength(4);
  });

  it('countdown: stops when the check is false; never changing n never stops', () => {
    expect(view(run('countdown').at(-1), 'console').lines).toEqual(['3', '2', '1', 'Go']);
    const bad = run('countdown', null, 'noChange');
    expect(bad.at(-1).line).toBe('stuck');
    expect(view(bad.at(-1), 'console').error).toMatch(/never stops/);
  });

  it('listBasics: read, change, add, length, and an index past the end is an error', () => {
    const t = run('listBasics');
    expect(view(t.at(-1), 'console').error).toMatch(/no box 9/);
    expect(view(t.at(-1), 'array').items).toEqual([75, 85, 90, 64]);
    expect(view(t.at(-1), 'console').lines).toEqual(['85', '4']);
  });

  it('functionCalls: each call gives back its answer; no return gives None', () => {
    expect(view(run('functionCalls').at(-1), 'console').lines).toEqual(['12', '10']);
    expect(view(run('functionCalls', null, 'noReturn').at(-1), 'console').lines).toEqual(['12', 'None', '10', 'None']);
  });

  it('dryRunTable: one row per turn; total = 0 inside the loop keeps only the last item', () => {
    const t = run('dryRunTable');
    expect(view(t.at(-1), 'grid').cells).toEqual([[1, 5, 5], [2, 3, 8], [3, 8, 16]]);
    expect(end(run('dryRunTable', null, 'resetInside')).total).toBe(8);
  });

  it('sumList: total and average; whole-number division loses the part after the point', () => {
    expect(end(run('sumList'))).toEqual({ total: 15, average: 3.75 });
    expect(end(run('sumList', null, 'wholeDiv')).average).toBe(3);
  });

  it('searchList: stops at the first match; giving up inside the loop answers -1 too early', () => {
    expect(end(run('searchList')).answer).toBe(2);
    expect(end(run('searchList', { a: [42, 17, 88, 23], target: 50 })).answer).toBe(-1);
    expect(end(run('searchList', null, 'earlyNo')).answer).toBe(-1);
  });
});
