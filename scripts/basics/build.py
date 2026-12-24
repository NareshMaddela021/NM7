"""Programming basics: checks every topic and writes the app's files (frontend/src/content/basics/).

Each topic is a Python source file, scripts/basics/topics/NN-<topic>.py, written with the helpers in kit.py:
NAME, LEARN (3 to 6 short lines), EXAMPLE (a runnable Python example), CHECKPOINT (5 questions) and PROBLEMS.
The builder runs every reference solution with the browser's own harness (frontend/src/lib/coding/harnessStdio.js,
read out of that file, so CI and the browser run programs the same way) and stores what it prints as the expected
output of each test. Nothing is written unless every check passes:

  - the topic has exactly its planned number of problems (TOPICS below; 471 in all) and 5 checkpoint questions;
  - every problem: a title, a task, exactly 2 hints and a common mistake; plain text with no links to other sites
    and no emoji or symbol characters (the app's noEmoji test); ASCII code; at most 8 tests;
  - the reference solution runs on every test without an error and prints something;
  - a program that reads input has at least 2 tests with different inputs; one that reads none has one test;
  - Fix it and Change it problems start from code that is not the solution and fails at least one test;
  - a "predict the output" checkpoint question is run, and exactly its right option is what the code prints;
  - the Learn box's example runs and prints something.

Levels follow the order inside a topic (easy to harder): the first 40% Easy, the next 40% Medium, the rest Hard.

  python3 scripts/basics/build.py                 # check every topic and write the app's files
  python3 scripts/basics/build.py hello-output    # one topic
  python3 scripts/basics/build.py --verify        # CI: re-run every solution; exit 1 if anything fails or differs
  python3 scripts/basics/build.py --self-test     # the output comparison and the harness (compare_cases.json)
  python3 scripts/basics/build.py --python-only   # Python alone (the topic files); the langs files are left as they are
  python3 scripts/basics/build.py --seeds         # set and dict programs: same result with hash seeds 0 to 20

C, C++, Java and JavaScript: scripts/basics/langs/NN-<topic>.py gives each problem in the four languages (kit.X), and
each language's Learn lines, example and 5 checkpoint questions. Every solution is compiled and run on the Python
tests (langrun.py: gcc, g++, javac / java, node) and must print what the Python solution prints (or, with own=True,
its own output and its own text); Fix it and Change it starters must fail a test; text, hints and mistakes must not
use Python words (PY_ONLY); a predict question's right option is what the code prints. Java's public class Main
comes first. CI runs this in its own job (.github/workflows/tests.yml, basics-langs) with a cache of the runs.

Standard library only. CI runs --verify --python-only and --seeds through the frontend tests (src/content/basics/basics.test.js)
and the full --verify in the basics-langs job.
"""

import concurrent.futures as cf
import json
import os
import re
import runpy
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # the topic sources import kit.py: leave no __pycache__ in the repository

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "frontend" / "src" / "content" / "basics"
HARNESS_JS = ROOT / "frontend" / "src" / "lib" / "coding" / "harnessStdio.js"
CASES = HERE / "compare_cases.json"
LANG_DIR = HERE / "langs"
sys.path.insert(0, str(HERE))
import langrun  # noqa: E402  (the C, C++, Java and JavaScript runs)
from kit import LANGS, per  # noqa: E402

# (id, name, problems), in the order shown
TOPICS = [
    ("hello-output", "Hello world and output", 6),
    ("variables", "Variables", 10),
    ("data-types", "Data types", 12),
    ("input", "Input", 12),
    ("operators", "Operators", 25),
    ("type-conversion", "Type conversion", 12),
    ("comparison-logic", "Comparison and logic", 15),
    ("if-else", "If / else", 25),
    ("match", "Switch / match", 10),
    ("for-loops", "For loops", 25),
    ("while-loops", "While loops", 25),
    ("loop-patterns", "Break, continue and loop patterns", 15),
    ("nested-loops", "Nested loops and patterns", 25),
    ("string-basics", "Strings basics", 25),
    ("lists", "Lists basics", 25),
    ("matrices", "2D lists and matrices", 25),
    ("functions", "Functions", 25),
    ("scope-recursion", "Scope and recursion basics", 25),
    ("dicts-sets", "Dictionaries and sets", 25),
    ("tuples", "Tuples and simple structures", 12),
    ("errors-debugging", "Errors and debugging", 15),
    ("builtins-libraries", "Built-in functions and libraries", 15),
    ("files", "Files (read and write)", 12),
    ("oop", "OOP basics", 40),
    ("mini-projects", "Mini projects", 10),
]
TOTAL = 471
LANG = "python"
TIMEOUT = 20

# the app's noEmoji test (frontend/src/noEmoji.test.js): arrows, technical symbols, shapes, dingbats, emoji
BANNED = re.compile(
    "[←-⇿⌀-⏿①-⓿■-◿☀-➿⤀-⥿⬀-⯿"
    "\U0001f000-\U0001faff️⃣]"
)
LINK = re.compile(r"(https?:|www\.|://|\.com\b|\.org\b|\.io\b(?!\.))", re.I)
READS = re.compile(r"\binput\s*\(|sys\.stdin")


class Bad(Exception):
    pass


# ---------- the output comparison (the same rules as frontend/src/lib/coding/stdio.js) ----------


def norm(text):
    s = "\n".join(re.sub(r"[ \t]+$", "", line) for line in str(text or "").replace("\r\n", "\n").split("\n"))
    return s[:-1] if s.endswith("\n") else s


def _lines(n):
    return f"{n} {'line' if n == 1 else 'lines'}"


def _why(want, got):
    if want.lower() == got.lower():
        return " Check the capital letters: the check is case-sensitive."
    if re.sub(r"\s+", "", want) == re.sub(r"\s+", "", got):
        return " Check the spaces."
    return ""


def compare(expected, got):
    """(ok, message): the message a student sees when the output is not right."""
    e, g = norm(expected), norm(got)
    if e == g:
        return True, ""
    E = e.split("\n") if e else []
    G = g.split("\n") if g else []
    if not G:
        return False, f'Expected "{E[0] if E else ""}" but you printed nothing.'
    at = next((k for k, line in enumerate(E) if k >= len(G) or line != G[k]), -1)
    if len(E) != len(G):
        head = f"Expected {_lines(len(E))} but you printed {_lines(len(G))}."
        if 0 <= at < len(G):
            return False, f'{head} Line {at + 1}: expected "{E[at]}" but you printed "{G[at]}".{_why(E[at], G[at])}'
        if len(G) > len(E):
            extra = G[len(E)]
            return False, f"{head} The extra line {len(E) + 1} is " + (f'"{extra}".' if extra else "a blank line.")
        want = E[len(G)]
        return False, f"{head} Line {len(G) + 1} should be " + (f'"{want}".' if want else "a blank line.")
    if len(E) == 1:
        return False, f'Expected "{E[0]}" but you printed "{G[0]}".{_why(E[0], G[0])}'
    return False, f'Line {at + 1}: expected "{E[at]}" but you printed "{G[at]}".{_why(E[at], G[at])}'


# ---------- running programs with the browser's harness ----------


def harness():
    text = HARNESS_JS.read_text(encoding="utf-8")
    m = re.search(r"HARNESS_STDIO = String\.raw`(.*?)`;", text, re.S)  # the harness, not PACKAGE_SETUP above it
    if not m:
        raise SystemExit(f"could not read the harness from {HARNESS_JS}")
    return m.group(1)


DRIVER = """
import json, sys
job = json.loads(sys.stdin.read())
real = sys.stdout
ns = {}
exec(job["harness"], ns)
out = ns["_nm7_stdio"](job["code"], json.dumps(job["cases"]))
real.write(out)
"""


# -I would also ignore PYTHONHASHSEED (it implies -E), so a set of strings came out in a new order on every run and
# a starter that prints a set could pass by luck. The child gets a clean environment instead, with -s (no user
# site-packages) and -P (no script folder on sys.path), and a fixed hash seed.
ISOLATE = ["-s", "-P"] if sys.version_info >= (3, 11) else ["-s"]


def run(code, inputs, files=None, harness_text=None, seed=0):
    """[{out, error}] per input, or {"error": ...} when the code does not compile."""
    cases = [{"in": i, **({"files": files} if files else {})} for i in inputs]
    job = json.dumps({"harness": harness_text or harness(), "code": code, "cases": cases})
    env = {"PATH": os.environ.get("PATH", ""), "PYTHONHASHSEED": str(seed), "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        r = subprocess.run([sys.executable, *ISOLATE, "-c", DRIVER], input=job, capture_output=True, text=True,
                           timeout=TIMEOUT, env=env)  # fmt: skip
    except subprocess.TimeoutExpired:
        return {"error": f"took longer than {TIMEOUT} seconds"}
    if r.returncode != 0:
        return {"error": (r.stderr or "the harness failed").strip()[-800:]}
    data = json.loads(r.stdout)
    return data if "error" in data else data["tests"]


# ---------- checks ----------


def _text_ok(where, s):
    if not isinstance(s, str) or not s.strip():
        raise Bad(f"{where}: empty")
    if BANNED.search(s):
        raise Bad(f"{where}: has an emoji or symbol character ({BANNED.search(s).group(0)!r})")
    if LINK.search(s):
        raise Bad(f"{where}: looks like a link ({LINK.search(s).group(0)!r}); learning content never links out")


def _code_ok(where, s):
    if not s.isascii():
        raise Bad(f"{where}: code must be plain ASCII")
    if LINK.search(s):
        raise Bad(f"{where}: looks like a link")


def level_of(k, n):
    x = k / n
    return "easy" if x < 0.4 else "medium" if x < 0.8 else "hard"


def check_problem(tid, k, n, src, h):
    """The app's problem dict, or raises Bad."""
    where = f"{tid} #{k + 1} ({src.get('title', '?')})"
    for f in ("title", "text", "mistake"):
        _text_ok(f"{where} {f}", src.get(f))
    if len(src["title"]) > 60:
        raise Bad(f"{where}: title over 60 characters")
    if len(src["hints"]) != 2:
        raise Bad(f"{where}: needs exactly 2 hints")
    for j, x in enumerate(src["hints"]):
        _text_ok(f"{where} hint {j + 1}", x)
    if src.get("notes"):
        _text_ok(f"{where} notes", src["notes"])
    sol = src["solution"]
    _code_ok(f"{where} solution", sol)
    kind = src["type"]
    starter = src["starter"]
    if kind in ("fix", "change") and not starter:
        raise Bad(f"{where}: a {kind} problem needs a starter")
    if starter is None:
        starter = "" if kind == "type" else "# Write your program below\n"
    _code_ok(f"{where} starter", starter)
    if kind in ("fix", "change") and starter.strip() == sol.strip():
        raise Bad(f"{where}: the starter is the solution")
    tests = src["tests"]
    if not tests or len(tests) > 8:
        raise Bad(f"{where}: 1 to 8 tests")
    for t in tests:
        if not isinstance(t, str) or len(t) > 2000 or not t.isascii():
            raise Bad(f"{where}: a test input must be ASCII text under 2,000 characters")
    reads = bool(READS.search(sol))
    if reads and (len(tests) < 2 or len(set(tests)) != len(tests) or not all(tests)):
        raise Bad(f"{where}: reads input, so it needs 2 or more tests with different, non-empty inputs")
    if not reads and tests != [""]:
        raise Bad(f"{where}: reads no input, so it has exactly one test with no input")
    files = src.get("files") or None
    if files:
        for name, text in files.items():
            if not re.fullmatch(r"[a-z0-9_]+\.(txt|csv)", name) or not text.isascii():
                raise Bad(f"{where}: file names are like data.txt and their text ASCII")
    text = src["text"]
    if kind == "type" and "```" not in text:
        text = f"{text}\n\n```\n{sol.rstrip()}\n```"
    rows = run(sol, tests, files, h)
    if isinstance(rows, dict):
        raise Bad(f"{where}: the solution does not run: {rows['error']}")
    out = []
    for t, r in zip(tests, rows):
        if r["error"]:
            raise Bad(f"{where}: the solution fails on input {t!r}: {r['error']}")
        if not norm(r["out"]).strip():
            raise Bad(f"{where}: the solution prints nothing on input {t!r}")
        if len(r["out"]) > 4000:
            raise Bad(f"{where}: the output is too long for a basics problem")
        out.append({"in": t, "out": r["out"]})
    if kind != "type":
        got = run(starter, tests, files, h)
        if not isinstance(got, dict) and all(not r["error"] and compare(t["out"], r["out"])[0] for t, r in zip(out, got)):
            raise Bad(f"{where}: the starter already passes every test")
    lang = {"starter": starter, "solution": sol}
    if src.get("notes"):
        lang["notes"] = src["notes"]
    p = {
        "id": f"pb-{tid}-{k + 1}",
        "n": k + 1,
        "type": kind,
        "level": level_of(k, n),
        "title": src["title"],
        "text": text,
        "hints": src["hints"],
        "mistake": src["mistake"],
        "tests": out,
        "langs": {LANG: lang},
    }
    if files:
        p["files"] = files
    return p


def check_checkpoint(tid, items, h, lang=LANG, runner=None):
    if len(items) != 5:
        raise Bad(f"{tid}: the checkpoint needs exactly 5 questions")
    kinds = {q["kind"] for q in items}
    if kinds != {"predict", "bug"}:
        raise Bad(f"{tid}: the checkpoint needs both kinds (predict the output and spot the bug)")
    out = []
    for j, q in enumerate(items):
        where = f"{tid} checkpoint {j + 1}" + ("" if lang == LANG else f" ({langrun.NAMES[lang]})")
        _text_ok(f"{where} question", q["q"])
        _text_ok(f"{where} why", q["why"])
        _code_ok(f"{where} code", q["code"])
        opts = q["options"]
        if len(opts) != 4 or len({norm(o) for o in opts}) != 4 or not all(isinstance(o, str) and o for o in opts):
            raise Bad(f"{where}: 4 different options")
        for o in opts:
            if BANNED.search(o):
                raise Bad(f"{where}: an option has a symbol character")
        if q["answer"] not in range(4):
            raise Bad(f"{where}: answer 0 to 3")
        if q["kind"] == "predict":
            rows = runner(q["code"], [""], None) if runner else run(q["code"], [""], None, h)
            if isinstance(rows, dict) or rows[0]["error"]:
                raise Bad(f"{where}: the code does not run: {rows}")
            printed = norm(rows[0]["out"])
            hits = [i for i, o in enumerate(opts) if norm(o) == printed]
            if hits != [q["answer"]]:
                raise Bad(f"{where}: the code prints {printed!r}; that must be exactly the right option")
        opts, answer = mix_options(f"{tid}:{j}" if lang == LANG else f"{tid}:{lang}:{j}", opts, q["answer"])
        out.append({"kind": q["kind"], "q": q["q"], "code": q["code"], "options": opts, "answer": answer, "why": q["why"]})
    return out


# ---------- C, C++, Java and JavaScript (scripts/basics/langs/NN-<topic>.py, written with kit.X) ----------

# Python words that must not reach a C, C++, Java or JavaScript student: such a text, hint or mistake needs the
# language's own wording in the langs file.
PY_ONLY = re.compile(r"(?<![.\w])print\(|(?<![.\w])input\(|\belif\b|\bdef |range\(|\bsep=|\bend=|\.append\(|\bf\"|\bf'|\bNone\b|\bself\b|"
                     r"__init__|\bf-string|with open|\bexcept\s*(:|\w*Error|Exception)|\blambda\b|\.items\(\)|\bint\(input|\bTrue\b|\bFalse\b|"
                     r"\bPython\b|\bTuple|\btuple|\.py\b")  # fmt: skip
SKELETON = {
    "c": "#include <stdio.h>\n\nint main(void) {\n    // Write your program here\n    return 0;\n}\n",
    "cpp": "#include <iostream>\nusing namespace std;\n\nint main() {\n    // Write your program here\n    return 0;\n}\n",
    "java": "public class Main {\n    public static void main(String[] args) {\n        // Write your program here\n    }\n}\n",
    "javascript": "// Write your program below\n",
}
LANG_READS = {
    "c": re.compile(r"\b(scanf|getchar)\s*\(|\b(fgets|getline)\s*\([^;]*\bstdin\b"),
    "cpp": re.compile(r"\bcin\b"),
    "java": re.compile(r"System\.in\b"),
    "javascript": re.compile(r"readFileSync\(\s*(0|\"/dev/stdin\")"),
}


class Runs:
    """Runs programs (langrun.run) many at a time; ask() gives a result that was already worked out."""

    def __init__(self):
        self.done = {}

    @staticmethod
    def key(lang, code, inputs, files):
        return json.dumps([lang, code, list(inputs), files or {}], sort_keys=True)

    def prerun(self, jobs):
        todo = {self.key(*j): j for j in jobs if self.key(*j) not in self.done}
        workers = max(1, int(os.environ.get("NM7_BASICS_JOBS") or os.cpu_count() or 2))
        with cf.ThreadPoolExecutor(max_workers=workers) as pool:
            for k, res in zip(todo, pool.map(lambda j: langrun.run(*j), todo.values())):
                self.done[k] = res

    def ask(self, lang, code, inputs, files):
        k = self.key(lang, code, inputs, files)
        if k not in self.done:
            self.done[k] = langrun.run(lang, code, inputs, files)
        return self.done[k]


def lang_source_of(tid):
    found = sorted(LANG_DIR.glob(f"[0-9][0-9]-{tid}.py"))
    return found[0] if found else None


def _starter_of(lang, kind, x, sol, where):
    start = per(x.get("start"), lang)
    if kind in ("fix", "change"):
        if start is None:
            raise Bad(f"{where}: a {kind} problem needs a starter")
        if isinstance(start, str):
            return start.strip("\n") + "\n"
        out = sol
        for old, new in start:
            if old not in out:
                raise Bad(f"{where}: the starter replacement {old!r} is not in the solution")
            out = out.replace(old, new, 1)
        return out
    if start is not None and kind == "type":
        raise Bad(f"{where}: a Type it problem has no starter")
    if isinstance(start, str):  # a Write it problem may start from a given outline, like its Python starter
        return start.strip("\n") + "\n"
    return "" if kind == "type" else SKELETON[lang]


def _no_python(where, s):
    m = PY_ONLY.search(s or "")
    if m:
        raise Bad(f"{where}: says {m.group(0)!r}, a Python word; give this language its own wording")


def _strip_code(text):
    return re.sub(r"```.*?```", "", text, flags=re.S)


def lang_jobs(lmod, py_mod, probs_src, t):
    jobs = []
    files_of = {k: p.get("files") for k, p in enumerate(t["problems"])}
    for lang in LANGS:
        jobs.append((lang, lmod["EXAMPLE"][lang].strip("\n") + "\n", [py_mod.get("EXAMPLE_INPUT", "")], py_mod.get("EXAMPLE_FILES")))
        for q in lmod["CHECKPOINT"][lang]:
            if q["kind"] == "predict":
                jobs.append((lang, q["code"], [""], None))
        for k, (x, p) in enumerate(zip(lmod["PROBLEMS"], t["problems"])):
            inputs = [c["in"] for c in p["tests"]]
            sol = x["code"][lang].strip("\n") + "\n"
            jobs.append((lang, sol, inputs, files_of[k]))
            try:
                st = _starter_of(lang, p["type"], x, sol, "")
            except Bad:
                continue
            if p["type"] in ("fix", "change"):
                langrun.STARTERS.add((lang, st))
                jobs.append((lang, st, inputs, files_of[k]))
    return jobs


def build_langs(tid, t, py_mod, probs_src, runs):
    """Adds C, C++, Java and JavaScript to the topic t (in place), or raises Bad."""
    path = lang_source_of(tid)
    if not path:
        return False
    try:
        lmod = runpy.run_path(str(path))
    except Exception as e:  # noqa: BLE001  (a syntax error in the source: say which file)
        raise Bad(f"{tid}: {path.name} does not load: {type(e).__name__}: {e}") from None
    probs = lmod["PROBLEMS"]
    if len(probs) != len(t["problems"]):
        raise Bad(f"{tid}: {path.name} has {len(probs)} problems; the Python topic has {len(t['problems'])}")
    runs.prerun(lang_jobs(lmod, py_mod, probs_src, t))
    for lang in LANGS:
        name = langrun.NAMES[lang]
        lines = lmod["LEARN"][lang]
        if not 3 <= len(lines) <= 6:
            raise Bad(f"{tid}: the {name} Learn box has 3 to 6 lines")
        for j, line in enumerate(lines):
            _text_ok(f"{tid} {name} learn line {j + 1}", line)
            _no_python(f"{tid} {name} learn line {j + 1}", line)
        example = lmod["EXAMPLE"][lang].strip("\n") + "\n"
        _code_ok(f"{tid} {name} example", example)
        rows = runs.ask(lang, example, [py_mod.get("EXAMPLE_INPUT", "")], py_mod.get("EXAMPLE_FILES"))
        if isinstance(rows, dict) or rows[0]["error"] or not rows[0]["out"].strip():
            raise Bad(f"{tid}: the {name} Learn example must run and print something: {rows}")
        cp = check_checkpoint(tid, lmod["CHECKPOINT"][lang], None, lang, lambda code, ins, fs, lang=lang: runs.ask(lang, code, ins, fs))
        for j, q in enumerate(cp):
            for part in (q["q"], q["why"]):
                _no_python(f"{tid} {name} checkpoint {j + 1}", part)
        t["learn"].setdefault("langLines", {})[lang] = lines
        t["learn"]["example"][lang] = example
        t["checkpoint"][lang] = cp
        for k, (x, p, src) in enumerate(zip(probs, t["problems"], probs_src)):
            p["langs"][lang] = check_lang_problem(tid, k, lang, x, p, src, runs)
    return True


def check_lang_problem(tid, k, lang, x, p, src, runs):
    name = langrun.NAMES[lang]
    where = f"{tid} #{k + 1} ({p['title']}) {name}"
    kind = p["type"]
    sol = x["code"][lang].strip("\n") + "\n"
    _code_ok(f"{where} solution", sol)
    if lang == "java" and not langrun.java_main_first(sol):
        raise Bad(f"{where}: public class Main must be the first class (the runner starts the first one)")
    starter = _starter_of(lang, kind, x, sol, where)
    _code_ok(f"{where} starter", starter)
    if kind in ("fix", "change") and starter.strip() == sol.strip():
        raise Bad(f"{where}: the starter is the solution")
    py_reads = bool(READS.search(src["solution"]))
    if py_reads != bool(LANG_READS[lang].search(sol)):
        raise Bad(f"{where}: the Python solution {'reads' if py_reads else 'reads no'} input; this one must too")
    own = bool(per(x.get("own"), lang))
    text = per(x.get("text"), lang)
    if own and not text:
        raise Bad(f"{where}: prints its own output (own=True), so it needs its own text")
    base = text or src["text"]
    if kind == "type" and "```" not in base:
        shown = f"{base}\n\n```\n{sol.rstrip()}\n```"
    else:
        shown = base
    _text_ok(f"{where} text", shown)
    _no_python(f"{where} text", _strip_code(base) if kind == "type" and "```" not in base else base)
    hints = per(x.get("hints"), lang) or p["hints"]
    mistake = per(x.get("mistake"), lang) or p["mistake"]
    notes = per(x.get("notes"), lang) or ""
    title = per(x.get("title"), lang)
    _no_python(f"{where} title", title or p["title"])
    if title:
        _text_ok(f"{where} title", title)
        _no_python(f"{where} title", title)
        if len(title) > 60:
            raise Bad(f"{where}: title over 60 characters")
    if len(hints) != 2:
        raise Bad(f"{where}: needs exactly 2 hints")
    for j, h_ in enumerate(hints):
        _text_ok(f"{where} hint {j + 1}", h_)
        _no_python(f"{where} hint {j + 1}", h_)
    _text_ok(f"{where} mistake", mistake)
    _no_python(f"{where} mistake", mistake)
    if notes:
        _text_ok(f"{where} notes", notes)
        _no_python(f"{where} notes", re.sub(r"(?i)\btuples?\b", "", notes))  # notes may say a language has no tuples
    inputs = [c["in"] for c in p["tests"]]
    files = p.get("files")
    rows = runs.ask(lang, sol, inputs, files)
    if isinstance(rows, dict):
        raise Bad(f"{where}: the solution does not run: {rows['error']}")
    outs = []
    for c, r in zip(p["tests"], rows):
        if r["error"]:
            raise Bad(f"{where}: the solution fails on input {c['in']!r}: {r['error']}")
        if not norm(r["out"]).strip():
            raise Bad(f"{where}: the solution prints nothing on input {c['in']!r}")
        if not own:
            ok, msg = compare(c["out"], r["out"])
            if not ok:
                raise Bad(f"{where}: on input {c['in']!r} it must print what Python prints. {msg}")
        outs.append({"in": c["in"], "out": r["out"] if own else c["out"]})
    if kind != "type":
        got = runs.ask(lang, starter, inputs, files)
        if kind != "write" and not isinstance(got, dict) and all(not r["error"] and compare(t_["out"], r["out"])[0] for t_, r in zip(outs, got)):
            raise Bad(f"{where}: the starter already passes every test")
    out = {"starter": starter, "solution": sol}
    if title and title != p["title"]:
        out["title"] = title
    if notes:
        out["notes"] = notes
    if text:
        out["text"] = shown
    elif kind == "type" and "```" not in src["text"]:
        out["text"] = shown  # the code to type is this language's
    if hints != p["hints"]:
        out["hints"] = hints
    if mistake != p["mistake"]:
        out["mistake"] = mistake
    if own:
        out["tests"] = outs
    return out


ORDERED = re.compile(r"^(Line \d+|No line|No bug|Both|Both lines)$")


def mix_options(key, opts, answer):
    """Authors tend to put the right option first, so the options are put in a fixed mixed order (the same every
    build). Options that read as a list of line numbers keep their order."""
    if any(ORDERED.match(o) for o in opts):
        return list(opts), answer
    seed = sum((i + 1) * ord(c) for i, c in enumerate(key))
    order = sorted(range(4), key=lambda i: (seed * (i + 7) * 2654435761) % 1000003)
    return [opts[i] for i in order], order.index(answer)


def source_of(tid):
    found = sorted(HERE.glob(f"topics/[0-9][0-9]-{tid}.py"))
    return found[0] if found else None


def build_topic(n, tid, name, count, h, runs=None, missing=None):
    path = source_of(tid)
    if not path:
        raise Bad(f"{tid}: no source file scripts/basics/topics/NN-{tid}.py")
    sys.path.insert(0, str(HERE))
    try:
        mod = runpy.run_path(str(path))
    finally:
        sys.path.remove(str(HERE))
    probs = mod["PROBLEMS"]
    if len(probs) != count:
        raise Bad(f"{tid}: {len(probs)} problems, the plan is {count}")
    titles = [p["title"] for p in probs]
    if len(set(titles)) != len(titles):
        raise Bad(f"{tid}: two problems have the same title")
    learn = mod["LEARN"]
    if not 3 <= len(learn) <= 6:
        raise Bad(f"{tid}: the Learn box has 3 to 6 lines")
    for j, line in enumerate(learn):
        _text_ok(f"{tid} learn line {j + 1}", line)
    example = mod["EXAMPLE"].strip("\n") + "\n"
    _code_ok(f"{tid} example", example)
    rows = run(example, [mod.get("EXAMPLE_INPUT", "")], mod.get("EXAMPLE_FILES"), h)
    if isinstance(rows, dict) or rows[0]["error"] or not rows[0]["out"].strip():
        raise Bad(f"{tid}: the Learn example must run and print something: {rows}")
    checkpoint = check_checkpoint(tid, mod["CHECKPOINT"], h)
    with cf.ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
        problems = list(pool.map(lambda kp: check_problem(tid, kp[0], count, kp[1], h), enumerate(probs)))
    learn_out = {"lines": learn, "example": {LANG: example}}
    if mod.get("EXAMPLE_INPUT"):
        learn_out["input"] = mod["EXAMPLE_INPUT"]
    t = {"id": tid, "n": n, "name": name, "learn": learn_out, "checkpoint": {LANG: checkpoint}, "problems": problems}
    if runs is not None and not build_langs(tid, t, mod, probs, runs) and missing is not None:
        missing.append(tid)
    return t


def dump_topic(t):
    """The topic file: Python (P2's format). The other languages go to their own file (dump_langs), loaded only when
    a basics page opens, so they never weigh on Python or the rest of the site."""
    learn = {k: v for k, v in t["learn"].items() if k != "langLines"}
    learn["example"] = {LANG: t["learn"]["example"][LANG]}
    head = json.dumps({"id": t["id"], "n": t["n"], "name": t["name"], "learn": learn}, ensure_ascii=False, indent=1)[:-2]
    cps = ",\n".join("   " + json.dumps(q, ensure_ascii=False) for q in t["checkpoint"][LANG])
    probs = ",\n".join("  " + json.dumps({**p, "langs": {LANG: p["langs"][LANG]}}, ensure_ascii=False) for p in t["problems"])
    return f'{head},\n "checkpoint": {{\n  "{LANG}": [\n{cps}\n  ]\n }},\n "problems": [\n{probs}\n ]\n}}\n'


def dump_langs(t):
    """content/basics/langs/<topic>.json: { id, learn: { langLines, example }, checkpoint, problems: { id: langs } }
    for C, C++, Java and JavaScript. lib/basics.js puts them into the topic's own shape (langs.<lang>,
    learn.example.<lang>, checkpoint.<lang>) when the file has loaded."""
    others = [x for x in LANGS if x in t["checkpoint"]]
    learn = {"langLines": t["learn"].get("langLines", {}), "example": {x: t["learn"]["example"][x] for x in others}}
    lines = ["{", f' "id": {json.dumps(t["id"])},', f' "learn": {json.dumps(learn, ensure_ascii=False)},', ' "checkpoint": {']
    lines.append(",\n".join(f'  "{x}": [\n' + ",\n".join("   " + json.dumps(q, ensure_ascii=False) for q in t["checkpoint"][x]) + "\n  ]" for x in others))
    lines.append(" },")
    lines.append(' "problems": {')
    rows = []
    for p in t["problems"]:
        rows.append(f'  {json.dumps(p["id"])}: {{\n' + ",\n".join(f'   "{x}": ' + json.dumps(p["langs"][x], ensure_ascii=False) for x in others) + "\n  }")
    lines.append(",\n".join(rows))
    lines.append(" }")
    lines.append("}")
    return "\n".join(lines) + "\n"


def topics_json():
    rows = [{"n": k + 1, "id": tid, "name": name, "count": c} for k, (tid, name, c) in enumerate(TOPICS)]
    return json.dumps({"group": "Programming basics", "total": TOTAL, "topics": rows}, indent=1) + "\n"


def self_test():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    bad = 0
    for c in cases:
        ok, msg = compare(c["expected"], c["got"])
        if ok != c["ok"] or msg != c["message"]:
            bad += 1
            print(f"compare({c['expected']!r}, {c['got']!r}) -> {ok}, {msg!r}; want {c['ok']}, {c['message']!r}")
    h = harness()
    rows = run('name = input("Your name: ")\nprint("Hi", name)\nimport sys\nsys.exit()\nprint("never")', ["Asha\n", "Ravi"], None, h)
    if [r["out"] for r in rows] != ["Hi Asha\n", "Hi Ravi\n"]:
        bad += 1
        print("input() must not print its prompt and exit() must just end:", rows)
    rows = run("a = input()\nb = input()", ["1"], None, h)
    if "EOFError" not in rows[0]["error"]:
        bad += 1
        print("asking for more input than given must be an EOFError:", rows)
    rows = run('print(open("data.txt").read().upper(), end="")\nopen("out.txt", "w").write("x")', ["", ""], {"data.txt": "ok"}, h)
    if [r["out"] for r in rows] != ["OK", "OK"]:
        bad += 1
        print("files must be written into a fresh folder per test:", rows)
    if not isinstance(run("print(", [""], None, h), dict):
        bad += 1
        print("a syntax error must be reported as an error")
    rows = run("x = [1, 2]\nprint(x[5])", [""], None, h)
    if "Line 2" not in rows[0]["error"] or "IndexError" not in rows[0]["error"]:
        bad += 1
        print("a runtime error must give its line:", rows)
    print("self-test passed" if not bad else f"self-test: {bad} failed")
    return 0 if not bad else 1


# Code that builds a set or a dict (or prints a hash or an id): a set of strings comes out in a new order with every
# hash seed, so these programs are run again with seeds 1 to 20 (--seeds).
UNORDERED = re.compile(
    r"\b(set|frozenset|dict|hash|id)\(|\{\s*(\"[^\"]*\"|'[^']*'|-?\d+)\s*[,:}]|\{\}|\{[^{}\n]*\bfor\b|\.(add|keys|values|items)\("
)
SEEDS = range(1, 21)


def seed_check():
    """For every Python program that uses a set or a dict: the solution prints the same with every hash seed (its
    expected output can never depend on luck) and a Fix it or Change it starter fails a test with every seed (it
    can never pass by luck). Also the predict-the-output checkpoint code and the Learn example."""
    h = harness()
    jobs = []  # (where, code, inputs, files, expected outputs or None, must fail)
    for tid, _, _ in TOPICS:
        mod = runpy.run_path(str(source_of(tid)))
        for k, src in enumerate(mod["PROBLEMS"]):
            where = f"{tid} #{k + 1} ({src['title']})"
            starter = src["starter"] or ""
            if not (UNORDERED.search(src["solution"]) or UNORDERED.search(starter)):
                continue
            jobs.append((f"{where} solution", src["solution"], src["tests"], src.get("files"), False))
            if src["type"] in ("fix", "change"):
                jobs.append((f"{where} starter", starter, src["tests"], src.get("files"), src["solution"]))
        for j, q in enumerate(mod["CHECKPOINT"]):
            if q["kind"] == "predict" and UNORDERED.search(q["code"]):
                jobs.append((f"{tid} checkpoint {j + 1}", q["code"], [""], None, False))
        if UNORDERED.search(mod["EXAMPLE"]):
            jobs.append((f"{tid} example", mod["EXAMPLE"], [mod.get("EXAMPLE_INPUT", "")], mod.get("EXAMPLE_FILES"), False))

    def letters(text):
        return sorted(re.sub(r"\s", "", norm(text)))

    def one(job):
        where, code, inputs, files, sol = job
        base = run(sol or code, inputs, files, h)
        if isinstance(base, dict):
            return f"{where}: does not run: {base['error']}"
        if not sol:
            for seed in SEEDS:
                rows = run(code, inputs, files, h, seed)
                if isinstance(rows, dict) or [r["out"] for r in rows] != [b["out"] for b in base]:
                    return f"{where}: prints something else with hash seed {seed}, so its output depends on luck"
            return None
        outs = []
        for seed in (0, *SEEDS):
            rows = run(code, inputs, files, h, seed)
            if isinstance(rows, dict):
                return None  # does not compile: fails with every seed
            if all(not r["error"] and compare(b["out"], r["out"])[0] for b, r in zip(base, rows)):
                return f"{where}: passes every test with hash seed {seed}, so it can pass by luck"
            outs.append(rows)
        # a starter whose output changes with the seed and is only the right output in another order (the same
        # characters on every test) fails here by luck alone: some other seed would print the right order
        if len({json.dumps(o) for o in outs}) > 1:
            for rows in outs:
                if all(not r["error"] and letters(r["out"]) == letters(b["out"]) for b, r in zip(base, rows)):
                    return f"{where}: prints the right output in an order that changes with the hash seed, so it can pass by luck"
        return None

    with cf.ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
        bad = [e for e in pool.map(one, jobs) if e]
    for e in bad:
        print("FAIL", e)
    if bad:
        return 1
    print(f"set and dict programs give the same result with every hash seed ({len(jobs)} checked, seeds 0 to {SEEDS[-1]})")
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    if "--seeds" in argv:
        return seed_check()
    verify = "--verify" in argv
    py_only = "--python-only" in argv
    only = [a for a in argv if not a.startswith("--")]
    assert sum(c for _, _, c in TOPICS) == TOTAL
    if not py_only and langrun.missing_tools():
        print("missing:", ", ".join(langrun.missing_tools()), "(gcc, g++, javac / java and node are needed; or --python-only)")
        return 1
    h = harness()
    runs = None if py_only else Runs()
    errors, written, stale, missing = [], 0, [], []
    for n, (tid, name, count) in enumerate(TOPICS, 1):
        if only and tid not in only:
            continue
        path = OUT / "topics" / f"{tid}.json"
        try:
            t = build_topic(n, tid, name, count, h, runs, missing)
        except Bad as e:
            errors.append(str(e))
            continue
        text = dump_topic(t)
        lpath = OUT / "langs" / f"{tid}.json"
        if not py_only and tid not in missing:
            ltext = dump_langs(t)
            if verify:
                if not lpath.exists() or lpath.read_text(encoding="utf-8") != ltext:
                    stale.append(f"langs/{tid}")
            else:
                lpath.parent.mkdir(parents=True, exist_ok=True)
                lpath.write_text(ltext, encoding="utf-8")
        if verify:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(tid)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            written += 1
    tj = OUT / "topics.json"
    if verify:
        if not tj.exists() or tj.read_text(encoding="utf-8") != topics_json():
            stale.append("topics.json")
    elif not only:
        tj.write_text(topics_json(), encoding="utf-8")
    for e in errors:
        print("FAIL", e)
    if missing:
        print("no C, C++, Java and JavaScript yet (scripts/basics/langs/NN-<topic>.py):", ", ".join(missing))
        if verify:
            errors.append("missing languages")
    if stale:
        print("out of date (run python3 scripts/basics/build.py):", ", ".join(stale))
    if errors or stale:
        return 1
    print("every reference solution passes its tests" if verify else f"wrote {written} topic file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
