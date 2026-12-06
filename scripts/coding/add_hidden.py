#!/usr/bin/env python3
"""Adds hidden tests to Practice problems that are already in the app, from a list of inputs.

    python3 scripts/coding/add_hidden.py scripts/coding/batches/mutation-tests.json

The batch is {"<problem id>": [[args], ...], ...}. For each input the expected answer comes from running the
problem's Python reference solution here; the JavaScript solution must give the same answer for every visible and
hidden test (checked with node through the app's own value code, as build_topic.py does), or nothing is written.
An input already in the problem's hidden tests is not added again, so re-running a batch changes nothing.
Problems whose topic file is not in the app yet are listed as waiting and left out: run the batch again once that
topic is live.
"""

import copy
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_batch import dump  # noqa: E402
from build_topic import JS_CHECK, LIB, camel, norm  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PROBLEMS = ROOT / "frontend/src/content/coding/problems"


def main(path):
    batch = json.loads(Path(path).read_text(encoding="utf-8"))
    files, waiting, jobs, report = {}, [], [], []
    for pid, inputs in batch.items():
        topic = pid.rsplit("-", 1)[0]
        f = PROBLEMS / f"{topic}.json"
        if not f.exists():
            waiting.append(pid)
            continue
        problems = files.setdefault(f, json.loads(f.read_text(encoding="utf-8")))
        p = next((x for x in problems if x["id"] == pid), None)
        if p is None:
            raise SystemExit(f"{pid}: no such problem in {f.name}")
        scope = {}
        exec(compile(p["solution"]["python"], f"<solution {pid}>", "exec"), scope)  # noqa: S102 - our own content
        ref = scope[p["fn"]]
        hidden = json.loads(p.get("hidden") or "[]")
        have = {json.dumps(a, sort_keys=True) for a, _ in hidden}
        added = 0
        for args in inputs:
            if json.dumps(args, sort_keys=True) in have:
                continue
            hidden.append([args, norm(ref(*copy.deepcopy(args)))])
            have.add(json.dumps(args, sort_keys=True))
            added += 1
        p["hidden"] = json.dumps(hidden, separators=(",", ":"), ensure_ascii=False)
        tests = json.loads(p["tests"]) + hidden
        jobs.append({"code_id": pid, "code": p["solution"]["javascript"], "name": camel(p["fn"]), "returns": p["returns"],
                     "tests": json.dumps(tests, separators=(",", ":"), ensure_ascii=False)})
        report.append(f"{pid}: +{added} hidden ({len(hidden)} now)")
    if jobs:
        r = subprocess.run(["node", "--input-type=module", "-e", JS_CHECK % {"lib": LIB.as_posix()}], input=json.dumps(jobs),
                           capture_output=True, text=True, timeout=600, check=False)
        if r.returncode != 0:
            raise SystemExit("node failed: " + r.stderr[-2000:])
        bad = json.loads(r.stdout.strip().splitlines()[-1])
        if bad:
            raise SystemExit("JavaScript does not agree, nothing written:\n" + "\n".join(bad))
    for f, problems in files.items():
        f.write_text(dump(problems), encoding="utf-8")
    print("\n".join(report))
    if waiting:
        print(f"waiting for their topic to go live ({len(waiting)}): {', '.join(waiting)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
