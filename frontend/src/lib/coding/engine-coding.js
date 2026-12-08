// The coding engine (a web worker): Pyodide (CPython in WebAssembly, served from nm7.si like the playground's
// Python), then lockdown(), then the visitor's code is checked against the problem's tests (harness.js).
// In:  { code, fn, tests (raw JSON text), base }, or { mode: 'stdio', code, cases (JSON text), base } for a whole
// program (Programming basics, harnessStdio.js).  Out: { type: 'ready' } after loading, then
// { type: 'result', json } (harness.js says what is in it) or { type: 'error', text } when Python can't start.
import { lockdown } from '../playground/lockdown';
import { HARNESS } from './harness';
import { HARNESS_STDIO } from './harnessStdio';

const post = self.postMessage.bind(self);

self.onmessage = async (ev) => {
  self.onmessage = null;
  const { code = '', fn = '', tests = '[]', mode = '', cases = '[]' } = ev.data || {};
  const base = new URL(String(ev.data?.base || ''), self.location.href).href;
  let check;
  try {
    const { loadPyodide } = await import(/* @vite-ignore */ `${base}pyodide.mjs`);
    const py = await loadPyodide({ indexURL: base, lockFileURL: `${base}pyodide-lock.json`, packageBaseUrl: base, cdnUrl: base });
    if (mode === 'stdio') {
      py.runPython(HARNESS_STDIO);
      check = py.globals.get('_nm7_stdio');
    } else {
      py.runPython(HARNESS);
      check = py.globals.get('_nm7_check');
    }
  } catch (e) {
    post({ type: 'error', text: `Python could not start: ${e?.message || e}` });
    return;
  }
  lockdown(self);
  post({ type: 'ready' });
  try {
    post({ type: 'result', json: String(mode === 'stdio' ? check(String(code), String(cases)) : check(String(code), String(fn), String(tests))) });
  } catch (e) {
    post({ type: 'error', text: String(e?.message || e) });
  }
};
