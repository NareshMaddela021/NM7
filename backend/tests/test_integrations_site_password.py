"""Integrations, step B: the saved password for company job sites, and the Apply helper 1.2 filling it.

Envelope encryption per person (round trip, a wrong key fails, the stored box differs per person and never opens for
someone else), never in a normal answer or a log, shown only after a fresh re-check (password, authenticator code,
or a fresh email code for accounts without a password) in the same browser, each show audit-logged without the
password, reset, delete, its own consent, a year's retention, erased with the account; the "sites used" list refuses
job boards and email sites; the helper gets it only in the window, with the right scope, and reports the host only."""

import base64
import logging
import secrets
from datetime import timedelta

import pyotp
import pytest
from cryptography.exceptions import InvalidTag

from app.core.config import get_settings
from app.core.db import AUDIT_LOG, EMAIL_CODES, HELPER_TOKENS, SITE_SECRETS, TRUST_CONSENTS, USERS
from app.core.security import encrypt
from app.core.time import now
from app.integrations import site_password as SP
from app.site import save_site
from app.trust import consent as C
from app.trust import retention as R
from tests.conftest import PASSWORD, signup
from tests.test_auto_apply_a6 import paired
from tests.test_auto_apply_v2 import tester

EMAIL = "sai@example.com"
API = "/api/me/integrations"
SPW = f"{API}/site-password"
HOST = "acme.wd3.myworkdayjobs.com"


def key() -> str:
    return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()


@pytest.fixture
def master(monkeypatch):
    k = key()
    monkeypatch.setattr(get_settings(), "site_password_master_key", k)
    return k


async def person(client, outbox, db, testers=True, email=EMAIL):
    await signup(client, outbox, email=email)
    if testers:
        await save_site(db, {"integrations": {"address_on": False, "site_password_on": False, "testers": [email]}})
    return (await db[USERS].find_one({"email": email}))["_id"]


def card(page, key="site_password"):
    return next(c for c in page["cards"] if c["key"] == key)


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


async def saved(client, outbox, db, **body):
    uid = await person(client, outbox, db)
    c = card(ok(await client.post(SPW, json={"consent": True, **body})))
    assert c["status"] == "on" and c["saved"]
    return uid


async def secret_of(db, uid):
    return await SP.read(db, uid)


# ---------- the encryption ----------


def test_round_trip_wrong_key_and_per_person_boxes():
    k = SP.parse_key(key())
    box = SP.seal("u1", "Company#Pass42", k)
    assert SP.unseal("u1", box, k) == "Company#Pass42"
    assert "Company#Pass42" not in str(box)
    with pytest.raises(InvalidTag):  # a wrong master key never opens it
        SP.unseal("u1", box, SP.parse_key(key()))
    with pytest.raises(InvalidTag):  # a box copied to another account never opens
        SP.unseal("u2", box, k)
    other = SP.seal("u2", "Company#Pass42", k)
    again = SP.seal("u1", "Company#Pass42", k)
    assert len({box["ct"], other["ct"], again["ct"]}) == 3 and len({box["dek"], other["dek"], again["dek"]}) == 3
    assert box["kid"] == SP.key_id(k) and box["v"] == SP.VERSION
    tampered = {**box, "ct": base64.b64encode(b"x" * 40).decode()}
    with pytest.raises(InvalidTag):
        SP.unseal("u1", tampered, k)


@pytest.mark.parametrize("raw", ["", "short", base64.urlsafe_b64encode(b"x" * 16).decode(), "not base64 !!"])
def test_master_key_must_be_32_bytes(raw):
    with pytest.raises(SP.NoKey):
        SP.parse_key(raw)


def test_generated_passwords_are_strong_and_different():
    seen = {SP.generate() for _ in range(50)}
    assert len(seen) == 50
    for p in seen:
        assert len(p) == SP.GEN_LENGTH and SP.issue(p) is None
        assert any(c.isupper() for c in p) and any(c.islower() for c in p) and any(c.isdigit() for c in p)
        assert any(c in SP.SYMBOLS for c in p) and " " not in p


# ---------- the card ----------


async def test_coming_soon_until_the_switch_and_the_key(client, outbox, db, monkeypatch):
    monkeypatch.setattr(get_settings(), "site_password_master_key", "")
    await person(client, outbox, db, testers=False)
    page = ok(await client.get(API))
    assert card(page)["status"] == "soon" and card(page, "chrome_helper")["status"] == "soon"
    assert (await client.post(SPW, json={"consent": True})).status_code == 404
    await save_site(db, {"integrations": {"site_password_on": True, "testers": []}})
    assert card(ok(await client.get(API)))["status"] == "soon"  # no master key on the server yet
    monkeypatch.setattr(get_settings(), "site_password_master_key", key())
    c = card(ok(await client.get(API)))
    assert c["status"] == "off" and c["reauth"] == "password" and "not your Naukri" in c["consent"]["text"]
    assert card(ok(await client.get(API)), "chrome_helper")["status"] == "off"  # no paired browser yet


async def test_demo_accounts_never(client, outbox, db, master):
    uid = await person(client, outbox, db)
    await db[USERS].update_one({"_id": uid}, {"$set": {"demo": True}})
    assert card(ok(await client.get(API)))["status"] == "soon"
    assert (await client.post(SPW, json={"consent": True})).status_code == 404


async def test_generate_needs_consent_and_is_never_in_a_normal_answer(client, outbox, db, master, caplog):
    caplog.set_level(logging.DEBUG)
    uid = await person(client, outbox, db)
    r = await client.post(SPW, json={"consent": False})
    assert r.status_code == 400 and r.json()["error"]["code"] == "consent_needed"
    page = ok(await client.post(SPW, json={"consent": True}))
    secret = await secret_of(db, uid)
    assert secret and len(secret) == SP.GEN_LENGTH
    assert secret not in str(page) and secret not in str(ok(await client.get(API)))
    c = card(page)
    assert c["source"] == "nm7" and c["sites"] == [] and c["unlockedUntil"] is None
    assert await C.has(db, uid, SP.PURPOSE)
    row = await db[SITE_SECRETS].find_one({"_id": uid})
    assert secret not in str(row) and row["box"]["kid"] == SP.key_id(SP.parse_key(master))
    assert secret not in caplog.text
    assert await db[AUDIT_LOG].count_documents({"action": "integrations.site_password_saved"}) == 1


async def test_set_your_own_rules(client, outbox, db, master):
    uid = await person(client, outbox, db)
    bad = [("short1", "short1", "weak_password"), ("password123", "password123", "weak_password"),
           ("onlyletterspassword", "onlyletterspassword", "weak_password"),
           ("Company#Pass42", "Company#Pass43", "password_mismatch")]  # fmt: skip
    for pw, again, code in bad:
        r = await client.post(SPW, json={"consent": True, "mode": "set", "password": pw, "passwordConfirm": again})
        assert r.status_code == 400 and r.json()["error"]["code"] == code, pw
    r = await client.post(SPW, json={"consent": True, "mode": "set", "password": PASSWORD + "1",
                                     "passwordConfirm": PASSWORD + "1"})  # fmt: skip
    assert r.status_code == 200  # close to the Nm7 password is the person's call; the same one is not:
    await db[SITE_SECRETS].delete_many({})
    await db[USERS].update_one({"_id": uid}, {"$set": {"password_hash": (await _hash("Company#Pass42"))}})
    r = await client.post(SPW, json={"consent": True, "mode": "set", "password": "Company#Pass42",
                                     "passwordConfirm": "Company#Pass42"})  # fmt: skip
    assert r.status_code == 400 and r.json()["error"]["code"] == "same_as_nm7"
    assert await db[SITE_SECRETS].count_documents({}) == 0


async def _hash(pw):
    from app.core.security import hash_password

    return await hash_password(pw)


# ---------- the fresh re-check ----------


async def test_reveal_refused_without_a_fresh_recheck(client, outbox, db, master, make_client):
    uid = await saved(client, outbox, db)
    r = await client.post(f"{SPW}/reveal")
    assert r.status_code == 403 and r.json()["error"]["code"] == "reauth_needed"
    r = await client.post(f"{SPW}/unlock", json={"password": "wrong-one-1"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "wrong_password"
    assert (await client.post(f"{SPW}/reveal")).status_code == 403
    got = ok(await client.post(f"{SPW}/unlock", json={"password": PASSWORD}))
    assert got["unlockedUntil"] and "password" not in got
    shown = ok(await client.post(f"{SPW}/reveal"))
    assert shown["password"] == await secret_of(db, uid)
    # another browser of the same person: its own re-check first
    other = make_client()
    r = await other.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})
    assert r.status_code == 200, r.text
    assert (await other.post(f"{SPW}/reveal")).status_code == 403
    # the window closes after 5 minutes, or at once with Lock
    await db[SITE_SECRETS].update_one({"_id": uid}, {"$set": {"unlocked_until": now() - timedelta(seconds=1)}})
    assert (await client.post(f"{SPW}/reveal")).status_code == 403
    ok(await client.post(f"{SPW}/unlock", json={"password": PASSWORD}))
    assert card(ok(await client.post(f"{SPW}/lock")))["unlockedUntil"] is None
    assert (await client.post(f"{SPW}/reveal")).status_code == 403


async def test_reveal_is_audit_logged_without_the_secret(client, outbox, db, master):
    uid = await saved(client, outbox, db)
    ok(await client.post(f"{SPW}/unlock", json={"password": PASSWORD}))
    secret = ok(await client.post(f"{SPW}/reveal"))["password"]
    rows = await db[AUDIT_LOG].find().to_list(None)
    assert uid in str(rows)
    actions = [r["action"] for r in rows]
    assert "integrations.site_password_unlocked" in actions and "integrations.site_password_revealed" in actions
    assert secret not in str(rows) and PASSWORD not in str(rows)


async def test_wrong_rechecks_are_limited(client, outbox, db, master):
    await saved(client, outbox, db)
    for _ in range(5):
        assert (await client.post(f"{SPW}/unlock", json={"password": "nope-nope-1"})).status_code == 400
    r = await client.post(f"{SPW}/unlock", json={"password": PASSWORD})
    assert r.status_code == 429
    assert await db[AUDIT_LOG].count_documents({"action": "integrations.site_password_unlock_failed"}) == 5


async def test_authenticator_code_needed_when_the_account_has_one(client, outbox, db, master):
    uid = await saved(client, outbox, db)
    s = pyotp.random_base32()
    await db[USERS].update_one({"_id": uid}, {"$set": {"totp_secret_enc": encrypt(s)}})
    assert card(ok(await client.get(API)))["reauth"] == "password_totp"
    assert (await client.post(f"{SPW}/unlock", json={"password": PASSWORD})).status_code == 400
    assert (await client.post(f"{SPW}/unlock", json={"password": PASSWORD, "totp": "000000"})).status_code == 400
    ok(await client.post(f"{SPW}/unlock", json={"password": PASSWORD, "totp": pyotp.TOTP(s).now()}))
    assert ok(await client.post(f"{SPW}/reveal"))["password"] == await secret_of(db, uid)


async def test_accounts_without_a_password_use_a_fresh_email_code(client, outbox, db, master):
    uid = await saved(client, outbox, db)
    await db[USERS].update_one({"_id": uid}, {"$set": {"password_hash": ""}})
    assert card(ok(await client.get(API)))["reauth"] == "email"
    from app.core import rate_limit

    await rate_limit.clear(db, f"code:{EMAIL}")  # the sign-up code went out a moment ago (one code a minute)
    ok(await client.post(f"{SPW}/code"))
    code = outbox.last_code(EMAIL)
    assert outbox.sent[-1].subject == f"{code} is your Nm7 code"
    # a code older than 5 minutes does not unlock
    await db[EMAIL_CODES].update_many({"user_id": uid}, {"$set": {"created_at": now() - timedelta(minutes=6)}})
    r = await client.post(f"{SPW}/unlock", json={"code": code})
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_code"
    await rate_limit.clear(db, f"code:{EMAIL}")
    ok(await client.post(f"{SPW}/code"))
    wrong = "000000" if outbox.last_code(EMAIL) != "000000" else "111111"
    assert (await client.post(f"{SPW}/unlock", json={"code": wrong})).status_code == 400
    ok(await client.post(f"{SPW}/unlock", json={"code": outbox.last_code(EMAIL)}))
    assert ok(await client.post(f"{SPW}/reveal"))["password"] == await secret_of(db, uid)


async def test_password_accounts_cannot_use_the_email_code(client, outbox, db, master):
    await saved(client, outbox, db)
    r = await client.post(f"{SPW}/code")
    assert r.status_code == 400 and r.json()["error"]["code"] == "use_password"


# ---------- reset, sites, delete, retention, erase ----------


async def test_reset_makes_a_new_one_and_closes_the_window(client, outbox, db, master):
    uid = await saved(client, outbox, db)
    ok(await client.post(f"{SPW}/sites", json={"host": f"https://{HOST}/en-US/careers/login"}))
    first = await secret_of(db, uid)
    box1 = (await db[SITE_SECRETS].find_one({"_id": uid}))["box"]
    ok(await client.post(f"{SPW}/unlock", json={"password": PASSWORD}))
    c = card(ok(await client.post(SPW, json={})))  # consent already given
    second = await secret_of(db, uid)
    assert second != first and (await db[SITE_SECRETS].find_one({"_id": uid}))["box"]["dek"] != box1["dek"]
    assert c["unlockedUntil"] is None and [s["host"] for s in c["sites"]] == [HOST]  # the sites stay
    c = card(ok(await client.post(SPW, json={"mode": "set", "password": "Company#Pass42",
                                             "passwordConfirm": "Company#Pass42"})))  # fmt: skip
    assert c["source"] == "you" and await secret_of(db, uid) == "Company#Pass42"
    assert (
        await db[AUDIT_LOG].count_documents({"action": "integrations.site_password_saved", "data.replaced": True}) == 2
    )


@pytest.mark.parametrize("host", ["naukri.com", "www.linkedin.com", "in.indeed.com", "mail.google.com", "gmail.com",
                                  "outlook.com", "nm7.si", "not a host", "localhost"])  # fmt: skip
async def test_sites_used_refuses_job_boards_and_email(client, outbox, db, master, host):
    await saved(client, outbox, db)
    r = await client.post(f"{SPW}/sites", json={"host": host})
    assert r.status_code == 400 and r.json()["error"]["code"] == "not_for_this_site"


async def test_sites_added_and_removed(client, outbox, db, master):
    await saved(client, outbox, db)
    for h in ("careers.zeta.in", "zeta.icims.com", "careers.zeta.in"):
        ok(await client.post(f"{SPW}/sites", json={"host": h}))
    c = card(ok(await client.get(API)))
    assert [s["host"] for s in c["sites"]] == ["careers.zeta.in", "zeta.icims.com"] and c["sites"][0]["via"] == "you"
    c = card(ok(await client.delete(f"{SPW}/sites/zeta.icims.com")))
    assert [s["host"] for s in c["sites"]] == ["careers.zeta.in"]


async def test_delete_takes_the_consent_back_and_removes_it(client, outbox, db, master):
    uid = await saved(client, outbox, db)
    c = card(ok(await client.delete(SPW)))
    assert c["status"] == "off" and not c["saved"]
    assert await db[SITE_SECRETS].count_documents({}) == 0 and not await C.has(db, uid, SP.PURPOSE)
    assert await db[AUDIT_LOG].count_documents({"action": "integrations.site_password_deleted"}) == 1
    assert (await client.post(f"{SPW}/unlock", json={"password": PASSWORD})).status_code == 404


async def test_withdrawing_the_consent_elsewhere_deletes_it(client, outbox, db, master):
    uid = await saved(client, outbox, db)
    await C.withdraw(db, uid, SP.PURPOSE)
    assert await db[SITE_SECRETS].count_documents({}) == 0


async def test_deleted_after_a_year_without_use(db):
    t = now()
    old = {"_id": "old", "user_id": "old", "used_at": t - timedelta(days=366)}
    await db[SITE_SECRETS].insert_many([old, {"_id": "new", "user_id": "new", "used_at": t - timedelta(days=300)}])
    assert R.TYPES[SP.DATA_TYPE].days == 365 and R.TYPES[SP.DATA_TYPE].purpose == SP.PURPOSE
    counts = await R.run(db, force=True)
    assert counts[SP.DATA_TYPE] == 1
    assert {r["_id"] async for r in db[SITE_SECRETS].find()} == {"new"}


async def test_erased_with_the_account(client, outbox, db, master):
    from app.me.erase import erase_user_data

    uid = await saved(client, outbox, db)
    out = await erase_user_data(db, uid)
    assert out["site_password"] == 1
    assert await db[SITE_SECRETS].count_documents({}) == 0
    assert await db[TRUST_CONSENTS].count_documents({"user_id": uid}) == 0


async def test_a_changed_master_key_asks_for_a_new_one(client, outbox, db, master, monkeypatch):
    await saved(client, outbox, db)
    ok(await client.post(f"{SPW}/unlock", json={"password": PASSWORD}))
    monkeypatch.setattr(get_settings(), "site_password_master_key", key())
    r = await client.post(f"{SPW}/reveal")
    assert r.status_code == 409 and r.json()["error"]["code"] == "unreadable"


# ---------- the Apply helper 1.2 ----------


async def helper_ready(client, outbox, db, make_client):
    uid = await tester(client, outbox, db)
    await save_site(db, {"integrations": {"address_on": False, "site_password_on": False, "testers": [EMAIL]}})
    ok(await client.post(SPW, json={"consent": True}))
    ext, _ = await paired(client, make_client)
    return uid, ext


async def test_helper_fetch_only_in_the_window_and_logged_with_the_host(client, outbox, db, master, make_client):
    uid, ext = await helper_ready(client, outbox, db, make_client)
    r = await ext.post("/api/helper/site-password", json={"host": HOST, "version": "1.2.0"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "locked"
    ok(await client.post(f"{SPW}/unlock", json={"password": PASSWORD}))
    got = ok(await ext.post("/api/helper/site-password", json={"host": HOST, "version": "1.2.0"}))
    assert got["password"] == await secret_of(db, uid) and got["address"] == ""  # the address is off
    assert (await db[HELPER_TOKENS].find_one({"user_id": uid}))["version"] == "1.2.0"
    rows = await db[AUDIT_LOG].find({"action": "integrations.site_password_filled"}).to_list(None)
    assert len(rows) == 1 and rows[0]["data"] == {"host": HOST, "via": "helper"} and got["password"] not in str(rows)
    assert ok(await ext.post("/api/helper/site-password/used", json={"host": HOST}))["saved"]
    c = card(ok(await client.get(API)))
    assert c["sites"][0] == {**c["sites"][0], "host": HOST, "via": "helper"}
    h = card(ok(await client.get(API)), "chrome_helper")
    assert h["status"] == "on" and h["devices"][0]["version"] == "1.2.0" and h["latest"] == "1.2.0"


async def test_helper_refuses_job_boards_and_tokens_without_the_scope(client, outbox, db, master, make_client):
    uid, ext = await helper_ready(client, outbox, db, make_client)
    ok(await client.post(f"{SPW}/unlock", json={"password": PASSWORD}))
    for host in ("www.naukri.com", "linkedin.com", "accounts.google.com"):
        r = await ext.post("/api/helper/site-password", json={"host": host})
        assert r.status_code == 400 and r.json()["error"]["code"] == "not_for_this_site", host
        assert (await ext.post("/api/helper/site-password/used", json={"host": host})).status_code == 400
    # a 1.1 token (paired before 1.2) has no "site_password:fill": the person pairs again
    await db[HELPER_TOKENS].update_many({}, {"$pull": {"scope": "site_password:fill"}})
    r = await ext.post("/api/helper/site-password", json={"host": HOST})
    assert r.status_code == 403 and r.json()["error"]["code"] == "scope"
    assert await db[AUDIT_LOG].count_documents({"action": "integrations.site_password_filled"}) == 0


async def test_helper_without_a_token_or_after_delete(client, outbox, db, master, make_client):
    uid, ext = await helper_ready(client, outbox, db, make_client)
    anon = make_client()
    assert (await anon.post("/api/helper/site-password", json={"host": HOST})).status_code == 401
    ok(await client.post(f"{SPW}/unlock", json={"password": PASSWORD}))
    ok(await client.delete(SPW))
    r = await ext.post("/api/helper/site-password", json={"host": HOST})
    assert r.status_code == 404 and r.json()["error"]["code"] == "none"


async def test_admin_switch_is_audited(db, admin_client):
    owner = await admin_client("owner")
    body = {"integrations": {"addressOn": False, "sitePasswordOn": True, "testers": []}}
    r = await owner.put("/api/admin/settings", json=body)
    assert r.status_code == 200 and r.json()["integrations"]["sitePasswordOn"] is True
    assert await db[AUDIT_LOG].count_documents({"action": "settings.changed", "data.integrations": {"$exists": True}})


async def test_helper_me_says_when_to_offer_the_fill(client, outbox, db, master, make_client):
    uid, ext = await helper_ready(client, outbox, db, make_client)
    assert ok(await ext.get("/api/helper/me"))["sitePassword"] is True
    ok(await client.delete(SPW))
    assert ok(await ext.get("/api/helper/me"))["sitePassword"] is False
