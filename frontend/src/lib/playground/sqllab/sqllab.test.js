import { describe, expect, it } from 'vitest';
import initSqlJs from 'sql.js/dist/sql-wasm.js';
import { PGlite } from '@electric-sql/pglite';
import { EXAMPLES, SCHEMA_MARK, SCHEMA_SQL, explainSql, previewSql, splitSchema, statements } from './sqllab';
import { SAMPLE_POSTGRES, SAMPLE_SQLITE } from '../samples';

const table = (columns, rows) => ({ kind: 'table', columns, rows, total: rows.length });

describe('statements and EXPLAIN', () => {
  it('splits on semicolons outside quotes and comments', () => {
    expect(statements("SELECT 'a;b'; -- x;y\nSELECT \"c;d\" /* ; */ FROM t;\n-- only a comment;")).toEqual(["SELECT 'a;b'", '-- x;y\nSELECT "c;d" /* ; */ FROM t']);
    expect(statements("SELECT 'it''s; fine'")).toEqual(["SELECT 'it''s; fine'"]);
    expect(statements('  ;; ')).toEqual([]);
  });
  it('explains the last statement, after running the ones before it', () => {
    expect(explainSql('postgres', 'CREATE INDEX i ON t (a);\nSELECT * FROM t WHERE a > 1;')).toBe('CREATE INDEX i ON t (a);\nEXPLAIN SELECT * FROM t WHERE a > 1');
    expect(explainSql('postgres', 'SELECT 1', true)).toBe('EXPLAIN ANALYZE SELECT 1');
    expect(explainSql('sqlite', '-- top\nSELECT 1')).toBe('EXPLAIN QUERY PLAN SELECT 1');
    expect(explainSql('postgres', 'EXPLAIN SELECT 1')).toBe('EXPLAIN SELECT 1');
    expect(explainSql('postgres', '-- nothing')).toBe('');
  });
  it('takes the schema off the results', () => {
    const r = splitSchema([table(['x'], [[1]]), { stream: 'stdout', text: 'hi' }, table([SCHEMA_MARK, 'column_name', 'data_type', 'pk'], [['t', 'id', 'INTEGER', 1], ['t', 'name', 'TEXT', 0], ['u', 'v', 'text', 0]])]);
    expect(r.results).toHaveLength(2);
    expect(r.schema).toEqual([{ name: 't', columns: [{ name: 'id', type: 'integer', pk: true }, { name: 'name', type: 'text', pk: false }] }, { name: 'u', columns: [{ name: 'v', type: 'text', pk: false }] }]);
    expect(previewSql('we"ird')).toBe('SELECT * FROM "we""ird" LIMIT 20;');
  });
});

describe('on the real engines (the same ones the browser runs)', () => {
  it('SQLite: the schema query, every example and EXPLAIN QUERY PLAN work on the sample tables', async () => {
    const SQL = await initSqlJs();
    const db = new SQL.Database();
    db.run(SAMPLE_SQLITE);
    const [schema] = db.exec(SCHEMA_SQL.sqlite);
    expect(schema.columns[0]).toBe(SCHEMA_MARK);
    expect([...new Set(schema.values.map((r) => r[0]))]).toEqual(['applications', 'companies', 'jobs', 'students']);
    expect(schema.values.find((r) => r[0] === 'students' && r[1] === 'id')[3]).toBe(1);
    for (const ex of EXAMPLES) {
      const fresh = new SQL.Database();
      fresh.run(SAMPLE_SQLITE);
      expect(() => fresh.exec(ex.sql), ex.key).not.toThrow();
      const other = new SQL.Database();
      other.run(SAMPLE_SQLITE);
      expect(other.exec(explainSql('sqlite', ex.sql)).at(-1).columns, ex.key).toContain('detail');
    }
  });
  it('PostgreSQL (PGlite): the schema query, every example, EXPLAIN and EXPLAIN ANALYZE', async () => {
    const db = await PGlite.create();
    await db.exec(SAMPLE_POSTGRES);
    const [schema] = await db.exec(SCHEMA_SQL.postgres);
    expect(schema.fields[0].name).toBe(SCHEMA_MARK);
    expect(schema.rows.find((r) => r[SCHEMA_MARK] === 'jobs' && r.column_name === 'id').pk).toBe(1);
    for (const ex of EXAMPLES) {
      await db.exec('DROP INDEX IF EXISTS students_cgpa');
      const plan = await db.exec(explainSql('postgres', ex.sql));
      expect(plan.at(-1).fields[0].name, ex.key).toBe('QUERY PLAN');
    }
    const an = await db.exec(explainSql('postgres', 'SELECT count(*) FROM students', true));
    expect(an.at(-1).rows.map((r) => r['QUERY PLAN']).join('\n')).toMatch(/actual time/);
    await db.close();
  }, 60_000);
});
