#!/usr/bin/env python3
"""Hands-on task proof: gives every learning-path task the kind of proof it asks for, from its wording.

Each task in frontend/src/content/quizzes/<role>.json becomes {"text": ..., "proof": ...} where proof is one of
github | file | link | text. Already-classified tasks are classified again from their text, so the script is safe to
run any number of times (run it after a scripts/paths/<role>.py generator, which writes plain-string tasks).

Rules, matched on the lower-cased task text with word boundaries (so "app" never matches "apply" or "application",
"code" never matches "barcode", "list" never matches "checklist"), in this order; the first rule that matches wins:

  1. github  code, codes, script, scripts, program, programs, api, apis, app, apps, repo, repos, repository
  2. file    draw, drawing, drawings, sketch, sketches, diagram, diagrams, handwritten, the phrases "on paper"
             and "by hand" (covers "calculate by hand")
  3. link    design, designs, figma, canva, simulate, simulation, sheet, sheets, spreadsheet, spreadsheets,
             dashboard, dashboards, deck, decks, video, videos
  4. text    explain, write, describe, list, compare, and "in N sentences" (N a number or one to ten)
  5. link    everything else

The same rules live in frontend/src/lib/taskProof.js (classifyTask); a frontend test checks both give the same answer
for every task.

python3 scripts/paths/classify_task_proof.py            rewrite the content files and print the counts
python3 scripts/paths/classify_task_proof.py --check    exit 1 if a content file is not classified as the rules say
"""

import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUIZZES = ROOT / "frontend" / "src" / "content" / "quizzes"
PROOFS = ("github", "file", "link", "text")
NUM = r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)"
LINK = (
    r"\b(?:design|designs|figma|canva|simulate|simulation|sheet|sheets|spreadsheet|spreadsheets|dashboard"
    r"|dashboards|deck|decks|video|videos)\b"
)
RULES = [
    ("github", r"\b(?:code|codes|script|scripts|program|programs|api|apis|app|apps|repo|repos|repository)\b"),
    ("file", r"\b(?:draw|drawing|drawings|sketch|sketches|diagram|diagrams|handwritten|on paper|by hand)\b"),
    ("link", LINK),
    ("text", r"\b(?:explain|write|describe|list|compare|in " + NUM + r" sentences)\b"),
]
COMPILED = [(proof, re.compile(p)) for proof, p in RULES]
DEFAULT = "link"
SEED = 7


def classify(text: str) -> str:
    t = (text or "").lower()
    for proof, rx in COMPILED:
        if rx.search(t):
            return proof
    return DEFAULT


def task_text(t) -> str:
    return t if isinstance(t, str) else (t or {}).get("text", "")


def dump_like(data, raw: str) -> str:
    """JSON in the file's own layout (its indent and whether it ends with a newline), so only the tasks change."""
    m = re.search(r"\n( +)\S", raw)
    out = json.dumps(data, indent=len(m.group(1)) if m else 2, ensure_ascii=False)
    return out + ("\n" if raw.endswith("\n") else "")


def files():
    return sorted(QUIZZES.glob("*.json"))


def run(check: bool = False) -> int:
    counts: Counter = Counter()
    rows = []
    wrong = []
    for f in files():
        raw = f.read_text()
        data = json.loads(raw)
        changed = False
        for sid, step in data.get("steps", {}).items():
            tasks = step.get("tasks") or []
            out = []
            for t in tasks:
                text = task_text(t)
                want = {"text": text, "proof": classify(text)}
                if t != want:
                    changed = True
                    wrong.append(f"{f.stem} {sid}: {text[:60]}")
                out.append(want)
                counts[want["proof"]] += 1
                rows.append((f.stem, sid, want["proof"], text))
            if tasks:
                step["tasks"] = out
        if changed and not check:
            f.write_text(dump_like(data, raw))
    if check:
        for w in wrong[:20]:
            print("not classified:", w)
        return 1 if wrong else 0
    total = sum(counts.values())
    print(f"{total} tasks in {len(files())} roles")
    for p in PROOFS:
        print(f"  {p:<6} {counts[p]}")
    print(f"\n20 random examples (seed {SEED}):")
    for role, sid, proof, text in random.Random(SEED).sample(rows, min(20, len(rows))):
        print(f"  [{proof}] {role} {sid}: {text}")
    return 0


if __name__ == "__main__":
    sys.exit(run("--check" in sys.argv[1:]))
