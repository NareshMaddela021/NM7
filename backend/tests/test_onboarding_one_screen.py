"""Batch P1a: the job seeker's one-screen onboarding after sign-up. Resume or LinkedIn link is required to finish; the
answers land in the Job Profile, Ready to join and Auto Apply's rules, only where empty; Auto Apply is never turned on
and stays on "Approve each"; the LinkedIn link is only stored, never opened."""

from app.autoapply.rules import mode_of
from app.core.db import HIRE_PROFILES, JOB_PROFILES, USERS
from app.jobs.titles import role_names
from tests.test_profile_setup import err, person, put

FULL = {
    "resume": "uploaded",
    "roles": ["Data analyst", "  Senior   Data Analyst ", "data analyst", "BI developer"][:3],
    "cities": ["Hyderabad", "bangalore"],
    "remote": True,
    "pay": {"amount": 8.5, "unit": "lpa"},
    "notice": "30_days",
    "style": "hybrid",
    "relocate": False,
}


async def test_one_screen_saves_everywhere_without_turning_anything_on(client, outbox, db):
    me = await person(client, outbox)
    uid = me["id"]
    s = await put(client, "jobseeker", answers=FULL, step="results", done=True)
    assert s["done"] and s["answers"]["roles"] == ["Data analyst", "Senior Data Analyst"]  # duplicates dropped
    assert s["answers"]["cities"] == ["Hyderabad", "Bengaluru"] and s["pending"] == 0
    u = await db[USERS].find_one({"_id": uid})
    assert u["target_role"] == "Data analyst" and u["job_alert"]["roles"] == ["Data analyst", "Senior Data Analyst"]
    assert u["job_alert"]["on"] is False
    a = u["auto_apply"]
    assert a["roles"] == ["Data analyst", "Senior Data Analyst"] and a["cities"] == ["Hyderabad", "Bengaluru"]
    assert a["remote"] is True and a["min_salary"] == 850_000 and a["notice_period"] == "30_days"
    assert "on" not in a and "consent_at" not in a and "v2_consent_at" not in a and "mode" not in a
    assert mode_of(a) == "approve"  # "Approve each" stays the default
    assert (await client.get("/api/me/auto-apply")).json()["settings"]["on"] is False
    h = await db[HIRE_PROFILES].find_one({"_id": uid})
    assert h["on"] is False and h["salary"] == {"amount": 8.5, "unit": "lpa"} and h["notice_days"] == 30
    assert h["work_style"] == "hybrid" and h["relocate"] is False
    hire = (await client.get("/api/me/hire")).json()
    assert hire["on"] is False and hire["available"] is False and hire["noticeDays"] == 30
    p = (await db[JOB_PROFILES].find_one({"_id": uid}))["data"]["personal"]
    assert p["headline"] == "Data analyst" and p["location"] == "Hyderabad"


async def test_resume_or_linkedin_is_required_to_finish(client, outbox, db):
    me = await person(client, outbox)
    rest = {k: v for k, v in FULL.items() if k != "resume"}
    r = await client.put("/api/me/setup/jobseeker", json={"answers": rest, "done": True})
    assert r.status_code == 400 and err(r) == "resume_needed"
    assert "setup" not in await db[USERS].find_one({"_id": me["id"]})  # nothing half-saved
    s = await put(client, "jobseeker", answers={"linkedin": "www.linkedin.com/in/asha-rao-123/"}, done=True)
    assert s["done"] and s["answers"]["linkedin"] == "https://www.linkedin.com/in/asha-rao-123/"
    jp = await db[JOB_PROFILES].find_one({"_id": me["id"]})
    assert jp["data"]["links"]["linkedin"] == "https://www.linkedin.com/in/asha-rao-123/"


async def test_later_questions_can_be_skipped(client, outbox):
    await person(client, outbox)
    s = await put(client, "jobseeker", answers={"resume": "uploaded"}, skip=["roles", "city", "pay", "style"],
                  done=True)  # fmt: skip
    assert s["done"] and s["skipped"] == ["roles", "city", "pay", "style"]


async def test_linkedin_link_only_and_limits(client, outbox):
    await person(client, outbox)
    for bad in [
        {"linkedin": "https://evil.example/in/asha"},
        {"linkedin": "https://linkedin.com/company/acme"},
        {"linkedin": "javascript:alert(1)"},
        {"linkedin": "https://linkedin.com.evil.example/in/asha"},
        {"roles": ["A", "B", "C", "D"]},
        {"pay": {"amount": 0}},
        {"pay": {"amount": 20000, "unit": "week"}},
        {"notice": "45_days"},
        {"style": "anywhere"},
    ]:
        r = await client.put("/api/me/setup/jobseeker", json={"answers": bad})
        assert r.status_code == 422, (bad, r.text)


async def test_never_overwrites_rules_or_ready_to_join(client, outbox, db):
    me = await person(client, outbox)
    uid = me["id"]
    await db[USERS].update_one(
        {"_id": uid},
        {"$set": {"auto_apply": {"roles": ["Nurse"], "remote": False, "min_salary": 300000, "mode": "digest"}}},
    )
    await db[HIRE_PROFILES].insert_one(
        {"_id": uid, "on": True, "consent_at": None, "salary": {"amount": 30000, "unit": "month"}, "notice_days": 60}
    )
    s = (await client.get("/api/me/setup/jobseeker")).json()
    assert s["answers"]["roles"] == ["Nurse"] and s["answers"]["pay"] == {"amount": 30000, "unit": "month"}
    assert s["answers"]["notice"] == "60_days" and {"roles", "pay", "notice"} <= set(s["prefilled"])
    await put(client, "jobseeker", answers=FULL, done=True)
    a = (await db[USERS].find_one({"_id": uid}))["auto_apply"]
    assert (a["roles"], a["remote"], a["min_salary"], a["mode"]) == (["Nurse"], False, 300000, "digest")
    assert a["cities"] == ["Hyderabad", "Bengaluru"] and a["notice_period"] == "30_days"  # these were empty
    h = await db[HIRE_PROFILES].find_one({"_id": uid})
    assert h["salary"] == {"amount": 30000, "unit": "month"} and h["notice_days"] == 60 and h["on"] is True
    assert h["work_style"] == "hybrid"


async def test_roles_from_resume(client, outbox, db):
    me = await person(client, outbox)
    text = "Data Analyst at Acme. SQL, Python, Power BI, Excel dashboards and reporting for sales."
    r = (await client.post("/api/me/setup/roles-from-resume", json={"text": text})).json()
    assert r["roles"] and set(r["roles"]) <= set(role_names()) and "SQL" in r["skills"]
    # nothing is stored
    assert "setup" not in await db[USERS].find_one({"_id": me["id"]})
    # with no text, the Job Profile is read
    await db[JOB_PROFILES].insert_one({"_id": me["id"], "data": {"personal": {"headline": "Data analyst"}}})
    assert (await client.post("/api/me/setup/roles-from-resume", json={})).json()["roles"]
    r = await client.post("/api/me/setup/roles-from-resume", json={"text": "x" * 30_001})
    assert r.status_code == 422
