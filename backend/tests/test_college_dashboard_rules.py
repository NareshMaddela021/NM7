"""College Dashboard readiness parts (Plan C, C2): the rules with no database (`pytest --noconftest` runs them).
Filters (batch, department), last active and "inactive 7+ days", points this week, the key numbers, the ready bar
(at risk first), the department x skill grid ("Not enough data" cells), the 8-week trend and the small-group flag.
Made-up people and numbers only."""

from app.college import dashboard_rules as D
from app.seek import points_rules as P

TODAY = "2026-12-10"  # a Thursday; Monday is 2026-12-07


def person(uid, branch="CSE", batch=2026, group="g1"):
    return {"id": f"m-{uid}", "user_id": uid, "group_id": group, "group": group, "name": uid, "roll": "",
            "branch": branch, "batch": batch}  # fmt: skip


def snap(uid, day=TODAY, overall=None, scores=None, total=100, week=10, streak=0):
    return {"user_id": uid, "day": day, "overall": overall, "scores": scores or {},
            "points": {"total": total, "week": week}, "streak": streak}  # fmt: skip


def test_filters_by_batch_and_department_any_case():
    rows = [person("a", "CSE", 2026), person("b", "cse ", 2027), person("c", "ECE", 2026), person("d", "", None)]
    assert [r["user_id"] for r in D.apply_filters(rows, 2026, "")] == ["a", "c"]
    assert [r["user_id"] for r in D.apply_filters(rows, None, " Cse")] == ["a", "b"]
    assert [r["user_id"] for r in D.apply_filters(rows, 2026, "cse")] == ["a"]
    assert D.apply_filters(rows, None, "") == rows
    assert D.options(rows) == {"batches": [2026, 2027], "departments": ["CSE", "ECE"]}


def test_last_active_and_inactive_seven_days():
    # a practice day counts as it is; a snapshot with a streak means active that day or the day before
    assert D.last_active({"2026-12-08": 20}, [], TODAY) == "2026-12-08"
    assert D.last_active({}, [snap("a", "2026-12-10", streak=3)], TODAY) == "2026-12-09"
    assert D.last_active({}, [snap("a", "2026-12-10", streak=0)], TODAY) is None
    assert D.is_active("2026-12-04", TODAY)  # 6 days ago
    assert not D.is_active("2026-12-03", TODAY)  # 7 days ago: inactive 7+ days
    assert not D.is_active(None, TODAY)


def test_points_this_week_live_or_this_weeks_snapshot():
    assert D.week_points({"2026-12-07": 30, "2026-12-09": 20, "2026-12-05": 99}, None, TODAY) == 50
    assert D.week_points({}, snap("a", "2026-12-09", week=70), TODAY) == 70
    assert D.week_points({}, snap("a", "2026-12-05", week=70), TODAY) == 0  # last week's snapshot
    assert D.week_points({"2026-12-10": 90}, snap("a", "2026-12-09", week=70), TODAY) == 90


def seeded():
    """Six made-up students: two departments, every band, one inactive, one without data."""
    people = [person("a", "CSE"), person("b", "CSE"), person("c", "CSE"), person("d", "ECE"), person("e", "ECE"),
              person("f", "")]  # fmt: skip
    full = {"aptitude": 80, "coding": 90, "sql": 70, "resume": 85, "interview": None}
    snaps = {
        "a": snap("a", overall=81, scores=full, total=300, week=40, streak=2),  # ready
        "b": snap("b", overall=65, scores={"aptitude": 60, "coding": 70, "sql": 65}, total=200, week=20, streak=1),
        "c": snap("c", overall=80, scores=full, total=100, week=0, streak=0),  # 75+ but inactive: at risk
        "d": snap("d", overall=35, scores={"aptitude": 30, "coding": 40, "sql": 35}, total=50, week=5, streak=1),
        "e": snap("e", overall=50, scores={"aptitude": 50, "coding": 50, "sql": 50}, total=0, week=0, streak=1),
    }
    week_ago = P.shift(TODAY, -7)
    history = {u: [snap(u, week_ago, overall=s["overall"] - 4), s] for u, s in snaps.items()}
    live = {"f": {"2026-12-09": 15}}  # f practised (no snapshot yet)
    return people, snaps, history, live


def test_numbers_bar_grid_and_trend_on_seeded_data():
    people, snaps, history, live = seeded()
    out = D.dashboard(people, snaps, history, live, TODAY, seats=500)
    n = out["numbers"]
    assert n["joined"] == 6 and n["seats"] == 500
    assert n["active"] == 5  # all but c
    assert n["avg"] == round((81 + 65 + 80 + 35 + 50) / 5) == 62 and n["avgOf"] == 5
    assert n["avgChange"] == 4  # the same students, a week ago 4 lower each
    assert n["ready"] == 2  # a and c are 75+
    assert n["atRisk"] == 2  # d (under 40) and c (inactive 7+ days)
    assert n["weekPoints"] == 40 + 20 + 5 + 15  # c's and e's weeks are 0
    assert {b["key"]: b["n"] for b in out["bar"]} == {"ready": 1, "almost": 1, "needs_work": 1, "at_risk": 2,
                                                     "no_data": 1}  # fmt: skip
    g = out["grid"]
    assert [c["key"] for c in g["columns"]] == ["aptitude", "coding", "sql", "resume", "interview", "overall"]
    assert [r["dept"] for r in g["rows"]] == ["CSE", "ECE", "Not given"]
    cse = g["rows"][0]
    assert cse["n"] == 3 and cse["filter"] == "CSE"
    assert cse["cells"]["aptitude"] == {"score": round((80 + 60 + 80) / 3), "band": "on_track", "label": "On track",
                                        "n": 3}  # fmt: skip
    assert cse["cells"]["resume"]["score"] == 85 and cse["cells"]["resume"]["n"] == 2
    assert cse["cells"]["interview"] == {"score": None, "band": "no_data", "label": "Not enough data yet", "n": 0}
    assert cse["points"] == 200
    ece = g["rows"][1]
    assert ece["cells"]["overall"]["score"] == 43 and ece["cells"]["overall"]["band"] == "building"
    assert g["rows"][2]["filter"] is None and g["rows"][2]["points"] is None  # no snapshot
    assert g["total"]["dept"] == "All departments" and g["total"]["n"] == 6
    t = out["trend"]
    assert len(t) == 8 and t[-1]["day"] == TODAY and t[0]["day"] == P.shift(TODAY, -49)
    assert t[-1] == {"day": TODAY, "avg": 62.2, "n": 5}
    assert t[-2] == {"day": P.shift(TODAY, -7), "avg": 58.2, "n": 5}
    assert t[0] == {"day": P.shift(TODAY, -49), "avg": None, "n": 0}
    assert out["small"] is False


def test_department_filter_narrows_every_part():
    people, snaps, history, live = seeded()
    ece = D.apply_filters(people, None, "ECE")
    out = D.dashboard(ece, snaps, history, live, TODAY, seats=None)
    assert out["numbers"]["joined"] == 2 and out["numbers"]["seats"] is None
    assert [r["dept"] for r in out["grid"]["rows"]] == ["ECE"]
    assert out["numbers"]["atRisk"] == 1 and out["trend"][-1]["n"] == 2
    assert out["small"] is True  # fewer than 3 students: still every number, the page says so


def test_empty_view():
    out = D.dashboard([], {}, {}, {}, TODAY, seats=50)
    assert out["numbers"] == {"joined": 0, "seats": 50, "active": 0, "avg": None, "avgOf": 0, "avgChange": None,
                              "ready": 0, "atRisk": 0, "weekPoints": 0}  # fmt: skip
    assert out["grid"]["rows"] == [] and out["grid"]["total"] is None
    assert all(p["avg"] is None for p in out["trend"]) and out["small"] is False


def test_rules_for_the_legend():
    r = D.rules()
    assert [b["from"] for b in r["bands"]] == [75, 60, 40, 0]
    assert r["atRiskBelow"] == 40 and r["inactiveDays"] == 7 and r["trendWeeks"] == 8 and r["smallGroup"] == 3
