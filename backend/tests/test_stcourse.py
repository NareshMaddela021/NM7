"""The Statistics course in course mode on the server, the twin of test_gecourse.py. The keys file is the frontend's
course order and question ids (stcourse_keys.json is up to date); the course has Start here (two videos, no quick
check), chapters 1 to 8 and 23 planned lessons (25 video slots with Start here); there is no quick check, so nothing is
skipped; the exam lock asks every planned lesson and no grand assignment; Admin has a video slot for all 25.
Every question is a Python program run in the browser, so its result is the browser's, and only Python is taken. Runs
on the test MongoDB with fake people only."""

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
from app.lessons import stcourse as G
from app.lessons.codecourse import course_module

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [4, 3, 3, 3, 3, 3, 3, 1]  # lessons per chapter, 1 to 8

# a made-up Python question (no lesson content is needed for the rules)
LESSON = "st-1-1"
QID = "st-1-1-q1"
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
    real = C.code_keys("st")
    keys = {**real, "lessons": {**real["lessons"], LESSON: {"practice": [QID], "assignment": None}},
            "questions": {**real["questions"], QID: QUESTION}}  # fmt: skip
    monkeypatch.setattr(G.COURSE_MODE, "keys", lambda: keys)
    monkeypatch.setitem(C.LESSONS, "st", (*C.LESSONS["st"], LESSON))


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course st` after changing the Statistics course content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "stcourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("st"))
    assert "Statistics course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "stcourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["st"]
    assert list(chapters) == [f"st-ch{n}" for n in range(1, 9)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["st"] == 23
    assert C.CODE_START["st"] == ("st-start-why", "st-start-kinds")
    assert C.chapter_id("st-1-1") == "st-ch1" and C.chapter_id("st-8-1") == "st-ch8"
    assert C.code_keys("st")["titles"]["st-ch1"] == "Describing data"
    assert [c["lang"] for c in order["chapters"]] == ["python"] * 8
    assert course_module("st") is G and G.RUN_LANGS == ("python",)
    assert "st-1-1" in C.code_keys("st")["lessons"] and "st-1-1" in C.LESSONS["st"]  # the sample lesson is live
    for lesson, k in C.code_keys("st")["lessons"].items():
        assert len(k["practice"]) == 10 and k["assignment"] and k["assignment"] not in k["practice"], lesson
        assert all(x.startswith(f"{lesson}-") for x in [*k["practice"], k["assignment"]]), lesson


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("a1")
    assert G.COURSE_MODE.quick_check is None and G.skipped_lessons() == ()
    assert await G.my_start(me, db) == {"check": None, "skips": []}
    with pytest.raises(ApiError) as e:
        await G.take_check(G.CheckIn(answers=[0]), me, db)
    assert e.value.code == "not_found"
    assert F.check_lessons("st") == () and "st" not in F.CHECKS
    p = await EX.chapter_progress(db, "a1", "st")
    assert p["chapters_done"] == 0 and p["next"]["chapter"] == "st-ch1"


def test_the_exam_lock_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("st"))
    assert len(items) == 8
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert len(lessons) == 23


def test_admin_has_25_video_slots():
    t = V.targets("st")
    assert {x for ids in C.CODE_CHAPTERS["st"].values() for x in ids} <= t
    assert {"st-start-why", "st-start-kinds"} <= t
    assert len({x for x in t if x.startswith("st-")}) == 25


async def test_a_python_result_is_the_browsers_and_only_python_runs(db, one_question):
    me = auth("a2")
    r = await G.result(QID, G.ResultIn(lang="python", passed=False), me, db)
    assert r["solved"] is False and r["first"] is False
    r = await G.result(QID, G.ResultIn(lang="python", passed=True), me, db)
    assert r["solved"] is True and r["first"] is True
    assert r["progress"]["practiceDone"] is True and "practise" in r["progress"]["steps"]
    for lang in ("prompt", "javascript", "java"):
        with pytest.raises(ApiError) as e:
            await G.result(QID, G.ResultIn(lang=lang, passed=True), me, db)
        assert e.value.code == "runs_later"
