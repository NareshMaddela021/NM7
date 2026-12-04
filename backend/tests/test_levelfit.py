"""1 Dec: job level against the person's level (app/jobs/levelfit.py), found live by the PM: the test user Asha Rao (a
student, target Junior Data Analyst, Hyderabad) got "RTR Senior Analyst", "Senior Consultant" and "Automation Engineer
Lead Analyst" on the quick start's "Jobs matched for you". The same rule runs on the board's level filter (level=me
for the signed-in person), "Your first pick" and Auto Apply (engine.level_ok). The eval cases are in
tests/fixtures/job_search_eval.json ("levels", tests/test_job_search_eval.py)."""

import pytest

from app.autoapply import engine
from app.core.db import JOBS, USERS
from app.jobs import levelfit as L
from tests.conftest import signup
from tests.test_jobs_public import add


def job(title, exp="not_stated", company="Acme Corp", **k):
    return {"title": title, "experience": exp, "company": {"name": company}, **k}


ASHA_NEVER = ["RTR Senior Analyst", "Senior Consultant", "Automation Engineer Lead Analyst", "Sr. Data Analyst",
              "Analytics Manager", "Principal Analyst", "Solution Architect", "Head of Data", "Director - Analytics",
              "Assistant Manager - Tax"]  # fmt: skip
NOT_SENIOR = ["Associate - Analytics", "Care Coordinator - Senior Living", "Lead Generation Executive", "Data Analyst",
              "Junior Data Analyst", "Senior Citizen Helpdesk Executive"]  # fmt: skip


def test_asha_is_a_fresher_and_never_sees_senior_titles():
    lv = L.person_level(None, None, [], ["Junior Data Analyst"], student=True)
    assert lv == "fresher"
    assert L.person_level(0, False, [], [], False, has_edu=True) == "fresher"  # education only, no work: a fresher
    assert L.person_level(0, False, [], ["Data Analyst"], student=True) == "fresher"  # the student role alone
    for t in ASHA_NEVER:
        assert L.hidden(lv, job(t)), t
    for t in NOT_SENIOR:
        assert not L.hidden(lv, job(t)), t
    # "Senior" inside the company's own name is not a level
    assert not L.hidden(lv, job("Data Analyst - Senior Infotech", company="Senior Infotech"))
    assert L.hidden(lv, job("Senior Data Analyst - Senior Infotech", company="Senior Infotech"))


@pytest.mark.parametrize("lv", ["internship", "fresher", "0_1"])
def test_freshers_never_get_jobs_needing_3_years(lv):
    assert L.hidden(lv, job("Data Analyst", "3_5")) and L.hidden(lv, job("Data Analyst", "3_plus"))
    assert L.hidden(lv, job("Data Analyst", "1_3", experience_min=3))  # the years beat the band
    assert not L.hidden(lv, job("Data Analyst", "1_3")) and not L.hidden(
        lv, job("Data Analyst", "3_5", experience_min=2)
    )
    # internship, fresher and 0-2 year jobs come first; 1-3 years after the ones that don't say
    assert L.rank(lv, job("Data Analyst Intern")) == 0 and L.rank(lv, job("x", "internship")) == 0
    assert L.rank(lv, job("x", "fresher")) == 0 and L.rank(lv, job("x", "1_3", experience_max=2)) == 0
    assert L.rank(lv, job("x")) == 1 and L.rank(lv, job("x", "1_3")) == 2


def test_one_to_three_years():
    assert L.from_years(2) == "1_3"
    assert L.hidden("1_3", job("Senior Analyst")) and L.hidden("1_3", job("Analyst", "5_8"))
    assert not L.hidden("1_3", job("Data Analyst II", "3_5"))  # a stretch, still shown


def test_experienced_person():
    lv = L.person_level(4, True)
    assert lv == "3_5"
    assert not L.hidden(lv, job("Senior Consultant")) and not L.hidden(lv, job("Analytics Manager", "5_8"))
    assert L.hidden(lv, job("Head of Analytics")) and L.hidden(lv, job("Data Analyst", "8_12"))
    assert L.hidden(lv, job("Data Analyst", "internship")) and L.hidden(lv, job("x", "fresher", job_type="internship"))
    assert L.rank(lv, job("x", "3_5")) == 0 and L.rank(lv, job("x", "fresher")) == 2


def test_senior_person_gets_no_internships():
    lv = L.person_level(9.5, True)
    assert lv == "8_plus" and L.norm("12_15") == "8_plus"
    for j in (job("x", "internship"), job("x", "fresher"), job("x", "0_1"), job("Data Analyst Intern"),
              job("Graduate Trainee - Analytics")):  # fmt: skip
        assert L.hidden(lv, j), j
    assert not L.hidden(lv, job("Head of Data", "15_plus")) and not L.hidden(lv, job("Data Analyst", "1_3"))
    assert not L.hidden(lv, job("Trainee Manager", "8_12"))  # the years say it: the title word doesn't count
    assert not L.hidden(lv, job("x", "internship"), picked=["internship"])  # they picked it themselves
    assert L.hidden("5_8", job("x", "fresher")) and not L.hidden("5_8", job("x", "0_1"))


def test_unknown_level_hides_nothing():
    assert L.person_level(0, True) == "" and L.person_level(None, None) == ""
    assert not L.hidden("", job("Head of Data", "15_plus")) and L.db_filter("") == []
    assert L.person_level(0, False, ["8_12", "5_8"]) == "5_8"  # the lowest level they picked


async def test_database_filter_matches_the_rule(db):
    """db_filter() (the board) and hidden() (Auto Apply, first pick) agree on every job and level."""
    jobs = [
        ("RTR Senior Analyst", "not_stated", None, "Ledgerline"),
        ("Automation Engineer Lead Analyst", "1_3", None, "Corvex"),
        ("Data Analyst - Senior Infotech", "not_stated", None, "Senior Infotech"),
        ("Care Coordinator - Senior Living", "not_stated", None, "Evergreen"),
        ("Lead Generation Executive", "fresher", None, "Kite"),
        ("Data Analyst", "3_5", None, "Finch"), ("Data Analyst", "1_3", 3, "Finch"),
        ("Data Analyst", "3_5", 2, "Finch"),
        ("Data Analyst Intern", "not_stated", None, "Coral"), ("Data Analyst Intern", "internship", None, "Coral"),
        ("Head of Data", "15_plus", None, "Northwind"), ("Analytics Manager", "5_8", None, "Northwind"),
        ("Junior Data Analyst", "fresher", None, "Lakeview"), ("Reporting Analyst", "0_1", None, "Balaji"),
        ("Associate - Analytics", "not_stated", None, "EY"), ("Trainee Manager", "8_12", None, "Kite"),
    ]  # fmt: skip
    docs = []
    for n, (title, exp, lo, co) in enumerate(jobs):
        jt = "internship" if exp == "internship" else "full_time"
        d = await add(db, title=title, experience=exp, jobType=jt, company={"name": co},
                      applyUrl=f"https://lv.example/{n}")  # fmt: skip
        if lo is not None:
            await db[JOBS].update_one({"_id": d["_id"]}, {"$set": {"experience_min": lo, "experience_max": lo + 2}})
        docs.append(d["_id"])
    for lv in L.LEVELS:
        rows = await db[JOBS].find({"_id": {"$in": docs}}).to_list(None)
        want = {j["_id"] for j in rows if not L.hidden(lv, j)}
        got = {j["_id"] async for j in db[JOBS].find({"$and": [{"_id": {"$in": docs}}, *L.db_filter(lv)]})}
        assert got == want, (lv, [j["title"] for j in rows if j["_id"] in got ^ want])


async def test_level_me_works_out_the_signed_in_persons_level(client, outbox, db):
    """Asha has no resume yet: her student role and "Junior Data Analyst" make her a fresher on the board."""
    for n, (title, exp) in enumerate([("RTR Senior Analyst", "not_stated"), ("Senior Consultant", "not_stated"),
                                      ("Automation Engineer Lead Analyst", "not_stated"), ("Data Analyst", "3_5"),
                                      ("Junior Data Analyst", "fresher"), ("Reporting Analyst", "0_1")]):  # fmt: skip
        await add(db, title=title, experience=exp, applyUrl=f"https://asha.example/{n}", locations=["Hyderabad"])

    async def seen(**p):
        r = await client.get("/api/jobs", params={"level": "me", **p})
        assert r.status_code == 200, r.text
        return sorted(j["title"] for j in r.json()["items"])

    assert len(await seen()) == 6  # signed out: "me" is nobody, nothing hidden
    await signup(client, outbox, email="asha@example.com", name="Asha Rao")
    uid = (await db[USERS].find_one({"email": "asha@example.com"}))["_id"]
    await db[USERS].update_one(
        {"_id": uid}, {"$set": {"roles": ["jobseeker", "student"], "target_role": "Junior Data Analyst"}}
    )
    assert await seen() == ["Junior Data Analyst", "Reporting Analyst"]
    assert await seen(q="analyst", city="Hyderabad") == ["Junior Data Analyst", "Reporting Analyst"]
    u = await db[USERS].find_one({"_id": uid})
    assert await L.level_for(db, u) == "fresher"
    # someone with 9 years of dated work: never the fresher job, and the senior ones are back
    await db[USERS].update_one({"_id": uid}, {"$set": {"roles": ["jobseeker"], "target_role": "Data Lead"}})
    from app.core.db import JOB_PROFILES

    exp = [{"title": "Analytics Lead", "from": "2016-01", "to": "2025-06"}]
    await db[JOB_PROFILES].update_one({"_id": uid}, {"$set": {"data": {"exp": exp}}}, upsert=True)
    got = await seen()
    assert "RTR Senior Analyst" in got and "Junior Data Analyst" not in got and "Data Analyst" in got


def test_auto_apply_uses_the_same_rule():
    """engine.level_ok with the job: a fresher resume (no work, education) never gets a Senior title even when the job
    gives no years (the fit alone says "unknown" there); a 10-year resume gets no internship."""
    fresher = {"level": "not_stated", "experience": "unknown", "years": 0, "work": False, "edu": True}
    assert engine.level_ok(fresher, {"experience": []})  # without the job: as before
    assert not engine.level_ok(fresher, {"experience": []}, job("RTR Senior Analyst"))
    assert not engine.level_ok(fresher, {"experience": [], "roles": ["Junior Data Analyst"]}, job("Senior Consultant"))
    assert engine.level_ok(fresher, {"experience": []}, job("Junior Data Analyst"))
    senior = {"level": "internship", "experience": "over", "years": 10, "work": True}
    assert not engine.level_ok(senior, {"experience": []}, job("Data Analyst Intern", "internship"))
    assert engine.level_ok(senior, {"experience": ["internship"]}, job("Data Analyst Intern", "internship"))
    unknown = {"level": "not_stated", "experience": "unknown", "years": 0, "work": True}  # work without dates
    assert engine.level_ok(unknown, {"experience": []}, job("Senior Consultant"))
