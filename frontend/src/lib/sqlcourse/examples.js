// SQL course (Plan SQLP): the 3 examples of a course coding question, made from real rows of the lesson's database.
// Test and script code only: no page imports it (the app shows the finished input and output text of the files).
//
// In a finished lesson (content/sqlcourse/questions/<lesson>.json with "finished": true) each example names the sample
// rows it shows, by primary key, for every table the question uses:
//   { "rows": { "students": [1, 3], "departments": ["CSE", "ECE"] }, "why": "...", "input": "...", "output": "..." }
// input and output are not typed by hand: the question's solution runs on a copy of the database that holds only those
// rows (every other row of every table is deleted), and
//   input  = each table with its shown rows in id order (as Show tables lists them), as a small text table (the primary key and the columns the solution
//            names; "columns": { "students": [...] } on the example picks other columns);
//   output = the result's column names, then its rows, in the order the solution returns them ("(no rows)" when empty).
// frontend/scripts/sqlcourse-examples.mjs writes them; content.test.js fails when a file is out of step.
import { runAll } from '../sql/sqlcore.js';
import { cellText, realColumns } from '../lessons/engine.js';

const SEP = ' | ';

/** The primary key column of a table in a database meta. */
export function pkOf(meta, table) {
  const t = meta.tables.find((x) => x.name === table);
  if (!t) throw new Error(`${meta.id} has no table ${table}`);
  return t.columns.find((c) => c.pk)?.name || t.columns[0].name;
}

/** One cell as the examples show it: NULL for no value, text as it is, numbers by the course's rule (lib/lessons/engine.js: a whole
 *  number in a REAL column as 9.0). real: whether its column is REAL. */
export { cellText };

const lit = (v) => (typeof v === 'number' ? String(v) : `'${String(v).replace(/'/g, "''")}'`);
const words = (sql) => new Set((String(sql).toLowerCase().match(/[a-z_][a-z0-9_]*/g) || []));
/** Whether the solution selects every column of `table` (SELECT * FROM table, or t.* with table in the FROM): a * on
 *  another table (a new table, a view or a WITH step) does not show all of this one. */
const selectsAll = (sql, table) => {
  const text = String(sql).replace(/count\s*\(\s*\*\s*\)/gi, '');
  const star = /(?:^|[\s,(.])\*\s*(?:,[^;]*?)?\bfrom\s+([a-z_]\w*)/gim;
  for (let m = star.exec(text); m; m = star.exec(text)) if (m[1].toLowerCase() === String(table).toLowerCase()) return true;
  return false;
};

/** The columns of `table` an example shows: its own `columns` pick, else the primary key and every column the
 *  solution names (all of them when the solution selects * from this table), in the table's order. */
export function shownColumns(meta, table, solution, pick) {
  const t = meta.tables.find((x) => x.name === table);
  if (!t) throw new Error(`${meta.id} has no table ${table}`);
  if (Array.isArray(pick) && pick.length) return t.columns.map((c) => c.name).filter((c) => pick.includes(c));
  if (selectsAll(solution, table)) return t.columns.map((c) => c.name);
  const used = words(solution);
  return t.columns.filter((c) => c.pk || used.has(c.name.toLowerCase())).map((c) => c.name);
}

/** SQL that turns the full sample database into one holding only the example's rows (run after the database's own
 *  .sql). A table the example does not name is left empty. */
export function keepOnly(meta, rows) {
  return meta.tables.map((t) => {
    const ids = rows?.[t.name];
    if (!Array.isArray(ids)) return `DELETE FROM ${t.name};`;
    const pk = pkOf(meta, t.name);
    return ids.length ? `DELETE FROM ${t.name} WHERE ${pk} NOT IN (${ids.map(lit).join(', ')});` : `DELETE FROM ${t.name};`;
  }).join('\n');
}

/** A result ({ columns, rows }) as text: the column names, then one line per row. */
export function tableText(columns, rows) {
  const real = realColumns(columns, rows);
  return [columns.join(SEP), ...(rows.length ? rows.map((r) => r.map((v, j) => cellText(v, real[j])).join(SEP)) : ['(no rows)'])].join('\n');
}

/** Runs `sql` on a fresh in-memory database built by `setup`. SQL is sql.js's init result. */
function runOn(SQL, setup, sql) {
  const db = new SQL.Database();
  try { return runAll(db, setup, sql); } finally { db.close(); }
}

/** { input, output } for one example of question q (needs ex.rows), or { error }. dbSql: the database's .sql text. */
export function makeExample(SQL, dbSql, meta, q, ex) {
  const setup = `${dbSql}\n${keepOnly(meta, ex.rows)}`;
  const parts = [];
  for (const table of Object.keys(ex.rows || {})) {
    const cols = shownColumns(meta, table, q.solution, ex.columns?.[table]);
    const r = runOn(SQL, setup, `SELECT ${cols.join(', ')} FROM ${table} ORDER BY rowid;`);
    if (r.error) return { error: `${table}: ${r.error}` };
    parts.push(`${table}\n${tableText(r.columns, r.rows)}`);
  }
  const res = runOn(SQL, setup, q.solution);
  if (res.error) return { error: `the solution on the example rows: ${res.error}` };
  return { input: parts.join('\n\n'), output: tableText(res.columns, res.rows) };
}
