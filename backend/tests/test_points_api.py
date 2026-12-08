"""Practice points (API, with MongoDB): every practice hook awards once (coding, SQL, aptitude, daily set, mock test,
learning-path task, essay including queued feedback), GET /api/me/points is owner only, the expert's view of the Job
Profile has the activity grid only with "Show my activity" on, and DPDP: in "Download my data", erased with the
account, in the retention schedule. The rules themselves (cap, grid, streaks, backfill) are in
tests/test_points_rules.py. Fake people and data only."""

import asyncio

import pytest

from app.core.config import get_settings
from app.core.db import POINTS_DAYS, POINTS_LEDGER
from app.core.time import ist_day
from app.me.erase import erase_user_data
from app.seek import daily
from app.seek.essay import ai
from app.seek.mock.engine import bank
from app.trust import retention as R
from tests.conftest import approved_expert, buy, signup

URL = "/api/me/points"
PARA = (
    "Remote work lets people save hours of travel every week and spend that time with family or on learning. "
    "Companies can hire talent from small towns, and employees can work from places where living costs are lower."
)
ESSAY = "\n\n".join([PARA, PARA, "In the end, a mix of office days and home days may suit most teams best."])
WORDS40 = " ".join(["insight"] * 40)


@pytest.fixture(autouse=True)
def fresh_sets():
    daily._sets.clear()
    yield
    daily._sets.clear()


def problem(kind, level):
    rows = bank()["sqlProblems" if kind == "sql" else "codingProblems"]
    return next(p["id"] for p in rows if p["level"] == level)


async def solve(client, pid, lang="python", verdict="accepted"):
    sub = {"lang": lang, "verdict": verdict, "passed": 3, "total": 3, "ms": 900}
    r = await client.put(f"/api/me/coding/{pid}", json={"lang": lang, "code": "x", "passed": True, "submission": sub})
    assert r.status_code == 200, r.text


async def ledger(db, uid):
    return {d["_id"]: d async for d in db[POINTS_LEDGER].find({"user_id": uid})}


async def test_signed_out_is_refused(client):
    assert (await client.get(URL)).status_code == 401


async def test_coding_sql_aptitude_and_task_award_once(client, outbox, db):
    me = await signup(client, outbox)
    uid = me["id"]
    easy, hard_sql = problem("coding", "easy"), problem("sql", "hard")
    await solve(client, easy)
    await solve(client, easy)  # a re-solve
    await solve(client, hard_sql, lang="sql")
    for _ in range(2):
        r = await client.put("/api/me/aptitude/answers/apt-percentages-e1", json={"choice": 1, "right": True})
        assert r.status_code == 200
    await client.put("/api/me/aptitude/answers/apt-percentages-e2", json={"choice": 1, "right": False})
    base = "/api/me/roadmaps/data-analyst/tasks/s1-task-1"
    await client.put(f"{base}/proof", json={"type": "text", "value": WORDS40})
    for on in (True, False, True):
        assert (await client.post(f"{base}/done", json={"done": on})).status_code == 200
    rows = await ledger(db, uid)
    assert {k.split(":", 1)[1]: v["points"] for k, v in rows.items()} == {
        f"coding:{easy}": 10,
        f"sql:{hard_sql}": 30,
        "mcq:apt-percentages-e1": 2,
        "proof:data-analyst:s1-task-1": 25,
    }
    d = (await client.get(URL)).json()
    assert d["stats"]["total"] == 67 and d["stats"]["week"] == 67 and d["stats"]["currentStreak"] == 1
    assert d["stats"]["activitiesYear"] == 4 and d["cap"] == 300 and d["showOnJobProfile"] is False
    today = next(c for w in d["grid"]["weeks"] for c in w if c and c["date"] == ist_day())
    assert today["count"] == 4 and today["points"] == 67 and today["level"] == 2
    assert {s["source"]: s["points"] for s in today["sources"]} == {"coding": 10, "sql": 30, "mcq": 2, "proof": 25}


async def test_daily_set_awards_once_with_the_bonus(client, outbox, db):
    me = await signup(client, outbox)
    items = (await client.get("/api/me/daily")).json()["items"]
    for x in items:
        if x["kind"] in ("aptitude", "pseudocode"):
            await client.put(f"/api/me/aptitude/answers/{x['id']}", json={"choice": 0, "right": True})
        else:
            await solve(client, x["id"], lang="sql" if x["kind"] == "sql" else "python")
    await client.get("/api/me/daily")  # the GET finds the set finished again: no second award
    rows = await ledger(db, me["id"])
    assert rows[f"{me['id']}:daily:{ist_day()}"]["points"] == 20
    assert sum(1 for k in rows if ":daily:" in k) == 1


async def test_mock_test_awards_once_per_test_per_day_halved_for_tab_warnings(client, outbox, db):
    me = await signup(client, outbox)
    a = (await client.post("/api/me/mock/attempts", json={"testId": "general-campus"})).json()
    for _ in range(3):
        await client.post(f"/api/me/mock/attempts/{a['id']}/honesty", json={"kind": "tab"})
    report = (await client.post(f"/api/me/mock/attempts/{a['id']}/submit")).json()
    await client.post(f"/api/me/mock/attempts/{a['id']}/submit")  # repeating the submit: the same report
    rows = await ledger(db, me["id"])
    key = f"{me['id']}:mock:general-campus:{ist_day()}"
    assert rows[key]["points"] == report["summary"]["pct"] // 2 and rows[key]["meta"]["tabWarnings"] == 3
    b = (await client.post("/api/me/mock/attempts", json={"testId": "general-campus"})).json()
    await client.post(f"/api/me/mock/attempts/{b['id']}/submit")
    assert len(await ledger(db, me["id"])) == 1  # the same test again today: nothing more


async def test_essay_points_with_ai_feedback_also_when_queued(client, outbox, db, monkeypatch):
    me = await signup(client, outbox)

    async def fake(topic, text, stats=None):
        await asyncio.sleep(0)
        return {"scores": {"structure": 7, "grammar": 7, "vocabulary": 7, "relevance": 7, "overall": 8},
                "mistakes": [], "tips": ["One.", "Two.", "Three."], "sample": "A short sample answer."}  # fmt: skip

    monkeypatch.setattr(ai, "call_model", fake)
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "")  # the AI is unavailable: queued, no points
    e = (await client.post("/api/me/essays", json={"topicId": "essay-001", "text": ESSAY})).json()
    assert e["state"] == "queued" and await ledger(db, me["id"]) == {}
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test-not-real")
    assert (await client.get(f"/api/me/essays/{e['id']}")).json()["state"] == "checked"  # the queued feedback lands
    assert (await ledger(db, me["id"]))[f"{me['id']}:essay:{e['id']}"]["points"] == 24
    e2 = (await client.post("/api/me/essays", json={"topicId": "essay-002", "text": ESSAY})).json()
    assert e2["state"] == "checked" and len(await ledger(db, me["id"])) == 2


async def test_points_are_owner_only(client, outbox, make_client):
    await signup(client, outbox)
    await solve(client, problem("coding", "medium"))
    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    mine, theirs = (await client.get(URL)).json(), (await other.get(URL)).json()
    assert mine["stats"]["total"] == 20 and theirs["stats"]["total"] == 0


async def test_job_profile_shows_the_grid_only_with_the_toggle(client, outbox, make_client, db, razorpay, admin_client):
    await signup(client, outbox, name="Asha Rao")
    _, order = await buy(client)
    oid = order["id"]
    expert, expert_id = await approved_expert(make_client, outbox, db)
    await (await admin_client("ops")).post(f"/api/admin/orders/{oid}/assign", json={"expertId": expert_id})
    await solve(client, problem("coding", "hard"))
    data = {"personal": {"name": "Asha Rao"}}
    await client.put("/api/me/job-profile", json={"data": data, "privacy": {"experts": True}})
    seen = (await expert.get(f"/api/work/{oid}/profile")).json()
    assert "activity" not in seen and seen["privacy"]["activity"] is False  # off by default
    await client.put("/api/me/job-profile", json={"data": data, "privacy": {"experts": True, "activity": True}})
    assert (await client.get(URL)).json()["showOnJobProfile"] is True
    seen = (await expert.get(f"/api/work/{oid}/profile")).json()
    assert seen["activity"]["stats"]["total"] == 40 and len(seen["activity"]["grid"]["weeks"]) == 53
    await client.put("/api/me/job-profile", json={"data": data, "privacy": {"experts": True, "activity": False}})
    assert "activity" not in (await expert.get(f"/api/work/{oid}/profile")).json()


async def test_export_erase_and_retention(client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    me = await signup(client, outbox)
    uid = me["id"]
    pid = problem("coding", "easy")
    await solve(client, pid)
    exp = (await client.get("/api/me/data-export")).json()["practicePoints"]
    assert exp["showOnJobProfile"] is False
    assert [(a["source"], a["item"], a["points"]) for a in exp["awards"]] == [("coding", pid, 10)]
    assert exp["days"][0]["points"] == 10 and exp["days"][0]["day"] == ist_day()
    keys = {x["key"] for x in await R.schedule(db)}
    assert {"practice_points", "practice_activity"} <= keys
    out = await erase_user_data(db, uid)
    assert out["practice_points"] == 1 and out["practice_activity"] == 1
    assert await db[POINTS_LEDGER].count_documents({"user_id": uid}) == 0
    assert await db[POINTS_DAYS].count_documents({"user_id": uid}) == 0
