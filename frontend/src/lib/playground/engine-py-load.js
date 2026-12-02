// While Pyodide loads the packages the code imports, it reports "Loading joblib, numpy, scikit-learn, scipy, ..."
// (sorted package names, helpers included). loadingNames() turns that into the names a learner knows, for the
// "Loading scikit-learn (first time only)" line: the main packages with their usual spelling, helpers left out.
// A package that is not in the list (say sympy) is shown by its own name. Anything else Pyodide says -> null.
const FRIENDLY = { numpy: 'NumPy', pandas: 'pandas', matplotlib: 'Matplotlib', scipy: 'SciPy', 'scikit-learn': 'scikit-learn' };

export function loadingNames(message) {
  const m = /^Loading (.+)$/.exec(String(message ?? '').trim());
  if (!m) return null;
  const all = m[1].split(',').map((s) => s.trim()).filter(Boolean);
  const main = Object.keys(FRIENDLY).filter((k) => all.some((n) => n.toLowerCase() === k)).map((k) => FRIENDLY[k]);
  return main.length ? main : all.length ? all : null;
}
