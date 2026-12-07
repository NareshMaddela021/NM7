// Runs one SQL Practice job in a fresh worker and always ends it: a result, an error, Stop or the time limit
// (10 seconds once the engine has loaded; loading has its own limit). job.dialect picks the engine: SQLite
// (engine-sql-check.js, the default), PostgreSQL (engine-sql-pg.js) or Pandas (engine-sql-pandas.js); the PostgreSQL
// and Pandas engines load only when used.
//   const { done, stop } = runSql(job)   ->   await done: { status: 'ok', runs } | { status: 'preview', tables }
//                                                    | { status: 'part', result } (mode 'part', SQLite only)
//                                                    | { status: 'error', error } | { status: 'timeout' | 'loadfail' | 'stopped' }
import { version as PYODIDE_VERSION } from 'pyodide/package.json';

const PYODIDE_BASE = `/engines/pyodide/${PYODIDE_VERSION}/`; // as in playground/engines.js

export const TIME_LIMIT_MS = 10_000;
export const LOAD_LIMIT_MS = 60_000;
export const LOAD_LIMITS = { sqlite: LOAD_LIMIT_MS, postgres: 90_000, pandas: 180_000 };

const WORKERS = {
  sqlite: () => new Worker(new URL('./engine-sql-check.js', import.meta.url), { type: 'module' }),
  postgres: () => new Worker(new URL('./engine-sql-pg.js', import.meta.url), { type: 'module' }),
  pandas: () => new Worker(new URL('./engine-sql-pandas.js', import.meta.url), { type: 'module' }),
};

export function runSql(job, { makeWorker, timeLimit = TIME_LIMIT_MS, loadLimit } = {}) {
  const dialect = WORKERS[job.dialect] ? job.dialect : 'sqlite';
  const make = makeWorker || WORKERS[dialect];
  const limit = loadLimit ?? LOAD_LIMITS[dialect];
  let w; let timer; let finish;
  const done = new Promise((resolve) => {
    finish = (r) => { clearTimeout(timer); try { w?.terminate(); } catch { /* gone */ } resolve(r); finish = () => {}; };
  });
  try { w = make(); } catch { finish({ status: 'loadfail' }); return { done, stop: () => {} }; }
  timer = setTimeout(() => finish({ status: 'loadfail' }), limit);
  w.onmessage = (e) => {
    const m = e.data || {};
    if (m.type === 'ready') { clearTimeout(timer); timer = setTimeout(() => finish({ status: 'timeout' }), timeLimit); }
    else if (m.type === 'preview') finish({ status: 'preview', tables: m.tables });
    else if (m.type === 'part') finish({ status: 'part', result: m.result });
    else if (m.type === 'result') finish({ status: 'ok', runs: m.runs });
    else if (m.type === 'error') finish({ status: 'error', error: m.text });
  };
  w.onerror = (e) => { e?.preventDefault?.(); finish({ status: 'loadfail' }); };
  w.postMessage(dialect === 'pandas' ? { ...job, base: PYODIDE_BASE } : job);
  return { done, stop: () => finish({ status: 'stopped' }) };
}
