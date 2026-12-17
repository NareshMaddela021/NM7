"""SQL course mode (PR CM4): writes the server's copy of the course coding questions and their sample databases.

  app/lessons/sqlcourse_keys.json   per question: lesson, kind (practice | assignment), db, solution, orderMatters,
                                    from frontend/src/content/sqlcourse/questions/<lesson>.json (Plan SQLP: practice
                                    questions, then exactly one assignment, last; anything else stops the script)
  app/lessons/sqlcourse_db/<db>.sql the 7 sample databases (CREATE and INSERT), copied from
                                    frontend/src/content/sqlcourse/db/<db>.sql (PR CM2) when they are there

The server marks a submitted query against these (app/lessons/sqlcourse.py), so a score never depends on the browser.
tests/test_sqlcourse.py fails when either is out of date.

    cd backend && uv run python scripts/sqlcourse_keys.py
"""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUESTIONS = ROOT / "frontend" / "src" / "content" / "sqlcourse" / "questions"
DBS = ROOT / "frontend" / "src" / "content" / "sqlcourse" / "db"
OUT = ROOT / "backend" / "app" / "lessons" / "sqlcourse_keys.json"
DB_OUT = ROOT / "backend" / "app" / "lessons" / "sqlcourse_db"
NOTE = (
    "SQL course mode (CM4): written by backend/scripts/sqlcourse_keys.py from the frontend course coding questions "
    "(do not edit by hand). The server marks course question submissions against these solutions."
)


def build() -> dict:
    questions: dict[str, dict] = {}
    lessons: dict[str, dict] = {}
    for f in sorted(QUESTIONS.glob("*.json")):
        x = json.loads(f.read_text(encoding="utf-8"))
        lesson = x["lesson"]
        entry = lessons.setdefault(lesson, {"practice": [], "assignment": None})
        for q in x["questions"]:
            questions[q["id"]] = {"lesson": lesson, "kind": q["kind"], "db": q["db"], "solution": q["solution"],
                                  "orderMatters": bool(q.get("orderMatters"))}  # fmt: skip
            if q["kind"] == "assignment":
                entry["assignment"] = q["id"]
            else:
                entry["practice"].append(q["id"])
        problem = shape_problem(x)
        if problem:
            raise SystemExit(f"{f.relative_to(ROOT)}: {problem}")
    return {"_note": NOTE, "lessons": lessons, "questions": questions}


def shape_problem(x: dict) -> str | None:
    """Plan SQLP: a lesson has practice questions, then exactly one assignment, last (None when the shape is right)."""
    qs = x.get("questions") or []
    kinds = [q.get("kind") for q in qs]
    if kinds.count("assignment") != 1:
        return f"needs exactly one assignment, has {kinds.count('assignment')}"
    if kinds[-1] != "assignment":
        return "the assignment must be the last question"
    if not all(k == "practice" for k in kinds[:-1]) or len(kinds) < 2:
        return "every question before the assignment is a practice question, and there is at least one"
    ids = [q.get("id") for q in qs]
    if len(set(ids)) != len(ids):
        return "two questions share an id"
    return None


def text() -> str:
    return json.dumps(build(), indent=1, ensure_ascii=False) + "\n"


def db_files() -> dict[str, str]:
    """{db id: its .sql text} from the frontend (empty until PR CM2's databases are in)."""
    return {f.stem: f.read_text(encoding="utf-8") for f in sorted(DBS.glob("*.sql"))} if DBS.is_dir() else {}


def main() -> int:
    OUT.write_text(text(), encoding="utf-8")
    dbs = db_files()
    if dbs:
        DB_OUT.mkdir(exist_ok=True)
        for name in dbs:
            shutil.copyfile(DBS / f"{name}.sql", DB_OUT / f"{name}.sql")
    print(f"wrote {OUT.relative_to(ROOT)} and {len(dbs)} databases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
