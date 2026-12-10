"""College test hall (PR T): the rules, with no database. app/college/testhall.py loads and stores the records and
calls these; the tests run them with made-up data.

A test is a list of sections, each drawn from one of nm7's own question banks (nothing new is written into the repo):
  quant, logical, verbal, di, technical   multiple-choice questions from the aptitude bank (app/seek/mock/bank.json,
                                          the bank the mock company tests use), by its topic groups
  sql                                     SQL problems of finished nm7 SQL Challenge contests (their hidden datasets
                                          stay in the database), judged on the server (app/contests/sqljudge.py)
  coding                                  stdin / stdout problems with hidden tests that stay on the server: the code
                                          playground's practice problems and problems of finished nm7 coding contests,
                                          judged on the T14 code sandbox (app/contests/sources.py)
Each section has a question count and a level: easy, medium, hard or mixed (40 / 40 / 20, as the aptitude tests).

The paper: every student gets their own mix of the same difficulty: the same sections, counts and levels, but the
questions are picked by a random generator seeded from the test's secret seed and the student's id (`paper_seed`), so
it is stable (a refresh shows the same paper) and different between students. It is made once, when the student
starts, and stored with the attempt. With "shuffle" on, the questions come in a random order and each question's
options are shuffled (the stored `perm` maps a shown option back to the bank's); with it off, the questions go easy
to hard and the options keep the bank's order.

Timing is the server's: an attempt starts when the student presses Start inside the window (open to close), and its
deadline is the start plus the time allowed, never later than the close time, plus any extra time the college gave
that student. An answer that reaches the server after the deadline (plus GRACE for the network) is refused, and an
attempt past its deadline is submitted by the server (on the next request, the live view or the automation pass).
Answers are graded on the server; the right options never leave it while the test runs (`question_view`).

Safeguards without a camera: full screen is required, leaving the test tab is counted and warned about, and after the
college's limit (3 or 5) the test is submitted by itself (the only automatic action). Copy and paste are blocked when
the college asks. Every counted event is a flag for a person to review; a flag never changes a score or rejects anyone.
"""

import hashlib
import math
import random
from datetime import datetime, timedelta
from typing import Any

from app.seek.mock import engine as E

GRACE = timedelta(seconds=3)  # network delay: an answer this late is still taken
LEVELS = ("easy", "medium", "hard", "mixed")
LEVEL_NAMES = {"easy": "Easy", "medium": "Medium", "hard": "Hard", "mixed": "Mixed"}
TAB_LIMITS = (3, 5)
MIN_MINUTES, MAX_MINUTES = 10, 300
MAX_SECTIONS = 7
MAX_NAME = 80
HOME_BEFORE = timedelta(days=1)  # a published test shows on the student's Home from a day before it opens
HOME_AFTER = timedelta(days=14)  # and for two weeks after it closes
EVENT_KINDS = ("tab", "fullscreen", "copy", "paste")

# key -> the section's name, where its questions come from, the readiness skill it counts for, the most questions a
# section may have, marks per question and the suggested minutes per question (for the live totals)
SECTIONS: dict[str, dict[str, Any]] = {
    "quant": {"name": "Quantitative aptitude", "kind": "mcq", "groups": ("quant",), "skill": "aptitude", "max": 50,
              "marks": 1, "minutes": 1.0},
    "logical": {"name": "Logical reasoning", "kind": "mcq", "groups": ("reasoning",), "skill": "aptitude", "max": 50,
                "marks": 1, "minutes": 1.0},
    "verbal": {"name": "Verbal ability", "kind": "mcq", "groups": ("verbal",), "skill": "aptitude", "max": 50,
               "marks": 1, "minutes": 1.0},
    "sql": {"name": "SQL", "kind": "sql", "skill": "sql", "max": 5, "marks": 5, "minutes": 8.0},
    "coding": {"name": "Coding", "kind": "coding", "skill": "coding", "max": 4, "marks": 10, "minutes": 20.0},
    "technical": {"name": "Technical MCQs", "kind": "mcq", "groups": ("technical", "programming"), "skill": "aptitude",
                  "max": 50, "marks": 1, "minutes": 1.0},
    "di": {"name": "Data interpretation", "kind": "mcq", "groups": ("di",), "skill": "aptitude", "max": 40,
           "marks": 1, "minutes": 1.5},
}  # fmt: skip
PROBLEM_KINDS = ("sql", "coding")

TEXT = {
    "name": "Give the test a name (at most 80 characters).",
    "sections": f"Add 1 to {MAX_SECTIONS} sections, each at most once.",
    "section": "Pick a section from the list.",
    "count": "Each section needs at least one question, and no more than its limit.",
    "level": "Pick a level for each section: Easy, Medium, Hard or Mixed.",
    "window": "The close time must be after the open time.",
    "minutes": f"The time allowed must be {MIN_MINUTES} to {MAX_MINUTES} minutes and fit between the open and close "
    "times.",
    "tab_limit": "Auto-submit after 3 or 5 tab switches.",
    "cutoff": "The cut-off must be 0 to 100%.",
    "closed": "The close time has passed. Pick a later date or time.",
    "bank": "nm7's question bank can't fill a section yet. Lower its count or pick another level.",
    "no_students": "No students match. Pick other groups, a batch or a department.",
}


class HallError(Exception):
    """A request the rules refuse: status, code and a plain message (the router turns it into an ApiError)."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


# ---------- set up ----------


def level_mix(count: int, level: str) -> dict[str, int]:
    """How many easy / medium / hard questions a section of `count` has."""
    if level == "mixed":
        return {k: v for k, v in E.level_mix(count).items() if v}
    return {level: count}


def section_info(sec: dict[str, Any]) -> dict[str, Any]:
    d = SECTIONS[sec["key"]]
    n = int(sec["count"])
    return {"key": sec["key"], "name": d["name"], "kind": d["kind"], "count": n, "level": sec["level"],
            "levelName": LEVEL_NAMES[sec["level"]], "marks": n * d["marks"],
            "minutes": math.ceil(n * d["minutes"])}  # fmt: skip


def totals(sections: list[dict[str, Any]]) -> dict[str, int]:
    """The live totals the set-up screen shows: sections, questions, suggested minutes and the maximum marks."""
    infos = [section_info(s) for s in sections if s.get("key") in SECTIONS]
    return {"sections": len(infos), "questions": sum(i["count"] for i in infos),
            "minutes": sum(i["minutes"] for i in infos), "marks": sum(i["marks"] for i in infos)}  # fmt: skip


def check_setup(t: dict[str, Any]) -> list[str]:
    """What stops a test being saved (codes of TEXT; empty when fine). `t` uses the stored field names."""
    out = []
    if not 1 <= len(str(t.get("name") or "").strip()) <= MAX_NAME:
        out.append("name")
    secs = t.get("sections") or []
    keys = [s.get("key") for s in secs]
    if not 1 <= len(secs) <= MAX_SECTIONS or len(set(keys)) != len(keys):
        out.append("sections")
    if any(k not in SECTIONS for k in keys):
        out.append("section")
    elif any(not 1 <= int(s.get("count") or 0) <= SECTIONS[s["key"]]["max"] for s in secs):
        out.append("count")
    if any(s.get("level") not in LEVELS for s in secs):
        out.append("level")
    o, c = t.get("open_at"), t.get("close_at")
    m = int(t.get("minutes") or 0)
    if not o or not c or c <= o:
        out.append("window")
    elif not MIN_MINUTES <= m <= MAX_MINUTES or timedelta(minutes=m) > c - o:
        out.append("minutes")
    if (t.get("rules") or {}).get("tab_limit") not in TAB_LIMITS:
        out.append("tab_limit")
    if not 0 <= int(t.get("cutoff") or 0) <= 100:
        out.append("cutoff")
    return out


def mcq_capacity(bank: dict[str, Any]) -> dict[str, dict[str, int]]:
    """{section key: {level: questions in the bank}} for the multiple-choice sections."""
    out = {}
    for key, d in SECTIONS.items():
        if d["kind"] != "mcq":
            continue
        topics = {t["id"] for t in bank["topics"] if t["live"] and t["group"] in d["groups"]}
        lv = {k: 0 for k in E.LEVELS}
        for q in bank["questions"]:
            if q["topic"] in topics and q["level"] in lv:
                lv[q["level"]] += 1
        out[key] = lv
    return out


def problem_capacity(pools: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, int]]:
    out = {}
    for key in PROBLEM_KINDS:
        lv = {k: 0 for k in E.LEVELS}
        for p in pools.get(key) or []:
            if p.get("level") in lv:
                lv[p["level"]] += 1
        out[key] = lv
    return out


def short_sections(sections: list[dict[str, Any]], capacity: dict[str, dict[str, int]]) -> list[str]:
    """The keys of the sections the bank can't fill at their level (each student needs `count` different ones)."""
    out = []
    for s in sections:
        have = capacity.get(s["key"]) or {}
        if any(have.get(lv, 0) < n for lv, n in level_mix(int(s["count"]), s["level"]).items()):
            out.append(s["key"])
    return out


def catalog(capacity: dict[str, dict[str, int]]) -> list[dict[str, Any]]:
    """The sections the set-up screen offers, with the most questions each level can have now."""
    return [{"key": k, "name": d["name"], "kind": d["kind"], "max": d["max"], "marks": d["marks"],
             "minutesEach": d["minutes"], "bank": capacity.get(k) or {}} for k, d in SECTIONS.items()]  # fmt: skip


# ---------- the paper ----------


def paper_seed(test_seed: str, user_id: str) -> int:
    return int.from_bytes(hashlib.sha256(f"{test_seed}:{user_id}".encode()).digest()[:8], "big")


def _pick_problems(pool: list[dict[str, Any]], mix: dict[str, int], rand: random.Random) -> list[dict[str, Any]]:
    out = []
    for lv in E.LEVELS:
        cands = sorted((p for p in pool if p["level"] == lv), key=lambda p: p["id"])
        out += rand.sample(cands, min(mix.get(lv, 0), len(cands)))
    return out


def build_paper(test: dict[str, Any], user_id: str, bank: dict[str, Any],
                pools: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:  # fmt: skip
    """The student's own paper: [{key, name, kind, items: [{q, level, perm?} | {p, level, source}]}]."""
    rand = random.Random(paper_seed(test["seed"], user_id))
    shuffle = bool((test.get("rules") or {}).get("shuffle"))
    used: set[str] = set()
    out = []
    order = {lv: i for i, lv in enumerate(E.LEVELS)}
    for sec in test["sections"]:
        d = SECTIONS[sec["key"]]
        mix = level_mix(int(sec["count"]), sec["level"])
        if d["kind"] == "mcq":
            topics = [t["id"] for t in bank["topics"] if t["live"] and t["group"] in d["groups"]]
            pool = {t: [q for q in bank["questions"] if q["topic"] == t] for t in topics}
            picked = E.pick_mcq(pool, mix, rand, used)
            items = []
            for q in picked:
                n = len(q["options"])
                perm = list(range(n))
                if shuffle:
                    rand.shuffle(perm)
                items.append({"q": q["id"], "level": q["level"], "perm": perm})
        else:
            picked = _pick_problems(pools.get(sec["key"]) or [], mix, rand)
            items = [{"p": p["id"], "level": p["level"]} for p in picked]
        if shuffle:
            rand.shuffle(items)
        else:
            items.sort(key=lambda x: order.get(x["level"], 9))
        out.append({"key": sec["key"], "name": d["name"], "kind": d["kind"], "items": items})
    return out


def question_view(item: dict[str, Any], bank: dict[str, Any]) -> dict[str, Any]:
    """A multiple-choice question as the student sees it: options in the paper's order, never the answer."""
    q = bank["byId"][item["q"]]
    perm = item.get("perm") or list(range(len(q["options"])))
    out = {"text": q["text"], "options": [q["options"][i] for i in perm], "level": q["level"]}
    for k in ("passage", "data", "code"):
        if q.get(k):
            out[k] = q[k]
    return out


# ---------- timing ----------


def deadline_for(test: dict[str, Any], started: datetime, extra_minutes: int = 0) -> datetime:
    end = min(started + timedelta(minutes=int(test["minutes"])), test["close_at"])
    return end + timedelta(minutes=int(extra_minutes or 0))


def phase(test: dict[str, Any], t: datetime) -> str:
    """draft | scheduled (published, before it opens) | open | closed."""
    if test.get("status") != "published":
        return "draft"
    if t < test["open_at"]:
        return "scheduled"
    return "open" if t < test["close_at"] else "closed"


def can_start(test: dict[str, Any], attempt: dict[str, Any] | None, t: datetime) -> None:
    ph = phase(test, t)
    if ph in ("draft", "scheduled"):
        raise HallError(409, "not_open", "This test hasn't opened yet.")
    if attempt and attempt.get("status") == "submitted":
        raise HallError(409, "one_attempt", "You have already taken this test. There is one attempt only.")
    if ph == "closed" and (not attempt or attempt.get("status") != "running"):
        raise HallError(409, "closed", "This test has closed.")


def overdue(attempt: dict[str, Any], t: datetime) -> bool:
    return attempt.get("status") == "running" and t > attempt["deadline"] + GRACE


def in_time(attempt: dict[str, Any], t: datetime) -> bool:
    return attempt.get("status") == "running" and t <= attempt["deadline"] + GRACE


def seconds_used(attempt: dict[str, Any], t: datetime) -> int | None:
    s = attempt.get("started_at")
    if not s:
        return None
    end = attempt.get("finished_at") or min(t, attempt.get("deadline") or t)
    return max(0, int((end - s).total_seconds()))


# ---------- grading ----------


def _mcq_right(item: dict[str, Any], choice: Any, bank: dict[str, Any]) -> bool:
    q = bank["byId"].get(item["q"])
    if not q or not isinstance(choice, int) or isinstance(choice, bool):
        return False
    perm = item.get("perm") or list(range(len(q["options"])))
    return 0 <= choice < len(perm) and perm[choice] == q["answer"]


def problem_marks(marks: int, result: dict[str, Any] | None) -> int:
    r = result or {}
    total = int(r.get("total") or 0)
    return math.floor(marks * int(r.get("passed") or 0) / total) if total > 0 else 0


def grade(attempt: dict[str, Any], bank: dict[str, Any]) -> dict[str, Any]:
    """{score, max, pct, sections: [{key, name, skill, score, max, answered, count}]}; worked out on the server."""
    answers = attempt.get("answers") or {}
    code = attempt.get("code") or {}
    secs = []
    for si, sec in enumerate(attempt.get("paper") or []):
        d = SECTIONS[sec["key"]]
        score = answered = 0
        for qi, item in enumerate(sec["items"]):
            k = f"{si}:{qi}"
            if d["kind"] == "mcq":
                if answers.get(k) is not None:
                    answered += 1
                score += d["marks"] if _mcq_right(item, answers.get(k), bank) else 0
            else:
                if code.get(k):
                    answered += 1
                score += problem_marks(d["marks"], code.get(k))
        n = len(sec["items"])
        secs.append({"key": sec["key"], "name": d["name"], "skill": d["skill"], "score": score,
                     "max": n * d["marks"], "answered": answered, "count": n})  # fmt: skip
    total, mx = sum(s["score"] for s in secs), sum(s["max"] for s in secs)
    return {"score": total, "max": mx, "pct": round(100 * total / mx) if mx else 0, "sections": secs}


def skill_pcts(result: dict[str, Any]) -> dict[str, float]:
    """For readiness: {skill: % of the marks} over the sections of each skill (aptitude, coding, sql)."""
    acc: dict[str, list[int]] = {}
    for s in result.get("sections") or []:
        a = acc.setdefault(s.get("skill") or "", [0, 0])
        a[0] += int(s.get("score") or 0)
        a[1] += int(s.get("max") or 0)
    return {k: 100.0 * v[0] / v[1] for k, v in acc.items() if k and v[1] > 0}


# ---------- flags and results ----------


def flags(attempt: dict[str, Any]) -> list[dict[str, Any]]:
    """What a person may want to look at. Never used to change a score or reject anyone."""
    h = attempt.get("honesty") or {}
    out = []
    if h.get("tab"):
        out.append({"key": "tab", "n": int(h["tab"]), "label": f"Left the test tab {int(h['tab'])} times"
                    if int(h["tab"]) != 1 else "Left the test tab once"})  # fmt: skip
    if h.get("fullscreen"):
        n = int(h["fullscreen"])
        out.append({"key": "fullscreen", "n": n, "label": f"Left full screen {n} times" if n != 1 else
                    "Left full screen once"})  # fmt: skip
    cp = int(h.get("copy") or 0) + int(h.get("paste") or 0)
    if cp:
        out.append({"key": "copy_paste", "n": cp, "label": f"Tried to copy or paste {cp} times" if cp != 1 else
                    "Tried to copy or paste once"})  # fmt: skip
    if attempt.get("submitted_by") == "tabs":
        out.append({"key": "auto_submitted", "n": 1, "label": "Submitted by itself after the tab switch limit"})
    return out


def ranked(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Submitted rows best first: score, then less time, then name; equal score and time share a rank."""
    done = sorted(rows, key=lambda r: (-r["score"], r.get("seconds") or 0, (r.get("name") or "").lower()))
    out, prev, rank = [], None, 0
    for i, r in enumerate(done):
        key = (r["score"], r.get("seconds") or 0)
        if key != prev:
            rank, prev = i + 1, key
        out.append({**r, "rank": rank})
    return out


def stats(rows: list[dict[str, Any]], cutoff: int, invited: int) -> dict[str, Any]:
    """Results numbers over the submitted rows of students who share with the college."""
    n = len(rows)
    pcts = [r["pct"] for r in rows]
    return {"invited": invited, "submitted": n,
            "average": round(sum(r["score"] for r in rows) / n, 1) if n else None,
            "averagePct": round(sum(pcts) / n) if n else None,
            "highest": max((r["score"] for r in rows), default=None),
            "highestPct": max(pcts, default=None), "cutoff": cutoff,
            "cleared": sum(1 for p in pcts if p >= cutoff),
            "clearedPct": round(100 * sum(1 for p in pcts if p >= cutoff) / n) if n else None,
            "flagged": sum(1 for r in rows if r.get("flags"))}  # fmt: skip


def live_counts(attempts: list[dict[str, Any]]) -> dict[str, int]:
    started = [a for a in attempts if a.get("status") in ("running", "submitted")]
    return {"invited": len(attempts), "started": len(started),
            "submitted": sum(1 for a in attempts if a.get("status") == "submitted"),
            "inProgress": sum(1 for a in attempts if a.get("status") == "running"),
            "notStarted": sum(1 for a in attempts if a.get("status") == "invited"),
            "flagged": sum(1 for a in started if flags(a))}  # fmt: skip


def on_home(test: dict[str, Any], t: datetime, shared: bool = False) -> bool:
    """A published test shows on the student's Home from a day before it opens until two weeks after it closes."""
    if test.get("status") != "published":
        return False
    return test["open_at"] - HOME_BEFORE <= t <= test["close_at"] + HOME_AFTER or shared


PRIVACY = (
    "You take this test as a member of {college}. While you share with {college}, its placement staff see your score, "
    "your section scores, your rank, the time you took, and how many times you left the test tab or full screen or "
    "tried to copy or paste. They don't see your answers or your code. If you stop sharing, they no longer see your "
    "result. Flags are for a person to review and never change your score."
)


def privacy_text(college: str) -> str:
    return PRIVACY.format(college=college or "your college")
