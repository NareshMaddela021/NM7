"""SQL course mode (PR CM4): course coding questions marked on the server, with no database (runs with
`pytest --noconftest`): the server copy of the questions is in step with the frontend files; the runner (several
statements, the last result counts, ATTACH and most PRAGMAs refused, a time limit, length limits); the 3 checks and the
score out of 10; a submission is stored on lesson_steps (best, checks, solved, tries, the last 20 submissions); the
Practise step is done when every practice question is solved and the Assignment step when the assignment passes;
Practice > SQL progress and points are never written; the rate limit; the DPDP lines. Fake people and fake data only.
With the CM2 sample databases (app/lessons/sqlcourse_db/ or SQLCOURSE_DB_DIR) every stored solution also runs here."""

import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core import rate_limit
from app.core.db import CODING_PROGRESS, COLLECTIONS, LESSON_STEPS, POINTS_LEDGER, SQLCOURSE_CODE
from app.core.errors import ApiError
from app.lessons import router as L
from app.lessons import sqlcourse as Q
from app.trust import retention as R
from tests.points_fakedb import FakeDB

UID = "u-fake-sqlcourse"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
OTHER = SimpleNamespace(user=SimpleNamespace(id="u-fake-other"))
ROOT = Path(__file__).resolve().parents[2]

FAKE_DB = """
CREATE TABLE pupils (pupil_id INTEGER PRIMARY KEY, name TEXT, town TEXT, marks INTEGER);
INSERT INTO pupils VALUES (1, 'Asha Test', 'Pune', 81), (2, 'Ravi Test', 'Goa', 64), (3, 'Meena Test', 'Pune', 92);
"""
FAKE_KEYS = {
    "lessons": {"sql-1-1": {"practice": ["sql-1-1-q1", "sql-1-1-q2", "sql-1-1-q3"], "assignment": "sql-1-1-q4"}},
    "questions": {
        "sql-1-1-q1": {"lesson": "sql-1-1", "kind": "practice", "db": "fakedb", "orderMatters": False,
                       "solution": "SELECT name FROM pupils;"},
        "sql-1-1-q2": {"lesson": "sql-1-1", "kind": "practice", "db": "fakedb", "orderMatters": True,
                       "solution": "SELECT name, marks FROM pupils ORDER BY marks DESC;"},
        "sql-1-1-q3": {"lesson": "sql-1-1", "kind": "practice", "db": "fakedb", "orderMatters": False,
                       "solution": "SELECT town FROM pupils;"},
        "sql-1-1-q4": {"lesson": "sql-1-1", "kind": "assignment", "db": "fakedb", "orderMatters": False,
                       "solution": "UPDATE pupils SET marks = marks + 1;\nSELECT name, marks FROM pupils;"},
        "sql-1-1-q9": {"lesson": "sql-1-1", "kind": "practice", "db": "missingdb", "orderMatters": False,
                       "solution": "SELECT 1;"},
    },
}  # fmt: skip


@pytest.fixture
def fake(monkeypatch, tmp_path):
    (tmp_path / "fakedb.sql").write_text(FAKE_DB, encoding="utf-8")
    monkeypatch.setattr(Q, "DB_DIR", tmp_path)
    monkeypatch.setattr(Q, "keys", lambda: FAKE_KEYS)
    Q.db_sql.cache_clear()
    Q.expected_of.cache_clear()

    async def none_yet(*_a, **_k):
        return 0

    async def no_record(*_a, **_k):
        return None

    monkeypatch.setattr(rate_limit, "count", none_yet)  # the real check, on a count of 0
    monkeypatch.setattr(rate_limit, "record", no_record)
    yield FakeDB()
    Q.db_sql.cache_clear()
    Q.expected_of.cache_clear()


async def send(db, qid: str, sql: str, auth=AUTH):
    return await Q.submit(qid, Q.SubmitIn(sql=sql), auth, db)


def _script():
    spec = importlib.util.spec_from_file_location(
        "sqlcourse_keys_script", ROOT / "backend" / "scripts" / "sqlcourse_keys.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_server_copy_matches_the_frontend_questions():
    mod = _script()
    have = (ROOT / "backend" / "app" / "lessons" / "sqlcourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(), "run: cd backend && uv run python scripts/sqlcourse_keys.py"
    k = json.loads(have)
    assert len(k["lessons"]) >= 61
    front = ROOT / "frontend" / "src" / "content" / "sqlcourse" / "questions"
    for lesson, x in k["lessons"].items():
        # Plan SQLP: a finished lesson has 10 practice problems, the others still the first 3; one assignment each
        finished = json.loads((front / f"{lesson}.json").read_text(encoding="utf-8")).get("finished") is True
        assert len(x["practice"]) == (10 if finished else 3), lesson
        assert isinstance(x["assignment"], str) and x["assignment"].startswith(f"{lesson}-q"), lesson
        assert x["assignment"] not in x["practice"], lesson
    for qid, q in k["questions"].items():
        assert qid.startswith(q["lesson"] + "-q") and q["kind"] in ("practice", "assignment") and q["solution"].strip()


def test_a_lesson_has_exactly_one_assignment_and_it_comes_last():
    shape = _script().shape_problem
    p = {"id": "sql-9-9-q1", "kind": "practice"}
    a = {"id": "sql-9-9-q4", "kind": "assignment"}
    assert shape({"questions": [p, a]}) is None
    assert "exactly one" in shape({"questions": [p]})
    assert "exactly one" in shape({"questions": [p, a, {**a, "id": "sql-9-9-q5"}]})
    assert "last" in shape({"questions": [a, p]})
    assert "at least one" in shape({"questions": [a]})
    assert "share an id" in shape({"questions": [p, p, a]})


def test_the_server_databases_match_the_frontend_ones_when_they_are_in():
    front = _script().db_files()
    if not front:
        pytest.skip("the CM2 sample databases are not in frontend/src/content/sqlcourse/db yet")
    for name, text in front.items():
        f = Q.DB_DIR / f"{name}.sql"
        assert f.is_file() and f.read_text(encoding="utf-8") == text, (
            "run: cd backend && uv run python scripts/sqlcourse_keys.py"
        )


def test_statements_are_split_whole():
    sql = "INSERT INTO t VALUES ('a;b');\n-- a comment; still a comment\nSELECT 1; ;\nSELECT 2"
    assert Q.statements(sql) == [
        "INSERT INTO t VALUES ('a;b');",
        "-- a comment; still a comment\nSELECT 1;",
        "SELECT 2",
    ]


def test_the_runner_runs_several_statements_and_keeps_the_last_result():
    r = Q.run_script(
        FAKE_DB, "UPDATE pupils SET town = 'Delhi' WHERE pupil_id = 2;\nSELECT town FROM pupils WHERE pupil_id = 2;"
    )
    assert r.ok and r.columns == ["town"] and r.rows == [["Delhi"]]
    r = Q.run_script(FAKE_DB, "SELECT name FROM pupils WHERE marks > 100;")
    assert r.ok and r.rows == []  # a SELECT with no rows still counts
    assert Q.run_script(FAKE_DB, "DELETE FROM pupils;").status == "error"  # no table to compare
    assert Q.run_script(FAKE_DB, "SELECT nope FROM pupils;").status == "error"


def test_the_runner_refuses_what_could_reach_outside():
    assert Q.run_script(FAKE_DB, "ATTACH DATABASE 'x.db' AS x; SELECT 1;").status in ("denied", "error")
    assert Q.run_script(FAKE_DB, "PRAGMA journal_mode = WAL; SELECT 1;").status == "denied"
    assert Q.run_script(FAKE_DB, "SELECT load_extension('x');").status == "denied"
    assert Q.run_script(FAKE_DB, "PRAGMA foreign_keys = ON; SELECT 1;").ok  # taught in chapter 8
    assert Q.run_script(FAKE_DB, "x" * (Q.MAX_SQL + 1)).status == "error"
    assert Q.run_script(FAKE_DB, "SELECT 1;" * (Q.MAX_STATEMENTS + 1)).status == "error"


def test_the_runner_stops_a_runaway_query():
    loop = "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT COUNT(*) FROM n;"
    assert Q.run_script(FAKE_DB, loop, wall_s=0.2).status == "time_limit"


def test_the_3_checks_and_the_score():
    exp = Q.run_script(FAKE_DB, "SELECT name, marks FROM pupils ORDER BY marks DESC;")
    same = Q.run_script(FAKE_DB, "SELECT NAME, MARKS FROM pupils ORDER BY marks DESC;")
    assert Q.grade(exp, same, True)["score"] == 10
    shuffled = Q.run_script(FAKE_DB, "SELECT name, marks FROM pupils;")
    g = Q.grade(exp, shuffled, True)
    assert [c["ok"] for c in g["checks"]] == [True, True, False] and g["score"] == 6 and not g["solved"]
    assert Q.grade(exp, shuffled, False)["score"] == 10
    other = Q.run_script(FAKE_DB, "SELECT name, town FROM pupils WHERE marks > 70;")
    assert [c["ok"] for c in Q.grade(exp, other, False)["checks"]] == [False, False, False]
    broken = Q.run_script(FAKE_DB, "SELECT FROM;")
    assert Q.grade(exp, broken, False)["score"] == 0 and Q.grade(exp, broken, False)["error"]


async def test_a_submission_is_marked_and_stored(fake):
    db = fake
    r = await send(db, "sql-1-1-q2", "SELECT name, marks FROM pupils;")
    assert r["score"] == 6 and not r["solved"] and r["got"]["columns"] == ["name", "marks"]
    r = await send(db, "sql-1-1-q2", "SELECT name, marks FROM pupils ORDER BY marks DESC;")
    assert r["score"] == 10 and r["solved"]
    r = await send(db, "sql-1-1-q2", "SELECT name FROM pupils;")  # a later worse try keeps the best
    q = r["progress"]["questions"]["sql-1-1-q2"]
    assert {k: q[k] for k in ("best", "checks", "solved", "tries")} == {
        "best": 10,
        "checks": 3,
        "solved": True,
        "tries": 3,
    }
    assert [s["score"] for s in q["submissions"]] == [6, 10, 3] and q["submissions"][1]["checks"] == [True, True, True]
    assert q["solvedAt"]
    doc = db[LESSON_STEPS].docs[f"{UID}:sql-1-1"]
    assert doc["user_id"] == UID and doc["course"] == "sql" and doc["lesson"] == "sql-1-1"


async def test_only_the_last_20_submissions_are_kept(fake):
    db = fake
    for i in range(Q.SUBMISSIONS_KEPT + 3):
        await send(db, "sql-1-1-q1", f"SELECT name FROM pupils WHERE pupil_id > {i};")
    q = (await Q.my_lesson("sql-1-1", AUTH, db))["questions"]["sql-1-1-q1"]
    assert len(q["submissions"]) == Q.SUBMISSIONS_KEPT and q["tries"] == Q.SUBMISSIONS_KEPT + 3
    assert q["submissions"][-1]["sql"].endswith("> 22;")


async def test_practise_is_done_with_every_practice_question_and_assignment_with_its_own(fake):
    db = fake
    await send(db, "sql-1-1-q1", "SELECT name FROM pupils;")
    r = await send(db, "sql-1-1-q2", "SELECT name, marks FROM pupils ORDER BY marks DESC;")
    assert "practise" not in r["progress"]["steps"] and not r["progress"]["practiceDone"]
    assert not await L.solved_practice(db, UID, "sql-1-1")
    r = await send(db, "sql-1-1-q3", "SELECT town FROM pupils;")
    assert r["progress"]["practiceDone"] and "practise" in r["progress"]["steps"]
    assert "assignment" not in r["progress"]["steps"]
    assert await L.solved_practice(db, UID, "sql-1-1")  # the lesson's Practise rule (POST /done) is met
    r = await send(db, "sql-1-1-q4", "SELECT name, marks FROM pupils;")  # forgot the UPDATE
    assert r["passed"] == 2 and "assignment" not in r["progress"]["steps"]
    r = await send(db, "sql-1-1-q4", "UPDATE pupils SET marks = marks + 1;\nSELECT name, marks FROM pupils;")
    assert r["solved"] and r["progress"]["assignmentDone"] and "assignment" in r["progress"]["steps"]
    first = db[LESSON_STEPS].docs[f"{UID}:sql-1-1"]["steps"]["practise"]
    await send(db, "sql-1-1-q1", "SELECT name FROM pupils;")
    assert db[LESSON_STEPS].docs[f"{UID}:sql-1-1"]["steps"]["practise"] == first  # the first time only


async def test_practice_progress_and_points_are_never_written(fake):
    db = fake
    answers = {
        "sql-1-1-q1": "SELECT name FROM pupils;",
        "sql-1-1-q2": "SELECT name, marks FROM pupils ORDER BY marks DESC;",
        "sql-1-1-q3": "SELECT town FROM pupils;",
    }
    for qid, sql in answers.items():
        await send(db, qid, sql)
    assert not db[CODING_PROGRESS].docs and not db[POINTS_LEDGER].docs
    assert set(db.colls) <= {LESSON_STEPS, CODING_PROGRESS, POINTS_LEDGER, "lesson_overrides"}


async def test_progress_is_the_owners(fake):
    db = fake
    await send(db, "sql-1-1-q1", "SELECT name FROM pupils;")
    theirs = await Q.my_lesson("sql-1-1", OTHER, db)
    assert theirs["questions"]["sql-1-1-q1"]["tries"] == 0 and not theirs["steps"]


async def test_unknown_questions_and_missing_databases(fake):
    db = fake
    with pytest.raises(ApiError) as e:
        await send(db, "sql-1-1-q7", "SELECT 1;")
    assert e.value.status == 404
    with pytest.raises(ApiError) as e:
        await send(db, "sql-1-1-q9", "SELECT 1;")
    assert e.value.status == 503 and e.value.code == "not_ready"
    with pytest.raises(ApiError) as e:
        await Q.my_lesson("sql-2-1", AUTH, db)  # no course questions in the fake keys
    assert e.value.status == 404


async def test_submissions_are_rate_limited(fake, monkeypatch):
    async def many(*_a, **_k):
        return 1000

    monkeypatch.setattr(rate_limit, "count", many)
    with pytest.raises(ApiError) as e:
        await send(fake, "sql-1-1-q1", "SELECT name FROM pupils;")
    assert e.value.status == 429
    assert not fake[LESSON_STEPS].docs  # nothing run or stored
    assert Q.SUBMIT_RULES[0][0] <= 30 and Q.MAX_SQL <= 10_000 and Q.WALL_S <= 2.0


async def save(db, key: str, sql: str, auth=AUTH, lesson: str = "sql-1-1"):
    return await Q.save_code(lesson, Q.CodeIn(key=key, sql=sql), auth, db)


async def test_the_sql_being_written_follows_the_student_to_other_devices(fake):
    db = fake
    empty = await Q.my_code("sql-1-1", AUTH, db)
    assert empty == {"lesson": "sql-1-1", "questions": {}, "playground": None}
    await save(db, "sql-1-1-q1", "SELECT name\nFROM pupils")
    await save(db, "sql-1-1-q1", "SELECT name FROM pupils WHERE town = 'Pune'")  # the latest copy wins
    await save(db, "playground", "SELECT * FROM pupils;")
    mine = await Q.my_code("sql-1-1", AUTH, db)
    assert mine["questions"]["sql-1-1-q1"]["sql"] == "SELECT name FROM pupils WHERE town = 'Pune'"
    assert mine["questions"]["sql-1-1-q1"]["from"] == "draft" and isinstance(mine["questions"]["sql-1-1-q1"]["at"], int)
    assert mine["playground"]["sql"] == "SELECT * FROM pupils;"
    doc = db[SQLCOURSE_CODE].docs[f"{UID}:sql-1-1"]
    assert doc["user_id"] == UID and doc["course"] == "sql" and doc["lesson"] == "sql-1-1" and doc["updated_at"]
    # the owner's only
    assert await Q.my_code("sql-1-1", OTHER, db) == empty
    # a question only submitted (before drafts were kept, or never typed in since): its last submission's SQL
    await send(db, "sql-1-1-q3", "SELECT town FROM pupils;")
    q3 = (await Q.my_code("sql-1-1", AUTH, db))["questions"]["sql-1-1-q3"]
    assert q3 == {"sql": "SELECT town FROM pupils;", "at": q3["at"], "from": "submission"}
    # typing after the Submit: the draft is newer and wins; a Submit after typing: its SQL is newer and wins
    await save(db, "sql-1-1-q3", "SELECT town, name FROM pupils;")
    assert (await Q.my_code("sql-1-1", AUTH, db))["questions"]["sql-1-1-q3"]["from"] == "draft"
    await send(db, "sql-1-1-q3", "SELECT DISTINCT town FROM pupils;")
    latest = (await Q.my_code("sql-1-1", AUTH, db))["questions"]["sql-1-1-q3"]
    assert latest["sql"] == "SELECT DISTINCT town FROM pupils;" and latest["from"] == "submission"
    # an emptied editor clears the copy (the starter shows again)
    await save(db, "sql-1-1-q1", "   ")
    assert "sql-1-1-q1" not in (await Q.my_code("sql-1-1", AUTH, db))["questions"]
    # Practice progress is never written
    assert not db[CODING_PROGRESS].docs and not db[POINTS_LEDGER].docs


async def test_the_sql_being_written_is_checked(fake):
    db = fake
    wrong = [("sql-1-1-q7", "sql-1-1"), ("sql-2-1-q1", "sql-1-1"), ("anything", "sql-1-1"), ("playground", "dsa-1-1")]
    for key, lesson in [*wrong, ("playground", "sql-99-9")]:
        with pytest.raises(ApiError) as e:
            await save(db, key, "SELECT 1;", lesson=lesson)
        assert e.value.status == 404, (key, lesson)
    with pytest.raises(ValueError):
        Q.CodeIn(key="playground", sql="x" * (Q.MAX_SQL + 1))
    # a lesson with no course questions still keeps its playground
    await save(db, "playground", "SELECT 1;", lesson="sql-2-1")
    assert (await Q.my_code("sql-2-1", AUTH, db))["playground"]["sql"] == "SELECT 1;"


def test_dpdp_lines():
    assert R.TYPES["course_code"].collection == SQLCOURSE_CODE and R.TYPES["course_code"].days == 1095
    assert R.TYPES["course_code"].field == "updated_at" and SQLCOURSE_CODE in COLLECTIONS
    assert R.TYPES["course_steps"].collection == LESSON_STEPS
    assert "coding question" in R.TYPES["course_steps"].label
    legal = (ROOT / "frontend" / "src" / "pages" / "legal" / "Legal.jsx").read_text(encoding="utf-8")
    assert "SQL course’s coding questions" in legal and "last 20 submissions" in legal
    erase = (ROOT / "backend" / "app" / "me" / "erase.py").read_text(encoding="utf-8")
    trust = (ROOT / "backend" / "app" / "hire" / "vetting" / "trust.py").read_text(encoding="utf-8")
    assert "LESSON_STEPS" in erase and "LESSON_STEPS" in trust
    assert "SQLCOURSE_CODE" in erase and "courseCode" in trust and "SQLCOURSE_CODE" in trust
    assert "the SQL you are writing in each coding question" in legal


def _db_dir() -> Path | None:
    for d in (os.environ.get("SQLCOURSE_DB_DIR"), str(Q.DB_DIR)):
        if d and (Path(d) / "college.sql").is_file():
            return Path(d)
    return None


@pytest.mark.skipif(
    _db_dir() is None, reason="the CM2 sample databases are not here (app/lessons/sqlcourse_db/ or SQLCOURSE_DB_DIR)"
)
def test_every_stored_solution_runs_on_its_database():
    d = _db_dir()
    k = json.loads((ROOT / "backend" / "app" / "lessons" / "sqlcourse_keys.json").read_text(encoding="utf-8"))
    bad = []
    for qid, q in k["questions"].items():
        r = Q.run_script((d / f"{q['db']}.sql").read_text(encoding="utf-8"), q["solution"])
        if not r.ok or not r.rows or Q.grade(r, r, q["orderMatters"])["score"] != 10:
            bad.append(f"{qid}: {r.error or 'no rows'}")
    assert bad == []
