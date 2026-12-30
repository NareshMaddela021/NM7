// The coding engine (a web worker): Pyodide (CPython in WebAssembly, served from nm7.si like the playground's
// Python), then lockdown(), then the visitor's code is checked against the problem's tests (harness.js).
// In:  { code, fn, tests (raw JSON text), base }, or { mode: 'stdio', code, cases (JSON text), base, packages? } for a
// whole program (Programming basics, harnessStdio.js; packages: ['pandas'] loads pandas first, the Data analysis
// course; the Machine learning course also asks for numpy and scikit-learn).  Out: { type: 'ready' } after loading, then
// { type: 'result', json } (harness.js says what is in it) or { type: 'error', text } when Python can't start.
import { lockdown } from '../playground/lockdown';
import { HARNESS } from './harness';
import { HARNESS_STDIO, PACKAGE_SETUP, RUN_PACKAGES } from './harnessStdio';

const post = self.postMessage.bind(self);

self.onmessage = async (ev) => {
  self.onmessage = null;
  const { code = '', fn = '', tests = '[]', mode = '', cases = '[]', packages = [] } = ev.data || {};
  const wanted = mode === 'stdio' && Array.isArray(packages) ? RUN_PACKAGES.filter((p) => packages.includes(p)) : [];
  const base = new URL(String(ev.data?.base || ''), self.location.href).href;
  let check;
  try {
    const { loadPyodide } = await import(/* @vite-ignore */ `${base}pyodide.mjs`);
    const py = await loadPyodide({ indexURL: base, lockFileURL: `${base}pyodide-lock.json`, packageBaseUrl: base, cdnUrl: base });
    if (mode === 'stdio') {
      // a problem's packages (pandas, numpy, scikit-learn) load here, before lockdown: the program itself can't fetch anything
      if (wanted.length) {
        await py.loadPackage(wanted);
        for (const p of wanted) if (PACKAGE_SETUP[p]) py.runPython(PACKAGE_SETUP[p]);
      }
      py.runPython(HARNESS_STDIO);
      check = py.globals.get('_nm7_stdio');
    } else {
      py.runPython(HARNESS);
      check = py.globals.get('_nm7_check');
    }
  } catch (e) {
    post({ type: 'error', text: `${wanted.length ? `Python with ${wanted.join(', ')}` : 'Python'} could not start: ${e?.message || e}` });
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
