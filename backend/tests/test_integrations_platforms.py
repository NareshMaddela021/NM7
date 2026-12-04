"""Integrations, step C: the "Job platforms" card (Naukri, Foundit, Hirist, IIMjobs, Instahyre), the safe way.

Behind Admin's switch (OFF: "Coming soon" except the Integrations testers); its own consent; the ticked platforms
kept on the account (no password, no sign-in); an apply kit from a pasted job (the text, the link only kept as a
reference: no HTTP request to the platform, ever) made by the same tailoring as Jobs ready and counted in the same
kits-per-day limit; one tap "I applied" adds a tracker card; a platform's "application submitted" mail to the Nm7
application address (straight, or forwarded by the person) makes or updates the card; spoofed and look-alike senders
and forwards from anyone else are ignored; taking the consent back deletes the ticks and kits; erased with the account.
"""

# ruff: noqa: E501
import httpx
import pytest

from app.autoapply import jobkit, tailoring
from app.core.config import get_settings
from app.core.db import APPLICATIONS, AUDIT_LOG, AUTO_COPIES, AUTO_ITEMS, AUTO_REPLIES, PLATFORM_KITS, USERS
from app.core.time import ist_day, now
from app.integrations import platform_mail as PM
from app.integrations import platforms as P
from app.me.router import app_out
from app.site import save_site
from app.trust import consent as C
from app.trust import retention as R
from tests.conftest import signup
from tests.jobs_helpers import add_resume, strong_resume
from tests.test_auto_apply_a3 import email_on, hook  # noqa: F401
from tests.test_auto_apply_v2 import fake_ai, good_answer
from tests.test_integrations_address import API as INT
from tests.test_integrations_address import mail, turned_on

EMAIL = "sai@example.com"
API = "/api/me/integrations/platforms"
TESTERS = {"integrations": {"address_on": False, "testers": [EMAIL]}}
DESC = (
    "We are hiring a Junior Data Analyst in Hyderabad. You will build Power BI dashboards, write SQL queries on "
    "sales data and clean weekly files in Python. Must have: SQL, Power BI. Nice to have: Python, Statistics."
)
NAUKRI_LINK = "https://www.naukri.com/job-listings-junior-data-analyst-orbit-labs-hyderabad-0-to-2-years-301120"


def card(page):
    return next(c for c in page["cards"] if c["key"] == "platforms")


async def seeker(client, outbox, db, testers=True, resume=True):
    await signup(client, outbox, email=EMAIL, name="Sai Varsha")
    if testers:
        await save_site(db, TESTERS)
    if resume:
        await add_resume(client, data=strong_resume())
    return (await db[USERS].find_one({"email": EMAIL}))["_id"]


async def on(client, keys=("naukri", "foundit", "hirist", "iimjobs", "instahyre")):
    r = await client.put(API, json={"platforms": list(keys), "consent": True})
    assert r.status_code == 200, r.text
    return card(r.json())


def kit_body(**over):
    return {"link": NAUKRI_LINK, "title": "Junior Data Analyst", "company": "Orbit Labs", "description": DESC, **over}


@pytest.fixture
def no_http(monkeypatch):
    """Every HTTP request other than the test's own calls to the API is recorded (there must be none)."""
    calls = []
    real = httpx.AsyncClient.send

    async def spy(self, request, *a, **k):
        if request.url.host != "test":
            calls.append(str(request.url))
            raise AssertionError(f"an HTTP request was made: {request.url}")
        return await real(self, request, *a, **k)

    monkeypatch.setattr(httpx.AsyncClient, "send", spy)
    return calls


# ---------- the switch, the consent, the ticked platforms ----------


async def test_switch_off_coming_soon_then_tester_saves_platforms(client, outbox, db):
    uid = await seeker(client, outbox, db, testers=False)
    assert card((await client.get(INT)).json())["status"] == "soon"
    assert (await client.put(API, json={"platforms": ["naukri"], "consent": True})).status_code == 404
    await save_site(db, TESTERS)
    c = card((await client.get(INT)).json())
    assert c["status"] == "off" and c["chosen"] == [] and "90 days" in c["consent"]["text"]
    assert [p["key"] for p in c["platforms"]] == ["naukri", "foundit", "hirist", "iimjobs", "instahyre"]
    assert "does nothing" in c["helperNote"]
    r = await client.put(API, json={"platforms": ["naukri"], "consent": False})
    assert r.status_code == 400 and r.json()["error"]["code"] == "consent_needed"
    assert not await C.has(db, uid, P.PURPOSE)
    c = await on(client, ["instahyre", "linkedin", "naukri", "naukri"])  # unknown keys and repeats dropped
    assert c["status"] == "on" and c["chosen"] == ["naukri", "instahyre"] and c["kitsLeft"] == 10
    u = await db[USERS].find_one({"_id": uid})
    assert u["job_platforms"]["keys"] == ["naukri", "instahyre"]
    assert not any("password" in k for k in u["job_platforms"])  # only the ticks: never a password or a sign-in
    assert await C.has(db, uid, P.PURPOSE)
    assert await db[AUDIT_LOG].count_documents({"action": "integrations.platforms_saved"}) == 1
    # changed later (the consent stands: no tick needed again)
    assert card((await client.put(API, json={"platforms": ["foundit"]})).json())["chosen"] == ["foundit"]
    # everyone once Admin turns it on
    await save_site(db, {"integrations": {"address_on": False, "testers": [], "platforms_on": True}})
    assert card((await client.get(INT)).json())["status"] == "on"


async def test_admin_turns_the_platforms_switch_on_audited(db, admin_client):
    owner = await admin_client("owner")
    s = (await owner.get("/api/admin/settings")).json()
    assert s["integrations"]["platformsOn"] is False
    body = {"integrations": {"addressOn": False, "testers": [], "platformsOn": True}}
    r = await owner.put("/api/admin/settings", json=body)
    assert r.status_code == 200 and r.json()["integrations"]["platformsOn"] is True
    assert await db[AUDIT_LOG].count_documents({"action": "settings.changed", "data.integrations": {"$exists": True}})


# ---------- the apply kit from a pasted job ----------


async def test_kit_from_pasted_text_makes_no_request_to_the_platform(client, outbox, db, monkeypatch, no_http):
    uid = await seeker(client, outbox, db)
    await on(client)
    calls: list = []
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test")
    monkeypatch.setattr(tailoring, "call_model", fake_ai(good_answer, calls))  # the AI, without the network
    d = (await client.post(f"{API}/kit", json=kit_body(description=DESC + " Share your PAN ABCPE1234F."))).json()
    assert d["left"] == 9 and d["limit"] == 10 and d["aiNote"] == ""
    k = d["kit"]
    assert k["platform"] == "naukri" and k["platformName"] == "Naukri" and k["link"] == NAUKRI_LINK
    assert k["version"]["coverNote"] and k["version"]["resume"] and k["version"]["source"] in ("ai", "rules")
    assert calls == ["Junior Data Analyst"]  # the same tailoring as Jobs ready, with the pasted title
    assert no_http == []  # nothing fetched: not the link, not the platform
    row = await db[PLATFORM_KITS].find_one({"_id": k["id"]})
    assert row["kit_day"] == ist_day() and row["link"] == NAUKRI_LINK and "ABCPE1234F" not in row["description"]
    copy = await db[AUTO_COPIES].find_one({"_id": row["copy_id"]})
    assert copy["job_id"] == "plat:" + k["id"] and copy["user_id"] == uid
    assert not await db[AUTO_ITEMS].find_one({"user_id": uid})  # not an Auto Apply job: nothing goes anywhere
    got = (await client.get(f"{API}/kit/{k['id']}")).json()
    assert got["version"]["coverNote"] == k["version"]["coverNote"]
    pdf = await client.get(f"{API}/kit/{k['id']}/resume.pdf")
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf"
    assert await db[AUDIT_LOG].count_documents({"action": "integrations.platform_kit"}) == 1
    c = card((await client.get(INT)).json())
    assert [x["id"] for x in c["kits"]] == [k["id"]] and c["kitsLeft"] == 9


async def test_kit_from_text_only_and_bad_links(client, outbox, db, no_http):
    await seeker(client, outbox, db)
    await on(client)
    r = await client.post(f"{API}/kit", json=kit_body(link="", platform=""))
    assert r.status_code == 400 and r.json()["error"]["code"] == "platform_needed"
    d = (await client.post(f"{API}/kit", json=kit_body(link="", platform="iimjobs"))).json()
    assert d["kit"]["platform"] == "iimjobs" and d["kit"]["link"] == ""  # text only: fine
    for bad in ("https://www.naukri.com.evil.example/job/1", "https://jobs.example.com/naukri.com", "javascript:alert(1)",
                "https://user:pw@www.naukri.com/job/1"):  # fmt: skip
        r = await client.post(f"{API}/kit", json=kit_body(link=bad))
        assert r.status_code == 400 and r.json()["error"]["code"] in ("not_a_platform", "bad_link"), bad
    d = (
        await client.post(f"{API}/kit", json=kit_body(link="www.foundit.in/job/data-analyst-1", platform="naukri"))
    ).json()
    assert d["kit"]["platform"] == "foundit" and d["kit"]["link"] == "https://www.foundit.in/job/data-analyst-1"
    r = await client.post(f"{API}/kit", json=kit_body(description="too short"))
    assert r.status_code == 422
    assert no_http == []


async def test_kit_needs_the_card_on_and_a_resume(client, outbox, db):
    await seeker(client, outbox, db, resume=False)
    r = await client.post(f"{API}/kit", json=kit_body())
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_on"
    await on(client)
    r = await client.post(f"{API}/kit", json=kit_body())
    assert r.status_code == 409 and r.json()["error"]["code"] == "no_resume"
    assert await db[PLATFORM_KITS].count_documents({}) == 0


async def test_kits_count_toward_the_same_kits_per_day_limit(client, outbox, db):
    uid = await seeker(client, outbox, db)
    await on(client)
    day = ist_day()
    # 8 "Make an apply kit" kits today (Jobs ready items)
    await db[AUTO_ITEMS].insert_many([{"_id": f"i{n}", "user_id": uid, "job_id": f"j{n}", "kit_day": day,
                                       "state": "ready"} for n in range(8)])  # fmt: skip
    assert (await client.post(f"{API}/kit", json=kit_body())).json()["left"] == 1
    assert (await client.post(f"{API}/kit", json=kit_body(title="Data Analyst"))).json()["left"] == 0
    r = await client.post(f"{API}/kit", json=kit_body(title="SQL Analyst"))
    assert (
        r.status_code == 429 and r.json()["error"]["code"] == "kit_limit" and "tomorrow" in r.json()["error"]["message"]
    )
    assert await db[PLATFORM_KITS].count_documents({"user_id": uid}) == 2
    assert await jobkit.kits_today(db, uid) == 10  # "Make an apply kit" sees the platform kits too


# ---------- the tracker ----------


async def test_one_tap_i_applied_adds_a_tracker_card(client, outbox, db):
    uid = await seeker(client, outbox, db)
    await on(client)
    k = (await client.post(f"{API}/kit", json=kit_body())).json()["kit"]
    d = (await client.post(f"{API}/applied", json={"kitId": k["id"]})).json()
    assert d["made"] is True
    a = d["application"]
    assert (a["company"], a["role"], a["platform"], a["link"], a["status"]) == (
        "Orbit Labs", "Junior Data Analyst", "naukri", NAUKRI_LINK, "applied")  # fmt: skip
    row = await db[APPLICATIONS].find_one({"user_id": uid, "key": a["id"]})
    assert row["channel"] == "platform" and row["platform_from"] == "tap" and row["timeline"][0]["status"] == "applied"
    out = app_out(row)  # in My applications, like any card
    assert out.platform == "naukri" and out.channel == "platform" and out.url == NAUKRI_LINK
    assert (await db[PLATFORM_KITS].find_one({"_id": k["id"]}))["application_key"] == a["id"]
    # tapped again: the same card
    assert (await client.post(f"{API}/applied", json={"kitId": k["id"]})).json()["made"] is False
    # typed in, without a kit
    d = (
        await client.post(f"{API}/applied", json={"platform": "hirist", "company": "Kappa Tech", "role": "Java Dev"})
    ).json()
    assert d["made"] and d["application"]["platform"] == "hirist"
    r = await client.post(f"{API}/applied", json={"platform": "monster", "company": "X"})
    assert r.status_code == 400
    assert await db[APPLICATIONS].count_documents({"user_id": uid, "channel": "platform"}) == 2
    assert [x["company"] for x in card((await client.get(INT)).json())["applications"]] == ["Kappa Tech", "Orbit Labs"]


# ---------- "your application was submitted" mails ----------

FWD = "---------- Forwarded message ---------\nFrom: {frm}\nDate: Mon, 30 Nov 2026 at 10:02\nSubject: {subj}\nTo: <sai@example.com>\n\n{body}"

# sample mails, written for these tests (one per platform, in different shapes)
SAMPLES = {
    "naukri": ("Naukri <info@naukri.com>", "Your application was sent to Orbit Labs",
               "Dear Sai,\nYou have successfully applied for Data Analyst at Orbit Labs.\nView job: "
               "https://www.naukri.com/job-listings-data-analyst-orbit-labs-hyderabad-2-to-4-years-123456\nTeam Naukri",
               ("Orbit Labs", "Data Analyst")),
    "foundit": ("foundit <noreply@foundit.in>", "Application submitted: Backend Developer - Zeta Systems",
                "Hi Sai,\nYour application has been submitted.\nJob Title: Backend Developer\nCompany: Zeta Systems\n"
                "https://www.foundit.in/job/backend-developer-zeta-systems-bengaluru-123",
                ("Zeta Systems", "Backend Developer")),
    "hirist": ("Hirist <jobs@hirist.tech>", "Thanks for applying",
               "Hi Sai,\nThank you for applying for the position of Senior Java Developer at Kappa Tech.\n"
               "https://www.hirist.tech/j/senior-java-developer-kappa-tech-777.html",
               ("Kappa Tech", "Senior Java Developer")),
    "iimjobs": ("iimjobs <noreply@mailer.iimjobs.com>", "Applied: Product Manager at Lumen Retail",
                "Your application was sent to the recruiter.\nhttps://www.iimjobs.com/j/product-manager-lumen-retail-1234.html",
                ("Lumen Retail", "Product Manager")),
    "instahyre": ("Instahyre <hello@instahyre.com>", "Application sent",
                  "Hi Sai, your application to Nimbus AI for the role of ML Engineer has been sent. Good luck!\n"
                  "https://www.instahyre.com/job-98765-ml-engineer-at-nimbus-ai-bangalore/",
                  ("Nimbus AI", "ML Engineer")),
}  # fmt: skip


def _addr(frm):
    from email.utils import parseaddr

    return parseaddr(frm)[1]


@pytest.mark.parametrize("key", list(SAMPLES))
def test_parser_reads_each_platforms_mail_straight_and_forwarded(key):
    frm, subj, body, (company, role) = SAMPLES[key]
    got = PM.parse(_addr(frm), subj, body, EMAIL, {})
    assert got and got["platform"] == key and (got["company"], got["role"]) == (company, role)
    assert got["forwarded"] is False and PM.platform_of_link(got["link"]) == key
    fwd = PM.parse(EMAIL, f"Fwd: {subj}", "FYI\n\n" + FWD.format(frm=frm, subj=subj, body=body), EMAIL, {})
    assert fwd and fwd["platform"] == key and (fwd["company"], fwd["role"]) == (company, role) and fwd["forwarded"]
    # Apple Mail's and Outlook's forward markers
    for mark in ("Begin forwarded message:", "-----Original Message-----"):
        text = f"{mark}\n\nFrom: {frm}\nSubject: {subj}\n\n{body}"
        assert PM.parse(EMAIL, "Fw: x", text, EMAIL, {})["platform"] == key


def test_parser_ignores_spoofed_lookalike_and_other_mails():
    body = "You have successfully applied for Data Analyst at Orbit Labs."
    subj = "Your application was sent"
    for sender in ("info@naukri.com.evil.example", "info@naukri-jobs.in", "info@fakenaukri.com", "naukri.com@gmail.com",
                   "info@foundit.in.example.net", "", "no-at-sign"):  # fmt: skip
        assert PM.parse(sender, subj, body, EMAIL, {}) is None, sender
    # a real platform address, but the sender's checks fail
    for h in ({"authentication-results": "mx.example; dkim=fail; spf=pass"}, {"x-ses-dmarc-verdict": "FAIL"},
              {"authentication-results": "mx; spf=softfail"}):  # fmt: skip
        assert PM.parse("info@naukri.com", subj, body, EMAIL, h) is None
    # forwarded by someone else, or a look-alike inside the person's own forward
    fwd = FWD.format(frm="Naukri <info@naukri.com>", subj=subj, body=body)
    assert PM.parse("someone@example.net", "Fwd: x", fwd, EMAIL, {}) is None
    assert PM.parse(EMAIL, "Fwd: x", FWD.format(frm="Naukri <info@naukri.co.in.example>", subj=subj, body=body),
                    EMAIL, {}) is None  # fmt: skip
    assert PM.parse(EMAIL, "Fwd: x", body, EMAIL, {}) is None  # no forwarded block: just the person's own mail
    # not an "application submitted" mail
    assert (
        PM.parse("info@naukri.com", "Jobs for you", "10 new jobs matching your profile. Apply now.", EMAIL, {}) is None
    )
    assert PM.parse("info@naukri.com", "Your OTP", "Your one-time password is 123456.", EMAIL, {}) is None
    assert PM.parse("info@naukri.com", "Application received", "Thanks, we got it.", EMAIL, {}) is None  # no company


async def address_and_platforms(client, outbox, db, keys=("naukri", "foundit", "hirist", "iimjobs", "instahyre")):
    uid, addr = await turned_on(client, outbox, db)
    await add_resume(client, data=strong_resume())
    await on(client, keys)
    return uid, addr


async def test_forwarded_and_direct_mails_make_or_update_the_card(client, outbox, db, email_on):  # noqa: F811
    uid, addr = await address_and_platforms(client, outbox, db)
    frm, subj, body, _ = SAMPLES["naukri"]
    # the person forwards Naukri's mail from their own email
    r = (await hook(client, mail(addr, **{"from": f"Sai <{EMAIL}>", "subject": f"Fwd: {subj}",
                                          "text": FWD.format(frm=frm, subj=subj, body=body)}))).json()  # fmt: skip
    assert r["stored"] and r["platform"]["platform"] == "naukri" and r["platform"]["made"] is True
    assert r["platform"]["forwarded"] is True and r["forwarded"] is False  # not sent back to the person
    rows = await db[APPLICATIONS].find({"user_id": uid, "channel": "platform"}).to_list(None)
    assert len(rows) == 1 and rows[0]["company"] == "Orbit Labs" and rows[0]["role"] == "Data Analyst"
    assert rows[0]["platform_from"] == "mail" and rows[0]["url"].startswith("https://www.naukri.com/job-listings")
    reply = await db[AUTO_REPLIES].find_one({"_id": r["reply"]})
    assert reply["platform"] == "naukri" and reply["application_key"] == rows[0]["key"]
    assert reply["label"] == "conversation" and reply["label_by"] == "rules"  # the existing labels, no AI
    # the same mail straight from Naukri (the person gave the platform their Nm7 address): the card is updated
    r = (await hook(client, mail(addr, **{"from": frm, "subject": subj, "text": body}))).json()
    assert r["platform"]["made"] is False and r["platform"]["key"] == rows[0]["key"]
    assert await db[APPLICATIONS].count_documents({"user_id": uid, "channel": "platform"}) == 1
    # each other platform, straight
    for key in ("foundit", "hirist", "iimjobs", "instahyre"):
        f, s, b, (company, _) = SAMPLES[key]
        r = (await hook(client, mail(addr, **{"from": f, "subject": s, "text": b}))).json()
        assert r["platform"]["platform"] == key and r["platform"]["made"], key
        assert await db[APPLICATIONS].find_one({"user_id": uid, "platform": key, "company": company})
    # an earlier "saved" card for the job becomes Applied
    await db[APPLICATIONS].update_one({"user_id": uid, "platform": "hirist"}, {"$set": {"status": "saved"}})
    f, s, b, _ = SAMPLES["hirist"]
    await hook(client, mail(addr, **{"from": f, "subject": s, "text": b}))
    assert (await db[APPLICATIONS].find_one({"user_id": uid, "platform": "hirist"}))["status"] == "applied"


async def test_spoofed_or_unticked_mails_make_no_card(client, outbox, db, email_on):  # noqa: F811
    uid, addr = await address_and_platforms(client, outbox, db, keys=("naukri",))
    frm, subj, body, _ = SAMPLES["naukri"]
    spoofs = [
        {"from": "Naukri <info@naukri.com.evil.example>", "subject": subj, "text": body},
        {"from": "Naukri <info@naukri.com>", "subject": subj, "text": body,
         "headers": {"Authentication-Results": "mx.example; dkim=fail header.d=naukri.com; spf=pass"}},
        {"from": "Friend <friend@example.net>", "subject": f"Fwd: {subj}", "text": FWD.format(frm=frm, subj=subj, body=body)},
    ]  # fmt: skip
    for m in spoofs:
        r = (await hook(client, mail(addr, **m))).json()
        assert r["stored"] and r["platform"] is None  # an ordinary mail to the address, no tracker card
    f, s, b, _ = SAMPLES["foundit"]  # Foundit is not ticked
    assert (await hook(client, mail(addr, **{"from": f, "subject": s, "text": b}))).json()["platform"] is None
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 0
    # the card turned off: no card either
    await client.delete(API)
    assert (await hook(client, mail(addr, **{"from": frm, "subject": subj, "text": body}))).json()["platform"] is None
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 0


# ---------- taking it back, retention, erase ----------


async def test_turning_off_deletes_ticks_and_kits_but_keeps_tracker_cards(client, outbox, db):
    uid = await seeker(client, outbox, db)
    await on(client)
    k = (await client.post(f"{API}/kit", json=kit_body())).json()["kit"]
    await client.post(f"{API}/applied", json={"kitId": k["id"]})
    c = card((await client.delete(API)).json())
    assert c["status"] == "off" and c["chosen"] == [] and c["kits"] == []
    assert not await C.has(db, uid, P.PURPOSE)
    assert await db[PLATFORM_KITS].count_documents({"user_id": uid}) == 0
    assert await db[AUTO_COPIES].count_documents({"user_id": uid, "job_id": {"$regex": "^plat:"}}) == 0
    assert "job_platforms" not in await db[USERS].find_one({"_id": uid})
    assert await db[APPLICATIONS].count_documents({"user_id": uid, "channel": "platform"}) == 1  # the person's own
    assert (await client.post(f"{API}/kit", json=kit_body())).status_code == 409


async def test_kits_kept_90_days_by_the_retention_job(db):
    from datetime import timedelta

    t = now()
    await db[PLATFORM_KITS].insert_many([
        {"_id": "old", "user_id": "u", "created_at": t - timedelta(days=91), "kit_day": "x"},
        {"_id": "new", "user_id": "u", "created_at": t - timedelta(days=89), "kit_day": "y"},
    ])  # fmt: skip
    await db[AUTO_COPIES].insert_many([{"_id": "c1", "user_id": "u", "job_id": "plat:old"},
                                       {"_id": "c2", "user_id": "u", "job_id": "plat:new"}])  # fmt: skip
    assert R.TYPES[P.DATA_TYPE].days == 90 and R.TYPES[P.DATA_TYPE].purpose == P.PURPOSE
    counts = await R.run(db, force=True)
    assert counts[P.DATA_TYPE] == 1
    assert {r["_id"] async for r in db[PLATFORM_KITS].find()} == {"new"}
    assert {r["_id"] async for r in db[AUTO_COPIES].find()} == {"c2"}


async def test_erased_with_the_account(client, outbox, db):
    from app.me.erase import erase_user_data

    uid = await seeker(client, outbox, db)
    await on(client)
    k = (await client.post(f"{API}/kit", json=kit_body())).json()["kit"]
    await client.post(f"{API}/applied", json={"kitId": k["id"]})
    await erase_user_data(db, uid)
    assert await db[PLATFORM_KITS].count_documents({"user_id": uid}) == 0
    assert await db[AUTO_COPIES].count_documents({"user_id": uid}) == 0
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 0
    assert "job_platforms" not in await db[USERS].find_one({"_id": uid})
