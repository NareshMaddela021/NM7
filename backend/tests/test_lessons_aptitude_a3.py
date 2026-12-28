"""nm7 Courses, Aptitude visually, A3 (runs with `pytest --noconftest`): chapters 8 to 10 are live with real Placement
aptitude Practise questions, the 11 chapter quizzes are marked on the server from quiz_keys.json (10 points once each),
every quiz question names a lesson of its own chapter, the certificate needs all 46 lessons and all 11 quizzes, the
course share card names the course, and the course-only test-strategy set is accepted but stays out of the 2,700.
PR APT-L: the course is now the long-format Aptitude course (120 lessons, 22 chapters, course order from
aptitudecourse_keys.json); the 46 lessons keep their ids and the certificate stays on this rule (catalog.CERT_LESSONS
and CERT_QUIZZES), and each old quiz is the interim quiz of the new chapter that holds its lessons.
Fake people only."""

import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import COURSE_QUIZZES, LESSON_PROGRESS, SETTINGS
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
    order = [x for ids in C.CODE_CHAPTERS["aptitude"].values() for x in ids]
    assert list(ids) == [x for x in order if x in ids]  # live lessons in the new course order
    for lid in A3:
        lesson = json.loads((CONTENT / "lessons" / f"{lid}.json").read_text(encoding="utf-8"))
        assert tuple(lesson["practice"]) == C.PRACTICE[lid], lid
        assert all(A.qid_topic(q) for q in C.PRACTICE[lid]), lid
    assert A.qid_topic("apt-test-strategy-e1") == "test-strategy" and "test-strategy" not in A.TOPICS


def test_every_quiz_question_names_a_lesson_of_its_chapter():
    """Each old quiz asks the lessons of one old chapter (CERT_QUIZZES keeps that map); in the new course it is the
    interim quiz of the chapter that holds them (the logical reasoning quiz: chapter 17, after 14.1 to 16.1)."""
    plan = json.loads((CONTENT / "course.json").read_text(encoding="utf-8"))
    assert C.QUIZZES["aptitude"] == {ch["id"]: ch["quiz"] for ch in plan["chapters"] if ch.get("quiz")}
    old = {q: int(ch.removeprefix("aptitude-ch")) for ch, q in C.CERT_QUIZZES["aptitude"].items()}
    assert sorted(old.values()) == list(range(11))
    for quiz, n in old.items():
        data = json.loads((CONTENT / "quizzes" / f"{quiz}.json").read_text(encoding="utf-8"))
        assert len(data["questions"]) == C.QUIZ_QUESTIONS
        for q in data["questions"]:
            assert q["lesson"].startswith(f"aptitude-{n}-"), (quiz, q["q"])
            assert q["lesson"] in C.CERT_LESSONS["aptitude"]


async def test_quizzes_and_certificate_need_all_46_lessons_and_11_quizzes():
    from app.social.practice import card_record

    db = FakeDB()
    # the course now has its exam bank: this is the first rule as it works until the exam goes live (exams.mark_live
    # stores that moment at the first server start with the bank; a certificate earned before it stays valid)
    await db[SETTINGS].insert_one({"_id": "course_exam_live_at.aptitude", "at": datetime(2100, 1, 1, tzinfo=UTC)})
    r = await L.take_quiz("aptitude-q8", L.QuizIn(answers=right_answers("aptitude-q8")), AUTH, db)
    assert r["passed"] is True and r["points"] == 10 and r["key"] == right_answers("aptitude-q8")
    assert db[COURSE_QUIZZES].docs[f"{UID}:aptitude-q8"]["course"] == "aptitude"
    again = await L.take_quiz("aptitude-q8", L.QuizIn(answers=right_answers("aptitude-q8")), AUTH, db)
    assert again["points"] == 0
    every = C.CERT_LESSONS["aptitude"]
    assert len(every) == 46 and set(every) <= set(C.LESSONS["aptitude"])  # A1, A2 and A3 all live in the new course
    for lesson in every:
        row = {"_id": f"{UID}:{lesson}", "user_id": UID, "lesson": lesson, "done_at": AT}
        await db[LESSON_PROGRESS].insert_one(row)
    quizzes = list(C.CERT_QUIZZES["aptitude"].values())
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
    done = dict.fromkeys(C.CERT_LESSONS["aptitude"], AT)
    passed = dict.fromkeys(C.CERT_QUIZZES["aptitude"].values(), AT)
    assert len(done) == 46 and C.PLANNED["aptitude"] == 120 and len(passed) == 11
    assert C.certificate("aptitude", done, passed)["earned"] is True
    assert C.certificate("aptitude", done, {})["earned"] is False
    last = C.CERT_LESSONS["aptitude"][-1]
    assert C.certificate("aptitude", {k: v for k, v in done.items() if k != last}, passed)["earned"] is False
