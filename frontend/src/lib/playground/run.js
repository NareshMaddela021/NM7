// Runs one job in a fresh engine worker and always ends it: done, an error, Stop, or the time limit (the worker is
// terminated, so an endless loop stops). Output lines arrive through onOut while it runs.
//   const { done, stop } = runWorker(() => new Worker(...), { code, stdin }, { timeoutMs: 10_000, onOut })
//   await done -> { status: 'ok' | 'error' | 'timeout' | 'stopped', error?, ms }

export const TIMEOUT_MS = 10_000;

export function runWorker(make, payload, { timeoutMs = TIMEOUT_MS, onOut, now = () => performance.now() } = {}) {
  let finish;
  const done = new Promise((resolve) => {
    let w;
    let over = false;
    let timer;
    const t0 = now();
    finish = (r) => {
      if (over) return;
      over = true;
      clearTimeout(timer);
      try { w?.terminate(); } catch { /* already gone */ }
      resolve({ ...r, ms: Math.round(now() - t0) });
    };
    try { w = make(); } catch (e) { finish({ status: 'error', error: String(e?.message || e) }); return; }
    timer = setTimeout(() => finish({ status: 'timeout' }), timeoutMs);
    w.onmessage = (e) => {
      const m = e.data || {};
      if (m.type === 'out') onOut?.({ stream: m.stream === 'stderr' ? 'stderr' : 'stdout', text: String(m.text) });
      else if (m.type === 'done') finish({ status: 'ok' });
      else if (m.type === 'error') finish({ status: 'error', error: String(m.text || 'Error') });
    };
    w.onerror = (e) => { e?.preventDefault?.(); finish({ status: 'error', error: String(e?.message || 'The engine stopped.') }); };
    w.postMessage(payload);
  });
  return { done, stop: () => finish({ status: 'stopped' }) };
}
