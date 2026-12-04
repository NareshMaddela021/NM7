"""Interview prep for an Auto Apply reply labelled "interview": the role's practice questions (the V3 screening sets,
in Telugu / Hindi where the set has them, never the grader's notes), the job post's own lines and skills, the company
page only when it is public on Nm7, the card in the inbox and the tracker, the link in the alert emails, and the
optional AI likely questions (counted in the "jobs" allowance, kept per job and language, made again when the post
changes)."""

from datetime import timedelta

import pytest

from app.autoapply import prep, replies
from app.core import ai_quota, claude
from app.core.config import get_settings
from app.core.db import AI_USAGE, AUTO_PREP, AUTO_REPLIES, COMPANIES, JOBS
from app.core.time import now
from tests.test_auto_apply_a6 import ok
from tests.test_auto_apply_a7 import application, item, notice
from tests.test_auto_apply_v2 import EMAIL, V2, tester

POST = """We are hiring a field sales executive for our Hyderabad team.

Responsibilities:
- Visit shops and offices in your area every day
- Meet the monthly sales target
• Keep the customer list up to date in the app

Two-wheeler and licence needed."""


async def job(db, jid, **over):
    doc = {"_id": jid, "title": "Sales Executive", "description": POST, "skills": ["Field sales", "Negotiation"],
           "company": {"name": "Orbit Labs", "website": ""}, "slug": f"sales-{jid}", "dedupe_key": jid,
           "status": "active", **over}  # fmt: skip
    await db[JOBS].insert_one(doc)
    return doc


async def invited(db, uid, **job_over):
    it = await item(db, uid, title="Sales Executive", channel_v2="email")
    await job(db, it["job_id"], **job_over)
    await db[AUTO_REPLIES].insert_one({"_id": f"pr-{it['_id']}", "user_id": uid, "item_id": it["_id"],
                                       "subject": "Interview on Friday", "text": "Please come for an interview.",
                                       "from": "hr@orbit.example", "from_name": "Priya", "received_at": now(),
                                       "label": "interview", "label_by": "rules"})  # fmt: skip
    return it


def test_job_lines_and_role_questions():
    assert prep.job_lines(POST) == [
        "Visit shops and offices in your area every day",
        "Meet the monthly sales target",
        "Keep the customer list up to date in the app",
    ]
    assert prep.job_lines("We need a cook. Good with South Indian food. Night shift.")[0] == "We need a cook."
    role, qs = prep.role_questions("Sales Executive", "te")
    assert role and role["test"] and len(qs) == 7
    assert all("looks_for" not in q for q in qs)  # never the grader's notes
    assert qs[0]["lang"] == "te" and any("ఀ" <= ch <= "౿" for ch in qs[0]["q"])
    _, en = prep.role_questions("Sales Executive", "en")
    assert en[0]["lang"] == "en" and en[0]["q"].endswith("?")
    assert prep.role_questions("Astronaut", "en") == (None, [])


async def test_prep_page_card_and_company_facts(client, outbox, db):
    uid = await tester(client, outbox, db)
    it = await invited(db, uid)
    d = ok(await client.get(f"{V2}/prep/{it['_id']}?lang=hi"))
    assert d["job"]["title"] == "Sales Executive" and d["job"]["company"] == "Orbit Labs"
    assert d["invite"]["subject"] == "Interview on Friday" and d["invite"]["from"] == "Priya"
    assert d["role"] and len(d["questions"]) == 7 and d["common"] == [] and d["lang"] == "hi"
    assert d["skills"] == ["Field sales", "Negotiation"] and len(d["fromPost"]) == 3
    assert d["companyPage"] is None  # no company page on Nm7: nothing said about the company
    assert d["ai"] is None and d["practice"] == "/me/simple/practice"
    # the card: in the inbox and on the tracker row
    inbox = ok(await client.get(f"{V2}/inbox"))
    row = next(e for e in inbox["items"] if e["itemId"] == it["_id"])
    assert row["prep"] is True
    tr = next(x for x in ok(await client.get(f"{V2}/tracker"))["items"] if x["id"] == it["_id"])
    assert tr["prep"] is True
    # a row without an interview reply: no card
    other = await item(db, uid, channel_v2="internal")
    tr = next(x for x in ok(await client.get(f"{V2}/tracker"))["items"] if x["id"] == other["_id"])
    assert tr["prep"] is False
    # a role Nm7 has no set for: the 5 common questions
    it2 = await item(db, uid, title="Astronaut")
    await job(db, it2["job_id"], title="Astronaut", company_id="co-1")
    d = ok(await client.get(f"{V2}/prep/{it2['_id']}"))
    assert d["role"] is None and d["questions"] == [] and d["common"] == ["q1", "q2", "q3", "q4", "q5"]
    # the company page only once it is public on Nm7 (Basic or Verified), with only what the company wrote
    await db[COMPANIES].insert_one({"_id": "co-1", "slug": "orbit", "kind": "company", "emails": {"admin": True},
                                    "review": {"state": "pending"},
                                    "details": {"legal_name": "Orbit Labs Pvt Ltd", "about": "We make billing apps.",
                                                "industry": "Software",
                                                "website": "https://orbit.example"}})  # fmt: skip
    assert ok(await client.get(f"{V2}/prep/{it2['_id']}"))["companyPage"] is None  # unconfirmed
    await db[COMPANIES].update_one({"_id": "co-1"}, {"$set": {"emails.company": True}})
    cp = ok(await client.get(f"{V2}/prep/{it2['_id']}"))["companyPage"]
    assert cp == {"name": "Orbit Labs Pvt Ltd", "slug": "orbit", "about": "We make billing apps.",
                  "industry": "Software", "website": "https://orbit.example"}  # fmt: skip
    await db[COMPANIES].update_one({"_id": "co-1"}, {"$set": {"demo": True}})
    assert ok(await client.get(f"{V2}/prep/{it2['_id']}"))["companyPage"] is None
    # someone else's row
    stranger = await item(db, "someone-else")
    assert (await client.get(f"{V2}/prep/{stranger['_id']}")).status_code == 404


async def test_no_easy_dashboard_link_while_it_is_off(client, outbox, db, admin_client):
    uid = await tester(client, outbox, db)
    it = await invited(db, uid)
    owner = await admin_client("owner")
    await owner.put("/api/admin/settings", json={"simple": {"on": False}})
    assert ok(await client.get(f"{V2}/prep/{it['_id']}"))["practice"] is None
    await owner.put("/api/admin/settings", json={"simple": {"on": True}})
    assert ok(await client.get(f"{V2}/prep/{it['_id']}"))["practice"] == "/me/simple/practice"


async def test_company_interview_move_shows_the_card(client, outbox, db):
    uid = await tester(client, outbox, db)
    it = await item(db, uid, notices=[notice("interview", "Orbit Labs invited you to an interview.", now())])
    await application(db, uid, it, status="interview")
    inbox = ok(await client.get(f"{V2}/inbox"))
    assert next(e for e in inbox["items"] if e["itemId"] == it["_id"])["prep"] is True
    assert next(x for x in ok(await client.get(f"{V2}/tracker"))["items"] if x["id"] == it["_id"])["prep"] is True


async def test_alert_email_links_to_prep(client, outbox, db):
    uid = await tester(client, outbox, db)
    it = await item(db, uid)
    n = len(outbox.sent)
    got = await replies.alert_interview(db, it["_id"], "Orbit Labs invited you to an interview.", outbox)
    assert got["email"] is True
    mail = next(m for m in outbox.sent[n:] if m.to == EMAIL)
    assert f"/me/auto-apply/v2?tab=prep&item={it['_id']}" in mail.text and "tab=prep" in mail.html
    # the forwarded reply of an interview invite carries the link too
    from app.autoapply.inbound import forward_email

    u = {"email": EMAIL, "name": "Sai"}
    r = {"from_name": "", "from": "hr@x.example", "title": "T", "company": "C", "subject": "S", "text": "t",
         "kind": "interview", "item_id": it["_id"]}  # fmt: skip
    assert f"tab=prep&item={it['_id']}" in forward_email(u, r, "a@b").text
    assert "tab=prep" not in forward_email(u, {**r, "kind": "other"}, "a@b").text


def test_ai_check_and_prompt():
    assert claude.schema_problems(prep.SCHEMA) == []
    good = {"questions": ["What areas have you covered?", "How do you meet a monthly target?", "Why sales?", "x"]}
    assert prep.check(good) == good["questions"][:3]  # "x" is dropped
    with pytest.raises(claude.Unusable):
        prep.check({"questions": ["Hi", "no question mark here at all"]})
    out = prep.check({"questions": [f"Question number {i} about the job?" for i in range(12)]})
    assert len(out) == prep.AI_MAX
    p = prep.prompt({"title": "Sales", "description": "y" * 9000, "skills": []}, "te")
    assert "Telugu" in p and "do not" in p and len(p) < 5000


async def test_ai_questions_counted_cached_and_remade(client, outbox, db, monkeypatch):
    uid = await tester(client, outbox, db)
    it = await invited(db, uid)
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test")
    calls = []
    qs = ["How do you plan your shop visits?", "How would you meet a monthly target?", "Why field sales?"]

    async def fake(j, lang, stats=None):
        calls.append((j["_id"], lang))
        return qs

    monkeypatch.setattr(prep, "call_model", fake)
    assert ok(await client.get(f"{V2}/prep/{it['_id']}"))["aiOn"] is True
    d = ok(await client.post(f"{V2}/prep/{it['_id']}/ai", json={"lang": "en"}))
    assert d["ai"]["questions"] == qs and len(calls) == 1
    day = ai_quota.today()
    assert (await db[AI_USAGE].find_one({"_id": f"{day}|person|jobs|{uid}"}))["n"] == 1
    # cached for this job: shown on the page, and no second call
    assert ok(await client.get(f"{V2}/prep/{it['_id']}"))["ai"]["questions"] == qs
    ok(await client.post(f"{V2}/prep/{it['_id']}/ai", json={"lang": "en"}))
    assert len(calls) == 1
    doc = await db[AUTO_PREP].find_one({"_id": f"{it['job_id']}:en"})
    assert doc["questions"] == qs and "user_id" not in doc  # the post only, no person
    # another language is its own
    ok(await client.post(f"{V2}/prep/{it['_id']}/ai", json={"lang": "te"}))
    assert calls[-1] == (it["job_id"], "te")
    # the post changed: the old ones are not shown, and the next tap makes them again
    await db[JOBS].update_one({"_id": it["job_id"]}, {"$set": {"description": POST + "\nNew: weekend shifts."}})
    assert ok(await client.get(f"{V2}/prep/{it['_id']}"))["ai"] is None
    ok(await client.post(f"{V2}/prep/{it['_id']}/ai", json={"lang": "en"}))
    assert len(calls) == 3
    # the allowance used up: no call, a note, nothing made up
    await db[AUTO_PREP].delete_many({})
    monkeypatch.setitem(ai_quota.PER_PERSON, "jobs", 0)
    d = ok(await client.post(f"{V2}/prep/{it['_id']}/ai", json={"lang": "en"}))
    assert d["ai"] is None and d["note"] and len(calls) == 3


async def test_ai_off_and_no_post(client, outbox, db, monkeypatch):
    uid = await tester(client, outbox, db)
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "")
    it = await invited(db, uid)
    assert ok(await client.get(f"{V2}/prep/{it['_id']}"))["aiOn"] is False
    d = ok(await client.post(f"{V2}/prep/{it['_id']}/ai", json={"lang": "en"}))
    assert d["ai"] is None and d["note"]
    gone = await item(db, uid, at=now() - timedelta(days=1))  # its job is no longer on Nm7
    assert ok(await client.get(f"{V2}/prep/{gone['_id']}"))["fromPost"] == []
    assert (await client.post(f"{V2}/prep/{gone['_id']}/ai", json={"lang": "en"})).status_code == 409
