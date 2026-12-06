// SQL Practice engine: running queries in sql.js (the same SQLite the browser uses) and comparing results.
import { createRequire } from 'node:module';
import { beforeAll, describe, expect, it } from 'vitest';
import { errorLine, friendlyError, runAll, sameCell, sameResult } from './sqlcore';
import { judgeRuns, setupOf, setupsFor, topicOfId } from './index';

const require = createRequire(import.meta.url);
let SQL;
beforeAll(async () => {
  const init = require('sql.js/dist/sql-wasm.js');
  SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
});
const SETUP = "CREATE TABLE orders (order_id INTEGER PRIMARY KEY, city TEXT, amount REAL); INSERT INTO orders VALUES (1,'Pune',250),(2,'Nagpur',NULL),(3,'Pune',99.5);";
const run = (sql, after) => runAll(new SQL.Database(), SETUP, sql, after);

describe('running a query', () => {
  it('returns the last result, even with no rows', () => {
    expect(run("SELECT city, SUM(amount) FROM orders GROUP BY city ORDER BY city")).toEqual({ columns: ['city', 'SUM(amount)'], rows: [['Nagpur', null], ['Pune', 349.5]] });
    expect(run("SELECT * FROM orders WHERE amount > 1000")).toEqual({ columns: ['order_id', 'city', 'amount'], rows: [] });
  });
  it('checks statement problems with the after query', () => {
    expect(run('DELETE FROM orders WHERE amount IS NULL;', 'SELECT order_id FROM orders ORDER BY order_id').rows).toEqual([[1], [3]]);
  });
  it('explains errors with the line, and the tables to pick from', () => {
    expect(run('SELECT city\nFORM orders').error).toBe('Line 2: near "orders": syntax error');
    expect(run('SELECT * FROM order_items').error).toBe('no such table: order_items. Tables here: orders');
    expect(run('SELECT price FROM orders').error).toMatch(/^no such column: price\. Check the spelling/);
    expect(run('UPDATE orders SET amount = 1').error).toMatch(/no table to compare/);
  });
  it('finds the line of the error', () => {
    expect(errorLine('SELECT a\nFROM t\nGROUP a', 'near "a": syntax error')).toBe(3);
    expect(errorLine('SELECT *\nFROM t WHERE (a = 1', 'incomplete input')).toBe(2);
    expect(friendlyError('SELEC 1', 'near "SELEC": syntax error')).toBe('Line 1: near "SELEC": syntax error');
  });
});

describe('comparing results', () => {
  const r = (columns, rows) => ({ columns, rows });
  it('numbers within 1e-6, numeric text as numbers, NULL only matches NULL', () => {
    expect(sameCell(2, '2.0000000001')).toBe(true);
    expect(sameCell(349.5, 349.51)).toBe(false);
    expect(sameCell(null, null)).toBe(true);
    expect(sameCell(null, 0)).toBe(false);
    expect(sameCell('Pune', 'pune')).toBe(false);
  });
  it('ignores row order and column names unless ordered', () => {
    expect(sameResult(r(['a'], [[1], [2]]), r(['x'], [[2], [1]]))).toBe(true);
    expect(sameResult(r(['a'], [[1], [2]]), r(['x'], [[2], [1]]), true)).toBe(false);
    expect(sameResult(r(['a', 'b'], [[1, 2]]), r(['a'], [[1]]))).toBe(false);
    expect(sameResult(r(['a'], [[1], [1]]), r(['a'], [[1]]))).toBe(false);
  });
  it('judges runs: Accepted, Wrong answer, Error', () => {
    const ok = { expected: r(['a'], [[1]]), got: r(['a'], [[1]]) };
    const bad = { expected: r(['a'], [[1]]), got: r(['a'], [[2]]) };
    const err = { expected: r(['a'], [[1]]), got: { error: 'no such table: x' } };
    expect(judgeRuns([ok, ok]).verdict).toBe('accepted');
    expect(judgeRuns([ok, bad, err])).toMatchObject({ verdict: 'wrong', firstBad: 1, passed: 1, total: 3 });
    expect(judgeRuns([err, ok]).verdict).toBe('error');
  });
});

describe('datasets and problem ids', () => {
  const ds = { schema: 'CREATE TABLE t (a INTEGER);', visible: 'INSERT INTO t VALUES (1);', hidden: { h1: 'INSERT INTO t VALUES (2);', h2: 'INSERT INTO t VALUES (3);' } };
  it('builds the rows of each run', () => {
    expect(setupOf(ds)).toContain('VALUES (1)');
    expect(setupOf(ds, 'h2', 'INSERT INTO t VALUES (9);')).toMatch(/VALUES \(3\);\nINSERT INTO t VALUES \(9\);/);
    const p = { checks: [{ base: 'h1', extra: '' }, { base: 'h2', extra: '' }] };
    expect(setupsFor(p, ds, 'run')).toHaveLength(1);
    expect(setupsFor(p, ds, 'submit')).toHaveLength(3);
  });
  it('reads the topic from an id', () => {
    expect(topicOfId('sql-joins-m4')).toBe('joins');
    expect(topicOfId('basics-e1')).toBe('');
  });
});
