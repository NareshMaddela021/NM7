"""Auto Apply 2.0: "Your first pick". Right after a job seeker finishes the quick start (and on My dashboard while they
have no apply kit yet), Nm7 picks the one live job that matches them best and makes its apply kit, so the first thing
they see is a real job with a resume tailored to it.

The pick:
  - open jobs only (the job board's live filter; demo accounts: the demo jobs), never one they applied to or that
    Auto Apply already has;
  - the Auto Apply 2.0 match score (app/autoapply/score.py, on the job board's own fit), the hard rules
    (engine.skip_reason: dead links, scam flags, reports, low-trust or paused companies), their level (engine.level_ok:
    never a job asking for clearly more years; 1 Dec: app/jobs/levelfit.py, so a student or fresher never gets a
    Senior / Lead / Manager title or a 3+ year job, and a senior person no internship) and their own choices:
    cities / remote and experience from their Auto Apply rules, else the job alert, else the quick start's answers;
    a job in the role they named ranks first, a job at their own level before one next to it;
  - at least the "Suggested for you" score; below it, no pick: we say so plainly and link to Jobs;
  - 30 Nov: never a job whose title is only a place or that is abroad (engine.skip_reason, app/jobs/placecheck.py);
    a job in their cities or remote in India comes before one elsewhere.

The kit is never made a second way:
  - a job on the company's own site: jobkit.make (app/autoapply/jobkit.py), the same kit, in Jobs ready, then "open the
    company page and tap Fill in the Nm7 Apply helper";
  - a job on Nm7 or by email: the engine's own item and tailoring (engine._item, tailoring.build), the same way jobkit
    does it, waiting for approval. "Apply now" sends it only after the candidate's own tap on "Yes, send it"
    (Approve each stays), through v2engine.send: the same send path as Approve, with the company's controls, the
    company cap, the email channel's own rules and the launch switch's pairing rule checked again.
Both count in the 10 kits a day (jobkit.KITS_PER_DAY, `kit_day`) and use the tailoring's own AI allowance.

Behind the 2.0 launch switch (access.for_user), like jobkit. Data: nothing new is kept (an Auto Apply item marked
`first_pick` and its tailored version, erased with the account); the "send" tap is recorded in the audit log.

  GET  /api/first-pick              {on, hasKit, pick}: the pick (when there is one), else whether a kit exists yet
  POST /api/first-pick              pick the job and make its kit (or give back the one made before)
  POST /api/first-pick/{id}/send    {agree: true}: send this Nm7 / email application now (the candidate's approval)
"""

from datetime import timedelta
from typing import Any
from urllib.parse import urlparse

from fastapi import APIRouter, BackgroundTasks

from app.audit import audit
from app.auth.deps import CustomerAuth
from app.autoapply import access, engine, instant, jobkit, learning, onetap, rules, score, tailoring, v2engine
from app.autoapply.settings import resume_for
from app.core import reviewer
from app.core.db import APPLICATIONS, AUTO_COPIES, AUTO_ITEMS, COMPANIES, DB, JOBS, USERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import ist_day, now
from app.jobs import fit as fitmod
from app.jobs import levelfit
from app.jobs.public import live_filter
from app.orgs.ats import ats_score
from app.site import get_site

router = APIRouter(prefix="/api/first-pick", tags=["first pick"])

POOL = 200  # the newest open jobs looked at (the easy dashboard's Jobs screen looks at 100)
METHODS = ("nm7", "email", "link")
SEND = ("internal", "email")  # sent by Nm7 after the candidate's tap; one_tap: the candidate applies on the page
SHOW_DONE = timedelta(days=2)  # a sent pick stays on the dashboard this long ("Sent"), then the card goes
NO_MATCH = "No open job matches your resume and your choices well enough right now. New jobs come in every day."
SEND_TEXT = (
    "Send my application for {title} to {company}, with this resume and cover note. Nm7 shares my profile with them."
)
BANDS = {"8_plus": ["8_12", "12_15", "15_plus"]}  # the quick start's "8+ years" (app/setup/store.py ALERT_BANDS)


class SendIn(CamelModel):
    agree: bool = False


def prefs(u: dict[str, Any]) -> dict[str, Any]:
    """The candidate's choices for the pick: their Auto Apply rules, else the job alert, else the quick start."""
    a = u.get("auto_apply") or {}
    alert = u.get("job_alert") or {}
    s = ((u.get("setup") or {}).get("jobseeker") or {}).get("answers") or {}
    typed = [c.strip() for c in str(u.get("cities") or "").split(",") if c.strip()]
    cities = a.get("cities") or alert.get("cities") or s.get("cities") or typed
    remote = next((x["remote"] for x in (a, alert, s) if isinstance(x.get("remote"), bool)), True)
    exp = a.get("experience") or alert.get("experience") or BANDS.get(s.get("experience") or "", [])
    if not exp and s.get("experience"):
        exp = [s["experience"]]
    roles = a.get("roles") or alert.get("roles") or [x for x in [u.get("target_role") or s.get("job")] if x]
    student = "student" in (u.get("roles") or []) or bool((u.get("setup") or {}).get("student"))
    out = {**a, "cities": list(cities), "remote": remote, "experience": list(exp), "roles": list(roles)}
    return {**out, "student": student}


async def _taken(db, uid: str) -> list[str]:
    ids = {x["job_id"] async for x in db[AUTO_ITEMS].find({"user_id": uid}, {"job_id": 1})}
    ids |= {
        x["job_id"] async for x in db[APPLICATIONS].find({"user_id": uid, "job_id": {"$exists": True}}, {"job_id": 1})
    }
    return list(ids)


async def _sendable(db, u: dict[str, Any], j: dict[str, Any], site: dict[str, Any]) -> dict[str, Any] | None:
    """For a job on Nm7 or by email: the saved answers it goes with (None = Nm7 can't send it for them now)."""
    from app.companies import questions as qmod

    if reviewer.is_reviewer(u):
        return None
    if j["apply"]["method"] == "email":
        from app.autoapply import emailing

        return None if await emailing.ready_reason(db, u, j, site) else {}
    if instant.eligible(j):
        c = await db[COMPANIES].find_one({"_id": j["company_id"]}, instant.COMPANY_FIELDS)
        if not access.pair_ok(u, c, site["auto_apply_v2"]) or await instant.company_check(db, j, u):
            return None
    answers, missing = await engine.saved_answers(u, j)
    if missing or qmod.knockout(j.get("questions") or [], answers):
        return None
    return answers


def _near(j: dict[str, Any], a: dict[str, Any]) -> bool:
    """In one of their cities, or remote (jobs abroad are already out: engine.skip_reason); True when they named no
    city. 30 Nov: the pick prefers these over a slightly higher score elsewhere."""
    cities = [c.lower() for c in a.get("cities") or []]
    if not cities or j.get("remote"):
        return True
    return any(str(loc).lower().startswith(c) for loc in j.get("locations") or [] for c in cities)


async def best(db, u: dict[str, Any], site: dict[str, Any], r: dict[str, Any]):
    """(job, its score parts, the answers for a job Nm7 sends (None: the company's own site), the skills found) for
    the best open match, else None."""
    uid = u["_id"]
    p = fitmod.Person(r)
    if not p.usable():
        return None
    a = prefs(u)
    base = {"status": "active", "demo": True} if u.get("demo") else live_filter()
    q = {"$and": [base, {"_id": {"$nin": await _taken(db, uid)}}, {"apply.method": {"$in": list(METHODS)}}]}
    pool = await db[JOBS].find(q).sort([("posted_at", -1), ("_id", 1)]).limit(POOL).to_list(None)
    if not pool:
        return None
    t = now()
    fits = await fitmod.fits(db, uid, p, pool, save=False)
    level = int((u.get("vetting") or {}).get("level") or 0)
    pens = await learning.penalties(db, uid)
    reported = await engine._reported(db, [j["_id"] for j in pool])
    cids = list({j["company_id"] for j in pool if j.get("company_id")})
    companies = {
        c["_id"]: c
        async for c in db[COMPANIES].find({"_id": {"$in": cids}}, {"score": 1, "auto_paused": 1, "review": 1})
    }
    blocked = set(a.get("blocked_companies") or [])
    picks = []
    lvl = levelfit.person_level(  # 1 Dec: the person's level, for "a job at their own level first"
        p.r.years, bool(p.r.roles), a["experience"], a["roles"], a["student"], bool(p.r.edu)
    )
    for j in pool:
        role_ok = bool(a["roles"]) and rules.check(j, a) != "role"  # the role they named ranks first, never hides
        why = rules.check(j, {**a, "roles": [""]}) or engine.skip_reason(j, a, companies, site)  # every other rule
        if why or j["_id"] in reported or j.get("company_id") in blocked:
            continue
        if not engine.level_ok(fits[j["_id"]], a, j):  # their level (app/jobs/levelfit.py): never too senior
            continue
        if j["apply"]["method"] == "link" and (not jobkit.company_site_job(j) or onetap.closed_reason(j)):
            continue
        parts = score.parts(j, fits[j["_id"]], a, level, pens, t)
        if score.band(parts["score"], site, a) == "skip":
            continue
        picks.append((role_ok, _near(j, a), levelfit.rank(lvl, j) >= 2, parts["score"], j, parts))
    # their role, then their cities or remote (India), then a job at their own level, then score
    picks.sort(key=lambda x: (not x[0], not x[1], x[2], -x[3]))
    for _, _, _, _, j, parts in picks[:10]:  # the best one Nm7 can make a kit for (a few tries, never the whole pool)
        found = fits[j["_id"]].get("found") or []
        if j["apply"]["method"] == "link":
            return j, parts, None, found
        answers = await _sendable(db, {**u, "vetting": {"level": level}}, j, site)
        if answers is not None:
            return j, parts, answers, found
    return None


async def _approval_kit(db, u, j, parts, answers, found, r, a) -> tuple[dict[str, Any], str]:
    """A job on Nm7 or by email: the engine's item, waiting for the candidate's approval, and its tailored version
    (the same tailoring as jobkit and the morning run)."""
    uid = u["_id"]
    extra = {**v2engine._item_extra(parts, j), "kit_day": ist_day(), "first_pick": True, "mode": "approve"}
    it = await engine._item(db, u, j, "waiting_approval", answers=answers, found=found, **extra)
    if not it:  # made at the same moment by another tap
        raise ApiError(409, "in_progress", "Your first pick is already on its way. Please try again in a moment.")
    use_ai = not (u.get("demo") or reviewer.is_reviewer(u))  # made-up people never use the AI
    copy = await tailoring.build(db, uid, r, j, a, use_ai=use_ai)
    await db[AUTO_ITEMS].update_one({"_id": it["_id"]}, {"$set": {"copy_id": copy["_id"]}})
    note = jobkit.AI_TEXT if (copy.get("stats") or {}).get("ai") == "limited" else ""
    return {**it, "copy_id": copy["_id"]}, note


async def _mine(db, uid: str) -> dict[str, Any] | None:
    return await db[AUTO_ITEMS].find_one({"user_id": uid, "first_pick": True})


async def has_kit(db, uid: str) -> bool:
    return bool(await db[AUTO_ITEMS].find_one({"user_id": uid, "v2": True, "copy_id": {"$ne": None}}, {"_id": 1}))


async def _out(db, uid: str, it: dict[str, Any], site: dict[str, Any], note: str = "") -> dict[str, Any]:
    j = await db[JOBS].find_one({"_id": it["job_id"]})
    copy = await db[AUTO_COPIES].find_one({"_id": it.get("copy_id"), "user_id": uid}) if it.get("copy_id") else None
    channel = it.get("channel_v2") or v2engine.channel_of(it.get("channel"))
    place = "Remote" if (j or {}).get("remote") else ", ".join(((j or {}).get("locations") or [])[:2])
    out: dict[str, Any] = {
        "id": it["_id"],
        "job": {**v2engine._job(it), "place": place},
        "score": it.get("score"),
        "reasons": it.get("reasons") or [],
        "channel": "one_tap" if channel in ("one_tap", "form") else channel,
        "state": it["state"],
        "closed": bool(onetap.closed_reason(j)),
        "ats": ats_score(copy.get("data") or {})["score"] if copy else None,
        "version": tailoring.public(copy),
        "aiNote": note,
        "limit": jobkit.KITS_PER_DAY,
        "left": max(0, jobkit.KITS_PER_DAY - await jobkit.kits_today(db, uid)),
        "readyPath": jobkit.READY_PATH,
        "jobsPath": "/jobs",
    }  # fmt: skip
    if out["channel"] == "one_tap":
        url = onetap.apply_url(it, j)
        out["kit"] = {
            "id": it["_id"],
            "job": v2engine._job(it),
            "applyUrl": url,
            "applyHost": urlparse(url).hostname or "",
        }
        out |= await jobkit._helper(db, uid, site)
    else:
        out["sendText"] = SEND_TEXT.format(
            title=it.get("title") or "this job", company=it.get("company") or "the company"
        )
    return out


async def status(db, uid: str) -> dict[str, Any]:
    site = await get_site(db)
    if not await access.for_user(db, uid, site):
        return {"on": False}
    it = await _mine(db, uid)
    if it and (it["state"] in ("ready", "waiting_approval") or it["updated_at"] > now() - SHOW_DONE):
        return {"on": True, "hasKit": True, "pick": await _out(db, uid, it, site)}
    return {"on": True, "hasKit": bool(it) or await has_kit(db, uid), "pick": None}


async def make(db, uid: str) -> dict[str, Any]:
    site = await get_site(db)
    if not await access.for_user(db, uid, site):
        raise ApiError(404, "not_found", "Not found.")
    it = await _mine(db, uid)
    if it:  # made before: the same pick, nothing made or counted again
        return {"on": True, "hasKit": True, "pick": await _out(db, uid, it, site)}
    r = await resume_for(db, uid)
    if not r:
        raise ApiError(409, "no_resume", "Make a resume on Nm7 first. Your first pick is made from it.")
    if await jobkit.kits_today(db, uid) >= jobkit.KITS_PER_DAY:
        raise ApiError(429, "kit_limit", jobkit.LIMIT_TEXT, headers={"Retry-After": "86400"})
    u = await db[USERS].find_one({"_id": uid}) or {"_id": uid}
    got = await best(db, u, site, r)
    if not got:
        return {"on": True, "hasKit": await has_kit(db, uid), "pick": None, "none": NO_MATCH, "jobsPath": "/jobs"}
    j, parts, answers, found = got
    if answers is None:  # the company's own site: the apply kit, made by jobkit
        d = await jobkit.make(db, uid, j["_id"])
        await db[AUTO_ITEMS].update_one({"_id": d["kit"]["id"]}, {"$set": {"first_pick": True}})
        it, note = await db[AUTO_ITEMS].find_one({"_id": d["kit"]["id"]}), d["aiNote"]
    else:
        it, note = await _approval_kit(db, u, j, parts, answers, found, r, prefs(u))
        await audit(db, uid, "auto_apply.v2_first_pick", target=j["_id"], data={"channel": it.get("channel_v2")})
    return {"on": True, "hasKit": True, "pick": await _out(db, uid, it, site, note)}


async def send(db, uid: str, iid: str, agree: bool) -> dict[str, Any]:
    """The candidate tapped "Yes, send it": this one application goes out through Auto Apply's own send path."""
    site = await get_site(db)
    if not await access.for_user(db, uid, site):
        raise ApiError(404, "not_found", "Not found.")
    if not agree:
        raise ApiError(400, "agree", "Tap “Yes, send it” to send your application.")
    it = await db[AUTO_ITEMS].find_one({"_id": iid, "user_id": uid, "first_pick": True})
    if not it or it["state"] != "waiting_approval":
        raise ApiError(404, "not_found", "This job isn’t waiting for you any more.")
    if not site["auto_apply"]["on"]:
        raise ApiError(409, "site_off", "Auto Apply is paused for everyone right now. Nothing is being sent.")
    u = await db[USERS].find_one({"_id": uid}) or {"_id": uid}
    if (u.get("auto_apply") or {}).get("admin_paused"):
        raise ApiError(409, "admin_paused", "Auto Apply is paused on your account. Write to us from Help.")
    j = await db[JOBS].find_one({"_id": it["job_id"]})
    if onetap.closed_reason(j):
        await db[AUTO_ITEMS].update_one({"_id": iid}, {"$set": {"state": "expired", "updated_at": now()}})
        raise ApiError(409, "closed", "This job has closed.")
    if instant.eligible(j):  # the launch switch's pairing rule, checked again at the moment it goes out
        c = await db[COMPANIES].find_one({"_id": j["company_id"]}, instant.COMPANY_FIELDS)
        if not access.pair_ok(u, c, site["auto_apply_v2"]):
            raise ApiError(409, "switch_off", "This company can’t get applications from Nm7 for you yet.")
    await db[AUTO_ITEMS].update_one({"_id": iid}, {"$set": {"approved_at": now()}})
    state = await v2engine.send(db, u, it, j, site)
    await audit(db, uid, "auto_apply.v2_first_pick_send", target=j["_id"], data={"state": state})
    it = await db[AUTO_ITEMS].find_one({"_id": iid})
    return {"state": state, "pick": await _out(db, uid, it, site)}


@router.get("")
async def get_pick(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await status(db, auth.user.id)


@router.post("")
async def post_pick(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await make(db, auth.user.id)


@router.post("/{iid}/send")
async def post_send(iid: str, body: SendIn, auth: CustomerAuth, db: DB, background: BackgroundTasks) -> dict[str, Any]:
    from app.autoapply.v2 import _partner_kick

    out = await send(db, auth.user.id, iid, body.agree)
    background.add_task(_partner_kick, db)  # a job linked to the company's hiring system goes out now (Approve's way)
    return out
