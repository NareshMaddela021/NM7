// Runs one SQL Practice job in a fresh worker (engine-sql-check.js) and always ends it: a result, an error, Stop or
// the time limit (10 seconds once SQLite has loaded; loading has its own limit).
//   const { done, stop } = runSql(job)   ->   await done: { status: 'ok', runs } | { status: 'preview', tables }
//                                                    | { status: 'error', error } | { status: 'timeout' | 'loadfail' | 'stopped' }
export const TIME_LIMIT_MS = 10_000;
export const LOAD_LIMIT_MS = 60_000;

const make = () => new Worker(new URL('./engine-sql-check.js', import.meta.url), { type: 'module' });

export function runSql(job, { makeWorker = make, timeLimit = TIME_LIMIT_MS, loadLimit = LOAD_LIMIT_MS } = {}) {
  let w; let timer; let finish;
  const done = new Promise((resolve) => {
    finish = (r) => { clearTimeout(timer); try { w?.terminate(); } catch { /* gone */ } resolve(r); finish = () => {}; };
  });
  try { w = makeWorker(); } catch { finish({ status: 'loadfail' }); return { done, stop: () => {} }; }
  timer = setTimeout(() => finish({ status: 'loadfail' }), loadLimit);
  w.onmessage = (e) => {
    const m = e.data || {};
    if (m.type === 'ready') { clearTimeout(timer); timer = setTimeout(() => finish({ status: 'timeout' }), timeLimit); }
    else if (m.type === 'preview') finish({ status: 'preview', tables: m.tables });
    else if (m.type === 'result') finish({ status: 'ok', runs: m.runs });
    else if (m.type === 'error') finish({ status: 'error', error: m.text });
  };
  w.onerror = (e) => { e?.preventDefault?.(); finish({ status: 'loadfail' }); };
  w.postMessage(job);
  return { done, stop: () => finish({ status: 'stopped' }) };
}
