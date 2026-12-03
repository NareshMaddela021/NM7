"""Auto Apply 2.0: "Make an apply kit for this job", on demand, from any job on a company's own site (the job page and
the job cards).

The kit is the one the morning run makes for a Ready job (app/autoapply/v2engine.py, "Ready for one tap"): the same
item in Jobs ready (state "ready", channel One tap) and the same tailored version (app/autoapply/tailoring.build: the
resume only reordered and rephrased, the truth check, the cover note and the ready answers). Nothing here tailors on
its own, so the Nm7 Apply helper (extension/) finds the kit the same way it finds the others (GET /api/helper/kits).

Rules:
  - only a job whose apply step is on the company's own page (apply method "link"), open, not a dead link; never a
    job on Nm7 (those use Apply / instant apply);
  - works whether the candidate's Auto Apply is on, paused or never set up: it reads their rules only for the facts
    tailoring may use (notice period, cities) and never turns Auto Apply on;
  - behind the 2.0 launch switch (app/autoapply/access.py), like Jobs ready and the helper: while it is OFF only the
    listed testers, admins and demo accounts see the button;
  - a job that already has a kit gets that kit back (no new tailoring, no AI spent, not counted);
  - at most KITS_PER_DAY new kits per candidate per India day (counted on the items, `kit_day`, together with the kits
    from jobs pasted from job platforms: app/integrations/platforms.py);
  - the AI is the tailoring's own, counted in the daily AI allowance (app/core/ai_quota.py, "autoapply_tailor") and
    the site's daily cap; when either is used up the kit is still made from the rules version and the candidate is
    told so in plain words. Demo and review accounts never use the AI.

Data: nothing new is kept. The kit is an Auto Apply item and its tailored version (auto_items, auto_copies), erased
with the account (app/me/erase.py); the candidate asked for it by tapping the button, and nothing goes to the company.

  GET  /api/apply-kit              may this visitor make kits? (signed out: whether to show the button at all), kits
                                   left today, whether the helper is paired, the Add to Chrome link
  POST /api/apply-kit/{job_id}     make (or get back) the kit for this job and put it in Jobs ready
"""

from typing import Any
from urllib.parse import urlparse

from fastapi import APIRouter

from app.audit import audit
from app.auth.deps import CurrentAuth, MaybeAuth
from app.autoapply import access, engine, learning, onetap, score, tailoring, v2engine
from app.autoapply.settings import resume_for
from app.core import reviewer
from app.core.db import APPLICATIONS, AUTO_ITEMS, DB, HELPER_TOKENS, JOBS, PLATFORM_KITS, USERS
from app.core.errors import ApiError
from app.core.time import ist_day, now
from app.jobs import fit as fitmod
from app.site import get_site

router = APIRouter(prefix="/api/apply-kit", tags=["apply kit"])

KITS_PER_DAY = 10
READY_PATH = "/me/auto-apply/v2?tab=ready"
REASON = "asked"  # the item's Ready reason (app/autoapply/forms/service.py REASONS)
REMAKE = ("suggested", "skipped", "expired", "withdrawn", "ready")  # an item that may become this kit
DONE = ("applied", "sent", "opened")  # already applied through Auto Apply
APPLIED = ("applied", "viewed", "shortlisted", "interview", "offer", "rejected", "no_reply")  # in My applications

LIMIT_TEXT = (
    f"You’ve made {KITS_PER_DAY} apply kits today, the most for one day. You can make more tomorrow. "
    "The kits you made are in Jobs ready."
)
AI_TEXT = (
    "Today’s AI tailoring is used up, so this kit uses your own resume lines, only reordered. It is still ready to use."
)
NOT_SEEKER = "Apply kits are for job seekers. Sign in with your job seeker account to make one."


def _who(auth) -> str:
    """signed_out / not_seeker / customer"""
    if not auth:
        return "signed_out"
    return "customer" if auth.user.role == "customer" else "not_seeker"


def company_site_job(j: dict[str, Any] | None) -> bool:
    """A job applied to on the company's own page (the careers-site and collected jobs), never one on Nm7."""
    a = (j or {}).get("apply") or {}
    return a.get("method") == "link" and str(a.get("url") or "").startswith(("https://", "http://"))


async def kits_today(db, uid: str, day: str | None = None) -> int:
    """New kits today: these, and the kits from jobs pasted from job platforms (Integrations, the same daily limit)."""
    q = {"user_id": uid, "kit_day": day or ist_day()}
    return await db[AUTO_ITEMS].count_documents(q) + await db[PLATFORM_KITS].count_documents(q)


async def _paired(db, uid: str) -> bool:
    q = {"user_id": uid, "revoked_at": None, "expires_at": {"$gt": now()}}
    return bool(await db[HELPER_TOKENS].find_one(q, {"_id": 1}))


async def _helper(db, uid: str, site: dict[str, Any]) -> dict[str, Any]:
    from app.autoapply.helper import install_link

    return {"paired": await _paired(db, uid), "storeUrl": install_link(site)}


async def status(db, auth) -> dict[str, Any]:
    site = await get_site(db)
    who = _who(auth)
    if who == "signed_out":  # the button invites sign-in only where signing in could give it
        return {"on": bool(site["auto_apply_v2"].get("public")), "signedIn": False}
    if who == "not_seeker" or not await access.for_user(db, auth.user.id, site):
        return {"on": False, "signedIn": True}
    uid = auth.user.id
    used = await kits_today(db, uid)
    return {"on": True, "signedIn": True, "limit": KITS_PER_DAY, "left": max(0, KITS_PER_DAY - used),
            "readyPath": READY_PATH, **await _helper(db, uid, site)}  # fmt: skip


def _extra(j: dict[str, Any], parts: dict[str, Any] | None, day: str) -> dict[str, Any]:
    out = {**v2engine._item_extra(parts, j)} if parts else {"v2": True}
    return {**out, "channel_v2": "one_tap", "reason": REASON, "kit_day": day}  # no ready_day (Auto Apply's own count)


async def _parts(db, uid: str, r: dict[str, Any], j: dict[str, Any], a: dict[str, Any]) -> dict[str, Any] | None:
    """The match score parts the morning run would give this job (shown on the Jobs ready card), when the resume can
    be read; the kit is made either way."""
    p = fitmod.Person(r)
    if not p.usable():
        return None
    f = (await fitmod.fits(db, uid, p, [j]))[j["_id"]]
    level = int(((await db[USERS].find_one({"_id": uid}, {"vetting": 1}) or {}).get("vetting") or {}).get("level") or 0)
    return score.parts(j, f, a, level, await learning.penalties(db, uid), now())


def _out(it: dict[str, Any], j: dict[str, Any], reused: bool, note: str, left: int, helper: dict) -> dict[str, Any]:
    url = onetap.apply_url(it, j)
    return {
        "kit": {"id": it["_id"], "job": v2engine._job(it), "applyUrl": url, "applyHost": urlparse(url).hostname or ""},
        "reused": reused,
        "aiNote": note,
        "left": left,
        "limit": KITS_PER_DAY,
        "readyPath": READY_PATH,
        **helper,
    }


async def make(db, uid: str, job_id: str) -> dict[str, Any]:
    site = await get_site(db)
    if not await access.for_user(db, uid, site):
        raise ApiError(404, "not_found", "Not found.")
    j = await db[JOBS].find_one({"_id": job_id})
    if not j:
        raise ApiError(404, "not_found", "This job isn’t on Nm7 any more.")
    if not company_site_job(j):
        raise ApiError(409, "not_company_site", "This job is applied to on Nm7. Use Apply on the job instead.")
    if onetap.closed_reason(j):
        raise ApiError(409, "closed", "This job has closed, so there is nothing to apply to.")
    u = await db[USERS].find_one({"_id": uid}) or {"_id": uid}
    helper = await _helper(db, uid, site)
    it = await db[AUTO_ITEMS].find_one({"user_id": uid, "job_id": job_id})
    if it and it["state"] in DONE:
        raise ApiError(409, "already_applied", "You’ve already applied to this job. It’s in your tracker.")
    if it and it["state"] == "ready" and it.get("copy_id") and it.get("v2"):  # the kit is there: never made twice
        return _out(it, j, True, "", max(0, KITS_PER_DAY - await kits_today(db, uid)), helper)
    if it and it["state"] not in REMAKE:
        raise ApiError(409, "in_progress", "Auto Apply is already working on this job. You can see it in your tracker.")
    app = await db[APPLICATIONS].find_one({"user_id": uid, "job_id": job_id}, {"status": 1})
    if app and app.get("status") in APPLIED:
        raise ApiError(409, "already_applied", "You’ve already applied to this job. It’s in My applications.")
    r = await resume_for(db, uid)
    if not r:
        raise ApiError(409, "no_resume", "Make a resume on Nm7 first. The kit is made from it.")
    day = ist_day()
    used = await kits_today(db, uid, day)
    if used >= KITS_PER_DAY:
        raise ApiError(429, "kit_limit", LIMIT_TEXT, headers={"Retry-After": "86400"})
    a = u.get("auto_apply") or {}  # read only (notice period, cities): Auto Apply may be off or never set up
    extra = _extra(j, await _parts(db, uid, r, j, a), day)
    if it:  # a suggestion, a skipped or withdrawn job: it becomes this kit
        await db[AUTO_ITEMS].update_one(
            {"_id": it["_id"]},
            {"$set": {**extra, "state": "ready", "updated_at": now()},
             "$unset": {"counted_day": "", "remind_at": "", "reminded_at": "", "opened_at": ""}},
        )  # fmt: skip
        it = await db[AUTO_ITEMS].find_one({"_id": it["_id"]})
    else:
        it = await engine._item(db, u, j, "ready", **extra)
        if not it:  # made at the same moment by another tap: that one
            it = await db[AUTO_ITEMS].find_one({"user_id": uid, "job_id": job_id})
            if it and it["state"] == "ready" and it.get("copy_id"):
                return _out(it, j, True, "", max(0, KITS_PER_DAY - await kits_today(db, uid)), helper)
            if not it or it["state"] != "ready":
                raise ApiError(409, "in_progress", "This job is already on its way. Please try again in a moment.")
    use_ai = not (u.get("demo") or reviewer.is_reviewer(u))  # made-up people never use the AI
    copy = await tailoring.build(db, uid, r, j, a, use_ai=use_ai)
    await db[AUTO_ITEMS].update_one({"_id": it["_id"]}, {"$set": {"copy_id": copy["_id"]}})
    it["copy_id"] = copy["_id"]
    note = AI_TEXT if (copy.get("stats") or {}).get("ai") == "limited" else ""
    await audit(
        db, uid, "auto_apply.v2_job_kit", target=job_id, data={"source": copy.get("source"), "ai_limited": bool(note)}
    )
    return _out(it, j, False, note, max(0, KITS_PER_DAY - used - 1), helper)


@router.get("")
async def get_status(auth: MaybeAuth, db: DB) -> dict[str, Any]:
    return await status(db, auth)


@router.post("/{job_id}")
async def post_kit(job_id: str, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    if _who(auth) == "not_seeker":
        raise ApiError(403, "wrong_role", NOT_SEEKER)
    return await make(db, auth.user.id, job_id)
