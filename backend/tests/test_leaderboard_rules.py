"""Leaderboards with no database (runs with `pytest --noconftest`): the IST periods (ISO week from Monday, month, all
time, the last 30 days, last week for the snapshot), ranking with ties (1, 2, 2, 4) and filters, the 20-active
minimum and the average per active student, hidden people left out before ranking, only verified members who joined
with consent, rows limited to name, college, branch and year, and the weekly snapshot. The loading code
(app/social/leaderboards.py) runs on a small in-memory stand-in for MongoDB. Fake people and data only."""

import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.core.db import FRIEND_BLOCKS, LEADERBOARD_WEEKS, MEMBERSHIPS, ORGANIZATIONS, POINTS_DAYS, USERS
from app.core.time import IST
from app.social import leaderboards as LB
from app.social import ranking as RK
from app.social.ranking import Entry, Filters
from tests.points_fakedb import Coll, Cursor, FakeDB, _get, _match


def ist(day: str, hh: int = 10, mm: int = 0, ss: int = 0) -> datetime:
    y, m, d = (int(x) for x in day.split("-"))
    return datetime(y, m, d, hh, mm, ss, tzinfo=IST).astimezone(UTC)


def e(uid, name, branch="Computer Science (CSE)", year=2027, college="Fake Engineering College"):
    return Entry(uid=uid, name=name, college=college, branch=branch, year=year)


# ---------- periods (IST) ----------


def test_week_starts_on_monday_in_ist():
    # Sunday 23:59:59 IST is still last week; one second later (Monday 00:00 IST, Sunday 18:30 UTC) a new week starts
    sun = RK.today_ist(ist("2026-12-06", 23, 59, 59))
    mon = RK.today_ist(datetime(2026, 12, 6, 18, 30, tzinfo=UTC))
    assert sun == "2026-12-06" and mon == "2026-12-07"
    assert RK.period("week", sun) == RK.Period("week", "2026-11-30", "2026-12-06")
    assert RK.period("week", mon) == RK.Period("week", "2026-12-07", "2026-12-07")
    assert RK.period("week", "2026-12-10").start == "2026-12-07"


def test_month_all_time_and_30_days():
    assert RK.period("month", "2026-12-08") == RK.Period("month", "2026-12-01", "2026-12-08")
    assert RK.period("month", RK.today_ist(datetime(2026, 11, 30, 19, 0, tzinfo=UTC))).start == "2026-12-01"
    assert RK.period("all", "2026-12-08") == RK.Period("all", None, "2026-12-08")
    assert RK.last_days("2026-12-08") == RK.Period("days", "2026-11-09", "2026-12-08")  # 30 days, today included
    with pytest.raises(ValueError):
        RK.period("year", "2026-12-08")


def test_previous_week_and_custom_period():
    assert RK.previous_week("2026-12-07") == RK.Period("week", "2026-11-30", "2026-12-06")  # Monday: last week
    assert RK.previous_week("2026-12-13") == RK.Period("week", "2026-11-30", "2026-12-06")  # Sunday: still that one
    assert RK.custom("2026-12-01", "2026-12-03").kind == "custom"  # a contest's own dates
    with pytest.raises(ValueError):
        RK.custom("2026-12-04", "2026-12-03")


# ---------- ranking ----------


def test_ranks_share_ties_and_skip():
    es = [e("u1", "Asha"), e("u2", "Ravi"), e("u3", "Kiran"), e("u4", "Divya"), e("u5", "Zero")]
    pts = {"u1": 50, "u2": 30, "u3": 30, "u4": 10, "u5": 0}
    rows = RK.rank(es, pts)
    assert [(r["rank"], r["entry"].name, r["points"]) for r in rows] == [
        (1, "Asha", 50),
        (2, "Kiran", 30),  # a tie is ordered by name
        (2, "Ravi", 30),
        (4, "Divya", 10),
    ]  # 0 points: not ranked


def test_filters_rank_within_the_filter():
    es = [e("u1", "Asha", year=2027), e("u2", "Ravi", branch="Mechanical", year=2027), e("u3", "Kiran", year=2028)]
    pts = {"u1": 10, "u2": 40, "u3": 20}
    cse = RK.rank(es, pts, Filters(branch="Computer Science (CSE)"))
    assert [(r["rank"], r["entry"].uid) for r in cse] == [(1, "u3"), (2, "u1")]
    y27 = RK.rank(es, pts, Filters(year=2027))
    assert [(r["rank"], r["entry"].uid) for r in y27] == [(1, "u2"), (2, "u1")]
    assert RK.choices(es) == {"branches": ["Computer Science (CSE)", "Mechanical"], "years": [2027, 2028]}


def test_own_row_pinned_with_or_without_a_rank():
    es = [e("u1", "Asha"), e("u2", "Ravi"), e("u3", "Kiran")]
    pts = {"u1": 50, "u2": 30, "u3": 20}
    b = RK.board(es, pts, me="u3", top=2)
    assert [r["name"] for r in b["rows"]] == ["Asha", "Ravi"] and b["total"] == 3
    assert b["me"] == {"rank": 3, "name": "Kiran", "college": "Fake Engineering College",
                       "branch": "Computer Science (CSE)", "year": 2027, "points": 20, "me": True}  # fmt: skip
    # hidden from the board (not an entry): pinned for me only, without a rank
    hidden = RK.board(es, pts, me="u9", me_entry=e("u9", "Sai"), me_points=70)
    assert hidden["me"]["rank"] is None and hidden["me"]["points"] == 70 and hidden["total"] == 3
    assert all(not r["me"] for r in hidden["rows"])


def test_blocked_people_are_left_out_of_my_rows_and_ranks_stay():
    es = [e("u1", "Asha"), e("u2", "Ravi"), e("u3", "Kiran")]
    b = RK.board(es, {"u1": 50, "u2": 30, "u3": 20}, me="u3", hide={"u2"})
    assert [(r["rank"], r["name"]) for r in b["rows"]] == [(1, "Asha"), (3, "Kiran")]


def test_rows_show_only_name_college_branch_and_year():
    m = member("u1")
    u = {"_id": "u1", "name": " Asha Rao ", "email": "asha@example.com", "phone": "+919999999999", "photo": "x.jpg",
         "role": "customer", "leaderboard_show": True}  # fmt: skip
    es = RK.entries([m], {"u1": u}, "Fake Engineering College")
    row = RK.board(es, {"u1": 12})["rows"][0]
    assert set(row) == RK.ROW_FIELDS == {"rank", "name", "college", "branch", "year", "points", "me"}
    assert {k: row[k] for k in ("name", "college", "branch", "year")} == {
        "name": "Asha Rao",
        "college": "Fake Engineering College",
        "branch": "Computer Science (CSE)",
        "year": 2027,
    }
    assert "u1" not in str(row) and "example.com" not in str(row)


# ---------- who is on a board ----------


def member(uid, org="org-1", **kw):
    base = {"_id": f"m-{uid}", "user_id": uid, "org_id": org, "group_id": f"g-{org}", "left_at": None,
            "consent": {"given": True}, "approval": "approved",
            "college": {"method": "domain", "status": "verified", "branch": "Computer Science (CSE)",
                        "year": 2027}}  # fmt: skip
    return {**base, **kw}


def user(uid, name, show=True, **kw):
    return {"_id": uid, "name": name, "role": "customer", "deleted_at": None, "disabled_at": None,
            "leaderboard_show": show, **kw}  # fmt: skip


def test_only_verified_members_who_consented():
    ok = member("u1")
    assert RK.eligible_member(ok)
    assert not RK.eligible_member(member("u2", consent={"given": False}))
    assert not RK.eligible_member(member("u3", consent=None))
    assert not RK.eligible_member(member("u4", college={"method": "list", "status": "unverified"}))
    assert not RK.eligible_member(member("u5", college=None))  # joined with a group code: never checked
    assert not RK.eligible_member(member("u6", approval="pending"))
    assert not RK.eligible_member(member("u7", left_at=ist("2026-12-01")))


def test_hidden_people_and_closed_accounts_are_never_entries():
    ms = [member(u) for u in ("u1", "u2", "u3", "u4", "u5")]
    users = {
        "u1": user("u1", "Asha"),
        "u2": user("u2", "Ravi", show=False),  # "Hide me from leaderboards" on
        "u3": {k: v for k, v in user("u3", "Kiran").items() if k != "leaderboard_show"},  # never chose: hidden
        "u4": user("u4", "Divya", deleted_at=ist("2026-12-01")),
        "u5": user("u5", "Expert", role="expert"),
    }
    assert [x.uid for x in RK.entries(ms, users, "Fake College")] == ["u1"]
    assert RK.SHOW_DEFAULT is False and not RK.shown({}) and not RK.shown(None)
    # hidden people are left out before ranking: the rank others see never counts them
    rows = RK.rank(RK.entries(ms, users, "Fake College"), {"u1": 5, "u2": 900})
    assert [(r["rank"], r["entry"].uid) for r in rows] == [(1, "u1")]


# ---------- all colleges ----------


def test_average_per_active_student_and_the_20_minimum():
    days = {f"a{i}": {"points": 10 * (i + 1), "count": 1} for i in range(20)}  # 20 active: 10..200, average 105
    days.update({f"b{i}": {"points": 50, "count": 2} for i in range(19)})  # 19 active: not ranked
    days["a-idle"] = {"points": 0, "count": 0}
    members = {"org-a": [*(f"a{i}" for i in range(20)), "a-idle", "a-none"], "org-b": [f"b{i}" for i in range(19)]}
    stats = RK.college_stats(members, days)
    assert stats["org-a"] == {"active": 20, "points": 2100, "average": 105.0}  # idle and absent members don't count
    assert stats["org-b"]["active"] == 19 and stats["org-b"]["average"] == 50.0
    names = {"org-a": "Alpha College", "org-b": "Beta College"}
    ranked = RK.rank_colleges(stats, names)
    assert [(r["rank"], r["college"]) for r in ranked] == [(1, "Alpha College")]
    assert RK.my_college(stats, ranked, "org-b", "Beta College") == {
        "rank": None, "college": "Beta College", "active": 19, "average": 50.0, "needed": 1}  # fmt: skip
    assert RK.my_college(stats, ranked, "org-a", "Alpha College")["rank"] == 1
    assert set(RK.college_out(ranked[0])) == {"rank", "college", "active", "average"}


def test_colleges_with_equal_averages_share_a_rank():
    stats = {o: {"active": 20 + i, "points": 0, "average": avg} for i, (o, avg) in enumerate(
        [("o1", 40.0), ("o2", 40.0), ("o3", 12.5)])}  # fmt: skip
    ranked = RK.rank_colleges(stats, {"o1": "One", "o2": "Two", "o3": "Three"})
    assert [(r["rank"], r["college"]) for r in ranked] == [(1, "Two"), (1, "One"), (3, "Three")]  # more active first


# ---------- the weekly snapshot ----------


def test_snapshot_keeps_the_top_of_each_college_and_the_all_colleges_ranking():
    week = RK.previous_week("2026-12-08")
    boards = {"org-1": [e(f"u{i}", f"Student {i:02d}") for i in range(15)], "org-2": [e("x1", "Nobody")]}
    pts = {f"u{i}": 100 - i for i in range(15)}
    cols = [{"rank": 1, "orgId": "org-1", "college": "Fake College", "active": 25, "average": 30.0}]
    at = ist("2026-12-07", 1)
    docs = RK.snapshot_docs(week, boards, pts, cols, at)
    assert [d["_id"] for d in docs] == ["college:org-1:2026-11-30", "colleges:2026-11-30"]  # no points: no doc
    rows = docs[0]["rows"]
    assert len(rows) == RK.SNAPSHOT_TOP and rows[0] == {"user_id": "u0", "rank": 1, "name": "Student 00",
        "college": "Fake Engineering College", "branch": "Computer Science (CSE)", "year": 2027,
        "points": 100}  # fmt: skip
    assert docs[1]["colleges"] == cols and docs[1]["week"] == "2026-11-30" and docs[1]["end"] == "2026-12-06"
    # shown later: only people still on the board, never the id
    shown = RK.snapshot_rows(docs[0], {"u1", "u2"}, me="u2")
    assert [r["name"] for r in shown] == ["Student 01", "Student 02"] and shown[1]["me"] is True
    assert all("user_id" not in r for r in shown)


# ---------- loading (leaderboards.py on an in-memory stand-in) ----------


class Coll2(Coll):
    """Adds what the leaderboard code uses: $ne / $nin, to_list, aggregate ($match + $group $sum), replace_one,
    update_many with $set / $pull, delete_many, $or with $in on _id."""

    def find(self, q=None, projection=None):
        return Cursor2([d for d in self.docs.values() if match(d, q or {})])

    async def find_one(self, q, projection=None):
        for d in self.docs.values():
            if match(d, q):
                return dict(d)
        return None

    async def aggregate(self, pipeline):
        docs = list(self.docs.values())
        for st in pipeline:
            if "$match" in st:
                docs = [d for d in docs if match(d, st["$match"])]
            elif "$group" in st:
                g = st["$group"]
                out: dict = {}
                for d in docs:
                    k = _get(d, g["_id"][1:])
                    row = out.setdefault(k, {"_id": k, **{f: 0 for f in g if f != "_id"}})
                    for f, spec in g.items():
                        if f != "_id":
                            row[f] += _get(d, spec["$sum"][1:]) or 0
                docs = list(out.values())
        return Cursor2(docs)

    async def replace_one(self, q, doc, upsert=False):
        self.docs[doc["_id"]] = dict(doc)

    async def update_one(self, q, upd, upsert=False):
        return await super().update_one({k: v for k, v in q.items()}, upd, upsert)

    async def update_many(self, q, upd):
        n = 0
        for d in self.docs.values():
            if match(d, q):
                for k, v in (upd.get("$pull") or {}).items():
                    d[k] = [x for x in d.get(k) or [] if not match(x, v)]
                n += 1
        return SimpleNamespace(modified_count=n)

    async def insert_many(self, docs):
        for d in docs:
            await self.insert_one(d)


class Cursor2(Cursor):
    async def to_list(self, n=None):
        return [dict(d) for d in self.docs]

    def sort(self, key, direction=1):
        self.docs.sort(key=lambda d: _get(d, key) or "", reverse=direction < 0)
        return self


def match(doc, q):
    plain = {}
    for k, want in q.items():
        if k == "$or":
            if not any(match(doc, s) for s in want):
                return False
            continue
        if k.startswith("rows."):  # an array of sub-documents
            if not any(_get(r, k[5:]) == want for r in doc.get("rows") or []):
                return False
            continue
        if isinstance(want, dict) and ("$ne" in want or "$nin" in want):
            have = _get(doc, k)
            if "$ne" in want and have == want["$ne"]:
                return False
            if "$nin" in want and have in want["$nin"]:
                return False
            continue
        plain[k] = want
    return _match(doc, plain)


class DB2(FakeDB):
    def __getitem__(self, name):
        return self.colls.setdefault(name, Coll2())


TODAY = "2026-12-08"


async def seed(db, n=3, org="org-1"):
    await db[ORGANIZATIONS].insert_one({"_id": org, "type": "college", "name": "Fake Engineering College",
                                        "status": "active"})  # fmt: skip
    for i in range(n):
        uid = f"{org}-u{i}"
        await db[USERS].insert_one(user(uid, f"Student {i}"))
        await db[MEMBERSHIPS].insert_one(member(uid, org))
        await db[POINTS_DAYS].insert_one({"_id": f"{uid}:{TODAY}", "user_id": uid, "day": TODAY,
                                          "points": 10 * (i + 1), "count": 1})  # fmt: skip


def auth(uid, name):
    return SimpleNamespace(user=SimpleNamespace(id=uid, name=name))


def run(coro):
    LB.forget()
    return asyncio.run(coro)


def test_my_board_end_to_end_on_a_fake_db(monkeypatch):
    monkeypatch.setattr(LB, "now", lambda: ist(TODAY, 12))

    async def go():
        db = DB2()
        await seed(db, 3)
        # an unverified member and a hidden member of the same college, a member of another college
        await db[USERS].insert_many([user("pick", "Picked From List"), user("shy", "Shy Student", show=False)])
        await db[MEMBERSHIPS].insert_many([member("pick", college={"status": "unverified"}), member("shy")])
        await db[POINTS_DAYS].insert_one({"_id": "shy:d", "user_id": "shy", "day": TODAY, "points": 500, "count": 9})
        me = await LB.my_board(auth("org-1-u0", "Student 0"), db, period="week", branch=None, year=None)
        assert me["state"] == "ok" and me["college"]["name"] == "Fake Engineering College"
        assert [(r["rank"], r["name"]) for r in me["rows"]] == [(1, "Student 2"), (2, "Student 1"), (3, "Student 0")]
        assert me["me"]["rank"] == 3 and me["me"]["me"] is True and me["hidden"] is False
        assert all(set(r) == RK.ROW_FIELDS for r in me["rows"])
        shy = await LB.my_board(auth("shy", "Shy Student"), db, period="week", branch=None, year=None)
        assert shy["hidden"] is True and shy["me"]["rank"] is None and shy["me"]["points"] == 500
        assert "Shy Student" not in [r["name"] for r in shy["rows"]]
        pick = await LB.my_board(auth("pick", "Picked From List"), db, period="week", branch=None, year=None)
        assert pick["state"] == "unverified" and pick["rows"] == []  # names only for verified members
        none = await LB.my_board(auth("nobody", "No College"), db, period="week", branch=None, year=None)
        assert none["state"] == "no_college"
        # a block either way: out of my rows, ranks unchanged
        await db[FRIEND_BLOCKS].insert_one({"_id": "org-1-u1:org-1-u0", "blocker": "org-1-u1", "blocked": "org-1-u0"})
        LB.forget()
        me = await LB.my_board(auth("org-1-u0", "Student 0"), db, period="week", branch=None, year=None)
        assert [(r["rank"], r["name"]) for r in me["rows"]] == [(1, "Student 2"), (3, "Student 0")]
        # hiding myself: off the board for others at once (also from this server's cache)
        await LB.save_settings(LB.SettingsIn(hidden=True), auth("org-1-u2", "Student 2"), db)
        me = await LB.my_board(auth("org-1-u0", "Student 0"), db, period="week", branch=None, year=None)
        assert [r["name"] for r in me["rows"]] == ["Student 0"] and me["me"]["rank"] == 2
        assert (await db[USERS].find_one({"_id": "org-1-u2"}))["leaderboard_consent"]["given"] is False

    run(go())


def test_weekly_snapshot_export_and_erase_on_a_fake_db(monkeypatch):
    async def go():
        db = DB2()
        await seed(db, 25)
        week = RK.Period("week", "2026-12-07", "2026-12-13")
        n = await LB.snapshot(db, week, ist("2026-12-14", 1))
        assert n == 2
        doc = await db[LEADERBOARD_WEEKS].find_one({"_id": "college:org-1:2026-12-07"})
        assert len(doc["rows"]) == RK.SNAPSHOT_TOP and doc["rows"][0]["name"] == "Student 24"
        allc = await db[LEADERBOARD_WEEKS].find_one({"_id": "colleges:2026-12-07"})
        assert allc["colleges"][0]["college"] == "Fake Engineering College" and allc["colleges"][0]["active"] == 25
        exp = await LB.export(db, "org-1-u24")
        assert exp["weeklySnapshots"] == [{"week": "2026-12-07", "end": "2026-12-13", "rank": 1, "points": 250,
            "name": "Student 24", "college": "Fake Engineering College", "branch": "Computer Science (CSE)",
            "year": 2027}]  # fmt: skip
        assert exp["hiddenFromLeaderboards"] is False
        assert (await LB.erase(db, "org-1-u24")) == {"leaderboard_weeks": 1}
        doc = await db[LEADERBOARD_WEEKS].find_one({"_id": "college:org-1:2026-12-07"})
        assert "org-1-u24" not in [r["user_id"] for r in doc["rows"]]
        assert (await LB.export(db, "org-1-u24"))["weeklySnapshots"] == []

    run(go())


def test_all_colleges_on_a_fake_db(monkeypatch):
    monkeypatch.setattr(LB, "now", lambda: ist(TODAY, 12))

    async def go():
        db = DB2()
        await seed(db, 20, "org-a")
        await seed(db, 5, "org-b")
        out = await LB.colleges(auth("org-b-u0", "Student 0"), db)
        assert [(r["rank"], r["active"], r["average"]) for r in out["rows"]] == [(1, 20, 105.0)]
        assert out["mine"]["rank"] is None and out["mine"]["needed"] == 15 and out["minActive"] == 20

    run(go())
