// The Python engine (a web worker): Pyodide, CPython compiled to WebAssembly (open source), served from nm7.si
// (public/engines/pyodide/<version>/, put there at build time by scripts/fetch-engines.mjs). Each run:
//   1. load Python, then the packages the code imports (NumPy, pandas, Matplotlib, scikit-learn: only what is used)
//   2. lockdown() (see lockdown.js), then { type: 'ready' }: the time limit for the code starts now
//   3. run the code: print() -> output, input() -> the next line of the Input box, Matplotlib figures -> pictures
import { lockdown } from './lockdown';
import { capped } from './format';
import { pythonError } from './engine-py-error';

const post = self.postMessage.bind(self);

const FIGURES = `
def _nm7_figures():
    import sys
    plt = sys.modules.get("matplotlib.pyplot")
    if plt is None:
        return []
    import io, base64
    out = []
    for n in plt.get_fignums()[:10]:
        buf = io.BytesIO()
        plt.figure(n).savefig(buf, format="png", dpi=96, bbox_inches="tight")
        out.append(base64.b64encode(buf.getvalue()).decode())
    plt.close("all")
    return out
_nm7_figures()
`;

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
    py.runPython("import os\nos.environ['MPLBACKEND'] = 'AGG'");
    await py.loadPackagesFromImports(code, { messageCallback: () => {}, errorCallback: (m) => out('stderr', m) });
  } catch (e) {
    post({ type: 'error', text: `Python could not start: ${e?.message || e}` });
    return;
  }
  lockdown(self);
  post({ type: 'ready' });
  try {
    await py.runPythonAsync(code);
    const figs = py.runPython(FIGURES);
    for (const b64 of figs.toJs()) post({ type: 'image', src: `data:image/png;base64,${b64}` });
    figs.destroy?.();
    post({ type: 'done' });
  } catch (e) {
    post({ type: 'error', text: pythonError(e?.message || e) });
  }
};
