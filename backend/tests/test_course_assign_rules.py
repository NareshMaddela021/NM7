"""nm7 Courses for colleges (PR L4), the pure rules (no database): week-by-week chapter unlock (dates, merging two
assignments, a lock never hides a lesson already done), pace and "behind" against a deadline, the batch numbers per
course, the L3 exam adapter, "Behind on <course>" in the at-risk rules and the Dashboard, the coordinator rules for
the new endpoints, and the readiness hook (6-step lesson results and the course exam) without double counting.
Made-up data only."""

from datetime import UTC, datetime

import pytest

from app.college import atrisk_rules as A
from app.college import course_assign_rules as R
from app.college import dashboard_rules as D
from app.college import readiness_rules as RR
from app.orgs import coord as C

NOW = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)
LESSONS = [f"sql-{c}-{n}" for c in range(1, 6) for n in range(1, 5)]  # 5 chapters x 4 lessons = 20


# ---------- week-by-week unlock ----------


def test_unlock_dates_per_week_in_course_order():
    u = R.unlock_dates([3, 1, 2, 5, 4], "2027-01-04", 2)
    assert u == {"1": "2027-01-04", "2": "2027-01-04", "3": "2027-01-11", "4": "2027-01-11", "5": "2027-01-18"}
    one = R.unlock_dates(R.chapters(LESSONS), "2027-01-04", 1)
    assert one["1"] == "2027-01-04" and one["5"] == "2027-02-01"
    assert R.unlock_dates([0, 1], "2027-01-04", 99)["1"] == "2027-01-04"  # capped at MAX_PER_WEEK
    # PR APT-L: an Aptitude lesson's chapter is its place in the long-format course (aptitude-0-1 is 1.1, aptitude-1-2
    # is 2.3), never the digits of its id
    assert R.chapters(["aptitude-0-1", "aptitude-1-2", "aptitude-1-1"]) == [1, 2]


def test_locked_chapters_show_their_opening_day():
    u = R.unlock_dates([1, 2, 3], "2027-01-04", 1)
    assert R.locked(u, "2027-01-04") == {"2": "2027-01-11", "3": "2027-01-18"}
    assert R.locked(u, "2027-01-11") == {"3": "2027-01-18"}
    assert R.locked(None, "2027-01-04") == {}
    assert R.lesson_locked("sql-3-1", u, "2027-01-05", set()) == "2027-01-18"
    assert R.lesson_locked("sql-1-1", u, "2027-01-05", set()) is None


def test_a_lock_never_takes_progress_away():
    u = R.unlock_dates([1, 2, 3], "2027-01-04", 1)
    done = {"sql-3-1", "sql-3-2"}  # finished before the college chose weekly unlock
    assert R.lesson_locked("sql-3-1", u, "2027-01-05", done) is None  # stays open
    assert R.lesson_locked("sql-3-3", u, "2027-01-05", done) == "2027-01-18"  # the rest waits
    pc = R.pace(LESSONS, done, "2027-01-04", "2027-02-20", "2027-01-05", u)
    assert pc["done"] == 2  # still counted


def test_two_assignments_of_one_course_open_on_the_earlier_day():
    a = {"1": "2027-01-04", "2": "2027-01-11"}
    b = {"1": "2027-01-04", "2": "2027-01-08"}
    assert R.merge_unlocks([a, b]) == {"1": "2027-01-04", "2": "2027-01-08"}
    assert R.merge_unlocks([a, None]) is None  # one without weekly unlock opens everything
    assert R.merge_unlocks([]) is None


# ---------- deadline, pace, behind ----------


def test_deadline_rules():
    R.check_deadline("2026-12-16", "2026-12-23")
    for d, code in (("2026-12-15", "past"), ("2026-12-20", "too_soon"), ("2028-01-01", "too_far")):
        with pytest.raises(R.AssignError) as e:
            R.check_deadline("2026-12-16", d)
        assert e.value.code == code


def test_pace_expected_and_behind():
    start, deadline = "2027-01-01", "2027-01-21"  # 20 days, 20 lessons: one a day
    done = set(LESSONS[:9])
    pc = R.pace(LESSONS, done, start, deadline, "2027-01-11")
    assert pc == {"done": 9, "total": 20, "pct": 45, "expected": 10, "behind": True, "overdue": False,
                  "finished": False}  # fmt: skip
    assert R.pace(LESSONS, set(LESSONS[:10]), start, deadline, "2027-01-11")["behind"] is False
    assert R.pace(LESSONS, set(), start, deadline, "2027-01-01")["behind"] is False  # day 0: nothing expected yet
    assert R.pace(LESSONS, set(), start, deadline, "2026-12-30")["expected"] == 0  # not started
    late = R.pace(LESSONS, set(LESSONS[:19]), start, deadline, "2027-01-22")
    assert late["overdue"] and late["behind"] and late["expected"] == 20
    full = R.pace(LESSONS, set(LESSONS), start, deadline, "2027-02-01")
    assert full["finished"] and not full["behind"] and not full["overdue"] and full["pct"] == 100
    assert R.pace([], set(), start, deadline, "2027-01-11")["pct"] == 0


def test_weekly_unlock_caps_the_expected_pace():
    start, deadline = "2027-01-01", "2027-01-21"
    u = R.unlock_dates(R.chapters(LESSONS), "2027-01-01", 1)  # chapters 1-2 open by 2027-01-11 (8 lessons)
    pc = R.pace(LESSONS, set(LESSONS[:8]), start, deadline, "2027-01-11", u)
    assert pc["expected"] == 8 and pc["behind"] is False  # can't be behind on chapters that are not open


def test_summary_and_status():
    rows = [R.pace(LESSONS, set(LESSONS[:n]), "2027-01-01", "2027-01-21", "2027-01-11") for n in (0, 10, 20)]
    assert R.summary(rows) == {"assigned": 3, "avgPct": 50, "behind": 1, "finished": 1}
    assert R.summary([])["avgPct"] is None
    assert R.status("2027-01-01", "2027-01-21", "2026-12-31") == "upcoming"
    assert R.status("2027-01-01", "2027-01-21", "2027-01-21") == "running"
    assert R.status("2027-01-01", "2027-01-21", "2027-01-22") == "finished"


# ---------- per-batch numbers ----------


def steps(lesson, best=None, tries=1, passed=None, results=None):
    d = {"lesson": lesson, "course": lesson.split("-")[0], "updated_at": NOW}
    if best is not None:
        d["quiz"] = {"best": best, "tries": tries, "last": [True] * best + [False] * (5 - best)}
    if passed is not None:
        d["assignment"] = {
            "passed": passed,
            "tries": 1,
            "results": results or ([True, True] if passed else [True, False]),
        }
    return d


def test_course_stats_per_batch():
    people = ["a", "b", "c"]
    done = {"a": set(LESSONS[:10]), "b": set(LESSONS[:2]) | {"dsa-1-1"}}
    st = {"a": [steps("sql-1-1", best=5, passed=True), steps("sql-1-2", best=3, passed=False)],
          "b": [steps("sql-1-1", best=4), steps("dsa-1-1", best=0, passed=True)]}  # fmt: skip
    exams = {
        "a": [{"course": "sql", "pct": 70, "passed": False}, {"course": "sql", "pct": 90, "passed": True}],
        "b": [{"course": "sql", "pct": 60, "passed": False}],
        "c": [{"course": "dsa", "pct": 95, "passed": True}],
    }
    s = R.course_stats("sql", LESSONS, people, done, st, exams)
    assert s["students"] == 3 and s["started"] == 2 and s["lessons"] == 20
    assert s["avgPct"] == round((50 + 10 + 0) / 3)
    assert s["quizAvg"] == round(((100 + 60) / 2 + 80) / 2)  # per student, then over students (dsa left out)
    assert s["quizStudents"] == 2
    assert s["assignmentsSubmitted"] == 2 and s["assignmentsPassed"] == 1
    assert s["examTook"] == 2 and s["examPassed"] == 1 and s["examPassRate"] == 50  # retries: a passed once
    empty = R.course_stats("sql", LESSONS, [], {}, {}, {})
    assert empty["avgPct"] is None and empty["quizAvg"] is None and empty["examPassRate"] is None


def test_exam_adapter_reads_l3_tries_whatever_the_field_names():
    t = NOW
    assert R.exam_result({"course": "sql", "pct": 88, "passed": True, "finished_at": t}) == {
        "course": "sql", "pct": 88.0, "passed": True, "at": t}  # fmt: skip
    assert R.exam_result({"course": "sql", "score_pct": 84.0, "status": "finished"})["passed"] is False  # < 85
    assert R.exam_result({"course": "sql", "result": {"pct": 85}})["passed"] is True
    assert R.exam_result({"course": "dsa", "score": 45, "max": 50, "submitted_at": t})["pct"] == 90.0
    assert R.exam_result({"course": "sql", "status": "running", "pct": 90}) is None  # not finished
    assert R.exam_result({"course": "sql"}) is None and R.exam_result({"pct": 90}) is None
    # L3's own shape (app/lessons/exams.py): score {earned, total, percent, passed}; submitted_at None while running
    l3 = {"course": "sql", "score": {"earned": 18, "total": 20, "percent": 90, "passed": True}, "passed": True}
    assert R.exam_result({**l3, "submitted_at": t}) == {"course": "sql", "pct": 90.0, "passed": True, "at": t}
    assert R.exam_result({**l3, "submitted_at": None}) is None
    assert R.exam_result({"course": "sql", "submitted_at": None}) is None


# ---------- at risk and the Dashboard ----------


def test_behind_counts_as_at_risk_with_its_reason():
    today = "2026-12-16"
    assert A.at_risk(80, today, today) is False
    assert A.at_risk(80, today, today, ["SQL"]) is True  # active and doing well, but behind on SQL
    chips = A.reasons({"sql": 80}, today, today, True, True, ["SQL", "DSA"])
    assert [c["label"] for c in chips] == ["Behind on SQL", "Behind on DSA"]
    assert chips[0] == {"key": "behind", "course": "SQL", "label": "Behind on SQL"}
    assert A.urgency(80, today, today, chips) == 2 * A.BEHIND_URGENCY
    assert A.reasons({}, today, today, True, True) == []  # nothing new without a course


def test_dashboard_status_uses_the_same_rule():
    p = {"user_id": "u", "branch": "CSE"}
    snap = {"day": "2026-12-16", "overall": 80, "streak": 2, "points": {"week": 5}}
    live = {"2026-12-16": 5}
    ok = D.facts(p, snap, [], live, "2026-12-16")
    assert D.status(ok) == "ready" and ok["behind"] == []
    behind = D.facts(p, snap, [], live, "2026-12-16", ["SQL"])
    assert D.status(behind) == "at_risk"
    assert D.numbers([ok, behind], None)["atRisk"] == 1


def test_coordinator_rules_for_the_course_endpoints():
    assert C.rule_for("GET", "/courses") == "readiness"
    assert C.rule_for("GET", "/courses/assignments/x") == "readiness"
    for m in ("POST", "PUT", "DELETE"):
        assert C.rule_for(m, "/courses/assignments/x") == "plans"
    assert C.DEPT_AREAS.match("/courses") and C.DEPT_AREAS.match("/courses/assignments/abc")


# ---------- readiness: the 6-step lessons and the exam, no double counting ----------


def score(inputs):
    return RR.readiness(inputs, NOW)


def test_lesson_steps_feed_the_skill_of_their_course():
    docs = [steps("sql-1-1", best=5, passed=True), steps("sql-1-2", best=3, passed=False, results=[True, False]),
            steps("dsa-1-1", best=4), steps("excel-1-1", best=5, passed=True)]  # fmt: skip
    sql = RR.lesson_step_items(docs, "sql")
    assert [round(i.value) for i in sql] == [100, round((60 + 50) / 2)] and all(i.units == 2.0 for i in sql)
    assert [i.value for i in RR.lesson_step_items(docs, "coding")] == [80.0]
    assert RR.lesson_step_items(docs, "aptitude") == []  # Excel counts for no skill
    assert RR.lesson_step_items([{"lesson": "sql-1-1", "course": "sql"}], "sql") == []  # nothing tried yet


def test_the_same_activity_counted_twice_gives_the_same_score():
    base = {"sql_practice": [RR.Item(100.0, NOW, 1.0)] * 5, "sql_quizzes": [RR.Item(80.0, NOW, 2.0)]}
    docs = [steps("sql-1-1", best=4, passed=True), steps("sql-1-2", best=2, passed=False)]
    exams = [{"course": "sql", "pct": 92.0, "passed": True, "at": NOW}]
    once = score({"sql": {**base, "course_lessons": RR.lesson_step_items(docs, "sql"),
                          "course_exams": RR.exam_items(exams, "sql")}})  # fmt: skip
    twice = score({"sql": {**base, "course_lessons": RR.lesson_step_items(docs + docs, "sql"),
                           "course_exams": RR.exam_items(exams + exams, "sql")}})  # fmt: skip
    assert once["skills"]["sql"]["score"] == twice["skills"]["sql"]["score"]
    assert once["skills"]["sql"]["units"] == twice["skills"]["sql"]["units"]
    # many exam tries count once (the best), and the chapter quiz is its own activity, never merged with them
    tries = [{"course": "sql", "pct": p, "passed": p >= 85, "at": NOW} for p in (50, 70, 92)]
    assert [i.value for i in RR.exam_items(tries, "sql")] == [92.0]
    assert once["skills"]["sql"]["sources"]["sql_quizzes"] == 80
    assert once["skills"]["sql"]["sources"]["course_exams"] == 92


def test_course_results_move_readiness_only_by_their_own_weight():
    base = {"sql_practice": [RR.Item(100.0, NOW, 1.0)] * 20}
    without = score({"sql": base})["skills"]["sql"]["score"]
    low = score({"sql": {**base, "course_exams": RR.exam_items([{"course": "sql", "pct": 40.0, "at": NOW}], "sql")}})
    assert without == 100
    # the exam weighs like a mock test (1.5, worth 5 units), next to practice (1.5): one weak try pulls the skill to 70
    assert low["skills"]["sql"]["score"] == round((1.5 * 100 + 1.5 * 40) / 3)
