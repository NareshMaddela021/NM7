"""p2d: job cards for signed-in job seekers: the company's type where it is known (Admin → Companies first, then the
short seed list by name, never guessed), and the search's "Exclude" filter (staffing agencies, chosen companies),
kept by saved searches. Signed-out cards are unchanged."""

from app.companies import company_type as CT
from app.core.db import COMPANIES, JOBS
from app.jobs import search as S
from tests.conftest import signup
from tests.jobs_helpers import add_resume
from tests.test_companies_posting import no_ai, verified  # noqa: F401
from tests.test_companies_signup import no_network  # noqa: F401
from tests.test_jobs_public import add


def test_seed_list_by_name_never_guessed():
    assert CT.seed_types("Infosys Ltd.") == ["mnc", "listed"]
    assert CT.seed_types("TEAMLEASE SERVICES PVT. LTD") == ["staffing", "listed"]
    assert CT.seed_types("Tata Consultancy Services Limited") == ["mnc", "listed"]
    assert CT.seed_types("Ernst & Young") == ["mnc"]
    # a name that only looks like one (or a different company with a similar name) gets nothing
    assert CT.seed_types("Acme Staffing Solutions") == [] and CT.seed_types("Infosys BPM") == []
    assert CT.seed_types("") == []
    pats = CT.STAFFING_PATTERNS
    assert any(p.match("TeamLease Services Pvt. Ltd.") for p in pats)
    assert any(p.match("randstad india") for p in pats)
    assert not any(p.match("TeamLeaseX") or p.match("Randstad Labs") or p.match("Infosys") for p in pats)
    assert CT.clean(["listed", "x", "mnc", "mnc"]) == ["mnc", "listed"]


async def board(db):
    await add(db, title="Data Analyst", company={"name": "Infosys Limited"}, applyUrl="https://a.example/1")
    await add(db, title="SQL Analyst", company={"name": "TeamLease Services"}, applyUrl="https://a.example/2")
    await add(db, title="BI Analyst", company={"name": "Acme Analytics"}, applyUrl="https://a.example/3")


def by_title(r):
    assert r.status_code == 200, r.text
    return {j["title"]: j for j in r.json()["items"]}


async def test_company_type_on_cards_signed_in_only(client, db, outbox):
    await board(db)
    cards = by_title(await client.get("/api/jobs"))
    assert all("companyType" not in j for j in cards.values())  # signed out: unchanged
    slug = cards["Data Analyst"]["slug"]
    assert "companyType" not in (await client.get(f"/api/jobs/{slug}")).json()
    await signup(client, outbox)
    await add_resume(client)
    cards = by_title(await client.get("/api/jobs"))
    assert cards["Data Analyst"]["companyType"] == ["mnc", "listed"]
    assert cards["SQL Analyst"]["companyType"] == ["staffing", "listed"]
    assert "companyType" not in cards["BI Analyst"]  # not known: no tag
    assert "match" in cards["BI Analyst"]  # the score is still on every card
    assert (await client.get(f"/api/jobs/{slug}")).json()["companyType"] == ["mnc", "listed"]


async def test_exclude_staffing_and_companies(client, db):
    await board(db)
    assert set(by_title(await client.get("/api/jobs", params={"excludeStaffing": "true"}))) == {
        "Data Analyst", "BI Analyst"}  # fmt: skip
    r = await client.get("/api/jobs", params={"excludeCompany": "infosys limited,ACME ANALYTICS"})
    assert set(by_title(r)) == {"SQL Analyst"}
    # facets agree with the list: an excluded company has no count
    names = {f["value"] for f in r.json()["facets"]["company"]}
    assert names == {"TeamLease Services"}
    # with words too
    assert set(by_title(await client.get("/api/jobs", params={"q": "analyst", "excludeStaffing": "true"}))) == {
        "Data Analyst", "BI Analyst"}  # fmt: skip
    # a saved search keeps them (its URL values)
    p = S.clean_params({"q": "", "excludeStaffing": "true", "excludeCompany": "Acme Analytics"})
    assert p == {"excludeStaffing": "true", "excludeCompany": "Acme Analytics"}


async def test_admin_sets_company_type(client, db, outbox, admin_client, make_client):
    _, cid = await verified(client, outbox, db)
    job = await add(
        db, title="Support Executive", company={"name": "Brightdesk Hiring"}, applyUrl="https://a.example/9"
    )
    await db[JOBS].update_one({"_id": job["_id"]}, {"$set": {"company_id": cid}})
    await board(db)
    owner = await admin_client()
    r = await owner.put(f"/api/admin/companies/{cid}/company-type", json={"types": ["staffing", "staffing"]})
    assert r.status_code == 200, r.text
    assert r.json()["companyType"] == ["staffing"]
    assert (await db[COMPANIES].find_one({"_id": cid}))["company_type"] == ["staffing"]
    assert (await owner.put(f"/api/admin/companies/{cid}/company-type", json={"types": ["guess"]})).status_code == 422
    seeker = make_client()
    await signup(seeker, outbox, "seeker@example.com")
    await add_resume(seeker)
    cards = by_title(await seeker.get("/api/jobs"))
    assert cards["Support Executive"]["companyType"] == ["staffing"]
    left = set(by_title(await seeker.get("/api/jobs", params={"excludeStaffing": "true"})))
    assert left == {"Data Analyst", "BI Analyst"}  # the marked account and the seed list's agency are both left out
    # none ticked: not known again (no tag)
    r = await owner.put(f"/api/admin/companies/{cid}/company-type", json={"types": []})
    assert r.json()["companyType"] == [] and "company_type" not in await db[COMPANIES].find_one({"_id": cid})
    assert "companyType" not in by_title(await seeker.get("/api/jobs"))["Support Executive"]


DEFAULT = "/api/me/job-search-default"


async def test_exclusions_saved_as_my_default(client, db, outbox, make_client):
    """'Save as my default': kept on the person's own record, cleaned, cleared, signed-in job seekers only, a limit
    on saves, and removed with the account."""
    from app.core.db import USERS
    from app.me.erase import erase_account

    assert (await client.get(DEFAULT)).status_code == 401  # signed out
    await signup(client, outbox)
    uid = (await db[USERS].find_one({"email": "sai@example.com"}))["_id"]
    assert (await client.get(DEFAULT)).json() == {"excludeStaffing": False, "excludeCompany": [], "at": None}
    r = await client.put(
        DEFAULT,
        json={"excludeStaffing": True, "excludeCompany": ["  TeamLease ,  Services ", "teamlease services", ""]},
    )
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["excludeStaffing"] is True and d["excludeCompany"] == ["TeamLease Services"] and d["at"]
    assert (await client.get(DEFAULT)).json()["excludeCompany"] == ["TeamLease Services"]
    row = (await db[USERS].find_one({"_id": uid}))["job_search_default"]
    assert row["exclude_staffing"] is True and row["exclude_company"] == ["TeamLease Services"]
    # too many companies, or a name that is not text: refused
    r = await client.put(DEFAULT, json={"excludeCompany": [f"Co {i}" for i in range(11)]})
    assert r.status_code == 422
    r = await client.put(DEFAULT, json={"excludeCompany": [{"$gt": ""}]})
    assert r.status_code == 422
    # a long name is cut to 60 characters
    d = (await client.put(DEFAULT, json={"excludeCompany": ["A" * 200]})).json()
    assert d["excludeCompany"] == ["A" * 60] and d["excludeStaffing"] is False
    # nothing excluded = no default; DELETE clears
    assert (await client.put(DEFAULT, json={"excludeStaffing": False, "excludeCompany": []})).json()["at"] is None
    assert "job_search_default" not in await db[USERS].find_one({"_id": uid})
    await client.put(DEFAULT, json={"excludeStaffing": True})
    assert (await client.delete(DEFAULT)).json() == {"excludeStaffing": False, "excludeCompany": [], "at": None}
    assert "job_search_default" not in await db[USERS].find_one({"_id": uid})
    # saving over and over is limited
    codes = [(await client.put(DEFAULT, json={"excludeStaffing": True})).status_code for _ in range(30)]
    assert 429 in codes
    # another person never sees it
    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    assert (await other.get(DEFAULT)).json()["excludeStaffing"] is False
    # deleting the account removes it
    await db[USERS].update_one({"_id": uid}, {"$set": {"job_search_default": {"exclude_staffing": True}}})
    await erase_account(db, uid)
    assert "job_search_default" not in await db[USERS].find_one({"_id": uid})
