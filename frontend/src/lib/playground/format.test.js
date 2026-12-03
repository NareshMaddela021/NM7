import { describe, expect, it } from 'vitest';
import { MAX_LINES, capped, show } from './format';

describe('show', () => {
  it('prints values the way a console does', () => {
    expect(show('hi')).toBe('hi');
    expect(show([1, 'a', null])).toBe('[ 1, "a", null ]');
    expect(show({ a: 1, 'b c': [2] })).toBe('{ a: 1, "b c": [ 2 ] }');
    expect(show(new Map([['k', 1]]))).toBe('Map(1) { "k" => 1 }');
    expect(show(new Set([1]))).toBe('Set(1) { 1 }');
    expect(show(10n)).toBe('10n');
    expect(show(function add() {})).toBe('[Function add]');
    const o = { n: 1 };
    o.self = o;
    expect(show(o)).toBe('{ n: 1, self: [Circular] }');
  });
});

describe('capped', () => {
  it('stops an endless print loop and says so once', () => {
    const got = [];
    const out = capped((s, t) => got.push([s, t]));
    for (let i = 0; i < MAX_LINES + 50; i++) out('stdout', 'x');
    expect(got.length).toBe(MAX_LINES + 1);
    expect(got.at(-1)).toEqual(['stderr', '[output cut: too much was printed]']);
  });
});
