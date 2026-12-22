"""College placement readiness (Plan C, C1): the score rules, with no database. app/college/readiness.py loads the
records and calls these; the tests run them with made-up data.

Five skills, each 0-100, from records Nm7 already keeps (nothing new is asked of the student):
  aptitude   aptitude practice answers (right the first time 100, right later 50, not yet 0), timed aptitude tests
             (% right), mock company tests (the finished score %), Aptitude course chapter quizzes (best of 5),
             Aptitude Sprint contests and the college's own test hall tests (their aptitude sections; coding and SQL
             sections count for coding and SQL)
  coding     coding practice problems (solved 100, tried 20), Programming basics problems (solved 100, or 60 when the
             solution was opened first; tried 20), DSA course chapter quizzes and coding contests (Weekly Coding
             Contest, Beginner Contest, college contests)
  sql        SQL practice problems (solved 100, tried 20), SQL course chapter quizzes and the SQL Challenge contest
  resume     the resume's ATS check score (the resume shared with the college, else the active one), Job Profile
             completeness (the same 13 checks as the Job Profile page) and the LinkedIn check score (only the score)
  interview  interview practice answers (4 clarity checks of 25: length, structure, a result, few filler words; the Easy
             dashboard's 5 questions count too), skill checks (their score) and interview self-reviews (75 each: the
             student looked back at a real interview). Feedback from companies is never used to lower a score.

nm7 Courses (L4): aptitude, coding and sql also count, for the course of each skill (COURSE_SKILL: SQL -> sql, DSA
and Python basics -> coding, Aptitude -> aptitude), the 6-step lessons' Quiz and Assignment results (source
"course_lessons": one item per lesson however often it was tried, the mean of the Quiz's best score and the
Assignment, passed 100 or the share of its checks that passed) and the course exam (source "course_exams", L3: one
item per course, the best try's score). These are other activities than the chapter quizzes (course_quizzes) and the
lesson points, so nothing is counted twice: the same record read twice gives the same score.

A contest counts as 40 for taking part plus up to 60 by rank (the share of the others who finished behind you), so
taking part is always worth something.

Recency (the "last 60 days count more" rule): every item is weighted by when it happened, RECENT_WEIGHT (1.0) when it
is from the last RECENT_DAYS (60) days, else OLDER_WEIGHT (0.4). State-like things (the resume, the Job Profile, the
LinkedIn score) always count as recent: they are what the student has now.

How one skill is worked out:
  1. each source's score is the recency-weighted average of its items (an item also carries "units": a mock test is
     worth 5 practice answers, a quiz 2 ...; see UNITS)
  2. the sources are combined with fixed weights (SOURCE_WEIGHTS); a source with less than SATURATE recent units of
     activity weighs proportionally less, so one old quiz cannot outweigh a month of practice
  3. a small volume factor: the result is multiplied by VOLUME_FLOOR (0.75) rising to 1.0 once the student has
     FULL_UNITS of recency-weighted activity in that skill (4 x the minimum), so a few lucky answers are not "ready"
     but steady practice is never pulled down far
  Resume skips step 3 (it is a state, not an activity).

Not enough data: a skill shows "Not enough data yet" (score None) until it has MIN_UNITS of activity (all kept history,
not weighted): aptitude 10, coding 5, SQL 5, interview 3. Resume needs an ATS score or a Job Profile with something in
it. Overall is the plain average (equal weights) of the skills that have enough data, and shows "Not enough data yet"
until at least MIN_SKILLS (3) skills have data.

Bands (supportive words, never a rejection): 75+ "Placement ready", 60-74 "On track", 40-59 "Building up", under 40
"Getting started". Nobody is ever labelled harshly or filtered out by a score here.

Points: from the points ledger's per-day rows (app/seek/points.py): all-time total, this week (Monday to today, IST),
the activity streak and "where points came from" (points per source, all time).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from app.seek import points_rules as P

RECENT_DAYS = 60
RECENT_WEIGHT = 1.0
OLDER_WEIGHT = 0.4
SATURATE = 5.0  # recent units after which a source counts with its full weight
VOLUME_FLOOR = 0.75
MIN_SKILLS = 3  # skills with enough data needed for an Overall score
VERSION = 1  # stored on each snapshot: a later change of the rules can tell old snapshots apart

SKILLS = ("aptitude", "coding", "sql", "resume", "interview")
SKILL_NAMES = {"aptitude": "Aptitude", "coding": "Coding", "sql": "SQL", "resume": "Resume", "interview": "Interview"}
MIN_UNITS = {"aptitude": 10, "coding": 5, "sql": 5, "interview": 3}
FULL_UNITS = {k: 4 * v for k, v in MIN_UNITS.items()}

SOURCE_WEIGHTS: dict[str, dict[str, float]] = {
    "aptitude": {"aptitude_practice": 1.0, "aptitude_tests": 1.0, "mock_tests": 1.5, "aptitude_quizzes": 1.0,
                 "aptitude_contests": 1.0, "college_tests": 1.5, "course_lessons": 1.0, "course_exams": 1.5},
    "coding": {"coding_practice": 1.5, "basics_practice": 1.0, "dsa_quizzes": 1.0, "coding_contests": 1.0,
               "college_tests": 1.5, "course_lessons": 1.0, "course_exams": 1.5},
    "sql": {"sql_practice": 1.5, "sql_quizzes": 1.0, "sql_contests": 1.0, "college_tests": 1.5, "course_lessons": 1.0,
            "course_exams": 1.5},
    "resume": {"ats": 2.0, "job_profile": 1.0, "linkedin": 1.0},
    "interview": {"interview_practice": 1.5, "skill_checks": 1.5, "interview_reviews": 0.5},
}  # fmt: skip
UNITS = {"answer": 1.0, "problem": 1.0, "test": 3.0, "mock": 5.0, "quiz": 2.0, "contest": 5.0, "skill_check": 3.0,
         "review": 1.0, "state": 1.0, "college_test": 5.0, "lesson": 2.0, "exam": 5.0}  # fmt: skip
# L4: the readiness skill each nm7 course counts for (courses not here, like Excel or Git, count for no skill)
COURSE_SKILL = {
    "sql": "sql",
    "dsa": "coding",
    "python": "coding",
    "py": "coding",
    "js": "coding",
    "aptitude": "aptitude",
}

SOLVED, TRIED, SAW_SOLUTION = 100.0, 20.0, 60.0
CONTEST_BASE, CONTEST_RANK = 40.0, 60.0
REVIEW_VALUE = 75.0
QUIZ_QUESTIONS = 5

BANDS = ((75, "ready", "Placement ready"), (60, "on_track", "On track"), (40, "building", "Building up"),
         (0, "starting", "Getting started"))  # fmt: skip
NO_DATA = ("no_data", "Not enough data yet")


@dataclass(frozen=True)
class Item:
    """One piece of evidence: a value 0-100, when it happened (None: a state, counts as recent) and its units."""

    value: float
    at: datetime | None = None
    units: float = 1.0


# ---------- weights ----------


def recency_weight(at: datetime | None, now_: datetime) -> float:
    if at is None:
        return RECENT_WEIGHT
    return RECENT_WEIGHT if now_ - at <= timedelta(days=RECENT_DAYS) else OLDER_WEIGHT


def band(score: int | None) -> tuple[str, str]:
    if score is None:
        return NO_DATA
    return next((key, label) for low, key, label in BANDS if score >= low)


def _clip(v: Any) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(100.0, x))


# ---------- one source, one skill, overall ----------


def source_score(items: list[Item], now_: datetime) -> tuple[float | None, float, float]:
    """(the recency-weighted average 0-100 or None, recency-weighted units, raw units)."""
    weight = sum(recency_weight(i.at, now_) * i.units for i in items)
    raw = sum(i.units for i in items)
    if weight <= 0:
        return None, 0.0, raw
    return sum(recency_weight(i.at, now_) * i.units * _clip(i.value) for i in items) / weight, weight, raw


def skill_score(skill: str, sources: dict[str, list[Item]], now_: datetime) -> dict[str, Any]:
    """{key, score (0-100 or None), band, label, units, sources: {source: score}} for one skill."""
    weights = SOURCE_WEIGHTS[skill]
    num = den = units_w = units_raw = 0.0
    per: dict[str, int] = {}
    for src, w in weights.items():
        s, ev, raw = source_score(sources.get(src) or [], now_)
        units_w += ev
        units_raw += raw
        if s is None:
            continue
        per[src] = round(s)
        eff = w if skill == "resume" else w * min(1.0, ev / SATURATE)
        num += eff * s
        den += eff
    if skill == "resume":
        enough = "ats" in per or "job_profile" in per
        score = round(num / den) if enough and den else None
    else:
        enough = units_raw >= MIN_UNITS[skill] and den > 0
        volume = VOLUME_FLOOR + (1 - VOLUME_FLOOR) * min(1.0, units_w / FULL_UNITS[skill])
        score = round(num / den * volume) if enough else None
    key, label = band(score)
    return {"key": skill, "score": score, "band": key, "label": label, "units": round(units_raw, 1), "sources": per}


def overall(skills: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Equal-weight average of the skills with enough data; None until MIN_SKILLS have data."""
    have = [s["score"] for s in skills.values() if s.get("score") is not None]
    score = round(sum(have) / len(have)) if len(have) >= MIN_SKILLS else None
    key, label = band(score)
    return {"score": score, "band": key, "label": label, "skillsWithData": len(have)}


def readiness(inputs: dict[str, dict[str, list[Item]]], now_: datetime) -> dict[str, Any]:
    """{skills: {skill: ...}, overall} from {skill: {source: [Item]}}."""
    skills = {k: skill_score(k, inputs.get(k) or {}, now_) for k in SKILLS}
    return {"skills": skills, "overall": overall(skills)}


# ---------- items from the stored records (plain dicts, as the database returns them) ----------


def _dt(v: Any) -> datetime | None:
    if isinstance(v, datetime):
        return v
    if isinstance(v, int | float) and not isinstance(v, bool) and v > 0:  # epoch milliseconds (interview practice)
        from datetime import UTC

        return datetime.fromtimestamp(v / 1000, UTC)
    return None


def aptitude_answer_value(doc: dict[str, Any]) -> float:
    if not doc.get("solved"):
        return 0.0
    return 100.0 if doc.get("solved_at") and doc.get("solved_at") == doc.get("started_at") else 50.0


def aptitude_answer_items(docs: list[dict[str, Any]]) -> list[Item]:
    return [Item(aptitude_answer_value(d), _dt(d.get("updated_at") or d.get("solved_at") or d.get("started_at")),
                 UNITS["answer"]) for d in docs]  # fmt: skip


def bucket_items(rows: list[dict[str, Any]], now_: datetime) -> list[Item]:
    """Aggregated answers: [{recent: bool, n, sum}] -> one Item per bucket (the average, n units)."""
    out = []
    for r in rows:
        n = float(r.get("n") or 0)
        if n <= 0:
            continue
        at = None if r.get("recent") else now_ - timedelta(days=RECENT_DAYS + 1)
        out.append(Item(float(r.get("sum") or 0) / n, at, n * UNITS["answer"]))
    return out


def aptitude_test_items(docs: list[dict[str, Any]]) -> list[Item]:
    out = []
    for d in docs:
        total = int(d.get("total") or 0)
        if total > 0:
            out.append(Item(100.0 * int(d.get("right") or 0) / total, _dt(d.get("created_at")), UNITS["test"]))
    return out


def mock_items(docs: list[dict[str, Any]]) -> list[Item]:
    out = []
    for d in docs:
        pct = (d.get("summary") or {}).get("pct")
        if d.get("status") == "finished" and isinstance(pct, int | float) and not isinstance(pct, bool):
            out.append(Item(float(pct), _dt(d.get("finished_at") or d.get("created_at")), UNITS["mock"]))
    return out


def college_test_items(docs: list[dict[str, Any]], skill: str) -> list[Item]:
    """College test hall attempts (PR T): the % of the marks in the sections of this skill (quant, logical, verbal,
    data interpretation and technical MCQs count for aptitude; coding and SQL for their own skill), worth a mock
    test."""
    out = []
    for d in docs:
        acc = [0, 0]
        for s in (d.get("result") or {}).get("sections") or []:
            if s.get("skill") == skill:
                acc[0] += int(s.get("score") or 0)
                acc[1] += int(s.get("max") or 0)
        if acc[1] > 0:
            out.append(Item(100.0 * acc[0] / acc[1], _dt(d.get("finished_at")), UNITS["college_test"]))
    return out


def quiz_items(docs: list[dict[str, Any]], course: str) -> list[Item]:
    return [Item(100.0 * int(d.get("best") or 0) / QUIZ_QUESTIONS, _dt(d.get("updated_at") or d.get("created_at")),
                 UNITS["quiz"]) for d in docs if d.get("course") == course]  # fmt: skip


def _course(lesson: str) -> str:
    return str(lesson or "").split("-", 1)[0]


def lesson_step_value(doc: dict[str, Any]) -> float | None:
    """One 6-step lesson record (lesson_steps): the mean of the Quiz (best right / questions) and the Assignment
    (passed: 100, else the share of the last try's checks that passed) it has; None when it has neither."""
    parts = []
    q = doc.get("quiz") or {}
    if q and int(q.get("tries") or 0) > 0:
        total = len(q.get("last") or []) or QUIZ_QUESTIONS
        parts.append(100.0 * min(int(q.get("best") or 0), total) / total)
    a = doc.get("assignment") or {}
    if a and int(a.get("tries") or 0) > 0:
        res = list(a.get("results") or [])
        share = 100.0 * sum(1 for x in res if x is True) / len(res) if res else 0.0
        parts.append(100.0 if a.get("passed") else share)
    return sum(parts) / len(parts) if parts else None


def lesson_step_items(docs: list[dict[str, Any]], skill: str) -> list[Item]:
    """The 6-step lessons of the courses that count for this skill: one item per lesson (a record read twice still
    counts once)."""
    by: dict[str, dict[str, Any]] = {}
    for d in docs:
        lesson = str(d.get("lesson") or "")
        if lesson and COURSE_SKILL.get(d.get("course") or _course(lesson)) == skill:
            by[lesson] = d
    out = []
    for _, d in sorted(by.items()):
        v = lesson_step_value(d)
        if v is not None:
            out.append(Item(v, _dt(d.get("updated_at") or d.get("created_at")), UNITS["lesson"]))
    return out


def exam_items(results: list[dict[str, Any]], skill: str) -> list[Item]:
    """Course exams (L3, read through app/college/course_rules.exam_result): one item per course, the best try's
    score (a try read twice, or many tries, still count once)."""
    best: dict[str, dict[str, Any]] = {}
    for r in results:
        c = r.get("course") or ""
        if COURSE_SKILL.get(c) != skill or not isinstance(r.get("pct"), int | float):
            continue
        if c not in best or r["pct"] > best[c]["pct"]:
            best[c] = r
    return [Item(float(r["pct"]), _dt(r.get("at")), UNITS["exam"]) for _, r in sorted(best.items())]


def problem_value(doc: dict[str, Any], kind: str) -> float:
    if doc.get("solved_at"):
        return SAW_SOLUTION if kind == "basics" and doc.get("saw_solution_at") else SOLVED
    return TRIED


def problem_items(docs: list[dict[str, Any]], kinds: dict[str, str], kind: str) -> list[Item]:
    """Practice problems of one kind ("coding", "sql", "basics"); `kinds` maps a problem id to its kind."""
    return [Item(problem_value(d, kind), _dt(d.get("solved_at") or d.get("updated_at") or d.get("started_at")),
                 UNITS["problem"]) for d in docs if kinds.get(d.get("pid") or "") == kind]  # fmt: skip


def contest_skill(contest: dict[str, Any]) -> str:
    """The skill a contest counts for, from the problem source it stores (else its kind)."""
    src = contest.get("source") or {"sql": "sql", "aptitude": "aptitude", "beginner": "basics"}.get(
        contest.get("kind") or "", "coding"
    )
    return {"sql": "sql", "aptitude": "aptitude"}.get(src, "coding")


def contest_value(rank: Any, ranked: Any) -> float:
    try:
        r, n = int(rank), int(ranked)
    except (TypeError, ValueError):
        return CONTEST_BASE
    if r < 1 or n < 1:
        return CONTEST_BASE
    behind = (n - r) / (n - 1) if n > 1 else 1.0  # the share of the others who finished behind you
    return CONTEST_BASE + CONTEST_RANK * max(0.0, min(1.0, behind))


def contest_items(entries: list[dict[str, Any]], contests: dict[str, dict[str, Any]], skill: str) -> list[Item]:
    out = []
    for e in entries:
        c = contests.get(e.get("contest_id") or "")
        if not c or e.get("disqualified") or contest_skill(c) != skill:
            continue
        out.append(Item(contest_value(e.get("rank"), c.get("ranked")), _dt(e.get("created_at")), UNITS["contest"]))
    return out


def answer_quality(fb: dict[str, Any] | None) -> float:
    """Interview practice clarity feedback (app/jobsearch/interview.py feedback) -> 0-100 in 4 checks of 25."""
    fb = fb or {}
    good = 0
    good += "a good length" in str(fb.get("length") or "")
    good += str(fb.get("structure") or "").startswith(("Good STAR", "Clear"))
    good += str(fb.get("result") or "").startswith("You gave")
    fillers = fb.get("fillers")
    few = sum(int(v or 0) for v in fillers.values()) <= 2 if isinstance(fillers, dict) else (
        str(fb.get("filler") or "").startswith("No filler"))  # fmt: skip
    good += bool(few)
    return 25.0 * good


def easy_answer_value(entry: dict[str, Any]) -> float:
    """The Easy dashboard's practice answers keep only the word count: a good length 70, else 45."""
    words = int((entry or {}).get("words") or 0)
    return 70.0 if 40 <= words <= 200 else 45.0


def interview_items(matches: list[dict[str, Any]], user: dict[str, Any] | None) -> list[Item]:
    out = []
    for m in matches:
        for entry in ((m.get("interview") or {}).get("practised") or {}).values():
            if isinstance(entry, dict):
                out.append(Item(answer_quality(entry.get("feedback")), _dt(entry.get("at")), UNITS["answer"]))
    for entry in (((user or {}).get("simple") or {}).get("practised") or {}).values():
        if isinstance(entry, dict):
            out.append(Item(easy_answer_value(entry), _dt(entry.get("at")), UNITS["answer"]))
    return out


def skill_check_items(docs: list[dict[str, Any]]) -> list[Item]:
    return [Item(_clip(d.get("score")), _dt(d.get("submitted_at")), UNITS["skill_check"])
            for d in docs if d.get("submitted_at")]  # fmt: skip


def review_items(docs: list[dict[str, Any]]) -> list[Item]:
    return [Item(REVIEW_VALUE, _dt(d.get("at") or d.get("created_at")), UNITS["review"]) for d in docs]


# The Job Profile page's 13 checks (frontend lib/jobProfile.js CHECKS), on the stored Job Profile data.
def _s(v: Any) -> str:
    return str(v or "").strip()


def _list(d: dict[str, Any], k: str) -> list[dict[str, Any]]:
    return [x for x in (d.get(k) or []) if isinstance(x, dict)]


def profile_pct(data: dict[str, Any] | None) -> int | None:
    """Job Profile completeness 0-100, or None when the Job Profile is empty (nothing to judge)."""
    d = data or {}
    p = d.get("personal") or {}
    links = d.get("links") or {}
    skills = [x.strip() for g in _list(d, "skillGroups") for x in _s(g.get("value")).split(",") if x.strip()]
    checks = [
        _s(p.get("name")), _s(p.get("headline")), _s(p.get("email")), _s(p.get("phone")), _s(p.get("location")),
        _s(links.get("linkedin")),
        any(len(_s(x.get("text"))) > 40 for x in _list(d, "summaries")),
        any(x.get("company") or x.get("role") for x in _list(d, "exp") + _list(d, "intern")),
        any(x.get("title") for x in _list(d, "proj")),
        any(x.get("institution") or x.get("degree") for x in _list(d, "edu")),
        len(skills) >= 5,
        any(x.get("name") for x in _list(d, "certs")) or any(x.get("title") for x in _list(d, "ach")),
        any(x.get("name") for x in _list(d, "langs")),
    ]  # fmt: skip
    done = sum(bool(c) for c in checks)
    has_more = any(bool(c) for c in checks[1:])  # more than a name copied from the account
    return round(100 * done / len(checks)) if has_more else None


def resume_items(ats: int | None, profile: int | None, linkedin: int | None) -> dict[str, list[Item]]:
    out: dict[str, list[Item]] = {}
    if ats is not None:
        out["ats"] = [Item(float(ats), None, UNITS["state"])]
    if profile is not None:
        out["job_profile"] = [Item(float(profile), None, UNITS["state"])]
    if linkedin is not None:
        out["linkedin"] = [Item(float(linkedin), None, UNITS["state"])]
    return out


# ---------- points ----------


def points_summary(rows: dict[str, dict[str, Any]], today: str) -> dict[str, Any]:
    """{total, week, streak, bestStreak, sources: {source: points}} from {IST day: {points, count, p}}."""
    st = P.stats(rows, today)
    sources: dict[str, int] = {}
    for r in rows.values():
        for s, v in (r.get("p") or {}).items():
            if int(v or 0):
                sources[s] = sources.get(s, 0) + int(v)
    return {"total": st["total"], "week": st["week"], "streak": st["currentStreak"], "bestStreak": st["bestStreak"],
            "sources": dict(sorted(sources.items(), key=lambda kv: (-kv[1], kv[0])))}  # fmt: skip


# ---------- privacy: who a college may ever see ----------


def consenting(memberships: list[dict[str, Any]], users: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """The college Dashboard's rule (app/orgs/placement.py students and app/college/practice_rules.consented): active
    members who agreed to share (left, not consenting and rejected members never), one per person, and only while the
    account is there and not disabled."""
    from app.college.practice_rules import consented

    return [m for m in consented(memberships) if m["user_id"] in users and not users[m["user_id"]].get("disabled_at")]


# ---------- what is stored and shown ----------


def snapshot_doc(uid: str, day: str, res: dict[str, Any], at: datetime) -> dict[str, Any]:
    """One stored daily snapshot (collection readiness_days, _id = user:day)."""
    sk = res["skills"]
    pts = res["points"]
    return {
        "_id": f"{uid}:{day}",
        "user_id": uid,
        "day": day,
        "scores": {k: sk[k]["score"] for k in SKILLS},
        "overall": res["overall"]["score"],
        "points": {"total": pts["total"], "week": pts["week"]},
        "streak": pts["streak"],
        "sources": dict(pts["sources"]),
        "version": VERSION,
        "created_at": at,
    }


def view(res: dict[str, Any]) -> dict[str, Any]:
    """The JSON the student's card shows (and, in later PRs, what the college sees for this student)."""
    sk = res["skills"]
    pts = res["points"]
    return {
        "skills": [
            {"key": k, "name": SKILL_NAMES[k], "score": sk[k]["score"], "band": sk[k]["band"], "label": sk[k]["label"]}
            for k in SKILLS
        ],  # fmt: skip
        "overall": {k: res["overall"][k] for k in ("score", "band", "label")},
        "points": {"total": pts["total"], "week": pts["week"]},
        "streak": {"current": pts["streak"], "best": pts.get("bestStreak", 0)},
        "sources": [{"source": s, "points": v} for s, v in pts["sources"].items()],
    }


def snapshot_view(doc: dict[str, Any]) -> dict[str, Any]:
    """A stored snapshot in the same shape as view() (bands worked out again from the scores)."""
    scores = doc.get("scores") or {}
    skills = []
    for k in SKILLS:
        b, label = band(scores.get(k))
        skills.append({"key": k, "name": SKILL_NAMES[k], "score": scores.get(k), "band": b, "label": label})
    ob, ol = band(doc.get("overall"))
    pts = doc.get("points") or {}
    return {
        "day": doc.get("day"),
        "skills": skills,
        "overall": {"score": doc.get("overall"), "band": ob, "label": ol},
        "points": {"total": int(pts.get("total") or 0), "week": int(pts.get("week") or 0)},
        "streak": {"current": int(doc.get("streak") or 0)},
        "sources": [{"source": s, "points": v} for s, v in (doc.get("sources") or {}).items()],
    }


RULES = {
    "recentDays": RECENT_DAYS,
    "recentWeight": RECENT_WEIGHT,
    "olderWeight": OLDER_WEIGHT,
    "minUnits": MIN_UNITS,
    "minSkills": MIN_SKILLS,
    "bands": [{"from": low, "band": key, "label": label} for low, key, label in BANDS],
}
