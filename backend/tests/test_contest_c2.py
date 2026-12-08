"""Contest PR C2 with no database (runs with `pytest --noconftest`): the Aptitude Sprint and SQL Challenge schedules
and their IST boundaries, Sprint scoring (+4 / -1 / 0, the latest answer counts, scores below 0, ties by time), the
Sprint verdict that never says right or wrong, SQL judged on the server (accepted, a wrong result is a penalised
submit, SQL errors and writes are free, time limit, ordered results), the publish gates, hidden-until-start for both
kinds, and the seed (original, server-side, verified). Fake people and data only."""

import asyncio
import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from app.contests import c2_router as CR
from app.contests import kinds as K
from app.contests import rules as RU
from app.contests import scoring as S
from app.contests import seed_c2 as SEED
from app.contests import sources as SR
from app.contests import sprint as SP
from app.contests import sqlchallenge as SQ
from app.contests import sqljudge as J
from app.core.time import IST

ROOT = Path(__file__).resolve().parents[2]


def ist(y, m, d, hh=0, mm=0, ss=0) -> datetime:
    return datetime(y, m, d, hh, mm, ss, tzinfo=IST).astimezone(UTC)


def run(coro):
    return asyncio.run(coro)


def keys(x):
    if isinstance(x, dict):
        return set(x) | {k for v in x.values() for k in keys(v)}
    if isinstance(x, list):
        return {k for v in x for k in keys(v)}
    return set()


# ---------- schedules (IST) ----------


def test_sprint_is_wednesday_8pm_ist_for_30_minutes():
    s = SP.WEEKLY_SPRINT
    start, end = s.at("2026-12-16")  # a Wednesday
    assert start == datetime(2026, 12, 16, 14, 30, tzinfo=UTC) and end == ist(2026, 12, 16, 20, 30)
    with pytest.raises(ValueError):
        s.at("2026-12-17")
    assert s.next_start(ist(2026, 12, 8, 10))[0] == ist(2026, 12, 9, 20)  # Tuesday: tomorrow
    assert s.next_start(ist(2026, 12, 9, 20))[0] == ist(2026, 12, 9, 20)
    assert s.next_start(ist(2026, 12, 9, 20, 0, 1))[0] == ist(2026, 12, 16, 20)
    # Wednesday 15:00 UTC is 8:30 pm IST: the Sprint has just ended
    assert s.current_or_next(datetime(2026, 12, 9, 14, 59, tzinfo=UTC))[0] == ist(2026, 12, 9, 20)
    assert s.current_or_next(datetime(2026, 12, 9, 15, 0, tzinfo=UTC))[0] == ist(2026, 12, 16, 20)
    # Tuesday 19:00 UTC is already Wednesday 00:30 IST: tonight's Sprint, not next week's
    assert s.next_start(datetime(2026, 12, 8, 19, 0, tzinfo=UTC))[0] == ist(2026, 12, 9, 20)


def test_sql_challenge_runs_on_alternate_saturdays_from_the_anchor():
    s = SQ.SQL_SLOT
    assert SQ.ANCHOR == date(2026, 12, 19) and SQ.ANCHOR.weekday() == 5
    start, end = s.at("2026-12-19")
    assert start == ist(2026, 12, 19, 20) and end - start == timedelta(minutes=60)
    with pytest.raises(ValueError):
        s.at("2026-12-26")  # the off week
    with pytest.raises(ValueError):
        s.at("2026-12-20")  # not a Saturday
    assert s.next_start(ist(2026, 12, 8))[0] == ist(2026, 12, 19, 20)  # 12 Dec is an off week
    assert s.next_start(ist(2026, 12, 19, 20, 0, 1))[0] == ist(2027, 1, 2, 20)  # skips 26 Dec
    assert s.next_start(ist(2026, 12, 26, 20))[0] == ist(2027, 1, 2, 20)
    assert s.current_or_next(ist(2026, 12, 19, 20, 59))[0] == ist(2026, 12, 19, 20)  # running
    assert s.current_or_next(ist(2026, 12, 19, 21))[0] == ist(2027, 1, 2, 20)  # ended exactly now
    # before the anchor the same rhythm: 5 Dec on, 12 Dec off
    assert s.on(date(2026, 12, 5)) and not s.on(date(2026, 12, 12))
    # 26 occurrences a year, never two weeks in a row
    days, t = [], ist(2027, 1, 1)
    for _ in range(26):
        st, _e = s.next_start(t)
        days.append(st)
        t = st + timedelta(seconds=1)
    assert all(b - a == timedelta(days=14) for a, b in zip(days, days[1:], strict=False))
    # Friday 19:00 UTC is Saturday 00:30 IST: that Saturday's challenge (8 pm IST = 14:30 UTC)
    assert s.next_start(datetime(2027, 1, 1, 19, 0, tzinfo=UTC))[0] == datetime(2027, 1, 2, 14, 30, tzinfo=UTC)


def test_the_kinds_use_the_core_extension_points():
    a, q = K.get("aptitude"), K.get("sql")
    assert (a.source, a.scoring, a.schedule, a.minutes, a.problems) == ("aptitude", "sprint", SP.WEEKLY_SPRINT, 30, 30)
    assert (q.source, q.scoring, q.schedule, q.minutes, q.problems) == ("sql", "solved_time", SQ.SQL_SLOT, 60, 4)
    assert a in K.weekly() and q in K.weekly() and K.CODING in K.weekly()
    assert a.title_for("2026-12-16") == "Aptitude Sprint, 16 Dec 2026"
    assert q.title_for("2026-12-19") == "SQL Challenge, 19 Dec 2026"
    assert S.SCORING["sprint"] is SP.sprint_score and S.SCORING["solved_time"] is S.solved_time
    assert SR.get("aptitude") is SP.SOURCE and SR.get("sql") is SQ.SOURCE and SR.get("coding")


# ---------- Sprint scoring ----------

START = ist(2026, 12, 16, 20)
POINTS = {f"q{i}": 4 for i in range(1, 6)}


def sub(uid, pid, verdict, sec, **kw):
    return {"user_id": uid, "pid": pid, "verdict": verdict, "at": START + timedelta(seconds=sec), **kw}


def test_sprint_plus_four_minus_one_zero_and_the_latest_answer_counts():
    subs = [
        sub("u1", "q1", "accepted", 30),
        sub("u1", "q2", "wrong", 60),
        sub("u1", "q3", "wrong", 90),
        sub("u1", "q3", "accepted", 120),  # changed to the right answer: counts as right, no penalty
        sub("u1", "q4", "accepted", 150),
        sub("u1", "q4", "skipped", 200),  # cleared: 0
        sub("u1", "zz", "accepted", 210),  # not a question of this contest
    ]
    r = SP.sprint_score(subs, START, POINTS)
    assert r.score == 4 - 1 + 4 + 0 and r.solved == 2 and r.submits == 6
    assert r.time == 200  # the last counted change (the unknown question doesn't move it)
    assert r.problems["q2"] == {"solved": False, "wrong": 1, "at": 60} and r.problems["q4"]["at"] is None
    assert SP.summary(r, 5) == {"score": 7, "right": 2, "wrong": 1, "skipped": 2, "time": 200, "max": 20}


def test_sprint_score_can_go_below_zero_and_skips_cost_nothing():
    subs = [sub("u2", f"q{i}", "wrong", 10 * i) for i in range(1, 4)] + [sub("u2", "q4", "skipped", 50)]
    r = SP.sprint_score(subs, START, POINTS)
    assert r.score == -3 and r.solved == 0
    assert SP.sprint_score([sub("u3", "q1", "skipped", 5)], START, POINTS).score == 0


def test_sprint_ties_by_time_and_full_ties_share_a_rank():
    subs = [
        sub("fast", "q1", "accepted", 100), sub("fast", "q2", "wrong", 200),
        sub("slow", "q2", "wrong", 100), sub("slow", "q1", "accepted", 400),
        sub("twin", "q1", "accepted", 50), sub("twin", "q2", "wrong", 200),
        sub("top", "q1", "accepted", 900), sub("top", "q2", "accepted", 1000),
        sub("neg", "q1", "wrong", 10),
        sub("prac", "q1", "accepted", 5, practice=True),  # practice never counts
    ]  # fmt: skip
    rs = S.results(subs, START, POINTS, rule="sprint")
    assert {r.uid for r in rs} == {"fast", "slow", "twin", "top", "neg"}
    ppl = {u: S.Person(u, n) for u, n in (("fast", "Asha"), ("twin", "Bala"), ("slow", "Chitra"), ("top", "Dev"),
                                          ("neg", "Esha"))}  # fmt: skip
    ranked = S.rank(rs, ppl)
    assert [(x["rank"], x["result"].uid, x["result"].score, x["result"].time) for x in ranked] == [
        (1, "top", 8, 1000),
        (2, "fast", 3, 200),
        (2, "twin", 3, 200),  # same score and time: shared rank
        (4, "slow", 3, 400),  # same score, more time
        (5, "neg", -1, 10),
    ]
    assert S.activity_points(5, 5, -1) == S.PART  # taking part only: no bonus without a positive score


def test_sprint_verdict_never_says_right_or_wrong():
    p = {"_id": "q1", "answer": 2}
    right = run(SP.SOURCE.judge(p, {"choice": 2}))
    wrong = run(SP.SOURCE.judge(p, {"choice": 1}))
    blank = run(SP.SOURCE.judge(p, {"choice": None}))
    assert (right.verdict, wrong.verdict, blank.verdict) == ("accepted", "wrong", "skipped")
    assert right.out() == wrong.out() == blank.out() and right.out()["verdict"] == "saved"
    assert wrong.penalised and not blank.penalised and not right.penalised
    assert run(SP.SOURCE.judge(p, {"choice": 7})).verdict == "skipped"  # out of range is no answer
    assert run(SP.SOURCE.judge(p, {"choice": True})).verdict == "skipped"


# ---------- SQL judging (on the server) ----------


def sql_problem(**kw):
    p = {
        "_id": "p1", "source": "sql", "title": "Big orders", "statement": "Orders over 100.", "level": "easy",
        "points": 3, "schema": "CREATE TABLE orders (id INTEGER, amount INTEGER);",
        "samples": [{"name": "Sample rows", "setup": "INSERT INTO orders VALUES (1, 50), (2, 150), (3, 300);"}],
        "hidden": [
            {"name": "h1", "setup": "INSERT INTO orders VALUES (1, 100), (2, 101);"},
            {"name": "h2", "setup": "INSERT INTO orders VALUES (5, 999), (6, 1000), (7, 2);"},
        ],
        "reference": {"sql": "SELECT id FROM orders WHERE amount > 100;"},
        "explanation": "WHERE amount > 100.",
    }  # fmt: skip
    p.update(kw)
    return p


def test_sql_accepted_and_hidden_rows_never_come_back():
    p = sql_problem()
    v = run(SQ.SOURCE.judge(p, {"code": "select id from orders where amount > 100"}))
    assert (v.verdict, v.passed, v.total) == ("accepted", 3, 3) and v.accepted
    assert len(v.samples) == 1 and v.samples[0]["got"]["rows"] == [[2], [3]]  # only the sample's rows
    assert "h1" not in json.dumps(v.out()) and "999" not in json.dumps(v.out())
    run_only = run(SQ.SOURCE.judge(p, {"code": "SELECT id FROM orders WHERE amount > 100"}, samples_only=True))
    assert run_only.total == 1 and run_only.samples[0]["expected"]["rows"] == [[2], [3]]


def test_sql_wrong_result_is_a_penalised_submit():
    p = sql_problem()
    v = run(SQ.SOURCE.judge(p, {"code": "SELECT id FROM orders WHERE amount >= 100"}))  # off by one on h1
    assert v.verdict == "wrong" and v.penalised and v.passed == 2 and v.total == 3
    # scored like coding: the wrong submit adds 5 minutes once the problem is solved
    subs = [
        {"user_id": "u", "pid": "p1", "verdict": v.verdict, "at": START + timedelta(minutes=10)},
        {"user_id": "u", "pid": "p1", "verdict": "compile_error", "at": START + timedelta(minutes=11)},
        {"user_id": "u", "pid": "p1", "verdict": "accepted", "at": START + timedelta(minutes=20)},
    ]
    r = S.SCORING[K.get("sql").scoring](subs, START, {"p1": 3})
    assert r.score == 3 and r.time == 20 * 60 + S.PENALTY  # the SQL error was free


def test_sql_errors_writes_and_tricks_are_free_and_harmless():
    p = sql_problem()
    for code in ("SELEC id FROM orders", "SELECT nope FROM orders", "DELETE FROM orders", "DROP TABLE orders",
                 "PRAGMA table_info(orders)", "ATTACH DATABASE ':memory:' AS x", "SELECT 1; SELECT 2",
                 "WITH RECURSIVE r(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM r) SELECT x FROM r",
                 "SELECT load_extension('x')", "", "   ;  "):  # fmt: skip
        v = run(SQ.SOURCE.judge(p, {"code": code}))
        assert v.verdict == "compile_error" and not v.penalised and v.passed == 0, code
    assert run(SQ.SOURCE.judge(p, {"code": "SELECT id FROM orders", "language": "python"})).verdict == "compile_error"
    # the data is unchanged after a write was tried
    assert run(SQ.SOURCE.judge(p, {"code": "SELECT id FROM orders WHERE amount > 100"})).accepted


def test_sql_time_limit_and_row_cap():
    slow = "SELECT count(*) FROM orders a, orders b, orders c, orders d, orders e, orders f, orders g, orders h"
    big = "INSERT INTO orders VALUES " + ", ".join(f"({i}, {i})" for i in range(40)) + ";"
    o = J.run("CREATE TABLE orders (id INTEGER, amount INTEGER);", big, slow, wall_s=0.05)
    assert o.status == "time_limit"
    many = J.run("CREATE TABLE orders (id INTEGER, amount INTEGER);", big, "SELECT a.id FROM orders a, orders b")
    assert many.status == "too_many_rows"  # 1600 rows > MAX_ROWS


def test_sql_order_counts_only_when_asked():
    p = sql_problem(reference={"sql": "SELECT id FROM orders WHERE amount > 100 ORDER BY id DESC"}, ordered=True)
    asc = "SELECT id FROM orders WHERE amount > 100 ORDER BY id"
    assert run(SQ.SOURCE.judge(p, {"code": asc})).verdict == "wrong"
    assert run(SQ.SOURCE.judge(sql_problem(), {"code": asc})).accepted
    # numbers compare by value (1e-6), NULLs match NULLs, column names don't matter
    assert J.same_cell(1, "1.0000000") and J.same_cell(None, None) and not J.same_cell(None, 0)
    assert J.same_result(J.Outcome("ok", ["a"], [[1.0]]), J.Outcome("ok", ["b"], [[1]]))


# ---------- publish gates ----------


def test_sql_publish_gate():
    assert run(SQ.SOURCE.validate(sql_problem()))["ok"]
    bad = run(SQ.SOURCE.validate(sql_problem(reference={"sql": "SELECT nope FROM orders"})))
    assert not bad["ok"] and any("fails" in i for i in bad["issues"])
    empty = run(SQ.SOURCE.validate(sql_problem(reference={"sql": "SELECT id FROM orders WHERE amount > 5000"})))
    assert not empty["ok"] and any("no rows" in i for i in empty["issues"])
    same = sql_problem(reference={"sql": "SELECT 1 AS one FROM orders LIMIT 1"})
    assert any("same result" in i for i in run(SQ.SOURCE.validate(same))["issues"])
    stored = sql_problem()
    stored["hidden"][0] = {**stored["hidden"][0], "expected": [[1]]}
    assert any("stored" in i for i in run(SQ.SOURCE.validate(stored))["issues"])
    assert "Add 2 to 12 hidden datasets." in SQ.SOURCE.check(sql_problem(hidden=[]))
    assert not run(SQ.SOURCE.validate(sql_problem(explanation="")))["ok"]


def apt_problem(**kw):
    p = {"_id": "q1", "source": "aptitude", "statement": "2 + 2 = ?", "options": ["3", "4", "5", "22"],
         "answer": 1, "topic": "series", "level": "easy", "points": 4, "explanation": "Add them."}  # fmt: skip
    p.update(kw)
    return p


def test_aptitude_publish_gate():
    assert run(SP.SOURCE.validate(apt_problem()))["ok"]
    bads = [{"answer": 4}, {"answer": None}, {"answer": True}, {"options": ["3", "4", "5"]}, {"statement": ""},
            {"options": ["3", "4", "4", "5"]}, {"explanation": ""}, {"level": "easiest"}]  # fmt: skip
    for bad in bads:
        assert not run(SP.SOURCE.validate(apt_problem(**bad)))["ok"], bad


# ---------- hidden until start ----------

SPRINT = {"_id": "aptitude-2026-12-16", "kind": "aptitude", "status": "published", "start_at": START,
          "end_at": START + timedelta(minutes=30)}  # fmt: skip
SQLC = {"_id": "sql-2026-12-19", "kind": "sql", "status": "published", "start_at": ist(2026, 12, 19, 20),
        "end_at": ist(2026, 12, 19, 21)}  # fmt: skip
REG = {"_id": "x:u1", "honesty": {"tab": 2}}


def test_sprint_sheet_is_hidden_until_start_and_answers_until_the_end():
    probs = [apt_problem(_id=f"q{i}", order=i) for i in range(3)]
    before = CR.sprint_sheet(SPRINT, probs, [], REG, START - timedelta(seconds=1))
    assert before["questions"] == [] and before["items"] == [] and before["count"] == 3
    assert not keys(before) & {"text", "statement", "options", "answer", "explanation", "solution"}
    assert json.dumps(before, default=str).count("2 + 2") == 0
    live = CR.sprint_sheet(SPRINT, probs, [sub("u1", "q1", "wrong", 5, choice=0)], REG, START + timedelta(minutes=1))
    assert len(live["questions"]) == 3 and live["questions"][0]["text"] == "2 + 2 = ?"
    assert not keys([live["questions"], live["items"]]) & {"answer", "explanation", "solution", "right", "verdict"}
    assert "result" not in live
    assert live["items"][1] == {"qid": "q1", "choice": 0} and live["remainingMs"] == 29 * 60 * 1000
    assert live["honesty"] == {"tab": 2, "fullscreen": 0}
    stranger = CR.sprint_sheet(SPRINT, probs, [], None, START + timedelta(minutes=1))
    assert stranger["questions"] == [] and not stranger["registered"]
    after = CR.sprint_sheet(SPRINT, probs, [sub("u1", "q1", "accepted", 5, choice=1)], REG, START + timedelta(hours=1))
    assert after["questions"][1]["answer"] == 1 and after["items"][1]["right"] is True
    assert after["result"]["score"] == 4 and after["result"]["skipped"] == 2


def test_sql_page_is_hidden_until_start_and_solutions_until_the_end():
    probs = [sql_problem(_id=f"p{i}", order=i) for i in range(2)]
    before = CR.sql_page(SQLC, probs, [], REG, ist(2026, 12, 19, 19, 59))
    assert before["problems"] == [] and [o["letter"] for o in before["outline"]] == ["A", "B"]
    hidden = (RU.LIVE_KEYS - {"title"}) | RU.ENDED_KEYS | RU.NEVER_KEYS | {"tables", "schema"}
    assert not keys(before) & hidden and "Orders over 100" not in json.dumps(before, default=str)
    live = CR.sql_page(SQLC, probs, [], REG, ist(2026, 12, 19, 20, 30))
    text = json.dumps(live, default=str)
    assert live["problems"][0]["statement"] == "Orders over 100." and live["problems"][0]["tables"][0]["rows"]
    assert not keys(live) & (RU.ENDED_KEYS | RU.NEVER_KEYS | {"schema", "setup"})
    assert "999" not in text and "amount > 100" not in text  # hidden rows and the reference stay on the server
    assert CR.sql_page(SQLC, probs, [], None, ist(2026, 12, 19, 20, 30))["problems"] == []
    after = CR.sql_page(SQLC, probs, [], None, ist(2026, 12, 19, 21))
    assert after["problems"][0]["solutions"]["sql"].startswith("SELECT id") and after["problems"][0]["explanation"]
    assert "999" not in json.dumps(after, default=str)  # hidden datasets never leave the server


def test_sql_status_counts_wrong_submits_before_the_accept():
    subs = [
        {"pid": "p0", "verdict": "wrong", "at": START, "passed": 1, "total": 3},
        {"pid": "p0", "verdict": "compile_error", "at": START + timedelta(seconds=1)},
        {"pid": "p0", "verdict": "accepted", "at": START + timedelta(seconds=2), "passed": 3, "total": 3},
        {"pid": "p0", "verdict": "wrong", "at": START + timedelta(seconds=3), "passed": 0, "total": 3},
        {"pid": "p1", "verdict": "accepted", "at": START, "practice": True},
    ]
    st = CR.sql_status(subs, [{"_id": "p0"}, {"_id": "p1"}])
    assert st == {"p0": {"solved": True, "wrong": 1, "last": "wrong", "passed": 0, "total": 3}}


# ---------- seed ----------


def test_seed_is_original_server_side_and_passes_the_gates():
    at = ist(2026, 12, 8, 12)
    c, qs = SEED.docs("aptitude", at)
    assert c["_id"] == "aptitude-2026-12-16" and c["start_at"] == START and len(qs) == 30 and c["scoring"] == "sprint"
    assert all(q["points"] == 4 and q["source"] == "aptitude" for q in qs)
    assert len({q["statement"] for q in qs}) == 30
    s, ps = SEED.docs("sql", at)
    assert s["_id"] == "sql-2026-12-19" and [p["points"] for p in ps] == [3, 4, 5, 7]
    assert [p["level"] for p in ps] == ["easy", "medium", "medium", "hard"]
    assert run(SEED.gate(qs)) == [] and run(SEED.gate(ps)) == []
    for p in ps:  # the reference passes; a common mistake doesn't
        assert run(SQ.SOURCE.judge(p, {"code": p["reference"]["sql"]})).accepted
    wrong = {
        0: "SELECT name, cgpa FROM students WHERE city = 'Pune' AND cgpa > 8.0 ORDER BY cgpa DESC, name",
        1: "SELECT customer, SUM(amount) AS total FROM orders GROUP BY customer HAVING COUNT(DISTINCT amount) >= 2",
        2: "SELECT d.name, COUNT(*) FROM departments d JOIN employees e ON e.dept_id = d.id GROUP BY d.id",
        3: "SELECT subject, student, MAX(marks) FROM scores GROUP BY subject ORDER BY subject, student",
    }
    for i, code in wrong.items():
        assert run(SQ.SOURCE.judge(ps[i], {"code": code})).verdict == "wrong", i
    # never taken from the practice banks, and kept out of frontend/src
    seed_dir = SEED.HERE.resolve()
    assert "frontend" not in seed_dir.parts and seed_dir.parts[-3:] == ("app", "contests", "seed")
    bank = ROOT / "frontend" / "src" / "content"
    if bank.is_dir():
        texts = set()
        for f in (bank / "aptitude" / "questions").glob("*.json"):
            for line in f.read_text(encoding="utf-8").splitlines():
                line = line.strip().rstrip(",")
                if line.startswith("{"):
                    x = json.loads(line)
                    texts.add((x.get("text", "").strip(), x.get("code", "")))
        assert not {(q["statement"].strip(), q.get("code", "")) for q in qs} & texts
        sql_titles = set()
        for f in (bank / "sql" / "problems").glob("*.json"):
            sql_titles |= {x.get("title") for x in json.loads(f.read_text(encoding="utf-8"))}
        assert not {p["title"] for p in ps} & sql_titles


def test_seed_moves_to_the_next_slot_when_its_day_has_gone():
    c, _ = SEED.docs("aptitude", ist(2026, 12, 16, 20, 30))  # the planned Sprint just ended
    assert c["_id"] == "aptitude-2026-12-23"
    s, _ = SEED.docs("sql", ist(2026, 12, 20))
    assert s["_id"] == "sql-2027-01-02"


class _Coll:
    def __init__(self):
        self.docs = {}

    async def find_one(self, q, *_a, **_k):
        return self.docs.get(q["_id"])

    async def update_one(self, q, u, upsert=False):
        class R:
            upserted_id = None

        r = R()
        if q["_id"] not in self.docs and upsert:
            self.docs[q["_id"]] = dict(u["$setOnInsert"])
            r.upserted_id = q["_id"]
        return r


class _Db(dict):
    def __missing__(self, k):
        self[k] = _Coll()
        return self[k]


def test_seed_ensure_adds_each_contest_once_and_published():
    db = _Db()
    at = ist(2026, 12, 8, 12)
    assert run(SEED.ensure(db, at)) == ["aptitude-2026-12-16", "sql-2026-12-19"]
    assert run(SEED.ensure(db, at)) == []
    contests = db["contests"].docs
    assert {c["status"] for c in contests.values()} == {"published"}
    assert len(db["contest_problems"].docs) == 34
    assert all(p["validated"] for p in db["contest_problems"].docs.values())
