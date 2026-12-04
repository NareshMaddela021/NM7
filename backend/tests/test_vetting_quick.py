"""The 10-minute check before applying: which job titles get it, the short paper on the V2 engine (10 questions, 10
minutes, no practical task, its own retake window), a clean pass gives the Verified tag, a flagged pass goes to a
person (never an automatic no), and the tag reaches a company (the application it sees, the email letter's line with a
verification link) only when the person ticks "Add my Verified tag"."""

from datetime import timedelta

import pytest
from bson import ObjectId

from app.core.db import APPLICATIONS, SKILL_ATTEMPTS, VETTING_QUEUE, VETTING_QUICK
from app.core.time import now
from app.hire.vetting import quick
from tests.test_companies_apply import company_job, student
from tests.test_companies_posting import H, no_ai  # noqa: F401
from tests.test_companies_signup import err, no_network  # noqa: F401
from tests.test_jobs_public import add
from tests.test_vetting import URL, _right, _slow


@pytest.fixture(autouse=True)
def vetting_public(monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)


def test_job_titles_that_get_the_check():
    got = {t: (quick.match(t) or {}).get("test") for t in (
        "Junior Data Analyst", "MIS Executive", "Customer Support Executive", "Call Centre Agent (BPO)",
        "Field Sales Executive", "Business Development Associate", "Salesforce Admin", "Python Developer")}  # fmt: skip
    assert got == {
        "Junior Data Analyst": "SQL", "MIS Executive": "SQL", "Customer Support Executive": "Customer support",
        "Call Centre Agent (BPO)": "Customer support", "Field Sales Executive": "Sales",
        "Business Development Associate": "Sales", "Salesforce Admin": None, "Python Developer": None,
    }  # fmt: skip
    assert quick.total_ms() == 600_000 and quick.total_ms(True) == 900_000
    from app.trust import retention as R

    assert R.TYPES["quick_tags"].days == 120 and R.TYPES["quick_tags"].collection == "vetting_quick"


async def _quick(c, db, skill="SQL", ago=6, **kw):
    await c.post(f"{URL}/consent")
    p = (await c.post(f"{URL}/start", json={"skill": skill, "quick": True, **kw})).json()
    if ago and p.get("id"):
        # started 6 minutes ago on the server's clock, as a real person would be: a paper sent within milliseconds of
        # its start is "fast on the server's clock", and with the random answer order sometimes landing the right
        # answers in one position ("same position") that tipped a clean pass into the review queue (a flaky test)
        await db[SKILL_ATTEMPTS].update_one(
            {"_id": ObjectId(p["id"])}, {"$set": {"started_at": now() - timedelta(minutes=ago)}}
        )
    return p


async def _pass(c, db, skill="SQL"):
    p = await _quick(c, db, skill)
    r = (await c.post(f"{URL}/{p['id']}/submit", json={"answers": await _right(db, p), "times": _slow(p)})).json()
    assert r["pass"] and r["quickTag"]["status"] == "verified", r
    return r


async def test_short_paper_tag_and_own_retake_window(outbox, db, make_client, client):
    c = await student(make_client, outbox, "asha@example.com", "Asha Rao")
    p = await _quick(c, db)
    assert len(p["questions"]) == quick.QUESTIONS and p["totalMs"] == 600_000
    r = (await c.post(f"{URL}/{p['id']}/submit", json={"answers": await _right(db, p), "times": _slow(p)})).json()
    assert r["kind"] == "quick" and r["task"] is None and not r["retest"]
    tag = r["quickTag"]
    assert tag["status"] == "verified" and tag["role"] == "Data analyst" and "/verified/" in tag["url"]
    assert err(await c.post(f"{URL}/{p['id']}/task/start")) == "locked"  # no practical task
    assert (await c.get(f"{URL}/{p['id']}")).json()["quickTag"]["status"] == "verified"
    # retake limits: another 10-minute check waits; the full check keeps its own try (and its card shows nothing yet)
    assert err(await c.post(f"{URL}/start", json={"skill": "SQL", "quick": True})) == "too_soon"
    sql = next(x for x in (await c.get(URL)).json()["roles"] if x["test"] == "SQL")
    assert sql["last"] is None and sql["canStart"]
    full = (await c.post(f"{URL}/start", json={"skill": "SQL"})).json()
    assert len(full["questions"]) == 18
    # only the three roles have it
    assert (await c.post(f"{URL}/start", json={"skill": "Excel", "quick": True})).status_code == 404
    # the verification link: first name, role, score, still valid; nothing else
    pub = (await client.get(f"/api/public/vetting/verified/{tag['url'].rsplit('/', 1)[1]}")).json()
    assert pub["name"] == "Asha" and pub["role"] == "Data analyst" and pub["current"] and pub["score"] == 100
    assert set(pub) == {"name", "role", "score", "minutes", "questions", "at", "expiresAt", "current"}
    assert (await client.get("/api/public/vetting/verified/not-a-real-token-at-all")).status_code == 404


async def test_a_flagged_pass_goes_to_a_person_never_an_automatic_no(outbox, db, make_client, admin_client):
    c = await student(make_client, outbox, "meena@example.com", "Meena S")
    p = await _quick(c, db, "Sales", ago=0)  # sent at once, as the flagged person did
    fast = {q["id"]: 300 for q in p["questions"]}
    sig = {"blurs": 12, "blurMs": 200_000}
    r = (
        await c.post(f"{URL}/{p['id']}/submit", json={"answers": await _right(db, p), "times": fast, "signals": sig})
    ).json()
    assert r["pass"] and not r["retest"] and not r["freeRetest"] and r["quickTag"]["status"] == "review"
    assert "person will look" in r["integrityNote"] and "reasons" not in str(r)
    item = await db[VETTING_QUEUE].find_one({"kind": "integrity", "status": "open", "attempt_id": ObjectId(p["id"])})
    assert item and item["data"]["stage"] == "quick"
    owner = await admin_client()
    d = await owner.post(f"/api/admin/vetting/queue/{item['_id']}/decide", json={"decision": "clear"})
    assert d.status_code == 200, d.text
    assert (await db[VETTING_QUICK].find_one({"attempt_id": ObjectId(p["id"])}))["status"] == "verified"


async def test_the_tag_reaches_a_company_only_with_consent(outbox, db, make_client, client):
    session, cid, job = await company_job(client, outbox, db)  # "Junior Data Analyst", with screening questions
    answers = {"q1": "yes", "q2": 12, "q3": "Day"}
    url = f"/api/jobs/{job['id']}/apply"
    yes = await student(make_client, outbox, "asha@example.com", "Asha Rao")
    no = await student(make_client, outbox, "bala@example.com", "Bala K")
    page = (await yes.get(f"/api/jobs/{job['slug']}")).json()
    assert (
        page["quickCheck"]["test"] == "SQL"
        and page["quickCheck"]["tag"] is None
        and page["quickCheck"]["minutes"] == 10
    )
    await _pass(yes, db)
    await _pass(no, db)
    assert (await yes.get(f"/api/jobs/{job['slug']}")).json()["quickCheck"]["tag"]["status"] == "verified"
    r = await yes.post(url, json={"consent": True, "answers": answers, "shareVerified": True})
    assert r.status_code == 201, r.text
    assert (await no.post(url, json={"consent": True, "answers": answers})).status_code == 201  # not ticked
    rows = {
        x["name"]: x for x in (await client.get(f"/api/company/{cid}/applicants", headers=H(session))).json()["items"]
    }
    v = rows["Asha Rao"]["verifiedTag"]
    assert v["role"] == "Data analyst" and v["score"] == 100 and "/verified/" in v["url"]
    assert rows["Bala K"]["verifiedTag"] is None
    a = await db[APPLICATIONS].find_one({"job_id": job["id"], "verified_tag": {"$exists": True}})
    assert a["verified_tag"]["consent_at"]
    # an email application: the letter gets one line with the verification link, only when ticked
    mail = await add(
        db, title="Customer Support Executive", applyMethod="email", applyUrl="", applyEmail="hr@acme.example"
    )
    other = await add(
        db, title="Customer Support Associate", applyMethod="email", applyUrl="", applyEmail="hr@acme.example"
    )
    await _pass(yes, db, "Customer support")
    body = (await yes.post(f"/api/jobs/{mail['_id']}/apply", json={"shareVerified": True})).json()["email"]["body"]
    assert "Verified by Nm7: I passed the 10-minute Customer support (voice) check (100/100)" in body
    assert "https://nm7.si/verified/" in body
    plain = (await yes.post(f"/api/jobs/{other['_id']}/apply", json={})).json()["email"]["body"]
    assert "Verified" not in plain
    # a tag that isn't there (no check passed for that role) is never made up
    sales = await add(db, title="Field Sales Executive", applyMethod="email", applyUrl="", applyEmail="hr@acme.example")
    assert (
        "Verified"
        not in (await yes.post(f"/api/jobs/{sales['_id']}/apply", json={"shareVerified": True})).json()["email"]["body"]
    )
    assert await db[SKILL_ATTEMPTS].count_documents({"kind": "quick"}) == 3
