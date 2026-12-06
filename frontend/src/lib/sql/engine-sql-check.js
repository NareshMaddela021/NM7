// The SQL Practice engine (a web worker, thrown away after one job): sql.js, SQLite compiled to WebAssembly, served
// from nm7.si like the playground's SQLite. Each run is a fresh in-memory database.
// In:  { mode: 'preview', setup, tables }        -> { type: 'preview', tables: [{ name, columns, types, rows }] }
//      { mode: 'check', setups, answer, user, after } -> { type: 'ready' }, then
//                                                    { type: 'result', runs: [{ expected, got }] } (each { columns, rows } | { error })
import initSqlJs from 'sql.js/dist/sql-wasm.js';
import wasmUrl from 'sql.js/dist/sql-wasm.wasm?url';
import { lockdown } from '../playground/lockdown';
import { runAll } from './sqlcore';

const post = self.postMessage.bind(self);
const MAX_ROWS = 500;
const cap = (r) => (r.error ? r : { columns: r.columns, rows: r.rows.slice(0, MAX_ROWS), total: r.rows.length });

self.onmessage = async (ev) => {
  self.onmessage = null;
  const job = ev.data || {};
  let SQL;
  try {
    SQL = await initSqlJs({ locateFile: () => wasmUrl });
  } catch (e) {
    post({ type: 'error', text: `SQLite could not start: ${e?.message || e}` });
    return;
  }
  lockdown(self);
  post({ type: 'ready' });
  try {
    if (job.mode === 'preview') {
      const db = new SQL.Database();
      db.exec(job.setup);
      const tables = (job.tables || []).map((name) => {
        const types = db.exec(`SELECT name, type FROM pragma_table_info('${String(name).replace(/'/g, "''")}')`)[0]?.values || [];
        const r = runAll(new SQL.Database(), job.setup, `SELECT * FROM "${String(name).replace(/"/g, '""')}"`);
        return { name, columns: types.map((t) => t[0]), types: types.map((t) => t[1]), rows: r.rows || [] };
      });
      db.close();
      post({ type: 'preview', tables });
      return;
    }
    const runs = (job.setups || []).map((setup) => {
      const a = new SQL.Database(); const b = new SQL.Database();
      try { return { expected: cap(runAll(a, setup, job.answer, job.after)), got: cap(runAll(b, setup, job.user, job.after)) }; } finally { a.close(); b.close(); }
    });
    post({ type: 'result', runs });
  } catch (e) {
    post({ type: 'error', text: String(e?.message || e) });
  }
};
