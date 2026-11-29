"""Apply on a company's own site: opening the site saves the job as "Opened", never "Applied". Only the person's
"Yes, I applied" moves it to Applied (outside Nm7); follow-up reminders count from then and never fire for an Opened
or Saved job. Moving back to Saved clears a follow-up that was due. Older applications (no applied_at) stay valid."""

from datetime import timedelta

from app.core.db import APPLICATIONS
from app.core.time import now
from app.jobs import apply as applymod
from tests.conftest import signup
from tests.test_jobs_public import add

WEEK = timedelta(days=7, minutes=1)


async def _opened(client, db, outbox):
    link = await add(db, title="Data Analyst", applyUrl="https://acme.example/careers/9")
    await signup(client, outbox)
    r = await client.post(f"/api/jobs/{link['_id']}/apply", json={})
    assert r.status_code == 201, r.text
    return link, r.json()


async def test_opening_the_site_is_opened_not_applied(client, db, outbox):
    link, r = await _opened(client, db, outbox)
    assert r["application"]["status"] == "opened" and r["url"] == "https://acme.example/careers/9"
    # every job card knows it was only opened (no "Applied" tick)
    assert (await client.get("/api/me/applied-jobs")).json()["items"] == [{"id": link["_id"], "status": "opened"}]
    # opening it again keeps the one entry, still Opened
    again = (await client.post(f"/api/jobs/{link['_id']}/apply", json={})).json()
    assert again["created"] is False and again["application"]["status"] == "opened"
    # never a follow-up for an Opened job, however old
    await db[APPLICATIONS].update_many({}, {"$set": {"created_at": now() - WEEK * 3}})
    assert await applymod.followups(db, outbox) == 0
    assert await db[APPLICATIONS].count_documents({"follow_up": True}) == 0
    # "Not yet": nothing changes; "Yes, I applied": Applied (outside Nm7), the week starts now
    key = r["application"]["id"]
    out = await client.patch(f"/api/me/applications/{key}", json={"status": "applied"})
    assert out.status_code == 200 and out.json()["status"] == "applied" and out.json()["channel"] == "link"
    assert [s["status"] for s in out.json()["timeline"]] == ["opened", "applied"]
    doc = await db[APPLICATIONS].find_one({"key": key})
    assert doc["applied_at"] and doc["follow_up"] is False
    assert await applymod.followups(db, outbox) == 0  # opened 3 weeks ago, but applied just now
    await db[APPLICATIONS].update_one({"key": key}, {"$set": {"applied_at": now() - WEEK}})
    n = len(outbox.sent)
    assert await applymod.followups(db, outbox) == 1 and len(outbox.sent) == n + 1
    assert "Data Analyst at Acme Analytics" in outbox.sent[-1].text


async def test_moving_back_to_saved_clears_the_applied_follow_up(client, db, outbox):
    _, r = await _opened(client, db, outbox)
    key = r["application"]["id"]
    await client.patch(f"/api/me/applications/{key}", json={"status": "applied"})
    await db[APPLICATIONS].update_one({"key": key}, {"$set": {"applied_at": now() - WEEK}})
    await applymod.followups(db, outbox)
    assert (await db[APPLICATIONS].find_one({"key": key}))["follow_up"] is True
    out = await client.patch(f"/api/me/applications/{key}", json={"status": "saved"})
    assert out.status_code == 200 and out.json()["status"] == "saved" and out.json()["followUp"] is False
    doc = await db[APPLICATIONS].find_one({"key": key})
    assert doc["applied_at"] is None and doc["reminded_at"] is None
    await db[APPLICATIONS].update_one({"key": key}, {"$set": {"created_at": now() - WEEK * 2}})
    assert await applymod.followups(db, outbox) == 0  # Saved: never reminded
    # and back to Opened is allowed too (the new status is a normal step)
    assert (await client.patch(f"/api/me/applications/{key}", json={"status": "opened"})).json()["status"] == "opened"


async def test_older_applications_without_applied_at_still_get_their_follow_up(client, db, outbox):
    nm7 = await add(db, title="QA Trainee", applyMethod="nm7", applyUrl="")
    await signup(client, outbox)
    r = (await client.post(f"/api/jobs/{nm7['_id']}/apply", json={})).json()
    assert r["application"]["status"] == "applied"  # on Nm7: a real application at once
    await db[APPLICATIONS].update_many({}, {"$set": {"created_at": now() - WEEK}, "$unset": {"applied_at": ""}})
    assert await applymod.followups(db, outbox) == 1
    # a hand-added tracker entry can be Opened as well
    body = {"id": "a1", "company": "Beta", "role": "Analyst", "status": "opened"}
    assert (await client.post("/api/me/applications", json=body)).json()["status"] == "opened"
