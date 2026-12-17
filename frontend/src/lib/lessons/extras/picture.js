// nm7 Courses, PR L6-SQL: a picture in a topic intro ("See it") or a lesson intro card, as data drawn by the SQL scene
// engine (lib/lessons/engine.js, the same tables, lines and marks as Step through), never an image file. A picture:
//   { "tables": [{ name, columns: [[name, type]], rows }],   small tables in the lesson file's format
//     "show": ["students", "marks"],                          which tables are drawn, in order (default: all)
//     "sql": "SELECT ...",                                    the query shown (optional)
//     "result": { "columns": [...], "rows": [[...]] },        the result table (optional; needs sql: the tests run
//                                                             the sql in sql.js and the rows must be the same)
//     "ordered": false,                                       compare the result in row order
//     "links": [[["students", 0], ["marks", 1]]],             lines between matching rows
//     "marks": [{ "table": "students", "rows": [0], "as": "match" }],   engine marks (match, miss, lit, dim ...)
//     "caption": "One line under the picture." }
// pictureState() turns it into engine actions and plays them to their end, so the page shows the end state at once.
import { applyAll, initialState } from '../engine';

/** The engine actions for a picture (show the tables, type the query, the result, then marks and lines, which may
 *  point at the result's rows too). */
export function pictureActions(pic) {
  const names = pic.show || (pic.tables || []).map((t) => t.name);
  return [
    ...names.map((table) => ({ type: 'show', table })),
    ...(pic.sql ? [{ type: 'type', sql: pic.sql }] : []),
    ...(pic.result ? [{ type: 'result', columns: pic.result.columns, rows: pic.result.rows }] : []),
    ...(pic.marks || []).map((m) => ({ type: 'mark', table: m.table, rows: m.rows, as: m.as })),
    ...(pic.links || []).map(([from, to]) => ({ type: 'link', from, to })),
  ];
}

/** The scene state the picture shows (throws on an unknown table, row or column, like a lesson step). */
export const pictureState = (pic) => applyAll(initialState({ tables: pic.tables || [] }), pictureActions(pic));
