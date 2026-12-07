// SQL Debug, part 2: the top-level scanner (CTE names) and how a selection is made runnable, and runPart on sql.js.
import { createRequire } from 'node:module';
import { beforeAll, describe, expect, it } from 'vitest';
import { READ_ONLY, SELECT_FULL, cteNames, cteQuery, normalizeSelection, scanSql } from './sqlParts';
import { runPart } from './sqlcore';

const names = (sql) => cteNames(sql)?.ctes.map((c) => c.name) ?? null;

describe('cteNames', () => {
  it('lists the CTEs of a WITH query in order', () => {
    const sql = 'WITH a AS (SELECT 1 AS x), b AS (SELECT x FROM a)\nSELECT * FROM b;';
    expect(names(sql)).toEqual(['a', 'b']);
    const info = cteNames(sql);
    expect(info.recursive).toBe(false);
    expect(info.main).toBe('SELECT');
  });
  it('skips nested brackets inside a CTE body', () => {
    expect(names('WITH a AS (SELECT (SELECT MAX(x) FROM (SELECT 1 AS x)) AS m), b AS (SELECT COUNT(*) FROM a) SELECT * FROM b')).toEqual(['a', 'b']);
  });
  it('ignores commas and brackets inside strings and quoted identifiers', () => {
    expect(names("WITH a AS (SELECT 'x, y) AS z(' AS s, \"odd, (name\" FROM t), b AS (SELECT ')' FROM a) SELECT 1")).toEqual(['a', 'b']);
    expect(names("WITH a AS (SELECT 'it''s, (' AS s) SELECT * FROM a")).toEqual(['a']);
  });
  it('ignores -- and /* */ comments, before WITH and between CTEs', () => {
    const sql = '-- totals per city\n/* step 1 */ WITH a AS ( -- a ) comment, with a comma\n SELECT 1 /* ) , */ ),\n /* next */ b AS (SELECT 2) SELECT * FROM b';
    expect(names(sql)).toEqual(['a', 'b']);
  });
  it('keeps RECURSIVE', () => {
    const sql = 'WITH RECURSIVE n(k) AS (SELECT 1 UNION ALL SELECT k + 1 FROM n WHERE k < 3) SELECT k FROM n';
    const info = cteNames(sql);
    expect(info.recursive).toBe(true);
    expect(names(sql)).toEqual(['n']);
    expect(cteQuery(sql, info, 0)).toBe('WITH RECURSIVE n(k) AS (SELECT 1 UNION ALL SELECT k + 1 FROM n WHERE k < 3)\nSELECT * FROM n');
  });
  it('reads column lists like name(a, b) and quoted names', () => {
    expect(names('WITH t(a, b) AS (SELECT 1, 2), "my cte"(c) AS (SELECT a FROM t) SELECT * FROM "my cte"')).toEqual(['t', 'my cte']);
    expect(names('with [x y] as materialized (select 1), z as not materialized (select 2) select 1')).toEqual(['x y', 'z']);
  });
  it('builds WITH <the CTEs up to the one picked> SELECT * FROM <name>', () => {
    const sql = 'WITH a AS (SELECT 1 AS x), b AS (SELECT x + 1 AS y FROM a), c AS (SELECT y FROM b) SELECT * FROM c';
    const info = cteNames(sql);
    expect(cteQuery(sql, info, 0)).toBe('WITH a AS (SELECT 1 AS x)\nSELECT * FROM a');
    expect(cteQuery(sql, info, 1)).toBe('WITH a AS (SELECT 1 AS x), b AS (SELECT x + 1 AS y FROM a)\nSELECT * FROM b');
    expect(cteQuery(sql, info, 9)).toBe('');
  });
  it('returns null when it cannot read the query safely', () => {
    for (const bad of [
      'SELECT 1', '', 'WITH', 'WITH a AS SELECT 1', 'WITH a AS (SELECT 1', 'WITH a AS (SELECT 1))', 'WITH a AS (SELECT \'open) SELECT 1',
      'WITH a AS (SELECT 1 /* open) SELECT 1', 'WITH a AS (SELECT 1),', 'WITH a AS (SELECT 1), SELECT 1', 'WITH a (SELECT 1) SELECT 1',
      'WITH a AS () SELECT 1', 'WITH a AS (SELECT 1), a AS (SELECT 2) SELECT 1', 'WITH a AS (SELECT 1)', 'WITH (x) AS (SELECT 1) SELECT 1',
    ]) expect(cteNames(bad), bad).toBeNull();
  });
});

describe('scanSql', () => {
  it('returns null for an unclosed bracket, string, quoted name or block comment', () => {
    for (const bad of ['SELECT (1', 'SELECT 1)', "SELECT 'x", 'SELECT "x', 'SELECT [x', 'SELECT `x', 'SELECT 1 /* x']) expect(scanSql(bad), bad).toBeNull();
    expect(scanSql('SELECT 1 -- open line comment').map((x) => x.t)).toEqual(['word', 'ws', 'word', 'ws', 'comment']);
  });
});

describe('normalizeSelection', () => {
  it('drops one trailing semicolon and the comments and spaces at the ends', () => {
    expect(normalizeSelection('  SELECT name FROM customers;  ')).toEqual({ sql: 'SELECT name FROM customers' });
    expect(normalizeSelection('-- names\nSELECT 1; -- done\n')).toEqual({ sql: 'SELECT 1' });
    expect(normalizeSelection('SELECT 1;;')).toEqual({ error: SELECT_FULL });
  });
  it('drops the brackets around a selected subquery', () => {
    expect(normalizeSelection('(SELECT MAX(price) FROM orders)')).toEqual({ sql: 'SELECT MAX(price) FROM orders' });
    expect(normalizeSelection('( (SELECT 1) )')).toEqual({ sql: 'SELECT 1' });
    expect(normalizeSelection('(SELECT 1) + (SELECT 2)')).toEqual({ error: SELECT_FULL });
  });
  it('a fragment or an unclosed bracket gives the friendly message', () => {
    for (const bad of ['WHERE x > 1', 'FROM orders o JOIN customers c ON c.id = o.customer_id', 'SELECT (1', "SELECT 'x", 'a, b', '   ', '-- only a comment', 'SELECT 1; SELECT 2']) {
      expect(normalizeSelection(bad), bad).toEqual({ error: SELECT_FULL });
    }
  });
  it('allows only a read-only SELECT or WITH ... SELECT', () => {
    expect(normalizeSelection('WITH a AS (SELECT 1) SELECT * FROM a;')).toEqual({ sql: 'WITH a AS (SELECT 1) SELECT * FROM a' });
    for (const bad of ['DELETE FROM orders', 'UPDATE t SET a = 1', 'INSERT INTO t VALUES (1)', 'DROP TABLE t', 'PRAGMA query_only = OFF', 'ATTACH DATABASE \'x\' AS y', 'WITH a AS (SELECT 1) DELETE FROM t']) {
      expect(normalizeSelection(bad), bad).toEqual({ error: READ_ONLY });
    }
  });
});

describe('runPart on sql.js', () => {
  const require = createRequire(import.meta.url);
  let SQL;
  beforeAll(async () => {
    const init = require('sql.js/dist/sql-wasm.js');
    SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
  });
  const setup = "CREATE TABLE t (id INTEGER, city TEXT); INSERT INTO t VALUES (1, 'Pune'), (2, 'Goa');";
  const run = (sql, opts) => { const db = new SQL.Database(); try { return runPart(db, setup, sql, opts); } finally { db.close(); } };

  it('runs one SELECT on the rows', () => {
    expect(run('SELECT city FROM t ORDER BY id')).toEqual({ columns: ['city'], rows: [['Pune'], ['Goa']] });
  });
  it('a syntax error in a selection gives the friendly message; other errors stay', () => {
    expect(run('SELECT city FROM t WHERE')).toEqual({ error: SELECT_FULL });
    expect(run('SELECT nope FROM t').error).toContain('no such column: nope');
    expect(run('SELECT * FROM a', { ctes: ['a'] }).error).toBe('a is a CTE of your query: pick it in Run a CTE to see its rows.');
  });
  it('never changes the tables, even if a write slips through', () => {
    expect(run('DELETE FROM t').error).toMatch(/readonly|read-only|query_only/i);
  });
});
