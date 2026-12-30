// The Python that runs a whole-program answer (Programming basics): the code runs once per test, with the test's
// input fed to input() / sys.stdin, in a fresh empty folder (with the problem's files written into it first), and
// everything it prints is sent back as text. The browser compares it with the expected output (stdio.js), so the
// comparison has one home. The same Python runs in CI: scripts/basics/build.py reads it out of this file and checks
// every reference solution with it, so the browser and CI can never disagree about what a program prints.
//   _nm7_stdio(code, cases_json) -> JSON text of { error } (the code does not compile) or
//                                   { tests: [{ out, error }] }
// cases_json: [{"in": "the input text", "files": {"name.txt": "text"}, "outFile": "name.txt"}]. With outFile (a program
// that writes a file, PLAN PY 10.2), the file is read back after the run and added to the output under a line
// "--- name.txt ---", so it is checked like printed text; a missing file is an error. input() never prints its prompt here, so
// input("Enter a number: ") and input() read the same; asking for more input than the test gives is an EOFError.
// A program that calls exit() or sys.exit() just ends. Output is capped (a loop that never ends fills it quickly).
// With "ai" (the Prompt engineering course, Chapter 7: [{"when": ["word", ...], "say": "reply"}]) the program can call
// ask_ai(prompt): a stub that returns the first reply whose words all appear in the prompt (any case), else NO_MATCH.
// No AI is called and nothing leaves the browser.
// A problem with "packages" (the Data analysis course: ["pandas"]; the Machine learning course: ["numpy", "pandas",
// "scikit-learn"]) has them loaded before the program runs (engine-coding.js), from the packages nm7.si hosts
// (scripts/fetch-engines.mjs), then PACKAGE_SETUP runs once so what pandas prints is the same everywhere: a fixed
// width and fixed limits, not the size of a terminal. scikit-learn's setup imports the parts the course uses, so
// that time is spent while the engine loads, not inside a test's time limit.
/** The packages a course problem may ask for (anything else is ignored). */
export const RUN_PACKAGES = ['pandas', 'numpy', 'scikit-learn'];
/** The module a program imports for each package (import sklearn for scikit-learn). */
export const PACKAGE_MODULES = { pandas: 'pandas', numpy: 'numpy', 'scikit-learn': 'sklearn' };
/** Python run once after a problem's packages load (and before the CI checker's runs, lib/dacourse/solutions.test.js
 *  and lib/mlcourse/solutions.test.js). */
export const PACKAGE_SETUP = {
  pandas: String.raw`
import pandas as _nm7_pd
_nm7_pd.set_option("display.width", 100)
_nm7_pd.set_option("display.max_columns", 20)
_nm7_pd.set_option("display.max_rows", 60)
_nm7_pd.set_option("display.max_colwidth", 50)
del _nm7_pd
`,
  numpy: String.raw`
import numpy as _nm7_np
del _nm7_np
`,
  'scikit-learn': String.raw`
import sklearn.linear_model, sklearn.preprocessing, sklearn.model_selection, sklearn.metrics, sklearn.pipeline
`,
};
export const HARNESS_STDIO = String.raw`
import io as _nm7_io, json as _nm7_json, os as _nm7_os, sys as _nm7_sys, tempfile as _nm7_tmp, traceback as _nm7_tb

_NM7_OUT_LIMIT = 200000

class _Nm7Out(_nm7_io.StringIO):
    def write(self, s):
        if self.tell() > _NM7_OUT_LIMIT:
            raise RuntimeError("Your code printed too much (over 200,000 characters). Look for a loop that never ends.")
        return super().write(s)

def _nm7_swhere(e):
    if isinstance(e, SyntaxError):
        return "Line " + str(e.lineno) + ": " + type(e).__name__ + ": " + str(e.msg)
    tail = _nm7_tb.format_exception_only(type(e), e)[-1].strip()
    mine = [f for f in _nm7_tb.extract_tb(e.__traceback__) if f.filename == "<code>"]
    return ("Line " + str(mine[-1].lineno) + ": " + tail) if mine else tail

_NM7_AI_NO_MATCH = "(The practice AI did not understand this prompt. Check the words your prompt uses.)"

def _nm7_ai(rules):
    def ask_ai(prompt):
        if not isinstance(prompt, str):
            raise TypeError("ask_ai() needs the prompt as text, for example ask_ai(\"Write a notice\")")
        low = prompt.lower()
        for rule in rules:
            if all(str(w).lower() in low for w in rule.get("when") or []):
                return str(rule.get("say") or "")
        return _NM7_AI_NO_MATCH
    return ask_ai

def _nm7_stdio(code, cases_json):
    try:
        compiled = compile(code, "<code>", "exec")
    except SyntaxError as e:
        return _nm7_json.dumps({"error": _nm7_swhere(e)})
    results = []
    real_out, real_in = _nm7_sys.stdout, _nm7_sys.stdin
    home = _nm7_os.getcwd()
    for case in _nm7_json.loads(cases_json):
        buf = _Nm7Out()
        src = _nm7_io.StringIO(str(case.get("in") or "").replace("\r\n", "\n"))

        def _input(prompt="", _src=src):
            line = _src.readline()
            if not line:
                raise EOFError("your code asked for more input than this test gives (input() found no more lines)")
            return line[:-1] if line.endswith("\n") else line

        row = {"out": "", "error": ""}
        work = None
        try:
            work = _nm7_tmp.mkdtemp(prefix="nm7-")
            _nm7_os.chdir(work)
            for name, text in (case.get("files") or {}).items():
                with open(name, "w", encoding="utf-8") as f:
                    f.write(text)
            # a module file in the folder (helpers.py) imports fresh in each test, from this folder
            _nm7_sys.path.insert(0, work)
            for name in (case.get("files") or {}):
                if name.endswith(".py"):
                    _nm7_sys.modules.pop(name[:-3], None)
            _nm7_sys.stdout, _nm7_sys.stdin = buf, src
            try:
                env = {"__name__": "__main__", "input": _input}
                if case.get("ai") is not None:
                    env["ask_ai"] = _nm7_ai(case.get("ai"))
                exec(compiled, env)
            except SystemExit:
                pass
            want = case.get("outFile")
            if want:
                _nm7_sys.stdout = real_out
                if not _nm7_os.path.isfile(want):
                    raise FileNotFoundError("your program did not make the file " + str(want))
                with open(want, encoding="utf-8") as f:
                    made = f.read()
                if buf.getvalue() and not buf.getvalue().endswith("\n"):
                    buf.write("\n")
                buf.write("--- " + str(want) + " ---\n" + made)
        except RecursionError:
            row["error"] = "RecursionError: too many calls inside calls (is there a base case?)"
        except BaseException as e:
            row["error"] = _nm7_swhere(e)
        finally:
            _nm7_sys.stdout, _nm7_sys.stdin = real_out, real_in
            _nm7_os.chdir(home)
            if work in _nm7_sys.path:
                _nm7_sys.path.remove(work)
            if work:
                for mod_name, mod in list(_nm7_sys.modules.items()):
                    if str(getattr(mod, "__file__", "") or "").startswith(work):
                        _nm7_sys.modules.pop(mod_name, None)
        row["out"] = buf.getvalue()[:20000]
        results.append(row)
    return _nm7_json.dumps({"tests": results})
`;
