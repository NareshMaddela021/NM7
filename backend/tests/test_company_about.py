# ruff: noqa: E501
"""About the company (app/jobs/company_about.py): written by AI from the company's own site (About page, else home
page; robots.txt respected) and Wikipedia only for facts; the answer is checked (no copied runs, length, no contact
details; facts only when a source states them, the size band from the source's own number); Admin edits (never
replaced by the AI) and removals (stay off); the public company endpoint shows it."""

import httpx
import pytest

from app.core import claude
from app.core.config import get_settings
from app.core.db import JOB_COMPANIES
from app.jobs import company_about as ca
from app.jobs import company_logos as cl

SRC = (
    "Acme Industries makes steel pipes and fittings for water and gas networks. Founded in 1962 and headquartered in "
    "Pune, Maharashtra, the company employs over 4,000 people across six plants in India."
)
GOOD = {"about": "Acme Industries produces pipes and fittings used in water and gas supply systems. It runs several factories in India and is based in Pune.",
        "industry": "Manufacturing", "size": "10,000+", "hq": "Pune", "founded": 1962}  # fmt: skip


def site(req: httpx.Request) -> httpx.Response:
    host, path = req.url.host, req.url.path
    if host == "acme.com":
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /about-us\n")
        if path == "/company":
            return httpx.Response(
                200,
                text=f"<html><nav>Home Jobs</nav><main><p>{SRC}</p></main></html>",
                headers={"content-type": "text/html"},
            )
    if host == "en.wikipedia.org":
        if path == "/w/api.php":
            return httpx.Response(200, json={"query": {"search": [{"title": "Acme Industries"}]}})
        if path.startswith("/api/rest_v1/page/summary/"):
            return httpx.Response(200, json={"extract": "Acme Industries is an Indian manufacturing company."})
    return httpx.Response(404)


@pytest.fixture
def ai(monkeypatch):
    monkeypatch.setattr(cl, "TRANSPORT", httpx.MockTransport(site))
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test")
    calls = []
    answer = {"v": GOOD}

    async def fake(feature, content, schema, check, **kw):
        calls.append((feature, content[0]["text"]))
        return check(answer["v"])

    monkeypatch.setattr(claude, "ask_models", fake)
    return calls, answer


async def company(db, key="acme", website="https://acme.com", frm="apply", jobs=5, **extra):
    await db[JOB_COMPANIES].insert_one({"_id": key, "name": "Acme Industries", "merged_into": None, "jobs": jobs,
                                        "website": website, "website_from": frm, **extra})  # fmt: skip


def test_checks():
    chk = ca.check(SRC, "Acme Industries")
    got = chk(GOOD)
    assert got["facts"] == {
        "industry": "Manufacturing",
        "founded": 1962,
        "hq": "Pune",
        "size": "1,001-5,000",
    }  # band from "4,000"
    made_up = chk({**GOOD, "hq": "Mumbai", "founded": 1970})
    assert "hq" not in made_up["facts"] and "founded" not in made_up["facts"]
    for bad, why in (({**GOOD, "about": "Acme Industries makes steel pipes and fittings for water and gas networks in India now."}, "copied"),
                     ({**GOOD, "about": "Too short."}, "length"),
                     ({**GOOD, "about": "Write to hr@acme.com to hear about Acme Industries, its pipes, fittings and water systems in India."}, "contact_details")):  # fmt: skip
        with pytest.raises(claude.Unusable) as e:
            chk(bad)
        assert e.value.reason == why
    assert ca.size_band("3.5 lakh employees") == "10,000+" and ca.size_band("Founded in 1962") == ""
    assert "Home Jobs" not in ca.page_text("<nav>Home Jobs</nav><p>Real text</p><script>x</script>")


async def test_write_from_own_site_and_wikipedia(db, ai):
    calls, _ = ai
    await company(db)
    r = await ca.write_one(db, "acme")
    assert r["ok"] and r["facts"]["size"] == "1,001-5,000"
    c = await db[JOB_COMPANIES].find_one({"_id": "acme"})
    assert c["about"] == GOOD["about"] and c["about_from"] == "ai"
    assert c["about_sources"] == ["https://acme.com/company", "https://en.wikipedia.org/wiki/Acme_Industries"]
    feature, text = calls[0]
    assert feature == "company_about" and "SOURCE 1, the company's own website (https://acme.com/company)" in text
    assert "Home Jobs" not in text  # menus are not sources
    assert "Indian manufacturing company" in text  # Wikipedia, for facts


async def test_what_is_never_written(db, ai, monkeypatch):
    calls, answer = ai
    await company(db, "unchecked", website="", frm="", website_suggested="https://dhl.com")
    await company(db, "mine", about="Our own words.", about_from="admin")
    assert (await ca.write_one(db, "unchecked"))["error"] == "no checked website"
    assert (await ca.write_one(db, "mine"))["error"] == "written by Admin"
    await company(db, "acme")
    answer["v"] = {
        **GOOD,
        "about": "Acme Industries makes steel pipes and fittings for water and gas networks in India now.",
    }
    r = await ca.write_one(db, "acme")
    assert r == {"ok": False, "error": "the AI's text was not usable (copied)"}
    c = await db[JOB_COMPANIES].find_one({"_id": "acme"})
    assert not c.get("about") and c["about_try"]["error"].startswith("the AI's text was not usable")
    assert await ca.write_missing(db) == {"written": 0, "failed": 0}  # tried today: not again for 30 days
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "")
    await db[JOB_COMPANIES].update_one({"_id": "acme"}, {"$unset": {"about_try": ""}})
    assert (await ca.write_one(db, "acme"))["error"] == "the AI is not set up"


async def test_admin_edit_write_remove_and_public(db, client, admin_client, ai):
    await company(db)
    assert (await client.post("/api/admin/job-companies/acme/about/write")).status_code in (401, 403)
    a = await admin_client("owner")
    w = await a.post("/api/admin/job-companies/acme/about/write")
    assert w.status_code == 200 and w.json()["about"] == GOOD["about"]
    row = (await a.get("/api/admin/job-companies")).json()["items"][0]
    assert row["about"] == GOOD["about"] and row["aboutFrom"] == "ai" and row["facts"]["hq"] == "Pune"
    # Admin's edit wins, and the AI never replaces it
    e = await a.put(
        "/api/admin/job-companies/acme",
        json={"about": "Acme makes pipes.  ", "hq": "Pune, Maharashtra", "founded": None, "size": "51-200"},
    )
    assert e.status_code == 200 and e.json()["about"] == "Acme makes pipes." and e.json()["aboutFrom"] == "admin"
    assert e.json()["facts"] == {"industry": "Manufacturing", "hq": "Pune, Maharashtra", "size": "51-200"}
    assert (await a.put("/api/admin/job-companies/acme", json={"size": "huge"})).status_code == 400
    assert (await a.post("/api/admin/job-companies/acme/about/write")).status_code == 422
    # the public company endpoint shows it
    await db[JOB_COMPANIES].update_one({"_id": "acme"}, {"$set": {"name": "Acme Industries"}})
    p = (await client.get("/api/job-companies/acme")).json()
    assert p["about"] == "Acme makes pipes." and p["facts"]["size"] == "51-200"
    # removed: gone, and never written again on its own
    assert (await a.delete("/api/admin/job-companies/acme/about")).status_code == 200
    p = (await client.get("/api/job-companies/acme")).json()
    assert p["about"] == "" and p["facts"] == {}
    assert await ca.write_missing(db) == {"written": 0, "failed": 0}
    b = await a.post("/api/admin/job-companies/about/write")
    assert b.status_code == 200 and b.json() == {"written": 0, "failed": 0}


EY_TEXT = (
    "EY is a professional services firm offering audit, tax, consulting and advisory services to businesses worldwide. "
    "It helps organisations manage risk and improve performance. "
    "The sources provided do not describe its activities in India specifically."
)


def test_never_talks_about_its_sources():
    assert ca.drop_self_talk(EY_TEXT) == (
        "EY is a professional services firm offering audit, tax, consulting and advisory services to businesses "
        "worldwide. It helps organisations manage risk and improve performance."
    )
    for bad in ("No information is given about its offices.", "Wikipedia does not say when it was founded.",
                "Its size is not known.", "The website does not mention India.", "As an AI, I cannot confirm this."):  # fmt: skip
        assert ca.drop_self_talk(f"Acme makes steel pipes for water networks. {bad}") == (
            "Acme makes steel pipes for water networks."
        )
    assert ca.drop_self_talk("Acme builds open-source tools for banks.") == "Acme builds open-source tools for banks."
    chk = ca.check(SRC, "Acme Industries")
    got = chk({**GOOD, "about": GOOD["about"] + " The sources provided do not describe its activities in India."})
    assert got["about"] == GOOD["about"]  # dropped before saving
    with pytest.raises(claude.Unusable) as e:  # nothing real left: the fallback model is asked
        chk({**GOOD, "about": "The sources provided do not describe what Acme Industries does in any detail at all."})
    assert e.value.reason == "length"
    assert "Never mention the sources" in ca.prompt("Acme", ("https://acme.com", SRC), ("", ""))[0]["text"]


async def test_saved_texts_are_cleaned_once(db):
    await company(db, "ey", about=EY_TEXT, about_from="ai")
    await company(db, "short", about="Acme makes pipes. The sources provided do not describe its India work.",
                  about_from="ai", about_try={"at": None, "error": ""})  # fmt: skip
    await company(db, "mine", about="The sources provided say little. Our own words.", about_from="admin")
    assert await ca.clean_saved(db) == {"cleaned": 1, "to_rewrite": 1}
    ey = await db[JOB_COMPANIES].find_one({"_id": "ey"})
    assert "sources" not in ey["about"] and ey["about"].endswith("improve performance.")
    short = await db[JOB_COMPANIES].find_one({"_id": "short"})
    assert short["about"] == "" and "about_try" not in short  # written again by the next hourly fill
    assert (await db[JOB_COMPANIES].find_one({"_id": "mine"}))["about"].startswith("The sources")  # Admin's: untouched
    assert await ca.clean_saved(db) == {"cleaned": 0, "to_rewrite": 0}
