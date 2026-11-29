// The notebook's Python "kernel": one engine-notebook.js worker kept for the whole session, so variables carry from
// cell to cell. Every cell has a time limit; going over it (or Stop) ends the worker: the variables are gone and the
// page says so (Restart runs the cells again). Output for a cell arrives through onOut, like run.js:
//   lines { stream, text }, tables { kind: 'table', columns, rows, total }, pictures { kind: 'image', src },
//   the cell's last value { kind: 'value', text }.
//   const k = startKernel(make, { base, imports, datasets }); await k.ready; await k.run('c1', 'x = 1', { onOut })
//   -> { status: 'ok' | 'error' | 'timeout' | 'stopped' | 'restart' | 'dead', error?, packages?, ms }

export const CELL_TIMEOUT_MS = 30_000;
export const LOAD_TIMEOUT_MS = 180_000;
const PNG = /^data:image\/png;base64,[A-Za-z0-9+/=]+$/;
const cell = (v) => (v === null || v === undefined ? null : typeof v === 'object' ? JSON.stringify(v) : v);

export function startKernel(make, { base, imports = '', datasets = {} }, { loadTimeoutMs = LOAD_TIMEOUT_MS, now = () => performance.now() } = {}) {
  let w;
  let dead = false;
  let pending = null; // { id, resolve, onOut, timer, t0 }
  const end = (why) => {
    if (dead) return;
    dead = true;
    try { w?.terminate(); } catch { /* gone */ }
    if (pending) { clearTimeout(pending.timer); pending.resolve({ status: why, ms: Math.round(now() - pending.t0) }); pending = null; }
  };
  const ready = new Promise((resolve, reject) => {
    try { w = make(); } catch (e) { dead = true; reject(e); return; }
    const timer = setTimeout(() => { end('dead'); reject(new Error('loadfail')); }, loadTimeoutMs);
    w.onmessage = (e) => {
      const m = e.data || {};
      if (m.type === 'ready') { clearTimeout(timer); resolve(); return; }
      if (m.type === 'error' && !m.id && !pending) { clearTimeout(timer); end('dead'); reject(new Error(String(m.text || 'Python could not start'))); return; }
      const p = pending;
      if (!p || m.id !== p.id) return;
      const finish = (r) => { clearTimeout(p.timer); pending = null; p.resolve({ ...r, ms: Math.round(now() - p.t0) }); };
      if (m.type === 'out') p.onOut?.({ stream: m.stream === 'stderr' ? 'stderr' : 'stdout', text: String(m.text) });
      else if (m.type === 'table' && Array.isArray(m.columns) && Array.isArray(m.rows)) p.onOut?.({ kind: 'table', columns: m.columns.map(String), rows: m.rows.map((r) => (Array.isArray(r) ? r.map(cell) : [])), total: Number(m.total) || m.rows.length });
      else if (m.type === 'image' && PNG.test(String(m.src))) p.onOut?.({ kind: 'image', src: m.src });
      else if (m.type === 'text') p.onOut?.({ kind: 'value', text: String(m.text) });
      else if (m.type === 'done') finish({ status: 'ok' });
      else if (m.type === 'error') finish({ status: 'error', error: String(m.text || 'Error') });
      else if (m.type === 'restart') finish({ status: 'restart', packages: (m.packages || []).map(String) });
    };
    w.onerror = (e) => { e?.preventDefault?.(); clearTimeout(timer); end('dead'); reject(new Error('The engine stopped.')); };
    w.postMessage({ type: 'init', base, imports, datasets });
  });
  ready.catch(() => {});

  const run = (id, code, { timeoutMs = CELL_TIMEOUT_MS, onOut } = {}) => new Promise((resolve) => {
    if (dead) { resolve({ status: 'dead', ms: 0 }); return; }
    if (pending) { resolve({ status: 'busy', ms: 0 }); return; }
    pending = { id, resolve, onOut, t0: now(), timer: setTimeout(() => end('timeout'), timeoutMs) };
    w.postMessage({ type: 'run', id, code });
  });
  return { ready, run, stop: () => end('stopped'), get dead() { return dead; } };
}

/** A new notebook worker (served from nm7.si; vercel.json gives /assets/engine-* their own locked-down headers). */
export const makeNotebook = () => new Worker(new URL('../engine-notebook.js', import.meta.url), { type: 'module' });
