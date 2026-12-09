"""Student practice for coordinators with no database (runs with `pytest --noconftest`): the overview numbers
(placement-ready at a 60%+ mock average, quiet at 14+ days or never), a student's row (points, this week, streak,
last active, strongest and weakest topic), the batch's weakest topics, the mock averages per company test, the
combined grid's shades, the table's filters / sorting / paging, the CSV (formula guard and practice fields only) and
the consent filter. Fake people and data only."""

import csv
import io

from app.college import practice_rules as R

TODAY = "2026-12-08"  # a Tuesday; the week started Monday 7 Dec


def member(i, name=None, branch="CSE", roll=None):
    return {"id": f"m{i}", "name": name or f"Student {i}", "roll": roll or f"21A0{i}", "branch": branch,
            "group": "B.Tech 2026"}  # fmt: skip


def row(i, days=None, mocks=None, topics=None, total=None, **kw):
    return R.student_row(member(i, **kw), days or {}, mocks or {}, topics or {}, TODAY, total)


# ---------- overview ----------


def test_placement_ready_at_60_percent_and_up():
    assert R.is_ready(60) and R.is_ready(60.0) and R.is_ready(88.5)
    assert not R.is_ready(59.9) and not R.is_ready(None) and not R.is_ready(0)


def test_quiet_at_14_days_and_never_practised():
    assert not R.is_quiet("2026-11-25", TODAY)  # 13 days ago
    assert R.is_quiet("2026-11-24", TODAY)  # 14 days ago
    assert R.is_quiet("2026-01-01", TODAY)
    assert R.is_quiet(None, TODAY)  # joined, never practised
    assert not R.is_quiet(TODAY, TODAY)


def test_active_this_week_is_monday_to_today():
    assert R.is_active("2026-12-07", TODAY) and R.is_active(TODAY, TODAY)
    assert not R.is_active("2026-12-06", TODAY)  # last Sunday
    assert not R.is_active(None, TODAY)


def test_overview_numbers():
    rows = [
        row(1, {TODAY: {"points": 30, "count": 2}}, {"tcs": 72.0}, total=500),
        row(2, {"2026-11-24": {"points": 10, "count": 1}}, {"tcs": 60.0, "infosys": 60.0}, total=10),
        row(3, {"2026-11-30": {"points": 5, "count": 1}}, {"tcs": 59.0}, total=5),
        row(4),  # never practised
    ]
    o = R.overview(rows)
    assert o == {"joined": 4, "activeWeek": 1, "totalPoints": 515, "placementReady": 2, "quiet": 2, "withMock": 3}


# ---------- one student ----------


def test_student_row_points_streak_and_last_active():
    days = {
        TODAY: {"points": 20, "count": 1},
        "2026-12-07": {"points": 15, "count": 2},
        "2026-12-06": {"points": 40, "count": 3},
        "2026-12-03": {"points": 10, "count": 1},
        "2026-12-02": {"points": 0, "count": 0},  # no activity: doesn't count
    }
    r = row(1, days, total=900)
    assert r["points"] == 900  # all-time total from the ledger's days, not only the recent ones
    assert r["weekPoints"] == 35  # Monday 7 Dec and today
    assert r["streak"] == 3 and r["lastActive"] == TODAY
    assert r["active"] and not r["quiet"]
    # with no total given, the points are the days' points
    assert row(2, days)["points"] == 85


def test_mock_average_is_the_mean_of_latest_scores_per_test():
    assert R.mock_average({"tcs": 50, "infosys": 71}) == 60.5
    assert R.mock_average({}) is None
    assert R.mock_average({"tcs": True}) is None  # never a boolean
    r = row(1, mocks={"tcs": 64, "wipro": 58})
    assert r["mockAvg"] == 61.0 and r["mockTests"] == 2 and r["ready"]


def test_strongest_and_weakest_topic_need_three_answers():
    topics = {
        "aptitude:percentages": {"right": 9, "answered": 10},
        "coding:arrays": {"right": 1, "answered": 4},
        "basics:for-loops": {"right": 3, "answered": 4},
        "sql:joins": {"right": 0, "answered": 2},  # too few answers: ignored
    }
    strong, weak = R.topic_ends(topics)
    assert strong == {"key": "aptitude:percentages", "label": "Aptitude: Percentages", "pct": 90}
    assert weak == {"key": "coding:arrays", "label": "Coding: Arrays", "pct": 25}
    # one counted topic: strongest only
    assert R.topic_ends({"basics:hello-output": {"right": 3, "answered": 3}}) == (
        {"key": "basics:hello-output", "label": "Basics: Hello world and output", "pct": 100},
        None,
    )
    assert R.topic_ends({}) == (None, None)


def test_topic_labels():
    assert R.topic_label("aptitude", "profit-loss") == "Aptitude: Profit and loss"
    assert R.topic_label("sql", "ctes") == "SQL: CTEs"
    assert R.topic_label("basics", "while-loops") == "Basics: While loops"
    assert R.topic_label("coding", "two-pointers") == "Coding: Two pointers"


# ---------- the batch ----------


def test_weakest_topics_across_the_batch():
    per = {
        "u1": {"aptitude:time-work": {"right": 1, "answered": 5}, "sql:joins": {"right": 5, "answered": 5}},
        "u2": {"aptitude:time-work": {"right": 2, "answered": 5}, "sql:joins": {"right": 3, "answered": 5}},
        "u3": {"aptitude:time-work": {"right": 0, "answered": 2}, "sql:joins": {"right": 4, "answered": 4},
               "coding:graphs-bfs-dfs": {"right": 0, "answered": 30}},  # one student only: not a batch topic
        "u4": {"basics:lists": {"right": 1, "answered": 3}},
        "u5": {"basics:lists": {"right": 1, "answered": 3}},
        "u6": {"basics:lists": {"right": 1, "answered": 3}},  # 3 students but 9 answers: too few
    }  # fmt: skip
    weak = R.weakest_topics(per)
    assert [w["key"] for w in weak] == ["aptitude:time-work", "sql:joins"]
    tw = weak[0]
    assert (tw["pct"], tw["students"], tw["answered"], tw["right"]) == (25, 3, 12, 3)
    assert tw["label"] == "Aptitude: Time and work"
    assert len(R.weakest_topics({f"u{i}": {f"aptitude:t{k}": {"right": 0, "answered": 9} for k in range(8)}
                                 for i in range(3)})) == R.WEAK_MAX  # fmt: skip


def test_mock_averages_per_company_test():
    latest = {"u1": {"tcs": 80, "infosys": 40}, "u2": {"tcs": 60}, "u3": {"tcs": 40.5}}
    out = R.mock_averages(latest, {"tcs": "TCS NQT", "infosys": "Infosys"})
    assert out[0] == {"testId": "tcs", "name": "TCS NQT", "students": 3, "average": 60.2, "ready": 2}
    assert out[1] == {"testId": "infosys", "name": "Infosys", "students": 1, "average": 40.0, "ready": 0}
    assert R.mock_averages({}, {}) == []


def test_combined_grid_shade_is_the_share_of_students_active():
    assert R.grid_level(0, 40) == 0
    assert R.grid_level(1, 40) == 1  # 2.5%
    assert R.grid_level(4, 40) == 2  # 10%
    assert R.grid_level(10, 40) == 3  # 25%
    assert R.grid_level(20, 40) == 4  # 50%
    assert R.grid_level(3, 0) == 0
    days = {TODAY: {"points": 300, "count": 40, "students": 20, "n": {"mcq": 40}, "p": {"mcq": 80}}}
    g = R.college_grid(days, 40, TODAY)
    assert len(g["weeks"]) == 53 and g["end"] == TODAY
    cell = next(c for w in g["weeks"] for c in w if c and c["date"] == TODAY)
    assert (cell["level"], cell["students"], cell["count"], cell["points"]) == (4, 20, 40, 300)
    empty = next(c for w in g["weeks"] for c in w if c and c["date"] == "2026-12-01")
    assert empty["level"] == 0 and empty["students"] == 0


# ---------- the table ----------


def table():
    return [
        row(1, {TODAY: {"points": 30, "count": 2}}, {"tcs": 72}, total=300, name="Asha Rao", branch="CSE"),
        row(2, {"2026-11-01": {"points": 10, "count": 1}}, {"tcs": 40}, total=800, name="Ravi Kumar", branch="ECE"),
        row(3, name="Divya S", branch="CSE", roll="21B07"),
    ]


def test_filters_sorting_and_paging():
    rows = table()
    assert [r["name"] for r in R.filter_rows(rows, q="ravi")] == ["Ravi Kumar"]
    assert [r["name"] for r in R.filter_rows(rows, q="21b07")] == ["Divya S"]
    assert [r["name"] for r in R.filter_rows(rows, branch="CSE")] == ["Asha Rao", "Divya S"]
    assert [r["name"] for r in R.filter_rows(rows, status="ready")] == ["Asha Rao"]
    assert [r["name"] for r in R.filter_rows(rows, status="quiet")] == ["Ravi Kumar", "Divya S"]
    assert [r["name"] for r in R.filter_rows(rows, status="active")] == ["Asha Rao"]
    assert [r["name"] for r in R.sort_rows(rows, "points")] == ["Ravi Kumar", "Asha Rao", "Divya S"]
    assert [r["name"] for r in R.sort_rows(rows, "mockAvg")] == ["Asha Rao", "Ravi Kumar", "Divya S"]  # none last
    assert [r["name"] for r in R.sort_rows(rows, "lastActive")] == ["Asha Rao", "Ravi Kumar", "Divya S"]
    assert [r["name"] for r in R.sort_rows(rows, "name")] == ["Asha Rao", "Divya S", "Ravi Kumar"]
    assert [r["name"] for r in R.page_of(R.sort_rows(rows, "name"), 2, 2)] == ["Ravi Kumar"]
    assert len(R.page_of(rows * 100, 1, 1000)) == R.PAGE_MAX


# ---------- CSV ----------


def test_csv_has_practice_fields_only():
    head = R.csv_head()
    assert head == ["Name", "Roll number", "Branch", "Group", "Points", "Points this week",
                    "Activity streak (days)", "Last active (IST)", "Mock average %", "Mock tests taken",
                    "Strongest topic", "Weakest topic"]  # fmt: skip
    banned = ("email", "phone", "resume", "application", "applied", "cv", "address", "code", "answer")
    for key, label in R.CSV_FIELDS:
        assert not any(b in key.lower() or b in label.lower() for b in banned), key
    # the row's public shape has no contact or resume field either
    pub = R.public_row(table()[0])
    assert not any(b in k.lower() for k in pub for b in ("email", "phone", "resume", "application"))


def test_csv_guards_against_formulas():
    r = row(1, total=5, name='=HYPERLINK("http://x")', branch="+CSE", roll="-21A01")
    r["group"] = "@batch"
    text = R.csv_text([r])
    got = list(csv.reader(io.StringIO(text)))
    assert got[0] == R.csv_head()
    line = got[1]
    assert line[0] == '\'=HYPERLINK("http://x")'
    assert line[1] == "'-21A01" and line[2] == "'+CSE" and line[3] == "'@batch"
    assert line[4] == "5" and line[8] == "" and line[10] == ""  # numbers as they are; no mock, no topic: empty
    good = R.csv_cells(row(2, mocks={"tcs": 70}, topics={"sql:joins": {"right": 3, "answered": 4}}))
    assert good[8] == 70.0 and good[10] == "SQL: Joins (75%)"


# ---------- consent ----------


def test_consent_filter():
    ms = [
        {"_id": "a", "user_id": "u1", "left_at": None, "consent": {"given": True}},
        {"_id": "b", "user_id": "u2", "left_at": None, "consent": {"given": False}},
        {"_id": "c", "user_id": "u3", "left_at": "2026-11-01", "consent": {"given": True}},
        {"_id": "d", "user_id": "u4", "left_at": None},
        {"_id": "e", "user_id": "u5", "left_at": None, "consent": {"given": True}, "approval": "rejected"},
        {"_id": "f", "user_id": "u1", "left_at": None, "consent": {"given": True}},  # second group: one row
        {"_id": "g", "user_id": "u6", "left_at": None, "consent": {"given": True}, "approval": "pending"},
    ]
    assert [m["_id"] for m in R.consented(ms)] == ["a", "g"]
