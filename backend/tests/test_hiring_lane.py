"""The "Companies hiring on Nm7" lane: only open jobs companies posted on Nm7 (apply on Nm7), best match first (newest
on a tie), at most two per company, applied jobs left out; each card's "Usually replies in N days" comes from the
company's cached score and is missing when the company has too few first actions."""

from datetime import timedelta

from app.companies import trust
from app.core.db import COMPANIES, JOBS
from app.core.time import now
from app.jobs.hiring_lane import lane_order
from tests.conftest import signup
from tests.jobs_helpers import add_resume
from tests.test_jobs_public import add


def test_median_days_and_the_hide_threshold():
    assert trust.median_days([]) is None
    assert trust.median_days([1, 2, 3, 4]) is None  # 4 first actions: hidden, never a made-up number
    assert trust.median_days([1, 2, 3, 4, 9]) == 3
    assert trust.median_days([1, 2, 3, 4, 5, 6]) == 4  # 3.5 rounds to 4
    assert trust.median_days([0.1, 0.2, 0.2, 0.3, 0.4]) == 1  # same day: "1 day", never 0


def test_lane_order():
    t = now()

    def row(cid, score, hours):
        return {"job": {"company_id": cid, "posted_at": t - timedelta(hours=hours), "n": f"{cid}{score}{hours}"},
                "match": None if score is None else {"score": score}}  # fmt: skip

    rows = [row("a", 50, 1), row("b", 90, 5), row("a", 90, 9), row("a", 90, 2), row("c", 90, 1), row("d", None, 0)]
    got = [r["job"]["n"] for r in lane_order(rows)]
    # best match first, newest first on a tie, at most 2 of company a, no score last
    assert got == ["c901", "a902", "b905", "a909", "dNone0"]
    assert len(lane_order([row(str(i), 10, i) for i in range(20)])) == 8


async def company_job(db, cid, title, reply_days=None, **over):
    j = await add(db, title=title, **{"applyMethod": "nm7", "applyUrl": "", **over})
    await db[JOBS].update_one({"_id": j["_id"]}, {"$set": {"source": "company", "company_id": cid}})
    if not await db[COMPANIES].find_one({"_id": cid}):
        score = {"value": 70, "replyDays": reply_days}
        await db[COMPANIES].insert_one({"_id": cid, "slug": cid, "name": cid, "score": score})
    return j


async def test_hiring_on_nm7_lane(client, db, outbox):
    assert (await client.get("/api/me/hiring-on-nm7")).status_code == 401
    await signup(client, outbox)
    await add(db, title="Board Analyst", skills=["SQL"], applyUrl="https://a.example/1")  # not posted by a company
    assert (await client.get("/api/me/hiring-on-nm7")).json() == {"items": []}  # no such jobs: the lane hides
    fast = await company_job(db, "acme", "Data Analyst", reply_days=3, skills=["SQL", "Power BI"])
    await company_job(db, "slowco", "Java Developer", skills=["Java"], experience="3_plus")  # too few: no badge
    await company_job(db, "acme", "Closed Analyst", status="closed")
    link = await company_job(db, "linkco", "SQL Analyst", applyMethod="link", applyUrl="https://a.example/2")
    r = (await client.get("/api/me/hiring-on-nm7")).json()["items"]  # no resume yet: newest first, no score
    assert {j["title"] for j in r} == {"Data Analyst", "Java Developer"} and r[0]["match"] is None
    assert link["_id"] not in [j["id"] for j in r]
    await add_resume(client)
    r = (await client.get("/api/me/hiring-on-nm7")).json()["items"]
    assert [j["title"] for j in r] == ["Data Analyst", "Java Developer"]  # best match first
    assert r[0]["match"]["score"] > r[1]["match"]["score"]
    assert (r[0]["replyDays"], r[1]["replyDays"]) == (3, None)
    await client.post(f"/api/jobs/{fast['_id']}/apply", json={"consent": True})
    r = (await client.get("/api/me/hiring-on-nm7")).json()["items"]
    assert [j["title"] for j in r] == ["Java Developer"]  # applied: left out
