# ruff: noqa: E501  (long assertion lines)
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


# ---------- on top of the contest core (C1): its lookup, entry rule, generic routes, board and Admin ----------


async def live_now(db, clock):
    """The two fake contests moved so they are live by the server's real clock (the core's routes use it)."""
    from app.core.time import now

    t = now()
    clock["t"] = t
    for cid, mins in ((SPRINT, 30), (SQLC, 60)):
        await db[CONTESTS].update_one({"_id": cid}, {"$set": {"start_at": t - timedelta(minutes=5),
                                                              "end_at": t + timedelta(minutes=mins - 5)}})  # fmt: skip


def c2_calls(sprint=SPRINT, sqlc=SQLC):
    a, p = f"{SPRINT}-01", f"{SQLC}-01"
    return [("get", f"{URL}/{sprint}/sprint", None), ("put", f"{URL}/{sprint}/sprint/answers", {"pid": a, "choice": 1}),
            ("post", f"{URL}/{sprint}/sprint/finish", None), ("post", f"{URL}/{sprint}/sprint/honesty", {"kind": "tab"}),
            ("get", f"{URL}/{sqlc}/sql", None), ("post", f"{URL}/{sqlc}/sql/{p}/run", {"code": REF}),
            ("post", f"{URL}/{sqlc}/sql/{p}/submit", {"code": REF}), ("post", f"{URL}/{sqlc}/sql/honesty", {"kind": "tab"})]  # fmt: skip


async def call(client, method, url, body):
    return await getattr(client, method)(url, **({"json": body} if body is not None else {}))


async def test_contests_that_are_not_public_are_not_found_on_every_c2_route(client, outbox, db, clock):
    await setup(client, outbox, db, clock)
    await live_now(db, clock)
    await db[CONTESTS].update_many({}, {"$set": {"org_id": "fake-college"}})
    for method, url, body in c2_calls():
        r = await call(client, method, url, body)
        assert r.status_code == 404, (url, r.text)
    await db[CONTESTS].update_many({}, {"$set": {"org_id": None, "status": "draft"}})
    for method, url, body in c2_calls():
        assert (await call(client, method, url, body)).status_code == 404, url
    assert await db[CONTEST_SUBMISSIONS].count_documents({}) == 0


async def test_the_kinds_entry_check_is_honoured_on_c2_routes(client, outbox, db, clock, monkeypatch):
    from app.contests import sprint as SP
    from app.contests import sqlchallenge as SQ

    await setup(client, outbox, db, clock)
    await live_now(db, clock)
    monkeypatch.setitem(SP.APTITUDE.extra, "entry_check", lambda db_, user, c: "Fake testers only.")
    monkeypatch.setitem(SQ.SQL.extra, "entry_check", lambda db_, user, c: False)
    for method, url, body in c2_calls():
        if "honesty" in url:
            continue  # a warning count only, on an existing registration
        r = await call(client, method, url, body)
        assert r.status_code == 403 and r.json()["error"]["code"] == "not_eligible", url
    assert await db[CONTEST_SUBMISSIONS].count_documents({}) == 0


async def test_the_cores_generic_routes_refuse_sprint_and_sql(client, outbox, db, clock):
    await setup(client, outbox, db, clock)
    await live_now(db, clock)
    for cid, pid in ((SPRINT, f"{SPRINT}-01"), (SQLC, f"{SQLC}-01")):
        assert (await client.get(f"{URL}/{cid}/problems/{pid}")).status_code == 404
        for mode in ("contest", "practice"):
            body = {"language": "python", "code": "print(1)", "mode": mode}
            assert (await client.post(f"{URL}/{cid}/problems/{pid}/submit", json=body)).status_code == 404
        assert (await client.post(f"{URL}/{cid}/problems/{pid}/run", json=body)).status_code == 404
    assert await db[CONTEST_SUBMISSIONS].count_documents({}) == 0


async def test_no_sprint_verdict_leaks_on_the_cores_detail_or_board_while_live(client, outbox, db, clock):
    from app.contests import board as B

    B.forget()
    await setup(client, outbox, db, clock)
    await live_now(db, clock)
    for p in APT:
        r = await client.put(f"{URL}/{SPRINT}/sprint/answers", json={"pid": p["_id"], "choice": p["answer"]})
        assert r.status_code == 200 and "verdict" not in r.text
    dt = (await client.get(f"{URL}/{SPRINT}")).json()
    assert all(p["mine"] is None for p in dt["problems"])
    bd = (await client.get(f"{URL}/{SPRINT}/board")).json()
    assert bd["rows"] == [] and bd["me"] is None and bd["hidden"] is True
    B.forget()


async def test_admin_makes_aptitude_and_sql_contests_imports_validates_and_publishes(admin_client, db):
    from app.core.time import now

    adm = await admin_client()
    kinds = {k["key"] for k in (await adm.get("/api/admin/contests")).json()["kinds"]}
    assert {"coding", "aptitude", "sql"} <= kinds
    start = int((now() + timedelta(days=3)).timestamp() * 1000)
    made = {}
    for kind, mins in (("aptitude", 30), ("sql", 60)):
        r = await adm.post(
            "/api/admin/contests",
            json={"kind": kind, "title": f"Fake {kind} contest", "startAt": start, "minutes": mins},
        )
        assert r.status_code == 200, r.text
        made[kind] = r.json()["contest"]["id"]
        assert r.json()["contest"]["status"] == "draft"
    qs = [{**apt_problem(), "key": f"q{i + 1}", "statement": f"Fake question {i + 1}?"} for i in range(30)]
    qs = [{k: v for k, v in q.items() if k != "_id"} for q in qs]
    sq = [{**{k: v for k, v in sql_problem().items() if k != "_id"}, "key": f"p{i + 1}"} for i in range(2)]
    cid = made["aptitude"]
    wrong = await adm.post(f"/api/admin/contests/{cid}/import", json={"data": {"problems": sq}})
    assert wrong.status_code == 400 and "aptitude" in wrong.text
    r = await adm.post(f"/api/admin/contests/{cid}/import", json={"data": {"problems": qs}})
    assert r.status_code == 200, r.text
    assert r.json()["imported"]["added"] == 30
    r = await adm.post(f"/api/admin/contests/{cid}/problems", json={"problem": {"title": "x"}})
    assert r.status_code in (400, 422)
    assert (await adm.post(f"/api/admin/contests/{cid}/publish")).status_code == 409  # not validated yet
    r = await adm.post(f"/api/admin/contests/{cid}/validate")
    assert r.status_code == 200, r.text
    assert all(p["validated"]["ok"] for p in r.json()["problems"])
    pub = await adm.post(f"/api/admin/contests/{cid}/publish")
    assert pub.status_code == 200 and pub.json()["contest"]["status"] == "published"
    prev = (await adm.get(f"/api/admin/contests/{cid}/preview")).json()
    assert len(prev["problems"]) == 30 and "answer" not in str(prev["problems"][0]) and "solution" not in str(prev)
    cid = made["sql"]
    r = await adm.post(f"/api/admin/contests/{cid}/import", json={"data": {"problems": sq}})
    assert r.status_code == 200, r.text
    r = await adm.post(f"/api/admin/contests/{cid}/validate")
    assert r.status_code == 200 and all(p["validated"]["ok"] for p in r.json()["problems"]), r.text
    assert (await adm.post(f"/api/admin/contests/{cid}/publish")).status_code == 200
