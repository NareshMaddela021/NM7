# ruff: noqa: E501  (long assertion lines)
"""Contests end to end on an in-memory stand-in for MongoDB (runs with `pytest --noconftest`; test_contests_api.py runs
the HTTP flow against a real MongoDB in CI): the weekly draft made empty, then filled with fake problems made in
the test (tests/contest_problems.py), hidden until start in every
student response, register until start, the server-held timer refusing late submits, scoring and ties on the live
board, privacy of rows, Show as Anonymous, blocks, final results with activity points through the ledger (once, within
the cap), copy flags holding points until Admin decides Keep or Disqualify with a logged reason, the publish gate,
practise-after mode, the share line, and Download my data / erase. Fake people and data only."""

import asyncio
import json
from datetime import UTC, datetime, timedelta

import pytest

from app.contests import board as B
from app.contests import kinds as K
from app.contests import rules as RU
from app.contests import service as SV
from app.contests import sources as SR
from app.contests.schedule import ist_day
from app.core.db import (
    CONTEST_ENTRIES,
    CONTEST_FLAGS,
    CONTEST_PROBLEMS,
    CONTEST_REGISTRATIONS,
    CONTEST_SUBMISSIONS,
    CONTESTS,
    FRIEND_BLOCKS,
    MEMBERSHIPS,
    ORGANIZATIONS,
    POINTS_DAYS,
    POINTS_LEDGER,
    USERS,
)
from app.core.errors import ApiError
from app.core.time import IST
from app.trust.code.providers import CaseResult
from tests.contest_fakedb import FakeDB
from tests.contest_problems import add_fake_problems

START = datetime(2026, 12, 13, 20, 0, tzinfo=IST).astimezone(UTC)  # the first Sunday contest
END = START + timedelta(minutes=90)
CID = "coding-2026-12-13"
COPIED = """import sys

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
# RIGHT
main()
"""


class Sandbox:
    """Runs nothing: code containing RIGHT prints the expected output, WRONG prints nothing, CE does not compile."""

    key, label, test = "fake", "fake", True

    def keys(self):
        return {}

    def ready(self):
        return True

    async def health(self):
        return None

    async def run(self, source, language, cases, limits):
        if "CE" in source:
            return [CaseResult("compile_error", "", "error") for _ in cases]
        right = "RIGHT" in source
        return [CaseResult("ran", c.expected if right else "nope\n") for c in cases]


@pytest.fixture
def env(monkeypatch):
    db = FakeDB()
    audits = []

    async def noop(*a, **k):
        return None

    async def ctx(db_, uid):
        return SR.Judge(Sandbox())

    async def record_audit(db_, actor, action, target=None, data=None, ip=None, **k):
        audits.append({"actor": actor, "action": action, "target": target, "data": data})

    monkeypatch.setattr(SV.rate_limit, "check", noop)
    monkeypatch.setattr(SV.rate_limit, "record", noop)
    monkeypatch.setattr(SV, "judge_ctx", ctx)
    monkeypatch.setattr(SV, "audit", record_audit)
    B.forget()
    return db, audits


def run(coro):
    return asyncio.run(coro)


async def people(db):
    await db[ORGANIZATIONS].insert_one({"_id": "org1", "type": "college", "name": "Fake Engineering College"})
    for uid, name in (("u1", "Asha Rao"), ("u2", "Bala Kumar"), ("u3", "Chitra M"), ("u4", "Dev S"), ("u5", "Eli P")):
        await db[USERS].insert_one({"_id": uid, "name": name, "email": f"{uid}@example.test", "role": "customer",
                                    "email_verified_at": START})  # fmt: skip
        await db[MEMBERSHIPS].insert_one({"_id": f"m-{uid}", "user_id": uid, "org_id": "org1", "left_at": None,
                                          "consent": {"given": True}, "college": {"status": "verified"}})  # fmt: skip


async def published(db, at):
    assert await SV.ensure_weekly(db, at) == len(K.weekly())  # one draft per weekly kind (later PRs add kinds)
    await add_fake_problems(db, CID, at)
    await db[CONTESTS].update_one({"_id": CID}, {"$set": {"status": "published"}})
    return await db[CONTESTS].find_one({"_id": CID})


def text(x) -> str:
    return json.dumps(x, default=str)


def test_weekly_contest_is_made_empty_and_problems_are_hidden_until_start(env):
    db, _ = env

    async def go():
        before = START - timedelta(days=3)
        await people(db)
        made = await SV.ensure_weekly(db, before)
        assert made == len(K.weekly()) and await SV.ensure_weekly(db, before) == 0  # one draft per weekly kind
        c = await db[CONTESTS].find_one({"_id": CID})
        assert c["status"] == "draft" and c["title"] == "Weekly Coding Contest, 13 Dec 2026" and c["kind"] == "coding"
        assert await SV.problems_of(db, CID) == []  # an empty draft: Admin enters or imports the problems
        await add_fake_problems(db, CID, before)
        probs = await SV.problems_of(db, CID)
        assert [p["points"] for p in probs] == [3, 4, 5, 7] and all(p["validated"]["ok"] for p in probs)
        # a draft is invisible to students
        with pytest.raises(ApiError) as e:
            await SV.detail(db, CID, "u1", before)
        assert e.value.status == 404
        assert (await SV.overview(db, "u1", before))["next"] is None
        await db[CONTESTS].update_one({"_id": CID}, {"$set": {"status": "published"}})
        secrets = (
            [p["statement"][:40] for p in probs]
            + [p["title"] for p in probs]
            + [p["hidden"][0]["expected"].strip() + "\\n" for p in probs]
        )
        secrets += [p["reference"]["python"][:40] for p in probs] + [p["explanation"][:40] for p in probs]
        ov = await SV.overview(db, "u1", before)
        dt = await SV.detail(db, CID, "u1", before)
        bd = await SV.board(db, CID, "u1", before)
        for out in (ov, dt, bd):
            blob = text(out)
            for s in secrets:
                assert s not in blob
        assert ov["next"]["phase"] == "upcoming" and ov["next"]["secondsToStart"] == 3 * 86400
        assert [x["points"] for x in ov["thisWeek"]] == [3, 4, 5, 7] and "title" not in ov["thisWeek"][0]
        with pytest.raises(ApiError) as e:
            await SV.problem(db, CID, probs[0]["_id"], "u1", before)
        assert e.value.status == 409 and e.value.code == "not_started"
        with pytest.raises(ApiError) as e:
            await SV.run(db, CID, probs[0]["_id"], "u1", "python", "RIGHT", before)
        assert e.value.code == "not_started"
        # at the start: statements and samples, never hidden tests or solutions
        p = await SV.problem(db, CID, probs[0]["_id"], "u1", START)
        assert p["problem"]["title"] == probs[0]["title"] and "solutions" not in p["problem"]
        assert probs[0]["hidden"][-1]["stdin"] not in text(p) and probs[0]["reference"]["python"] not in text(p)
        # at the end: solutions and explanations unlock
        p = await SV.problem(db, CID, probs[3]["_id"], "u1", END)
        assert p["problem"]["solutions"]["cpp"] == probs[3]["reference"]["cpp"] and p["problem"]["explanation"]

    run(go())


def test_register_until_start_timer_lock_scoring_board_and_results(env, monkeypatch):
    db, _ = env

    async def go():
        await people(db)
        c = await published(db, START - timedelta(days=2))
        pa, pb, pc, pd = [p["_id"] for p in await SV.problems_of(db, CID)]
        for uid in ("u1", "u2", "u3", "u4"):
            await SV.register(db, CID, uid, anonymous=uid == "u3", at=START - timedelta(hours=1))
        with pytest.raises(ApiError) as e:
            await SV.register(db, CID, "u5", at=START)
        assert e.value.code == "registration_closed"
        with pytest.raises(ApiError) as e:  # not registered: can't submit
            await SV.submit(db, CID, pa, "u5", "python", "RIGHT", at=START + timedelta(minutes=1))
        assert e.value.status == 403
        m = lambda n: START + timedelta(minutes=n)  # noqa: E731
        r = await SV.submit(db, CID, pa, "u1", "python", "WRONG", at=m(5))
        assert (
            r["verdict"] == "wrong"
            and r["counted"]
            and r["total"] == 2 + len((await db[CONTEST_PROBLEMS].find_one({"_id": pa}))["hidden"])
        )
        assert "expected" not in text(r)  # how many passed, never the hidden tests
        await SV.submit(db, CID, pa, "u1", "python", "CE", at=m(6))  # free
        await SV.submit(db, CID, pa, "u1", "python", "RIGHT", at=m(10))  # 600 + 300
        with pytest.raises(ApiError) as e:
            await SV.submit(db, CID, pa, "u1", "python", "RIGHT", at=m(11))
        assert e.value.code == "already_solved"
        await SV.submit(db, CID, pb, "u1", "python", "RIGHT", at=m(20))  # 7 points, 3500 s
        await SV.submit(db, CID, pb, "u2", "python", "RIGHT", at=m(15))
        await SV.submit(db, CID, pa, "u2", "python", "RIGHT", at=m(18))  # 7 points, 1980 s: ahead of u1
        await SV.submit(db, CID, pd, "u2", "python", "WRONG", at=m(30))  # never solved: no penalty
        await SV.submit(db, CID, pa, "u3", "python", "RIGHT", at=m(40))  # 3 points
        await SV.submit(db, CID, pc, "u4", "python", "WRONG", at=m(50))  # took part, 0 points
        # the timer: a request reaching the server at or after the end is refused and never stored
        for late in (END, END + timedelta(seconds=1)):
            with pytest.raises(ApiError) as e:
                await SV.submit(db, CID, pd, "u3", "python", "RIGHT", at=late)
            assert e.value.status == 409 and e.value.code == "contest_over"
        assert await db[CONTEST_SUBMISSIONS].count_documents({"user_id": "u3"}) == 1
        with pytest.raises(ApiError) as e:  # practice mode is not open while live
            await SV.submit(db, CID, pd, "u3", "python", "RIGHT", "practice", m(60))
        assert e.value.code == "not_over"

        # the live board: ties by time, own row pinned, anonymous, blocks after ranking, only allowed fields
        b = await SV.board(db, CID, "u4", m(80))
        assert [(r["rank"], r["name"], r["score"]) for r in b["rows"]] == [
            (1, "Bala Kumar", 7), (2, "Asha Rao", 7), (3, "Anonymous", 3), (4, "Dev S", 0)]  # fmt: skip
        assert b["rows"][1]["time"] == 600 + 300 + 1200 and b["rows"][0]["time"] == 900 + 1080
        assert b["me"]["rank"] == 4 and b["me"]["me"] and b["refreshSeconds"] == 30 and b["total"] == 4
        assert all(set(r) == {"rank", "name", "college", "score", "solved", "time", "me"} for r in b["rows"])
        assert "u1" not in text(b) and "@" not in text(b) and b["rows"][2]["college"] == ""
        assert (await SV.board(db, CID, "u3", m(80)))["me"]["name"] == "Chitra M"
        await db[FRIEND_BLOCKS].insert_one({"_id": "u2:u4", "blocker": "u2", "blocked": "u4"})
        b = await SV.board(db, CID, "u4", m(80))
        assert [r["rank"] for r in b["rows"]] == [2, 3, 4] and "Bala" not in text(b)

        # practise after the end: judged, kept as practice, never ranked
        r = await SV.submit(db, CID, pd, "u5", "python", "RIGHT", "practice", END + timedelta(minutes=2))
        assert r["practice"] and not r["counted"] and r["verdict"] == "accepted"

        # results 15 minutes after the end: entries, ranks, activity points through the ledger once, within the cap
        # each weekly kind whose next date has no draft yet gets one (coding: next week)
        t = END + timedelta(minutes=10)
        due = {f"{k.key}-{ist_day(k.schedule.next_start(t)[0])}" for k in K.weekly()}
        have = {d["_id"] async for d in db[CONTESTS].find({"_id": {"$in": sorted(due)}})}
        assert f"coding-{ist_day(START + timedelta(days=7))}" in due - have
        assert await SV.pass_(db, None, t) == {
            "made": len(due - have),
            "remind_emails": 0,
            "remind_site": 0,
            "final": 0,
        }
        await db[POINTS_DAYS].insert_one({"_id": f"u2:{RU.utc(END).astimezone(IST).date()}", "user_id": "u2",
                                          "day": str(RU.utc(END).astimezone(IST).date()), "points": 270, "count": 5})  # fmt: skip
        out = await SV.pass_(db, None, END + RU.FINAL_AFTER)
        assert out["final"] == 1
        assert (await SV.finalise(db, c, END + timedelta(hours=1))) == {}  # never twice
        c = await db[CONTESTS].find_one({"_id": CID})
        assert c["status"] == "final" and c["ranked"] == 4
        e1 = await db[CONTEST_ENTRIES].find_one({"_id": f"{CID}:u1"})
        assert (e1["rank"], e1["score"], e1["want"], e1["points"]) == (2, 7, 20 + 30, 50)  # top 10% of 4 = rank 1 only
        e2 = await db[CONTEST_ENTRIES].find_one({"_id": f"{CID}:u2"})
        assert e2["want"] == 80 and e2["points"] == 30  # the 300-a-day cap: 270 already that day
        e4 = await db[CONTEST_ENTRIES].find_one({"_id": f"{CID}:u4"})
        assert (e4["rank"], e4["points"]) == (4, 20)  # taking part only
        assert not await db[CONTEST_ENTRIES].find_one({"_id": f"{CID}:u5"})  # practice: no entry
        assert await db[POINTS_LEDGER].count_documents({"source": "contest"}) == 4
        # the final board and the share line
        b = await SV.board(db, CID, "u1", END + timedelta(hours=1))
        assert b["final"] and b["me"]["rank"] == 2
        sh = await SV.share_line(db, CID, "u1")
        assert sh["text"] == "Rank 2 of 4 in the Weekly Coding Contest" and (sh["rank"], sh["total"]) == (2, 4)
        with pytest.raises(ApiError):
            await SV.share_line(db, CID, "u5")
        from app.social.practice import card_record
        from app.social.rules import route_ok

        made = await card_record(db, "u1", "contest", CID)  # the share card and the in-app friend card
        assert made["action"] == "Rank 2 of 4 in the Weekly Coding Contest" and made["card"]["kind"] == "score"
        assert route_ok(made["card"]["route"]) and made["card"]["route"] == f"/me/practice/contests/{CID}"
        d = await SV.detail(db, CID, "u1", END + timedelta(hours=1))
        assert d["result"]["rank"] == 2 and d["result"]["points"] == 50 and d["practice"]

    run(go())


def test_copy_flags_hold_points_until_admin_keeps_or_disqualifies(env):
    db, audits = env

    async def go():
        await people(db)
        c = await published(db, START - timedelta(days=2))
        pa = (await SV.problems_of(db, CID))[0]["_id"]
        for uid in ("u1", "u2", "u3"):
            await SV.register(db, CID, uid, at=START - timedelta(hours=1))
        renamed = COPIED.replace("rides", "count").replace("bal", "money").replace("fare", "cost")
        await SV.submit(db, CID, pa, "u1", "python", COPIED, at=START + timedelta(minutes=5))
        await SV.submit(db, CID, pa, "u2", "python", renamed, at=START + timedelta(minutes=6))
        await SV.submit(db, CID, pa, "u3", "python", "print(1) # RIGHT", at=START + timedelta(minutes=7))
        await SV.honesty(db, CID, "u2", "tab", START + timedelta(minutes=3))
        await SV.honesty(db, CID, "u2", "tab", END + timedelta(minutes=3))  # after the end: not counted
        assert (await db[CONTEST_REGISTRATIONS].find_one({"_id": f"{CID}:u2"}))["honesty"]["tab"] == 1
        out = await SV.finalise(db, c, END + RU.FINAL_AFTER)
        assert out["flags"] == 1 and out["ranked"] == 3
        f = await db[CONTEST_FLAGS].find_one({"contest_id": CID})
        assert f["users"] == ["u1", "u2"] and f["similarity"] == 1.0 and f["state"] == "open" and f["tabs"]["u2"] == 1
        # never auto-disqualified: still ranked, points held
        e1 = await db[CONTEST_ENTRIES].find_one({"_id": f"{CID}:u1"})
        assert e1["rank"] == 1 and not e1["disqualified"] and e1["review"] == "pending" and e1["points"] == 0
        assert (await db[CONTEST_ENTRIES].find_one({"_id": f"{CID}:u3"}))["points"] > 0
        with pytest.raises(ApiError) as e:  # a reason is required
            await SV.decide_flag(db, f["_id"], "keep", "ok", "admin1")
        assert e.value.code == "reason"
        with pytest.raises(ApiError):
            await SV.decide_flag(db, f["_id"], "disqualify:u3", "Not on this flag", "admin1")
        r = await SV.decide_flag(db, f["_id"], "disqualify:u2", "Same code as u1, copied during the contest", "admin1")
        assert r["disqualified"] == ["u2"]
        e2 = await db[CONTEST_ENTRIES].find_one({"_id": f"{CID}:u2"})
        assert e2["disqualified"] and e2["rank"] is None and e2["points"] == 0
        e1 = await db[CONTEST_ENTRIES].find_one({"_id": f"{CID}:u1"})
        assert e1["review"] == "kept" and e1["points"] == 20 + 50 + 10  # u1 kept: held points given now
        e3 = await db[CONTEST_ENTRIES].find_one({"_id": f"{CID}:u3"})
        assert e3["rank"] == 2  # u2 left the final ranks
        assert (await db[CONTESTS].find_one({"_id": CID}))["ranked"] == 2
        b = await SV.board(db, CID, "u3", END + timedelta(hours=2))
        assert [r["name"] for r in b["rows"]] == ["Asha Rao", "Chitra M"] and b["total"] == 2
        assert audits[-1]["action"] == "contest.flag_disqualified" and audits[-1]["data"]["reason"].startswith(
            "Same code"
        )
        with pytest.raises(ApiError):
            await SV.share_line(db, CID, "u2")

    run(go())


def test_college_contests_stay_out_of_everything_public(env):
    """A college contest (kind "college", or any contest with an org_id) is never on the public pages or the public
    "contest" leaderboard scope: 404 on detail, register, problems, run, submit, board and share; left out of lists."""
    from app.contests import kinds as K
    from app.social.ranking import Scope

    db, _ = env

    async def go():
        await people(db)
        c = await published(db, START - timedelta(days=3))
        probs = await SV.problems_of(db, CID)
        hidden = {
            "coding-org1": {"kind": "coding", "org_id": "org1"},
            "college-org1": {"kind": "college", "org_id": "org1"},
            "unknown-kind": {"kind": "not-a-kind"},
        }
        for cid, extra in hidden.items():
            await db[CONTESTS].insert_one(
                {
                    **c,
                    "_id": cid,
                    **extra,
                    "start_at": START - timedelta(days=7),
                    "end_at": END - timedelta(days=7),
                    "status": "final",
                }
            )
            await db[CONTESTS].insert_one({**c, "_id": f"{cid}-next", **extra})
            for p in probs:
                await db[CONTEST_PROBLEMS].insert_one({**p, "_id": f"{cid}:{p['_id']}", "contest_id": cid})
            await db[CONTEST_ENTRIES].insert_one(
                {"_id": f"{cid}:u1", "contest_id": cid, "user_id": "u1", "rank": 1, "score": 3, "solved": 1, "time": 60}
            )
        assert not RU.is_public({"kind": "coding", "org_id": "org1"}) and not RU.is_public({"kind": "not-a-kind"})
        assert RU.is_public(c) and "college" not in RU.public_kinds()
        if "college" in K.KINDS:  # C4 registers it for a college audience
            assert K.KINDS["college"].audience != "everyone"
        live = START + timedelta(minutes=5)
        later = END + timedelta(days=1)
        for cid in [*hidden, *(f"{x}-next" for x in hidden)]:
            pid = f"{cid}:{probs[0]['_id']}"
            for call in (
                SV.detail(db, cid, "u1", live),
                SV.register(db, cid, "u2", at=START - timedelta(days=1)),
                SV.problem(db, cid, pid, "u1", live),
                SV.run(db, cid, pid, "u1", "python", COPIED, live),
                SV.submit(db, cid, pid, "u1", "python", COPIED, "contest", live),
                SV.submit(db, cid, pid, "u1", "python", COPIED, "practice", later),
                SV.board(db, cid, "u1", later),
                SV.share_line(db, cid, "u1"),
            ):
                with pytest.raises(ApiError) as e:
                    await call
                assert e.value.status == 404, cid
            assert await B.contest_entries(db, cid) == []
            assert await B.contest_points(db, ["u1"], B.period_of(c), Scope("contest", cid)) == {}
        for at in (START - timedelta(days=3), live, later):
            o = await SV.overview(db, "u1", at)
            assert all(x not in text(o) for x in hidden), at
        assert (await SV.overview(db, "u1", START - timedelta(days=3)))["next"]["id"] == CID

    run(go())


def test_publish_gate_and_validate(env):
    db, audits = env

    async def go():
        t = START - timedelta(days=2)
        c = {"_id": "c1", "kind": "coding", "status": "draft", "start_at": START, "end_at": END}
        await db[CONTESTS].insert_one(c)
        assert SV.publish_issues(c, [], t) == ["Add at least one problem."]
        p = {"_id": "c1:p1", "contest_id": "c1", "order": 0, "source": "coding", "title": "T", "level": "easy", "points": 3,
             "statement": "S", "samples": [{"stdin": "1", "expected": "1"}], "hidden": [{"stdin": "2", "expected": "2"}] * 3,
             "reference": {"python": "print(1) # WRONG"}, "explanation": "E", "validated": {"ok": False}}  # fmt: skip
        await db[CONTEST_PROBLEMS].insert_one(p)
        issues = SV.publish_issues(c, await SV.problems_of(db, "c1"), t)
        assert issues == ["Problem A: every reference solution must pass its tests. Press Validate."]
        res = await SV.validate(db, c, "admin1")
        assert res["c1:p1"]["ok"] is False and res["c1:p1"]["languages"]["python"]["verdict"] == "wrong"
        await db[CONTEST_PROBLEMS].update_one(
            {"_id": "c1:p1"}, {"$set": {"reference": {"python": "RIGHT", "cpp": "CE"}}}
        )
        assert (await SV.validate(db, c, "admin1"))["c1:p1"]["ok"] is False  # every language must pass
        await db[CONTEST_PROBLEMS].update_one(
            {"_id": "c1:p1"}, {"$set": {"reference": {"python": "RIGHT", "cpp": "RIGHT"}}}
        )
        assert (await SV.validate(db, c, "admin1"))["c1:p1"]["ok"] is True
        assert SV.publish_issues(c, await SV.problems_of(db, "c1"), t) == []
        assert SV.publish_issues(c, await SV.problems_of(db, "c1"), START)[0].startswith("The start time has passed")
        assert audits[-1]["action"] == "contest.validated"
        admin = SV.admin_problem(await db[CONTEST_PROBLEMS].find_one({"_id": "c1:p1"}))
        assert admin["hidden"] and admin["reference"] and admin["validated"]["ok"]

    run(go())


def test_reminders_email_an_hour_before_and_site_notice_ten_minutes_before(env, monkeypatch):
    db, _ = env
    from types import SimpleNamespace

    monkeypatch.setattr(SV, "get_settings", lambda: SimpleNamespace(site_url="https://nm7.example"))

    class Mailer:
        def __init__(self):
            self.sent = []

        async def send(self, msg):
            self.sent.append(msg)

    async def go():
        await people(db)
        await published(db, START - timedelta(days=2))
        await SV.register(db, CID, "u1", at=START - timedelta(days=1))
        await SV.register(db, CID, "u2", at=START - timedelta(days=1))
        await db[USERS].update_one({"_id": "u2"}, {"$set": {"notify": {"email": {"contests": False}}}})
        mail = Mailer()
        sent = []

        async def fake_send(mailer, msg):
            sent.append(msg)
            return True

        monkeypatch.setattr(SV, "send_safely", fake_send)
        assert await SV.reminders(db, mail, START - timedelta(hours=2)) == {"emails": 0, "site": 0}
        assert await SV.reminders(db, mail, START - timedelta(minutes=55)) == {"emails": 1, "site": 0}
        assert await SV.reminders(db, mail, START - timedelta(minutes=45)) == {"emails": 0, "site": 0}
        assert await SV.reminders(db, mail, START - timedelta(minutes=8)) == {"emails": 0, "site": 2}
        assert len(sent) == 1 and sent[0].to == "u1@example.test" and "8:00 pm IST" in sent[0].text
        assert "WhatsApp" not in sent[0].text
        ov = await SV.overview(db, "u1", START - timedelta(minutes=8))
        assert ov["alert"]["text"].startswith("Your contest starts at") and ov["alert"]["contest"] == CID
        assert (await SV.overview(db, "u5", START - timedelta(minutes=8)))["alert"] is None  # not registered

    run(go())


def test_download_my_data_and_erase(env):
    db, _ = env

    async def go():
        await people(db)
        c = await published(db, START - timedelta(days=2))
        pa = (await SV.problems_of(db, CID))[0]["_id"]
        await SV.register(db, CID, "u1", anonymous=True, at=START - timedelta(hours=1))
        await SV.register(db, CID, "u2", at=START - timedelta(hours=1))
        await SV.submit(db, CID, pa, "u1", "python", COPIED, at=START + timedelta(minutes=5))
        await SV.submit(db, CID, pa, "u2", "python", COPIED, at=START + timedelta(minutes=6))
        await SV.finalise(db, c, END + RU.FINAL_AFTER)
        exp = await SV.export(db, "u1")
        assert exp["registrations"][0]["anonymous"] is True and exp["submissions"][0]["code"] == COPIED
        assert exp["results"][0]["rank"] == 1 and exp["copyCheckFlags"][0]["similarity"] == 1.0
        assert "u2" not in text(exp["copyCheckFlags"])  # the other person on a flag is not named
        assert "choice" not in exp["submissions"][0]
        # later kinds (C2's sprint) store a "choice" on submission rows and more honesty counts on the registration
        await db[CONTEST_SUBMISSIONS].insert_one(
            {"contest_id": "aptitude-x", "user_id": "u1", "pid": "q1", "choice": "B", "verdict": "accepted", "at": END}
        )
        await db[CONTEST_REGISTRATIONS].update_one(
            {"_id": f"{CID}:u1"}, {"$set": {"honesty": {"tab": 2, "fullscreen": 1, "copy": 3}}}
        )
        exp = await SV.export(db, "u1")
        assert exp["submissions"][-1]["choice"] == "B"
        assert exp["registrations"][0]["honesty"] == {"tab": 2, "fullscreen": 1, "copy": 3}
        gone = await SV.erase(db, "u1")
        assert gone == {"contest_registrations": 1, "contest_submissions": 2, "contest_entries": 1, "contest_flags": 1}
        assert await SV.export(db, "u1") == {
            "registrations": [],
            "submissions": [],
            "results": [],
            "copyCheckFlags": [],
        }
        assert await db[CONTEST_ENTRIES].find_one({"_id": f"{CID}:u2"})  # others' rows stay

    run(go())


def test_retention_schedule_lists_every_new_collection():
    from app.trust import retention as R

    for key, coll in (("contest_registrations", CONTEST_REGISTRATIONS), ("contest_submissions", CONTEST_SUBMISSIONS),
                      ("contest_entries", CONTEST_ENTRIES), ("contest_flags", CONTEST_FLAGS)):  # fmt: skip
        assert R.TYPES[key].collection == coll and R.TYPES[key].note
    assert R.TYPES["contest_flags"].user_field == "users"


# ---------- C3: the contest rating and badges from finalise ----------


async def _three_solve(db, cid=CID):
    """u1, u2 and u3 register and solve problem A at different times (short code: no copy-check flag)."""
    pa = (await SV.problems_of(db, cid))[0]["_id"]
    for i, uid in enumerate(("u1", "u2", "u3")):
        await SV.register(db, cid, uid, at=START - timedelta(hours=1))
        await SV.submit(db, cid, pa, uid, "python", f"print({i}) # RIGHT", at=START + timedelta(minutes=5 + i))


def test_finalise_rates_the_contest_once(env):
    from app.contests import rating as RT
    from app.core.db import CONTEST_RATING_HISTORY, CONTEST_RATINGS

    db, _ = env

    async def go():
        await people(db)
        c = await published(db, START - timedelta(days=2))
        await _three_solve(db)
        out = await SV.finalise(db, c, END + RU.FINAL_AFTER)
        assert out["ranked"] == 3 and out["flags"] == 0 and out["rated"] == 3
        c = await db[CONTESTS].find_one({"_id": CID})
        assert c["rating"]["at"] and c["rating"]["rated"] is True and c["rating"]["people"] == 3
        ratings = {d["_id"]: d async for d in db[CONTEST_RATINGS].find({})}
        assert set(ratings) == {"u1", "u2", "u3"} and all(d["contests"] == 1 for d in ratings.values())
        assert ratings["u1"]["rating"] > 1200 > ratings["u3"]["rating"]  # u1 solved first
        assert await db[CONTEST_RATING_HISTORY].count_documents({"contest_id": CID}) == 3
        before = {u: d["rating"] for u, d in ratings.items()}
        # idempotent: finalise never runs twice, and on_final / catch_up again change nothing
        assert await SV.finalise(db, c, END + timedelta(hours=1)) == {}
        assert (await RT.on_final(db, CID))["skipped"] == "done"
        assert await RT.catch_up(db) == 0
        assert {d["_id"]: d["rating"] async for d in db[CONTEST_RATINGS].find({})} == before

    run(go())


def test_finalise_rating_waits_for_the_copy_check_then_goes_after_the_review(env):
    from app.core.db import CONTEST_RATINGS

    db, _ = env

    async def go():
        await people(db)
        c = await published(db, START - timedelta(days=2))
        pa = (await SV.problems_of(db, CID))[0]["_id"]
        for uid in ("u1", "u2", "u3"):
            await SV.register(db, CID, uid, at=START - timedelta(hours=1))
        renamed = COPIED.replace("rides", "count").replace("bal", "money").replace("fare", "cost")
        await SV.submit(db, CID, pa, "u1", "python", COPIED, at=START + timedelta(minutes=5))
        await SV.submit(db, CID, pa, "u2", "python", renamed, at=START + timedelta(minutes=6))
        await SV.submit(db, CID, pa, "u3", "python", "print(1) # RIGHT", at=START + timedelta(minutes=7))
        out = await SV.finalise(db, c, END + RU.FINAL_AFTER)
        assert out["flags"] == 1 and out["rated"] == 0
        assert not await db[CONTEST_RATINGS].find_one({}) and "rating" not in await db[CONTESTS].find_one({"_id": CID})
        f = await db[CONTEST_FLAGS].find_one({"contest_id": CID, "state": "open"})
        await SV.decide_flag(db, f["_id"], "disqualify:u2", "Same code as u1, copied during the contest", "admin1")
        ratings = {d["_id"]: d async for d in db[CONTEST_RATINGS].find({})}
        assert set(ratings) == {"u1", "u3"}  # rated right after the review, without the disqualified entry
        assert (await db[CONTESTS].find_one({"_id": CID}))["rating"]["people"] == 2

    run(go())


def test_finalise_skips_unrated_kinds(env, monkeypatch):
    from dataclasses import replace

    from app.contests import kinds as K
    from app.core.db import CONTEST_RATINGS

    db, _ = env
    monkeypatch.setitem(
        K.KINDS, "coding", replace(K.KINDS["coding"], extra={**K.KINDS["coding"].extra, "rated": False})
    )
    assert K.KINDS["coding"].rated is False

    async def go():
        await people(db)
        c = await published(db, START - timedelta(days=2))
        await _three_solve(db)
        out = await SV.finalise(db, c, END + RU.FINAL_AFTER)
        assert out["ranked"] == 3 and out["rated"] == 0
        assert not await db[CONTEST_RATINGS].find_one({})
        assert (await db[CONTESTS].find_one({"_id": CID}))["rating"]["rated"] is False  # marked: catch_up leaves it

    run(go())


def test_non_public_contests_are_never_rated_badged_or_archived(env):
    """A college / org contest (org_id set) that becomes final: no rating, no badges, no marker, not in the archive."""
    from app.contests import rating as RT
    from app.contests import record as REC
    from app.core.db import CONTEST_BADGES, CONTEST_RATING_HISTORY, CONTEST_RATINGS

    db, _ = env

    async def go():
        await people(db)
        c = await published(db, START - timedelta(days=2))
        await db[CONTESTS].update_one({"_id": CID}, {"$set": {"org_id": "org1"}})
        c = await db[CONTESTS].find_one({"_id": CID})
        assert not RU.is_public(c)
        # the generic routes refuse it, so nobody can take part; write the final rows straight in instead
        for i, uid in enumerate(("u1", "u2", "u3")):
            await db[CONTEST_ENTRIES].insert_one({"_id": f"{CID}:{uid}", "contest_id": CID, "user_id": uid,
                                                  "rank": i + 1, "score": 9 - i, "solved": 1, "time": 60 + i})  # fmt: skip
        await db[CONTESTS].update_one({"_id": CID}, {"$set": {"status": "final"}})
        assert (await RT.on_final(db, CID))["skipped"] == "not_public"
        assert await RT.catch_up(db) == 0
        for coll in (CONTEST_RATINGS, CONTEST_RATING_HISTORY, CONTEST_BADGES):
            assert not await db[coll].find_one({})
        assert "rating" not in await db[CONTESTS].find_one({"_id": CID})
        rows, more = await REC.past(db, "u1")
        assert rows == [] and not more
        # a draft is never final, so never rated or archived either
        await db[CONTESTS].insert_one({**c, "_id": "draft-1", "org_id": None, "status": "draft"})
        assert (await RT.on_final(db, "draft-1"))["skipped"] == "not_final"
        assert (await REC.past(db, "u1"))[0] == []

    run(go())
