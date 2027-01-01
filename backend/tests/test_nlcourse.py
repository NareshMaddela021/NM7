"""The NLP course in course mode on the server, the twin of test_dlcourse.py. The keys file is the frontend's course
order and question ids (nlcourse_keys.json is up to date); the course has Start here (three videos, 0.1 to 0.3, no
quick check), chapters 1 to 9 and 27 planned lessons (30 video slots with Start here); there is no quick check, so
nothing is skipped; the exam lock asks every planned lesson and no grand assignment; Admin has a video slot for all
30. Every question is a Python program (plain Python with re, numpy or scikit-learn where needed) run in the browser,
so its result is the browser's, and only Python is taken. Runs on the test MongoDB with fake people only."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.errors import ApiError
from app.courses import videos as V
from app.lessons import catalog as C
from app.lessons import exam_rules as X
from app.lessons import exams as EX
from app.lessons import finished as F
from app.lessons import nlcourse as G
from app.lessons.codecourse import course_module

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [4, 4, 2, 3, 2, 3, 3, 2, 4]  # lessons per chapter, 1 to 9
START = ("nl-start-what", "nl-start-india", "nl-start-tools")

# a made-up Python question (no lesson content is needed for the rules)
LESSON = "nl-1-1"
QID = "nl-1-1-q1"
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
    real = C.code_keys("nl")
    keys = {**real, "lessons": {**real["lessons"], LESSON: {"practice": [QID], "assignment": None}},
            "questions": {**real["questions"], QID: QUESTION}}  # fmt: skip
    monkeypatch.setattr(G.COURSE_MODE, "keys", lambda: keys)
    monkeypatch.setitem(C.LESSONS, "nl", (*C.LESSONS["nl"], LESSON))


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course nl` after changing the NLP course content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "nlcourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("nl"))
    assert "NLP course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "nlcourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["nl"]
    assert list(chapters) == [f"nl-ch{n}" for n in range(1, 10)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["nl"] == 27
    assert C.CODE_START["nl"] == START
    assert C.chapter_id("nl-2-2") == "nl-ch2" and C.chapter_id("nl-9-4") == "nl-ch9"
    assert C.code_keys("nl")["titles"]["nl-ch2"] == "Text to numbers"
    assert [c["lang"] for c in order["chapters"]] == ["python"] * 9
    assert course_module("nl") is G and G.RUN_LANGS == ("python",)
    # all 27 lessons are live, and every chapter has its quiz
    assert C.LESSONS["nl"] == tuple(x for ids in chapters.values() for x in ids)
    assert len(C.LESSONS["nl"]) == 27
    assert C.QUIZZES["nl"] == {f"nl-ch{n}": f"nl-q{n}" for n in range(1, 10)}
    for lesson, k in C.code_keys("nl")["lessons"].items():
        assert len(k["practice"]) == 10 and k["assignment"] and k["assignment"] not in k["practice"], lesson
        assert all(x.startswith(f"{lesson}-") for x in [*k["practice"], k["assignment"]]), lesson
    assert set(C.code_keys("nl")["lessons"]) == set(C.LESSONS["nl"])
    for lesson in C.LESSONS["nl"]:
        levels = [C.code_keys("nl")["questions"][f"{lesson}-q{n}"]["level"] for n in range(1, 12)]
        assert levels[:10] == ["Easy"] * 4 + ["Medium"] * 4 + ["Hard"] * 2 and levels[10] in ("Medium", "Hard"), lesson


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("n1")
    assert G.COURSE_MODE.quick_check is None and G.skipped_lessons() == ()
    assert await G.my_start(me, db) == {"check": None, "skips": []}
    with pytest.raises(ApiError) as e:
        await G.take_check(G.CheckIn(answers=[0]), me, db)
    assert e.value.code == "not_found"
    assert F.check_lessons("nl") == () and "nl" not in F.CHECKS
    p = await EX.chapter_progress(db, "n1", "nl")
    assert p["chapters_done"] == 0 and p["next"]["chapter"] == "nl-ch1"


def test_the_exam_lock_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("nl"))
    assert len(items) == 9
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert len(lessons) == 27
    assert all(f"nl-ch{n}" in EX.NO_GRAND for n in range(1, 10))


def test_the_course_exam_covers_every_chapter_and_keeps_its_answers_on_the_server():
    """content/courses/nl/exam.json, copied to course_tests.json: 45 questions, 5 per chapter, 27 a try (3 from every
    chapter) in 65 minutes; 85 percent, 3 tries 24 hours apart (the rules every course exam keeps)."""
    assert "nl" in EX.exam_courses()
    b = EX.bank("nl")
    assert b["title"] == "NLP, step by step"
    qs = b["questions"]
    assert len(qs) == 45 and all(q["type"] == "mcq" for q in qs)
    per = {f"nl-ch{n}": [q["id"] for q in qs if q["chapter"] == f"nl-ch{n}"] for n in range(1, 10)}
    assert all(ids == [f"{ch}-m{k}" for k in range(1, 6)] for ch, ids in per.items())
    s = b["settings"]
    assert (s["count"], s["minutes"]) == (27, 65) and X.MIN_MINUTES <= s["minutes"] <= X.MAX_MINUTES
    assert [r["chapters"] for r in s["mix"]] == [[f"nl-ch{n}"] for n in range(1, 10)]
    assert [(r["mcq"], r["practical"]) for r in s["mix"]] == [(3, 0)] * 9
    paper = X.pick_paper(b, "seed-1")
    assert len(paper) == len(set(paper)) == 27
    assert all(sum(p.startswith(f"nl-ch{n}-") for p in paper) == 3 for n in range(1, 10))
    by_id = {q["id"]: q for q in qs}
    assert all("answer" not in X.question_view(by_id[i]) for i in paper)
    assert (X.PASS_MARK, X.TRIES, X.WAIT.total_seconds()) == (85, 3, 24 * 3600)
    assert X.passes(23, 27) and not X.passes(22, 27)  # 85.2 passes, 81.5 fails


def test_admin_has_30_video_slots():
    t = V.targets("nl")
    assert {x for ids in C.CODE_CHAPTERS["nl"].values() for x in ids} <= t
    assert set(START) <= t and V.START["nl"] == START
    assert len({x for x in t if x.startswith("nl-")}) == 30


async def test_a_python_result_is_the_browsers_and_only_python_runs(db, one_question):
    me = auth("n2")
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
    assert G.COURSE_MODE.me.prefix == "/api/me/nlcourse"
    from app.college.course_assign_rules import COURSE_NAMES
    from app.social.rules import COURSE_TITLES

    assert COURSE_NAMES["nl"] == "NLP" and COURSE_TITLES["nl"] == "NLP, step by step"


def test_the_course_is_in_no_role_program():
    """NLP is a course on its own: none of the 12 role programs lists it (nor as a placeholder)."""
    from app.roleprograms import rules as R

    assert len(R.programs()) == 12
    assert [p["id"] for p in R.programs() if any(s["id"] == "nl" for s in p["courses"])] == []
    assert "nl" not in R.data()["placeholders"] and "nl" not in R.data()["courses"]
