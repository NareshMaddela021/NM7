"""Share after practice: what a practice page may offer after a right answer, and the records behind a card.

`after_practice` is called by the five practice pages' solve endpoints (aptitude, pseudocode and technical MCQ answers
in app/seek/aptitude.py; SQL and coding in app/seek/coding.py) once they saved the answer, the Daily practice mark and
the points. It returns the `share` block of the solve response:
  {panel, note, firstSolve, streak, points, day}
  panel       this solve finished today's Daily practice set (all 5): the page shows "Today's set done" with Share my
              streak, Send to friends and Back to Daily practice. Offered once per person per IST day: the server
              writes social_marks _id user:panel:day the first time, so any of the 5 pages can show it, and only once.
  note        the day's first practice (the activity streak went up): the page shows only a small "Day N - Share"
              note. Once per IST day too (user:note:day). Never together with the panel.
  firstSolve  the first right answer to this question (the server's solved_at was empty until now): the page may show
              its Share button. Never on a repeat.
  streak      my activity streak (days in a row with practice), points: my points today.
It never raises: a practice answer must not fail because of sharing.

`card_record` works out what a card says from my own records (never from the browser), for both the public share
card (app/social/shares.py) and the private card to friends (app/social/friends.py): a streak, today's finished set,
a solved coding / SQL problem, a solved aptitude / pseudocode / technical MCQ question, a finished mock test, an
AI-checked essay or a learning-path task done with proof.

DPDP: the once-a-day marks are in social_marks (retention entry "share_milestones"), deleted by a TTL index 3 days
after the day (only today's matter), erased with the account and listed in "Download my data" (shares.export).
"""

import logging
from datetime import datetime, timedelta
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from pymongo.errors import DuplicateKeyError

from app.core.db import (
    APTITUDE_ANSWERS,
    CODING_PROGRESS,
    DAILY_PROGRESS,
    ESSAYS,
    MOCK_ATTEMPTS,
    POINTS_DAYS,
    ROADMAP_PROGRESS,
    SOCIAL_MARKS,
)
from app.core.errors import ApiError
from app.core.time import now
from app.seek import points
from app.seek import points_rules as P
from app.social import rules as S

log = logging.getLogger("nm7.share")

OFFER_KEEP = timedelta(days=3)


async def offer_once(db, uid: str, what: str, at: datetime) -> bool:
    """True the first time `what` ("panel" or "note") is offered to this person on this IST day."""
    try:
        await db[SOCIAL_MARKS].insert_one(
            {
                "_id": S.offer_key(uid, what, at),
                "user_id": uid,
                "kind": f"practice_{what}",
                "day": P.ist_day(at),
                "created_at": at,
                "expires_at": at + OFFER_KEEP,
            }
        )
        return True
    except DuplicateKeyError:
        return False


async def after_practice(db, uid: str, *, in_set: bool, got: int, first_solve: bool,
                         at: datetime | None = None) -> dict[str, Any]:  # fmt: skip
    """The `share` block of a solve response (see the module docstring). Never raises."""
    out: dict[str, Any] = {"panel": False, "note": False, "firstSolve": bool(first_solve), "streak": 0, "points": 0}
    try:
        t = at or now()
        day = P.ist_day(t)
        set_done = False
        if in_set:
            prog = await db[DAILY_PROGRESS].find_one({"_id": f"{uid}:{day}"}, {"complete": 1})
            set_done = bool((prog or {}).get("complete"))
        row = await db[POINTS_DAYS].find_one({"_id": f"{uid}:{day}"}, {"count": 1, "points": 1}) or {}
        first_today = got > 0 and int(row.get("count") or 0) == 1
        offer = S.practice_offer(first_solve=first_solve, set_done=set_done, first_today=first_today)
        if offer["panel"]:
            offer["panel"] = await offer_once(db, uid, "panel", t)
        if offer["note"]:
            offer["note"] = await offer_once(db, uid, "note", t)
        streak = 0
        if offer["panel"] or offer["note"]:
            streak = P.stats(await points.day_rows(db, uid, end=day), day)["currentStreak"]
        out.update(offer, streak=streak, points=int(row.get("points") or 0), day=day)
    except Exception:  # noqa: BLE001
        log.exception("share: after practice")
    return out


# ---------- what a card says (from my own records) ----------

NOT_SOLVED = ApiError(404, "not_solved", "Solve this first, then share it.")


async def _streak(db, uid: str) -> tuple[int, int]:
    day = P.ist_day(now())
    rows = await points.day_rows(db, uid, end=day)
    return P.stats(rows, day)["currentStreak"], int((rows.get(day) or {}).get("points") or 0)


async def card_record(db, uid: str, kind: str, item: str | None) -> dict[str, Any]:
    """{action, card, problem?} for one thing I did; ApiError when it isn't mine or isn't done. `card` is the private
    card payload (rules.card_payload)."""
    item = item or ""
    if kind in ("streak", "daily"):
        streak, today = await _streak(db, uid)
        if kind == "daily":
            day = P.ist_day(now())
            if not (await db[DAILY_PROGRESS].find_one({"_id": f"{uid}:{day}"}, {"complete": 1}) or {}).get("complete"):
                raise ApiError(409, "not_done", "Finish all of today’s Daily practice first.")
            action = S.DAILY_TEXT
        else:
            if streak < 1:
                raise ApiError(409, "no_streak", "Practise something today to start your streak, then share it.")
            action = S.streak_text(streak)
        card = S.card_payload("streak", action=action, route="/me/practice/daily", streak=streak, points=today)
        return {"action": action, "card": card}
    if kind == "solve":
        found = points.problem_of(item)
        doc = None
        if found:
            doc = await db[CODING_PROGRESS].find_one({"_id": f"{uid}:{item}"}, {"started_at": 1, "solved_at": 1})
        if not found or not (doc or {}).get("solved_at"):
            raise NOT_SOLVED
        pkind, level = found
        action = S.solve_text(None, pkind, level, S.minutes(doc.get("started_at"), doc.get("solved_at")))
        route = S.practice_route(pkind, item)
        return {
            "action": action,
            "problem": {"kind": pkind, "id": item},
            "card": S.card_payload("solved", action=action, route=route, level=level),
        }
    if kind == "answer":
        from app.seek.aptitude import qid_topic

        topic = qid_topic(item)
        doc = await db[APTITUDE_ANSWERS].find_one({"_id": f"{uid}:{item}"}, {"solved": 1}) if topic else None
        if not topic or not (doc or {}).get("solved"):
            raise NOT_SOLVED
        level = S.QID_LEVEL.get(item.rsplit("-", 1)[-1][:1])
        action = S.answer_text(topic, level)
        route = f"/me/practice/aptitude/{topic}?q={item}"
        return {"action": action, "card": S.card_payload("solved", action=action, route=route, level=level)}
    if kind == "mock":
        from app.seek.mock.engine import catalog

        try:
            oid = ObjectId(item)
        except (InvalidId, TypeError):
            raise ApiError(404, "not_found", "This test attempt isn't here.") from None
        a = await db[MOCK_ATTEMPTS].find_one(
            {"_id": oid, "user_id": uid, "status": "finished"}, {"test_id": 1, "summary.pct": 1}
        )
        if not a:
            raise ApiError(404, "not_found", "This test attempt isn't here.")
        name = (catalog().get(a.get("test_id")) or {}).get("name") or "company"
        pct = (a.get("summary") or {}).get("pct")
        action = S.mock_text(name, pct)
        score = int(round(float(pct))) if isinstance(pct, int | float) else 0
        card = S.card_payload("score", action=action, route="/me/practice/mock", score=score, out_of=100)
        return {"action": action, "card": card}
    if kind == "essay":
        try:
            oid = ObjectId(item)
        except (InvalidId, TypeError):
            raise ApiError(404, "not_found", "This essay isn't here.") from None
        d = await db[ESSAYS].find_one({"_id": oid, "user_id": uid, "state": "checked"}, {"feedback.scores.overall": 1})
        overall = (((d or {}).get("feedback") or {}).get("scores") or {}).get("overall")
        if not isinstance(overall, int | float) or isinstance(overall, bool):
            raise ApiError(404, "not_found", "Get this essay checked first, then share it.")
        action = S.essay_text(overall)
        route = "/me/practice/aptitude/essay"
        card = S.card_payload("score", action=action, route=route, score=overall, out_of=10)
        return {"action": action, "card": card}
    if kind == "proof":
        from app.seek.roadmap_proofs import TASK, proof_of
        from app.seek.roadmaps import SLUG

        slug, _, tid = item.partition(":")
        ok = SLUG.match(slug) and TASK.match(tid)
        doc = await db[ROADMAP_PROGRESS].find_one({"_id": f"{uid}:{slug}"}, {f"tasks.{tid}": 1}) if ok else None
        task = ((doc or {}).get("tasks") or {}).get(tid) or {}
        if not task.get("done") or not proof_of(task):
            raise ApiError(404, "not_done", "Mark this task as done with proof first, then share it.")
        card = S.card_payload("solved", action=S.PROOF_TEXT, route=f"/me/learn/{slug}")
        return {"action": S.PROOF_TEXT, "card": card}
    if kind == "contest":  # "Rank N of M" from my final contest result (app/contests)
        from app.contests import service as contests

        line = await contests.share_line(db, item, uid)
        route = f"/me/practice/contests/{item}"
        card = S.card_payload("score", action=line["text"], route=route, score=line["score"])
        return {"action": line["text"], "card": card}
    if kind == "course":  # nm7 Courses: a whole course finished (every lesson and chapter quiz: its certificate)
        from app.lessons import catalog as courses
        from app.lessons.router import finished

        if item not in courses.LESSONS or not await finished(db, uid, item):
            raise ApiError(404, "not_done", "Finish every lesson and chapter quiz of this course first, then share it.")
        action = S.course_text(item)
        return {"action": action, "card": S.card_payload("solved", action=action, route=f"/me/courses/{item}")}
    raise ApiError(404, "not_found", "This can’t be shared.")
