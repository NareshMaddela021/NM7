# ruff: noqa: E501  (dense response lines)
"""Code playground (pg-hij, item i): a company's own coding challenges in Hire now, checked by Nm7 before use.

A Verified company writes a challenge: the statement, VISIBLE sample tests, HIDDEN tests, the language(s) and a time
limit. A new or edited challenge is "in review" and cannot be used in a coding test until an Nm7 admin approves it
(Admin > Coding tests > Company challenges: Approve, or Send back with a note; both in the audit log). An edit of an
approved challenge goes back to review; tests already made keep the copy they were made with (the snapshot).

Rules the server keeps:
  - hidden tests never reach a candidate: a coding test keeps a server-side snapshot; candidates get K.view, whose
    only problem shape is problems.public (no hidden tests); company test lists never carry the snapshot
  - a company sees and edits only its own challenges (anything else: 404); a challenge is never shown to another
    company and never joins Nm7's shared problem list (it lives in its own collection)
  - sizes: statement, starter code, tests (count and characters each, and in total) are capped; creation is rate
    limited per company; a company keeps at most MAX_PER_COMPANY challenges
  - off switch: Admin > Coding tests (site "playground.challenges_on", OFF by default). While off, companies don't
    see the challenges screen (404) and can't use a challenge in a new test; Admin can still review.

Company (header X-Recruiter-Account; any team role reads, posting roles write):
  GET  /api/company/{cid}/playground/challenges           the company's challenges (with their hidden tests: theirs)
  POST /api/company/{cid}/playground/challenges           {title, statement, languages, starters?, samples, hidden, minutes}
  GET  /api/company/{cid}/playground/challenges/{chid}
  PUT  /api/company/{cid}/playground/challenges/{chid}    edit: back to "in review"
Admin ("companies" to look and decide; "settings" for the switch; every decision audited):
  GET  /api/admin/playground/challenges?status=review     the review list (with the hidden tests, to check them)
  POST /api/admin/playground/challenges/{chid}/approve
  POST /api/admin/playground/challenges/{chid}/send-back  {note}
  GET  /api/admin/playground/challenges/switch  /  PUT {on}
"""

from datetime import timedelta
from typing import Any, Literal

from bson import ObjectId
from fastapi import APIRouter, Header, Query, Request
from pydantic import Field

from app.admin.deps import AdminAuth
from app.audit import audit
from app.companies.model import POST
from app.core import rate_limit
from app.core.db import COMPANIES, DB, PLAYGROUND_CHALLENGES, SETTINGS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.playground import coding as K
from app.trust.code import problems as PB
from app.trust.code.providers import LANGUAGES

company = APIRouter(prefix="/api/company/{cid}/playground/challenges", tags=["playground"])
admin = APIRouter(prefix="/api/admin/playground/challenges", tags=["playground"])

STATUSES = ("review", "approved", "sent_back")
MAX_PER_COMPANY = 50
CREATE_RULES = [(5, timedelta(hours=1)), (20, timedelta(days=1))]
MAX_TOTAL_IO = 150_000  # characters of every test's input and output together
MAX_NAME = 80
STARTER = {
    "python": "import sys\n\n# Read from standard input and print the answer\n",
    "sql": "-- Write your query here\n",
}


class CaseIn(CamelModel):
    name: str = Field(min_length=1, max_length=MAX_NAME)
    stdin: str = Field("", max_length=PB.MAX_IO)
    expected: str = Field(min_length=1, max_length=PB.MAX_IO)


class ChallengeIn(CamelModel):
    title: str = Field(min_length=3, max_length=120)
    statement: str = Field(min_length=20, max_length=6000)
    languages: list[str] = Field(min_length=1, max_length=len(LANGUAGES))
    starters: dict[str, str] = Field(default_factory=dict, max_length=len(LANGUAGES))
    samples: list[CaseIn] = Field(min_length=1, max_length=PB.MAX_SAMPLES)
    hidden: list[CaseIn] = Field(min_length=PB.MIN_HIDDEN, max_length=PB.MAX_HIDDEN)
    minutes: int = Field(45, ge=K.MIN_MINUTES, le=K.MAX_MINUTES)


class NoteIn(CamelModel):
    note: str = Field(min_length=3, max_length=1000)


class SwitchIn(CamelModel):
    on: bool


async def switch_on(db) -> bool:
    s = await db[SETTINGS].find_one({"_id": "site"}, {"playground": 1}) or {}
    return bool((s.get("playground") or {}).get("challenges_on"))


def _clean(body: ChallengeIn) -> dict[str, Any]:
    langs = list(dict.fromkeys(body.languages))
    if any(k not in LANGUAGES for k in langs):
        raise ApiError(400, "language", "Pick languages from: " + ", ".join(LANGUAGES) + ".")
    if any(k not in langs for k in body.starters):
        raise ApiError(400, "starter", "Starter code is only for the languages you picked.")
    if any(len(v) > PB.MAX_SOURCE for v in body.starters.values()):
        raise ApiError(400, "too_long", "Starter code is too long.")
    cases = [*body.samples, *body.hidden]
    if any(not c.expected.strip() for c in cases):
        raise ApiError(400, "expected", "Every test needs an expected output.")
    if sum(len(c.stdin) + len(c.expected) for c in cases) > MAX_TOTAL_IO:
        raise ApiError(400, "too_big", f"The tests are too big together (at most {MAX_TOTAL_IO:,} characters).")
    names = [c.name.strip() for c in cases]
    if len(set(names)) != len(names):
        raise ApiError(400, "names", "Give every test its own name.")

    def case(c: CaseIn) -> dict[str, str]:
        return {"name": c.name.strip(), "stdin": c.stdin, "expected": c.expected}

    starters = {
        k: body.starters.get(k) or STARTER.get(k, "// Read from standard input and print the answer\n") for k in langs
    }
    return {"title": body.title.strip(), "statement": body.statement.strip(), "languages": starters,
            "samples": [case(c) for c in body.samples], "hidden": [case(c) for c in body.hidden], "minutes": K.minutes_ok(body.minutes)}  # fmt: skip


def out(ch: dict[str, Any], *, full: bool = True) -> dict[str, Any]:
    """The company's (or Admin's) view. `full` adds the tests: only ever for the owner company or Admin."""
    o = {"id": ch["_id"], "title": ch["title"], "status": ch["status"], "note": ch.get("note") or "", "minutes": ch["minutes"],
         "languages": list(ch["languages"]), "version": ch.get("version", 1), "createdAt": ms(ch["created_at"]),
         "updatedAt": ms(ch.get("updated_at")), "reviewedAt": ms(ch.get("reviewed_at"))}  # fmt: skip
    if full:
        o.update(
            statement=ch["statement"],
            starters=dict(ch["languages"]),
            samples=list(ch["samples"]),
            hidden=list(ch["hidden"]),
        )
    return o


async def _company(db, cid: str, acc_header: str | None, perm=None):
    from app.playground.company_tests import _verified_company

    if not await switch_on(db):
        raise ApiError(404, "not_found", "Company coding challenges aren’t open yet.")
    return await _verified_company(db, cid, acc_header, perm)


async def _own(db, cid: str, chid: str) -> dict[str, Any]:
    ch = await db[PLAYGROUND_CHALLENGES].find_one({"_id": chid, "company_id": cid})
    if not ch:
        raise ApiError(404, "not_found", "That challenge isn’t here.")
    return ch


@company.get("")
async def mine(cid: str, db: DB, x_recruiter_account: str | None = Header(None)) -> dict[str, Any]:
    await _company(db, cid, x_recruiter_account)
    rows = (
        await db[PLAYGROUND_CHALLENGES]
        .find({"company_id": cid})
        .sort("created_at", -1)
        .limit(MAX_PER_COMPANY)
        .to_list(None)
    )
    return {"items": [out(x) for x in rows], "languages": [{"key": k, "label": v["label"]} for k, v in LANGUAGES.items()],
            "limits": {"samples": PB.MAX_SAMPLES, "hidden": [PB.MIN_HIDDEN, PB.MAX_HIDDEN], "io": PB.MAX_IO, "minutes": [K.MIN_MINUTES, K.MAX_MINUTES]}}  # fmt: skip


@company.post("", status_code=201)
async def create(cid: str, body: ChallengeIn, db: DB, x_recruiter_account: str | None = Header(None)) -> dict[str, Any]:
    acc, _ = await _company(db, cid, x_recruiter_account, POST)
    doc = _clean(body)
    if await db[PLAYGROUND_CHALLENGES].count_documents({"company_id": cid}) >= MAX_PER_COMPANY:
        raise ApiError(409, "limit", f"A company can keep {MAX_PER_COMPANY} challenges.")
    await rate_limit.check(db, f"pg-chal:{cid}", CREATE_RULES, "You added many challenges. Please try again later.")
    t = now()
    ch = {"_id": f"cc-{ObjectId()}", "company_id": cid, **doc, "status": "review", "version": 1, "created_by": acc["email_lc"],
          "created_at": t, "updated_at": t}  # fmt: skip
    await db[PLAYGROUND_CHALLENGES].insert_one(ch)
    await rate_limit.record(db, f"pg-chal:{cid}")
    await audit(
        db,
        None,
        "playground.challenge_created",
        target=cid,
        data={"by": acc["email_lc"], "challenge": ch["_id"], "hidden": len(doc["hidden"])},
    )
    return out(ch)


@company.get("/{chid}")
async def one(cid: str, chid: str, db: DB, x_recruiter_account: str | None = Header(None)) -> dict[str, Any]:
    await _company(db, cid, x_recruiter_account)
    return out(await _own(db, cid, chid))


@company.put("/{chid}")
async def edit(
    cid: str, chid: str, body: ChallengeIn, db: DB, x_recruiter_account: str | None = Header(None)
) -> dict[str, Any]:
    acc, _ = await _company(db, cid, x_recruiter_account, POST)
    await _own(db, cid, chid)
    doc = _clean(body)
    await rate_limit.check(
        db,
        f"pg-chal-edit:{cid}",
        [(60, timedelta(days=1))],
        "You edited challenges many times today. Please try again tomorrow.",
    )
    await db[PLAYGROUND_CHALLENGES].update_one(
        {"_id": chid, "company_id": cid},
        {
            "$set": {**doc, "status": "review", "updated_at": now(), "updated_by": acc["email_lc"]},
            "$inc": {"version": 1},
        },
    )
    await rate_limit.record(db, f"pg-chal-edit:{cid}")
    await audit(db, None, "playground.challenge_edited", target=cid, data={"by": acc["email_lc"], "challenge": chid})
    return out(await _own(db, cid, chid))


# --- used by company_tests.py ------------------------------------------------------------------------------------


async def approved_for(db, cid: str) -> list[dict[str, Any]]:
    """The company's approved challenges a test may use (titles and languages only)."""
    if not await switch_on(db):
        return []
    rows = (
        await db[PLAYGROUND_CHALLENGES]
        .find({"company_id": cid, "status": "approved"})
        .sort("title", 1)
        .limit(MAX_PER_COMPANY)
        .to_list(None)
    )
    return [{"id": x["_id"], "title": x["title"], "minutes": x["minutes"], "own": True,
             "languages": [{"key": k, "label": LANGUAGES[k]["label"]} for k in x["languages"] if k in LANGUAGES]} for x in rows]  # fmt: skip


def is_challenge(pid: str) -> bool:
    return pid.startswith("cc-")


async def problem_for_test(db, cid: str, chid: str) -> dict[str, Any]:
    """A challenge as a problem a test can snapshot: only the company's own, only approved, only with the switch on."""
    ch = await db[PLAYGROUND_CHALLENGES].find_one({"_id": chid, "company_id": cid}) if await switch_on(db) else None
    if not ch:
        raise ApiError(404, "no_problem", "That coding problem isn’t available.")
    if ch["status"] != "approved":
        raise ApiError(409, "not_approved", "Nm7 checks a new challenge before it can be used. It’s still in review.")
    return {"_id": ch["_id"], "version": ch.get("version", 1), "title": ch["title"], "statement": ch["statement"],
            "languages": dict(ch["languages"]), "samples": list(ch["samples"]), "hidden": list(ch["hidden"])}  # fmt: skip


# --- Admin -------------------------------------------------------------------------------------------------------


@admin.get("/switch")
async def get_switch(db: DB, _: AdminAuth("companies")) -> dict[str, Any]:
    return {"on": await switch_on(db)}


@admin.put("/switch")
async def put_switch(body: SwitchIn, request: Request, db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
    from app.auth.sessions import client_ip
    from app.site import save_site

    before = await switch_on(db)
    if before != body.on:
        await save_site(db, {"playground.challenges_on": body.on})
        await audit(
            db,
            auth.user.id,
            "playground.challenges_switch",
            target="site",
            data={"from": before, "to": body.on},
            ip=client_ip(request),
        )
    return {"on": body.on}


@admin.get("")
async def review_list(
    db: DB,
    _: AdminAuth("companies"),
    status: Literal["review", "approved", "sent_back", "all"] = "review",
    page: int = Query(1, ge=1, le=1000),
) -> dict[str, Any]:
    q: dict[str, Any] = {} if status == "all" else {"status": status}
    size = 20
    total = await db[PLAYGROUND_CHALLENGES].count_documents(q)
    rows = (
        await db[PLAYGROUND_CHALLENGES].find(q).sort("updated_at", -1).skip((page - 1) * size).limit(size).to_list(None)
    )
    names = {c["_id"]: (c.get("details") or {}).get("legal_name") or "A company"
             async for c in db[COMPANIES].find({"_id": {"$in": list({r["company_id"] for r in rows})}}, {"details.legal_name": 1})}  # fmt: skip
    return {"items": [{**out(r), "company": names.get(r["company_id"], "A company"), "companyId": r["company_id"]} for r in rows],
            "total": total, "page": page, "size": size, "on": await switch_on(db)}  # fmt: skip


async def _decide(db, chid: str, actor: str, status: str, note: str, request: Request) -> dict[str, Any]:
    from app.auth.sessions import client_ip

    ch = await db[PLAYGROUND_CHALLENGES].find_one({"_id": chid})
    if not ch:
        raise ApiError(404, "not_found", "That challenge isn’t here.")
    if ch["status"] != "review":
        raise ApiError(409, "not_in_review", "Only a challenge in review can be approved or sent back.")
    t = now()
    r = await db[PLAYGROUND_CHALLENGES].update_one(
        {"_id": chid, "status": "review", "version": ch.get("version", 1)},
        {"$set": {"status": status, "note": note, "reviewed_by": actor, "reviewed_at": t}},
    )
    if not r.modified_count:
        raise ApiError(409, "changed", "The company changed this challenge just now. Please open it again.")
    await audit(db, actor, f"playground.challenge_{status}", target=chid,
                data={"company": ch["company_id"], "version": ch.get("version", 1), "note": note}, ip=client_ip(request))  # fmt: skip
    return out(await db[PLAYGROUND_CHALLENGES].find_one({"_id": chid}))


@admin.post("/{chid}/approve")
async def approve(chid: str, request: Request, db: DB, auth: AdminAuth("companies")) -> dict[str, Any]:
    return await _decide(db, chid, auth.user.id, "approved", "", request)


@admin.post("/{chid}/send-back")
async def send_back(chid: str, body: NoteIn, request: Request, db: DB, auth: AdminAuth("companies")) -> dict[str, Any]:
    return await _decide(db, chid, auth.user.id, "sent_back", body.note.strip(), request)
