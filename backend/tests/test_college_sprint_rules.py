"""Drive prep sprint rules (Plan C, C4; no database): plan length against the drive date, nm7-only content, the
company's own mock test, progress from existing activity, "behind", today's task and the summary numbers."""

import json
from pathlib import Path

import pytest

from app.college import sprint_rules as R

CATALOG = {
    t["id"]: t for t in json.loads((Path(__file__).parents[1] / "app/seek/mock/catalog.json").read_text())["tests"]
}
TODAY = "2026-12-10"


def make(drive, today=TODAY, company="TCS"):
    start, length = R.window(today, drive)
    return R.plan(start, length, R.mock_for(company, CATALOG))


def test_length_follows_the_drive_date():
    # 30 days or more away: 30 days, ending the day before the drive
    for drive in ("2027-01-09", "2027-01-30", "2027-06-01"):
        p = make(drive)
        assert len(p["days"]) == R.MAX_DAYS
        assert p["days"][-1]["date"] == R._shift(drive, -1)
    # a drive 60 days away starts its plan 30 days before it, not today
    assert make("2027-02-08")["days"][0]["date"] == "2027-01-09"
    # sooner: a shorter plan from today, still ending the day before the drive
    p = make("2026-12-25")
    assert len(p["days"]) == 15 and p["days"][0]["date"] == TODAY and p["days"][-1]["date"] == "2026-12-24"
    # the minimum
    assert len(make(R._shift(TODAY, R.MIN_DAYS))["days"]) == R.MIN_DAYS
    for drive, code in ((R._shift(TODAY, R.MIN_DAYS - 1), "too_soon"), (TODAY, "past"), ("2026-12-01", "past"),
                        (R._shift(TODAY, R.MAX_AHEAD + 1), "too_far")):  # fmt: skip
        with pytest.raises(R.PlanError) as e:
            R.window(TODAY, drive)
        assert e.value.code == code


def test_a_started_sprint_keeps_its_first_day_on_edit():
    start, n = R.window("2026-12-15", "2027-01-09", start="2026-12-10")
    assert (start, n) == ("2026-12-10", 30)
    start, n = R.window("2026-12-15", "2026-12-28", start="2026-12-10")  # drive moved sooner
    assert (start, n) == ("2026-12-10", 18)
    # not begun yet: worked out again from today
    assert R.window("2026-12-15", "2027-01-09", start="2026-12-20") == ("2026-12-15", 25)


def test_steps_and_milestones():
    p = make("2027-01-09")
    assert R.step_lengths(30) == [7, 8, 7, 8]
    assert [m["title"] for m in p["milestones"]] == ["Aptitude basics", "Coding and SQL", "Mock test",
                                                     "Interview and resume"]  # fmt: skip
    assert [m["day"] for m in p["milestones"]] == [7, 15, 22, 30]
    assert [d["step"] for d in p["days"]][:8] == ["aptitude"] * 7 + ["coding"]
    assert p["days"][0]["week"] == 1 and p["days"][29]["week"] == 5
    for n in range(R.MIN_DAYS, R.MAX_DAYS + 1):
        sizes = R.step_lengths(n)
        assert sum(sizes) == n and min(sizes) >= 1
        q = R.plan(TODAY, n, R.mock_for("TCS", CATALOG))
        assert len(q["days"]) == n and len(q["milestones"]) == 4
        assert q["milestones"][-1]["day"] == n  # the last step ends on the plan's last day
        assert [d["day"] for d in q["days"]] == list(range(1, n + 1))


def test_nm7_content_only_and_the_company_mock():
    for company in ("TCS", "Infosys", "Wipro", "Accenture", "Cognizant", "Capgemini", "Zoho Corp"):
        for drive in ("2026-12-17", "2026-12-25", "2027-01-09"):
            for d in make(drive, company=company)["days"]:
                assert d["link"] in R.TASK_LINKS and d["link"].startswith("/me/")
                assert "http" not in d["link"] and "www" not in d["title"].lower()
                assert d["kind"] in R.KINDS
    assert R.mock_for("TCS", CATALOG) == {"id": "tcs-nqt", "name": "TCS NQT-style test"}
    assert R.mock_for("cognizant", CATALOG)["id"] == "cognizant-genc"
    assert R.mock_for("Zoho Corp", CATALOG)["id"] == R.GENERAL_MOCK  # no own test: the General campus test
    titles = [d["title"] for d in make("2027-01-09", company="Infosys")["days"] if d["kind"] == "mock"]
    assert titles and all("Infosys-style test" in t for t in titles)
    kinds = {d["kind"] for d in make("2027-01-09")["days"]}
    assert kinds == set(R.KINDS)  # courses, aptitude, mock, coding, SQL, interview and resume all appear
    assert R.clean_company("  tcs ") == "TCS" and R.clean_company("Zoho   Corp") == "Zoho Corp"


def test_progress_and_behind():
    p = make("2027-01-09")["days"]  # 2026-12-10 .. 2027-01-08
    # day 6 (5 days due): nothing done -> 5 overdue, behind
    today = "2026-12-15"
    pr = R.progress(p, {}, today)
    assert pr == {"pct": 0, "done": 0, "total": 30, "due": 5, "overdue": 5, "behind": True, "doneDays": []}
    # the first 5 tasks: course, aptitude, aptitude, course, aptitude
    acts = {"course": {"2026-12-10", "2026-12-13"}, "aptitude": {"2026-12-11", "2026-12-12", "2026-12-14"}}
    pr = R.progress(p, acts, today)
    assert pr["done"] == 5 and pr["overdue"] == 0 and not pr["behind"] and pr["pct"] == round(500 / 30)
    # one missed day is not behind; two are
    one = {"course": {"2026-12-10", "2026-12-13"}, "aptitude": {"2026-12-11", "2026-12-12"}}
    assert R.progress(p, one, today)["overdue"] == 1 and not R.progress(p, one, today)["behind"]
    two = {"course": {"2026-12-10"}, "aptitude": {"2026-12-11", "2026-12-12"}}
    assert R.progress(p, two, today)["behind"]
    # working ahead counts: SQL practice on day 1 completes the first SQL task (in step 2)
    ahead = R.progress(p, {"sql": {"2026-12-10"}}, today)
    first_sql = next(d["day"] for d in p if d["kind"] == "sql")
    assert ahead["doneDays"] == [first_sql]
    # activity before the start or after today doesn't count; one active day completes one task of that kind
    assert R.progress(p, {"aptitude": {"2026-12-01", "2026-12-20"}}, today)["done"] == 0
    # an upcoming sprint: nothing due, never behind
    assert R.progress(p, {}, "2026-12-01")["behind"] is False and R.progress(p, {}, "2026-12-01")["due"] == 0
    # all done
    full = {k: {R._shift("2026-12-10", i) for i in range(30)} for k in R.KINDS}
    assert R.progress(p, full, "2027-01-20")["pct"] == 100


def test_status_next_milestone_today_and_summary():
    p = make("2027-01-09")
    days, ms = p["days"], p["milestones"]
    assert R.status(days, "2026-12-09") == "upcoming"
    assert R.status(days, "2026-12-10") == "running" and R.status(days, "2027-01-08") == "running"
    assert R.status(days, "2027-01-09") == "finished"
    assert R.next_milestone(ms, "2026-12-10")["title"] == "Aptitude basics"
    assert R.next_milestone(ms, "2026-12-17")["title"] == "Coding and SQL"
    assert R.next_milestone(ms, "2027-01-09") is None
    t = R.today_task(days, {"course": {"2026-12-10"}}, "2026-12-10")
    assert t["day"] == 1 and t["kind"] == "course" and t["done"] is True and t["link"] == "/me/courses/aptitude"
    assert R.today_task(days, {}, "2026-12-11")["done"] is False
    assert R.today_task(days, {}, "2027-02-01") is None
    rows = [{"pct": 10, "behind": True}, {"pct": 50, "behind": False}, {"pct": 61, "behind": True}]
    assert R.summary(rows) == {"assigned": 3, "avgProgress": 40, "behind": 2}
    assert R.summary([]) == {"assigned": 0, "avgProgress": None, "behind": 0}
    assert R.rules()["companies"] == list(R.COMPANIES)
