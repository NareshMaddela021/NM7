"""Batch P1b: "What Nm7 understood", the card after the job seeker's one-screen onboarding. Years only from dates the
resume shows (never made up), skills grouped by years, the target role / city / join time / pay from the answers,
shown until closed."""

from datetime import date

from app.core.db import JOB_PROFILES, USERS
from app.setup import understood as U
from tests.test_profile_setup import person, put

TODAY = date(2026, 11, 29)
PROFILE = {
    "personal": {"headline": "Analyst"},
    "exp": [
        {"title": "Data analyst", "from": "2024-12", "current": True, "description": "SQL and Power BI reports"},
        {"title": "MIS executive", "from": "2023-01", "to": "2024-11", "description": "Excel trackers, SQL"},
        {"title": "Intern", "from": "", "to": "", "description": "Python scripts"},  # no dates: counts for nothing
    ],
    "skillGroups": [
        {"id": "core", "value": "SQL, Excel, Power BI, Tableau"},
        {"id": "tools", "value": "Python (3 years), Communication"},
    ],
}


def test_years_only_from_dates():
    assert U.total_years(PROFILE, TODAY) == 3  # Jan 2023 to Nov 2026: 47 months
    assert U.total_years({"exp": [{"title": "X", "from": "", "to": ""}]}, TODAY) is None
    assert U.total_years({}, TODAY) is None
    assert U.total_years({"exp": [{"from": "2026-06", "current": True}]}, TODAY) == 0  # under a year
    # overlapping jobs are counted once
    two = {"exp": [{"from": "2024-01", "to": "2024-12"}, {"from": "2024-06", "to": "2025-12"}]}
    assert U.total_years(two, TODAY) == 2
    assert U.current_role(PROFILE) == "Data analyst"
    assert U.current_role({"personal": {"headline": "Analyst"}}) == "Analyst"


def test_skills_grouped_by_years_never_invented():
    g = U.skills_by_years(PROFILE, TODAY)
    by = {x["years"]: x["skills"] for x in g}
    assert by[3] == ["SQL", "Python"]  # SQL: both dated jobs; Python: the resume says 3 years
    assert by[1] == ["Excel"]  # Jan 2023 to Nov 2024
    assert by[2] == ["Power BI"]  # Dec 2024 to now
    assert by[None] == ["Tableau", "Communication"]  # no dated job names them: shown without years
    assert [x["years"] for x in g] == [3, 2, 1, None]  # most years first, unknown last


async def test_card_after_onboarding_until_closed(client, outbox, db):
    me = await person(client, outbox)
    uid = me["id"]
    c = (await client.get("/api/me/setup/jobseeker/understood")).json()
    assert c["show"] is False and c["done"] is False  # not before the onboarding is finished
    await db[JOB_PROFILES].insert_one({"_id": uid, "data": PROFILE, "version": 1})
    answers = {"resume": "uploaded", "roles": ["Senior Data Analyst"], "cities": ["Hyderabad"], "notice": "30_days",
               "pay": {"amount": 9, "unit": "lpa"}}  # fmt: skip
    await put(client, "jobseeker", answers=answers, done=True)
    c = (await client.get("/api/me/setup/jobseeker/understood")).json()
    assert c["show"] is True and c["role"] == "Data analyst" and c["years"] is not None and c["years"] >= 3
    assert (c["target"], c["city"], c["notice"], c["noticeDays"]) == ("Senior Data Analyst", "Hyderabad", "30_days", 30)
    assert c["pay"] == {"amount": 9, "unit": "lpa"}
    assert any(None is x["years"] and "Communication" in x["skills"] for x in c["skills"])
    c = (await client.post("/api/me/setup/jobseeker/understood/dismiss")).json()
    assert c["show"] is False and c["closedAt"]
    # editing the onboarding later keeps it closed
    await put(client, "jobseeker", answers={"cities": ["Pune"]})
    assert (await client.get("/api/me/setup/jobseeker/understood")).json()["show"] is False
    assert (await db[USERS].find_one({"_id": uid}))["setup"]["jobseeker"]["understood_closed_at"]


async def test_nothing_known_nothing_shown_as_fact(client, outbox):
    await person(client, outbox)
    await put(client, "jobseeker", answers={"linkedin": "linkedin.com/in/asha-rao"}, done=True)
    c = (await client.get("/api/me/setup/jobseeker/understood")).json()
    assert c["show"] is True and c["role"] == "" and c["years"] is None and c["skills"] == []
    assert c["target"] == "" and c["pay"] is None and c["notice"] is None


async def test_only_for_job_seekers(client, outbox):
    await person(client, outbox, roles=("student",))
    r = await client.get("/api/me/setup/jobseeker/understood")
    assert r.status_code == 400
