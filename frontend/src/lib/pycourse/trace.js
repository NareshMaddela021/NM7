// Python course (PLAN PY): the step-through's recorder. A lesson (content/courses/py/lessons/<id>.json) names its
// example programs (programs.main, and programs.trap for the common-mistake step: the same program with one line
// wrong) and, per step, which recorded moments it plays (trace: [from, to], reveal: [from, to] for a guess's answer).
// TRACER runs a program in python3 line by line (sys.settrace) and records a snapshot after every line it runs: the
// line (key L<n>), the values of the program's names (the tracker) and the screen (a console view: what print showed,
// and the error message when it stops on one). So the step-through shows what Python really does.
// scripts/py-steps.mjs fills the lesson files; steps.test.js runs them again and checks they match.
// Chapter 0 has no Python: its steps carry their pictures by hand (frames written in the file, nothing to run).

export const TRACER = String.raw`
import sys, json, io, types
src = json.loads(sys.stdin.read())
code, given = src["code"], src.get("input", "")
# PLAN PY Chapter 10: the program's files, written into a fresh empty folder before it runs (as the browser does)
import os, tempfile
os.chdir(tempfile.mkdtemp(prefix="nm7-steps-"))
sys.path.insert(0, os.getcwd())  # a module file given with the program (11.4) imports from here
for _name, _text in (src.get("files") or {}).items():
    with open(_name, "w", encoding="utf-8") as _f:
        _f.write(_text)
LIMIT = 300
frames, shown, out = [], [], io.StringIO()

def value(v):
    if isinstance(v, bool) or v is None or isinstance(v, (int, str)):
        return v
    if isinstance(v, float):
        return repr(round(v, 6))  # as Python shows it: 75.0 stays 75.0 (a JSON number would lose the .0)
    if isinstance(v, (list, tuple)):
        return [value(x) for x in v]
    if isinstance(v, io.IOBase):  # an open file: its name and what it is open for, not <_io.TextIOWrapper ...>
        if v.closed:
            return "file " + str(getattr(v, "name", "")) + " (closed)"
        mode = str(getattr(v, "mode", "r"))
        how = "adding to" if "a" in mode else "writing" if "w" in mode else "reading"
        return "file " + str(getattr(v, "name", "")) + " (open for " + how + ")"
    if hasattr(v, "__dict__") and not isinstance(v, (types.ModuleType, types.FunctionType, type, BaseException)):
        # an object of the student's own class (Chapter 12): its class and fields, never <... object at 0x7f...>
        cls = type(v)
        if cls.__str__ is not object.__str__:
            return str(v)
        fields = ", ".join(k + "=" + repr(x) for k, x in vars(v).items() if not k.startswith("_"))
        return cls.__name__ + "(" + fields + ")"
    return repr(v)

def names(f):
    seen = f.f_locals
    top = getattr(getattr(f, "f_code", None), "co_name", "<module>") == "<module>" and hasattr(f, "f_globals")
    if top:
        # the program's own variables (f_globals, the same in every Python), then a list comprehension's loop name while
        # it runs (Python 3.12 and 3.13 differ in what f_locals gives inside one, so it never decides alone)
        seen = dict(f.f_globals)
        for k, v in f.f_locals.items():
            if k not in seen:
                seen[k] = v
    return [[k, value(v)] for k, v in seen.items()
            if not k.startswith("__") and not isinstance(v, (types.ModuleType, types.FunctionType, type))
            and not (top and k in ("input",))]

def screen():
    text = out.getvalue()
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    return lines

state = {"prev": None}
def snap(line, f, error=None):
    if len(frames) >= LIMIT:
        raise RuntimeError("too many steps")
    lines = screen()
    v = {"kind": "console", "name": "screen", "lines": lines}
    if lines and len(lines) > (frames[-1]["shown"] if frames else 0):
        v["cur"] = len(lines) - 1
    if error:
        v["error"] = error
    frames.append({"line": "L%d" % line, "vars": names(f), "checks": 0, "views": [v], "shown": len(lines)})

def tracer(f, event, arg):
    if f.f_code.co_filename != "<lesson>":
        return tracer
    if event == "line":
        if state["prev"] is not None and f.f_code.co_name == "<module>":
            snap(state["prev"], f)
        if f.f_code.co_name == "<module>":
            state["prev"] = f.f_lineno
            state["exc"] = False  # a caught error (try/except, 9.2) is over once the program goes on to a line
    elif event == "exception" and f.f_code.co_name == "<module>":
        state["exc"] = True
    elif event == "return" and f.f_code.co_name == "<module>" and state["prev"] is not None and not state.get("exc"):
        snap(state["prev"], f)
        state["prev"] = None
    return tracer

def _input(prompt=""):
    out.write(str(prompt))
    line = sys.stdin.readline()
    if not line:
        raise EOFError("EOF when reading a line")
    out.write(line if line.endswith("\n") else line + "\n")  # the screen shows what was typed, as a terminal does
    return line.rstrip("\n")

import builtins
g = {"__name__": "__main__", "__builtins__": {**vars(builtins), "input": _input}}
sys.stdin = io.StringIO(given)
real = sys.stdout
sys.stdout = out
error = None
try:
    compiled = compile(code, "<lesson>", "exec")
    sys.settrace(tracer)
    try:
        exec(compiled, g)
    finally:
        sys.settrace(None)
except SyntaxError as e:
    error = ("SyntaxError", e.msg, e.lineno or 1)
except Exception as e:
    tb = e.__traceback__
    line = state["prev"] or 1
    while tb is not None:
        if tb.tb_frame.f_code.co_filename == "<lesson>":
            line = tb.tb_lineno
        tb = tb.tb_next
    error = (type(e).__name__, str(e), line)
sys.stdout = real
if error:
    class F:
        f_locals = {k: v for k, v in g.items() if k != "__builtins__"}
    snap(error[2], F, "Line %d: %s: %s" % (error[2], error[0], error[1]))
for f in frames:
    del f["shown"]
print(json.dumps({"frames": frames, "output": out.getvalue(), "error": error and list(error)}))
`;

/** The code panel's lines for a program: [['L1', text], ...]. */
export const codeKeys = (code) => String(code).replace(/\n+$/, '').split('\n').map((t, k) => [`L${k + 1}`, t]);

/** The two lines that differ between a program and its trap (the common mistake): { key, text } of the trap's line. */
export function bugOf(main, trap) {
  const a = codeKeys(main);
  const b = codeKeys(trap);
  if (a.length !== b.length) throw new Error('a trap program has the same number of lines as the main program');
  const diff = a.map(([key, t], k) => [key, t, b[k][1]]).filter(([, x, y]) => x !== y);
  if (diff.length !== 1) throw new Error(`a trap program differs from the main program in exactly one line (now ${diff.length})`);
  return { key: diff[0][0], text: { python: diff[0][2] } };
}

/** A lesson with its recorded steps: code.python from programs.main, each step's frames (and revealFrames) from its
 *  run's trace, the mistake step's wrong line (bug). run(code, input, files) -> { frames } (python3, TRACER; files: { name: text } ready before it runs). Chapter 0
 *  lessons (no programs) are left as they are. */
export function fillPyLesson(lesson, run) {
  if (!lesson.programs?.main) return lesson;
  const traces = {};
  const traceOf = (name) => {
    if (!traces[name]) {
      const p = lesson.programs[name];
      if (!p) throw new Error(`${lesson.id}: no program "${name}"`);
      traces[name] = run(p.code, p.input || '', p.files || null).frames;
    }
    return traces[name];
  };
  const pick = (t, [a, b], what) => {
    if (!(Number.isInteger(a) && Number.isInteger(b) && a >= 0 && b >= a && b < t.length)) throw new Error(`${lesson.id}: ${what} [${a}, ${b}] is outside the run (0 to ${t.length - 1})`);
    return t.slice(a, b + 1);
  };
  const steps = lesson.steps.map((st) => {
    const { frames: _f, revealFrames: _r, bug: _b, ...rest } = st;
    const name = st.run || 'main';
    const t = traceOf(name);
    const out = { ...rest, frames: pick(t, st.trace, 'trace') };
    if (st.reveal) out.revealFrames = pick(t, st.reveal, 'reveal');
    if (name === 'trap') out.bug = bugOf(lesson.programs.main.code, lesson.programs.trap.code);
    return out;
  });
  return { ...lesson, code: { python: codeKeys(lesson.programs.main.code) }, steps };
}

/** The lesson file's text, as the generator writes it (one space indents, like the DSA lessons). */
export const pyLessonText = (lesson) => `${JSON.stringify(lesson, null, 1)}\n`;
