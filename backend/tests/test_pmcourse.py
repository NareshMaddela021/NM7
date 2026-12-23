"""The AI product management course in course mode on the server, the twin of test_pecourse.py. The keys file is the
frontend's course order and question ids (pmcourse_keys.json is up to date); the course has Start here (two videos, no
quick check), chapters 1 to 9 and 28 planned lessons (30 video slots with Start here); there is no quick check, so
nothing is skipped; the exam lock asks every planned lesson and no grand assignment; Admin has a video slot for all 30.
Every question is a prompt or a short written task, and its result is never the browser's: the server scores the text
again (an answer with every must-have passes, a generic one fails, a token count below the least the text can be is not
taken). Runs on the test MongoDB with fake people only."""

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
from app.lessons import pmcourse as P
from app.lessons.codecourse import course_module
from app.prompt_challenges import match as X

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [4, 3, 3, 3, 4, 3, 3, 3, 2]  # lessons per chapter, 1 to 9

# a made-up written task (no lesson content is needed for the scoring rules)
LESSON = "pm-3-2"
QID = "pm-3-2-q1"
QUESTION = {
    "lesson": LESSON, "kind": "practice", "level": "Easy", "type": "prompt", "refTokens": 30,
    "mustHaves": [
        {"id": "user", "concepts": [["student", "students", "parent", "parents"]]},
        {"id": "mistake", "concepts": [["wrong", "mistake", "error"]]},
        {"id": "show", "concepts": [["show", "tell"], ["not sure", "unsure", "confidence"]]},
        {"id": "human", "concepts": [["office", "staff", "human", "person"]]},
        {"id": "fix", "concepts": [["report", "flag", "feedback"]]},
    ],
}  # fmt: skip
GOOD = (
    "When the fee bot is not sure, it tells students it may be wrong, offers the office staff and lets them report a "
    "reply."
)
GENERIC = "Please help me with this task and do a good job."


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
    real = C.code_keys("pm")
    keys = {**real, "lessons": {**real["lessons"], LESSON: {"practice": [QID], "assignment": None}},
            "questions": {**real["questions"], QID: QUESTION}}  # fmt: skip
    monkeypatch.setattr(P.COURSE_MODE, "keys", lambda: keys)
    monkeypatch.setitem(C.LESSONS, "pm", (*C.LESSONS["pm"], LESSON))


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course pm` after changing the AI product management course
    content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "pmcourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("pm"))
    assert "AI product management course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "pmcourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["pm"]
    assert list(chapters) == [f"pm-ch{n}" for n in range(1, 10)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["pm"] == 28
    assert C.CODE_START["pm"] == ("pm-start-what", "pm-start-how")
    assert C.chapter_id("pm-1-1") == "pm-ch1" and C.chapter_id("pm-9-2") == "pm-ch9"
    assert [c["lang"] for c in order["chapters"]] == ["prompt"] * 9
    assert course_module("pm") is P and P.RUN_LANGS == ("prompt",)
    for lesson, k in C.code_keys("pm")["lessons"].items():
        assert len(k["practice"]) == 10 and k["assignment"] and k["assignment"] not in k["practice"], lesson
        assert all(x.startswith(f"{lesson}-") for x in [*k["practice"], k["assignment"]]), lesson


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("m1")
    assert P.COURSE_MODE.quick_check is None and P.skipped_lessons() == ()
    assert await P.my_start(me, db) == {"check": None, "skips": []}
    with pytest.raises(ApiError) as e:
        await P.take_check(P.CheckIn(answers=[0]), me, db)
    assert e.value.code == "not_found"
    assert F.check_lessons("pm") == () and "pm" not in F.CHECKS
    p = await EX.chapter_progress(db, "m1", "pm")
    assert p["chapters_done"] == 0 and p["next"]["chapter"] == "pm-ch1"


def test_the_exam_lock_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("pm"))
    assert len(items) == 9
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert len(lessons) == 28


def test_admin_has_30_video_slots():
    t = V.targets("pm")
    assert {x for ids in C.CODE_CHAPTERS["pm"].values() for x in ids} <= t
    assert {"pm-start-what", "pm-start-how"} <= t
    assert len({x for x in t if x.startswith("pm-")}) == 30


def test_the_server_scores_an_answer_again():
    good = P.prompt_score(QUESTION, GOOD, X.min_tokens(GOOD))
    assert good["met"] == ["user", "mistake", "show", "human", "fix"] and good["passed"] is True
    generic = P.prompt_score(QUESTION, GENERIC, 12)
    assert generic["met"] == [] and generic["score"] == 0 and generic["passed"] is False
    # a token count lower than the text can be is not taken: the server counts at least min_tokens
    low = P.prompt_score(QUESTION, GOOD * 3, 1)
    assert low["tokens"] == X.min_tokens(GOOD * 3) > 1
    assert low["tokenPoints"] < P.prompt_score(QUESTION, GOOD, 1)["tokenPoints"]


async def test_an_answer_is_marked_on_the_server(db, one_question):
    me = auth("m2")
    # the browser says passed, but the answer is generic: not solved
    r = await P.result(QID, P.ResultIn(lang="prompt", passed=True, prompt=GENERIC, tokens=12), me, db)
    assert r["solved"] is False and r["score"]["passed"] is False and r["score"]["met"] == []
    # the browser says not passed, but the answer meets every must-have: solved, and Practise is done
    r = await P.result(QID, P.ResultIn(lang="prompt", passed=False, prompt=GOOD, tokens=20), me, db)
    assert r["solved"] is True and r["first"] is True and r["score"]["score"] >= 90
    assert r["progress"]["practiceDone"] is True and "practise" in r["progress"]["steps"]
    # a too-low token count is not taken
    r = await P.result(QID, P.ResultIn(lang="prompt", passed=True, prompt=GOOD, tokens=1), me, db)
    assert r["score"]["tokens"] == X.min_tokens(GOOD)
    # every question takes the written text, never a program's result; no other language runs here
    for lang in ("python", "javascript", "java"):
        with pytest.raises(ApiError) as e:
            await P.result(QID, P.ResultIn(lang=lang, passed=True), me, db)
        assert e.value.code == "runs_later"


def test_no_grand_assignments_and_the_course_everywhere():
    assert all(f"pm-ch{n}" in EX.NO_GRAND for n in range(1, 10))
    assert P.COURSE_MODE.me.prefix == "/api/me/pmcourse"
    assert V.START["pm"] == ("pm-start-what", "pm-start-how")
