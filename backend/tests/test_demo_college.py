"""Plan DEMO-READY, D3: the demo college (app/orgs/demo.py, app/orgs/demo_story.py), its read-only demo views
(app/admin/views.py POST /demo, mode "demo" in app/auth/views.py) and Admin → Demo college (app/admin/demo_college.py).

What it holds (30 students, CSE 2027 and ECE 2027, practice, readiness, a finished TCS NQT-style mock built only from
nm7's own banks, a hiring drive with a made-up company at every funnel stage, the leaderboard); that it is left out
of every real number and never emailed; that Reset is deterministic and touches only demo records; and that the demo
views are admin only, read-only, time-limited, audit-logged and can never open a real person."""

from datetime import timedelta

import httpx
import pytest

from app.core.db import (
    ADMIN_VIEWS,
    AUDIT_LOG,
    HIRING_DRIVE_STUDENTS,
    HIRING_DRIVES,
    LESSON_PROGRESS,
    MEMBERSHIPS,
    OFFERS,
    ORG_GROUPS,
    POINTS_DAYS,
    READINESS_DAYS,
    TEST_HALL_ATTEMPTS,
    TEST_HALL_TESTS,
    USERS,
)
from app.core.email import Email, ResendMailer, send_batch
from app.core.time import IST, now
from app.orgs import demo
from app.orgs import demo_story as S
from app.seek import points_rules as P
from tests.conftest import signup

V = "/api/admin/views"
ORG = demo.ORG_ID


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


async def me(c):
    r = await c.get("/api/auth/me")
    return r.json() if r.status_code == 200 else None


async def latest_overall(db, uid):
    d = await db[READINESS_DAYS].find_one({"user_id": uid}, sort=[("day", -1)])
    return d["overall"]


# ---------- what the demo holds ----------


async def test_demo_college_holds_30_students_in_cse_and_ece_2027(db):
    out = await demo.create_demo(db)
    assert out["students"] == 30 and out["name"] == "Demo College"
    groups = {g["name"] async for g in db[ORG_GROUPS].find({"org_id": ORG})}
    assert groups == {"B.Tech 2027 · CSE (demo)", "B.Tech 2027 · ECE (demo)"}
    ms = await db[MEMBERSHIPS].find({"org_id": ORG}).to_list(None)
    assert len(ms) == 30 and {m["academic"]["year"] for m in ms} == {2027}
    assert sorted({m["field_values"]["branch"] for m in ms}) == ["CSE", "ECE"]
    # made-up people only: every account is demo, with an address that can't receive mail
    users = await db[USERS].find({"_id": {"$in": [m["user_id"] for m in ms]}}).to_list(None)
    assert len(users) == 30 and all(u["demo"] and u["email"].endswith("@demo.nm7.invalid") for u in users)


async def test_practice_readiness_and_departments_differ(db):
    await demo.create_demo(db)
    uids = [m["user_id"] async for m in db[MEMBERSHIPS].find({"org_id": ORG})]
    # 8 weeks of practice days, marked demo; busier students further along
    days = await db[POINTS_DAYS].find({"user_id": {"$in": uids}}).to_list(None)
    assert days and all(d["demo"] for d in days)
    assert min(d["day"] for d in days) >= P.shift(P.ist_day(now()), -S.DAYS)
    assert await db[LESSON_PROGRESS].count_documents({"user_id": S.FEATURED_ID, "demo": True}) >= 20
    # the snapshots' points come from the same practice days
    snap = await db[READINESS_DAYS].find_one({"user_id": S.FEATURED_ID}, sort=[("day", -1)])
    total = sum(d["points"] for d in days if d["user_id"] == S.FEATURED_ID)
    assert snap["points"]["total"] == total
    # the featured student's journey: readiness climbs over the 8 weeks, from building up to placement ready
    hist = await db[READINESS_DAYS].find({"user_id": S.FEATURED_ID}).sort("day", 1).to_list(None)
    assert len(hist) == len(demo.READINESS_DAYS_BACK)
    assert hist[0]["overall"] < 50 and hist[-1]["overall"] >= 75
    # some at risk, some placement ready; ECE a little behind CSE
    latest = {}
    for d in await db[READINESS_DAYS].find({"user_id": {"$in": uids}}).sort("day", 1).to_list(None):
        latest[d["user_id"]] = d["overall"]
    assert any(v is not None and v >= 75 for v in latest.values())
    assert any(v is not None and v < 40 for v in latest.values())
    by = {m["user_id"]: m["field_values"]["branch"] async for m in db[MEMBERSHIPS].find({"org_id": ORG})}

    def avg(dept):
        xs = [v for u, v in latest.items() if by[u] == dept and v is not None]
        return sum(xs) / len(xs)

    assert avg("ECE") < avg("CSE")


async def test_finished_tcs_nqt_mock_from_nm7_banks_only(owner, db):
    await demo.create_demo(db)
    t = await db[TEST_HALL_TESTS].find_one({"_id": S.TEST_ID})
    assert t["org_id"] == ORG and t["demo"] and t["status"] == "published" and "TCS NQT" in t["name"]
    attempts = await db[TEST_HALL_ATTEMPTS].find({"test_id": S.TEST_ID}).to_list(None)
    done = [a for a in attempts if a["status"] == "submitted"]
    assert len(done) >= 20 and all(a["demo"] for a in attempts)
    # MCQs from nm7's question bank and coding from the code playground: never a contest problem
    items = [it for a in done for sec in a["paper"] for it in sec["items"]]
    assert all("q" in it or it["p"].startswith("pg:") for it in items)
    assert not any(str(it.get("p", "")).startswith("cp:") for it in items)
    pcts = sorted(a["result"]["pct"] for a in done)
    assert pcts[0] < 40 < pcts[-1]  # a realistic spread
    # the college's Test hall: closed, with results and a ranked table
    lst = (await owner.get(f"/api/org/{ORG}/test-hall")).json()
    assert [x["phase"] for x in lst["tests"] if x["id"] == S.TEST_ID] == ["closed"]
    res = (await owner.get(f"/api/org/{ORG}/test-hall/{S.TEST_ID}/results")).json()
    assert len(res["rows"]) == len(done) and res["rows"][0]["rank"] == 1
    assert res["stats"]


async def test_hiring_drive_with_a_made_up_company_at_every_stage(owner, db):
    await demo.create_demo(db)
    d = await db[HIRING_DRIVES].find_one({"_id": S.DRIVE_ID})
    assert d["company"] == S.COMPANY and d["demo"] and d["contact_email"].endswith(".invalid")
    out = (await owner.get(f"/api/org/{ORG}/hiring-drives")).json()
    fn = next(x for x in out["drives"] if x["id"] == S.DRIVE_ID)["funnel"]
    assert fn["eligible"] > fn["optedIn"] > 0 and fn["shared"] >= fn["shortlisted"] > fn["interviewed"] > 0
    assert fn["offers"] > 0
    stages = {r["stage"] async for r in db[HIRING_DRIVE_STUDENTS].find({"drive_id": S.DRIVE_ID})}
    assert {"shortlisted", "interviewed", "offered", "not_selected"} <= stages
    # the offers are on the college's Offers page
    assert await db[OFFERS].count_documents({"org_id": ORG, "company": S.COMPANY, "demo": True}) == fn["offers"]


async def test_demo_leaderboard_only_for_its_own_students(owner, make_client, outbox, db):
    await demo.create_demo(db)
    # a real student sees no demo board and the demo college is never in the all-colleges ranking
    real = make_client()
    await signup(real, outbox, email="real.student@example.com", name="Real Student")
    assert (await real.get("/api/me/leaderboard")).json()["state"] == "no_college"
    cols = (await real.get("/api/me/leaderboard/colleges")).json()
    assert all(r["college"] != demo.ORG_NAME for r in cols["rows"])
    # the featured student (demo view) sees the demo college's board with classmates on it
    assert (await owner.post(f"{V}/demo", json={"view": "student"})).status_code == 200
    board = (await owner.get("/api/me/leaderboard?period=month")).json()
    assert board["state"] == "ok" and board["college"]["name"] == demo.ORG_NAME and len(board["rows"]) > 5


# ---------- left out of every real number ----------


async def test_real_totals_do_not_change_when_the_demo_exists(owner, make_client, outbox, db):
    from app.admin import daily, daily_report
    from app.social import leaderboards as LB

    real = make_client()
    await signup(real, outbox, email="real.person@example.com", name="Real Person")
    today = now().astimezone(IST).date()

    async def totals():
        LB._cache.clear()
        stats = (await owner.get("/api/admin/stats")).json()
        n = await daily.numbers(db, today)
        m, _ = await daily_report.counts(db, today)
        ranking = await LB.all_colleges(db, P.ist_day(now()))
        return {
            "customers": stats["customers"],
            "newCustomers": stats["newCustomers"],
            "list": (await owner.get("/api/admin/customers")).json()["total"],
            "users": (await owner.get("/api/admin/users")).json()["total"],
            "daily": {k: n[k] for k in ("newUsers", "resumes", "orgSignups", "jobsPosted", "applications")},
            "report": {k: m[k] for k in ("signupSeekers", "signupStudents", "signupColleges", "signups")},
            "colleges": [r["orgId"] for r in ranking["ranked"]],
            "boards": sorted(ranking["boards"]),
            "paidOrgs": (await owner.get("/api/admin/billing/summary")).json()["activePaidOrgs"],
        }

    before = await totals()
    await demo.create_demo(db, None)
    assert await totals() == before


# ---------- never emailed ----------


async def test_demo_is_never_emailed(owner, db, outbox, monkeypatch):
    await demo.create_demo(db)
    outbox.sent.clear()
    # a new test published in the demo college: invited, nobody emailed
    day = (now() + timedelta(days=1)).astimezone(IST).date().isoformat()
    body = {"name": "Practice test", "day": day, "openTime": "10:00", "closeTime": "13:00", "minutes": 60,
            "sections": [{"key": "quant", "count": 5, "level": "easy"}], "tabLimit": 3, "shuffle": True,
            "blockCopy": True, "showScore": False, "cutoff": 50}  # fmt: skip
    tid = (await owner.post(f"/api/org/{ORG}/test-hall", json=body)).json()["id"]
    pub = (await owner.post(f"/api/org/{ORG}/test-hall/{tid}/publish")).json()
    assert pub["invited"] > 0 and pub["emailed"]["sent"] == 0
    # a round in the demo hiring drive: nobody emailed
    picks = [r["membership_id"] async for r in db[HIRING_DRIVE_STUDENTS].find({"drive_id": S.DRIVE_ID})]
    rnd = {"name": "Interview", "date": P.shift(P.ist_day(now()), 5), "ids": picks}
    r = await owner.post(f"/api/org/{ORG}/hiring-drives/{S.DRIVE_ID}/rounds", json=rnd)
    assert r.status_code == 201 and r.json()["sent"] == 0
    # the weekly readiness email skips demo colleges
    from app.college import reports

    monkeypatch.setattr(reports.RR, "weekly_due", lambda t: "2026-W50")
    await reports.weekly_if_due(db, outbox)
    assert outbox.sent == []


async def test_batch_email_never_goes_to_made_up_addresses(monkeypatch):
    posted: list = []

    async def fake_post(self, url, json=None, headers=None):
        posted.extend(m["to"][0] for m in json)
        return httpx.Response(200, request=httpx.Request("POST", url), json={"data": []})

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    mailer = ResendMailer("key", "Nm7 <hi@nm7.si>", "", "https://api.resend.test/emails")
    msgs = [Email(to=a, to_name="x", subject="s", text="t", html="<p>t</p>")
            for a in ("aarav.reddy@demo.nm7.invalid", "real@example.com", "coordinator@demo.nm7.invalid")]  # fmt: skip
    assert await send_batch(mailer, msgs) == [True, True, True]
    assert posted == ["real@example.com"]
    posted.clear()
    assert await send_batch(mailer, msgs[:1]) == [True] and posted == []


# ---------- Reset ----------


async def test_reset_is_deterministic_and_touches_only_demo_records(owner, make_client, outbox, db):
    real = make_client()
    u = await signup(real, outbox, email="real.person@example.com", name="Real Person")
    day = P.ist_day(now())
    await db[POINTS_DAYS].insert_one({"_id": f"{u['id']}:{day}", "user_id": u["id"], "day": day, "points": 20,
                                      "count": 2})  # fmt: skip
    before = await db[USERS].find_one({"_id": u["id"]})

    async def picture():
        names = sorted([x["name"] async for x in db[USERS].find({"demo": True, "email": {"$regex": "demo.nm7"}})])
        pcts = sorted([a["result"]["pct"] async for a in db[TEST_HALL_ATTEMPTS].find({"status": "submitted"})])
        stages = sorted([r["stage"] async for r in db[HIRING_DRIVE_STUDENTS].find({})])
        overall = await latest_overall(db, S.FEATURED_ID)
        return names, pcts, stages, overall, await db[POINTS_DAYS].count_documents({"demo": True})

    r = await owner.post("/api/admin/demo-org")
    assert r.status_code == 200
    first = await picture()
    assert (await owner.post("/api/admin/demo-org")).status_code == 200
    assert await picture() == first  # a reset rebuilds the same demo
    assert await db[AUDIT_LOG].count_documents({"action": "demo_org_reset"}) == 2
    # nothing real was touched
    assert await db[USERS].find_one({"_id": u["id"]}) == before
    assert await db[POINTS_DAYS].count_documents({"user_id": u["id"]}) == 1


# ---------- Open demo (college view / student view) ----------


async def test_open_demo_student_view_read_only_and_audited(owner, db):
    r = await owner.post(f"{V}/demo", json={"view": "student"})
    assert r.status_code == 200, r.text
    v = r.json()["view"]
    assert r.json()["path"] == "/me" and v["mode"] == "demo" and v["readOnly"] is True and v["demo"] is True
    seen = await me(owner)
    assert seen["id"] == S.FEATURED_ID and seen["view"]["demo"] is True
    assert seen["email"].endswith("@demo.nm7.invalid")  # made-up people: nothing to mask
    # the student's own readiness card matches what the college sees for them
    mine = (await owner.get("/api/me/readiness")).json()
    assert mine["overall"]["score"] == await latest_overall(db, S.FEATURED_ID)
    # read-only: every change is refused
    r = await owner.post("/api/me/hiring-drives/demo-hiring-drive/withdraw")
    assert r.status_code == 403 and r.json()["error"]["code"] == "read_only"
    view = await db[ADMIN_VIEWS].find_one({"mode": "demo", "ended_at": None})
    assert view["expires_at"] - view["started_at"] <= timedelta(hours=2)
    assert (await owner.post(f"{V}/stop")).status_code == 200
    assert (await me(owner))["role"] == "admin"
    entry = await db[AUDIT_LOG].find_one({"action": "admin.demo_view"})
    assert entry["target"] == S.FEATURED_ID and entry["data"]["ended_at"] is not None


async def test_open_demo_college_view_is_the_demo_college_only(owner, db):
    r = await owner.post(f"{V}/demo", json={"view": "college"})
    assert r.status_code == 200 and r.json()["path"] == f"/org/{ORG}"
    seen = await me(owner)
    assert seen["id"] == demo.COORDINATOR_ID and seen["view"]["role"] == "college" and seen["view"]["demo"] is True
    assert (await owner.get(f"/api/org/{ORG}/test-hall")).status_code == 200
    assert (await owner.get("/api/me/resumes")).status_code == 403  # held to the demo college
    r = await owner.post(f"/api/org/{ORG}/test-hall/{S.TEST_ID}/share", json={"on": False})
    assert r.status_code == 403 and r.json()["error"]["code"] == "read_only"


async def test_demo_view_never_opens_a_real_person(owner, admin_client, make_client, outbox, db):
    real = make_client()
    u = await signup(real, outbox, email="real.person@example.com", name="Real Person")
    await demo.create_demo(db)
    for uid in (u["id"], "demo-alum-0", demo.COORDINATOR_ID, "no-such-person"):
        r = await owner.post(f"{V}/demo", json={"view": "student", "userId": uid})
        assert r.status_code == 404 and r.json()["error"]["code"] == "not_demo", uid
    # a demo person who later stops being demo can't be held open either (checked on every request)
    pick = S.student_id("ece", 2)
    assert (await owner.post(f"{V}/demo", json={"view": "student", "userId": pick})).status_code == 200
    assert (await me(owner))["id"] == pick
    await db[USERS].update_one({"_id": pick}, {"$set": {"demo": False}})
    assert (await me(owner))["role"] == "admin"
    # admins only, with the Organizations section
    assert (await make_client().post(f"{V}/demo", json={"view": "college"})).status_code == 401
    assert (await real.post(f"{V}/demo", json={"view": "college"})).status_code in (401, 403)
    ops = await admin_client("ops")
    assert (await ops.post(f"{V}/demo", json={"view": "college"})).status_code == 403


# ---------- Admin → Demo college ----------


async def test_admin_demo_college_page(owner, admin_client, db):
    empty = (await owner.get("/api/admin/demo-college")).json()
    assert empty["exists"] is False and [p["id"] for p in empty["plans"]] == ["free", "drive", "campus"]
    from app.billing.plans import get_plans

    plans = await get_plans(db)
    assert {p["id"]: p["price"] for p in empty["plans"]} == {k: plans[k]["price"] for k in ("free", "drive", "campus")}
    await demo.create_demo(db)
    out = (await owner.get("/api/admin/demo-college")).json()
    assert out["exists"] and out["name"] == "Demo College" and out["counts"]["students"] == 30
    assert out["students"][0]["id"] == S.FEATURED_ID and out["students"][0]["featured"]
    assert out["test"]["id"] == S.TEST_ID and out["drive"]["company"] == S.COMPANY and out["counts"]["testTaken"] > 0
    ops = await admin_client("ops")
    assert (await ops.get("/api/admin/demo-college")).status_code == 403
