# ruff: noqa: E501  (long assertion lines)
"""Contests (API, with MongoDB; CI): hidden until start through every student endpoint, register until start, the
server-held timer (409 after the end, nothing stored), Run on samples / Submit on hidden tests through the test
sandbox, scoring on the live board with only rank, name, college, score, solved and time, Show as Anonymous, blocks,
final results and activity points, the copy check with Admin Keep / Disqualify and a reason in the audit log, the
publish gate (every reference must pass), practise-after mode, and DPDP (Download my data, erase, retention). The
same rules run without a database in test_contest_rules.py and test_contest_flow.py. Fake people only."""

from datetime import timedelta

import pytest

from app.contests import board as B
from app.contests import service as SV
from app.core.db import AUDIT_LOG, CONTEST_ENTRIES, CONTEST_FLAGS, CONTEST_SUBMISSIONS, CONTESTS, FRIEND_BLOCKS
from app.core.time import now
from app.me.erase import erase_user_data
from app.trust import retention as R
from tests.conftest import signup
from tests.contest_problems import add_fake_problems, fake_problems

URL = "/api/me/contests"
CODE = "import sys\n\ndef main():\n    data = sys.stdin.read().split()\n    n, bal = int(data[0]), int(data[1])\n    rides = 0\n    for i in range(n):\n        fare = int(data[2 + i])\n        if fare <= bal:\n            bal -= fare\n            rides += 1\n    print(rides, bal)\n\nmain()\n"


@pytest.fixture(autouse=True)
def fresh():
    B.forget()
    yield
    B.forget()


async def contest(db, cid="coding-test-1", start_in=timedelta(hours=2), minutes=90):
    t = now()
    await db[CONTESTS].insert_one({"_id": cid, "kind": "coding", "title": "Weekly Coding Contest, test", "start_at": t + start_in,
                                   "end_at": t + start_in + timedelta(minutes=minutes), "status": "published", "scoring": "solved_time",
                                   "created_at": t})  # fmt: skip
    await add_fake_problems(db, cid)
    return cid


async def shift(db, cid, start_in, minutes=90):
    t = now()
    await db[CONTESTS].update_one(
        {"_id": cid}, {"$set": {"start_at": t + start_in, "end_at": t + start_in + timedelta(minutes=minutes)}}
    )
    B.forget()


async def person(make_client, outbox, email, name):
    c = make_client()
    uid = (await signup(c, outbox, email=email, name=name))["id"]
    return c, uid


async def test_signed_out_is_refused(client):
    assert (await client.get(URL)).status_code == 401


async def test_hidden_until_start_register_timer_and_board(make_client, outbox, db):
    cid = await contest(db)
    a, ua = await person(make_client, outbox, "asha@example.com", "Asha Rao")
    b, ub = await person(make_client, outbox, "ravi@example.com", "Ravi Kumar")
    c, uc = await person(make_client, outbox, "kiran@example.com", "Kiran Das")
    probs = await SV.problems_of(db, cid)
    secrets = (
        [p["title"] for p in probs]
        + [p["statement"][:40] for p in probs]
        + [p["reference"]["python"][:40] for p in probs]
    )
    ov = await a.get(URL)
    dt = await a.get(f"{URL}/{cid}")
    bd = await a.get(f"{URL}/{cid}/board")
    pr = await a.get(f"{URL}/{cid}/problems/{probs[0]['_id']}")
    assert ov.status_code == dt.status_code == bd.status_code == 200 and pr.status_code == 409
    for r in (ov, dt, bd, pr):
        for s in secrets:
            assert s not in r.text
    assert ov.json()["next"]["phase"] == "upcoming" and [x["points"] for x in ov.json()["thisWeek"]] == [3, 4, 5, 7]
    run = await a.post(f"{URL}/{cid}/problems/{probs[0]['_id']}/run", json={"language": "python", "code": CODE})
    assert run.status_code == 409
    for cl, anon in ((a, False), (b, False), (c, True)):
        r = await cl.post(f"{URL}/{cid}/register", json={"anonymous": anon})
        assert r.status_code == 200 and r.json()["registered"] is True

    await shift(db, cid, -timedelta(minutes=10))  # live now
    pr = await a.get(f"{URL}/{cid}/problems/{probs[0]['_id']}")
    assert pr.status_code == 200 and pr.json()["problem"]["title"] == probs[0]["title"]
    assert probs[0]["hidden"][-1]["stdin"] not in pr.text and "solutions" not in pr.json()["problem"]
    late, _ = await person(make_client, outbox, "late@example.com", "Late Comer")
    assert (await late.post(f"{URL}/{cid}/register", json={})).json()["error"]["code"] == "registration_closed"
    r = await a.post(f"{URL}/{cid}/problems/{probs[0]['_id']}/run", json={"language": "python", "code": CODE})
    assert r.status_code == 200 and r.json()["kind"] == "run" and r.json()["total"] == 2
    r = await a.post(
        f"{URL}/{cid}/problems/{probs[0]['_id']}/submit", json={"language": "python", "code": "# MOCK:FAIL"}
    )
    assert r.status_code == 200 and r.json()["verdict"] == "wrong" and r.json()["counted"]
    r = await a.post(f"{URL}/{cid}/problems/{probs[0]['_id']}/submit", json={"language": "python", "code": CODE})
    assert r.json()["verdict"] == "accepted" and "expected" not in r.text
    await b.post(f"{URL}/{cid}/problems/{probs[1]['_id']}/submit", json={"language": "python", "code": CODE})
    await c.post(f"{URL}/{cid}/problems/{probs[0]['_id']}/submit", json={"language": "python", "code": CODE})
    assert (
        await late.post(f"{URL}/{cid}/problems/{probs[0]['_id']}/submit", json={"language": "python", "code": CODE})
    ).status_code == 403
    await a.post(f"{URL}/{cid}/honesty", json={"kind": "tab"})

    d = (await c.get(f"{URL}/{cid}/board")).json()
    # Kiran's accept and Asha's came at about the same time, but Asha has 5 minutes for a wrong submit
    assert [(r["rank"], r["name"], r["score"]) for r in d["rows"]] == [
        (1, "Ravi Kumar", 4),
        (2, "Kiran Das", 3),
        (3, "Asha Rao", 3),
    ]
    assert all(set(r) == {"rank", "name", "college", "score", "solved", "time", "me"} for r in d["rows"])
    assert d["me"]["name"] == "Kiran Das" and d["refreshSeconds"] == 30
    other = (await a.get(f"{URL}/{cid}/board")).json()
    assert "Kiran" not in str(other["rows"]) and "Anonymous" in [r["name"] for r in other["rows"]]
    assert "@example.com" not in str(other) and ua not in str(other)
    await db[FRIEND_BLOCKS].insert_one({"_id": f"{ub}:{ua}", "blocker": ub, "blocked": ua})
    B.forget()
    d = (await a.get(f"{URL}/{cid}/board")).json()
    assert "Ravi Kumar" not in [r["name"] for r in d["rows"]] and d["total"] == 3

    # the server's timer: at the end everything locks, nothing late is stored
    await shift(db, cid, -timedelta(minutes=91))
    n = await db[CONTEST_SUBMISSIONS].count_documents({"contest_id": cid})
    r = await b.post(f"{URL}/{cid}/problems/{probs[0]['_id']}/submit", json={"language": "python", "code": CODE})
    assert r.status_code == 409 and r.json()["error"]["code"] == "contest_over"
    assert await db[CONTEST_SUBMISSIONS].count_documents({"contest_id": cid}) == n
    pr = (await a.get(f"{URL}/{cid}/problems/{probs[0]['_id']}")).json()
    assert pr["problem"]["solutions"]["python"] and pr["problem"]["explanation"]
    r = await b.post(
        f"{URL}/{cid}/problems/{probs[2]['_id']}/submit", json={"language": "python", "code": CODE, "mode": "practice"}
    )
    assert r.status_code == 200 and r.json()["practice"] is True and r.json()["counted"] is False

    # final results through the automation hook, 15 minutes after the end
    await shift(db, cid, -timedelta(minutes=106))
    out = await SV.pass_(db, None)
    assert out["final"] == 1
    e = await db[CONTEST_ENTRIES].find_one({"_id": f"{cid}:{ub}"})
    assert e["rank"] == 1 and e["points"] == 20 + 50 + 10
    sh = (await b.get(f"{URL}/{cid}/share")).json()
    assert sh["text"] == "Rank 1 of 3 in the Weekly Coding Contest"
    card = await b.post("/api/me/shares", json={"kind": "contest", "item": cid})
    assert card.status_code == 201, card.text


async def test_college_contests_are_not_public(make_client, outbox, db):
    """A contest with an org_id, or of a kind whose audience is not everyone (C4's "college"), is never on the public
    pages: 404 on detail, register, problems, submit and board, and left out of the Contests list."""
    pub = await contest(db, "coding-public-1")
    org = await contest(db, "coding-org-1")
    col = await contest(db, "college-org-1")
    await db[CONTESTS].update_one({"_id": org}, {"$set": {"org_id": "org-fake-1"}})
    await db[CONTESTS].update_one({"_id": col}, {"$set": {"kind": "college", "org_id": "org-fake-1"}})
    a, _ = await person(make_client, outbox, "asha@example.com", "Asha Rao")
    ov = await a.get(URL)
    assert ov.status_code == 200 and ov.json()["next"]["id"] == pub
    assert org not in ov.text and col not in ov.text
    for cid in (org, col):
        pid = (await SV.problems_of(db, cid))[0]["_id"]
        for r in (
            await a.get(f"{URL}/{cid}"),
            await a.post(f"{URL}/{cid}/register", json={}),
            await a.get(f"{URL}/{cid}/board"),
            await a.get(f"{URL}/{cid}/problems/{pid}"),
            await a.post(
                f"{URL}/{cid}/problems/{pid}/submit", json={"language": "python", "code": CODE, "mode": "contest"}
            ),
        ):
            assert r.status_code == 404, (cid, r.text)
        assert await B.contest_entries(db, cid) == []


async def test_admin_publish_gate_flags_keep_disqualify_and_audit(make_client, outbox, admin_client, db):
    adm = await admin_client()
    start = int((now() + timedelta(days=3)).timestamp() * 1000)
    r = await adm.post(
        "/api/admin/contests",
        json={"kind": "coding", "title": "Weekly Coding Contest, admin test", "startAt": start, "minutes": 90},
    )
    assert r.status_code == 200, r.text
    cid = r.json()["contest"]["id"]
    bad = {"title": "Sum two", "level": "easy", "points": 3, "statement": "Add two numbers.", "samples": [{"stdin": "1 2", "expected": "3"}],
           "hidden": [{"stdin": "2 2", "expected": "4"}] * 3, "reference": {"python": "# TODO"}, "explanation": "Add them."}  # fmt: skip
    r = await adm.post(f"/api/admin/contests/{cid}/problems", json={"problem": bad})
    assert r.status_code == 200 and r.json()["problems"][0]["hidden"]
    r = await adm.post(f"/api/admin/contests/{cid}/publish")
    assert r.status_code == 409 and r.json()["error"]["issues"]
    r = await adm.post(f"/api/admin/contests/{cid}/validate")
    assert r.status_code == 200 and r.json()["problems"][0]["validated"]["ok"] is False  # the test sandbox: TODO fails
    pid = r.json()["problems"][0]["id"]
    good = {**bad, "reference": {"python": "a, b = map(int, input().split())\nprint(a + b)\n"}}
    await adm.put(f"/api/admin/contests/{cid}/problems/{pid}", json={"problem": good})
    r = await adm.post(f"/api/admin/contests/{cid}/validate")
    assert r.json()["problems"][0]["validated"]["ok"] is True
    r = await adm.post(f"/api/admin/contests/{cid}/publish")
    assert r.status_code == 200 and r.json()["contest"]["status"] == "published"
    prev = (await adm.get(f"/api/admin/contests/{cid}/preview")).json()
    assert prev["problems"][0]["title"] == "Sum two" and "hidden" not in prev["problems"][0]
    student, _ = await person(make_client, outbox, "asha@example.com", "Asha Rao")
    assert "Sum two" not in (await student.get(URL)).text  # published, before start: hidden
    assert (await student.get("/api/admin/contests")).status_code in (401, 403)

    # the copy check on a finished contest, then Keep / Disqualify with a reason
    cid2 = await contest(db, "coding-test-2", start_in=-timedelta(minutes=30))
    a, ua = await person(make_client, outbox, "ravi@example.com", "Ravi Kumar")
    b, ub = await person(make_client, outbox, "kiran@example.com", "Kiran Das")
    await shift(db, cid2, timedelta(minutes=5))
    for cl in (a, b):
        await cl.post(f"{URL}/{cid2}/register", json={})
    await shift(db, cid2, -timedelta(minutes=30))
    p0 = (await SV.problems_of(db, cid2))[0]["_id"]
    await a.post(f"{URL}/{cid2}/problems/{p0}/submit", json={"language": "python", "code": CODE})
    await b.post(
        f"{URL}/{cid2}/problems/{p0}/submit", json={"language": "python", "code": CODE.replace("rides", "count")}
    )
    await shift(db, cid2, -timedelta(minutes=110))
    await SV.pass_(db, None)
    d = (await adm.get(f"/api/admin/contests/{cid2}")).json()
    assert (
        len(d["flags"]) == 1
        and d["flags"][0]["state"] == "open"
        and {p["name"] for p in d["flags"][0]["people"]} == {"Ravi Kumar", "Kiran Das"}
    )
    fid = d["flags"][0]["id"]
    assert (await db[CONTEST_ENTRIES].find_one({"_id": f"{cid2}:{ub}"}))["disqualified"] is False  # never automatic
    r = await adm.post(f"/api/admin/contests/flags/{fid}", json={"decision": "keep", "reason": "x"})
    assert r.status_code == 400
    r = await adm.post(
        f"/api/admin/contests/flags/{fid}",
        json={"decision": f"disqualify:{ub}", "reason": "Same program as another entry"},
    )
    assert r.status_code == 200 and r.json()["disqualified"] == [ub]
    assert (await db[CONTEST_FLAGS].find_one({"_id": fid}))["reason"] == "Same program as another entry"
    log = await db[AUDIT_LOG].find_one({"action": "contest.flag_disqualified"})
    assert log and log["data"]["reason"] == "Same program as another entry"
    e = await db[CONTEST_ENTRIES].find_one({"_id": f"{cid2}:{ub}"})
    assert e["disqualified"] and e["rank"] is None
    assert (await db[CONTEST_ENTRIES].find_one({"_id": f"{cid2}:{ua}"}))[
        "points"
    ] > 0  # the other one kept, points given
    names = [r["name"] for r in (await a.get(f"{URL}/{cid2}/board")).json()["rows"]]
    assert names == ["Ravi Kumar"]


async def test_download_my_data_erase_and_retention(make_client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    cid = await contest(db, "coding-test-3")
    a, ua = await person(make_client, outbox, "asha@example.com", "Asha Rao")
    await a.post(f"{URL}/{cid}/register", json={"anonymous": True})
    await shift(db, cid, -timedelta(minutes=5))
    p0 = (await SV.problems_of(db, cid))[0]["_id"]
    await a.post(f"{URL}/{cid}/problems/{p0}/submit", json={"language": "python", "code": CODE})
    exp = (await a.get("/api/me/data-export")).json()["contests"]
    assert exp["registrations"][0]["anonymous"] is True and exp["submissions"][0]["code"] == CODE
    keys = {x["key"] for x in await R.schedule(db)}
    assert {"contest_registrations", "contest_submissions", "contest_entries", "contest_flags"} <= keys
    out = await erase_user_data(db, ua)
    assert out["contest_registrations"] == 1 and out["contest_submissions"] == 1
    assert await db[CONTEST_SUBMISSIONS].count_documents({"user_id": ua}) == 0


async def test_admin_imports_a_problems_file_into_a_draft_only(admin_client, db):
    adm = await admin_client()
    start = int((now() + timedelta(days=3)).timestamp() * 1000)
    r = await adm.post(
        "/api/admin/contests",
        json={"kind": "coding", "title": "Weekly Coding Contest, import test", "startAt": start, "minutes": 90},
    )
    cid = r.json()["contest"]["id"]
    bad = {"problems": [{**fake_problems(1)[0], "hidden": []}]}
    r = await adm.post(f"/api/admin/contests/{cid}/import", json={"data": bad})
    assert r.status_code == 400 and "Problem 1 (a): Add 3 to" in r.text
    r = await adm.post(f"/api/admin/contests/{cid}/import", json={"data": {"problems": fake_problems(4)}})
    assert r.status_code == 200, r.text
    assert r.json()["imported"] == {"added": 4, "replaced": 0, "kept": 0}
    assert [p["points"] for p in r.json()["problems"]] == [3, 4, 5, 7]
    assert not any(p["validated"]["ok"] for p in r.json()["problems"])  # Validate still comes first
    r = await adm.post(f"/api/admin/contests/{cid}/import", json={"data": {"problems": fake_problems(4)}})
    assert r.json()["imported"]["kept"] == 4
    await db[CONTESTS].update_one({"_id": cid}, {"$set": {"status": "published"}})
    r = await adm.post(f"/api/admin/contests/{cid}/import", json={"data": {"problems": fake_problems(1)}})
    assert r.status_code == 400 and "draft" in r.text
