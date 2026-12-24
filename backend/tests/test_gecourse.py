"""The GenAI engineering course in course mode on the server, the twin of test_pecourse.py. The keys file is the
frontend's course order and question ids (gecourse_keys.json is up to date); the course has Start here (two videos, no
quick check), chapters 1 to 11 and 39 planned lessons (41 video slots with Start here); there is no quick check, so
nothing is skipped; the exam lock asks every planned lesson and no grand assignment; Admin has a video slot for all 41.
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
from app.lessons import gecourse as G
from app.lessons.codecourse import course_module

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [5, 5, 3, 4, 3, 4, 4, 4, 3, 3, 1]  # lessons per chapter, 1 to 11

# a made-up Python question (no lesson content is needed for the rules)
LESSON = "ge-7-2"
QID = "ge-7-2-q1"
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
    real = C.code_keys("ge")
    keys = {**real, "lessons": {**real["lessons"], LESSON: {"practice": [QID], "assignment": None}},
            "questions": {**real["questions"], QID: QUESTION}}  # fmt: skip
    monkeypatch.setattr(G.COURSE_MODE, "keys", lambda: keys)
    monkeypatch.setitem(C.LESSONS, "ge", (*C.LESSONS["ge"], LESSON))


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course ge` after changing the GenAI engineering course
    content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "gecourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("ge"))
    assert "GenAI engineering course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "gecourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["ge"]
    assert list(chapters) == [f"ge-ch{n}" for n in range(1, 12)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["ge"] == 39
    assert C.CODE_START["ge"] == ("ge-start-what", "ge-start-how")
    assert C.chapter_id("ge-1-1") == "ge-ch1" and C.chapter_id("ge-11-1") == "ge-ch11"
    assert C.code_keys("ge")["titles"]["ge-ch7"] == "RAG"
    assert [c["lang"] for c in order["chapters"]] == ["python"] * 11
    assert course_module("ge") is G and G.RUN_LANGS == ("python",)
    for lesson, k in C.code_keys("ge")["lessons"].items():
        assert len(k["practice"]) == 10 and k["assignment"] and k["assignment"] not in k["practice"], lesson
        assert all(x.startswith(f"{lesson}-") for x in [*k["practice"], k["assignment"]]), lesson


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("g1")
    assert G.COURSE_MODE.quick_check is None and G.skipped_lessons() == ()
    assert await G.my_start(me, db) == {"check": None, "skips": []}
    with pytest.raises(ApiError) as e:
        await G.take_check(G.CheckIn(answers=[0]), me, db)
    assert e.value.code == "not_found"
    assert F.check_lessons("ge") == () and "ge" not in F.CHECKS
    p = await EX.chapter_progress(db, "g1", "ge")
    assert p["chapters_done"] == 0 and p["next"]["chapter"] == "ge-ch1"


def test_the_exam_lock_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("ge"))
    assert len(items) == 11
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert len(lessons) == 39


def test_admin_has_41_video_slots():
    t = V.targets("ge")
    assert {x for ids in C.CODE_CHAPTERS["ge"].values() for x in ids} <= t
    assert {"ge-start-what", "ge-start-how"} <= t
    assert len({x for x in t if x.startswith("ge-")}) == 41


async def test_a_python_result_is_the_browsers_and_only_python_runs(db, one_question):
    me = auth("g2")
    r = await G.result(QID, G.ResultIn(lang="python", passed=False), me, db)
    assert r["solved"] is False and r["first"] is False
    r = await G.result(QID, G.ResultIn(lang="python", passed=True), me, db)
    assert r["solved"] is True and r["first"] is True
    assert r["progress"]["practiceDone"] is True and "practise" in r["progress"]["steps"]
    for lang in ("prompt", "javascript", "java"):
        with pytest.raises(ApiError) as e:
            await G.result(QID, G.ResultIn(lang=lang, passed=True), me, db)
        assert e.value.code == "runs_later"
