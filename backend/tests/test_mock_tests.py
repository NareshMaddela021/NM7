"""Nm7 Practice, mock company tests (API): the test list, starting and resuming, autosave, the server's section clock
(auto-advance, resume with the right time left), deadline enforcement with the grace, submit, no right answers before
the test is over, coding results, honesty counts (warnings only), the report, other people's attempts, and DPDP: in the
retention schedule, cleaned by the daily job, erased with the account and in "Download my data"."""

from datetime import timedelta

import pytest

from app.core.db import MOCK_ATTEMPTS
from app.core.time import now
from app.me.erase import erase_user_data
from app.seek.mock import engine as E
from app.seek.mock import router as mock_router
from app.trust import retention as R
from tests.conftest import signup

URL = "/api/me/mock"


def keys(x):
    """Every key in a JSON answer, at any depth."""
    if isinstance(x, dict):
        return set(x) | {k for v in x.values() for k in keys(v)}
    if isinstance(x, list):
        return {k for v in x for k in keys(v)}
    return set()


@pytest.fixture
def clock(monkeypatch):
    state = {"t": now()}
    monkeypatch.setattr(mock_router, "now", lambda: state["t"])
    return state


def tick(clock, **kw):
    clock["t"] = clock["t"] + timedelta(**kw)


async def start(client):
    r = await client.post(f"{URL}/attempts", json={"testId": "general-campus"})
    assert r.status_code == 200, r.text
    return r.json()


async def test_list_shows_the_general_campus_test(client, outbox):
    await signup(client, outbox)
    r = (await client.get(URL)).json()
    assert r["attempts"] == [] and r["running"] is None
    t = r["tests"][0]
    assert t["id"] == "general-campus" and t["name"] == "General campus test"
    assert [(s["name"], s["count"], s["seconds"]) for s in t["sections"]] == [
        ("Numerical", 20, 1500),
        ("Logical reasoning", 20, 1500),
        ("Verbal", 20, 1200),
        ("Coding", 2, 2700),
    ]


async def test_signed_in_only(client):
    assert (await client.get(URL)).status_code == 401
    assert (await client.post(f"{URL}/attempts", json={"testId": "general-campus"})).status_code == 401


async def test_start_resume_and_no_answers_before_the_end(client, outbox, clock):
    await signup(client, outbox)
    a = await start(client)
    assert a["status"] == "running" and a["resumed"] is False
    sec = a["section"]
    assert sec["id"] == "numerical" and sec["remainingMs"] == 25 * 60 * 1000 and len(sec["questions"]) == 20
    assert not keys(a) & {"answer", "right", "solution", "summary"}
    # starting again resumes the same attempt; the list shows it as running
    again = await start(client)
    assert again["id"] == a["id"] and again["resumed"] is True
    assert (await client.get(URL)).json()["running"]["id"] == a["id"]

    qid = sec["questions"][0]["qid"]
    tick(clock, minutes=4)
    r = await client.put(
        f"{URL}/attempts/{a['id']}/answers", json={"section": 0, "qid": qid, "choice": 2, "seconds": 50}
    )
    assert r.status_code == 200, r.text
    assert r.json()["item"] == {"qid": qid, "choice": 2, "flagged": False, "visited": True, "seconds": 50}
    await client.put(f"{URL}/attempts/{a['id']}/answers", json={"section": 0, "qid": qid, "flagged": True})
    # a reload: the saved answer and the time left by the server's clock
    tick(clock, minutes=6)
    back = (await client.get(f"{URL}/attempts/{a['id']}")).json()
    assert back["section"]["remainingMs"] == 15 * 60 * 1000
    assert back["section"]["items"][0] == {"qid": qid, "choice": 2, "flagged": True, "visited": True, "seconds": 50}
    assert not keys(back) & {"answer", "right"}


async def test_the_server_moves_on_at_the_deadline_and_refuses_late_saves(client, outbox, clock, db):
    await signup(client, outbox)
    a = await start(client)
    q0, q1 = (x["qid"] for x in a["section"]["questions"][:2])
    tick(clock, minutes=25, seconds=4)  # a save on its way when the time ran out still counts
    r = await client.put(f"{URL}/attempts/{a['id']}/answers", json={"section": 0, "qid": q0, "choice": 1})
    assert r.status_code == 200 and r.json()["current"] == 1
    tick(clock, seconds=10)  # past the grace
    r = await client.put(f"{URL}/attempts/{a['id']}/answers", json={"section": 0, "qid": q1, "choice": 1})
    assert r.status_code == 409 and r.json()["error"]["code"] == "time_up"
    view = (await client.get(f"{URL}/attempts/{a['id']}")).json()
    assert view["section"]["id"] == "logical"
    assert view["section"]["remainingMs"] == (25 * 60 - 14) * 1000  # it started at the first section's deadline
    assert [s["state"] for s in view["sections"]] == ["done", "current", "upcoming", "upcoming"]
    doc = await db[MOCK_ATTEMPTS].find_one({})
    items = doc["sections"][0]["items"]
    assert items[0]["choice"] == 1 and items[1]["choice"] is None


async def test_an_expired_section_closes_on_the_next_request_even_after_a_long_break(client, outbox, clock, db):
    await signup(client, outbox)
    a = await start(client)
    tick(clock, hours=3)
    r = (await client.get(f"{URL}/attempts/{a['id']}")).json()
    assert r["status"] == "finished" and r["summary"]["max"] == 80
    assert [s["endedBy"] for s in r["sections"]] == ["time"] * 4
    assert (await client.get(URL)).json()["running"] is None


async def test_submit_sections_coding_results_and_the_report(client, outbox, clock):
    await signup(client, outbox)
    a = await start(client)
    aid = a["id"]
    for idx in range(3):
        view = (await client.get(f"{URL}/attempts/{aid}")).json()
        assert view["section"]["index"] == idx
        for q in view["section"]["questions"][:5]:
            right = E.answer_of(q["qid"])
            await client.put(f"{URL}/attempts/{aid}/answers", json={"section": idx, "qid": q["qid"], "choice": right})
        tick(clock, minutes=3)
        r = await client.post(f"{URL}/attempts/{aid}/sections/{idx}/submit")
        assert r.status_code == 200, r.text
        assert (await client.post(f"{URL}/attempts/{aid}/sections/{idx}/submit")).status_code == 409  # never reopens
    view = (await client.get(f"{URL}/attempts/{aid}")).json()
    assert view["section"]["kind"] == "coding" and len(view["section"]["problems"]) == 2
    p0, p1 = (p["pid"] for p in view["section"]["problems"])
    body = {"section": 3, "pid": p0, "lang": "python", "code": "def solve(n):\n    return n\n"}
    assert (await client.put(f"{URL}/attempts/{aid}/code", json=body)).status_code == 200
    result = {"passed": 10, "total": 10, "verdict": "accepted", "cases": [{"ok": True, "input": "n = 2", "got": "2"}]}
    r = await client.put(f"{URL}/attempts/{aid}/code", json={"section": 3, "pid": p0, "result": result})
    assert r.json()["result"]["verdict"] == "accepted"
    bad = {"section": 3, "pid": p1, "lang": "cobol", "code": "x"}
    assert (await client.put(f"{URL}/attempts/{aid}/code", json=bad)).status_code == 422
    elsewhere = {"section": 3, "pid": "basics-e99", "code": "x"}
    assert (await client.put(f"{URL}/attempts/{aid}/code", json=elsewhere)).status_code == 404
    reload = (await client.get(f"{URL}/attempts/{aid}")).json()
    assert reload["section"]["problems"][0]["code"].startswith("def solve")
    tick(clock, minutes=10)
    report = (await client.post(f"{URL}/attempts/{aid}/sections/3/submit")).json()
    assert report["status"] == "finished"
    s = {x["id"]: x for x in report["sections"]}
    assert s["numerical"]["score"] == 5 and s["numerical"]["skipped"] == 15 and s["numerical"]["usedSeconds"] == 180
    assert s["coding"]["score"] == 10 and s["coding"]["problems"][0]["result"]["cases"][0]["got"] == "2"
    assert report["summary"]["score"] == 25 and report["summary"]["max"] == 80
    item = s["numerical"]["items"][0]
    assert item["right"] is True and item["answer"] == item["choice"]
    assert not any(t["weak"] for t in report["topics"])  # every answered question was right; skipped never count
    hist = (await client.get(URL)).json()["attempts"]
    assert hist[0]["id"] == aid and hist[0]["score"] == 25 and hist[0]["status"] == "finished"


async def test_honesty_counts_are_warnings_only(client, outbox, clock):
    await signup(client, outbox)
    a = await start(client)
    for kind in ("tab", "tab", "fullscreen"):
        r = await client.post(f"{URL}/attempts/{a['id']}/honesty", json={"kind": kind})
        assert r.status_code == 200
    assert r.json() == {"honesty": {"tab": 2, "fullscreen": 1}, "status": "running"}  # still running
    assert (await client.post(f"{URL}/attempts/{a['id']}/honesty", json={"kind": "copy"})).status_code == 422
    view = (await client.get(f"{URL}/attempts/{a['id']}")).json()
    assert view["status"] == "running" and view["honesty"] == {"tab": 2, "fullscreen": 1}
    tick(clock, hours=3)
    report = (await client.get(f"{URL}/attempts/{a['id']}")).json()
    assert report["honesty"] == {"tab": 2, "fullscreen": 1}
    r = await client.post(f"{URL}/attempts/{a['id']}/honesty", json={"kind": "tab"})
    assert r.json()["honesty"]["tab"] == 2  # not counted once the test is over


async def test_other_people_cannot_see_or_change_an_attempt(client, outbox, make_client, clock):
    await signup(client, outbox)
    a = await start(client)
    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    assert (await other.get(f"{URL}/attempts/{a['id']}")).status_code == 404
    qid = a["section"]["questions"][0]["qid"]
    body = {"section": 0, "qid": qid, "choice": 1}
    assert (await other.put(f"{URL}/attempts/{a['id']}/answers", json=body)).status_code == 404
    assert (await other.get(f"{URL}/attempts/not-an-id")).status_code == 404
    assert (await client.post(f"{URL}/attempts", json={"testId": "astrology"})).status_code == 404


async def test_submit_test_closes_every_section_once_for_the_owner_only(client, outbox, make_client, clock, db):
    await signup(client, outbox)
    a = await start(client)
    aid = a["id"]
    q = a["section"]["questions"][0]["qid"]
    await client.put(f"{URL}/attempts/{aid}/answers", json={"section": 0, "qid": q, "choice": E.answer_of(q)})
    tick(clock, minutes=2, microseconds=345678)  # times are cut to whole ms, so the Mongo round trip changes nothing
    # someone else gets the same 404 as every other route, and nothing changes
    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    assert (await other.post(f"{URL}/attempts/{aid}/submit")).status_code == 404
    assert (await other.post(f"{URL}/attempts/not-an-id/submit")).status_code == 404
    assert (await client.get(f"{URL}/attempts/{aid}")).json()["status"] == "running"

    r = await client.post(f"{URL}/attempts/{aid}/submit")
    assert r.status_code == 200, r.text
    report = r.json()
    assert report["status"] == "finished"
    s = {x["id"]: x for x in report["sections"]}
    assert s["numerical"]["score"] == 1 and s["numerical"]["usedSeconds"] == 120
    for sid in ("logical", "verbal", "coding"):  # never started: unanswered, 0 marks, 0 time
        sec = s[sid]
        assert sec["score"] == 0 and sec["answered"] == 0 and sec["usedSeconds"] == 0
    assert report["summary"]["score"] == 1
    doc = await db[MOCK_ATTEMPTS].find_one({})
    assert doc["status"] == "finished" and {x["ended_by"] for x in doc["sections"]} == {"submit"}
    assert len({x["ended_at"] for x in doc["sections"]}) == 1

    # again (a double click, a retry): the same finished report, nothing changes
    tick(clock, minutes=1)
    again = await client.post(f"{URL}/attempts/{aid}/submit")
    assert again.status_code == 200 and again.json() == report
    assert (await client.get(f"{URL}/attempts/{aid}")).json() == report
    late = await client.put(f"{URL}/attempts/{aid}/answers", json={"section": 0, "qid": q, "choice": 0})
    assert late.status_code == 409
    assert (await client.get(URL)).json()["running"] is None


async def test_retention_erase_and_export(client, outbox, db, clock, monkeypatch):
    from app.hire.vetting import access

    async def public(db):  # Download my data lives on the vetting router, open once the engine is public
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)
    me = await signup(client, outbox)
    dt = R.TYPES["mock_tests"]
    assert (dt.days, dt.min_days, dt.max_days) == (1095, 90, 1825)  # the same as the aptitude tests
    assert dt.collection == MOCK_ATTEMPTS and dt.field == "created_at" and dt.purpose is None
    a = await start(client)
    await client.post(f"{URL}/attempts/{a['id']}/honesty", json={"kind": "tab"})
    await db[MOCK_ATTEMPTS].insert_one(
        {
            "user_id": me["id"],
            "test_id": "general-campus",
            "status": "finished",
            "created_at": now() - timedelta(days=1100),
        }
    )
    assert await R.clean_type(db, dt, 1095, now()) == 1
    assert await db[MOCK_ATTEMPTS].count_documents({"user_id": me["id"]}) == 1
    labels = [x["label"] for x in await R.schedule(db)]
    assert any(x.startswith("Mock company tests") for x in labels)
    ex = (await client.get("/api/me/data-export")).json()
    assert ex["mockTests"][0]["test_id"] == "general-campus" and ex["mockTests"][0]["honesty"]["tab"] == 1
    assert "user_id" not in ex["mockTests"][0]
    out = await erase_user_data(db, me["id"])
    assert out["mock_tests"] == 1
    assert await db[MOCK_ATTEMPTS].count_documents({"user_id": me["id"]}) == 0


async def test_the_list_has_the_six_company_tests_with_their_notes(client, outbox):
    await signup(client, outbox)
    tests = {t["id"]: t for t in (await client.get(URL)).json()["tests"]}
    assert list(tests)[1:] == ["tcs-nqt", "infosys", "wipro", "accenture", "cognizant-genc", "capgemini"]
    assert tests["wipro"]["company"] == "Wipro" and tests["wipro"]["notIncluded"] == ["Essay"]
    assert tests["accenture"]["blocks"][0]["seconds"] == 90 * 60
    assert tests["general-campus"]["company"] is None and tests["general-campus"]["notIncluded"] == []


async def test_a_shared_timer_block_is_enforced_by_the_server(client, outbox, clock, db):
    await signup(client, outbox)
    r = await client.post(f"{URL}/attempts", json={"testId": "accenture"})
    a = r.json()
    aid, block = a["id"], a["section"]["blockSections"]
    assert a["section"]["block"] == "cognitive" and block[0] == 0 and len(block) >= 3
    assert a["section"]["remainingMs"] == 90 * 60 * 1000
    tick(clock, minutes=10)
    moved = (await client.post(f"{URL}/attempts/{aid}/sections/{block[-1]}/open")).json()
    assert moved["section"]["index"] == block[-1] and moved["section"]["remainingMs"] == 80 * 60 * 1000
    coding = len(block)
    r = await client.post(f"{URL}/attempts/{aid}/sections/{coding}/open")
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_in_block"
    q = a["section"]["questions"][0]["qid"]  # a save to another section of the block still counts
    assert (
        await client.put(f"{URL}/attempts/{aid}/answers", json={"section": 0, "qid": q, "choice": 1})
    ).status_code == 200
    tick(clock, minutes=80)
    view = (await client.get(f"{URL}/attempts/{aid}")).json()
    assert view["section"]["index"] == coding and view["section"]["remainingMs"] == 45 * 60 * 1000
    assert [s["state"] for s in view["sections"]] == ["done"] * coding + ["current"]
    r = await client.post(f"{URL}/attempts/{aid}/sections/0/open")
    assert r.status_code == 409  # a finished block never reopens
    doc = await db[MOCK_ATTEMPTS].find_one({})
    assert {s["ended_by"] for s in doc["sections"][:coding]} == {"time"}


async def test_an_sql_question_takes_sqlite_and_a_clipped_result(client, outbox, clock):
    await signup(client, outbox)
    a = (await client.post(f"{URL}/attempts", json={"testId": "cognizant-genc"})).json()
    aid = a["id"]
    for idx in range(3):
        assert (await client.post(f"{URL}/attempts/{aid}/sections/{idx}/submit")).status_code == 200
    view = (await client.get(f"{URL}/attempts/{aid}")).json()
    sql = next(p for p in view["section"]["problems"] if p["type"] == "sql")
    assert sql["lang"] == "sqlite"
    body = {"section": 3, "pid": sql["pid"], "lang": "python", "code": "x"}
    r = await client.put(f"{URL}/attempts/{aid}/code", json=body)
    assert r.status_code == 400 and r.json()["error"]["code"] == "bad_lang"
    result = {
        "passed": 3,
        "total": 3,
        "verdict": "accepted",
        "cases": [{"ok": True, "input": "Sample rows", "got": "4 rows"}],
    }
    body = {"section": 3, "pid": sql["pid"], "lang": "sqlite", "code": "SELECT 1;", "result": result}
    r = await client.put(f"{URL}/attempts/{aid}/code", json=body)
    assert r.status_code == 200 and r.json()["result"]["verdict"] == "accepted"
    report = (await client.post(f"{URL}/attempts/{aid}/sections/3/submit")).json()
    p = next(p for p in report["sections"][3]["problems"] if p["type"] == "sql")
    assert p["code"] == "SELECT 1;" and p["marks"] == 10 and p["result"]["cases"][0]["input"] == "Sample rows"
