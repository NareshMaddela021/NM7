// The SQLite engine (a web worker): sql.js, SQLite compiled to WebAssembly (open source; its .wasm is part of the
// build, served from nm7.si). Each run: a fresh in-memory database with the sample tables (samples.js), then the
// visitor's SQL; each statement that returns rows becomes a table. lockdown() runs before the visitor's SQL.
import initSqlJs from 'sql.js/dist/sql-wasm.js';
import wasmUrl from 'sql.js/dist/sql-wasm.wasm?url';
import { lockdown } from './lockdown';
import { MAX_ROWS, SAMPLE_SQLITE } from './samples';

const post = self.postMessage.bind(self);
const cell = (v) => (v instanceof Uint8Array ? `[${v.length} bytes]` : v);

self.onmessage = async (ev) => {
  self.onmessage = null;
  const { code = '' } = ev.data || {};
  let db;
  try {
    const SQL = await initSqlJs({ locateFile: () => wasmUrl });
    db = new SQL.Database();
    db.run(SAMPLE_SQLITE);
  } catch (e) {
    post({ type: 'error', text: `SQLite could not start: ${e?.message || e}` });
    return;
  }
  lockdown(self);
  post({ type: 'ready' });
  try {
    const results = db.exec(code);
    for (const r of results) post({ type: 'table', columns: r.columns, rows: r.values.slice(0, MAX_ROWS).map((row) => row.map(cell)), total: r.values.length });
    if (!results.length) post({ type: 'out', stream: 'stdout', text: `Done. Rows changed: ${db.getRowsModified()}` });
    post({ type: 'done' });
  } catch (e) {
    post({ type: 'error', text: String(e?.message || e) });
  }
};
