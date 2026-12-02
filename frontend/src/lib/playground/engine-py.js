// The Python engine (a web worker): Pyodide, CPython compiled to WebAssembly (open source), served from nm7.si
// (public/engines/pyodide/<version>/, put there at build time by scripts/fetch-engines.mjs). Each run:
//   1. load Python, then the packages the code imports (NumPy, pandas, Matplotlib, scikit-learn: only what is used;
//      { type: 'loading', packages } names them while they load, see engine-py-load.js), then SETUP (see
//      engine-py-figures.js: charts, two hidden engine warnings, the big imports done before the time limit)
//   2. lockdown() (see lockdown.js), then { type: 'ready' }: the time limit for the code starts now
//   3. run the code: print() -> output, input() -> the next line of the Input box, Matplotlib figures -> pictures
//      (at plt.show(), and after the code for figures not shown yet)
import { lockdown } from './lockdown';
import { capped } from './format';
import { pythonError } from './engine-py-error';
import { AFTER, SETUP } from './engine-py-figures';
import { loadingNames } from './engine-py-load';

const post = self.postMessage.bind(self);

self.onmessage = async (ev) => {
  self.onmessage = null;
  const { code = '', stdin = '' } = ev.data || {};
  const base = new URL(String(ev.data?.base || ''), self.location.href).href; // Pyodide wants full URLs
  const out = capped((stream, text) => post({ type: 'out', stream, text }));
  const lines = String(stdin).split('\n');
  let at = 0;
  let py;
  try {
    const { loadPyodide } = await import(/* @vite-ignore */ `${base}pyodide.mjs`);
    py = await loadPyodide({
      indexURL: base, lockFileURL: `${base}pyodide-lock.json`, packageBaseUrl: base, cdnUrl: base,
      stdout: (s) => out('stdout', s), stderr: (s) => out('stderr', s),
      stdin: () => (at < lines.length ? lines[at++] : null),
    });
    const loading = (m) => { const packages = loadingNames(m); if (packages) post({ type: 'loading', packages }); };
    await py.loadPackagesFromImports(code, { messageCallback: loading, errorCallback: (m) => out('stderr', m) });
    py.runPython(SETUP);
    const setup = py.globals.get('_nm7_setup');
    setup((b64) => post({ type: 'image', src: `data:image/png;base64,${b64}` }), code);
    setup.destroy();
    py.runPython('del _nm7_setup');
  } catch (e) {
    post({ type: 'error', text: `Python could not start: ${e?.message || e}` });
    return;
  }
  lockdown(self);
  post({ type: 'ready' });
  try {
    await py.runPythonAsync(code);
    py.runPython(AFTER);
    post({ type: 'done' });
  } catch (e) {
    post({ type: 'error', text: pythonError(e?.message || e) });
  }
};
