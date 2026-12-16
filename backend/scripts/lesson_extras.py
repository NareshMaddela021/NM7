"""nm7 Courses (PR L1): writes app/lessons/lesson_extras.json from the frontend's lesson extras files
(frontend/src/content/courses/<course>/extras/<lesson>.json) and lesson files (a lesson's video). The server keeps only
what it needs to check the 6 steps: which steps a lesson has, the Quiz's right options (to mark the answers), and how
many checks the Assignment has. tests/test_lesson_steps.py fails when the file is out of date.

    cd backend && uv run python scripts/lesson_extras.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content" / "courses"
OUT = ROOT / "backend" / "app" / "lessons" / "lesson_extras.json"
ENGINES = ("sql",)  # the Assignment engines the lesson page can check (frontend lib/lessons/extras ASSIGNMENT_ENGINES)
NOTE = (
    "nm7 Courses, the 6-step lesson: written by backend/scripts/lesson_extras.py from the frontend extras files "
    "(do not edit by hand). Per lesson: video, cheatSheet, quiz (the right option per question), checks (the "
    "Assignment's number of checks)."
)


def build() -> dict:
    lessons: dict[str, dict] = {}
    for f in sorted(CONTENT.glob("*/lessons/*.json")):
        video = (json.loads(f.read_text(encoding="utf-8")).get("video") or {}).get("src")
        if isinstance(video, str) and video.strip():
            lessons.setdefault(f.stem, {})["video"] = True
    for f in sorted(CONTENT.glob("*/extras/*.json")):
        x = json.loads(f.read_text(encoding="utf-8"))
        out = lessons.setdefault(f.stem, {})
        if x.get("cheatSheet"):
            out["cheatSheet"] = True
        if x.get("quiz"):
            out["quiz"] = [q["answer"] for q in x["quiz"]]
        a = x.get("assignment")
        if a and a.get("engine") in ENGINES:
            out["checks"] = len(a.get("checks") or [])
    return {"_note": NOTE, "lessons": dict(sorted(lessons.items()))}


def text() -> str:
    return json.dumps(build(), indent=2, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    OUT.write_text(text(), encoding="utf-8")
    sys.stdout.write(f"wrote {OUT.relative_to(ROOT)}\n")
