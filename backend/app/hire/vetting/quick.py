"""The 10-minute check before applying (skill check short form): for data analyst, customer support and sales jobs,
the job page offers "Take a 10-minute check to add a Verified tag". It never blocks applying; it is optional.

The check is the V2 engine itself (router.py: POST /api/me/skill-checks/start {quick: true}): the role's existing
question bank, 10 questions in 10 minutes (15 with extra time), the same monitoring consent, honesty pledge (T9),
integrity scoring and retake limits (its own window: a quick check never uses up the full check's try, or back). No
practical task. A pass (70 or more) gives a "Verified" tag for 90 days, as the engine's own rule (E.verified) says:
unless the integrity level is "Needs retest". That flag never rejects anyone (and no automatic retest either): the
attempt goes to the existing human review (Admin -> Skill checks -> Integrity queue) and the tag waits; a person
clears it (the tag is added) or holds it.

The tag is shown to a company only with the person's consent, per application: the apply step's "Add my Verified tag"
box (unticked by default). Then the application the company sees carries it, and an email application's letter gets
one line with a verification link (/verified/<token>: first name, role, score, date, still valid or not; nothing
else). Auto Apply 2.0 has the same tick for all its applications (Rules → "Add my Verified tag",
app/autoapply/verified.py): every channel it sends then carries the current tag. Tags are kept until 30 days after they end (a TTL index), and removed with the account.

  GET /api/public/vetting/verified/{token}     what the verification link shows
"""

import re
import secrets
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter

from app.audit import audit
from app.core.config import get_settings
from app.core.db import DB, USERS, VETTING_QUICK
from app.core.errors import ApiError
from app.core.time import now
from app.hire.vetting import engine as E
from app.hire.vetting.roles import BY_TEST
from app.me.service import ms
from app.trust import retention as R

public = APIRouter(prefix="/api/public/vetting", tags=["vetting"])

QUESTIONS = 10
MINUTES = 10
KEEP_AFTER = timedelta(days=30)  # a tag record is deleted this long after it ends (the verification link then says so)
R.register(R.DataType("quick_tags", "Verified tags from the 10-minute check (role, score, dates, link)", 120, 30, 120,
                      VETTING_QUICK, field="at",
                      note="Daily job; an expiry index also removes them 30 days after the tag ends"))  # fmt: skip

# the job title words that point to each check (the role registry's test names); first match wins
MATCH: list[tuple[str, re.Pattern[str]]] = [
    ("SQL", re.compile(r"\bdata\s*analy|\b(mis|bi|reporting|business intelligence)\s+(analyst|executive)\b", re.I)),
    (
        "Customer support",
        re.compile(
            r"customer\s*(support|service|care|success|relations)|help\s*desk|call\s*cent(er|re)|\bbpo\b|"
            r"\bsupport\s+(executive|associate|agent|specialist)",
            re.I,
        ),
    ),  # fmt: skip
    ("Sales", re.compile(r"\bsales\b|business development|\bbde\b|tele\s*sales|inside sales", re.I)),
]
TESTS = tuple(t for t, _ in MATCH)


def match(title: str) -> dict[str, Any] | None:
    """The role (from the registry) whose 10-minute check fits this job title, else None."""
    for test, rx in MATCH:
        if rx.search(title or ""):
            return BY_TEST[test]
    return None


def total_ms(extra_time: bool = False) -> int:
    return int(MINUTES * 60 * (E.EXTRA_TIME if extra_time else 1)) * 1000


def verify_url(token: str) -> str:
    return f"{get_settings().site_url.rstrip('/')}/verified/{token}"


def tag_out(tag: dict[str, Any] | None, t: datetime | None = None) -> dict[str, Any] | None:
    """For the person: {status: verified | review | held | expired, ...}."""
    if not tag:
        return None
    t = t or now()
    status = tag["status"]
    if status == "verified" and tag["expires_at"] <= t:
        status = "expired"
    role = BY_TEST.get(tag["test"]) or {}
    return {"status": status, "test": tag["test"], "slug": role.get("slug", ""), "role": role.get("role", ""),
            "score": tag.get("score"), "at": ms(tag.get("at")), "expiresAt": ms(tag.get("expires_at")),
            "url": verify_url(tag["token"]) if status == "verified" else None}  # fmt: skip


async def tag_of(db, uid: str, test: str) -> dict[str, Any] | None:
    return await db[VETTING_QUICK].find_one({"user_id": uid, "test": test})


async def current(db, uid: str, test: str) -> dict[str, Any] | None:
    """The person's tag for this check while it is verified and not ended, else None."""
    tag = await tag_of(db, uid, test)
    return tag if tag and tag["status"] == "verified" and tag["expires_at"] > now() else None


async def _set(db, a: dict[str, Any], status: str, t: datetime) -> dict[str, Any]:
    old = await tag_of(db, a["user_id"], a["skill"])
    if old and old["status"] == "verified" and old["expires_at"] > t and status != "verified":
        return old  # a later attempt waiting for a person never takes a current tag away
    # the token stays the same, so links already sent keep working
    rec = {"user_id": a["user_id"], "test": a["skill"], "status": status, "score": a.get("score"), "at": t,
           "expires_at": t + E.VALID, "delete_at": t + E.VALID + KEEP_AFTER, "attempt_id": a["_id"],
           "token": (old or {}).get("token") or secrets.token_urlsafe(16)}  # fmt: skip
    await db[VETTING_QUICK].update_one({"user_id": a["user_id"], "test": a["skill"]}, {"$set": rec}, upsert=True)
    return rec


async def on_finish(db, a: dict[str, Any], queue) -> None:
    """A finished 10-minute check: a clean pass gets the tag; a pass with anything noticed goes to a person (`queue`
    is the router's review-queue writer); a score under the pass mark changes nothing."""
    if (a.get("score") or 0) < E.PASS_MCQ:
        return
    integ = a.get("integrity") or {}
    t = now()
    if integ.get("level", "clean") != "retest":  # the engine's own rule: Watch keeps the result (E.verified)
        await _set(db, a, "verified", t)
        await audit(db, a["user_id"], "vetting.quick_verified", data={"skill": a["skill"]})
        return
    await _set(db, a, "review", t)
    await queue(db, "integrity", a, {"reasons": integ.get("reasons") or [], "points": integ.get("points"),
                                     "stage": "quick"})  # fmt: skip


async def decided(db, a: dict[str, Any], decision: str) -> None:
    """Admin's decision on a flagged 10-minute check: clear adds the tag, hold keeps it off."""
    if (a.get("score") or 0) < E.PASS_MCQ:
        return
    tag = await tag_of(db, a["user_id"], a["skill"])
    if tag and tag.get("attempt_id") != a["_id"] and tag["at"] > a["submitted_at"]:
        return  # a newer attempt has its own record
    await _set(db, a, "verified" if decision == "clear" else "held", now())


async def for_job(db, uid: str, j: dict[str, Any]) -> dict[str, Any] | None:
    """The job page's prompt: {test, slug, role, questions, minutes, tag} for a matching job, else None."""
    role = match(j.get("title") or "")
    if not role:
        return None
    return {"test": role["test"], "slug": role["slug"], "role": role["role"], "questions": QUESTIONS,
            "minutes": MINUTES, "tag": tag_out(await tag_of(db, uid, role["test"]))}  # fmt: skip


async def for_application(db, uid: str, j: dict[str, Any], t: datetime) -> dict[str, Any] | None:
    """The tag snapshot stored with an application the person chose to add it to (their consent, with its time)."""
    role = match(j.get("title") or "")
    tag = await current(db, uid, role["test"]) if role else None
    if not tag:
        return None
    return {"test": tag["test"], "role": role["role"], "score": tag["score"], "at": tag["at"],
            "expires_at": tag["expires_at"], "token": tag["token"], "consent_at": t}  # fmt: skip


def application_out(v: dict[str, Any] | None) -> dict[str, Any] | None:
    """What the company sees on an application that carries the tag."""
    if not v:
        return None
    return {"role": v["role"], "score": v["score"], "minutes": MINUTES, "at": ms(v["at"]),
            "expiresAt": ms(v["expires_at"]), "url": verify_url(v["token"])}  # fmt: skip


def letter_line(v: dict[str, Any]) -> str:
    """The line an email application's letter gets."""
    return (f"Verified by Nm7: I passed the 10-minute {v['role']} check ({v['score']}/100). "
            f"Check it here: {verify_url(v['token'])}")  # fmt: skip


@public.get("/verified/{token}")
async def verified_page(token: str, db: DB) -> dict[str, Any]:
    tag = await db[VETTING_QUICK].find_one({"token": token[:64]}) if len(token) >= 16 else None
    if not tag or tag["status"] not in ("verified",):
        raise ApiError(404, "not_found", "This verification link isn’t valid any more.")
    u = await db[USERS].find_one({"_id": tag["user_id"]}, {"name": 1}) or {}
    role = BY_TEST.get(tag["test"]) or {}
    return {"name": (u.get("name") or "").split(" ")[0], "role": role.get("role", tag["test"]), "score": tag["score"],
            "minutes": MINUTES, "questions": QUESTIONS, "at": ms(tag["at"]), "expiresAt": ms(tag["expires_at"]),
            "current": tag["expires_at"] > now()}  # fmt: skip
