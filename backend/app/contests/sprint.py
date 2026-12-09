"""The Aptitude Sprint (contest PR C2): every Wednesday, 8:00-8:30 pm IST, 30 multiple-choice aptitude questions on
the mock-test page (one question at a time, the palette, the honesty counters and the server-held timer). It plugs
into the contest core with its extension points only:

  WEEKLY_SPRINT   a Weekly slot: Wednesday 20:00 IST for 30 minutes
  Aptitude        the "aptitude" problem source (sources.register): one question per problem, its answer kept on the
                  server; judge() records right / wrong / skipped but the answer never says which (HiddenVerdict),
                  so nobody can try the options one by one; validate() is the publish gate
  sprint_score    the "sprint" scoring rule (scoring.SCORING): +4 right, -1 wrong, 0 skipped; ties by time
  APTITUDE        the kind (kinds.register)

Scoring ("sprint"). Answers can be changed until the end, as in a mock test; each change is one counted submit
(contest_submissions, with the choice) and a person's LATEST answer to each question counts:
  right    +points (4 for every Sprint question)
  wrong    -WRONG (1)
  skipped  0 (never answered, or the answer was cleared)
  score    the sum; it can be below 0
  time     seconds from the start to the person's last counted change (when their sheet was settled): less time
           wins a tie on score. Finishing early ("Submit test") locks the sheet, so it also fixes the time.
  solved   how many are right
The core's rank() then orders by score, then time, and full ties share a rank.

A problem (contest_problems, source "aptitude"):
  statement (the question), options (4), answer (0-3, never sent before the end), topic (an aptitude practice topic
  id), level, points, code / data (optional, as aptitude practice), explanation (shown after the end)
"""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from app.contests import kinds as K
from app.contests import scoring as S
from app.contests import sources as SR
from app.contests.schedule import Weekly, utc

RIGHT = 4
WRONG = 1
QUESTIONS = 30
OPTIONS = 4
MAX_TEXT = 3000
MAX_OPTION = 300
WEEKLY_SPRINT = Weekly(weekday=2, hour=20, minute=0, minutes=30)  # Wednesday 8:00-8:30 pm IST


@dataclass
class HiddenVerdict(SR.Verdict):
    """A Sprint answer's verdict: stored with the submit (scoring reads .verdict), never sent back while it counts."""

    @property
    def penalised(self) -> bool:
        return self.verdict == "wrong"

    def out(self) -> dict[str, Any]:
        return {"verdict": "saved", "passed": 0, "total": 1, "samples": [], "error": self.error}


def choice_of(answer: dict[str, Any] | None) -> int | None:
    c = (answer or {}).get("choice")
    return c if isinstance(c, int) and not isinstance(c, bool) and 0 <= c < OPTIONS else None


class Aptitude:
    key = "aptitude"
    sandbox = False  # checked on this server: Validate needs no code sandbox

    def check(self, p: dict[str, Any]) -> list[str]:
        out = []
        if not 1 <= len(str(p.get("statement") or "").strip()) <= MAX_TEXT:
            out.append(f"The question (at most {MAX_TEXT} characters) is needed.")
        opts = p.get("options")
        if (
            not isinstance(opts, list)
            or len(opts) != OPTIONS
            or not all(isinstance(o, str) and 0 < len(o.strip()) <= MAX_OPTION for o in opts)
        ):
            out.append(f"Give exactly {OPTIONS} options of at most {MAX_OPTION} characters.")
        elif len({o.strip().casefold() for o in opts}) != OPTIONS:
            out.append("The options must all be different.")
        a = p.get("answer")
        if not isinstance(a, int) or isinstance(a, bool) or not 0 <= a < OPTIONS:
            out.append("Mark the right option (0 to 3).")
        if p.get("level") not in SR.LEVELS:
            out.append("Pick a level: easy, medium or hard.")
        if not str(p.get("topic") or "").strip():
            out.append("Pick a topic.")
        if not 1 <= int(p.get("points") or 0) <= 20:
            out.append("Points must be between 1 and 20.")
        if not str(p.get("explanation") or "").strip():
            out.append("An explanation (shown after the contest) is needed.")
        return out

    def public(self, p: dict[str, Any]) -> dict[str, Any]:
        out = {"statement": p["statement"], "options": list(p["options"]), "topic": p.get("topic") or ""}
        for k in ("code", "data"):
            if p.get(k):
                out[k] = p[k]
        return out

    def solution(self, p: dict[str, Any]) -> dict[str, Any]:
        return {"solution": {"answer": p.get("answer")}, "explanation": p.get("explanation") or ""}

    async def judge(
        self, p: dict[str, Any], answer: dict[str, Any], ctx: SR.Judge | None = None, samples_only: bool = False
    ) -> SR.Verdict:
        c = choice_of(answer)
        if c is None:
            return HiddenVerdict("skipped", 0, 1)
        return HiddenVerdict("accepted" if c == p.get("answer") else "wrong", int(c == p.get("answer")), 1)

    async def validate(self, p: dict[str, Any], ctx: SR.Judge | None = None) -> dict[str, Any]:
        """The publish gate: a complete question whose marked answer is one of its options."""
        issues = self.check(p)
        return {"ok": not issues, "issues": issues, "languages": {}}


SOURCE = SR.register(Aptitude())


def sprint_score(subs: list[dict[str, Any]], start: datetime, points: dict[str, int]) -> S.Result:
    uid = subs[0]["user_id"] if subs else ""
    r = S.Result(uid)
    t0 = utc(start)
    latest: dict[str, dict[str, Any]] = {}
    last = 0
    for s in sorted(subs, key=lambda x: (utc(x["at"]), str(x.get("_id", "")))):
        if s["pid"] not in points:
            continue
        r.submits += 1
        latest[s["pid"]] = s
        last = max(last, int((utc(s["at"]) - t0).total_seconds()))
    for pid, s in latest.items():
        at = max(0, int((utc(s["at"]) - t0).total_seconds()))
        v = s.get("verdict")
        if v == "accepted":
            r.score += int(points[pid])
            r.solved += 1
            r.problems[pid] = {"solved": True, "wrong": 0, "at": at}
        elif v == "wrong":
            r.score -= WRONG
            r.problems[pid] = {"solved": False, "wrong": 1, "at": at}
        else:
            r.problems[pid] = {"solved": False, "wrong": 0, "at": None}
    r.time = max(0, last)
    return r


S.SCORING["sprint"] = sprint_score


def summary(r: S.Result, total: int) -> dict[str, int]:
    """Right / wrong / skipped counts and the score for the results page."""
    right = sum(1 for p in r.problems.values() if p["solved"])
    wrong = sum(1 for p in r.problems.values() if p["wrong"])
    return {"score": r.score, "right": right, "wrong": wrong, "skipped": total - right - wrong, "time": r.time,
            "max": total * RIGHT}  # fmt: skip


def _title(day: str) -> str:
    d = date.fromisoformat(day)
    return f"Aptitude Sprint, {d.day} {d:%b} {d.year}"


APTITUDE = K.register(
    K.Kind(
        key="aptitude",
        label="Aptitude Sprint",
        source="aptitude",
        scoring="sprint",
        schedule=WEEKLY_SPRINT,
        minutes=WEEKLY_SPRINT.minutes,
        problems=QUESTIONS,
        title=_title,
        extra={
            "page": "sprint",
            "hidden_verdicts": True,
            "every": "Every Wednesday, 8:00-8:30 pm IST",
            "right": RIGHT,
            "wrong": -WRONG,
        },
    )
)
