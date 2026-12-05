import { describe, expect, it } from 'vitest';
import { parse, raw, same, splitTests, readArg, casesText } from './rawjson';
import { starterFor, checkArg, driver, readDriverOutput, signature, fnName } from './langs';
import { toValue, toJson, where } from './jsvalues';
import { judge, inputText } from './judge';
import { withAnswers, startCases, allCases, MAX_CASES } from './cases';
import { runOnRunner, SOON } from './runner';
import { examplesOf, hintsOf, readExample, similarOf, solutionOf, problemById, starter } from '../coding';

const p = problemById('basics-e1');

describe('lossless JSON', () => {
  it('keeps big numbers exact and compares them', () => {
    const n = parse('[18446744073709551615, 1.5, "x", true, null]');
    expect(raw(n)).toBe('[18446744073709551615, 1.5, "x", true, null]');
    expect(same(parse('18446744073709551615'), parse('18446744073709551615'))).toBe(true);
    expect(same(parse('18446744073709551615'), parse('18446744073709551614'))).toBe(false);
    expect(same(parse('0.30000000000000004'), parse('0.3'))).toBe(true);
    expect(same(parse('"123456789012345678901"'), parse('123456789012345678901'), 'bigint')).toBe(true);
    expect(same(parse('"12"'), parse('12'))).toBe(false);
  });
  it('splits tests and builds case text', () => {
    const rows = splitTests('[[[7],"Odd"],[[99999999999999999999],"Odd"]]');
    expect(rows[1]).toEqual({ args: ['99999999999999999999'], expected: '"Odd"' });
    expect(readArg('hello')).toBe('"hello"');
    expect(readArg(' 7 ')).toBe('7');
    expect(casesText([{ args: ['7'], expected: '"Odd"' }, { args: ['8'], expected: null }])).toBe('[{"a": [7], "e": "Odd"}, {"a": [8]}]');
  });
});

describe('four languages from one signature', () => {
  it('generates starters for even_or_odd', () => {
    expect(signature(p)).toEqual({ params: [{ name: 'n', type: 'long' }], returns: 'string' });
    expect(starterFor(p, 'python')).toBe(starter(p));
    expect(fnName(p, 'javascript')).toBe('evenOrOdd');
    expect(starterFor(p, 'javascript')).toContain('function evenOrOdd(n)');
    expect(starterFor(p, 'java')).toContain('public String evenOrOdd(long n)');
    expect(starterFor(p, 'cpp')).toContain('string evenOrOdd(long long n)');
  });
  it('checks typed values for Java and C++', () => {
    expect(checkArg('long', '7')).toBe('');
    expect(checkArg('long', '7.5')).toMatch(/whole number/);
    expect(checkArg('long[]', '[1, 2]')).toBe('');
    expect(checkArg('string', 'abc')).toMatch(/not a valid|quotes/);
  });
  it('builds a driver and reads its output', () => {
    const src = driver(p, 'java', 'class Solution {}', [{ args: ['7'] }]);
    expect(src).toContain('nm7.evenOrOdd(7L)');
    expect(src).toContain('public class Main');
    expect(driver(p, 'cpp', '', [{ args: ['7'] }])).toContain('nm7.evenOrOdd(7LL)');
    const rows = readDriverOutput('@@NM7C 0\nhi\n\n@@NM7R "Odd"\n@@NM7C 1\n\n@@NM7E boom\n', 2);
    expect(rows[0]).toMatchObject({ got: '"Odd"', out: 'hi', error: '' });
    expect(rows[1]).toMatchObject({ got: null, error: 'boom' });
  });
});

describe('JavaScript values', () => {
  it('BigInt past 2^53 and back to JSON', () => {
    expect(toValue(parse('7'))).toBe(7);
    expect(typeof toValue(parse('18446744073709551615'))).toBe('bigint');
    expect(toJson([1n, 'a', undefined, { x: 2 }])).toBe('[1,"a",null,{"x":2}]');
  });
  it('reports the line in the person code', () => {
    const e = new TypeError('x is not a function');
    e.stack = 'TypeError: x is not a function\n    at f (solution.js:5:3)';
    expect(where(e)).toMatch(/^Line 3: TypeError/);
  });
});

describe('cases and judging', () => {
  it('starts with visible cases and finds answers for typed cases', () => {
    expect(startCases(p).length).toBe(3);
    expect(allCases(p).length).toBeGreaterThanOrEqual(3);
    expect(MAX_CASES).toBe(6);
    const w = withAnswers(p, [{ args: ['7'] }, { args: ['12345'] }]);
    expect(w[0].expected).toBe('"Odd"');
    expect(w[1].expected).toBe(null);
  });
  it('judges JSON answers', () => {
    const cases = [{ args: ['7'], expected: '"Odd"' }, { args: ['10'], expected: '"Even"' }, { args: ['3'], expected: null }];
    const r = judge(p, cases, [{ got: '"Odd"', out: '' }, { got: '"Odd"', out: 'x' }, { got: '"Odd"', out: '' }]);
    expect(r.map((x) => x.ok)).toEqual([true, false, null]);
    expect(inputText(p, ['7'])).toBe('n = 7');
  });
});

describe('Java and C++ runner', () => {
  it('says coming soon when the runner is off', async () => {
    const r = await runOnRunner({ lang: 'java', code: '', p, cases: [{ args: ['7'] }] }, { ready: async () => false }).done;
    expect(r).toEqual({ status: 'soon' });
    expect(SOON).toBe('Java and C++ tests are coming soon. Your code is saved. Try Python or JavaScript now.');
  });
  it('runs the driver and judges output', async () => {
    const post = async (body) => { expect(body.language).toBe('cpp'); return { status: 'ok', stdout: '@@NM7C 0\n@@NM7R "Odd"\n' }; };
    const r = await runOnRunner({ lang: 'cpp', code: '', p, cases: [{ args: ['7'], expected: '"Odd"' }] }, { ready: async () => true, post }).done;
    expect(r.status).toBe('ok');
    expect(r.cases[0].ok).toBe(true);
  });
  it('stops on a bad typed value before posting', async () => {
    const r = await runOnRunner({ lang: 'java', code: '', p, cases: [{ args: ['1.5'] }] }, { ready: async () => true, post: async () => { throw new Error('no'); } }).done;
    expect(r.status).toBe('error');
    expect(r.error).toMatch(/Case 1: n/);
  });
});

describe('problem parts', () => {
  it('reads older one-example problems', () => {
    expect(readExample('n = 7 -> "Odd"')).toEqual({ input: 'n = 7', output: '"Odd"', explanation: '', text: '' });
    expect(readExample('880 -> 6 (500 + 200 + ...)').explanation).toBe('500 + 200 + ...');
    const old = { example: 'n = 7 -> "Odd"', hint: 'Use % 2.' }; // the older one-example format
    expect(examplesOf(old)).toHaveLength(1);
    expect(hintsOf(old)).toEqual([old.hint]);
    expect(examplesOf(p)).toHaveLength(3);
    expect(hintsOf(p)).toHaveLength(3);
    expect(hintsOf({ hints: ['a', 'b', 'c', 'd'] })).toHaveLength(3);
    expect(similarOf({ similar: ['basics-e1', 'nope'] }).map((x) => x.id)).toEqual(['basics-e1']);
    expect(solutionOf({ solution: { python: 'x' } }, 'java')).toBe('');
  });
});
