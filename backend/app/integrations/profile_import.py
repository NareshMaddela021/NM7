"""Integrations step E2 (I10): Profile import.

The person fills their resume from what they already have, and sees every change before anything is written:

- (a) the LinkedIn profile PDF they saved themselves ("Save to PDF" on their own profile) and upload here;
- (b) a profile file they downloaded from Naukri themselves (PDF, Word, .doc or plain text);
- (c) a GitHub username: only the PUBLIC GitHub REST API (api.github.com/users/<name> and its public repos, no token,
  no sign-in): the languages of their own repos become skills, their top repos become projects.

The two files are read in the browser by the same readers as the resume import (frontend/src/lib/import: the LinkedIn
PDF reader and the resume reader; the file itself never leaves the device). The browser sends only the fields it read.
Nm7 never asks for a LinkedIn / Naukri / GitHub password, never signs in anywhere and never opens linkedin.com or
naukri.com.

  POST   /api/me/integrations/import/preview       {source: linkedin_pdf | naukri, fields, consent?} → the changes
  POST   /api/me/integrations/import/github        {username, consent?} → the changes
  POST   /api/me/integrations/import/{id}/apply    {accept: [field keys]} → only those are written to the resume
  DELETE /api/me/integrations/import/{id}          throw the preview away
  DELETE /api/me/integrations/import               take the consent back (any preview is deleted now)

The preview lists one change per field: a value that would be set (with what is there now) or items that would be
added (skills, roles, education, projects, certificates). Nothing is removed and nothing is written until the person
ticks the fields they want and confirms; a field they don't tick stays as it is. Phone numbers and email addresses in
a file are never used, and ID numbers are removed as on every resume save.

Behind Admin's switch (site["integrations"]["profile_import_on"], OFF: only the testers listed there). Its own consent
("profile_import"): the preview waiting for the confirm is kept at most KEEP_DAYS day(s) (a TTL index and the
retention type "profile_import_preview"), deleted when the consent is taken back and erased with the account.
"""

import logging
import re
import secrets
from collections import Counter
from datetime import timedelta
from typing import Any, Literal

import httpx
from fastapi import APIRouter
from pydantic import Field

from app.audit import audit
from app.auth.deps import CustomerAuth
from app.core import rate_limit
from app.core.db import DB, INT_IMPORTS, RESUMES, USERS
from app.core.errors import ApiError
from app.core.profile_norm import (
    clean_paragraph,
    clean_text,
    is_placeholder,
    is_present,
    norm_entry,
    norm_key,
    split_skills,
)
from app.core.reviewer import is_reviewer
from app.core.schemas import CamelModel
from app.core.time import now
from app.site import get_site
from app.trust import consent as C
from app.trust import retention as R

log = logging.getLogger("nm7.integrations")

router = APIRouter(prefix="/import", tags=["integrations"])

PURPOSE = "profile_import"
DATA_TYPE = "profile_import_preview"
KEEP_DAYS = 1
SOURCES = ("linkedin_pdf", "naukri", "github")
SOURCE_TEXT = {"linkedin_pdf": "your LinkedIn PDF", "naukri": "your Naukri file", "github": "GitHub"}
GITHUB = "https://api.github.com"
HTTP_CLIENT = None  # tests put a mock transport here (no real network in tests)
GITHUB_TIMEOUT = 10
GITHUB_RULES = [(10, timedelta(hours=1)), (30, timedelta(days=1))]  # lookups per person
USERNAME = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
TOP_REPOS = 5
TOP_LANGUAGES = 8

C.add_purpose(C.Purpose(PURPOSE, "Profile import",
    "You can fill your resume from your LinkedIn profile PDF, a file you downloaded from Naukri, or your public GitHub "
    "profile. Files are read on your device; only what was read comes to Nm7. For GitHub, Nm7 reads only your public "
    "profile and public repositories. You see every change first and only the ones you tick are added. What waits for "
    "your confirm is kept {days} day, then deleted. Nm7 never asks for your passwords and never signs in anywhere.",
    1, DATA_TYPE))  # fmt: skip

R.register(R.DataType(DATA_TYPE, "Profile import previews waiting for your confirm", KEEP_DAYS, 1, 7,
                      collection=INT_IMPORTS, purpose=PURPOSE,
                      note="Deleted after a day (TTL index), at once when confirmed or thrown away"))  # fmt: skip


# ---------- who may use it ----------


def allowed(site: dict[str, Any], user: dict[str, Any] | None) -> bool:
    if not user or user.get("demo") or is_reviewer(user):
        return False
    sw = site.get("integrations") or {}
    if sw.get("profile_import_on"):
        return True
    email = str(user.get("email_lc") or user.get("email") or "").lower()
    return bool(email) and email in {str(e).lower() for e in sw.get("testers") or []}


async def _user(db, uid: str) -> dict[str, Any]:
    u = await db[USERS].find_one({"_id": uid}, {"name": 1, "email": 1, "email_lc": 1, "demo": 1, "role": 1})
    if not u:
        raise ApiError(404, "not_found", "Not found.")
    return u


async def state(db, uid: str, site: dict[str, Any] | None = None, u: dict[str, Any] | None = None) -> dict[str, Any]:
    site = site or await get_site(db)
    u = u or await _user(db, uid)
    p = C.PURPOSES[PURPOSE]
    return {
        "status": "on" if allowed(site, u) else "soon",
        "hasConsent": await C.has(db, uid, PURPOSE),
        "consent": {"purpose": PURPOSE, "title": p.title, "text": C.text_of(p, site)},
    }


# ---------- the fields: one shape for every source ----------

SCALARS = {"headline": ("Headline", 200), "location": ("Location", 120), "summary": ("Summary", 2000)}
LINKS = {"linkedin": "LinkedIn link", "github": "GitHub link", "portfolio": "Website"}
LISTS: dict[str, tuple[str, dict[str, int], tuple[str, ...], int]] = {
    # key: (label, {field: max length}, identity fields, max items)
    "exp": ("Experience", {"company": 120, "role": 120, "employmentType": 40, "location": 120, "from": 10, "to": 10,
                           "description": 3000}, ("company", "role"), 30),
    "edu": ("Education", {"institution": 160, "degree": 120, "field": 120, "from": 10, "to": 10, "grade": 40,
                          "location": 120}, ("institution", "degree"), 20),
    "proj": ("Projects", {"title": 120, "tagline": 200, "type": 60, "status": 60, "from": 10, "to": 10,
                          "description": 2000, "tech": 300}, ("title",), 30),
    "certs": ("Certificates", {"name": 200, "issuer": 120, "issueDate": 10, "expiryDate": 10, "credentialId": 120},
              ("name",), 40),
}  # fmt: skip
BOOLS = {"exp": ("current",), "edu": ("current",), "proj": ("ongoing",), "certs": ("noExpiry",)}
KEYS = (*SCALARS, "skills", *LISTS, *(f"links.{k}" for k in LINKS))
CONTACT = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+|(?:\+?\d[\s-]?){10,}")  # never an email or a phone number


def _s(v: Any, limit: int) -> str:
    t = str(v or "") if isinstance(v, str | int | float) else ""
    t = CONTACT.sub("", t.replace("\r", ""))
    t = "\n".join(" ".join(line.split()) for line in t.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", t).strip()[:limit]


def _link(v: Any) -> str:
    t = _s(v, 200).strip().removeprefix("https://").removeprefix("http://").removeprefix("www.").rstrip("/")
    return t if re.fullmatch(r"[A-Za-z0-9.-]+\.[a-z]{2,}(/[\w./%~+-]*)?", t) else ""


def clean(raw: dict[str, Any]) -> dict[str, Any]:
    """What a source read, in the resume's own shape, every value checked and cut. No phone, email or photo."""
    raw = raw if isinstance(raw, dict) else {}
    out: dict[str, Any] = {}
    for k, (_, limit) in SCALARS.items():
        v = _s(raw.get(k), limit)
        if v := clean_paragraph(v) if k == "summary" else ("" if is_placeholder(v) else clean_text(v)):
            out[k] = v
    # split on commas / semicolons only, trailing full stops gone, duplicates gone (app/core/profile_norm.py)
    raw_skills = raw.get("skills") if isinstance(raw.get("skills"), list) else []
    skills = [x for x in split_skills([_s(x, 300) for x in raw_skills]) if len(x) <= 60]
    if skills:
        out["skills"] = skills[:60]
    for k, (_, fields, ident, most) in LISTS.items():
        items = []
        for x in (raw.get(k) or [])[:most] if isinstance(raw.get(k), list) else []:
            if not isinstance(x, dict):
                continue
            it: dict[str, Any] = {f: _s(x.get(f), n) for f, n in fields.items()}
            for b in BOOLS.get(k, ()):
                it[b] = bool(x.get(b))
            if "to" in it and is_present(x.get("to")):  # "Present", "Till date", "Ongoing": still there, no end date
                it["to"] = ""
                it[BOOLS[k][0]] = True
            cleaned = norm_entry(k, it)  # separators trimmed; a template placeholder entry is skipped
            if cleaned is None:
                continue
            it = cleaned
            if k == "proj":
                links = [lk for lk in (x.get("links") or [])[:2] if isinstance(lk, dict)]
                it["links"] = [
                    {"url": u, "label": _s(lk.get("label"), 30) or "Link"}
                    for lk in links
                    if (u := _link(lk.get("url")))
                ]
            if any(it.get(f) for f in ident):
                items.append(it)
        if items:
            out[k] = items
    links = raw.get("links") if isinstance(raw.get("links"), dict) else {}
    got = {k: v for k in LINKS if (v := _link(links.get(k)))}
    if got:
        out["links"] = got
    return out


def current_skills(data: dict[str, Any]) -> list[str]:
    out = []
    for g in data.get("skillGroups") or []:
        if isinstance(g, dict):
            out += [s.strip() for s in str(g.get("value") or "").split(",") if s.strip()]
    out += [str(s).strip() for s in data.get("skills") or [] if isinstance(s, str) and s.strip()]
    return out


def _ident(it: dict[str, Any], fields: tuple[str, ...]) -> str:
    return "|".join(norm_key(it.get(f)) for f in fields)


def changes(data: dict[str, Any], got: dict[str, Any]) -> list[dict[str, Any]]:
    """One change per field: "set" (a value, with what is there now) or "add" (only items not there yet)."""
    data = data or {}
    personal = data.get("personal") or {}
    out: list[dict[str, Any]] = []
    for k, (label, _) in SCALARS.items():
        cur = str((data.get("summary") if k == "summary" else personal.get(k)) or "").strip()
        new = got.get(k) or ""
        if new and new != cur:
            out.append({"key": k, "label": label, "kind": "set", "current": cur, "proposed": new,
                        "replaces": bool(cur)})  # fmt: skip
    have = {norm_key(s) for s in current_skills(data)}
    if add := [s for s in got.get("skills") or [] if norm_key(s) not in have]:
        out.append({"key": "skills", "label": "Skills", "kind": "add", "items": add})
    for k, (label, _, ident, _) in LISTS.items():
        have_ids = {_ident(x, ident) for x in data.get(k) or [] if isinstance(x, dict)}
        add = [x for x in got.get(k) or [] if _ident(x, ident) not in have_ids]
        if add:
            out.append({"key": k, "label": label, "kind": "add", "items": add})
    cur_links = data.get("links") or {}
    for k, label in LINKS.items():
        new = (got.get("links") or {}).get(k) or ""
        cur = str(cur_links.get(k) or "").strip()
        if new and new.lower().rstrip("/") != cur.lower().removeprefix("https://").removeprefix("www.").rstrip("/"):
            out.append({"key": f"links.{k}", "label": label, "kind": "set", "current": cur, "proposed": new,
                        "replaces": bool(cur)})  # fmt: skip
    return out


def apply_to(data: dict[str, Any], chosen: list[dict[str, Any]]) -> dict[str, Any]:
    """The resume with only the chosen changes. Lists only grow; nothing is removed."""
    d = {**(data or {})}
    for c in chosen:
        k = c["key"]
        if k == "summary":
            d["summary"] = c["proposed"]
        elif k in SCALARS:
            d["personal"] = {**(d.get("personal") or {}), k: c["proposed"]}
        elif k.startswith("links."):
            d["links"] = {**(d.get("links") or {}), k[6:]: c["proposed"]}
        elif k == "skills":
            groups = [dict(g) for g in d.get("skillGroups") or [] if isinstance(g, dict)]
            g = next((g for g in groups if g.get("id") == "core"), None) or (groups[0] if groups else None)
            if g is None:
                g = {"id": "imported", "label": "Skills", "value": ""}
                groups.append(g)
            g["value"] = ", ".join([*(s.strip() for s in str(g.get("value") or "").split(",") if s.strip()),
                                    *c["items"]])  # fmt: skip
            d["skillGroups"] = groups
        elif k in LISTS:
            blank = {"links": []} if k in ("proj", "certs") else {}
            d[k] = [*(x for x in d.get(k) or [] if isinstance(x, dict) and any(x.values())),
                    *({**blank, **x} for x in c["items"])]  # fmt: skip
    return d


# ---------- GitHub: the public REST API only ----------


def _wait_minutes(r: httpx.Response) -> int:
    try:
        reset = int(r.headers.get("x-ratelimit-reset") or 0)
    except ValueError:
        reset = 0
    if reset:
        return max(1, min(60, (reset - int(now().timestamp()) + 59) // 60))
    try:
        return max(1, min(60, (int(r.headers.get("retry-after") or 60) + 59) // 60))
    except ValueError:
        return 60


def _busy(r: httpx.Response) -> bool:
    return r.status_code == 429 or (r.status_code == 403 and (
        r.headers.get("x-ratelimit-remaining") == "0" or "rate limit" in r.text.lower()))  # fmt: skip


def username_of(raw: str) -> str:
    """A GitHub username (or the link to the profile) → the username; refused when it can't be one."""
    name = str(raw or "").strip().lstrip("@")
    name = re.sub(r"^(https?://)?(www\.)?github\.com/", "", name, flags=re.I).strip("/")
    if not USERNAME.fullmatch(name):
        raise ApiError(400, "github_username", "Type your GitHub username, like ravi-kumar.")
    return name


async def github(username: str) -> dict[str, Any]:
    """The public profile and repos of a GitHub user → fields (skills from languages, top repos as projects, the
    profile link). Errors: not found, GitHub's rate limit ("try again in N minutes"), GitHub unreachable."""
    name = username_of(username)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "Nm7-profile-import",
               "X-GitHub-Api-Version": "2022-11-28"}  # fmt: skip
    try:
        async with httpx.AsyncClient(timeout=GITHUB_TIMEOUT, transport=HTTP_CLIENT, follow_redirects=False) as client:
            r = await client.get(f"{GITHUB}/users/{name}", headers=headers)
            if r.status_code == 200:
                profile = r.json() or {}
                q = {"type": "owner", "sort": "pushed", "per_page": "50"}
                rr = await client.get(f"{GITHUB}/users/{name}/repos", headers=headers, params=q)
                if _busy(rr):
                    r = rr
                elif rr.status_code != 200:
                    raise ApiError(502, "github_down", "GitHub didn't answer. Please try again later.")
                repos = rr.json() if rr.status_code == 200 else []
    except httpx.HTTPError:
        raise ApiError(502, "github_down", "GitHub didn't answer. Please try again later.") from None
    except ValueError:
        raise ApiError(502, "github_down", "GitHub didn't answer. Please try again later.") from None
    if _busy(r):
        m = _wait_minutes(r)
        when = f"{m} minute{'s' if m != 1 else ''}"
        raise ApiError(429, "github_busy", f"GitHub is busy right now. Please try again in {when}.",
                       headers={"Retry-After": str(m * 60)})  # fmt: skip
    if r.status_code == 404:
        raise ApiError(404, "github_not_found", "No GitHub profile has that username.")
    if r.status_code != 200:
        raise ApiError(502, "github_down", "GitHub didn't answer. Please try again later.")
    if str(profile.get("type") or "User") != "User":
        raise ApiError(400, "github_username", "That is an organization. Type your own GitHub username.")
    own = [x for x in repos if isinstance(x, dict) and not x.get("fork") and not x.get("archived")
           and not x.get("private")]  # fmt: skip
    langs = Counter(str(x["language"]) for x in own if x.get("language"))
    top = sorted(own, key=lambda x: (int(x.get("stargazers_count") or 0), str(x.get("pushed_at") or "")), reverse=True)[
        :TOP_REPOS
    ]  # the most starred, then the most recently worked on
    login = str(profile.get("login") or name)
    proj = []
    for x in top:
        desc = _s(x.get("description"), 300)
        tech = [str(x["language"])] if x.get("language") else []
        tech += [str(t) for t in (x.get("topics") or [])[:5] if isinstance(t, str)]
        proj.append({
            "title": _s(x.get("name"), 120), "tagline": desc[:200], "type": "Personal / Side Project",
            "description": desc, "tech": ", ".join(dict.fromkeys(tech)),
            "links": [{"url": f"github.com/{login}/{x.get('name')}", "label": "GitHub"}],
        })  # fmt: skip
    out = {"skills": [k for k, _ in langs.most_common(TOP_LANGUAGES)], "proj": proj,
           "links": {"github": f"github.com/{login}"}}  # fmt: skip
    if profile.get("blog"):
        out["links"]["portfolio"] = str(profile["blog"])
    return clean(out)


# ---------- previews ----------


async def _resume(db, uid: str) -> dict[str, Any]:
    d = await db[RESUMES].find_one({"user_id": uid, "active": True}) or await db[RESUMES].find_one(
        {"user_id": uid}, sort=[("updated_at", -1)]
    )
    if not d:
        raise ApiError(400, "no_resume", "Make a resume first, then import into it.")
    return d


async def preview(db, uid: str, source: str, got: dict[str, Any]) -> dict[str, Any]:
    """Keeps what the source read and returns the changes it would make. Nothing is written to the resume."""
    res = await _resume(db, uid)
    ch = changes(res.get("data") or {}, got)
    t = now()
    await db[INT_IMPORTS].delete_many({"user_id": uid})  # one preview at a time
    doc = {"_id": secrets.token_urlsafe(12), "user_id": uid, "source": source, "resume_id": res["_id"],
           "resume_updated_at": res.get("updated_at"), "changes": ch, "created_at": t,
           "expires_at": t + timedelta(days=KEEP_DAYS)}  # fmt: skip
    if ch:
        await db[INT_IMPORTS].insert_one(doc)
    return {"id": doc["_id"] if ch else None, "source": source, "sourceText": SOURCE_TEXT[source],
            "resume": {"id": res.get("key"), "title": res.get("title") or res.get("name") or "Your resume"},
            "changes": ch}  # fmt: skip


async def apply(db, uid: str, pid: str, accept: list[str]) -> dict[str, Any]:
    """The person's confirm: only the ticked fields are written to the resume, then the preview goes."""
    from app.me.router import without_id_numbers

    p = await db[INT_IMPORTS].find_one({"_id": pid, "user_id": uid})
    if not p:
        raise ApiError(404, "not_found", "This preview has expired. Please import again.")
    keys = set(accept)
    chosen = [c for c in p["changes"] if c["key"] in keys]
    if not chosen:
        raise ApiError(400, "nothing_chosen", "Tick at least one change to add, or throw this preview away.")
    res = await db[RESUMES].find_one({"_id": p["resume_id"], "user_id": uid})
    if not res:
        raise ApiError(404, "not_found", "This resume isn't there any more.")
    new = without_id_numbers({"data": apply_to(res.get("data") or {}, chosen)}, "import")["data"]
    t = now()
    await db[RESUMES].update_one({"_id": res["_id"], "user_id": uid}, {"$set": {"data": new, "updated_at": t}})
    await db[INT_IMPORTS].delete_one({"_id": pid})
    await audit(db, uid, "integrations.profile_import", target=str(res["_id"]),
                data={"source": p["source"], "fields": [c["key"] for c in chosen]})  # fmt: skip
    return {"applied": [c["key"] for c in chosen], "resume": {"id": res.get("key")}}


# ---------- the API ----------


class PreviewIn(CamelModel):
    source: Literal["linkedin_pdf", "naukri"]
    fields: dict[str, Any] = Field(default_factory=dict)
    consent: bool = False


class GithubIn(CamelModel):
    username: str = Field(max_length=120)
    consent: bool = False


class ApplyIn(CamelModel):
    accept: list[str] = Field(default_factory=list, max_length=len(KEYS))


async def _gate(db, uid: str, consent: bool) -> None:
    site = await get_site(db)
    if not allowed(site, await _user(db, uid)):
        raise ApiError(404, "not_available", "This is coming soon.")
    if not await C.has(db, uid, PURPOSE):
        if not consent:
            raise ApiError(400, "consent_needed", "Please tick the box to agree first.")
        await C.grant(db, uid, PURPOSE, "settings", age_gate=False)


@router.get("")
async def get_state(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await state(db, auth.user.id)


@router.post("/preview")
async def file_preview(body: PreviewIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    await _gate(db, uid, body.consent)
    if len(str(body.fields)) > 60_000:
        raise ApiError(400, "too_big", "This file has too much in it. Please try a shorter one.")
    return await preview(db, uid, body.source, clean(body.fields))


@router.post("/github")
async def github_preview(body: GithubIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    await _gate(db, uid, body.consent)
    username_of(body.username)  # a typo is not counted as a lookup
    await rate_limit.check(
        db, f"github_import:{uid}", GITHUB_RULES, "You have looked up GitHub many times. Please try later."
    )
    await rate_limit.record(db, f"github_import:{uid}")
    return await preview(db, uid, "github", await github(body.username))


@router.post("/{pid}/apply")
async def apply_preview(pid: str, body: ApplyIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    await _gate(db, uid, False)
    return await apply(db, uid, pid[:40], [str(k)[:40] for k in body.accept])


@router.delete("/{pid}")
async def discard(pid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    n = await db[INT_IMPORTS].delete_one({"_id": pid[:40], "user_id": auth.user.id})
    return {"deleted": n.deleted_count}


@router.delete("")
async def withdraw(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    got = await C.withdraw(db, uid, PURPOSE, "settings")
    await audit(db, uid, "integrations.profile_import_off", target=uid, data={"deleted": int(got.get("deleted") or 0)})
    return await state(db, uid)
