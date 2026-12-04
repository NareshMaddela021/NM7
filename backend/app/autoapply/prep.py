"""Interview prep for an Auto Apply reply labelled "interview" (or a company's "interview" move).

  GET  /api/me/auto-apply/v2/prep/{item_id}?lang=en|te|hi   practice questions for that role and company
  POST /api/me/auto-apply/v2/prep/{item_id}/ai {lang}       optional: AI "likely questions" from the job post

What it shows, all from what Nm7 already has (nothing is made up about the company):
- The role's practice questions: the V3 screening interview's fixed set for the role (hire/vetting/interview_sets.py,
  found from the job title by vetting.ladder.role_of_title), in Telugu or Hindi where the set has them; never the
  grader's notes. With no role match: the Easy dashboard's 5 common questions (the page has their text).
- The job's own skills (each becomes "How have you used {skill}?" on the page) and the post's own lines, as written.
- The company page on Nm7 (about, industry, website), only for a company whose page is public (Basic or Verified).
- The links to practise out loud with feedback (/me/simple/practice).

The AI likely questions read the job post only (no resume, no person), through the existing AI allowance (feature
"jobs": job matches, cover letters and interview prep), and are kept per job and language (auto_prep, 90 days), so
the second candidate for the same job, or the same one tomorrow, gets them without another call. When the post
changes, they are made again on the next tap.
"""

import hashlib
import re
from typing import Any, Literal

from fastapi import APIRouter

from app.auth.deps import CustomerAuth
from app.core import claude
from app.core.db import AUTO_ITEMS, AUTO_PREP, COMPANIES, DB, JOBS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.site import get_site

router = APIRouter(prefix="/api/me/auto-apply/v2", tags=["auto apply 2.0"])

LANGS = ("en", "te", "hi")
LANG_NAME = {"en": "English", "te": "Telugu", "hi": "Hindi"}
COMMON = ("q1", "q2", "q3", "q4", "q5")  # the Easy dashboard's common questions (simple.pr.q1 … on the page)
MAX_LINES = 8
MAX_SKILLS = 8
AI_MIN, AI_MAX = 3, 8
TIMEOUT = 30
HTTP_CLIENT = None  # tests put a mock transport here
_BULLET = re.compile(r"^\s*(?:[-•*·▪●–]|\d{1,2}[.)])\s+(.+)$")


def link(item_id: str) -> str:
    """The prep page of one tracker row (for the alert emails)."""
    from app.core.config import get_settings

    return f"{get_settings().site_url.rstrip('/')}/me/auto-apply/v2?tab=prep&item={item_id}"


def job_lines(description: str) -> list[str]:
    """The post's own lines, as the company wrote them: its bullet points, else its first sentences."""
    text = str(description or "")
    out = []
    for ln in text.splitlines():
        m = _BULLET.match(ln)
        if m and 8 <= len(m.group(1).strip()) <= 220:
            out.append(m.group(1).strip())
        if len(out) >= MAX_LINES:
            break
    if out:
        return out
    flat = re.sub(r"\s+", " ", text).strip()
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", flat) if 8 <= len(s.strip()) <= 300][:3]


_STOP = {"and", "executive", "staff", "junior", "developer", "basics", "the", "iti", "operator", "assistant"}


def role_of(title: str) -> str | None:
    """The role (V2 test name) of a job title: the vetting ladder's own match first, else the role whose name and
    test share the most words with the title ("Sales Executive" → Sales)."""
    from app.hire.vetting.ladder import role_of_title
    from app.hire.vetting.roles import ROLES

    if got := role_of_title(title or ""):
        return got
    words = set(re.findall(r"[a-z]{3,}", (title or "").lower())) - _STOP
    best, hits = None, 0
    for r in ROLES:
        n = len(words & (set(re.findall(r"[a-z]{3,}", f"{r['role']} {r['test']}".lower())) - _STOP))
        if n > hits:
            best, hits = r["test"], n
    return best


def role_questions(title: str, lang: str) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """(the role, its practice questions in `lang` where the set has it) from the V3 screening sets."""
    from app.hire.vetting.interview_sets import sets
    from app.hire.vetting.roles import BY_TEST

    test = role_of(title)
    s = sets().get(test or "")
    if not test or not s:
        return None, []
    r = BY_TEST[test]
    qs = [{"id": q["id"], "kind": q["kind"], "q": q.get(lang) or q["q"], "lang": lang if q.get(lang) else "en"}
          for q in s["questions"]]  # fmt: skip
    return {"test": test, "role": r["role"]}, qs


async def company_page(db, j: dict[str, Any]) -> dict[str, Any] | None:
    """The company's public page on Nm7 (never a demo, blocked or unconfirmed company)."""
    from app.companies.dashboard import _public_ok

    if not j.get("company_id"):
        return None
    c = await db[COMPANIES].find_one({"_id": j["company_id"]})
    if not _public_ok(c):
        return None
    d = c.get("details") or {}
    return {
        "name": d.get("legal_name") or "", "slug": c.get("slug") or "", "about": (d.get("about") or "")[:1200],
        "industry": d.get("industry") or "", "website": d.get("website", "") if c.get("kind") == "company" else "",
    }  # fmt: skip


def post_hash(j: dict[str, Any]) -> str:
    return hashlib.sha256(f"{j.get('title') or ''}\n{j.get('description') or ''}".encode()).hexdigest()[:16]


async def cached(db, j: dict[str, Any], lang: str) -> dict[str, Any] | None:
    from app.me.service import ms

    d = await db[AUTO_PREP].find_one({"_id": f"{j['_id']}:{lang}"})
    if not d or d.get("hash") != post_hash(j):
        return None
    return {"questions": d.get("questions") or [], "lang": lang, "at": ms(d.get("at"))}


async def _item(db, uid: str, item_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    it = await db[AUTO_ITEMS].find_one({"_id": item_id, "user_id": uid})
    if not it:
        raise ApiError(404, "not_found", "Not found.")
    j = await db[JOBS].find_one({"_id": it.get("job_id")}) or {
        "_id": it.get("job_id"), "title": it.get("title") or "", "description": "", "skills": [],
    }  # fmt: skip
    return it, j


async def prep(db, uid: str, item_id: str, lang: str = "en") -> dict[str, Any]:
    from app.autoapply import replies
    from app.core.config import get_settings
    from app.me.service import ms

    lang = lang if lang in LANGS else "en"
    it, j = await _item(db, uid, item_id)
    title = j.get("title") or it.get("title") or ""
    company = ((j.get("company") or {}).get("name") if isinstance(j.get("company"), dict) else "") or it.get("company")
    invite = (await replies.latest_interviews(db, uid, [item_id])).get(item_id)
    role, qs = role_questions(title, lang)
    return {
        "itemId": item_id,
        "job": {"title": title, "company": company or "", "slug": j.get("slug") or it.get("slug") or ""},
        "invite": {"subject": invite["subject"], "from": invite["fromName"] or invite["from"], "at": ms(invite["at"])}
        if invite
        else None,
        "role": role,
        "questions": qs,
        "common": [] if qs else list(COMMON),
        "skills": [str(s) for s in (j.get("skills") or [])][:MAX_SKILLS],
        "fromPost": job_lines(j.get("description") or ""),
        "companyPage": await company_page(db, j),
        "ai": await cached(db, j, lang) if j.get("description") else None,
        "aiOn": bool(get_settings().anthropic_api_key) and bool(j.get("description")),
        # practise out loud on the Easy dashboard; nothing while Admin has the Easy dashboard off (the page hides it)
        "practice": "/me/simple/practice" if (await get_site(db))["simple"]["on"] else None,
        "lang": lang,
    }


# ---------- AI likely questions (the job post only) ----------

SCHEMA = {
    "type": "object",
    "properties": {"questions": {"type": "array", "items": {"type": "string"}}},
    "required": ["questions"],
    "additionalProperties": False,
}


def check(raw: Any) -> list[str]:
    qs = raw.get("questions") if isinstance(raw, dict) else None
    if not isinstance(qs, list):
        raise claude.Unusable("bad_shape")
    out = []
    for q in qs:
        q = re.sub(r"\s+", " ", str(q or "")).strip()
        if 10 <= len(q) <= 240 and q.endswith(("?", "？", "।")) and q not in out:
            out.append(q)
    if len(out) < AI_MIN:
        raise claude.Unusable("too_few")
    return out[:AI_MAX]


def prompt(j: dict[str, Any], lang: str) -> str:
    skills = ", ".join(str(s) for s in (j.get("skills") or [])[:15])
    return (
        f"Here is a job post. Write {AI_MIN + 3} questions an interviewer for this job is likely to ask, in "
        f"{LANG_NAME[lang]} (simple words; technical terms may stay in English). Use only what the post says: do not "
        "state any fact about the company that is not in the post, and do not invent numbers, products or names. "
        "Each question ends with '?'.\n\n"
        f"Job title: {str(j.get('title') or '')[:120]}\nSkills: {skills}\n\n{str(j.get('description') or '')[:4000]}"
    )


async def call_model(j: dict[str, Any], lang: str, stats=None) -> list[str]:
    return await claude.ask_models(
        "interview_prep",
        [{"type": "text", "text": prompt(j, lang)}],
        SCHEMA,
        check,
        stats=stats,
        max_tokens=700,
        effort="low",
        timeout_s=TIMEOUT,
        retries=1,
        http_client=HTTP_CLIENT,
        thinking={"type": "disabled"},
    )


class AiIn(CamelModel):
    lang: Literal["en", "te", "hi"] = "en"


@router.get("/prep/{item_id}")
async def get_prep(item_id: str, auth: CustomerAuth, db: DB, lang: str = "en") -> dict[str, Any]:
    from app.autoapply.v2 import _allowed

    await _allowed(db, auth.user.id)
    return await prep(db, auth.user.id, item_id[:64], lang)


@router.post("/prep/{item_id}/ai")
async def ai_prep(item_id: str, body: AiIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    """The AI likely questions: the cached ones for this job and language, else one counted call ("jobs")."""
    from app.autoapply.v2 import _allowed
    from app.jobsearch.router import _ai_read

    uid = auth.user.id
    await _allowed(db, uid)
    _, j = await _item(db, uid, item_id[:64])
    if not j.get("description"):
        raise ApiError(409, "no_post", "Nm7 doesn't have this job post, so it can't suggest questions from it.")
    got = await cached(db, j, body.lang)
    note = ""
    if not got:
        qs, note = await _ai_read(db, auth, lambda stats: call_model(j, body.lang, stats))
        if qs:
            t = now()
            await db[AUTO_PREP].update_one(
                {"_id": f"{j['_id']}:{body.lang}"},
                {"$set": {"job_id": j["_id"], "lang": body.lang, "hash": post_hash(j), "questions": qs, "at": t}},
                upsert=True,
            )
            got = await cached(db, j, body.lang)
    return {"ai": got, "note": "" if got else (note or "AI questions aren't available right now.")}
