// Project mode: the project's own test cases, run in the browser in ONE engine run (Python loads once): for each
// test, the input box is the test's input and what the program prints is compared with the expected output. Hidden
// tests of someone else's published project are not here: they run on the server (checks.py), only the score comes
// back. Output is compared like the server does (lib: sameOutput): trailing spaces and blank lines at the end don't
// count.
import { bundleJs, bundlePython } from './bundle';

export const MARK = '__nm7_test__';

export function sameOutput(got, want) {
  const norm = (s) => {
    const lines = String(s ?? '').replace(/\r\n/g, '\n').split('\n').map((l) => l.trimEnd());
    while (lines.length && !lines[lines.length - 1]) lines.pop();
    return lines.join('\n');
  };
  return norm(got) === norm(want);
}

/** A JavaScript program that runs the project once per test (fresh modules each time) and prints one marked JSON
 * line per test: { i, out, err }. */
export function jsTests(files, tests, toCommonJs) {
  const program = bundleJs(files, toCommonJs);
  return `const __nm7T = ${JSON.stringify(tests.map((t) => t.stdin))};
const __nm7Log = console.log;
for (let __i = 0; __i < __nm7T.length; __i++) {
  const __lines = String(__nm7T[__i]).split('\\n');
  let __at = 0;
  const __out = [];
  const __s = (a) => a.map((x) => (typeof x === 'string' ? x : (() => { try { return JSON.stringify(x); } catch { return String(x); } })())).join(' ');
  const readLine = () => (__at < __lines.length ? __lines[__at++] : null);
  const prompt = readLine;
  const console = { log: (...a) => __out.push(__s(a)), info: (...a) => __out.push(__s(a)), warn: () => {}, error: () => {}, debug: () => {}, table: () => {} };
  let __err = '';
  try { (function () { ${program} })(); } catch (e) { __err = e instanceof Error ? e.name + ': ' + e.message : String(e); }
  __nm7Log(${JSON.stringify(MARK)} + JSON.stringify({ i: __i, out: __out.join('\\n'), err: __err }));
}
`;
}

/** The same for Python: main.py runs once per test with that input; prints one marked JSON line per test. */
export function pyTests(files, tests, root) {
  const setup = bundlePython(files, 'main.py', root).split('\n_o.chdir(_root)')[0]; // write the files, don't run main.py yet
  return `${setup}
_o.chdir(_root)
_s.path.insert(0, _root)
import io as _io, contextlib as _c
_real_out = _s.stdout
for _i, _in in enumerate(_j.loads(${JSON.stringify(JSON.stringify(tests.map((t) => t.stdin)))})):
    for _m in [m for m, v in list(_s.modules.items()) if getattr(v, "__file__", "") and str(v.__file__).startswith(_root)]:
        del _s.modules[_m]  # fresh project modules for every test
    _buf = _io.StringIO()
    _err = ""
    _s.stdin = _io.StringIO(_in)
    try:
        with _c.redirect_stdout(_buf):
            _r.run_path("main.py", run_name="__main__")
    except SystemExit:
        pass
    except BaseException as _e:
        _err = f"{type(_e).__name__}: {_e}"
    print(${JSON.stringify(MARK)} + _j.dumps({"i": _i, "out": _buf.getvalue(), "err": _err}), file=_real_out)
`;
}

/** The results from the run's output lines: [{ name, passed, got, expected, error }], one per test, in order. */
export function readResults(lines, tests) {
  const byI = {};
  for (const l of lines) {
    const t = String(l.text ?? l);
    const at = t.indexOf(MARK);
    if (at < 0) continue;
    try { const r = JSON.parse(t.slice(at + MARK.length)); byI[r.i] = r; } catch { /* not ours */ }
  }
  return tests.map((t, i) => {
    const r = byI[i];
    if (!r) return { name: t.name, passed: false, got: '', expected: t.expected, error: 'Did not finish' };
    return { name: t.name, passed: !r.err && sameOutput(r.out, t.expected), got: r.out, expected: t.expected, error: r.err || '' };
  });
}

/** Output lines without the test markers (what to show as plain output). */
export const plainLines = (lines) => lines.filter((l) => !String(l.text ?? '').includes(MARK));
