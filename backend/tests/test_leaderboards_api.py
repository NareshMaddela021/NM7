"""Leaderboards (API, with MongoDB): my college's board for verified members who joined with consent and turned off
"Hide me from leaderboards" (on until they do), This week / This month / All time from the points ledger's IST days,
branch and year filters, my own row pinned, rows with only name, college, branch and year, unverified members and
people with no college see no names, blocks, the all-colleges ranking (20 active students at least, average per active
student over 30 days), the weekly snapshot from the automation hook, and DPDP: in "Download my data", erased with the
account, in the retention schedule. The rules themselves are in tests/test_leaderboard_rules.py. Fake people only."""

import pytest

from app.core.db import FRIEND_BLOCKS, LEADERBOARD_WEEKS, MEMBERSHIPS, ORGANIZATIONS, POINTS_DAYS, USERS
from app.core.time import ist_day, now
from app.me.erase import erase_user_data
from app.seek import points_rules as P
from app.social import leaderboards as LB
from app.social import ranking as RK
from app.trust import retention as R
from tests.conftest import signup

URL = "/api/me/leaderboard"
ORG = "org-fake-1"


@pytest.fixture(autouse=True)
def fresh_cache():
    LB.forget()
    yield
    LB.forget()


async def college(db, org=ORG, name="Fake Engineering College"):
    await db[ORGANIZATIONS].insert_one({"_id": org, "type": "college", "name": name, "status": "active"})


async def join(db, uid, org=ORG, status="verified", branch="Computer Science (CSE)", year=2027, consent=True):
    await db[MEMBERSHIPS].insert_one(
        {
            "_id": f"m-{uid}-{org}",
            "user_id": uid,
            "org_id": org,
            "group_id": f"g-{org}",
            "left_at": None,
            "consent": {"given": consent},
            "approval": "approved",
            "college": {"method": "domain" if status == "verified" else "list", "status": status,
                        "branch": branch, "year": year},
        }
    )  # fmt: skip


async def points(db, uid, day, n, count=1):
    await db[POINTS_DAYS].insert_one({"_id": f"{uid}:{day}", "user_id": uid, "day": day, "points": n, "count": count})


async def person(make_client, outbox, db, email, name, *, show=True, **kw):
    c = make_client()
    uid = (await signup(c, outbox, email=email, name=name))["id"]
    await join(db, uid, **kw)
    if show:
        r = await c.put(f"{URL}/settings", json={"hidden": False})
        assert r.status_code == 200 and r.json()["hidden"] is False
    return c, uid


async def test_signed_out_is_refused(client):
    assert (await client.get(URL)).status_code == 401
    assert (await client.get(f"{URL}/colleges")).status_code == 401


async def test_college_board_periods_filters_and_own_row(make_client, outbox, db):
    await college(db)
    today = ist_day()
    a, ua = await person(make_client, outbox, db, "asha@example.com", "Asha Rao")
    b, ub = await person(make_client, outbox, db, "ravi@example.com", "Ravi Kumar", branch="Mechanical")
    c, uc = await person(make_client, outbox, db, "kiran@example.com", "Kiran Das", year=2028)
    await points(db, ua, today, 30)
    await points(db, ub, today, 50)
    await points(db, uc, today, 30)
    old = P.shift(P.monday(today), -40)  # before this month and this week
    await points(db, ua, old, 100)
    d = (await a.get(URL)).json()
    assert d["state"] == "ok" and d["college"]["name"] == "Fake Engineering College" and d["hidden"] is False
    assert [(r["rank"], r["name"]) for r in d["rows"]] == [(1, "Ravi Kumar"), (2, "Asha Rao"), (2, "Kiran Das")]
    assert d["me"]["name"] == "Asha Rao" and d["me"]["rank"] == 2 and d["me"]["me"] is True
    assert all(set(r) == RK.ROW_FIELDS for r in d["rows"])
    assert ua not in str(d) and "asha@example.com" not in str(d)  # no ids or emails, ever
    assert d["start"] == P.monday(today) and d["end"] == today
    allt = (await a.get(URL, params={"period": "all"})).json()
    assert allt["rows"][0]["name"] == "Asha Rao" and allt["rows"][0]["points"] == 130
    cse = (await a.get(URL, params={"branch": "Computer Science (CSE)", "year": "2027"})).json()
    assert [r["name"] for r in cse["rows"]] == ["Asha Rao"] and cse["filters"] == {"branch": "Computer Science (CSE)",
                                                                                   "year": 2027}  # fmt: skip
    mech = (await a.get(URL, params={"branch": "Mechanical"})).json()
    assert [r["name"] for r in mech["rows"]] == ["Ravi Kumar"] and mech["me"]["rank"] is None  # pinned, not ranked
    assert set(d["branches"]) == {"Computer Science (CSE)", "Mechanical"} and d["years"] == [2027, 2028]
    assert (await a.get(URL, params={"period": "year"})).status_code == 422


async def test_hidden_by_default_and_only_verified_consented_members(make_client, outbox, db):
    await college(db)
    today = ist_day()
    a, ua = await person(make_client, outbox, db, "asha@example.com", "Asha Rao")
    s, us = await person(make_client, outbox, db, "sai@example.com", "Sai Varsha", show=False)  # never chose
    p, up = await person(make_client, outbox, db, "pick@example.com", "Picked From List", status="unverified")
    n, un = await person(make_client, outbox, db, "noc@example.com", "No Consent", consent=False)
    for uid, pts in ((ua, 10), (us, 900), (up, 800), (un, 700)):
        await points(db, uid, today, pts)
    d = (await a.get(URL)).json()
    assert [r["name"] for r in d["rows"]] == ["Asha Rao"] and d["rows"][0]["rank"] == 1 and d["total"] == 1
    me = (await s.get(URL)).json()
    assert me["hidden"] is True and me["me"]["rank"] is None and me["me"]["points"] == 900
    assert (await s.get(f"{URL}/settings")).json() == {"hidden": True, "consentText": RK.CONSENT_TEXT}
    unv = (await p.get(URL)).json()
    assert unv["state"] == "unverified" and unv["rows"] == []  # picking from the list never shows names
    assert (await n.get(URL)).json()["state"] == "no_college"
    # turning it on records the consent words; turning it off again takes me off at once
    await s.put(f"{URL}/settings", json={"hidden": False})
    u = await db[USERS].find_one({"_id": us})
    assert u["leaderboard_show"] is True and u["leaderboard_consent"]["text"] == RK.CONSENT_TEXT
    assert (await a.get(URL)).json()["rows"][0]["name"] == "Sai Varsha"
    await s.put(f"{URL}/settings", json={"hidden": True})
    assert [r["name"] for r in (await a.get(URL)).json()["rows"]] == ["Asha Rao"]


async def test_blocked_people_are_left_out(make_client, outbox, db):
    await college(db)
    today = ist_day()
    a, ua = await person(make_client, outbox, db, "asha@example.com", "Asha Rao")
    b, ub = await person(make_client, outbox, db, "ravi@example.com", "Ravi Kumar")
    await points(db, ua, today, 10)
    await points(db, ub, today, 20)
    await db[FRIEND_BLOCKS].insert_one({"_id": f"{ub}:{ua}", "blocker": ub, "blocked": ua, "created_at": now()})
    d = (await a.get(URL)).json()
    assert [r["name"] for r in d["rows"]] == ["Asha Rao"] and d["me"]["rank"] == 2  # ranks stay
    assert [r["name"] for r in (await b.get(URL)).json()["rows"]] == ["Ravi Kumar"]


async def test_all_colleges_needs_20_active(make_client, outbox, db):
    await college(db)
    await college(db, "org-fake-2", "Small Fake College")
    today = ist_day()
    for i in range(20):
        uid = f"fake-a{i}"
        mail = f"{uid}@example.com"
        doc = {"_id": uid, "name": f"Student {i}", "email": mail, "email_lc": mail}
        await db[USERS].insert_one({**doc, "role": "customer", "leaderboard_show": True})
        await join(db, uid)
        await points(db, uid, today, 10 * (i + 1))
    a, ua = await person(make_client, outbox, db, "asha@example.com", "Asha Rao", org="org-fake-2")
    await points(db, ua, today, 999)
    d = (await a.get(f"{URL}/colleges")).json()
    assert d["minActive"] == 20 and d["days"] == 30
    assert d["rows"] == [{"rank": 1, "college": "Fake Engineering College", "active": 20, "average": 105.0}]
    assert d["mine"] == {"rank": None, "college": "Small Fake College", "active": 1, "average": 999.0, "needed": 19}


async def test_weekly_snapshot_export_erase_and_retention(make_client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    await college(db)
    last = RK.previous_week(ist_day())
    a, ua = await person(make_client, outbox, db, "asha@example.com", "Asha Rao")
    b, ub = await person(make_client, outbox, db, "ravi@example.com", "Ravi Kumar")
    await points(db, ua, last.start, 40)
    await points(db, ub, last.end, 20)
    assert await LB.weekly_if_due(db) == 2
    assert await LB.weekly_if_due(db) == 0  # once a week
    doc = await db[LEADERBOARD_WEEKS].find_one({"_id": f"college:{ORG}:{last.start}"})
    assert [(r["rank"], r["name"], r["points"]) for r in doc["rows"]] == [(1, "Asha Rao", 40), (2, "Ravi Kumar", 20)]
    assert await db[LEADERBOARD_WEEKS].find_one({"_id": f"colleges:{last.start}"})
    seen = (await b.get(URL)).json()["lastWeek"]
    assert seen["start"] == last.start and [r["name"] for r in seen["rows"]] == ["Asha Rao", "Ravi Kumar"]
    assert all("user_id" not in r for r in seen["rows"])

    exp = (await a.get("/api/me/data-export")).json()["leaderboards"]
    assert exp["hiddenFromLeaderboards"] is False and exp["consent"]["given"] is True
    assert exp["weeklySnapshots"][0]["rank"] == 1 and exp["weeklySnapshots"][0]["week"] == last.start
    assert "leaderboard_weeks" in {x["key"] for x in await R.schedule(db)}

    out = await erase_user_data(db, ua)
    assert out["leaderboard_weeks"] == 1
    doc = await db[LEADERBOARD_WEEKS].find_one({"_id": f"college:{ORG}:{last.start}"})
    assert [r["user_id"] for r in doc["rows"]] == [ub]
    # hiding myself takes my rows out of stored weeks too
    await b.put(f"{URL}/settings", json={"hidden": True})
    assert (await db[LEADERBOARD_WEEKS].find_one({"_id": f"college:{ORG}:{last.start}"}))["rows"] == []
