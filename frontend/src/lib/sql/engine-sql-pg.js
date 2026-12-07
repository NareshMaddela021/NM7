// The SQL Practice PostgreSQL engine (a web worker, thrown away after one job): PGlite, real PostgreSQL compiled to
// WebAssembly (the playground's engine, served from nm7.si). One database; each run is rolled back (pgcore.js).
// In:  { mode: 'check', setups, answer, user, after, tables } -> { type: 'ready' }, then
//      { type: 'result', runs: [{ expected, got }] } (each { columns, rows } | { error })
import { PGlite, types } from '@electric-sql/pglite';
import { lockdown } from '../playground/lockdown';
import { pgParsers, pgRunAll } from './pgcore';

const post = self.postMessage.bind(self);
const MAX_ROWS = 500;
const cap = (r) => (r.error ? r : { columns: r.columns, rows: r.rows.slice(0, MAX_ROWS), total: r.rows.length });

self.onmessage = async (ev) => {
  self.onmessage = null;
  const job = ev.data || {};
  let db;
  try {
    db = await PGlite.create();
  } catch (e) {
    post({ type: 'error', text: `PostgreSQL could not start: ${e?.message || e}` });
    return;
  }
  lockdown(self);
  post({ type: 'ready' });
  try {
    const opts = { parsers: pgParsers(types), tables: job.tables || [] };
    const runs = [];
    for (const setup of job.setups || []) {
      runs.push({ expected: cap(await pgRunAll(db, setup, job.answer, job.after, opts)), got: cap(await pgRunAll(db, setup, job.user, job.after, opts)) });
    }
    post({ type: 'result', runs });
  } catch (e) {
    post({ type: 'error', text: String(e?.message || e) });
  }
};
