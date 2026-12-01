"""Auto Apply 2.0 one-tap approve links (app/autoapply/approvelink.py): signed, expiring, single-use, one person × one
item × one action; opening (GET or the page's read-only view) never changes anything; the confirm works signed out
without making a session; wrong account, tampering and reuse are refused; rate-limited; and the emails that list jobs
waiting for approval carry the links."""

import re
from datetime import timedelta

from app.autoapply import approvelink, summary, weekly
from app.autoapply.engine import today
from app.core.db import APPLICATIONS, AUTO_ITEMS, AUTO_LINK_USES, RATE_EVENTS, USERS
from app.core.time import now
from tests.conftest import signup
from tests.test_auto_apply_engine import company_job, no_ai, roomy  # noqa: F401
from tests.test_auto_apply_v2 import run, tester
from tests.test_companies_posting import verified
from tests.test_companies_signup import H, no_network  # noqa: F401

LINK = "/api/public/auto-apply/link"


async def waiting(client, outbox, db, mode="approve"):
    session, cid = await verified(client, outbox, db)
    await company_job(client, session, cid, "Junior Data Analyst")
    await company_job(client, session, cid, "Data Analyst Trainee")
    uid = await tester(client, outbox, db, mode=mode)
    await run(db)
    items = await db[AUTO_ITEMS].find({"user_id": uid, "state": "waiting_approval"}).to_list(None)
    assert len(items) == 2
    return uid, items


def test_token_signed_scoped_and_expiring():
    tok = approvelink.make_token("u1", "item1", "approve")
    status, p = approvelink.read_token(tok)
    assert status == "ok" and (p["u"], p["i"], p["a"]) == ("u1", "item1", "approve")
    assert approvelink.make_token("u1", "item1", "approve") != tok  # each link is its own (single use each)
    body, sig = tok.split(".")
    # tampered: another person / item / action under the old signature, a changed signature, junk
    other = approvelink.make_token("u2", "item1", "approve").split(".")[0]
    skip = approvelink.make_token("u1", "item1", "skip").split(".")[0]
    flipped = ("0" if sig[0] != "0" else "1") + sig[1:]
    for bad in (f"{other}.{sig}", f"{skip}.{sig}", f"{body}.{flipped}", body, "", "x.y", f"{body}x.{sig}"):
        assert approvelink.read_token(bad) == ("invalid", None), bad
    # expiry: 48 hours
    assert approvelink.read_token(tok, at=now().timestamp() + 47 * 3600)[0] == "ok"
    assert approvelink.read_token(tok, at=now().timestamp() + 49 * 3600)[0] == "expired"
    try:
        approvelink.make_token("u1", "item1", "delete")
        raise AssertionError("an unknown action must not get a link")
    except ValueError:
        pass
    url = approvelink.approve_link("u1", "item1", "skip")
    assert re.fullmatch(r"https?://[^/]+/auto-apply/confirm#t=[A-Za-z0-9_-]+\.[0-9a-f]{32}", url), url


async def test_opening_never_changes_anything(client, outbox, db, make_client):
    uid, items = await waiting(client, outbox, db)
    tok = approvelink.make_token(uid, items[0]["_id"], "approve")
    anon = make_client()
    # a mail scanner's GET: no such route for GET, and nothing moves
    for path in (f"{LINK}/confirm?token={tok}", f"{LINK}/view?token={tok}"):
        assert (await anon.get(path)).status_code == 405
    for _ in range(3):  # the page itself (and link previews running its script) only read
        r = await anon.post(f"{LINK}/view", json={"token": tok})
        assert r.status_code == 200, r.text
        v = r.json()
        assert v["status"] == "ok" and v["action"] == "approve"
        assert v["job"]["title"] and v["coverNote"] and v["expiresAt"]
    assert (await db[AUTO_ITEMS].find_one({"_id": items[0]["_id"]}))["state"] == "waiting_approval"
    assert await db[AUTO_LINK_USES].count_documents({}) == 0
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 0


async def test_confirm_signed_out_once_then_used(client, outbox, db, make_client):
    uid, items = await waiting(client, outbox, db)
    tok = approvelink.make_token(uid, items[0]["_id"], "approve")
    anon = make_client()
    r = await anon.post(f"{LINK}/confirm", json={"token": tok})
    assert r.status_code == 200, r.text
    assert r.json() == {"state": "applied", "action": "approve"}
    assert not r.cookies and "set-cookie" not in r.headers  # no session is made
    assert (await anon.get("/api/auth/me")).status_code == 401
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 1
    used = await db[AUTO_LINK_USES].find_one({})
    assert used["user_id"] == uid and used["item_id"] == items[0]["_id"] and used["expires_at"]
    # reuse: refused, nothing more sent
    r = await anon.post(f"{LINK}/confirm", json={"token": tok})
    assert r.status_code == 410 and r.json()["error"]["code"] == "link_used"
    assert (await anon.post(f"{LINK}/view", json={"token": tok})).json()["status"] == "used"
    # a fresh link for the same (now sent) job: the job isn't waiting any more
    tok2 = approvelink.make_token(uid, items[0]["_id"], "skip")
    assert (await anon.post(f"{LINK}/view", json={"token": tok2})).json()["status"] == "done"
    r = await anon.post(f"{LINK}/confirm", json={"token": tok2})
    assert r.status_code == 410 and r.json()["error"]["code"] == "link_done"
    assert (await db[AUTO_ITEMS].find_one({"_id": items[0]["_id"]}))["state"] == "applied"
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 1


async def test_skip_link_signed_in_and_wrong_user(client, outbox, db, make_client):
    uid, items = await waiting(client, outbox, db)
    skip = approvelink.make_token(uid, items[1]["_id"], "skip")
    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    assert (await other.post(f"{LINK}/view", json={"token": skip})).json() == {"status": "wrong_user", "action": "skip"}
    r = await other.post(f"{LINK}/confirm", json={"token": skip})
    assert r.status_code == 403 and r.json()["error"]["code"] == "link_wrong_user"
    assert (await db[AUTO_ITEMS].find_one({"_id": items[1]["_id"]}))["state"] == "waiting_approval"
    # another person's item under a link signed for this person: not found
    ravi = (await db[USERS].find_one({"email": "ravi@example.com"}))["_id"]
    r = await other.post(f"{LINK}/confirm", json={"token": approvelink.make_token(ravi, items[1]["_id"], "skip")})
    assert r.status_code == 404 and r.json()["error"]["code"] == "link_invalid"
    # the right person, signed in: skipped, never sent
    r = await client.post(f"{LINK}/confirm", json={"token": skip})
    assert r.status_code == 200 and r.json()["state"] == "skipped"
    assert (await db[AUTO_ITEMS].find_one({"_id": items[1]["_id"]}))["state"] == "skipped"
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 0


async def test_expired_and_tampered_links_refused(client, outbox, db, make_client):
    uid, items = await waiting(client, outbox, db)
    anon = make_client()
    old = approvelink.make_token(uid, items[0]["_id"], "approve", at=now() - timedelta(hours=49))
    assert (await anon.post(f"{LINK}/view", json={"token": old})).json() == {"status": "expired", "action": "approve"}
    r = await anon.post(f"{LINK}/confirm", json={"token": old})
    assert r.status_code == 410 and r.json()["error"]["code"] == "link_expired"
    good = approvelink.make_token(uid, items[0]["_id"], "approve")
    body, sig = good.split(".")
    forged = approvelink.make_token(uid, items[1]["_id"], "approve").split(".")[0] + "." + sig
    r = await anon.post(f"{LINK}/confirm", json={"token": forged})
    assert r.status_code == 404 and r.json()["error"]["code"] == "link_invalid"
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 0
    assert await db[AUTO_LINK_USES].count_documents({}) == 0


async def test_confirm_is_rate_limited(client, outbox, db, make_client):
    anon = make_client()
    tok = approvelink.make_token("nobody", "nothing", "approve")
    codes = [(await anon.post(f"{LINK}/confirm", json={"token": tok})).status_code for _ in range(11)]
    assert codes[:10] == [404] * 10 and codes[10] == 429
    assert await db[RATE_EVENTS].count_documents({}) >= 10


async def test_failed_action_frees_the_link(client, outbox, db, make_client):
    from app.site import save_site

    uid, items = await waiting(client, outbox, db)
    tok = approvelink.make_token(uid, items[0]["_id"], "approve")
    await save_site(db, {"auto_apply": {"on": False}})
    anon = make_client()
    r = await anon.post(f"{LINK}/confirm", json={"token": tok})
    assert r.status_code == 409 and r.json()["error"]["code"] == "site_off"
    assert await db[AUTO_LINK_USES].count_documents({}) == 0  # nothing happened: the link still works later
    await save_site(db, {"auto_apply": {"on": True}})
    assert (await anon.post(f"{LINK}/confirm", json={"token": tok})).json()["state"] == "applied"


def _links(text: str) -> list[str]:
    return re.findall(r"https?://\S+/auto-apply/confirm#t=\S+", text)


async def test_daily_summary_carries_the_links(client, outbox, db, make_client):
    uid, items = await waiting(client, outbox, db)
    u = await db[USERS].find_one({"_id": uid})
    outbox.sent.clear()
    got = await summary.after_run(db, outbox, u, today(), weekly=False)
    assert got["daily"]
    mail = outbox.sent[-1]
    links = _links(mail.text)
    assert len(links) == 4  # Approve and Skip for each of the two
    assert "auto-apply/confirm#t=" in mail.html and "Confirm" in mail.text
    # the email's Skip link works (signed out)
    anon = make_client()
    skip = next(x for x in links if approvelink.read_token(x.split("#t=")[1])[1]["a"] == "skip")
    r = await anon.post(f"{LINK}/confirm", json={"token": skip.split("#t=")[1]})
    assert r.status_code == 200 and r.json()["state"] == "skipped"


async def test_weekly_digest_lists_jobs_with_links(client, outbox, db):
    uid, items = await waiting(client, outbox, db, mode="digest")
    u = await db[USERS].find_one({"_id": uid})
    w = await weekly.week(db, uid)
    outbox.sent.clear()
    assert await weekly.send_weekly(db, outbox, u, w)
    mail = outbox.sent[-1]
    assert len(_links(mail.text)) == 4
    assert "· Junior Data Analyst" not in mail.text  # the plain list is replaced by the one with links
    assert weekly._lines(w)[-1].startswith("· ")  # the in-app week still lists them
