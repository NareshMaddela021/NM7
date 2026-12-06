#!/usr/bin/env python3
"""Builds one Nm7 Practice topic file from a Python source file, checking every answer in Python and JavaScript.

    python3 scripts/coding/build_topic.py <topic-id> <source.py> [--out path]

The source defines PROBLEMS, a list of dicts, one per problem, in order E1-E20, M1-M20, H1-H10:
    code, title, text, constraints, fn, params [(name, type)], returns, tests [[args, expected], ...] (3 or more;
    the first 3 are the visible cases), examples [(input, output, explanation)] x3, hints [3, gentle to direct],
    followUp, solution {python, javascript, how, time, space, commonMistake}, similar [codes], hidden [args, ...]
Types are as in frontend/src/lib/coding/langs.js (long, string, bool, double, long[], long[][], long?[] ...).

Checks: 20 Easy, 20 Medium, 10 Hard; every field there; the Python solution gives the expected answer for every
visible test (hidden answers come from running it); the JavaScript solution, run with node through the app's own
value code (lib/coding/jsvalues.js and rawjson.js), gives the same answers for every visible and hidden test; no
outside practice sites are named. Nothing is written unless everything passes.
"""

import copy
import json
import math
import re
import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROBLEMS_DIR = ROOT / "frontend/src/content/coding/problems"
LIB = ROOT / "frontend/src/lib/coding"
BANNED = re.compile(r"leetcode|hackerrank|geeksforgeeks|geeks for geeks|interviewbit|codechef|codeforces|hackerearth|"
                    r"stratascratch|sqlbolt|neetcode|\bresume\b|\bcv\b", re.IGNORECASE)
LEVEL = {"E": "easy", "M": "medium", "H": "hard"}
KEYS = ["code", "title", "text", "constraints", "fn", "params", "returns", "tests", "examples", "hints", "followUp",
        "solution", "similar", "hidden"]


def norm(x):
    if isinstance(x, (list, tuple)):
        return [norm(v) for v in x]
    if isinstance(x, (set, frozenset)):
        return sorted(norm(v) for v in x)
    return x


def same(a, b):
    """Like the app's Python check (lib/coding/harness.js)."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if isinstance(a, float) or isinstance(b, float):
            if not (math.isfinite(a) and math.isfinite(b)):
                return a == b
            return abs(a - b) <= 1e-6 * max(1.0, abs(a), abs(b))
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def camel(fn):
    return re.sub(r"_+([a-z0-9])", lambda m: m.group(1).upper(), fn)


JS_CHECK = r"""
import { readFileSync } from 'node:fs';
import { parse, raw, same } from '%(lib)s/rawjson.js';
import { toValue, toJson } from '%(lib)s/jsvalues.js';
const jobs = JSON.parse(readFileSync(0, 'utf8'));
const bad = [];
for (const j of jobs) {
  let f;
  try { f = new Function(`${j.code}\n;return ${j.name};`)(); } catch (e) { bad.push(`${j.code_id}: JavaScript does not load: ${e.message}`); continue; }
  const rows = parse(j.tests).v;
  rows.forEach((row, k) => {
    const args = row.v[0].v.map(toValue);
    let got;
    try { got = toJson(f(...args)); } catch (e) { bad.push(`${j.code_id} test ${k + 1}: JavaScript throws ${e.message}`); return; }
    if (!same(parse(got), row.v[1], j.returns)) bad.push(`${j.code_id} test ${k + 1}: JavaScript gives ${got.slice(0, 200)}, expected ${raw(row.v[1]).slice(0, 200)}`);
  });
}
console.log(JSON.stringify(bad));
"""


def dump(problems):
    items = []
    for p in problems:
        lines = [f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in p.items()]
        items.append(" {\n" + ",\n".join(lines) + "\n }")
    return "[\n" + ",\n".join(items) + "\n]\n"


def build(topic, src):
    items = runpy.run_path(str(src))["PROBLEMS"]
    errors = []
    want = [f"E{i}" for i in range(1, 21)] + [f"M{i}" for i in range(1, 21)] + [f"H{i}" for i in range(1, 11)]
    codes = [p.get("code") for p in items]
    if codes != want:
        errors.append(f"codes must be E1-E20, M1-M20, H1-H10 in order; got {codes}")
    fns = [p.get("fn") for p in items]
    if len(set(fns)) != len(fns):
        errors.append("two problems share a function name")
    out, jobs = [], []
    for p in items:
        c = p.get("code", "?")
        miss = [k for k in KEYS if p.get(k) in (None, "", [])]
        if miss:
            errors.append(f"{c}: missing {miss}")
            continue
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", p["fn"]):
            errors.append(f"{c}: bad fn name")
        if len(p["tests"]) < 3 or len(p["examples"]) != 3 or len(p["hints"]) != 3:
            errors.append(f"{c}: needs 3+ tests, 3 examples, 3 hints")
        if not 8 <= len(p["hidden"]) <= 15:
            errors.append(f"{c}: needs 8-15 hidden tests (has {len(p['hidden'])})")
        sol = p["solution"]
        for k in ("python", "javascript", "how", "time", "space", "commonMistake"):
            if not sol.get(k):
                errors.append(f"{c}: solution.{k} missing")
        text = json.dumps(p, ensure_ascii=False)
        if BANNED.search(text):
            errors.append(f"{c}: names an outside site or resume ({BANNED.search(text).group(0)})")
        unknown = [s for s in p["similar"] if s not in want or s == c]
        if unknown:
            errors.append(f"{c}: similar has bad codes {unknown}")
        try:
            scope = {}
            exec(compile(sol["python"], f"<{c}>", "exec"), scope)  # noqa: S102 - our own content, at build time
            f = scope[p["fn"]]
            for k, (args, expected) in enumerate(p["tests"]):
                got = norm(f(*copy.deepcopy(args)))
                if not same(got, norm(expected)):
                    errors.append(f"{c} test {k + 1}: Python gives {got!r}, the test says {expected!r}")
            hidden = [[a, norm(f(*copy.deepcopy(a)))] for a in p["hidden"]]
        except Exception as e:  # noqa: BLE001
            errors.append(f"{c}: Python solution fails: {type(e).__name__}: {e}")
            continue
        tests_text = json.dumps(p["tests"], separators=(",", ":"), ensure_ascii=False)
        hidden_text = json.dumps(hidden, separators=(",", ":"), ensure_ascii=False)
        jobs.append({"code_id": c, "code": sol["javascript"], "name": camel(p["fn"]), "returns": p["returns"],
                     "tests": json.dumps(p["tests"] + hidden, separators=(",", ":"), ensure_ascii=False)})
        ex = p["examples"]
        out.append({
            "id": f"{topic}-{c.lower()}", "code": c, "level": LEVEL[c[0]], "title": p["title"], "text": p["text"],
            "example": f"{ex[0][0]} -> {ex[0][1]}", "constraints": p["constraints"], "hint": p["hints"][0],
            "fn": p["fn"], "sig": ", ".join(n for n, _ in p["params"]),
            "params": [{"name": n, "type": t} for n, t in p["params"]], "returns": p["returns"], "tests": tests_text,
            "examples": [{"input": i, "output": o, "explanation": e} for i, o, e in ex],
            "hints": list(p["hints"]), "followUp": p["followUp"],
            "solution": {k: sol[k] for k in ("python", "javascript", "how", "time", "space", "commonMistake")},
            "similar": [f"{topic}-{s.lower()}" for s in p["similar"]], "hidden": hidden_text,
        })
    if jobs:
        script = JS_CHECK % {"lib": LIB.as_posix()}
        r = subprocess.run(["node", "--input-type=module", "-e", script], input=json.dumps(jobs), capture_output=True,
                           text=True, timeout=600, check=False)
        if r.returncode != 0:
            errors.append("node failed: " + r.stderr[-2000:])
        else:
            errors.extend(json.loads(r.stdout.strip().splitlines()[-1]))
    return out, errors


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    topic, src = argv[0], Path(argv[1])
    dest = Path(argv[argv.index("--out") + 1]) if "--out" in argv else PROBLEMS_DIR / f"{topic}.json"
    out, errors = build(topic, src)
    if errors:
        print("\n".join(errors))
        raise SystemExit(f"{len(errors)} problem(s); nothing written")
    dest.write_text(dump(out), encoding="utf-8")
    n = sum(len(json.loads(p["tests"])) + len(json.loads(p["hidden"])) for p in out)
    print(f"{topic}: {len(out)} problems, {n} tests, Python and JavaScript agree on all of them -> {dest}")


if __name__ == "__main__":
    main(sys.argv[1:])
