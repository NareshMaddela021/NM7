"""The at-risk list and catch-up plans (Plan C, C3), pure rules (no database): who is at risk, the reason chips and
their order, the quiet hours, the weakest skills, plan generation from nm7 content only (lessons, practice, Daily
practice; never an outside site) and plan progress from the student's own activity. Made-up data only."""

from app.college import atrisk_rules as A
from app.college import plans as PL
from app.lessons import catalog as C
from app.seek.mock.engine import bank

TODAY = "2026-12-10"
START = "2026-12-01"


def ctx(**over):
    c = PL.content()
    c.update(lessons_done=set(), lessons_hidden=set(), solved=set(), new_coder=False, aptitude_solved={})
    c.update(over)
    return c


def plan(scores, start=START, **over):
    return A.plan_doc(pid="p1", kind="catchup", org_id="o1", user_id="u1", membership_id="m1", group_id="g1",
                      scores=scores, overall=30, ctx=ctx(**over), start=start, by="staff-1", at=None)  # fmt: skip


def tasks(p):
    return [t for d in p["days"] for t in d["tasks"]]


# ---------- at risk ----------


def test_at_risk_is_below_40_or_inactive_7_days():
    assert A.at_risk(39, TODAY, TODAY)
    assert not A.at_risk(40, TODAY, TODAY)
    assert not A.at_risk(None, "2026-12-04", TODAY)  # 6 days: still active
    assert A.at_risk(80, "2026-12-03", TODAY)  # 7 days
    assert A.at_risk(80, None, TODAY)  # never active
    assert A.inactive_days("2026-11-30", TODAY) == 10 and A.inactive_days(None, TODAY) is None


def test_reason_chips():
    scores = {"aptitude": 45, "coding": 31, "sql": 28, "resume": 39, "interview": None}
    got = A.reasons(scores, "2026-11-30", TODAY, has_resume=False, mock_recent=False)
    assert [c["label"] for c in got] == ["Inactive 10 days", "SQL 28", "Coding 31", "No resume", "Mock test missed"]
    assert got[1] == {"key": "weak", "skill": "sql", "score": 28, "label": "SQL 28"}
    assert [c["label"] for c in A.reasons({}, None, TODAY, True, True)] == ["No activity yet"]
    # active, every skill 40+, resume and a recent mock: nothing to say
    assert A.reasons({"aptitude": 40, "sql": 70}, TODAY, TODAY, True, True) == []
    # a week-old last active day is "Inactive 7 days"; 6 days is not a chip
    assert A.reasons({}, "2026-12-03", TODAY, True, True)[0]["label"] == "Inactive 7 days"
    assert A.reasons({}, "2026-12-04", TODAY, True, True) == []


def test_most_urgent_first():
    def row(name, overall, last, chips):
        return {"name": name, "overall": overall, "urgency": A.urgency(overall, last, TODAY, chips)}

    never = row("Asha", None, None, [{"key": "inactive"}])  # 30
    low = row("Bala", 20, TODAY, [{"key": "weak"}])  # 20
    gone = row("Chitra", 70, "2026-11-30", [{"key": "inactive"}, {"key": "no_resume"}, {"key": "mock_missed"}])  # 25
    both = row("Dev", 30, "2026-11-25", [{"key": "inactive"}])  # 15 + 10
    tie = row("Esha", 25, "2026-11-30", [{"key": "inactive"}])  # 10 + 15
    assert never["urgency"] == 30 and low["urgency"] == 20 and gone["urgency"] == 25 and both["urgency"] == 25
    rows = sorted([low, tie, gone, never, both], key=A.sort_key)
    assert [r["name"] for r in rows] == ["Asha", "Esha", "Dev", "Chitra", "Bala"]  # ties: lower Overall first
    assert A.urgency(80, "2026-01-01", TODAY, []) == A.NEVER_ACTIVE  # days inactive are capped


def test_quiet_hours_and_limits():
    assert A.quiet(21) and A.quiet(23) and A.quiet(0) and A.quiet(8)
    assert not A.quiet(9) and not A.quiet(20)
    assert A.REMIND_GAP_DAYS == 3 and A.KINDS == ("catchup", "sprint")


# ---------- plans ----------


def test_weakest_skills():
    assert A.weakest({"aptitude": 50, "coding": 30, "sql": 20, "resume": 80, "interview": 90}) == ["sql", "coding"]
    # no score yet counts as 35: a real 28 comes first, then the missing one
    assert A.weakest({"aptitude": 50, "coding": 60, "sql": 28, "resume": 80, "interview": None}) == ["sql", "interview"]
    assert A.weakest({}) == ["aptitude", "coding"]  # ties keep the skill order


def test_plan_picks_weakest_skills_and_only_nm7_content():
    p = plan({"aptitude": 70, "coding": 30, "sql": 20, "resume": 80, "interview": 75})
    assert p["skills"] == ["sql", "coding"] and p["kind"] == "catchup" and p["status"] == "active"
    assert p["title"] == "14-day catch-up plan: SQL and Coding"
    assert p["start"] == START and p["end"] == "2026-12-14" and len(p["days"]) == A.PLAN_DAYS
    assert [d["day"] for d in p["days"]][:2] == [START, "2026-12-02"] and all(d["daily"] for d in p["days"])
    ts = tasks(p)
    assert len(ts) == 14 and len({t["id"] for t in ts}) == 14
    assert [t["skill"] for t in ts] == ["sql", "coding"] * 7  # the two weakest in turn
    b = bank()
    ids = {x["id"] for k in ("codingProblems", "sqlProblems", "basicsProblems") for x in b[k]}
    for t in ts:  # every task is an nm7 page and real nm7 content
        assert t["path"].startswith("/") and not t["path"].startswith("//") and "http" not in t["path"]
        assert t["path"].split("/")[1] in ("me", "linkedin")
        if t["type"] == "lesson":
            assert t["ref"] in C.LESSONS[t["course"]] and t["path"] == f"/me/courses/{t['course']}/{t['ref']}"
        if t["type"] == "problem":
            assert t["ref"] in ids
    first_sql = next(t for t in ts if t["type"] == "problem" and t["kind"] == "sql")
    assert first_sql["ref"].startswith("sql-select-") and "(Easy)" in first_sql["title"]  # course order, Easy first
    assert p["baseline"]["scores"]["sql"] == 20


def test_plan_skips_what_is_done_and_new_coders_get_basics():
    sql = C.LESSONS["sql"]
    pool = PL.content()["pools"]["sql"]
    p = plan({"sql": 10, "coding": 15}, lessons_done={sql[0], sql[1]}, solved={pool[0]["id"]}, new_coder=True)
    ts = tasks(p)
    lessons = [t["ref"] for t in ts if t["type"] == "lesson" and t["course"] == "sql"]
    assert lessons[0] == sql[2] and sql[0] not in lessons
    assert pool[0]["id"] not in {t.get("ref") for t in ts}
    coding = [t for t in ts if t["skill"] == "coding" and t["type"] == "problem"]
    assert coding and all(t["kind"] == "basics" and t["path"].startswith("/me/practice/basics/") for t in coding)
    coder = tasks(plan({"sql": 10, "coding": 15}, new_coder=False))
    assert {t["kind"] for t in coder if t["skill"] == "coding" and t["type"] == "problem"} == {"coding"}


def test_aptitude_tests_and_short_skills_hand_over():
    p = plan({"aptitude": 10, "resume": 15, "coding": 90, "sql": 90, "interview": 90})
    ts = {d["n"]: d["tasks"][0] for d in p["days"]}
    assert ts[7]["type"] == "aptitude_test" and ts[7]["path"] == "/me/practice/aptitude/test"
    resume = [t["type"] for t in tasks(p) if t["skill"] == "resume"]
    assert resume == ["resume", "profile", "linkedin"]  # 3 resume tasks, then aptitude takes the days
    assert sum(1 for t in tasks(p) if t["skill"] == "aptitude") == 11
    apt = [t for t in tasks(p) if t["type"] == "aptitude_topic"]
    assert apt and all(t["path"] == f"/me/practice/aptitude/{t['ref']}" for t in apt)
    # topics with fewer right answers first
    first = PL.content()["aptitude_topics"][0]
    p2 = plan({"aptitude": 10, "resume": 15}, aptitude_solved={first: 50})
    topics = [t["ref"] for t in tasks(p2) if t["type"] == "aptitude_topic"]
    assert first not in topics[:3]
    mock = plan({"aptitude": 20, "coding": 10})  # aptitude second: its day 14 is a mock company test
    assert mock["days"][-1]["tasks"][0]["type"] == "mock_test"


# ---------- progress ----------


def test_progress_from_activity():
    p = plan({"aptitude": 70, "coding": 30, "sql": 20, "resume": 80, "interview": 75})
    ts = tasks(p)
    lesson = next(t for t in ts if t["type"] == "lesson")
    problem = next(t for t in ts if t["type"] == "problem")
    none = A.progress(p, {}, TODAY)
    assert none["pct"] == 0 and none["tasks"] == {"done": 0, "total": 14} and none["daily"] == {"done": 0, "total": 14}
    assert none["day"] == 10 and none["status"] == "active"
    facts = {"lessons": {lesson["ref"]}, "solved": {problem["ref"]}, "daily": {START, "2026-12-02", "2026-11-30"}}
    got = A.progress(p, facts, TODAY)
    assert got["tasks"]["done"] == 2 and got["daily"]["done"] == 2  # a day before the plan doesn't count
    assert got["pct"] == round(100 * 4 / 28)
    day1 = got["days"][0]
    assert day1["dailyDone"] is True and day1["tasks"][0]["done"] == (
        day1["tasks"][0]["ref"] in facts["lessons"] | facts["solved"]
    )
    assert A.progress(p, {}, "2026-12-15")["status"] == "finished"
    assert A.progress(p, {}, "2026-11-20")["day"] == 0
    assert A.progress({**p, "status": "stopped"}, {}, TODAY)["status"] == "stopped"


def test_counted_tasks_need_activity_since_the_plan_began():
    apt = {"skill": "aptitude", "type": "aptitude_topic", "ref": "percentages", "n": 5}
    assert not A.task_done(apt, 1, {"aptitude": {"percentages": {"2026-11-30": 9}}}, START)
    assert A.task_done(apt, 1, {"aptitude": {"percentages": {START: 3, "2026-12-03": 2}}}, START)
    check = {"type": "skill_check"}
    facts = {"events": {"skill_check": ["2026-11-20", "2026-12-02"]}}
    assert A.task_done(check, 1, facts, START) and not A.task_done(check, 2, facts, START)
    for kind in ("resume", "profile", "linkedin", "mock_test", "aptitude_test", "self_review"):
        assert A.task_done({"type": kind}, 1, {"events": {kind: [TODAY]}}, START)
        assert not A.task_done({"type": kind}, 1, {"events": {kind: ["2026-11-01"]}}, START)


def test_views():
    p = plan({"sql": 10, "coding": 15})
    prog = A.progress(p, {}, "2026-12-03")
    v = A.plan_view(p, prog, "JNTU College")
    assert v["from"] == "JNTU College" and v["kind"] == "catchup" and v["dailyPath"] == "/me/practice/daily"
    assert [s["name"] for s in v["skills"]] == ["SQL", "Coding"]
    assert A.today_tasks(v, "2026-12-03")["n"] == 3 and A.today_tasks(v, "2026-12-20") is None
    assert A.plan_short(p, prog) == {"id": "p1", "kind": "catchup", "pct": 0, "day": 3, "status": "active",
                                     "end": "2026-12-14"}  # fmt: skip
