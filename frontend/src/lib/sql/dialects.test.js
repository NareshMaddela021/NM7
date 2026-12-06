// SQL Practice dialects: starters, telling SQL from Pandas, the switch hint, and PostgreSQL setups.
import { describe, expect, it } from 'vitest';
import { DIALECTS, LIVE_DIALECTS, dialectById, isStarter, looksLike, otherKind, pgSetupsFor, starterFor } from './dialects';

const p = { tables: ['orders', 'customers'], checks: [{ base: 'h1', extra: "INSERT INTO orders VALUES (9);" }, { base: 'h2' }] };

describe('dialects', () => {
  it('has SQLite first and three dialects coming soon', () => {
    expect(LIVE_DIALECTS.map((d) => d.id)).toEqual(['sqlite', 'postgres', 'pandas']);
    expect(DIALECTS.filter((d) => d.soon).map((d) => d.label)).toEqual(['MySQL', 'MS SQL Server', 'Oracle']);
    expect(DIALECTS[0].note).toBe('Close to MySQL for most everyday queries');
    expect(dialectById('mysql').id).toBe('sqlite');
  });

  it('gives each dialect its starter', () => {
    expect(starterFor('sqlite', p)).toContain('-- Tables: orders, customers');
    expect(starterFor('postgres', p)).toContain('(PostgreSQL)');
    expect(starterFor('pandas', p)).toContain('def solve(orders, customers):');
    for (const d of LIVE_DIALECTS) expect(isStarter(starterFor(d.id, p), p)).toBe(true);
    expect(isStarter('SELECT 1;', p)).toBe(false);
  });

  it('tells SQL from Pandas', () => {
    expect(looksLike('SELECT * FROM orders;')).toBe('sql');
    expect(looksLike('-- note\nwith a as (select 1) select * from a')).toBe('sql');
    expect(looksLike('def solve(orders):\n    return orders')).toBe('pandas');
    expect(looksLike('x = orders.groupby("a").size()')).toBe('pandas');
    expect(looksLike('hello')).toBe(null);
  });

  it('suggests the other kind only for real code', () => {
    expect(otherKind('pandas', 'SELECT * FROM orders;', p, 'postgres')).toBe('postgres');
    expect(otherKind('pandas', 'SELECT * FROM orders;', p)).toBe('sqlite');
    expect(otherKind('sqlite', 'def solve(orders, customers):\n    return orders', p)).toBe('pandas');
    expect(otherKind('sqlite', 'SELECT 1 FROM orders', p)).toBe(null);
    expect(otherKind('pandas', starterFor('sqlite', p), p)).toBe(null);
  });

  it('builds PostgreSQL setups with PostgreSQL extra rows where given', () => {
    const ds = { schema: 'CREATE TABLE orders (id INTEGER, amount REAL, order_date TEXT);', visible: 'V;', hidden: { h1: 'H1;', h2: 'H2;' } };
    const run = pgSetupsFor(p, ds, 'run');
    expect(run).toHaveLength(1);
    expect(run[0]).toContain('amount NUMERIC, order_date DATE');
    const sub = pgSetupsFor(p, ds, 'submit', { 2: 'PG2;' });
    expect(sub).toHaveLength(3);
    expect(sub[1]).toContain('H1;\nINSERT INTO orders VALUES (9);');
    expect(sub[2]).toContain('H2;\nPG2;');
  });
});
