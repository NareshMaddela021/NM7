"""The Data analysis course in course mode on the server, the twin of test_agcourse.py. The keys file is the frontend's
course order and question ids (dacourse_keys.json is up to date); the course has Start here (two videos, no quick
check), chapters 1 to 7 and 21 planned lessons (23 video slots with Start here); there is no quick check, so nothing is
skipped; the exam lock asks every planned lesson and no grand assignment; Admin has a video slot for all 23.
Every question is a Python program with pandas run in the browser, so its result is the browser's, and only Python is
taken. Runs on the test MongoDB with fake people only."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.errors import ApiError
from app.courses import videos as V
from app.lessons import catalog as C
from app.lessons import dacourse as G
from app.lessons import exams as EX
from app.lessons import finished as F
from app.lessons.codecourse import course_module

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [4, 3, 3, 3, 3, 3, 2]  # lessons per chapter, 1 to 7

# a made-up Python question (no lesson content is needed for the rules)
LESSON = "da-3-1"
QID = "da-3-1-q1"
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
    real = C.code_keys("da")
    keys = {**real, "lessons": {**real["lessons"], LESSON: {"practice": [QID], "assignment": None}},
            "questions": {**real["questions"], QID: QUESTION}}  # fmt: skip
    monkeypatch.setattr(G.COURSE_MODE, "keys", lambda: keys)
    monkeypatch.setitem(C.LESSONS, "da", (*C.LESSONS["da"], LESSON))


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course da` after changing the Data analysis course content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "dacourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("da"))
    assert "Data analysis course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "dacourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["da"]
    assert list(chapters) == [f"da-ch{n}" for n in range(1, 8)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["da"] == 21
    assert C.CODE_START["da"] == ("da-start-what", "da-start-setup")
    assert C.chapter_id("da-1-1") == "da-ch1" and C.chapter_id("da-7-2") == "da-ch7"
    assert C.code_keys("da")["titles"]["da-ch3"] == "Summarising"
    assert [c["lang"] for c in order["chapters"]] == ["python"] * 7
    assert course_module("da") is G and G.RUN_LANGS == ("python",)
    assert "da-3-1" in C.code_keys("da")["lessons"] and "da-3-1" in C.LESSONS["da"]  # the sample lesson is live
    for lesson, k in C.code_keys("da")["lessons"].items():
        assert len(k["practice"]) == 10 and k["assignment"] and k["assignment"] not in k["practice"], lesson
        assert all(x.startswith(f"{lesson}-") for x in [*k["practice"], k["assignment"]]), lesson


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("d1")
    assert G.COURSE_MODE.quick_check is None and G.skipped_lessons() == ()
    assert await G.my_start(me, db) == {"check": None, "skips": []}
    with pytest.raises(ApiError) as e:
        await G.take_check(G.CheckIn(answers=[0]), me, db)
    assert e.value.code == "not_found"
    assert F.check_lessons("da") == () and "da" not in F.CHECKS
    p = await EX.chapter_progress(db, "d1", "da")
    assert p["chapters_done"] == 0 and p["next"]["chapter"] == "da-ch1"


def test_the_exam_lock_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("da"))
    assert len(items) == 7
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert len(lessons) == 21


def test_admin_has_23_video_slots():
    t = V.targets("da")
    assert {x for ids in C.CODE_CHAPTERS["da"].values() for x in ids} <= t
    assert {"da-start-what", "da-start-setup"} <= t
    assert len({x for x in t if x.startswith("da-")}) == 23


async def test_a_python_result_is_the_browsers_and_only_python_runs(db, one_question):
    me = auth("d2")
    r = await G.result(QID, G.ResultIn(lang="python", passed=False), me, db)
    assert r["solved"] is False and r["first"] is False
    r = await G.result(QID, G.ResultIn(lang="python", passed=True), me, db)
    assert r["solved"] is True and r["first"] is True
    assert r["progress"]["practiceDone"] is True and "practise" in r["progress"]["steps"]
    for lang in ("prompt", "javascript", "java"):
        with pytest.raises(ApiError) as e:
            await G.result(QID, G.ResultIn(lang=lang, passed=True), me, db)
        assert e.value.code == "runs_later"


def test_every_question_runs_python_with_pandas_on_csv_files():
    """The browser loads pandas for these (lib/coding/engine-coding.js); each test writes its own CSV file."""
    for f in sorted((CONTENT / "dacourse" / "lessons").glob("*.json")):
        x = json.loads(f.read_text(encoding="utf-8"))
        if not x.get("finished"):
            continue
        for q in x["questions"]:
            assert q["type"] == "program" and q["packages"] == ["pandas"], q["id"]
            assert all(any(n.endswith(".csv") for n in t["files"]) for t in q["tests"]), q["id"]
