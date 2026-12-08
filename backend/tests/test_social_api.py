"""Share cards and friends (API, with MongoDB): a card made from my own solve, its public page and images (noindex),
deleted then 404, the public rate limit, owner only, the referral code on links with no reward for a sign-up, a
friend challenge (accepting makes friends, "You vs friend" after the friend's solve), friends' messaging rules
(both accept, only notes / reactions / cards / challenges, links refused, 20 cards a day, block), "People you may
know" from the same college, reports in Admin, the milestone prompt once, and DPDP: in "Download my data", erased on
both sides, in the retention schedule. The rules themselves are in tests/test_social_rules.py. Fake people only."""

import base64
import io
from datetime import timedelta

from PIL import Image

from app.core.db import (
    FRIEND_BLOCKS,
    FRIEND_CHALLENGES,
    FRIEND_MESSAGES,
    FRIENDSHIPS,
    MEMBERSHIPS,
    ORGANIZATIONS,
    REFERRAL_REWARDS,
    SHARE_CARD_IMAGES,
    SHARE_CARDS,
    SOCIAL_MARKS,
    SQUAD_BONUSES,
    SQUAD_CREDITS,
    USERS,
)
from app.core.time import now
from app.me.erase import erase_user_data
from app.seek.mock.engine import bank
from app.social import rules as S
from app.social import shares as SH
from app.trust import retention as R
from tests.conftest import signup

CODE = "def top_score(nums):\n    return max(nums)  # secret-solution-text"


def problem(level="easy", kind="coding"):
    rows = bank()["sqlProblems" if kind == "sql" else "codingProblems"]
    return next(p["id"] for p in rows if p["level"] == level)


async def solve(client, pid, lang="python"):
    sub = {"lang": lang, "verdict": "accepted", "passed": 4, "total": 4, "ms": 900}
    r = await client.put(f"/api/me/coding/{pid}", json={"lang": lang, "code": CODE, "passed": True, "submission": sub})
    assert r.status_code == 200, r.text


async def card(client, **kw):
    body = {"kind": "solve", "item": problem(), "title": "Top score of the series", "theme": "night", **kw}
    r = await client.post("/api/me/shares", json=body)
    assert r.status_code == 201, r.text
    return r.json()


async def two(make_client, outbox):
    a, b = make_client(), make_client()
    ua = await signup(a, outbox, email="asha@example.com", name="Asha Rao")
    ub = await signup(b, outbox, email="ravi@example.com", name="Ravi Kumar")
    return a, ua["id"], b, ub["id"]


async def friends(a, b, uid_a, uid_b):
    assert (await a.post("/api/me/friends/requests", json={"userId": uid_b})).json()["status"] == "pending"
    assert (await b.post(f"/api/me/friends/requests/{uid_a}/accept")).json()["status"] == "accepted"


def jpeg_with_exif() -> str:
    img = Image.new("RGB", (500, 500), (30, 90, 160))
    exif = Image.Exif()
    exif[0x010F] = "FakeCam"
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif.tobytes())
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


# ---------- share cards ----------


async def test_share_card_public_page_image_then_deleted_404(client, outbox, db):
    await signup(client, outbox, name="Asha Rao")
    pid = problem()
    await solve(client, pid)
    c = await card(client)
    code = c["code"]
    assert S.CODE_RE.match(code)
    assert c["action"].startswith("Solved Top score of the series (Easy)")
    assert "?ref=" in c["url"] and c["square"] == f"/s/{code}/square.png" and c["message"]
    doc = await db[SHARE_CARDS].find_one({"_id": code})
    assert CODE not in str(doc) and "secret-solution-text" not in str(doc)  # never code or answers

    r = await client.get(f"/api/public/s/{code}")
    assert r.status_code == 200 and r.headers["x-robots-tag"].startswith("noindex")
    page = r.json()
    assert page["name"] == "Asha Rao" and page["problem"] == f"/me/practice/coding/{pid}" and page["ref"]
    assert "secret-solution-text" not in r.text
    for size, dims in (("square", (1080, 1080)), ("tall", (1080, 1920))):
        img = await client.get(f"/api/public/s/{code}/{size}.png")
        assert img.status_code == 200 and img.headers["content-type"] == "image/png"
        assert img.headers["x-robots-tag"].startswith("noindex")
        assert Image.open(io.BytesIO(img.content)).size == dims
    assert await db[SHARE_CARD_IMAGES].count_documents({"code": code}) == 2  # drawn once, cached
    prev = await client.get(f"/api/public/s/{code}/preview")
    assert prev.status_code == 200 and f"/s/{code}/square.png" in prev.text and "noindex, nofollow" in prev.text
    assert (await client.get(f"/api/public/s/{code}/huge.png")).status_code == 404

    assert (await client.delete(f"/api/me/shares/{code}")).status_code == 204
    assert (await client.get(f"/api/public/s/{code}")).status_code == 404
    assert (await client.get(f"/api/public/s/{code}/square.png")).status_code == 404
    assert (await client.get(f"/api/public/s/{code}/preview")).status_code == 404
    assert await db[SHARE_CARD_IMAGES].count_documents({"code": code}) == 0
    assert (await client.get("/api/me/shares")).json() == []


async def test_a_card_is_only_about_what_i_did(client, outbox):
    assert (await client.post("/api/me/shares", json={"kind": "streak"})).status_code == 401
    await signup(client, outbox)
    r = await client.post("/api/me/shares", json={"kind": "solve", "item": problem()})
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_solved"
    r = await client.post("/api/me/shares", json={"kind": "streak"})
    assert r.status_code == 409  # no activity yet
    r = await client.post("/api/me/shares", json={"kind": "daily"})
    assert r.status_code == 409
    r = await client.post("/api/me/shares", json={"kind": "milestone", "item": "streak100"})
    assert r.status_code == 404
    await solve(client, problem())
    r = await client.post("/api/me/shares", json={"kind": "solve", "item": problem(), "code": CODE})
    assert r.status_code == 422  # nothing but the card's own fields
    r = await client.post("/api/me/shares", json={"kind": "solve", "item": problem(), "title": "see example.com"})
    assert r.status_code == 201 and "example.com" not in r.json()["action"]  # a title with a link is dropped
    s = await card(client, kind="streak")
    assert s["action"] == "1-day practice streak, and counting"


async def test_shares_are_owner_only(make_client, outbox, db):
    a, uid_a, b, uid_b = await two(make_client, outbox)
    await solve(a, problem())
    c = await card(a)
    assert (await b.delete(f"/api/me/shares/{c['code']}")).status_code == 404
    assert await db[SHARE_CARDS].find_one({"_id": c["code"]})
    assert (await b.get("/api/me/shares")).json() == []
    assert [x["code"] for x in (await a.get("/api/me/shares")).json()] == [c["code"]]


async def test_photo_just_for_one_card_is_clean_and_goes_with_it(client, outbox, db):
    await signup(client, outbox)
    await solve(client, problem())
    c = await card(client, photo="upload", image=jpeg_with_exif(), showCollege=True)
    doc = await db[SHARE_CARDS].find_one({"_id": c["code"]})
    raw = bytes(doc["photo"])
    img = Image.open(io.BytesIO(raw))
    assert img.format == "WEBP" and not dict(img.getexif()) and b"FakeCam" not in raw
    assert doc["college"] is None  # ticked, but no college joined: nothing to show
    png = await client.get(f"/api/public/s/{c['code']}/square.png")
    assert png.status_code == 200
    await client.delete(f"/api/me/shares/{c['code']}")
    assert await db[SHARE_CARDS].count_documents({}) == 0 and await db[SHARE_CARD_IMAGES].count_documents({}) == 0


async def test_the_college_shows_only_when_ticked(client, outbox, db):
    me = await signup(client, outbox)
    await db[ORGANIZATIONS].insert_one(
        {"_id": "org-fake", "type": "college", "name": "Fake Engineering College", "status": "active"}
    )
    await db[MEMBERSHIPS].insert_one(
        {
            "_id": "m-fake",
            "user_id": me["id"],
            "org_id": "org-fake",
            "group_id": "g1",
            "left_at": None,
            "consent": {"given": True},
            "approval": "approved",
        }
    )
    await solve(client, problem())
    off = await card(client)
    on = await card(client, showCollege=True)
    assert (await db[SHARE_CARDS].find_one({"_id": off["code"]}))["college"] is None
    assert (await db[SHARE_CARDS].find_one({"_id": on["code"]}))["college"] == "Fake Engineering College"


async def test_public_pages_are_rate_limited(client, outbox, monkeypatch):
    await signup(client, outbox)
    await solve(client, problem())
    c = await card(client)
    monkeypatch.setattr(SH, "PAGE_RULES", [(2, timedelta(hours=1))])
    monkeypatch.setattr(SH, "IMAGE_RULES", [(1, timedelta(hours=1))])
    assert (await client.get(f"/api/public/s/{c['code']}")).status_code == 200
    assert (await client.get(f"/api/public/s/{c['code']}")).status_code == 200
    assert (await client.get(f"/api/public/s/{c['code']}")).status_code == 429
    assert (await client.get(f"/api/public/s/{c['code']}/square.png")).status_code == 200
    assert (await client.get(f"/api/public/s/{c['code']}/square.png")).status_code == 429


async def test_links_carry_the_referral_code_with_no_new_reward(make_client, outbox, db):
    a = make_client()
    ua = await signup(a, outbox, email="asha@example.com", name="Asha Rao")
    await solve(a, problem())
    c = await card(a)
    ref = c["url"].split("?ref=", 1)[1]
    assert ref == (await db[USERS].find_one({"_id": ua["id"]}))["referral_code"]
    b = make_client()
    ub = await signup(b, outbox, email="ravi@example.com", name="Ravi Kumar", ref=ref)
    assert (await db[USERS].find_one({"_id": ub["id"]}))["referred_by"] == ua["id"]  # counts like a Squad invite
    for coll in (REFERRAL_REWARDS, SQUAD_CREDITS, SQUAD_BONUSES):
        assert await db[coll].count_documents({}) == 0  # nothing given for a sign-up


async def test_milestones_are_offered_once(client, outbox, db):
    me = await signup(client, outbox)
    await solve(client, problem("hard"))  # the first Hard problem
    assert await db[SOCIAL_MARKS].find_one({"_id": f"{me['id']}:m:first_hard"})
    r = (await client.get("/api/me/shares/prompt")).json()
    assert r["milestone"] == {"key": "first_hard", "text": "Solved my first Hard problem"}
    assert (await client.get("/api/me/shares/prompt")).json()["milestone"] is None
    await solve(client, problem("hard"))  # again: no second milestone
    assert await db[SOCIAL_MARKS].count_documents({"user_id": me["id"], "kind": "milestone"}) == 1
    c = await card(client, kind="milestone", item="first_hard", title=None)
    assert c["action"] == "Solved my first Hard problem"


# ---------- challenges ----------


async def test_challenge_accept_makes_friends_and_you_vs_friend(make_client, outbox, db):
    a, uid_a, b, uid_b = await two(make_client, outbox)
    pid = problem()
    r = await a.post("/api/me/challenges", json={"problemId": pid, "title": "Top score of the series"})
    assert r.status_code == 404  # solve it first
    await solve(a, pid)
    ch = (await a.post("/api/me/challenges", json={"problemId": pid, "title": "Top score of the series"})).json()
    code = ch["code"]
    assert f"/me/challenge/{code}?ref=" in ch["url"]
    view = (await b.get(f"/api/me/challenges/{code}")).json()
    assert view["from"]["name"] == "Asha Rao" and not view["accepted"] and not view["mine"]
    assert view["problem"]["path"] == f"/me/practice/coding/{pid}"
    assert not await db[FRIENDSHIPS].find_one({"_id": S.pair_id(uid_a, uid_b)})
    acc = (await b.post(f"/api/me/challenges/{code}/accept")).json()
    assert acc == {"friends": True, "path": f"/me/practice/coding/{pid}"}
    f = await db[FRIENDSHIPS].find_one({"_id": S.pair_id(uid_a, uid_b)})
    assert f["status"] == "accepted" and f["via"] == "challenge"
    assert (await a.post(f"/api/me/challenges/{code}/accept")).status_code == 409  # not my own
    before = (await a.get(f"/api/me/challenges/{code}")).json()["vs"]
    assert before[0]["done"] is False and before[0]["you"]["total"] == 4
    await solve(b, pid)
    vs_a = (await a.get(f"/api/me/challenges/{code}")).json()["vs"]
    vs_b = (await b.get(f"/api/me/challenges/{code}")).json()["vs"]
    assert vs_a[0]["done"] and vs_a[0]["them"]["passed"] == 4 and vs_a[0]["friend"]["name"] == "Ravi Kumar"
    assert vs_b[0]["friend"]["name"] == "Asha Rao" and vs_b[0]["you"]["total"] == 4


# ---------- friends ----------


async def test_friends_both_accept_and_can_send_only_what_is_allowed(make_client, outbox, db):
    a, uid_a, b, uid_b = await two(make_client, outbox)
    url = f"/api/me/friends/{uid_b}/messages"
    assert (await a.post("/api/me/friends/requests", json={"userId": uid_b})).json()["status"] == "pending"
    assert (await a.post(url, json={"kind": "note", "text": "hi"})).status_code == 404  # not friends yet
    assert (await a.post(f"/api/me/friends/requests/{uid_b}/accept")).status_code == 409  # only Ravi can say yes
    assert (await b.post(f"/api/me/friends/requests/{uid_a}/accept")).status_code == 200
    ok = await a.post(url, json={"kind": "note", "text": "Well done on the streak!"})
    assert ok.status_code == 201 and ok.json()["text"] == "Well done on the streak!"
    for text in ("see example.com", "https://x.y/z", "www.site.in", "mail ravi@example.in", "example dot com"):
        r = await a.post(url, json={"kind": "note", "text": text})
        assert r.status_code == 422 and r.json()["error"]["code"] == "no_links", text
    r = await a.post(url, json={"kind": "note", "text": "a" * 201})
    assert r.status_code == 422 and r.json()["error"]["code"] == "too_long"
    assert (await a.post(url, json={"kind": "note", "text": "a" * 200})).status_code == 201
    assert (
        await a.post(url, json={"kind": "note", "text": "hi", "file": "data:image/png;base64,AA"})
    ).status_code == 422
    assert (await a.post(url, json={"kind": "photo"})).status_code == 422
    assert (await a.post(url, json={"kind": "reaction", "reaction": "fire"})).status_code == 201
    assert (await a.post(url, json={"kind": "reaction", "reaction": "heart"})).status_code == 422
    assert (await a.post(url, json={"kind": "card", "share": "abcd2345"})).status_code == 404  # not my card
    await solve(a, problem())
    c = await card(a)
    sent = await a.post(url, json={"kind": "card", "share": c["code"]})
    assert sent.status_code == 201 and sent.json()["card"]["code"] == c["code"]
    # unread badge, then read
    assert (await b.get("/api/me/friends/unread")).json()["unread"] == 4
    msgs = (await b.get(f"/api/me/friends/{uid_a}/messages")).json()["messages"]
    assert [m["kind"] for m in msgs] == ["note", "note", "reaction", "card"] and not any(m["mine"] for m in msgs)
    assert (await b.get("/api/me/friends/unread")).json()["unread"] == 0
    over = await b.get("/api/me/friends")
    assert over.json()["friends"][0]["name"] == "Asha Rao" and over.json()["noteMax"] == 200


async def test_twenty_cards_a_day(make_client, outbox, db):
    a, uid_a, b, uid_b = await two(make_client, outbox)
    await friends(a, b, uid_a, uid_b)
    await solve(a, problem())
    c = await card(a)
    t = now()
    await db[SOCIAL_MARKS].insert_one(
        {
            "_id": S.cards_key(uid_a, t),
            "user_id": uid_a,
            "kind": "cards",
            "n": 19,
            "day": "x",
            "created_at": t,
            "expires_at": t + timedelta(days=3),
        }
    )
    url = f"/api/me/friends/{uid_b}/messages"
    assert (await a.post(url, json={"kind": "card", "share": c["code"]})).status_code == 201  # the 20th
    r = await a.post(url, json={"kind": "card", "share": c["code"]})
    assert r.status_code == 429 and r.json()["error"]["code"] == "card_limit"
    assert (await a.get("/api/me/friends")).json()["cardsLeftToday"] == 0
    assert (await a.post(url, json={"kind": "note", "text": "notes still go"})).status_code == 201


async def test_block_stops_messages_requests_and_suggestions(make_client, outbox, db):
    a, uid_a, b, uid_b = await two(make_client, outbox)
    await friends(a, b, uid_a, uid_b)
    await a.post(f"/api/me/friends/{uid_b}/messages", json={"kind": "note", "text": "hello"})
    assert (await b.post(f"/api/me/friends/{uid_a}/block")).json()["blocked"] is True
    assert not await db[FRIENDSHIPS].find_one({"_id": S.pair_id(uid_a, uid_b)})
    assert await db[FRIEND_MESSAGES].count_documents({}) == 0
    assert (await a.post(f"/api/me/friends/{uid_b}/messages", json={"kind": "note", "text": "hi"})).status_code == 404
    assert (await a.post("/api/me/friends/requests", json={"userId": uid_b})).status_code == 404
    assert (await b.post("/api/me/friends/requests", json={"userId": uid_a})).status_code == 404
    assert (await b.get("/api/me/friends")).json()["blocked"][0]["id"] == uid_a
    assert (await b.delete(f"/api/me/friends/blocks/{uid_a}")).status_code == 204
    assert (await a.post("/api/me/friends/requests", json={"userId": uid_b})).json()["status"] == "pending"


async def test_people_you_may_know_are_from_my_college(make_client, outbox, db):
    a, uid_a, b, uid_b = await two(make_client, outbox)
    c = make_client()
    uid_c = (await signup(c, outbox, email="kiran@example.com", name="Kiran Das"))["id"]
    await db[ORGANIZATIONS].insert_many(
        [
            {"_id": "org-1", "type": "college", "name": "Fake College", "status": "active"},
            {"_id": "org-2", "type": "college", "name": "Other College", "status": "active"},
        ]
    )
    for i, (uid, org) in enumerate(((uid_a, "org-1"), (uid_b, "org-1"), (uid_c, "org-2"))):
        await db[MEMBERSHIPS].insert_one(
            {
                "_id": f"m{i}",
                "user_id": uid,
                "org_id": org,
                "group_id": f"g-{org}",
                "left_at": None,
                "consent": {"given": True},
                "approval": "approved",
            }
        )
    sug = (await a.get("/api/me/friends")).json()["suggestions"]
    assert (
        [s["id"] for s in sug] == [uid_b]
        and sug[0]["why"] == "Same college"
        and set(sug[0]) == {"id", "name", "initials", "why"}
    )
    await b.put("/api/me/friends/settings", json={"emailNudges": True, "hidden": True})
    assert (await a.get("/api/me/friends")).json()["suggestions"] == []


async def test_report_is_seen_by_admin(make_client, outbox, db, admin_client):
    a, uid_a, b, uid_b = await two(make_client, outbox)
    await friends(a, b, uid_a, uid_b)
    await b.post(f"/api/me/friends/{uid_a}/messages", json={"kind": "note", "text": "rude words here"})
    r = await a.post(f"/api/me/friends/{uid_b}/report", json={"reason": "harassment", "note": "Keeps sending this"})
    assert r.status_code == 201 and r.json()["blocked"] is False
    owner = await admin_client("owner")
    rows = (await owner.get("/api/admin/friend-reports")).json()
    assert len(rows) == 1 and rows[0]["about"]["name"] == "Ravi Kumar" and rows[0]["from"]["name"] == "Asha Rao"
    assert rows[0]["messages"][0]["text"] == "rude words here"
    assert (
        await owner.post(f"/api/admin/friend-reports/{rows[0]['id']}/resolve", json={"action": "done"})
    ).status_code == 200
    assert (await owner.get("/api/admin/friend-reports")).json() == []
    assert (await a.get("/api/admin/friend-reports")).status_code in (401, 403)


async def test_export_erase_and_retention(make_client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    a, uid_a, b, uid_b = await two(make_client, outbox)
    await friends(a, b, uid_a, uid_b)
    await solve(a, problem())
    c = await card(a, photo="upload", image=jpeg_with_exif())
    await a.post(f"/api/me/friends/{uid_b}/messages", json={"kind": "note", "text": "hello"})
    await b.post(f"/api/me/friends/{uid_a}/messages", json={"kind": "reaction", "reaction": "clap"})
    ch = (await a.post("/api/me/challenges", json={"problemId": problem()})).json()
    await b.post(f"/api/me/challenges/{ch['code']}/accept")
    await a.post(f"/api/me/friends/{uid_b}/report", json={"reason": "spam"})
    exp = (await a.get("/api/me/data-export")).json()
    assert exp["shareCards"]["cards"][0]["code"] == c["code"] and exp["shareCards"]["cards"][0]["photoAddedForThisCard"]
    assert exp["shareCards"]["cards"][0]["photo"] == "upload"  # how the card was made, never the image itself
    assert exp["friends"]["friends"][0]["name"] == "Ravi Kumar"
    assert {m["kind"] for m in exp["friends"]["messages"]} == {"note", "reaction"}
    assert (
        exp["friends"]["reportsMade"][0]["reason"] == "spam" and exp["friends"]["challenges"][0]["code"] == ch["code"]
    )
    keys = {x["key"] for x in await R.schedule(db)}
    assert {
        "share_cards",
        "share_card_images",
        "share_milestones",
        "friendships",
        "friend_messages",
        "friend_blocks",
        "friend_reports",
        "friend_challenges",
    } <= keys

    out = await erase_user_data(db, uid_a)
    assert out["share_cards"] == 1
    assert await db[SHARE_CARDS].count_documents({}) == 0 and await db[SHARE_CARD_IMAGES].count_documents({}) == 0
    assert await db[FRIENDSHIPS].count_documents({"users": uid_a}) == 0
    assert await db[FRIEND_MESSAGES].count_documents({}) == 0  # both sides' messages
    assert await db[FRIEND_CHALLENGES].count_documents({}) == 0
    assert await db[FRIEND_BLOCKS].count_documents({"$or": [{"blocker": uid_a}, {"blocked": uid_a}]}) == 0
    assert (await b.get("/api/me/friends")).json()["friends"] == []  # gone from Ravi's side too
