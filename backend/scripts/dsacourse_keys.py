"""DSA course mode (PLAN DSA-BEGINNER): writes the server's copy of the DSA course's order and problem ids.

  app/lessons/dsacourse_keys.json   from the frontend (do not edit by hand):
    start       the Start here item ids (frontend content/dsacourse/order.json)
    chapters    {chapter id: [lesson ids in course order]} (order.json), and titles {chapter id: title}
    live        the lessons whose step file is in the app (content/courses/dsa/lessons/<id>.json), in course order
    redirects   {old lesson id: the lesson it was folded into}
    lessons     {lesson: {practice: [10 ids], assignment: id}} of every finished lesson
                (content/dsacourse/lessons/<id>.json with "finished": true)
    questions   {question id: {lesson, kind, level}}
    grand       {chapter id: problem id} of every finished grand assignment (content/dsacourse/grand/<chapter>.json)
    quizzes     {chapter id: chapter quiz id} for the chapters whose course.json names one
    quickCheck  {key: [right option per question], why: [explanations], pass: right answers needed}
                (content/dsacourse/start/dsa-start-check.json; a live build takes the answers out of the browser's copy)

The server records course question passes against these ids (app/lessons/dsacourse.py), works out the course order,
strict completion and the exam lock from them (catalog.py, finished.py, exams.py). tests/test_dsacourse.py fails when
the file is out of date.

    cd backend && uv run python scripts/dsacourse_keys.py              (DSA)
    cd backend && uv run python scripts/dsacourse_keys.py --course py  (PLAN PY: the Python course, content/pycourse/
                                                                        into pycourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course js  (the JavaScript course, content/jscourse/
                                                                        into jscourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course pe  (the Prompt engineering course,
                                                                        content/pecourse/ into pecourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course ge  (the GenAI engineering course,
                                                                        content/gecourse/ into gecourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course ag  (the Agentic AI course, content/agcourse/
                                                                        into agcourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course pm  (the AI product management course,
                                                                        content/pmcourse/ into pmcourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course da  (the Data analysis course, content/dacourse/
                                                                        into dacourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course st  (the Statistics course, content/stcourse/
                                                                        into stcourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course pb  (the Power BI course, content/pbcourse/ into
                                                                        pbcourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course excel  (the Excel course, content/excelcourse/
                                                                           into excelcourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course aptitude  (the Aptitude course,
                                                    content/aptitudecourse/ into aptitudecourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course ml  (the Machine learning course, content/mlcourse/
                                                                        into mlcourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course dl  (the Deep learning course, content/dlcourse/
                                                                        into dlcourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course nl  (the NLP course, content/nlcourse/ into
                                                                        nlcourse_keys.json)
    cd backend && uv run python scripts/dsacourse_keys.py --course mlops  (the MLOps course, content/mlopscourse/
                                                                           into mlopscourse_keys.json)

The Python and JavaScript courses' Chapter 0 (no code yet) has no assignment: its lessons list their picture exercises
or typing tasks as practice items (any number), and "assignment" is null.

The Prompt engineering course has no quick check ("quickCheck": null) and no Chapter 0: each finished lesson has 5
practice items, then exactly one assignment. A prompt question ("type": "prompt") also carries what the server needs to
score a prompt again (app/lessons/pecourse.py): "type", its must-haves' id and concepts, and refTokens; a Python one
(Chapter 7) the same as the Python course's. The AI product management course the same way, every question a prompt
question (a prompt or a short written task, scored alike). The Power BI course the same way (a DAX measure or a
short written design answer, scored alike).

The GenAI engineering course is built the same way (no quick check, no Chapter 0, 10 practice items and one assignment
per finished lesson), and every question is a Python program, so nothing extra is carried. The Agentic AI course
is the same, and so is the Data analysis course (Python with pandas, reading CSV files), and the Statistics course
(plain Python on lists of made-up college data), and the Machine learning course (Python with numpy, pandas and
scikit-learn, reading CSV files), the Deep learning course (numpy by hand, PyTorch only to read),
the NLP course (plain Python by hand, spaCy and Hugging Face only to read)
and the MLOps course (plain Python, numpy and pandas; MLflow, DVC, FastAPI and Docker only to read). The Excel
course too (a formula typed into a small sheet, judged in the browser by nm7's own spreadsheet engine); its "live"
lessons are the 49 of the first Excel course, whose step files are in the app, plus any new lesson once its step
file is written.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
# the name in the file's note
NAMES = {"dsa": "DSA", "py": "Python", "js": "JavaScript", "pe": "Prompt engineering", "ge": "GenAI engineering"}
NAMES["ag"] = "Agentic AI"
NAMES["pm"] = "AI product management"
NAMES["da"] = "Data analysis"
NAMES["st"] = "Statistics"
NAMES["pb"] = "Power BI"
NAMES["excel"] = "Excel"
NAMES["aptitude"] = "Aptitude"
NAMES["ml"] = "Machine learning"
NAMES["dl"] = "Deep learning"
NAMES["nl"] = "NLP"
NAMES["mlops"] = "MLOps"
NO_CODE_CH0 = ("py", "js")  # the courses whose Chapter 0 (Before you code) has no code and no assignment


class Paths:
    def __init__(self, course: str = "dsa") -> None:
        mode = "dsacourse" if course == "dsa" else f"{course}course"
        self.course = course
        self.order = CONTENT / mode / "order.json"
        self.catalog = CONTENT / "courses" / course / "course.json"
        self.steps = CONTENT / "courses" / course / "lessons"
        self.lessons = CONTENT / mode / "lessons"
        self.grand = CONTENT / mode / "grand"
        self.check = CONTENT / mode / "start" / f"{course}-start-check.json"
        self.out = ROOT / "backend" / "app" / "lessons" / f"{mode}_keys.json"
        self.note = (
            f"{NAMES.get(course, course)} course mode: written by backend/scripts/dsacourse_keys.py from "
            "the frontend course content (do not edit by hand)."
        )
        # PLAN PY: the chapter with no assignment (Chapter 0, no code yet; the JavaScript course the same)
        self.no_assignment = {f"{course}-ch0"} if course in NO_CODE_CH0 else set()
        self.practice = 10


P = Paths()


def read(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def prompt_keys(q: dict) -> dict:
    """What the server scores a prompt question with (nothing for any other question)."""
    if q.get("type") != "prompt":
        return {}
    must = [{"id": m["id"], "concepts": m["concepts"]} for m in q["mustHaves"]]
    return {"type": "prompt", "mustHaves": must, "refTokens": int(q.get("refTokens") or 0)}


# the courses whose "put the steps in order" exercises are marked again on the server (the Excel course's action
# lessons, app/lessons/excelcourse.py); the Python and JavaScript courses' Chapter 0 exercises are the browser's
MARKED_ORDER = ("excel",)


def answer_keys(q: dict, course: str = "") -> dict:
    """What the server marks an Aptitude or Excel question with (nothing for any other question): a multiple-choice
    question's right option, a number answer with how close it must be, or (the Excel course) how many steps an order
    exercise has (its steps are stored in the right order, so the right answer is 0, 1, 2, ...)."""
    if q.get("type") == "order" and course in MARKED_ORDER:
        return {"type": "order", "steps": len(q["steps"])}
    if q.get("type") == "choice":
        return {"type": "choice", "answer": int(q["answer"]), "options": len(q["options"])}
    if q.get("type") == "number":
        return {"type": "number", "answer": q["answer"], "tolerance": q.get("tolerance", 0)}
    return {}


def build(p: Paths = P) -> dict:
    order = read(p.order)
    course = read(p.catalog)
    chapters = {c["id"]: [x["id"] for x in c["lessons"]] for c in order["chapters"]}
    ids = [x for ls in chapters.values() for x in ls]
    no_asg = {x for ch in p.no_assignment for x in chapters.get(ch, [])}
    have = {f.stem for f in p.steps.glob("*.json")}
    lessons: dict[str, dict] = {}
    questions: dict[str, dict] = {}
    for f in sorted(p.lessons.glob("*.json")):
        x = read(f)
        if x["lesson"] not in ids:
            raise SystemExit(f"{f.relative_to(ROOT)}: {x['lesson']} is not in order.json")
        if not x.get("finished"):
            continue
        qs = x["questions"]
        practice = [q["id"] for q in qs if q["kind"] == "practice"]
        assignment = [q["id"] for q in qs if q["kind"] == "assignment"]
        if x["lesson"] in no_asg:
            if not practice or assignment:
                raise SystemExit(f"{f.relative_to(ROOT)}: a Chapter 0 lesson has exercises and no assignment")
        elif len(practice) != p.practice or len(assignment) != 1 or qs[-1]["kind"] != "assignment":
            need = f"needs {p.practice} practice problems, then exactly one assignment"
            raise SystemExit(f"{f.relative_to(ROOT)}: {need}")
        lessons[x["lesson"]] = {"practice": practice, "assignment": assignment[0] if assignment else None}
        for q in qs:
            questions[q["id"]] = {"lesson": x["lesson"], "kind": q["kind"], "level": q["level"], **prompt_keys(q),
                                  **answer_keys(q, p.course)}  # fmt: skip
    grand: dict[str, str] = {}
    for f in sorted(p.grand.glob("*.json"), key=lambda p: int(p.stem.rsplit("ch", 1)[-1])):
        x = read(f)
        if x.get("finished"):
            grand[x["chapter"]] = x["problem"]["id"]
    check = read(p.check) if p.check.is_file() else None  # (Prompt engineering: no quick check)
    return {
        "_note": p.note,
        "start": [x["id"] for x in order["startHere"]],
        "chapters": chapters,
        "titles": {c["id"]: c["title"] for c in order["chapters"]},
        "live": [x for x in ids if x in have],
        "redirects": order.get("redirects") or {},
        "lessons": lessons,
        "questions": questions,
        "grand": grand,
        "quizzes": {c["id"]: c["quiz"] for c in course["chapters"] if c.get("quiz")},
        "quickCheck": {
            "key": [q["answer"] for q in check["quiz"]],
            "why": [q["explain"] for q in check["quiz"]],
            "pass": check["pass"],
        }
        if check
        else None,
    }


def text(p: Paths = P) -> str:
    return json.dumps(build(p), indent=1, ensure_ascii=False) + "\n"


def main() -> int:
    args = sys.argv[1:]
    p = Paths(args[args.index("--course") + 1]) if "--course" in args else P
    p.out.write_text(text(p), encoding="utf-8")
    print(f"wrote {p.out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
