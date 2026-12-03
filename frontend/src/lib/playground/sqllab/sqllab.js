// The SQL lab (/playground/sql): the schema explorer, EXPLAIN and the example queries. It runs in the playground's
// existing SQL engines (engine-sql.js: SQLite, engine-pg.js: PostgreSQL, a fresh sample database each run). The
// schema is read in the same run, after the visitor's SQL, so tables they create show up too: a last query whose
// first column is SCHEMA_MARK, taken off the results here.

export const SCHEMA_MARK = 'nm7_schema_table';
export const SCHEMA_SQL = {
  sqlite: `SELECT m.name AS ${SCHEMA_MARK}, p.name AS column_name, p.type AS data_type, p.pk AS pk FROM sqlite_master m JOIN pragma_table_info(m.name) p WHERE m.type = 'table' AND m.name NOT LIKE 'sqlite_%' ORDER BY m.name, p.cid;`,
  postgres: `SELECT c.table_name AS ${SCHEMA_MARK}, c.column_name, c.data_type, CASE WHEN k.column_name IS NULL THEN 0 ELSE 1 END AS pk FROM information_schema.columns c LEFT JOIN (SELECT ku.table_name, ku.column_name FROM information_schema.table_constraints tc JOIN information_schema.key_column_usage ku ON ku.constraint_name = tc.constraint_name AND ku.table_schema = tc.table_schema WHERE tc.constraint_type = 'PRIMARY KEY' AND tc.table_schema = 'public') k ON k.table_name = c.table_name AND k.column_name = c.column_name WHERE c.table_schema = 'public' ORDER BY c.table_name, c.ordinal_position;`,
};

/** The SQL split into statements (semicolons inside quotes, "identifiers", -- and /* comments *\/ don't count). */
export function statements(sql) {
  const out = [];
  let cur = '';
  let i = 0;
  const s = String(sql || '');
  while (i < s.length) {
    const c = s[i];
    const two = s.slice(i, i + 2);
    if (two === '--') { const e = s.indexOf('\n', i); const end = e < 0 ? s.length : e; cur += s.slice(i, end); i = end; continue; }
    if (two === '/*') { const e = s.indexOf('*/', i + 2); const end = e < 0 ? s.length : e + 2; cur += s.slice(i, end); i = end; continue; }
    if (c === "'" || c === '"') {
      let j = i + 1;
      while (j < s.length) { if (s[j] === c) { if (s[j + 1] === c) { j += 2; continue; } break; } j += 1; }
      cur += s.slice(i, j + 1); i = j + 1; continue;
    }
    if (c === ';') { if (bare(cur)) out.push(cur.trim()); cur = ''; i += 1; continue; }
    cur += c; i += 1;
  }
  if (bare(cur)) out.push(cur.trim());
  return out;
}
/** The statement without its comments ('' if there is only comments). */
function bare(st) { return st.replace(/--[^\n]*/g, '').replace(/\/\*[\s\S]*?\*\//g, '').trim(); }

/** The SQL to run for "Explain": the statements before the last one as they are (so tables made earlier exist),
 * then the last one explained. PostgreSQL: EXPLAIN, or EXPLAIN ANALYZE (it really runs the query); SQLite: EXPLAIN
 * QUERY PLAN. '' when there is nothing to explain. */
export function explainSql(engine, sql, analyze = false) {
  const st = statements(sql);
  if (!st.length) return '';
  const last = bare(st[st.length - 1]);
  if (/^explain\b/i.test(last)) return st.join(';\n');
  const head = engine === 'postgres' ? (analyze ? 'EXPLAIN ANALYZE' : 'EXPLAIN') : 'EXPLAIN QUERY PLAN';
  return [...st.slice(0, -1), `${head} ${last}`].join(';\n');
}

/** The run's tables: the visitor's results, and the schema [{ name, columns: [{ name, type, pk }] }]. */
export function splitSchema(items) {
  const results = [];
  let schema = null;
  for (const it of items) {
    if (it.kind === 'table' && it.columns[0] === SCHEMA_MARK) {
      const by = new Map();
      for (const [table, name, type, pk] of it.rows) {
        if (!by.has(table)) by.set(table, []);
        by.get(table).push({ name: String(name), type: String(type || '').toLowerCase(), pk: Number(pk) > 0 });
      }
      schema = [...by].map(([name, columns]) => ({ name: String(name), columns }));
    } else results.push(it);
  }
  return { results, schema };
}

/** SQL for a table's first rows (the explorer's "Show rows"); names are quoted. */
export const previewSql = (table) => `SELECT * FROM "${String(table).replace(/"/g, '""')}" LIMIT 20;`;

export const EXAMPLES = [
  { key: 'join', sql: 'SELECT s.name, j.title, c.name AS company, a.status\nFROM applications a\nJOIN students s ON s.id = a.student_id\nJOIN jobs j ON j.id = a.job_id\nJOIN companies c ON c.id = j.company_id\nORDER BY a.applied_on DESC;' },
  { key: 'group', sql: 'SELECT city, COUNT(*) AS students, ROUND(CAST(AVG(cgpa) AS NUMERIC), 2) AS avg_cgpa\nFROM students\nGROUP BY city\nHAVING COUNT(*) >= 1\nORDER BY avg_cgpa DESC;' },
  { key: 'window', sql: 'SELECT name, city, cgpa,\n       RANK() OVER (PARTITION BY city ORDER BY cgpa DESC) AS rank_in_city\nFROM students\nORDER BY city, rank_in_city;' },
  { key: 'cte', sql: "WITH offers AS (\n  SELECT job_id, COUNT(*) AS n FROM applications WHERE status = 'offer' GROUP BY job_id\n)\nSELECT j.title, c.name AS company, COALESCE(o.n, 0) AS offers\nFROM jobs j\nJOIN companies c ON c.id = j.company_id\nLEFT JOIN offers o ON o.job_id = j.id\nORDER BY offers DESC, j.salary_lpa DESC;" },
  { key: 'index', sql: 'CREATE INDEX students_cgpa ON students (cgpa);\nSELECT name, cgpa FROM students WHERE cgpa > 8;' },
];
