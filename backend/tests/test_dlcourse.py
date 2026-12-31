"""The Deep learning course in course mode on the server, the twin of test_mlcourse.py. The keys file is the
frontend's course order and question ids (dlcourse_keys.json is up to date); the course has Start here (four videos,
0.1 to 0.4, no quick check), chapters 1 to 17 and 67 planned lessons (71 video slots with Start here); there is no
quick check, so nothing is skipped; the exam lock asks every planned lesson and no grand assignment; Admin has a video
slot for all 71. Every question is a Python program (numpy, and pandas for a course CSV) run in the browser, so its
result is the browser's, and only Python is taken. Runs on the test MongoDB with fake people only."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.errors import ApiError
from app.courses import videos as V
from app.lessons import catalog as C
from app.lessons import dlcourse as G
from app.lessons import exams as EX
from app.lessons import finished as F
from app.lessons.codecourse import course_module

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [4, 4, 4, 4, 5, 3, 5, 5, 5, 3, 4, 3, 5, 3, 3, 3, 4]  # lessons per chapter, 1 to 17
START = ("dl-start-what", "dl-start-vsml", "dl-start-india", "dl-start-tools")

# a made-up Python question (no lesson content is needed for the rules)
LESSON = "dl-1-1"
QID = "dl-1-1-q1"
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
    real = C.code_keys("dl")
    keys = {**real, "lessons": {**real["lessons"], LESSON: {"practice": [QID], "assignment": None}},
            "questions": {**real["questions"], QID: QUESTION}}  # fmt: skip
    monkeypatch.setattr(G.COURSE_MODE, "keys", lambda: keys)
    monkeypatch.setitem(C.LESSONS, "dl", (*C.LESSONS["dl"], LESSON))


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course dl` after changing the Deep learning course content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "dlcourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("dl"))
    assert "Deep learning course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "dlcourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["dl"]
    assert list(chapters) == [f"dl-ch{n}" for n in range(1, 18)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["dl"] == 67
    assert C.CODE_START["dl"] == START
    assert C.chapter_id("dl-13-2") == "dl-ch13" and C.chapter_id("dl-17-4") == "dl-ch17"
    assert C.code_keys("dl")["titles"]["dl-ch13"] == "Attention and transformers"
    assert [c["lang"] for c in order["chapters"]] == ["python"] * 17
    assert course_module("dl") is G and G.RUN_LANGS == ("python",)
    # Chapters 1 to 12 and the sample lesson 13.2 are live, the other 17 lessons are coming soon
    sizes = {1: 4, 2: 4, 3: 4, 4: 4, 5: 5, 6: 3, 7: 5, 8: 5, 9: 5, 10: 3, 11: 4, 12: 3}
    assert C.LESSONS["dl"] == (*(f"dl-{c}-{k}" for c, n in sizes.items() for k in range(1, n + 1)), "dl-13-2")
    assert C.QUIZZES["dl"] == {f"dl-ch{n}": f"dl-q{n}" for n in sizes}  # named once their files are written
    for lesson, k in C.code_keys("dl")["lessons"].items():
        assert len(k["practice"]) == 10 and k["assignment"] and k["assignment"] not in k["practice"], lesson
        assert all(x.startswith(f"{lesson}-") for x in [*k["practice"], k["assignment"]]), lesson
    assert set(C.code_keys("dl")["lessons"]) == set(C.LESSONS["dl"])
    for lesson in C.LESSONS["dl"]:
        levels = [C.code_keys("dl")["questions"][f"{lesson}-q{n}"]["level"] for n in range(1, 12)]
        assert levels[:10] == ["Easy"] * 4 + ["Medium"] * 4 + ["Hard"] * 2 and levels[10] in ("Medium", "Hard"), lesson


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("m1")
    assert G.COURSE_MODE.quick_check is None and G.skipped_lessons() == ()
    assert await G.my_start(me, db) == {"check": None, "skips": []}
    with pytest.raises(ApiError) as e:
        await G.take_check(G.CheckIn(answers=[0]), me, db)
    assert e.value.code == "not_found"
    assert F.check_lessons("dl") == () and "dl" not in F.CHECKS
    p = await EX.chapter_progress(db, "m1", "dl")
    assert p["chapters_done"] == 0 and p["next"]["chapter"] == "dl-ch1"


def test_the_exam_lock_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("dl"))
    assert len(items) == 17
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert len(lessons) == 67
    assert all(f"dl-ch{n}" in EX.NO_GRAND for n in range(1, 18))


def test_admin_has_71_video_slots():
    t = V.targets("dl")
    assert {x for ids in C.CODE_CHAPTERS["dl"].values() for x in ids} <= t
    assert set(START) <= t and V.START["dl"] == START
    assert len({x for x in t if x.startswith("dl-")}) == 71


async def test_a_python_result_is_the_browsers_and_only_python_runs(db, one_question):
    me = auth("m2")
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
    assert G.COURSE_MODE.me.prefix == "/api/me/dlcourse"
    from app.college.course_assign_rules import COURSE_NAMES
    from app.social.rules import COURSE_TITLES

    assert COURSE_NAMES["dl"] == "Deep learning" and COURSE_TITLES["dl"] == "Deep learning, step by step"


def test_programs_list_the_course_as_built():
    """Deep learning was a placeholder (Coming soon) in the Data Scientist, ML Engineer and GenAI / LLM Engineer
    programs; now it is a built course there, like Machine learning after its part 1."""
    from app.roleprograms import rules as R

    assert "dl" not in R.data()["placeholders"] and "dl" in C.LESSONS
    have = [p["id"] for p in R.programs() if any(s["id"] == "dl" for s in p["courses"])]
    assert have == ["data-scientist", "ml-engineer", "genai-engineer"]
    assert R.data()["courses"]["dl"]["title"] == "Deep learning"
