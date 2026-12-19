"""nm7 Courses, the 6-step lesson (PR L1), with no database (runs with `pytest --noconftest`): lesson_extras.json is in
step with the frontend extras files; which steps a lesson has (Watch only with a video, the extras steps only with
content); the Quiz marked on the server and done only at full marks, every attempt kept (PR L7); the Assignment done
only when every check passed; Practise needs a solved problem; a lesson with extras completes only when its steps are
done; a lesson finished before stays finished and its 5 points are never given twice; My notes (save, list, delete,
owner only); the DPDP lines (retention, erase, Download my data). Fake people only."""

import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import (
    API_PRACTICE,
    APTITUDE_ANSWERS,
    CODING_PROGRESS,
    COLLECTIONS,
    LESSON_NOTES,
    LESSON_PROGRESS,
    LESSON_STEPS,
    POINTS_LEDGER,
)
from app.core.errors import ApiError
from app.lessons import catalog as C
from app.lessons import finished as F
from app.lessons import router as L
from app.lessons import sqlcourse as Q
from app.lessons import steps as S
from app.trust import retention as R
from tests.points_fakedb import FakeDB

UID = "u-fake-steps"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
OTHER = SimpleNamespace(user=SimpleNamespace(id="u-fake-other"))
ROOT = Path(__file__).resolve().parents[2]
# PLAN DSA-BEGINNER: a DSA lesson kept from before that has no course questions or extras yet (they arrive by chapter)
# (None once every DSA chapter is written; the steps tests then use another course's lesson in that state)
OLD_DSA = next(
    (
        x
        for x in C.LESSONS["dsa"]
        if C.PRACTICE.get(x)
        and not S._course_questions(x)
        and not (ROOT / "frontend" / "src" / "content" / "courses" / "dsa" / "extras" / f"{x}.json").exists()
    ),
    None,
)
OLD = OLD_DSA or next(
    x
    for x in C.PRACTICE
    if C.course_of(x) not in ("excel", "git")  # their Practise is tasks in their own records
    and not S._course_questions(x)
    and not (ROOT / "frontend" / "src" / "content" / "courses" / C.course_of(x) / "extras" / f"{x}.json").exists()
)
T1 = datetime(2027, 3, 1, 5, 0, tzinfo=UTC)


def solve(db, pid: str, uid: str = UID, coll: str = CODING_PROGRESS) -> None:
    db[coll].docs[f"{uid}:{pid}"] = {"_id": f"{uid}:{pid}", "user_id": uid, "pid": pid, "solved": True}


def practice_store(lesson: str) -> str:
    """Where a solve of this lesson's Practise problems is recorded (app/lessons/router.py solved_practice)."""
    course = C.course_of(lesson)
    if C.PRACTICE_STORE.get(course) == "aptitude":
        return APTITUDE_ANSWERS
    return API_PRACTICE if course in C.API_PRACTICE_COURSES else CODING_PROGRESS


def test_the_server_copy_matches_the_frontend_extras_files():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "lesson_extras_script", ROOT / "backend" / "scripts" / "lesson_extras.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    have = (ROOT / "backend" / "app" / "lessons" / "lesson_extras.json").read_text(encoding="utf-8")
    assert have == mod.text(), "run: cd backend && uv run python scripts/lesson_extras.py"
    # SQL 8.6 (Transactions, today's 8.5) goes live with the new lesson 8.3 'All types of keys', on its own branch
    waiting = {"sql-8-6"} if not C.course_of("sql-8-6") else set()
    for lesson in json.loads(have)["lessons"]:
        assert lesson in waiting or C.course_of(lesson), f"{lesson} is not a live lesson"


def test_which_steps_a_lesson_has():
    # PR L6-SQL: Topic (on a chapter's first lesson) and Intro come first where the lesson has them
    assert S.applicable("sql-1-1") == ["topic", "intro", "understand", "cheatsheet", "quiz", "practise", "assignment"]
    assert S.applicable("sql-2-2") == ["intro", "understand", "cheatsheet", "quiz", "practise", "assignment"]
    assert S.applicable(OLD) == ["understand", "practise"]  # no extras or intros yet: Coming soon, skipped
    assert "watch" not in S.applicable("sql-1-1")  # no video
    assert len(S.extras_of("sql-1-1")["quiz"]) == 5


async def test_a_step_the_lesson_does_not_have_is_refused():
    db = FakeDB()
    for lesson, step in ((OLD, "quiz"), ("sql-1-1", "watch"), ("sql-1-1", "nope")):
        with pytest.raises(ApiError) as e:
            await S.save_step(lesson, step, S.StepIn(), AUTH, db)
        assert e.value.status == 409 and e.value.code == "no_step"
    with pytest.raises(ApiError) as e:
        await S.save_step("sql-99-9", "understand", S.StepIn(), AUTH, db)
    assert e.value.status == 404


async def test_quiz_is_marked_here_and_done_only_at_full_marks():
    db = FakeDB()
    key = S.extras_of("sql-3-2")["quiz"]
    wrong = [(a + 1) % 4 for a in key]
    r = await S.save_step("sql-3-2", "quiz", S.StepIn(answers=[*key[:3], *wrong[3:]]), AUTH, db)
    assert r["marked"] == {"results": [True, True, True, False, False], "right": 3, "total": 5}
    assert "quiz" not in r["steps"]  # PR L7: 3 of 5 is not done
    first = r["quiz"]["attempts"]
    assert [(a["right"], a["total"], a["results"]) for a in first] == [(3, 5, [True, True, True, False, False])]
    last = [True, True, True, False, False]
    assert {k: r["quiz"][k] for k in ("best", "tries", "last")} == {"best": 3, "tries": 1, "last": last}
    r = await S.save_step("sql-3-2", "quiz", S.StepIn(answers=key), AUTH, db)
    assert "quiz" in r["steps"] and r["quiz"]["best"] == 5 and r["quiz"]["tries"] == 2
    assert [a["right"] for a in r["quiz"]["attempts"]] == [3, 5]  # every attempt kept, oldest first
    r = await S.save_step("sql-3-2", "quiz", S.StepIn(answers=wrong), AUTH, db)
    assert r["quiz"]["best"] == 5 and r["marked"]["right"] == 0  # the best score is kept
    assert "quiz" in r["steps"]  # once done, it stays done
    for _ in range(S.ATTEMPTS_KEPT):
        r = await S.save_step("sql-3-2", "quiz", S.StepIn(answers=wrong), AUTH, db)
    assert len(r["quiz"]["attempts"]) == S.ATTEMPTS_KEPT and r["quiz"]["tries"] == 3 + S.ATTEMPTS_KEPT
    with pytest.raises(ApiError) as e:
        await S.save_step("sql-3-2", "quiz", S.StepIn(answers=key[:4]), AUTH, db)
    assert e.value.status == 422
    assert not db[POINTS_LEDGER].docs  # steps give no points of their own


async def test_assignment_is_done_only_when_every_check_passed(monkeypatch):
    # a browser-checked extras Assignment (no SQL lesson has one since Plan SQLP; a stand-in lesson with 4 checks)
    real = S.extras_of
    monkeypatch.setattr(
        S, "extras_of", lambda lesson: {**real(lesson), "checks": 4} if lesson == "sql-1-1" else real(lesson)
    )
    db = FakeDB()
    n = S.extras_of("sql-1-1")["checks"]
    r = await S.save_step("sql-1-1", "assignment", S.StepIn(results=[True] * (n - 1) + [False]), AUTH, db)
    assert "assignment" not in r["steps"] and r["assignment"]["passed"] is False
    r = await S.save_step("sql-1-1", "assignment", S.StepIn(results=[True] * n), AUTH, db)
    assert "assignment" in r["steps"] and r["assignment"] == {"passed": True, "results": [True] * n, "tries": 2}
    r = await S.save_step("sql-1-1", "assignment", S.StepIn(results=[False] * n), AUTH, db)
    assert "assignment" in r["steps"] and r["assignment"]["passed"] is True  # once done, it stays done
    with pytest.raises(ApiError) as e:
        await S.save_step("sql-1-1", "assignment", S.StepIn(results=[True]), AUTH, db)
    assert e.value.status == 422


async def test_a_course_assignment_is_marked_only_on_the_server():
    # Plan SQLP: an SQL lesson has exactly one assignment, the last course question; the browser cannot mark it done
    x = S.extras_of("sql-3-2")
    assert x.get("courseAssignment") is True and not x.get("checks")
    assert "assignment" in S.applicable("sql-3-2")
    with pytest.raises(ApiError) as e:
        await S.save_step("sql-3-2", "assignment", S.StepIn(results=[True] * 4), AUTH, FakeDB())
    assert e.value.status == 409 and e.value.code == "marked_on_server"


async def record_course_assignment(db, lesson: str) -> None:
    """What app/lessons/sqlcourse.py records the first time the lesson's assignment passes."""
    _id = f"{UID}:{C.stored_id(lesson)}"
    await db[LESSON_STEPS].update_one(
        {"_id": _id},
        {
            "$set": {"steps.assignment": 1, f"course_questions.{Q.lesson_keys(lesson)['assignment']}.solved": True},
            "$setOnInsert": {"user_id": UID, "course": "sql", "lesson": C.stored_id(lesson)},
        },
        upsert=True,
    )


async def test_practise_needs_a_solved_problem():
    db = FakeDB()
    with pytest.raises(ApiError) as e:
        await S.save_step(OLD, "practise", S.StepIn(), AUTH, db)
    assert e.value.code == "practice_first"
    solve(db, C.PRACTICE[OLD][1], coll=practice_store(OLD))
    assert (await S.save_step(OLD, "practise", S.StepIn(), AUTH, db))["steps"] == ["practise"]


async def record_course_practice(db, lesson: str) -> None:
    """What app/lessons/sqlcourse.py records once every course practice question of the lesson is solved."""
    solved = {f"course_questions.{q}.solved": True for q in Q.lesson_keys(lesson)["practice"]}
    await db[LESSON_STEPS].update_one(
        {"_id": f"{UID}:{C.stored_id(lesson)}"},
        {"$set": {"steps.practise": 1, **solved},
         "$setOnInsert": {"user_id": UID, "course": "sql", "lesson": C.stored_id(lesson)}},
        upsert=True,
    )  # fmt: skip


async def test_a_lesson_with_extras_completes_only_when_its_steps_are_done():
    """SCF-3: a SQL lesson completes only when every part is really done; a Practice > SQL solve no longer counts."""
    db = FakeDB()
    solve(db, C.PRACTICE["sql-3-2"][0])
    with pytest.raises(ApiError) as e:
        await L.finish("sql-3-2", L.DoneIn(), AUTH, db)
    assert e.value.code == "steps_first"
    assert e.value.extra["missing"] == ["understand", "cheatsheet", "quiz", "practise", "assignment"]
    await S.save_step("sql-3-2", "cheatsheet", S.StepIn(), AUTH, db)
    await S.save_step("sql-3-2", "understand", S.StepIn(), AUTH, db)
    wrong = [(a + 1) % 4 for a in S.extras_of("sql-3-2")["quiz"]]
    await S.save_step("sql-3-2", "quiz", S.StepIn(answers=wrong), AUTH, db)
    with pytest.raises(ApiError) as e:
        await L.finish("sql-3-2", L.DoneIn(), AUTH, db)
    assert e.value.extra["missing"] == ["quiz", "practise", "assignment"]  # PR L7: a quiz below full marks is not done
    await S.save_step("sql-3-2", "quiz", S.StepIn(answers=S.extras_of("sql-3-2")["quiz"]), AUTH, db)
    await record_course_practice(db, "sql-3-2")
    with pytest.raises(ApiError) as e:
        await L.finish("sql-3-2", L.DoneIn(), AUTH, db)
    assert e.value.extra["missing"] == ["assignment"]
    await record_course_assignment(db, "sql-3-2")
    r = await L.finish("sql-3-2", L.DoneIn(), AUTH, db)
    assert r["first"] is True and r["points"] == 5
    assert (await L.finish("sql-3-2", L.DoneIn(), AUTH, db))["points"] == 0  # 5 points once
    mine = await L.mine(AUTH, db)
    assert set(mine["steps"]["sql-3-2"]) == {"understand", "cheatsheet", "quiz", "practise", "assignment"}
    assert "sql-3-2" in mine["done"] and mine["courses"]["sql"]["done"] == 1


async def test_a_dsa_lesson_without_extras_needs_its_read_and_a_practice_solve():
    """PLAN DSA-BEGINNER: the DSA course is strict like SQL; a lesson kept from before has Understand and Practise."""
    if OLD_DSA is None:  # every DSA lesson is on its course problems now: none is left on this rule
        assert all(S._course_questions(x) for x in C.LESSONS["dsa"])
        assert len(C.LESSONS["dsa"]) == C.PLANNED["dsa"]
        return
    db = FakeDB()
    solve(db, C.PRACTICE[OLD_DSA][0])
    with pytest.raises(ApiError) as e:
        await L.finish(OLD_DSA, L.DoneIn(), AUTH, db)
    assert e.value.code == "steps_first" and e.value.extra["missing"] == ["understand", "practise"]
    await S.save_step(OLD_DSA, "understand", S.StepIn(), AUTH, db)
    await S.save_step(OLD_DSA, "practise", S.StepIn(), AUTH, db)
    assert (await L.finish(OLD_DSA, L.DoneIn(), AUTH, db))["points"] == 5


async def test_existing_progress_is_kept_and_never_paid_twice():
    """SCF-3: a SQL lesson finished on an older rule keeps its record and its 5 points (nothing is rewritten or taken
    back), but counts as finished only once every part is really done, and then its points are not given again."""
    db = FakeDB()
    db[LESSON_PROGRESS].docs[f"{UID}:sql-1-1"] = {"_id": f"{UID}:sql-1-1", "user_id": UID, "course": "sql",
                                                  "lesson": "sql-1-1", "done_at": None, "tries": 0}  # fmt: skip
    db[POINTS_LEDGER].docs[f"{UID}:lesson:sql-1-1"] = {"_id": f"{UID}:lesson:sql-1-1", "user_id": UID, "points": 5}
    before = json.dumps(db[LESSON_PROGRESS].docs, default=str)
    with pytest.raises(ApiError) as e:
        await L.finish("sql-1-1", L.DoneIn(), AUTH, db)  # no parts done: not finished any more
    assert e.value.code == "steps_first"
    mine = await L.mine(AUTH, db)
    assert "sql-1-1" not in mine["done"] and mine["courses"]["sql"]["done"] == 0
    assert json.dumps(db[LESSON_PROGRESS].docs, default=str) == before  # the record is kept as it was
    assert db[POINTS_LEDGER].docs[f"{UID}:lesson:sql-1-1"]["points"] == 5  # the points stay
    assert not db[LESSON_STEPS].docs  # nothing written for it
    db[LESSON_STEPS].docs[f"{UID}:sql-1-1"] = F.all_parts_record(UID, "sql-1-1", T1)
    r = await L.finish("sql-1-1", L.DoneIn(), AUTH, db)
    assert r["first"] is False and r["points"] == 0  # paid once, never twice
    assert len([k for k in db[POINTS_LEDGER].docs if k.endswith(":lesson:sql-1-1")]) == 1
    assert "sql-1-1" in (await L.mine(AUTH, db))["done"]


async def test_other_courses_keep_their_records():
    """A lesson of another course finished before its extras arrived stays finished (the old rule) and gives 0 again."""
    db = FakeDB()
    db[LESSON_PROGRESS].docs[f"{UID}:excel-1-1"] = {"_id": f"{UID}:excel-1-1", "user_id": UID, "course": "excel",
                                                    "lesson": "excel-1-1", "done_at": None, "tries": 0}  # fmt: skip
    db[POINTS_LEDGER].docs[f"{UID}:lesson:excel-1-1"] = {"_id": f"{UID}:lesson:excel-1-1", "user_id": UID, "points": 5}
    r = await L.finish("excel-1-1", L.DoneIn(), AUTH, db)
    assert r["first"] is False and r["points"] == 0
    assert "excel-1-1" in (await L.mine(AUTH, db))["done"]


async def test_state_and_notes_are_the_owners():
    db = FakeDB()
    await S.save_step("sql-1-1", "understand", S.StepIn(), AUTH, db)
    r = await S.save_note("sql-1-1", S.NoteIn(text="  WHERE before ORDER BY.  "), AUTH, db)
    assert r["note"]["text"] == "WHERE before ORDER BY." and isinstance(r["note"]["updatedAt"], int)
    await S.save_note("sql-3-2", S.NoteIn(text="Join on student_id"), AUTH, db)
    st = await S.state("sql-1-1", AUTH, db)
    assert st["steps"] == ["understand"] and st["note"]["text"] == "WHERE before ORDER BY."
    assert st["applicable"] == S.applicable("sql-1-1")
    notes = (await S.my_notes(AUTH, db))["notes"]
    assert {n["lesson"] for n in notes} == {"sql-1-1", "sql-3-2"} and all(n["course"] == "sql" for n in notes)
    other = await S.state("sql-1-1", OTHER, db)
    assert other["steps"] == [] and other["note"] is None and (await S.my_notes(OTHER, db))["notes"] == []
    assert (await S.save_note("sql-1-1", S.NoteIn(text="   "), AUTH, db))["note"] is None  # empty deletes
    assert f"{UID}:sql-1-1" not in db[LESSON_NOTES].docs
    with pytest.raises(ValueError):
        S.NoteIn(text="x" * (S.NOTE_MAX + 1))
    with pytest.raises(ApiError):
        await S.save_note("sql-99-9", S.NoteIn(text="x"), AUTH, db)


def test_dpdp_retention_erase_and_export():
    for key, coll in (("course_steps", LESSON_STEPS), ("course_notes", LESSON_NOTES)):
        dt = R.TYPES[key]
        assert dt.collection == coll and dt.days == 1095 and dt.field == "updated_at"
        assert coll in COLLECTIONS
    app = ROOT / "backend" / "app"
    erase = (app / "me" / "erase.py").read_text(encoding="utf-8")
    assert "LESSON_STEPS" in erase and "LESSON_NOTES" in erase
    trust = (app / "hire" / "vetting" / "trust.py").read_text(encoding="utf-8")
    assert "courseLessonSteps" in trust and "courseNotes" in trust


# ---------- Plan SQL-COURSE-FIX A2: Watch of an uploaded video, by the seconds really watched ----------


async def test_watch_of_an_uploaded_video_counts_real_watching(monkeypatch):
    from datetime import timedelta

    from app.core.db import COURSE_VIDEOS

    db = FakeDB()
    clock = {"t": S.now()}
    monkeypatch.setattr(S, "now", lambda: clock["t"])
    # no video yet: sql-3-2 has no Watch step
    assert "watch" not in (await S.state("sql-3-2", AUTH, db))["applicable"]
    db[COURSE_VIDEOS].docs["sql:sql-3-2"] = {"_id": "sql:sql-3-2", "course": "sql", "lesson_id": "sql-3-2",
                                             "url": "https://pub-fake.r2.dev/v.mp4", "duration_s": 300.0}  # fmt: skip
    st = await S.state("sql-3-2", AUTH, db)
    assert "watch" in st["applicable"] and st["watch"] is None
    # the old {} no longer marks an uploaded video watched
    with pytest.raises(ApiError) as e:
        await S.save_step("sql-3-2", "watch", S.StepIn(), AUTH, db)
    assert e.value.status == 422

    async def send(watched, complete=False, after=0):
        clock["t"] += timedelta(seconds=after)
        return await S.save_step("sql-3-2", "watch", S.StepIn(watched_s=watched, complete=complete), AUTH, db)

    r = await send(15)
    assert r["watch"] == {"watchedS": 15.0, "durationS": 300.0, "pct": 5, "done": False} and "watch" not in r["steps"]
    # a jump to the end: held back to what the clock allows since the last save (2.1 x 15 s + 30 s)
    r = await send(300, complete=True, after=15)
    assert r["watch"]["watchedS"] == pytest.approx(15 + 15 * S.WATCH_RATE + S.WATCH_GRACE, abs=0.1)
    assert "watch" not in r["steps"] and r["watch"]["done"] is False
    # watched seconds never go down; a reload reads them back
    r = await send(10, after=1)
    assert r["watch"]["watchedS"] > 70
    assert (await S.state("sql-3-2", AUTH, db))["watch"]["pct"] == r["watch"]["pct"]
    # real watching over time: 89 per cent and complete is only progress
    r = await send(267, complete=True, after=240)
    assert r["watch"]["pct"] == 89 and "watch" not in r["steps"]
    # 90 per cent and no complete: progress, the button may show
    r = await send(272, after=10)
    assert r["watch"]["pct"] == 90 and "watch" not in r["steps"]
    # the end (or Mark as complete): done, and it stays done
    r = await send(300, complete=True, after=30)
    assert r["watch"] == {"watchedS": 300.0, "durationS": 300.0, "pct": 100, "done": True} and "watch" in r["steps"]
    r = await send(0, after=5)
    assert "watch" in r["steps"] and r["watch"]["watchedS"] == 300.0
    # another student's record is their own
    assert (await S.state("sql-3-2", OTHER, db))["watch"] is None


async def test_watch_length_comes_from_the_player_when_the_upload_had_none(monkeypatch):
    from app.core.db import COURSE_VIDEOS

    db = FakeDB()
    db[COURSE_VIDEOS].docs["sql:sql-1-2"] = {"_id": "sql:sql-1-2", "course": "sql", "lesson_id": "sql-1-2",
                                             "url": "https://pub-fake.r2.dev/w.mp4", "duration_s": None}  # fmt: skip
    with pytest.raises(ApiError) as e:
        await S.save_step("sql-1-2", "watch", S.StepIn(watched_s=5), AUTH, db)
    assert e.value.code == "no_length"
    r = await S.save_step("sql-1-2", "watch", S.StepIn(watched_s=5, duration_s=100), AUTH, db)
    assert r["watch"]["durationS"] == 100.0 and r["watch"]["pct"] == 5
    with pytest.raises(Exception):  # noqa: B017 - pydantic refuses a negative or endless length
        S.StepIn(watched_s=-1)
