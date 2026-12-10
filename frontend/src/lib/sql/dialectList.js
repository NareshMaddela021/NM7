// SQL practice's databases (a tiny file of its own, so Courses' Try it can show the same picker without the rest of
// lib/sql/dialects.js).
export const DIALECTS = [
  { id: 'sqlite', label: 'SQLite', lang: 'sql', file: 'query.sql', mode: 'sql', note: 'Close to MySQL for most everyday queries' },
  { id: 'postgres', label: 'PostgreSQL', lang: 'postgres', file: 'query.sql', mode: 'sql' },
  { id: 'pandas', label: 'Pandas', lang: 'pandas', file: 'solution.py', mode: 'python' },
  { id: 'mysql', label: 'MySQL', soon: true },
  { id: 'mssql', label: 'MS SQL Server', soon: true },
  { id: 'oracle', label: 'Oracle', soon: true },
];
