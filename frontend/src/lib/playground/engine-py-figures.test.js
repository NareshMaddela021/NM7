// Runs SETUP / AFTER in a local Python (NM7_PYTHON, else python3) the way engine-py.js runs them in Pyodide.
// Skipped when there is no Python; the chart tests also need Matplotlib (pip install matplotlib numpy).
import { spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { AFTER, MAX_CHARTS, SETUP } from './engine-py-figures';

const PY = process.env.NM7_PYTHON || 'python3';
const has = (mod) => spawnSync(PY, ['-c', `import ${mod}`], { env: { ...process.env, MPLBACKEND: 'agg' } }).status === 0;
const HAS_PY = has('sys');
const HAS_MPL = HAS_PY && has('matplotlib, numpy');

const HARNESS = `
import json, sys
job = json.load(sys.stdin)
g = {"__name__": "__main__"}
exec(job["setup"], g)
g["_nm7_setup"](lambda b: print("[chart]"), job["code"])
del g["_nm7_setup"]
exec(compile(job["code"], "<exec>", "exec"), g)
exec(job["after"], g)
`;

function run(code) {
  // DISPLAY set: otherwise Matplotlib on Linux skips the "non-interactive" warning that Pyodide shows
  const env = { ...process.env, DISPLAY: ':0' };
  delete env.MPLBACKEND;
  const r = spawnSync(PY, ['-c', HARNESS], { input: JSON.stringify({ setup: SETUP, after: AFTER, code }), env, encoding: 'utf8' });
  return { out: r.stdout, err: r.stderr, status: r.status };
}

describe.skipIf(!HAS_PY)('Python setup: warnings', () => {
  it('hides only the two known engine warnings; the visitor\'s and all other warnings still show', () => {
    const r = run([
      'import warnings',
      'warnings.warn("FigureCanvasAgg is non-interactive, and thus cannot be shown")',
      'warnings.warn("The x parameter as float was deprecated in Matplotlib 3.10 and will be removed in 3.12.", DeprecationWarning)',
      'warnings.warn("The y parameter as float was deprecated in Matplotlib 3.10", DeprecationWarning)',
      'warnings.warn("my own warning")',
      'warnings.warn("The x parameter as float was deprecated in Matplotlib 3.10", UserWarning)',
      'warnings.warn("FigureCanvasAgg is non-interactive, and thus cannot be shown", RuntimeWarning)',
      'warnings.warn("something else was deprecated", DeprecationWarning)',
      'print("done")',
    ].join('\n'));
    expect(r.status).toBe(0);
    expect(r.out).toBe('done\n');
    expect(r.err).not.toMatch(/<exec>:[234]:/);
    expect(r.err).toMatch(/<exec>:5: UserWarning: my own warning/);
    expect(r.err).toMatch(/<exec>:6: UserWarning: The x parameter as float/);
    expect(r.err).toMatch(/<exec>:7: RuntimeWarning: FigureCanvasAgg/);
    expect(r.err).toMatch(/<exec>:8: DeprecationWarning: something else/);
  });
});

describe.skipIf(!HAS_MPL)('Python setup: charts (needs Matplotlib)', () => {
  it('plt.show() shows the chart where it is called, silently, and it is not drawn again at the end', () => {
    const r = run([
      'import matplotlib.pyplot as plt, numpy as np',
      'from matplotlib import MatplotlibDeprecationWarning',
      'import warnings',
      'print("before")',
      'plt.scatter(np.array([1.5, 2.5]), np.array([3.0, 4.0]))',
      'warnings.warn("The x parameter as float was deprecated in Matplotlib 3.10", MatplotlibDeprecationWarning)',
      'plt.show()',
      'print("after")',
      'fig = plt.figure(); plt.plot([1, 2]); fig.show()',
      'plt.figure(); plt.plot([2, 1])',
      'print("end")',
    ].join('\n'));
    expect(r.status).toBe(0);
    expect(r.out).toBe('before\n[chart]\nafter\nend\n[chart]\n[chart]\n');
    expect(r.err).toBe('');
  });
  it('matplotlib.use("agg") by the visitor: still no warning, the chart still shows once; at most MAX_CHARTS charts', () => {
    const r = run(`import matplotlib\nmatplotlib.use("agg")\nimport matplotlib.pyplot as plt\nplt.plot([1])\nplt.show()\nfor i in range(${MAX_CHARTS + 3}):\n    plt.figure()\n    plt.show()`);
    expect(r.status).toBe(0);
    expect(r.out.split('\n').filter(Boolean)).toEqual(Array(MAX_CHARTS).fill('[chart]'));
    expect(r.err).toBe('');
  });
});
