"""The dashboard's status pill: "N ready · N need you · N sent · N min saved" counted from the person's own records,
kept for a short while, and the minutes per application set by Admin (in the activity log)."""

from app.autoapply import pill
from app.core.db import APPLICATIONS, AUDIT_LOG, AUTO_ITEMS, USERS
from app.core.time import now
from tests.conftest import signup
from tests.test_auto_apply_admin import DEFAULTS

PILL = "/api/me/auto-apply/pill"


async def _uid(db, email="sai@example.com"):
    return (await db[USERS].find_one({"email": email}))["_id"]


async def _items(db, uid, *states):
    await db[AUTO_ITEMS].insert_many(
        [
            {"_id": f"{uid}-{i}", "user_id": uid, "job_id": f"j{i}", "state": s, "created_at": now()}
            for i, s in enumerate(states)
        ]
    )


async def _apps(db, uid, *statuses):
    await db[APPLICATIONS].insert_many(
        [
            {"_id": f"{uid}-a{i}", "user_id": uid, "key": f"k{i}", "status": s, "created_at": now()}
            for i, s in enumerate(statuses)
        ]
    )


async def test_new_user_all_zero(client, outbox, db):
    assert (await client.get(PILL)).status_code == 401
    await signup(client, outbox)
    pill.forget()
    d = (await client.get(PILL)).json()
    assert d == {"ready": 0, "needYou": 0, "needsAnswer": 0, "sent": 0, "minutes": 0, "perApp": 6, "v2": False}


async def test_counts_cache_and_fresh(client, outbox, db):
    await signup(client, outbox)
    uid = await _uid(db)
    pill.forget()
    await _items(
        db, uid, "ready", "ready", "needs_answer", "waiting_approval", "waiting_approval", "skipped", "applied"
    )
    await _apps(db, uid, "saved", "opened", "applied", "viewed", "interview", "rejected")
    # someone else's records never count
    await _items(db, "other", "ready")
    d = (await client.get(PILL)).json()
    assert d["ready"] == 2 and d["needYou"] == 3 and d["needsAnswer"] == 1
    assert d["sent"] == 4 and d["minutes"] == 24 and d["perApp"] == 6
    # kept for a short while; fresh=1 counts again
    await db[AUTO_ITEMS].insert_one({"_id": "new", "user_id": uid, "job_id": "jn", "state": "ready"})
    assert (await client.get(PILL)).json()["ready"] == 2
    assert (await client.get(PILL, params={"fresh": 1})).json()["ready"] == 3


async def test_v2_links_only_when_let_in_and_consented(client, outbox, db):
    await signup(client, outbox)
    uid = await _uid(db)
    pill.forget()
    await db[USERS].update_one({"_id": uid}, {"$set": {"auto_apply.v2_consent_at": now(), "demo": True}})
    assert (await client.get(PILL)).json()["v2"] is True
    await db[USERS].update_one({"_id": uid}, {"$unset": {"demo": ""}})
    assert (await client.get(PILL, params={"fresh": 1})).json()["v2"] is False


async def test_admin_sets_minutes_per_application(client, outbox, db, admin_client):
    owner = await admin_client("owner")
    assert (await owner.get("/api/admin/auto-apply")).json()["settings"]["minutesPerApp"] == 6
    await signup(client, outbox)
    uid = await _uid(db)
    await _apps(db, uid, "applied", "offer")
    assert (await client.get(PILL)).json()["minutes"] == 12
    r = await owner.put("/api/admin/auto-apply/settings", json={**DEFAULTS, "minutesPerApp": 61})
    assert r.status_code in (400, 422)
    r = await owner.put("/api/admin/auto-apply/settings", json={**DEFAULTS, "minutesPerApp": 10})
    assert r.status_code == 200 and r.json()["minutesPerApp"] == 10
    log = await db[AUDIT_LOG].find_one({"action": "auto_apply.admin_settings"})
    assert log["data"]["minutes_per_app"] == [6, 10]
    # the change shows at once (the kept answers are dropped)
    d = (await client.get(PILL)).json()
    assert d["minutes"] == 20 and d["perApp"] == 10
