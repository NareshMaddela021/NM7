"""Company prep packs (needs MongoDB, runs in CI): the student's list and pack page with progress worked out from
existing activity and this pack's own mocks; pack mocks and section tests on the mock engine (points under the
existing rule); the checklist (own ticks only, Download my data, erase, retention); Admin edits to the pattern and the
last-checked date (audit logged), hide, reset and new packs; a college assigning a pack as a drive sprint (C4's sprint
model, only students who share). Made-up people and data only."""

import pytest
from bson import ObjectId

from app.core.db import ATS_CHECKS, AUDIT_LOG, POINTS_LEDGER, PREP_CHECKLIST, PREP_PACKS, SPRINT_STUDENTS, SPRINTS
from app.core.time import now
from app.me.erase import erase_user_data
from app.prep import rules as R
from app.seek import points_rules as P
from app.trust import retention as RT
from tests.conftest import signup
from tests.test_college_dashboard import seeded
from tests.test_college_sprints import active, base, drive_in, quiet

ME = "/api/me/prep"
ADMIN = "/api/admin/prep-packs"


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


async def finish(client, test_id, **extra):
    r = await client.post("/api/me/mock/attempts", json={"testId": test_id, **extra})
    assert r.status_code == 200, r.text
    a = r.json()
    r = await client.post(f"/api/me/mock/attempts/{a['id']}/submit")
    assert r.status_code == 200, r.text
    return a


async def test_list_pack_page_mocks_and_progress(client, outbox, db):
    me = await signup(client, outbox)
    lst = (await client.get(ME)).json()
    assert [p["id"] for p in lst["packs"]] == ["tcs-nqt", "infosys", "wipro", "accenture", "cognizant-genc",
                                               "capgemini"]  # fmt: skip
    assert "Not affiliated" in lst["note"]
    c = lst["packs"][0]
    assert c["letter"] == "T" and c["sections"] == 5 and c["checkedMonth"] and c["progress"]["done"] == 0
    assert "logo" not in str(lst).lower()
    d = (await client.get(f"{ME}/tcs-nqt")).json()
    assert d["checkedLine"].startswith("Pattern checked by the nm7 team in ")
    assert "confirm with your placement office" in d["checkedLine"]
    assert [s["id"] for s in d["pattern"]] == ["numerical", "verbal", "reasoning", "advanced", "coding"]
    assert all(R.link_ok(s["practice"]) for s in d["pattern"])
    assert [w["title"] for w in d["plan"]] == ["Basics", "Speed", "Full practice", "Final"]
    assert len(d["mocks"]["full"]) == 2 and d["mocks"]["testId"] == "pack:tcs-nqt"
    assert all(d["interview"][k] for k in ("technical", "sql", "hr"))
    # activity of the last 28 days ticks plan tasks; a section test and a full mock of this pack tick its mock tasks
    await active(db, me["id"], P.ist_day(now()), lesson=1)
    a = await finish(client, "pack:tcs-nqt~numerical")
    assert a["name"] == "TCS NQT section test: Numerical ability"
    await finish(client, "pack:tcs-nqt")
    d = (await client.get(f"{ME}/tcs-nqt")).json()
    tasks = {t["id"]: t for w in d["plan"] for t in w["tasks"]}
    assert tasks["basics-1"]["done"]  # the course lesson
    assert next(t for t in tasks.values() if t["title"].startswith("Section test: Numerical"))["done"]
    assert next(t for t in tasks.values() if t["title"].startswith("Full mock 1"))["done"]
    assert d["mocks"]["full"][0]["done"] and not d["mocks"]["full"][1]["done"]
    assert next(s for s in d["mocks"]["sections"] if s["id"] == "numerical")["done"]
    assert d["progress"]["done"] >= 3
    # mock 2 leaves out mock 1's questions
    first = await db["mock_attempts"].find_one({"test_id": "pack:tcs-nqt"})
    b = await finish(client, "pack:tcs-nqt", avoidLast=True)
    second = await db["mock_attempts"].find_one({"_id": ObjectId(b["id"])})
    q1 = {x["qid"] for s in first["sections"] for x in s.get("items") or []}
    q2 = {x["qid"] for s in second["sections"] for x in s.get("items") or []}
    assert q2 and not q1 & q2
    # points: the existing mock rule, once per test per day; the section test counts as its pack's test
    keys = {x["_id"] async for x in db[POINTS_LEDGER].find({"user_id": me["id"], "source": "mock"})}
    assert all(":mock:pack:tcs-nqt:" in k for k in keys) and len(keys) == 1
    # another pack's mocks don't count here; unknown packs and sections are refused
    assert (await client.post("/api/me/mock/attempts", json={"testId": "pack:nope"})).status_code == 404
    assert (await client.post("/api/me/mock/attempts", json={"testId": "pack:tcs-nqt~nope"})).status_code == 404
    assert (await client.get(f"{ME}/nope")).status_code == 404


async def test_checklist_ticks_export_erase(client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    me = await signup(client, outbox)
    r = await client.put(f"{ME}/wipro/checklist", json={"key": "portal", "done": True})
    assert r.status_code == 200, r.text
    by = {x["key"]: x for x in r.json()["checklist"]}
    assert by["portal"]["done"] and not by["ats"]["done"]
    # the ATS and mocks items are worked out, never ticked
    assert (await client.put(f"{ME}/wipro/checklist", json={"key": "ats", "done": True})).status_code == 422
    await db[ATS_CHECKS].insert_one({"user_id": me["id"], "score": 74, "at": now()})
    d = (await client.get(f"{ME}/wipro")).json()
    by = {x["key"]: x for x in d["checklist"]}
    assert by["ats"]["done"] and by["portal"]["done"] and not by["device"]["done"]
    r = await client.put(f"{ME}/wipro/checklist", json={"key": "portal", "done": False})
    assert not {x["key"]: x for x in r.json()["checklist"]}["portal"]["done"]
    await client.put(f"{ME}/wipro/checklist", json={"key": "documents", "done": True})
    exp = (await client.get("/api/me/data-export")).json()["prepChecklists"]
    assert exp == [{"pack": "wipro", "ticked": {"documents": exp[0]["ticked"]["documents"]},
                    "updatedAt": exp[0]["updatedAt"]}]  # fmt: skip
    dt = RT.TYPES["prep_checklist"]
    assert dt.collection == PREP_CHECKLIST and dt.field == "updated_at" and dt.days == 365
    assert "prep_checklist" in {x["key"] for x in await RT.schedule(db)}
    out = await erase_user_data(db, me["id"])
    assert out["prep_checklist"] == 1 and await db[PREP_CHECKLIST].count_documents({}) == 0


async def test_admin_edit_last_checked_hide_reset_and_new(owner, client, outbox, db):
    await signup(client, outbox)
    assert (await client.get(ADMIN)).status_code == 403  # students can't
    a = (await owner.get(ADMIN)).json()
    tcs = next(p for p in a["packs"] if p["id"] == "tcs-nqt")
    assert not tcs["edited"] and a["topics"] and "pseudocode" in {t["id"] for t in a["topics"]}
    edited = {k: tcs[k] for k in R.PACK_KEYS if k in tcs}
    edited["sections"] = [{**tcs["sections"][0], "minutes": 30}, *tcs["sections"][1:]]
    edited["lastChecked"] = "2026-11-15"
    r = await owner.put(f"{ADMIN}/tcs-nqt", json={"pack": edited})
    assert r.status_code == 200, r.text
    assert r.json()["totalMinutes"] == tcs["totalMinutes"] + 5 and r.json()["edited"]
    log = await db[AUDIT_LOG].find_one({"action": "prep.pack_update", "target": "tcs-nqt"})
    assert "sections" in log["data"]["fields"] and log["data"]["lastChecked"] == "2026-11-15"
    assert log["data"]["lastCheckedBefore"] == tcs["lastChecked"]
    d = (await client.get(f"{ME}/tcs-nqt")).json()
    assert d["pattern"][0]["minutes"] == 30 and "November 2026" in d["checkedLine"]
    assert d["checkedMonth"] == "November 2026"
    # the student's mock follows the edited pattern
    r = await client.post("/api/me/mock/attempts", json={"testId": "pack:tcs-nqt~numerical"})
    assert r.status_code == 200, r.text
    att = await db["mock_attempts"].find_one({"test_id": "pack:tcs-nqt~numerical"})
    assert att["sections"][0]["seconds"] == 30 * 60
    # bad edits are refused and change nothing
    bad = {**edited, "name": "TCS \U0001f680"}
    assert (await owner.put(f"{ADMIN}/tcs-nqt", json={"pack": bad})).status_code == 422
    bad = {**edited, "lastChecked": "2099-01-01"}
    assert (await owner.put(f"{ADMIN}/tcs-nqt", json={"pack": bad})).status_code == 422
    # hide: gone for students (list, page, mocks); show again
    assert (await owner.put(f"{ADMIN}/wipro", json={"hidden": True})).json()["hidden"] is True
    assert "wipro" not in {p["id"] for p in (await client.get(ME)).json()["packs"]}
    assert (await client.get(f"{ME}/wipro")).status_code == 404
    r = await client.post("/api/me/mock/attempts", json={"testId": "pack:wipro"})
    assert r.status_code == 404
    # reset puts the file's pattern back
    r = await owner.put(f"{ADMIN}/tcs-nqt", json={"reset": True})
    assert r.json()["totalMinutes"] == tcs["totalMinutes"] and not r.json()["edited"]
    assert (await db[PREP_PACKS].find_one({"_id": "tcs-nqt"})).get("pack") is None
    # add a pack: it starts from the common pattern and students see it
    r = await owner.post(ADMIN, json={"id": "hcl", "name": "HCL", "company": "HCLTech", "role": "Graduate trainee"})
    assert r.status_code == 201, r.text
    assert r.json()["custom"] and r.json()["letter"] == "H"
    assert (
        await owner.post(ADMIN, json={"id": "hcl", "name": "HCL", "company": "HCL", "role": "Trainee"})
    ).status_code == 409
    assert "hcl" in {p["id"] for p in (await client.get(ME)).json()["packs"]}
    assert await db[AUDIT_LOG].find_one({"action": "prep.pack_create", "target": "hcl"})
    assert (await owner.put(f"{ADMIN}/hcl", json={"reset": True})).status_code == 422


async def test_assign_pack_as_a_drive_sprint(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    await quiet(db)
    oid = org["id"]
    lst = (await owner.get(base(oid))).json()
    assert "cognizant-genc" in {p["id"] for p in lst["packs"]}
    pv = (await owner.get(f"{base(oid)}/plan?company=x1&driveDate={drive_in(30)}&pack=cognizant-genc")).json()
    assert pv["company"] == "Cognizant" and pv["pack"]["id"] == "cognizant-genc"
    assert [m["title"] for m in pv["plan"]["milestones"]] == ["Basics", "Speed", "Full practice", "Final"]
    r = await owner.post(base(oid), json={"company": "ignored", "pack": "cognizant-genc", "driveDate": drive_in(30)})
    assert r.status_code == 201, r.text
    s = r.json()
    assert s["company"] == "Cognizant" and s["pack"] == {"id": "cognizant-genc", "name": "Cognizant GenC"}
    assert s["mock"]["id"] == "pack:cognizant-genc"
    assert s["assigned"] == 3  # only students who joined and share (C4's rule)
    stored = {x["user_id"] async for x in db[SPRINT_STUDENTS].find({"plan_id": s["id"]})}
    assert stored == {uids[0], uids[1], u5}
    doc = await db[SPRINTS].find_one({"_id": s["id"]})
    assert all(R.link_ok(d["link"]) for d in doc["plan"]["days"])
    # progress shows on the sprint section (C4's numbers from existing activity)
    await active(db, uids[0], P.ist_day(now()), lesson=1)
    one = (await owner.get(base(oid))).json()["sprints"][0]
    assert one["pack"]["id"] == "cognizant-genc" and one["avgProgress"] is not None
    log = await db[AUDIT_LOG].find_one({"action": "sprint_create", "target": s["id"]})
    assert log["data"]["pack"] == "cognizant-genc"
    # an edit keeps the pack's plan; a hidden pack can't be assigned
    r = await owner.put(f"{base(oid)}/{s['id']}", json={"company": "xy", "pack": "cognizant-genc",
                                                        "driveDate": drive_in(40)})  # fmt: skip
    assert r.status_code == 200 and r.json()["pack"]["id"] == "cognizant-genc"
    await owner.put(f"{ADMIN}/capgemini", json={"hidden": True})
    r = await owner.post(base(oid), json={"company": "xy", "pack": "capgemini", "driveDate": drive_in(30)})
    assert r.status_code == 422 and r.json()["error"]["code"] == "pack"
