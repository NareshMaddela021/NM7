"""SCF-3: in the SQL course a lesson counts as finished only when every part is really done (app/lessons/finished.py),
on every page: GET /api/me/lessons (Home "Continue your course", the Courses list), the course exam lock, Daily
practice "Today's lesson", college plans and course tracking, the coordinator Practice page, Admin -> Practice ->
Courses, POST /done. Points, old records and issued certificates are kept; other courses are unchanged. Also the
read-only count script. Runs on the test MongoDB with fake people only."""

import importlib.util
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.college import plans as PL
from app.college import practice as PR
from app.core.db import (
    COURSE_CERTIFICATES,
    COURSE_QUIZZES,
    COURSE_VIDEOS,
    LESSON_PROGRESS,
    LESSON_STEPS,
    POINTS_LEDGER,
    SETTINGS,
    USERS,
)
from app.core.errors import ApiError
from app.lessons import admin as A
from app.lessons import catalog as C
from app.lessons import exams as EX
from app.lessons import finished as F
from app.lessons import router as L
from app.lessons import steps as S
from app.seek import daily

T0 = datetime(2026, 11, 2, 6, 0, tzinfo=UTC)
SQL = C.LESSONS["sql"]
ROOT = Path(__file__).resolve().parents[2]


def auth(uid: str) -> SimpleNamespace:
    return SimpleNamespace(user=SimpleNamespace(id=uid))


async def record(db, uid: str, lesson: str, at: datetime = T0, tries: int = 0) -> None:
    """An old-rule lesson_progress record (what POST /done wrote before SCF-3) and its 5 points."""
    key = C.stored_id(lesson)
    await db[LESSON_PROGRESS].insert_one({"_id": f"{uid}:{key}", "user_id": uid, "course": C.course_of(lesson),
                                          "lesson": key, "done_at": at, "tries": tries, "created_at": at,
                                          "updated_at": at})  # fmt: skip
    await db[POINTS_LEDGER].insert_one({"_id": f"{uid}:lesson:{key}", "user_id": uid, "source": "lesson",
                                        "item": key, "points": 5})  # fmt: skip


async def parts(db, uid: str, lesson: str, at: datetime = T0, **change) -> None:
    """Every part of the lesson really done (change: fields to override, e.g. quiz={"best": 3})."""
    await db[LESSON_STEPS].insert_one({**F.all_parts_record(uid, lesson, at), **change})


async def video(db, lesson: str) -> None:
    await db[COURSE_VIDEOS].insert_one({"_id": f"sql:{C.stored_id(lesson)}", "course": "sql",
                                        "lesson_id": C.stored_id(lesson), "url": "https://v.example/x.mp4",
                                        "key": "k", "size_bytes": 1, "duration_s": 300.0})  # fmt: skip


# ---------- the rule ----------


def test_the_rule_asks_every_part_the_course_menu_shows():
    lesson = "sql-3-2"
    full = F.all_parts_record("u", lesson, T0)
    assert F.finished_at(full, lesson, has_video=True) is not None
    assert F.needed(lesson, True) == ["watch", "cheatsheet", "quiz", "practise", "assignment"]
    assert F.needed(lesson, False) == ["understand", "cheatsheet", "quiz", "practise", "assignment"]
    k = full["course_questions"]
    one_practice = next(q for q in k if q != list(k)[-1])
    cases = {
        "watch": {**full, "watch": {"pct": 89}},  # below 90 per cent of real play
        "quiz": {**full, "quiz": {"best": 4, "tries": 3}},  # below full marks
        "practise": {**full, "course_questions": {**k, one_practice: {"solved": False}}},
        "assignment": {**full, "course_questions": {q: v for q, v in k.items() if q != list(k)[-1]}},
        "cheatsheet": {**full, "steps": {s: T0 for s in full["steps"] if s != "cheatsheet"}},
    }
    for part, doc in cases.items():
        assert F.finished_at(doc, lesson, has_video=True) is None, part
        assert F.missing(doc, lesson, has_video=True) == [part]
    # without an uploaded video the Video is the step-through read (as the course menu counts it)
    no_watch = {**full, "steps": {s: T0 for s in full["steps"] if s != "watch"}, "watch": None}
    assert F.finished_at(no_watch, lesson, has_video=False) is not None
    assert F.missing(no_watch, lesson, has_video=True) == ["watch"]
    # when: the latest of its parts
    late = {**full, "steps": {**full["steps"], "quiz": T0 + timedelta(days=2)}}
    assert F.finished_at(late, lesson, has_video=True) == T0 + timedelta(days=2)


async def test_finished_maps_is_batched_and_other_courses_keep_their_records(db):
    await video(db, SQL[1])
    await record(db, "u1", SQL[0])  # old record, no parts: not finished
    await record(db, "u1", SQL[1])
    await parts(db, "u1", SQL[1])  # every part: finished
    await parts(db, "u1", SQL[2], watch={"pct": 10})  # no video for SQL[2]: the Video is the read, so finished
    await parts(db, "u2", SQL[1], watch={"pct": 50})  # a video uploaded and only half watched: not finished
    await record(db, "u2", "excel-1-1", tries=3)  # another course: its record counts
    await parts(db, "u2", "sql-8-4")  # a moved lesson, saved under its old id
    got = await F.finished_maps(db, ["u1", "u2", "u3"])
    assert set(got["u1"]) == {SQL[1], SQL[2]} and set(got["u2"]) == {"excel-1-1", "sql-8-4"} and got["u3"] == {}
    tries = await F.finished_maps(db, ["u2"], tries=True)
    assert tries["u2"]["excel-1-1"]["tries"] == 3 and tries["u2"]["sql-8-4"]["tries"] == 0


# ---------- Home, the Courses list and POST /done ----------


async def test_my_lessons_and_post_done_read_the_strict_rule(db):
    uid, me = "u-home", auth("u-home")
    for x in SQL[:3]:
        await record(db, uid, x)
    await parts(db, uid, SQL[0])
    mine = await L.mine(me, db)
    assert list(mine["done"]) == [SQL[0]] and mine["courses"]["sql"]["done"] == 1  # was 3
    with pytest.raises(ApiError) as e:
        await L.finish(SQL[1], L.DoneIn(), me, db)  # an old record does not let it through
    assert e.value.code == "steps_first" and "quiz" in e.value.extra["missing"]
    # the points and the records are never taken back
    assert await db[POINTS_LEDGER].count_documents({"user_id": uid}) == 3
    assert await db[LESSON_PROGRESS].count_documents({"user_id": uid}) == 3
    # later every part done: it counts, and its 5 points are not given again
    await parts(db, uid, SQL[1])
    r = await L.finish(SQL[1], L.DoneIn(), me, db)
    assert r["first"] is False and r["points"] == 0 and r["courses"]["sql"]["done"] == 2
    assert await db[POINTS_LEDGER].count_documents({"user_id": uid}) == 3
    # a new lesson finished by its parts gets its 5 points once
    await parts(db, uid, SQL[5])
    assert (await L.finish(SQL[5], L.DoneIn(), me, db))["points"] == 5
    assert (await L.finish(SQL[5], L.DoneIn(), me, db))["points"] == 0


async def test_post_done_needs_the_video_watched_once_uploaded(db):
    uid, me = "u-video", auth("u-video")
    await video(db, SQL[0])
    await parts(db, uid, SQL[0], watch={"pct": 40}, steps={**F.all_parts_record(uid, SQL[0], T0)["steps"]})
    with pytest.raises(ApiError) as e:
        await L.finish(SQL[0], L.DoneIn(), me, db)
    assert e.value.extra["missing"] == ["watch"]
    await db[LESSON_STEPS].update_one({"_id": f"{uid}:{SQL[0]}"}, {"$set": {"watch.pct": 95}})
    assert (await L.finish(SQL[0], L.DoneIn(), me, db))["first"] is True


# ---------- the course exam lock and the certificate ----------


async def test_the_exam_lock_counts_only_strictly_finished_lessons(db):
    uid = "u-lock"
    for x in C.SQL_CHAPTERS["sql-ch1"]:
        await record(db, uid, x)
    await db[COURSE_QUIZZES].insert_one({"_id": f"{uid}:sql-q1", "user_id": uid, "quiz": "sql-q1", "passed": True})
    p = await EX.chapter_progress(db, uid, "sql")
    assert p["chapters_done"] == 0 and p["next"]["id"] == SQL[0]
    for x in C.SQL_CHAPTERS["sql-ch1"]:
        await parts(db, uid, x)
    p = await EX.chapter_progress(db, uid, "sql")
    assert p["next"]["kind"] in ("grand", "quiz") and p["next"]["chapter"] == "sql-ch1"


async def test_an_issued_certificate_stays_whatever_the_strict_count(db):
    uid, me = "u-cert", auth("u-cert")
    await db[SETTINGS].insert_one({"_id": f"{EX.LIVE_AT}.sql", "course": "sql", "at": T0})  # the exam went live
    await db[COURSE_CERTIFICATES].insert_one({"_id": "NMC-FAKE-STAY", "user_id": uid, "course": "sql",
                                              "issued_at": T0 + timedelta(days=3), "percent": 90})  # fmt: skip
    await db[USERS].insert_one({"_id": uid, "name": "Fake Student"})
    await record(db, uid, SQL[0])  # no lesson strictly finished
    mine = await L.mine(me, db)
    assert mine["courses"]["sql"]["done"] == 0
    cert = mine["certificates"]["sql"]
    assert cert["earned"] is True and cert["code"] == "NMC-FAKE-STAY"
    assert (await EX.verify(db, "NMC-FAKE-STAY"))["name"] == "Fake Student"  # the verify link still works


async def test_an_old_way_certificate_from_before_the_exam_stays(db):
    uid, me = "u-cert-old", auth("u-cert-old")
    live = T0 + timedelta(days=30)
    await db[SETTINGS].insert_one({"_id": f"{EX.LIVE_AT}.sql", "course": "sql", "at": live})
    for x in SQL:  # every lesson on an old rule (no parts) and every chapter quiz, all before the exam went live
        await record(db, uid, x)
    for q in C.QUIZZES["sql"].values():
        await db[COURSE_QUIZZES].insert_one({"_id": f"{uid}:{q}", "user_id": uid, "quiz": q, "passed": True,
                                             "passed_at": T0})  # fmt: skip
    mine = await L.mine(me, db)
    assert mine["courses"]["sql"]["done"] == 0  # the strict count
    assert mine["certificates"]["sql"]["earned"] is True  # earned then, kept
    assert (await L.certificates_of(db, uid))["sql"]["earned"] is True


# ---------- Daily practice, college plans, the coordinator Practice page, Admin ----------


async def test_todays_lesson_plans_and_coordinator_read_the_strict_rule(db):
    uid = "u-daily"
    await record(db, uid, SQL[0], at=T0, tries=2)
    await record(db, uid, SQL[1], at=T0, tries=4)
    await parts(db, uid, SQL[0])
    assert await daily.today_lesson(db, uid, "2026-11-20") == {"course": "sql", "id": SQL[1], "done": False}
    assert (await PL.context(db, uid))["lessons_done"] == {SQL[0]}
    plan = {"user_id": uid, "start": "2026-11-01",
            "days": [{"tasks": [{"type": "lesson", "ref": SQL[0]}, {"type": "lesson", "ref": SQL[1]}]}]}  # fmt: skip
    assert (await PL.activity(db, [plan]))[uid]["lessons"] == {SQL[0]}
    assert await PR.lessons(db, [uid, "u-none"]) == {uid: {SQL[0]: 2}}  # the Try it runs kept from the record


async def test_admin_completion_and_drop_off_count_strictly(db):
    for u in ("a1", "a2", "a3"):
        await record(db, u, SQL[0], tries=2)
    await parts(db, "a1", SQL[0])
    await parts(db, "a2", SQL[0], quiz={"best": 2, "tries": 1})  # MCQ not passed
    await record(db, "a3", "excel-1-1", tries=1)
    per, students = await A.counts(db)
    assert per[SQL[0]] == {"done": 1, "tries": 2.0}
    assert students == {"sql": 1, "excel": 1} and per["excel-1-1"]["done"] == 1


# ---------- the read-only count script ----------


def _script():
    spec = importlib.util.spec_from_file_location("count_strict", ROOT / "backend/scripts/count_strict_sql_drop.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ReadOnly:
    """The database as the script sees it: any write raises."""

    WRITES = ("insert_one", "insert_many", "update_one", "update_many", "replace_one", "delete_one", "delete_many",
              "find_one_and_update", "find_one_and_replace", "find_one_and_delete", "bulk_write", "create_index",
              "drop")  # fmt: skip

    def __init__(self, db):
        self.db = db

    def __getitem__(self, name):
        coll = self.db[name]
        writes = self.WRITES

        class Guard:
            def __getattr__(self, attr):
                if attr in writes:
                    raise AssertionError(f"the script wrote: {name}.{attr}")
                return getattr(coll, attr)

        return Guard()


async def test_the_count_script_is_read_only_and_counts_the_drop(db):
    mod = _script()
    await video(db, SQL[0])
    # s1: 3 old records, 1 strictly finished -> loses 2; s2: 1 record, strictly finished -> same;
    # s3: 25 records, none strictly finished -> loses 25; s4: no record but every part of a lesson -> higher
    for x in SQL[:3]:
        await record(db, "s1", x)
    await parts(db, "s1", SQL[0])
    await record(db, "s2", SQL[4])
    await parts(db, "s2", SQL[4])
    for x in SQL[:25]:
        await record(db, "s3", x)
    await parts(db, "s4", SQL[6])
    await record(db, "s5", "excel-1-1")  # another course: not counted
    before = {c: await db[c].count_documents({}) for c in (LESSON_PROGRESS, LESSON_STEPS, POINTS_LEDGER)}
    r = await mod.count(ReadOnly(db))
    assert {c: await db[c].count_documents({}) for c in before} == before
    assert (r["students"], r["lower"], r["same"], r["higher"]) == (3, 2, 1, 0)  # s4 has no record: not in the list
    assert r["lessons_affected"] == 27 and (r["old_total"], r["strict_total"]) == (29, 2)
    assert r["drop"] == {"2-5": 1, "21-40": 1}
    assert r["per_lesson"][SQL[0]] == 1 and r["per_lesson"][SQL[1]] == 2
    text = mod.report(r)
    assert "students whose strict count is lower:          2" in text and "s1" not in text
    assert S.applicable(SQL[0])  # the lessons it reads are live
