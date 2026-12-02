"""Code playground STEP A: saved snippets (consent, limits, versions, share link, fork, retention, erase)."""

from datetime import timedelta

from app.core.db import PLAYGROUND_SNIPPETS, USERS
from app.core.time import now
from app.me.erase import erase_user_data
from app.playground import snippets as P
from app.trust import consent as C
from app.trust import retention as R
from tests.conftest import signup

BASE = "/api/me/playground/snippets"
WEB = [{"name": "index.html", "text": "<h1>Hi</h1>"}, {"name": "style.css", "text": "h1{color:red}"}]


async def _first(client, **over):
    body = {"title": "My page", "language": "web", "files": WEB, "consent": True, **over}
    return await client.post(BASE, json=body)


async def test_needs_sign_in_and_consent(client, outbox, db):
    assert (await client.get(BASE)).status_code == 401
    await signup(client, outbox)
    r = (await client.get(BASE)).json()
    assert r["items"] == [] and r["consent"]["granted"] is False and "365 days" in r["consent"]["text"]
    r = await _first(client, consent=False)
    assert r.status_code == 400 and r.json()["error"]["code"] == "consent_needed"
    r = await _first(client)
    assert r.status_code == 200, r.text
    item = r.json()["item"]
    assert item["title"] == "My page" and item["language"] == "web" and item["files"] == WEB
    assert item["versions"][0]["n"] == 1 and item["shared"] is False and item["shareToken"] is None
    assert (await client.get(BASE)).json()["consent"]["granted"] is True
    # consent given before: the next save needs no tick
    r = await client.post(BASE, json={"language": "python", "files": [{"name": "main.py", "text": "print(1)"}]})
    assert r.status_code == 200 and r.json()["item"]["title"] == "Untitled python"


async def test_limits(client, outbox, db, monkeypatch):
    await signup(client, outbox)
    assert (await _first(client, language="cobol")).json()["error"]["code"] == "language"
    bad = [{"name": "../x.js", "text": ""}]
    assert (await _first(client, files=bad)).json()["error"]["code"] == "file_name"
    twice = [{"name": "a.js", "text": ""}, {"name": "A.js", "text": ""}]
    assert (await _first(client, files=twice)).json()["error"]["code"] == "file_name"
    big = [{"name": "a.js", "text": "x" * 60_000}, {"name": "b.js", "text": "y" * 60_000}]
    assert (await _first(client, files=big)).status_code == 413
    many = [{"name": f"f{i}.js", "text": ""} for i in range(P.FILES + 1)]
    assert (await _first(client, files=many)).status_code == 422
    monkeypatch.setattr(P, "MAX", 2)
    assert (await _first(client)).status_code == 200
    assert (await _first(client)).status_code == 200
    assert (await _first(client)).json()["error"]["code"] == "too_many"


async def test_autosave_versions_and_only_mine(client, make_client, outbox, db, monkeypatch):
    await signup(client, outbox)
    sid = (await _first(client)).json()["item"]["id"]
    files2 = [{"name": "index.html", "text": "<h1>Two</h1>"}]
    r = await client.put(f"{BASE}/{sid}", json={"files": files2})  # an autosave: no new version
    assert r.status_code == 200 and r.json()["item"]["files"] == files2 and len(r.json()["item"]["versions"]) == 1
    monkeypatch.setattr(P, "VERSIONS", 3)
    for i in range(4):
        r = await client.put(
            f"{BASE}/{sid}", json={"files": [{"name": "index.html", "text": f"v{i}"}], "snapshot": True}
        )
    vs = r.json()["item"]["versions"]
    assert [v["n"] for v in vs] == [5, 4, 3]  # newest first, the oldest dropped
    v = (await client.get(f"{BASE}/{sid}/versions/3")).json()
    assert v["files"] == [{"name": "index.html", "text": "v1"}]
    assert (await client.get(f"{BASE}/{sid}/versions/1")).status_code == 404
    # someone else can't read, change, share or delete it
    other = make_client()
    await signup(other, outbox, email="ravi@example.com")
    assert (await other.get(f"{BASE}/{sid}")).status_code == 404
    assert (await other.put(f"{BASE}/{sid}", json={"files": files2})).status_code == 404
    assert (await other.post(f"{BASE}/{sid}/share", json={"on": True})).status_code == 404
    await other.delete(f"{BASE}/{sid}")
    assert (await client.get(f"{BASE}/{sid}")).status_code == 200
    assert (await client.delete(f"{BASE}/{sid}")).json() == {"deleted": True}
    assert (await client.get(f"{BASE}/{sid}")).status_code == 404


async def test_share_link_read_only_and_fork(client, make_client, outbox, db):
    await signup(client, outbox)
    sid = (await _first(client)).json()["item"]["id"]
    token = (await client.post(f"{BASE}/{sid}/share", json={"on": True})).json()["item"]["shareToken"]
    assert token and len(token) >= 16
    anon = make_client()
    r = (await anon.get(f"/api/public/playground/{token}")).json()
    assert r["title"] == "My page" and r["files"] == WEB and "user_id" not in r and "id" not in r
    assert (await anon.get("/api/public/playground/not-a-real-token-at-all")).status_code == 404
    # a signed-in visitor forks it (their own consent), the owner's copy is untouched
    await signup(anon, outbox, email="ravi@example.com")
    assert (await anon.post("/api/me/playground/fork", json={"token": token})).json()["error"][
        "code"
    ] == "consent_needed"
    r = await anon.post("/api/me/playground/fork", json={"token": token, "consent": True})
    copy = r.json()["item"]
    assert copy["title"] == "Copy of My page" and copy["files"] == WEB and copy["id"] != sid and not copy["shared"]
    # someone else's snippet can't be forked by its id, only by its link
    assert (await anon.post("/api/me/playground/fork", json={"id": sid})).status_code == 404
    # turning the link off stops it; turning it on again makes a new one
    await client.post(f"{BASE}/{sid}/share", json={"on": False})
    assert (await anon.get(f"/api/public/playground/{token}")).status_code == 404
    token2 = (await client.post(f"{BASE}/{sid}/share", json={"on": True})).json()["item"]["shareToken"]
    assert token2 != token


async def test_retention_withdraw_and_erase(client, outbox, db):
    await signup(client, outbox)
    uid = (await db[USERS].find_one({"email": "sai@example.com"}))["_id"]
    await _first(client)
    await _first(client)
    dt = R.TYPES["playground_snippets"]
    assert dt.purpose == P.PURPOSE and dt.days == 365 and dt.field == "updated_at"
    # the daily job removes a snippet a year after its last change
    await db[PLAYGROUND_SNIPPETS].update_one({}, {"$set": {"updated_at": now() - timedelta(days=400)}})
    assert await R.clean_type(db, dt, 365, now()) == 1
    assert await db[PLAYGROUND_SNIPPETS].count_documents({"user_id": uid}) == 1
    # taking the consent back deletes the rest now
    await C.withdraw(db, uid, P.PURPOSE)
    assert await db[PLAYGROUND_SNIPPETS].count_documents({"user_id": uid}) == 0
    # and erasing the account removes them too
    await _first(client)
    await erase_user_data(db, uid)
    assert await db[PLAYGROUND_SNIPPETS].count_documents({"user_id": uid}) == 0
