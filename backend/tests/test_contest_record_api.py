"""Contests C3 over the API (needs the test database, runs in CI): GET /api/me/contest-record (rating, badges, past
contests with my own row), the shared Job Profile shows the contest rating only with "Show my contest rating" on, and
Download my data / account erase cover the new collections. Fake people and data only."""

from datetime import UTC, datetime, timedelta

from app.contests import rating as RT
from app.core.db import CONTEST_ENTRIES, CONTEST_RATINGS, CONTESTS
from tests.conftest import approved_expert, buy, signup

START = datetime(2026, 12, 13, 14, 30, tzinfo=UTC)  # Sunday 8:00 pm IST


async def _final_contest(db, uid: str, other: str = "fake-other-student") -> str:
    cid = "coding-2026-12-13"
    await db[CONTESTS].insert_one({"_id": cid, "kind": "coding", "title": "Weekly Coding Contest, 13 Dec 2026",
                                   "start_at": START, "end_at": START + timedelta(minutes=90), "status": "final"})  # fmt: skip
    await db["users"].update_one({"_id": other}, {"$set": {"name": "Fake Other", "role": "customer"}}, upsert=True)
    for u, score in ((uid, 12), (other, 3)):
        await db[CONTEST_ENTRIES].insert_one({"_id": f"{cid}:{u}", "contest_id": cid, "user_id": u, "score": score,
                                              "solved": 2, "time": 1800, "submits": 2, "rank": 1 if u == uid else 2})  # fmt: skip
    out = await RT.on_final(db, cid)
    assert out["rated"] == 2
    return cid


async def test_my_record_and_the_archive(client, outbox, db):
    me = await signup(client, outbox)
    r = (await client.get("/api/me/contest-record")).json()
    assert r["rating"] == {"rating": 1200, "contests": 0, "best": None, "rated": False}
    assert r["past"] == [] and r["showOnJobProfile"] is False
    cid = await _final_contest(db, me["id"])
    r = (await client.get("/api/me/contest-record")).json()
    assert r["rating"]["rating"] == 1220 and r["rating"]["contests"] == 1
    (row,) = r["past"]
    assert row["id"] == cid and row["rated"] is True
    assert row["mine"]["rank"] == 1 and row["mine"]["total"] == 2 and row["mine"]["delta"] == 20
    assert r["history"][0]["after"] == 1220


async def test_job_profile_shows_rating_only_with_the_switch(client, outbox, make_client, db, razorpay, admin_client):
    me = await signup(client, outbox)
    _, order = await buy(client)
    oid = order["id"]
    expert, expert_id = await approved_expert(make_client, outbox, db)
    admin = await admin_client("ops")
    await admin.post(f"/api/admin/orders/{oid}/assign", json={"expertId": expert_id})
    await _final_contest(db, me["id"])
    await client.put("/api/me/job-profile", json={"data": {}, "privacy": {"experts": True}})
    assert "contestRating" not in (await expert.get(f"/api/work/{oid}/profile")).json()  # off by default
    r = await client.put("/api/me/job-profile", json={"data": {}, "privacy": {"experts": True, "contestRating": True}})
    assert r.json()["privacy"]["contestRating"] is True
    seen = (await expert.get(f"/api/work/{oid}/profile")).json()["contestRating"]
    assert seen == {"rating": 1220, "contests": 1, "best": 1220, "badges": {"top10": 0, "top100": 0, "streak4": 0}}


async def test_export_and_erase(client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(_db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting launch switch
    me = await signup(client, outbox)
    await _final_contest(db, me["id"])
    out = (await client.get("/api/me/data-export")).json()["contestRecord"]
    assert out["rating"]["rating"] == 1220 and len(out["history"]) == 1
    from app.me.erase import erase_user_data

    gone = await erase_user_data(db, me["id"])
    assert gone["contest_ratings"] == 1 and gone["contest_rating_history"] == 1
    assert await db[CONTEST_RATINGS].find_one({"_id": me["id"]}) is None
