#!/usr/bin/env python3
"""Checks learning-path roadmaps and quizzes before a PR: structure, Nm7-only practice links, no resume lines, ASCII,
and every hands-on task as {text, proof} with the proof its wording asks for (classify_task_proof.py).

python3 scripts/paths/check_paths.py <role-id> [<role-id> ...]   (no ids: every roadmap)
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify_task_proof import PROOFS, classify  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
BANNED = re.compile(
    r"leetcode|hackerrank|geeksforgeeks|geeks for geeks|stratascratch|interviewbit|codechef|codeforces|hackerearth|"
    r"coding ?ninjas|sqlzoo|neetcode|w3schools|code360|exercism|edabit|codewars|topcoder|atcoder|spoj|"
    r"\bresume\b|\bcv\b|curriculum vitae",
    re.I,
)
ALLOWED_NON_ASCII = {"₹", "…"}


def check(role):
    errs = []
    road = json.loads((CONTENT / "roadmaps" / f"{role}.json").read_text())
    quiz = json.loads((CONTENT / "quizzes" / f"{role}.json").read_text())
    for name, obj in (("roadmap", road), ("quiz", quiz)):
        text = json.dumps(obj, ensure_ascii=False)
        bad = sorted({c for c in text if ord(c) > 127 and c not in ALLOWED_NON_ASCII})
        if bad:
            errs.append(f"{name}: non-ASCII {bad}")
        for m in BANNED.finditer(text):
            errs.append(f"{name}: banned '{m.group(0)}' near ...{text[max(0, m.start() - 40) : m.end() + 40]}...")
    steps = road["steps"]
    if len(steps) != 10:
        errs.append(f"{len(steps)} steps")
    ids = [t["id"] for s in steps for g in s["groups"] for t in g["topics"]]
    if len(ids) != len(set(ids)):
        errs.append("duplicate topic ids")
    projects = steps[8].get("projects", [])
    if len(projects) != 4 or not all(p.get("brief") for p in projects):
        errs.append("step 9 needs 4 projects with briefs")
    last = steps[9]
    nm7 = {r.get("url") for r in last.get("resources", [])}
    if not {"/me/practice", "/me/feedback"} <= nm7:
        errs.append("step 10 must link Nm7 Practice tests and Nm7 Interview preparation")
    if not last.get("framework"):
        errs.append("step 10 needs a framework")
    for s in steps:
        for r in s.get("resources", []):
            url = r.get("url", "")
            if r.get("kind") == "nm7" and url not in ("/me/practice", "/me/feedback") and not url.startswith("/"):
                errs.append(f"nm7 resource with outside url {url}")
    qsteps = quiz["steps"]
    seen = set()
    for k in range(1, 10):
        sid = f"s{k}"
        q = qsteps.get(sid) or {}
        qs = q.get("questions", [])
        want = 5 if k == 9 else 10
        if len(qs) != want:
            errs.append(f"{sid}: {len(qs)} questions, want {want}")
        if len(q.get("tasks", [])) != (0 if k == 9 else 2):
            errs.append(f"{sid}: {len(q.get('tasks', []))} tasks")
        for i, t in enumerate(q.get("tasks", [])):
            if not isinstance(t, dict) or not t.get("text") or t.get("proof") not in PROOFS:
                errs.append(f"{sid} task {i + 1}: needs {{text, proof}} (run scripts/paths/classify_task_proof.py)")
            elif t["proof"] != classify(t["text"]):
                errs.append(f"{sid} task {i + 1}: proof is not what the wording says (run classify_task_proof.py)")
        for i, x in enumerate(qs):
            opts = x.get("options", [])
            if len(opts) != 4 or len({o.strip() for o in opts}) != 4:
                errs.append(f"{sid} q{i + 1}: needs 4 unique options")
            if not isinstance(x.get("answer"), int) or not 0 <= x["answer"] < len(opts):
                errs.append(f"{sid} q{i + 1}: answer out of range")
            if not x.get("why"):
                errs.append(f"{sid} q{i + 1}: no why")
            key = re.sub(r"\W+", " ", (x.get("q", "") + " " + x.get("code", "")).lower()).strip()
            if key in seen:
                errs.append(f"{sid} q{i + 1}: duplicate question")
            seen.add(key)
    if "s10" in qsteps and (qsteps["s10"] or {}).get("questions"):
        errs.append("s10 must have no questions")
    answers = [x["answer"] for k in range(1, 10) for x in (qsteps.get(f"s{k}") or {}).get("questions", [])]
    if answers and max(answers.count(i) for i in range(4)) > 0.45 * len(answers):
        print(f"  note {role}: answer index not spread")
    return errs, len(ids), seen


def main():
    roles = sys.argv[1:] or sorted(p.stem for p in (CONTENT / "roadmaps").glob("*.json"))
    allq, bad = {}, 0
    for role in roles:
        errs, n, qs = check(role)
        for k in qs:
            if k in allq:
                errs.append(f"question also in {allq[k]}: {k[:60]}")
            allq.setdefault(k, role)
        print(f"{role}: {n} topics, {'OK' if not errs else f'{len(errs)} problems'}")
        for e in errs[:20]:
            print("   ", e)
        bad += bool(errs)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
