// Runs one job in a fresh engine worker and always ends it: done, an error, Stop, or the time limit (the worker is
// terminated, so an endless loop stops). Output arrives through onOut while it runs: lines { stream, text }, tables
// { kind: 'table', columns, rows, total } and pictures { kind: 'image', src } (a PNG data URL, nothing else).
// An engine that first loads a runtime (Python, SQLite, PostgreSQL) gets loadTimeoutMs for that, then sends
// { type: 'ready' } and has timeoutMs for the visitor's code. While it loads, Python may send
// { type: 'loading', packages: ['NumPy', ...] }: passed to onLoading so the page can say what it is waiting for.
//   const { done, stop } = runWorker(() => new Worker(...), { code, stdin }, { timeoutMs: 10_000, onOut })
//   await done -> { status: 'ok' | 'error' | 'timeout' | 'loadfail' | 'stopped', error?, ms }

export const TIMEOUT_MS = 10_000;

const PNG = /^data:image\/png;base64,[A-Za-z0-9+/=]+$/;
const cell = (v) => (v === null || v === undefined ? null : typeof v === 'object' ? JSON.stringify(v) : v);

export function runWorker(make, payload, { timeoutMs = TIMEOUT_MS, loadTimeoutMs, onOut, onReady, onLoading, now = () => performance.now() } = {}) {
  let finish;
  const done = new Promise((resolve) => {
    let w;
    let t1;
    let over = false;
    let timer;
    const t0 = now();
    finish = (r) => {
      if (over) return;
      over = true;
      clearTimeout(timer);
      try { w?.terminate(); } catch { /* already gone */ }
      resolve({ ...r, ms: Math.round(now() - (t1 ?? t0)) }); // the code's own time, not the loading
    };
    try { w = make(); } catch (e) { finish({ status: 'error', error: String(e?.message || e) }); return; }
    timer = setTimeout(() => finish({ status: loadTimeoutMs ? 'loadfail' : 'timeout' }), loadTimeoutMs || timeoutMs);
    w.onmessage = (e) => {
      const m = e.data || {};
      if (m.type === 'ready' && loadTimeoutMs) {
        clearTimeout(timer);
        t1 = now();
        timer = setTimeout(() => finish({ status: 'timeout' }), timeoutMs);
        onReady?.();
      } else if (m.type === 'loading' && Array.isArray(m.packages)) {
        onLoading?.(m.packages.map(String));
      } else if (m.type === 'table' && Array.isArray(m.columns) && Array.isArray(m.rows)) {
        onOut?.({ kind: 'table', columns: m.columns.map(String), rows: m.rows.map((r) => (Array.isArray(r) ? r.map(cell) : [])), total: Number(m.total) || m.rows.length });
      } else if (m.type === 'image' && PNG.test(String(m.src))) {
        onOut?.({ kind: 'image', src: m.src });
      } else if (m.type === 'out') onOut?.({ stream: m.stream === 'stderr' ? 'stderr' : 'stdout', text: String(m.text) });
      else if (m.type === 'done') finish({ status: 'ok' });
      else if (m.type === 'error') finish({ status: 'error', error: String(m.text || 'Error') });
    };
    w.onerror = (e) => { e?.preventDefault?.(); finish({ status: 'error', error: String(e?.message || 'The engine stopped.') }); };
    w.postMessage(payload);
  });
  return { done, stop: () => finish({ status: 'stopped' }) };
}
