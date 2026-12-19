"""nm7 Courses (PR L3): the course exam, the grand assignments and the certificate, with no database (runs with
`pytest --noconftest`). The exam uses the made-up sample bank (frontend/src/lib/lessons/exam/fixtures, test data only;
no course has a live exam yet). Covers: course_tests.json in step with the content files; every practical question and
grand assignment checked by the server's SQLite (the solution passes every check, the starter fails one); the 85% pass
mark at its edges (84.9 fails, 85.0 passes); a paper per try (stable for its seed, a different mix for the next try)
that never carries an answer; the server's timer (answers after the deadline refused, the try submitted at its
deadline); 3 tries 24 hours apart, none after a pass; the chapters to revise; the certificate with its verify code
(public check, old certificates kept, erased with the account); points once; DPDP. Fake people only."""

import importlib.util
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import (
    COLLECTIONS,
    COURSE_CERTIFICATES,
    COURSE_EXAM_ATTEMPTS,
    COURSE_QUIZZES,
    GRAND_ASSIGNMENTS,
    LESSON_OVERRIDES,
    LESSON_PROGRESS,
    LESSON_STEPS,
    POINTS_LEDGER,
    SETTINGS,
    USERS,
)
from app.core.errors import ApiError
from app.lessons import catalog as C
from app.lessons import exam_rules as X
from app.lessons import exams as E
from app.lessons import finished as F
from app.lessons import router as L
from app.seek import points_rules as P
from app.trust import retention as R
from tests.points_fakedb import FakeDB

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = json.loads((ROOT / "frontend/src/lib/lessons/exam/fixtures/sql-sample-bank.json").read_text(encoding="utf-8"))
UID = "u-fake-exam"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
T0 = datetime(2027, 3, 1, 5, 0, tzinfo=UTC)


@pytest.fixture
def clock(monkeypatch):
    c = SimpleNamespace(t=T0)
    monkeypatch.setattr(E, "now", lambda: c.t)
    real = json.loads((ROOT / "backend/app/lessons/course_tests.json").read_text(encoding="utf-8"))
    tests = {**real, "exams": {"sql": {"title": "SQL, step by step", "settings": SAMPLE["settings"],
                                       "questions": SAMPLE["questions"]}}}  # fmt: skip
    monkeypatch.setattr(E, "_tests", lambda: tests)

    async def no_limit(*_a, **_k):
        return None

    monkeypatch.setattr(E.rate_limit, "check", no_limit)
    monkeypatch.setattr(E.rate_limit, "record", no_limit)
    monkeypatch.setattr(E, "get_settings", lambda: SimpleNamespace(site_url="https://nm7.example/"))
    return c


def by_id(qid: str) -> dict:
    return next(q for q in SAMPLE["questions"] if q["id"] == qid)


def finished_db(skip: set[str] | frozenset[str] = frozenset()) -> FakeDB:
    """A fake database where UID has completed every SQL chapter (every lesson, grand assignment and chapter quiz),
    except the items whose ids are in skip: the exam is open."""
    db = FakeDB()
    for _ch, items in E.chapter_items("sql"):
        for x in items:
            if x["id"] in skip:
                continue
            if x["kind"] == "lesson":
                key = C.stored_id(x["id"])
                db[LESSON_PROGRESS].docs[f"{UID}:{key}"] = {"_id": f"{UID}:{key}", "user_id": UID, "course": "sql",
                                                            "lesson": key, "done_at": T0}  # fmt: skip
                db[LESSON_STEPS].docs[f"{UID}:{key}"] = F.all_parts_record(UID, x["id"], T0)  # SCF-3: every part
            elif x["kind"] == "quiz":
                db[COURSE_QUIZZES].docs[f"{UID}:{x['id']}"] = {"_id": f"{UID}:{x['id']}", "user_id": UID,
                                                               "quiz": x["id"], "passed": True}  # fmt: skip
            else:
                db[GRAND_ASSIGNMENTS].docs[f"{UID}:{x['id']}"] = {"_id": f"{UID}:{x['id']}", "user_id": UID,
                                                                  "chapter": x["id"], "passed": True}  # fmt: skip
    return db


async def answer_all(db, paper: list[str], right: bool | set[str] = True) -> None:
    for qid in paper:
        q = by_id(qid)
        good = right is True or (isinstance(right, set) and qid in right)
        if q["type"] == "mcq":
            choice = q["answer"] if good else (q["answer"] + 1) % len(q["options"])
            await E.answer("sql", E.AnswerIn(id=qid, choice=choice), AUTH, db)
        else:
            await E.answer("sql", E.AnswerIn(id=qid, sql=q["solution"] if good else q["starter"]), AUTH, db)


# ---------- the content ----------


def test_the_server_copy_matches_the_content_files():
    spec = importlib.util.spec_from_file_location("lesson_extras_script", ROOT / "backend/scripts/lesson_extras.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    have = (ROOT / "backend/app/lessons/course_tests.json").read_text(encoding="utf-8")
    assert have == mod.tests_text(), "run: cd backend && uv run python scripts/lesson_extras.py"
    assert {"sql-ch1", "sql-ch2", "sql-ch3"} <= set(json.loads(have)["grand"])


def tasks() -> list[tuple[str, dict]]:
    real = json.loads((ROOT / "backend/app/lessons/course_tests.json").read_text(encoding="utf-8"))
    out = [(f"grand {k}", g) for k, g in real["grand"].items()]
    for course, b in real["exams"].items():
        out += [(f"{course} {q['id']}", q) for q in b["questions"] if q["type"] == "practical"]
    out += [(f"sample {q['id']}", q) for q in SAMPLE["questions"] if q["type"] == "practical"]
    return out


@pytest.mark.parametrize(("name", "task"), tasks())
def test_every_check_passes_on_the_solution_and_the_starter_fails_one_on_the_server(name, task):
    good = X.run_task(task, task["solution"], guarded=False)
    assert good["passed"], f"{name}: {[r['label'] for r in good['results'] if not r['pass']]}"
    assert not X.run_task(task, task["starter"], guarded=False)["passed"], name


def test_the_sample_bank_keeps_the_rules():
    qs = SAMPLE["questions"]
    assert X.BANK_MIN <= len(qs) <= X.BANK_MAX
    s = SAMPLE["settings"]
    assert X.MIN_MINUTES <= s["minutes"] <= X.MAX_MINUTES
    assert sum(r["mcq"] + r["practical"] for r in s["mix"]) == s["count"]
    for q in qs:
        if q["type"] == "mcq":
            assert isinstance(q["answer"], int) and 0 <= q["answer"] < len(q["options"])


# ---------- rules ----------


def test_the_pass_mark_is_85_exactly():
    assert not X.passes(849, 1000) and X.percent(849, 1000) == 84.9
    assert X.passes(850, 1000) and X.percent(850, 1000) == 85.0
    assert not X.passes_percent(84.9) and X.passes_percent(85.0) and X.passes_percent(100.0)
    assert X.passes(17, 20) and not X.passes(16, 20)
    assert X.percent(2124, 2500) == 84.9 and not X.passes(2124, 2500)  # 84.96: shown as 84.9, a fail
    assert not X.passes(0, 0)


def test_a_paper_is_stable_for_its_seed_and_the_next_try_gets_a_new_mix():
    b = {"settings": SAMPLE["settings"], "questions": SAMPLE["questions"]}
    p1 = X.pick_paper(b, "seed-a")
    assert p1 == X.pick_paper(b, "seed-a") and len(p1) == SAMPLE["settings"]["count"] == len(set(p1))
    for rule in SAMPLE["settings"]["mix"]:
        picked = [by_id(q) for q in p1 if by_id(q)["chapter"] in rule["chapters"]]
        assert sum(q["type"] == "mcq" for q in picked) == rule["mcq"]
        assert sum(q["type"] == "practical" for q in picked) == rule["practical"]
    assert all(by_id(q)["type"] == "mcq" for q in p1[:17]) and all(by_id(q)["type"] == "practical" for q in p1[17:])
    from collections import Counter

    p2 = X.pick_paper(b, "seed-a", Counter(p1))
    assert set(p2) != set(p1)
    assert all(q not in p1 for q in p2 if by_id(q)["type"] == "practical")  # 2 per chapter: the other one now


def test_a_question_view_never_carries_the_answer():
    for q in SAMPLE["questions"]:
        v = X.question_view(q)
        assert not {"answer", "solution", "explain"} & set(v)
        if q["type"] == "practical":
            assert v["checks"] == [c["label"] for c in q["checks"]]


def test_tries_and_the_wait():
    t = T0
    assert X.next_try([], t)["can"]
    a1 = {"submitted_at": t, "passed": False}
    nt = X.next_try([a1], t + timedelta(hours=23, minutes=59))
    assert nt["why"] == "wait" and nt["nextAt"] == t + timedelta(hours=24) and nt["left"] == 2
    assert X.next_try([a1], t + timedelta(hours=24))["can"]
    assert X.next_try([a1, {**a1}, {**a1}], t + timedelta(days=9))["why"] == "no_tries"
    assert X.next_try([{"submitted_at": t, "passed": True}], t + timedelta(days=9))["why"] == "passed"
    assert X.next_try([{"submitted_at": None}], t)["why"] == "open"


def test_marking_and_the_chapters_to_revise():
    b = {"settings": SAMPLE["settings"], "questions": SAMPLE["questions"]}
    paper = X.pick_paper(b, "s")
    ch3 = [q for q in paper if by_id(q)["chapter"] == "sql-ch3"]
    ch2 = [q for q in paper if by_id(q)["chapter"] == "sql-ch2"]
    answers = {q: by_id(q)["answer"] for q in paper if by_id(q)["type"] == "mcq"}
    for q in ch3[:3]:
        answers[q] = (by_id(q)["answer"] + 1) % 4
    prac = {q: True for q in paper if by_id(q)["type"] == "practical"}
    m = X.mark(b, paper, answers, prac)
    assert m["total"] == 17 + 3 * 2 and m["earned"] == 20 and m["percent"] == 86.9
    assert m["passed"] and m["revise"] == []  # 20 of 23: a pass lists nothing to revise
    answers[ch2[0]] = True  # a stray boolean is never an option index
    m = X.mark(b, paper, answers, prac)
    assert m["earned"] == 19 and not m["passed"] and m["percent"] == 82.6
    assert m["revise"] == ["sql-ch3", "sql-ch2"]  # most wrong first
    assert m["chapters"]["sql-ch3"] == {"right": 4, "total": 7}


# ---------- the exam, end to end ----------


async def test_the_timer_is_the_servers(clock):
    db = finished_db()
    r = await E.start("sql", AUTH, db)
    p = r["paper"]
    assert p["n"] == 1 and len(p["questions"]) == 20
    assert p["deadline"] - p["startedAt"] == 60 * 60 * 1000 and p["serverNow"] == p["startedAt"]
    text = json.dumps(r)
    assert '"answer"' not in text and '"solution"' not in text  # nothing to mark with reaches the browser
    q = p["questions"][0]["id"]
    clock.t = T0 + timedelta(minutes=60, seconds=2)  # within the 3 seconds for the network
    await E.answer("sql", E.AnswerIn(id=q, choice=by_id(q)["answer"]), AUTH, db)
    clock.t = T0 + timedelta(minutes=60, seconds=4)
    with pytest.raises(ApiError) as e:
        await E.answer("sql", E.AnswerIn(id=q, choice=0), AUTH, db)
    assert e.value.status == 409 and e.value.code == "time_up"
    a = await db[COURSE_EXAM_ATTEMPTS].find_one({"_id": f"{UID}:sql:1"})
    assert a["auto"] and a["submitted_at"] == T0 + timedelta(minutes=60)  # dated at the deadline
    assert a["answers"][q] == by_id(q)["answer"] and a["score"]["earned"] == 1


async def test_a_try_past_its_deadline_is_submitted_by_the_server(clock):
    db = finished_db()
    await E.start("sql", AUTH, db)
    clock.t = T0 + timedelta(hours=2)
    r = await E.my_exam("sql", AUTH, db)
    assert r["paper"] is None and r["last"]["auto"] and not r["last"]["passed"]
    assert r["last"]["revise"] == ["sql-ch2", "sql-ch3", "sql-ch1"]  # nothing answered: every chapter
    assert r["why"] == "wait" and r["nextAt"] == E.ms(T0 + timedelta(hours=25))


async def test_answers_are_checked(clock):
    db = finished_db()
    r = await E.start("sql", AUTH, db)
    mcq = next(q for q in r["paper"]["questions"] if q["type"] == "mcq")
    prac = next(q for q in r["paper"]["questions"] if q["type"] == "practical")
    for body, code in ((E.AnswerIn(id="sql-ch9-m1", choice=0), "not_in_paper"),
                       (E.AnswerIn(id=mcq["id"], choice=len(mcq["options"])), "bad_choice"),
                       (E.AnswerIn(id=mcq["id"]), "bad_choice"), (E.AnswerIn(id=prac["id"]), "bad_sql")):  # fmt: skip
        with pytest.raises(ApiError) as e:
            await E.answer("sql", body, AUTH, db)
        assert e.value.code == code
    with pytest.raises(ApiError) as e:
        await E.start("dsa", AUTH, db)
    assert e.value.status == 404
    again = await E.start("sql", AUTH, db)  # a second Start: the same try
    assert again["paper"]["n"] == 1 and again["used"] == 1


async def test_three_tries_24_hours_apart_and_what_to_revise(clock):
    db = finished_db()
    papers = []
    for n in (1, 2, 3):
        r = await E.start("sql", AUTH, db)
        paper = [q["id"] for q in r["paper"]["questions"]]
        papers.append(paper)
        right = {q for q in paper if by_id(q)["chapter"] != "sql-ch2"}
        await answer_all(db, paper, right)
        r = await E.submit("sql", AUTH, db)
        assert r["last"]["n"] == n and not r["last"]["passed"] and r["last"]["revise"] == ["sql-ch2"]
        assert r["used"] == n and r["left"] == 3 - n
        if n < 3:
            clock.t += timedelta(hours=23)
            with pytest.raises(ApiError) as e:
                await E.start("sql", AUTH, db)
            assert e.value.code == "wait" and e.value.extra["nextAt"]
            clock.t += timedelta(hours=1)
    assert set(papers[0]) != set(papers[1]) != set(papers[2])
    clock.t += timedelta(days=30)
    with pytest.raises(ApiError) as e:
        await E.start("sql", AUTH, db)
    assert e.value.code == "no_tries"
    certs = L.certificates({}, {}, await E.exam_certs(db, UID))
    assert certs["sql"]["rule"] == "exam" and not certs["sql"]["earned"]
    assert not db[POINTS_LEDGER].docs


async def test_a_pass_gives_the_certificate_with_a_verify_code_and_points_once(clock):
    db = finished_db()
    db[USERS].docs[UID] = {"_id": UID, "name": "Fake Student"}
    r = await E.start("sql", AUTH, db)
    await answer_all(db, [q["id"] for q in r["paper"]["questions"]])
    r = await E.submit("sql", AUTH, db)
    assert r["last"]["passed"] and r["last"]["percent"] == 100.0 and r["passed"]
    code = r["certificate"]["code"]
    assert code.startswith("NMC-") and r["certificate"]["verifyUrl"].endswith(f"/verify/{code}")
    assert [d["points"] for d in db[POINTS_LEDGER].docs.values()] == [P.COURSE_EXAM]
    assert next(iter(db[POINTS_LEDGER].docs.values()))["item"] == "exam:sql"
    with pytest.raises(ApiError) as e:
        await E.start("sql", AUTH, db)
    assert e.value.code == "passed"
    with pytest.raises(ApiError):
        await E.submit("sql", AUTH, db)  # nothing open
    certs = L.certificates({}, {}, await E.exam_certs(db, UID))
    assert certs["sql"]["earned"] and certs["sql"]["code"] == code and certs["sql"]["percent"] == 100.0
    assert certs["dsa"]["rule"] == "lessons"  # no bank: the old rule
    from app.seek import programs

    v = await programs.cert_check(code.lower(), db)
    assert v["kind"] == "course" and v["name"] == "Fake Student" and v["title"] == "SQL, step by step" and v["valid"]
    db[USERS].docs[UID]["deleted_at"] = T0
    with pytest.raises(ApiError) as e:
        await programs.cert_check(code, db)
    assert e.value.status == 404
    assert len(db[COURSE_CERTIFICATES].docs) == 1


async def test_the_go_live_moment_is_stored_once_at_server_start(clock):
    db = FakeDB()
    await E.mark_live(db)  # the first start with the exam bank
    assert db[SETTINGS].docs["course_exam_live_at.sql"]["at"] == T0
    assert await E.live_times(db) == {"sql": T0}
    clock.t = T0 + timedelta(days=3)
    await E.mark_live(db)  # a later start (a redeploy) leaves it as it is
    assert await E.live_times(db) == {"sql": T0}
    assert list(db[SETTINGS].docs) == ["course_exam_live_at.sql"]  # one per course with a bank, nothing else


async def test_old_certificates_stay_valid_only_from_before_the_exam_went_live(clock):
    db = FakeDB()
    await E.mark_live(db)
    live = await E.live_times(db)
    before = {"earned": True, "at": T0 - timedelta(minutes=1), "lessons": 60, "quizzes": 10}
    after = {**before, "at": T0 + timedelta(minutes=1)}
    assert E.merge_certificate("sql", before, None, live["sql"])["earned"]  # earned the old way before: stays valid
    assert not E.merge_certificate("sql", after, None, live["sql"])["earned"]  # after it, the exam is the rule
    assert not E.merge_certificate("sql", {**before, "earned": False}, None, live["sql"])["earned"]
    assert not E.merge_certificate("sql", before, None, None)["earned"]  # no stored moment: the exam counts as live
    assert E.merge_certificate("dsa", after, None, None) == {**after, "rule": "lessons"}


def test_server_start_stores_the_go_live_moment():
    main = (ROOT / "backend/app/main.py").read_text(encoding="utf-8")
    work = main.split("async def startup_work(db)", 1)[1].split("\nasync def ", 1)[0]
    assert "await lessons_exams.mark_live(db)" in work


# ---------- the lock: the exam opens only after every chapter is complete ----------


def test_the_chapters_in_course_order_with_what_completes_each():
    chapters = E.chapter_items("sql")
    assert [ch for ch, _ in chapters] == [f"sql-ch{n}" for n in range(1, 11)]
    ch1 = dict(chapters)["sql-ch1"]
    assert [x["kind"] for x in ch1] == ["lesson"] * 7 + ["grand", "quiz"]  # lessons, then grand assignment, then quiz
    assert ch1[0] == {"kind": "lesson", "id": "sql-1-1", "chapter": "sql-ch1", "path": "/me/courses/sql/sql-1-1",
                      "title": None}  # fmt: skip
    assert ch1[7]["path"] == "/me/courses/sql/grand/sql-ch1" and ch1[7]["title"]
    assert ch1[8] == {"kind": "quiz", "id": "sql-q1", "chapter": "sql-ch1", "path": "/me/courses/sql", "title": None}
    assert sum(x["kind"] == "lesson" for _, items in chapters for x in items) == len(C.LESSONS["sql"])
    assert "sql-1-2" not in [x["id"] for x in dict(E.chapter_items("sql", {"sql-1-2"}))["sql-ch1"]]  # hidden: not asked


@pytest.mark.parametrize(
    ("skip", "kind", "chapter"),
    [({"sql-7-3"}, "lesson", "sql-ch7"), ({"sql-ch4"}, "grand", "sql-ch4"), ({"sql-q10"}, "quiz", "sql-ch10")],
)
async def test_start_is_refused_until_every_chapter_is_complete(clock, skip, kind, chapter):
    db = finished_db(skip)
    with pytest.raises(ApiError) as e:
        await E.start("sql", AUTH, db)
    assert e.value.status == 403 and e.value.code == "exam_locked"
    x = e.value.extra
    assert x["chapters_done"] == 9 and x["chapters_total"] == 10
    assert x["next"]["kind"] == kind and x["next"]["id"] in skip and x["next"]["chapter"] == chapter
    assert not db[COURSE_EXAM_ATTEMPTS].docs  # no try made, none used
    r = await E.my_exam("sql", AUTH, db)
    assert r["locked"] and not r["canStart"] and r["why"] == "locked" and r["used"] == 0 and r["left"] == 3
    assert (r["chapters_done"], r["chapters_total"], r["next"]) == (9, 10, x["next"])
    for call in (E.submit("sql", AUTH, db), E.answer("sql", E.AnswerIn(id="sql-ch1-m1", choice=0), AUTH, db)):
        with pytest.raises(ApiError) as e:
            await call  # no try was started: nothing to answer or mark
        assert e.value.code == "not_open"


async def test_a_new_student_is_locked_with_the_first_lesson_next(clock):
    db = FakeDB()
    r = (await E.my_exams(AUTH, db))["exams"]["sql"]
    assert r["locked"] and not r["canStart"] and r["why"] == "locked"
    assert (r["chapters_done"], r["chapters_total"]) == (0, 10)
    assert r["next"] == {"kind": "lesson", "id": "sql-1-1", "chapter": "sql-ch1", "path": "/me/courses/sql/sql-1-1",
                         "title": None}  # fmt: skip
    with pytest.raises(ApiError) as e:
        await E.start("sql", AUTH, db)
    assert e.value.code == "exam_locked" and e.value.extra["chapters_done"] == 0


async def test_every_chapter_complete_opens_the_exam(clock):
    db = finished_db()
    r = await E.my_exam("sql", AUTH, db)
    assert not r["locked"] and r["canStart"] and r["why"] == ""
    assert (r["chapters_done"], r["chapters_total"], r["next"]) == (10, 10, None)
    r = await E.start("sql", AUTH, db)
    assert r["paper"]["n"] == 1 and not r["locked"]


async def test_a_hidden_lesson_is_not_asked(clock):
    db = finished_db({"sql-2-3"})
    db[LESSON_OVERRIDES].docs["sql-2-3"] = {"_id": "sql-2-3", "hidden": True}
    assert not (await E.my_exam("sql", AUTH, db))["locked"]


async def test_a_student_who_passed_keeps_the_result_and_certificate_and_tries_stay_counted(clock):
    db = finished_db()
    r = await E.start("sql", AUTH, db)
    await answer_all(db, [q["id"] for q in r["paper"]["questions"]])
    await E.submit("sql", AUTH, db)
    # later a lesson is added or a record is gone: the chapters are no longer all complete
    db[LESSON_PROGRESS].docs.pop(f"{UID}:sql-1-1")
    db[LESSON_STEPS].docs.pop(f"{UID}:sql-1-1")
    r = await E.my_exam("sql", AUTH, db)
    assert not r["locked"] and r["passed"] and r["why"] == "passed" and r["certificate"]["code"].startswith("NMC-")
    assert r["used"] == 1 and r["last"]["passed"] and r["chapters_done"] == 9
    with pytest.raises(ApiError) as e:
        await E.start("sql", AUTH, db)
    assert e.value.code == "passed"  # not exam_locked
    assert L.certificates({}, {}, await E.exam_certs(db, UID))["sql"]["earned"]


async def test_a_failed_try_stays_counted_and_a_try_open_before_the_lock_can_still_be_submitted(clock):
    db = finished_db()
    await E.start("sql", AUTH, db)
    db[COURSE_QUIZZES].docs.pop(f"{UID}:sql-q5")  # the chapters are no longer all complete
    r = await E.my_exam("sql", AUTH, db)
    assert not r["locked"] and r["paper"] and r["why"] == "open"  # a try open: never locked out of it
    r = await E.submit("sql", AUTH, db)
    assert r["used"] == 1 and r["left"] == 2 and not r["last"]["passed"]
    assert r["locked"] and r["why"] == "locked" and r["next"]["id"] == "sql-q5"
    clock.t += timedelta(days=2)
    with pytest.raises(ApiError) as e:
        await E.start("sql", AUTH, db)
    assert e.value.code == "exam_locked"
    db[COURSE_QUIZZES].docs[f"{UID}:sql-q5"] = {
        "_id": f"{UID}:sql-q5",
        "user_id": UID,
        "quiz": "sql-q5",
        "passed": True,
    }
    assert (await E.start("sql", AUTH, db))["paper"]["n"] == 2  # try 2 of 3: the first stays counted


async def test_locked_and_waiting_shows_locked_and_start_says_locked(clock):
    db = finished_db()
    await E.start("sql", AUTH, db)
    await E.submit("sql", AUTH, db)
    r = await E.my_exam("sql", AUTH, db)
    assert r["why"] == "wait" and not r["locked"]
    db[GRAND_ASSIGNMENTS].docs.pop(f"{UID}:sql-ch2")
    r = await E.my_exam("sql", AUTH, db)
    assert r["why"] == "locked" and r["locked"] and r["next"]["kind"] == "grand"


# ---------- grand assignments ----------


async def test_a_grand_assignment_is_checked_on_the_server_and_paid_once(clock):
    db = FakeDB()
    task = E.grand_task("sql-ch2")
    r = await E.grand_one("sql-ch2", AUTH, db)
    assert "solution" not in r and r["checks"] == [c["label"] for c in task["checks"]] and not r["mine"]["passed"]
    r = await E.grand_check("sql-ch2", E.GrandIn(sql=task["starter"]), AUTH, db)
    assert not r["passed"] and r["points"] == 0 and any(not x["pass"] for x in r["results"]) and r["got"]["rows"]
    r = await E.grand_check("sql-ch2", E.GrandIn(sql="DELETE FROM orders"), AUTH, db)
    assert not r["passed"] and "error" in r["got"]  # read-only
    r = await E.grand_check("sql-ch2", E.GrandIn(sql=task["solution"]), AUTH, db)
    assert r["passed"] and r["first"] and r["points"] == P.GRAND
    r = await E.grand_check("sql-ch2", E.GrandIn(sql=task["solution"]), AUTH, db)
    assert r["passed"] and not r["first"] and r["points"] == 0
    mine = await E.my_grand(AUTH, db, course="sql")
    assert mine["chapters"]["sql-ch2"] == {"title": task["title"], "course": "sql", "passed": True, "tries": 4}
    assert not mine["chapters"]["sql-ch1"]["passed"]
    assert db[GRAND_ASSIGNMENTS].docs[f"{UID}:sql-ch2"]["sql"] == task["solution"]
    with pytest.raises(ApiError) as e:
        await E.grand_one("sql-ch99", AUTH, db)
    assert e.value.status == 404


# ---------- DPDP ----------


def test_dpdp_retention_erase_and_export():
    for key, coll, days in (("course_exams", COURSE_EXAM_ATTEMPTS, 1095), ("course_grand", GRAND_ASSIGNMENTS, 1095),
                            ("course_certificates", COURSE_CERTIFICATES, 1825)):  # fmt: skip
        dt = R.TYPES[key]
        assert dt.collection == coll and dt.days == days
        assert coll in COLLECTIONS
    app = ROOT / "backend/app"
    erase = (app / "me/erase.py").read_text(encoding="utf-8")
    assert all(k in erase for k in ("COURSE_EXAM_ATTEMPTS", "GRAND_ASSIGNMENTS", "COURSE_CERTIFICATES"))
    trust = (app / "hire/vetting/trust.py").read_text(encoding="utf-8")
    assert all(k in trust for k in ("courseExamAttempts", "courseGrandAssignments", "courseCertificates"))
    legal = (ROOT / "frontend/src/pages/legal/Legal.jsx").read_text(encoding="utf-8")
    assert "Courses exams" in legal
