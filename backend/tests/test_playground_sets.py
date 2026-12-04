# ruff: noqa: E501, F811  (fixtures imported from other tests)
"""Code playground STEP D (part 2): company coding tests from Hire now (only to shortlisted people, score always, code
and replay only with the person's own choice for that company), college practice sets and the drive-day round (a
fixed window, results to the coordinator under the college sharing rules, never the code)."""

from datetime import timedelta

import pytest

from app.core.db import APPLICATIONS, AUDIT_LOG, MEMBERSHIPS, PLAYGROUND_TESTS
from app.core.time import now
from app.playground import coding as K
from tests.conftest import signup
from tests.test_college_drives import campus, students
from tests.test_companies_posting import no_ai, verified  # noqa: F401
from tests.test_companies_signup import H, no_network  # noqa: F401
from tests.test_orgs import setup_group
from tests.test_orgs_phase2 import coordinator, second_org
from tests.test_trust_t14 import GOOD, no_hidden, sandbox  # noqa: F401

ME = "/api/me/playground/tests"
R0 = "/api/me/playground/rounds"


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


async def company_with_people(make_client, outbox, db, n=2):
    sess, cid = await verified(make_client(), outbox, db)
    people = []
    for i in range(n):
        c = make_client()
        me = await signup(c, outbox, email=f"cand{i}@example.com", name=f"Cand Person{i}")
        people.append((c, me["id"]))
        await db[APPLICATIONS].insert_one({"user_id": me["id"], "company_id": cid, "status": "shortlisted", "role": "Python developer",
                                           "key": f"k{i}", "updated_at": now(), "created_at": now()})  # fmt: skip
    return sess, cid, people


async def create(c, sess, cid, **over):
    body = {"title": "Backend screen", "problem": "sum-even", "languages": ["python"], "minutes": 40, **over}
    return await c.post(f"/api/company/{cid}/playground/tests", json=body, headers=H(sess))


async def test_company_test_only_to_shortlisted_score_always_code_only_with_consent(make_client, outbox, db, sandbox):
    sess, cid, people = await company_with_people(make_client, outbox, db)
    co = make_client()
    base = f"/api/company/{cid}/playground/tests"
    probs = (await co.get(f"{base}/problems", headers=H(sess))).json()
    assert any(p["id"] == "sum-even" for p in probs["problems"])
    no_hidden(probs)
    bad = await create(co, sess, cid, languages=["cobol"])
    assert bad.status_code == 400
    t = await create(co, sess, cid)
    assert t.status_code == 201, t.text
    tid = t.json()["id"]
    ppl = (await co.get(f"{base}/{tid}/people", headers=H(sess))).json()
    assert {p["key"] for p in ppl} == {u for _, u in people}
    # a stranger (not shortlisted) is skipped
    stranger = make_client()
    sme = await signup(stranger, outbox, email="stranger@example.com")
    r = (
        await co.post(f"{base}/{tid}/send", json={"people": [people[0][1], people[1][1], sme["id"]]}, headers=H(sess))
    ).json()
    assert r["sent"] == 2 and r["skipped"] == [{"key": sme["id"], "why": "not_shortlisted"}]
    assert (await stranger.get(ME)).json()["company"] == []
    # the candidate sees it; the clock starts only on Start
    c0, u0 = people[0]
    mine = (await c0.get(ME)).json()["company"]
    assert mine[0]["state"] == "not_started" and mine[0]["share"]["on"] is False and mine[0]["minutes"] == 40
    v = (await c0.post(f"{ME}/{tid}/start")).json()
    assert (
        v["kind"] == "company"
        and [lang["key"] for lang in v["languages"]] == ["python"]
        and v["share"] == {"on": False}
    )
    assert (await c0.post(f"{ME}/{tid}/start")).json()["id"] == v["id"]  # opening twice never restarts the clock
    sub = (
        await c0.post(f"{R0}/{v['id']}/submit", json={"language": "python", "source": GOOD, "clientScore": 100})
    ).json()
    assert sub["submission"]["score"] == 100
    # the company: score, but no code and no replay without the person's choice
    res = (await co.get(f"{base}/{tid}/results", headers=H(sess))).json()
    row = next(x for x in res if x["key"] == u0)
    assert row["score"] == 100 and row["shared"] is False
    assert next(x for x in res if x["key"] == people[1][1])["status"] == "not_started"
    one = (await co.get(f"{base}/{tid}/results/{u0}", headers=H(sess))).json()
    assert one["score"] == 100 and "source" not in one and "replay" not in one
    assert "flags" not in str(one) and "client" not in str(one)  # never the integrity details
    # the person turns sharing on: code shows; off again: hidden at once
    assert (await c0.put(f"{ME}/{tid}/share", json={"on": True})).json()["on"] is True
    one = (await co.get(f"{base}/{tid}/results/{u0}", headers=H(sess))).json()
    assert one["source"] == GOOD and one["shared"] is True
    await c0.put(f"{ME}/{tid}/share", json={"on": False})
    one = (await co.get(f"{base}/{tid}/results/{u0}", headers=H(sess))).json()
    assert "source" not in one
    assert await db[AUDIT_LOG].count_documents({"action": "playground.company_test_viewed"}) == 3
    no_hidden(*[await co.get(f"{base}/{tid}/results/{u0}", headers=H(sess))])


async def test_company_test_time_limit_and_other_companies(make_client, outbox, db, sandbox):
    sess, cid, people = await company_with_people(make_client, outbox, db, n=1)
    co = make_client()
    tid = (await create(co, sess, cid, minutes=10)).json()["id"]
    await co.post(f"/api/company/{cid}/playground/tests/{tid}/send", json={"people": [people[0][1]]}, headers=H(sess))
    c0, u0 = people[0]
    v = (await c0.post(f"{ME}/{tid}/start")).json()
    assert 9 * 60_000 < v["leftMs"] <= 10 * 60_000
    await c0.put(f"{R0}/{v['id']}/draft", json={"language": "python", "source": GOOD})
    await db[PLAYGROUND_TESTS].update_one({"_id": K.oid(v["id"])}, {"$set": {"ends_at": now() - timedelta(minutes=3)}})
    # nobody submitted: the company's results send the last draft in time, graded on the server
    res = (await co.get(f"/api/company/{cid}/playground/tests/{tid}/results", headers=H(sess))).json()
    assert res[0]["score"] == 100 and res[0]["timedOut"] is True
    # another company sees nothing of it
    s2, c2 = await verified(make_client(), outbox, db, email="priya@gmail.com")
    other = make_client()
    assert (await other.get(f"/api/company/{c2}/playground/tests/{tid}/results", headers=H(s2))).status_code == 404
    assert (await other.get(f"/api/company/{cid}/playground/tests", headers=H(s2))).status_code in (401, 403, 404)


async def test_college_practice_set_results_follow_the_sharing_rules(owner, make_client, outbox, db, sandbox):
    org, g = await campus(owner)
    c, _ = await coordinator(owner, make_client, outbox, org["id"])
    people = await students(make_client, outbox, 3)
    base = f"/api/org/{org['id']}/playground/sets"
    r = await c.post(
        base, json={"title": "Week 1 practice", "problem": "sum-even", "minutes": 30, "groupIds": [g["id"]]}
    )
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    (s0, _), (s1, _), (leaver, leaver_mid) = people
    mine = (await s0.get(ME)).json()["college"]
    assert mine[0]["id"] == sid and mine[0]["state"] == "not_started"
    v = (await s0.post(f"/api/me/playground/sets/{sid}/start")).json()
    assert v["kind"] == "college"
    await s0.post(f"{R0}/{v['id']}/submit", json={"language": "python", "source": GOOD})
    # a student who left is never listed (nor can they start)
    await db[MEMBERSHIPS].update_one({"_id": leaver_mid}, {"$set": {"left_at": now()}})
    assert (await leaver.post(f"/api/me/playground/sets/{sid}/start")).status_code == 404
    res = (await c.get(f"{base}/{sid}/results")).json()
    assert res["counts"] == {"students": 2, "done": 1, "average": 100}
    assert sorted(x["status"] for x in res["rows"]) == ["done", "not_started"]
    assert GOOD not in str(res) and "source" not in str(res)  # the code stays the student's
    # outsiders: 404; a viewer can look but not create
    o2, _ = await second_org(owner)
    other, _ = await coordinator(owner, make_client, outbox, o2["id"], email="other@example.com")
    assert (await other.get(f"/api/org/{o2['id']}/playground/sets/{sid}/results")).status_code == 404
    viewer, _ = await coordinator(owner, make_client, outbox, org["id"], email="viewer@example.com", role="viewer")
    assert (await viewer.get(f"{base}/{sid}/results")).status_code == 200
    assert (
        await viewer.post(base, json={"title": "x", "problem": "sum-even", "groupIds": [g["id"]]})
    ).status_code == 403
    # a student outside the group sees nothing
    out = make_client()
    await signup(out, outbox, email="outsider@example.com")
    assert (await out.get(ME)).json()["college"] == []


async def test_drive_day_round_fixed_window(owner, make_client, outbox, db, sandbox):
    org, g = await campus(owner)
    c, _ = await coordinator(owner, make_client, outbox, org["id"])
    (s0, _), (s1, _) = await students(make_client, outbox, 2)
    base = f"/api/org/{org['id']}/playground/sets"
    t = now()
    bad = await c.post(
        base, json={"title": "Drive", "kind": "drive", "problem": "sum-even", "minutes": 60, "groupIds": [g["id"]]}
    )
    assert bad.status_code == 400
    win = {"opensAt": (t + timedelta(hours=1)).isoformat(), "closesAt": (t + timedelta(hours=2)).isoformat()}
    sid = (
        await c.post(
            base,
            json={
                "title": "Drive",
                "kind": "drive",
                "problem": "sum-even",
                "minutes": 90,
                "groupIds": [g["id"]],
                **win,
            },
        )
    ).json()["id"]
    assert (await s0.post(f"/api/me/playground/sets/{sid}/start")).json()["error"]["code"] == "not_open"
    # open now, closing in 20 minutes: a 90-minute limit still ends at the close
    from app.core.db import PLAYGROUND_TEST_SETS

    await db[PLAYGROUND_TEST_SETS].update_one(
        {"_id": sid}, {"$set": {"opens_at": t - timedelta(minutes=5), "closes_at": t + timedelta(minutes=20)}}
    )
    v = (await s0.post(f"/api/me/playground/sets/{sid}/start")).json()
    assert v["kind"] == "drive" and v["leftMs"] <= 20 * 60_000
    await db[PLAYGROUND_TEST_SETS].update_one({"_id": sid}, {"$set": {"closes_at": t - timedelta(minutes=1)}})
    assert (await s1.post(f"/api/me/playground/sets/{sid}/start")).json()["error"]["code"] == "closed"
    res = (await c.get(f"{base}/{sid}/results")).json()
    assert sorted(x["status"] for x in res["rows"]) == ["not_started", "started"]


async def test_drive_rounds_need_the_drives_feature(owner, make_client, outbox, sandbox):
    org, g = await setup_group(owner)  # the free plan: no drives
    c, _ = await coordinator(owner, make_client, outbox, org["id"])
    t = now()
    win = {"opensAt": (t + timedelta(hours=1)).isoformat(), "closesAt": (t + timedelta(hours=2)).isoformat()}
    r = await c.post(
        f"/api/org/{org['id']}/playground/sets",
        json={"title": "Drive", "kind": "drive", "problem": "sum-even", "groupIds": [g["id"]], **win},
    )
    assert r.status_code == 404
    own = await c.post(
        f"/api/org/{org['id']}/playground/sets",
        json={"title": "Practice", "problem": "sum-even", "groupIds": [g["id"]]},
    )
    assert own.status_code == 404  # pg-hij: without Drives, Nm7's ready practice sets only (POST /ready)


async def test_erase_takes_the_person_off_the_lists(make_client, outbox, db, sandbox):
    from app.core.db import PLAYGROUND_TEST_SETS
    from app.trust import retention as R

    sess, cid, people = await company_with_people(make_client, outbox, db, n=1)
    co = make_client()
    tid = (await create(co, sess, cid)).json()["id"]
    await co.post(f"/api/company/{cid}/playground/tests/{tid}/send", json={"people": [people[0][1]]}, headers=H(sess))
    await people[0][0].post(f"{ME}/{tid}/start")
    await R.erase_user(db, people[0][1])
    assert (await db[PLAYGROUND_TEST_SETS].find_one({"_id": tid}))["sent"] == []
    assert await db[PLAYGROUND_TESTS].count_documents({"user_id": people[0][1]}) == 0
