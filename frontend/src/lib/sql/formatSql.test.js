// The SQL Practice Format button: keywords in capitals, a new line per clause, indented subqueries; strings, quoted
// names and comments never change.
import { describe, expect, it } from 'vitest';
import { formatSql, isBlankSql, tokenizeSql } from './formatSql';

const kept = (sql) => tokenizeSql(sql).filter((t) => ['str', 'qid', 'line', 'block'].includes(t.t)).map((t) => t.v);

describe('formatSql', () => {
  it('puts each major clause on its own line with keywords in capitals', () => {
    expect(formatSql("select name, city from customers where city = 'Pune' and amount between 1 and 2 group by city having count(*) > 1 order by name limit 5;"))
      .toBe("SELECT name, city\nFROM customers\nWHERE city = 'Pune' AND amount BETWEEN 1 AND 2\nGROUP BY city\nHAVING count(*) > 1\nORDER BY name\nLIMIT 5;\n");
  });
  it('starts every kind of JOIN and UNION on a new line, ON stays with its JOIN', () => {
    expect(formatSql('select * from a left outer join b on a.id=b.id inner join c using (id) cross join d join e on 1=1 union all select * from f'))
      .toBe('SELECT *\nFROM a\nLEFT OUTER JOIN b ON a.id=b.id\nINNER JOIN c USING (id)\nCROSS JOIN d\nJOIN e ON 1=1\nUNION ALL\nSELECT *\nFROM f\n');
  });
  it('indents CTE bodies and subqueries; other brackets stay on one line', () => {
    expect(formatSql('with a as (select id from t), b as (select * from a) select * from b where id in (select id from u) and x in (1,2)'))
      .toBe('WITH a AS (\n  SELECT id\n  FROM t\n),\nb AS (\n  SELECT *\n  FROM a\n)\nSELECT *\nFROM b\nWHERE id IN (\n  SELECT id\n  FROM u\n) AND x IN (1, 2)\n');
    expect(formatSql('select rank() over (partition by a order by b desc) as r, extract(year from d) from t'))
      .toBe('SELECT rank() OVER (PARTITION BY a ORDER BY b DESC) AS r, extract(year FROM d)\nFROM t\n');
  });
  it('never changes string literals, quoted identifiers or comments', () => {
    const src = "select 'from  where', \"Order Id\", `x y`, [a b], $$ select  1 $$, E'it\\'s', 'it''s' -- select from here\nfrom t /* group  by */ where a = 'b'";
    const out = formatSql(src);
    expect(kept(out)).toEqual(kept(src));
    expect(out).toContain("'from  where'");
    expect(out).toContain('"Order Id"');
    expect(out).toContain('-- select from here\nFROM t');
    expect(out).toContain('/* group  by */');
    expect(out).toContain("'it''s'");
  });
  it('keeps statements apart and handles UPDATE, DELETE, INSERT and IS DISTINCT FROM', () => {
    expect(formatSql("update t set a = 1 where b = 2; delete from t where a is distinct from b; insert into t (a,b) values (1,'x'),(2,'y');"))
      .toBe("UPDATE t\nSET a = 1\nWHERE b = 2;\n\nDELETE FROM t\nWHERE a IS DISTINCT FROM b;\n\nINSERT INTO t (a, b)\nVALUES (1, 'x'), (2, 'y');\n");
  });
  it('leaves the starter, empty text and words after a dot alone, and is the same when run twice', () => {
    expect(formatSql('-- Write your SQL here (SQLite)\n')).toBe('-- Write your SQL here (SQLite)\n');
    expect(formatSql('   \n')).toBe('');
    expect(formatSql('select t.order, x::int from t')).toBe('SELECT t.order, x::int\nFROM t\n');
    for (const s of ["select a from (select a from t where x='1') s order by 1", 'with recursive n(i) as (select 1 union all select i+1 from n where i<5) select * from n']) {
      const once = formatSql(s);
      expect(formatSql(once)).toBe(once);
    }
  });
  it('an unclosed string or comment is kept to the end', () => {
    expect(formatSql("select 'abc")).toBe("SELECT 'abc\n");
    expect(formatSql('select 1 /* not closed')).toBe('SELECT 1 /* not closed\n');
  });
});

describe('isBlankSql', () => {
  it('is true for spaces, comments and semicolons only', () => {
    for (const s of ['', '   \n\t', '-- Write your SQL here (SQLite)\n', '/* nothing */ ;', '-- a\n-- b\n;;']) expect(isBlankSql(s)).toBe(true);
  });
  it('is false once there is any SQL', () => {
    for (const s of ['SELECT 1', '-- note\nselect 1', "'x'"]) expect(isBlankSql(s)).toBe(false);
  });
});
