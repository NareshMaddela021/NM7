"""College invite join (PR IV, API, needs Mongo): joining with the personal bulk-invite link copies the roll list's
department and batch onto the student's college card (never over their own), counts as verified by the college's
list everywhere (card, My groups, boards, contests), students who joined before this get the same at read time from
the stored invite, and the college's side shows the same branch and year. Made-up students only (@example.com)."""

from app.college import practice
from app.college.invite_proof import apply_invites
from app.core.db import MEMBERSHIPS, ORG_GROUPS, STUDENT_INVITES, USERS
from app.core.time import now
from app.social import leaderboards as LB
from app.social import ranking as RK
from app.trust.retention import TYPES, clean_type
from tests.test_college_bulk_invite import college, rows, send, token_for
from tests.test_college_bulk_invite import owner as owner  # noqa: F401 (the fixture)
from tests.test_orgs import member

CSE = "Computer Science (CSE)"


def demo_row(**kw):
    return [{"rollNo": "DEMO001", "name": "Demo Student", "email": "demo001@example.com", "department": "CSE",
             "batch": "2027", **kw}]  # fmt: skip


async def invited(owner, make_client, outbox, db):
    org, base = await college(owner)
    r = await send(owner, base, demo_row())
    assert r.status_code == 200, r.text
    student, me = await member(make_client, outbox, "demo001@example.com", "Demo Student")
    return org, base, student, me, token_for(outbox, "demo001@example.com")


async def test_join_copies_branch_and_year_and_is_verified_by_the_list(owner, make_client, outbox, db):
    org, _, student, _, token = await invited(owner, make_client, outbox, db)
    info = (await student.get(f"/api/public/college-invites/{token}")).json()
    assert (info["branch"], info["year"]) == (CSE, 2027) and CSE in info["branches"] and 2027 in info["years"]
    r = await student.post(f"/api/me/college-invites/{token}/join", json={"consent": True, "resumeId": "r1"})
    assert r.status_code == 201, r.text
    assert r.json()["college"] == {"method": "invite", "status": "verified", "branch": CSE, "year": 2027}
    m = await db[MEMBERSHIPS].find_one({"org_id": org["id"]})
    assert m["college"]["method"] == "invite" and m["college"]["verified_at"]
    card = (await student.get("/api/me/college")).json()["college"]
    assert (card["branch"], card["year"], card["status"], card["method"]) == (CSE, 2027, "verified", "invite")
    assert card["groupName"] == "CSE 2027"
    groups = (await student.get("/api/me/groups")).json()
    assert groups[0]["college"]["status"] == "verified" and groups[0]["fields"]["roll"] == "DEMO001"
    # boards: the one "verified" rule counts this student
    mine = await LB.my_membership(db, m["user_id"])
    assert mine and RK.eligible_member(mine[0])
    await db[USERS].update_one({"_id": m["user_id"]}, {"$set": {"leaderboard_show": True}})
    es = await LB.college_entries(db, org["id"])
    assert [(e.branch, e.year) for e in es] == [(CSE, 2027)]
    # the college's side: the same branch and year (readiness, dashboard, exports read these rows)
    gs = await db[ORG_GROUPS].find({"org_id": org["id"]}).to_list(None)
    rows_ = await practice.members(db, gs)
    assert [(x["roll"], x["branch"], x["batch"]) for x in rows_] == [("DEMO001", CSE, 2027)]


async def test_the_student_can_change_what_was_filled_in(owner, make_client, outbox, db):
    org, _, student, _, token = await invited(owner, make_client, outbox, db)
    body = {"consent": True, "resumeId": "r1", "branch": "Other", "branchOther": "Marine Engineering", "year": 2028}
    r = await student.post(f"/api/me/college-invites/{token}/join", json=body)
    assert r.status_code == 201, r.text
    c = r.json()["college"]
    assert (c["branch"], c["year"], c["status"]) == ("Marine Engineering", 2028, "verified")


async def test_a_bad_year_is_refused_before_joining(owner, make_client, outbox, db):
    org, _, student, _, token = await invited(owner, make_client, outbox, db)
    r = await student.post(f"/api/me/college-invites/{token}/join", json={"consent": True, "resumeId": "r1",
                                                                          "year": 1990})  # fmt: skip
    assert r.status_code == 400 and r.json()["error"]["code"] == "bad_year"
    assert await db[MEMBERSHIPS].count_documents({"org_id": org["id"]}) == 0
    assert (await db[STUDENT_INVITES].find_one({}))["status"] != "joined"


async def test_never_overwrites_the_students_own_branch_and_year(owner, make_client, outbox, db):
    org, _, student, me, token = await invited(owner, make_client, outbox, db)
    # the student is already in another group of the same college and gave their own branch and year there
    r = await student.post("/api/me/groups/join", json={"code": "JNTUA26", "consent": True, "resumeId": "r1",
                                                         "fields": {"roll": "DEMO001", "branch": "ECE"}})  # fmt: skip
    assert r.status_code == 201, r.text
    assert (await student.patch("/api/me/college", json={"branch": "Mechanical", "year": 2028})).status_code == 200
    r = await student.post(f"/api/me/college-invites/{token}/join", json={"consent": True, "resumeId": "r1"})
    assert r.status_code == 201, r.text
    c = r.json()["college"]
    assert (c["branch"], c["year"], c["status"], c["method"]) == ("Mechanical", 2028, "verified", "invite")


async def test_a_group_join_code_stays_unverified(owner, make_client, outbox, db):
    org, _ = await college(owner)
    student, _ = await member(make_client, outbox, "plain@example.com", "Plain Student")
    r = await student.post("/api/me/groups/join", json={"code": "JNTUA26", "consent": True, "resumeId": "r1",
                                                         "fields": {"roll": "21A99", "branch": "CSE"}})  # fmt: skip
    assert r.status_code == 201, r.text
    card = (await student.get("/api/me/college")).json()["college"]
    assert (card["method"], card["status"], card["branch"], card["year"]) == ("group_code", "unverified", "", None)


async def test_students_who_joined_before_the_fix_read_from_the_stored_invite(owner, make_client, outbox, db):
    org, base = await college(owner)
    await send(owner, base, rows(2, dept="CSE", batch="2027"))
    token = token_for(outbox, "st0@example.com")
    student, _ = await member(make_client, outbox, "st0@example.com", "Student 0")
    r = await student.post(f"/api/me/college-invites/{token}/join", json={"consent": True, "resumeId": "r1"})
    assert r.status_code == 201, r.text
    mid = r.json()["id"]
    # as stored by the join before PR IV: no college check on the membership
    await db[MEMBERSHIPS].update_one({"_id": mid}, {"$unset": {"college": ""}})
    before = await db[MEMBERSHIPS].find_one({"_id": mid})
    card = (await student.get("/api/me/college")).json()["college"]
    assert (card["branch"], card["year"], card["status"], card["method"]) == (CSE, 2027, "verified", "invite")
    assert (await student.get("/api/me/groups")).json()[0]["college"]["status"] == "verified"
    mine = await LB.my_membership(db, before["user_id"])
    assert RK.eligible_member(mine[0])
    await db[USERS].update_one({"_id": before["user_id"]}, {"$set": {"leaderboard_show": True}})
    assert [e.branch for e in await LB.college_entries(db, org["id"])] == [CSE]
    gs = await db[ORG_GROUPS].find({"org_id": org["id"]}).to_list(None)
    assert [(x["branch"], x["batch"]) for x in await practice.members(db, gs)] == [(CSE, 2027)]
    # reading never writes
    assert await db[MEMBERSHIPS].find_one({"_id": mid}) == before
    # someone else's membership never borrows the invite
    fake = {**before, "_id": "other-m", "user_id": "someone-else"}
    assert (await apply_invites(db, [fake]))[0].get("college") is None
    # a group join code student's view is unchanged
    assert (await apply_invites(db, [{"_id": "x", "user_id": "y"}])) == [{"_id": "x", "user_id": "y"}]
    # before the retention job deletes the joined invite (a year after joining), the check is kept on the membership
    await db[STUDENT_INVITES].update_one({"membership_id": mid}, {"$set": {"joined_at": now().replace(year=2020)}})
    assert await clean_type(db, TYPES["student_invites"], 30, now()) == 1
    assert not await db[STUDENT_INVITES].find_one({"membership_id": mid})
    kept = (await db[MEMBERSHIPS].find_one({"_id": mid}))["college"]
    assert (kept["method"], kept["status"], kept["branch"], kept["year"]) == ("invite", "verified", CSE, 2027)
