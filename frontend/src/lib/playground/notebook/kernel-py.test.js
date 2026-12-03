// The notebook's Python (KERNEL_PY) on real Pyodide, the same package the browser loads (in Node here). The pandas /
// Matplotlib part runs when the hosted packages are there (npm run fetch-engines), else it is skipped.
import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it, beforeAll } from 'vitest';
import { loadPyodide } from 'pyodide';
import { version } from 'pyodide/package.json';
import { KERNEL_PY, cellError } from './notebook';

const hosted = fileURLToPath(new URL(`../../../../public/engines/pyodide/${version}/`, import.meta.url));
const haveData = existsSync(`${hosted}pyodide-lock.json`) && existsSync(hosted);
let py;
const cell = async (src) => { const r = await py.globals.get('_nm7_cell')(src); const out = r.toJs({ create_pyproxies: false }); r.destroy(); return out; };

describe('the notebook kernel (KERNEL_PY on Pyodide)', () => {
  beforeAll(async () => {
    py = await loadPyodide(haveData ? { lockFileURL: `${hosted}pyodide-lock.json`, packageBaseUrl: hosted } : {});
    py.runPython(KERNEL_PY);
  }, 120_000);

  it('variables carry from cell to cell, and the last value comes back as text', async () => {
    expect(await cell('x = 20')).toEqual([undefined, undefined, []]);
    expect(await cell('x * 2 + 2')).toEqual([undefined, '42', []]);
    expect(await cell("{'a': [1, 2]}")).toEqual([undefined, "{'a': [1, 2]}", []]);
  });
  it('a cell error names the cell line', async () => {
    let msg = '';
    try { await cell('y = 1\nprint(nope)'); } catch (e) { msg = cellError(e.message); }
    expect(msg).toMatch(/^Traceback \(most recent call last\):\n {2}File "<cell>", line 2/);
    expect(msg).toMatch(/NameError: name 'nope' is not defined/);
  });
  it('knows which hosted packages a cell needs that are not loaded', () => {
    const need = py.globals.get('_nm7_missing')('import json\nimport sklearn\nfrom mylib import x', py.toPy(['numpy', 'pandas', 'matplotlib', 'sklearn', 'scipy'])).toJs();
    expect(need).toEqual(['sklearn']);
  });
  it.skipIf(!haveData)('pandas tables and Matplotlib charts', async () => {
    await py.loadPackagesFromImports('import pandas\nimport matplotlib');
    py.FS.writeFile('/tmp/s.csv', 'name,cgpa\nAsha,8.4\nRavi,\n');
    const [table] = await cell("import pandas as pd\npd.read_csv('/tmp/s.csv')");
    expect(table).toEqual([['name', 'cgpa'], [['Asha', 8.4], ['Ravi', undefined]], 2]);
    const [t2, , figs] = await cell("import matplotlib.pyplot as plt\nplt.plot([1, 2])\nNone");
    expect(t2).toBeUndefined(); // None comes back as undefined (the worker sends nothing)
    expect(figs).toHaveLength(1);
  }, 120_000);
});
