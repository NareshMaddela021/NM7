"""Share cards and friends: the rules with no database (shares.py and friends.py load and save; these decide).

Notes between friends: at most NOTE_MAX characters, and never a link. Anything that looks like a web address is
refused by the server, not only by the browser: a scheme (https://, ftp://), "www.", a bare domain (example.com,
bit.ly, nm7.si), an IP address, an email address, and the usual disguises (example dot com, example[.]com).
Telling a sentence from a domain is not always possible, so the check errs on refusing: "Mr.Sharma" (no space after
the full stop) is refused too, and the person is asked to add a space.

Cards to friends: at most CARDS_A_DAY a person per IST day (Asia/Kolkata, the server's clock; the count starts again
at 00:00 IST).

Friendships: one per pair (pair_id). A friendship exists only after both said yes: the other person accepts a
request, both send a request to each other, or someone accepts a friend's challenge link (opening the link is the
yes of the person who made it). A block ends the friendship, and while it stands neither person can send a request,
a message or a challenge to the other, and neither is suggested to the other.

Milestones (a Share prompt once each): a 7, 30 and 100-day activity streak, the first Hard problem, a new best mock
test score (once for each new best, beating an earlier finished test) and top 10 in the college this week (once).

The friend streak: the days in a row on which both friends practised (both had an activity on the points grid).

Share after practice (app/social/practice.py): after a right answer on a practice page the server says what the page
may show. The "Today's set done" panel when this solve finished today's Daily practice set (once per IST day, the
server remembers it offered it); otherwise the small "Day N - Share" note when it was the day's first practice (the
activity streak went up; once per IST day too); and a Share button only when it was the first right answer to that
question (never on a repeat).

Private cards to friends: a card sent inside nm7 is a friend message with a small payload (kind streak, score or
solved, a few numbers, the words and a page on nm7 to open: only the pages in CARD_ROUTES). It makes no public share
record and no /s/ link. Each friend it goes to counts as one card of the CARDS_A_DAY a day.
"""

import re
import secrets
import unicodedata
from datetime import datetime
from typing import Any

from app.seek import points_rules as P

NOTE_MAX = 200
CARDS_A_DAY = 20
REACTIONS = ("fire", "clap", "muscle")
REACTION_NAMES = {"fire": "Fire", "clap": "Clap", "muscle": "Strong"}
THEMES = ("violet", "night", "sunrise")
SIZES = {"square": (1080, 1080), "tall": (1080, 1920)}
STREAK_MILESTONES = (7, 30, 100)
CODE_ALPHABET = "23456789abcdefghjkmnpqrstuvwxyz"  # no 0/o, 1/l/i: easy to read off a card
CODE_LEN = 8
CODE_RE = re.compile(rf"^[{CODE_ALPHABET}]{{{CODE_LEN}}}$")
TITLE_MAX = 60
LEVEL_NAMES = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}

# ---------- links ----------

_DOTS = str.maketrans({"。": ".", "．": ".", "｡": ".", "․": ".", "‧": "."})
_LINK = re.compile(
    r"""
    [a-z][a-z0-9+.\-]{1,15}://              # any scheme
    | \bwww\d?\s*\.                         # www.
    | \b(?:https?|ftp)\b\s*:                # http: without the slashes
    | [a-z0-9\-]\.[a-z]{2,24}\b             # a bare domain: name.tld (letters right after the dot)
    | \b\d{1,3}(?:\s*\.\s*\d{1,3}){3}\b     # an IP address
    | [^\s@]+@[^\s@]+                       # an email address
    | [a-z0-9\-]\s*(?:\[\s*(?:\.|dot)\s*\]|\(\s*(?:\.|dot)\s*\)|\{\s*(?:\.|dot)\s*\})\s*[a-z]{2,24}\b  # example[.]com
    | \bdot\s+(?:com|in|net|org|io|co|me|ly|si|xyz|app|dev|info|link|site|online|gg|tk)\b  # example dot com
    """,
    re.IGNORECASE | re.VERBOSE,
)


def has_link(text: str) -> bool:
    """Whether the text holds anything that looks like a web address (see the module docstring)."""
    t = unicodedata.normalize("NFKC", text or "").translate(_DOTS)
    return bool(_LINK.search(t))


class NoteError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def clean_note(text: Any) -> str:
    """A note as stored: spaces tidied; refused when empty, over NOTE_MAX characters or holding a link."""
    t = unicodedata.normalize("NFKC", str(text or ""))
    t = "".join(ch for ch in t if ch in "\n" or unicodedata.category(ch)[0] != "C")
    t = re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", t)).strip()
    if not t:
        raise NoteError("empty", "Write a short note first.")
    if len(t) > NOTE_MAX:
        raise NoteError("too_long", f"Keep notes to {NOTE_MAX} characters or less.")
    if has_link(t):
        raise NoteError(
            "no_links",
            "Notes can’t have links or web addresses. If it was a sentence, add a space after the full stop.",
        )
    return t


def clean_title(text: Any) -> str | None:
    """A problem title the browser sends for a card (the server's question bank has no titles): plain words only, at
    most TITLE_MAX characters, never a link. None when it doesn't pass (the card then says "a coding problem")."""
    t = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(text or ""))).strip()
    if not t or len(t) > TITLE_MAX or has_link(t):
        return None
    if not re.fullmatch(r"[A-Za-z0-9 \-'’(),:&+/#]+", t):
        return None
    return t


# ---------- the daily card limit ----------


def cards_key(uid: str, at: datetime) -> str:
    """The counter of cards a person sent to friends on one IST day."""
    return f"{uid}:cards:{P.ist_day(at)}"


def under_card_limit(sent_today: int) -> bool:
    return int(sent_today) < CARDS_A_DAY


def cards_fit(sent_today: int, n: int) -> bool:
    """Whether n more cards (one per friend) still fit in today's limit."""
    return int(n) >= 1 and int(sent_today) + int(n) <= CARDS_A_DAY


# ---------- friendships ----------


def pair_id(a: str, b: str) -> str:
    if a == b:
        raise ValueError("a person can't be their own friend")
    return "|".join(sorted((a, b)))


def other(pair: str, me: str) -> str:
    a, b = pair.split("|", 1)
    return b if a == me else a


class FriendError(ValueError):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


BLOCKED = FriendError(404, "not_found", "You can’t add this person.")


def request_step(f: dict[str, Any] | None, me: str, blocked: bool) -> dict[str, Any]:
    """What a friend request from `me` does to the pair's row: {"status", "requested_by"}. A request back to someone
    who already asked is a yes (both accepted)."""
    if blocked:
        raise BLOCKED
    if not f:
        return {"status": "pending", "requested_by": me}
    if f["status"] == "accepted":
        return {"status": "accepted", "requested_by": f.get("requested_by")}
    if f.get("requested_by") == me:
        return {"status": "pending", "requested_by": me}
    return {"status": "accepted", "requested_by": f.get("requested_by")}


def accept_step(f: dict[str, Any] | None, me: str, blocked: bool) -> dict[str, Any]:
    """Accepting a request: only the person who was asked can say yes."""
    if blocked or not f:
        raise FriendError(404, "not_found", "This request isn’t here any more.")
    if f["status"] == "accepted":
        return {"status": "accepted", "requested_by": f.get("requested_by")}
    if f.get("requested_by") == me:
        raise FriendError(409, "waiting", "Waiting for them to accept your request.")
    return {"status": "accepted", "requested_by": f.get("requested_by")}


def challenge_step(f: dict[str, Any] | None, maker: str, blocked: bool) -> dict[str, Any]:
    """Accepting a friend's challenge link: the maker said yes by sending it, the friend by accepting it."""
    if blocked:
        raise BLOCKED
    return {"status": "accepted", "requested_by": (f or {}).get("requested_by") or maker}


def can_message(f: dict[str, Any] | None, blocked: bool) -> bool:
    return bool(f) and f.get("status") == "accepted" and not blocked


# ---------- the friend streak ----------


def friend_streak(mine: set[str], theirs: set[str], today: str) -> int:
    """Days in a row (ending today, or yesterday while today isn't done yet) on which both practised."""
    return P.streaks(set(mine) & set(theirs), today)["current"]


# ---------- milestones ----------


def streak_milestones(streak: int) -> list[str]:
    return [f"streak{n}" for n in STREAK_MILESTONES if int(streak) >= n]


def best_mock_key(pct: int) -> str:
    return f"best_mock:{int(pct)}"


def is_new_best(pct: Any, earlier: list[Any]) -> bool:
    """A new best mock score: higher than every earlier finished test (and there was at least one)."""
    try:
        p = float(pct)
    except (TypeError, ValueError):
        return False
    old = [float(x) for x in earlier if isinstance(x, int | float)]
    return bool(old) and p > max(old)


def in_top10(mine: int, everyone: dict[str, int], min_people: int) -> bool:
    """Top 10 by this week's points among the college's members (ties share a place); only with at least
    `min_people` members and some points of one's own."""
    if mine <= 0 or len(everyone) < min_people:
        return False
    return sum(1 for v in everyone.values() if v > mine) < 10


MILESTONE_TEXT = {
    "streak7": "Hit a 7-day practice streak",
    "streak30": "Hit a 30-day practice streak",
    "streak100": "Hit a 100-day practice streak",
    "first_hard": "Solved my first Hard problem",
    "top10": "Top 10 in my college this week",
}


def milestone_text(key: str, college: str | None = None) -> str:
    if key.startswith("best_mock:"):
        return f"New best mock test score: {key.split(':', 1)[1]}%"
    if key == "top10" and college:
        return f"Top 10 in {college} this week"
    return MILESTONE_TEXT.get(key, "Keeping up my practice")


# ---------- what the card says ----------


def minutes(started: datetime | None, solved: datetime | None) -> int | None:
    """Whole minutes from opening a problem to solving it; None when unknown or over 3 hours (not worth saying)."""
    if not started or not solved:
        return None
    m = round((solved - started).total_seconds() / 60)
    return max(1, m) if 0 <= m <= 180 else None


def practice_route(kind: str, pid: str) -> str:
    """The practice page of a solved problem: /me/practice/sql|basics|coding/<id>."""
    return f"/me/practice/{kind if kind in ('sql', 'basics') else 'coding'}/{pid}"


def solve_text(title: str | None, kind: str, level: str | None, mins: int | None) -> str:
    plain = {"sql": "an SQL problem", "basics": "a Programming basics problem"}
    name = title or plain.get(kind, "a coding problem")
    lvl = f" ({LEVEL_NAMES[level]})" if level in LEVEL_NAMES else ""
    took = f" in {mins} min" if mins else ""
    return f"Solved {name}{lvl}{took}"


def mock_text(name: str, pct: Any) -> str:
    try:
        p = int(round(float(pct)))
    except (TypeError, ValueError):
        p = 0
    return f"Scored {p}% in the {name} mock test"


def streak_text(streak: int) -> str:
    n = int(streak)
    return f"{n}-day practice streak" if n != 1 else "1-day practice streak, and counting"


DAILY_TEXT = "Finished today’s Daily practice set"


def initials(name: str) -> str:
    parts = [p for p in re.split(r"\s+", (name or "").strip()) if p]
    s = "".join(p[0] for p in parts[:2]).upper()
    return s or "N"


def new_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LEN))


def grid_levels(grid: dict[str, Any]) -> list[list[int]]:
    """points_rules.grid(..., weeks=12) as levels only (a column per week, Monday first; days after today are -1)."""
    return [[(c["level"] if c else -1) for c in col] for col in grid.get("weeks") or []]


# ---------- share after practice ----------

OFFERS = ("panel", "note")


def offer_key(uid: str, what: str, at: datetime) -> str:
    """The once-a-day mark of an offer ("panel" or "note") for one person and IST day."""
    if what not in OFFERS:
        raise ValueError(what)
    return f"{uid}:{what}:{P.ist_day(at)}"


def practice_offer(*, first_solve: bool, set_done: bool, first_today: bool) -> dict[str, bool]:
    """What a practice page may show after a right answer, before the once-a-day marks: the panel when this solve
    finished today's set, else the note when it was the day's first practice; a Share button only on a first solve."""
    return {
        "panel": bool(set_done),
        "note": bool(first_today) and not set_done,
        "firstSolve": bool(first_solve),
    }


# ---------- private cards to friends ----------

CARD_KINDS = ("streak", "score", "solved")
# what the browser asks to send -> the card's kind (the numbers come from the server's records)
SEND_KINDS = {
    "streak": "streak",
    "daily": "streak",
    "solve": "solved",
    "answer": "solved",
    "proof": "solved",
    "mock": "score",
    "essay": "score",
    "contest": "score",
    "course": "solved",
}
# the only pages a card can open (all inside nm7; never another site)
CARD_ROUTES = (
    re.compile(r"^/me/practice/daily$"),
    re.compile(r"^/me/practice/(?:coding|sql)/[A-Za-z0-9][A-Za-z0-9_-]{0,39}$"),
    re.compile(r"^/me/practice/aptitude/[a-z0-9][a-z0-9-]{1,39}(?:\?q=apt-[a-z0-9-]+-[emh][1-9][0-9]{0,2})?$"),
    re.compile(r"^/me/practice/mock$"),
    re.compile(r"^/me/practice/contests/[a-z][a-z0-9-]{2,79}$"),
    re.compile(r"^/me/learn/[a-z0-9][a-z0-9-]{1,59}$"),
    re.compile(r"^/me/courses/[a-z][a-z0-9-]{1,29}$"),
)
TECH_TOPICS = ("ms-office", "networking-security", "cloud", "cs-fundamentals", "ai-literacy")
QID_LEVEL = {"e": "easy", "m": "medium", "h": "hard"}
PROOF_TEXT = "Finished a hands-on learning path task with proof"
# nm7 Courses (frontend content/courses/<id>/course.json title)
COURSE_TITLES = {
    "sql": "SQL, step by step",
    "dsa": "DSA, visually",
    "py": "Python, step by step",
    "js": "JavaScript, step by step",
    "pe": "Prompt engineering, step by step",
    "ge": "GenAI engineering, step by step",
    "ag": "Agentic AI, step by step",
    "pm": "AI product management, step by step",
    "da": "Data analysis with Python, step by step",
    "st": "Statistics, step by step",
    "pb": "Power BI, step by step",
    "ml": "Machine learning, step by step",
    "dl": "Deep learning, step by step",
    "nl": "NLP, step by step",
    "mlops": "MLOps, step by step",
    "excel": "Excel for data analysts",
    "web": "How the web works and APIs",
    "aptitude": "Aptitude, visually",
    "ai": "AI basics for everyone",
    "git": "Git and GitHub basics",
}


def course_text(course: str) -> str:
    """The words on a course completion card: the course is named from the server's own list."""
    return f"Finished the {COURSE_TITLES.get(course, 'nm7')} course on nm7: every lesson and chapter quiz"


ACTION_MAX = 120


def route_ok(path: Any) -> bool:
    return isinstance(path, str) and any(r.fullmatch(path) for r in CARD_ROUTES)


def answer_text(topic: str, level: str | None) -> str:
    what = (
        "a pseudocode question"
        if topic == "pseudocode"
        else "a technical MCQ"
        if topic in TECH_TOPICS
        else "an aptitude question"
    )
    lvl = f" ({LEVEL_NAMES[level]})" if level in LEVEL_NAMES else ""
    return f"Solved {what}{lvl}"


def essay_text(overall: Any) -> str:
    return f"Scored {int(overall)}/10 in a Written English essay"


def _count(v: Any, top: int = 100_000) -> int | None:
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, int | float):
        raise ValueError("a card number must be a number")
    n = int(round(float(v)))
    if n < 0 or n > top:
        raise ValueError("a card number is out of range")
    return n


def card_payload(kind: str, *, action: str, route: str, streak: Any = None, points: Any = None, score: Any = None,
                 out_of: Any = None, level: str | None = None) -> dict[str, Any]:  # fmt: skip
    """A private card as stored in the friend message: only these fields, a route on CARD_ROUTES, plain words with no
    link. Raises ValueError otherwise (the server builds it from its own records, so this is a last check)."""
    if kind not in CARD_KINDS:
        raise ValueError("unknown card kind")
    if not route_ok(route):
        raise ValueError("this page can't be on a card")
    text = re.sub(r"\s+", " ", str(action or "")).strip()
    if not text or len(text) > ACTION_MAX or has_link(text):
        raise ValueError("bad card words")
    out: dict[str, Any] = {"kind": kind, "action": text, "route": route, "private": True}
    for k, v in (("streak", streak), ("points", points), ("score", score), ("outOf", out_of)):
        n = _count(v)
        if n is not None:
            out[k] = n
    if level in LEVEL_NAMES:
        out["level"] = level
    return out


def card_recipients(me: str, to: list[str], friends: set[str], blocked: set[str]) -> tuple[list[str], list[str]]:
    """(who gets the card, who doesn't): each person once, never me; only accepted friends with no block either way.
    A pending request is not a friend: nothing is queued for later."""
    seen: list[str] = []
    for x in to:
        if x and x != me and x not in seen:
            seen.append(x)
    ok = [x for x in seen if x in friends and x not in blocked]
    return ok, [x for x in seen if x not in ok]
