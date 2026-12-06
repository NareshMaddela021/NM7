// The SQL Practice Pandas engine (a web worker, thrown away after one job): the tables are built with sql.js from the
// same rows as SQLite, then Pyodide (CPython in WebAssembly, served from nm7.si) loads pandas and runs the person's
// solve(...) and the model answer on them (pandas_harness.py, the same code the content builder uses).
// In:  { mode: 'check', setups, answer, user, names, base } -> { type: 'ready' } once Python and pandas are loaded, then
//      { type: 'result', runs: [{ expected, got }] } (each { columns, rows, indexed } | { error })
import initSqlJs from 'sql.js/dist/sql-wasm.js';
import wasmUrl from 'sql.js/dist/sql-wasm.wasm?url';
import { lockdown } from '../playground/lockdown';
import HARNESS from './pandas_harness.py?raw';

const post = self.postMessage.bind(self);
const MAX_ROWS = 500;
const cap = (r) => (r.error ? r : { ...r, rows: r.rows.slice(0, MAX_ROWS), total: r.rows.length });

/** The named tables after one setup: { name: { columns, types, rows } }. */
function tablesOf(SQL, setup, names) {
  const db = new SQL.Database();
  try {
    db.exec(setup);
    const out = {};
    for (const n of names) {
      const info = db.exec(`SELECT name, type FROM pragma_table_info('${String(n).replace(/'/g, "''")}')`)[0]?.values || [];
      const rows = db.exec(`SELECT * FROM "${String(n).replace(/"/g, '""')}"`)[0]?.values || [];
      out[n] = { columns: info.map((i) => i[0]), types: info.map((i) => i[1]), rows };
    }
    return out;
  } finally { db.close(); }
}

self.onmessage = async (ev) => {
  self.onmessage = null;
  const job = ev.data || {};
  const base = new URL(String(job.base || ''), self.location.href).href;
  let check; let runs;
  try {
    const SQL = await initSqlJs({ locateFile: () => wasmUrl });
    runs = (job.setups || []).map((setup) => ({ tables: tablesOf(SQL, setup, job.names || []) }));
    const { loadPyodide } = await import(/* @vite-ignore */ `${base}pyodide.mjs`);
    const py = await loadPyodide({ indexURL: base, lockFileURL: `${base}pyodide-lock.json`, packageBaseUrl: base, cdnUrl: base });
    await py.loadPackage('pandas');
    py.runPython(HARNESS);
    check = py.globals.get('_nm7_check');
  } catch (e) {
    post({ type: 'error', text: `Pandas could not start: ${e?.message || e}` });
    return;
  }
  lockdown(self);
  post({ type: 'ready' });
  try {
    const out = JSON.parse(String(check(JSON.stringify({ runs, names: job.names || [], answer: job.answer, user: job.user }))));
    post({ type: 'result', runs: out.map((r) => ({ expected: cap(r.expected), got: cap(r.got) })) });
  } catch (e) {
    post({ type: 'error', text: String(e?.message || e) });
  }
};
