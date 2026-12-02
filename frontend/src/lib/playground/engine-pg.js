// The PostgreSQL engine (a web worker): PGlite, real PostgreSQL compiled to WebAssembly (open source; its files are
// part of the build, served from nm7.si). Each run: a fresh in-memory database with the sample tables (samples.js),
// then the visitor's SQL; each statement that returns rows becomes a table (EXPLAIN works too). lockdown() runs
// after PostgreSQL has loaded and before the visitor's SQL.
import { PGlite } from '@electric-sql/pglite';
import { lockdown } from './lockdown';
import { MAX_ROWS, SAMPLE_POSTGRES } from './samples';

const post = self.postMessage.bind(self);
const cell = (v) => (v instanceof Date ? v.toISOString().slice(0, v.getUTCHours() || v.getUTCMinutes() ? 19 : 10) : v instanceof Uint8Array ? `[${v.length} bytes]` : typeof v === 'bigint' ? String(v) : v);

self.onmessage = async (ev) => {
  self.onmessage = null;
  const { code = '' } = ev.data || {};
  let db;
  try {
    db = await PGlite.create();
    await db.exec(SAMPLE_POSTGRES);
  } catch (e) {
    post({ type: 'error', text: `PostgreSQL could not start: ${e?.message || e}` });
    return;
  }
  lockdown(self);
  post({ type: 'ready' });
  try {
    const results = await db.exec(code);
    let tables = 0;
    for (const r of results) {
      if (!r.fields?.length) continue;
      tables += 1;
      const cols = r.fields.map((f) => f.name);
      post({ type: 'table', columns: cols, rows: r.rows.slice(0, MAX_ROWS).map((o) => cols.map((c) => cell(o[c]))), total: r.rows.length });
    }
    if (!tables) post({ type: 'out', stream: 'stdout', text: `Done. Rows changed: ${results.reduce((n, r) => n + (r.affectedRows || 0), 0)}` });
    post({ type: 'done' });
  } catch (e) {
    post({ type: 'error', text: String(e?.message || e) });
  }
};
