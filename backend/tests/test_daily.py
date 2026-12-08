"""Nm7 Practice, daily practice (API, with MongoDB): today's set is stored once and the same for everyone, solving an
item on the normal practice endpoints counts it for today (aptitude, pseudocode, SQL, coding), an item solved today
that the endpoints did not mark is found from the practice records, the 30-day no-repeat rule against stored sets,
the streak with a freeze, owner-only reads, and DPDP: retention schedule, erased with the account, in "Download my
data". The pure rules (pick, IST boundary, freeze) are in tests/test_daily_rules.py."""

from datetime import timedelta

import pytest

from app.core.db import APTITUDE_ANSWERS, CODING_PROGRESS, DAILY_PROGRESS, DAILY_SETS
from app.core.time import ist_day, now
from app.me.erase import erase_user_data
from app.seek import daily
from app.seek import daily_rules as D
from app.trust import retention as R
from tests.conftest import signup

URL = "/api/me/daily"


@pytest.fixture(autouse=True)
def fresh_sets():
    daily._sets.clear()  # the in-memory copy of stored sets never leaks between tests
    yield
    daily._sets.clear()


async def solve(client, item, right=True):
    if item["kind"] in ("aptitude", "pseudocode"):
        return await client.put(f"/api/me/aptitude/answers/{item['id']}", json={"choice": 0, "right": right})
    lang = "sql" if item["kind"] == "sql" else "python"
    verdict = "accepted" if right else "wrong"
    sub = {"lang": lang, "verdict": verdict, "passed": 3 if right else 1, "total": 3, "ms": 900}
    return await client.put(
        f"/api/me/coding/{item['id']}", json={"lang": lang, "code": "x", "passed": right, "submission": sub}
    )


async def coder(db, uid):
    """Not new to coding: a Coding practice problem solved last week (new coders get a basics problem instead)."""
    pid = daily._bank()["codingProblems"][0]["id"]
    t = now() - timedelta(days=7)
    await db[CODING_PROGRESS].insert_one(
        {"_id": f"{uid}:{pid}", "user_id": uid, "pid": pid, "solved": True, "solved_at": t, "updated_at": t}
    )


async def test_signed_out_is_refused(client):
    assert (await client.get(URL)).status_code == 401


async def test_todays_set_is_stored_and_the_same_for_everyone(client, outbox, make_client, db):
    me = await signup(client, outbox)
    await coder(db, me["id"])
    r = await client.get(URL)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["day"] == ist_day() and d["total"] == 5 and d["done"] == 0
    assert [x["kind"] for x in d["items"]] == ["aptitude", "aptitude", "pseudocode", "sql", "coding"]
    assert all(x["done"] is False for x in d["items"])
    stored = await db[DAILY_SETS].find_one({"_id": d["day"]})
    assert [x["id"] for x in stored["items"]] == [x["id"] for x in d["items"]]
    assert stored["expires_at"] > now() + timedelta(days=60)
    assert await db[DAILY_PROGRESS].count_documents({}) == 0  # nothing saved about me until I solve one
    daily._sets.clear()
    other = make_client()
    ravi = await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    await coder(db, ravi["id"])
    assert [x["id"] for x in (await other.get(URL)).json()["items"]] == [x["id"] for x in d["items"]]
    assert await db[DAILY_SETS].count_documents({}) == 1


async def test_each_item_type_counts_when_solved_and_all_five_make_a_streak(client, outbox, db):
    me = await signup(client, outbox)
    await coder(db, me["id"])
    items = (await client.get(URL)).json()["items"]
    by_kind = {}
    for x in items:
        by_kind.setdefault(x["kind"], []).append(x)
    # a wrong try does not count; right after a wrong try does
    await solve(client, by_kind["aptitude"][0], right=False)
    assert (await client.get(URL)).json()["done"] == 0
    steps = [by_kind["aptitude"][0], by_kind["pseudocode"][0], by_kind["sql"][0], by_kind["coding"][0]]
    for n, item in enumerate(steps, start=1):
        r = await solve(client, item)
        assert r.status_code == 200, r.text
        d = (await client.get(URL)).json()
        assert d["done"] == n
        assert next(x for x in d["items"] if x["id"] == item["id"])["done"] is True
    doc = await db[DAILY_PROGRESS].find_one({"_id": f"{me['id']}:{ist_day()}"})
    assert not doc.get("complete") and doc["user_id"] == me["id"]
    assert d["streak"]["current"] == 0
    await solve(client, by_kind["aptitude"][1])
    d = (await client.get(URL)).json()
    assert d["done"] == 5 and d["streak"] == {"current": 1, "best": 1, "freezeUsedThisWeek": False}
    assert d["calendar"][-1] == {"day": ist_day(), "state": "done"} and len(d["calendar"]) == 30
    doc = await db[DAILY_PROGRESS].find_one({"_id": f"{me['id']}:{ist_day()}"})
    assert doc["complete"] is True and doc["completed_at"]


async def test_a_new_coder_gets_a_basics_problem_and_nothing_is_saved_for_viewing(client, outbox, db):
    await signup(client, outbox)
    d = (await client.get(URL)).json()
    assert [x["kind"] for x in d["items"]] == ["aptitude", "aptitude", "pseudocode", "sql", "basics"]
    stored = await db[DAILY_SETS].find_one({"_id": d["day"]})
    assert [x["kind"] for x in stored["items"]][-1] == "coding"  # the shared set is unchanged
    assert await db[DAILY_PROGRESS].count_documents({}) == 0


async def test_an_item_outside_the_set_does_not_count(client, outbox, db):
    await signup(client, outbox)
    ids = {x["id"] for x in (await client.get(URL)).json()["items"]}
    other = next(f"apt-percentages-e{i}" for i in range(1, 41) if f"apt-percentages-e{i}" not in ids)
    await client.put(f"/api/me/aptitude/answers/{other}", json={"choice": 0, "right": True})
    assert await db[DAILY_PROGRESS].count_documents({}) == 0
    assert (await client.get(URL)).json()["done"] == 0


async def test_a_solve_the_endpoint_did_not_mark_is_found_in_the_records(client, outbox, db):
    me = await signup(client, outbox)
    item = (await client.get(URL)).json()["items"][0]
    t = now()
    await db[APTITUDE_ANSWERS].insert_one(
        {
            "_id": f"{me['id']}:{item['id']}",
            "user_id": me["id"],
            "qid": item["id"],
            "topic": item["topic"],
            "right": True,
            "solved": True,
            "log": [{"choice": 1, "right": True, "at": t}],
            "updated_at": t,
        }
    )
    d = (await client.get(URL)).json()
    assert d["done"] == 1 and d["items"][0]["done"] is True
    assert await db[DAILY_PROGRESS].count_documents({"user_id": me["id"]}) == 1


async def test_no_repeat_of_the_last_30_days_sets(client, outbox, db):
    await signup(client, outbox)
    today = ist_day()
    fresh = D.pick(today, D.pools(daily._bank()), set())
    # yesterday's stored set holds the items today would pick with no history
    await db[DAILY_SETS].insert_one(
        {"_id": D.shift(today, -1), "items": fresh, "created_at": now(), "expires_at": now() + timedelta(days=90)}
    )
    d = (await client.get(URL)).json()
    assert len(d["items"]) == 5
    assert not {x["id"] for x in d["items"]} & {x["id"] for x in fresh}


async def test_streak_with_a_freeze_from_stored_days(client, outbox, db):
    me = await signup(client, outbox)
    today = ist_day()
    # 8 days ago .. 1 day ago done except 4 days ago; that week's freeze (or this week's) covers it
    days = [D.shift(today, -k) for k in range(1, 9) if k != 4]
    await db[DAILY_PROGRESS].insert_many(
        [{"_id": f"{me['id']}:{d}", "user_id": me["id"], "day": d, "complete": True, "updated_at": now()} for d in days]
    )
    d = (await client.get(URL)).json()
    assert d["streak"]["current"] == 7 and d["streak"]["best"] == 7
    cal = {c["day"]: c["state"] for c in d["calendar"]}
    assert cal[D.shift(today, -4)] == "frozen" and cal[D.shift(today, -1)] == "done" and cal[today] == "today"


async def test_owner_only(client, outbox, make_client, db):
    me = await signup(client, outbox)
    items = (await client.get(URL)).json()["items"]
    await solve(client, items[0])
    await solve(client, items[3])
    await db[DAILY_PROGRESS].insert_one(
        {"_id": f"{me['id']}:{D.shift(ist_day(), -1)}", "user_id": me["id"], "day": D.shift(ist_day(), -1),
         "complete": True, "updated_at": now()}
    )  # fmt: skip
    assert (await client.get(URL)).json()["done"] == 2
    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    d = (await other.get(URL)).json()
    assert d["done"] == 0 and d["streak"]["current"] == 0 and d["streak"]["best"] == 0
    assert all(c["state"] in ("missed", "today") for c in d["calendar"])
    assert (await other.get(f"{URL}?user={me['id']}")).json()["done"] == 0  # no way to ask for someone else's


async def test_retention_erase_and_export(client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)
    me = await signup(client, outbox)
    dt = R.TYPES["daily_practice"]
    assert (dt.days, dt.min_days, dt.max_days) == (1095, 90, 1825)  # the same as coding practice
    assert dt.collection == DAILY_PROGRESS and dt.field == "updated_at" and dt.purpose is None
    items = (await client.get(URL)).json()["items"]
    await solve(client, items[4])
    old = now() - timedelta(days=1100)
    await db[DAILY_PROGRESS].insert_one({"_id": f"{me['id']}:2023-01-01", "user_id": me["id"], "updated_at": old})
    assert await R.clean_type(db, dt, 1095, now()) == 1
    ex = (await client.get("/api/me/data-export")).json()
    assert ex["dailyPractice"][0]["done"] == [items[4]["id"]] and "user_id" not in ex["dailyPractice"][0]
    out = await erase_user_data(db, me["id"])
    assert out["daily_practice"] == 1
    assert await db[DAILY_PROGRESS].count_documents({"user_id": me["id"]}) == 0
    assert await db[DAILY_SETS].count_documents({}) == 1  # the shared set is not personal data and stays
