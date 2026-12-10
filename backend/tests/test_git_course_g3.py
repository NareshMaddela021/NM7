"""nm7 Courses G3, Git and GitHub basics chapters 8 to 10, with no database (runs with `pytest --noconftest`): the 10
chapter quizzes marked on the server (4 of 5 passes, 10 points once, the key only after the answers), every question
points at a lesson of its chapter, the certificate (every one of the 32 lessons and every quiz, never one short; off
the Job Profile until the student turns it on) and its share card, the G3 lessons' Practise tasks (Hard tasks taught
by then), and Daily practice's Today's lesson for a Git student. Fake people only."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import COURSE_QUIZZES, LESSON_PROGRESS
from app.core.errors import ApiError
from app.lessons import catalog as C
from app.lessons import router as L
from app.seek import daily
from tests.points_fakedb import FakeDB

UID = "u-fake-git-g3"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
PLAN = json.loads((CONTENT / "courses" / "git" / "course.json").read_text(encoding="utf-8"))
EVERY = tuple(lesson["id"] for ch in PLAN["chapters"] for lesson in ch["lessons"])
AT = datetime(2026, 12, 10, 6, 0, tzinfo=UTC)


def right_answers(quiz: str) -> list[int]:
    return [q["answer"] for q in C.quiz_key(quiz)]


def test_ten_quizzes_each_question_on_a_lesson_of_its_chapter():
    assert C.QUIZZES["git"] == {f"git-ch{n}": f"git-q{n}" for n in range(1, 11)}
    assert C.PLANNED["git"] == len(EVERY) == 32
    for ch in PLAN["chapters"]:
        quiz = json.loads((CONTENT / "courses" / "git" / "quizzes" / f"{ch['quiz']}.json").read_text(encoding="utf-8"))
        mine = {lesson["id"] for lesson in ch["lessons"]}
        assert len(quiz["questions"]) == C.QUIZ_QUESTIONS == len(C.quiz_key(ch["quiz"]))
        # each question names its lesson (G1's chapters 1 to 4 quizzes name none)
        assert all(q.get("lesson", next(iter(mine))) in mine for q in quiz["questions"]), ch["id"]
        assert C.quiz_course(ch["quiz"]) == "git"
    assert PLAN["certificate"]["title"] == "Git and GitHub basics"


async def test_a_git_quiz_gives_10_once_and_the_key_only_after_answers():
    db = FakeDB()
    good = right_answers("git-q8")
    bad = [(a + 1) % 2 for a in good]
    r = await L.take_quiz("git-q8", L.QuizIn(answers=bad), AUTH, db)
    assert r["passed"] is False and r["points"] == 0 and r["key"] == good
    r = await L.take_quiz("git-q8", L.QuizIn(answers=good), AUTH, db)
    assert r["passed"] is True and r["first"] is True and r["points"] == 10
    again = await L.take_quiz("git-q8", L.QuizIn(answers=good), AUTH, db)
    assert again["points"] == 0
    assert db[COURSE_QUIZZES].docs[f"{UID}:git-q8"]["course"] == "git"


def test_no_certificate_while_lessons_are_still_to_come():
    """Until G1 and G2 are live too, the course is not complete: every quiz and every live lesson is not enough."""
    done = dict.fromkeys(C.LESSONS["git"], AT)
    passed = dict.fromkeys(C.QUIZZES["git"].values(), AT)
    assert C.certificate("git", done, passed)["earned"] is (len(C.LESSONS["git"]) == 32)


async def test_the_certificate_needs_all_32_lessons_and_every_quiz(monkeypatch):
    """With all 32 lessons live (as after G1, G2 and G3), the certificate and its share card come with the last quiz,
    never one short, and stay off the Job Profile until the student turns them on."""
    from app.social.practice import card_record

    monkeypatch.setitem(C.LESSONS, "git", EVERY)
    db = FakeDB()
    for k, lesson in enumerate(EVERY):
        at = AT + timedelta(minutes=k)
        doc = {"_id": f"{UID}:{lesson}", "user_id": UID, "lesson": lesson, "course": "git", "done_at": at}
        await db[LESSON_PROGRESS].insert_one(doc)
    quizzes = list(C.QUIZZES["git"].values())
    for quiz in quizzes[:-1]:
        await L.take_quiz(quiz, L.QuizIn(answers=right_answers(quiz)), AUTH, db)
    assert await L.finished(db, UID, "git") is False
    with pytest.raises(ApiError):
        await card_record(db, UID, "course", "git")
    r = await L.take_quiz(quizzes[-1], L.QuizIn(answers=right_answers(quizzes[-1])), AUTH, db)
    cert = r["certificates"]["git"]
    assert cert["earned"] is True and cert["lessons"] == 32 and cert["quizzes"] == 10 and isinstance(cert["at"], int)
    assert (await L.mine(AUTH, db))["certificates"]["git"]["showOnJobProfile"] is False
    got = await card_record(db, UID, "course", "git")
    assert got["card"]["route"] == "/me/courses/git" and "Git and GitHub basics" in got["action"]
    done = dict.fromkeys(EVERY, AT)
    passed = dict.fromkeys(quizzes, AT)
    assert C.certificate("git", done, dict(list(passed.items())[1:]))["earned"] is False
    assert C.certificate("git", dict(list(done.items())[1:]), passed)["earned"] is False


def test_g3_lessons_link_hard_tasks_taught_by_then():
    files = (CONTENT / "git" / "tasks").glob("*.json")
    tasks = {t["id"]: t for f in files for t in json.loads(f.read_text(encoding="utf-8"))["tasks"]}
    hard = [t for t in tasks.values() if t["level"] == "hard"]
    assert len(hard) == 20 and all(t["id"].startswith("git-h") for t in hard)
    g3 = [x for x in C.LESSONS["git"] if int(x.split("-")[1]) >= 8]
    assert g3 == ["git-8-1", "git-8-2", "git-8-3", "git-9-1", "git-9-2", "git-9-3", "git-10-1", "git-10-2", "git-10-3"]
    for lid in g3:
        lesson = json.loads((CONTENT / "courses" / "git" / "lessons" / f"{lid}.json").read_text(encoding="utf-8"))
        assert tuple(lesson["practice"]) == C.PRACTICE[lid]
        for tid in C.PRACTICE[lid]:
            assert EVERY.index(tasks[tid]["after"]) <= EVERY.index(lid), (lid, tid)


async def test_todays_lesson_for_a_git_student():
    db = FakeDB()
    first = C.LESSONS["git"][0]
    doc = {"_id": f"{UID}:{first}", "user_id": UID, "course": "git", "lesson": first, "done_at": AT - timedelta(days=2)}
    db[LESSON_PROGRESS].docs[f"{UID}:{first}"] = doc
    got = await daily.today_lesson(db, UID, "2026-12-10")
    assert got == {"course": "git", "id": C.LESSONS["git"][1], "done": False}
