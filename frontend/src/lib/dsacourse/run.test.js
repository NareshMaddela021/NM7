import { describe, expect, it } from 'vitest';
import { engineCases, engineProblem, exampleTests, runsHere, starterCode } from './run';

const prog = { id: 'p', type: 'program', tests: [{ in: '', out: 'Hi' }], examples: [{ test: 0 }], starter: { python: '# go\n' } };
const fn = { id: 'f', type: 'function', fn: 'add_two', params: [{ name: 'a', type: 'int' }, { name: 'b', type: 'int' }], returns: 'int',
  tests: [[[1, 2], 3], [[2, 2], 4], [['x', 1], 'x1'], [[[1], 2], [1, 2]]], examples: [{ test: 0 }, { test: 2 }] };

describe('the DSA course problems in the engines shape', () => {
  it('a program runs each test input; a function each tests arguments as JSON', () => {
    expect(engineProblem(prog)).toEqual({ id: 'p', kind: 'stdio' });
    expect(engineCases(prog)).toEqual([{ args: [''], expected: 'Hi' }]);
    expect(engineProblem(fn)).toMatchObject({ fn: 'add_two', returns: 'int' });
    expect(engineCases(fn)[2]).toEqual({ args: ['"x"', '1'], expected: '"x1"' });
    expect(engineCases(fn, exampleTests(fn)).length).toBe(2);
  });
  it('starts from the starter, else the empty function in that language', () => {
    expect(starterCode(prog, 'python')).toBe('# go\n');
    expect(starterCode(fn, 'python')).toMatch(/^def add_two\(a, b\):/);
    expect(starterCode(fn, 'javascript')).toMatch(/function addTwo\(a, b\)/);
    expect(starterCode(fn, 'java')).toMatch(/class Solution/);
  });
  it('runs Python and JavaScript here; Java and C++ later', () => {
    expect(['python', 'javascript', 'java', 'cpp'].map(runsHere)).toEqual([true, true, false, false]);
  });
});
