// Python run after the user's code (engine-py.js): each open Matplotlib figure -> a PNG (base64), then all closed.
// Matplotlib 3.10 in Pyodide is built with pybind11 3, whose float converter also takes Python ints, so Agg's
// draw_text_image() reads the int positions it is given as floats and warns "The x parameter as float was deprecated
// in Matplotlib 3.10" for the text of every chart. Nothing in the user's code causes it, so only that one warning is
// silenced, and only while the figures are saved: every other warning still shows.
export const FIGURES = `
def _nm7_figures():
    import sys
    plt = sys.modules.get("matplotlib.pyplot")
    if plt is None:
        return []
    import io, base64, warnings
    from matplotlib import MatplotlibDeprecationWarning
    out = []
    for n in plt.get_fignums()[:10]:
        buf = io.BytesIO()
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message=r"The [xy] parameter as float", category=MatplotlibDeprecationWarning)
            plt.figure(n).savefig(buf, format="png", dpi=96, bbox_inches="tight")
        out.append(base64.b64encode(buf.getvalue()).decode())
    plt.close("all")
    return out
_nm7_figures()
`;
