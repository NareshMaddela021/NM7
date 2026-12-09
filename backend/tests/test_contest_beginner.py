"""The Beginner Contest with no database (runs with `pytest --noconftest`): the Saturday 6:00-7:00 pm IST slot and its
IST boundaries, the kind (basics source, not rated, smaller activity points, beginner audience), no Hard problems, the
beginner-only check (decided from records before the contest's IST day), the basics source's judging and output
compare (the Programming basics rules and messages, scripts/basics/compare_cases.json), hidden-until-start views, the
core's weekly draft and publish gate (with the kind's publish_check), the core's routes refusing a beginner
contest, the Beginner Contest's own routes on an in-memory database, the importer, and the guard that no contest
problem lives in the repository (it is public). Every problem here is a small fake built in this file. Fake people
and data only."""

import asyncio
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.contests import basics_source as BS
from app.contests import beginner as BG
from app.contests import beginner_api as API
from app.contests import board as BD
from app.contests import importer as IM
from app.contests import kinds as K
from app.contests import router as CR
from app.contests import rules as RU
from app.contests import scoring as S
from app.contests import service as SV
from app.contests import sources as SR
from app.contests.schedule import ist_day, ist_text
from app.core.errors import ApiError
from app.core.time import IST
from app.trust.code.providers import CaseResult
from tests.contest_fakedb import FakeDB

ROOT = Path(__file__).resolve().parents[2]


def ist(y, m, d, hh=0, mm=0, ss=0) -> datetime:
    return datetime(y, m, d, hh, mm, ss, tzinfo=IST).astimezone(UTC)


SUM_PY = "a, b = map(int, input().split())\nprint('Sum:', a + b)\n"


def fake(n=0, level="easy", points=2, **kw):
    """A small fake basics problem: print the sum of two numbers (1 sample, 3 hidden tests, a Python reference)."""
    return {
        "title": f"Fake sum {n}",
        "level": level,
        "points": points,
        "source": "basics",
        "statement": "Read two whole numbers on one line and print `Sum: ` and their sum.",
        "samples": [{"stdin": "2 3\n", "expected": "Sum: 5\n", "note": "2 + 3."}],
        "hidden": [
            {"stdin": "0 0\n", "expected": "Sum: 0\n"},
            {"stdin": "-4 10\n", "expected": "Sum: 6\n"},
            {"stdin": "100 1\n", "expected": "Sum: 101\n"},
        ],  # fmt: skip
        "reference": {"python": SUM_PY, "javascript": "x", "java": "x", "cpp": "x"},
        "explanation": "Split the line, add the two numbers.",
        **kw,
    }


PROBLEMS = [fake(i, lv, pt) for i, (lv, pt) in enumerate(zip(BG.LEVELS, BG.POINTS, strict=True))]


# ---------- schedule (IST) ----------


def test_saturday_6pm_ist_for_one_hour():
    s = BG.WEEKLY_BEGINNER
    start, end = s.at("2026-12-12")  # a Saturday
    assert start == datetime(2026, 12, 12, 12, 30, tzinfo=UTC)
    assert end == ist(2026, 12, 12, 19) and end - start == timedelta(hours=1)
    assert ist_text(start) == "Sat 12 Dec, 6:00 pm IST"
    with pytest.raises(ValueError):
        s.at("2026-12-13")  # a Sunday


def test_next_and_current_slot_at_the_ist_boundaries():
    s = BG.WEEKLY_BEGINNER
    assert s.next_start(ist(2026, 12, 8, 10))[0] == ist(2026, 12, 12, 18)  # Tuesday: this Saturday
    assert s.next_start(ist(2026, 12, 12, 17, 59, 59))[0] == ist(2026, 12, 12, 18)
    assert s.next_start(ist(2026, 12, 12, 18))[0] == ist(2026, 12, 12, 18)  # exactly 6 pm: today's
    assert s.next_start(ist(2026, 12, 12, 18, 0, 1))[0] == ist(2026, 12, 19, 18)
    # Friday 19:00 UTC is already Saturday 00:30 IST: that Saturday evening, by the IST day
    assert s.next_start(datetime(2026, 12, 11, 19, 0, tzinfo=UTC))[0] == ist(2026, 12, 12, 18)
    # Saturday 18:45 UTC is Sunday 00:15 IST: next Saturday
    assert s.next_start(datetime(2026, 12, 12, 18, 45, tzinfo=UTC))[0] == ist(2026, 12, 19, 18)
    assert s.current_or_next(ist(2026, 12, 12, 18, 59, 59))[0] == ist(2026, 12, 12, 18)  # running
    assert s.current_or_next(ist(2026, 12, 12, 19))[0] == ist(2026, 12, 19, 18)  # ended exactly now
    assert ist_day(s.at("2026-12-12")[0]) == "2026-12-12"


def test_the_kind_plugs_into_the_core():
    k = K.get("beginner")
    assert k is BG.BEGINNER and k in K.weekly()
    assert (k.source, k.scoring, k.audience, k.minutes, k.problems) == ("basics", "solved_time", "beginner", 60, 4)
    assert k.extra["rated"] is False  # not rated (C3's rating pass skips it)
    assert k.title_for("2026-12-12") == "Beginner Contest, 12 Dec 2026"
    assert SR.get("basics") is BS.BASICS
    assert k.extra["entry_check"] is BG.entry_check and k.extra["activity_points"] is BG.activity_points


def test_points_lower_than_the_coding_contest_and_no_hard():
    assert BG.LEVELS == ("easy", "easy", "medium", "medium") and "hard" not in BG.LEVELS
    assert BG.POINTS == (2, 2, 3, 3)
    assert max(BG.POINTS) < 7 and sum(BG.POINTS) < 3 + 4 + 5 + 7  # the Weekly Coding Contest's points


def test_smaller_activity_points():
    assert BG.activity_points(None, 10, 5) == 0  # did not take part
    assert BG.activity_points(1, 10, 10) == 30  # top 10%, no top-3 bonus
    assert BG.activity_points(2, 10, 10) == 20
    assert BG.activity_points(1, 10, 0) == 20  # the bonus needs a problem solved
    assert BG.activity_points(11, 101, 2) == 30 and BG.activity_points(12, 101, 2) == 20  # ceil(101 / 10) = 11
    for r in (1, 2, 3):
        assert BG.activity_points(r, 50, 10) < S.activity_points(r, 50, 10)


# ---------- no Hard problems ----------


def basics_problem(**kw):
    return {**PROBLEMS[0], "source": "basics", **kw}


def test_a_hard_problem_is_refused():
    assert BS.BASICS.check(basics_problem()) == []
    assert any("no Hard" in x for x in BS.BASICS.check(basics_problem(level="hard")))
    assert BS.BASICS.check(basics_problem(points=11))
    assert BS.BASICS.check(basics_problem(hidden=PROBLEMS[0]["hidden"][:2]))
    assert BS.BASICS.check(basics_problem(reference={"c": "int main(){}"}))  # the sandbox has no C


def test_contest_check_needs_four_basics_problems_none_hard():
    four = [{**p, "source": "basics"} for p in PROBLEMS]
    assert BG.check_contest(four) == []
    hard = [*four[:3], {**four[3], "level": "hard"}]
    assert "A Beginner Contest has no Hard problems." in BG.check_contest(hard)
    assert any("exactly 4" in x for x in BG.check_contest(four[:3]))
    coding = [*four[:3], {**four[3], "source": "coding"}]
    assert any("Programming basics" in x for x in BG.check_contest(coding))


# ---------- beginner only (server side) ----------


def test_refusal_uses_new_to_coding_as_of_the_contest_day(monkeypatch):
    from app.seek import daily

    asked = []

    async def fake(db, uid, day):
        asked.append((uid, day))
        return uid == "new-1"

    monkeypatch.setattr(daily, "_new_coder", fake)
    c = {"_id": "beginner-2026-12-12", "start_at": ist(2026, 12, 12, 18), "end_at": ist(2026, 12, 12, 19)}
    assert asyncio.run(BG.refusal(None, "new-1", c)) is None
    why = asyncio.run(BG.refusal(None, "coder-1", c))
    assert why == BG.REFUSED and "new to coding" in why
    assert asked == [("new-1", "2026-12-12"), ("coder-1", "2026-12-12")]  # records before the contest's IST day


# ---------- the basics source: compare and judging ----------


def test_compare_matches_the_programming_basics_cases():
    path = ROOT / "scripts/basics/compare_cases.json"
    if not path.exists():
        pytest.skip("scripts/basics is not in this checkout")
    cases = json.loads(path.read_text())
    assert len(cases) >= 10
    for c in cases:
        assert BS.compare(c["expected"], c["got"]) == (c["ok"], c["message"]), c


def test_compare_rules():
    assert BS.compare("Sum: 5\n", "Sum: 5") == (True, "")  # one final new line ignored
    assert BS.compare("Sum: 5\n", "Sum: 5   \t\n") == (True, "")  # spaces at the end ignored
    assert BS.compare("a\r\nb\r\n", "a\nb\n") == (True, "")
    ok, msg = BS.compare("Sum: 5\n", "Sum: 5\n\n")  # a second final new line is a real blank line
    assert not ok and msg == "Expected 1 line but you printed 2 lines. The extra line 2 is a blank line."
    ok, msg = BS.compare("Sum: 5\n", "sum: 5\n")
    assert not ok and "case-sensitive" in msg
    assert not BS.compare("Sum: 5\n", " Sum: 5\n")[0]  # leading spaces count


class FakeSandbox:
    """Runs nothing: prints what the code names (right / extra blank line / wrong case / crash...)."""

    key, label, test = "fake", "fake", True

    def __init__(self):
        self.calls = []

    async def run(self, source, language, cases, limits):
        self.calls.append((language, len(cases)))
        if source == "ce":
            return [CaseResult("compile_error", "", "Main.java:3: error: ';' expected") for _ in cases]
        if source == "crash":
            return [CaseResult("runtime_error", "", "ValueError: invalid literal") for _ in cases]
        if source == "blank":
            return [CaseResult("ran", c.expected + "\n") for c in cases]
        if source == "hidden":
            return [CaseResult("ran", c.expected if i < 2 else "Sum: -1\n") for i, c in enumerate(cases)]
        if source == "short":
            return [CaseResult("ran", c.expected) for c in cases[:1]]
        return [CaseResult("ran", c.expected.rstrip("\n") + "  ") for c in cases]


def judge(code, samples_only=False, lang="python"):
    box = FakeSandbox()
    v = asyncio.run(BS.BASICS.judge(PROBLEMS[0], {"language": lang, "code": code}, SR.Judge(box), samples_only))
    return v, box


def test_judge_runs_in_the_sandbox_samples_only_or_all():
    v, box = judge("right", samples_only=True)
    assert v.accepted and (v.passed, v.total) == (1, 1) and box.calls == [("python", 1)]
    v, box = judge("right")
    assert v.accepted and (v.passed, v.total) == (4, 4) and v.message == ""
    assert len(v.samples) == 1 and all(s["passed"] for s in v.samples)  # only the visible samples come back


def test_judge_messages_are_clear_and_hidden_tests_stay_hidden():
    v, _ = judge("blank")
    assert v.verdict == "wrong" and v.penalised
    assert v.message == "Sample 1: Expected 1 line but you printed 2 lines. The extra line 2 is a blank line."
    v, _ = judge("hidden")
    assert v.verdict == "wrong" and v.message == BS.HIDDEN_FAILED and v.passed == 2
    out = json.dumps(v.out())
    for t in PROBLEMS[0]["hidden"]:
        assert json.dumps(t["expected"]) not in out and json.dumps(t["stdin"]) not in out
    v, _ = judge("ce")
    assert v.verdict == "compile_error" and not v.penalised and "did not compile" in v.message
    assert "expected" in v.error
    v, _ = judge("crash")
    assert v.verdict == "runtime_error" and v.penalised and "stopped with an error" in v.message
    v, _ = judge("short")
    assert v.verdict == "runtime_error"
    v, box = judge("right", lang="c")
    assert v.verdict == "compile_error" and box.calls == []  # never sent to the sandbox
    assert "message" in v.out() and v.out()["verdict"] == "compile_error"


def test_publish_gate_runs_every_reference():
    box = FakeSandbox()
    r = asyncio.run(BS.BASICS.validate({**PROBLEMS[1], "source": "basics"}, SR.Judge(box)))
    assert r["ok"] and set(r["languages"]) == {"python", "javascript", "java", "cpp"}


# ---------- hidden until start ----------


START = ist(2026, 12, 12, 18)
END = START + timedelta(hours=1)
SECRET_KEYS = RU.LIVE_KEYS | RU.ENDED_KEYS | RU.NEVER_KEYS


def published():
    """A published fake contest for the 12 Dec slot (as an admin would publish it after importing its problems)."""
    c = {"_id": "beginner-2026-12-12", "kind": "beginner", "title": "Beginner Contest, 12 Dec 2026",
         "start_at": START, "end_at": END, "status": "published", "scoring": "solved_time"}  # fmt: skip
    probs = [
        {**p, "_id": f"{c['_id']}:{'abcd'[i]}", "contest_id": c["_id"], "order": i} for i, p in enumerate(PROBLEMS)
    ]
    return c, probs


def keys_of(view):
    return {k for p in view["problems"] for k in p} | {k for p in view["outline"] for k in p}


def test_the_cores_weekly_draft_is_the_next_saturday_slot_with_no_problems():
    """C1's automation pass (service.ensure_weekly) makes the beginner draft: one per Saturday, same id scheme."""
    db = FakeDB()
    at = ist(2026, 12, 8, 10)
    run(SV.ensure_weekly(db, at))
    assert run(SV.ensure_weekly(db, at)) == 0  # never two contests for one Saturday
    c = db["contests"].docs["beginner-2026-12-12"]
    assert (c["start_at"], c["end_at"]) == (START, END) and c["title"] == "Beginner Contest, 12 Dec 2026"
    assert c["status"] == "draft" and c["kind"] == "beginner" and c["scoring"] == "solved_time"
    assert db["contest_problems"].docs == {}
    assert not hasattr(BG, "create_draft") and not hasattr(BG, "publish")  # no second way to make or publish one
    assert BG.check_contest([]) and BG.check_contest(PROBLEMS) == []


def test_nothing_of_a_problem_before_the_start():
    c, probs = published()
    for who in ({"eligible": True, "registered": True}, {"eligible": False, "registered": False}):
        v = BG.view(c, probs, START - timedelta(seconds=1), **who)
        assert v["phase"] == "upcoming" and v["problems"] == []
        assert not keys_of(v) & SECRET_KEYS
        text = json.dumps(v)
        for p in PROBLEMS:
            assert p["title"] not in text and p["statement"][:40] not in text
        assert [o["level"] for o in v["outline"]] == list(BG.LEVELS)
    assert BG.view(c, probs, START - timedelta(hours=2), eligible=True, registered=False)["canRegister"]


def test_live_only_for_registered_beginners_and_never_hidden_tests():
    c, probs = published()
    at = START + timedelta(minutes=5)
    v = BG.view(c, probs, at, eligible=True, registered=True)
    assert v["phase"] == "live" and len(v["problems"]) == 4 and v["secondsLeft"] == 55 * 60
    assert v["problems"][0]["title"] == "Fake sum 0" and v["problems"][0]["basics"]
    assert not keys_of(v) & (RU.ENDED_KEYS | RU.NEVER_KEYS)
    assert v["problems"][0]["hiddenCount"] == 3 and "Sum: 101" not in json.dumps(v)
    assert BG.view(c, probs, at, eligible=True, registered=False)["problems"] == []
    other = BG.view(c, probs, at, eligible=False, registered=False)
    assert other["problems"] == [] and other["note"] == BG.NOTE and not other["canRegister"]
    assert not BG.view(c, probs, at, eligible=True, registered=False)["canRegister"]  # closed at the start


def test_after_the_end_anyone_can_practise_with_solutions():
    c, probs = published()
    v = BG.view(c, probs, END, eligible=False, registered=False)
    assert v["phase"] == "ended" and v["practice"] and len(v["problems"]) == 4
    assert v["problems"][2]["solutions"]["python"] and v["problems"][2]["explanation"]
    assert not keys_of(v) & RU.NEVER_KEYS


def test_a_published_contest_with_no_problems_shows_an_empty_outline():
    c, _ = published()
    v = BG.view(c, [], START + timedelta(minutes=5), eligible=True, registered=True)
    assert v["outline"] == [] and v["problems"] == []


def run(coro):
    return asyncio.run(coro)


@pytest.fixture
def core(monkeypatch):
    """C1's service on the in-memory database, with a fake sandbox and no audit log or rate limits."""
    db = FakeDB()
    seen = {"limits": []}

    async def noop(*a, **k):
        return None

    async def limit(db_, key, *a, **k):
        seen["limits"].append(key)

    async def ctx(db_, uid):
        return SR.Judge(FakeSandbox())

    monkeypatch.setattr(SV, "audit", noop)
    monkeypatch.setattr(SV, "judge_ctx", ctx)
    monkeypatch.setattr(SV.rate_limit, "check", limit)
    monkeypatch.setattr(SV.rate_limit, "record", noop)
    monkeypatch.setattr(API, "_judge_ctx", ctx)
    BD.forget()
    return db, seen


def upload(n=4, **kw):
    return {"problems": [{**p, "key": "abcd"[i], **kw} for i, p in enumerate(PROBLEMS[:n])]}


def test_admin_imports_validates_and_publishes_through_the_cores_gate(core, monkeypatch):
    """Admin -> Practice -> Contests: open the weekly draft, import a file (each problem checked by the basics source),
    Validate, publish. The core's gate also applies beginner.check_contest (kind.extra["publish_check"])."""
    db, _ = core
    at = ist(2026, 12, 8, 10)
    run(SV.ensure_weekly(db, at))
    cid = "beginner-2026-12-12"
    assert K.get("beginner").extra["publish_check"] is BG.check_contest
    with pytest.raises(IM.ImportRefused, match="no Hard"):  # the upload route knows the "basics" source
        CR.read_upload(upload(level="hard"))
    run(IM.import_problems(db, cid, CR.read_upload(upload(3)), at=at))
    c = db["contests"].docs[cid]
    issues = SV.publish_issues(c, run(SV.problems_of(db, cid)), at)
    assert "A Beginner Contest has exactly 4 problems." in issues
    assert any("Press Validate" in m for m in issues)
    run(IM.import_problems(db, cid, CR.read_upload(upload()), at=at))
    monkeypatch.setattr(SV, "judge_ctx", lambda db_, uid: _ctx(FailingSandbox()))
    run(SV.validate(db, c, "admin1"))
    assert any("Press Validate" in m for m in SV.publish_issues(c, run(SV.problems_of(db, cid)), at))
    monkeypatch.setattr(SV, "judge_ctx", lambda db_, uid: _ctx(FakeSandbox()))
    assert all(r["ok"] for r in run(SV.validate(db, c, "admin1")).values())
    assert SV.publish_issues(c, run(SV.problems_of(db, cid)), at) == []
    # a Hard problem (written in Admin, so not checked by the upload) or a coding problem stops the publish
    pid = next(iter(db["contest_problems"].docs))
    db["contest_problems"].docs[pid]["level"] = "hard"
    assert "A Beginner Contest has no Hard problems." in SV.publish_issues(c, run(SV.problems_of(db, cid)), at)
    db["contest_problems"].docs[pid].update(level="easy", source="coding")
    issues = SV.publish_issues(c, run(SV.problems_of(db, cid)), at)
    assert "Every problem of a Beginner Contest is a Programming basics problem." in issues
    assert len(issues) == len(set(issues))  # the kind's per-problem checks are not listed twice
    # the Weekly Coding Contest has no publish_check: its gate is unchanged
    assert "publish_check" not in K.get("coding").extra


async def _ctx(box):
    return SR.Judge(box)


def test_not_rated_and_smaller_points_through_the_core():
    k = K.get("beginner")
    assert k.rated is False and K.get("coding").rated is True
    for rank, total, score in ((1, 10, 10), (2, 10, 10), (1, 10, 0), (11, 101, 2), (None, 5, 0)):
        assert k.points_for(rank, total, score) == BG.activity_points(rank, total, score)
    assert k.points_for(1, 50, 10) == 30 < K.get("coding").points_for(1, 50, 10)


def test_not_public_so_the_core_routes_404_a_beginner_contest(core):
    """Audience "beginner": C1's public page, register, problem, Run / Submit, board and share never serve it, so they
    cannot skip the beginner check or the basics judge. Only /api/contests/beginner does."""
    db, _ = core
    c, probs = published()
    assert not RU.is_public(c) and "beginner" not in RU.public_kinds()
    run(db["contests"].insert_one(c))
    for p in probs:
        run(db["contest_problems"].insert_one(p))
    live = START + timedelta(minutes=5)
    pid = probs[0]["_id"]
    calls = [
        SV.detail(db, c["_id"], "u1", live), SV.problem(db, c["_id"], pid, "u1", live),
        SV.register(db, c["_id"], "u1", at=START - timedelta(hours=1)),
        SV.run(db, c["_id"], pid, "u1", "python", "x", live),
        SV.submit(db, c["_id"], pid, "u1", "python", "x", "contest", live),
        SV.submit(db, c["_id"], pid, "u1", "python", "x", "practice", END + timedelta(hours=1)),
        SV.board(db, c["_id"], "u1", live), SV.share_line(db, c["_id"], "u1"),
        SV.honesty(db, c["_id"], "u1", "tab", live),
    ]  # fmt: skip
    for call in calls:
        with pytest.raises(ApiError) as e:
            run(call)
        assert e.value.status == 404
    over = run(SV.overview(db, "u1", START - timedelta(hours=1)))
    assert over["next"] is None and over["past"] == []
    assert run(SV.contest_or_404(db, c["_id"], admin=True))["_id"] == c["_id"]  # Admin still sees it


def test_the_reminder_links_to_the_beginner_page(monkeypatch):
    monkeypatch.setattr(SV, "get_settings", lambda: SimpleNamespace(site_url="https://nm7.test/"))
    c, _ = published()
    asha = {"email": "asha@example.test", "name": "Asha Rao"}
    mail = SV.reminder_email(asha, c)
    assert "/me/practice/contests/beginner\n" in mail.text and c["_id"] not in mail.text.split("Open the contest:")[1]
    coding = SV.reminder_email(asha, {**c, "_id": "coding-x", "kind": "coding"})
    assert "/me/practice/contests/coding-x" in coding.text


# ---------- the Beginner Contest's own routes (beginner_api) on the in-memory database ----------


def who(uid):
    return SimpleNamespace(user=SimpleNamespace(id=uid))


CODE = API.CodeIn(language="python", code="right")


def test_beginner_routes_drafts_entry_check_registration_timer_and_practice(core, monkeypatch):
    db, seen = core
    calls = []

    async def refusal(db_, uid, c):
        calls.append(uid)
        return BG.REFUSED if uid == "coder" else None

    monkeypatch.setattr(BG, "refusal", refusal)
    for uid in ("u1", "u3", "coder"):
        run(db["users"].insert_one({"_id": uid, "name": f"Fake {uid}", "role": "customer"}))
    c, probs = published()
    run(db["contests"].insert_one({**c, "status": "draft"}))
    for p in probs:
        run(db["contest_problems"].insert_one(p))
    cid, pid = c["_id"], probs[0]["_id"]
    before = START - timedelta(hours=1)
    clock = {"t": before}
    monkeypatch.setattr(API, "now", lambda: clock["t"])

    def status(coro):
        with pytest.raises(ApiError) as e:
            run(coro)
        return e.value.status, e.value.code

    # a draft: nothing at all
    assert run(API.current(who("u1"), db)) == {"contest": None}
    assert status(API.register(cid, API.RegisterIn(), who("u1"), db)) == (404, "not_found")
    assert status(API.board(cid, who("u1"), db)) == (404, "not_found")
    db["contests"].docs[cid]["status"] = "published"
    # an org's contest of this kind is never served here either
    db["contests"].docs[cid]["org_id"] = "org1"
    assert status(API.register(cid, API.RegisterIn(), who("u1"), db))[0] == 404
    del db["contests"].docs[cid]["org_id"]

    # before the start: the outline only, no Run; register through the core's entry_check
    v = run(API.current(who("u1"), db))["contest"]
    assert v["problems"] == [] and v["canRegister"] and "Fake sum" not in json.dumps(v)
    assert status(API.run(cid, pid, CODE, who("u1"), db)) == (409, "not_started")
    assert run(API.register(cid, API.RegisterIn(), who("u1"), db))["registered"]
    assert db["contest_registrations"].docs[f"{cid}:u1"]["honesty"] == {"tab": 0, "fullscreen": 0}
    code, _ = status(API.register(cid, API.RegisterIn(), who("coder"), db))
    assert code == 403 and f"{cid}:coder" not in db["contest_registrations"].docs
    run(db["contest_registrations"].insert_one({"_id": f"{cid}:coder", "contest_id": cid, "user_id": "coder"}))

    # live: registered beginners only, checked again on every Submit
    clock["t"] = START + timedelta(minutes=5)
    assert status(API.submit(cid, pid, CODE, who("coder"), db)) == (403, "not_eligible")
    assert status(API.submit(cid, pid, CODE, who("u3"), db)) == (403, "not_registered")
    assert status(API.register(cid, API.RegisterIn(), who("u3"), db)) == (409, "registration_closed")
    out = run(API.submit(cid, pid, CODE, who("u1"), db))
    assert out["verdict"] == "accepted" and out["practice"] is False and "hidden" not in out
    assert status(API.submit(cid, pid, CODE, who("u1"), db)) == (409, "already_solved")
    assert "contest-submit:u1" in seen["limits"]  # the core's rate limits
    assert run(API.board(cid, who("u1"), db))["me"]["score"] == 2  # the board is fresh at once
    assert "coder" in calls and "u1" in calls

    # the timer: nothing counts at or after the end (the server's clock, no grace)
    clock["t"] = END - timedelta(seconds=1)
    run(API.run(cid, probs[1]["_id"], CODE, who("u1"), db))
    clock["t"] = END
    v = run(API.current(who("u1"), db))["contest"]
    assert v["practice"] and v["problems"][0]["solutions"]  # practise-after: everyone, with solutions
    out = run(API.submit(cid, probs[1]["_id"], CODE, who("coder"), db))
    assert out["practice"] is True
    subs = list(db["contest_submissions"].docs.values())
    assert [s["practice"] for s in subs] == [False, True]
    assert run(API.board(cid, who("u1"), db))["total"] == 1  # practice never ranks


class FailingSandbox(FakeSandbox):
    async def run(self, source, language, cases, limits):
        return [CaseResult("ran", "wrong\n") for _ in cases]


# ---------- the importer: an admin's file outside the repository ----------


def test_importer_reads_a_fake_problem_file_and_refuses_one_inside_the_repo(tmp_path):
    f = tmp_path / "problems.json"
    f.write_text(json.dumps({"problems": [{**PROBLEMS[0], "key": "a"}]}))
    got = IM.read_file(f)
    assert [p["title"] for p in got] == ["Fake sum 0"]
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"problems": [{**PROBLEMS[0], "key": "a", "level": "hard"}]}))
    with pytest.raises(IM.ImportRefused, match="no Hard"):
        IM.read_file(bad)
    with pytest.raises(IM.ImportRefused, match="outside the repository"):
        IM.read_file(ROOT / "backend/problems.json")
    with pytest.raises(IM.ImportRefused, match="outside the repository"):
        IM.read_file(f, repo=tmp_path)


# ---------- no contest problem in the repository ----------


def test_no_contest_problems_in_the_repository():
    contests = ROOT / "backend/app/contests"
    assert not (contests / "beginner_seed.py").exists()
    assert not list(contests.rglob("*.json"))
    assert not hasattr(BG, "ensure_seed") and not hasattr(BG, "seed_docs")
    import importlib.util

    assert importlib.util.find_spec("app.contests.beginner_seed") is None


# ---------- the fake problem's reference really passes its tests ----------


def test_the_fake_reference_passes_every_test():
    for t in [*PROBLEMS[0]["samples"], *PROBLEMS[0]["hidden"]]:
        r = subprocess.run([sys.executable, "-c", SUM_PY], input=t["stdin"], capture_output=True, text=True, timeout=30)
        assert r.returncode == 0 and BS.compare(t["expected"], r.stdout) == (True, ""), t


def test_entry_check_takes_the_user_document():
    import asyncio

    seen = {}

    async def fake(db, uid, c):
        seen["uid"] = uid
        return None

    orig = BG.refusal
    BG.refusal = fake
    try:
        assert asyncio.run(BG.entry_check(None, {"_id": "u1"}, {})) is None
    finally:
        BG.refusal = orig
    assert seen["uid"] == "u1"
