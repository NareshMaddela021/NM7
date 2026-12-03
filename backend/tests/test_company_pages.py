# ruff: noqa: E501, F401, F811
"""Company logos + About the company, step 4 (what pages get): a careers-page job's card carries its company's kept
logo (from a small map, no extra reads per card), the job page carries "About the company", and /companies/<slug>
serves a careers-page company (no Nm7 account) in the same shape as an account's page."""

from app.core.db import JOB_COMPANIES
from app.jobs import companies as co
from tests.test_jobs_collector import JOB, ai, key, post


async def test_cards_job_page_and_company_page(client, db, key, ai):
    co.forget_logos()
    r = await post(
        client,
        key,
        [JOB, {**JOB, "title": "Plant Engineer", "apply_url": "https://careers.acme-industries.com/jobs/PE-1"}],
    )
    assert r["created"] == 2
    await co.sync(db)
    # no logo yet: the letter tile (company.logo ""), and About has only what is known
    board = (await client.get("/api/jobs")).json()["items"]
    assert {j["company"]["logo"] for j in board} == {""} and {j["companyKey"] for j in board} == {"acme-industries"}
    slug = board[0]["slug"]
    page = (await client.get(f"/api/jobs/{slug}")).json()
    assert page["aboutCompany"] == {"slug": "acme-industries", "name": "Acme Industries", "logo": "", "website": "https://acme-industries.com",
                                    "about": "", "facts": {}, "jobs": 2}  # fmt: skip
    # a logo and About text arrive (steps 2 and 3)
    await db[JOB_COMPANIES].update_one(
        {"_id": "acme-industries"},
        {"$set": {"logo": {"v": 7, "from": "site"}, "about": "Acme makes pipes.", "facts": {"hq": "Pune"}}},
    )
    co.forget_logos()
    board = (await client.get("/api/jobs")).json()["items"]
    assert {j["company"]["logo"] for j in board} == {"/co-logo/acme-industries.webp?v=7"}
    from app.jobs.public import SIDE

    SIDE.clear()
    page = (await client.get(f"/api/jobs/{slug}")).json()
    assert page["company"]["logo"] == "/co-logo/acme-industries.webp?v=7"
    assert page["aboutCompany"]["about"] == "Acme makes pipes." and page["aboutCompany"]["facts"] == {"hq": "Pune"}
    # the company page: /companies/<slug> (no Nm7 account by that name)
    c = await client.get("/api/companies/acme-industries")
    assert c.status_code == 200
    body = c.json()
    assert body["trust"] == "careers" and body["fromCareersPage"] and body["name"] == "Acme Industries"
    assert (
        body["logo"] == "/co-logo/acme-industries.webp?v=7"
        and body["about"] == "Acme makes pipes."
        and body["jobsTotal"] == 2
    )
    assert len(body["jobs"]) == 2 and body["score"] is None
    assert (await client.get("/api/companies/nobody-at-all")).status_code == 404
    # About removed by Admin: gone from the job page and the company page, the logo stays
    await db[JOB_COMPANIES].update_one({"_id": "acme-industries"}, {"$set": {"about_off": True}})
    SIDE.clear()
    page = (await client.get(f"/api/jobs/{slug}")).json()
    assert page["aboutCompany"]["about"] == "" and page["aboutCompany"]["facts"] == {} and page["aboutCompany"]["logo"]
    assert (await client.get("/api/companies/acme-industries")).json()["about"] == ""
