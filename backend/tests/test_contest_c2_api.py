"""Contest PR C2 (API, needs MongoDB: runs in CI): the Aptitude Sprint and SQL Challenge pages against small fake
contests stored by the test (contest problems never live in the repository). Nothing of the questions before the
start; registered people only while live; a Sprint answer is saved without saying whether it is right, the latest one
counts and finishing locks the sheet; SQL is judged on the server (a wrong result counted, an error free), Run shows
only the sample rows; the server-held timer refuses late work; practise-after submits are stored but never counted;
honesty counts are warnings only. Fake people and data."""

from datetime import timedelta

import pytest

from app.contests import c2_router as CR
from app.core.db import CONTEST_PROBLEMS, CONTEST_REGISTRATIONS, CONTEST_SUBMISSIONS, CONTESTS
from tests.conftest import signup
from tests.test_contest_c2 import apt_problem, ist, sql_problem

URL = "/api/me/contests"
SPRINT = "aptitude-2026-12-16"
SQLC = "sql-2026-12-19"


@pytest.fixture
def clock(monkeypatch):
    state = {"t": ist(2026, 12, 8, 12)}
    monkeypatch.setattr(CR, "now", lambda: state["t"])
    return state


APT = [apt_problem(_id=f"{SPRINT}-{i + 1:02d}", contest_id=SPRINT, order=i, statement=f"Fake question {i + 1}?",
                   answer=i % 4) for i in range(3)]  # fmt: skip
SQLP = [sql_problem(_id=f"{SQLC}-{i + 1:02d}", contest_id=SQLC, order=i) for i in range(2)]
FIRST = APT[0]
REF = SQLP[0]["reference"]["sql"]


async def fake_contests(db):
    """Two small published contests with fake problems (in real use Admin creates and publishes them)."""
    for cid, kind, start, mins, probs in ((SPRINT, "aptitude", ist(2026, 12, 16, 20), 30, APT),
                                          (SQLC, "sql", ist(2026, 12, 19, 20), 60, SQLP)):  # fmt: skip
        await db[CONTESTS].insert_one({
            "_id": cid, "kind": kind, "title": cid, "start_at": start, "end_at": start + timedelta(minutes=mins),
            "status": "published", "problems": [p["_id"] for p in probs],
            "scoring": "sprint" if kind == "aptitude" else "solved_time",
        })  # fmt: skip
        for p in probs:
            await db[CONTEST_PROBLEMS].insert_one({**p, "validated": True})


async def setup(client, outbox, db, clock, register=True):
    await fake_contests(db)
    uid = (await signup(client, outbox))["id"]
    if register:
        for cid in (SPRINT, SQLC):
            await db[CONTEST_REGISTRATIONS].insert_one({"_id": f"{cid}:{uid}", "contest_id": cid, "user_id": uid})
    return uid


async def test_sprint_before_during_and_after(client, outbox, db, clock):
    uid = await setup(client, outbox, db, clock)
    r = (await client.get(f"{URL}/{SPRINT}/sprint")).json()
    assert r["phase"] == "upcoming" and r["questions"] == [] and r["count"] == 3
    first = FIRST
    assert first["statement"] not in str(r) and "options" not in str(r)
    pid = f"{SPRINT}-01"
    r = await client.put(f"{URL}/{SPRINT}/sprint/answers", json={"pid": pid, "choice": first["answer"]})
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_started"

    clock["t"] = ist(2026, 12, 16, 20, 5)
    r = (await client.get(f"{URL}/{SPRINT}/sprint")).json()
    assert r["phase"] == "live" and len(r["questions"]) == 3 and "answer" not in r["questions"][0]
    wrong = (first["answer"] + 1) % 4
    a = (await client.put(f"{URL}/{SPRINT}/sprint/answers", json={"pid": pid, "choice": wrong})).json()
    b = (await client.put(f"{URL}/{SPRINT}/sprint/answers", json={"pid": pid, "choice": first["answer"]})).json()
    assert a == {"saved": True, "qid": pid, "choice": wrong} and "verdict" not in b
    await client.put(f"{URL}/{SPRINT}/sprint/answers", json={"pid": f"{SPRINT}-02", "choice": None})
    assert await db[CONTEST_SUBMISSIONS].count_documents({"contest_id": SPRINT, "user_id": uid}) == 3
    h = (await client.post(f"{URL}/{SPRINT}/sprint/honesty", json={"kind": "tab"})).json()
    assert h["honesty"]["tab"] == 1
    f = (await client.post(f"{URL}/{SPRINT}/sprint/finish")).json()
    assert f["finished"] is True
    r = await client.put(f"{URL}/{SPRINT}/sprint/answers", json={"pid": pid, "choice": wrong})
    assert r.status_code == 409 and r.json()["error"]["code"] == "finished"

    clock["t"] = ist(2026, 12, 16, 20, 30)  # the end: no grace
    after = (await client.get(f"{URL}/{SPRINT}/sprint")).json()
    assert after["phase"] == "ended" and after["result"]["score"] == 4 and after["result"]["skipped"] == 2
    assert after["questions"][0]["answer"] == first["answer"] and after["items"][0]["right"] is True


async def test_sprint_needs_registration(client, outbox, db, clock):
    await setup(client, outbox, db, clock, register=False)
    clock["t"] = ist(2026, 12, 16, 20, 5)
    r = (await client.get(f"{URL}/{SPRINT}/sprint")).json()
    assert r["questions"] == [] and r["registered"] is False
    r = await client.put(f"{URL}/{SPRINT}/sprint/answers", json={"pid": f"{SPRINT}-01", "choice": 0})
    assert r.status_code == 403


async def test_sql_judged_on_the_server(client, outbox, db, clock):
    uid = await setup(client, outbox, db, clock)
    r = (await client.get(f"{URL}/{SQLC}/sql")).json()
    assert r["problems"] == [] and len(r["outline"]) == 2
    pid = f"{SQLC}-01"
    ref = REF
    assert (await client.post(f"{URL}/{SQLC}/sql/{pid}/submit", json={"code": ref})).status_code == 409

    clock["t"] = ist(2026, 12, 19, 20, 10)
    r = (await client.get(f"{URL}/{SQLC}/sql")).json()
    assert len(r["problems"]) == 2 and r["problems"][0]["tables"] and "solutions" not in r["problems"][0]
    run = (await client.post(f"{URL}/{SQLC}/sql/{pid}/run", json={"code": ref})).json()
    assert run["verdict"] == "accepted" and run["total"] == 1 and run["samples"][0]["expected"]["rows"]
    bad = (await client.post(f"{URL}/{SQLC}/sql/{pid}/submit", json={"code": "SELECT id FROM orders"})).json()
    err = (await client.post(f"{URL}/{SQLC}/sql/{pid}/submit", json={"code": "SELEC 1"})).json()
    ok = (await client.post(f"{URL}/{SQLC}/sql/{pid}/submit", json={"code": ref})).json()
    assert (bad["verdict"], err["verdict"], ok["verdict"]) == ("wrong", "compile_error", "accepted")
    assert ok["practice"] is False and ok["passed"] == ok["total"] == 3
    st = (await client.get(f"{URL}/{SQLC}/sql")).json()["status"][pid]
    assert st["solved"] is True and st["wrong"] == 1

    clock["t"] = ist(2026, 12, 19, 21)
    late = (await client.post(f"{URL}/{SQLC}/sql/{pid}/submit", json={"code": ref})).json()
    assert late["practice"] is True
    after = (await client.get(f"{URL}/{SQLC}/sql")).json()
    assert after["problems"][0]["solutions"]["sql"] == ref
    counted = await db[CONTEST_SUBMISSIONS].count_documents({"user_id": uid, "contest_id": SQLC, "practice": False})
    assert counted == 3


async def test_c2_routes_are_signed_in_only(client):
    assert (await client.get(f"{URL}/{SPRINT}/sprint")).status_code == 401
    assert (await client.get(f"{URL}/{SQLC}/sql")).status_code == 401


async def test_unknown_or_draft_contests_are_not_found(client, outbox, db, clock):
    await setup(client, outbox, db, clock)
    assert (await client.get(f"{URL}/nope/sprint")).status_code == 404
    assert (await client.get(f"{URL}/{SQLC}/sprint")).status_code == 404  # the wrong page for its kind
    await db[CONTESTS].update_one({"_id": SPRINT}, {"$set": {"status": "draft"}})
    assert (await client.get(f"{URL}/{SPRINT}/sprint")).status_code == 404
