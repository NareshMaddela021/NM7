"""Team and access (PR U2), against MongoDB: only Owners invite or change roles, always with their own authenticator
code; the invite end to end (own password + authenticator, then the normal two-step sign-in); expired or used invites
refused; a role change signs that admin out; the last Owner is kept; access ends on the "access until" date; every
change is logged; the owner address is emailed; a customer account never reaches admin without an invite.
Made-up people and addresses only."""

import re
import time
from datetime import timedelta

import pyotp

from app.admin import team as team_api
from app.admin.team import notify_address
from app.auth.admin_service import create_admin
from app.core.db import ADMIN_INVITES, AUDIT_LOG, RECOVERY_CODES, SESSIONS, USERS
from app.core.time import IST, now
from tests.conftest import PASSWORD, signup

ADMIN_PASSWORD = "Team-access-2026"


def err(r):
    return r.json()["error"]["code"]


async def actions(db, prefix="team."):
    return [
        a["action"] async for a in db[AUDIT_LOG].find({"action": {"$regex": f"^{re.escape(prefix)}"}}).sort("_id", 1)
    ]


async def signed_in_admin(make_client, db, role="owner", email=None):
    """(browser, secret, id) for an admin made with the CLI path, signed in with two-step login."""
    email = email or f"{role}.test@example.com"
    user, secret, _ = await create_admin(db, email, f"{role.title()} Test", role, PASSWORD)
    c = make_client()
    await c.post("/api/auth/admin/login", json={"email": email, "password": PASSWORD})
    r = await c.post("/api/auth/admin/verify", json={"code": pyotp.TOTP(secret).now()})
    assert r.status_code == 200, r.text
    return c, secret, user.id


async def code(db, admin_id, secret):
    """A fresh authenticator code (each code works once, so the last used step is cleared first)."""
    await db[USERS].update_one({"_id": admin_id}, {"$set": {"totp_last_step": None}})
    return pyotp.TOTP(secret).now()


def invite_token(outbox, to):
    msg = next(m for m in reversed(outbox.sent) if m.to.lower() == to.lower() and "/admin/invite#t=" in m.text)
    return re.search(r"/admin/invite#t=([A-Za-z0-9_-]+)", msg.text).group(1)


async def invite(owner, db, oid, secret, user_id, role="support", **extra):
    body = {"userId": user_id, "role": role, "code": await code(db, oid, secret), **extra}
    return await owner.post("/api/admin/team/invite", json=body)


async def accept(person_client, token, password=ADMIN_PASSWORD):
    r = await person_client.post(
        "/api/auth/admin/invite/start", json={"token": token, "password": password, "passwordConfirm": password}
    )
    assert r.status_code == 200, r.text
    secret = r.json()["secret"]
    r = await person_client.post(
        "/api/auth/admin/invite/finish", json={"token": token, "code": pyotp.TOTP(secret).now()}
    )  # noqa: E501
    assert r.status_code == 200, r.text
    return secret


async def admin_sign_in(make_client, email, password, secret, step=1):
    c = make_client()
    r = await c.post("/api/auth/admin/login", json={"email": email, "password": password})
    if r.status_code != 200:
        return c, r
    r = await c.post("/api/auth/admin/verify", json={"code": pyotp.TOTP(secret).at(time.time() + 30 * step)})
    return c, r


async def test_customer_never_reaches_admin_without_an_invite(client, outbox, make_client):
    await signup(client, outbox, email="asha.test@example.com", name="Asha Test")
    for path in ("/api/admin/team", "/api/admin/users", "/api/admin/stats"):
        assert (await client.get(path)).status_code == 403
    # the customer's own email and password never open the admin sign-in
    r = await make_client().post("/api/auth/admin/login", json={"email": "asha.test@example.com", "password": PASSWORD})
    assert err(r) == "invalid_credentials"
    # and a customer can't invite themselves
    r = await client.post("/api/admin/team/invite", json={"userId": "x", "role": "owner", "code": "123456"})
    assert r.status_code == 403


async def test_only_owners_invite_or_change_roles(client, outbox, make_client, db):
    person = await signup(client, outbox, email="asha.test@example.com", name="Asha Test")
    for role in ("ops", "support", "finance", "quality", "jobs_companies", "colleges", "content", "practice"):
        c, secret, aid = await signed_in_admin(make_client, db, role)
        assert (await c.get("/api/admin/team")).status_code == 403
        r = await invite(c, db, aid, secret, person["id"])
        assert r.status_code == 403
    # Custom can't tick Team and access, so even "everything ticked" can't reach it
    c, secret, aid = await signed_in_admin(make_client, db, "support", "custom.test@example.com")
    await db[USERS].update_one({"_id": aid}, {"$set": {"admin_role": "custom", "admin_sections": ["team", "jobs"]}})
    assert (await c.get("/api/admin/team")).status_code == 403
    assert (await c.patch(f"/api/admin/team/{aid}", json={"role": "owner", "code": "000000"})).status_code == 403


async def test_owner_code_is_required(client, outbox, make_client, db):
    person = await signup(client, outbox, email="asha.test@example.com", name="Asha Test")
    owner, secret, oid = await signed_in_admin(make_client, db)
    r = await owner.post("/api/admin/team/invite", json={"userId": person["id"], "role": "support", "code": "000000"})
    assert err(r) == "owner_code"
    r = await owner.post("/api/admin/team/invite", json={"userId": person["id"], "role": "support"})
    assert r.status_code == 422
    assert await db[ADMIN_INVITES].count_documents({}) == 0
    assert "team.owner_code_failed" in await actions(db)
    # the same code twice: the second one is refused
    c = await code(db, oid, secret)
    assert (
        await owner.post("/api/admin/team/invite", json={"userId": person["id"], "role": "ops", "code": c})
    ).status_code == 201  # noqa: E501
    members = (await owner.get("/api/admin/team")).json()
    mid = next(m["id"] for m in members if m["linkedUserId"] == person["id"])
    r = await owner.patch(f"/api/admin/team/{mid}", json={"role": "finance", "code": c})
    assert err(r) == "owner_code"


async def test_invite_end_to_end(client, outbox, make_client, db):
    person = await signup(client, outbox, email="asha.test@example.com", name="Asha Test")
    owner, secret, oid = await signed_in_admin(make_client, db)
    r = await invite(owner, db, oid, secret, person["id"], role="custom", sections=["jobs", "team"])
    assert err(r) == "invalid_role"  # Custom can never tick Team and access
    assert err(await invite(owner, db, oid, secret, person["id"], role="custom")) == "invalid_role"  # no ticks
    r = await invite(owner, db, oid, secret, person["id"], role="custom", sections=["seo", "jobs"])
    assert r.status_code == 201, r.text
    member = r.json()["member"]
    assert member["status"] == "invited" and member["sections"] == ["jobs", "seo"] and member["addedBy"] == "Owner Test"
    assert member["twoStep"] is False and member["nm7Id"] == person["nm7Id"]
    token = invite_token(outbox, "asha.test@example.com")
    # only the keyed hash is stored, never the token
    inv = await db[ADMIN_INVITES].find_one({})
    assert token not in str(inv) and inv["expires_at"] - inv["created_at"] == timedelta(hours=48)

    # nobody else can use the link: signed out, or signed in as someone else
    stranger = make_client()
    r = await stranger.post(
        "/api/auth/admin/invite/start",
        json={"token": token, "password": ADMIN_PASSWORD, "passwordConfirm": ADMIN_PASSWORD},
    )  # noqa: E501
    assert err(r) == "sign_in_as_invitee"
    other = make_client()
    await signup(other, outbox, email="ravi.test@example.com", name="Ravi Test")
    r = await other.post(
        "/api/auth/admin/invite/start",
        json={"token": token, "password": ADMIN_PASSWORD, "passwordConfirm": ADMIN_PASSWORD},
    )  # noqa: E501
    assert err(r) == "sign_in_as_invitee"
    check = (await client.post("/api/auth/admin/invite/check", json={"token": token})).json()
    assert check["signedInAsInvitee"] and check["roleLabel"] == "Custom"
    # the admin password must differ from the account's own
    r = await client.post(
        "/api/auth/admin/invite/start", json={"token": token, "password": PASSWORD, "passwordConfirm": PASSWORD}
    )  # noqa: E501
    assert err(r) == "same_password"
    # before the invite is finished, no password signs in
    c, r = await admin_sign_in(make_client, "asha.test@example.com", ADMIN_PASSWORD, "AAAA")
    assert err(r) == "invalid_credentials"

    admin_secret = await accept(client, token)
    assert await db[RECOVERY_CODES].count_documents({"user_id": member["id"], "used_at": None}) == 10
    # the customer account is untouched and separate
    me = await db[USERS].find_one({"_id": person["id"]})
    assert me["role"] == "customer" and me["email_lc"] == "asha.test@example.com"
    # sign in: email + password + authenticator, like every admin
    c, r = await admin_sign_in(make_client, "asha.test@example.com", ADMIN_PASSWORD, admin_secret)
    assert r.status_code == 200, r.text
    assert r.json()["user"]["adminRole"] == "custom" and r.json()["user"]["adminSections"] == ["jobs", "seo"]
    assert (await c.get("/api/admin/seo/questions")).status_code == 200  # a ticked section
    assert (await c.get("/api/admin/team")).status_code == 403  # never Team and access
    assert (await c.get("/api/admin/users")).status_code == 403  # not ticked
    # the customer password still opens only the customer account
    r = await make_client().post("/api/auth/admin/login", json={"email": "asha.test@example.com", "password": PASSWORD})
    assert err(r) == "invalid_credentials"
    team = (await owner.get("/api/admin/team")).json()
    assert next(m for m in team if m["id"] == member["id"])["status"] == "active"
    # the user page badge
    page = (await owner.get(f"/api/admin/users/{person['id']}")).json()
    assert page["teamMember"]["roleLabel"].startswith("Custom") and page["teamMember"]["addedBy"] == "Owner Test"
    assert page["canMakeTeamMember"] is True
    assert await actions(db) == ["team.invited", "team.joined"]


async def test_used_or_expired_invites_are_refused(client, outbox, make_client, db):
    person = await signup(client, outbox, email="asha.test@example.com", name="Asha Test")
    owner, secret, oid = await signed_in_admin(make_client, db)
    assert (await invite(owner, db, oid, secret, person["id"])).status_code == 201
    first = invite_token(outbox, "asha.test@example.com")
    # a new invite replaces the old link
    assert (await invite(owner, db, oid, secret, person["id"], role="ops")).status_code == 201
    token = invite_token(outbox, "asha.test@example.com")
    assert token != first
    assert err(await client.post("/api/auth/admin/invite/check", json={"token": first})) == "invite_used"
    # expired
    await db[ADMIN_INVITES].update_one({"used_at": None}, {"$set": {"expires_at": now() - timedelta(seconds=1)}})
    assert err(await client.post("/api/auth/admin/invite/check", json={"token": token})) == "invite_expired"
    r = await client.post(
        "/api/auth/admin/invite/start",
        json={"token": token, "password": ADMIN_PASSWORD, "passwordConfirm": ADMIN_PASSWORD},
    )  # noqa: E501
    assert err(r) == "invite_expired"
    # a fresh one works once
    assert (await invite(owner, db, oid, secret, person["id"])).status_code == 201
    token = invite_token(outbox, "asha.test@example.com")
    await accept(client, token)
    assert err(await client.post("/api/auth/admin/invite/check", json={"token": token})) == "invite_used"
    r = await client.post(
        "/api/auth/admin/invite/start",
        json={"token": token, "password": ADMIN_PASSWORD, "passwordConfirm": ADMIN_PASSWORD},
    )  # noqa: E501
    assert err(r) == "invite_used"
    # and the person is on the team now: no second invite
    assert err(await invite(owner, db, oid, secret, person["id"])) == "already_member"
    assert (
        err(await client.post("/api/auth/admin/invite/check", json={"token": "made-up-token-0123456789"}))
        == "invite_invalid"
    )  # noqa: E501


async def test_role_change_signs_that_admin_out(client, outbox, make_client, db):
    person = await signup(client, outbox, email="asha.test@example.com", name="Asha Test")
    owner, secret, oid = await signed_in_admin(make_client, db)
    mid = (await invite(owner, db, oid, secret, person["id"], role="support")).json()["member"]["id"]
    admin_secret = await accept(client, invite_token(outbox, "asha.test@example.com"))
    asha, r = await admin_sign_in(make_client, "asha.test@example.com", ADMIN_PASSWORD, admin_secret)
    assert (await asha.get("/api/admin/users")).status_code == 200
    outbox.sent.clear()
    r = await owner.patch(f"/api/admin/team/{mid}", json={"role": "finance", "code": await code(db, oid, secret)})
    assert r.status_code == 200, r.text
    assert next(m for m in r.json() if m["id"] == mid)["role"] == "finance"
    assert (await asha.get("/api/admin/users")).status_code == 401  # signed out
    assert await db[SESSIONS].count_documents({"user_id": mid, "revoked_at": None}) == 0
    # the owner address is told (a role change), from the settings, never hard-coded
    assert any(m.to == notify_address() and "finance" in m.text.lower() for m in outbox.sent)
    log = await db[AUDIT_LOG].find_one({"action": "team.role_changed"})
    assert log["data"]["from"]["role"] == "support" and log["data"]["to"]["role"] == "finance"
    # a role change also needs the code
    assert err(await owner.patch(f"/api/admin/team/{mid}", json={"role": "ops", "code": "000000"})) == "owner_code"


async def test_last_owner_is_kept(client, outbox, make_client, db):
    owner, secret, oid = await signed_in_admin(make_client, db)
    # the only Owner can't demote themselves, switch themselves off or remove themselves
    r = await owner.patch(f"/api/admin/team/{oid}", json={"role": "ops", "code": await code(db, oid, secret)})
    assert err(r) == "last_owner"
    assert err(await owner.post(f"/api/admin/team/{oid}/switch", json={"off": True})) == "not_yourself"
    assert err(await owner.delete(f"/api/admin/team/{oid}")) == "not_yourself"
    # Owners have no end date (so time can't remove the last one either)
    r = await owner.patch(f"/api/admin/team/{oid}", json={"role": "owner", "accessUntil": "2099-01-01", "code": "1"})
    assert err(r) in ("access_until", "invalid_role")
    # with a second Owner, the first may hand over
    second, secret2, sid = await signed_in_admin(make_client, db, "owner", "owner2.test@example.com")
    r = await owner.patch(f"/api/admin/team/{oid}", json={"role": "ops", "code": await code(db, oid, secret)})
    assert r.status_code == 200
    assert (await owner.get("/api/admin/team")).status_code == 401  # their own change signed them out too
    # now the second is the last Owner: the guard refuses losing them, whoever asks
    member = await db[USERS].find_one({"_id": sid})
    for change in ({"removing": True}, {"switching_off": True}, {"new_role": "ops"}):
        try:
            await team_api._guarded(db, member, {"disabled_at": now()}, **change)
            raise AssertionError("the last Owner was lost")
        except Exception as e:  # noqa: BLE001
            assert getattr(e, "code", None) == "last_owner"
    assert (await db[USERS].find_one({"_id": sid}))["disabled_at"] is None
    assert (await second.get("/api/admin/team")).status_code == 200


async def test_access_ends_on_the_date(client, outbox, make_client, db):
    person = await signup(client, outbox, email="asha.test@example.com", name="Asha Test")
    owner, secret, oid = await signed_in_admin(make_client, db)
    tomorrow = (now().astimezone(IST).date() + timedelta(days=1)).isoformat()
    r = await invite(owner, db, oid, secret, person["id"], role="support", accessUntil=tomorrow)
    assert r.status_code == 201 and r.json()["member"]["accessUntil"] == tomorrow
    mid = r.json()["member"]["id"]
    admin_secret = await accept(client, invite_token(outbox, "asha.test@example.com"))
    asha, r = await admin_sign_in(make_client, "asha.test@example.com", ADMIN_PASSWORD, admin_secret)
    assert (await asha.get("/api/admin/users")).status_code == 200
    # the date arrives: the next request is refused, they are switched off and it is logged once
    await db[USERS].update_one({"_id": mid}, {"$set": {"admin_access_until": now() - timedelta(seconds=1)}})
    assert (await asha.get("/api/admin/users")).status_code == 401
    assert (await db[USERS].find_one({"_id": mid}))["disabled_at"] is not None
    assert await actions(db, "team.access_ended") == ["team.access_ended"]
    c, r = await admin_sign_in(make_client, "asha.test@example.com", ADMIN_PASSWORD, admin_secret, step=2)
    assert err(r) == "invalid_credentials"
    # switching back on needs a new date first
    assert err(await owner.post(f"/api/admin/team/{mid}/switch", json={"off": False})) == "access_ended"
    # the automation pass does the same for someone who never comes back
    other = make_client()
    p2 = await signup(other, outbox, email="ravi.test@example.com", name="Ravi Test")
    r = await invite(owner, db, oid, secret, p2["id"], role="ops", accessUntil=tomorrow)
    await db[USERS].update_one(
        {"_id": r.json()["member"]["id"]}, {"$set": {"admin_access_until": now() - timedelta(seconds=1)}}
    )  # noqa: E501
    assert await team_api.end_expired(db) == 1 and await team_api.end_expired(db) == 0
    # a date in the past or today is refused
    today = now().astimezone(IST).date().isoformat()
    assert err(await invite(owner, db, oid, secret, p2["id"], accessUntil=today)) == "access_until"


async def test_every_change_is_logged_and_naresh_is_emailed(client, outbox, make_client, db):
    person = await signup(client, outbox, email="asha.test@example.com", name="Asha Test")
    owner, secret, oid = await signed_in_admin(make_client, db)
    outbox.sent.clear()
    r = await invite(owner, db, oid, secret, person["id"], role="practice")
    mid = r.json()["member"]["id"]
    added = [m for m in outbox.sent if m.to == notify_address()]
    assert len(added) == 1 and "Asha Test" in added[0].text and "Practice" in added[0].text
    assert "/admin/invite#t=" not in added[0].text  # the link goes only to the person
    await owner.patch(f"/api/admin/team/{mid}", json={"role": "content", "code": await code(db, oid, secret)})
    assert len([m for m in outbox.sent if m.to == notify_address()]) == 2
    await owner.post(f"/api/admin/team/{mid}/switch", json={"off": True})
    await owner.post(f"/api/admin/team/{mid}/switch", json={"off": False})
    r = await owner.delete(f"/api/admin/team/{mid}")
    assert all(m["id"] != mid for m in r.json())
    assert await actions(db) == [
        "team.invited",
        "team.role_changed",
        "team.switched_off",
        "team.switched_on",
        "team.removed",
    ]  # noqa: E501
    gone = await db[USERS].find_one({"_id": mid})
    assert gone["admin_removed_at"] and gone["password_hash"] == "" and gone["email_lc"].endswith(f"#removed:{mid}")
    # removed: the person can be invited again later
    assert (await invite(owner, db, oid, secret, person["id"], role="support")).status_code == 201
