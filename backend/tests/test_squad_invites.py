"""Squad invites: OFF until Admin turns it on; WhatsApp invites are counted (never a friend's number); an invited
friend's first application gives both a free expert review code (once per friend, the inviter capped a month);
sign-ups from the inviter's network or with the inviter's phone are flagged for Admin (who can give it anyway),
never blocked; the daily counts for the Daily report."""

import pytest

from app.core.db import AUDIT_LOG, SQUAD_CREDITS, SQUAD_INVITES, USERS
from app.core.errors import ApiError
from app.core.time import now
from app.coupons.service import check
from app.me import squad
from tests.conftest import signup
from tests.test_jobs_public import add


def browser(make_client, ip):
    c = make_client()
    c.headers["X-Forwarded-For"] = ip
    return c


async def turn_on(admin_client, cap=10):
    owner = await admin_client("owner")
    r = await owner.put("/api/admin/squad", json={"on": True, "monthlyCap": cap})
    assert r.status_code == 200, r.text
    return owner


@pytest.fixture
async def inviter(make_client, outbox):
    c = browser(make_client, "192.168.1.5")
    await signup(c, outbox, "asha@example.com", name="Asha Rao")
    return c


async def friend(make_client, outbox, code, i, ip=None):
    c = browser(make_client, ip or f"10.0.0.{i + 10}")
    await signup(c, outbox, f"f{i}@example.com", name=f"Friend {i}", ref=code)
    return c


JOBS_MADE = [0]


async def apply_by_email(c, db, n=1):
    for _ in range(n):
        JOBS_MADE[0] += 1
        mail = {"applyMethod": "email", "applyUrl": "", "applyEmail": "hr@acme.example"}
        j = await add(db, title=f"Support Associate {JOBS_MADE[0]}", **mail)
        r = await c.post(f"/api/jobs/{j['_id']}/apply", json={})
        assert r.status_code == 201, r.text


async def test_off_by_default(inviter, make_client, outbox, db):
    assert (await inviter.get("/api/me/squad")).json() == {"on": False}
    r = await inviter.post("/api/me/squad/invites", json={"template": "college"})
    assert r.status_code == 404
    code = (await inviter.get("/api/me/referral")).json()["code"]
    f = await friend(make_client, outbox, code, 1)
    await apply_by_email(f, db)
    assert await db[SQUAD_CREDITS].count_documents({}) == 0  # nothing while the switch is off


async def test_invites_counted_and_both_get_a_free_review(inviter, make_client, outbox, db, admin_client):
    owner = await turn_on(admin_client)
    me = (await inviter.get("/api/me/squad")).json()
    assert me["on"] is True and me["sent"] == 0 and me["codes"] == [] and me["code"]
    for t in ("college", "team", "general"):
        assert (await inviter.post("/api/me/squad/invites", json={"template": t})).status_code == 201
    assert (await inviter.post("/api/me/squad/invites", json={"template": "spam"})).status_code == 422
    assert (await inviter.get("/api/me/squad")).json()["sent"] == 3
    day = squad.day_of(now())
    assert await squad.invites_between(db, day, day) == {"invites": 3, "senders": 1}
    row = await db[SQUAD_INVITES].find_one({})
    assert row["by"] == {"college": 1, "team": 1, "general": 1} and set(row) >= {"user_id", "day", "n", "expires_at"}

    f = await friend(make_client, outbox, me["code"], 1)
    await apply_by_email(f, db, n=2)  # the second application gives nothing more
    credit = await db[SQUAD_CREDITS].find_one({})
    assert credit["status"] == "granted" and credit["flags"] == []
    mine = (await f.get("/api/me/squad")).json()["codes"]
    theirs = (await inviter.get("/api/me/squad")).json()["codes"]
    assert [c["why"] for c in mine] == ["joined"] and [c["why"] for c in theirs] == ["friend"]
    assert mine[0]["code"].startswith("SQUAD-") and mine[0]["used"] is False
    # a personal code: only its owner may use it, for the expert review
    fid = (await db[USERS].find_one({"email": "f1@example.com"}))["_id"]
    aid = (await db[USERS].find_one({"email": "asha@example.com"}))["_id"]
    assert (await check(db, mine[0]["code"], "expert", user_id=fid))["_id"] == mine[0]["code"]
    with pytest.raises(ApiError) as e:
        await check(db, mine[0]["code"], "expert", user_id=aid)
    assert e.value.code == "code_wrong_user"
    with pytest.raises(ApiError):
        await check(db, mine[0]["code"], "launch", user_id=fid)
    # applying again (another way) never gives a second credit
    await squad.on_application(db, fid)
    assert await db[SQUAD_CREDITS].count_documents({}) == 1
    # admin sees the counts
    ov = (await owner.get("/api/admin/squad")).json()
    assert ov["on"] is True and ov["invites"]["today"] == {"invites": 3, "senders": 1}
    assert ov["credits"] == {"granted": 1, "capped": 0, "flagged": 0, "codes": 2}
    assert ov["rows"][0]["friend"]["name"] == "Friend 1" and ov["rows"][0]["inviter"]["name"] == "Asha Rao"


async def test_monthly_cap_for_the_inviter(inviter, make_client, outbox, db, admin_client):
    await turn_on(admin_client, cap=1)
    code = (await inviter.get("/api/me/squad")).json()["code"]
    for i in (1, 2):
        await apply_by_email(await friend(make_client, outbox, code, i), db)
    rows = {r["status"] async for r in db[SQUAD_CREDITS].find({})}
    assert rows == {"granted", "capped"}
    assert len((await inviter.get("/api/me/squad")).json()["codes"]) == 1  # capped at 1 this month
    assert await db[SQUAD_CREDITS].count_documents({"friend_code": {"$ne": None}}) == 2  # friends still get theirs


async def test_same_network_or_phone_is_flagged_never_blocked(inviter, make_client, outbox, db, admin_client):
    owner = await turn_on(admin_client)
    code = (await inviter.get("/api/me/squad")).json()["code"]
    f = await friend(make_client, outbox, code, 1, ip="192.168.1.5")  # the inviter's own network
    await apply_by_email(f, db)  # the application itself goes through
    credit = await db[SQUAD_CREDITS].find_one({})
    assert credit["status"] == "flagged" and credit["flags"] and credit["friend_code"] is None
    assert (await f.get("/api/me/squad")).json()["codes"] == []
    assert await db[AUDIT_LOG].count_documents({"action": "squad.credit_flagged"}) == 1
    assert (await db[USERS].find_one({"_id": credit["_id"]})).get("disabled_at") is None  # never banned
    # the same phone as the inviter
    await db[USERS].update_one({"email": "asha@example.com"}, {"$set": {"phone": "+919876543210"}})
    g = await friend(make_client, outbox, code, 2)
    await db[USERS].update_one({"email": "f2@example.com"}, {"$set": {"phone": "+919876543210"}})
    await apply_by_email(g, db)
    g_row = await db[SQUAD_CREDITS].find_one({"_id": (await db[USERS].find_one({"email": "f2@example.com"}))["_id"]})
    assert "same_phone" in g_row["flags"]
    # admin gives the first one anyway
    support = await admin_client("support")
    r = await support.post(f"/api/admin/squad/{credit['_id']}/grant")
    assert r.status_code == 200 and r.json()["status"] == "granted"
    assert len((await f.get("/api/me/squad")).json()["codes"]) == 1
    assert (await support.post(f"/api/admin/squad/{credit['_id']}/grant")).status_code == 404
    assert (await owner.get("/api/admin/squad")).json()["credits"]["flagged"] == 1


async def test_admin_switch_needs_settings_permission(admin_client):
    support = await admin_client("support")
    assert (await support.put("/api/admin/squad", json={"on": True})).status_code == 403
    assert (await support.get("/api/admin/squad")).json()["on"] is False
