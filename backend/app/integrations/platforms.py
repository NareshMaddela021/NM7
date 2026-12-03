"""Integrations, card "Job platforms" (step C, I4): Naukri, Foundit, Hirist, IIMjobs and Instahyre, the safe way.

What it does, only after the person agrees (its own consent purpose, "job_platforms"):
- They tick the platforms they use (kept on their account; no password, no sign-in, never anything else).
- They paste a job from one of them: the job text (title, company, description) and, if they like, its link. Nm7 never
  opens or fetches the link or the platform's page (no scraping, no request to those sites at all): the link is kept
  only as a reference for the person to tap. The apply kit (tailored resume, cover note, ready answers to copy) is
  made by the same tailoring as "Jobs ready" (app/autoapply/tailoring.build: reorder and rephrase only, the truth
  check, the AI counted in the daily AI allowance "autoapply_tailor" and the site cap, the rules version when either
  is used up). Each new kit counts toward the same kits-per-day limit as "Make an apply kit" (jobkit.KITS_PER_DAY).
- "I applied" adds a card to their tracker (My applications): company, role, platform, link.
- When their Nm7 application address (step A) gets a platform's "your application was submitted" mail, straight
  from the platform or forwarded by the person themselves, the tracker card is made or updated (the plain-rules
  parser in app/integrations/platform_mail.py; a spoofed or look-alike sender, or a forward from anyone else, is
  ignored).
- No form filling on those sites: the Nm7 Apply helper does nothing there.

Behind Admin's switch site["integrations"]["platforms_on"] (OFF by default: only the Integrations testers).

Data: the ticked platforms (on the account), the pasted jobs with their kits (PLATFORM_KITS and their tailored
versions in AUTO_COPIES, job id "plat:<kit id>"), kept KEEP_DAYS days (retention type "platform_kits"), and the tracker
cards (My applications, the person's own, kept until they delete them or their account). Taking the consent back
deletes the ticks, the pasted jobs and their kits at once; deleting the account erases everything.
"""

import logging
import secrets
from datetime import datetime
from typing import Any

from bson import ObjectId
from fastapi import APIRouter, Response
from pydantic import Field, field_validator
from pymongo.errors import DuplicateKeyError

from app.audit import audit
from app.auth.deps import CustomerAuth
from app.core import reviewer
from app.core.db import APPLICATIONS, AUTO_COPIES, AUTO_REPLIES, DB, PLATFORM_KITS, USERS
from app.core.errors import ApiError
from app.core.pii import scrub_id_numbers
from app.core.schemas import CamelModel
from app.core.time import ist_day, now
from app.integrations import platform_mail as PM
from app.trust import consent as C
from app.trust import retention as R

log = logging.getLogger("nm7.integrations")

PURPOSE = "job_platforms"
DATA_TYPE = "platform_kits"
KEEP_DAYS = 90
CHANNEL = "platform"  # applications.channel of a tracker card from this card
JOB_PREFIX = "plat:"  # the tailored version's job id: "plat:<kit id>" (never a job on Nm7)
MIN_TEXT = 40
MAX_TEXT = 20_000
RECENT = 10
MAX_APPS = 500  # the tracker's own limit (app/me/router.MAX_APPS)
HELPER_NOTE = "The Chrome helper does nothing on these sites. It never fills forms there."

C.add_purpose(C.Purpose(PURPOSE, "Job platforms",
    "You tick the job platforms you use (Naukri, Foundit, Hirist, IIMjobs, Instahyre). When you paste a job from one "
    "of them, we keep the job text and the link you paste, and make an apply kit from your resume (with our rules, "
    "and with AI when today's limit allows). Nm7 never opens the link, never visits those sites, never asks for your "
    "password and never applies for you. When your Nm7 application address gets a platform's \"application "
    "submitted\" mail, we add it to your tracker. We keep the pasted jobs and kits for {days} days. If you take this "
    "back, your ticks, pasted jobs and kits are deleted now. Cards in your tracker stay until you delete them.",
    1, DATA_TYPE))  # fmt: skip


async def _drop_kits(db, q: dict[str, Any]) -> int:
    ids = [d["_id"] async for d in db[PLATFORM_KITS].find(q, {"_id": 1}).limit(R.BATCH * 20)]
    n = 0
    for i in range(0, len(ids), R.BATCH):
        part = ids[i : i + R.BATCH]
        await db[AUTO_COPIES].delete_many({"job_id": {"$in": [JOB_PREFIX + x for x in part]}})
        n += (await db[PLATFORM_KITS].delete_many({"_id": {"$in": part}})).deleted_count
    return n


async def _clean(db, cutoff: datetime, cap: int) -> int:
    return await _drop_kits(db, {"created_at": {"$lt": cutoff}})


async def _erase(db, uid: str) -> int:
    n = await _drop_kits(db, {"user_id": uid})
    await db[AUTO_COPIES].delete_many({"user_id": uid, "job_id": {"$regex": f"^{JOB_PREFIX}"}})
    return n


R.register(R.DataType(DATA_TYPE, "Jobs you pasted from job platforms, and their apply kits", KEEP_DAYS, 30, 365,
                      clean=_clean, erase=_erase, purpose=PURPOSE,
                      note="Deleted by the daily job, or at once when the consent is taken back"))  # fmt: skip


@R.on_withdraw(PURPOSE)
async def _forget_choices(db, uid: str) -> int:
    """The consent taken back (or the account erased): the ticked platforms go."""
    r = await db[USERS].update_one({"_id": uid, "job_platforms": {"$exists": True}}, {"$unset": {"job_platforms": ""}})
    return r.modified_count


# ---------- the site switch ----------


def allowed(site: dict[str, Any], user: dict[str, Any] | None) -> bool:
    """Everyone while Admin's switch is on; while it is off only the Integrations testers. Never the Chrome Web Store
    review account."""
    if not user or reviewer.is_reviewer(user):
        return False
    sw = site.get("integrations") or {}
    if sw.get("platforms_on"):
        return True
    email = str(user.get("email_lc") or user.get("email") or "").lower()
    return bool(email) and email in {str(e).lower() for e in sw.get("testers") or []}


def keep_days(site: dict[str, Any]) -> int:
    return R.days_for(site, DATA_TYPE)


async def chosen(db, uid: str) -> list[str]:
    u = await db[USERS].find_one({"_id": uid}, {"job_platforms": 1}) or {}
    return [k for k in (u.get("job_platforms") or {}).get("keys") or [] if k in PM.PLATFORMS]


async def is_on(db, uid: str) -> bool:
    return await C.has(db, uid, PURPOSE)


# ---------- the card ----------


def _ms(dt: datetime | None) -> int | None:
    return int(dt.timestamp() * 1000) if dt else None


def kit_row(k: dict[str, Any]) -> dict[str, Any]:
    return {"id": k["_id"], "platform": k["platform"], "platformName": PM.name_of(k["platform"]), "title": k["title"],
            "company": k["company"], "link": k.get("link") or "", "at": _ms(k.get("created_at")),
            "applied": bool(k.get("application_key"))}  # fmt: skip


def app_row(a: dict[str, Any]) -> dict[str, Any]:
    return {"id": a["key"], "platform": a.get("platform") or "", "platformName": PM.name_of(a.get("platform") or ""),
            "company": a.get("company") or "", "role": a.get("role") or "", "link": a.get("url") or "",
            "status": a.get("status") or "applied", "from": a.get("platform_from") or "tap",
            "at": _ms(a.get("updated_at"))}  # fmt: skip


async def card(db, u: dict[str, Any], site: dict[str, Any]) -> dict[str, Any]:
    from app.autoapply import jobkit
    from app.integrations import address as A

    uid = u["_id"]
    on = await is_on(db, uid)
    status = ("on" if on else "off") if allowed(site, u) else "soon"
    p = C.PURPOSES[PURPOSE]
    out: dict[str, Any] = {
        "key": "platforms",
        "status": status,
        "on": on,
        "consent": {"purpose": PURPOSE, "title": p.title, "text": C.text_of(p, site)},
        "keepDays": keep_days(site),
        "helperNote": HELPER_NOTE,
        "platforms": [{"key": k, "name": n} for k, (n, _) in PM.PLATFORMS.items()],
        "chosen": [],
        "kits": [],
        "applications": [],
    }
    if status != "on":
        return out
    used = await jobkit.kits_today(db, uid)
    kits = db[PLATFORM_KITS].find({"user_id": uid}).sort("created_at", -1).limit(RECENT)
    apps = db[APPLICATIONS].find({"user_id": uid, "channel": CHANNEL}).sort("updated_at", -1).limit(RECENT)
    out |= {
        "chosen": await chosen(db, uid),
        "kitLimit": jobkit.KITS_PER_DAY,
        "kitsLeft": max(0, jobkit.KITS_PER_DAY - used),
        "kits": [kit_row(k) async for k in kits],
        "applications": [app_row(a) async for a in apps],
        "addressOn": await A.is_on(db, uid),
    }
    return out


# ---------- choosing platforms ----------


async def save_choices(db, uid: str, keys: list[str], consent: bool) -> list[str]:
    if not await is_on(db, uid):
        if not consent:
            raise ApiError(400, "consent_needed", "Please tick the box to agree first.")
        await C.grant(db, uid, PURPOSE, "settings", age_gate=False)
    keys = [k for k in PM.KEYS if k in set(keys)]
    await db[USERS].update_one({"_id": uid}, {"$set": {"job_platforms": {"keys": keys, "at": now()}}})
    return keys


async def turn_off(db, uid: str, channel: str = "settings") -> int:
    got = await C.withdraw(db, uid, PURPOSE, channel)
    return int(got.get("deleted") or 0)


# ---------- the apply kit from a pasted job ----------


def check_link(link: str) -> tuple[str, str | None]:
    """(the link as kept, its platform). Empty: no link. A link must be on one of the five platforms. Never opened."""
    link = (link or "").strip()
    if not link:
        return "", None
    if len(link) > 500:
        raise ApiError(400, "bad_link", "That link is too long. Paste the job's link only.")
    if not link.lower().startswith(("https://", "http://")):
        link = "https://" + link
    key = PM.platform_of_link(link)
    if not key:
        raise ApiError(400, "not_a_platform", "Paste a job link from Naukri, Foundit, Hirist, IIMjobs or Instahyre.")
    return link.split("#", 1)[0], key


async def make_kit(db, u: dict[str, Any], body: "KitIn") -> dict[str, Any]:
    """Tailors the person's resume to the pasted job (no request to the platform is ever made)."""
    from app.autoapply import jobkit, tailoring
    from app.autoapply.settings import resume_for

    uid = u["_id"]
    link, key = check_link(body.link)
    platform = key or body.platform
    if platform not in PM.PLATFORMS:
        raise ApiError(400, "platform_needed", "Choose the job platform this job is on.")
    if key and body.platform and body.platform != key:
        platform = key  # the link says where it is
    r = await resume_for(db, uid)
    if not r:
        raise ApiError(409, "no_resume", "Make a resume on Nm7 first. The kit is made from it.")
    day = ist_day()
    used = await jobkit.kits_today(db, uid, day)
    if used >= jobkit.KITS_PER_DAY:
        raise ApiError(429, "kit_limit", jobkit.LIMIT_TEXT, headers={"Retry-After": "86400"})
    desc, _ = scrub_id_numbers(body.description)  # never an ID number kept, even in a pasted job
    title, _ = scrub_id_numbers(body.title)
    company, _ = scrub_id_numbers(body.company)
    kid = str(ObjectId())
    t = now()
    j = {"_id": JOB_PREFIX + kid, "title": title, "company": {"name": company}, "description": desc, "locations": [],
         "skills": [], "remote": False}  # fmt: skip
    kit = {"_id": kid, "user_id": uid, "platform": platform, "link": link, "title": title, "company": company,
           "description": desc, "kit_day": day, "created_at": t}  # fmt: skip
    await db[PLATFORM_KITS].insert_one(kit)  # counted at once, so two taps at the same moment can't pass the limit
    if await jobkit.kits_today(db, uid, day) > jobkit.KITS_PER_DAY:
        await db[PLATFORM_KITS].delete_one({"_id": kid})
        raise ApiError(429, "kit_limit", jobkit.LIMIT_TEXT, headers={"Retry-After": "86400"})
    use_ai = not (u.get("demo") or reviewer.is_reviewer(u))  # made-up people never use the AI
    a = u.get("auto_apply") or {}  # read only (notice period, cities)
    try:
        copy = await tailoring.build(db, uid, r, j, a, use_ai=use_ai)
    except Exception:
        await db[PLATFORM_KITS].delete_one({"_id": kid})
        raise
    await db[PLATFORM_KITS].update_one({"_id": kid}, {"$set": {"copy_id": copy["_id"]}})
    kit["copy_id"] = copy["_id"]
    note = jobkit.AI_TEXT if (copy.get("stats") or {}).get("ai") == "limited" else ""
    await audit(db, uid, "integrations.platform_kit", target=kid,
                data={"platform": platform, "source": copy.get("source"), "ai_limited": bool(note)})  # fmt: skip
    left = max(0, jobkit.KITS_PER_DAY - await jobkit.kits_today(db, uid, day))
    return {"kit": await kit_detail(db, uid, kid), "aiNote": note, "left": left, "limit": jobkit.KITS_PER_DAY}


async def kit_detail(db, uid: str, kid: str) -> dict[str, Any]:
    from app.autoapply import tailoring

    k = await db[PLATFORM_KITS].find_one({"_id": kid, "user_id": uid})
    if not k:
        raise ApiError(404, "not_found", "This kit isn't here any more.")
    copy = await db[AUTO_COPIES].find_one({"_id": k.get("copy_id"), "user_id": uid}) if k.get("copy_id") else None
    return {**kit_row(k), "version": tailoring.public(copy), "helperNote": HELPER_NOTE}


# ---------- the tracker ----------


def _key() -> str:
    return "plat-" + secrets.token_hex(8)


def _norm(v: str) -> str:
    return " ".join((v or "").lower().split())


async def _find_card(db, uid: str, platform: str, company: str, role: str, link: str) -> dict[str, Any] | None:
    if link:
        got = await db[APPLICATIONS].find_one({"user_id": uid, "channel": CHANNEL, "url": link})
        if got:
            return got
    rows = db[APPLICATIONS].find({"user_id": uid, "channel": CHANNEL, "platform": platform}).sort("updated_at", -1)
    async for a in rows.limit(200):
        if _norm(a.get("company")) == _norm(company) and (not role or not a.get("role") or
                                                           _norm(a.get("role")) == _norm(role)):  # fmt: skip
            return a
    return None


async def track(db, uid: str, platform: str, company: str, role: str, link: str, by: str) -> tuple[dict, bool]:
    """Makes the tracker card (status Applied) or updates the one there. → (card, made)."""
    from app.jobs.apply import FOLLOW_AFTER

    t = now()
    company, role = company.strip()[:120], role.strip()[:120]
    old = await _find_card(db, uid, platform, company, role, link)
    if old:
        sets: dict[str, Any] = {"updated_at": t}
        if not old.get("role") and role:
            sets["role"] = role
        if not old.get("url") and link:
            sets["url"] = link
        push = {}
        if old.get("status") in ("saved", "opened"):
            sets |= {"status": "applied", "date": int(t.timestamp() * 1000),
                     "next": int((t + FOLLOW_AFTER).timestamp() * 1000)}  # fmt: skip
            push = {"$push": {"timeline": {"status": "applied", "at": t}}}
        if by == "mail":
            sets["platform_mail_at"] = t
        await db[APPLICATIONS].update_one({"_id": old["_id"]}, {"$set": sets, **push})
        return await db[APPLICATIONS].find_one({"_id": old["_id"]}), False
    if await db[APPLICATIONS].count_documents({"user_id": uid}) >= MAX_APPS:
        raise ApiError(400, "too_many", f"You can keep up to {MAX_APPS} applications. Delete some first.")
    doc = {
        "key": _key(), "user_id": uid, "company": company, "role": role, "status": "applied",
        "date": int(t.timestamp() * 1000), "resume_id": None, "url": link, "notes": "",
        "next": int((t + FOLLOW_AFTER).timestamp() * 1000), "channel": CHANNEL, "platform": platform,
        "platform_from": by, "timeline": [{"status": "applied", "at": t}], "created_at": t, "updated_at": t,
    }  # fmt: skip
    if by == "mail":
        doc["platform_mail_at"] = t
    try:
        await db[APPLICATIONS].insert_one(doc)
    except DuplicateKeyError:  # the random key taken (practically never): once more
        doc["key"] = _key()
        await db[APPLICATIONS].insert_one(doc)
    return doc, True


async def applied(db, uid: str, body: "AppliedIn") -> dict[str, Any]:
    """One tap "I applied": from a kit (its company, role, platform and link), or typed in."""
    kit = None
    if body.kit_id:
        kit = await db[PLATFORM_KITS].find_one({"_id": body.kit_id, "user_id": uid})
        if not kit:
            raise ApiError(404, "not_found", "This kit isn't here any more.")
        platform, company, role, link = kit["platform"], kit["company"], kit["title"], kit.get("link") or ""
    else:
        link, key = check_link(body.link)
        platform = key or body.platform
        company, role = body.company.strip(), body.role.strip()
        if platform not in PM.PLATFORMS:
            raise ApiError(400, "platform_needed", "Choose the job platform you applied on.")
        if not company:
            raise ApiError(400, "company_needed", "Type the company's name.")
    doc, made = await track(db, uid, platform, company, role, link, "tap")
    if kit:
        await db[PLATFORM_KITS].update_one({"_id": kit["_id"]}, {"$set": {"application_key": doc["key"]}})
    await audit(db, uid, "integrations.platform_applied", target=doc["key"], data={"platform": platform, "made": made})
    return {"application": app_row(doc), "made": made}


# ---------- a platform's mail to the Nm7 application address ----------


async def on_address_mail(db, u: dict[str, Any], site: dict[str, Any], doc: dict[str, Any],
                          headers: dict[str, str]) -> dict[str, Any] | None:  # fmt: skip
    """Called by the address's inbound path (app/autoapply/inbound.on_reply) for a mail it stored. A platform's
    "application submitted" mail (the person agreed, ticked that platform, and the sender is real) makes or updates
    the tracker card. → {platform, key, made, forwarded} or None (an ordinary mail)."""
    uid = u["_id"]
    if not allowed(site, u) or not await is_on(db, uid):
        return None
    got = PM.parse(doc.get("from") or "", doc.get("subject") or "", doc.get("text") or "",
                   str(u.get("email_lc") or u.get("email") or ""), headers)  # fmt: skip
    if not got:
        return None
    if got["platform"] not in await chosen(db, uid):
        return None
    try:
        card_doc, made = await track(db, uid, got["platform"], got["company"], got["role"], got["link"], "mail")
    except ApiError:  # the tracker is full: the mail stays an ordinary mail
        return None
    await db[AUTO_REPLIES].update_one(
        {"_id": doc["_id"]},
        {"$set": {"platform": got["platform"], "application_key": card_doc["key"], "company": got["company"],
                  "title": got["role"]}},
    )  # fmt: skip
    await audit(db, uid, "integrations.platform_mail", target=card_doc["key"],
                data={"platform": got["platform"], "made": made, "forwarded": got["forwarded"]})  # fmt: skip
    return {"platform": got["platform"], "key": card_doc["key"], "made": made, "forwarded": got["forwarded"]}


# ---------- the API ----------

router = APIRouter(prefix="/api/me/integrations/platforms", tags=["integrations"])


class ChoicesIn(CamelModel):
    platforms: list[str] = Field(default_factory=list, max_length=10)
    consent: bool = False


class KitIn(CamelModel):
    link: str = Field("", max_length=600)
    platform: str = Field("", max_length=20)
    title: str = Field(min_length=2, max_length=120)
    company: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=MIN_TEXT, max_length=MAX_TEXT)

    @field_validator("title", "company", "description")
    @classmethod
    def _text(cls, v: str) -> str:
        return v.strip()


class AppliedIn(CamelModel):
    kit_id: str = Field("", max_length=40)
    platform: str = Field("", max_length=20)
    company: str = Field("", max_length=120)
    role: str = Field("", max_length=120)
    link: str = Field("", max_length=600)


async def _me(db, auth) -> dict[str, Any]:
    from app.integrations.router import USER_FIELDS
    from app.site import get_site

    u = await db[USERS].find_one({"_id": auth.user.id}, {**USER_FIELDS, "auto_apply": 1})
    if not u or not allowed(await get_site(db), u):
        raise ApiError(404, "not_available", "This is coming soon.")
    return u


async def _on(db, auth) -> dict[str, Any]:
    u = await _me(db, auth)
    if not await is_on(db, u["_id"]):
        raise ApiError(409, "not_on", "Turn on Job platforms first.")
    return u


@router.put("")
async def put_choices(body: ChoicesIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    from app.integrations.router import page

    u = await _me(db, auth)
    keys = await save_choices(db, u["_id"], body.platforms, body.consent)
    await audit(db, u["_id"], "integrations.platforms_saved", target=u["_id"], data={"platforms": keys})
    return await page(db, u["_id"])


@router.delete("")
async def delete_choices(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    from app.integrations.router import page

    uid = auth.user.id
    deleted = await turn_off(db, uid)
    await audit(db, uid, "integrations.platforms_off", target=uid, data={"deleted": deleted})
    return await page(db, uid)


@router.post("/kit")
async def post_kit(body: KitIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    u = await _on(db, auth)
    return await make_kit(db, u, body)


@router.get("/kit/{kid}")
async def get_kit(kid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    u = await _on(db, auth)
    return await kit_detail(db, u["_id"], kid)


@router.post("/applied")
async def post_applied(body: AppliedIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    u = await _on(db, auth)
    return await applied(db, u["_id"], body)


@router.get("/kit/{kid}/resume.pdf")
async def get_kit_pdf(kid: str, auth: CustomerAuth, db: DB) -> Response:
    """The kit's tailored resume as a PDF (the same file as a Jobs ready kit's)."""
    from app.autoapply.onetap import resume_pdf

    u = await _on(db, auth)
    k = await db[PLATFORM_KITS].find_one({"_id": kid, "user_id": u["_id"]})
    if not k:
        raise ApiError(404, "not_found", "This kit isn't here any more.")
    return await resume_pdf(db, u["_id"], k)
