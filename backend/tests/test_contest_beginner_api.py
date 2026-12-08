"""The Beginner Contest API (with MongoDB; CI): the first contest is seeded once for the next Saturday, nothing of a
problem leaves the server before the start, only students new to coding may register and take part (checked on the
server on Register and again on Run / Submit), the timer lock, judging through the test sandbox, practise-after for
everyone once it has ended, and the board. The pure rules are in tests/test_contest_beginner.py. Fake people only."""

from datetime import timedelta

import pytest

from app.contests import beginner as BG
from app.contests import board as BD
from app.contests.beginner_seed import PROBLEMS
from app.core.db import CODING_PROGRESS, CONTEST_PROBLEMS, CONTEST_REGISTRATIONS, CONTEST_SUBMISSIONS, CONTESTS
from app.core.time import now
from app.seek import daily
from tests.conftest import signup

URL = "/api/contests/beginner"
CID = "beginner-test"


@pytest.fixture(autouse=True)
def no_seed():
    BG._seeded = True  # tests make their own contest; test_first_contest_is_seeded turns seeding back on
    BD.forget()
    yield
    BG._seeded = False
    BD.forget()


async def make_contest(db, start, minutes=60):
    c = {"_id": CID, "kind": "beginner", "title": "Beginner Contest, test", "status": "published",
         "start_at": start, "end_at": start + timedelta(minutes=minutes), "scoring": "solved_time"}  # fmt: skip
    await db[CONTESTS].insert_one(c)
    for i, p in enumerate(PROBLEMS):
        await db[CONTEST_PROBLEMS].insert_one({**p, "_id": f"{CID}-{'abcd'[i]}", "contest_id": CID, "order": i,
                                               "source": "basics"})  # fmt: skip
    return c


async def coder(db, uid):
    """Not new to coding: a Coding practice problem solved last week."""
    pid = daily._bank()["codingProblems"][0]["id"]
    t = now() - timedelta(days=7)
    await db[CODING_PROGRESS].insert_one(
        {"_id": f"{uid}:{pid}", "user_id": uid, "pid": pid, "solved": True, "solved_at": t, "updated_at": t}
    )


async def go_live(db):
    t = now()
    await db[CONTESTS].update_one({"_id": CID}, {"$set": {"start_at": t - timedelta(minutes=5),
                                                          "end_at": t + timedelta(minutes=55)}})  # fmt: skip


async def test_signed_out_is_refused(client):
    assert (await client.get(URL)).status_code == 401


async def test_first_contest_is_seeded_once_for_the_next_saturday(client, outbox, db):
    BG._seeded = False
    await signup(client, outbox)
    d = (await client.get(URL)).json()["contest"]
    assert d["id"].startswith("beginner-") and d["phase"] == "upcoming" and d["rated"] is False
    assert [o["points"] for o in d["outline"]] == [2, 2, 3, 3] and d["problems"] == []
    BG._seeded = False
    await client.get(URL)
    assert await db[CONTESTS].count_documents({"kind": "beginner"}) == 1
    assert await db[CONTEST_PROBLEMS].count_documents({"contest_id": d["id"]}) == 4


async def test_hidden_until_start_and_beginner_only_registration(client, outbox, make_client, db):
    await make_contest(db, now() + timedelta(hours=2))
    await signup(client, outbox)
    d = (await client.get(URL)).json()["contest"]
    assert d["eligible"] and d["canRegister"] and d["problems"] == []
    for p in PROBLEMS:
        assert p["title"] not in str(d) and p["statement"][:40] not in str(d)
    r = await client.post(f"{URL}/{CID}/problems/{CID}-a/run", json={"language": "python", "code": "print(1)"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_started"
    r = await client.post(f"{URL}/{CID}/register", json={"anonymous": True})
    assert r.status_code == 200 and r.json() == {"registered": True, "anonymous": True}

    other = make_client()
    ravi = await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    await coder(db, ravi["id"])
    d = (await other.get(URL)).json()["contest"]
    assert not d["eligible"] and not d["canRegister"] and d["note"] == BG.NOTE
    r = await other.post(f"{URL}/{CID}/register", json={})
    assert r.status_code == 403 and r.json()["error"]["code"] == "beginner_only"
    assert await db[CONTEST_REGISTRATIONS].count_documents({"contest_id": CID}) == 1


async def test_live_submit_counts_for_registered_beginners_only(client, outbox, make_client, db):
    await make_contest(db, now() + timedelta(hours=2))
    me = await signup(client, outbox)
    assert (await client.post(f"{URL}/{CID}/register", json={})).status_code == 200
    other = make_client()
    ravi = await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    # a coder who registered somehow (e.g. before solving) is still refused while live: checked again on the server
    await db[CONTEST_REGISTRATIONS].insert_one({"_id": f"{CID}:{ravi['id']}", "contest_id": CID,
                                                "user_id": ravi["id"], "anonymous": False, "at": now()})  # fmt: skip
    await coder(db, ravi["id"])
    await go_live(db)

    d = (await client.get(URL)).json()["contest"]
    assert d["phase"] == "live" and len(d["problems"]) == 4 and "solutions" not in d["problems"][0]
    assert "hidden" not in d["problems"][0] and d["problems"][0]["hiddenCount"] == 5
    r = await client.post(f"{URL}/{CID}/problems/{CID}-a/run", json={"language": "python", "code": "# TODO"})
    assert r.status_code == 200 and r.json()["verdict"] == "wrong" and r.json()["total"] == 2
    assert "printed nothing" in r.json()["message"]
    r = await client.post(f"{URL}/{CID}/problems/{CID}-a/submit", json={"language": "python", "code": "print(6)"})
    assert r.status_code == 200 and r.json()["verdict"] == "accepted" and r.json()["total"] == 7
    sub = await db[CONTEST_SUBMISSIONS].find_one({"user_id": me["id"]})
    assert sub["practice"] is False and sub["verdict"] == "accepted"
    board = (await client.get(f"{URL}/{CID}/board")).json()
    assert board["total"] == 1 and board["me"]["score"] == 2

    r = await other.post(f"{URL}/{CID}/problems/{CID}-a/submit", json={"language": "python", "code": "print(6)"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "beginner_only"
    third = make_client()
    await signup(third, outbox, email="anu@example.com", name="Anu R")
    r = await third.post(f"{URL}/{CID}/problems/{CID}-a/submit", json={"language": "python", "code": "print(6)"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "not_registered"
    r = await third.post(f"{URL}/{CID}/register", json={})
    assert r.status_code == 409 and r.json()["error"]["code"] == "registration_closed"


async def test_after_the_end_anyone_practises_and_nothing_counts(client, outbox, db):
    await make_contest(db, now() - timedelta(hours=2))
    me = await signup(client, outbox)
    await coder(db, me["id"])
    d = (await client.get(URL)).json()["contest"]
    assert d["phase"] == "ended" and d["practice"] and d["problems"][0]["solutions"]["python"]
    r = await client.post(f"{URL}/{CID}/problems/{CID}-b/submit", json={"language": "java", "code": "class Main {}"})
    assert r.status_code == 200 and r.json()["practice"] is True
    assert (await db[CONTEST_SUBMISSIONS].find_one({"user_id": me["id"]}))["practice"] is True
    assert (await client.get(f"{URL}/{CID}/board")).json()["total"] == 0
