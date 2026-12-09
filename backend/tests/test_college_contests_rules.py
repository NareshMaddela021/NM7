"""College contests (C4) with no database (runs with `pytest --noconftest`): the "college" kind (no schedule, no
activity points, college audience), the formats a coordinator may pick (registered kinds with a registered source),
the settings limits, the publish checks, the publish gate (reference solutions through the test sandbox), the
problem pool (final nm7 contests only: never an upcoming, live, just-ended or college contest), who may take part
(that college's verified, consenting members, and the contest's groups), what the coordinator sees of a reused
problem (never its hidden tests) and the results table and CSV (consenting students only, practice fields only).
Fake people and data only."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from app.contests import college as CC
from app.contests import kinds as K
from app.contests import scoring as S
from app.contests import sources as SR
from app.trust.code import providers as PV

AT = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)


def problem(pid="p1", **kw):
    p = {
        "_id": pid,
        "contest_id": "c1",
        "order": 0,
        "source": "coding",
        "title": "Sum of two",
        "statement": "Print a + b.",
        "level": "easy",
        "points": 3,
        "samples": [{"stdin": "1 2", "expected": "3"}],
        "hidden": [{"stdin": f"{i} 1", "expected": str(i + 1)} for i in range(3)],
        "reference": {"python": "a, b = map(int, input().split())\nprint(a + b)\n"},
        "explanation": "Add them.",
    }
    return p | kw


def contest(**kw):
    c = {"_id": "c1", "kind": "college", "org_id": "o1", "status": "draft", "source": "coding", "format": "coding",
         "start_at": AT + timedelta(days=2), "end_at": AT + timedelta(days=2, minutes=90)}  # fmt: skip
    return c | kw


# ---------- the kind and the formats ----------


def test_college_kind_has_no_schedule_no_points_and_a_college_audience():
    k = K.get("college")
    assert k is CC.COLLEGE
    assert k.audience == "college" and k.schedule is None and k.activity is False
    assert k not in K.weekly()  # the automation pass never makes one
    assert k.rated is False  # never rated (a rating PR skips unrated kinds)
    assert k.points_for(1, 10, 9) == 0 and k.points_for(None, 0, 0) == 0  # C1's finalise gives 0 activity points
    assert S.activity_points(1, 10, 9) > 0  # the core rule is unchanged for the weekly contest


def test_formats_are_registered_kinds_with_a_registered_source():
    keys = [f["key"] for f in CC.formats()]
    assert "coding" in keys and "college" not in keys
    coding = CC.format_of("coding")
    assert coding["label"] == "Coding" and coding["source"] == "coding" and coding["writable"] is True
    assert CC.MIN_MINUTES <= coding["minutes"] <= CC.MAX_MINUTES
    # a later kind (C2) shows up by itself once its source is registered; a kind without a source never does
    K.register(K.Kind(key="zz_nosource", label="No source yet", source="zz_missing", scoring="solved_time"))
    try:
        assert "zz_nosource" not in [f["key"] for f in CC.formats()]
        SR.register(type("Fake", (), {"key": "zz_missing"})())
        f = CC.format_of("zz_nosource")
        assert f and f["label"] == "No source yet" and f["writable"] is False
    finally:
        K.KINDS.pop("zz_nosource", None)
        SR.SOURCES.pop("zz_missing", None)
    assert CC.format_of("zz_nosource") is None


# ---------- settings and publishing ----------


def test_settings_limits():
    start = AT + timedelta(days=1)
    assert CC.settings_problems("Mid-sem coding contest", "coding", start, 90, AT) == []
    assert CC.settings_problems("", "coding", start, 90, AT) == ["title"]
    assert CC.settings_problems("x" * 81, "coding", start, 90, AT) == ["title"]
    assert CC.settings_problems("Ok", "nope", start, 90, AT) == ["format"]
    assert CC.settings_problems("Ok", "coding", None, 90, AT) == ["when"]
    assert CC.settings_problems("Ok", "coding", AT - timedelta(minutes=1), 90, AT) == ["past"]
    assert CC.settings_problems("Ok", "coding", AT + timedelta(days=200), 90, AT) == ["ahead"]
    assert CC.settings_problems("Ok", "coding", start, 29, AT) == ["minutes"]
    assert CC.settings_problems("Ok", "coding", start, 181, AT) == ["minutes"]
    assert CC.settings_problems("Ok", "coding", start, 30, AT) == []
    assert CC.settings_problems("Ok", "coding", start, 180, AT) == []


def test_publish_checks():
    c = contest()
    assert CC.publish_problems(c, [problem()], AT) == []
    assert CC.publish_problems(c, [], AT) == ["problems"]
    many = [problem(f"p{i}") for i in range(CC.MAX_PROBLEMS + 1)]
    assert CC.publish_problems(c, many, AT) == ["problems"]
    soon = contest(start_at=AT + timedelta(minutes=10), end_at=AT + timedelta(minutes=100))
    assert CC.publish_problems(soon, [problem()], AT) == ["lead"]
    assert CC.publish_problems(contest(status="published"), [problem()], AT) == ["not_draft"]
    assert CC.publish_problems(c, [problem(source="sql")], AT) == ["source"]


def test_problem_checks_use_the_source():
    assert CC.problem_checks([problem()]) == {}
    bad = CC.problem_checks([problem(hidden=[], reference={})])
    assert "p1" in bad and any("hidden tests" in x for x in bad["p1"]) and any("Python" in x for x in bad["p1"])


def judge():
    return SR.Judge(PV.Mock())


def test_publish_gate_reference_solutions_must_pass():
    src = SR.get("coding")
    ok = asyncio.run(src.validate(problem(), judge()))
    assert ok["ok"] is True and ok["languages"]["python"]["verdict"] == "accepted"
    failing = problem(reference={"python": "print('MOCK:FAIL')"})
    r = asyncio.run(src.validate(failing, judge()))
    assert r["ok"] is False and r["languages"]["python"]["verdict"] == "wrong"
    # one language failing stops it too
    mixed = problem(reference={"python": "print(1)", "cpp": "// MOCK:PASSN=1"})
    assert asyncio.run(src.validate(mixed, judge()))["ok"] is False


# ---------- the problem pool ----------


def nm7(status="final", end=AT - timedelta(days=3), kind="coding", **kw):
    return {"_id": "weekly", "kind": kind, "status": status, "start_at": end - timedelta(minutes=90), "end_at": end,
            "title": "Weekly Coding Contest, 6 Dec 2026"} | kw  # fmt: skip


def test_pool_only_final_nm7_contests():
    assert CC.pool_contest_ok(nm7(), AT) is True
    # never an upcoming, live or just-ended contest, or a draft
    assert CC.pool_contest_ok(nm7(status="published", end=AT + timedelta(days=5)), AT) is False  # upcoming
    assert CC.pool_contest_ok(nm7(status="published", end=AT + timedelta(minutes=30)), AT) is False  # live
    assert CC.pool_contest_ok(nm7(status="published", end=AT - timedelta(minutes=5)), AT) is False  # ended, not final
    assert CC.pool_contest_ok(nm7(status="draft", end=AT + timedelta(days=5)), AT) is False
    # "final" with an end in the future (bad data) is still refused
    assert CC.pool_contest_ok(nm7(end=AT + timedelta(days=1)), AT) is False
    # never another college's contest, never an unknown kind
    assert CC.pool_contest_ok(nm7(kind="college", org_id="o2"), AT) is False
    assert CC.pool_contest_ok(nm7(org_id="o2"), AT) is False
    assert CC.pool_contest_ok(nm7(kind="nope"), AT) is False
    # only public kinds (C1's rules.is_public): never a kind whose audience is not "everyone"
    K.register(K.Kind(key="test-private", label="P", source="coding", scoring="solved_time", audience="beginner"))
    try:
        assert CC.pool_contest_ok(nm7(kind="test-private"), AT) is False
    finally:
        K.KINDS.pop("test-private", None)
    assert CC.pool_contest_ok(None, AT) is False


def test_pool_items_and_copies_never_show_hidden_tests():
    p = problem("w1", contest_id="weekly")
    item = CC.pool_item(p, nm7())
    assert item["title"] == "Sum of two" and item["contest"].startswith("Weekly")
    assert "hidden" not in item and "reference" not in item and "3\n" not in str(item.values())
    copy = CC.copy_of(p, "c1", 2, nm7())
    assert copy["contest_id"] == "c1" and copy["order"] == 2 and copy["copied_from"] == "w1"
    assert copy["hidden"] == p["hidden"] and copy["validated"] is False  # copied on the server, checked again
    view = CC.staff_problem({**copy, "_id": "x1"}, 0)
    assert view["copied"] is True and view["hiddenCount"] == 3
    assert "hidden" not in view and "expected_hidden" not in view
    for t in p["hidden"]:
        assert t["stdin"] not in [s["stdin"] for s in view["samples"]]
    # a problem the coordinator wrote: they see what they wrote
    mine = CC.staff_problem(problem(), 0)
    assert mine["copied"] is False and len(mine["hidden"]) == 3 and mine["reference"]["python"]


# ---------- who may take part ----------


def member(**kw):
    m = {"org_id": "o1", "group_id": "g1", "left_at": None, "consent": {"given": True},
         "college": {"status": "verified"}}  # fmt: skip
    return m | kw


def test_only_verified_consenting_members_of_that_college():
    assert CC.eligible([member()], "o1") is True
    assert CC.eligible([member()], "o2") is False  # another college
    assert CC.eligible([member(left_at=AT)], "o1") is False
    assert CC.eligible([member(consent={"given": False})], "o1") is False
    assert CC.eligible([member(consent=None)], "o1") is False
    assert CC.eligible([member(college={"status": "unverified"})], "o1") is False
    assert CC.eligible([member(college=None)], "o1") is False
    assert CC.eligible([member(approval="rejected")], "o1") is False
    assert CC.eligible([], "o1") is False
    # a contest for some groups only
    assert CC.eligible([member()], "o1", ["g1"]) is True
    assert CC.eligible([member()], "o1", ["g2"]) is False
    assert CC.eligible([member(org_id="o2"), member(group_id="g2")], "o1", ["g2"]) is True


def test_limited_coordinators_see_only_their_groups_contests():
    assert CC.visible_to_staff(contest(group_ids=None), None) is True
    assert CC.visible_to_staff(contest(group_ids=["g1"]), None) is True
    assert CC.visible_to_staff(contest(group_ids=None), ["g1"]) is False
    assert CC.visible_to_staff(contest(group_ids=["g1"]), ["g1", "g2"]) is True
    assert CC.visible_to_staff(contest(group_ids=["g1", "g3"]), ["g1"]) is False


# ---------- results ----------


def test_results_rows_only_consenting_students_and_practice_fields():
    rs = [S.Result("u1", 10, 2, 900), S.Result("u2", 3, 1, 300), S.Result("u3", 3, 1, 300)]
    ranked = S.rank(rs)
    students = {
        "u1": {"name": "Asha Rao", "roll": "21A01", "branch": "CSE", "group": "B.Tech 2026", "phone": "9000000000"},
        "u2": {"name": "=HYPERLINK(1)", "roll": "21A02", "branch": "ECE", "group": "B.Tech 2026"},
    }  # u3 stopped sharing with the college: not in the table
    regs = {"u1": {"honesty": {"tab": 2, "fullscreen": 5000}}}  # C1's registration shape
    rows = CC.result_rows(ranked, students, regs)
    assert [r["name"] for r in rows] == ["Asha Rao", "=HYPERLINK(1)"]
    assert rows[0]["rank"] == 1 and rows[1]["rank"] == 2
    assert rows[0]["tabSwitches"] == 2 and rows[0]["fullscreenExits"] == CC.HONESTY_MAX
    assert set(rows[0]) == {"rank", "name", "roll", "branch", "group", "score", "solved", "time", "tabSwitches",
                            "fullscreenExits"}  # fmt: skip
    text = CC.csv_text(rows)
    lines = text.strip().splitlines()
    assert lines[0].startswith("Rank,Name,Roll number")
    assert "'=HYPERLINK(1)" in text  # formula guard
    assert "9000000000" not in text and "@" not in text
    assert ",15.0," in lines[1]  # 900 seconds as minutes


def test_summary_counts():
    c = contest(status="published", start_at=AT - timedelta(hours=3), end_at=AT - timedelta(hours=1), problems=["a"])
    s = CC.summary(c, AT, 7, S.rank([S.Result("u1", 3, 1, 10)]))
    assert (s["phase"], s["registered"], s["took"], s["problems"], s["minutes"]) == ("ended", 7, 1, 1, 120)
    assert s["formatLabel"] == "Coding"


@pytest.mark.parametrize("reg", [None, {}, {"honesty": {"tab": 3}}, {"honesty": None}])
def test_honesty_counters(reg):
    h = CC.honesty(reg)
    assert set(h) == {"tabSwitches", "fullscreenExits"} and h["fullscreenExits"] == 0
