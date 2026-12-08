"""Written English: one AI check of an essay, with the daily limit. Shared by the practice essays (router.py) and the
essay section of the mock tests (app/seek/mock/router.py).

The limit: 3 AI-checked essays per person per India calendar day (IST, Asia/Kolkata, which has no daylight saving),
counted by app/core/ai_quota.py: the count goes up atomically BEFORE the call and an attempt over the limit is rolled
back, so checks sent at the same time can never get past 3. A check that gives no usable feedback (the API is down,
both models' answers failed the checks) is given back, so 3 means 3 essays with AI feedback. The site-wide AI cap
still applies.

Outcomes: "ai" (feedback), "limit" (today's 3 are used: save and check tomorrow), "unavailable" (no key, the API is
down or the site cap is reached: "AI feedback will be added when available"), "short" (too short for an AI check).
Nothing here logs the essay.
"""

import logging
from typing import Any

import anthropic

from app.core import ai_quota, claude
from app.core.config import get_settings
from app.core.errors import ApiError
from app.seek.essay import ai
from app.seek.essay import checks as C

FEATURE = "essay"
log = logging.getLogger("nm7.essay")

UNAVAILABLE = "AI feedback will be added when available."
LIMIT = "You've used today's 3 AI checks. Your essay is saved: check it tomorrow."
SHORT = f"Write at least {C.AI_MIN_WORDS} words to get AI feedback. Here are the basic checks."


def per_day() -> int:
    return ai_quota.PER_PERSON[FEATURE]


def ai_on() -> bool:
    return bool(get_settings().anthropic_api_key)


async def left(db: Any, uid: str) -> int:
    """AI checks left today (IST) for this person."""
    return await ai_quota.left(db, FEATURE, uid)


async def check(
    db: Any, uid: str, kiosk_id: str | None, topic: dict[str, Any], text: str, *, peek: bool = False
) -> dict[str, Any]:
    """{outcome, feedback?, note}. `peek`: look at today's count first and skip the attempt when none are left (the
    queued checks, run when a page opens, so a used-up day is not counted as refused again and again)."""
    if C.words(text) < C.AI_MIN_WORDS:
        return {"outcome": "short", "note": SHORT}
    if not ai_on():
        return {"outcome": "unavailable", "note": UNAVAILABLE}
    if peek and await left(db, uid) <= 0:
        return {"outcome": "limit", "note": LIMIT}
    day = ai_quota.today()
    try:
        await ai_quota.take(db, FEATURE, uid, kiosk_id)
    except ApiError:  # this person (or this kiosk link) has used today's checks
        return {"outcome": "limit", "note": LIMIT}
    except ai_quota.CapReached:
        return {"outcome": "unavailable", "note": UNAVAILABLE}
    stats: dict[str, Any] = {}
    try:
        feedback = await ai.call_model(topic, text, stats)
    except (claude.Unusable, anthropic.APIError) as e:
        await ai_quota.note(db, FEATURE, "failed")
        await ai_quota.give_back(db, FEATURE, uid, kiosk_id, day)
        log.warning("essay check failed: %s", claude.error_kind(e))
        return {"outcome": "unavailable", "note": UNAVAILABLE}
    except Exception as e:  # a bug or a lost connection: never an error page, never the essay in the log
        await ai_quota.note(db, FEATURE, "failed")
        await ai_quota.give_back(db, FEATURE, uid, kiosk_id, day)
        log.error("essay check failed: %s", type(e).__name__)
        return {"outcome": "unavailable", "note": UNAVAILABLE}
    if stats.get("fallback"):
        await ai_quota.note(db, FEATURE, "fallback")
        if stats.get("reason"):
            await ai_quota.note(db, FEATURE, f"unusable:{stats['reason']}")
    if feedback.get("dropped"):
        await ai_quota.note(db, FEATURE, "dropped", by=int(feedback["dropped"]))
    log.info("essay check: model=%s mistakes=%d", stats.get("model", ""), len(feedback["mistakes"]))
    return {"outcome": "ai", "feedback": {k: v for k, v in feedback.items() if k != "dropped"}, "note": ""}
