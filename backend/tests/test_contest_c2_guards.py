# ruff: noqa: E501  (long assertion lines)
"""Contest PR C2 on top of the contest core (C1), without a database (runs with `pytest --noconftest`; the same checks
run over HTTP against MongoDB in test_contest_c2_api.py in CI). Every Sprint and SQL route looks contests up through
the core (drafts, contests that aren't public and other kinds are 404), applies the kind's entry rule, needs the core's
registration while live and follows its timer lock; the core's generic problem, Run and Submit routes refuse these
kinds; nothing says whether a Sprint answer is right before the end (detail, board, leaderboard scope); the core's
finalise and board rank a Sprint with its own rule (latest answer, +4 / -1 / 0) and an SQL Challenge with solved_time;
the weekly pass makes only drafts with ids that don't clash; Admin can import 30 aptitude questions and validate
without the code sandbox; the publish gate takes only the kind's own source. Fake people and data only."""

import asyncio
from datetime import timedelta
from types import SimpleNamespace

import pytest

from app.contests import board as B
from app.contests import c2_router as CR
from app.contests import kinds as K
from app.contests import router as RT
from app.contests import rules as RU
from app.contests import service as SV
from app.contests import sprint as SP
from app.contests import sqlchallenge as SQ
from app.contests.schedule import ist_day
from app.core.db import (
    CONTEST_ENTRIES,
    CONTEST_PROBLEMS,
    CONTEST_REGISTRATIONS,
    CONTEST_SUBMISSIONS,
    CONTESTS,
    USERS,
)
from app.core.errors import ApiError
from app.social.ranking import Scope
from tests.contest_fakedb import FakeDB
from tests.test_contest_c2 import apt_problem, ist, sql_problem

SPRINT = "aptitude-2026-12-16"
SQLC = "sql-2026-12-19"
S_START = ist(2026, 12, 16, 20)
Q_START = ist(2026, 12, 19, 20)
APT = [apt_problem(_id=f"{SPRINT}:q{i + 1}", contest_id=SPRINT, order=i, statement=f"Fake question {i + 1}?",
                   answer=i % 4) for i in range(3)]  # fmt: skip
SQLP = [sql_problem(_id=f"{SQLC}:p{i + 1}", contest_id=SQLC, order=i) for i in range(2)]
REF = SQLP[0]["reference"]["sql"]


def run(coro):
    return asyncio.run(coro)


def who(uid):
    return SimpleNamespace(user=SimpleNamespace(id=uid))


@pytest.fixture
def env(monkeypatch):
    db = FakeDB()
    clock = {"t": ist(2026, 12, 8, 12)}

    async def noop(*a, **k):
        return None

    monkeypatch.setattr(CR, "now", lambda: clock["t"])
    monkeypatch.setattr(CR.rate_limit, "check", noop)
    monkeypatch.setattr(CR.rate_limit, "record", noop)
    monkeypatch.setattr(SV.rate_limit, "check", noop)
    monkeypatch.setattr(SV.rate_limit, "record", noop)
    B.forget()

    async def seed():
        for cid, kind, start, mins, probs in ((SPRINT, "aptitude", S_START, 30, APT), (SQLC, "sql", Q_START, 60, SQLP)):
            await db[CONTESTS].insert_one({"_id": cid, "kind": kind, "title": cid, "start_at": start,
                                           "end_at": start + timedelta(minutes=mins), "status": "published",
                                           "scoring": K.get(kind).scoring})  # fmt: skip
            for p in probs:
                await db[CONTEST_PROBLEMS].insert_one({**p, "validated": {"ok": True}})
        for uid, name in (("u1", "Asha Rao"), ("u2", "Bala Kumar"), ("u3", "Chitra M")):
            await db[USERS].insert_one({"_id": uid, "name": name, "role": "customer"})
            for cid in (SPRINT, SQLC):
                await db[CONTEST_REGISTRATIONS].insert_one({"_id": f"{cid}:{uid}", "contest_id": cid, "user_id": uid,
                                                            "honesty": {"tab": 0, "fullscreen": 0}})  # fmt: skip

    run(seed())
    yield db, clock
    B.forget()


def code_of(fn):
    async def go():
        try:
            await fn()
        except ApiError as e:
            return e.status, e.code
        return 200, None

    return run(go())


def every_route(db, cid_s, cid_q, uid="u1"):
    """Each C2 route as a zero-argument coroutine factory."""
    a = who(uid)
    return {
        "sprint": lambda: CR.sprint_get(cid_s, a, db),
        "answers": lambda: CR.sprint_answer(cid_s, CR.AnswerIn(pid=APT[0]["_id"], choice=1), a, db),
        "finish": lambda: CR.sprint_finish(cid_s, a, db),
        "sprint_honesty": lambda: CR.sprint_honesty(cid_s, CR.HonestyIn(kind="tab"), a, db),
        "sql": lambda: CR.sql_get(cid_q, a, db),
        "run": lambda: CR.sql_run(cid_q, SQLP[0]["_id"], CR.CodeIn(code=REF), a, db),
        "submit": lambda: CR.sql_submit(cid_q, SQLP[0]["_id"], CR.CodeIn(code=REF), a, db),
        "sql_honesty": lambda: CR.sql_honesty(cid_q, CR.HonestyIn(kind="tab"), a, db),
    }


# ---------- who may see: the core's lookup ----------


@pytest.mark.parametrize("change", [{"status": "draft"}, {"org_id": "org1"}, {"kind": "college"}, None])
def test_every_c2_route_is_404_for_drafts_non_public_and_missing_contests(env, change):
    db, clock = env
    clock["t"] = S_START + timedelta(minutes=5)

    async def alter():
        for cid in (SPRINT, SQLC):
            if change:
                await db[CONTESTS].update_one({"_id": cid}, {"$set": change})
            else:
                await db[CONTESTS].delete_one({"_id": cid})

    run(alter())
    for name, fn in every_route(db, SPRINT, SQLC).items():
        assert code_of(fn) == (404, "not_found"), name
    assert run(db[CONTEST_SUBMISSIONS].count_documents({})) == 0


def test_each_page_serves_only_its_own_kind(env):
    db, clock = env
    clock["t"] = S_START + timedelta(minutes=5)
    for name, fn in every_route(db, SQLC, SPRINT).items():  # swapped: the Sprint routes on the SQL contest, ...
        assert code_of(fn) == (404, "not_found"), name


def test_c2_lookup_is_the_cores():
    import inspect

    src = inspect.getsource(CR._contest)
    assert "SV.contest_or_404" in src and "find_one" not in src


# ---------- entry rule, registration, timer lock ----------


def test_the_kinds_entry_check_is_honoured(env, monkeypatch):
    db, clock = env
    seen = []

    def no(db_, user, contest):
        seen.append((user["_id"], contest["_id"]))
        return "Only fake testers may enter."

    monkeypatch.setitem(SP.APTITUDE.extra, "entry_check", no)
    monkeypatch.setitem(SQ.SQL.extra, "entry_check", no)
    clock["t"] = S_START - timedelta(hours=1)  # before the start the outline alone is fine
    assert code_of(every_route(db, SPRINT, SQLC)["sprint"]) == (200, None)
    for t in (S_START + timedelta(minutes=5), Q_START + timedelta(minutes=5)):
        clock["t"] = t
        for name in (
            ("sprint", "answers", "finish") if t == S_START + timedelta(minutes=5) else ("sql", "run", "submit")
        ):
            fn = every_route(db, SPRINT, SQLC)[name]
            assert code_of(fn) == (403, "not_eligible"), name
    assert seen and run(db[CONTEST_SUBMISSIONS].count_documents({})) == 0


def test_registration_is_needed_while_live(env):
    db, clock = env
    run(db[CONTEST_REGISTRATIONS].delete_many({"user_id": "u1"}))
    clock["t"] = S_START + timedelta(minutes=5)
    routes = every_route(db, SPRINT, SQLC)
    sheet = run(routes["sprint"]())
    assert sheet["questions"] == [] and sheet["registered"] is False and APT[0]["statement"] not in str(sheet)
    assert code_of(routes["answers"]) == (403, "not_registered")
    assert code_of(routes["finish"]) == (403, "not_registered")
    clock["t"] = Q_START + timedelta(minutes=5)
    page = run(routes["sql"]())
    assert page["problems"] == [] and SQLP[0]["statement"] not in str(page)
    assert code_of(routes["run"]) == (403, "not_registered")
    assert code_of(routes["submit"]) == (403, "not_registered")
    assert run(db[CONTEST_SUBMISSIONS].count_documents({})) == 0


def test_the_cores_timer_lock_no_grace(env):
    db, clock = env
    routes = every_route(db, SPRINT, SQLC)
    clock["t"] = S_START - timedelta(seconds=1)
    assert code_of(routes["answers"]) == (409, "not_started")
    assert code_of(routes["finish"]) == (409, "not_started")
    clock["t"] = S_START + timedelta(minutes=30)  # the end exactly
    assert code_of(routes["answers"]) == (409, "contest_over")
    clock["t"] = Q_START - timedelta(seconds=1)
    assert code_of(routes["run"]) == (409, "not_started")
    assert code_of(routes["submit"]) == (409, "not_started")
    clock["t"] = Q_START + timedelta(minutes=60)
    assert run(routes["submit"]())["practice"] is True  # after the end: stored as practice, never counted
    assert run(db[CONTEST_SUBMISSIONS].count_documents({"practice": False})) == 0


# ---------- the core's generic routes are no back door ----------


def test_generic_problem_run_and_submit_refuse_sprint_and_sql(env):
    db, _ = env
    for cid, probs, at in ((SPRINT, APT, S_START + timedelta(minutes=5)), (SQLC, SQLP, Q_START + timedelta(minutes=5)),
                           (SPRINT, APT, S_START + timedelta(hours=2))):  # fmt: skip
        pid = probs[0]["_id"]
        for fn in (lambda cid=cid, pid=pid, at=at: SV.problem(db, cid, pid, "u1", at),
                   lambda cid=cid, pid=pid, at=at: SV.run(db, cid, pid, "u1", "python", "print(1)", at),
                   lambda cid=cid, pid=pid, at=at: SV.submit(db, cid, pid, "u1", "python", "print(1)", "contest", at),
                   lambda cid=cid, pid=pid, at=at: SV.submit(db, cid, pid, "u1", "python", "print(1)", "practice", at)):  # fmt: skip
            assert code_of(fn) == (404, "not_found")
    assert run(db[CONTEST_SUBMISSIONS].count_documents({})) == 0
    assert RU.own_page({"kind": "aptitude"}) and RU.own_page({"kind": "sql"}) and not RU.own_page({"kind": "coding"})


def test_kinds_with_own_pages_never_use_the_generic_routes_and_reminders_link_to_their_page():
    for kind in ("aptitude", "sql", "beginner"):  # a page under the contest (C2) or a whole page (the Beginner Contest)
        assert RU.own_page({"kind": kind})
        with pytest.raises(ApiError) as e:
            SV.generic_only({"_id": f"{kind}-2026-12-19", "kind": kind})
        assert e.value.status == 404
    SV.generic_only({"_id": "coding-2026-12-13", "kind": "coding"})  # the Weekly Coding Contest uses them
    paths = {k: RU.contest_path({"_id": f"{k}-x", "kind": k}) for k in K.KINDS}
    assert paths["coding"] == "/me/practice/contests/coding-x"
    assert paths["aptitude"] == "/me/practice/contests/aptitude-x/sprint"
    assert paths["sql"] == "/me/practice/contests/sql-x/sql"
    assert paths["beginner"] == "/me/practice/contests/beginner"
    assert paths["college"] == "/me/practice/college-contests/college-x"  # its own section of pages (C4)
    assert all(p.startswith(("/me/practice/contests/", "/me/practice/college-contests/")) and "//" not in p
               for p in paths.values())  # fmt: skip


def test_no_sprint_verdict_leaks_while_live_through_detail_board_or_leaderboard(env):
    db, clock = env
    live = S_START + timedelta(minutes=5)
    clock["t"] = live
    a = who("u1")
    for p in APT:  # every answer right
        run(CR.sprint_answer(SPRINT, CR.AnswerIn(pid=p["_id"], choice=p["answer"]), a, db))
    dt = run(SV.detail(db, SPRINT, "u1", live))
    assert all(p["mine"] is None for p in dt["problems"])
    bd = run(SV.board(db, SPRINT, "u1", live))
    assert bd["rows"] == [] and bd["me"] is None and bd["hidden"] is True
    import app.contests.board as board_mod

    orig = board_mod.now
    board_mod.now = lambda: live
    try:
        assert run(B.contest_points(db, ["u1"], None, Scope("contest", SPRINT))) == {}
        assert run(B.contest_entries(db, SPRINT)) == []
    finally:
        board_mod.now = orig
    # an SQL Challenge's verdicts are the person's own and shown anyway: its board stays live
    assert not RU.hides_verdicts(run(db[CONTESTS].find_one({"_id": SQLC})), Q_START + timedelta(minutes=5))
    # at the end the Sprint's board opens
    end = S_START + timedelta(minutes=30)
    B.forget()
    bd = run(SV.board(db, SPRINT, "u1", end))
    assert bd["me"]["score"] == 12 and bd["me"]["solved"] == 3


# ---------- the core's finalise and board use C2's scoring ----------


def test_finalise_ranks_a_sprint_by_the_latest_answer_plus_four_minus_one(env):
    db, clock = env
    a, b, c = who("u1"), who("u2"), who("u3")
    q1, q2, q3 = APT

    def ans(person, q, choice, minute):
        clock["t"] = S_START + timedelta(minutes=minute)
        run(CR.sprint_answer(SPRINT, CR.AnswerIn(pid=q["_id"], choice=choice), person, db))

    wrong = lambda q: (q["answer"] + 1) % 4  # noqa: E731
    ans(a, q1, wrong(q1), 1)  # u1: wrong, then right (the latest counts), q2 right, q3 wrong: 4 + 4 - 1 = 7
    ans(a, q1, q1["answer"], 2)
    ans(a, q2, q2["answer"], 3)
    ans(a, q3, wrong(q3), 4)
    ans(b, q1, q1["answer"], 1)  # u2: right, then cleared (skipped), q2 right: 4
    ans(b, q1, None, 2)
    ans(b, q2, q2["answer"], 3)
    ans(c, q1, wrong(q1), 1)  # u3: two wrong: -2
    ans(c, q2, wrong(q2), 2)
    c_ = run(db[CONTESTS].find_one({"_id": SPRINT}))
    assert B.scoring_of(c_) == "sprint" and B.scoring_of({**c_, "scoring": None}) == "sprint"
    out = run(SV.finalise(db, c_, S_START + timedelta(minutes=50)))
    assert out["ranked"] == 3 and out["flags"] == 0
    e = {x["user_id"]: x for x in run(db[CONTEST_ENTRIES].find({"contest_id": SPRINT}).to_list())}
    assert (e["u1"]["score"], e["u1"]["solved"], e["u1"]["rank"]) == (7, 2, 1)
    assert (e["u2"]["score"], e["u2"]["solved"], e["u2"]["rank"]) == (4, 1, 2)
    assert (e["u3"]["score"], e["u3"]["rank"]) == (-2, 3)
    assert e["u1"]["time"] == 4 * 60  # the last counted change
    final = run(db[CONTESTS].find_one({"_id": SPRINT}))
    bd = run(SV.board(db, SPRINT, "u2", S_START + timedelta(minutes=50)))
    assert final["status"] == "final" and [r["score"] for r in bd["rows"]] == [7, 4, -2]


def test_finalise_ranks_an_sql_challenge_with_solved_time(env):
    db, clock = env
    p1 = SQLP[0]["_id"]

    def sub(uid, code, minute):
        clock["t"] = Q_START + timedelta(minutes=minute)
        return run(CR.sql_submit(SQLC, p1, CR.CodeIn(code=code), who(uid), db))

    assert sub("u1", "SELECT id FROM orders", 2)["verdict"] == "wrong"  # +5 minutes once solved
    assert sub("u1", "SELEC 1", 3)["verdict"] == "compile_error"  # free
    assert sub("u1", REF, 10)["verdict"] == "accepted"
    assert sub("u2", REF, 12)["verdict"] == "accepted"
    c_ = run(db[CONTESTS].find_one({"_id": SQLC}))
    assert B.scoring_of(c_) == "solved_time"
    run(SV.finalise(db, c_, Q_START + timedelta(minutes=80)))
    e = {x["user_id"]: x for x in run(db[CONTEST_ENTRIES].find({"contest_id": SQLC}).to_list())}
    assert e["u1"]["time"] == 10 * 60 + 300 and e["u2"]["time"] == 12 * 60
    assert e["u2"]["rank"] == 1 and e["u1"]["rank"] == 2 and e["u1"]["score"] == e["u2"]["score"] == 3


# ---------- the weekly pass: drafts only, ids that don't clash ----------


def test_ensure_weekly_makes_only_drafts_with_distinct_ids():
    db = FakeDB()
    at = ist(2026, 12, 10, 12)  # a Thursday
    made = run(SV.ensure_weekly(db, at))
    docs = run(db[CONTESTS].find({}).to_list())
    assert made == len(K.weekly()) == len(docs)  # exactly one draft per weekly kind (later PRs add kinds)
    want = {f"{k.key}-{ist_day(k.schedule.next_start(at)[0])}" for k in K.weekly()}
    assert {d["_id"] for d in docs} == want and len(want) == len(K.weekly())
    assert {"coding-2026-12-13", "aptitude-2026-12-16", "sql-2026-12-19"} <= want
    assert all(d["status"] == "draft" and d["auto"] for d in docs)
    by = {d["kind"]: d for d in docs}
    assert by["aptitude"]["scoring"] == "sprint" and by["sql"]["scoring"] == "solved_time"
    assert run(SV.ensure_weekly(db, at)) == 0  # idempotent
    # the SQL Challenge is fortnightly: a week later there's no new SQL draft before its next date
    run(SV.ensure_weekly(db, ist(2026, 12, 20, 12)))
    ids = sorted(d["_id"] for d in run(db[CONTESTS].find({}).to_list()))
    assert "sql-2026-12-26" not in ids and "sql-2027-01-02" in ids and "aptitude-2026-12-23" in ids
    assert len(ids) == len(set(ids)) and all(i.split("-", 1)[0] in K.KINDS for i in ids)
    assert all(ist_day(d["start_at"]) == d["_id"].split("-", 1)[1] for d in run(db[CONTESTS].find({}).to_list()))
    # a draft is never visible to students
    for d in run(db[CONTESTS].find({}).to_list()):
        with pytest.raises(ApiError):
            run(SV.contest_or_404(db, d["_id"]))


# ---------- Admin: import, validate without the sandbox, the publish gate ----------


def test_admin_limits_and_the_publish_gate_take_only_the_kinds_source(monkeypatch):
    assert RT.max_problems({"kind": "aptitude"}) == 30 and RT.max_problems({"kind": "coding"}) == RT.MAX_PROBLEMS
    qs = [apt_problem(key=f"q{i}") for i in range(30)]
    assert len(RT.read_upload({"problems": qs}, 30)) == 30
    with pytest.raises(RT.IM.ImportRefused):
        RT.read_upload({"problems": qs})  # the coding contest's limit
    c = {"_id": SPRINT, "kind": "aptitude", "start_at": S_START, "status": "draft"}
    coding = {"_id": "x", "source": "coding", "validated": {"ok": True}}
    issues = SV.publish_issues(c, [{**APT[0], "validated": {"ok": True}}, coding], ist(2026, 12, 8))
    assert issues == ["Problem B: the Aptitude Sprint takes only aptitude problems, not coding."]
    assert SV.publish_issues(c, [{**APT[0], "validated": {"ok": False}}], ist(2026, 12, 8)) == [
        "Problem A: every reference solution must pass its tests. Press Validate."
    ]

    async def no_sandbox(db_, uid):
        raise ApiError(503, "sandbox_not_ready", "no sandbox")

    async def noop(*a, **k):
        return None

    monkeypatch.setattr(SV, "judge_ctx", no_sandbox)
    monkeypatch.setattr(SV, "audit", noop)
    db = FakeDB()

    async def go():
        for cid, probs in ((SPRINT, APT), (SQLC, SQLP)):
            await db[CONTESTS].insert_one(
                {"_id": cid, "kind": cid.split("-")[0], "start_at": S_START, "status": "draft"}
            )
            for p in probs:
                await db[CONTEST_PROBLEMS].insert_one({**p, "validated": None})
            out = await SV.validate(db, {"_id": cid}, "admin1")
            assert out and all(v["ok"] for v in out.values()), out
        # a coding problem still needs the sandbox
        await db[CONTEST_PROBLEMS].insert_one({"_id": f"{SQLC}:c", "contest_id": SQLC, "source": "coding"})
        with pytest.raises(ApiError) as e:
            await SV.validate(db, {"_id": SQLC}, "admin1")
        assert e.value.code == "sandbox_not_ready"

    run(go())


def test_download_my_data_carries_the_sprint_finish(env):
    db, clock = env
    clock["t"] = S_START + timedelta(minutes=5)
    run(CR.sprint_answer(SPRINT, CR.AnswerIn(pid=APT[0]["_id"], choice=2), who("u1"), db))
    run(CR.sprint_finish(SPRINT, who("u1"), db))
    out = run(SV.export(db, "u1"))
    reg = next(r for r in out["registrations"] if r["contest"] == SPRINT)
    assert reg["finishedAt"] and any(s.get("choice") == 2 for s in out["submissions"])
