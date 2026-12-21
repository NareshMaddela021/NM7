"""Discuss tab on coding questions (app/discuss/router.py): list, post, reply, report, hiding after 3 reports, the
rate limit, sign-in, and erase with the account. Needs MongoDB (CI). Made-up people only."""

from app.core.db import DISCUSS_POSTS, USERS
from app.me.erase import erase_user_data
from tests.conftest import signup

Q = "practice:two-sum"
URL = f"/api/me/discuss/{Q}"


async def person(make_client, outbox, email, name):
    c = make_client()
    await signup(c, outbox, email=email, name=name)
    return c


async def say(c, text, parent=None, qid=Q):
    r = await c.post(f"/api/me/discuss/{qid}", json={"text": text, "parent": parent})
    assert r.status_code == 200, r.text
    return r.json()["post"]


async def test_empty_post_and_view(make_client, outbox):
    asha = await person(make_client, outbox, "asha@example.com", "Asha Rao")
    r = await asha.get(URL)
    assert r.status_code == 200 and r.json() == {"posts": []}
    p = await say(asha, "  Why does a hash map help here?  ")
    assert p["text"] == "Why does a hash map help here?" and p["parent"] is None
    assert p["name"] == "Asha" and p["mine"] is True and p["reported"] is False and isinstance(p["at"], int)
    assert set(p) == {"id", "parent", "name", "text", "at", "mine", "reported"}
    ravi = await person(make_client, outbox, "ravi@example.com", "Ravi Kumar")
    posts = (await ravi.get(URL)).json()["posts"]
    assert len(posts) == 1 and posts[0]["mine"] is False and posts[0]["replies"] == []
    assert "asha@example.com" not in str(posts)
    assert (await ravi.get("/api/me/discuss/dsa:other")).json() == {"posts": []}  # threads are per question


async def test_newest_first_replies_oldest_first(make_client, outbox):
    asha = await person(make_client, outbox, "asha@example.com", "Asha Rao")
    ravi = await person(make_client, outbox, "ravi@example.com", "Ravi Kumar")
    first = await say(asha, "First question")
    second = await say(ravi, "Second question")
    r1 = await say(ravi, "Reply one", first["id"])
    r2 = await say(asha, "Reply two", first["id"])
    r3 = await say(asha, "Reply to a reply", r1["id"])  # attaches to the top-level post
    assert r1["parent"] == first["id"] and r3["parent"] == first["id"]
    posts = (await asha.get(URL)).json()["posts"]
    assert [p["id"] for p in posts] == [second["id"], first["id"]]
    assert [p["id"] for p in posts[1]["replies"]] == [r1["id"], r2["id"], r3["id"]]
    assert posts[1]["replies"][0]["name"] == "Ravi" and posts[1]["replies"][0]["mine"] is False
    assert posts[1]["replies"][1]["mine"] is True and posts[0]["replies"] == []


async def test_validation_and_parent_checks(make_client, outbox):
    asha = await person(make_client, outbox, "asha@example.com", "Asha Rao")
    for text in ("", "    ", "x" * 2001):
        r = await asha.post(URL, json={"text": text})
        assert r.status_code == 422, text
    assert (await asha.post(URL, json={})).status_code == 422
    assert (await say(asha, "x" * 2000))["text"] == "x" * 2000
    for bad in ("java:abc", "practice:", "practice:a/b", "practice:" + "a" * 81, "nothing"):
        assert (await asha.get(f"/api/me/discuss/{bad}")).status_code in (400, 404), bad
        assert (await asha.post(f"/api/me/discuss/{bad}", json={"text": "hi"})).status_code in (400, 404), bad
    assert (await asha.get("/api/me/discuss/java:abc")).status_code == 400
    assert (await asha.post("/api/me/discuss/sql:x y", json={"text": "hi"})).status_code == 400
    r = await asha.post(URL, json={"text": "hi", "parent": "no-such-post"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "bad_parent"
    other = await say(asha, "On another question", qid="dsa:dsa-2-3-1")
    r = await asha.post(URL, json={"text": "hi", "parent": other["id"]})  # a post of a different question
    assert r.status_code == 400


async def test_report_idempotent_and_own_post(make_client, outbox, db):
    asha = await person(make_client, outbox, "asha@example.com", "Asha Rao")
    ravi = await person(make_client, outbox, "ravi@example.com", "Ravi Kumar")
    p = await say(asha, "Look at my code")
    r = await asha.post(f"/api/me/discuss/posts/{p['id']}/report", json={})
    assert r.status_code == 400 and r.json()["error"]["code"] == "own_post"
    for _ in range(2):
        r = await ravi.post(f"/api/me/discuss/posts/{p['id']}/report", json={"reason": "Spam"})
        assert r.status_code == 200 and r.json() == {"ok": True}
    doc = await db[DISCUSS_POSTS].find_one({"_id": p["id"]})
    assert len(doc["reports"]) == 1 and len(doc["report_reasons"]) == 1 and doc["report_reasons"][0]["reason"] == "Spam"
    assert (await ravi.get(URL)).json()["posts"][0]["reported"] is True
    assert (await asha.get(URL)).json()["posts"][0]["reported"] is False
    assert (await ravi.post(f"/api/me/discuss/posts/{p['id']}/report")).status_code == 200  # no body is fine
    r = await ravi.post(f"/api/me/discuss/posts/{p['id']}/report", json={"reason": "x" * 301})
    assert r.status_code == 422
    assert (await ravi.post("/api/me/discuss/posts/nope/report", json={})).status_code == 404


async def test_hidden_after_three_reports(make_client, outbox):
    asha = await person(make_client, outbox, "asha@example.com", "Asha Rao")
    p = await say(asha, "Rude post")
    keep = await say(asha, "Fine post")
    reply = await say(asha, "Reply under the rude post", p["id"])
    others = [await person(make_client, outbox, f"r{i}@example.com", f"Reader {i}") for i in range(3)]
    for i, c in enumerate(others):
        assert (await c.post(f"/api/me/discuss/posts/{p['id']}/report", json={})).status_code == 200
        ids = [x["id"] for x in (await c.get(URL)).json()["posts"]]
        assert (p["id"] in ids) is (i < 2)  # hidden once 3 different people reported it
    for c in others:
        posts = (await c.get(URL)).json()["posts"]
        assert [x["id"] for x in posts] == [keep["id"]]
    mine = (await asha.get(URL)).json()["posts"]  # the author still sees it, with its replies
    assert {x["id"] for x in mine} == {p["id"], keep["id"]}
    assert [r["id"] for x in mine if x["id"] == p["id"] for r in x["replies"]] == [reply["id"]]


async def test_signed_in_only(client):
    assert (await client.get(URL)).status_code == 401
    assert (await client.post(URL, json={"text": "hi"})).status_code == 401
    assert (await client.post("/api/me/discuss/posts/x/report", json={})).status_code == 401


async def test_rate_limit(make_client, outbox):
    asha = await person(make_client, outbox, "asha@example.com", "Asha Rao")
    for i in range(10):
        await say(asha, f"Post {i}")
    r = await asha.post(URL, json={"text": "One too many"})
    assert r.status_code == 429 and r.json()["error"]["code"] == "rate_limited"
    assert "10 minutes" in r.json()["error"]["message"]
    assert len((await asha.get(URL)).json()["posts"]) == 10


async def test_erased_with_the_account(make_client, outbox, db):
    asha = await person(make_client, outbox, "asha@example.com", "Asha Rao")
    ravi = await person(make_client, outbox, "ravi@example.com", "Ravi Kumar")
    p = await say(asha, "My question")
    q = await say(ravi, "Ravi's question")
    await asha.post(f"/api/me/discuss/posts/{q['id']}/report", json={"reason": "Off topic"})
    uid = (await db[USERS].find_one({"email_lc": "asha@example.com"}))["_id"]
    out = await erase_user_data(db, uid)
    assert out["discuss_posts"] == 1 and await db[DISCUSS_POSTS].find_one({"_id": p["id"]}) is None
    doc = await db[DISCUSS_POSTS].find_one({"_id": q["id"]})
    assert doc["reports"] == [] and doc["report_reasons"] == []
