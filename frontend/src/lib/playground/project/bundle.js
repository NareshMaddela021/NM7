// Project mode: turns a project's files into one job for the existing engines (lib/playground/engines.js), so a
// project runs in the same locked-down worker or sandboxed preview frame as a snippet (nothing new runs the code):
//   javascript  every .js file becomes a module (import / export, or require / module.exports); main.js runs first
//   python      the files are written into Python's own in-memory folder and main.py runs, so imports work
//   web         index.html with its <link rel="stylesheet"> and <script src> files put inline
// Limits (said on the page): JavaScript modules are the project's own files only (no npm packages); Python imports
// the project's files and the packages the playground has (NumPy, pandas, Matplotlib, scikit-learn).

/** "./lib/util" from "src/main.js" -> "src/lib/util.js" (or '' if it isn't a project file). */
export function resolve(from, spec, paths) {
  if (!spec.startsWith('./') && !spec.startsWith('../')) return '';
  const parts = from.split('/').slice(0, -1);
  for (const s of spec.split('/')) {
    if (s === '..') { if (!parts.length) return ''; parts.pop(); } else if (s !== '.' && s) parts.push(s);
  }
  const p = parts.join('/');
  return [p, `${p}.js`, `${p}/index.js`].find((x) => paths.has(x)) || '';
}

/** One JavaScript program from the project's .js files (ES modules turned into CommonJS by Sucrase first). */
export function bundleJs(files, toCommonJs, entry = 'main.js') {
  const js = files.filter((f) => f.path.endsWith('.js'));
  if (!js.some((f) => f.path === entry)) throw new Error(`The project needs a ${entry} file to run.`);
  const paths = new Set(js.map((f) => f.path));
  const mods = js.map((f) => `${JSON.stringify(f.path)}: function (module, exports, require) {\n${toCommonJs(f.text, f.path)}\n}`).join(',\n');
  return `const __nm7Paths = new Set(${JSON.stringify([...paths])});
const __nm7Mods = {
${mods}
};
const __nm7Cache = {};
const resolve = ${resolve.toString()};
function __nm7Require(from) {
  return (spec) => {
    const p = resolve(from, spec, __nm7Paths);
    if (!p) throw new Error("Cannot find module '" + spec + "' (only the project's own files can be imported)");
    if (!__nm7Cache[p]) {
      const module = { exports: {} };
      __nm7Cache[p] = module;
      __nm7Mods[p](module, module.exports, __nm7Require(p));
    }
    return __nm7Cache[p].exports;
  };
}
__nm7Require('')(${JSON.stringify(`./${entry}`)});
`;
}

/** Lines of Python that write the project's files, then run main.py as __main__ (tracebacks show the project's own
 * file names). The imports of every file are listed in a block that never runs, so the engine loads the packages
 * any file needs (it looks at the code it is given). `root` is a Python expression for the folder (on the server's
 * sandbox: a fresh temporary folder). */
export function bundlePython(files, entry = 'main.py', root = '"/home/pyodide/project"') {
  if (!files.some((f) => f.path === entry)) throw new Error(`The project needs a ${entry} file to run.`);
  const imports = new Set();
  for (const f of files) {
    if (!f.path.endsWith('.py')) continue;
    for (const m of f.text.matchAll(/^[ \t]*(?:import[ \t]+([A-Za-z_][\w]*)|from[ \t]+([A-Za-z_][\w]*)[\w.]*[ \t]+import)/gm)) imports.add(m[1] || m[2]);
  }
  const data = JSON.stringify(Object.fromEntries(files.map((f) => [f.path, f.text])));
  return `if False:  # the packages the project's files import (never runs)
${[...imports].map((m) => `    import ${m}`).join('\n') || '    pass'}
import json as _j, os as _o, sys as _s, runpy as _r, traceback as _t
_root = ${root}
for _p, _x in _j.loads(${JSON.stringify(data)}).items():
    _f = _o.path.join(_root, _p)
    _o.makedirs(_o.path.dirname(_f), exist_ok=True)
    with open(_f, "w") as _h:
        _h.write(_x)
_o.chdir(_root)
_s.path.insert(0, _root)
try:
    _r.run_path(${JSON.stringify(entry)}, run_name="__main__")
except SystemExit:
    pass
except BaseException as _e:
    _tb = _t.extract_tb(_e.__traceback__)
    _own = [f for f in _tb if f.filename.startswith(_root) or f.filename == ${JSON.stringify(entry)}]
    _lines = ["Traceback (most recent call last):"] + [f'  File "{f.filename.replace(_root + "/", "")}", line {f.lineno}, in {f.name}' + (chr(10) + "    " + f.line if f.line else "") for f in _own]
    raise RuntimeError(chr(10).join(_lines + [f"{type(_e).__name__}: {_e}"])) from None
`;
}

const LINK = /<link\b[^>]*\bhref\s*=\s*["']([^"']+)["'][^>]*>/gi;
const SCRIPT = /<script\b([^>]*)\bsrc\s*=\s*["']([^"']+)["']([^>]*)>\s*<\/script>/gi;

/** index.html with the project's CSS and JS files put inline (other links are left as they are; the preview frame
 * can't load anything from the network anyway). */
export function bundleWeb(files, entry = 'index.html') {
  const byPath = new Map(files.map((f) => [f.path, f.text]));
  const html = byPath.get(entry);
  if (html === undefined) throw new Error(`The project needs an ${entry} file to open.`);
  const local = (href) => {
    const clean = href.replace(/^\.\//, '').split(/[?#]/)[0];
    return byPath.has(clean) ? byPath.get(clean) : null;
  };
  return html
    .replace(LINK, (tag, href) => {
      if (!/rel\s*=\s*["']?stylesheet/i.test(tag)) return tag;
      const css = local(href);
      return css === null ? tag : `<style>${css.replace(/<\/(style)/gi, '<\\/$1')}</style>`;
    })
    .replace(SCRIPT, (tag, a, src, b) => {
      const js = local(src);
      return js === null ? tag : `<script${`${a}${b}`.replace(/\s+/g, ' ').trimEnd()}>${js.replace(/<\/(script)/gi, '<\\/$1')}</script>`;
    });
}
