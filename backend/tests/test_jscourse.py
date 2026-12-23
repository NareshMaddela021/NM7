"""The JavaScript course in course mode on the server, the twin of test_pycourse.py. The keys file is the frontend's
course order and problem ids (jscourse_keys.json is up to date); the course has Start here, chapters 0 to 14 and 75
planned lessons (77 video slots with Start here); a problem is passed only in JavaScript; a passed quick check
finishes Chapter 0; the exam lock asks every planned lesson and every grand assignment except Chapter 0's; Admin has a
video slot for all 77. Lessons are added chapter by chapter: the parts that need a written lesson run once one is
live. Runs on the test MongoDB with fake people only."""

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
from app.lessons import jscourse as J
from app.lessons.codecourse import course_module

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [5, 4, 6, 6, 5, 4, 6, 5, 6, 4, 5, 4, 5, 4, 6]  # lessons per chapter, 0 to 14


def auth(uid: str) -> SimpleNamespace:
    return SimpleNamespace(user=SimpleNamespace(id=uid))


def _keys_script():
    spec = importlib.util.spec_from_file_location("dsacourse_keys", ROOT / "backend" / "scripts" / "dsacourse_keys.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course js` after changing the JavaScript course content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "jscourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("js"))
    assert "JavaScript course mode" in json.loads(have)["_note"]


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "jscourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["js"]
    assert list(chapters) == [f"js-ch{n}" for n in range(15)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["js"] == 75
    assert C.CODE_START["js"] == ("js-start-what", "js-start-how", "js-start-check")
    assert C.chapter_id("js-0-3") == "js-ch0" and C.chapter_id("js-14-6") == "js-ch14"
    assert all(c["lang"] == "javascript" for c in order["chapters"])
    assert course_module("js") is J and J.RUN_LANGS == ("javascript",)
    for lesson, k in C.code_keys("js")["lessons"].items():
        if C.chapter_id(lesson) == "js-ch0":
            assert k["practice"] and k["assignment"] is None, lesson  # no assignment in Chapter 0
        else:
            assert len(k["practice"]) == 10 and k["assignment"] == f"{lesson}-q11", lesson


async def test_a_problem_passes_only_in_javascript(db):
    me = auth("j1")
    with pytest.raises(ApiError) as e:
        await J.result("js-9-9-q1", J.ResultIn(lang="javascript", passed=True), me, db)
    assert e.value.code == "not_found"  # not a problem of the course
    J.COURSE_MODE._runs_here("javascript")
    for lang in ("python", "java", "cpp"):
        with pytest.raises(ApiError) as e:
            J.COURSE_MODE._runs_here(lang)
        assert e.value.code == "runs_later"


async def test_the_quick_check_skips_chapter_0(db):
    uid, me = "j2", auth("j2")
    key = C.code_keys("js")["quickCheck"]["key"]
    assert len(key) == 8 and C.code_keys("js")["quickCheck"]["pass"] == 7
    r = await J.take_check(J.CheckIn(answers=[(a + 1) % 2 for a in key]), me, db)
    assert r["passed"] is False and r["key"] is None
    r = await J.take_check(J.CheckIn(answers=key), me, db)
    assert r["passed"] is True and r["key"] == key
    assert F.check_lessons("js") == C.CODE_CHAPTERS["js"]["js-ch0"]
    assert (await J.my_start(me, db))["skips"] == list(C.CODE_CHAPTERS["js"]["js-ch0"])
    p = await EX.chapter_progress(db, uid, "js")
    assert p["chapters_done"] == 1 and p["next"]["chapter"] == "js-ch1"


def test_the_exam_lock_asks_every_lesson_and_a_grand_assignment_except_chapter_0():
    items = dict(EX.chapter_items("js"))
    assert len(items) == 15
    grands = [x["id"] for its in items.values() for x in its if x["kind"] == "grand"]
    assert grands == [f"js-ch{n}" for n in range(1, 15)]
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert len(lessons) == 75


def test_admin_has_77_video_slots():
    t = V.targets("js")
    assert {x for ids in C.CODE_CHAPTERS["js"].values() for x in ids} <= t
    assert {"js-start-what", "js-start-how"} <= t and "js-start-check" not in t
    assert len({x for x in t if x.startswith("js-")}) == 77
