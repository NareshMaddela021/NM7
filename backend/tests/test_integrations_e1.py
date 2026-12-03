# ruff: noqa: E501  (long mock mails and assertions)
"""Integrations step E1: Gmail / Outlook read-only job mail (I7), calendars (I8), application sync (I11) and the
control centre (I12).

Google and Microsoft are mocked (FakeProviders): no real network call is made. Covered: the off switches, OAuth state
and PKCE, tokens encrypted at rest and refreshed, only job senders stored, no send / delete / modify call ever made,
calendar events only after the tap (or the person's own setting), tracker cards moved (never "Not selected" without
the tap), disconnect revokes, "Delete all" erases, retention and account erase."""

import base64
import json
import re
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from app.core.config import get_settings
from app.core.db import (
    APPLICATIONS,
    AUDIT_LOG,
    INT_CALENDAR,
    INT_CONNECTIONS,
    INT_EVENTS,
    INT_MAIL,
    INT_OAUTH,
    TRUST_CONSENTS,
    USERS,
)
from app.core.time import now
from app.integrations import calendar as Cal
from app.integrations import connect as K
from app.integrations import mailbox as M
from app.integrations import oauth
from app.site import save_site
from app.trust import consent as C
from app.trust import retention as R
from tests.conftest import signup

EMAIL = "sai@example.com"
API = "/api/me/integrations"
SITE = "https://nm7.si"


def b64(s: str) -> str:
    return base64.urlsafe_b64encode(s.encode()).decode().rstrip("=")


def id_token(email: str) -> str:
    return f"x.{b64(json.dumps({'email': email}))}.y"


class FakeProviders:
    """Google's and Microsoft's endpoints, mocked. Every request is recorded."""

    def __init__(self):
        self.calls: list[tuple[str, str, dict, bytes]] = []
        self.mails: dict[str, list[dict]] = {"google": [], "microsoft": []}
        self.n = 0
        self.refresh_fails = False
        self.scope_override: str | None = None

    def mail(self, provider, mid, sender, subject, text, hours_ago=1):
        self.mails[provider].append({"id": mid, "from": sender, "subject": subject, "text": text,
                                     "at": now() - timedelta(hours=hours_ago)})  # fmt: skip

    def urls(self):
        return [f"{m} {u}" for m, u, _, _ in self.calls]

    def _token(self, provider, form):
        self.n += 1
        if form.get("grant_type") == "refresh_token" and self.refresh_fails:
            return httpx.Response(400, json={"error": "invalid_grant"})
        main = ("https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/calendar.events"
                if provider == "google" else "Mail.Read Calendars.ReadWrite")  # fmt: skip
        scope = self.scope_override if self.scope_override is not None else f"openid email {main}"
        body = {"access_token": f"{provider}-access-{self.n}", "expires_in": 3600, "scope": scope,
                "id_token": id_token(f"me@{provider}.example")}  # fmt: skip
        if form.get("grant_type") == "authorization_code" or provider == "microsoft":
            body["refresh_token"] = f"{provider}-refresh-{self.n}"
        return httpx.Response(200, json=body)

    def handler(self, req: httpx.Request) -> httpx.Response:
        form = {k: v[0] for k, v in parse_qs(req.content.decode()).items()} if req.content else {}
        url = str(req.url)
        base = url.split("?")[0]
        self.calls.append((req.method, base, form, req.content))
        q = {k: v for k, v in parse_qs(urlparse(url).query).items()}
        if base == oauth.GOOGLE_TOKEN:
            return self._token("google", form)
        if base.startswith(oauth.MS_LOGIN) and base.endswith("/token"):
            return self._token("microsoft", form)
        if base == oauth.GOOGLE_REVOKE:
            return httpx.Response(200)
        if base == f"{oauth.GMAIL}/messages" and req.method == "GET":
            return httpx.Response(200, json={"messages": [{"id": m["id"]} for m in self.mails["google"]]})
        if base.startswith(f"{oauth.GMAIL}/messages/") and req.method == "GET":
            m = next(x for x in self.mails["google"] if x["id"] == base.rsplit("/", 1)[1])
            if q.get("format") == ["metadata"]:
                hdrs = [{"name": "From", "value": m["from"]}, {"name": "Subject", "value": m["subject"]}]
                return httpx.Response(200, json={"id": m["id"], "internalDate": str(int(m["at"].timestamp() * 1000)),
                                                 "payload": {"headers": hdrs}})  # fmt: skip
            payload = {"mimeType": "multipart/alternative", "parts": [
                {"mimeType": "text/plain", "body": {"data": b64(m["text"])}},
                {"mimeType": "application/pdf", "filename": "secret.pdf", "body": {"data": b64("ATTACHMENT")}}]}  # fmt: skip
            return httpx.Response(200, json={"id": m["id"], "payload": payload})
        if base == f"{oauth.GRAPH}/messages" and req.method == "GET":
            out = []
            for m in self.mails["microsoft"]:
                name, _, addr = m["from"].rpartition(" <")
                out.append({"id": m["id"], "subject": m["subject"], "receivedDateTime": m["at"].isoformat(),
                            "from": {"emailAddress": {"name": name, "address": addr.rstrip(">")}}})  # fmt: skip
            return httpx.Response(200, json={"value": out})
        if base.startswith(f"{oauth.GRAPH}/messages/") and req.method == "GET":
            m = next(x for x in self.mails["microsoft"] if x["id"] == base.rsplit("/", 1)[1])
            return httpx.Response(200, json={"body": {"contentType": "text", "content": m["text"]}})
        if base == oauth.GCAL and req.method == "POST":
            return httpx.Response(200, json={"id": "gev1", "htmlLink": "https://calendar.google.com/event?eid=gev1"})
        if base == f"{oauth.GRAPH}/events" and req.method == "POST":
            return httpx.Response(201, json={"id": "mev1", "webLink": "https://outlook.live.com/calendar/item/mev1"})
        return httpx.Response(404, json={"error": "unexpected"})


FORBIDDEN = re.compile(r"/send|sendMail|/trash|/modify|/batchModify|/batchDelete|/labels|/move|/copy|/forward|"
                       r"/reply|/drafts|/import|/insert", re.I)  # fmt: skip


@pytest.fixture
def fake(monkeypatch):
    f = FakeProviders()
    monkeypatch.setattr(oauth, "HTTP_CLIENT", httpx.MockTransport(f.handler))
    s = get_settings()
    for k, v in (("int_google_client_id", "gid.apps.googleusercontent.com"), ("int_google_client_secret", "gsecret"),
                 ("int_microsoft_client_id", "ms-app-id"), ("int_microsoft_client_secret", "mssecret"),
                 ("site_url", SITE), ("api_public_url", "https://api.nm7.si")):  # fmt: skip
        monkeypatch.setattr(s, k, v)
    yield f
    for m, u, _, _ in f.calls:  # whatever a test did: never a call that sends, deletes or changes mail
        assert not FORBIDDEN.search(u), u
        assert m in ("GET", "POST"), (m, u)
        if u.startswith((oauth.GMAIL, f"{oauth.GRAPH}/messages")):
            assert m == "GET", (m, u)


async def person(client, outbox, db, testers=True, email=EMAIL):
    await signup(client, outbox, email=email)
    if testers:
        await save_site(db, {"integrations": {"address_on": False, "testers": [email]}})
    return (await db[USERS].find_one({"email": email}))["_id"]


def card(page, key):
    return next(c for c in page["cards"] if c["key"] == key)


async def start(client, provider="google", kind="mail"):
    r = await client.post(f"{API}/oauth/{provider}/{kind}/start", json={"consent": True})
    assert r.status_code == 200, r.text
    url = r.json()["url"]
    return url, parse_qs(urlparse(url).query)


async def back(client, provider, **q):
    return await client.get(f"/api/public/integrations/oauth/{provider}/callback", params=q)


async def connect(client, provider="google", kind="mail"):
    _, q = await start(client, provider, kind)
    r = await back(client, provider, code="the-code", state=q["state"][0])
    assert r.status_code == 303, r.text
    assert r.headers["location"] == f"{SITE}/me/integrations?connected={provider}-{kind}", r.headers["location"]
    return q


async def sync_now(client, provider="google"):
    r = await client.post(f"{API}/connections/{provider}/mail/sync")
    assert r.status_code == 200, r.text
    return r.json()


async def add_card(client, key="a1", company="Acme", role="Data Analyst", status="applied",
                   url="https://careers.acme.com/jobs/1"):  # fmt: skip
    r = await client.post("/api/me/applications", json={"id": key, "company": company, "role": role,
                                                         "status": status, "url": url})  # fmt: skip
    assert r.status_code == 201, r.text


async def dump(db) -> bytes:
    out = b""
    for coll in (INT_CONNECTIONS, INT_OAUTH, INT_MAIL, INT_EVENTS, INT_CALENDAR, USERS, AUDIT_LOG):
        async for d in db[coll].find({}):
            out += repr(d).encode()
    return out


# ---------- the off switches ----------


async def test_switch_off_shows_coming_soon_and_blocks(client, outbox, db, fake):
    await person(client, outbox, db, testers=False)
    page = (await client.get(API)).json()
    for key in ("google", "microsoft", "control"):
        assert card(page, key)["status"] == "soon"
    for p in ("google", "microsoft"):
        r = await client.post(f"{API}/oauth/{p}/mail/start", json={"consent": True})
        assert r.status_code == 404
    assert (await client.put(f"{API}/settings", json={"trackerSync": True})).status_code == 404
    assert fake.calls == []


async def test_each_provider_has_its_own_switch(client, outbox, db, fake):
    await person(client, outbox, db, testers=False)
    await save_site(db, {"integrations": {"address_on": False, "testers": [], "google_on": True}})
    page = (await client.get(API)).json()
    assert card(page, "google")["status"] == "off" and card(page, "microsoft")["status"] == "soon"
    assert card(page, "control")["status"] == "on"
    assert (await client.post(f"{API}/oauth/microsoft/mail/start", json={"consent": True})).status_code == 404


async def test_not_configured_stays_soon(client, outbox, db, fake, monkeypatch):
    await person(client, outbox, db)
    monkeypatch.setattr(get_settings(), "int_google_client_secret", "")
    page = (await client.get(API)).json()
    assert card(page, "google")["status"] == "soon" and card(page, "microsoft")["status"] == "off"


async def test_switch_turned_off_later_blocks_sync_and_calendar(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    await connect(client, "google", "mail")
    await connect(client, "google", "calendar")
    await save_site(db, {"integrations": {"address_on": False, "testers": []}})
    assert (await client.post(f"{API}/connections/google/mail/sync")).status_code == 404
    r = await client.post(f"{API}/interviews/m:x/calendar", json={"provider": "google"})
    assert r.status_code == 404
    await db[INT_CONNECTIONS].update_many({}, {"$set": {"last_sync_at": None}})
    assert await M.run(db) == 0
    page = (await client.get(API)).json()
    assert card(page, "google")["paused"] is True  # connected: it can still be disconnected
    r = await client.delete(f"{API}/connections/google/mail")
    assert r.status_code == 200
    assert not await db[INT_CONNECTIONS].find_one({"user_id": uid, "kind": "mail"})


# ---------- OAuth: state and PKCE ----------


async def test_start_needs_consent_and_uses_pkce_and_state(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    r = await client.post(f"{API}/oauth/google/mail/start", json={"consent": False})
    assert r.status_code == 400 and r.json()["error"]["code"] == "consent_needed"
    url, q = await start(client)
    assert url.startswith(oauth.GOOGLE_AUTH)
    assert q["scope"] == ["openid email https://www.googleapis.com/auth/gmail.readonly"]
    assert q["code_challenge_method"] == ["S256"] and len(q["code_challenge"][0]) == 43
    assert q["access_type"] == ["offline"] and q["redirect_uri"] == [
        "https://api.nm7.si/api/public/integrations/oauth/google/callback"
    ]
    state = q["state"][0]
    row = await db[INT_OAUTH].find_one({"user_id": uid})
    assert row["_id"] != state and state not in repr(row)  # kept only as a keyed hash
    assert row["verifier_enc"] and "verifier" not in row
    _, mq = await start(client, "microsoft", "calendar")
    assert mq["scope"] == ["openid email offline_access https://graph.microsoft.com/Calendars.ReadWrite"]


async def test_callback_checks_state_person_and_verifier(client, outbox, db, fake, make_client):
    uid = await person(client, outbox, db)
    _, q = await start(client)
    state = q["state"][0]
    r = await back(client, "google", code="c", state="made-up")
    assert r.headers["location"].endswith("error=bad_state")
    r = await back(client, "microsoft", code="c", state=state)  # another provider's callback: refused, used up
    assert r.headers["location"].endswith("error=bad_state")
    assert await db[INT_OAUTH].count_documents({}) == 0
    # someone else's link: a second person signed in on another browser opens the first person's callback
    _, q = await start(client)
    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    r = await back(other, "google", code="c", state=q["state"][0])
    assert r.headers["location"].endswith("error=wrong_person")
    assert not await db[INT_CONNECTIONS].find_one({})
    # an old one
    _, q = await start(client)
    await db[INT_OAUTH].update_many({}, {"$set": {"created_at": now() - timedelta(minutes=16)}})
    r = await back(client, "google", code="c", state=q["state"][0])
    assert r.headers["location"].endswith("error=expired_state")
    # the right one: the verifier sent to Google matches the challenge, and it works only once
    q = await connect(client)
    sent = next(
        f for m, u, f, _ in fake.calls if u == oauth.GOOGLE_TOKEN and f.get("grant_type") == "authorization_code"
    )
    assert oauth.challenge(sent["code_verifier"]) == q["code_challenge"][0]
    assert sent["client_secret"] == "gsecret" and sent["code"] == "the-code"
    r = await back(client, "google", code="the-code", state=q["state"][0])
    assert r.headers["location"].endswith("error=bad_state")
    assert await C.has(db, uid, "gmail_read")
    assert (await K.settings_of(db, uid))["tracker_sync"] is True


async def test_cancelled_or_unticked_permission_is_not_connected(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    _, q = await start(client)
    r = await back(client, "google", error="access_denied", state=q["state"][0])
    assert r.headers["location"].endswith("error=cancelled")
    fake.scope_override = "openid email"  # gmail.readonly unticked on Google's page
    _, q = await start(client)
    r = await back(client, "google", code="c", state=q["state"][0])
    assert r.headers["location"].endswith("error=permission")
    assert not await db[INT_CONNECTIONS].find_one({}) and not await C.has(db, uid, "gmail_read")
    assert oauth.GOOGLE_REVOKE in [u for _, u, _, _ in fake.calls]


# ---------- tokens encrypted at rest, refreshed ----------


async def test_tokens_encrypted_at_rest_and_refreshed(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    await connect(client)
    conn = await db[INT_CONNECTIONS].find_one({"user_id": uid})
    raw = await dump(db)
    assert b"google-access-1" not in raw and b"google-refresh-1" not in raw
    assert conn["access_enc"] and conn["refresh_enc"] and conn["account"] == "me@google.example"
    from app.core.security import decrypt

    assert decrypt(conn["refresh_enc"]) == "google-refresh-1"
    await db[INT_CONNECTIONS].update_one({"_id": conn["_id"]}, {"$set": {"expires_at": now() - timedelta(minutes=1)}})
    await sync_now(client)
    refresh = [f for m, u, f, _ in fake.calls if u == oauth.GOOGLE_TOKEN and f.get("grant_type") == "refresh_token"]
    assert refresh and refresh[0]["refresh_token"] == "google-refresh-1"
    conn = await db[INT_CONNECTIONS].find_one({"user_id": uid})
    assert decrypt(conn["access_enc"]).startswith("google-access-") and conn["expires_at"] > now()
    assert decrypt(conn["refresh_enc"]) == "google-refresh-1"  # Google keeps the same refresh token
    # access taken away at Google: the refresh fails and the card says reconnect
    fake.refresh_fails = True
    await db[INT_CONNECTIONS].update_one({"_id": conn["_id"]}, {"$set": {"expires_at": now() - timedelta(minutes=1)}})
    got = await sync_now(client)
    assert got["sync"]["error"] == "reconnect"
    assert (await db[INT_CONNECTIONS].find_one({"user_id": uid}))["status"] == "expired"


# ---------- only job senders are stored ----------


async def test_only_job_senders_are_stored(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    await add_card(client)  # applied to Acme (careers.acme.com)
    await connect(client)
    fake.mail("google", "m1", "Naukri <alerts@naukri.com>", "Your application was sent to Zeta Systems", "Applied.")
    fake.mail("google", "m2", "Acme HR <hr@acme.com>", "Next steps", "Please share your notice period.")
    fake.mail("google", "skip-mum", "Mum <mum@gmail.com>", "Dinner", "Come home early. My bank OTP is 1234.")
    fake.mail("google", "skip-shop", "Shop <deals@shop.example>", "Sale", "50% off")
    fake.mail("google", "skip-li", "LinkedIn <messages-noreply@linkedin.com>", "New message", "Hi, want to connect?")
    got = (await sync_now(client))["sync"]
    assert got["stored"] == 2 and got["skipped"] == 3
    rows = await db[INT_MAIL].find({"user_id": uid}).to_list(10)
    assert sorted(r["msg_id"] for r in rows) == ["m1", "m2"]
    raw = await dump(db)
    for secret in (b"skip-", b"mum@gmail.com", b"bank OTP is", b"deals@shop", b"want to connect", b"ATTACHMENT"):
        assert secret not in raw, secret
    full = [u for m, u, _, _ in fake.calls if "/messages/" in u]
    # skipped mails were only looked at by sender (metadata); only the kept ones were read in full
    bodies = [c for c in fake.calls if "/messages/" in c[1]]
    assert len(bodies) == 5 + 2 and full
    ev = await db[INT_EVENTS].find_one({"user_id": uid, "kind": "sync"})
    assert ev["data"]["skipped"] == 3 and "Dinner" not in repr(ev)
    await sync_now(client)  # nothing twice
    assert await db[INT_MAIL].count_documents({"user_id": uid}) == 2


def test_sender_rules():
    allow = {"domains": {"careers.acme.com"}, "slugs": {"acme", "orbit"}}
    assert M.job_sender("hr@acme.com", allow) == "company"
    assert M.job_sender("talent@mail.orbit.io", allow) == "company"
    assert M.job_sender("no-reply@us.greenhouse-mail.io", allow) == "job_site"
    assert M.job_sender("jobs-noreply@linkedin.com", allow) == "job_site"
    assert M.job_sender("notifications-noreply@linkedin.com", allow) == ""
    assert M.job_sender("acme@gmail.com", allow) == ""  # free mail never matches a company
    assert M.job_sender("x@apply.nm7.si", allow) == "" and M.job_sender("me@x.com", allow, "me@x.com") == ""
    assert M.job_sender("bob@random.example", allow) == ""


# ---------- never send, delete or change mail ----------


async def test_client_never_sends_or_deletes(client, outbox, db, fake):
    for kind, method, url in (
        ("mail", "POST", f"{oauth.GMAIL}/messages/send"),
        ("mail", "DELETE", f"{oauth.GMAIL}/messages/abc"),
        ("mail", "POST", f"{oauth.GMAIL}/messages/abc/trash"),
        ("mail", "POST", f"{oauth.GMAIL}/messages/abc/modify"),
        ("mail", "POST", f"{oauth.GMAIL}/drafts"),
        ("mail", "POST", f"{oauth.GRAPH}/sendMail"),
        ("mail", "PATCH", f"{oauth.GRAPH}/messages/abc"),
        ("mail", "DELETE", f"{oauth.GRAPH}/messages/abc"),
        ("mail", "POST", f"{oauth.GRAPH}/messages/abc/move"),
        ("mail", "POST", oauth.GCAL),  # a mail connection can't touch the calendar
        ("calendar", "GET", f"{oauth.GMAIL}/messages"),  # nor a calendar connection the mail
        ("calendar", "DELETE", f"{oauth.GRAPH}/events/abc"),
        ("auth", "GET", "https://evil.example/token"),
    ):
        assert not oauth.is_allowed(kind, method, url)
        with pytest.raises(oauth.Blocked):
            await oauth.call(kind, method, url)
    assert fake.calls == []  # refused before anything was sent
    assert oauth.is_allowed("mail", "GET", f"{oauth.GMAIL}/messages/abc?format=full")


# ---------- calendar: only after the tap ----------


INVITE = "We would like to invite you to an interview on 3 December 2026 at 11:00 AM. Regards, Acme HR"


async def test_calendar_event_only_after_tap(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    await add_card(client)
    await connect(client, "google", "mail")
    await connect(client, "google", "calendar")
    fake.mail("google", "m1", "Acme HR <hr@acme.com>", "Interview invitation for Data Analyst", INVITE)
    await sync_now(client)
    assert not [u for m, u, _, _ in fake.calls if u == oauth.GCAL]  # nothing added without the tap
    rows = (await client.get(f"{API}/interviews")).json()["interviews"]
    assert len(rows) == 1 and rows[0]["company"] == "Acme" and rows[0]["added"] == {}
    assert rows[0]["when"] == int(Cal.parse_when("", INVITE).timestamp() * 1000)
    r = await client.post(f"{API}/interviews/{rows[0]['id']}/calendar", json={"provider": "google"})
    assert r.status_code == 200 and r.json()["added"] is True, r.text
    posted = [json.loads(c) for m, u, _, c in fake.calls if u == oauth.GCAL]
    assert len(posted) == 1
    ev = posted[0]
    assert ev["summary"] == "Interview: Acme" and ev["start"]["dateTime"].startswith("2026-12-03T11:00:00")
    assert ev["reminders"]["overrides"] and f"{SITE}/me/practice" in ev["description"]
    r = await client.post(f"{API}/interviews/{rows[0]['id']}/calendar", json={"provider": "google"})
    assert r.json()["already"] is True and len([1 for m, u, _, _ in fake.calls if u == oauth.GCAL]) == 1
    assert await db[INT_CALENDAR].count_documents({"user_id": uid, "by": "tap"}) == 1
    # Outlook isn't connected: refused
    r = await client.post(f"{API}/interviews/{rows[0]['id']}/calendar", json={"provider": "microsoft"})
    assert r.status_code == 400


async def test_calendar_needs_a_time_and_auto_add_is_opt_in(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    await add_card(client)
    await connect(client, "google", "mail")
    await connect(client, "google", "calendar")
    fake.mail("google", "m1", "Acme HR <hr@acme.com>", "Interview invitation", "Can we schedule an interview call?")
    await sync_now(client)
    rows = (await client.get(f"{API}/interviews")).json()["interviews"]
    assert rows[0]["when"] is None
    r = await client.post(f"{API}/interviews/{rows[0]['id']}/calendar", json={"provider": "google"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "no_time"
    start_ms = int((now() + timedelta(days=2)).timestamp() * 1000)
    r = await client.post(f"{API}/interviews/{rows[0]['id']}/calendar", json={"provider": "google", "start": start_ms})
    assert r.json()["added"] is True
    # the person's own setting: interviews with a clear time are added as they arrive
    assert (await client.put(f"{API}/settings", json={"calendarAuto": True})).status_code == 200
    fake.mail("google", "m2", "Acme HR <hr@acme.com>", "Interview round 2", INVITE.replace("3 December", "4 December"))
    await sync_now(client)
    assert await db[INT_CALENDAR].count_documents({"user_id": uid, "by": "auto"}) == 1


async def test_outlook_mail_and_calendar(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    await add_card(client)
    await connect(client, "microsoft", "mail")
    await connect(client, "microsoft", "calendar")
    fake.mail("microsoft", "AAMk1", "Acme HR <hr@acme.com>", "Interview invitation", INVITE)
    fake.mail("microsoft", "AAMk2", "Friend <f@outlook.com>", "Hi", "Party?")
    got = (await sync_now(client, "microsoft"))["sync"]
    assert got["stored"] == 1 and got["skipped"] == 1
    rows = (await client.get(f"{API}/interviews")).json()["interviews"]
    r = await client.post(f"{API}/interviews/{rows[0]['id']}/calendar", json={"provider": "microsoft"})
    assert r.json()["added"] is True
    ev = next(json.loads(c) for m, u, _, c in fake.calls if u == f"{oauth.GRAPH}/events")
    assert ev["start"] == {"dateTime": "2026-12-03T11:00:00", "timeZone": "India Standard Time"}
    assert ev["isReminderOn"] is True
    tok = next(f for m, u, f, _ in fake.calls if u.endswith("/oauth2/v2.0/token"))
    assert tok["scope"].endswith("Mail.Read") and tok["code_verifier"]
    # Microsoft rotates refresh tokens: the new one is kept (encrypted)
    from app.core.security import decrypt

    conn = await db[INT_CONNECTIONS].find_one({"user_id": uid, "provider": "microsoft", "kind": "mail"})
    await db[INT_CONNECTIONS].update_one({"_id": conn["_id"]}, {"$set": {"expires_at": now() - timedelta(minutes=5)}})
    await sync_now(client, "microsoft")
    conn2 = await db[INT_CONNECTIONS].find_one({"_id": conn["_id"]})
    assert decrypt(conn2["refresh_enc"]) != decrypt(conn["refresh_enc"])


# ---------- application sync ----------


async def test_sync_moves_and_creates_cards_but_never_rejects(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    await add_card(client)
    await connect(client)
    fake.mail("google", "m1", "Acme HR <hr@acme.com>", "Interview invitation for Data Analyst", INVITE, hours_ago=5)
    fake.mail("google", "m2", "Orbit Labs Recruiting <no-reply@us.greenhouse-mail.io>",
              "Thank you for applying to Orbit Labs", "We have received your application for Backend Intern.", 4)  # fmt: skip
    fake.mail("google", "m3", "Acme HR <hr@acme.com>", "Thanks for applying", "We have received your application.", 3)
    await sync_now(client)
    acme = await db[APPLICATIONS].find_one({"user_id": uid, "key": "a1"})
    assert acme["status"] == "interview"  # moved forward ...
    assert (
        acme["timeline"][-1]["via"] == "mail" and len([s for s in acme["timeline"] if s["status"] == "interview"]) == 1
    )
    orbit = await db[APPLICATIONS].find_one({"user_id": uid, "company": "Orbit Labs"})
    assert orbit and orbit["status"] == "applied" and orbit["origin"] == "mail"  # ... a new card from "received"
    # ... and never back: the "received" mail after the interview left it alone
    r = await client.get("/api/me/state")
    assert {a["company"] for a in r.json()["apps"]} == {"Acme", "Orbit Labs"}
    # a rejection: never marks the card, it asks the person
    fake.mail("google", "m4", "Acme HR <hr@acme.com>", "Your application",
              "Unfortunately we will not be moving forward with your application.", 1)  # fmt: skip
    page = await sync_now(client)
    assert (await db[APPLICATIONS].find_one({"key": "a1", "user_id": uid}))["status"] == "interview"
    sug = card(page, "control")["suggestions"]
    assert [s["key"] for s in sug] == ["a1"]
    r = await client.post(f"{API}/tracker/a1/not-selected")  # the person's own tap
    assert r.status_code == 200
    a1 = await db[APPLICATIONS].find_one({"key": "a1", "user_id": uid})
    assert a1["status"] == "rejected" and "suggest" not in a1["mail_sync"]
    assert card(r.json(), "control")["suggestions"] == []


async def test_sync_off_by_setting_and_assessment_and_company_cards(client, outbox, db, fake):
    await person(client, outbox, db)
    await add_card(client)
    await add_card(client, key="n1", company="Nimbus", url="https://nimbus.example/jobs")
    await db[APPLICATIONS].update_one({"key": "n1"}, {"$set": {"channel": "nm7", "job_id": "j1"}})
    await connect(client)
    await client.put(f"{API}/settings", json={"trackerSync": False})
    fake.mail(
        "google", "m1", "Acme HR <hr@acme.com>", "Online test", "Please complete the online test on HackerRank.", 3
    )
    await sync_now(client)
    assert (await db[APPLICATIONS].find_one({"key": "a1"}))["status"] == "applied"  # setting off: nothing moves
    await client.put(f"{API}/settings", json={"trackerSync": True})
    fake.mail("google", "m2", "Acme HR <hr@acme.com>", "Assessment", "Please complete the online test today.", 2)
    fake.mail("google", "m3", "Nimbus <hr@nimbus.example>", "Interview", INVITE, 1)
    await sync_now(client)
    a1 = await db[APPLICATIONS].find_one({"key": "a1"})
    assert a1["status"] == "shortlisted" and a1["timeline"][-1]["note"] == "Assessment"
    assert (await db[APPLICATIONS].find_one({"key": "n1"}))["status"] == "applied"  # the company moves it on Nm7


async def test_address_mail_moves_cards_too(client, outbox, db, fake):
    from app.integrations import appsync

    uid = await person(client, outbox, db)
    await add_card(client)
    reply = {"_id": "r1", "user_id": uid, "from": "hr@acme.com", "from_name": "Acme HR", "subject": "Interview",
             "text": INVITE, "label": "interview", "received_at": now()}  # fmt: skip
    from app.core.db import AUTO_REPLIES

    await db[AUTO_REPLIES].insert_one({**reply, "source": "address"})
    assert (await appsync.from_address_mail(db, uid, reply))["action"] == "off"  # the setting is off
    await K.set_settings(db, uid, tracker_sync=True)
    got = await appsync.from_address_mail(db, uid, reply)
    assert got["changed"] and (await db[APPLICATIONS].find_one({"key": "a1"}))["status"] == "interview"


# ---------- disconnect, delete all, activity, retention, erase ----------


async def test_disconnect_revokes_and_deletes(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    await add_card(client)
    await connect(client)
    fake.mail("google", "m1", "Acme HR <hr@acme.com>", "Next steps", "Please share your notice period.")
    await sync_now(client)
    assert await db[INT_MAIL].count_documents({"user_id": uid}) == 1
    r = await client.delete(f"{API}/connections/google/mail")
    assert r.status_code == 200 and r.json()["revoked"] is True
    revoked = [f["token"] for m, u, f, _ in fake.calls if u == oauth.GOOGLE_REVOKE]
    assert revoked == ["google-refresh-1"]
    assert not await db[INT_CONNECTIONS].find_one({"user_id": uid})
    assert await db[INT_MAIL].count_documents({"user_id": uid}) == 0
    assert not await C.has(db, uid, "gmail_read")
    assert await db[INT_EVENTS].find_one({"user_id": uid, "kind": "disconnected"})
    assert await db[AUDIT_LOG].find_one({"action": "integrations.disconnected"})
    assert card(r.json(), "google")["status"] == "off"


async def test_microsoft_disconnect_deletes_tokens(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    await connect(client, "microsoft", "mail")
    page = (await client.get(API)).json()
    assert card(page, "microsoft")["removeAccessLink"].startswith("https://")
    r = await client.delete(f"{API}/connections/microsoft/mail")
    assert r.json()["revoked"] is False  # Microsoft has no revoke endpoint: deleted here, the page links to removal
    assert not await db[INT_CONNECTIONS].find_one({"user_id": uid})


async def test_delete_all_erases_everything(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    await add_card(client)
    await connect(client, "google", "mail")
    await connect(client, "google", "calendar")
    await connect(client, "microsoft", "mail")
    fake.mail("google", "m1", "Acme HR <hr@acme.com>", "Interview invitation", INVITE, 2)
    fake.mail("google", "m2", "Acme HR <hr@acme.com>", "Sorry", "Unfortunately we regret to inform you.", 1)
    await sync_now(client)
    rows = (await client.get(f"{API}/interviews")).json()["interviews"]
    await client.post(f"{API}/interviews/{rows[0]['id']}/calendar", json={"provider": "google"})
    r = await client.post(f"{API}/delete-all", json={"confirm": "yes"})
    assert r.status_code == 400
    r = await client.post(f"{API}/delete-all", json={"confirm": "DELETE"})
    assert r.status_code == 200, r.text
    for coll in (INT_CONNECTIONS, INT_MAIL, INT_EVENTS, INT_CALENDAR, INT_OAUTH):
        assert await db[coll].count_documents({"user_id": uid}) == 0, coll
    assert len([1 for m, u, _, _ in fake.calls if u == oauth.GOOGLE_REVOKE]) == 2
    for p in K.PURPOSE.values():
        assert not await C.has(db, uid, p)
    assert "integrations" not in await db[USERS].find_one({"_id": uid})
    a1 = await db[APPLICATIONS].find_one({"key": "a1", "user_id": uid})
    assert a1 and "mail_sync" not in a1  # the card is the person's tracker; the mail notes are gone
    assert await db[AUDIT_LOG].find_one({"action": "integrations.delete_all"})


async def test_activity_download(client, outbox, db, fake):
    await person(client, outbox, db)
    await add_card(client)
    await connect(client)
    fake.mail("google", "m1", "Acme HR <hr@acme.com>", "Very private subject", "Please share your notice period.")
    await sync_now(client)
    r = await client.get(f"{API}/activity?format=json")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    kinds = [e["event"] for e in r.json()["events"]]
    assert "connected" in kinds and "sync" in kinds
    r = await client.get(f"{API}/activity?format=csv")
    assert r.headers["content-type"].startswith("text/csv") and r.text.startswith("at,event,provider,what,details")
    assert "Very private subject" not in r.text and "notice period" not in r.text


async def test_retention_and_account_erase(client, outbox, db, fake):
    uid = await person(client, outbox, db)
    await add_card(client)
    await connect(client)
    fake.mail("google", "m1", "Acme HR <hr@acme.com>", "Next steps", "Please share your notice period.")
    await sync_now(client)
    assert R.TYPES["gmail_mail"].days == 180 and C.PURPOSES["gmail_read"].data_type == "gmail_mail"
    assert "180 days" in card((await client.get(API)).json(), "google")["consents"]["mail"]["text"]
    await db[INT_MAIL].update_many({}, {"$set": {"received_at": now() - timedelta(days=181)}})
    assert await R.clean_type(db, R.TYPES["gmail_mail"], 180, now()) == 1
    fake.mail("google", "m2", "Acme HR <hr@acme.com>", "Again", "Please share your notice period.")
    await db[INT_CONNECTIONS].update_many({}, {"$unset": {"cursor_at": ""}})
    await sync_now(client)
    from app.me.erase import erase_user_data

    await erase_user_data(db, uid)
    for coll in (INT_CONNECTIONS, INT_MAIL, INT_EVENTS, INT_CALENDAR, INT_OAUTH):
        assert await db[coll].count_documents({"user_id": uid}) == 0, coll
    assert await db[TRUST_CONSENTS].count_documents({"user_id": uid}) == 0
    assert oauth.GOOGLE_REVOKE in [u for _, u, _, _ in fake.calls]  # tokens revoked when the account goes


async def test_admin_switches_saved_and_audited(db, admin_client):
    owner = await admin_client("owner")
    body = {"integrations": {"addressOn": False, "testers": [], "googleOn": True, "microsoftOn": False}}
    r = await owner.put("/api/admin/settings", json=body)
    assert r.status_code == 200 and r.json()["integrations"]["googleOn"] is True
    assert r.json()["integrations"]["microsoftOn"] is False
    log = await db[AUDIT_LOG].find_one({"action": "settings.changed", "data.integrations": {"$exists": True}})
    assert log and log["data"]["integrations"]["to"]["google_on"] is True
