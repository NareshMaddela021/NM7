# ruff: noqa: E501, F811  (fixtures imported from the T14 tests)
"""Code playground STEP D (part 1): timed coding rounds on the T14 engine and the mock interview; the skill check's
coding task with the server's clock and the browser's score never trusted."""

from datetime import timedelta

from app.core.db import PLAYGROUND_TESTS, SKILL_ATTEMPTS, TRUST_CODE, TRUST_CODE_REPLAYS, VETTING_VERIFIED
from app.core.time import now
from app.playground import coding as K
from app.trust import retention as R
from tests.conftest import signup
from tests.test_companies_posting import no_ai, verified  # noqa: F401
from tests.test_companies_signup import no_network  # noqa: F401
from tests.test_trust_t9 import person, vetting_public  # noqa: F401
from tests.test_trust_t14 import CODE, GOOD, SUM, coding_task, no_hidden, sandbox, typed_replay  # noqa: F401

R0 = "/api/me/playground/rounds"
WRONG = SUM["languages"]["python"]  # the starter (prints nothing)


async def _mock(client, outbox, minutes=30):
    await signup(client, outbox)
    r = await client.post(f"{R0}/mock", json={"problem": "sum-even", "minutes": minutes})
    assert r.status_code == 201, r.text
    return r.json()


async def _late(db, sid, by=timedelta(minutes=5)):
    await db[PLAYGROUND_TESTS].update_one({"_id": K.oid(sid)}, {"$set": {"ends_at": now() - by}})


async def test_mock_interview_problems_round_never_shows_hidden_tests(client, outbox, db, sandbox):
    assert (await client.get(f"{R0}/problems")).status_code == 401
    v = await _mock(client, outbox)
    ps = (await client.get(f"{R0}/problems")).json()
    assert {p["id"] for p in ps["problems"]} >= {"sum-even", "top-word"}
    assert v["kind"] == "mock" and v["hints"] is False and v["hiddenCount"] == len(SUM["hidden"])
    assert v["leftMs"] > 29 * 60_000 and v["over"] is False and v["submission"] is None
    run = await client.post(f"{R0}/{v['id']}/run", json={"language": "python", "source": GOOD})
    assert run.status_code == 200 and all(x["passed"] for x in run.json()["results"])
    assert (await client.post(f"{R0}/mock", json={"problem": "nope", "minutes": 30})).status_code == 404
    assert (await client.post(f"{R0}/mock", json={"problem": "sum-even", "minutes": 2})).status_code == 422
    one = await client.get(f"{R0}/{v['id']}")
    no_hidden(await client.get(f"{R0}/problems"), one, run)
    mine = (await client.get(R0)).json()["rounds"]
    assert [x["id"] for x in mine] == [v["id"]] and mine[0]["title"] == SUM["title"]


async def test_tampered_client_score_is_never_used(client, outbox, db, sandbox):
    v = await _mock(client, outbox)
    r = await client.post(
        f"{R0}/{v['id']}/submit", json={"language": "python", "source": WRONG + "\n# MOCK:FAIL", "clientScore": 100}
    )
    assert r.status_code == 200, r.text
    sub = r.json()["submission"]
    assert sub["status"] == "done" and sub["score"] == 0 and sub["passed"] == 0  # the server's hidden tests decide
    d = await db[PLAYGROUND_TESTS].find_one({"_id": K.oid(v["id"])})
    assert d["submission"]["client_score"] == 100 and "client_score_mismatch" in d["submission"]["flags"]
    no_hidden(r)
    # the self-review report, and the person's own notes
    rep = r.json()["report"]
    assert rep["score"] == 0 and rep["total"] == len(SUM["hidden"]) and rep["limitMs"] == 30 * 60_000
    n = await client.put(
        f"{R0}/{v['id']}/review", json={"wentWell": "Read input fast", "improve": "Test edge cases", "rating": 2}
    )
    assert n.json()["report"]["self"]["improve"] == "Test edge cases"
    # sent once only
    again = await client.post(f"{R0}/{v['id']}/submit", json={"language": "python", "source": GOOD, "clientScore": 0})
    assert again.status_code == 409
    # an honest number: no flag
    v2 = (await client.post(f"{R0}/mock", json={"problem": "sum-even", "minutes": 30})).json()
    ok = (
        await client.post(f"{R0}/{v2['id']}/submit", json={"language": "python", "source": GOOD, "clientScore": 100})
    ).json()
    assert ok["submission"]["score"] == 100
    d2 = await db[PLAYGROUND_TESTS].find_one({"_id": K.oid(v2["id"])})
    assert "client_score_mismatch" not in d2["submission"]["flags"]


async def test_time_limit_is_enforced_by_the_server(client, outbox, db, sandbox):
    v = await _mock(client, outbox)
    sid = v["id"]
    assert (await client.put(f"{R0}/{sid}/draft", json={"language": "python", "source": WRONG})).status_code == 200
    await _late(db, sid)
    late = await client.put(f"{R0}/{sid}/draft", json={"language": "python", "source": GOOD})
    assert late.status_code == 409 and late.json()["error"]["code"] == "time_up"
    assert (await client.post(f"{R0}/{sid}/run", json={"language": "python", "source": GOOD})).json()["error"][
        "code"
    ] == "time_up"
    r = (
        await client.post(f"{R0}/{sid}/submit", json={"language": "python", "source": GOOD, "clientScore": 100})
    ).json()
    assert r["submission"]["timedOut"] is True and r["submission"]["score"] == 0  # the draft saved in time, not GOOD
    d = await db[PLAYGROUND_TESTS].find_one({"_id": K.oid(sid)})
    assert d["submission"]["source"] == WRONG


async def test_within_the_grace_a_submit_still_counts(client, outbox, db, sandbox):
    v = await _mock(client, outbox)
    await _late(db, v["id"], by=timedelta(seconds=20))
    r = (await client.post(f"{R0}/{v['id']}/submit", json={"language": "python", "source": GOOD})).json()
    assert r["submission"]["timedOut"] is False and r["submission"]["score"] == 100


async def test_a_round_left_open_is_sent_for_the_person(client, outbox, db, sandbox):
    v = await _mock(client, outbox)
    await client.put(f"{R0}/{v['id']}/draft", json={"language": "python", "source": GOOD})
    await _late(db, v["id"])
    r = (await client.get(f"{R0}/{v['id']}")).json()
    assert r["submission"]["auto"] is True and r["submission"]["score"] == 100  # the last draft, graded on the server
    # the automation pass does the same for rounds nobody opens again
    v2 = (await client.post(f"{R0}/mock", json={"problem": "sum-even", "minutes": 30})).json()
    await _late(db, v2["id"])
    out = await K.pass_(db)
    assert out.get("expired") == 1
    d = await db[PLAYGROUND_TESTS].find_one({"_id": K.oid(v2["id"])})
    assert d["submission"]["status"] == "done" and d["submission"]["score"] == 0  # only the starter: nothing passes


async def test_sandbox_down_keeps_the_code_and_tries_again(client, outbox, db, sandbox):
    v = await _mock(client, outbox)
    sandbox.down = True
    r = (await client.post(f"{R0}/{v['id']}/submit", json={"language": "python", "source": GOOD})).json()
    assert r["submission"]["status"] == "queued" and r["submission"]["note"]
    sandbox.down = False
    await db[PLAYGROUND_TESTS].update_one(
        {"_id": K.oid(v["id"])}, {"$set": {"submission.next_at": now() - timedelta(seconds=1)}}
    )
    assert (await K.pass_(db)).get("done") == 1
    assert (await client.get(f"{R0}/{v['id']}")).json()["submission"]["score"] == 100


async def test_integrity_flags_only_for_a_person_never_a_rejection(client, outbox, db, sandbox, make_client):
    v = await _mock(client, outbox)
    big = GOOD + "#" * 400
    r = (
        await client.post(
            f"{R0}/{v['id']}/submit",
            json={
                "language": "python",
                "source": big,
                "stats": {"typed": 0, "pasted": len(big), "largestPaste": len(big)},
            },
        )
    ).json()
    assert r["submission"]["score"] == 100  # graded as usual
    d = await db[PLAYGROUND_TESTS].find_one({"_id": K.oid(v["id"])})
    assert {"code_big_paste", "code_no_typing"} <= set(d["submission"]["flags"])
    assert "flags" not in str(r)  # the person's view has no integrity details
    # without the replay consent, no replay is kept
    assert d["submission"]["replay"] == "none"


async def test_replay_kept_only_with_consent(make_client, outbox, db, sandbox):
    client, _ = await person(make_client, outbox, db, "rp@example.com")
    v = (await client.post(f"{R0}/mock", json={"problem": "sum-even", "minutes": 30})).json()
    await client.post("/api/me/trust/age", json={"dob": "1999-04-12"})
    no = (
        await client.post(
            f"{R0}/{v['id']}/submit", json={"language": "python", "source": GOOD, "replay": typed_replay(GOOD)}
        )
    ).json()
    assert no["submission"]["status"] == "done"
    assert await db[TRUST_CODE_REPLAYS].count_documents({}) == 0
    assert (await client.post("/api/me/trust/consents/code_replay")).json()["status"] == "granted"
    v2 = (await client.post(f"{R0}/mock", json={"problem": "sum-even", "minutes": 30})).json()
    await client.post(
        f"{R0}/{v2['id']}/submit", json={"language": "python", "source": GOOD, "replay": typed_replay(GOOD)}
    )
    row = await db[TRUST_CODE_REPLAYS].find_one({"attempt_id": K.oid(v2["id"])})
    assert row and row["stats"]["consistent"] is True and row["skill"] == "playground:mock"


async def test_someone_elses_round_is_not_found(client, outbox, db, sandbox, make_client):
    v = await _mock(client, outbox)
    other = make_client()
    await signup(other, outbox, email="other@example.com")
    assert (await other.get(f"{R0}/{v['id']}")).status_code == 404
    assert (await other.post(f"{R0}/{v['id']}/submit", json={"language": "python", "source": GOOD})).status_code == 404


async def test_retention_is_registered():
    dt = R.TYPES["playground_tests"]
    assert dt.collection == PLAYGROUND_TESTS and dt.min_days <= dt.days <= dt.max_days


# --- the skill check's coding task (T14): the server's clock, the browser's score never used ---------------------------


async def test_skill_check_tampered_client_score_gives_no_badge(make_client, outbox, db, sandbox):
    c, uid, aid, _ = await coding_task(make_client, outbox, db, "sc1@example.com")
    r = await c.post(f"{CODE}/{aid}/submit", json={"language": "python", "source": WRONG, "clientScore": 100})
    assert r.status_code == 200, r.text
    assert r.json()["submission"]["passed"] == 0
    a = await db[SKILL_ATTEMPTS].find_one({"_id": K.oid(aid)})
    assert a["task"]["score"] == 0
    assert not await db[VETTING_VERIFIED].find_one({"user_id": uid})
    d = await db[TRUST_CODE].find_one({"_id": K.oid(aid)})
    assert d["submission"]["client_score"] == 100 and "client_score_mismatch" in d["submission"]["flags"]


async def test_skill_check_time_limit_enforced_by_the_server(make_client, outbox, db, sandbox):
    c, uid, aid, _ = await coding_task(make_client, outbox, db, "sc2@example.com")
    assert (await c.put(f"{CODE}/{aid}/draft", json={"language": "python", "source": WRONG})).status_code == 200
    await db[SKILL_ATTEMPTS].update_one({"_id": K.oid(aid)}, {"$set": {"task.ends_at": now() - timedelta(minutes=5)}})
    late = await c.put(f"{CODE}/{aid}/draft", json={"language": "python", "source": GOOD})
    assert late.status_code == 409 and late.json()["error"]["code"] == "time_up"
    assert (await c.post(f"{CODE}/{aid}/run", json={"language": "python", "source": GOOD})).json()["error"][
        "code"
    ] == "time_up"
    r = (await c.post(f"{CODE}/{aid}/submit", json={"language": "python", "source": GOOD})).json()
    assert r["submission"]["timedOut"] is True and r["submission"]["passed"] == 0  # the last draft in time was graded
    assert not await db[VETTING_VERIFIED].find_one({"user_id": uid})


async def test_skill_check_in_time_still_earns_the_badge(make_client, outbox, db, sandbox):
    c, uid, aid, _ = await coding_task(make_client, outbox, db, "sc3@example.com")
    r = (await c.post(f"{CODE}/{aid}/submit", json={"language": "python", "source": GOOD, "clientScore": 100})).json()
    assert r["submission"]["passed"] == r["submission"]["total"] and r["submission"]["timedOut"] is False
    assert await db[VETTING_VERIFIED].find_one({"user_id": uid, "test": "Python"})
