"""College hiring drives (PR H; needs MongoDB, runs in CI): the invite email, the company contact signing in to their
own recruiter account (made by them on first sign-in, never by nm7), the post; eligibility (batch, department,
readiness, only students who share with the college); opt-in per drive and what the company sees (never a student who
did not opt in, nor one the college has not shared); withdrawing; the funnel; Schedule round emails (email only, the
WhatsApp / SMS path is never used); offers landing on the Offers page; role access; Download my data, erase and the
retention schedule; the Activity log. Made-up people and data only."""

import re

import pytest

from app.college import hiring_drive_rules as H
from app.college import reminders as WA
from app.core.db import (
    AUDIT_LOG,
    HIRING_DRIVE_STUDENTS,
    HIRING_DRIVES,
    MEMBERSHIPS,
    OFFERS,
    ORG_STAFF,
    ORGANIZATIONS,
    RECRUITERS,
)
from app.core.time import now
from app.me.erase import erase_user_data
from app.seek import points_rules as P
from app.trust import retention as RT
from tests.test_college_dashboard import snaps
from tests.test_college_drives import students
from tests.test_college_readiness import college
from tests.test_orgs import FIELDS
from tests.test_orgs_phase2 import coordinator, second_org

CONTACT = "hr@acme-hiring.example.com"


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


@pytest.fixture
def no_whatsapp(monkeypatch):
    """Any use of the WhatsApp / SMS reminders path fails the test."""

    def boom(*a, **k):
        raise AssertionError("the WhatsApp / SMS path was used")

    class Gateway:
        available = True

        async def send(self, to, text):
            boom()

    monkeypatch.setattr(WA, "GATEWAY", Gateway())
    monkeypatch.setattr(WA, "wa_link", boom)
    monkeypatch.setattr(WA, "sms_link", boom)


async def world(owner, make_client, outbox, db):
    """A Campus-plan college. g1: s0 (2026, CSE, 80), s1 (2027, ECE, 35), s2 stopped sharing, s3 left, s4 rejected
    (all 90, 2026 CSE); g2: t0 (2026, CSE, 60). Returns (org, g1, g2, {name: (client, membership id, user id)})."""
    org, g, people, uids = await college(owner, make_client, outbox, db)
    r = await owner.put(f"/api/admin/orgs/{org['id']}/billing/plan", json={"planId": "campus"})
    assert r.status_code == 200, r.text
    body = {"name": "B.Tech 2027 placements", "code": "JNTUA27", "customFields": FIELDS}
    g2 = (await owner.post(f"/api/admin/orgs/{org['id']}/groups", json=body)).json()
    more = await students(make_client, outbox, 1, code="JNTUA27", prefix="t")
    u5 = (await db[MEMBERSHIPS].find_one({"_id": more[0][1]}))["user_id"]
    for mid in [p[1] for p in people] + [more[0][1]]:
        await db[MEMBERSHIPS].update_one({"_id": mid}, {"$set": {"academic.year": 2026}})
    await db[MEMBERSHIPS].update_one({"_id": people[1][1]},
                                     {"$set": {"academic.year": 2027, "field_values.branch": "ECE"}})  # fmt: skip
    full = {"aptitude": 80, "coding": 85, "sql": 75, "resume": 80, "interview": None}
    await snaps(db, uids[0], 80, full)
    await snaps(db, uids[1], 35, {"aptitude": 30, "coding": 40, "sql": 35, "resume": None, "interview": None})
    for u in uids[2:]:
        await snaps(db, u, 90, {k: 90 for k in full})
    await snaps(db, u5, 60, {"aptitude": 60, "coding": 60, "sql": 60, "resume": None, "interview": None})
    who = {f"s{i}": (people[i][0], people[i][1], uids[i]) for i in range(5)}
    who["t0"] = (more[0][0], more[0][1], u5)
    outbox.sent.clear()
    return org, g, g2, who


def base(org_id):
    return f"/api/org/{org_id}/hiring-drives"


def link_of(outbox):
    mail = [m for m in outbox.sent if m.to == CONTACT and "/recruiter/drive/" in m.text][-1]
    return re.search(r"/recruiter/drive/([A-Za-z0-9_-]+)", mail.text).group(1)


def code_of(outbox):
    mail = [m for m in outbox.sent if m.to == CONTACT and m.subject.startswith("Your sign-in code")][-1]
    return re.search(r"\b(\d{6})\b", mail.subject).group(1)


async def invite(owner, outbox, oid, **kw):
    body = {"company": "Acme Systems", "role": "Graduate engineer", "contactName": "Hari Recruiter",
            "contactEmail": CONTACT, **kw}  # fmt: skip
    r = await owner.post(base(oid), json=body)
    assert r.status_code == 201, r.text
    return r.json(), link_of(outbox)


async def company_sign_in(make_client, outbox, token):
    c = make_client()
    assert (await c.post(f"/api/hiring-drive/{token}/code")).status_code == 200
    r = await c.post(f"/api/hiring-drive/{token}/session", json={"code": code_of(outbox)})
    assert r.status_code == 200, r.text
    c.headers["X-Recruiter-Account"] = r.json()["session"]
    return c


def post_body(**kw):
    return {"role": "Graduate engineer", "salaryLpa": 4.5, "salaryMaxLpa": 6, "city": "Hyderabad", "batch": 2026,
            "departments": ["cse"], "minReadiness": 50, "driveDate": P.shift(P.ist_day(now()), 20), **kw}  # fmt: skip


async def posted(owner, make_client, outbox, db, **post):
    org, g, g2, who = await world(owner, make_client, outbox, db)
    d, token = await invite(owner, outbox, org["id"])
    co = await company_sign_in(make_client, outbox, token)
    r = await co.put(f"/api/hiring-drive/{token}/post", json=post_body(**post))
    assert r.status_code == 200, r.text
    return org, who, d, token, co


async def test_invite_company_makes_own_account_and_posts(owner, make_client, outbox, db, no_whatsapp):
    org, g, g2, who = await world(owner, make_client, outbox, db)
    d, token = await invite(owner, outbox, org["id"])
    assert d["status"] == "invited" and d["funnel"]["eligible"] == 0
    (mail,) = [m for m in outbox.sent if m.to == CONTACT]
    assert "Acme Systems" in mail.text and "make one with this email address" in mail.text
    assert await db[RECRUITERS].count_documents({}) == 0  # nm7 never makes the company's account for them
    anon = make_client()
    info = (await anon.get(f"/api/hiring-drive/{token}")).json()
    assert info["signedIn"] is False and "post" not in info and info["college"] == "JNTU Anantapur"
    assert (await anon.put(f"/api/hiring-drive/{token}/post", json=post_body())).status_code == 401
    r = await anon.post(f"/api/hiring-drive/{token}/session", json={"code": "000000"})
    assert r.status_code == 401
    co = await company_sign_in(make_client, outbox, token)  # the contact proves the address: their own account now
    acc = await db[RECRUITERS].find_one({"email_lc": CONTACT})
    assert acc and acc["name"] == "Hari Recruiter"
    info = (await co.get(f"/api/hiring-drive/{token}")).json()
    assert info["signedIn"] is True and info["options"]["departments"] == ["CSE", "ECE"]
    assert info["options"]["batches"] == [2026, 2027]  # only from students who share
    r = await co.put(f"/api/hiring-drive/{token}/post", json=post_body(driveDate=P.ist_day(now())))
    assert r.status_code == 422
    r = await co.put(f"/api/hiring-drive/{token}/post", json=post_body())
    assert r.status_code == 200 and r.json()["status"] == "posted" and r.json()["post"]["minReadiness"] == 50
    # another recruiter account cannot open it
    other = make_client()
    from app.orgs.recruiter_account import issue_session

    other.headers["X-Recruiter-Account"] = await issue_session(db, "someone@else.example.com")
    assert (await other.get(f"/api/hiring-drive/{token}/students")).status_code == 401
    acts = {e["action"] async for e in db[AUDIT_LOG].find({"target": d["id"]})}
    assert {"hiring_drive_invite", "hiring_drive_signin", "hiring_drive_post"} <= acts


async def test_eligibility_opt_in_gating_and_withdraw(owner, make_client, outbox, db):
    org, who, d, token, co = await posted(owner, make_client, outbox, db)
    oid = org["id"]
    # eligible: 2026 + CSE + Overall >= 50 and sharing: s0 (80) and t0 (60). Not s1 (2027, ECE, 35), never s2-s4.
    detail = (await owner.get(f"{base(oid)}/{d['id']}")).json()
    assert sorted(s["name"] for s in detail["students"]) == ["Student s0", "Student t0"]
    assert detail["funnel"] == {"eligible": 2, "optedIn": 0, "shared": 0, "shortlisted": 0, "interviewed": 0,
                                "offers": 0}  # fmt: skip
    assert all(s["status"] == "eligible" and s["nm7Id"] for s in detail["students"])
    # students see it on Home only when eligible
    s0, t0, s1, s2 = who["s0"][0], who["t0"][0], who["s1"][0], who["s2"][0]
    mine = (await s0.get("/api/me/hiring-drives")).json()
    assert [x["company"] for x in mine["drives"]] == ["Acme Systems"] and mine["companySees"] == H.COMPANY_SEES
    assert mine["drives"][0]["optedIn"] is False and mine["drives"][0]["salary"] == "4.5 to 6 LPA"
    assert (await s1.get("/api/me/hiring-drives")).json()["drives"] == []
    assert (await s2.get("/api/me/hiring-drives")).json()["drives"] == []  # stopped sharing: never eligible
    assert (await s1.post(f"/api/me/hiring-drives/{d['id']}/opt-in")).status_code == 404
    # nothing is shared before opt-in, even after "Share list with company"
    r = await owner.post(f"{base(oid)}/{d['id']}/share")
    assert r.status_code == 200 and r.json()["shared"] == 0
    assert (await co.get(f"/api/hiring-drive/{token}/students")).json()["students"] == []
    # s0 opts in: still not visible until the college shares
    r = await s0.post(f"/api/me/hiring-drives/{d['id']}/opt-in")
    assert r.status_code == 200 and r.json()["optedIn"] is True and r.json()["shared"] is False
    assert (await co.get(f"/api/hiring-drive/{token}/students")).json()["students"] == []
    r = await owner.post(f"{base(oid)}/{d['id']}/share")
    assert r.json()["shared"] == 1 and r.json()["funnel"]["optedIn"] == 1
    lst = (await co.get(f"/api/hiring-drive/{token}/students")).json()["students"]
    assert [x["name"] for x in lst] == ["Student s0"]  # t0 did not opt in: never shown
    card = lst[0]
    assert card["overall"] == 80 and {s["key"]: s["score"] for s in card["skills"]}["coding"] == 85
    assert "user_id" not in card and "id" not in card
    one = (await co.get(f"/api/hiring-drive/{token}/students/{card['cid']}")).json()
    assert one["resume"] is not None and one["resume"]["personal"].get("email", "") == ""  # no contact details
    # t0's membership is not reachable by any id the company could guess
    assert (await co.get(f"/api/hiring-drive/{token}/students/{who['t0'][1]}")).status_code == 404
    # withdraw: off the company's list at once
    r = await s0.post(f"/api/me/hiring-drives/{d['id']}/withdraw")
    assert r.status_code == 200 and r.json()["optedIn"] is False
    assert (await co.get(f"/api/hiring-drive/{token}/students")).json()["students"] == []
    assert (await co.get(f"/api/hiring-drive/{token}/students/{card['cid']}")).status_code == 404
    st = {s["name"]: s["status"] for s in (await owner.get(f"{base(oid)}/{d['id']}")).json()["students"]}
    assert st["Student s0"] == "withdrawn"
    # stopping sharing with the college also removes an opted-in, shared student
    await t0.post(f"/api/me/hiring-drives/{d['id']}/opt-in")
    await owner.post(f"{base(oid)}/{d['id']}/share")
    assert len((await co.get(f"/api/hiring-drive/{token}/students")).json()["students"]) == 1
    await db[MEMBERSHIPS].update_one({"_id": who["t0"][1]}, {"$set": {"consent.given": False}})
    assert (await co.get(f"/api/hiring-drive/{token}/students")).json()["students"] == []
    acts = {e["action"] async for e in db[AUDIT_LOG].find({"target": d["id"]})}
    assert {"hiring_drive_opt_in", "hiring_drive_withdraw", "hiring_drive_share", "hiring_drive_view"} <= acts


async def test_funnel_rounds_email_only_and_offers_flow(owner, make_client, outbox, db, no_whatsapp):
    org, who, d, token, co = await posted(owner, make_client, outbox, db)
    oid = org["id"]
    for k in ("s0", "t0"):
        assert (await who[k][0].post(f"/api/me/hiring-drives/{d['id']}/opt-in")).status_code == 200
    await owner.post(f"{base(oid)}/{d['id']}/share")
    cards = {c["name"]: c for c in (await co.get(f"/api/hiring-drive/{token}/students")).json()["students"]}
    s0c, t0c = cards["Student s0"]["cid"], cards["Student t0"]["cid"]
    assert (
        await co.put(f"/api/hiring-drive/{token}/students/{s0c}/stage", json={"stage": "shortlisted"})
    ).status_code == 200
    assert (
        await co.put(f"/api/hiring-drive/{token}/students/{t0c}/stage", json={"stage": "interviewed"})
    ).status_code == 200
    # Schedule round: email to the students in the round only
    outbox.sent.clear()
    rnd = {"name": "Technical interview", "date": P.shift(P.ist_day(now()), 10), "time": "10:30",
           "place": "Seminar hall", "ids": [who["t0"][1]]}  # fmt: skip
    r = await owner.post(f"{base(oid)}/{d['id']}/rounds", json=rnd)
    assert r.status_code == 201 and r.json()["sent"] == 1
    assert [m.to for m in outbox.sent] == ["t0@example.com"] and "Technical interview" in outbox.sent[0].text
    # a student not on the company's list can't be put in a round
    r = await owner.post(f"{base(oid)}/{d['id']}/rounds", json={"name": "Test", "date": P.shift(P.ist_day(now()), 10),
                                                              "ids": [who["s1"][1]]})  # fmt: skip
    assert r.status_code == 422
    mine = (await who["t0"][0].get("/api/me/hiring-drives")).json()["drives"][0]
    assert mine["rounds"][0]["name"] == "Technical interview" and mine["stageName"] == "Interviewed"
    # offer: lands on the college's Offers page
    r = await co.post(f"/api/hiring-drive/{token}/students/{t0c}/offer", json={"ctcLpa": 5.5, "type": "full_time"})
    assert r.status_code == 201 and r.json()["stage"] == "offered"
    assert (await co.post(f"/api/hiring-drive/{token}/students/{t0c}/offer", json={})).status_code == 409
    offers = (await owner.get(f"/api/org/{oid}/offers")).json()
    assert len(offers) == 1 and offers[0]["company"] == "Acme Systems" and offers[0]["ctcLpa"] == 5.5
    assert offers[0]["student"]["name"] == "Student t0"
    assert (await db[OFFERS].find_one({}))["drive_id"] == d["id"]
    fn = (await owner.get(f"{base(oid)}/{d['id']}")).json()["funnel"]
    assert fn == {"eligible": 2, "optedIn": 2, "shared": 2, "shortlisted": 2, "interviewed": 1, "offers": 1}
    lst = (await owner.get(base(oid))).json()
    assert lst["canRun"] is True and lst["drives"][0]["funnel"] == fn
    acts = {e["action"] async for e in db[AUDIT_LOG].find({"target": d["id"]})}
    assert {"hiring_drive_round", "hiring_drive_offer", "hiring_drive_stage"} <= acts
    rnd = await db[AUDIT_LOG].find_one({"action": "hiring_drive_round"})
    assert rnd["data"]["channel"] == "email" and rnd["data"]["orgs"] == [oid]


async def test_role_access_and_other_orgs(owner, make_client, outbox, db):
    org, g, g2, who = await world(owner, make_client, outbox, db)
    oid = org["id"]
    d, token = await invite(owner, outbox, oid)
    full, _ = await coordinator(owner, make_client, outbox, oid)  # full access: may run drives
    assert (await full.get(f"{base(oid)}/{d['id']}")).status_code == 200
    co = await company_sign_in(make_client, outbox, token)
    assert (await co.put(f"/api/hiring-drive/{token}/post", json=post_body())).status_code == 200
    # a coordinator limited to g2 (invited before PR D, so they keep drives): only g2's students, never g1's
    part, ps = await coordinator(owner, make_client, outbox, oid, email="part@example.com", group_ids=[g2["id"]])
    everyone = {s["name"] for s in (await owner.get(f"{base(oid)}/{d['id']}")).json()["students"]}
    mine = {s["name"] for s in (await part.get(f"{base(oid)}/{d['id']}")).json()["students"]}
    assert mine == {"Student t0"} and mine < everyone  # the owner also sees g1's eligible student
    # PR D's "run hiring drives" switch off: no drives at all
    await db[ORG_STAFF].update_one({"_id": ps["id"]}, {"$set": {"perms": {"readiness": True, "drives": False}}})
    r = await part.get(base(oid))  # PR D's permission gate (app/orgs/coord.py RULES) refuses before drives code runs
    assert r.status_code == 403 and r.json()["error"]["code"] == "no_permission"
    assert (await part.get(f"{base(oid)}/{d['id']}")).status_code == 403
    assert (await part.post(f"{base(oid)}/{d['id']}/share")).status_code == 403
    v, _ = await coordinator(owner, make_client, outbox, oid, email="viewer@example.com", role="viewer")
    r = await v.post(base(oid), json={"company": "X Co", "role": "Analyst", "contactEmail": "a@x.example.com"})
    assert r.status_code == 403
    other, _ = await second_org(owner)
    oc, _ = await coordinator(owner, make_client, outbox, other["id"], email="other@example.com")
    assert (await oc.get(f"/api/org/{other['id']}/hiring-drives")).status_code == 404  # not a college
    assert (await oc.get(f"{base(oid)}/{d['id']}")).status_code == 404
    # cancelled: the company's link stops working
    assert (await full.delete(f"{base(oid)}/{d['id']}")).status_code == 204
    assert (await make_client().get(f"/api/hiring-drive/{token}")).status_code == 404


async def test_download_my_data_erase_and_retention(owner, make_client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    org, who, d, token, co = await posted(owner, make_client, outbox, db)
    s0, mid, uid = who["s0"]
    await s0.post(f"/api/me/hiring-drives/{d['id']}/opt-in")
    await owner.post(f"{base(org['id'])}/{d['id']}/share")
    await owner.post(f"{base(org['id'])}/{d['id']}/rounds",
                     json={"name": "Aptitude test", "date": P.shift(P.ist_day(now()), 5), "ids": [mid]})  # fmt: skip
    r = await s0.get("/api/me/data-export")
    assert r.status_code == 200 and "hiringDrives" in r.json(), (r.status_code, r.text[:2000])
    exp = r.json()["hiringDrives"]
    assert (
        exp[0]["company"] == "Acme Systems"
        and exp[0]["optedIn"] is True
        and exp[0]["rounds"][0]["name"] == "Aptitude test"
    )
    assert "hiring_drive_students" in RT.TYPES and RT.TYPES["hiring_drive_students"].collection == HIRING_DRIVE_STUDENTS
    assert "hiring_drives" in RT.TYPES
    out = await erase_user_data(db, uid)
    assert out["hiring_drive_students"] == 1
    assert await db[HIRING_DRIVE_STUDENTS].count_documents({"user_id": uid}) == 0
    drive = await db[HIRING_DRIVES].find_one({"_id": d["id"]})
    assert all(mid not in r["membership_ids"] for r in drive["rounds"])
    assert await db[ORGANIZATIONS].count_documents({"_id": org["id"]}) == 1
