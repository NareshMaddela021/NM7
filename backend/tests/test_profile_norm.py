"""Job Profile copy clean-up on the backend (app/core/profile_norm.py), as used by the profile import (LinkedIn PDF,
Naukri file, GitHub) and the photo reader. Pure functions: no database. All data here is made up.

Case 3 (skill categories) is frontend-only: the backend never sorts skills into categories."""

from app.core.profile_norm import is_placeholder, is_present, norm_entry, norm_phone, split_skills
from app.integrations.profile_import import changes, clean
from app.photos import reader


def _photo(**kw):
    base = {"photos": [{"index": 0, "kind": "resume", "readable": True}], "jobs": [], "skills": [], "unsure": []}
    return reader.normalize({**base, **kw})


def test_1_multi_word_skills_are_never_split_at_a_line_wrap():
    assert split_skills("Python, Machine\nLearning, Feature\nEngineering;\nAdvanced\nExcel") == [
        "Python",
        "Machine Learning",
        "Feature Engineering",
        "Advanced Excel",
    ]
    assert split_skills("Python\nSQL\nPower BI") == ["Python", "SQL", "Power BI"]  # one per line stays apart
    assert clean({"skills": ["Machine\nLearning, SQL"]})["skills"] == ["Machine Learning", "SQL"]


def test_2_duplicates_and_trailing_full_stops_go_and_a_full_stop_before_a_capital_separates():
    got = split_skills("FastAPI, FastAPI., Advanced Excel, advanced excel, MIS Reporting., PostgreSQL. JSON")
    assert got == ["FastAPI", "Advanced Excel", "MIS Reporting", "PostgreSQL", "JSON"]
    assert split_skills("Node.js, ASP.NET, Vue.js, Tools e.g. Jira") == [
        "Node.js",
        "ASP.NET",
        "Vue.js",
        "Tools e.g. Jira",
    ]
    assert clean({"skills": ["FastAPI", "FastAPI.", "fastapi"]})["skills"] == ["FastAPI"]
    out = _photo(skills=["Wiring, wiring.", "Basic vehicle repair"])
    assert [s["value"] for s in out["skills"]] == ["Wiring", "Basic vehicle repair"]


def test_4_present_words_mean_currently_working_with_no_end_date():
    assert all(is_present(w) for w in ("Present", "current", "Till date", "NOW", "ongoing"))
    assert not is_present("2024-06")
    for word in ("Present", "Current", "Till date", "Now", "Ongoing"):
        it = clean({"exp": [{"company": "Acme", "role": "Analyst", "from": "2026-08", "to": word}]})["exp"][0]
        assert it["current"] is True and it["to"] == ""
    jobs = _photo(jobs=[{"role": "Driver", "company": "Test Transports", "from": "2020", "to": "ongoing", "lines": []}])
    assert jobs["experience"][0]["to"] == "Present"  # the review screen reads this as "currently working"


def test_5_separators_and_spaces_are_trimmed_at_both_ends():
    got = clean(
        {
            "headline": " Data Analyst · ",
            "exp": [{"company": "Acme Corp | ", "role": "Data Analyst · ", "from": "2024-01"}],
            "edu": [{"institution": "Test Institute of Technology ", "degree": "- B.Tech,"}],
        }
    )
    assert got["headline"] == "Data Analyst"
    assert (got["exp"][0]["role"], got["exp"][0]["company"]) == ("Data Analyst", "Acme Corp")
    assert (got["edu"][0]["institution"], got["edu"][0]["degree"]) == ("Test Institute of Technology", "B.Tech")
    assert _photo(name="Test User  ")["personal"]["name"]["value"] == "Test User"


def test_6_indian_mobiles_keep_plus_91_other_numbers_stay_and_email_case_is_kept():
    assert norm_phone("98765 43210") == "+91 98765 43210"
    assert norm_phone("098765 43210") == "+91 98765 43210"
    assert norm_phone("919876543210") == "+91 98765 43210"
    assert norm_phone("+44 20 7946 0000") == "+44 20 7946 0000"
    assert norm_phone("98XXX XXXXX") == ""
    assert _photo(email="Test.User@mail.test ")["personal"]["email"]["value"] == "Test.User@mail.test"
    assert _photo(email="test.user@mail.test")["personal"]["email"]["value"] == "test.user@mail.test"


def test_7_template_placeholders_are_skipped():
    for v in ("[Company Name]", "Your Name", "Lorem ipsum dolor", "name@example.com", "98XXX XXXXX", "+91 XXXXX XXXXX"):
        assert is_placeholder(v), v
    assert not any(is_placeholder(v) for v in ("Test User", "Node.js", "Max Planck Institute"))
    got = clean(
        {
            "proj": [{"title": "Financial statement analysis of [Company Name]"}, {"title": "Sales Dashboard"}],
            "skills": ["Python", "[Skill 2]"],
        }
    )
    assert [p["title"] for p in got["proj"]] == ["Sales Dashboard"]
    assert got["skills"] == ["Python"]
    assert norm_entry("proj", {"title": "[Project title]"}) is None
    out = _photo(name="Your Name", jobs=[{"role": "[Job Title]", "company": "Acme", "from": "", "to": "", "lines": []}])
    assert out["personal"]["name"]["value"] == "" and out["experience"] == []


def test_8_only_what_is_missing_is_added_comparing_cleaned_values():
    data = {
        "skillGroups": [{"id": "core", "label": "Core", "value": "FastAPI, Advanced Excel"}],
        "exp": [{"company": "Acme Corp", "role": "Data Analyst"}],
        "edu": [{"institution": "Test University", "degree": "B.Tech"}],
        "proj": [{"title": "Sales Dashboard"}],
        "certs": [{"name": "SQL Basics"}],
    }
    got = clean(
        {
            "skills": ["fastapi.", "Advanced  Excel"],
            "exp": [{"company": "ACME Corp.", "role": "Data Analyst · "}],
            "edu": [{"institution": "Test University ", "degree": "B. Tech"}],
            "proj": [{"title": "Sales dashboard."}],
            "certs": [{"name": "SQL basics"}],
        }
    )
    assert changes(data, got) == []


def test_dedupe_returns_cleaned_text():
    from app.core.profile_norm import dedupe

    assert dedupe(["Python", "python.", "SQL ", " SQL"]) == ["Python", "SQL"]


def test_made_up_phone_left_empty():
    for p in ["77777 77777", "+91 99999 99999", "0000000000", "12345 67890", "+91 0123456789"]:
        assert norm_phone(p) == ""
    assert norm_phone("98765 43210") == "+91 98765 43210"
