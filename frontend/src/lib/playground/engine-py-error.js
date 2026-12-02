// Python error text for the playground's output (used by the Python engine, engine-py.js).

/** A Python error without Pyodide's own frames: from the visitor's code ("<exec>") on. */
export function pythonError(msg) {
  const lines = String(msg).split('\n');
  const first = lines.findIndex((l) => l.includes('File "<exec>"'));
  return (first > 0 ? ['Traceback (most recent call last):', ...lines.slice(first)] : lines).join('\n').trim();
}
