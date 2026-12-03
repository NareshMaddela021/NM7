// The Python side of the debugger (see trace.js): the visitor's code runs under sys.settrace in the playground's
// Python engine. Only the visitor's own lines ("<main>") are recorded, never Python's or a library's. Values are shown
// with repr(), cut to 60 characters; at most 15 variables a frame (modules, functions and classes left out).
import { END, MAX_STEPS, STEP } from './trace';

/** A block that never runs, listing the code's imports, so the engine loads those packages (it reads the code it is
 * given, and the visitor's code is inside a string here). */
export const importBlock = (code) => {
  const names = new Set([...String(code).matchAll(/^[ \t]*(?:import[ \t]+([A-Za-z_]\w*)|from[ \t]+([A-Za-z_]\w*)[\w.]*[ \t]+import)/gm)].map((m) => m[1] || m[2]));
  return `if False:\n${[...names].map((n) => `    import ${n}`).join('\n') || '    pass'}\n`;
};

export function pyTrace(code, maxSteps = MAX_STEPS) {
  return `${importBlock(code)}import sys as _s, json as _j, io as _io, traceback as _tb
_nm7_src = _j.loads(${JSON.stringify(JSON.stringify(code))})
_nm7_out = _io.StringIO()
_nm7_real = _s.stdout
_nm7_steps = []
_nm7_frames = {}
_nm7_skip = ("module", "function", "type", "builtin_function_or_method", "method")

class _Nm7Stop(BaseException):
    pass

def _nm7_show(v):
    try:
        r = repr(v)
    except Exception:
        r = "<?>"
    return r if len(r) <= 60 else r[:57] + "..."

def _nm7_vars(f):
    out = {}
    for k, v in list(f.f_locals.items()):
        if k.startswith("__") or type(v).__name__ in _nm7_skip:
            continue
        out[k] = _nm7_show(v)
        if len(out) >= 15:
            break
    return out

def _nm7_depth(f):
    d = 0
    f = f.f_back
    while f is not None:
        if f.f_code.co_filename == "<main>":
            d += 1
        f = f.f_back
    return d

def _nm7_tr(frame, event, arg):
    if frame.f_code.co_filename != "<main>":
        return None
    if event in ("line", "return", "exception"):
        if len(_nm7_steps) >= ${Number(maxSteps)}:
            raise _Nm7Stop()
        key = id(frame)
        now = _nm7_vars(frame)
        before = _nm7_frames.get(key, {})
        step = {"l": frame.f_lineno, "f": frame.f_code.co_name, "k": key, "e": event, "d": _nm7_depth(frame),
                "v": {k: v for k, v in now.items() if before.get(k) != v}, "x": [k for k in before if k not in now],
                "o": len(_nm7_out.getvalue())}
        _nm7_frames[key] = now
        _nm7_steps.append(step)
    return _nm7_tr

_nm7_end = {"stopped": False, "error": ""}
_s.stdout = _nm7_out
try:
    _s.settrace(_nm7_tr)
    exec(compile(_nm7_src, "<main>", "exec"), {"__name__": "__main__"})
except _Nm7Stop:
    _nm7_end["stopped"] = True
except BaseException as _e:
    _own = [f for f in _tb.extract_tb(_e.__traceback__) if f.filename == "<main>"]
    _nm7_end["error"] = "".join(f"Line {f.lineno}: " for f in _own[-1:]) + f"{type(_e).__name__}: {_e}"
finally:
    _s.settrace(None)
    _s.stdout = _nm7_real
print(_nm7_out.getvalue(), end="" if _nm7_out.getvalue().endswith(chr(10)) or not _nm7_out.getvalue() else chr(10))
for _st in _nm7_steps:
    print(${JSON.stringify(STEP)} + _j.dumps(_st))
print(${JSON.stringify(END)} + _j.dumps(_nm7_end))
`;
}
