// SQL course: the result under each cheat sheet query. Test and script code only: no page imports it (the cheat sheet
// shows the result saved in the extras file, content/courses/sql/extras/<lesson>.json, cheatSheet.syntax[k].result).
//
// The syntax entries of a lesson's cheat sheet run in order on one fresh copy of the lesson's database
// (content/sqlcourse/db/lessons.json), as a student would type them one after another: a CREATE INDEX or CREATE VIEW
// changes what the next entry sees. An entry that gives a table (a SELECT, WITH, EXPLAIN QUERY PLAN, a PRAGMA that
// lists rows) gets
//   result = { columns, rows: its first CHEAT_ROWS rows, in the order SQLite returns them, total: how many rows in all }
// An entry that gives no table (INSERT, CREATE TABLE, a fragment such as a CASE expression) has no result, and nor
// does one with a ? for a value an app would send (it has no value here, so its rows would mean nothing).
// frontend/scripts/sqlcourse-cheats.mjs writes them; content.test.js fails when a file is out of step.
import { runAll } from '../sql/sqlcore.js';

/** At most this many rows of a result are kept (the cheat sheet shows them in a box that scrolls; the course
 *  databases' tables have 30 rows at most, so today every result is whole). */
export const CHEAT_ROWS = 30;

/** Whether the SQL has a ? parameter (outside quoted text and comments). */
export const hasParam = (sql) => /\?/.test(String(sql).replace(/--[^\n]*/g, '').replace(/'(?:[^']|'')*'/g, "''"));

/** The result of each syntax entry ({ columns, rows, total } or null), in order. SQL: sql.js's init result; dbSql: the
 *  lesson database's .sql text. */
export function cheatResults(SQL, dbSql, syntax) {
  const db = new SQL.Database();
  try {
    db.exec(dbSql);
    return (syntax || []).map((s) => {
      const r = runAll(db, '', s.code);
      if (r.error || !r.columns?.length || hasParam(s.code)) return null;
      return { columns: r.columns, rows: r.rows.slice(0, CHEAT_ROWS), total: r.rows.length };
    });
  } finally { db.close(); }
}
