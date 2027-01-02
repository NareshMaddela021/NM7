"""nm7 Courses chapter quizzes and the course certificate, with no database (runs with `pytest --noconftest`): the
server's answer key matches the frontend question files (which hold no answers), marking (4 of 5 passes), 10 points
once per quiz through the ledger, the reply carries the key only after the answers are in, the certificate needs every
lesson and every quiz, the course share card, the Job Profile switch (off by default) and the DPDP lines (retention,
erase, Download my data). The ledger runs on the in-memory stand-in (tests/points_fakedb.py). Fake people only."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import COLLECTIONS, COURSE_QUIZZES, LESSON_PROGRESS, POINTS_LEDGER, SETTINGS
from app.core.errors import ApiError
from app.lessons import catalog as C
from app.lessons import router as L
from app.profile.router import Privacy
from app.profile.service import privacy_of
from app.seek import points_rules as P
from app.trust import retention as R
from tests.points_fakedb import FakeDB

UID = "u-fake-quizzes"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content" / "courses"
AT = datetime(2026, 12, 8, 6, 0, tzinfo=UTC)


def right_answers(quiz: str) -> list[int]:
    return [q["answer"] for q in C.quiz_key(quiz)]


async def exam_live_later(db, monkeypatch, course: str = "sql") -> None:
    """SQL has a course exam (PR L3), and Excel too (its chapters 1 to 18): the old rule (every lesson and quiz) earns
    its certificate only before the exam went live, so these tests finish the course a day after AT and store the
    exam's go-live a day after that."""
    monkeypatch.setattr(L, "now", lambda: AT + timedelta(days=1))
    await db[SETTINGS].insert_one({"_id": f"course_exam_live_at.{course}", "at": AT + timedelta(days=2)})


def test_every_chapter_has_a_quiz_and_the_key_matches_the_questions():
    for course, quizzes in C.QUIZZES.items():
        plan = json.loads((CONTENT / course / "course.json").read_text(encoding="utf-8"))
        # A course still being built (Git: G2 and G3 add chapters 5 to 10) lists "quiz": null for the chapters
        # whose lessons are not live yet; every course that is complete has a quiz in every chapter.
        complete = len(C.LESSONS[course]) == C.PLANNED[course]
        # PLAN DSA-BEGINNER, PLAN PY, JavaScript and Prompt engineering: a chapter names its quiz only once the quiz
        # file is written
        building = course in ("dsa", "py", "js", "pe", "ge", "ag", "pm", "da",
            "st", "pb", "aptitude", "ml", "dl", "nl", "mlops")  # fmt: skip
        listed = {ch["id"]: ch.get("quiz") for ch in plan["chapters"] if ch.get("quiz") or (complete and not building)}
        assert listed == quizzes
        assert plan["certificate"]
        files = {p.stem for p in (CONTENT / course / "quizzes").glob("*.json")}
        # Aptitude: the 11 old 5-question quizzes keep their files (still marked, the first certificate rule names
        # them) next to the 22 chapter quizzes of 15 questions with up to 5 options (WRITING.md section 7)
        old = set(C.CERT_QUIZZES.get(course, {}).values()) - set(quizzes.values()) if course == "aptitude" else set()
        assert files == set(quizzes.values()) | old
        for quiz in sorted(set(quizzes.values()) | old):
            text = (CONTENT / course / "quizzes" / f"{quiz}.json").read_text(encoding="utf-8")
            assert '"answer' not in text and '"why"' not in text  # the browser never gets the key
            questions = json.loads(text)["questions"]
            key = C.quiz_key(quiz)
            assert len(questions) == len(key) == C.quiz_size(quiz)[0]
            for q, k in zip(questions, key, strict=True):
                assert 2 <= len(q["options"]) <= (5 if quiz in C.LONG_QUIZZES else 4)
                assert 0 <= k["answer"] < len(q["options"])
                assert len(k["why"]) > 20
            assert C.quiz_course(quiz) == course
    assert C.quiz_course("sql-q99") is None and C.quiz_key("sql-q99") == []
    assert P.COURSE_QUIZ == 10


def test_marking_needs_4_of_5():
    key = C.quiz_key("sql-q4")
    good = right_answers("sql-q4")
    assert C.mark_quiz(good, key)["passed"] is True
    four = [*good[:4], (good[4] + 1) % 2]
    assert C.mark_quiz(four, key) == {"results": [True] * 4 + [False], "right": 4, "total": 5, "passed": True}
    three = [*good[:3], (good[3] + 1) % 2, (good[4] + 1) % 2]
    assert C.mark_quiz(three, key)["passed"] is False


async def test_a_quiz_gives_10_once_and_sends_the_key_only_after_answers():
    db = FakeDB()
    good = right_answers("sql-q1")
    bad = [(a + 1) % 2 for a in good]
    r = await L.take_quiz("sql-q1", L.QuizIn(answers=bad), AUTH, db)
    assert r["passed"] is False and r["points"] == 0 and r["first"] is False
    assert r["key"] == good and len(r["why"]) == 5
    r = await L.take_quiz("sql-q1", L.QuizIn(answers=good), AUTH, db)
    assert r["passed"] is True and r["first"] is True and r["points"] == 10
    assert r["quizzes"]["sql-q1"] == {"passed": True, "best": 5, "tries": 2}
    again = await L.take_quiz("sql-q1", L.QuizIn(answers=good), AUTH, db)
    assert again["first"] is False and again["points"] == 0
    assert f"{UID}:lesson:quiz:sql-q1" in db[POINTS_LEDGER].docs
    doc = db[COURSE_QUIZZES].docs[f"{UID}:sql-q1"]
    assert doc["tries"] == 3 and doc["user_id"] == UID and doc["course"] == "sql" and "answers" not in doc
    mine = await L.mine(AUTH, db)
    assert mine["quizzes"]["sql-q1"]["passed"] is True and mine["pointsPerQuiz"] == 10
    assert mine["certificates"]["sql"]["earned"] is False and mine["certificates"]["sql"]["showOnJobProfile"] is False
    with pytest.raises(ApiError) as e:
        await L.take_quiz("sql-q42", L.QuizIn(answers=good), AUTH, db)
    assert e.value.status == 404


def test_quiz_answers_must_be_five():
    with pytest.raises(ValueError):
        L.QuizIn(answers=[0, 1])


async def test_the_certificate_needs_every_lesson_and_every_quiz(monkeypatch):
    db = FakeDB()
    await exam_live_later(db, monkeypatch)
    ids = C.LESSONS["sql"]
    for k, lesson in enumerate(ids):
        await db[LESSON_PROGRESS].insert_one(
            {
                "_id": f"{UID}:{C.stored_id(lesson)}",
                "user_id": UID,
                "lesson": C.stored_id(lesson),
                "done_at": AT + timedelta(minutes=k),
            }
        )
    quizzes = list(C.QUIZZES["sql"].values())
    for quiz in quizzes[:-1]:
        await L.take_quiz(quiz, L.QuizIn(answers=right_answers(quiz)), AUTH, db)
    assert (await L.certificates_of(db, UID))["sql"]["earned"] is (False)
    assert await L.finished(db, UID, "sql") is False
    r = await L.take_quiz(quizzes[-1], L.QuizIn(answers=right_answers(quizzes[-1])), AUTH, db)
    cert = r["certificates"]["sql"]
    assert cert["earned"] is (len(ids) == 64) and cert["lessons"] == 64 and cert["quizzes"] == 10
    assert isinstance(cert["at"], int)
    assert await L.finished(db, UID, "sql") is (len(ids) == 64)


def test_certificate_rule_without_a_database():
    done = dict.fromkeys(C.LESSONS["sql"], AT)
    passed = dict.fromkeys(C.QUIZZES["sql"].values(), AT + timedelta(days=1))
    assert C.certificate("sql", done, passed) == {
        "earned": True,
        "at": AT + timedelta(days=1),
        "lessons": 64,
        "quizzes": 10,
    }
    assert C.certificate("sql", done, {})["earned"] is False
    assert C.certificate("sql", {}, passed)["earned"] is False


async def test_the_course_share_card_needs_the_certificate(monkeypatch):
    from app.social import rules as S
    from app.social.practice import card_record

    db = FakeDB()
    await exam_live_later(db, monkeypatch)
    with pytest.raises(ApiError):
        await card_record(db, UID, "course", "sql")
    with pytest.raises(ApiError):
        await card_record(db, UID, "course", "nope")
    for lesson in C.LESSONS["sql"]:
        key = C.stored_id(lesson)  # saved as the server saves it (PR L6-SQL)
        await db[LESSON_PROGRESS].insert_one({"_id": f"{UID}:{key}", "user_id": UID, "lesson": key, "done_at": AT})
    for quiz in C.QUIZZES["sql"].values():
        await L.take_quiz(quiz, L.QuizIn(answers=right_answers(quiz)), AUTH, db)
    got = await card_record(db, UID, "course", "sql")
    assert got["card"]["route"] == "/me/courses/sql" and "SQL, step by step" in got["action"]
    assert S.SEND_KINDS["course"] == "solved" and S.route_ok("/me/courses/sql") and not S.route_ok("/me/courses/x/y")


def test_job_profile_switch_is_off_by_default():
    assert privacy_of(None)["course_cert"] is False
    assert privacy_of({"privacy": {"course_cert": True}})["course_cert"] is True
    assert Privacy().course_cert is False
    assert Privacy(**{"courseCert": True}).model_dump()["course_cert"] is True
    work = (ROOT / "backend" / "app" / "work" / "router.py").read_text(encoding="utf-8")
    assert 'p.get("course_cert")' in work and "courseCertificates" in work


def test_dpdp_retention_erase_and_export():
    dt = R.TYPES["course_quizzes"]
    assert dt.collection == COURSE_QUIZZES and dt.days == 1095 and dt.field == "updated_at"
    assert COURSE_QUIZZES in COLLECTIONS
    app = ROOT / "backend" / "app"
    assert "COURSE_QUIZZES" in (app / "me" / "erase.py").read_text(encoding="utf-8")
    assert "courseQuizzes" in (app / "hire" / "vetting" / "trust.py").read_text(encoding="utf-8")
    legal = (ROOT / "frontend" / "src" / "pages" / "legal" / "Legal.jsx").read_text(encoding="utf-8")
    assert "Courses chapter quizzes" in legal and "Show my course certificates" in legal


async def test_excel_quizzes_and_certificate_work_like_sql(monkeypatch):
    """Excel for data analysts (E3): 11 chapter quizzes marked on the server from quiz_keys.json, 10 points once each,
    every question points at a lesson of its chapter, and the certificate with its share card once all 49 lessons (E1,
    E2 and E3) are live, done, and every quiz is passed. Off the Job Profile until the student turns it on. PR EXCEL-L:
    the course is now 71 planned lessons in 18 chapters (course mode), and the certificate is still the 49 lessons and
    11 quizzes (catalog.CERT_LESSONS), so no certificate is lost to the new lessons."""
    from app.social.practice import card_record

    assert C.QUIZZES["excel"] == {f"excel-ch{n}": f"excel-q{n}" for n in range(1, 19)}  # 12 to 18 are new
    plan = json.loads((CONTENT / "excel" / "course.json").read_text(encoding="utf-8"))
    for ch in plan["chapters"]:
        quiz = json.loads((CONTENT / "excel" / "quizzes" / f"{ch['quiz']}.json").read_text(encoding="utf-8"))
        mine = {lesson["id"] for lesson in ch["lessons"]}
        assert all(q["lesson"] in mine for q in quiz["questions"]), ch["id"]
    db = FakeDB()
    await exam_live_later(db, monkeypatch, "excel")  # the old way, before the Excel exam went live
    r = await L.take_quiz("excel-q9", L.QuizIn(answers=right_answers("excel-q9")), AUTH, db)
    assert r["passed"] is True and r["points"] == 10 and r["key"] == right_answers("excel-q9")
    assert db[COURSE_QUIZZES].docs[f"{UID}:excel-q9"]["course"] == "excel"
    every = tuple(lesson["id"] for ch in plan["chapters"][:11] for lesson in ch["lessons"])
    # E1, E2 and E3 all live (and new lessons of chapters 12 to 18 once written; the certificate stays the 49)
    assert C.LESSONS["excel"][:49] == every == C.CERT_LESSONS["excel"] and len(every) == 49
    assert C.PLANNED["excel"] == 71 and len(plan["chapters"]) == 18
    for lesson in every:
        doc = {"_id": f"{UID}:{lesson}", "user_id": UID, "lesson": lesson, "done_at": AT}
        await db[LESSON_PROGRESS].insert_one(doc)
    quizzes = list(C.CERT_QUIZZES["excel"].values())  # the certificate asks the 11 old quizzes, not the new ones
    for quiz in quizzes[:-1]:
        await L.take_quiz(quiz, L.QuizIn(answers=right_answers(quiz)), AUTH, db)
    assert await L.finished(db, UID, "excel") is False
    with pytest.raises(ApiError):
        await card_record(db, UID, "course", "excel")
    r = await L.take_quiz(quizzes[-1], L.QuizIn(answers=right_answers(quizzes[-1])), AUTH, db)
    cert = r["certificates"]["excel"]
    assert cert["earned"] is True and cert["lessons"] == 49 and cert["quizzes"] == 11
    assert (await L.mine(AUTH, db))["certificates"]["excel"]["showOnJobProfile"] is False
    got = await card_record(db, UID, "course", "excel")
    assert got["card"]["route"] == "/me/courses/excel" and "Excel for data analysts" in got["action"]


async def test_dsa_quizzes_follow_the_new_chapters():
    """PLAN DSA-BEGINNER: the DSA course has 20 new chapters, and chapter n's quiz is dsa-q<20+n>, listed once its
    file is written (course.json chapter.quiz, copied to dsacourse_keys.json). The old quizzes dsa-q1 to dsa-q16 are
    gone, so an old pass never counts for a new chapter."""
    plan = json.loads((CONTENT / "dsa" / "course.json").read_text(encoding="utf-8"))
    assert len(plan["chapters"]) == 20
    want = {ch["id"]: ch["quiz"] for ch in plan["chapters"] if ch.get("quiz")}
    assert C.QUIZZES["dsa"] == want
    for n, ch in enumerate(plan["chapters"], start=1):
        assert ch.get("quiz") in (None, f"dsa-q{20 + n}")
    for n in range(1, 17):
        assert C.quiz_course(f"dsa-q{n}") is None and C.quiz_key(f"dsa-q{n}") == []
    db = FakeDB()
    with pytest.raises(ApiError):
        await L.take_quiz("dsa-q15", L.QuizIn(answers=[0, 0, 0, 0, 0]), AUTH, db)


async def test_web_quizzes_and_certificate():
    """How the web works and APIs (W3): 10 chapter quizzes (chapters 0 to 9) marked on the server, 10 points once each,
    and the certificate once all 44 lessons (W1, W2 and W3, all live) are done and every quiz is passed; one quiz short
    is not enough."""
    from app.social.practice import card_record

    assert C.QUIZZES["web"] == {f"web-ch{n}": f"web-q{n}" for n in range(0, 10)}
    db = FakeDB()
    r = await L.take_quiz("web-q8", L.QuizIn(answers=right_answers("web-q8")), AUTH, db)
    assert r["passed"] is True and r["points"] == 10 and r["key"] == right_answers("web-q8")
    assert db[COURSE_QUIZZES].docs[f"{UID}:web-q8"]["course"] == "web"
    plan = json.loads((CONTENT / "web" / "course.json").read_text(encoding="utf-8"))
    every = tuple(lesson["id"] for ch in plan["chapters"] for lesson in ch["lessons"])
    assert len(every) == C.PLANNED["web"] == 44
    assert C.LESSONS["web"] == every  # the real live list: every planned lesson, in course order
    for lesson in every:
        doc = {"_id": f"{UID}:{lesson}", "user_id": UID, "lesson": lesson, "done_at": AT}
        await db[LESSON_PROGRESS].insert_one(doc)
    quizzes = list(C.QUIZZES["web"].values())
    for quiz in quizzes[:-1]:
        await L.take_quiz(quiz, L.QuizIn(answers=right_answers(quiz)), AUTH, db)
    assert await L.finished(db, UID, "web") is False  # every lesson done, one quiz missing
    with pytest.raises(ApiError):
        await card_record(db, UID, "course", "web")
    r = await L.take_quiz(quizzes[-1], L.QuizIn(answers=right_answers(quizzes[-1])), AUTH, db)
    cert = r["certificates"]["web"]
    assert cert["earned"] is True and cert["lessons"] == 44 and cert["quizzes"] == 10
    got = await card_record(db, UID, "course", "web")
    assert got["card"]["route"] == "/me/courses/web" and "How the web works and APIs" in got["action"]
    # the pure rule: every lesson and every quiz, never one short
    done = dict.fromkeys(every, AT)
    passed = dict.fromkeys(quizzes, AT)
    assert C.certificate("web", done, passed)["earned"] is True
    assert C.certificate("web", done, dict(list(passed.items())[1:]))["earned"] is False
    assert C.certificate("web", dict(list(done.items())[1:]), passed)["earned"] is False
