# ruff: noqa: E501  (prompt texts)
"""Code playground STEP C: the AI tutor. Three things, each one AI answer within the existing AI limits (core/ai_quota
"tutor": 15 a person a day, inside the site's daily cap):

  POST /api/me/playground/tutor {mode, language, code, error?, problem?, lang}
       mode "explain"  what the error means and where to look (not the fixed code)
            "hint"     the next small step for a practice problem / challenge, never the full answer
            "review"   a short review: what is good, what to improve (readability, edge cases, approach)
       -> {lines: [...], ai: true}
  GET  /api/me/playground/tutor/status  -> {on, reason?, message?}: whether the tutor may answer me right now

Hints off: while the person is in a timed coding round (a mock interview, a company coding test, a college practice
set or a drive-day round: app/playground/coding.py, `hints` is never on there) or in a skill check (its questions or
its practical / coding task), the tutor refuses with 403 "hints_off". The server decides from its own records and
clock (the round's ends_at + GRACE, not sent or finished), never from anything in the request, so a crafted call from
another tab or a script gets the same answer. It comes back on its own when the round ends or is sent. The page hides
the tutor's buttons then (status), but the server is what enforces it.

The answer is checked before it is sent: 1-6 short lines, no code blocks and no long code (a hint or an explanation
must not hand over a solution), no promises. A problem's statement and visible samples go to the AI; its hidden tests
never do. Nothing is stored (no code, no answer). When there is no AI (no key, the limit, the site cap, the AI down),
the answer is 429 / 503 and the page shows tips worked out from the error by rules instead (in the person's language).
"""

import logging
import re
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CurrentAuth
from app.core import ai_quota, claude
from app.core.config import get_settings
from app.core.db import DB, PLAYGROUND_TESTS, SKILL_ATTEMPTS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.playground import coding as RK
from app.playground import problems as PB

log = logging.getLogger("nm7.playground.tutor")
me = APIRouter(prefix="/api/me/playground", tags=["playground"])

MODES = ("explain", "hint", "review")
LANGS = {
    "en": "simple English",
    "te": "simple Telugu (Telugu script; code words stay in English)",
    "hi": "simple Hindi (Devanagari; code words stay in English)",
}
SCHEMA = {"type": "object", "properties": {"lines": {"type": "array", "items": {"type": "string"}}}, "required": ["lines"],
          "additionalProperties": False}  # fmt: skip
NO_AI = "The AI tutor isn't available right now. The tips below come from the error itself."
PROMISE = re.compile(r"\b(guarantee|placement|job offer|100%)\b", re.I)
CODEY = re.compile(
    r"(^\s*(def |for |while |if |return |print\(|console\.log|function |const |let |import |class ))"  # a statement
    r"|[;{}]\s*$"  # a line of C-like code
    r"|^\s*[A-Za-z_][\w, ]*\s*[-+*/]?=\s*\S"  # an assignment
    r"|\b\w+\([^)]*\)\.\w+\("  # chained calls: input().split(
)

HINTS_OFF = {
    "round": "Hints are off during this round. The AI tutor comes back when the round ends.",
    "skill_check": "Hints are off during your skill check. The AI tutor comes back when it ends.",
}

ASK = {
    "explain": "Explain this error to a beginner: what it means, and which line or idea to look at. Do NOT write the corrected code or a full solution; at most one short code word in backticks.",
    "hint": "Give ONE next small step (a hint) towards solving the problem. Never give the full solution or code that solves it; at most one short code word in backticks. Ask a guiding question if useful.",
    "review": "Review this code briefly: one thing done well, then the most useful improvements (names, structure, edge cases, the approach). Do not rewrite the code.",
}


class TutorIn(CamelModel):
    mode: str = Field(max_length=10)
    language: str = Field(max_length=20)
    code: str = Field("", max_length=8000)
    error: str = Field("", max_length=4000)
    problem: str | None = Field(None, max_length=40)
    lang: str = Field("en", max_length=5)


def check(mode: str):
    def ok(raw: Any) -> list[str]:
        lines = raw.get("lines") if isinstance(raw, dict) else None
        if not isinstance(lines, list) or not 1 <= len(lines) <= 6:
            raise claude.Unusable("count")
        out = []
        for line in lines:
            s = " ".join(str(line).split())
            if not s or len(s) > 400 or "```" in s or PROMISE.search(s):
                raise claude.Unusable("unsafe")
            if mode != "review" and CODEY.search(s):
                raise claude.Unusable("code")  # a line of code: could be the answer
            out.append(s)
        return out

    return ok


def prompt(body: TutorIn) -> str:
    parts = [
        "You are a patient coding tutor on Nm7, a careers site for Indian students. "
        f"Answer in {LANGS.get(body.lang, LANGS['en'])}, in 1 to 6 short lines (each a sentence or two). {ASK[body.mode]}",
        f"Language: {body.language}.",
    ]
    p = PB.BY_ID.get(body.problem or "")
    if p:  # the statement and visible samples only: never the hidden tests
        samples = "\n".join(f"input: {s['stdin']!r} -> output: {s['expected']!r}" for s in p["samples"])
        parts.append(f"The problem: {p['text']['en']}\nExamples:\n{samples}")
    parts.append(f"The student's code:\n<code>\n{body.code}\n</code>")
    if body.error:
        parts.append(f"The error:\n<error>\n{body.error}\n</error>")
    return "\n\n".join(parts)


async def hints_off(db, uid: str) -> str | None:
    """Why the tutor may not answer this person now ("round" / "skill_check"), or None. The server's records only."""
    t = now()
    if await db[PLAYGROUND_TESTS].find_one(
        {"user_id": uid, "submission": None, "hints": {"$ne": True}, "ends_at": {"$gt": t - RK.GRACE}}, {"_id": 1}
    ):
        return "round"  # a timed round not sent yet whose time (with the network's grace) is not over
    if await db[SKILL_ATTEMPTS].find_one(
        {"user_id": uid, "$or": [{"submitted_at": None, "ends_at": {"$gt": t}},  # the questions
                                 {"task.status": "started", "task.ends_at": {"$gt": t - RK.GRACE}}]},  # the task
        {"_id": 1},
    ):  # fmt: skip
        return "skill_check"
    return None


@me.get("/tutor/status")
async def tutor_status(auth: CurrentAuth, db: DB) -> dict[str, Any]:
    why = await hints_off(db, auth.user.id)
    return {"on": False, "reason": why, "message": HINTS_OFF[why]} if why else {"on": True}


@me.post("/tutor")
async def tutor(body: TutorIn, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    why = await hints_off(db, auth.user.id)  # first: before the AI limits are touched
    if why:
        raise ApiError(403, "hints_off", HINTS_OFF[why])
    if body.mode not in MODES:
        raise ApiError(400, "mode", "Pick explain, hint or review.")
    if not body.code.strip():
        raise ApiError(400, "code", "Write some code first.")
    if body.mode == "explain" and not body.error.strip():
        raise ApiError(400, "error", "Run the code first: there is no error to explain.")
    if not get_settings().anthropic_api_key:
        raise ApiError(503, "no_ai", NO_AI)
    try:
        await ai_quota.take(db, "tutor", auth.user.id)
    except ai_quota.CapReached:
        raise ApiError(503, "no_ai", NO_AI) from None
    try:
        lines = await claude.ask_models("playground tutor", [{"type": "text", "text": prompt(body)}], SCHEMA, check(body.mode),
                                        max_tokens=700, effort="low", timeout_s=25, retries=1)  # fmt: skip
    except Exception as e:  # unusable, API down: the page's rule-based tips
        log.info("tutor: %s", type(e).__name__)
        await ai_quota.note(db, "tutor", "failed")
        raise ApiError(503, "no_ai", NO_AI) from None
    return {"lines": lines, "ai": True}
