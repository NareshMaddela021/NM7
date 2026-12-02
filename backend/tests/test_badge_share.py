# ruff: noqa: E501
"""Privacy: a "Skill verified" badge (V2 and the S2 learning path one) and its scores reach a company only when the
candidate shares that skill check (the share switch on their result). Hire now, the verified-only filter, the
applicant list and detail (and the Auto Apply block that reads the same level) all follow it; the candidate's own
level page is unchanged."""

from datetime import timedelta

import pytest

from app.core.db import SKILL_ATTEMPTS, USERS, VETTING_VERIFIED
from app.core.time import now
from tests.test_companies_apply import student
from tests.test_companies_posting import no_ai, verified  # noqa: F401
from tests.test_companies_signup import H, no_network  # noqa: F401
from tests.test_hire_shortlist import READY, post_job


@pytest.fixture(autouse=True)
def vetting_public(monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)


def no_badge_in(blob: str) -> bool:
    return "Skill verified" not in blob and "87/100" not in blob and "'score': 87" not in blob


async def test_company_sees_badges_only_when_shared(client, outbox, db, make_client):
    session, cid = await verified(client, outbox, db)
    job = await post_job(client, session, cid)  # skills: SQL, Power BI
    c = await student(make_client, outbox, "asha@example.com", "Asha Rao")
    assert (await c.put("/api/me/hire", json=READY)).status_code == 200
    assert (await c.post(f"/api/jobs/{job}/apply", json={"consent": True, "answers": {}})).status_code == 201
    uid = (await db[USERS].find_one({"email": "asha@example.com"}))["_id"]
    t = now()
    await db[VETTING_VERIFIED].insert_one({"user_id": uid, "test": "SQL", "band": "1-3", "score": 87, "task_score": 80,
                                           "at": t, "expires_at": t + timedelta(days=90)})  # fmt: skip
    entry = {"skill": "SQL", "role": "data-analyst", "at": t, "band": "1-3", "score": 87, "task": 80, "source": "v2"}
    await db[USERS].update_one({"_id": uid}, {"$set": {"verified_skills": [entry], "vetting": {
        "level": 2, "ready_now": True, "visible": True, "next": [], "skill_verified": ["SQL"], "at": t}}})  # fmt: skip
    # a finished skill check with sharing OFF (the default)
    aid = (await db[SKILL_ATTEMPTS].insert_one({"user_id": uid, "skill": "SQL", "share": False, "submitted_at": t,
                                                "score": 87})).inserted_id  # fmt: skip
    hire = f"/api/company/{cid}/hire/shortlist"
    apps = f"/api/company/{cid}/applicants"

    async def company_views():
        row = (await client.get(hire, params={"job": job}, headers=H(session))).json()["items"][0]
        only = (await client.get(hire, params={"job": job, "verified": True}, headers=H(session))).json()["items"]
        lst = (await client.get(apps, params={"job": job}, headers=H(session))).json()["items"][0]
        one = (await client.get(f"{apps}/{lst['id']}", headers=H(session))).json()
        return row, only, lst, one

    row, only, lst, one = await company_views()
    assert row["skillVerified"] is None and row["verified"] == [] and row["skillCheck"] is None
    assert not any("87/100" in r for r in row.get("reasons") or [])
    assert only == []  # the "Skill verified only" filter can't reveal an unshared badge either
    assert lst["level"]["skillVerified"] == [] and one["level"]["skillVerified"] == []
    assert one["level"]["level"] == 1 and one["level"]["label"] == "Profile ready"  # not shown as L2 "Skill verified"
    assert no_badge_in(str(row)) and no_badge_in(str(lst)) and no_badge_in(str(one))
    # sharing ON: every company view shows it
    await db[SKILL_ATTEMPTS].update_one({"_id": aid}, {"$set": {"share": True}})
    row, only, lst, one = await company_views()
    assert row["skillVerified"]["test"] == "SQL" and row["skillVerified"]["score"] == 87
    assert [v["skill"] for v in row["verified"]] == ["SQL"] and row["skillCheck"]["skill"] == "SQL"
    assert [r["key"] for r in only] == [uid]
    assert lst["level"]["skillVerified"] == ["SQL"] and one["level"]["skillVerified"] == ["SQL"]
    assert one["level"]["label"] == "Skill verified"
    # the candidate's own level page counts their badge whatever the share switch says (checked last: it recomputes)
    await db[SKILL_ATTEMPTS].update_one({"_id": aid}, {"$set": {"share": False}})
    mine = (await c.get("/api/me/level")).json()
    assert mine["steps"]["Pass a skill check and its practical task"] is True


async def test_shared_skills_is_per_skill(db):
    from app.hire.skillcheck import shared_skills

    t = now()
    await db[SKILL_ATTEMPTS].insert_many([
        {"user_id": "u1", "skill": "SQL", "share": True, "submitted_at": t},
        {"user_id": "u1", "skill": "Excel", "share": False, "submitted_at": t},
        {"user_id": "u1", "skill": "Java", "share": True, "submitted_at": None},  # not finished
        {"user_id": "u2", "skill": "Excel", "share": False, "submitted_at": t},
    ])  # fmt: skip
    assert await shared_skills(db, ["u1", "u2"]) == {"u1": {"SQL"}}
    assert await shared_skills(db, []) == {}
