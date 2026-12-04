# ruff: noqa: E501, F811  (fixtures imported from the T14 tests)
"""pg-fg (f): the playground AI tutor is off ("hints off") while the person is in a timed coding round (mock
interview, company test, college set, drive-day round) or a skill check. The server decides from its own records and
clock; nothing in the request can turn it back on."""

from datetime import timedelta

import pytest

from app.core.db import PLAYGROUND_TESTS, SKILL_ATTEMPTS, USERS
from app.core.time import now
from app.playground import coding as K
from tests.conftest import signup
from tests.test_companies_posting import no_ai, verified  # noqa: F401
from tests.test_companies_signup import no_network  # noqa: F401
from tests.test_trust_t9 import person, vetting_public  # noqa: F401
from tests.test_trust_t14 import CODE, GOOD, coding_task, sandbox  # noqa: F401

TUTOR = "/api/me/playground/tutor"
R0 = "/api/me/playground/rounds"
BODY = {"mode": "review", "language": "python", "code": "print(input())", "lang": "en"}


@pytest.fixture
def ai(monkeypatch):
    """A working AI that counts its calls."""
    from app.core import claude
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "anthropic_api_key", "test-key")
    calls = []

    async def fake(feature, content, schema, check, **kw):
        calls.append(feature)
        return check({"lines": ["Good names. Think about empty input."]})

    monkeypatch.setattr(claude, "ask_models", fake)
    return calls


def _off(r):
    assert r.status_code == 403, r.text
    e = r.json()["error"]
    assert e["code"] == "hints_off" and e["message"].startswith("Hints are off")


async def _status(c):
    return (await c.get(f"{TUTOR}/status")).json()


async def test_tutor_is_off_during_a_mock_interview_and_back_after(client, outbox, db, sandbox, ai):
    await signup(client, outbox)
    # free practice: the tutor answers
    assert (await client.post(TUTOR, json=BODY)).status_code == 200
    assert await _status(client) == {"on": True}
    v = (await client.post(f"{R0}/mock", json={"problem": "sum-even", "minutes": 30})).json()
    n = len(ai)
    _off(await client.post(TUTOR, json=BODY))
    s = await _status(client)
    assert s["on"] is False and s["reason"] == "round" and s["message"].startswith("Hints are off during this round")
    # the debugger's "Explain the error" and a hint go through the same refusal
    _off(await client.post(TUTOR, json={**BODY, "mode": "explain", "error": "NameError: name 'x' is not defined"}))
    _off(await client.post(TUTOR, json={**BODY, "mode": "hint", "problem": "sum-two"}))
    assert len(ai) == n  # the AI was never asked
    # submitting the round ends it: the tutor is back
    r = await client.post(f"{R0}/{v['id']}/submit", json={"language": "python", "source": GOOD})
    assert r.status_code == 200, r.text
    assert (await client.post(TUTOR, json=BODY)).status_code == 200
    assert await _status(client) == {"on": True}


async def test_tutor_follows_the_servers_clock(client, outbox, db, sandbox, ai):
    await signup(client, outbox)
    v = (await client.post(f"{R0}/mock", json={"problem": "sum-even", "minutes": 30})).json()
    # past ends_at but inside the network's grace: the round can still be sent, so still off
    await db[PLAYGROUND_TESTS].update_one({"_id": K.oid(v["id"])}, {"$set": {"ends_at": now() - timedelta(seconds=20)}})
    _off(await client.post(TUTOR, json=BODY))
    # the time is over (not sent yet): back on
    await db[PLAYGROUND_TESTS].update_one({"_id": K.oid(v["id"])}, {"$set": {"ends_at": now() - timedelta(minutes=5)}})
    assert (await client.post(TUTOR, json=BODY)).status_code == 200


async def test_every_kind_of_round_turns_hints_off(client, outbox, db, ai):
    await signup(client, outbox)
    uid = (await db[USERS].find_one({"email": "sai@example.com"}))["_id"]
    for kind in K.KINDS:  # company tests, college sets and drive-day rounds are rows of the same collection
        await db[PLAYGROUND_TESTS].delete_many({"user_id": uid})
        await db[PLAYGROUND_TESTS].insert_one({"user_id": uid, "kind": kind, "ref": f"r-{kind}", "ends_at": now() + timedelta(minutes=20),
                                               "started_at": now(), "minutes": 20, "hints": False})  # fmt: skip
        _off(await client.post(TUTOR, json=BODY))
    # someone else's round never blocks me
    await db[PLAYGROUND_TESTS].update_many({"user_id": uid}, {"$set": {"user_id": "someone-else"}})
    assert (await client.post(TUTOR, json=BODY)).status_code == 200


async def test_a_crafted_request_cannot_turn_hints_back_on(client, outbox, db, sandbox, ai):
    await signup(client, outbox)
    v = (await client.post(f"{R0}/mock", json={"problem": "sum-even", "minutes": 30})).json()
    n = len(ai)
    for extra in (
        {"hints": True},
        {"round": None, "roundId": None},
        {"round": "free-practice", "mode": "review"},
        {"problem": None},
        {"problem": "sum-two", "mode": "hint"},
        {"lang": "te", "language": "javascript"},
    ):
        _off(await client.post(TUTOR, json={**BODY, **extra}))
    # headers, query strings and another path spelling make no difference
    _off(
        await client.post(
            f"{TUTOR}?hints=on&round=none", json=BODY, headers={"X-Hints": "on", "Referer": "https://nm7.si/playground"}
        )
    )
    assert len(ai) == n
    # the round's own row is what counts: still off until it is sent or over
    d = await db[PLAYGROUND_TESTS].find_one({"_id": K.oid(v["id"])})
    assert d["hints"] is False and not d.get("submission")


async def test_tutor_is_off_during_a_skill_check(make_client, outbox, db, sandbox, ai):
    c, uid, aid, _ = await coding_task(make_client, outbox, db, "hints1@example.com")
    _off(await c.post(TUTOR, json=BODY))
    s = await _status(c)
    assert s["on"] is False and s["reason"] == "skill_check" and "skill check" in s["message"]
    # sending the coding task ends it
    r = await c.post(f"{CODE}/{aid}/submit", json={"language": "python", "source": GOOD})
    assert r.status_code == 200, r.text
    assert (await c.post(TUTOR, json=BODY)).status_code == 200
    # the questions part of a skill check (not sent, its time running) is off too
    await db[SKILL_ATTEMPTS].update_one(
        {"_id": K.oid(aid)}, {"$set": {"submitted_at": None, "ends_at": now() + timedelta(minutes=10)}}
    )
    _off(await c.post(TUTOR, json=BODY))
    await db[SKILL_ATTEMPTS].update_one({"_id": K.oid(aid)}, {"$set": {"ends_at": now() - timedelta(minutes=1)}})
    assert (await c.post(TUTOR, json=BODY)).status_code == 200
