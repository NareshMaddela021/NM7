"""The MLOps course in course mode on the server, the twin of test_nlcourse.py. The keys file is the frontend's course
order and question ids (mlopscourse_keys.json is up to date); the course has Start here (three videos, 0.1 to 0.3, no
quick check), chapters 1 to 10 and 37 planned lessons (40 video slots with Start here); there is no quick check, so
nothing is skipped; the exam lock asks every planned lesson and no grand assignment; Admin has a video slot for all
40. Every question is a Python program (plain Python, numpy and pandas) run in the browser, so its result is the
browser's, and only Python is taken. Until the course is complete it stays a Coming soon placeholder in the role
programs. Runs on the test MongoDB with fake people only."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.errors import ApiError
from app.courses import videos as V
from app.lessons import catalog as C
from app.lessons import exams as EX
from app.lessons import finished as F
from app.lessons import mlopscourse as G
from app.lessons.codecourse import course_module

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [4, 4, 3, 4, 4, 4, 5, 3, 3, 3]  # lessons per chapter, 1 to 10
START = ("mlops-start-what", "mlops-start-india", "mlops-start-tools")

# a made-up Python question (no lesson content is needed for the rules)
LESSON = "mlops-1-1"
QID = "mlops-1-1-q1"
QUESTION = {"lesson": LESSON, "kind": "practice", "level": "Easy"}


def auth(uid: str) -> SimpleNamespace:
    return SimpleNamespace(user=SimpleNamespace(id=uid))


def _keys_script():
    spec = importlib.util.spec_from_file_location("dsacourse_keys", ROOT / "backend" / "scripts" / "dsacourse_keys.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def one_question(monkeypatch):
    """The course with QUESTION in LESSON, live (the keys and the catalog, for this test only)."""
    real = C.code_keys("mlops")
    keys = {**real, "lessons": {**real["lessons"], LESSON: {"practice": [QID], "assignment": None}},
            "questions": {**real["questions"], QID: QUESTION}}  # fmt: skip
    monkeypatch.setattr(G.COURSE_MODE, "keys", lambda: keys)
    monkeypatch.setitem(C.LESSONS, "mlops", (*C.LESSONS["mlops"], LESSON))


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course mlops` after changing the MLOps course content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "mlopscourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("mlops"))
    assert "MLOps course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "mlopscourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["mlops"]
    assert list(chapters) == [f"mlops-ch{n}" for n in range(1, 11)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["mlops"] == 37
    assert C.CODE_START["mlops"] == START
    assert C.chapter_id("mlops-7-3") == "mlops-ch7" and C.chapter_id("mlops-10-3") == "mlops-ch10"
    assert C.code_keys("mlops")["titles"]["mlops-ch7"] == "Watching a live model"
    assert [c["lang"] for c in order["chapters"]] == ["python"] * 10
    assert course_module("mlops") is G and G.RUN_LANGS == ("python",)
    # Chapters 1 to 6 and the sample lesson 7.3 are live, the other 13 lessons are coming soon
    done = tuple(f"mlops-{c}-{k}" for c, n in ((1, 4), (2, 4), (3, 3), (4, 4), (5, 4), (6, 4)) for k in range(1, n + 1))
    assert C.LESSONS["mlops"] == (*done, "mlops-7-3")
    assert C.QUIZZES["mlops"] == {f"mlops-ch{n}": f"mlops-q{n}" for n in (1, 2, 3, 4, 5, 6)}  # once their files exist
    for lesson, k in C.code_keys("mlops")["lessons"].items():
        assert len(k["practice"]) == 10 and k["assignment"] and k["assignment"] not in k["practice"], lesson
        assert all(x.startswith(f"{lesson}-") for x in [*k["practice"], k["assignment"]]), lesson
    assert set(C.code_keys("mlops")["lessons"]) == set(C.LESSONS["mlops"])
    for lesson in C.LESSONS["mlops"]:
        levels = [C.code_keys("mlops")["questions"][f"{lesson}-q{n}"]["level"] for n in range(1, 12)]
        assert levels[:10] == ["Easy"] * 4 + ["Medium"] * 4 + ["Hard"] * 2 and levels[10] in ("Medium", "Hard"), lesson


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("mo1")
    assert G.COURSE_MODE.quick_check is None and G.skipped_lessons() == ()
    assert await G.my_start(me, db) == {"check": None, "skips": []}
    with pytest.raises(ApiError) as e:
        await G.take_check(G.CheckIn(answers=[0]), me, db)
    assert e.value.code == "not_found"
    assert F.check_lessons("mlops") == () and "mlops" not in F.CHECKS
    p = await EX.chapter_progress(db, "mo1", "mlops")
    assert p["chapters_done"] == 0 and p["next"]["chapter"] == "mlops-ch1"


def test_the_exam_lock_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("mlops"))
    assert len(items) == 10
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert len(lessons) == 37
    assert all(f"mlops-ch{n}" in EX.NO_GRAND for n in range(1, 11))


def test_admin_has_40_video_slots():
    t = V.targets("mlops")
    assert {x for ids in C.CODE_CHAPTERS["mlops"].values() for x in ids} <= t
    assert set(START) <= t and V.START["mlops"] == START
    assert len({x for x in t if x.startswith("mlops-")}) == 40


async def test_a_python_result_is_the_browsers_and_only_python_runs(db, one_question):
    me = auth("mo2")
    r = await G.result(QID, G.ResultIn(lang="python", passed=False), me, db)
    assert r["solved"] is False and r["first"] is False
    r = await G.result(QID, G.ResultIn(lang="python", passed=True), me, db)
    assert r["solved"] is True and r["first"] is True
    assert r["progress"]["practiceDone"] is True and "practise" in r["progress"]["steps"]
    for lang in ("prompt", "javascript", "java"):
        with pytest.raises(ApiError) as e:
            await G.result(QID, G.ResultIn(lang=lang, passed=True), me, db)
        assert e.value.code == "runs_later"


def test_the_course_everywhere():
    assert G.COURSE_MODE.me.prefix == "/api/me/mlopscourse"
    from app.college.course_assign_rules import COURSE_NAMES
    from app.social.rules import COURSE_TITLES

    assert COURSE_NAMES["mlops"] == "MLOps" and COURSE_TITLES["mlops"] == "MLOps, step by step"


def test_the_course_stays_a_placeholder_in_the_role_programs_until_it_is_complete():
    """Six role programs list MLOps. Until the course is complete (the last part removes "mlops" from the
    placeholders), it stays Coming soon there even though its sample lesson is live: a placeholder is never a built
    course in a program path."""
    from app.roleprograms import rules as R

    assert len(R.programs()) == 12
    have = [p["id"] for p in R.programs() if any(s["id"] == "mlops" for s in p["courses"])]
    assert have == ["ml-engineer", "data-engineer", "mlops-engineer", "ai-engineer", "genai-engineer",
                    "forward-deployed-engineer"]  # fmt: skip
    assert "mlops" in R.data()["placeholders"] and "mlops" in C.LESSONS
    assert "mlops" not in R.built_courses()
    path = R.path(R.program("mlops-engineer"), {})
    assert dict((s["id"], s["status"]) for s in path["steps"])["mlops"] == "soon"
