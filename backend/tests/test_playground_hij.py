# ruff: noqa: E501, F811  (fixtures imported from other tests)
"""pg-hij: (h) Admin > Coding tests (every round, read only), (i) a company's own coding challenges with Nm7's review
(hidden tests never reach a candidate, only the company's own, only once approved), (j) the simple practice-sets
screen for colleges without the Drives plan (Nm7's ready sets only, simple counts, no drive-day round)."""

import json
from datetime import timedelta

import pytest

from app.core.db import APPLICATIONS, AUDIT_LOG, PLAYGROUND_TEST_SETS
from app.core.time import now
from tests.conftest import signup
from tests.test_college_drives import campus, students
from tests.test_companies_posting import no_ai, verified  # noqa: F401
from tests.test_companies_signup import H, no_network  # noqa: F401
from tests.test_orgs import setup_group
from tests.test_orgs_phase2 import coordinator, second_org
from tests.test_trust_t14 import sandbox  # noqa: F401

ME = "/api/me/playground/tests"
R0 = "/api/me/playground/rounds"
ADM = "/api/admin/playground"
SECRET_IN = "77 88 99 SECRETINPUT"
SECRET_OUT = "SECRETOUTPUT-264"


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


def challenge(**over):
    body = {
        "title": "Reverse the words",
        "statement": "Read one line and print its words in reverse order, separated by one space.",
        "languages": ["python", "javascript"],
        "samples": [{"name": "Sample 1", "stdin": "a b c\n", "expected": "c b a\n"}],
        "hidden": [
            {"name": "secret long", "stdin": SECRET_IN, "expected": SECRET_OUT},
            {"name": "one word", "stdin": "x\n", "expected": "x\n"},
            {"name": "spaces", "stdin": "a  b\n", "expected": "b a\n"},
        ],
        "minutes": 25,
    }
    body.update(over)
    return body


def leak_free(*responses):
    for r in responses:
        text = r.text if hasattr(r, "text") else json.dumps(r)
        assert SECRET_IN not in text and SECRET_OUT not in text and "secret long" not in text and '"hidden"' not in text


async def switch(owner, on=True):
    r = await owner.put(f"{ADM}/challenges/switch", json={"on": on})
    assert r.status_code == 200, r.text


async def shortlisted_person(make_client, outbox, db, cid, email="cand@example.com"):
    c = make_client()
    me = await signup(c, outbox, email=email, name="Cand Person")
    await db[APPLICATIONS].insert_one({"user_id": me["id"], "company_id": cid, "status": "shortlisted", "role": "Dev", "key": email,
                                       "updated_at": now(), "created_at": now()})  # fmt: skip
    return c, me["id"]


# --- (i) company challenges --------------------------------------------------------------------------------------


async def test_challenge_off_switch_review_and_use(owner, make_client, outbox, db, sandbox):
    sess, cid = await verified(make_client(), outbox, db)
    co = make_client()
    base = f"/api/company/{cid}/playground/challenges"
    # OFF by default: the screen doesn't exist for companies
    assert (await co.get(base, headers=H(sess))).status_code == 404
    assert (await co.post(base, json=challenge(), headers=H(sess))).status_code == 404
    await switch(owner)
    assert await db[AUDIT_LOG].count_documents({"action": "playground.challenges_switch"}) == 1
    r = await co.post(base, json=challenge(), headers=H(sess))
    assert r.status_code == 201, r.text
    ch = r.json()
    assert ch["status"] == "review" and ch["hidden"][0]["stdin"] == SECRET_IN  # the company sees its own tests
    chid = ch["id"]
    # not usable in a test while in review, and not offered
    tests = f"/api/company/{cid}/playground/tests"
    probs = (await co.get(f"{tests}/problems", headers=H(sess))).json()
    assert probs["challenges"] == [] and all(p["id"] != chid for p in probs["problems"])
    bad = await co.post(
        tests, json={"title": "Screen", "problem": chid, "languages": ["python"], "minutes": 20}, headers=H(sess)
    )
    assert bad.status_code == 409 and bad.json()["error"]["code"] == "not_approved"
    # Admin: the review list shows it with the hidden tests; send back with a note
    lst = (await owner.get(f"{ADM}/challenges")).json()
    assert [x["id"] for x in lst["items"]] == [chid] and lst["items"][0]["hidden"][0]["expected"] == SECRET_OUT
    assert (await owner.post(f"{ADM}/challenges/{chid}/send-back", json={"note": ""})).status_code == 422
    sb = await owner.post(f"{ADM}/challenges/{chid}/send-back", json={"note": "Add a test with an empty line."})
    assert sb.status_code == 200 and sb.json()["status"] == "sent_back"
    assert (await owner.post(f"{ADM}/challenges/{chid}/approve")).status_code == 409  # only a challenge in review
    mine = (await co.get(f"{base}/{chid}", headers=H(sess))).json()
    assert mine["status"] == "sent_back" and mine["note"] == "Add a test with an empty line."
    # the company fixes it: back to review; Admin approves
    ed = await co.put(f"{base}/{chid}", json=challenge(title="Reverse the words (v2)"), headers=H(sess))
    assert ed.status_code == 200 and ed.json()["status"] == "review" and ed.json()["version"] == 2
    ap = await owner.post(f"{ADM}/challenges/{chid}/approve")
    assert ap.status_code == 200 and ap.json()["status"] == "approved"
    acts = {a["action"] async for a in db[AUDIT_LOG].find({"target": chid})}
    assert {"playground.challenge_sent_back", "playground.challenge_approved"} <= acts
    # now offered and usable; the candidate never gets the hidden tests
    probs = (await co.get(f"{tests}/problems", headers=H(sess))).json()
    assert [p["id"] for p in probs["challenges"]] == [chid]
    leak_free(await co.get(f"{tests}/problems", headers=H(sess)))
    t = await co.post(
        tests, json={"title": "Screen", "problem": chid, "languages": ["python"], "minutes": 20}, headers=H(sess)
    )
    assert t.status_code == 201, t.text
    tid = t.json()["id"]
    leak_free(t, await co.get(tests, headers=H(sess)))
    c0, u0 = await shortlisted_person(make_client, outbox, db, cid)
    await co.post(f"{tests}/{tid}/send", json={"people": [u0]}, headers=H(sess))
    leak_free(await c0.get(ME))
    v = await c0.post(f"{ME}/{tid}/start")
    assert v.status_code == 200, v.text
    assert v.json()["title"] == "Reverse the words (v2)" and v.json()["hiddenCount"] == 3
    leak_free(v, await c0.get(f"{R0}/{v.json()['id']}"), await c0.get(R0))
    sub = await c0.post(
        f"{R0}/{v.json()['id']}/submit", json={"language": "python", "source": "print(' '.join(input().split()[::-1]))"}
    )
    leak_free(sub)
    assert sub.json()["submission"]["total"] == 3 and sub.json()["submission"]["score"] == 100
    # an edit after approval goes back to review: the sent test keeps its copy, a new test can't use it
    await co.put(f"{base}/{chid}", json=challenge(title="Changed"), headers=H(sess))
    assert (await c0.post(f"{ME}/{tid}/start")).json()["title"] == "Reverse the words (v2)"
    again = await co.post(tests, json={"title": "Screen 2", "problem": chid, "minutes": 20}, headers=H(sess))
    assert again.status_code == 409
    # switched off: no new tests from challenges, the screen is gone
    await owner.post(f"{ADM}/challenges/{chid}/approve")
    await switch(owner, False)
    assert (
        await co.post(tests, json={"title": "S3", "problem": chid, "minutes": 20}, headers=H(sess))
    ).status_code == 404
    assert (await co.get(base, headers=H(sess))).status_code == 404


async def test_other_company_cannot_see_edit_or_use(owner, make_client, outbox, db, sandbox):
    await switch(owner)
    sess, cid = await verified(make_client(), outbox, db)
    co = make_client()
    chid = (await co.post(f"/api/company/{cid}/playground/challenges", json=challenge(), headers=H(sess))).json()["id"]
    await owner.post(f"{ADM}/challenges/{chid}/approve")
    s2, c2 = await verified(make_client(), outbox, db, email="priya@gmail.com")
    other = make_client()
    b2 = f"/api/company/{c2}/playground/challenges"
    assert (await other.get(f"{b2}/{chid}", headers=H(s2))).status_code == 404
    assert (await other.put(f"{b2}/{chid}", json=challenge(), headers=H(s2))).status_code == 404
    assert (await other.get(b2, headers=H(s2))).json()["items"] == []
    probs = (await other.get(f"/api/company/{c2}/playground/tests/problems", headers=H(s2))).json()
    assert probs["challenges"] == []
    r = await other.post(
        f"/api/company/{c2}/playground/tests", json={"title": "Steal", "problem": chid, "minutes": 20}, headers=H(s2)
    )
    assert r.status_code == 404
    # nor through the first company's address
    assert (await other.get(f"/api/company/{cid}/playground/challenges", headers=H(s2))).status_code in (401, 403, 404)
    # never in Nm7's shared list (mock interviews, colleges, skill checks)
    c = make_client()
    await signup(c, outbox, email="someone@example.com")
    shared = (await c.get(f"{R0}/problems")).json()
    assert chid not in json.dumps(shared)


async def test_challenge_limits_and_rate_limit(owner, make_client, outbox, db, sandbox):
    await switch(owner)
    sess, cid = await verified(make_client(), outbox, db)
    co = make_client()
    base = f"/api/company/{cid}/playground/challenges"

    async def post(**over):
        return await co.post(base, json=challenge(**over), headers=H(sess))

    assert (await post(hidden=challenge()["hidden"][:2])).status_code == 422  # at least 3 hidden tests
    assert (await post(hidden=[{"name": f"h{i}", "stdin": "1", "expected": "1"} for i in range(31)])).status_code == 422
    assert (await post(languages=["cobol"])).status_code == 400
    assert (await post(languages=[])).status_code == 422
    assert (await post(starters={"java": "class Main {}"})).status_code == 400  # starter for a language not picked
    assert (await post(minutes=500)).status_code == 422
    assert (await post(statement="short")).status_code == 422
    big = [{"name": f"h{i}", "stdin": "x" * 9000, "expected": "y" * 9000} for i in range(10)]
    assert (await post(hidden=big)).json()["error"]["code"] == "too_big"
    assert (
        await post(
            samples=[{"name": "dup", "stdin": "", "expected": "1"}],
            hidden=[{"name": "dup", "stdin": "", "expected": "1"}] * 3,
        )
    ).status_code == 400
    assert (await post(hidden=[{"name": f"h{i}", "stdin": "", "expected": "  "} for i in range(3)])).status_code == 400
    # 5 an hour per company
    for i in range(5):
        assert (await post(title=f"Challenge {i}")).status_code == 201
    r = await post(title="Too many")
    assert r.status_code == 429


async def test_admin_review_needs_admin(owner, admin_client, make_client, outbox, db):
    await switch(owner)
    sess, cid = await verified(make_client(), outbox, db)
    co = make_client()
    chid = (await co.post(f"/api/company/{cid}/playground/challenges", json=challenge(), headers=H(sess))).json()["id"]
    support = await admin_client("support")
    assert (await support.get(f"{ADM}/challenges")).status_code == 403
    assert (await support.post(f"{ADM}/challenges/{chid}/approve")).status_code == 403
    person = make_client()
    await signup(person, outbox, email="p@example.com")
    assert (await person.post(f"{ADM}/challenges/{chid}/approve")).status_code in (401, 403)
    assert (await co.post(f"{ADM}/challenges/{chid}/approve", headers=H(sess))).status_code in (401, 403)
    ops = await admin_client("ops")
    assert (await ops.post(f"{ADM}/challenges/{chid}/approve")).status_code == 200
    assert (
        await ops.put(f"{ADM}/challenges/switch", json={"on": False})
    ).status_code == 403  # the switch: settings role


# --- (h) Admin > Coding tests --------------------------------------------------------------------------------------


async def test_admin_coding_tests_list_filters_counts_paging(owner, admin_client, make_client, outbox, db, sandbox):
    sess, cid = await verified(make_client(), outbox, db)
    co = make_client()
    tests = f"/api/company/{cid}/playground/tests"
    draft = (
        await co.post(tests, json={"title": "Draft test", "problem": "sum-even", "minutes": 20}, headers=H(sess))
    ).json()["id"]
    live = (
        await co.post(tests, json={"title": "Live test", "problem": "sum-even", "minutes": 20}, headers=H(sess))
    ).json()["id"]
    c0, u0 = await shortlisted_person(make_client, outbox, db, cid)
    await co.post(f"{tests}/{live}/send", json={"people": [u0]}, headers=H(sess))
    v = (await c0.post(f"{ME}/{live}/start")).json()
    await c0.post(f"{R0}/{v['id']}/submit", json={"language": "python", "source": "print(1)"})
    org, g = await campus(owner)
    coord, _ = await coordinator(owner, make_client, outbox, org["id"])
    (s0, _), (s1, _) = await students(make_client, outbox, 2)
    sets = f"/api/org/{org['id']}/playground/sets"
    prac = (await coord.post(sets, json={"title": "Practice", "problem": "sum-even", "groupIds": [g["id"]]})).json()[
        "id"
    ]
    v = (await s0.post(f"/api/me/playground/sets/{prac}/start")).json()
    await s0.post(f"{R0}/{v['id']}/submit", json={"language": "python", "source": "MOCK:PASSN=4\nprint(1)"})
    t = now()
    win = {"opensAt": (t + timedelta(hours=1)).isoformat(), "closesAt": (t + timedelta(hours=2)).isoformat()}
    sched = (
        await coord.post(
            sets, json={"title": "Drive", "kind": "drive", "problem": "sum-even", "groupIds": [g["id"]], **win}
        )
    ).json()["id"]
    closed = (
        await coord.post(
            sets, json={"title": "Old drive", "kind": "drive", "problem": "sum-even", "groupIds": [g["id"]], **win}
        )
    ).json()["id"]
    await db[PLAYGROUND_TEST_SETS].update_one(
        {"_id": closed}, {"$set": {"opens_at": t - timedelta(hours=3), "closes_at": t - timedelta(hours=1)}}
    )

    r = await owner.get(f"{ADM}/tests")
    assert r.status_code == 200, r.text
    body = r.json()
    by = {x["id"]: x for x in body["items"]}
    assert body["total"] == 5 and set(by) == {draft, live, prac, sched, closed}
    assert by[draft]["status"] == "draft" and by[draft]["invited"] == 0 and by[draft]["ownerType"] == "company"
    assert by[live]["status"] == "live" and (
        by[live]["invited"],
        by[live]["started"],
        by[live]["finished"],
        by[live]["average"],
    ) == (1, 1, 1, 100)
    assert by[prac]["status"] == "live" and by[prac]["ownerType"] == "college" and by[prac]["owner"] == org["name"]
    assert (by[prac]["invited"], by[prac]["started"], by[prac]["finished"]) == (2, 1, 1) and by[prac][
        "average"
    ] is not None
    assert by[sched]["status"] == "scheduled" and by[closed]["status"] == "closed"
    assert u0 not in r.text and "hidden" not in r.text and "Cand Person" not in r.text  # read only, no people

    # filters
    def ids(d):
        return {x["id"] for x in d["items"]}

    assert ids((await owner.get(f"{ADM}/tests?kind=company")).json()) == {draft, live}
    assert ids((await owner.get(f"{ADM}/tests?kind=company&status=draft")).json()) == {draft}
    assert ids((await owner.get(f"{ADM}/tests?status=live")).json()) == {live, prac}
    assert ids((await owner.get(f"{ADM}/tests?kind=drive&status=closed")).json()) == {closed}
    assert ids((await owner.get(f"{ADM}/tests?kind=college&status=closed")).json()) == set()
    assert (await owner.get(f"{ADM}/tests?kind=nope")).status_code == 422
    # paging: 20 a page
    await db[PLAYGROUND_TEST_SETS].insert_many([{"_id": f"x{i}", "owner": "company", "company_id": cid, "kind": "company", "title": f"T{i}",
                                                 "problem_title": "p", "minutes": 20, "sent": [], "created_at": t - timedelta(days=1)} for i in range(20)])  # fmt: skip
    p1, p2 = (await owner.get(f"{ADM}/tests")).json(), (await owner.get(f"{ADM}/tests?page=2")).json()
    assert p1["total"] == 25 and len(p1["items"]) == 20 and len(p2["items"]) == 5
    assert not {x["id"] for x in p1["items"]} & {x["id"] for x in p2["items"]}
    # admin only (any admin with the jobs role; read only: no change is possible)
    assert (await (await admin_client("support")).get(f"{ADM}/tests")).status_code == 403
    assert (await (await admin_client("ops")).get(f"{ADM}/tests")).status_code == 200
    assert (await c0.get(f"{ADM}/tests")).status_code in (401, 403)
    assert (await coord.get(f"{ADM}/tests")).status_code in (401, 403)


# --- (j) colleges without Drives -----------------------------------------------------------------------------------


async def test_simple_practice_sets_without_drives(owner, make_client, outbox, db, sandbox):
    org, g = await setup_group(owner)  # the free plan: no drives
    c, _ = await coordinator(owner, make_client, outbox, org["id"])
    (s0, _), (s1, _) = await students(make_client, outbox, 2)
    base = f"/api/org/{org['id']}/playground/sets"
    ready = (await c.get(f"{base}/ready")).json()
    assert ready["drives"] is False and any(x["id"] == "sum-even" for x in ready["sets"])
    assert "hidden" not in json.dumps(ready)
    # no own sets and no drive-day round without Drives
    t = now()
    win = {"opensAt": (t + timedelta(hours=1)).isoformat(), "closesAt": (t + timedelta(hours=2)).isoformat()}
    assert (
        await c.post(
            base, json={"title": "Drive", "kind": "drive", "problem": "sum-even", "groupIds": [g["id"]], **win}
        )
    ).status_code == 404
    assert (await c.post(base, json={"title": "Own", "problem": "sum-even", "groupIds": [g["id"]]})).status_code == 404
    # share a ready set
    r = await c.post(f"{base}/ready", json={"problem": "sum-even", "groupIds": [g["id"]]})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    assert r.json()["kind"] == "college" and r.json()["minutes"] == 30
    assert (
        await c.post(f"{base}/ready", json={"problem": "sum-even", "groupIds": [g["id"]]})
    ).status_code == 409  # already shared
    assert (await c.post(f"{base}/ready", json={"problem": "no-such", "groupIds": [g["id"]]})).status_code == 404
    # students see and take it
    mine = (await s0.get(ME)).json()["college"]
    assert mine[0]["id"] == sid
    v = (await s0.post(f"/api/me/playground/sets/{sid}/start")).json()
    await s0.post(f"{R0}/{v['id']}/submit", json={"language": "python", "source": "print(1)"})
    simple = (await c.get(f"{base}/simple")).json()["sets"]
    assert simple[0]["id"] == sid and simple[0]["ready"] is True
    assert simple[0]["counts"] == {"students": 2, "started": 1, "done": 1, "average": 100}
    assert "rows" not in simple[0]
    # a viewer looks but can't share; another college's coordinator: 404; a group outside the org: 404
    viewer, _ = await coordinator(owner, make_client, outbox, org["id"], email="viewer@example.com", role="viewer")
    assert (await viewer.get(f"{base}/simple")).status_code == 200
    assert (await viewer.post(f"{base}/ready", json={"problem": "top-word", "groupIds": [g["id"]]})).status_code == 403
    o2, g2 = await second_org(owner)
    assert (await c.post(f"{base}/ready", json={"problem": "top-word", "groupIds": [g2["id"]]})).status_code == 404
    other, _ = await coordinator(owner, make_client, outbox, o2["id"], email="other@example.com")
    assert (await other.get(f"{base}/simple")).status_code == 404


async def test_with_drives_unchanged(owner, make_client, outbox, sandbox):
    org, g = await campus(owner)
    c, _ = await coordinator(owner, make_client, outbox, org["id"])
    base = f"/api/org/{org['id']}/playground/sets"
    assert (await c.get(f"{base}/ready")).json()["drives"] is True
    assert (
        await c.post(base, json={"title": "Own", "problem": "sum-even", "minutes": 40, "groupIds": [g["id"]]})
    ).status_code == 201
    t = now()
    win = {"opensAt": (t + timedelta(hours=1)).isoformat(), "closesAt": (t + timedelta(hours=2)).isoformat()}
    assert (
        await c.post(
            base, json={"title": "Drive", "kind": "drive", "problem": "sum-even", "groupIds": [g["id"]], **win}
        )
    ).status_code == 201
    assert (await c.post(f"{base}/ready", json={"problem": "top-word", "groupIds": [g["id"]]})).status_code == 201
