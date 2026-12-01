"""Round Q: careers-site job data quality. Clean display titles (the stored title is kept for search), remote only
when the posting says so, the title's city over a location field that disagrees, years read from the words, and the
one-time backfill (a dry run writes nothing; apply is batched, resumable and idempotent; Admin -> Jobs -> Data
quality)."""

import pytest

from app.core.db import JOBS, SETTINGS
from app.core.time import now
from app.jobs import quality
from app.jobs.facts import city_for, experience_from_text, work_type_for
from app.jobs.titles import clean_title, display_title, fix_case


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        # the PM's examples (live, 28 Nov)
        ("Principal Manager Tech Python Infra Ai 8912", "Principal Manager Tech Python Infra AI"),
        ("Specialist Senior Specialist Kyc Legal Compliance 7446", "Senior Specialist KYC Legal Compliance"),
        ("Safety Data Analyst Bengaluru, Karnataka", "Safety Data Analyst"),
        ("Data Engineer Bengaluru", "Data Engineer"),
        ("Document Controller Bengaluru", "Document Controller"),
        ("KEY ACCOUNT MANAGER - GROUP SOUTH Support/Corporate Location...", "Key Account Manager"),
        ("KEY ACCOUNT MANAGER - GROUP SOUTH Support/Corporate Location: Chennai", "Key Account Manager"),
        ("Area Service Engineer Hyderabad", "Area Service Engineer"),
        # more of the same kinds
        ("IT SUPPORT ENGINEER", "IT Support Engineer"),
        ("HEAD OF HR AND ADMIN", "Head of HR and Admin"),
        ("SAP FICO CONSULTANT", "SAP FICO Consultant"),
        ("DEVOPS ENGINEER L2", "DevOps Engineer L2"),
        ("Analyst Senior Analyst Compliance Trade Reporting 8378", "Senior Analyst Compliance Trade Reporting"),
        ("Manager Manager", "Manager"),
        ("Data Engineer New Delhi", "Data Engineer"),
        ("Senior Sales Manager - Based Mumbai", "Senior Sales Manager"),
        ("Premier Acquisition Manager_Sales-Sales_Theni", "Premier Acquisition Manager"),
        ("DevOps Lead Engineer (7+ Years)", "DevOps Lead Engineer"),
        ("Oracle It", "Oracle IT"),
        ("Gen Ai Engineer", "Gen AI Engineer"),
    ],
)
def test_clean_title(raw, clean):
    assert clean_title(raw) == clean


@pytest.mark.parametrize(
    "raw",
    [  # already clean: never changed
        "Senior Data Analyst", "Staff Nurse", "Graduate Engineer Trainee 2025", "Microsoft 365 Administrator",
        "Consultant Dynamics 365", "iOS Developer", "Customer Support Executive (Telugu)",
        "Service technician (AC, mobile, appliances)", "Front-end web developer", "Sales and Marketing Executive",
        "Store Location Manager", "Executive - Corporate Communications", "Software Engineer II", "Hyderabad",
        "EMEA", "Night Shift Supervisor", "node_js developer", "Subassembly Operator (7:00am - 7:00pm)",
        "Head of it support", "Python 3 Developer", "AI Engineer",
    ],
)  # fmt: skip
def test_clean_titles_left_alone(raw):
    assert clean_title(raw) == raw


def test_display_title_and_case():
    raw = "Data Engineer Bengaluru"
    assert display_title({"title": raw, "source": "collector"}) == "Data Engineer"
    assert display_title({"title": raw, "source": "company"}) == raw  # a company's own title as typed
    assert fix_case("Kyc Analyst") == "KYC Analyst" and fix_case("ML OPS ENGINEER") == "ML Ops Engineer"


@pytest.mark.parametrize(
    ("text", "band", "lo", "hi"),
    [
        ("Candidates need 2-4 years of experience in Java.", "1_3", 2, 4),
        ("Requires 3+ years in sales.", "3_5", 3, None),
        ("Minimum 5 yrs in accounts.", "5_8", 5, None),
        ("At least 7 years of experience leading teams.", "5_8", 7, None),
        ("You should have 10 to 15 years experience.", "8_12", 10, 15),
        ("0-1 year of experience is fine.", "0_1", 0, 1),
        ("Experience: 6 months to 1 year.", "0_1", 0, 1),
        ("Freshers can apply.", "fresher", 0, 0),
        ("Open to a fresher with good English.", "fresher", 0, 0),
        ("Open to graduates 2025.", "fresher", 0, 0),
        ("Eligibility: batch 2025/2026 B.Tech.", "fresher", 0, 0),
        ("2026 pass-outs are eligible.", "fresher", 0, 0),
        ("This is an entry level role.", "fresher", 0, 0),
        ("Freshers or up to 2 years of experience.", "1_3", 0, 2),
        ("Not for freshers; 3+ years experience in Python.", "3_5", 3, None),
    ],
)
def test_experience_from_text(text, band, lo, hi):
    got = experience_from_text(text)
    assert got and (got["band"], got["min"], got["max"]) == (band, lo, hi)


@pytest.mark.parametrize(
    "text",
    [
        "Comes with 5 years warranty.", "The company was founded 20 years ago.",
        "We have 25 years of experience serving clients.", "Refresher training is provided every year.",
        "A 4 years degree in engineering is needed.", "Acme has been in business for 30 years.",
        "We are celebrating 20 years of excellence.", "Sign a 2 year bond.", "Work on Python 3 and Windows 11.",
        "Age: 18 to 30 years.", "The office has been open for over 10 years.", "",
        "Minimum 2 years warranty on parts.",
    ],
)  # fmt: skip
def test_experience_not_over_matched(text):
    assert experience_from_text(text) is None


def test_experience_field_is_sure():
    assert experience_from_text("2-4 years", sure=True)["band"] == "1_3"
    assert experience_from_text("2-4 years") is None  # a bare range in free text needs words about experience


def test_work_type_only_when_the_posting_says_so():
    beckman = "Provide field support for instruments at customer sites in Hyderabad. 2-4 years of experience."
    assert work_type_for("Kolkata, West Bengal, India; Remote", "Area Service Engineer Hyderabad", beckman) == "onsite"
    assert work_type_for("Bengaluru", "Engineer", "This is a remote role open across India.") == "remote"
    assert work_type_for("Bengaluru", "Engineer", "You can work from home.") == "remote"
    assert work_type_for("Bengaluru", "Engineer", "WFH with quarterly meetups.") == "remote"
    assert work_type_for("Pune", "Python Developer (Remote)", "") == "remote"
    assert work_type_for("Remote", "Data Analyst", "You will build dashboards.") == "remote"  # nothing says otherwise
    assert work_type_for("Bengaluru", "Analyst", "This is a hybrid role with 3 days a week in the office.") == "hybrid"
    assert work_type_for("Bengaluru, Hybrid", "Analyst", "") == "hybrid"
    # never: a word that only looks like it
    assert work_type_for("Bengaluru", "Cloud Engineer", "Build hybrid cloud platforms.") == "onsite"
    assert work_type_for("Pune", "Remote Sensing Analyst", "") == "onsite"
    assert work_type_for("Pune", "Engineer", "Work from home allowance is provided.") == "onsite"
    assert work_type_for("Pune", "Engineer", "This is not a remote role.") == "onsite"
    assert work_type_for("Kolkata", "Engineer", "") == "onsite"


def test_city_from_title_or_summary_when_the_location_disagrees():
    assert city_for(["Kolkata"], "Area Service Engineer Hyderabad", "") == (["Hyderabad"], "title")
    assert city_for(["Kolkata"], "Service Engineer", "The job is based in Hyderabad.") == (["Hyderabad"], "summary")
    assert city_for(["Kolkata"], "Service Engineer", "Field support in Hyderabad.") == (["Kolkata"], "")  # a mention
    assert city_for(["Bengaluru", "Pune"], "Data Engineer Pune", "") == (["Bengaluru", "Pune"], "")  # agrees
    assert city_for(["India"], "Engineer", "Based in Chennai.") == (["Chennai"], "summary")
    assert city_for(["Pune"], "Engineer", "We have offices in Mumbai, Delhi, Chennai and Kolkata.") == (["Pune"], "")
    # the title decides when it names a city: a summary naming another never undoes it (a second run changes nothing)
    assert city_for(["Kolkata"], "Engineer Pune", "Based in Mumbai.") == (["Pune"], "title")
    assert city_for(["Pune"], "Engineer Pune", "Based in Mumbai.") == (["Pune"], "")


# --- the backfill --------------------------------------------------------------------------------------------------

SUMMARY = (
    "Beckman Coulter needs an Area Service Engineer to provide field support for diagnostics instruments at customer "
    "sites in Hyderabad: installing, servicing and repairing analysers. Candidates need 2-4 years of experience in "
    "field service of medical equipment."
)


def _job(i, **over):
    base = {"_id": f"q{i:04d}", "slug": f"job-{i}", "title": "Data Analyst", "company": {"name": "Acme"},
            "locations": ["Pune"], "remote": False, "work_type": "onsite", "job_type": "full_time",
            "experience": "not_stated", "description": "A data analyst role at Acme in Pune building reports.",
            "status": "active", "source": "collector", "collector": {"location": "Pune", "exp_from": ""},
            "dedupe_key": f"collector:q{i}", "demo": False, "skills": [], "salary": None, "closes_at": None,
            "apply": {"method": "link", "url": f"https://careers.acme.example/{i}", "email": ""},
            "posted_at": now(), "created_at": now(), "updated_at": now()}  # fmt: skip
    return {**base, **over}


async def _seed(db, n_plain=0):
    docs = [
        _job(1, title="Area Service Engineer Hyderabad", company={"name": "Beckman Coulter"}, locations=["Kolkata"],
             remote=True, work_type="remote", description=SUMMARY, collector={"location": "Kolkata", "exp_from": ""}),
        _job(2, title="Specialist Senior Specialist Kyc Legal Compliance 7446"),
        _job(3, title="Senior Data Analyst", experience="5_8", collector={"location": "Pune", "exp_from": "years"},
             description="Needs 1-2 years of experience."),  # years the collector sent: kept
        _job(4, title="Data Engineer Bengaluru", source="company", locations=["Kolkata"]),  # not a careers-site job
        *[_job(10 + k) for k in range(n_plain)],
    ]  # fmt: skip
    await db[JOBS].insert_many(docs)


async def test_plan_reads_only_the_job():
    j = _job(1, title="Area Service Engineer Hyderabad", locations=["Kolkata"], remote=True, work_type="remote",
             description=SUMMARY, collector={"location": "Kolkata", "exp_from": ""})  # fmt: skip
    sets = quality.plan(j)
    assert sets["display_title"] == "Area Service Engineer" and sets["locations"] == ["Hyderabad"]
    assert sets["work_type"] == "onsite" and sets["remote"] is False
    assert (sets["experience"], sets["experience_min"], sets["experience_max"]) == ("1_3", 2, 4)
    assert quality.plan({**j, **{k: v for k, v in sets.items() if "." not in k}}) == {}  # already right


async def test_dry_run_writes_nothing_then_apply_is_idempotent(db):
    await _seed(db, n_plain=5)
    before = [d async for d in db[JOBS].find({}).sort("_id", 1)]
    st = await quality.run(db, "dry", batch=2)  # small batches: the place is kept between them
    assert st["done"] and st["scanned"] == 8  # the company job is not read
    assert [d async for d in db[JOBS].find({}).sort("_id", 1)] == before  # nothing written
    assert st["counts"] == {"titles": 2, "cities": 1, "workTypes": 1, "experience": 1}
    assert st["workMoves"] == {"remote->onsite": 1}
    assert st["bandsBefore"]["not stated"] == 7 and st["bandsAfter"]["not stated"] == 6
    assert st["bandsAfter"]["2-5"] == 1 and st["bandsBefore"]["5-10"] == st["bandsAfter"]["5-10"] == 1
    assert len(st["samples"]) == 2 and st["samples"][0]["after"]["title"] == "Area Service Engineer"

    st = await quality.run(db, "apply", batch=3)
    assert st["changed"] == 2
    one = await db[JOBS].find_one({"_id": "q0001"})
    assert one["title"] == "Area Service Engineer Hyderabad"  # the stored title is kept (search)
    assert one["display_title"] == "Area Service Engineer" and one["locations"] == ["Hyderabad"]
    assert one["work_type"] == "onsite" and not one["remote"]
    assert (one["experience"], one["experience_min"], one["collector"]["exp_from"]) == ("1_3", 2, "description")
    assert (await db[JOBS].find_one({"_id": "q0003"}))["experience"] == "5_8"
    assert "display_title" not in await db[JOBS].find_one({"_id": "q0004"})
    after = [d async for d in db[JOBS].find({}).sort("_id", 1)]

    again = await quality.run(db, "apply")  # a second apply: nothing left to change
    assert again["changed"] == 0 and again["scanned"] == 8
    assert [d async for d in db[JOBS].find({}).sort("_id", 1)] == after


async def test_apply_carries_on_where_it_stopped(db):
    await _seed(db, n_plain=6)
    st = await quality.step(db, "apply", batch=2, budget_s=0)  # out of time at once: one batch, place kept
    assert not st["done"] and st["scanned"] == 2 and st["last_id"] == "q0002"
    st = await quality.step(db, "apply", batch=2)
    assert st["done"] and st["scanned"] == 9  # 2 + the 7 after them, none read twice
    saved = await db[SETTINGS].find_one({"_id": "jobs_quality_apply"})
    assert saved["done"] and saved["changed"] == 2


async def test_admin_data_quality(admin_client, client, db):
    await _seed(db)
    owner = await admin_client("owner")
    assert (await client.post("/api/admin/jobs-quality/dry-run", json={})).status_code in (401, 403)
    assert (await owner.get("/api/admin/jobs-quality")).json() == {"dry": None, "apply": None}
    r = (await owner.post("/api/admin/jobs-quality/dry-run", json={"restart": True})).json()
    assert r["done"] and r["mode"] == "dry" and r["changed"] == 2 and r["counts"]["titles"] == 2
    assert (await db[JOBS].find_one({"_id": "q0001"}))["work_type"] == "remote"  # the dry run wrote nothing
    no = await owner.post("/api/admin/jobs-quality/apply", json={})
    assert no.status_code == 400 and no.json()["error"]["code"] == "confirm"
    r = (await owner.post("/api/admin/jobs-quality/apply", json={"confirm": "apply"})).json()
    assert r["done"] and r["changed"] == 2
    assert (await db[JOBS].find_one({"_id": "q0001"}))["work_type"] == "onsite"
    got = (await owner.get("/api/admin/jobs-quality")).json()
    assert got["dry"]["changed"] == 2 and got["apply"]["done"]
    assert await db["audit_log"].count_documents({"action": "job.quality_apply"}) == 1


async def test_public_job_keeps_title_and_adds_display_title(client, db):
    await _seed(db)
    r = (await client.get("/api/jobs", params={"q": "7446"})).json()  # search finds the job code in the title
    [j] = r["items"]
    assert j["title"] == "Specialist Senior Specialist Kyc Legal Compliance 7446"
    assert j["displayTitle"] == j["display_title"] == "Senior Specialist KYC Legal Compliance"


# --- 29 Nov: the biggest experience changes, safe-only apply, admin levels kept ---------------------------------------

BANK = "Relationship Manager role in our retail branch. Candidates need 1-3 years of experience in sales. Apply now."


async def _seed_jumps(db):
    await db[JOBS].insert_many([
        # the collector's title guess (Manager -> 8-12 years); the summary asks 1-3
        _job(21, title="Relationship Manager", company={"name": "Bajaj Finance"}, experience="8_12",
             description=BANK, collector={"location": "Pune", "exp_from": "title"}),
        # a smaller jump: Senior (5-8) -> 3-5
        _job(22, title="Senior Analyst", company={"name": "EXL"}, experience="5_8",
             description="We need 3-5 years of experience in analytics.",
             collector={"location": "Pune", "exp_from": "title"}),
        # an admin set this level (marked): never changed
        _job(23, title="Branch Manager", company={"name": "IDFC First Bank"}, experience="8_12", description=BANK,
             collector={"location": "Pune", "exp_from": "admin"}),
        # an admin set this level before edits were marked: found in the audit log, never changed
        _job(24, title="Sales Manager", company={"name": "IDFC First Bank"}, experience="8_12", description=BANK,
             collector={"location": "Pune", "exp_from": "title"}),
        # a title that needs cleaning and a level the title guessed
        _job(25, title="Data Engineer Bengaluru", company={"name": "GSK"}, experience="8_12",
             description="Lead Data Engineer. Minimum 15 years of experience required.",
             collector={"location": "Pune", "exp_from": "title"}),
    ])  # fmt: skip
    await db["audit_log"].insert_one(
        {
            "_id": 9001,
            "actor_id": "a1",
            "action": "job.edit",
            "target": "q0024",
            "data": {"changed": ["experience", "updated_at"]},
            "ip": "",
            "at": now(),
        }
    )


async def test_biggest_experience_changes_with_where_the_old_level_came_from(db):
    await _seed_jumps(db)
    st = await quality.run(db, "dry")
    big = st["biggest"]
    assert [r["company"] for r in big] == ["Bajaj Finance", "GSK", "EXL"]  # largest first (ties by id); no admin
    bajaj, gsk, exl = big
    assert (gsk["before"], gsk["after"], gsk["jump"]) == ("8_12", "15_plus", 7)
    assert (bajaj["before"], bajaj["after"], bajaj["jump"]) == ("8_12", "1_3", 7)
    assert bajaj["from"] == "collector guess (from the title)"
    assert bajaj["sentence"] == "Candidates need 1-3 years of experience in sales."
    assert bajaj["title"] == "Relationship Manager" and bajaj["applyUrl"].startswith("https://careers.acme")
    assert bajaj["slug"] == "job-21" and exl["jump"] == 2
    assert quality.out(st)["biggest"] == big
    assert "biggest experience changes (3)" in quality.report_text(st)


async def test_admin_set_levels_are_never_changed(db):
    await _seed_jumps(db)
    await quality.run(db, "apply")
    assert (await db[JOBS].find_one({"_id": "q0023"}))["experience"] == "8_12"
    assert (await db[JOBS].find_one({"_id": "q0024"}))["experience"] == "8_12"
    assert (await db[JOBS].find_one({"_id": "q0021"}))["experience"] == "1_3"


async def test_apply_titles_cities_and_work_types_only(db):
    await _seed_jumps(db)
    st = await quality.run(db, "apply", parts="safe")
    assert st["parts"] == "safe" and st["counts"]["experience"] == 0 and st["counts"]["titles"] == 1
    gsk = await db[JOBS].find_one({"_id": "q0025"})
    assert gsk["display_title"] == "Data Engineer" and gsk["experience"] == "8_12"  # experience left for later
    assert gsk["collector"]["exp_from"] == "title"
    assert (await db[JOBS].find_one({"_id": "q0021"}))["experience"] == "8_12"
    later = await quality.run(db, "apply")  # experience later: a full apply starts from the top
    assert later["parts"] == "all" and later["counts"]["experience"] == 3 and later["counts"]["titles"] == 0
    assert (await db[JOBS].find_one({"_id": "q0025"}))["experience"] == "15_plus"


async def test_admin_dry_run_list_and_safe_apply(admin_client, db):
    await _seed_jumps(db)
    owner = await admin_client("owner")
    r = (await owner.post("/api/admin/jobs-quality/dry-run", json={"restart": True})).json()
    assert len(r["biggest"]) == 3 and r["parts"] == "all"
    r = (await owner.post("/api/admin/jobs-quality/apply", json={"confirm": "apply", "parts": "safe"})).json()
    assert r["done"] and r["parts"] == "safe" and r["counts"]["experience"] == 0
    assert (await db[JOBS].find_one({"_id": "q0021"}))["experience"] == "8_12"
    a = await db["audit_log"].find_one({"action": "job.quality_apply"})
    assert a["data"]["parts"] == "safe"
    bad = await owner.post("/api/admin/jobs-quality/apply", json={"confirm": "apply", "parts": "experience"})
    assert bad.status_code in (400, 422)


async def test_an_admin_edit_of_the_level_marks_it_admin(admin_client, db):
    from tests.test_jobs_admin import JOB

    owner = await admin_client("owner")
    job = (await owner.post("/api/admin/jobs", json={**JOB, "experience": "8_12"})).json()
    await db[JOBS].update_one({"_id": job["id"]}, {"$set": {"source": "collector", "collector.exp_from": "title"}})
    r = await owner.put(f"/api/admin/jobs/{job['id']}", json={**JOB, "experience": "1_3"})
    assert r.status_code == 200, r.text
    assert (await db[JOBS].find_one({"_id": job["id"]}))["collector"]["exp_from"] == "admin"


async def _seed_null_collector(db):
    # 30 Nov (PM, live): Apply stopped partway. A job whose `collector` is null, with a city change
    # ("collector.city_from"), sits in the middle; jobs after it still need changes.
    await db[JOBS].insert_many([
        _job(31, title="Data Analyst Hyderabad", locations=["Kolkata"]),
        _job(32, title="Field Engineer Chennai", locations=["Kolkata"], collector=None),
        _job(33, title="Data Analyst Mumbai", locations=["Kolkata"]),
        _job(34, title="Specialist Senior Specialist Kyc Legal Compliance 7446"),
    ])  # fmt: skip


async def test_apply_writes_a_job_whose_collector_is_null_and_finishes(db):
    await _seed_null_collector(db)
    st = await quality.run(db, "apply", batch=2)
    assert st["done"] and st["failed"] == 0 and st["changed"] == 4
    odd = await db[JOBS].find_one({"_id": "q0032"})
    assert odd["locations"] == ["Chennai"] and odd["collector"] == {"city_from": "title"}
    assert (await db[JOBS].find_one({"_id": "q0033"}))["locations"] == ["Mumbai"]  # the jobs after it are reached
    dry = await quality.run(db, "dry")
    assert dry["changed"] == 0 and dry["counts"] == {"titles": 0, "cities": 0, "workTypes": 0, "experience": 0}


async def test_a_job_that_cannot_be_written_is_listed_and_the_run_goes_on(db, monkeypatch):
    await _seed_null_collector(db)
    monkeypatch.setattr(quality, "write_sets", lambda j, sets: sets)  # the old write: MongoDB refuses q0032
    st = await quality.run(db, "apply", batch=2)
    assert st["done"] and st["failed"] == 1 and st["failures"][0]["id"] == "q0032"
    assert (await db[JOBS].find_one({"_id": "q0031"}))["locations"] == ["Hyderabad"]  # same batch: still written
    assert (await db[JOBS].find_one({"_id": "q0033"}))["locations"] == ["Mumbai"]  # the next batch is reached
    assert (await db[JOBS].find_one({"_id": "q0032"}))["locations"] == ["Kolkata"]
    assert quality.out(st)["failed"] == 1 and "not written: 1 jobs" in quality.report_text(st)


async def test_an_old_stuck_apply_starts_again(db):
    await _seed_null_collector(db)
    await db[SETTINGS].insert_one({**quality._fresh("apply"), "version": 2, "last_id": "q0031"})  # stuck, v2
    st = await quality.step(db, "apply")
    assert st["done"] and st["scanned"] == 4  # from the top, not from the old place
