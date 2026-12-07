#!/usr/bin/env python3
"""Registers finished learning paths: imports in lib/learnPaths.js and lib/stepQuiz.js, and ready + meta in
learnPaths.json (meta = 10 steps, the roadmap's topic count, the fresher level's time). Safe to run twice.

python3 scripts/paths/register.py <role-id> [...]
"""

import json
import re
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "frontend" / "src"


def const(role):
    c = re.sub(r"[^A-Z0-9]+", "_", role.upper()).strip("_")
    return f"ROLE_{c}" if c[0].isdigit() else c  # a JS name can't start with a digit


def add_import(path, folder, role, mapname):
    s = path.read_text()
    c = const(role)
    line = f"import {c} from '../content/{folder}/{role}.json';\n"
    if line in s:
        return
    imports = list(re.finditer(rf"^import \w+ from '\.\./content/{folder}/[^']+';\n", s, re.M))
    at = imports[-1].end()
    s = s[:at] + line + s[at:]
    s = re.sub(rf"(export const {mapname} = \{{.*?)( \}};)", lambda m: f"{m.group(1)}, '{role}': {c}{m.group(2)}", s, count=1)
    path.write_text(s)


def register(role):
    road = json.loads((SRC / "content" / "roadmaps" / f"{role}.json").read_text())
    topics = sum(len(g["topics"]) for s in road["steps"] for g in s["groups"])
    time = next(lv["time"] for lv in road["levels"] if lv["id"] == "fresher")
    add_import(SRC / "lib" / "learnPaths.js", "roadmaps", role, "ROADMAPS")
    add_import(SRC / "lib" / "stepQuiz.js", "quizzes", role, "QUIZZES")
    p = SRC / "content" / "learnPaths.json"
    lines = p.read_text().split("\n")
    for i, ln in enumerate(lines):
        if f'"id": "{role}"' in ln and '"industry"' in ln:
            if '"ready": true' not in ln:
                meta = json.dumps({"steps": 10, "topics": topics, "time": time})
                lines[i] = re.sub(r" \},?$", lambda m: f', "ready": true, "meta": {meta}{m.group(0)}', ln, count=1)
            break
    else:
        raise SystemExit(f"{role} not in learnPaths.json")
    p.write_text("\n".join(lines))
    json.loads(p.read_text())
    print(f"{role}: {topics} topics, {time}")


for r in sys.argv[1:]:
    register(r)
