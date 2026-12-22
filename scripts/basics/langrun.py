"""Programming basics: runs a C, C++, Java or JavaScript program on test inputs, the way the app runs it.

  C, C++, Java  compiled and run with the same compilers and flags as Nm7's code runner (runner/packages.txt: gcc and
                Java 15): gcc -std=c11 -lm, g++ -std=c++17, javac --release 15 (so a newer Java feature fails here
                too). Each test runs as its own process in a fresh folder holding the problem's files, with the test's
                input on stdin. In the app the runner gets the program once per test (backend/app/runner, "cases").
  JavaScript    run twice: with the browser's own harness (frontend/src/lib/coding/harnessStdioJs.js, the code the
                problem page runs in a web worker), and with real Node in a fresh folder. Both must print the same,
                so the in-browser fs / console shims can never drift from Node.

Files: a C or C++ program gets them from a constructor function put before the code (with #line 1, so error lines
stay right); a Java program gets them from a call put at the start of main, on main's own line (lines stay right).
The app does the same before it sends a program to the runner (frontend/src/lib/coding/runner.js, withFiles), so CI
and the runner see the same program.

Results are cached by a hash of the language, the compiler versions, the code, the inputs and the files
(NM7_BASICS_CACHE, default ~/.cache/nm7-basics; CI keeps it between runs with actions/cache), so only changed programs
are compiled again. Compiling happens in a temporary folder that is removed straight away (TMPDIR picks where).
Standard library only.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN_JS = HERE / "run_js.mjs"
PROMPT_SHIM = HERE / "prompt_shim.cjs"  # prompt() for real Node, the same as the page's harness
LANGS = ("c", "cpp", "java", "javascript")
NAMES = {"python": "Python", "c": "C", "cpp": "C++", "java": "Java", "javascript": "JavaScript"}
TIMEOUT = 10  # seconds per test, like the runner
MAX_OUT = 1_000_000  # characters of output kept; a program that prints more is stopped
STARTERS = set()  # (lang, code) of Fix it / Change it starters (see run)
COMPILE_TIMEOUT = 60


def _env():
    env = {"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", "/tmp"), "LANG": "C.UTF-8"}
    for k in ("JAVA_HOME", "TMPDIR"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    return env  # never JAVA_TOOL_OPTIONS: the JVM would print "Picked up ..." on stderr


@lru_cache(maxsize=None)
def versions():
    def first(cmd):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=30, env=_env())
            return (r.stdout + r.stderr).strip().splitlines()[0]
        except (OSError, subprocess.SubprocessError, IndexError):
            return "missing"

    return {"c": first(["gcc", "--version"]), "cpp": first(["g++", "--version"]), "java": first(["javac", "-version"]),
            "javascript": first(["node", "--version"])}  # fmt: skip


def missing_tools():
    return [lang for lang, v in versions().items() if v == "missing"]


# ---------- files for the compiled languages (the same text as runner.js withFiles) ----------


def _c_str(s):
    return json.dumps(s)  # a JSON string is a valid C / Java string literal for ASCII text


def with_files(lang, code, files):
    """The program the runner gets when the problem has files: they are written before main runs."""
    if not files:
        return code
    if lang in ("c", "cpp"):
        body = "".join(f"nm7_put({_c_str(n)}, {_c_str(t)}); " for n, t in files.items())
        pre = ("#include <stdio.h>\n"
               "static void nm7_put(const char *n, const char *t) { FILE *f = fopen(n, \"w\"); if (f) { fputs(t, f); fclose(f); } }\n"
               f"__attribute__((constructor)) static void nm7_files(void) {{ {body}}}\n#line 1\n")  # fmt: skip
        return pre + code
    if lang == "java":
        m = re.search(r"static\s+void\s+main\s*\([^)]*\)\s*(throws\s+[\w.,\s]+)?\{", code)
        if not m:
            return code
        body = "".join(f"put({_c_str(n)}, {_c_str(t)}); " for n, t in files.items())
        tail = ("\nclass Nm7Files {\n    static void put(String n, String t) { try (java.io.FileWriter w = new java.io.FileWriter(n)) { w.write(t); } "
                "catch (java.io.IOException e) { throw new RuntimeException(e); } }\n"
                f"    static void write() {{ {body}}}\n}}\n")  # fmt: skip
        return code[: m.end()] + " Nm7Files.write();" + code[m.end() :] + tail
    return code


def java_main_first(code):
    """The runner may start a Java file at its first class, so public class Main must come first."""
    names = re.findall(r"^(?:public\s+|final\s+|abstract\s+)*(?:class|interface|enum)\s+(\w+)", code, re.M)
    return bool(names) and names[0] == "Main"


# ---------- running ----------


def _cache_dir():
    d = os.environ.get("NM7_BASICS_CACHE") or str(Path.home() / ".cache" / "nm7-basics")
    return Path(d)


def _key(lang, code, inputs, files):
    blob = json.dumps([lang, versions()[lang], code, list(inputs), files or {}, 3], sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def _limit(text):
    return text[-600:].strip()


def _small_files():
    """No file the program writes (its output included) may grow past a few MB: disk space is precious."""
    import resource

    resource.setrlimit(resource.RLIMIT_FSIZE, (4 * MAX_OUT, 4 * MAX_OUT))


def _run_proc(cmd, stdin, cwd):
    """Runs one test with the time limit; output goes to files so an endless print cannot fill the memory."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=out, stderr=err, cwd=cwd, env=_env(), preexec_fn=_small_files)
        try:
            p.communicate(stdin.encode(), timeout=TIMEOUT)
            timed_out = False
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            timed_out = True
        except BrokenPipeError:
            p.wait()
            timed_out = False
        out.seek(0)
        stdout = out.read(MAX_OUT + 1).decode("utf-8", "replace")
        err.seek(0)
        stderr = err.read(20000).decode("utf-8", "replace")
    if timed_out:
        return {"out": "", "error": f"took longer than {TIMEOUT} seconds"}
    if len(stdout) > MAX_OUT:
        return {"out": stdout[:MAX_OUT], "error": "printed too much"}
    if p.returncode != 0:
        why = f"exit code {p.returncode}" if p.returncode > 0 else f"killed by signal {-p.returncode}"
        return {"out": stdout, "error": f"{why}: {_limit(stderr)}"}
    return {"out": stdout, "error": ""}


def _per_test(work, files, cmd, inputs):
    rows = []
    for k, text in enumerate(inputs):
        cwd = Path(work) / f"t{k}"
        cwd.mkdir()
        for name, t in (files or {}).items():
            (cwd / name).write_text(t, encoding="utf-8")
        rows.append(_run_proc(cmd, text, cwd))
    return rows


def _compiled(lang, code, inputs, files):
    src = with_files(lang, code, files)
    work = tempfile.mkdtemp(prefix="nm7b-")
    try:
        if lang == "java":
            if not java_main_first(code):
                return {"error": "public class Main must be the first class in the file"}
            (Path(work) / "Main.java").write_text(src, encoding="utf-8")
            cc = ["javac", "--release", "15", "-encoding", "UTF-8", "-nowarn", "-d", "out", "Main.java"]
            run = ["java", "-Xshare:auto", "-XX:TieredStopAtLevel=1", "-cp", str(Path(work) / "out"), "Main"]
        else:
            name = "main.c" if lang == "c" else "main.cpp"
            (Path(work) / name).write_text(src, encoding="utf-8")
            cc = ["gcc", "-std=c11", "-o", "prog", name, "-lm"] if lang == "c" else ["g++", "-std=c++17", "-o", "prog", name]
            run = [str(Path(work) / "prog")]
        try:
            r = subprocess.run(cc, capture_output=True, text=True, timeout=COMPILE_TIMEOUT, cwd=work, env=_env())
        except subprocess.TimeoutExpired:
            return {"error": "the compiler took too long"}
        if r.returncode != 0:
            return {"error": "does not compile: " + _limit(r.stderr + r.stdout)}
        return _per_test(work, files, run, inputs)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _javascript(code, inputs, files):
    job = json.dumps({"code": code, "cases": [{"in": i, **({"files": files} if files else {})} for i in inputs]})
    try:
        r = subprocess.run(["node", str(RUN_JS)], input=job, capture_output=True, text=True, timeout=TIMEOUT * 3, env=_env())
    except subprocess.TimeoutExpired:
        return {"error": "the browser harness took too long"}
    if r.returncode != 0:
        return {"error": "the browser harness failed: " + _limit(r.stderr)}
    data = json.loads(r.stdout)
    if "error" in data:
        return {"error": data["error"]}
    harness = data["tests"]
    work = tempfile.mkdtemp(prefix="nm7b-")
    try:
        (Path(work) / "main.js").write_text(code, encoding="utf-8")
        real = _per_test(work, files, ["node", "--require", str(PROMPT_SHIM), str(Path(work) / "main.js")], inputs)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    rows = []
    for h, n in zip(harness, real):
        if not h["error"] and not n["error"] and h["out"] != n["out"]:
            rows.append({"out": h["out"], "error": f"the page prints {h['out']!r} but Node prints {n['out']!r}"})
        else:
            rows.append({"out": h["out"], "error": h["error"] or n["error"]})
    return rows


def run(lang, code, inputs, files=None, cache=True):
    """[{out, error}] per input, or {"error": ...} when the program does not compile (or start)."""
    inputs = list(inputs)
    key = _key(lang, code, inputs, files)
    path = _cache_dir() / key[:2] / f"{key}.json"
    if cache and path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            pass
    res = _javascript(code, inputs, files) if lang == "javascript" else _compiled(lang, code, inputs, files)
    timed_out = isinstance(res, list) and any("took longer" in r["error"] for r in res)
    # a slow machine is never remembered as a failure, except for a starter, which is meant to fail (often by never
    # ending) and would otherwise cost the full time limit on every build
    if cache and (not timed_out or (lang, code) in STARTERS):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(res), encoding="utf-8")
    return res
