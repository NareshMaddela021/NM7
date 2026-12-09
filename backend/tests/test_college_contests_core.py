"""College contests (C4) inside C1's core, on the in-memory stand-in for MongoDB (runs with `pytest --noconftest`):
C1's automation pass finalises a college contest (final rows, 0 activity points, never rated) and never makes a
college draft by itself; C1's generic contest routes refuse a college contest (404, as if it didn't exist) and leave
it out of the public "contest" board; the reminder email links to the college contest pages. Fake people and data
only (the problems are tests/contest_problems.py's fakes)."""

from datetime import timedelta

import pytest

from app.contests import board as B
from app.contests import college as CC
from app.contests import kinds as K
from app.contests import rules as RU
from app.contests import service as SV
from app.core.db import (
    CONTEST_ENTRIES,
    CONTEST_PROBLEMS,
    CONTEST_REGISTRATIONS,
    CONTEST_SUBMISSIONS,
    CONTESTS,
    POINTS_LEDGER,
)
from app.core.errors import ApiError
from app.social.ranking import Scope
from tests.test_contest_flow import CID, COPIED, END, START, env, people, published, run  # noqa: F401

COL = "college-cc1"


async def college_contest(db):
    """A published college contest of org1 (people() makes u1..u5 verified, consenting members) with C1's fake
    problems, u1 and u2 registered, u1 solved one problem and u2 got one wrong."""
    c = await published(db, START - timedelta(days=3))
    await db[CONTESTS].insert_one({**c, "_id": COL, "kind": CC.KEY, "audience": "college", "org_id": "org1",
                                   "group_ids": None, "format": "coding", "source": "coding", "auto": False,
                                   "title": "Mid-sem coding contest"})  # fmt: skip
    probs = await SV.problems_of(db, CID)
    for p in probs:
        await db[CONTEST_PROBLEMS].insert_one({**p, "_id": f"{COL}:{p['_id']}", "contest_id": COL})
    for uid in ("u1", "u2"):
        await db[CONTEST_REGISTRATIONS].insert_one({"_id": f"{COL}:{uid}", "contest_id": COL, "user_id": uid,
                                                    "anonymous": False, "at": START - timedelta(days=1),
                                                    "honesty": {"tab": 0, "fullscreen": 0}})  # fmt: skip
    pid = f"{COL}:{probs[0]['_id']}"
    for i, (uid, verdict) in enumerate((("u1", "accepted"), ("u2", "wrong_answer"))):
        await db[CONTEST_SUBMISSIONS].insert_one({"_id": f"s{i}", "contest_id": COL, "user_id": uid, "pid": pid,
                                                  "language": "python", "code": "x", "verdict": verdict, "passed": 0,
                                                  "total": 1, "at": START + timedelta(minutes=10 + i),
                                                  "practice": False})  # fmt: skip
    return await db[CONTESTS].find_one({"_id": COL}), pid


def test_the_college_kind_in_the_core():
    k = K.get(CC.KEY)
    assert k.audience == "college" and k.schedule is None and k not in K.weekly()
    assert k.rated is False and k.points_for(1, 50, 20) == 0
    assert not RU.is_public({"kind": CC.KEY}) and CC.KEY not in RU.public_kinds()


def test_the_automation_pass_finalises_college_contests_with_no_points_and_makes_none(env):  # noqa: F811
    db, _ = env

    async def go():
        await people(db)
        await college_contest(db)
        # the weekly contest's next draft is made; a college draft never is
        for days in (0, 3, 7, 14):
            await SV.ensure_weekly(db, START + timedelta(days=days))
        assert await db[CONTESTS].count_documents({"kind": CC.KEY}) == 1
        assert await db[CONTESTS].count_documents({"kind": CC.KEY, "auto": True}) == 0
        # before FINAL_AFTER: still worked out live
        await SV.pass_(db, None, END + timedelta(minutes=5))
        assert (await db[CONTESTS].find_one({"_id": COL}))["status"] == "published"
        await SV.pass_(db, None, END + RU.FINAL_AFTER)
        c = await db[CONTESTS].find_one({"_id": COL})
        assert c["status"] == "final" and c["ranked"] == 2
        rows = {e["user_id"]: e async for e in db[CONTEST_ENTRIES].find({"contest_id": COL})}
        assert rows["u1"]["rank"] == 1 and rows["u1"]["score"] > 0 and rows["u2"]["rank"] == 2
        assert all(e["want"] == 0 and e["points"] == 0 for e in rows.values())
        assert await db[POINTS_LEDGER].count_documents({"ref": COL}) == 0
        assert await db[POINTS_LEDGER].count_documents({"source": "contest", "meta.contest": COL}) == 0
        # the coordinator's results then come from the stored final rows
        ranked, _ = await B.standings(db, c)
        assert [r["result"].uid for r in ranked] == ["u1", "u2"]

    run(go())


def test_generic_routes_refuse_a_college_contest(env):  # noqa: F811
    db, _ = env

    async def go():
        await people(db)
        c, pid = await college_contest(db)
        live, later = START + timedelta(minutes=5), END + timedelta(days=1)
        for call in (
            SV.detail(db, COL, "u1", live),
            SV.register(db, COL, "u3", at=START - timedelta(days=1)),
            SV.unregister(db, COL, "u1", START - timedelta(days=1)),
            SV.set_anonymous(db, COL, "u1", True),
            SV.honesty(db, COL, "u1", "tab", live),
            SV.problem(db, COL, pid, "u1", live),
            SV.run(db, COL, pid, "u1", "python", COPIED, live),
            SV.submit(db, COL, pid, "u1", "python", COPIED, "contest", live),
            SV.submit(db, COL, pid, "u1", "python", COPIED, "practice", later),
            SV.board(db, COL, "u1", later),
            SV.share_line(db, COL, "u1"),
        ):
            with pytest.raises(ApiError) as e:
                await call
            assert e.value.status == 404
        assert await B.contest_entries(db, COL) == []
        assert await B.contest_points(db, ["u1"], B.period_of(c), Scope("contest", COL)) == {}
        for at in (START - timedelta(days=3), live, later):
            assert COL not in str(await SV.overview(db, "u1", at))
        # nothing was written through the generic routes
        assert await db[CONTEST_SUBMISSIONS].count_documents({"contest_id": COL}) == 2
        assert await db[CONTEST_REGISTRATIONS].count_documents({"contest_id": COL}) == 2

    run(go())


def test_reminder_email_links_to_the_college_contest_pages(env, monkeypatch):  # noqa: F811
    from types import SimpleNamespace

    db, _ = env
    monkeypatch.setattr(SV, "get_settings", lambda: SimpleNamespace(site_url="https://nm7.example"))

    async def go():
        await people(db)
        c, _ = await college_contest(db)
        u = {"email": "u1@example.test", "name": "Asha Rao"}
        assert f"/me/practice/college-contests/{COL}" in SV.reminder_email(u, c).text
        weekly = await db[CONTESTS].find_one({"_id": CID})
        assert f"/me/practice/contests/{CID}" in SV.reminder_email(u, weekly).text

    run(go())


def test_a_counted_submit_shows_on_the_live_board_at_once(env, monkeypatch):  # noqa: F811
    """The live board is kept in memory (board.LIVE_TTL): a student who opened the contest page while live, then
    submitted, must find their own row at once, and so must the coordinator's results (CI's 'board is None' and
    'rows == []' after the merge with C1's cached board)."""
    from types import SimpleNamespace

    from app.college import contests as CCR
    from app.core.db import ORGANIZATIONS
    from tests.test_contest_flow import Sandbox

    db, _ = env
    clock = {"at": START - timedelta(days=1)}
    monkeypatch.setattr(CCR, "now", lambda: clock["at"])

    async def judge(db_, uid):
        return CCR.SR.Judge(Sandbox())

    monkeypatch.setattr(CCR, "_judge", judge)

    def auth(uid):
        return SimpleNamespace(user=SimpleNamespace(id=uid))

    async def go():
        await people(db)
        await db[ORGANIZATIONS].update_one({"_id": "org1"}, {"$set": {"features": {CCR.FEATURE: True}}})
        c, pid = await college_contest(db)
        assert (await CCR.register(db, auth("u3"), COL, CCR.RegisterIn(anonymous=True)))["registered"] is True
        clock["at"] = START + timedelta(minutes=20)
        d = await CCR.my_contest(db, auth("u3"), COL)  # opens the page while live: the board is cached
        assert d["phase"] == "live" and d["board"]["me"] is None and d["board"]["total"] == 2
        r = await CCR.submit(db, auth("u3"), COL, CCR.AnswerIn(pid=pid, language="python", code=COPIED))
        assert r["counted"] is True and r["verdict"] == "accepted"
        board = (await CCR.my_contest(db, auth("u3"), COL))["board"]
        assert board["me"] is not None and board["total"] == 3
        ranked, _ = await B.standings(db, c)
        assert sorted(x["result"].uid for x in ranked) == ["u1", "u2", "u3"]
        # after the end: practise-after, never counted, the board stays the same
        clock["at"] = END + timedelta(minutes=1)
        r = await CCR.submit(db, auth("u2"), COL, CCR.AnswerIn(pid=pid, language="python", code=COPIED))
        assert r["counted"] is False
        assert [x["result"].uid for x in (await B.standings(db, c))[0]][-1] == "u2"

    run(go())
