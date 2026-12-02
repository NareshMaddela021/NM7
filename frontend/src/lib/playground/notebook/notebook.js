// The Python notebook (/playground/notebook): cells of code or text, kept as one file, notebook.json, in a saved
// project (kind "notebook"; backend app/playground/projects.py), and as a .ipynb file (Jupyter's format) to download
// or open. Outputs are not saved: run the cells again to see them.

export const MAX_CELLS = 60;
export const FILE = 'notebook.json';
let seq = 0;
export const cellId = () => `c${Date.now().toString(36)}${(seq++).toString(36)}`;
export const newCell = (type = 'code', src = '') => ({ id: cellId(), type, src });

export const DATASETS = [
  { name: 'students.csv', key: 'students' },
  { name: 'sales.csv', key: 'sales' },
  { name: 'weather.csv', key: 'weather' },
];
export const DATASET_BASE = '/engines/datasets/';

export const STARTER = [
  { type: 'text', src: 'A Python notebook. Each cell runs on its own and keeps its variables for the next one. The sample datasets are in this folder: students.csv, sales.csv and weather.csv.' },
  { type: 'code', src: 'import pandas as pd\n\nstudents = pd.read_csv("students.csv")\nstudents.head()' },
  { type: 'code', src: 'by_branch = students.groupby("branch")["cgpa"].mean().round(2).sort_values(ascending=False)\nby_branch' },
  { type: 'code', src: 'import matplotlib.pyplot as plt\n\nby_branch.plot.bar(title="Average CGPA by branch")\nplt.ylabel("CGPA")\nplt.tight_layout()' },
];
export const starterCells = () => STARTER.map((c) => newCell(c.type, c.src));

/** Every import in the code cells (so the kernel loads those packages at the start, before the network goes). */
export const importsOf = (cells) => cells.filter((c) => c.type === 'code').map((c) => c.src).join('\n');

/** Cells -> notebook.json text, and back (anything odd is dropped, at most MAX_CELLS). */
export const toFile = (cells) => JSON.stringify({ v: 1, cells: cells.map(({ type, src }) => ({ type, src })) });
export function fromFile(text) {
  try {
    const d = JSON.parse(text);
    const cells = (Array.isArray(d?.cells) ? d.cells : []).filter((c) => c && (c.type === 'code' || c.type === 'text') && typeof c.src === 'string');
    return cells.slice(0, MAX_CELLS).map((c) => newCell(c.type, c.src));
  } catch {
    return [];
  }
}

/** Cells -> a Jupyter notebook (nbformat 4), code and markdown cells, no outputs. */
export function toIpynb(cells) {
  const lines = (s) => s.split('\n').map((l, i, a) => (i < a.length - 1 ? `${l}\n` : l));
  return JSON.stringify({
    nbformat: 4, nbformat_minor: 5,
    metadata: { kernelspec: { name: 'python3', display_name: 'Python 3', language: 'python' }, language_info: { name: 'python' } },
    cells: cells.map((c, i) => (c.type === 'code'
      ? { cell_type: 'code', id: `cell-${i}`, metadata: {}, execution_count: null, outputs: [], source: lines(c.src) }
      : { cell_type: 'markdown', id: `cell-${i}`, metadata: {}, source: lines(c.src) })),
  }, null, 1);
}

/** A Jupyter notebook's code and markdown cells (outputs are left out). */
export function fromIpynb(text) {
  try {
    const d = JSON.parse(text);
    return (d.cells || []).filter((c) => c.cell_type === 'code' || c.cell_type === 'markdown').slice(0, MAX_CELLS)
      .map((c) => newCell(c.cell_type === 'code' ? 'code' : 'text', Array.isArray(c.source) ? c.source.join('') : String(c.source || '')));
  } catch {
    return [];
  }
}

/** A Python error from a cell: from the cell's own lines on (Pyodide's frames left out). */
export function cellError(msg) {
  const lines = String(msg).split('\n');
  const first = lines.findIndex((l) => l.includes('File "<cell>"'));
  return (first > 0 ? ['Traceback (most recent call last):', ...lines.slice(first)] : lines).join('\n').trim();
}

/** The Python the notebook's worker runs once at the start (engine-notebook.js): a namespace for the cells, the
 * last value as a table (pandas) or text, Matplotlib figures as PNGs, and which hosted packages a cell needs. */
export const KERNEL_PY = `
import os, sys, io, base64
os.environ['MPLBACKEND'] = 'AGG'
_nm7_ns = {"__name__": "__main__"}
MAX_ROWS = 200

def _nm7_table(v):
    pd = sys.modules.get("pandas")
    if pd is None:
        return None
    if isinstance(v, pd.Series):
        v = v.to_frame()
    if not isinstance(v, pd.DataFrame):
        return None
    df = v if isinstance(v.index, pd.RangeIndex) else v.reset_index()
    head = df.head(MAX_ROWS).astype(object)
    rows = [[None if (x is None or (isinstance(x, float) and x != x)) else (x if isinstance(x, (int, float, str, bool)) else str(x)) for x in r] for r in head.values.tolist()]
    return [[str(c) for c in df.columns], rows, len(df)]

def _nm7_figures():
    plt = sys.modules.get("matplotlib.pyplot")
    if plt is None:
        return []
    out = []
    for n in plt.get_fignums()[:10]:
        buf = io.BytesIO()
        plt.figure(n).savefig(buf, format="png", dpi=96, bbox_inches="tight")
        out.append(base64.b64encode(buf.getvalue()).decode())
    plt.close("all")
    return out

async def _nm7_cell(src):
    from pyodide.code import eval_code_async
    v = await eval_code_async(src, _nm7_ns, filename="<cell>")
    t = _nm7_table(v)
    text = None if (t is not None or v is None) else repr(v)[:20000]
    return [t, text, _nm7_figures()]

def _nm7_missing(src, wanted):
    import importlib.util
    from pyodide.code import find_imports
    return [m for m in find_imports(src) if m in wanted and m not in sys.modules and importlib.util.find_spec(m) is None]
`;
