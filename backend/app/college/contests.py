"""College contests (C4; the `college_contests` feature, Campus plan). The rules are in app/contests/college.py; this
module checks who may act, loads and stores the records and writes the Activity log.

Coordinators (the college portal):
  GET    /api/org/{org_id}/college-contests                      the formats, the limits and the college's contests
  POST   /api/org/{org_id}/college-contests                      a new draft {title, format, day, time, minutes}
  GET    /api/org/{org_id}/college-contests/pool?format=         past nm7 contest problems that may be reused
  GET    /api/org/{org_id}/college-contests/{id}                 the contest and its problems (the editor)
  PUT    /api/org/{org_id}/college-contests/{id}                 change the settings (drafts only)
  DELETE /api/org/{org_id}/college-contests/{id}                 delete a draft
  POST   /api/org/{org_id}/college-contests/{id}/problems        write a new problem (drafts only)
  PUT    /api/org/{org_id}/college-contests/{id}/problems/{pid}  change a written problem
  DELETE /api/org/{org_id}/college-contests/{id}/problems/{pid}
  POST   /api/org/{org_id}/college-contests/{id}/problems/copy   reuse a past nm7 problem {pid} (copied on the server)
  POST   /api/org/{org_id}/college-contests/{id}/publish         the publish gate, then published
  GET    /api/org/{org_id}/college-contests/{id}/results         the results table (on the Student practice page)
  GET    /api/org/{org_id}/college-contests/{id}/results.csv

Who may act: staff of this college organization through the Scope (anyone else 404), only while the feature is on
(else 404), only for a college or institute, and only owners, coordinators and Nm7 admins (a viewer gets 403, like
Student practice). A coordinator limited to some groups makes contests for those groups only, and sees only those.
The CSV also needs the "export" right. Create, publish and every CSV download go to the Activity log
("college_contest_create", "college_contest_publish", "college_contest_export").

Students:
  GET  /api/me/college-contests                     the contests of my colleges (eligible ones only)
  GET  /api/me/college-contests/{id}                the contest: outline before the start, problems once started
  POST /api/me/college-contests/{id}/register       {anonymous}: free, open until the start
  POST /api/me/college-contests/{id}/run            {pid, language, code}: visible samples only
  POST /api/me/college-contests/{id}/submit         {pid, language, code}: counted while live; practice after the end
  POST /api/me/college-contests/{id}/honesty        {event: tab | fullscreen}: the mock-test counters, while live

Who may take part: app/contests/college.eligible, checked on EVERY request (a student who leaves the college, stops
sharing with it or is not verified gets 404 from then on), and only while the college still has the feature. Register,
Run and Submit also call C1's service.entry_check (the kind's extra["entry_check"], none for this kind today). C1's
rules apply unchanged: nothing of a problem leaves the server before the start (rules.problem_view / outline), the
timer is the server's (rules.require_live: no grace), hidden tests never leave the server (Submit answers how many
passed), the scoring and ties are the core's (board.standings), the student board respects blocks and Show as
Anonymous (board.view). Coordinators see their students' names in the results even when a student chose Anonymous
for the board (the student is told so when registering): the college already sees its consenting students' practice.

Results: C1's automation pass (service.pass_) finalises a college contest like any published contest, about 15
minutes after the end: the copy check (flags for Admin), the final rows (contest_entries) and activity points through
Kind.points_for, which is 0 for this kind. Until then the results are worked out live (board.standings).

Data: no new collection. College contests live in C1's contest collections (contests with org_id and kind
"college"), so C1's retention, export and erase lines cover them. Practice data only: never resumes, applications,
email addresses or phone numbers.
"""

from datetime import datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Query, Request, Response
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.auth.models import new_id
from app.college.common import at_ist, log, members_of, org_with, scoped_groups
from app.college.invite_proof import apply_invites
from app.contests import board as BD
from app.contests import college as CC
from app.contests import rules as RU
from app.contests import service as SV
from app.contests import sources as SR
from app.contests.schedule import utc
from app.core import rate_limit
from app.core.db import (
    CONTEST_PROBLEMS,
    CONTEST_REGISTRATIONS,
    CONTEST_SUBMISSIONS,
    CONTESTS,
    DB,
    MEMBERSHIPS,
    ORGANIZATIONS,
)
from app.core.errors import ApiError
from app.core.exports import CSV_BOM
from app.core.schemas import CamelModel
from app.core.time import now
from app.orgs.scope import NOT_FOUND, OrgScope, Scope, features_of

staff = APIRouter(prefix="/api/org/{org_id}/college-contests", tags=["org-college"])
me = APIRouter(prefix="/api/me/college-contests", tags=["contests"])

FEATURE = "college_contests"
COLLEGE_TYPES = ("college", "institute")
LIST_MAX = 50
POOL_MAX = 60
COORDINATORS_ONLY = ApiError(
    403, "coordinators_only", "College contests are for coordinators. Your access is view and print only."
)
SANDBOX_DOWN = ApiError(
    503, "sandbox_down", "The code checker isn't available right now. Please try again in a few minutes."
)
SUBMIT_RULES = [(10, timedelta(minutes=1)), (120, timedelta(hours=1))]
RUN_RULES = [(20, timedelta(minutes=1)), (300, timedelta(hours=1))]


def _bad(keys: list[str]) -> ApiError:
    return ApiError(422, keys[0], " ".join(CC.TEXT.get(k, k) for k in keys), extra={"problems": keys})


# ---------- coordinators ----------


async def _org(db, scope: Scope) -> dict[str, Any]:
    o = await org_with(db, scope, FEATURE)  # switched off: 404
    if o.get("type") not in COLLEGE_TYPES:
        raise NOT_FOUND
    if scope.role not in ("owner", "coordinator", "admin"):
        raise COORDINATORS_ONLY
    return o


async def _contest(db, scope: Scope, cid: str) -> dict[str, Any]:
    c = await db[CONTESTS].find_one({"_id": cid, "org_id": scope.org_id, "kind": CC.KEY})
    if not c or not CC.visible_to_staff(c, scope.group_ids):
        raise NOT_FOUND
    return c


async def _problems(db, cid: str) -> list[dict[str, Any]]:
    return await db[CONTEST_PROBLEMS].find({"contest_id": cid}).sort("order", 1).to_list(CC.MAX_PROBLEMS + 5)


def _draft(c: dict[str, Any]) -> None:
    if c.get("status") != "draft":
        raise _bad(["not_draft"])


async def _sync_problem_ids(db, cid: str) -> None:
    ids = [p["_id"] for p in await _problems(db, cid)]
    await db[CONTESTS].update_one({"_id": cid}, {"$set": {"problems": ids, "updated_at": now()}})


class SettingsIn(CamelModel):
    title: str = Field(..., max_length=200)
    format: str = Field("coding", max_length=40)
    day: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    time: str = Field(..., pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    minutes: int = Field(90, ge=1, le=1000)


def _settings(body: SettingsIn, at: datetime) -> dict[str, Any]:
    try:
        start = at_ist(body.day, body.time)
    except ValueError:
        start = None
    bad = CC.settings_problems(body.title, body.format, start, body.minutes, at)
    if bad:
        raise _bad(bad)
    f = CC.format_of(body.format) or {}
    return {"title": body.title.strip(), "format": f["key"], "source": f["source"], "scoring": f["scoring"],
            "start_at": utc(start), "end_at": utc(start) + timedelta(minutes=body.minutes)}  # fmt: skip


async def _summaries(db, cs: list[dict[str, Any]], at: datetime) -> list[dict[str, Any]]:
    ids = [c["_id"] for c in cs]
    regs: dict[str, int] = {}
    if ids:
        cur = await db[CONTEST_REGISTRATIONS].aggregate(
            [{"$match": {"contest_id": {"$in": ids}}}, {"$group": {"_id": "$contest_id", "n": {"$sum": 1}}}]
        )
        regs = {r["_id"]: int(r["n"]) async for r in cur}
    out = []
    for c in cs:
        ranked = (await BD.standings(db, c))[0] if RU.started(c, at) else None
        out.append(CC.summary(c, at, regs.get(c["_id"], 0), ranked))
    return out


@staff.get("")
async def list_contests(db: DB, scope: OrgScope) -> dict[str, Any]:
    await _org(db, scope)
    at = now()
    cs = await db[CONTESTS].find({"org_id": scope.org_id, "kind": CC.KEY}).sort("start_at", -1).to_list(LIST_MAX * 2)
    cs = [c for c in cs if CC.visible_to_staff(c, scope.group_ids)][:LIST_MAX]
    return {
        "formats": CC.formats(),
        "limits": {
            "minMinutes": CC.MIN_MINUTES,
            "maxMinutes": CC.MAX_MINUTES,
            "maxProblems": CC.MAX_PROBLEMS,
            "leadMinutes": int(CC.MIN_LEAD.total_seconds() // 60),
        },  # fmt: skip
        "points": False,  # college contests give no activity points (app/contests/college.py)
        "contests": await _summaries(db, cs, at),
    }


@staff.post("", status_code=201)
async def create(request: Request, db: DB, scope: OrgScope, body: SettingsIn) -> dict[str, Any]:
    await _org(db, scope)
    at = now()
    sets = _settings(body, at)
    open_q = {"org_id": scope.org_id, "kind": CC.KEY, "$or": [{"status": "draft"}, {"start_at": {"$gt": at}}]}
    if await db[CONTESTS].count_documents(open_q) >= CC.MAX_OPEN:
        raise _bad(["open"])
    cid = new_id()
    doc = {"_id": cid, "kind": CC.KEY, "audience": "college", "org_id": scope.org_id, "group_ids": scope.group_ids,
           "status": "draft", "problems": [], "created_by": scope.actor_id, "created_at": at, "updated_at": at,
           **sets}  # fmt: skip
    await db[CONTESTS].insert_one(doc)
    await log(db, scope, request, "college_contest_create", cid, title=sets["title"], format=sets["format"])
    return await _detail(db, doc, at)


async def _detail(db, c: dict[str, Any], at: datetime) -> dict[str, Any]:
    ps = await _problems(db, c["_id"])
    (s,) = await _summaries(db, [c], at)
    return s | {"status": c.get("status"), "problemList": [CC.staff_problem(p, i) for i, p in enumerate(ps)],
                "writable": (CC.format_of(c.get("format")) or {}).get("writable", False)}  # fmt: skip


@staff.get("/pool")
async def pool(db: DB, scope: OrgScope, format: str = Query("coding", max_length=40)) -> dict[str, Any]:
    await _org(db, scope)
    f = CC.format_of(format)
    if not f:
        raise _bad(["format"])
    at = now()
    # final nm7 contests only (never a college's, never one that hasn't finished): checked again per contest
    q = {"status": "final", "end_at": {"$lte": at}, **RU.public_query()}
    cs = await db[CONTESTS].find(q).sort("end_at", -1).to_list(POOL_MAX)
    by = {c["_id"]: c for c in cs if CC.pool_contest_ok(c, at)}
    items = []
    if by:
        ps = await db[CONTEST_PROBLEMS].find({"contest_id": {"$in": list(by)}, "source": f["source"]}).to_list(None)
        items = [CC.pool_item(p, by[p["contest_id"]]) for p in ps]
    order = {cid: i for i, cid in enumerate(by)}
    items.sort(key=lambda x: (order[x["contestId"]], x["title"]))
    return {"items": items[: POOL_MAX * 4]}


@staff.get("/{cid}")
async def detail(db: DB, scope: OrgScope, cid: str) -> dict[str, Any]:
    await _org(db, scope)
    return await _detail(db, await _contest(db, scope, cid), now())


@staff.put("/{cid}")
async def update(db: DB, scope: OrgScope, cid: str, body: SettingsIn) -> dict[str, Any]:
    await _org(db, scope)
    c = await _contest(db, scope, cid)
    _draft(c)
    at = now()
    sets = _settings(body, at)
    if sets["source"] != c.get("source") and c.get("problems"):
        raise _bad(["source"])
    await db[CONTESTS].update_one({"_id": cid}, {"$set": {**sets, "updated_at": at}})
    return await _detail(db, {**c, **sets}, at)


@staff.delete("/{cid}")
async def delete(db: DB, scope: OrgScope, cid: str) -> dict[str, Any]:
    await _org(db, scope)
    c = await _contest(db, scope, cid)
    _draft(c)
    await db[CONTEST_PROBLEMS].delete_many({"contest_id": cid})
    await db[CONTESTS].delete_one({"_id": cid, "status": "draft"})
    return {"ok": True}


class CaseIn(CamelModel):
    stdin: str = Field("", max_length=SR.MAX_IO)
    expected: str = Field("", max_length=SR.MAX_IO)


class ProblemIn(CamelModel):
    title: str = Field(..., max_length=200)
    statement: str = Field(..., max_length=9000)
    input_format: str = Field("", max_length=2000)
    output_format: str = Field("", max_length=2000)
    constraints: str = Field("", max_length=2000)
    level: Literal["easy", "medium", "hard"] = "easy"
    points: int = Field(3, ge=1, le=20)
    samples: list[CaseIn] = Field(default_factory=list, max_length=SR.MAX_SAMPLES)
    hidden: list[CaseIn] = Field(default_factory=list, max_length=SR.MAX_HIDDEN)
    reference: dict[str, str] = Field(default_factory=dict)
    explanation: str = Field("", max_length=8000)


def _problem_doc(body: ProblemIn) -> dict[str, Any]:
    d = body.model_dump()
    d["title"], d["statement"] = d["title"].strip(), d["statement"].strip()
    d["reference"] = {k: v for k, v in d["reference"].items() if str(v or "").strip()}
    return d


async def _writable(db, scope: Scope, cid: str) -> dict[str, Any]:
    c = await _contest(db, scope, cid)
    _draft(c)
    if not (CC.format_of(c.get("format")) or {}).get("writable"):
        raise _bad(["writable"])
    return c


@staff.post("/{cid}/problems", status_code=201)
async def add_problem(db: DB, scope: OrgScope, cid: str, body: ProblemIn) -> dict[str, Any]:
    await _org(db, scope)
    c = await _writable(db, scope, cid)
    ps = await _problems(db, cid)
    if len(ps) >= CC.MAX_PROBLEMS:
        raise _bad(["problems"])
    p = {"_id": new_id(), "contest_id": cid, "order": (max((x.get("order", 0) for x in ps), default=-1) + 1),
         "source": c["source"], "validated": False, "created_at": now(), **_problem_doc(body)}  # fmt: skip
    lines = SR.get(c["source"]).check(p)
    if lines:
        raise ApiError(422, "problem_check", " ".join(lines), extra={"lines": lines})
    await db[CONTEST_PROBLEMS].insert_one(p)
    await _sync_problem_ids(db, cid)
    return await _detail(db, c, now())


@staff.put("/{cid}/problems/{pid}")
async def edit_problem(db: DB, scope: OrgScope, cid: str, pid: str, body: ProblemIn) -> dict[str, Any]:
    await _org(db, scope)
    c = await _writable(db, scope, cid)
    p = await db[CONTEST_PROBLEMS].find_one({"_id": pid, "contest_id": cid})
    if not p or p.get("copied_from"):
        raise NOT_FOUND  # a reused nm7 problem is kept as it was (remove it instead)
    new = {**p, **_problem_doc(body), "validated": False}
    lines = SR.get(c["source"]).check(new)
    if lines:
        raise ApiError(422, "problem_check", " ".join(lines), extra={"lines": lines})
    await db[CONTEST_PROBLEMS].replace_one({"_id": pid}, new)
    return await _detail(db, c, now())


@staff.delete("/{cid}/problems/{pid}")
async def remove_problem(db: DB, scope: OrgScope, cid: str, pid: str) -> dict[str, Any]:
    await _org(db, scope)
    c = await _contest(db, scope, cid)
    _draft(c)
    if not (await db[CONTEST_PROBLEMS].delete_one({"_id": pid, "contest_id": cid})).deleted_count:
        raise NOT_FOUND
    await _sync_problem_ids(db, cid)
    return await _detail(db, c, now())


class CopyIn(CamelModel):
    pid: str = Field(..., max_length=80)


@staff.post("/{cid}/problems/copy", status_code=201)
async def copy_problem(db: DB, scope: OrgScope, cid: str, body: CopyIn) -> dict[str, Any]:
    await _org(db, scope)
    c = await _contest(db, scope, cid)
    _draft(c)
    at = now()
    p = await db[CONTEST_PROBLEMS].find_one({"_id": body.pid})
    src_c = p and await db[CONTESTS].find_one({"_id": p.get("contest_id")})
    if not p or not CC.pool_contest_ok(src_c, at):
        raise _bad(["pool"])  # the same answer for an unknown problem and an upcoming one: nothing leaks
    if p.get("source") != c.get("source"):
        raise _bad(["source"])
    ps = await _problems(db, cid)
    if any(x.get("copied_from") == p["_id"] for x in ps):
        raise _bad(["duplicate"])
    if len(ps) >= CC.MAX_PROBLEMS:
        raise _bad(["problems"])
    order = max((x.get("order", 0) for x in ps), default=-1) + 1
    await db[CONTEST_PROBLEMS].insert_one({"_id": new_id(), **CC.copy_of(p, cid, order, src_c), "created_at": at})
    await _sync_problem_ids(db, cid)
    return await _detail(db, c, at)


async def _judge(db, uid: str) -> SR.Judge:
    """The sandbox Admin chose for coding tasks (T14), with its limits; never picked here."""
    from app.site import get_site
    from app.trust.code import service as TS

    site = await get_site(db)
    provider = await TS.provider_for(db, uid, site)
    if not provider:
        raise SANDBOX_DOWN
    return SR.Judge(provider, TS.limits_of(TS.settings_of(site)))


@staff.post("/{cid}/publish")
async def publish(request: Request, db: DB, scope: OrgScope, cid: str) -> dict[str, Any]:
    from app.trust.code.providers import ProviderDown

    await _org(db, scope)
    c = await _contest(db, scope, cid)
    at = now()
    ps = await _problems(db, cid)
    bad = CC.publish_problems(c, ps, at)
    if bad:
        raise _bad(bad)
    checks = CC.problem_checks(ps)
    if checks:
        raise ApiError(422, "problem_check", "Some problems aren't complete yet.", extra={"checks": checks})
    # the publish gate: every reference solution must pass every sample and hidden test
    ctx = await _judge(db, scope.actor_id)
    report: dict[str, Any] = {}
    try:
        for p in ps:
            report[p["_id"]] = await SR.get(p["source"]).validate(p, ctx)
    except ProviderDown as e:
        raise SANDBOX_DOWN from e
    for pid, r in report.items():
        await db[CONTEST_PROBLEMS].update_one({"_id": pid}, {"$set": {"validated": bool(r["ok"]), "validation": r}})
    failed = [pid for pid, r in report.items() if not r["ok"]]
    if failed:
        raise ApiError(422, "reference_failed", "A reference solution didn't pass all of its tests, so the contest "
                       "can't be published yet.", extra={"failed": failed, "report": report})  # fmt: skip
    sets = {"status": "published", "published_at": at, "updated_at": at}
    r = await db[CONTESTS].update_one({"_id": cid, "status": "draft"}, {"$set": sets})
    if not r.modified_count:
        raise _bad(["not_draft"])
    await log(db, scope, request, "college_contest_publish", cid, title=c.get("title"), problems=len(ps),
              start=utc(c["start_at"]).isoformat())  # fmt: skip
    return await _detail(db, {**c, "status": "published"}, at)


async def _results(db, scope: Scope, c: dict[str, Any]) -> list[dict[str, Any]]:
    if not RU.started(c, now()):
        return []
    ranked, _ = await BD.standings(db, c)
    groups = await scoped_groups(db, scope)
    if c.get("group_ids") is not None:
        groups = [g for g in groups if g["_id"] in c["group_ids"]]
    students: dict[str, dict[str, Any]] = {}
    for m in await members_of(db, groups):  # active, consenting members only (one row per person)
        students.setdefault(m["user_id"], m)
    regs = {r["user_id"]: r async for r in db[CONTEST_REGISTRATIONS].find(
        {"contest_id": c["_id"]}, {"user_id": 1, "honesty": 1})}  # fmt: skip
    return CC.result_rows(ranked, students, regs)


@staff.get("/{cid}/results")
async def results(db: DB, scope: OrgScope, cid: str) -> dict[str, Any]:
    await _org(db, scope)
    c = await _contest(db, scope, cid)
    at = now()
    rows = await _results(db, scope, c)
    (s,) = await _summaries(db, [c], at)
    return s | {"rows": rows, "final": c.get("status") == "final"}


@staff.get("/{cid}/results.csv")
async def results_csv(request: Request, db: DB, scope: OrgScope, cid: str) -> Response:
    await _org(db, scope)
    scope.require("export")
    c = await _contest(db, scope, cid)
    rows = await _results(db, scope, c)
    await log(db, scope, request, "college_contest_export", cid, title=c.get("title"), count=len(rows))
    return Response(
        CSV_BOM + CC.csv_text(rows),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="college_contest_{cid[:8]}.csv"',
                 "Cache-Control": "no-store"},
    )  # fmt: skip


# ---------- students ----------


async def _my_memberships(db, uid: str) -> list[dict[str, Any]]:
    q = {"user_id": uid, "left_at": None}
    proj = {"org_id": 1, "group_id": 1, "left_at": 1, "consent": 1, "approval": 1, "college": 1, "user_id": 1}
    found = await db[MEMBERSHIPS].find(q, proj).to_list(200)
    return await apply_invites(db, found)  # PR IV: verified by the college's list (bulk invite)


async def _my_orgs(db, ms_: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    ids = list({m["org_id"] for m in ms_ if m.get("org_id")})
    if not ids:
        return {}
    orgs = await db[ORGANIZATIONS].find({"_id": {"$in": ids}, "type": {"$in": list(COLLEGE_TYPES)}}).to_list(None)
    return {o["_id"]: o for o in orgs if features_of(o)[FEATURE]}


async def _my_contest(db, uid: str, cid: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """The contest and its college, only when this person may see it (else 404, as if it didn't exist)."""
    c = await db[CONTESTS].find_one({"_id": cid, "kind": CC.KEY})
    if not c or c.get("status") == "draft" or not c.get("org_id"):
        raise NOT_FOUND
    ms_ = await _my_memberships(db, uid)
    orgs = await _my_orgs(db, ms_)
    if c["org_id"] not in orgs or not CC.eligible(ms_, c["org_id"], c.get("group_ids")):
        raise NOT_FOUND
    return c, orgs[c["org_id"]]


async def _reg(db, cid: str, uid: str) -> dict[str, Any] | None:
    return await db[CONTEST_REGISTRATIONS].find_one({"_id": f"{cid}:{uid}"})


def _card(c: dict[str, Any], o: dict[str, Any], at: datetime, reg: dict[str, Any] | None) -> dict[str, Any]:
    from app.contests.schedule import ist_text

    return {"id": c["_id"], "title": c.get("title") or "", "college": o.get("name") or "",
            "formatLabel": (CC.format_of(c.get("format")) or {}).get("label") or "", "phase": RU.phase(c, at),
            "startAt": utc(c["start_at"]).isoformat(), "endAt": utc(c["end_at"]).isoformat(),
            "when": ist_text(c["start_at"]), "registered": bool(reg),
            "minutes": int((utc(c["end_at"]) - utc(c["start_at"])).total_seconds() // 60),
            "problems": len(c.get("problems") or [])}  # fmt: skip


@me.get("")
async def my_contests(db: DB, auth: CustomerAuth) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    ms_ = await _my_memberships(db, uid)
    orgs = await _my_orgs(db, ms_)
    ok = [oid for oid in orgs if CC.eligible(ms_, oid)]
    if not ok:
        return {"contests": []}
    cs = await db[CONTESTS].find({"org_id": {"$in": ok}, "kind": CC.KEY, "status": {"$ne": "draft"}}).sort(
        "start_at", -1).to_list(LIST_MAX)  # fmt: skip
    cs = [c for c in cs if CC.eligible(ms_, c["org_id"], c.get("group_ids"))]
    regs = {r["contest_id"] async for r in db[CONTEST_REGISTRATIONS].find(
        {"user_id": uid, "contest_id": {"$in": [c["_id"] for c in cs]}}, {"contest_id": 1})}  # fmt: skip
    return {"contests": [_card(c, orgs[c["org_id"]], at, {"x": 1} if c["_id"] in regs else None) for c in cs]}


@me.get("/{cid}")
async def my_contest(db: DB, auth: CustomerAuth, cid: str) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    c, o = await _my_contest(db, uid, cid)
    reg = await _reg(db, cid, uid)
    ps = await _problems(db, cid)
    ph = RU.phase(c, at)
    out = _card(c, o, at, reg) | {
        "anonymous": bool(reg and reg.get("anonymous")),
        "secondsToStart": RU.seconds_to_start(c, at),
        "secondsLeft": RU.seconds_left(c, at) if ph == "live" else 0,
        "canRegister": RU.can_register(c, at) and not reg,
        "points": False,
        "outline": RU.outline(ps),
        "problemList": [],
        "board": None,
        "honesty": CC.honesty(reg),
    }
    # hidden until the start; while live only for people who registered; after the end for everyone (practise-after)
    if RU.started(c, at) and (reg or RU.over(c, at)):
        out["problemList"] = [v for i, p in enumerate(ps) if (v := RU.problem_view(p, c, at, i))]
    if RU.started(c, at):
        out["board"] = await BD.view(db, c, uid)
    return out


class RegisterIn(CamelModel):
    anonymous: bool = False


@me.post("/{cid}/register")
async def register(db: DB, auth: CustomerAuth, cid: str, body: RegisterIn) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    c, _ = await _my_contest(db, uid, cid)
    await SV.entry_check(db, c, uid)  # the kind's own entry rule, as C1's generic register does
    if not RU.can_register(c, at):
        raise ApiError(409, "registration_closed", RU.TEXT["registration_closed"])
    await db[CONTEST_REGISTRATIONS].update_one(
        {"_id": f"{cid}:{uid}"},
        {"$set": {"anonymous": body.anonymous},
         "$setOnInsert": {"contest_id": cid, "user_id": uid, "at": at, "honesty": {"tab": 0, "fullscreen": 0}}},
        upsert=True,
    )  # fmt: skip
    BD.forget(cid)  # the Anonymous choice shows on the board at once, as C1's set_anonymous does
    return {"registered": True, "anonymous": body.anonymous}


class AnswerIn(CamelModel):
    pid: str = Field(..., max_length=80)
    language: str = Field(..., max_length=20)
    code: str = Field(..., max_length=SR.MAX_CODE)


async def _problem(db, cid: str, pid: str) -> dict[str, Any]:
    p = await db[CONTEST_PROBLEMS].find_one({"_id": pid, "contest_id": cid})
    if not p:
        raise NOT_FOUND
    return p


async def _judged(db, uid: str, p: dict[str, Any], body: AnswerIn, samples_only: bool) -> SR.Verdict:
    from app.trust.code.providers import ProviderDown

    try:
        return await SR.get(p.get("source") or "coding").judge(
            p, {"language": body.language, "code": body.code}, await _judge(db, uid), samples_only
        )
    except ProviderDown as e:
        raise SANDBOX_DOWN from e


@me.post("/{cid}/run")
async def run(db: DB, auth: CustomerAuth, cid: str, body: AnswerIn) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    c, _ = await _my_contest(db, uid, cid)
    await SV.entry_check(db, c, uid)
    if not RU.started(c, at):
        RU.require_live(c, at)  # 409 not_started
    if not RU.over(c, at) and not await _reg(db, cid, uid):
        raise ApiError(403, "not_registered", RU.TEXT["not_registered"])
    p = await _problem(db, cid, body.pid)
    key = f"cc-run:{uid}"
    await rate_limit.check(db, key, RUN_RULES)
    await rate_limit.record(db, key)
    return (await _judged(db, uid, p, body, True)).out()


@me.post("/{cid}/submit")
async def submit(db: DB, auth: CustomerAuth, cid: str, body: AnswerIn) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    c, _ = await _my_contest(db, uid, cid)
    await SV.entry_check(db, c, uid)
    practice = RU.over(c, at)  # after the end: practise-after mode, never counted
    if not practice:
        RU.require_live(c, at)  # the server's timer: 409 not_started / contest_over, no grace
        if not await _reg(db, cid, uid):
            raise ApiError(403, "not_registered", RU.TEXT["not_registered"])
    p = await _problem(db, cid, body.pid)
    key = f"cc-submit:{uid}"
    await rate_limit.check(db, key, SUBMIT_RULES)
    await rate_limit.record(db, key)
    v = await _judged(db, uid, p, body, False)  # it reached the server in time: it counts, at its arrival time
    await db[CONTEST_SUBMISSIONS].insert_one({"_id": new_id(), "contest_id": cid, "user_id": uid, "pid": p["_id"],
                                              "language": body.language, "code": body.code, "verdict": v.verdict,
                                              "passed": v.passed, "total": v.total, "at": at,
                                              "practice": practice})  # fmt: skip
    BD.forget(cid)  # the live board is kept LIVE_TTL in memory: a counted submit shows at once, as in C1's submit
    return v.out() | {"counted": not practice}


class HonestyIn(CamelModel):
    event: Literal["tab", "fullscreen"]


@me.post("/{cid}/honesty")
async def honesty(db: DB, auth: CustomerAuth, cid: str, body: HonestyIn) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    c, _ = await _my_contest(db, uid, cid)
    reg = await _reg(db, cid, uid)
    if RU.phase(c, at) != "live" or not reg:
        return CC.honesty(reg)  # only counted while the contest runs, for people taking part
    field = f"honesty.{body.event}"  # C1's shape, so C1's copy check counts it when it finalises the results
    await db[CONTEST_REGISTRATIONS].update_one(
        {"_id": reg["_id"], field: {"$lt": CC.HONESTY_MAX}}, {"$inc": {field: 1}}
    )
    return CC.honesty(await _reg(db, cid, uid))
