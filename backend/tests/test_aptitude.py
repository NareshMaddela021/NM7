"""Nm7 Practice, placement aptitude: answers per question and person (solved once right), timed tests saved and read
back, bad input refused, and DPDP: in the retention schedule, cleaned by the daily job, erased with the account and
in "Download my data"."""

from datetime import timedelta

import pytest

from app.core.db import APTITUDE_ANSWERS, APTITUDE_TESTS
from app.core.time import now
from app.me.erase import erase_user_data
from app.trust import retention as R
from tests.conftest import signup

URL = "/api/me/aptitude"


def item(qid, choice, right, seconds=30, flagged=False):
    return {"qid": qid, "choice": choice, "right": right, "seconds": seconds, "flagged": flagged}


async def test_answers_count_per_topic_and_stay_solved(client, outbox, make_client):
    await signup(client, outbox)
    assert (await client.get(URL)).json() == {"topics": {}, "tests": []}
    r = await client.put(
        f"{URL}/answers/apt-percentages-e1", json={"choice": 1, "right": False, "seconds": 40, "hints": 1}
    )
    assert r.status_code == 200, r.text
    assert r.json() | {"at": None} == {
        "choice": 1,
        "right": False,
        "solved": False,
        "tries": 1,
        "seconds": 40,
        "hints": 1,
        "at": None,
    }
    r = await client.put(f"{URL}/answers/apt-percentages-e1", json={"choice": 0, "right": True, "seconds": 20})
    assert r.json()["solved"] is True and r.json()["tries"] == 2 and r.json()["at"]
    r = await client.put(f"{URL}/answers/apt-percentages-e1", json={"choice": 2, "right": False})
    assert r.json()["solved"] is True and r.json()["right"] is False  # once solved, stays solved
    await client.put(f"{URL}/answers/apt-percentages-m4", json={"choice": 3, "right": False})
    await client.put(f"{URL}/answers/apt-di-charts-h20", json={"choice": 0, "right": True})
    mine = (await client.get(URL)).json()
    assert mine["topics"] == {"percentages": {"solved": 1, "tried": 2}, "di-charts": {"solved": 1, "tried": 1}}
    one = (await client.get(f"{URL}/topics/percentages")).json()
    assert one["topic"] == "percentages" and set(one["answers"]) == {"apt-percentages-e1", "apt-percentages-m4"}
    assert one["answers"]["apt-percentages-e1"]["tries"] == 3

    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    assert (await other.get(URL)).json()["topics"] == {}
    assert (await other.get(f"{URL}/topics/percentages")).json()["answers"] == {}


async def test_tries_are_capped(client, outbox, db):
    me = await signup(client, outbox)
    for _ in range(12):
        await client.put(f"{URL}/answers/apt-series-e3", json={"choice": 3, "right": False})
    doc = await db[APTITUDE_ANSWERS].find_one({"_id": f"{me['id']}:apt-series-e3"})
    assert doc["tries"] == 12 and len(doc["log"]) == 10 and doc["topic"] == "series"


async def test_tests_are_saved_and_read_back(client, outbox, make_client):
    await signup(client, outbox)
    body = {
        "kind": "topic",
        "topic": "seating",
        "limitSeconds": 720,
        "usedSeconds": 410,
        "items": [
            item("apt-seating-e1", 0, True),
            item("apt-seating-e2", None, True, flagged=True),  # a skipped question is never right
            item("apt-seating-m1", 3, False),
        ],
    }
    r = await client.post(f"{URL}/tests", json=body)
    assert r.status_code == 200, r.text
    t = r.json()
    assert {
        k: t[k] for k in ("kind", "topic", "total", "right", "wrong", "skipped", "usedSeconds", "limitSeconds")
    } == {
        "kind": "topic",
        "topic": "seating",
        "total": 3,
        "right": 1,
        "wrong": 1,
        "skipped": 1,
        "usedSeconds": 410,
        "limitSeconds": 720,
    }
    assert t["items"][1] == {"qid": "apt-seating-e2", "choice": None, "right": False, "seconds": 30, "flagged": True}
    mixed = {
        "kind": "mixed",
        "topic": "seating",
        "limitSeconds": 1500,
        "usedSeconds": 9999,
        "items": [item("apt-percentages-e1", 0, True), item("apt-series-m2", 1, True)],
    }
    m = (await client.post(f"{URL}/tests", json=mixed)).json()
    assert m["topic"] is None and m["usedSeconds"] == 1500 and m["right"] == 2
    history = (await client.get(f"{URL}/tests")).json()["tests"]
    assert [x["id"] for x in history] == [m["id"], t["id"]] and "items" not in history[0]
    assert (await client.get(URL)).json()["tests"][0]["id"] == m["id"]
    back = (await client.get(f"{URL}/tests/{t['id']}")).json()
    assert back == t

    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    assert (await other.get(f"{URL}/tests/{t['id']}")).status_code == 404
    assert (await other.get(f"{URL}/tests")).json()["tests"] == []


@pytest.mark.parametrize(
    "patch",
    [
        {"kind": "weekly"},
        {"topic": "astrology"},
        {"items": []},
        {"items": [item("apt-seating-e1", 0, True), item("apt-seating-e1", 1, False)]},  # twice
        {"items": [item("apt-percentages-e1", 0, True)]},  # not from the test's topic
        {"items": [item("sql-joins-e1", 0, True)]},
        {"items": [item("apt-seating-e1", 4, False)]},
        {"limitSeconds": 10},
    ],
)
async def test_bad_tests_are_refused(client, outbox, patch):
    await signup(client, outbox)
    body = {"kind": "topic", "topic": "seating", "limitSeconds": 720, "usedSeconds": 100}
    body["items"] = [item("apt-seating-e1", 0, True)]
    r = await client.post(f"{URL}/tests", json=body | patch)
    assert r.status_code == 422, r.text


async def test_bad_input_is_refused(client, outbox):
    await signup(client, outbox)
    assert (await client.put(f"{URL}/answers/apt-astrology-e1", json={"choice": 0, "right": True})).status_code == 404
    assert (await client.put(f"{URL}/answers/apt-percentages-e0", json={"choice": 0, "right": True})).status_code == 404
    assert (await client.put(f"{URL}/answers/bad id!", json={"choice": 0, "right": True})).status_code == 404
    assert (await client.put(f"{URL}/answers/apt-percentages-e1", json={"choice": 4, "right": True})).status_code == 422
    bad_hints = {"choice": 0, "right": True, "hints": 4}
    assert (await client.put(f"{URL}/answers/apt-percentages-e1", json=bad_hints)).status_code == 422
    assert (await client.get(f"{URL}/topics/astrology")).status_code == 404
    assert (await client.get(f"{URL}/tests/not-an-id")).status_code == 404


async def test_signed_out_is_refused(client):
    assert (await client.get(URL)).status_code == 401
    assert (await client.post(f"{URL}/tests", json={})).status_code in (401, 422)


async def test_retention_schedule_and_daily_cleanup(client, outbox, db):
    me = await signup(client, outbox)
    for key, coll, field in (
        ("aptitude_answers", APTITUDE_ANSWERS, "updated_at"),
        ("aptitude_tests", APTITUDE_TESTS, "created_at"),
    ):
        dt = R.TYPES[key]
        assert (dt.days, dt.min_days, dt.max_days) == (1095, 90, 1825)  # the same as coding practice
        assert dt.collection == coll and dt.field == field and dt.purpose is None
    await client.put(f"{URL}/answers/apt-percentages-e1", json={"choice": 0, "right": True})
    old = now() - timedelta(days=1100)
    await db[APTITUDE_ANSWERS].insert_one(
        {"_id": f"{me['id']}:apt-percentages-e2", "user_id": me["id"], "qid": "apt-percentages-e2", "updated_at": old}
    )
    await db[APTITUDE_TESTS].insert_one({"user_id": me["id"], "kind": "mixed", "items": [], "created_at": old})
    assert await R.clean_type(db, R.TYPES["aptitude_answers"], 1095, now()) == 1
    assert await R.clean_type(db, R.TYPES["aptitude_tests"], 1095, now()) == 1
    assert await db[APTITUDE_ANSWERS].count_documents({"user_id": me["id"]}) == 1  # the recent answer stays
    labels = [x["label"] for x in await R.schedule(db)]
    assert any(x.startswith("Placement aptitude practice") for x in labels)


async def test_erased_with_the_account(client, outbox, db):
    me = await signup(client, outbox)
    await client.put(f"{URL}/answers/apt-percentages-e1", json={"choice": 0, "right": True})
    await client.put(f"{URL}/answers/apt-series-e1", json={"choice": 1, "right": False})
    body = {"kind": "mixed", "limitSeconds": 1500, "usedSeconds": 60, "items": [item("apt-series-e2", 0, True)]}
    await client.post(f"{URL}/tests", json=body)
    out = await erase_user_data(db, me["id"])
    assert out["aptitude_answers"] == 2 and out["aptitude_tests"] == 1
    assert await db[APTITUDE_ANSWERS].count_documents({"user_id": me["id"]}) == 0
    assert await db[APTITUDE_TESTS].count_documents({"user_id": me["id"]}) == 0
    assert await R.erase_user(db, me["id"])  # the Trust erase covers both types too (nothing left to delete)


async def test_in_download_my_data(client, outbox, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)
    await signup(client, outbox)
    await client.put(f"{URL}/answers/apt-percentages-e1", json={"choice": 0, "right": True})
    body = {"kind": "mixed", "limitSeconds": 1500, "usedSeconds": 60, "items": [item("apt-series-e2", 0, True)]}
    await client.post(f"{URL}/tests", json=body)
    ex = (await client.get("/api/me/data-export")).json()
    assert ex["aptitudeAnswers"][0]["qid"] == "apt-percentages-e1" and ex["aptitudeAnswers"][0]["solved"] is True
    assert "user_id" not in ex["aptitudeAnswers"][0]
    assert ex["aptitudeTests"][0]["items"][0]["qid"] == "apt-series-e2" and "user_id" not in ex["aptitudeTests"][0]


def test_topics_match_the_frontend_and_take_pseudocode_ids():
    """The API's topic list is the frontend's topics.json (so a new topic's answers are saved), and the 300-question
    Pseudocode topic's ids (e1..e120, m1..m120, h1..h60) are read."""
    import json
    from pathlib import Path

    from app.seek.aptitude import TOPICS, qid_topic

    path = Path(__file__).resolve().parents[2] / "frontend/src/content/aptitude/topics.json"
    if not path.exists():  # the backend image ships without the frontend
        pytest.skip("frontend/ is not in this checkout")
    assert list(TOPICS) == [t["id"] for t in json.loads(path.read_text(encoding="utf-8"))["topics"]]
    assert qid_topic("apt-pseudocode-e120") == "pseudocode" and qid_topic("apt-pseudocode-h60") == "pseudocode"
    assert qid_topic("apt-pseudocode-m1000") is None
    for tid in ("ms-office", "networking-security", "cloud", "cs-fundamentals", "ai-literacy"):
        assert qid_topic(f"apt-{tid}-e1") == tid and qid_topic(f"apt-{tid}-h8") == tid


def test_a_test_reads_back_not_reached_only_when_the_app_sent_it():
    from app.seek.aptitude import TestIn, test_view

    base = {
        "_id": "t1",
        "kind": "mixed",
        "limit_seconds": 1500,
        "used_seconds": 1500,
        "total": 3,
        "right": 0,
        "wrong": 0,
    }
    body = TestIn(
        kind="mixed",
        limitSeconds=1500,
        usedSeconds=1500,
        items=[
            {"qid": "apt-seating-e1", "choice": None, "seen": True},  # skipped
            {"qid": "apt-seating-e2", "choice": None, "seen": False},  # not reached
            {"qid": "apt-seating-e3", "choice": None},  # an older app: not known
        ],
    )
    items = [x.model_dump() for x in body.items]
    v = test_view({**base, "skipped": 3, "items": items})
    assert [x.get("seen") for x in v["items"]] == [True, False, None]
    assert "seen" not in v["items"][2]
