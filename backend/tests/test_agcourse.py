"""The Agentic AI course in course mode on the server, the twin of test_gecourse.py. The keys file is the frontend's
course order and question ids (agcourse_keys.json is up to date); the course has Start here (two videos, no quick
check), chapters 1 to 9 and 27 planned lessons (29 video slots with Start here); there is no quick check, so nothing is
skipped; the exam lock asks every planned lesson and no grand assignment; Admin has a video slot for all 29.
Every question is a Python program run in the browser, so its result is the browser's, and only Python is taken. Runs
on the test MongoDB with fake people only."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.errors import ApiError
from app.courses import videos as V
from app.lessons import agcourse as G
from app.lessons import catalog as C
from app.lessons import exams as EX
from app.lessons import finished as F
from app.lessons.codecourse import course_module

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [3, 3, 3, 3, 4, 3, 3, 3, 2]  # lessons per chapter, 1 to 9

# a made-up Python question (no lesson content is needed for the rules)
LESSON = "ag-3-1"
QID = "ag-3-1-q1"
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
    real = C.code_keys("ag")
    keys = {**real, "lessons": {**real["lessons"], LESSON: {"practice": [QID], "assignment": None}},
            "questions": {**real["questions"], QID: QUESTION}}  # fmt: skip
    monkeypatch.setattr(G.COURSE_MODE, "keys", lambda: keys)
    monkeypatch.setitem(C.LESSONS, "ag", (*C.LESSONS["ag"], LESSON))


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course ag` after changing the Agentic AI course content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "agcourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("ag"))
    assert "Agentic AI course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "agcourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["ag"]
    assert list(chapters) == [f"ag-ch{n}" for n in range(1, 10)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["ag"] == 27
    assert C.CODE_START["ag"] == ("ag-start-what", "ag-start-kinds")
    assert C.chapter_id("ag-1-1") == "ag-ch1" and C.chapter_id("ag-9-2") == "ag-ch9"
    assert C.code_keys("ag")["titles"]["ag-ch3"] == "Building an agent"
    assert [c["lang"] for c in order["chapters"]] == ["python"] * 9
    assert course_module("ag") is G and G.RUN_LANGS == ("python",)
    assert "ag-3-1" in C.code_keys("ag")["lessons"] and "ag-3-1" in C.LESSONS["ag"]  # the sample lesson is live
    for lesson, k in C.code_keys("ag")["lessons"].items():
        assert len(k["practice"]) == 10 and k["assignment"] and k["assignment"] not in k["practice"], lesson
        assert all(x.startswith(f"{lesson}-") for x in [*k["practice"], k["assignment"]]), lesson


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("a1")
    assert G.COURSE_MODE.quick_check is None and G.skipped_lessons() == ()
    assert await G.my_start(me, db) == {"check": None, "skips": []}
    with pytest.raises(ApiError) as e:
        await G.take_check(G.CheckIn(answers=[0]), me, db)
    assert e.value.code == "not_found"
    assert F.check_lessons("ag") == () and "ag" not in F.CHECKS
    p = await EX.chapter_progress(db, "a1", "ag")
    assert p["chapters_done"] == 0 and p["next"]["chapter"] == "ag-ch1"


def test_the_exam_lock_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("ag"))
    assert len(items) == 9
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert len(lessons) == 27


def test_admin_has_29_video_slots():
    t = V.targets("ag")
    assert {x for ids in C.CODE_CHAPTERS["ag"].values() for x in ids} <= t
    assert {"ag-start-what", "ag-start-kinds"} <= t
    assert len({x for x in t if x.startswith("ag-")}) == 29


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
