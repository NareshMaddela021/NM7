// The Python notebook's engine (a web worker that STAYS between cells, so variables carry over): Pyodide, served
// from nm7.si like the playground's Python (engine-py.js). Messages:
//   page -> worker  { type: 'init', base, imports, datasets: { 'students.csv': text, ... } }
//                   { type: 'run', id, code }
//   worker -> page  { type: 'ready' } · { type: 'out', id, stream, text } · { type: 'table', id, columns, rows, total }
//                   { type: 'image', id, src } · { type: 'text', id, text } (the cell's last value)
//                   { type: 'done', id } · { type: 'error', id, text } · { type: 'restart', id, packages } (a cell
//                   imports a package that was not loaded at the start: it can only be loaded before lockdown)
// Packages: the ones every cell imports are loaded at init (Pyodide's own lock file, nm7.si only), then lockdown()
// takes the network away (see lockdown.js) before any cell runs. The sample datasets arrive from the page (nm7.si's
// /engines/datasets/) and are written to /home/pyodide/data. The page ends the worker on Stop or the time limit.
import { lockdown } from './lockdown';
import { capped } from './format';
import { KERNEL_PY as SETUP, cellError } from './notebook/notebook';

const post = self.postMessage.bind(self);



export const PACKAGES = ['numpy', 'pandas', 'matplotlib', 'sklearn', 'scipy']; // what the playground hosts (import names)

let py;
const capFor = (id) => capped((stream, text) => post({ type: 'out', id, stream, text }));
let sink = capFor('');

async function init({ base: rel, imports = '', datasets = {} }) {
  const base = new URL(String(rel || ''), self.location.href).href;
  try {
    const { loadPyodide } = await import(/* @vite-ignore */ `${base}pyodide.mjs`);
    py = await loadPyodide({ indexURL: base, lockFileURL: `${base}pyodide-lock.json`, packageBaseUrl: base, cdnUrl: base,
      stdout: (s) => sink('stdout', s), stderr: (s) => sink('stderr', s), stdin: () => null }); // input() has no box here
    py.runPython(SETUP);
    await py.loadPackagesFromImports(String(imports), { messageCallback: () => {}, errorCallback: (m) => sink('stderr', m) });
    py.FS.mkdirTree('/home/pyodide/data');
    for (const [name, text] of Object.entries(datasets)) if (/^[\w.-]+\.csv$/.test(name)) py.FS.writeFile(`/home/pyodide/data/${name}`, String(text));
    py.runPython("os.chdir('/home/pyodide/data')");
  } catch (e) {
    post({ type: 'error', id: '', text: `Python could not start: ${e?.message || e}` });
    return;
  }
  lockdown(self);
  post({ type: 'ready' });
}

async function run({ id, code = '' }) {
  sink = capFor(id); // each cell has its own output cap
  try {
    // a hosted package that wasn't loaded at the start can't be loaded now (the network is gone): restart
    const missing = py.globals.get('_nm7_missing')(code, py.toPy(PACKAGES)).toJs();
    if (missing.length) { post({ type: 'restart', id, packages: missing }); return; }
    const res = await py.globals.get('_nm7_cell')(code);
    const [table, text, figs] = res.toJs({ create_pyproxies: false });
    res.destroy?.();
    if (table) post({ type: 'table', id, columns: table[0], rows: table[1], total: table[2] });
    if (text !== null && text !== undefined) post({ type: 'text', id, text });
    for (const b64 of figs) post({ type: 'image', id, src: `data:image/png;base64,${b64}` });
    post({ type: 'done', id });
  } catch (e) {
    post({ type: 'error', id, text: cellError(e?.message || e) });
  }
}

let queue = Promise.resolve();
self.onmessage = (ev) => {
  const m = ev.data || {};
  if (m.type === 'init' && !py) queue = queue.then(() => init(m));
  else if (m.type === 'run' && py) queue = queue.then(() => run(m));
};
