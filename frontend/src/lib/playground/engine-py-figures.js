// Python run by engine-py.js around the visitor's code, for Matplotlib charts and two warnings that are not theirs.
//
// SETUP defines _nm7_setup(emit, code); the engine calls it after the packages have loaded and before the code runs:
//   - Matplotlib draws with Agg through a tiny backend of ours whose show() turns every open figure into a PNG
//     (base64), hands each to emit() (-> a picture in the output, in order with the printed lines) and closes them.
//     So plt.show() shows the chart where it is called, and the engine calls _nm7.show() once more after the code for
//     figures that were never shown: nothing is drawn twice. At most MAX_CHARTS pictures per run.
//   - Two warnings are hidden for the whole run, matched by category and message, because Matplotlib in the browser
//     prints them for every chart and nothing in the visitor's code causes them:
//       "FigureCanvasAgg is non-interactive, and thus cannot be shown" (fig.show(), or plt.show() on plain Agg)
//       "The x/y parameter as float was deprecated in Matplotlib 3.10" (Pyodide's Matplotlib is built with pybind11
//        3, whose float converter also takes ints, so Agg warns while drawing any text, scatter or plot)
//     Every other warning, the visitor's own warnings.warn(...) included, still shows.
//   - The big packages the code imports (NumPy, pandas, Matplotlib, SciPy, scikit-learn) are imported here, before
//     the time limit starts, so that a first `import sklearn` does not eat the visitor's seconds.
export const MAX_CHARTS = 10;

export const SETUP = `
def _nm7_setup(emit, code=""):
    import sys, os, types, warnings, tempfile, importlib, ast
    m = types.ModuleType("_nm7")
    m.left = ${MAX_CHARTS}

    def quiet():
        warnings.filterwarnings("ignore", message=r"FigureCanvasAgg is non-interactive, and thus cannot be shown", category=UserWarning)
        warnings.filterwarnings("ignore", message=r"The [xy] parameter as float was deprecated in Matplotlib 3\\.10", category=DeprecationWarning)

    def show(*args, **kwargs):
        plt = sys.modules.get("matplotlib.pyplot")
        if plt is None:
            return
        import io, base64
        for n in plt.get_fignums():
            if m.left <= 0:
                break
            buf = io.BytesIO()
            with warnings.catch_warnings():
                quiet()
                plt.figure(n).savefig(buf, format="png", dpi=96, bbox_inches="tight")
            m.left -= 1
            emit(base64.b64encode(buf.getvalue()).decode())
        plt.close("all")

    m.quiet, m.show = quiet, show
    sys.modules["_nm7"] = m
    where = tempfile.mkdtemp()
    with open(os.path.join(where, "_nm7_backend.py"), "w") as f:
        f.write(
            "from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas\\n"
            "from matplotlib.backend_bases import FigureManagerBase as FigureManager\\n"
            "import _nm7\\n"
            "def show(*args, **kwargs):\\n"
            "    _nm7.show()\\n"
        )
    sys.path.append(where)
    os.environ["MPLBACKEND"] = "module://_nm7_backend"
    quiet()

    try:
        tree = ast.parse(code)
    except Exception:
        return
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names.add(node.module)
            names.update(node.module + "." + a.name for a in node.names)
    for name in sorted(names):
        if name.split(".")[0] in ("numpy", "pandas", "matplotlib", "scipy", "sklearn"):
            try:
                importlib.import_module(name)
            except Exception:
                pass
`;

// after the code: the figures that plt.show() did not already show
export const AFTER = '__import__("_nm7").show()';
