"""College contests (C4, Campus plan; the `college_contests` feature): the rules with no database. A coordinator of
a college makes a contest for that college's students only. app/college/contests.py checks who may act, loads the
records and writes the Activity log; the tests run these rules with fake data.

The kind: "college" (audience "college", no schedule: always made by hand, so the automation pass never creates
one). Its format is picked per contest from the kinds the core has registered whose problem source exists
(`formats()`): "coding" now; the Aptitude Sprint and the SQL Challenge (C2) appear by themselves once they register.
The contest stores the format's kind key, its source and its scoring rule, so the core rules (phases, the server's
timer, hidden-until-start, scoring and ties) work on it unchanged.

Activity points: none (Kind.activity False, so C1's Kind.points_for gives 0 when C1's finalise makes the results
final). Never rated (extra["rated"] False, so Kind.rated is False). The core allows "the core rules, or fewer"; the
safest is fewer, here zero, because a coordinator writes the problems and picks the field (one college, often
small), and may reuse past nm7 problems whose solutions are public, so a college contest is easy to farm. Taking part
still counts for the college's own results page.

Who may take part (`eligible`): an active member of THAT college who agreed to share with it (consent given, not
left, not rejected) and whose college membership is verified (college email or the college's current code, or
verified by the college). A contest limited to some groups (made by a coordinator limited to those groups) is only
for members of those groups. The server checks this on every student request; nobody else sees the contest at all
(404, like a contest that doesn't exist).

The problem pool (`pool_contest_ok`): the contest's own new problems (written by the coordinator, through the same
publish gate: every reference solution must pass every test), and/or copies of past nm7 contest problems, only from
contests whose results are FINAL (never an upcoming, live or just-ended contest, so a hidden problem can never leak
through the pool) and never from another college's contest. Copies are made on the server: the hidden tests are
copied with the problem but never shown, not even to the coordinator.

Limits: MIN_MINUTES to MAX_MINUTES long; starts at least MIN_LEAD after publishing (so students can register) and
at most MAX_AHEAD ahead; MIN_PROBLEMS to MAX_PROBLEMS problems; at most MAX_OPEN drafts and upcoming contests per
college at a time.
"""

import re
from datetime import datetime, timedelta
from typing import Any

from app.contests import kinds as K
from app.contests import rules as RU
from app.contests import sources as SR
from app.contests.schedule import utc

KEY = "college"
MIN_MINUTES = 30
MAX_MINUTES = 180
MIN_LEAD = timedelta(minutes=30)  # a published contest starts at least this long after publishing
MAX_AHEAD = timedelta(days=180)
MIN_PROBLEMS = 1
MAX_PROBLEMS = 8
MAX_OPEN = 20  # drafts + upcoming per college
MAX_TITLE = 80
HONESTY_MAX = 1000  # tab switches / full-screen exits counted per person (more is shown as this)
VERIFIED = "verified"  # app/college/joinrules.VERIFIED (not imported here so the rules stay database free)
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# The format's name for coordinators, by problem source (the kind's label is used for anything new)
FORMAT_LABEL = {"coding": "Coding", "aptitude": "Aptitude", "sql": "SQL", "basics": "Programming basics"}
# Sources whose problems a coordinator can write in the college portal (others: from the pool only, for now)
WRITABLE = frozenset({"coding"})

TEXT = {
    "title": f"Give the contest a title (at most {MAX_TITLE} characters).",
    "format": "Pick a format from the list.",
    "when": "Pick a date and a start time (IST).",
    "past": "The start time must be in the future.",
    "lead": "A published contest must start at least 30 minutes from now, so students can register.",
    "ahead": "Pick a start within the next 6 months.",
    "minutes": f"The contest must last {MIN_MINUTES} to {MAX_MINUTES} minutes.",
    "problems": f"Add {MIN_PROBLEMS} to {MAX_PROBLEMS} problems.",
    "not_draft": "This contest is published, so it can't be changed.",
    "open": f"Your college already has {MAX_OPEN} draft or upcoming contests. Publish or delete one first.",
    "pool": "That problem isn't in the pool. Only problems from finished nm7 contests can be reused.",
    "source": "That problem is for a different format.",
    "writable": "New problems of this format can't be written here yet. Pick them from past nm7 contests.",
    "duplicate": "That problem is already in this contest.",
}


def _college_title(day: str) -> str:
    return f"College contest, {day}"


COLLEGE = K.register(
    K.Kind(
        key=KEY,
        label="College contest",
        source="coding",  # the default format; each contest stores the format it was made with
        scoring="solved_time",
        schedule=None,  # made by hand only: never by the automation pass
        minutes=90,
        problems=4,
        activity=False,  # no activity points (see the module notes)
        audience="college",
        title=_college_title,
        # never rated (a rating PR skips it: Kind.rated); the student pages and reminder emails link here
        extra={"rated": False, "path": "/me/practice/college-contests"},
    )
)


def formats() -> list[dict[str, Any]]:
    """The formats a coordinator may pick: every registered kind (but college contests themselves) whose problem
    source is registered, one per source, in registration order."""
    out, seen = [], set()
    for k in K.KINDS.values():
        if k.key == KEY or k.source in seen or k.source not in SR.SOURCES:
            continue
        seen.add(k.source)
        out.append({"key": k.key, "label": FORMAT_LABEL.get(k.source, k.label), "source": k.source,
                    "scoring": k.scoring, "minutes": max(MIN_MINUTES, min(MAX_MINUTES, k.minutes)),
                    "writable": k.source in WRITABLE})  # fmt: skip
    return out


def format_of(key: str | None) -> dict[str, Any] | None:
    return next((f for f in formats() if f["key"] == key), None)


def settings_problems(title: str, fmt: str | None, start: datetime | None, minutes: int, at: datetime) -> list[str]:
    """What stops these settings being saved (TEXT keys; empty when fine)."""
    out = []
    if not 1 <= len((title or "").strip()) <= MAX_TITLE:
        out.append("title")
    if not format_of(fmt):
        out.append("format")
    if start is None:
        out.append("when")
    elif utc(start) <= utc(at):
        out.append("past")
    elif utc(start) > utc(at) + MAX_AHEAD:
        out.append("ahead")
    if not isinstance(minutes, int) or not MIN_MINUTES <= minutes <= MAX_MINUTES:
        out.append("minutes")
    return out


def publish_problems(c: dict[str, Any], problems: list[dict[str, Any]], at: datetime) -> list[str]:
    """What stops publishing, before the reference solutions are run (TEXT keys or a problem's own check lines)."""
    out = []
    if c.get("status") != "draft":
        return ["not_draft"]
    if utc(c["start_at"]) < utc(at) + MIN_LEAD:
        out.append("lead")
    if not MIN_PROBLEMS <= len(problems) <= MAX_PROBLEMS:
        out.append("problems")
    if any(p.get("source") != c.get("source") for p in problems):
        out.append("source")
    return out


def problem_checks(problems: list[dict[str, Any]]) -> dict[str, list[str]]:
    """{problem id: the source's check lines} for problems that can't be published as they are."""
    out = {}
    for p in problems:
        lines = SR.get(p.get("source") or "coding").check(p)
        if lines:
            out[p["_id"]] = lines
    return out


def is_college(c: dict[str, Any] | None) -> bool:
    return bool(c) and (c.get("kind") == KEY or bool(c.get("org_id")))


def pool_contest_ok(c: dict[str, Any] | None, at: datetime) -> bool:
    """A contest whose problems may be reused: an nm7 contest (not a college's) with FINAL results that has ended."""
    if not c or is_college(c) or not RU.is_public(c):  # a public nm7 kind, no org_id (C1's rules.is_public)
        return False
    return RU.phase(c, at) == "final" and utc(c["end_at"]) <= utc(at)


def eligible(memberships: list[dict[str, Any]], org_id: str, group_ids: list[str] | None = None) -> bool:
    """Whether someone with these memberships may see and take part in a contest of org_id (optionally limited to
    some groups): an active, consenting, verified member of that college."""
    for m in memberships:
        if m.get("org_id") != org_id or m.get("left_at") is not None:
            continue
        if not (m.get("consent") or {}).get("given") or m.get("approval") == "rejected":
            continue
        if (m.get("college") or {}).get("status") != VERIFIED:
            continue
        if group_ids is not None and m.get("group_id") not in group_ids:
            continue
        return True
    return False


def visible_to_staff(c: dict[str, Any], group_ids: list[str] | None) -> bool:
    """A coordinator limited to some groups sees only the contests limited to those groups."""
    if group_ids is None:
        return True
    cg = c.get("group_ids")
    return cg is not None and set(cg) <= set(group_ids)


def _case(t: dict[str, Any]) -> dict[str, str]:
    return {"stdin": t.get("stdin") or "", "expected": t.get("expected") or ""}


def staff_problem(p: dict[str, Any], i: int) -> dict[str, Any]:
    """A problem as the coordinator sees it in the editor. Written problems: everything they wrote. Copies of past
    nm7 problems: the statement, samples and solutions, and only the NUMBER of hidden tests."""
    src = SR.get(p.get("source") or "coding")
    copied = bool(p.get("copied_from"))
    base = {"id": p["_id"], "letter": RU.letter(i), "level": p.get("level"), "points": int(p.get("points") or 0),
            "source": p.get("source"), "copied": copied, "from": p.get("copied_title") or "",
            "validated": bool(p.get("validated")), **src.public(p)}  # fmt: skip
    if copied:
        return base | src.solution(p)
    return base | {
        "hidden": [_case(t) for t in p.get("hidden") or []],
        "reference": dict(p.get("reference") or {}),
        "explanation": p.get("explanation") or "",
        "inputFormat": p.get("input_format") or "",
        "outputFormat": p.get("output_format") or "",
        "constraints": p.get("constraints") or "",
    }


def pool_item(p: dict[str, Any], c: dict[str, Any]) -> dict[str, Any]:
    """A past problem in the pool picker: what students saw after that contest ended. Never the hidden tests."""
    src = SR.get(p.get("source") or "coding")
    pub = src.public(p)
    return {"id": p["_id"], "title": pub.get("title") or "", "level": p.get("level"),
            "points": int(p.get("points") or 0), "statement": (pub.get("statement") or "")[:600],
            "contest": c.get("title") or "", "contestId": c["_id"]}  # fmt: skip


def copy_of(p: dict[str, Any], contest_id: str, order: int, source_contest: dict[str, Any]) -> dict[str, Any]:
    """The server-side copy of a past problem for a college contest (the hidden tests come along, unseen)."""
    keep = ("source", "title", "level", "points", "statement", "input_format", "output_format", "constraints",
            "samples", "hidden", "reference", "explanation", "starter")  # fmt: skip
    return {k: p[k] for k in keep if k in p} | {
        "contest_id": contest_id,
        "order": order,
        "copied_from": p["_id"],
        "copied_title": source_contest.get("title") or "",
        "validated": False,
    }


def honesty(reg: dict[str, Any] | None) -> dict[str, int]:
    """The counters as C1 stores them on the registration (honesty.tab / honesty.fullscreen), which C1's copy check
    reads when it finalises the results."""
    h = (reg or {}).get("honesty") or {}
    return {"tabSwitches": min(HONESTY_MAX, int(h.get("tab") or 0)),
            "fullscreenExits": min(HONESTY_MAX, int(h.get("fullscreen") or 0))}  # fmt: skip


def result_rows(ranked: list[dict[str, Any]], students: dict[str, dict[str, Any]],
                regs: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:  # fmt: skip
    """The coordinator's results table: rank, name, roll, branch, group, score, solved, time and the honesty counters,
    for students who still share with the college (anyone else drops out of the table)."""
    out = []
    for r in ranked:
        res = r["result"]
        s = students.get(res.uid)
        if not s:
            continue
        out.append({"rank": r["rank"], "name": s.get("name") or "", "roll": s.get("roll") or "",
                    "branch": s.get("branch") or "", "group": s.get("group") or "", "score": res.score,
                    "solved": res.solved, "time": res.time, **honesty(regs.get(res.uid))})  # fmt: skip
    return out


CSV_FIELDS = (
    ("rank", "Rank"),
    ("name", "Name"),
    ("roll", "Roll number"),
    ("branch", "Branch"),
    ("group", "Group"),
    ("score", "Score"),
    ("solved", "Solved"),
    ("time", "Time (minutes)"),
    ("tabSwitches", "Tab switches"),
    ("fullscreenExits", "Full-screen exits"),
)


def csv_text(rows: list[dict[str, Any]]) -> str:
    import csv
    import io

    from app.core.exports import csv_safe

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([label for _, label in CSV_FIELDS])
    for r in rows:
        line = []
        for k, _ in CSV_FIELDS:
            v = r.get(k)
            if k == "time":
                v = round((v or 0) / 60, 1)
            line.append(csv_safe(v) if isinstance(v, str) else v)
        w.writerow(line)
    return buf.getvalue()


def summary(c: dict[str, Any], at: datetime, registered: int, ranked: list[dict[str, Any]] | None) -> dict[str, Any]:
    """A contest in the coordinator's list (no problems: their count only)."""
    from app.contests.schedule import ist_text

    ph = RU.phase(c, at)
    return {
        "id": c["_id"],
        "title": c.get("title") or "",
        "format": c.get("format") or "coding",
        "formatLabel": (format_of(c.get("format")) or {}).get("label") or FORMAT_LABEL.get(c.get("source") or "", ""),
        "phase": ph,
        "startAt": utc(c["start_at"]).isoformat(),
        "endAt": utc(c["end_at"]).isoformat(),
        "when": ist_text(c["start_at"]),
        "minutes": int((utc(c["end_at"]) - utc(c["start_at"])).total_seconds() // 60),
        "problems": len(c.get("problems") or []),
        "registered": registered,
        "took": len(ranked) if ranked is not None else 0,
        "groupIds": c.get("group_ids"),
    }
