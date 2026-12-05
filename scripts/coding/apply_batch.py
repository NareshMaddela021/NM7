#!/usr/bin/env python3
"""Adds a content batch to the coding practice problems and writes their hidden tests.

    python3 scripts/coding/apply_batch.py scripts/coding/batches/basics-1.json [more batches...]

A batch is a list of {id (problem code, e.g. "E1"), fn, jsFn, examples [{i, o, e}], hints [3], followUp, solution
{python, javascript, how, time, space, commonMistake}, similar [codes], hiddenArgs [[args], ...]}.

For each problem it sets examples, hints, followUp, solution and similar (codes become problem ids), and `hidden`:
the hidden tests as raw JSON text [[args, expected], ...]. Each expected value comes from running the batch's Python
reference solution here, at build time, so whole numbers of any size stay exact (Python ints, written as JSON digits;
the app never parses this text into JavaScript numbers). The reference must also pass the problem's visible tests,
or nothing is written. Re-running a batch gives the same file.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROBLEMS = ROOT / "frontend/src/content/coding/problems"


def dump(problems):
    """The problems file as it is kept: one key per line, each value on one line."""
    items = []
    for p in problems:
        lines = [
            f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}"
            for k, v in p.items()
        ]
        items.append(" {\n" + ",\n".join(lines) + "\n }")
    return "[\n" + ",\n".join(items) + "\n]\n"


def reference(code, fn):
    scope = {}
    exec(compile(code, f"<solution {fn}>", "exec"), scope)  # noqa: S102 - our own content, at build time
    return scope[fn]


def apply(batch, files):
    by_code = {}
    for path, problems in files.items():
        for p in problems:
            by_code[p["code"]] = (path, p)
    for item in batch:
        if item["id"] not in by_code:
            raise SystemExit(f"{item['id']}: no such problem")
        _, p = by_code[item["id"]]
        if item["fn"] != p["fn"]:
            raise SystemExit(f"{item['id']}: fn {item['fn']} is not {p['fn']}")
        f = reference(item["solution"]["python"], p["fn"])
        for args, expected in json.loads(p["tests"]):
            got = f(*args)
            if got != expected:
                raise SystemExit(
                    f"{item['id']}: the Python solution gives {got!r} for {args}, the test says {expected!r}"
                )
        hidden = [[args, f(*args)] for args in item["hiddenArgs"]]
        sol = item["solution"]
        p["examples"] = [
            {"input": e["i"], "output": e["o"], "explanation": e.get("e", "")}
            for e in item["examples"]
        ]
        p["hints"] = list(item["hints"])[:3]
        p["followUp"] = item.get("followUp")
        p["solution"] = {
            k: sol[k]
            for k in ("python", "javascript", "how", "time", "space", "commonMistake")
            if sol.get(k)
        }
        p["similar"] = [
            by_code[c][1]["id"] for c in item.get("similar", []) if c in by_code
        ]
        p["hidden"] = json.dumps(hidden, separators=(",", ":"), ensure_ascii=False)
        print(
            f"{item['id']}: {len(json.loads(p['tests']))} visible + {len(hidden)} hidden tests"
        )


def main(paths):
    files = {
        f: json.loads(f.read_text(encoding="utf-8"))
        for f in sorted(PROBLEMS.glob("*.json"))
    }
    for path in paths:
        apply(json.loads(Path(path).read_text(encoding="utf-8")), files)
    for f, problems in files.items():
        f.write_text(dump(problems), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
