import { describe, expect, it } from 'vitest';
import { engineCases, engineProblem, exampleTests, runsHere, starterCode, startCasesOf } from './run';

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

describe('files for a program (PLAN PY Chapter 10)', () => {
  const q = { id: 'f1', type: 'program', files: { 'marks.txt': '1\n2\n' }, outFile: 'out.txt',
    tests: [{ in: '', out: '3' }, { in: 'x', out: '1', files: { 'marks.txt': '1\n' } }] };
  it('gives each case the problem files, or the test own files', () => {
    const cases = engineCases(q);
    expect(cases[0].files).toEqual({ 'marks.txt': '1\n2\n' });
    expect(cases[1].files).toEqual({ 'marks.txt': '1\n' });
  });
  it('tells the runner which file the program writes', () => {
    expect(engineProblem(q)).toMatchObject({ kind: 'stdio', files: q.files, outFile: 'out.txt' });
  });
  it('leaves a program with no files as it was', () => {
    const plain = { id: 'p', type: 'program', tests: [{ in: '1', out: '1' }] };
    expect(engineCases(plain)[0].files).toBeUndefined();
    expect(engineProblem(plain).outFile).toBeUndefined();
  });

  it('the Testcase panel starts with the examples, each with its own page and fetch answers (Run = Submit)', () => {
    const page = { 'index.html': '<p id="a"></p>' };
    const q = {
      id: 'w', type: 'program', web: true, files: page,
      tests: [
        { in: '1', out: 'x\n', fetch: { 'https://jsonplaceholder.typicode.com/users/1': { name: 'A' } } },
        { in: '2', out: 'y\n' },
      ],
      examples: [{ test: 0 }, { test: 1 }],
    };
    expect(startCasesOf(q)).toEqual([
      { args: ['1'], files: page, fetch: { 'https://jsonplaceholder.typicode.com/users/1': { name: 'A' } } },
      { args: ['2'], files: page },
    ]);
  });
});
