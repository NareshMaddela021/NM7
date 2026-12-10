"""College placement readiness (Plan C, C1): the score rules with no database (`pytest --noconftest` runs them).
Bands, the 60-day recency weighting, "Not enough data yet", Overall, the items read from each kind of record, points,
the consent filter and the stored snapshot. Made-up data only."""

from datetime import UTC, datetime, timedelta

from app.college import readiness_rules as R
from app.college.readiness_rules import Item

NOW = datetime(2026, 12, 10, 6, 0, tzinfo=UTC)
RECENT = NOW - timedelta(days=5)
OLD = NOW - timedelta(days=200)


def items(value, n, at=RECENT, units=1.0):
    return [Item(value, at, units) for _ in range(n)]


# ---------- bands ----------


def test_bands_are_supportive_words():
    assert R.band(None) == ("no_data", "Not enough data yet")
    assert R.band(0) == ("starting", "Getting started")
    assert R.band(39) == ("starting", "Getting started")
    assert R.band(40) == ("building", "Building up")
    assert R.band(59) == ("building", "Building up")
    assert R.band(60) == ("on_track", "On track")
    assert R.band(79) == ("on_track", "On track")
    assert R.band(80) == ("ready", "Placement ready")
    assert R.band(100) == ("ready", "Placement ready")
    words = " ".join(label for _, _, label in R.BANDS).lower()
    for harsh in ("fail", "reject", "poor", "weak", "bad", "not ready"):
        assert harsh not in words


# ---------- recency ----------


def test_recent_items_weigh_more_than_older_ones():
    assert R.recency_weight(RECENT, NOW) == R.RECENT_WEIGHT == 1.0
    assert R.recency_weight(NOW - timedelta(days=60), NOW) == 1.0  # day 60 still counts as recent
    assert R.recency_weight(NOW - timedelta(days=61), NOW) == R.OLDER_WEIGHT == 0.4
    assert R.recency_weight(None, NOW) == 1.0  # a state (the resume) is what the student has now
    # 10 old answers all wrong, 10 recent answers all right: the recent ones pull the average to 100 / 1.4 = 71
    s, weighted, raw = R.source_score(items(0, 10, OLD) + items(100, 10, RECENT), NOW)
    assert round(s) == 71 and raw == 20 and round(weighted, 1) == 14.0
    # the other way round: improving recently beats the same answers long ago
    s2, _, _ = R.source_score(items(100, 10, OLD) + items(0, 10, RECENT), NOW)
    assert round(s2) == 29


def test_a_skill_with_only_old_activity_scores_lower_than_the_same_activity_recently():
    recent = R.skill_score("coding", {"coding_practice": items(100, 20, RECENT)}, NOW)
    old = R.skill_score("coding", {"coding_practice": items(100, 20, OLD)}, NOW)
    assert recent["score"] == 100  # 20 recent units = FULL_UNITS: no volume discount
    assert old["score"] is not None and old["score"] < recent["score"]


# ---------- not enough data ----------


def test_not_enough_data_until_the_minimum_activity():
    for skill, src in (("aptitude", "aptitude_practice"), ("coding", "coding_practice"), ("sql", "sql_practice"),
                       ("interview", "interview_practice")):  # fmt: skip
        need = R.MIN_UNITS[skill]
        low = R.skill_score(skill, {src: items(90, need - 1)}, NOW)
        assert low["score"] is None and low["band"] == "no_data" and low["label"] == "Not enough data yet", skill
        ok = R.skill_score(skill, {src: items(90, need)}, NOW)
        assert ok["score"] is not None, skill
    assert R.MIN_UNITS == {"aptitude": 10, "coding": 5, "sql": 5, "interview": 3}
    # a mock test is worth 5 answers: two of them are enough for aptitude
    assert (
        R.skill_score(
            "aptitude",
            {"mock_tests": R.mock_items([{"status": "finished", "summary": {"pct": 70}, "finished_at": RECENT}] * 2)},
            NOW,
        )["score"]
        is not None
    )
    assert R.skill_score("aptitude", {}, NOW)["score"] is None


def test_resume_needs_an_ats_score_or_a_job_profile():
    assert R.skill_score("resume", {}, NOW)["score"] is None
    assert R.skill_score("resume", R.resume_items(None, None, 80), NOW)["score"] is None  # LinkedIn alone isn't enough
    assert R.skill_score("resume", R.resume_items(70, None, None), NOW)["score"] == 70
    # ATS x2, Job Profile x1, LinkedIn x1, no volume factor
    assert R.skill_score("resume", R.resume_items(80, 40, 60), NOW)["score"] == round((160 + 40 + 60) / 4)


def test_volume_factor_keeps_a_few_lucky_answers_from_reading_as_ready():
    few = R.skill_score("sql", {"sql_practice": items(100, 5)}, NOW)  # the minimum
    many = R.skill_score("sql", {"sql_practice": items(100, 20)}, NOW)
    assert many["score"] == 100
    assert few["score"] == round(100 * (0.75 + 0.25 * 5 / 20))  # 81
    assert few["score"] >= 75  # never pulled down far


def test_sources_combine_with_their_weights_and_a_thin_source_counts_less():
    # 20 recent coding problems all solved (weight 1.5) + one DSA quiz at 40% (weight 1.0 x 2 units / 5)
    s = R.skill_score(
        "coding",
        {
            "coding_practice": items(100, 20),
            "dsa_quizzes": R.quiz_items([{"course": "dsa", "best": 2, "updated_at": RECENT}], "dsa"),
        },
        NOW,
    )
    expect = (1.5 * 100 + 0.4 * 40) / (1.5 + 0.4)
    assert s["score"] == round(expect) and s["sources"] == {"coding_practice": 100, "dsa_quizzes": 40}


# ---------- overall ----------


def test_overall_is_the_equal_average_of_skills_with_data():
    skills = {k: {"score": v} for k, v in {"aptitude": 80, "coding": 60, "sql": None, "resume": 70,
                                            "interview": None}.items()}  # fmt: skip
    o = R.overall(skills)
    assert o["score"] == 70 and o["band"] == "on_track" and o["skillsWithData"] == 3
    two = {**skills, "resume": {"score": None}}
    assert R.overall(two)["score"] is None and R.overall(two)["label"] == "Not enough data yet"
    assert R.MIN_SKILLS == 3


def test_readiness_puts_it_together():
    ins = {
        "aptitude": {"aptitude_practice": items(90, 40)},  # FULL_UNITS: no volume discount
        "coding": {"coding_practice": items(100, 25)},
        "sql": {"sql_practice": items(20, 2)},  # too little
        "resume": R.resume_items(85, None, None),
        "interview": {},
    }
    r = R.readiness(ins, NOW)
    assert [r["skills"][k]["score"] for k in R.SKILLS] == [90, 100, None, 85, None]
    assert r["overall"]["score"] == round((90 + 100 + 85) / 3) and r["overall"]["band"] == "ready"


# ---------- items from records ----------


def test_items_from_each_kind_of_record():
    a = R.aptitude_answer_items([
        {"solved": True, "started_at": RECENT, "solved_at": RECENT, "updated_at": RECENT},
        {"solved": True, "started_at": OLD, "solved_at": RECENT, "updated_at": RECENT},
        {"solved": False, "started_at": RECENT, "updated_at": RECENT},
    ])  # fmt: skip
    assert [i.value for i in a] == [100, 50, 0]
    b = R.bucket_items([{"recent": True, "n": 4, "sum": 300}, {"recent": False, "n": 2, "sum": 100},
                        {"recent": True, "n": 0, "sum": 0}], NOW)  # fmt: skip
    assert [(i.value, i.units, i.at is None) for i in b] == [(75, 4, True), (50, 2, False)]
    assert R.recency_weight(b[1].at, NOW) == R.OLDER_WEIGHT
    assert [i.value for i in R.aptitude_test_items([{"right": 6, "total": 8, "created_at": RECENT},
                                                    {"right": 0, "total": 0}])] == [75]  # fmt: skip
    m = R.mock_items(
        [
            {"status": "finished", "summary": {"pct": 64.5}, "finished_at": RECENT},
            {"status": "started", "summary": {"pct": 90}},
            {"status": "finished", "summary": {"pct": True}},
        ]
    )
    assert [(i.value, i.units) for i in m] == [(64.5, 5)]
    q = R.quiz_items([{"course": "sql", "best": 4, "updated_at": RECENT}, {"course": "excel", "best": 5}], "sql")
    assert [(i.value, i.units) for i in q] == [(80, 2)]
    kinds = {"c1": "coding", "s1": "sql", "b1": "basics", "b2": "basics"}
    docs = [
        {"pid": "c1", "solved_at": RECENT},
        {"pid": "s1"},
        {"pid": "b1", "solved_at": RECENT, "saw_solution_at": OLD},
        {"pid": "b2", "solved_at": RECENT},
        {"pid": "unknown", "solved_at": RECENT},
    ]
    assert [i.value for i in R.problem_items(docs, kinds, "coding")] == [100]
    assert [i.value for i in R.problem_items(docs, kinds, "sql")] == [20]  # tried, not solved yet
    assert [i.value for i in R.problem_items(docs, kinds, "basics")] == [60, 100]
    checks = R.skill_check_items([{"score": 80, "submitted_at": RECENT}, {"score": 99, "submitted_at": None}])
    assert [(i.value, i.units) for i in checks] == [(80, 3)]
    assert [i.value for i in R.review_items([{"at": RECENT}])] == [75]


def test_contests_count_for_their_skill_and_taking_part_is_worth_something():
    contests = {"w1": {"kind": "coding", "ranked": 101}, "s1": {"kind": "sql", "ranked": 10},
                "a1": {"kind": "aptitude", "ranked": 5}, "b1": {"kind": "beginner", "ranked": 3},
                "c1": {"kind": "college", "source": "sql", "ranked": 4}}  # fmt: skip
    assert R.contest_skill(contests["b1"]) == "coding" and R.contest_skill(contests["c1"]) == "sql"
    assert R.contest_value(1, 101) == 100 and R.contest_value(101, 101) == 40 and R.contest_value(None, 5) == 40
    assert R.contest_value(1, 1) == 100
    entries = [{"contest_id": c, "rank": 1, "created_at": RECENT} for c in contests] + [
        {"contest_id": "w1", "rank": 2, "disqualified": True},
        {"contest_id": "gone", "rank": 1},
    ]
    assert len(R.contest_items(entries, contests, "coding")) == 2
    assert len(R.contest_items(entries, contests, "sql")) == 2
    assert len(R.contest_items(entries, contests, "aptitude")) == 1


def test_interview_practice_quality_from_the_clarity_feedback():
    good = {
        "length": "About 60 seconds (150 words): a good length.",
        "structure": "Good STAR shape: ...",
        "result": "You gave a number or a result. Good.",
        "fillers": {},
        "filler": "No filler words. Good.",
    }
    assert R.answer_quality(good) == 100
    weak = {
        "length": "a bit short",
        "structure": "Use STAR. Missing: result.",
        "result": "No result or number yet.",
        "fillers": {"um": 3},
    }
    assert R.answer_quality(weak) == 0
    assert R.answer_quality(None) == 0  # no feedback, nothing to credit
    ms = int(RECENT.timestamp() * 1000)
    matches = [{"interview": {"practised": {"q1": {"at": ms, "feedback": good}}}}]
    user = {"simple": {"practised": {"q1": {"at": RECENT, "words": 90}, "q2": {"at": RECENT, "words": 5}}}}
    its = R.interview_items(matches, user)
    assert [i.value for i in its] == [100, 70, 45]
    assert its[0].at is not None and abs((its[0].at - RECENT).total_seconds()) < 1


def test_job_profile_completeness_matches_the_profile_page_checks():
    assert R.profile_pct(None) is None and R.profile_pct({"personal": {"name": "Asha"}}) is None
    full = {
        "personal": {"name": "A", "headline": "Data analyst", "email": "a@example.com", "phone": "1", "location": "X"},
        "links": {"linkedin": "linkedin.com/in/a"},
        "summaries": [{"text": "x" * 41}], "exp": [{"company": "C"}], "intern": [], "proj": [{"title": "P"}],
        "edu": [{"degree": "B.Tech"}], "skillGroups": [{"value": "a, b, c, d, e"}], "certs": [{"name": "Z"}],
        "ach": [], "langs": [{"name": "Telugu"}],
    }  # fmt: skip
    assert R.profile_pct(full) == 100
    assert R.profile_pct({**full, "langs": [], "links": {}}) == round(100 * 11 / 13)


# ---------- points ----------


def test_points_streak_and_where_points_came_from():
    today = "2026-12-10"  # a Thursday
    rows = {
        "2026-12-10": {"points": 30, "count": 2, "p": {"coding": 20, "mcq": 10}},
        "2026-12-09": {"points": 15, "count": 1, "p": {"daily": 15}},
        "2026-12-07": {"points": 10, "count": 1, "p": {"coding": 10}},  # Monday: still this week
        "2026-12-01": {"points": 100, "count": 1, "p": {"mock": 100}},
    }
    s = R.points_summary(rows, today)
    assert s["total"] == 155 and s["week"] == 55 and s["streak"] == 2
    assert list(s["sources"].items()) == [("mock", 100), ("coding", 30), ("daily", 15), ("mcq", 10)]
    assert R.points_summary({}, today) == {"total": 0, "week": 0, "streak": 0, "bestStreak": 0, "sources": {}}


# ---------- privacy ----------


def test_only_active_consenting_members_with_an_account_are_kept():
    ms_ = [
        {"_id": "m1", "user_id": "u1", "left_at": None, "consent": {"given": True}, "approval": "approved"},
        {"_id": "m2", "user_id": "u2", "left_at": None, "consent": {"given": False}},  # stopped sharing
        {"_id": "m3", "user_id": "u3", "left_at": NOW, "consent": {"given": True}},  # left
        {"_id": "m4", "user_id": "u4", "left_at": None, "consent": {"given": True}, "approval": "rejected"},
        {"_id": "m5", "user_id": "u5", "left_at": None, "consent": {"given": True}, "approval": "pending"},
        {"_id": "m6", "user_id": "u6", "left_at": None, "consent": {"given": True}},  # disabled account
        {"_id": "m7", "user_id": "u7", "left_at": None, "consent": {"given": True}},  # no account any more
        {"_id": "m8", "user_id": "u1", "left_at": None, "consent": {"given": True}},  # second group: once
        {"_id": "m9", "user_id": "u9", "left_at": None},  # never asked
    ]
    users = {u: {} for u in ("u1", "u2", "u3", "u4", "u5", "u9")} | {"u6": {"disabled_at": NOW}}
    assert [m["_id"] for m in R.consenting(ms_, users)] == ["m1", "m5"]


# ---------- stored and shown ----------


def _result():
    ins = {"aptitude": {"aptitude_practice": items(70, 12)}, "coding": {"coding_practice": items(100, 20)},
           "resume": R.resume_items(64, None, None)}  # fmt: skip
    pts = R.points_summary({"2026-12-10": {"points": 40, "count": 3, "p": {"coding": 40}}}, "2026-12-10")
    return {**R.readiness(ins, NOW), "points": pts}


def test_snapshot_doc_and_views_agree():
    res = _result()
    doc = R.snapshot_doc("u1", "2026-12-10", res, NOW)
    assert doc["_id"] == "u1:2026-12-10" and doc["user_id"] == "u1" and doc["day"] == "2026-12-10"
    assert set(doc["scores"]) == set(R.SKILLS) and doc["scores"]["sql"] is None
    assert doc["points"] == {"total": 40, "week": 40} and doc["streak"] == 1 and doc["sources"] == {"coding": 40}
    assert doc["version"] == R.VERSION and doc["created_at"] == NOW
    assert "org_id" not in doc  # who may see it is decided when it is read
    live, stored = R.view(res), R.snapshot_view(doc)
    assert live["skills"] == stored["skills"] and live["overall"] == stored["overall"]
    assert live["points"] == stored["points"] and live["sources"] == stored["sources"] == [
        {"source": "coding", "points": 40}
    ]
    assert [s["name"] for s in live["skills"]] == ["Aptitude", "Coding", "SQL", "Resume", "Interview"]
