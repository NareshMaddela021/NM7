"""Contests with no database (runs with `pytest --noconftest`): the weekly schedule and its IST boundaries, the phases
and the server-held timer lock, hidden-until-start problem views, scoring with penalties (only on problems solved
later, compile errors free), ties sharing a rank, activity points for taking part / top 3 / top 10%, board rows with
only the allowed fields, Show as Anonymous, blocks left out after ranking, and the contest Scope / Source in the
leaderboard registries. Fake people and data only."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from app.contests import board as B
from app.contests import kinds as K
from app.contests import rules as RU
from app.contests import scoring as S
from app.contests import sources as SR
from app.contests.schedule import WEEKLY_CODING, Weekly, ist_day, ist_text
from app.core.errors import ApiError
from app.core.time import IST
from app.social import leaderboards as LB


def ist(y, m, d, hh=0, mm=0, ss=0) -> datetime:
    return datetime(y, m, d, hh, mm, ss, tzinfo=IST).astimezone(UTC)


# ---------- schedule (IST) ----------


def test_weekly_slot_is_sunday_8pm_ist_for_90_minutes():
    start, end = WEEKLY_CODING.at("2026-12-13")  # a Sunday
    assert start == datetime(2026, 12, 13, 14, 30, tzinfo=UTC)
    assert end - start == timedelta(minutes=90) and end == ist(2026, 12, 13, 21, 30)
    with pytest.raises(ValueError):
        WEEKLY_CODING.at("2026-12-14")  # a Monday
    assert ist_text(start) == "Sun 13 Dec, 8:00 pm IST"


def test_next_start_and_the_ist_boundaries():
    s = WEEKLY_CODING
    # Tuesday: this coming Sunday
    assert s.next_start(ist(2026, 12, 8, 10))[0] == ist(2026, 12, 13, 20)
    # Sunday 7:59:59 pm IST: still today's; exactly 8 pm: today's (at or after)
    assert s.next_start(ist(2026, 12, 13, 19, 59, 59))[0] == ist(2026, 12, 13, 20)
    assert s.next_start(ist(2026, 12, 13, 20))[0] == ist(2026, 12, 13, 20)
    # one second after the start: next week
    assert s.next_start(ist(2026, 12, 13, 20, 0, 1))[0] == ist(2026, 12, 20, 20)
    # Sunday 23:30 UTC is already Monday 5 am IST: next Sunday, not "today" by the UTC day
    assert s.next_start(datetime(2026, 12, 13, 23, 30, tzinfo=UTC))[0] == ist(2026, 12, 20, 20)
    # Saturday 20:00 UTC is Sunday 1:30 am IST: that Sunday evening
    assert s.next_start(datetime(2026, 12, 12, 20, 0, tzinfo=UTC))[0] == ist(2026, 12, 13, 20)
    assert ist_day(datetime(2026, 12, 13, 18, 29, tzinfo=UTC)) == "2026-12-13"
    assert ist_day(datetime(2026, 12, 13, 18, 30, tzinfo=UTC)) == "2026-12-14"
    # naive datetimes are UTC (as Mongo returns them)
    assert s.next_start(datetime(2026, 12, 13, 14, 30))[0] == ist(2026, 12, 13, 20)


def test_current_or_next():
    s = WEEKLY_CODING
    assert s.current_or_next(ist(2026, 12, 13, 21))[0] == ist(2026, 12, 13, 20)  # running
    assert s.current_or_next(ist(2026, 12, 13, 21, 29, 59))[0] == ist(2026, 12, 13, 20)
    assert s.current_or_next(ist(2026, 12, 13, 21, 30))[0] == ist(2026, 12, 20, 20)  # ended exactly now
    assert s.current_or_next(ist(2026, 12, 10))[0] == ist(2026, 12, 13, 20)
    other = Weekly(weekday=2, hour=0, minute=15, minutes=30)  # Wednesday 00:15 IST = Tuesday 18:45 UTC
    assert other.next_start(datetime(2026, 12, 8, 18, 0, tzinfo=UTC))[0] == datetime(2026, 12, 8, 18, 45, tzinfo=UTC)


def test_kinds_registry_is_ready_for_later_kinds():
    k = K.get("coding")
    assert k.source == "coding" and k.scoring == "solved_time" and k.schedule == WEEKLY_CODING
    assert k.title_for("2026-12-13") == "Weekly Coding Contest, 13 Dec 2026"
    assert set(K.RESERVED) == {"aptitude", "sql", "college", "beginner"}
    for key in K.RESERVED:  # a later PR may register a reserved kind; then only under its own key
        if key in K.KINDS:
            assert K.KINDS[key].key == key
    assert K.CODING in K.weekly()
    assert all(K.KINDS[k].key == k for k in set(K.RESERVED) & set(K.KINDS))  # later PRs register their own kinds
    with pytest.raises(KeyError):
        K.get("not-a-kind")
    with pytest.raises(ValueError):
        K.register(K.Kind(key="x", label="X", source="coding", scoring="solved_time", audience="nobody"))
    assert "x" not in K.KINDS


# ---------- phases and the timer ----------


START = ist(2026, 12, 13, 20)
END = START + timedelta(minutes=90)


def contest(**kw):
    return {"_id": "coding-2026-12-13", "kind": "coding", "status": "published", "start_at": START, "end_at": END, **kw}


def test_phases_by_the_server_clock():
    c = contest()
    assert RU.phase(c, START - timedelta(seconds=1)) == "upcoming"
    assert RU.phase(c, START) == "live"
    assert RU.phase(c, END - timedelta(microseconds=1)) == "live"
    assert RU.phase(c, END) == "ended"
    assert RU.phase(contest(status="draft"), START) == "draft"
    assert RU.phase(contest(status="final"), START) == "final"
    assert RU.can_register(c, START - timedelta(seconds=1)) and not RU.can_register(c, START)
    assert not RU.due_final(c, END + timedelta(minutes=14, seconds=59)) and RU.due_final(c, END + RU.FINAL_AFTER)
    assert RU.seconds_left(c, END - timedelta(seconds=30)) == 30 and RU.seconds_left(c, END + timedelta(hours=1)) == 0
    assert RU.seconds_to_start(c, START - timedelta(minutes=2)) == 120


def test_timer_lock_refuses_late_and_early_submits():
    c = contest()
    RU.require_live(c, START + timedelta(minutes=1))
    for at, code in ((START - timedelta(seconds=1), "not_started"), (END, "contest_over"),
                     (END + timedelta(milliseconds=1), "contest_over")):  # fmt: skip
        with pytest.raises(ApiError) as e:
            RU.require_live(c, at)
        assert e.value.status == 409 and e.value.code == code
    with pytest.raises(ApiError) as e:
        RU.require_live(contest(status="final"), START + timedelta(minutes=1))
    assert e.value.status == 409
    with pytest.raises(ApiError) as e:
        RU.require_live(contest(status="draft"), START + timedelta(minutes=1))
    assert e.value.status == 404


# ---------- hidden until start ----------


def problem(**kw):
    return {
        "_id": "coding-2026-12-13:a", "contest_id": "coding-2026-12-13", "order": 0, "source": "coding",
        "title": "Secret title", "level": "easy", "points": 3, "statement": "Secret statement",
        "samples": [{"stdin": "1\n", "expected": "1\n"}],
        "hidden": [{"stdin": "SECRET-IN", "expected": "SECRET-OUT"}] * 3,
        "reference": {"python": "print('SECRET-SOLUTION')"}, "explanation": "SECRET-EXPLANATION", **kw,
    }  # fmt: skip


def _flat(x) -> str:
    return repr(x)


def test_problem_hidden_until_start_solutions_at_the_end():
    c, p = contest(), problem()
    assert RU.problem_view(p, c, START - timedelta(seconds=1)) is None
    assert RU.problem_view(p, contest(status="draft"), START + timedelta(minutes=5)) is None
    out = RU.outline([p])
    assert out == [{"id": p["_id"], "letter": "A", "level": "easy", "points": 3}]
    assert not ({k for row in out for k in row} & (RU.LIVE_KEYS | RU.ENDED_KEYS | RU.NEVER_KEYS))
    assert "Secret" not in _flat(out)

    live = RU.problem_view(p, c, START)
    assert live["title"] == "Secret title" and live["statement"] == "Secret statement" and live["hiddenCount"] == 3
    assert not set(live) & (RU.ENDED_KEYS | RU.NEVER_KEYS)
    assert "SECRET-IN" not in _flat(live) and "SECRET-SOLUTION" not in _flat(live) and "SECRET-EXPL" not in _flat(live)

    ended = RU.problem_view(p, c, END)
    assert ended["solutions"] == {"python": "print('SECRET-SOLUTION')"} and ended["explanation"] == "SECRET-EXPLANATION"
    assert "SECRET-IN" not in _flat(ended) and "SECRET-OUT" not in _flat(ended)  # hidden tests: never
    assert RU.problem_view(p, contest(status="final"), START)["solutions"]


# ---------- the coding source ----------


class FakeSandbox:
    """Runs nothing: the answer for each case comes from a dict keyed by the code."""

    key, label, test = "fake", "fake", True

    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def keys(self):
        return {}

    def ready(self):
        return True

    async def health(self):
        return None

    async def run(self, source, language, cases, limits):
        from app.trust.code.providers import CaseResult

        self.calls.append((language, len(cases)))
        how = self.answers.get(source, "right")
        if how == "ce":
            return [CaseResult("compile_error", "", "error: x") for _ in cases]
        if how == "wrong_hidden":
            return [CaseResult("ran", c.expected if i == 0 else "nope") for i, c in enumerate(cases)]
        return [CaseResult("ran", c.expected + "  \n") for c in cases]


def test_coding_judge_samples_only_and_hidden():
    src = SR.get("coding")
    p = problem()
    sb = FakeSandbox({"bad": "wrong_hidden", "broken": "ce"})
    ctx = SR.Judge(sb)
    v = asyncio.run(src.judge(p, {"language": "python", "code": "ok"}, ctx))
    assert v.accepted and (v.passed, v.total) == (4, 4) and not v.penalised
    v = asyncio.run(src.judge(p, {"language": "python", "code": "bad"}, ctx))
    assert v.verdict == "wrong" and (v.passed, v.total) == (1, 4) and v.penalised
    assert len(v.samples) == 1 and "SECRET-OUT" not in _flat(v.out())  # only the visible sample's output
    v = asyncio.run(src.judge(p, {"language": "python", "code": "bad"}, ctx, samples_only=True))
    assert v.accepted and v.total == 1
    v = asyncio.run(src.judge(p, {"language": "cpp", "code": "broken"}, ctx))
    assert v.verdict == "compile_error" and not v.penalised
    v = asyncio.run(src.judge(p, {"language": "ruby", "code": "x"}, ctx))
    assert v.verdict == "compile_error" and sb.calls[-1][0] == "cpp"  # not sent to the sandbox


def test_coding_check_and_publish_gate():
    src = SR.get("coding")
    assert src.check(problem()) == []
    bad = problem(level="hardest", points=0, hidden=[], reference={"ruby": "x"}, explanation="")
    assert len(src.check(bad)) == 6
    good = asyncio.run(src.validate(problem(), SR.Judge(FakeSandbox({}))))
    assert good["ok"] and good["languages"]["python"]["verdict"] == "accepted"
    two = problem(reference={"python": "ok", "javascript": "bad"})
    res = asyncio.run(src.validate(two, SR.Judge(FakeSandbox({"bad": "wrong_hidden"}))))
    assert not res["ok"] and res["languages"]["javascript"]["verdict"] == "wrong"


# ---------- scoring ----------

PTS = {"a": 3, "b": 4, "c": 5, "d": 7}


def sub(uid, pid, verdict, minutes, practice=False):
    return {
        "user_id": uid,
        "pid": pid,
        "verdict": verdict,
        "at": START + timedelta(minutes=minutes),
        "practice": practice,
    }


def test_points_no_partial_credit_and_penalties_only_on_solved():
    subs = [
        sub("u1", "a", "wrong", 5),
        sub("u1", "a", "compile_error", 6),  # free
        sub("u1", "a", "accepted", 10),
        sub("u1", "a", "wrong", 11),  # after the accept: ignored
        sub("u1", "b", "runtime_error", 20),
        sub("u1", "b", "time_limit", 21),
        sub("u1", "b", "accepted", 30),
        sub("u1", "d", "wrong", 40),  # never solved: no penalty, no points
        sub("u1", "d", "wrong", 41),
    ]
    r = S.solved_time(subs, START, PTS)
    assert (r.score, r.solved) == (7, 2)
    assert r.time == (10 * 60 + 300) + (30 * 60 + 2 * 300)
    assert r.problems["d"] == {"solved": False, "wrong": 2, "at": None}
    assert r.problems["a"] == {"solved": True, "wrong": 1, "at": 600}
    assert S.solved_time([sub("u1", "zz", "accepted", 1)], START, PTS).submits == 0  # not a contest problem


def test_results_skip_practice_submits():
    subs = [sub("u1", "a", "accepted", 3), sub("u2", "a", "accepted", 200, practice=True)]
    rs = S.results(subs, START, PTS)
    assert [r.uid for r in rs] == ["u1"]


def test_ties_by_time_and_full_ties_share_a_rank():
    subs = [
        sub("u1", "a", "accepted", 10), sub("u1", "b", "accepted", 20),  # 7 pts, 30 min
        sub("u2", "a", "accepted", 5), sub("u2", "b", "accepted", 20),  # 7 pts, 25 min: ahead
        sub("u3", "a", "accepted", 10), sub("u3", "b", "accepted", 20),  # same as u1: shares the rank
        sub("u4", "c", "wrong", 1), sub("u4", "c", "accepted", 9),  # 5 pts
        sub("u5", "a", "wrong", 1),  # took part, 0 points
    ]  # fmt: skip
    rs = S.results(subs, START, PTS)
    ppl = {u: S.Person(u, n) for u, n in (("u1", "Bala"), ("u2", "Asha"), ("u3", "Arun"), ("u4", "Dev"), ("u5", "Eli"))}
    ranked = S.rank(rs, ppl)
    assert [(r["rank"], r["result"].uid) for r in ranked] == [(1, "u2"), (2, "u3"), (2, "u1"), (4, "u4"), (5, "u5")]
    # disqualified people leave the ranks before ranking
    ranked = S.rank(rs, ppl, leave_out={"u2"})
    assert [(r["rank"], r["result"].uid) for r in ranked][:2] == [(1, "u3"), (1, "u1")]


def test_activity_points_top3_top10_and_the_cap():
    assert S.activity_points(None, 50, 10) == 0
    assert S.activity_points(1, 50, 10) == 20 + 50 + 10
    assert S.activity_points(2, 50, 10) == 20 + 30 + 10
    assert S.activity_points(3, 50, 10) == 20 + 20 + 10
    assert S.activity_points(5, 50, 10) == 30  # top 10% of 50 = ranks 1..5
    assert S.activity_points(6, 50, 10) == 20
    assert S.activity_points(1, 50, 0) == 20  # no problem solved: no bonus
    assert S.top10_cut(5) == 1 and S.top10_cut(11) == 2 and S.top10_cut(0) == 0
    from app.seek import points_rules as P

    assert P.grant(S.activity_points(1, 50, 10), 260) == 40  # the ledger's cap trims it, never goes past 300
    assert P.grant(80, 300) == 0


# ---------- board rows: privacy, anonymous, blocks ----------


def _ranked():
    subs = [sub("u1", "a", "accepted", 1), sub("u2", "a", "accepted", 2), sub("u3", "a", "accepted", 3)]
    return S.rank(S.results(subs, START, PTS))


PEOPLE = {
    "u1": S.Person("u1", "Asha Rao", "Fake College A"),
    "u2": S.Person("u2", "Bala K", "Fake College B", anonymous=True),
    "u3": S.Person("u3", "Chitra M", "Fake College C"),
}


def test_rows_show_only_the_allowed_fields():
    out = S.board(_ranked(), PEOPLE, me="u3")
    for row in [*out["rows"], out["me"]]:
        assert set(row) == S.ROW_FIELDS
    assert "u1" not in _flat(out) and "@" not in _flat(out)
    assert out["me"] == {"rank": 3, "name": "Chitra M", "college": "Fake College C", "score": 3, "solved": 1,
                         "time": 180, "me": True}  # fmt: skip
    assert out["total"] == 3


def test_anonymous_hides_name_and_college_from_others_only():
    rows = S.board(_ranked(), PEOPLE, me="u1")["rows"]
    assert rows[1]["name"] == "Anonymous" and rows[1]["college"] == "" and "Bala" not in _flat(rows)
    mine = S.board(_ranked(), PEOPLE, me="u2")["me"]
    assert mine["name"] == "Bala K" and mine["me"]


def test_blocked_people_left_out_after_ranking():
    out = S.board(_ranked(), PEOPLE, me="u3", hide={"u1"})
    assert [r["rank"] for r in out["rows"]] == [2, 3] and out["total"] == 3
    assert "Asha" not in _flat(out)
    assert S.board(_ranked(), PEOPLE, me="u9")["me"] is None


def test_contest_scope_and_source_in_the_leaderboard_registry():
    assert LB.SCOPES["contest"] is B.contest_entries
    assert LB.SOURCES["contest"] is B.contest_points and "contest" in LB.SCOPED
    assert LB.SOURCES["practice"] is LB.practice_points  # #515's own stays as it was
    per = B.period_of(contest())
    assert (per.kind, per.start, per.end) == ("custom", "2026-12-13", "2026-12-13")


# ---------- the copy check ----------

ORIG = """import sys

def main():
    data = sys.stdin.read().split()
    n, bal = int(data[0]), int(data[1])
    rides = 0
    for i in range(n):
        fare = int(data[2 + i])
        if fare <= bal:
            bal -= fare
            rides += 1
    print(rides, bal)

main()
"""
RENAMED = """import sys
# my own work, honest
def main():
    tokens = sys.stdin.read().split()   # read all
    count, money = int(tokens[0]), int(tokens[1])
    taken = 0
    for j in range(count):
        cost = int(tokens[2 + j])
        if cost <= money:
            money -= cost
            taken += 1
    print(taken, money)
main()
"""
OTHER = """import sys
data = list(map(int, sys.stdin.read().split()))
n, b = data[0], data[1]
fares = data[2:2 + n]
done = [f for f in fares if False]
left = b
count = 0
while fares:
    f = fares.pop(0)
    if f > left:
        continue
    left = left - f
    count = count + 1
print(count, left)
"""


def test_normalise_strips_comments_whitespace_and_renames_identifiers():
    from app.contests import copycheck as CC

    assert CC.normalise("x = 1  # note\ny = x + 2") == CC.normalise("total=5\nother =   total+9")
    assert CC.normalise('s = "hello # not a comment"') == ["v1", "=", "STR"]
    assert CC.normalise("/* a */ int a = b; // c") == ["int", "v1", "=", "v2", ";"]
    assert CC.normalise("#include <bits/stdc++.h>")[0] == "#"
    assert CC.similarity(ORIG, RENAMED) == 1.0
    assert CC.similarity(ORIG, OTHER) < 0.5


def test_copy_flags_need_similarity_and_count_tab_switches_but_never_disqualify():
    from app.contests import copycheck as CC

    def acc(uid, code, minute, lang="python", pid="a"):
        return {"user_id": uid, "pid": pid, "language": lang, "code": code, "verdict": "accepted",
                "at": START + timedelta(minutes=minute)}  # fmt: skip

    subs = [acc("u1", ORIG, 10), acc("u2", RENAMED, 12), acc("u3", OTHER, 14),
            acc("u4", ORIG, 15, lang="javascript"),  # another language: not compared
            {**acc("u5", ORIG, 16), "verdict": "wrong"},  # not accepted: not compared
            acc("u6", "print(1)", 3)]  # too short to compare  # fmt: skip
    flags = CC.check(subs, {"u1": 0, "u2": 4})
    assert [(f["users"], f["similarity"]) for f in flags] == [(["u1", "u2"], 1.0)]
    assert flags[0]["tabs"] == {"u1": 0, "u2": 4} and set(flags[0]) == {
        "pid",
        "language",
        "users",
        "similarity",
        "tabs",
    }
    assert CC.flag_pair(0.8, 0, 3) and not CC.flag_pair(0.8, 1, 2) and CC.flag_pair(0.9, 0, 0)
    assert not CC.flag_pair(0.7, 9, 9)


# ---------- hooks for later kinds (kind.extra) ----------


def _kind(key, **extra):
    return K.Kind(key=key, label=key, source="coding", scoring="solved_time", extra=extra)


def test_entry_check_refusals_and_the_generic_routes_answer_403(monkeypatch):
    from app.contests import service as SV
    from app.core.errors import ApiError
    from tests.contest_fakedb import FakeDB

    assert K.refusal_of(None) is None and K.refusal_of(True) is None and K.refusal_of({"ok": True}) is None
    assert K.refusal_of("Only for first-year students.") == "Only for first-year students."
    assert K.refusal_of(False) == K.NOT_ELIGIBLE and K.refusal_of({"ok": False}) == K.NOT_ELIGIBLE
    assert (
        K.refusal_of({"ok": False, "message": "Solve 10 basics problems first."}) == "Solve 10 basics problems first."
    )
    assert K.refusal_of(42) == K.NOT_ELIGIBLE  # unexpected: refuse

    seen = []

    async def check(db, user, contest):
        seen.append((user["_id"], user.get("name"), contest["_id"]))
        return None if user["_id"] == "ok-user" else "Only for beginners."

    monkeypatch.setitem(K.KINDS, "hooktest", _kind("hooktest", entry_check=check))
    monkeypatch.setitem(K.KINDS, "plain", _kind("plain"))
    db = FakeDB()
    asyncio.run(db["users"].insert_one({"_id": "ok-user", "name": "Asha Rao"}))
    c = {"_id": "hooktest-1", "kind": "hooktest"}
    asyncio.run(SV.entry_check(db, c, "ok-user"))
    with pytest.raises(ApiError) as e:
        asyncio.run(SV.entry_check(db, c, "someone"))
    assert e.value.status == 403 and e.value.code == "not_eligible" and "Only for beginners." in str(e.value.message)
    assert seen == [("ok-user", "Asha Rao", "hooktest-1"), ("someone", None, "hooktest-1")]
    asyncio.run(SV.entry_check(db, {"_id": "p", "kind": "plain"}, "someone"))  # no hook: nothing to check
    monkeypatch.setitem(K.KINDS, "synccheck", _kind("synccheck", entry_check=lambda db, u, c: False))
    with pytest.raises(ApiError):
        asyncio.run(SV.entry_check(db, {"_id": "s", "kind": "synccheck"}, "ok-user"))

    # register, run and submit all ask the hook first (before any timing or registration rule)
    calls = []

    async def fake_contest(db_, cid, admin=False):
        return {"_id": cid, "kind": "hooktest"}

    async def fake_check(db_, c_, uid):
        calls.append(uid)
        raise ApiError(403, "not_eligible", "Only for beginners.")

    monkeypatch.setattr(SV, "contest_or_404", fake_contest)
    monkeypatch.setattr(SV, "entry_check", fake_check)
    for call in (
        SV.register(db, "x", "u9"),
        SV.run(db, "x", "p", "u9", "python", "print(1)"),
        SV.submit(db, "x", "p", "u9", "python", "print(1)"),
        SV.submit(db, "x", "p", "u9", "python", "print(1)", "practice"),
    ):
        with pytest.raises(ApiError) as e:
            asyncio.run(call)
        assert e.value.status == 403
    assert calls == ["u9"] * 4


def test_activity_points_hook_and_core_fallback():
    core = _kind("corepts")
    assert core.points_for(1, 40, 7) == S.activity_points(1, 40, 7) == 20 + 50 + 10
    assert core.points_for(None, 40, 0) == 0
    own = _kind("ownpts", activity_points=lambda rank, total, score: 5 if rank else 0)
    assert own.points_for(1, 40, 7) == 5 and own.points_for(None, 40, 0) == 0
    assert _kind("negpts", activity_points=lambda *a: -3).points_for(1, 2, 3) == 0
    none = K.Kind(
        key="nopts",
        label="x",
        source="coding",
        scoring="solved_time",
        activity=False,
        extra={"activity_points": lambda *a: 9},
    )
    assert none.points_for(1, 40, 7) == 0


def test_rated_defaults_to_true_and_reads_extra():
    assert K.get("coding").rated is True
    assert _kind("unrated", rated=False).rated is False
    assert _kind("ratedx", rated=True).rated is True
