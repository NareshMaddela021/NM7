// PostgreSQL practice runs (pgcore.js) in node with PGlite: results, rollback between runs, friendly errors, the
// transaction guard, and the PostgreSQL schema the datasets get.
import { PGlite, types } from '@electric-sql/pglite';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { PG_TIMESTAMPS, pgFriendlyError, pgParsers, pgRunAll, pgSchema } from './pgcore';

let db;
const opts = () => ({ parsers: pgParsers(types), tables: ['t'] });
const SETUP = 'CREATE TABLE t (id INTEGER, name TEXT, price NUMERIC, joined_on DATE, paid_at TIMESTAMP, ok BOOLEAN);\n'
  + "INSERT INTO t VALUES (1, 'a', 10.50, '2024-01-02', '2024-01-02 10:00:00', true), (2, 'b', NULL, NULL, NULL, false);";
beforeAll(async () => { db = await PGlite.create(); }, 60_000);
afterAll(async () => { await db?.close(); });

describe('pgRunAll', () => {
  it('returns columns and rows, with dates, numbers and booleans like SQLite', async () => {
    const r = await pgRunAll(db, SETUP, 'SELECT id, price, joined_on, paid_at, ok FROM t ORDER BY id;', '', opts());
    expect(r.columns).toEqual(['id', 'price', 'joined_on', 'paid_at', 'ok']);
    expect(r.rows).toEqual([[1, '10.50', '2024-01-02', '2024-01-02 10:00:00', 1], [2, null, null, null, 0]]);
  });

  it('rolls back every run, so the next run starts fresh', async () => {
    await pgRunAll(db, SETUP, "DELETE FROM t; SELECT 1 AS x;", '', opts());
    const r = await pgRunAll(db, SETUP, 'SELECT COUNT(*) AS n FROM t;', '', opts());
    expect(r.rows).toEqual([['2']]);
  });

  it('uses the after query for statement problems', async () => {
    const r = await pgRunAll(db, SETUP, "UPDATE t SET name = 'z' WHERE id = 1;", 'SELECT name FROM t ORDER BY id;', opts());
    expect(r.rows).toEqual([['z'], ['b']]);
  });

  it('gives the line of an error and the tables to pick from', async () => {
    const bad = await pgRunAll(db, SETUP, 'SELECT id\nFROM nope;', '', opts());
    expect(bad.error).toMatch(/^Line 2: relation "nope" does not exist\. Tables here: t/);
    const col = await pgRunAll(db, SETUP, 'SELECT nme FROM t;', '', opts());
    expect(col.error).toMatch(/^Line 1: column "nme" does not exist\. Check the spelling/);
  });

  it('asks for a SELECT when nothing comes back', async () => {
    expect((await pgRunAll(db, SETUP, "UPDATE t SET name = 'q';", '', opts())).error).toMatch(/End with a SELECT/);
  });

  it('refuses transaction statements but allows CASE ... END', async () => {
    for (const sql of ['BEGIN; SELECT 1;', 'SELECT 1; COMMIT;', 'rollback', 'START TRANSACTION; SELECT 1;', 'SELECT 1;\nEND;']) {
      expect((await pgRunAll(db, SETUP, sql, '', opts())).error, sql).toMatch(/No BEGIN, COMMIT or ROLLBACK/);
    }
    const r = await pgRunAll(db, SETUP, "SELECT CASE WHEN ok THEN 'y' ELSE 'n'\nEND AS v FROM t ORDER BY id;", '', opts());
    expect(r.rows).toEqual([['y'], ['n']]);
  });

  it('reports a dataset that does not load', async () => {
    expect((await pgRunAll(db, 'CREATE TABLE x (', 'SELECT 1;', '', opts())).error).toMatch(/practice tables did not load/);
  });
});

describe('pgSchema and pgFriendlyError', () => {
  it('gives dates, timestamps and exact numbers their PostgreSQL types', () => {
    const s = pgSchema('CREATE TABLE a (id INTEGER, cgpa REAL, joined_on TEXT, sale_date TEXT, paid_at TEXT, login_time TEXT, added_on TEXT, name TEXT);');
    expect(s).toBe('CREATE TABLE a (id INTEGER, cgpa NUMERIC, joined_on DATE, sale_date DATE, paid_at TIMESTAMP, login_time TIMESTAMP, added_on TIMESTAMP, name TEXT);');
    expect(PG_TIMESTAMPS).toContain('added_on');
  });

  it('works without a position', () => {
    expect(pgFriendlyError('x', new Error('error: boom'))).toBe('boom');
  });
});
