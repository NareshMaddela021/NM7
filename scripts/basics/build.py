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

Standard library only. CI runs --verify through the frontend tests (src/content/basics/basics.test.js).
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
LINK = re.compile(r"(https?:|www\.|://|\.com\b|\.org\b|\.io\b)", re.I)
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
    m = re.search(r"String\.raw`(.*?)`;", text, re.S)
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


def run(code, inputs, files=None, harness_text=None):
    """[{out, error}] per input, or {"error": ...} when the code does not compile."""
    cases = [{"in": i, **({"files": files} if files else {})} for i in inputs]
    job = json.dumps({"harness": harness_text or harness(), "code": code, "cases": cases})
    env = {"PATH": os.environ.get("PATH", ""), "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        r = subprocess.run([sys.executable, "-I", "-c", DRIVER], input=job, capture_output=True, text=True,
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


def check_checkpoint(tid, items, h):
    if len(items) != 5:
        raise Bad(f"{tid}: the checkpoint needs exactly 5 questions")
    kinds = {q["kind"] for q in items}
    if kinds != {"predict", "bug"}:
        raise Bad(f"{tid}: the checkpoint needs both kinds (predict the output and spot the bug)")
    out = []
    for j, q in enumerate(items):
        where = f"{tid} checkpoint {j + 1}"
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
            rows = run(q["code"], [""], None, h)
            if isinstance(rows, dict) or rows[0]["error"]:
                raise Bad(f"{where}: the code does not run: {rows}")
            printed = norm(rows[0]["out"])
            hits = [i for i, o in enumerate(opts) if norm(o) == printed]
            if hits != [q["answer"]]:
                raise Bad(f"{where}: the code prints {printed!r}; that must be exactly the right option")
        opts, answer = mix_options(f"{tid}:{j}", opts, q["answer"])
        out.append({"kind": q["kind"], "q": q["q"], "code": q["code"], "options": opts, "answer": answer, "why": q["why"]})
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


def build_topic(n, tid, name, count, h):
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
    return {"id": tid, "n": n, "name": name, "learn": learn_out, "checkpoint": {LANG: checkpoint}, "problems": problems}


def dump_topic(t):
    head = json.dumps({k: t[k] for k in ("id", "n", "name", "learn")}, ensure_ascii=False, indent=1)[:-2]
    cps = ",\n".join("   " + json.dumps(q, ensure_ascii=False) for q in t["checkpoint"][LANG])
    probs = ",\n".join("  " + json.dumps(p, ensure_ascii=False) for p in t["problems"])
    return f'{head},\n "checkpoint": {{\n  "{LANG}": [\n{cps}\n  ]\n }},\n "problems": [\n{probs}\n ]\n}}\n'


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


def main(argv):
    if "--self-test" in argv:
        return self_test()
    verify = "--verify" in argv
    only = [a for a in argv if not a.startswith("--")]
    assert sum(c for _, _, c in TOPICS) == TOTAL
    h = harness()
    errors, written, stale = [], 0, []
    for n, (tid, name, count) in enumerate(TOPICS, 1):
        if only and tid not in only:
            continue
        try:
            t = build_topic(n, tid, name, count, h)
        except Bad as e:
            errors.append(str(e))
            continue
        text = dump_topic(t)
        path = OUT / "topics" / f"{tid}.json"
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
    if stale:
        print("out of date (run python3 scripts/basics/build.py):", ", ".join(stale))
    if errors or stale:
        return 1
    print("every reference solution passes its tests" if verify else f"wrote {written} topic file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
