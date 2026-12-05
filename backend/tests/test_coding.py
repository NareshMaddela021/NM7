"""Nm7 Practice: code autosaves per problem and person; a pass marks it solved and counts today for the streak."""

from tests.conftest import signup


async def test_code_saves_and_a_pass_counts(client, outbox, make_client):
    await signup(client, outbox)
    r = await client.get("/api/me/coding/b001")
    blank = {"python": "", "javascript": "", "java": "", "cpp": ""}
    assert r.status_code == 200 and r.json() == {
        "id": "b001",
        "code": "",
        "codes": blank,
        "notes": "",
        "submissions": [],
        "solved": False,
        "updatedAt": None,
    }
    r = await client.put("/api/me/coding/b001", json={"code": "def add(a, b):\n    return a + b\n"})
    assert r.status_code == 200, r.text
    assert r.json()["solved"] is False and r.json()["code"].startswith("def add")
    mine = (await client.get("/api/me/coding")).json()
    assert mine["solved"] == [] and mine["days"] == [] and mine["goal"] == 10
    r = await client.put("/api/me/coding/b001", json={"passed": True})
    assert r.json()["solved"] is True and r.json()["code"].startswith("def add")  # code not sent is kept
    await client.put("/api/me/coding/b002", json={"code": "x", "passed": True})
    mine = (await client.get("/api/me/coding")).json()
    assert mine["solved"] == ["b001", "b002"] and mine["days"] == [mine["today"]] and mine["week"] == 2
    r = await client.put("/api/me/coding/b001", json={"code": "broken", "passed": False})
    assert r.json()["solved"] is True  # once solved, stays solved

    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    assert (await other.get("/api/me/coding")).json()["solved"] == []


async def test_code_per_language_notes_and_submissions(client, outbox):
    await signup(client, outbox)
    await client.put("/api/me/coding/b001", json={"code": "def f(): pass"})
    r = await client.put("/api/me/coding/b001", json={"code": "function f() {}", "lang": "javascript"})
    assert r.json()["codes"] == {"python": "def f(): pass", "javascript": "function f() {}", "java": "", "cpp": ""}
    assert r.json()["code"] == "def f(): pass"  # the Python code stays in "code" (older pages read it)
    r = await client.put("/api/me/coding/b001", json={"notes": "Use n % 2."})
    assert r.json()["notes"] == "Use n % 2." and r.json()["codes"]["javascript"] == "function f() {}"
    wrong = {"lang": "javascript", "verdict": "wrong", "passed": 2, "total": 5, "ms": 40}
    await client.put("/api/me/coding/b001", json={"submission": wrong})
    ok = {"lang": "python", "verdict": "accepted", "passed": 5, "total": 5, "ms": 30}
    r = await client.put("/api/me/coding/b001", json={"passed": True, "submission": ok})
    subs = r.json()["submissions"]
    assert [s["verdict"] for s in subs] == ["accepted", "wrong"] and subs[0]["at"] and subs[1]["total"] == 5
    assert r.json()["solved"] is True
    for _ in range(55):
        await client.put("/api/me/coding/b001", json={"submission": wrong})
    assert len((await client.get("/api/me/coding/b001")).json()["submissions"]) == 50
    assert (await client.put("/api/me/coding/b001", json={"code": "x", "lang": "ruby"})).status_code == 422
    bad = {**wrong, "verdict": "maybe"}
    assert (await client.put("/api/me/coding/b001", json={"submission": bad})).status_code == 422
    assert (await client.put("/api/me/coding/b001", json={"notes": "x" * 5001})).status_code == 422


async def test_bad_input_is_refused(client, outbox):
    await signup(client, outbox)
    assert (await client.get("/api/me/coding/bad id!")).status_code == 404
    assert (await client.put("/api/me/coding/b001", json={"code": "x" * 20001})).status_code == 422


async def test_signed_out_is_refused(client):
    assert (await client.get("/api/me/coding")).status_code == 401
