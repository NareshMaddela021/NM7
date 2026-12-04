"""Nm7 Practice: code autosaves per problem and person; a pass marks it solved and counts today for the streak."""

from tests.conftest import signup


async def test_code_saves_and_a_pass_counts(client, outbox, make_client):
    await signup(client, outbox)
    r = await client.get("/api/me/coding/b001")
    assert r.status_code == 200 and r.json() == {"id": "b001", "code": "", "solved": False, "updatedAt": None}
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


async def test_bad_input_is_refused(client, outbox):
    await signup(client, outbox)
    assert (await client.get("/api/me/coding/bad id!")).status_code == 404
    assert (await client.put("/api/me/coding/b001", json={"code": "x" * 20001})).status_code == 422


async def test_signed_out_is_refused(client):
    assert (await client.get("/api/me/coding")).status_code == 401
