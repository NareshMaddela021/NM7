import { describe, expect, it } from 'vitest';
import { parse, same, casesText } from './rawjson';
import { starterFor, checkArg, driver, jsType, javaType, cppType } from './langs';
import { toValue, toJson } from './jsvalues';
import { judge } from './judge';

// Grids and edge lists (lists of lists) and trees in level order (lists whose items may be null).
const grid = { fn: 'count_islands', params: [{ name: 'grid', type: 'string[][]' }, { name: 'edges', type: 'long[][]' }, { name: 'seen', type: 'bool[][]' }], returns: 'long[][]' };
const tree = { fn: 'level_sums', params: [{ name: 'root', type: 'long?[]' }], returns: 'long?[]' };

describe('list of list and nullable types', () => {
  it('writes the types for each language', () => {
    expect(jsType('long[][]')).toBe('number[][]');
    expect(jsType('long?[]')).toBe('(number|null)[]');
    expect(javaType('string[][]')).toBe('String[][]');
    expect(javaType('long?[]')).toBe('Long[]');
    expect(cppType('bool[][]')).toBe('vector<vector<bool>>');
    expect(cppType('long?[]')).toBe('vector<optional<long long>>');
  });
  it('makes starter code in all four languages without crashing', () => {
    for (const p of [grid, tree]) for (const lang of ['python', 'javascript', 'java', 'cpp']) expect(starterFor(p, lang)).toContain(lang === 'python' ? p.fn : '(');
    expect(starterFor(grid, 'javascript')).toContain('@param {string[][]} grid');
    expect(starterFor(tree, 'javascript')).toContain('@return {(number|null)[]}');
    expect(starterFor(grid, 'java')).toContain('public long[][] countIslands(String[][] grid, long[][] edges, boolean[][] seen)');
    expect(starterFor(tree, 'cpp')).toContain('vector<optional<long long>> levelSums(vector<optional<long long>> root)');
    expect(starterFor(tree, 'python')).toBe('def level_sums(root):\n    pass\n');
  });
  it('checks typed values', () => {
    expect(checkArg('long[][]', '[[0, 1], [1, 2]]')).toBe('');
    expect(checkArg('long[][]', '[]')).toBe('');
    expect(checkArg('long[][]', '[1, 2]')).toMatch(/list of lists/);
    expect(checkArg('string[][]', '[["1", "0"], ["0", "1"]]')).toBe('');
    expect(checkArg('bool[][]', '[[true], [false, true]]')).toBe('');
    expect(checkArg('long?[]', '[1, null, 2]')).toBe('');
    expect(checkArg('long[]', '[1, null, 2]')).toMatch(/list like \[1, 2\]/);
    expect(checkArg('long?[]', '[1, "x"]')).toMatch(/null/);
  });
  it('builds Java and C++ drivers for these types', () => {
    const j = driver(tree, 'java', '', [{ args: ['[1, null, 2]'] }]);
    expect(j).toContain('nm7.levelSums(new Long[]{1L, null, 2L})');
    const c = driver(grid, 'cpp', '', [{ args: ['[["1"]]', '[[0, 1]]', '[[true]]'] }]);
    expect(c).toContain('vector<vector<string>>{vector<string>{string("1")}}');
    expect(c).toContain('vector<vector<long long>>{vector<long long>{0LL, 1LL}}');
    expect(driver(tree, 'cpp', '', [{ args: ['[1, null]'] }])).toContain('vector<optional<long long>>{1LL, nullopt}');
    expect(driver(grid, 'java', '', [{ args: ['[["a"]]', '[[0, 1]]', '[[true]]'] }])).toContain('new long[][]{new long[]{0L, 1L}}');
  });
  it('moves null and nested lists to JavaScript and back', () => {
    expect(toValue(parse('[1, null, [2, 3]]'))).toEqual([1, null, [2, 3]]);
    expect(toJson([[1, 2], [null]])).toBe('[[1,2],[null]]');
    expect(casesText([{ args: ['[1, null, 2]'], expected: '[[1], [2]]' }])).toBe('[{"a": [[1, null, 2]], "e": [[1], [2]]}]');
  });
  it('judges nested and null answers', () => {
    expect(same(parse('[[1,2],[3]]'), parse('[[1, 2], [3]]'), 'long[][]')).toBe(true);
    expect(same(parse('[[1,2],[3]]'), parse('[[1, 2], [4]]'), 'long[][]')).toBe(false);
    expect(same(parse('[1,null,2]'), parse('[1, null, 2]'), 'long?[]')).toBe(true);
    expect(same(parse('[1,0,2]'), parse('[1, null, 2]'), 'long?[]')).toBe(false);
    const r = judge(tree, [{ args: ['[1, null, 2]'], expected: '[1, null, 2]' }, { args: ['[]'], expected: '[]' }], [{ got: '[1,null,2]' }, { got: 'null' }]);
    expect(r.map((x) => x.ok)).toEqual([true, false]);
    expect(r[0].input).toBe('root = [1, null, 2]');
  });
});
