"""nm7 Courses, Aptitude visually, A3 (runs with `pytest --noconftest`): chapters 8 to 10 are live with real Placement
aptitude Practise questions, the 11 chapter quizzes are marked on the server from quiz_keys.json (10 points once each),
every quiz question names a lesson of its own chapter, the certificate needs all 46 lessons and all 11 quizzes, the
course share card names the course, and the course-only test-strategy set is accepted but stays out of the 2,700.
Fake people only."""

import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import COURSE_QUIZZES, LESSON_PROGRESS
from app.core.errors import ApiError
from app.lessons import catalog as C
from app.lessons import router as L
from app.seek import aptitude as A
from app.social import rules as S
from tests.points_fakedb import FakeDB

UID = "u-fake-aptitude-a3"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content" / "courses" / "aptitude"
AT = datetime(2026, 12, 9, 6, 0, tzinfo=UTC)
A3 = [f"aptitude-8-{n}" for n in range(1, 7)] + [f"aptitude-9-{n}" for n in range(1, 4)]
A3 += ["aptitude-10-1", "aptitude-10-2"]


def right_answers(quiz: str) -> list[int]:
    return [q["answer"] for q in C.quiz_key(quiz)]


def test_chapters_8_to_10_are_live_in_course_order_with_their_practice():
    ids = C.LESSONS["aptitude"]
    assert set(A3) <= set(ids)
    assert list(ids) == sorted(ids, key=lambda x: tuple(int(n) for n in x.split("-")[1:]))
    for lid in A3:
        lesson = json.loads((CONTENT / "lessons" / f"{lid}.json").read_text(encoding="utf-8"))
        assert tuple(lesson["practice"]) == C.PRACTICE[lid], lid
        assert all(A.qid_topic(q) for q in C.PRACTICE[lid]), lid
    assert A.qid_topic("apt-test-strategy-e1") == "test-strategy" and "test-strategy" not in A.TOPICS


def test_every_quiz_question_names_a_lesson_of_its_chapter():
    plan = json.loads((CONTENT / "course.json").read_text(encoding="utf-8"))
    assert C.QUIZZES["aptitude"] == {ch["id"]: ch["quiz"] for ch in plan["chapters"]}
    for ch in plan["chapters"]:
        quiz = json.loads((CONTENT / "quizzes" / f"{ch['quiz']}.json").read_text(encoding="utf-8"))
        mine = {lesson["id"] for lesson in ch["lessons"]}
        assert len(quiz["questions"]) == C.QUIZ_QUESTIONS
        for q in quiz["questions"]:
            assert q["lesson"] in mine, (ch["quiz"], q["q"])


async def test_quizzes_and_certificate_need_all_46_lessons_and_11_quizzes():
    from app.social.practice import card_record

    db = FakeDB()
    r = await L.take_quiz("aptitude-q8", L.QuizIn(answers=right_answers("aptitude-q8")), AUTH, db)
    assert r["passed"] is True and r["points"] == 10 and r["key"] == right_answers("aptitude-q8")
    assert db[COURSE_QUIZZES].docs[f"{UID}:aptitude-q8"]["course"] == "aptitude"
    again = await L.take_quiz("aptitude-q8", L.QuizIn(answers=right_answers("aptitude-q8")), AUTH, db)
    assert again["points"] == 0
    plan = json.loads((CONTENT / "course.json").read_text(encoding="utf-8"))
    every = tuple(lesson["id"] for ch in plan["chapters"] for lesson in ch["lessons"])
    assert len(every) == 46
    assert C.LESSONS["aptitude"] == every  # the real course: A1, A2 and A3 all live, in course order
    for lesson in every:
        row = {"_id": f"{UID}:{lesson}", "user_id": UID, "lesson": lesson, "done_at": AT}
        await db[LESSON_PROGRESS].insert_one(row)
    quizzes = list(C.QUIZZES["aptitude"].values())
    for quiz in quizzes[:-1]:
        await L.take_quiz(quiz, L.QuizIn(answers=right_answers(quiz)), AUTH, db)
    # one quiz missing: not earned, and no share card
    assert await L.finished(db, UID, "aptitude") is False
    with pytest.raises(ApiError):
        await card_record(db, UID, "course", "aptitude")
    r = await L.take_quiz(quizzes[-1], L.QuizIn(answers=right_answers(quizzes[-1])), AUTH, db)
    cert = r["certificates"]["aptitude"]
    assert cert["earned"] is True and cert["lessons"] == 46 and cert["quizzes"] == 11
    got = await card_record(db, UID, "course", "aptitude")
    assert got["card"]["route"] == "/me/courses/aptitude" and "Aptitude, visually" in got["action"]
    assert S.course_text("aptitude").startswith("Finished the Aptitude, visually course")


def test_certificate_needs_every_live_lesson_and_every_quiz():
    done = dict.fromkeys(C.LESSONS["aptitude"], AT)
    passed = dict.fromkeys(C.QUIZZES["aptitude"].values(), AT)
    assert len(C.LESSONS["aptitude"]) == C.PLANNED["aptitude"] == 46 and len(passed) == 11
    assert C.certificate("aptitude", done, passed)["earned"] is True
    assert C.certificate("aptitude", done, {})["earned"] is False
    last = C.LESSONS["aptitude"][-1]
    assert C.certificate("aptitude", {k: v for k, v in done.items() if k != last}, passed)["earned"] is False
