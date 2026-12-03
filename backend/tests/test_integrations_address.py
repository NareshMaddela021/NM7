"""Integrations, step A: the Nm7 application address (name.x7k2@apply.nm7.si for company job sites).

Behind Admin's switch (OFF: "Coming soon" except testers); its own consent; the address made once, unique and
collision-safe; mail accepted only while the address is on (unknown or turned-off addresses: refused, nothing stored);
the webhook's signature; spam verdicts, SPF/DKIM/DMARC, spam phrases, size and rate limits; "verify your email" mails
shown with their link, which Nm7 never opens; the existing reply labels; forwarding to the person's confirmed email;
turning it off stops mail at once and deletes its mails; kept 180 days; erased with the account."""

import re
from datetime import timedelta

import httpx
import pytest

from app.autoapply import emailing, inbound, replies
from app.core.db import AUDIT_LOG, AUTO_ALIASES, AUTO_REPLIES, TRUST_CONSENTS, USERS
from app.core.time import now
from app.integrations import address as A
from app.site import save_site
from app.trust import consent as C
from app.trust import retention as R
from tests.conftest import signup
from tests.test_auto_apply_a3 import email_on, hook  # noqa: F401

EMAIL = "sai@example.com"
API = "/api/me/integrations"
ADDR = re.compile(r"^[a-z]{1,16}\.[a-z0-9]{4}@apply\.nm7\.si$")


async def person(client, outbox, db, testers=True, verify=True, email=EMAIL, name="Sai Varsha"):
    await signup(client, outbox, email=email, name=name, verify=verify)
    if testers:
        await save_site(db, {"integrations": {"address_on": False, "testers": [email]}})
    return (await db[USERS].find_one({"email": email}))["_id"]


def card(page):
    return next(c for c in page["cards"] if c["key"] == "address")


async def turned_on(client, outbox, db):
    uid = await person(client, outbox, db)
    r = await client.post(f"{API}/address", json={"consent": True})
    assert r.status_code == 200, r.text
    return uid, card(r.json())["address"]


def mail(to, **data):
    base = {"email_id": None, "from": "Naukri <no-reply@jobsite.example>", "to": [to], "subject": "Hello"}
    return {"type": "email.received", "data": {**base, "text": "Hi there.", **data}}


@pytest.fixture
def no_links(monkeypatch):
    """Any HTTP request made while handling a mail fails the test (and is recorded)."""
    calls = []

    def refuse(req):
        calls.append(str(req.url))
        raise AssertionError(f"an HTTP request was made: {req.url}")

    t = httpx.MockTransport(refuse)
    monkeypatch.setattr(inbound, "HTTP_CLIENT", t)
    monkeypatch.setattr(replies, "HTTP_CLIENT", t)
    real = httpx.AsyncClient.send

    async def spy(self, request, *a, **k):
        if request.url.host != "test":  # the test's own calls to the API are fine; anything else is not
            calls.append(str(request.url))
        return await real(self, request, *a, **k)

    monkeypatch.setattr(httpx.AsyncClient, "send", spy)
    return calls


# ---------- the address ----------


async def test_address_made_once_unique_and_collision_safe(db, monkeypatch, email_on):  # noqa: F811
    assert emailing._first_name("Śrī Devi") == "sri" and emailing._first_name("  ") == "candidate"
    assert emailing._first_name("O'Brien-Smith Jr") == "obriensmith"
    got = set()
    for i in range(30):
        a = await emailing.apply_address(db, {"_id": f"u{i}", "name": "Sai Varsha"})
        assert ADDR.match(a) and a.startswith("sai.")
        got.add(a)
    assert len(got) == 30
    assert await emailing.apply_address(db, {"_id": "u0", "name": "Sai"}) in got  # kept, not made again
    # a code already taken: the next one is tried
    await db[AUTO_ALIASES].insert_one({"_id": "ravi.abc2", "user_id": "other", "created_at": now()})
    seq = iter("abc2" + "def3")
    monkeypatch.setattr(emailing.secrets, "choice", lambda _chars: next(seq))
    assert await emailing.apply_address(db, {"_id": "new", "name": "Ravi"}) == "ravi.def3@apply.nm7.si"


async def test_switch_off_shows_coming_soon_and_turning_on_needs_consent(client, outbox, db, email_on):  # noqa: F811
    uid = await person(client, outbox, db, testers=False)
    page = (await client.get(API)).json()
    keys = [c["key"] for c in page["cards"]]
    assert keys[:5] == ["address", "site_password", "chrome_helper", "platforms", "sources"]  # later steps add more
    assert all(c["status"] == "soon" for c in page["cards"])
    assert (await client.post(f"{API}/address", json={"consent": True})).status_code == 404
    assert await db[AUTO_ALIASES].count_documents({}) == 0
    # a tester while the switch is off
    await save_site(db, {"integrations": {"address_on": False, "testers": [EMAIL]}})
    c = card((await client.get(API)).json())
    assert c["status"] == "off" and c["address"] == "" and "180 days" in c["consent"]["text"]
    r = await client.post(f"{API}/address", json={"consent": False})
    assert r.status_code == 400 and r.json()["error"]["code"] == "consent_needed"
    assert await db[AUTO_ALIASES].count_documents({}) == 0
    c = card((await client.post(f"{API}/address", json={"consent": True})).json())
    assert c["status"] == "on" and ADDR.match(c["address"]) and c["address"].startswith("sai.")
    assert await C.has(db, uid, A.PURPOSE)
    assert await db[AUDIT_LOG].count_documents({"action": "integrations.address_on"}) == 1
    # everyone once Admin turns it on; the server settings missing: "Coming soon" again
    await save_site(db, {"integrations": {"address_on": True, "testers": []}})
    assert card((await client.get(API)).json())["status"] == "on"
    email_on.resend_inbound_secret = ""
    assert card((await client.get(API)).json())["status"] == "on"  # already on: still shown so it can be turned off
    assert (await client.delete(f"{API}/address")).status_code == 200
    assert card((await client.get(API)).json())["status"] == "soon"


async def test_unconfirmed_email_and_demo_cannot_turn_on(client, outbox, db, email_on):  # noqa: F811
    await person(client, outbox, db, verify=False)
    r = await client.post(f"{API}/address", json={"consent": True})
    assert r.status_code in (400, 401, 403)
    assert await db[AUTO_ALIASES].count_documents({}) == 0
    assert not A.allowed({"integrations": {"address_on": True}}, {"_id": "d", "demo": True})


# ---------- mail coming in ----------


async def test_mail_accepted_only_for_active_addresses(client, outbox, db, email_on, no_links):  # noqa: F811
    uid = await person(client, outbox, db)
    # an address made by Auto Apply 2.0 but never turned on here, and never used to email a company: refused
    made = await emailing.apply_address(db, await db[USERS].find_one({"_id": uid}))
    r = (await hook(client, mail(made))).json()
    assert r["stored"] is False and r["reason"] == "inactive"
    assert (await hook(client, mail("nobody.zz99@apply.nm7.si"))).json()["reason"] == "unknown_address"
    assert await db[AUTO_REPLIES].count_documents({}) == 0
    # turned on: stored, labelled, forwarded to the person's own email
    c = card((await client.post(f"{API}/address", json={"consent": True})).json())
    assert c["address"] == made  # the same address, kept
    n = len(outbox.sent)
    ev = mail(made, subject="Your application at Orbit", text="Could you please share your notice period?")
    r = (await hook(client, ev)).json()
    assert r["stored"] and r["source"] == "address" and r["forwarded"] and r["verifyLink"] == ""
    rep = await db[AUTO_REPLIES].find_one({"user_id": uid})
    assert rep["source"] == "address" and rep["label"] == "conversation" and rep["label_by"] == "rules"
    assert rep["item_id"] is None and rep["attachments"] == 0
    fwd = outbox.sent[n]
    assert fwd.to == EMAIL and fwd.reply_to == "no-reply@jobsite.example" and made in fwd.text
    assert "notice period" in fwd.text
    mails = card((await client.get(API)).json())["mails"]
    assert mails[0]["subject"] == "Your application at Orbit" and mails[0]["forwarded"]
    assert no_links == []
    # never a loop from another apply address
    assert (await hook(client, mail(made, **{"from": "x.ab12@apply.nm7.si"}))).json()["reason"] == "own_domain"


async def test_bad_signature_refused(client, outbox, db, email_on):  # noqa: F811
    uid, addr = await turned_on(client, outbox, db)
    r = await hook(client, mail(addr), sig="v1,bm90LXRoZS1zaWduYXR1cmU=")
    assert r.status_code == 401
    r = await hook(client, mail(addr), secret="whsec_" + "b3RoZXItc2VjcmV0")
    assert r.status_code == 401
    assert await db[AUTO_REPLIES].count_documents({"user_id": uid}) == 0


@pytest.mark.parametrize(
    ("extra", "reason"),
    [
        ({"subject": "You have won a lottery", "text": "Claim your prize now."}, "spam_words"),
        ({"text": "Pay the registration fee to get the job."}, "spam_words"),
        ({"headers": [{"name": "X-SES-Spam-Verdict", "value": "FAIL"}]}, "spam_verdict"),
        ({"headers": {"X-SES-Virus-Verdict": "FAIL"}}, "virus"),
        ({"headers": {"Authentication-Results": "mx.example; spf=pass; dkim=pass; dmarc=fail"}}, "dmarc_fail"),
        ({"headers": {"Authentication-Results": "mx.example; spf=fail; dkim=fail"}}, "auth_fail"),
        ({"text": " ".join(f"https://x.example/{i}" for i in range(50))}, "too_many_links"),
        ({"attachments": [{"filename": f"{i}.pdf", "size": 10} for i in range(11)]}, "too_big"),
        ({"attachments": [{"filename": "big.zip", "size": 20_000_000}]}, "too_big"),
        ({"text": "a" * 250_000}, "too_big"),
    ],
)
async def test_spam_and_size_refused(client, outbox, db, email_on, extra, reason):  # noqa: F811
    uid, addr = await turned_on(client, outbox, db)
    n = len(outbox.sent)
    r = (await hook(client, mail(addr, **extra))).json()
    assert r["stored"] is False and r["reason"] == reason
    assert await db[AUTO_REPLIES].count_documents({}) == 0 and len(outbox.sent) == n
    # one that passes the checks (SPF / DKIM pass) is kept
    ok = {"headers": {"Authentication-Results": "mx.example; spf=pass; dkim=pass; dmarc=pass"}}
    assert (await hook(client, mail(addr, **ok))).json()["stored"]


async def test_rate_limits_per_address_and_site(client, outbox, db, email_on, monkeypatch):  # noqa: F811
    uid, addr = await turned_on(client, outbox, db)
    monkeypatch.setattr(A, "PER_ADDRESS_HOUR", 2)
    assert (await hook(client, mail(addr))).json()["stored"]
    assert (await hook(client, mail(addr))).json()["stored"]
    r = (await hook(client, mail(addr))).json()
    assert r["stored"] is False and r["reason"] == "rate_address"
    assert await db[AUTO_REPLIES].count_documents({"user_id": uid}) == 2
    monkeypatch.setattr(A, "PER_ADDRESS_HOUR", 100)
    monkeypatch.setattr(A, "SITE_DAY", 2)
    assert (await hook(client, mail(addr))).json()["reason"] == "rate_site"


async def test_verification_mail_shows_link_and_never_opens_it(client, outbox, db, email_on, no_links):  # noqa: F811
    uid, addr = await turned_on(client, outbox, db)
    n = len(outbox.sent)
    html = (
        '<p>Welcome to Orbit careers.</p><p><a href="https://careers.orbit.example/account">Your account</a></p>'
        '<p><a href="https://careers.orbit.example/verify?token=abc123">Verify your email</a></p>'
    )
    r = (await hook(client, mail(addr, subject="Please verify your email", text=None, html=html))).json()
    assert r["stored"] and r["verifyLink"] == "https://careers.orbit.example/verify?token=abc123"
    rep = await db[AUTO_REPLIES].find_one({"user_id": uid})
    assert rep["verify_link"] == r["verifyLink"] and rep["label"] == "task" and rep["label_by"] == "rules"
    fwd = outbox.sent[n]
    assert fwd.subject.startswith("Verify your email · ") and "Nm7 did not open the link" in fwd.text
    assert "open this link to verify" in fwd.text and r["verifyLink"] in fwd.html
    m = card((await client.get(API)).json())["mails"][0]
    assert m["verifyLink"] == r["verifyLink"]
    # "confirm your account" in plain text too
    r = (
        await hook(client, mail(addr, subject="Hi", text="Confirm your account: https://jobs.acme.example/c/77."))
    ).json()
    assert r["verifyLink"] == "https://jobs.acme.example/c/77"
    # an ordinary mail with a link is not a verification mail
    r = (await hook(client, mail(addr, text="Our office: https://acme.example/contact"))).json()
    assert r["verifyLink"] == ""
    assert no_links == []  # Nm7 made no HTTP request at all: no link was opened or fetched


async def test_labels_reuse_the_reply_rules_and_ai_fallback(client, outbox, db, email_on, monkeypatch):  # noqa: F811
    uid, addr = await turned_on(client, outbox, db)
    seen = []
    real = replies.classify

    async def spy(db_, uid_, subject, text):
        seen.append(subject)
        return await real(db_, uid_, subject, text)

    monkeypatch.setattr(replies, "classify", spy)
    invite = "We would like to invite you to an interview."
    r = (await hook(client, mail(addr, subject="Next steps", text=invite))).json()
    assert r["kind"] == "interview" and seen == ["Next steps"]
    rep = await db[AUTO_REPLIES].find_one({"user_id": uid})
    assert rep["label"] == "interview" and rep["label_by"] == "rules"
    r = (await hook(client, mail(addr, subject="Offer", text="We are pleased to offer you the role."))).json()
    assert (await db[AUTO_REPLIES].find_one({"_id": r["reply"]}))["label"] == "offer"
    # the Replies inbox lists them with the Integrations label
    rows = await replies.entries(db, uid)
    assert len(rows) == 2 and all(x["label"] == "Mail to your Nm7 address" for x in rows)
    assert {x["replyLabel"] for x in rows} == {"interview", "offer"}


def test_forward_rules():
    base = {"email": "a@example.com", "email_verified_at": now()}
    assert A.forward_why(base) == "ok"
    assert A.forward_why({**base, "email_verified_at": None}) == "not_confirmed"
    assert A.forward_why({**base, "email_bounced": True}) == "bounced"
    assert A.forward_why({**base, "demo": True}) == "demo"
    assert A.forward_why({**base, "disabled_at": now()}) == "no_inbox"


# ---------- off, retention, erase ----------


async def test_turn_off_stops_mail_at_once_and_deletes_it(client, outbox, db, email_on):  # noqa: F811
    uid, addr = await turned_on(client, outbox, db)
    assert (await hook(client, mail(addr))).json()["stored"]
    c = card((await client.delete(f"{API}/address")).json())
    assert c["status"] == "off" and c["on"] is False and c["address"] == "" and c["mails"] == []
    assert await db[AUTO_REPLIES].count_documents({"user_id": uid}) == 0
    assert not await C.has(db, uid, A.PURPOSE)
    r = (await hook(client, mail(addr))).json()
    assert r["stored"] is False and r["reason"] == "inactive"
    assert await db[AUTO_REPLIES].count_documents({}) == 0
    # back on: the same address
    assert card((await client.post(f"{API}/address", json={"consent": True})).json())["address"] == addr
    # taking the consent back elsewhere (Privacy & consent, a signed link) also stops it
    await C.withdraw(db, uid, A.PURPOSE, "link")
    assert (await db[AUTO_ALIASES].find_one({"user_id": uid}))["integration"]["on"] is False
    assert (await hook(client, mail(addr))).json()["reason"] == "inactive"


async def test_admin_switch_off_stops_mail_for_non_testers(client, outbox, db, email_on):  # noqa: F811
    uid, addr = await turned_on(client, outbox, db)
    await save_site(db, {"integrations": {"address_on": False, "testers": []}})
    assert (await hook(client, mail(addr))).json()["reason"] == "inactive"


async def test_kept_180_days_by_the_retention_job(db):
    t = now()
    rows = [
        {"_id": "old", "user_id": "u", "source": "address", "received_at": t - timedelta(days=181)},
        {"_id": "new", "user_id": "u", "source": "address", "received_at": t - timedelta(days=179)},
        {"_id": "aa", "user_id": "u", "source": "auto_apply", "received_at": t - timedelta(days=400)},
    ]
    await db[AUTO_REPLIES].insert_many(rows)
    assert R.TYPES[A.DATA_TYPE].days == 180 and R.TYPES[A.DATA_TYPE].purpose == A.PURPOSE
    counts = await R.run(db, force=True)
    assert counts[A.DATA_TYPE] == 1
    assert {r["_id"] async for r in db[AUTO_REPLIES].find()} == {"new", "aa"}  # Auto Apply replies are not touched


async def test_erased_with_the_account(client, outbox, db, email_on):  # noqa: F811
    from app.me.erase import erase_user_data

    uid, addr = await turned_on(client, outbox, db)
    assert (await hook(client, mail(addr))).json()["stored"]
    await erase_user_data(db, uid)
    assert await db[AUTO_REPLIES].count_documents({"user_id": uid}) == 0
    assert await db[AUTO_ALIASES].count_documents({"user_id": uid}) == 0
    assert await db[TRUST_CONSENTS].count_documents({"user_id": uid}) == 0
    assert (await hook(client, mail(addr))).json()["reason"] == "unknown_address"


async def test_admin_turns_the_switch_on_audited(db, admin_client):
    owner = await admin_client("owner")
    s = (await owner.get("/api/admin/settings")).json()
    keys = ("addressOn", "sitePasswordOn", "testers", "boardsOn", "googleOn", "microsoftOn")
    assert {k: s["integrations"][k] for k in keys} == {
        "addressOn": False,
        "sitePasswordOn": False,
        "testers": [],
        "boardsOn": False,
        "googleOn": False,
        "microsoftOn": False,
    }
    body = {"integrations": {"addressOn": True, "testers": ["QA@Example.com"]}}
    r = await owner.put("/api/admin/settings", json=body)
    got = r.json()["integrations"]
    assert r.status_code == 200 and {k: got[k] for k in keys} == {
        "addressOn": True,
        "sitePasswordOn": False,
        "testers": ["qa@example.com"],
        "boardsOn": False,
        "googleOn": False,
        "microsoftOn": False,
    }
    assert await db[AUDIT_LOG].count_documents({"action": "settings.changed", "data.integrations": {"$exists": True}})
