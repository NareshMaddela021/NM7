// Python course (PLAN PY): given-values problems (2.1 to 2.3, before input). Both ways of giving the values (in front
// of line 1 for the reference checks; one Python for every test in the browser) give the same output, and an error
// still names the student's own line.
import { spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { GIVEN_LINE, givenLines, isGiven, oneRun, withGiven } from './given';

const python = spawnSync('python3', ['--version']).status === 0;
const py = (code, input = '') => spawnSync('python3', ['-I', '-c', code], { input, encoding: 'utf8' });

describe('given values', () => {
  it('reads the lines and knows the format', () => {
    expect(givenLines('price = 40\n\nqty = 3\n')).toEqual(['price = 40', 'qty = 3']);
    for (const l of ['price = 40', 'x = -2.5', 'name = "Asha"', "city = 'Pune'"]) expect(GIVEN_LINE.test(l), l).toBe(true);
    for (const l of ['price=40', 'x = 1 + 2', 'n = int("4")']) expect(GIVEN_LINE.test(l), l).toBe(false);
    expect(isGiven({ given: ['a'] })).toBe(true);
    expect(isGiven({})).toBe(false);
  });

  it('puts the values in front of line 1, keeping the line numbers', () => {
    expect(withGiven('print(price * qty)\nprint("done")', 'price = 40\nqty = 3')).toBe('price = 40; qty = 3; print(price * qty)\nprint("done")');
  });

  it.skipIf(!python)('one Python for every test gives the same output, and errors name the student line', () => {
    const code = '# price and qty are given\nprint(price * qty)';
    const { code: one, cases } = oneRun(code, [{ args: ['price = 40\nqty = 3'] }]);
    expect(cases[0].args).toEqual(['price = 40; qty = 3\n']);
    expect(py(one, cases[0].args[0]).stdout.trim()).toBe('120');
    expect(py(withGiven(code, 'price = 40\nqty = 3')).stdout.trim()).toBe('120');
    const bad = oneRun('total = price * qty\nprint(totl)', [{ args: ['price = 2\nqty = 3'] }]);
    const err = py(bad.code, bad.cases[0].args[0]).stderr;
    expect(err).toMatch(/line 2/);
    expect(err).toMatch(/NameError: name 'totl' is not defined/);
  });
});
