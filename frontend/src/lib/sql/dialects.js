// SQL Practice dialects: SQLite (the default), PostgreSQL and Pandas run in this browser; MySQL, SQL Server and
// Oracle are listed as coming soon. Every problem has a model answer in each live dialect: SQLite in the topic file,
// PostgreSQL and Pandas in content/sql/dialects/<topic>.json (built and checked by scripts/sql/build_dialects.py),
// loaded only when one of them is picked. Code is saved per dialect under its own key (lang).
import { pgSchema } from './pgcore';

export const DIALECTS = [
  { id: 'sqlite', label: 'SQLite', lang: 'sql', file: 'query.sql', mode: 'sql', note: 'Close to MySQL for most everyday queries' },
  { id: 'postgres', label: 'PostgreSQL', lang: 'postgres', file: 'query.sql', mode: 'sql' },
  { id: 'pandas', label: 'Pandas', lang: 'pandas', file: 'solution.py', mode: 'python' },
  { id: 'mysql', label: 'MySQL', soon: true },
  { id: 'mssql', label: 'MS SQL Server', soon: true },
  { id: 'oracle', label: 'Oracle', soon: true },
];
export const LIVE_DIALECTS = DIALECTS.filter((d) => !d.soon);
export const dialectById = (id) => LIVE_DIALECTS.find((d) => d.id === id) || LIVE_DIALECTS[0];

/** The starting code: SQL gets a comment naming the tables; Pandas gets solve() with one parameter per table. */
export function starterFor(dialect, p) {
  const tables = p?.tables || [];
  if (dialect === 'pandas') {
    return `import pandas as pd\n\n\ndef solve(${tables.join(', ')}):\n    # ${tables.length > 1 ? 'Each table is a DataFrame' : 'The table is a DataFrame'}. Return a DataFrame.\n    return pd.DataFrame()\n`;
  }
  const name = dialect === 'postgres' ? 'PostgreSQL' : 'SQLite';
  return `-- Write your SQL here (${name})\n-- Tables: ${tables.join(', ')}\n`;
}

/** True when the code is only the starter (or empty), so switching dialect can replace it. */
export const isStarter = (code, p) => !String(code || '').trim() || LIVE_DIALECTS.some((d) => String(code).trim() === starterFor(d.id, p).trim());

const stripSqlComments = (s) => s.replace(/--[^\n]*/g, '').replace(/\/\*[\s\S]*?\*\//g, '');
const stripPyComments = (s) => s.replace(/#[^\n]*/g, '');

/** 'sql' or 'pandas' when the code clearly looks like that kind, else null. */
export function looksLike(code) {
  const text = String(code || '');
  const py = stripPyComments(text);
  if (/^\s*def\s+solve\s*\(/m.test(py) || /^\s*import\s+pandas\b/m.test(py) || /\bpd\.\w+\(|\.(groupby|merge|sort_values|reset_index)\(/.test(py)) return 'pandas';
  const sql = stripSqlComments(text).trim();
  if (/^(select|with|insert|update|delete|create)\b/i.test(sql) && /\b(from|values|set|table)\b/i.test(sql)) return 'sql';
  return null;
}

/** The dialect the code should switch to when it looks like the other kind, else null. lastSql: the SQL dialect
 *  last used (sqlite or postgres). */
export function otherKind(dialect, code, p, lastSql = 'sqlite') {
  if (isStarter(code, p)) return null;
  const kind = looksLike(code);
  if (dialect === 'pandas' && kind === 'sql') return dialectById(lastSql).mode === 'sql' ? dialectById(lastSql).id : 'sqlite';
  if (dialect !== 'pandas' && kind === 'pandas') return 'pandas';
  return null;
}

const FILES = import.meta.glob('../../content/sql/dialects/*.json', { import: 'default' });
const cache = new Map();
/** { problemId: { postgres, pandas, pgChecks?, pandasNote? } } for a topic, or {} when it has none yet. */
export function loadDialectAnswers(topic) {
  const path = `../../content/sql/dialects/${topic}.json`;
  if (!FILES[path]) return Promise.resolve({});
  if (!cache.has(topic)) cache.set(topic, FILES[path]().catch((e) => { cache.delete(topic); throw e; }));
  return cache.get(topic);
}
export const hasDialects = (topic) => Boolean(FILES[`../../content/sql/dialects/${topic}.json`]);

/** The PostgreSQL rows of one run: the dataset's PostgreSQL schema, the rows, the check's extra rows. */
export function pgSetupOf(ds, base = 'visible', extra = '') {
  const rows = base === 'visible' ? ds.visible : ds.hidden?.[base] || '';
  return `${pgSchema(ds.schema)}\n${rows}\n${extra || ''}`;
}
/** Run = the sample rows; Submit = the sample rows and every hidden run (with PostgreSQL versions of extra rows). */
export function pgSetupsFor(p, ds, kind, pgChecks = {}) {
  const hidden = kind === 'submit' ? (p.checks || []).map((c, k) => pgSetupOf(ds, c.base, pgChecks[String(k + 1)] ?? c.extra)) : [];
  return [pgSetupOf(ds), ...hidden];
}
