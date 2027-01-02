"""nm7 Courses (PR L1, L3): writes app/lessons/lesson_extras.json from the frontend's lesson extras files
(frontend/src/content/courses/<course>/extras/<lesson>.json) and lesson files (a lesson's video). The server keeps only
what it needs to check the 6 steps: which steps a lesson has, the Quiz's right options (to mark the answers), and how
many checks the Assignment has. tests/test_lesson_steps.py fails when the file is out of date.

PR L3: also writes app/lessons/course_tests.json, the course exam banks (content/courses/<course>/exam.json) and the
grand assignments (content/courses/<course>/grand/<chapter>.json) whole: the server sends their questions without the
answers and checks them itself (app/lessons/exams.py); no browser code imports these files.
tests/test_course_exams.py fails when it is out of date.

    cd backend && uv run python scripts/lesson_extras.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content" / "courses"
COURSE_QUESTIONS = ROOT / "frontend" / "src" / "content" / "sqlcourse" / "questions"
DSA_COURSE = ROOT / "frontend" / "src" / "content" / "dsacourse" / "lessons"  # PLAN DSA-BEGINNER course files
PY_COURSE = ROOT / "frontend" / "src" / "content" / "pycourse" / "lessons"  # PLAN PY: the Python course's files
JS_COURSE = ROOT / "frontend" / "src" / "content" / "jscourse" / "lessons"  # the JavaScript course's files
PE_COURSE = ROOT / "frontend" / "src" / "content" / "pecourse" / "lessons"  # the Prompt engineering course's files
GE_COURSE = ROOT / "frontend" / "src" / "content" / "gecourse" / "lessons"  # the GenAI engineering course's files
AG_COURSE = ROOT / "frontend" / "src" / "content" / "agcourse" / "lessons"  # the Agentic AI course's files
PM_COURSE = ROOT / "frontend" / "src" / "content" / "pmcourse" / "lessons"  # the AI product management course's
DA_COURSE = ROOT / "frontend" / "src" / "content" / "dacourse" / "lessons"  # the Data analysis course's files
ST_COURSE = ROOT / "frontend" / "src" / "content" / "stcourse" / "lessons"  # the Statistics course's files
PB_COURSE = ROOT / "frontend" / "src" / "content" / "pbcourse" / "lessons"  # the Power BI course's files
EXCEL_COURSE = ROOT / "frontend" / "src" / "content" / "excelcourse" / "lessons"  # the Excel course's (PR EXCEL-L)
APT_COURSE = ROOT / "frontend" / "src" / "content" / "aptitudecourse" / "lessons"  # the Aptitude course's (PR APT-L)
ML_COURSE = ROOT / "frontend" / "src" / "content" / "mlcourse" / "lessons"  # the Machine learning course's files
DL_COURSE = ROOT / "frontend" / "src" / "content" / "dlcourse" / "lessons"  # the Deep learning course's files
NL_COURSE = ROOT / "frontend" / "src" / "content" / "nlcourse" / "lessons"  # the NLP course's files
MLOPS_COURSE = ROOT / "frontend" / "src" / "content" / "mlopscourse" / "lessons"  # the MLOps course's files
OUT = ROOT / "backend" / "app" / "lessons" / "lesson_extras.json"
TESTS_OUT = ROOT / "backend" / "app" / "lessons" / "course_tests.json"
TESTS_NOTE = (
    "nm7 Courses (L3): written by backend/scripts/lesson_extras.py from the frontend exam banks and grand assignments "
    "(do not edit by hand). The server alone reads it: questions go to the browser without their answers."
)
# Plan SQL-COURSE-FIX (E16): the courses whose lesson MCQ answers and explanations reach the browser only from the
# server (app/lessons/steps.py reveal; the build leaves them out of the extras files, frontend vite.config.js)
REVEALED_BY_SERVER = (
    "sql",
    "dsa",
    "py",
    "js",
    "pe",
    "ge",
    "ag",
    "pm",
    "da",
    "st",
    "pb",
    "excel",
    "aptitude",
    "ml",
    "dl",
    "nl",
    "mlops",
)
ENGINES = ("sql",)  # the Assignment engines the lesson page can check (frontend lib/lessons/extras ASSIGNMENT_ENGINES)
NOTE = (
    "nm7 Courses, the 6-step lesson: written by backend/scripts/lesson_extras.py from the frontend extras files "
    "(do not edit by hand). Per lesson: video, cheatSheet, quiz (the right option per question), checks (the "
    "Assignment's number of checks, browser-checked), quizWhy (the SQL course: each question's explanation, sent only "
    "once it may be shown), courseAssignment (Plan SQLP: the lesson's one assignment is a "
    "SQL course question marked on the server), intro (PR L6-SQL: the lesson has an intro card), topic (the chapter "
    "whose topic intro is read as a step of this lesson, its first)."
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
            if f.parents[1].name in REVEALED_BY_SERVER:
                out["quizWhy"] = [q.get("explain") or "" for q in x["quiz"]]
        a = x.get("assignment")
        if a and (COURSE_QUESTIONS / f"{f.stem}.json").is_file():
            raise SystemExit(f"{f.relative_to(ROOT)}: this lesson's one assignment is in its course questions file; "
                             "remove the extras assignment")  # fmt: skip
        if a and a.get("engine") in ENGINES:
            out["checks"] = len(a.get("checks") or [])
    # Plan SQLP: a SQL course lesson's one assignment is the last question of content/sqlcourse/questions/<lesson>.json,
    # marked on the server by app/lessons/sqlcourse.py (which records the Assignment step itself)
    for f in sorted(COURSE_QUESTIONS.glob("*.json")):
        x = json.loads(f.read_text(encoding="utf-8"))
        if any(q.get("kind") == "assignment" for q in x.get("questions") or []):
            lessons.setdefault(x["lesson"], {})["courseAssignment"] = True
    # PLAN DSA-BEGINNER: a finished DSA course lesson's assignment is its last course question (marked by
    # app/lessons/dsacourse.py), and its intro card is a reading step like SQL's
    # (PLAN PY: the Python course's files the same way; a Chapter 0 lesson has exercises and no assignment)
    # (and the JavaScript, Prompt engineering, GenAI engineering, Agentic AI, AI product management and Data analysis
    # courses',
    # built like the Python course)
    code_courses = (
        DSA_COURSE,
        PY_COURSE,
        JS_COURSE,
        PE_COURSE,
        GE_COURSE,
        AG_COURSE,
        PM_COURSE,
        DA_COURSE,
        ST_COURSE,
        PB_COURSE,
        EXCEL_COURSE,
        APT_COURSE,
        ML_COURSE,
        DL_COURSE,
        NL_COURSE,
        MLOPS_COURSE,
    )
    for f in [x for d in code_courses for x in sorted(d.glob("*.json"))]:
        x = json.loads(f.read_text(encoding="utf-8"))
        if x.get("finished"):
            out = lessons.setdefault(x["lesson"], {})
            if any(q.get("kind") == "assignment" for q in x.get("questions") or []):
                out["courseAssignment"] = True
            out["intro"] = True
    # PR L6-SQL: the reading steps, from content/courses/<course>/intros/ (a lesson's card, a chapter's topic intro)
    for f in sorted(CONTENT.glob("*/intros/*.json")):
        x = json.loads(f.read_text(encoding="utf-8"))
        if x.get("lesson"):
            lessons.setdefault(x["lesson"], {})["intro"] = True
        elif x.get("chapter"):
            plan = json.loads((f.parents[1] / "course.json").read_text(encoding="utf-8"))
            ch = next((c for c in plan["chapters"] if c["id"] == x["chapter"]), None)
            if ch and ch["lessons"]:
                lessons.setdefault(ch["lessons"][0]["id"], {})["topic"] = x["chapter"]
    return {"_note": NOTE, "lessons": dict(sorted(lessons.items()))}


def text() -> str:
    return json.dumps(build(), indent=2, ensure_ascii=False) + "\n"


def build_tests() -> dict:
    exams: dict[str, dict] = {}
    grand: dict[str, dict] = {}
    for f in sorted(CONTENT.glob("*/exam.json")):
        course = f.parent.name
        title = json.loads((f.parent / "course.json").read_text(encoding="utf-8"))["title"]
        x = json.loads(f.read_text(encoding="utf-8"))
        exams[course] = {"title": title, "settings": x["settings"], "questions": x["questions"]}
    for f in sorted(CONTENT.glob("*/grand/*.json"), key=lambda p: (p.parent.parent.name, p.stem)):
        x = json.loads(f.read_text(encoding="utf-8"))
        grand[f.stem] = {"course": f.parent.parent.name, **x}
    return {"_note": TESTS_NOTE, "exams": exams, "grand": grand}


def tests_text() -> str:
    return json.dumps(build_tests(), indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    OUT.write_text(text(), encoding="utf-8")
    TESTS_OUT.write_text(tests_text(), encoding="utf-8")
    sys.stdout.write(f"wrote {OUT.relative_to(ROOT)} and {TESTS_OUT.relative_to(ROOT)}\n")
