// Runs one check of a coding answer in a fresh coding engine worker and always ends it: a result, an error, Stop or
// the time limit (the worker is terminated, so an endless loop stops). Loading Python has its own, longer limit.
//   const { done, stop } = runTests({ code, fn, tests }, { onReady })
//   await done -> { status: 'ok', tests: [...] } | { status: 'error', error } | { status: 'timeout' | 'loadfail' | 'stopped' }
import { PYODIDE_BASE } from '../playground/engines';

export const TIME_LIMIT_MS = 10_000;
export const LOAD_LIMIT_MS = 180_000;

const make = () => new Worker(new URL('./engine-coding.js', import.meta.url), { type: 'module' });

/** harness.js result text -> { status: 'ok', tests } or { status: 'error', error }. */
export function readResult(json) {
  let r;
  try { r = JSON.parse(json); } catch { return { status: 'error', error: 'The checker sent something it should not.' }; }
  if (r && typeof r.error === 'string') return { status: 'error', error: r.error };
  const tests = Array.isArray(r?.tests) ? r.tests.map((t) => ({ ok: t.ok === true, args: String(t.args ?? ''), expected: String(t.expected ?? ''), got: String(t.got ?? ''), error: String(t.error ?? ''), out: String(t.out ?? '') })) : [];
  return { status: 'ok', tests };
}

export function runTests({ code, fn, tests }, { onReady, makeWorker = make, timeLimit = TIME_LIMIT_MS, loadLimit = LOAD_LIMIT_MS } = {}) {
  let finish;
  const done = new Promise((resolve) => {
    let w;
    let timer;
    let over = false;
    finish = (r) => {
      if (over) return;
      over = true;
      clearTimeout(timer);
      try { w?.terminate(); } catch { /* already gone */ }
      resolve(r);
    };
    try { w = makeWorker(); } catch (e) { finish({ status: 'error', error: String(e?.message || e) }); return; }
    timer = setTimeout(() => finish({ status: 'loadfail' }), loadLimit);
    w.onmessage = (e) => {
      const m = e.data || {};
      if (m.type === 'ready') { clearTimeout(timer); timer = setTimeout(() => finish({ status: 'timeout' }), timeLimit); onReady?.(); }
      else if (m.type === 'result') finish(readResult(String(m.json)));
      else if (m.type === 'error') finish({ status: 'error', error: String(m.text || 'Error') });
    };
    w.onerror = (e) => { e?.preventDefault?.(); finish({ status: 'error', error: String(e?.message || 'Python stopped.') }); };
    w.postMessage({ code, fn, tests, base: PYODIDE_BASE });
  });
  return { done, stop: () => finish({ status: 'stopped' }) };
}
