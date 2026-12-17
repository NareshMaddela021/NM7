import { describe, it, expect } from 'vitest';
import { CHECKS, scoreFor, grade, checkQuestion } from './checker';

const exp = { columns: ['name', 'n'], rows: [['Asha', 2], ['Ravi', 1]] };

describe('course question checker', () => {
  it('has 3 checks and scores 0, 3, 6, 10', () => {
    expect(CHECKS.map((c) => c.id)).toEqual(['columns', 'rows', 'exact']);
    expect([0, 1, 2, 3].map(scoreFor)).toEqual([0, 3, 6, 10]);
  });

  it('gives 10 for the same result, column names compared without case', () => {
    const g = grade(exp, { columns: ['NAME', 'N'], rows: [['Asha', 2], ['Ravi', 1]] });
    expect(g).toMatchObject({ passed: 3, score: 10, solved: true, error: null });
  });

  it('ignores row order unless order matters', () => {
    const got = { columns: ['name', 'n'], rows: [['Ravi', 1], ['Asha', 2]] };
    expect(grade(exp, got, false).score).toBe(10);
    const g = grade(exp, got, true);
    expect(g.checks.map((c) => c.ok)).toEqual([true, true, false]);
    expect(g.score).toBe(6);
  });

  it('fails the column and exact checks for a different column name', () => {
    const g = grade(exp, { columns: ['name', 'total'], rows: [['Asha', 2], ['Ravi', 1]] });
    expect(g.checks.map((c) => c.ok)).toEqual([false, true, false]);
    expect(g.score).toBe(3);
  });

  it('fails the row checks for a missing row', () => {
    const g = grade(exp, { columns: ['name', 'n'], rows: [['Asha', 2]] });
    expect(g.checks.map((c) => c.ok)).toEqual([true, false, false]);
  });

  it('gives 0 and the error when the student SQL fails', () => {
    expect(grade(exp, { error: 'no such table: x' })).toMatchObject({ passed: 0, score: 0, solved: false, error: 'no such table: x' });
  });

  it('throws when the solution itself fails', () => {
    expect(() => grade({ error: 'bad' }, exp)).toThrow(/solution/);
  });

  it('runs both queries through the runner on the given setup', async () => {
    let seen = null;
    const run = (args) => { seen = args; return { done: Promise.resolve({ status: 'ok', runs: [{ expected: exp, got: exp }] }) }; };
    const r = await checkQuestion({ solution: 'SELECT 1', orderMatters: true }, 'SELECT 2', 'CREATE TABLE t (a);', { run });
    expect(seen).toMatchObject({ mode: 'check', setups: ['CREATE TABLE t (a);'], answer: 'SELECT 1', user: 'SELECT 2' });
    expect(r).toMatchObject({ status: 'ok', score: 10, solved: true });
  });

  it('passes a timeout through', async () => {
    const run = () => ({ done: Promise.resolve({ status: 'timeout', error: 'too slow' }) });
    expect(await checkQuestion({ solution: 'SELECT 1' }, 'SELECT 1', '', { run })).toEqual({ status: 'timeout', error: 'too slow' });
  });
});
