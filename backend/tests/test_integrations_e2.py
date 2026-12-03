"""Integrations, step E2: "Draft a reply" in the Replies inbox (I9) and Profile import (I10).

I9: behind Admin's switch and its own consent; a draft is made (AI mocked, counted in the AI allowance, a plain reply
when the allowance is used up) and checked so it never invents a fact, a date, a time or a salary; nothing is sent
until the person taps Send; then once, from their Nm7 application address, threaded on the mail, only to the address
that wrote (never a no-reply, blocked or Nm7 address, never twice for one mail); a daily send cap; an audit record;
withdrawing the consent deletes the drafts; erased with the account.

I10: behind Admin's switch and its own consent; a preview of every change and nothing written until the person
confirms the fields they ticked; phone numbers and emails never used; GitHub through its public API only (mocked:
no real network), not found and its rate limit handled; the preview kept one day, erased with the account."""

import json
import re

import httpx
import pytest

from app.autoapply import emailing, inbound
from app.core import ai_quota
from app.core.config import get_settings
from app.core.db import AI_USAGE, AUDIT_LOG, AUTO_ALIASES, AUTO_REPLIES, INT_IMPORTS, INT_REPLY_DRAFTS, RESUMES, USERS
from app.core.time import now
from app.integrations import profile_import as PI
from app.integrations import smart_reply as SR
from app.site import INTEGRATIONS, get_site, save_site
from app.trust import consent as C
from app.trust import retention as R
from tests.conftest import signup
from tests.jobs_helpers import add_resume, mock_claude, reply, resume
from tests.test_auto_apply_a3 import email_on, hook  # noqa: F401

EMAIL = "sai@example.com"
API = "/api/me/integrations"
SMART = f"{API}/smart-reply"
IMPORT = f"{API}/import"
HR = "priya@orbit.example"
MAIL_TEXT = "Hi Sai, thanks for applying for the Data Analyst role. Are you free for a call on Monday at 10 AM?"


async def person(client, outbox, db, testers=True, **switch):
    await signup(client, outbox, email=EMAIL, name="Sai Varsha")
    await add_resume(client, data=resume())
    if testers:
        await save_site(db, {"integrations": {**INTEGRATIONS, "testers": [EMAIL], **switch}})
    return (await db[USERS].find_one({"email": EMAIL}))["_id"]


async def inbound_mail(db, uid, rid="m1", sender=HR, **over):
    """A company's mail in the person's Replies inbox, to their apply address."""
    if not await db[AUTO_ALIASES].find_one({"user_id": uid}):
        await db[AUTO_ALIASES].insert_one({"_id": "sai.x7k2", "user_id": uid, "created_at": now()})
    doc = {"_id": rid, "user_id": uid, "alias": "sai.x7k2", "from": sender, "from_name": "Priya Sharma",
           "subject": "Your application", "text": MAIL_TEXT, "company": "Orbit Labs", "title": "Data Analyst",
           "message_id": "<abc123@orbit.example>", "received_at": now(), "source": "address", **over}  # fmt: skip
    await db[AUTO_REPLIES].insert_one(doc)
    return doc


@pytest.fixture
def model(monkeypatch):
    """The AI with a fixed answer (`model.body`); every prompt it got is in `model.prompts`."""

    class M:
        body = "Dear Priya,\n\nThank you for your message. I am interested in the Data Analyst role at Orbit Labs."
        prompts: list[str] = []

    async def fake(text):
        M.prompts.append(text)
        return M.body

    M.prompts = []
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test")
    monkeypatch.setattr(SR, "call_model", fake)
    return M


def to_hr(outbox, addr=HR):
    return [m for m in outbox.sent if m.to.lower() == addr]


async def drafted(client, rid="m1", **body):
    r = await client.post(f"{SMART}/{rid}/draft", json={"consent": True, **body})
    assert r.status_code == 200, r.text
    return r.json()["draft"]


# ---------- I9: Draft a reply ----------


async def test_switch_off_and_consent(client, outbox, db, email_on, model):  # noqa: F811
    uid = await person(client, outbox, db, testers=False)
    await inbound_mail(db, uid)
    assert (await client.get(SMART)).json()["status"] == "soon"
    assert (await client.post(f"{SMART}/m1/draft", json={"consent": True})).status_code == 404
    page = (await client.get(API)).json()
    card = next(c for c in page["cards"] if c["key"] == "smart_reply")
    assert card["status"] == "soon"
    # a tester: off until the consent is ticked
    await save_site(db, {"integrations": {**INTEGRATIONS, "testers": [EMAIL]}})
    st = (await client.get(SMART)).json()
    assert st["status"] == "off" and "180 days" in st["consent"]["text"] and "tap Send" in st["consent"]["text"]
    r = await client.post(f"{SMART}/m1/draft", json={})
    assert r.status_code == 400 and r.json()["error"]["code"] == "consent_needed"
    await drafted(client)
    assert await C.has(db, uid, SR.PURPOSE)
    assert (await client.get(SMART)).json()["status"] == "on"
    # the mail server settings missing: "Coming soon"
    email_on.resend_inbound_secret = ""
    assert (await client.get(SMART)).json()["status"] == "soon"


async def test_a_draft_is_never_sent_without_the_tap(client, outbox, db, email_on, model):  # noqa: F811
    uid = await person(client, outbox, db)
    await inbound_mail(db, uid)
    before = len(outbox.sent)
    d = await drafted(client)
    d = await drafted(client, notes="I can join in 30 days.")  # drafting again replaces the draft, still not sent
    assert d["source"] == "ai" and d["to"] == HR and d["subject"] == "Re: Your application"
    assert d["body"].endswith("Kind regards,\nSai Varsha")
    assert len(outbox.sent) == before and to_hr(outbox) == []
    assert (await db[INT_REPLY_DRAFTS].find_one({"_id": "m1"}))["status"] == "draft"
    # there is no auto-send setting anywhere: not in the site switch, not in the state
    assert not [k for k in INTEGRATIONS if "auto" in k]
    st = (await client.get(SMART)).json()
    assert not [k for k in st if "auto" in k.lower()] and st["sentToday"] == 0
    assert not await db[AUDIT_LOG].find_one({"action": "integrations.smart_reply_sent"})


async def test_send_on_tap_from_the_address_threaded(client, outbox, db, email_on, model):  # noqa: F811
    uid = await person(client, outbox, db)
    await inbound_mail(db, uid)
    d = await drafted(client)
    body = d["body"].replace("I am interested", "I am very interested")
    r = await client.post(f"{SMART}/drafts/{d['id']}/send", json={"body": body})
    assert r.status_code == 200, r.text
    assert r.json()["sent"]["status"] == "sent" and r.json()["sent"]["sentToday"] == 1
    [m] = to_hr(outbox)
    assert m.from_addr == "Sai Varsha via Nm7 <sai.x7k2@apply.nm7.si>" and m.reply_to == "sai.x7k2@apply.nm7.si"
    assert m.subject == "Re: Your application"
    assert m.headers == {"In-Reply-To": "<abc123@orbit.example>", "References": "<abc123@orbit.example>"}
    assert "I am very interested" in m.text and "sent this reply from Nm7" in m.text
    row = await db[INT_REPLY_DRAFTS].find_one({"_id": "m1"})
    assert row["status"] == "sent" and row["edited"] is True and row["from"] == "sai.x7k2@apply.nm7.si"
    assert (await db[AUTO_REPLIES].find_one({"_id": "m1"}))["answered_at"]
    a = await db[AUDIT_LOG].find_one({"action": "integrations.smart_reply_sent"})
    assert a["target"] == "m1" and a["data"]["to_domain"] == "orbit.example"
    # never twice for one mail: neither a second tap nor a new draft
    r = await client.post(f"{SMART}/drafts/{d['id']}/send", json={"body": body})
    assert r.status_code == 409 and r.json()["error"]["code"] == "answered"
    assert (await client.post(f"{SMART}/m1/draft", json={})).status_code == 409
    assert len(to_hr(outbox)) == 1
    # an empty reply is not sent
    await inbound_mail(db, uid, rid="m2")
    d2 = await drafted(client, rid="r:m2")  # the inbox's own id ("r:...") works too
    r = await client.post(f"{SMART}/drafts/{d2['id']}/send", json={"body": "  "})
    assert r.status_code == 400 and r.json()["error"]["code"] == "empty"


async def test_only_as_a_reply_to_a_mail_that_came_in(client, outbox, db, email_on, model):  # noqa: F811
    uid = await person(client, outbox, db)
    # someone else's mail, or no mail at all
    await db[AUTO_REPLIES].insert_one({"_id": "x1", "user_id": "other", "from": HR, "subject": "", "text": ""})
    assert (await client.post(f"{SMART}/x1/draft", json={"consent": True})).status_code == 404
    assert (await client.post(f"{SMART}/nope/draft", json={"consent": True})).status_code == 404
    assert (await client.post(f"{SMART}/drafts/nope/send", json={"body": "Hello there"})).status_code == 404
    # addresses that don't read replies, Nm7's own domain, a blocked company
    cases = {"no-reply@jobsite.example": "no_reply", "notifications@naukri.example": "no_reply",
             "noreply+jobs@orbit.example": "no_reply", "ravi.ab12@apply.nm7.si": "own_domain",
             "hr@blocked.example": "blocked"}  # fmt: skip
    await emailing.block(db, "@blocked.example", "optout")
    for i, (sender, why) in enumerate(cases.items()):
        await inbound_mail(db, uid, rid=f"n{i}", sender=sender)
        r = await client.post(f"{SMART}/n{i}/draft", json={"consent": True})
        assert r.status_code == 409 and r.json()["error"]["code"] == why, sender
    await inbound_mail(db, uid, rid="v1", verify_link="https://jobs.example/verify?t=1")
    assert (await client.post(f"{SMART}/v1/draft", json={})).json()["error"]["code"] == "no_reply"
    # a draft whose address was changed is refused: only ever the address that wrote
    await inbound_mail(db, uid, rid="ok1")
    d = await drafted(client, rid="ok1")
    await db[INT_REPLY_DRAFTS].update_one({"_id": d["id"]}, {"$set": {"to": "someone@else.example"}})
    r = await client.post(f"{SMART}/drafts/{d['id']}/send", json={"body": "Hello"})
    assert r.status_code == 409
    # the company opted out after the draft was made
    await inbound_mail(db, uid, rid="ok2", sender="hr@late.example")
    d = await drafted(client, rid="ok2")
    await emailing.block(db, "hr@late.example", "optout")
    r = await client.post(f"{SMART}/drafts/{d['id']}/send", json={"body": "Hello"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "blocked"
    assert outbox.sent == [m for m in outbox.sent if m.to.lower() == EMAIL]  # nothing went to any company


async def test_daily_send_cap(client, outbox, db, email_on, model):  # noqa: F811
    uid = await person(client, outbox, db, smart_reply_per_day=2)
    for i in range(3):
        await inbound_mail(db, uid, rid=f"c{i}", sender=f"hr{i}@orbit.example")
    for i in range(2):
        d = await drafted(client, rid=f"c{i}")
        assert (await client.post(f"{SMART}/drafts/{d['id']}/send", json={"body": d["body"]})).status_code == 200
    d = await drafted(client, rid="c2")
    r = await client.post(f"{SMART}/drafts/{d['id']}/send", json={"body": d["body"]})
    assert r.status_code == 429 and r.json()["error"]["code"] == "daily_cap" and "2 replies a day" in r.text
    assert (await db[INT_REPLY_DRAFTS].find_one({"_id": "c2"}))["status"] == "draft"  # kept for tomorrow
    assert (await client.get(SMART)).json()["sentToday"] == 2
    assert len([m for m in outbox.sent if m.to.endswith("@orbit.example")]) == 2


async def test_demo_and_review_accounts_never_send(client, outbox, db, email_on, model):  # noqa: F811
    uid = await person(client, outbox, db)
    await inbound_mail(db, uid)
    d = await drafted(client)
    await db[USERS].update_one({"_id": uid}, {"$set": {"demo": True}})
    assert (await client.post(f"{SMART}/drafts/{d['id']}/send", json={"body": "Hi"})).status_code == 404
    assert to_hr(outbox) == []


async def test_ai_allowance_is_used_and_limited(client, outbox, db, email_on, model, monkeypatch):  # noqa: F811
    uid = await person(client, outbox, db)
    await inbound_mail(db, uid)
    d = await drafted(client)
    assert d["source"] == "ai" and len(model.prompts) == 1
    day = ai_quota.today()
    assert (await db[AI_USAGE].find_one({"_id": f"{day}|person|smart_reply|{uid}"}))["n"] == 1
    assert (await db[AI_USAGE].find_one({"_id": f"{day}|stat|smart_reply|calls"}))["n"] == 1
    # the allowance used up: no AI call, a plain reply with no facts in it
    monkeypatch.setitem(ai_quota.PER_PERSON, "smart_reply", 1)
    d = await drafted(client)
    assert d["source"] == "template" and len(model.prompts) == 1 and "10 times a day" in d["note"]
    assert d["body"].startswith("Dear Priya,") and not re.search(r"\d", d["body"])
    # no AI key at all: the plain reply too
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "")
    assert (await drafted(client))["source"] == "template" and len(model.prompts) == 1


async def test_the_draft_never_invents_facts_dates_or_salary(client, outbox, db, email_on, model):  # noqa: F811
    uid = await person(client, outbox, db)
    await inbound_mail(db, uid)
    bad = [
        "Dear Priya,\n\nI have 5 years of experience at Google.",  # a number and a company not on the resume
        "Dear Priya,\n\nI know Kubernetes and AWS very well.",  # skills not on the resume
        "Dear Priya,\n\nMonday at 10 AM works for me.",  # a time the person never gave (it is only in the mail)
        "Dear Priya,\n\nMy expected CTC is flexible and I can join immediately.",  # salary / notice not given
        "Dear Priya,\n\nYou can call me on +91 98765 43210.",  # contact details
        "Dear Priya,\n\nAs a Senior Data Analyst I would love to talk.",  # a title the resume doesn't have
    ]
    for body in bad:
        model.body = body
        d = await drafted(client)
        assert d["source"] == "template", body
        assert "isn't in your resume" in d["note"]
    assert (await db[AI_USAGE].find_one({"_id": f"{ai_quota.today()}|stat|smart_reply|dropped"}))["n"] == len(bad)
    # the person's own words count: a time they typed may be used
    model.body = "Dear Priya,\n\nThank you. Monday at 10 AM works for me for the call."
    assert (await drafted(client, notes="I am free Monday at 10 AM"))["source"] == "ai"
    # facts on the resume are fine
    model.body = "Dear Priya,\n\nThank you. In my Data Analyst Intern role at Northwind Retail I used Python and SQL."
    assert (await drafted(client))["source"] == "ai"
    # the prompt: the rules, the resume without its personal block, the mail as information only
    p = model.prompts[-1]
    assert "Use ONLY facts in <resume> and <you_said>" in p and "Never agree to, suggest or confirm a date" in p
    assert "Northwind Retail" in p and MAIL_TEXT in p
    assert "98765" not in p and "sai@example.com" not in p
    assert SR.SCHEMA["additionalProperties"] is False and SR.SCHEMA["required"] == ["body"]


async def test_the_real_model_call_goes_through_the_shared_client(client, outbox, db, email_on, monkeypatch):  # noqa: F811
    api = mock_claude(monkeypatch, SR)
    api.replies["claude-haiku-5-5"] = reply({"body": "Dear Priya,\n\nThank you for your message."})
    uid = await person(client, outbox, db)
    await inbound_mail(db, uid)
    d = await drafted(client)
    assert d["source"] == "ai" and "Thank you for your message." in d["body"]
    assert len(api.sent) == 1 and "Use ONLY facts in <resume>" in json.dumps(api.bodies()[0])


async def test_withdraw_deletes_drafts_and_records(client, outbox, db, email_on, model):  # noqa: F811
    uid = await person(client, outbox, db)
    await inbound_mail(db, uid)
    await inbound_mail(db, uid, rid="m2", sender="hr2@orbit.example")
    d = await drafted(client)
    await client.post(f"{SMART}/drafts/{d['id']}/send", json={"body": d["body"]})
    await drafted(client, rid="m2")
    assert await db[INT_REPLY_DRAFTS].count_documents({"user_id": uid}) == 2
    st = (await client.delete(SMART)).json()
    assert st["status"] == "off" and not st["hasConsent"]
    assert await db[INT_REPLY_DRAFTS].count_documents({"user_id": uid}) == 0
    assert (await client.post(f"{SMART}/m2/draft", json={})).status_code == 400  # the consent again first
    # a draft thrown away
    d = await drafted(client, rid="m2")
    assert (await client.delete(f"{SMART}/drafts/{d['id']}")).json()["deleted"] == 1
    assert R.TYPES[SR.DATA_TYPE].purpose == SR.PURPOSE and R.TYPES[SR.DATA_TYPE].days == 180


async def test_erased_with_the_account(client, outbox, db, email_on, model):  # noqa: F811
    from app.me.erase import erase_user_data

    uid = await person(client, outbox, db)
    await inbound_mail(db, uid)
    await drafted(client)
    await client.post(f"{IMPORT}/preview", json={"source": "naukri", "fields": NAUKRI, "consent": True})
    assert await db[INT_IMPORTS].count_documents({"user_id": uid}) == 1
    await erase_user_data(db, uid)
    assert await db[INT_REPLY_DRAFTS].count_documents({"user_id": uid}) == 0
    assert await db[INT_IMPORTS].count_documents({"user_id": uid}) == 0


async def test_the_mail_keeps_its_message_id_for_threading(client, outbox, db, email_on):  # noqa: F811
    from tests.test_integrations_address import mail, turned_on

    uid, addr = await turned_on(client, outbox, db)
    r = await hook(client, mail(addr, headers=[{"name": "Message-ID", "value": "<m-42@orbit.example>"}]))
    assert r.json()["stored"], r.text
    assert (await db[AUTO_REPLIES].find_one({"user_id": uid}))["message_id"] == "<m-42@orbit.example>"
    assert inbound  # the webhook path is the real one


# ---------- I10: Profile import ----------

# what the browser's readers send (frontend/src/lib/import, see profileImport.test.js for the same files read)
LINKEDIN = {
    "headline": "Student at JNTU Hyderabad",
    "location": "Hyderabad, Telangana, India",
    "summary": "I am a final year student. I like computers.",
    "skills": ["SQL", "Python", "Communication"],
    "exp": [{"company": "Acme Analytics", "role": "Data Intern", "from": "2024-01", "to": "2024-06",
             "description": "Made weekly sales reports in Excel."}],
    "edu": [{"institution": "JNTU Hyderabad", "degree": "Bachelor of Technology - BTech", "field": "Computer Science",
             "from": "2020", "to": "2024"}],
    "certs": [{"name": "Google Data Analytics"}],
    "links": {"linkedin": "linkedin.com/in/ravi-kumar"},
    "email": "ravi@example.com", "phone": "+91 98765 43210",  # never used
}  # fmt: skip
NAUKRI = {
    "headline": "Data Analyst with SQL and Power BI",
    "skills": ["SQL", "Power BI", "Advanced Excel"],
    "exp": [{"company": "Brightpath Retail", "role": "MIS Executive", "description": "Call me on 9876543210 or "
             "mail ravi@example.com. Prepared daily MIS reports."}],
}  # fmt: skip


async def test_import_switch_and_consent(client, outbox, db):
    await person(client, outbox, db, testers=False)
    assert (await client.get(IMPORT)).json()["status"] == "soon"
    r = await client.post(f"{IMPORT}/preview", json={"source": "linkedin_pdf", "fields": LINKEDIN, "consent": True})
    assert r.status_code == 404
    await save_site(db, {"integrations": {**INTEGRATIONS, "profile_import_on": True}})
    card = next(c for c in (await client.get(API)).json()["cards"] if c["key"] == "profile_import")
    assert card["status"] == "on" and "1 day" in card["consent"]["text"] and "passwords" in card["consent"]["text"]
    r = await client.post(f"{IMPORT}/preview", json={"source": "linkedin_pdf", "fields": LINKEDIN})
    assert r.status_code == 400 and r.json()["error"]["code"] == "consent_needed"
    r = await client.post(f"{IMPORT}/preview", json={"source": "scrape", "fields": {}, "consent": True})
    assert r.status_code == 422  # only the listed sources


async def test_preview_then_confirm_only_the_ticked_fields(client, outbox, db):
    uid = await person(client, outbox, db)
    before = (await db[RESUMES].find_one({"user_id": uid, "active": True}))["data"]
    r = await client.post(f"{IMPORT}/preview", json={"source": "linkedin_pdf", "fields": LINKEDIN, "consent": True})
    assert r.status_code == 200, r.text
    p = r.json()
    by = {c["key"]: c for c in p["changes"]}
    assert by["headline"] == {"key": "headline", "label": "Headline", "kind": "set", "current": before["personal"]
                              ["headline"], "proposed": "Student at JNTU Hyderabad", "replaces": True}  # fmt: skip
    assert by["skills"]["items"] == ["Communication"]  # SQL and Python are on the resume already
    assert by["exp"]["items"][0]["company"] == "Acme Analytics" and by["edu"]["kind"] == "add"
    assert "links.linkedin" in by
    # nothing written yet
    assert (await db[RESUMES].find_one({"user_id": uid, "active": True}))["data"] == before
    # the confirm with only two fields ticked
    r = await client.post(f"{IMPORT}/{p['id']}/apply", json={"accept": ["skills", "exp"]})
    assert r.status_code == 200 and r.json()["applied"] == ["skills", "exp"]
    after = (await db[RESUMES].find_one({"user_id": uid, "active": True}))["data"]
    assert after["personal"] == before["personal"]  # the headline was not ticked: unchanged
    assert after["summary"] == before["summary"] and after["edu"] == before["edu"]
    assert after["skillGroups"][0]["value"] == "Python, SQL, Statistics, Communication"
    assert [e["company"] for e in after["exp"]] == ["Northwind Retail", "Acme Analytics"]  # added, nothing removed
    a = await db[AUDIT_LOG].find_one({"action": "integrations.profile_import"})
    assert a["data"] == {"source": "linkedin_pdf", "fields": ["skills", "exp"]}
    # the preview is gone: it can't be applied twice
    assert await db[INT_IMPORTS].count_documents({}) == 0
    assert (await client.post(f"{IMPORT}/{p['id']}/apply", json={"accept": ["headline"]})).status_code == 404
    # nothing ticked: nothing written
    p = (await client.post(f"{IMPORT}/preview", json={"source": "linkedin_pdf", "fields": LINKEDIN})).json()
    assert (await client.post(f"{IMPORT}/{p['id']}/apply", json={"accept": []})).status_code == 400
    assert (await client.delete(f"{IMPORT}/{p['id']}")).json()["deleted"] == 1


async def test_contact_details_are_never_imported(client, outbox, db):
    uid = await person(client, outbox, db)
    p = (await client.post(f"{IMPORT}/preview", json={"source": "naukri", "fields": NAUKRI, "consent": True})).json()
    text = json.dumps(p)
    assert "9876543210" not in text and "ravi@example.com" not in text and "98765" not in text
    assert "Prepared daily MIS reports." in text
    r = await client.post(f"{IMPORT}/{p['id']}/apply", json={"accept": [c["key"] for c in p["changes"]]})
    assert r.status_code == 200
    d = (await db[RESUMES].find_one({"user_id": uid, "active": True}))["data"]
    assert d["personal"]["email"] == "sai@example.com" and d["personal"]["headline"] == NAUKRI["headline"]
    assert "Power BI" not in d["skillGroups"][0]["value"] and "Advanced Excel" in d["skillGroups"][0]["value"]
    p = (await client.post(f"{IMPORT}/preview", json={"source": "linkedin_pdf", "fields": LINKEDIN})).json()
    assert "ravi@example.com" not in json.dumps(p) and "phone" not in json.dumps(p)


async def test_an_other_persons_preview_cannot_be_used(client, outbox, db, make_client):
    await person(client, outbox, db)
    p = (await client.post(f"{IMPORT}/preview", json={"source": "naukri", "fields": NAUKRI, "consent": True})).json()
    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    await save_site(db, {"integrations": {**INTEGRATIONS, "profile_import_on": True}})
    await other.post(f"{IMPORT}/preview", json={"source": "naukri", "fields": {}, "consent": True})
    assert (await other.post(f"{IMPORT}/{p['id']}/apply", json={"accept": ["skills"]})).status_code == 404


# GitHub's public API, mocked: no request leaves the test
def github_api(user=None, repos=None, status=200, repo_status=200, headers=None):
    calls = []

    def handle(req):
        calls.append(req)
        assert req.url.host == "api.github.com" and req.method == "GET"
        assert "authorization" not in {k.lower() for k in req.headers}  # no token, no sign-in
        if req.url.path.endswith("/repos"):
            return httpx.Response(repo_status, json=repos or [], headers=headers or {})
        return httpx.Response(status, json=user or {"message": "Not Found"}, headers=headers or {})

    return httpx.MockTransport(handle), calls


USER = {"login": "ravi-kumar", "type": "User", "name": "Ravi Kumar", "blog": "ravi.dev", "public_repos": 4}
REPOS = [
    {"name": "sales-dashboard", "description": "Sales dashboard in Python", "language": "Python",
     "stargazers_count": 12, "fork": False, "archived": False, "pushed_at": "2026-10-01T00:00:00Z",
     "topics": ["pandas", "streamlit"]},
    {"name": "portfolio", "description": "My site", "language": "TypeScript", "stargazers_count": 3, "fork": False,
     "pushed_at": "2026-11-01T00:00:00Z"},
    {"name": "react", "description": "fork", "language": "JavaScript", "stargazers_count": 999, "fork": True},
    {"name": "etl", "description": "", "language": "Python", "stargazers_count": 0, "fork": False,
     "pushed_at": "2025-01-01T00:00:00Z"},
]  # fmt: skip


async def test_github_import_with_the_public_api_mocked(client, outbox, db, monkeypatch):
    uid = await person(client, outbox, db)
    t, calls = github_api(USER, REPOS)
    monkeypatch.setattr(PI, "HTTP_CLIENT", t)
    r = await client.post(f"{IMPORT}/github", json={"username": "https://github.com/ravi-kumar", "consent": True})
    assert r.status_code == 200, r.text
    by = {c["key"]: c for c in r.json()["changes"]}
    assert [str(c.url) for c in calls] == [
        "https://api.github.com/users/ravi-kumar",
        "https://api.github.com/users/ravi-kumar/repos?type=owner&sort=pushed&per_page=50",
    ]
    assert by["skills"]["items"] == ["TypeScript"]  # Python is on the resume; the fork's JavaScript is not counted
    assert [p["title"] for p in by["proj"]["items"]] == ["sales-dashboard", "portfolio", "etl"]
    assert by["proj"]["items"][0]["links"] == [{"url": "github.com/ravi-kumar/sales-dashboard", "label": "GitHub"}]
    assert by["proj"]["items"][0]["tech"] == "Python, pandas, streamlit"
    assert by["links.github"]["proposed"] == "github.com/ravi-kumar"
    r = await client.post(f"{IMPORT}/{r.json()['id']}/apply", json={"accept": ["proj", "links.github"]})
    d = (await db[RESUMES].find_one({"user_id": uid, "active": True}))["data"]
    assert [p["title"] for p in d["proj"]] == ["Sales Dashboard Revamp", "sales-dashboard", "portfolio", "etl"]
    assert d["links"]["github"] == "github.com/ravi-kumar" and "TypeScript" not in json.dumps(d["skillGroups"])


async def test_github_errors_and_rate_limits(client, outbox, db, monkeypatch):
    await person(client, outbox, db)
    reset = str(int(now().timestamp()) + 600)
    cases = [
        (github_api(status=404), 404, "github_not_found"),
        (github_api(status=403, headers={"x-ratelimit-remaining": "0", "x-ratelimit-reset": reset}), 429,
         "github_busy"),
        (github_api(USER, repo_status=429, headers={"retry-after": "120"}), 429, "github_busy"),
        (github_api(status=500), 502, "github_down"),
        (github_api({**USER, "type": "Organization"}), 400, "github_username"),
    ]  # fmt: skip
    for (t, _), status, code in cases:
        monkeypatch.setattr(PI, "HTTP_CLIENT", t)
        r = await client.post(f"{IMPORT}/github", json={"username": "ravi-kumar", "consent": True})
        assert r.status_code == status and r.json()["error"]["code"] == code, (code, r.text)
        if code == "github_busy":
            assert "try again in" in r.json()["error"]["message"] and r.headers["retry-after"]

    def down(req):
        raise httpx.ConnectError("no network")

    monkeypatch.setattr(PI, "HTTP_CLIENT", httpx.MockTransport(down))
    r = await client.post(f"{IMPORT}/github", json={"username": "ravi-kumar"})
    assert r.status_code == 502
    for bad in ("-ravi", "ravi--kumar", "a" * 40, "ravi kumar", "../users"):
        t, calls = github_api(USER, REPOS)
        monkeypatch.setattr(PI, "HTTP_CLIENT", t)
        r = await client.post(f"{IMPORT}/github", json={"username": bad})
        assert r.status_code == 400 and calls == [], bad
    # our own limit on lookups
    monkeypatch.setattr(PI, "GITHUB_RULES", [(1, PI.timedelta(hours=1))])
    monkeypatch.setattr(PI, "HTTP_CLIENT", github_api(USER, REPOS)[0])
    assert (await client.post(f"{IMPORT}/github", json={"username": "ravi-kumar"})).status_code == 429


async def test_import_preview_kept_a_day_and_withdraw(client, outbox, db):
    uid = await person(client, outbox, db)
    await client.post(f"{IMPORT}/preview", json={"source": "naukri", "fields": NAUKRI, "consent": True})
    row = await db[INT_IMPORTS].find_one({"user_id": uid})
    assert 23 * 3600 < (row["expires_at"] - row["created_at"]).total_seconds() <= 24 * 3600
    assert R.TYPES[PI.DATA_TYPE].days == 1 and R.TYPES[PI.DATA_TYPE].purpose == PI.PURPOSE
    st = (await client.delete(IMPORT)).json()
    assert not st["hasConsent"] and await db[INT_IMPORTS].count_documents({"user_id": uid}) == 0


async def test_admin_switches_are_off_by_default_and_audited(db, admin_client):
    site = await get_site(db)
    assert site["integrations"]["smart_reply_on"] is False and site["integrations"]["profile_import_on"] is False
    assert site["integrations"]["smart_reply_per_day"] == 10
    owner = await admin_client()
    s = (await owner.get("/api/admin/settings")).json()["integrations"]
    # this step's switches (the other integration steps add their own, all off too)
    mine = {"addressOn": False, "testers": [], "smartReplyOn": False, "smartReplyPerDay": 10, "profileImportOn": False}
    assert {k: s[k] for k in mine} == mine
    assert not any(v for k, v in s.items() if k.endswith("On"))
    body = {"integrations": {"addressOn": False, "testers": [], "profileImportOn": True, "smartReplyPerDay": 5}}
    r = await owner.put("/api/admin/settings", json=body)
    assert r.status_code == 200, r.text
    got = r.json()["integrations"]
    assert got["profileImportOn"] is True and got["smartReplyOn"] is False and got["smartReplyPerDay"] == 5
    # an older admin page that only sends the address switch leaves the new switches as they are
    r = await owner.put("/api/admin/settings", json={"integrations": {"addressOn": True, "testers": []}})
    assert r.json()["integrations"]["profileImportOn"] is True and r.json()["integrations"]["addressOn"] is True
    entry = await db[AUDIT_LOG].find_one({"action": "settings.changed", "data.integrations": {"$exists": True}})
    assert entry
