# ruff: noqa: E501  (dense response lines)
"""College test hall (PR T): a college's own timed placement tests, built from nm7's question banks (the rules are in
testhall_rules.py). College and institute organizations only (anything else 404), every plan.

Staff (/api/org/{org_id}/test-hall; the Scope decides who sees what):
  GET    ""                      the tests, the sections and what the bank can fill, the groups / batches / departments
  POST   ""                      a new draft {name, groupIds, batch?, dept, day, openTime, closeTime, minutes, sections,
                                 tabLimit, shuffle, blockCopy, showScore, cutoff}
  GET    /{id}                   the test
  PUT    /{id}                   change a draft
  DELETE /{id}                   delete a draft
  GET    /{id}/preview           a sample paper as a student sees it (no answers; nothing stored)
  POST   /{id}/publish           pick the students (consenting, in scope), email them (email only), show it on Home
  GET    /{id}/live              started / submitted / in progress / flagged, one row per student (refresh 30 s)
  POST   /{id}/extra-time        {id (membership), minutes}: more time for one student
  GET    /{id}/results           stats and the ranked table with section scores and flags
  GET    /{id}/export            the results rows for the Excel file (made in the browser); needs "export"
  POST   /{id}/share             {on}: each student sees their own score (only their own)

Who may act: owners, coordinators and Nm7 admins manage (create, edit, publish, extra time, share, export); a viewer
only looks (403 on changes). A coordinator limited to some groups makes tests for those groups only and sees only the
tests inside their groups. Create, publish, extra time, share and every export go to the Activity log.

Students (/api/me/college-tests):
  GET  ""                        my tests (Home): from a day before they open to two weeks after they close
  GET  /{id}                     the start screen (rules, what the college will see), the running paper, or my result
  POST /{id}/start               {agree}: one attempt only; the paper is made now and the server's clock starts
  PUT  /{id}/answers             {section, index, choice}: refused after the deadline
  POST /{id}/run                 {section, index, language, code}: the visible samples only
  POST /{id}/code                {section, index, language, code}: judged on the server with the hidden tests
  POST /{id}/event               {kind: tab | fullscreen | copy | paste}: counted; tab switches past the limit submit
  POST /{id}/submit              submit now

Who may take a test: the students picked when it was published, checked again on every request: still an active,
consenting member of the college (the readiness rule), account not disabled. The college sees results only of
students who share with it now (readiness.consenting_students), so a student who stops sharing drops out of the live
view, the results and the export at once.

Publishing emails each picked student once (the existing mailer through send_batch, 100 per call, at most MAX_EMAILS
per publish and PUBLISH_RULES per college). Email only: WhatsApp and SMS are never used here.

DPDP: three new collections. college_tests (the college's settings; created_by is cleared when that staff account is
erased), college_test_attempts (my paper, answers, code results, score, time, counts) and college_test_events (tab
switches, full-screen exits, copy / paste tries, extra time, submits). Attempts and events are in the retention
schedule, in Download my data (`export`) and deleted with the account (`erase`).
"""

import secrets
from datetime import UTC, date, datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Request
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.auth.models import new_id
from app.college import dashboard_rules as D
from app.college import readiness as RD
from app.college import testhall_rules as R
from app.college.common import HHMM, at_ist, log, scoped_groups
from app.contests import college as CC
from app.contests import rules as RU
from app.contests import sources as SR
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import (
    CONTEST_PROBLEMS,
    CONTESTS,
    DB,
    MEMBERSHIPS,
    ORGANIZATIONS,
    TEST_HALL_ATTEMPTS,
    TEST_HALL_EVENTS,
    TEST_HALL_TESTS,
    USERS,
)
from app.core.email import Email, MailerDep, send_batch
from app.core.errors import ApiError
from app.core.exports import csv_safe
from app.core.schemas import CamelModel
from app.core.time import IST, now
from app.orgs import coord
from app.orgs.scope import ACTIONS, NOT_FOUND, OrgScope, Scope
from app.seek.mock import engine as E
from app.trust import retention as RT

staff = APIRouter(prefix="/api/org/{org_id}/test-hall", tags=["org-college"])
me = APIRouter(prefix="/api/me/college-tests", tags=["job seekers"])

COLLEGE_TYPES = ("college", "institute")
MANAGERS = ("owner", "coordinator", "admin")
MAX_TESTS = 200  # listed per college
MAX_EMAILS = 3000  # per publish
POOL_CONTESTS = 200
MAX_EXTRA = 120  # minutes of extra time per student, in all
PUBLISH_RULES = [(20, timedelta(days=1))]
RUN_RULES = [(20, timedelta(minutes=1)), (300, timedelta(hours=1))]
SUBMIT_RULES = [(10, timedelta(minutes=1)), (120, timedelta(hours=1))]
REFRESH_S = 30
MANAGERS_ONLY = ApiError(403, "managers_only", "Only the college's Owner and coordinators can make and run tests.")
SANDBOX_DOWN = ApiError(
    503,
    "sandbox_down",
    "The code checker isn't available right now. Nothing was counted; please try again in a moment.",
)
TIME_OVER = ApiError(409, "time_over", "Your time is over. Your test was submitted.")

RT.register(RT.DataType("college_test_attempts", "College test hall attempts (your paper, answers, code results, score, time and tab-switch counts)",
                        730, 90, 1825, TEST_HALL_ATTEMPTS, field="created_at",
                        note="Deleted by the daily job 2 years after the test was published, or with the account"))  # fmt: skip
RT.register(RT.DataType("college_test_events", "College test hall events (tab switches, full-screen exits, copy or paste tries, extra time)",
                        365, 30, 1095, TEST_HALL_EVENTS, field="at",
                        note="Deleted by the daily job a year after the event, or with the account"))  # fmt: skip


async def _no_person_rows(_db, _uid: str) -> int:
    return 0  # a college's test settings are not one person's rows (erase clears created_by instead)


RT.register(RT.DataType("college_tests", "College test hall tests (the college's settings: name, sections, times)", 730, 180, 1825,
                        TEST_HALL_TESTS, field="close_at", erase=_no_person_rows,
                        note="Deleted by the daily job 2 years after the test closed"))  # fmt: skip


# ---------- bodies ----------


class SectionIn(CamelModel):
    key: str = Field(max_length=20)
    count: int = Field(ge=1, le=50)
    level: str = Field(max_length=10)


class HallTestIn(CamelModel):
    name: str = Field(min_length=1, max_length=R.MAX_NAME)
    group_ids: list[str] = Field(default_factory=list, max_length=50)
    batch: int | None = Field(None, ge=1990, le=2100)
    dept: str = Field("", max_length=80)
    day: date
    open_time: str = Field(pattern=HHMM.pattern)
    close_time: str = Field(pattern=HHMM.pattern)
    minutes: int = Field(ge=1, le=R.MAX_MINUTES)
    sections: list[SectionIn] = Field(max_length=R.MAX_SECTIONS)
    tab_limit: int = 3
    shuffle: bool = True
    block_copy: bool = True
    show_score: bool = False
    cutoff: int = Field(60, ge=0, le=100)


class ExtraIn(CamelModel):
    id: str = Field(max_length=64)
    minutes: int = Field(ge=1, le=60)


class ShareIn(CamelModel):
    on: bool


class StartIn(CamelModel):
    agree: bool


class AnswerIn(CamelModel):
    section: int = Field(ge=0, le=R.MAX_SECTIONS)
    index: int = Field(ge=0, le=60)
    choice: int | None = Field(None, ge=0, le=10)


class CodeIn(CamelModel):
    section: int = Field(ge=0, le=R.MAX_SECTIONS)
    index: int = Field(ge=0, le=10)
    language: str = Field(max_length=20)
    code: str = Field(max_length=SR.MAX_CODE)


class EventIn(CamelModel):
    kind: Literal["tab", "fullscreen", "copy", "paste"]


# ---------- helpers ----------


def _utc(v: Any) -> Any:
    return v.replace(tzinfo=UTC) if isinstance(v, datetime) and v.tzinfo is None else v


def _aware(d: dict[str, Any] | None, *keys: str) -> dict[str, Any] | None:
    if d:
        for k in keys:
            if k in d:
                d[k] = _utc(d[k])
    return d


def _test(d: dict[str, Any] | None) -> dict[str, Any] | None:
    return _aware(d, "open_at", "close_at", "created_at", "published_at")


def _att(d: dict[str, Any] | None) -> dict[str, Any] | None:
    return _aware(d, "started_at", "deadline", "finished_at", "created_at")


def _ms(v: datetime | None) -> int | None:
    return round(_utc(v).timestamp() * 1000) if isinstance(v, datetime) else None


def _bad(codes: list[str]) -> ApiError:
    return ApiError(422, codes[0], " ".join(R.TEXT.get(c, c) for c in codes), extra={"problems": codes})


def _raise(e: R.HallError) -> ApiError:
    return ApiError(e.status, e.code, e.message)


def _when(t: dict[str, Any]) -> str:
    o, c = t["open_at"].astimezone(IST), t["close_at"].astimezone(IST)
    end = c.strftime("%H:%M") if o.date() == c.date() else c.strftime("%d %b %Y, %H:%M")
    return f"{o.strftime('%d %b %Y')}, {o.strftime('%H:%M')} to {end} IST"


async def _org(db, scope: Scope) -> dict[str, Any]:
    o = await db[ORGANIZATIONS].find_one({"_id": scope.org_id})
    if not o or o.get("type") not in COLLEGE_TYPES:
        raise NOT_FOUND
    return o


def _manager(scope: Scope) -> None:
    if scope.role not in MANAGERS:
        raise MANAGERS_ONLY


async def _get(db, scope: Scope, tid: str) -> dict[str, Any]:
    t = _test(await db[TEST_HALL_TESTS].find_one({"_id": tid, "org_id": scope.org_id}))
    # PR D: like a group-limited coordinator, a department coordinator sees only the tests for one of their departments
    if not t or not CC.visible_to_staff(t, scope.group_ids) or not coord.owns_dept(scope, t.get("dept")):
        raise NOT_FOUND
    return t


def _playground() -> dict[str, dict[str, Any]]:
    from app.playground import problems as PG

    return {f"pg:{p['id']}": p for p in PG.PROBLEMS}


async def problem_pools(db, at: datetime) -> dict[str, list[dict[str, Any]]]:
    """The coding and SQL problems a test may draw from: the code playground's practice problems (coding) and the
    problems of finished nm7 contests (coding and SQL). Hidden tests stay on the server."""
    out: dict[str, list[dict[str, Any]]] = {
        "coding": [{"id": k, "level": p["level"]} for k, p in _playground().items()],
        "sql": [],
    }
    cs = (
        await db[CONTESTS]
        .find({"status": "final", "end_at": {"$lte": at}, **RU.public_query()})
        .sort("end_at", -1)
        .to_list(POOL_CONTESTS)
    )
    ok = [c["_id"] for c in cs if CC.pool_contest_ok(c, at)]
    if ok:
        q = {"contest_id": {"$in": ok}, "source": {"$in": ["coding", "sql", None]}}
        async for p in db[CONTEST_PROBLEMS].find(q, {"level": 1, "source": 1}):
            if p.get("level") in E.LEVELS:
                out["sql" if p.get("source") == "sql" else "coding"].append(
                    {"id": f"cp:{p['_id']}", "level": p["level"]}
                )
    return out


async def capacity(db, at: datetime) -> dict[str, dict[str, int]]:
    return R.mcq_capacity(E.bank()) | R.problem_capacity(await problem_pools(db, at))


async def load_problem(db, pid: str) -> dict[str, Any] | None:
    """A problem of a paper, with its hidden tests (server side only)."""
    if pid.startswith("pg:"):
        p = _playground().get(pid)
        if not p:
            return None
        return {"source": "coding", "level": p["level"], "title": p["title"]["en"], "statement": p["text"]["en"],
                "samples": p["samples"], "hidden": p["hidden"]}  # fmt: skip
    if pid.startswith("cp:"):
        return await db[CONTEST_PROBLEMS].find_one({"_id": pid[3:]})
    return None


async def _students(db, scope: Scope, t: dict[str, Any]) -> list[dict[str, Any]]:
    """The test's students the college may see: consenting, in scope, in the test's groups, batch and department."""
    rows = await RD.consenting_students(db, scope, t.get("group_ids"))
    return D.apply_filters(rows, t.get("batch"), t.get("dept") or "")


def _doc(body: HallTestIn, scope: Scope, group_ids: list[str] | None) -> dict[str, Any]:
    coord.require_dept(scope, body.dept)  # PR D: a department coordinator's test is for one of their departments
    o, c = at_ist(body.day.isoformat(), body.open_time), at_ist(body.day.isoformat(), body.close_time)
    return {"name": " ".join(body.name.split()), "group_ids": group_ids, "batch": body.batch, "dept": " ".join(body.dept.split()),
            "open_at": o.astimezone(UTC), "close_at": c.astimezone(UTC), "minutes": body.minutes,
            "sections": [{"key": s.key, "count": s.count, "level": s.level} for s in body.sections],
            "rules": {"fullscreen": True, "tab_limit": body.tab_limit, "shuffle": body.shuffle, "block_copy": body.block_copy,
                      "show_score": body.show_score, "one_attempt": True},
            "cutoff": body.cutoff}  # fmt: skip


async def _groups_for(db, scope: Scope, ids: list[str]) -> list[str] | None:
    if ids:
        return [g["_id"] for g in await scoped_groups(db, scope, ids)]  # unknown or outside the limit: 404
    return list(scope.group_ids) if scope.group_ids is not None else None


def rules_view(t: dict[str, Any]) -> dict[str, Any]:
    r = t.get("rules") or {}
    return {"fullscreen": True, "tabLimit": r.get("tab_limit", 3), "shuffle": bool(r.get("shuffle")), "blockCopy": bool(r.get("block_copy")),
            "showScore": bool(r.get("show_score")), "oneAttempt": True}  # fmt: skip


def summary(t: dict[str, Any], at: datetime, names: dict[str, str] | None = None) -> dict[str, Any]:
    secs = [R.section_info(s) for s in t["sections"]]
    o, c = t["open_at"].astimezone(IST), t["close_at"].astimezone(IST)
    return {"id": t["_id"], "name": t["name"], "phase": R.phase(t, at), "status": t.get("status"), "when": _when(t),
            "day": o.date().isoformat(), "openTime": o.strftime("%H:%M"), "closeTime": c.strftime("%H:%M"),
            "openAt": _ms(t["open_at"]), "closeAt": _ms(t["close_at"]), "minutes": t["minutes"], "sections": secs,
            "totals": R.totals(t["sections"]), "rules": rules_view(t), "cutoff": t.get("cutoff", 60),
            "groupIds": t.get("group_ids"), "groups": [(names or {}).get(g, "") for g in t.get("group_ids") or []],
            "batch": t.get("batch"), "dept": t.get("dept") or "", "invited": t.get("invited", 0),
            "emailed": t.get("emailed"), "shared": bool(t.get("scores_shared")), "createdAt": _ms(t.get("created_at"))}  # fmt: skip


async def _names(db, scope: Scope) -> dict[str, str]:
    return {g["_id"]: g["name"] for g in await scoped_groups(db, scope)}


# ---------- staff ----------


@staff.get("")
async def list_tests(db: DB, scope: OrgScope) -> dict[str, Any]:
    await _org(db, scope)
    at = now()
    groups = await scoped_groups(db, scope)
    names = {g["_id"]: g["name"] for g in groups}
    q: dict[str, Any] = {"org_id": scope.org_id}
    ts = [_test(t) for t in await db[TEST_HALL_TESTS].find(q).sort("open_at", -1).to_list(MAX_TESTS)]
    ts = [t for t in ts if CC.visible_to_staff(t, scope.group_ids) and coord.owns_dept(scope, t.get("dept"))]
    people = await RD.consenting_students(db, scope)
    return {"tests": [summary(t, at, names) for t in ts], "canManage": scope.role in MANAGERS and scope.can("tests"),
            "canExport": scope.role in MANAGERS and "export" in ACTIONS[scope.role],
            "catalog": R.catalog(await capacity(db, at)), "levels": [{"key": k, "name": R.LEVEL_NAMES[k]} for k in R.LEVELS],
            "options": {"groups": [{"id": g["_id"], "name": g["name"]} for g in groups], **D.options(people)},
            "rules": {"tabLimits": list(R.TAB_LIMITS), "minMinutes": R.MIN_MINUTES, "maxMinutes": R.MAX_MINUTES,
                      "maxSections": R.MAX_SECTIONS, "refreshSeconds": REFRESH_S, "homeBeforeHours": 24}}  # fmt: skip


def _validate(doc: dict[str, Any]) -> None:
    probs = R.check_setup(doc)
    if probs:
        raise _bad(probs)


@staff.post("", status_code=201)
async def create(request: Request, db: DB, scope: OrgScope, body: HallTestIn) -> dict[str, Any]:
    await _org(db, scope)
    _manager(scope)
    at = now()
    doc = _doc(body, scope, await _groups_for(db, scope, body.group_ids))
    _validate(doc)
    if doc["close_at"] <= at:
        raise _bad(["closed"])
    doc |= {"_id": new_id(), "org_id": scope.org_id, "status": "draft", "seed": secrets.token_hex(16), "created_by": scope.actor_id,
            "created_at": at, "updated_at": at}  # fmt: skip
    await db[TEST_HALL_TESTS].insert_one(doc)
    await log(db, scope, request, "test_hall_create", doc["_id"], name=doc["name"], sections=len(doc["sections"]))
    return summary(doc, at, await _names(db, scope))


@staff.get("/{tid}")
async def detail(db: DB, scope: OrgScope, tid: str) -> dict[str, Any]:
    await _org(db, scope)
    return summary(await _get(db, scope, tid), now(), await _names(db, scope))


@staff.put("/{tid}")
async def update(db: DB, scope: OrgScope, tid: str, body: HallTestIn) -> dict[str, Any]:
    await _org(db, scope)
    _manager(scope)
    t = await _get(db, scope, tid)
    if t.get("status") != "draft":
        raise ApiError(409, "published", "A published test can't be changed.")
    at = now()
    doc = _doc(body, scope, await _groups_for(db, scope, body.group_ids))
    _validate(doc)
    if doc["close_at"] <= at:
        raise _bad(["closed"])
    await db[TEST_HALL_TESTS].update_one(
        {"_id": tid, "status": "draft"}, {"$set": doc | {"updated_at": at, "updated_by": scope.actor_id}}
    )
    return summary(t | doc, at, await _names(db, scope))


@staff.delete("/{tid}", status_code=204)
async def delete(db: DB, scope: OrgScope, tid: str) -> None:
    await _org(db, scope)
    _manager(scope)
    t = await _get(db, scope, tid)
    if t.get("status") != "draft":
        raise ApiError(409, "published", "A published test can't be deleted.")
    await db[TEST_HALL_TESTS].delete_one({"_id": tid, "status": "draft"})


async def paper_view(db, paper: list[dict[str, Any]], a: dict[str, Any] | None) -> list[dict[str, Any]]:
    """The paper as the student sees it: questions without answers, problems without hidden tests, saved answers."""
    bank = E.bank()
    answers = (a or {}).get("answers") or {}
    code = (a or {}).get("code") or {}
    out = []
    for si, sec in enumerate(paper):
        items = []
        for qi, it in enumerate(sec["items"]):
            k = f"{si}:{qi}"
            if sec["kind"] == "mcq":
                items.append(R.question_view(it, bank) | {"choice": answers.get(k)})
            else:
                p = await load_problem(db, it["p"])
                if not p:
                    items.append({"missing": True, "level": it["level"]})
                    continue
                src = SR.get(p.get("source") or "coding")
                saved = code.get(k) or {}
                items.append(src.public(p) | {"level": it["level"], "kind": sec["kind"],
                                              "saved": {"language": saved.get("language"), "code": saved.get("code") or "",
                                                        "passed": saved.get("passed"), "total": saved.get("total")} if saved else None})  # fmt: skip
        out.append(
            {
                "key": sec["key"],
                "name": sec["name"],
                "kind": sec["kind"],
                "marks": R.SECTIONS[sec["key"]]["marks"],
                "items": items,
            }
        )
    return out


@staff.get("/{tid}/preview")
async def preview(db: DB, scope: OrgScope, tid: str) -> dict[str, Any]:
    """A sample paper (made for this staff member; another student gets another mix of the same difficulty)."""
    await _org(db, scope)
    t = await _get(db, scope, tid)
    at = now()
    pools = await problem_pools(db, at)
    paper = R.build_paper(t, f"preview:{scope.actor_id}", E.bank(), pools)
    o = await db[ORGANIZATIONS].find_one({"_id": scope.org_id}, {"name": 1})
    return {"test": summary(t, at), "paper": await paper_view(db, paper, None), "privacy": R.privacy_text((o or {}).get("name", "")),
            "short": R.short_sections(t["sections"], R.mcq_capacity(E.bank()) | R.problem_capacity(pools))}  # fmt: skip


def _email(u: dict[str, Any], o: dict[str, Any], t: dict[str, Any]) -> Email:
    """The publish email: the test's name, window and time allowed, and a link to it. No scores, no free text."""
    from html import escape

    url = f"{get_settings().site_url}/me/test-hall/{t['_id']}"
    first = (u.get("name") or "").split(" ")[0] or "there"
    when, college, name = _when(t), o.get("name") or "Your college", t["name"]
    text = (f"Hi {first},\n\n{college} has set a test for you on nm7: {name}.\n\nWhen: {when}\nTime allowed: {t['minutes']} minutes\n\n"
            "It shows on your nm7 Home from a day before. Start any time while it is open; you get one attempt, in full "
            f"screen.\n\nOpen the test: {url}\n\nNm7 · nm7.si")  # fmt: skip
    style = "font-family:Arial,sans-serif;font-size:15px;color:#111;line-height:1.5"
    html = (f'<div style="{style}"><p>Hi {escape(first)},</p><p><b>{escape(college)}</b> has set a test for you on nm7: '
            f"<b>{escape(name)}</b>.</p><p>When: {escape(when)}<br>Time allowed: {t['minutes']} minutes</p>"
            "<p>It shows on your nm7 Home from a day before. Start any time while it is open; you get one attempt, in full screen.</p>"
            f'<p><a href="{escape(url)}" style="background:#111;color:#fff;padding:10px 18px;border-radius:8px;text-decoration:none;'
            'display:inline-block">Open the test</a></p></div>')  # fmt: skip
    return Email(u["email"], u.get("name") or u["email"], f"{college}: {name}", text, html)


async def email_students(db, mailer, o: dict[str, Any], t: dict[str, Any], uids: list[str]) -> dict[str, int]:
    """Email only (never WhatsApp or SMS): one email per picked student, demo and bounced addresses skipped."""
    out = {"sent": 0, "failed": 0, "skipped": 0, "overLimit": 0}
    users = [
        u
        async for u in db[USERS].find(
            {"_id": {"$in": uids}, "disabled_at": None}, {"email": 1, "name": 1, "demo": 1, "email_bounced": 1}
        )
    ]
    todo = []
    for u in users:
        if o.get("demo") or u.get("demo") or not u.get("email") or u.get("email_bounced"):
            out["skipped"] += 1
        elif len(todo) >= MAX_EMAILS:
            out["overLimit"] += 1
        else:
            todo.append(u)
    out["skipped"] += len(uids) - len(users)
    if todo:
        results = await send_batch(mailer, [_email(u, o, t) for u in todo])
        out["sent"] = sum(1 for ok in results if ok)
        out["failed"] = len(results) - out["sent"]
    return out


@staff.post("/{tid}/publish")
async def publish(request: Request, db: DB, mailer: MailerDep, scope: OrgScope, tid: str) -> dict[str, Any]:
    o = await _org(db, scope)
    _manager(scope)
    t = await _get(db, scope, tid)
    if t.get("status") != "draft":
        raise ApiError(409, "published", "This test is already published.")
    at = now()
    _validate(t)
    if t["close_at"] <= at:
        raise _bad(["closed"])
    if R.short_sections(t["sections"], await capacity(db, at)):
        raise _bad(["bank"])
    people = await _students(db, scope, t)
    if not people:
        raise _bad(["no_students"])
    key = f"test-hall-publish:{scope.org_id}"
    await rate_limit.check(
        db, key, PUBLISH_RULES, "This college published many tests today. Please try again tomorrow."
    )
    await rate_limit.record(db, key)
    r = await db[TEST_HALL_TESTS].update_one({"_id": tid, "status": "draft"}, {"$set": {"status": "published", "published_at": at,
                                                                                     "published_by": scope.actor_id, "invited": len(people)}})  # fmt: skip
    if not r.modified_count:
        raise ApiError(409, "published", "This test is already published.")
    rows = [{"_id": f"{tid}:{p['user_id']}", "test_id": tid, "org_id": scope.org_id, "user_id": p["user_id"], "membership_id": p["id"],
             "group_id": p["group_id"], "status": "invited", "extra_minutes": 0, "honesty": {}, "created_at": at} for p in people]  # fmt: skip
    if rows:
        await db[TEST_HALL_ATTEMPTS].insert_many(rows)
    sent = await email_students(db, mailer, o, t, [p["user_id"] for p in people])
    await db[TEST_HALL_TESTS].update_one({"_id": tid}, {"$set": {"emailed": sent}})
    await log(
        db, scope, request, "test_hall_publish", tid, name=t["name"], students=len(people), channel="email", **sent
    )
    t |= {"status": "published", "invited": len(people), "emailed": sent, "published_at": at}
    return summary(t, at, await _names(db, scope))


async def finalize(db, a: dict[str, Any], t: datetime, by: str) -> dict[str, Any]:
    """Submit an attempt (by the student, the deadline or the tab-switch limit) and grade it on the server."""
    res = R.grade(a, E.bank())
    fin = min(t, a["deadline"]) if by == "time" else t
    r = await db[TEST_HALL_ATTEMPTS].update_one({"_id": a["_id"], "status": "running"},
                                                {"$set": {"status": "submitted", "finished_at": fin, "submitted_by": by, "result": res}})  # fmt: skip
    if r.modified_count:
        await _event(db, a, "submit", by=by)
    return _att(await db[TEST_HALL_ATTEMPTS].find_one({"_id": a["_id"]}))


async def sweep(db, t: datetime, test_id: str | None = None, cap: int = 500) -> int:
    """Submit every running attempt past its deadline (the live view, the results and the automation pass call it)."""
    q: dict[str, Any] = {"status": "running", "deadline": {"$lt": t - R.GRACE}}
    if test_id:
        q["test_id"] = test_id
    n = 0
    for a in await db[TEST_HALL_ATTEMPTS].find(q).to_list(cap):
        await finalize(db, _att(a), t, "time")
        n += 1
    return n


async def pass_(db, at: datetime | None = None) -> int:
    """The automation pass: auto-submit at the deadline even when nobody opens the page."""
    return await sweep(db, at or now())


async def _event(db, a: dict[str, Any], kind: str, **extra: Any) -> None:
    await db[TEST_HALL_EVENTS].insert_one({"_id": new_id(), "test_id": a["test_id"], "org_id": a["org_id"], "user_id": a["user_id"],
                                           "kind": kind, "at": now(), **extra})  # fmt: skip


async def _attempts_seen(db, scope: Scope, t: dict[str, Any]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """(student row, attempt) for the test's students who share with the college now."""
    people = {p["user_id"]: p for p in await RD.consenting_students(db, scope, t.get("group_ids"))}
    out = []
    async for a in db[TEST_HALL_ATTEMPTS].find({"test_id": t["_id"], "user_id": {"$in": list(people)}}):
        out.append((people[a["user_id"]], _att(a)))
    return out


def _honesty(a: dict[str, Any]) -> dict[str, int]:
    h = a.get("honesty") or {}
    return {"tab": int(h.get("tab") or 0), "fullscreen": int(h.get("fullscreen") or 0),
            "copyPaste": int(h.get("copy") or 0) + int(h.get("paste") or 0)}  # fmt: skip


@staff.get("/{tid}/live")
async def live(db: DB, scope: OrgScope, tid: str) -> dict[str, Any]:
    await _org(db, scope)
    t = await _get(db, scope, tid)
    at = now()
    await sweep(db, at, tid)
    pairs = await _attempts_seen(db, scope, t)
    rows = []
    for p, a in pairs:
        fl = R.flags(a)
        rows.append({"id": p["id"], "name": p["name"], "roll": p.get("roll", ""), "group": p.get("group", ""), "dept": p.get("branch", ""),
                     "status": a["status"], "seconds": R.seconds_used(a, at), "deadline": _ms(a.get("deadline")),
                     "extraMinutes": int(a.get("extra_minutes") or 0), **_honesty(a), "flags": fl, "flagged": bool(fl)})  # fmt: skip
    order = {"running": 0, "submitted": 1, "invited": 2}
    rows.sort(key=lambda r: (order.get(r["status"], 3), (r["name"] or "").lower()))
    return {"test": summary(t, at), "now": _ms(at), "counts": R.live_counts([a for _, a in pairs]), "rows": rows,
            "refreshSeconds": REFRESH_S, "canManage": scope.role in MANAGERS and scope.can("tests")}  # fmt: skip


@staff.post("/{tid}/extra-time")
async def extra_time(request: Request, db: DB, scope: OrgScope, tid: str, body: ExtraIn) -> dict[str, Any]:
    await _org(db, scope)
    _manager(scope)
    t = await _get(db, scope, tid)
    seen = {p["id"]: a for p, a in await _attempts_seen(db, scope, t)}
    a = seen.get(body.id)
    if not a:
        raise NOT_FOUND
    if a["status"] == "submitted":
        raise ApiError(409, "submitted", "This student has already submitted.")
    extra = int(a.get("extra_minutes") or 0) + body.minutes
    if extra > MAX_EXTRA:
        raise ApiError(422, "too_much", f"At most {MAX_EXTRA} minutes of extra time in all.")
    sets: dict[str, Any] = {"extra_minutes": extra}
    q: dict[str, Any] = {"_id": a["_id"], "status": a["status"], "extra_minutes": a.get("extra_minutes", 0)}
    if a["status"] == "running":
        sets["deadline"] = R.deadline_for(t, a["started_at"], extra)
    r = await db[TEST_HALL_ATTEMPTS].update_one(q, {"$set": sets})
    if not r.modified_count:
        raise ApiError(409, "changed", "This student's attempt just changed. Please try again.")
    await _event(db, a, "extra_time", minutes=body.minutes, by=scope.actor_id)
    await log(db, scope, request, "test_hall_extra_time", tid, member=body.id, minutes=body.minutes, total=extra)
    return {"id": body.id, "extraMinutes": extra, "deadline": _ms(sets.get("deadline"))}


async def _result_rows(db, scope: Scope, t: dict[str, Any], at: datetime) -> tuple[list[dict[str, Any]], int]:
    await sweep(db, at, t["_id"])
    pairs = await _attempts_seen(db, scope, t)
    rows = []
    for p, a in pairs:
        if a["status"] != "submitted":
            continue
        res = a.get("result") or R.grade(a, E.bank())
        fl = R.flags(a)
        rows.append({"id": p["id"], "name": p["name"], "roll": p.get("roll", ""), "group": p.get("group", ""), "dept": p.get("branch", ""),
                     "score": res["score"], "max": res["max"], "pct": res["pct"],
                     "sections": [{"key": s["key"], "score": s["score"], "max": s["max"]} for s in res["sections"]],
                     "seconds": R.seconds_used(a, at), **_honesty(a), "flags": fl, "submittedBy": a.get("submitted_by")})  # fmt: skip
    return R.ranked(rows), len(pairs)


@staff.get("/{tid}/results")
async def results(db: DB, scope: OrgScope, tid: str) -> dict[str, Any]:
    await _org(db, scope)
    t = await _get(db, scope, tid)
    at = now()
    rows, invited = await _result_rows(db, scope, t, at)
    return {"test": summary(t, at), "stats": R.stats(rows, int(t.get("cutoff", 60)), invited), "rows": rows,
            "columns": [R.section_info(s) for s in t["sections"]], "canManage": scope.role in MANAGERS and scope.can("tests"),
            "note": "Flags are for a person to review. They never change a score."}  # fmt: skip


@staff.get("/{tid}/export")
async def export_rows(request: Request, db: DB, scope: OrgScope, tid: str) -> dict[str, Any]:
    """The rows of the Excel file (made in the browser). Every text cell is formula-safe."""
    await _org(db, scope)
    _manager(scope)
    scope.require("export")
    t = await _get(db, scope, tid)
    at = now()
    rows, _ = await _result_rows(db, scope, t, at)
    cols = [R.section_info(s) for s in t["sections"]]
    head = ["Rank", "Name", "Roll number", "Department", "Group", "Score", "Out of", "%", *[c["name"] for c in cols],
            "Time used (minutes)", "Tab switches", "Full-screen exits", "Copy or paste tries", "Flags"]  # fmt: skip
    body = [[r["rank"], csv_safe(r["name"]), csv_safe(r["roll"]), csv_safe(r["dept"]), csv_safe(r["group"]), r["score"], r["max"], r["pct"],
             *[s["score"] for s in r["sections"]], round((r["seconds"] or 0) / 60, 1), r["tab"], r["fullscreen"], r["copyPaste"],
             csv_safe("; ".join(f["label"] for f in r["flags"]))] for r in rows]  # fmt: skip
    await log(db, scope, request, "test_hall_export", tid, rows=len(rows), format="xlsx")
    return {"name": csv_safe(t["name"]), "head": head, "rows": body}


@staff.post("/{tid}/share")
async def share(request: Request, db: DB, scope: OrgScope, tid: str, body: ShareIn) -> dict[str, Any]:
    await _org(db, scope)
    _manager(scope)
    t = await _get(db, scope, tid)
    if t.get("status") != "published":
        raise ApiError(409, "draft", "Publish the test first.")
    await db[TEST_HALL_TESTS].update_one({"_id": tid}, {"$set": {"scores_shared": body.on, "scores_shared_at": now()}})
    await log(db, scope, request, "test_hall_share", tid, on=body.on)
    return {"shared": body.on}


# ---------- students ----------


async def _mine(db, uid: str, tid: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """(test, attempt, organization) for a picked student who still shares with the college; else 404."""
    a = _att(await db[TEST_HALL_ATTEMPTS].find_one({"_id": f"{tid}:{uid}"}))
    t = _test(await db[TEST_HALL_TESTS].find_one({"_id": tid, "status": "published"})) if a else None
    if not a or not t:
        raise NOT_FOUND
    m = await db[MEMBERSHIPS].find_one({"_id": a["membership_id"], "user_id": uid, **RD.SHARE_Q}, {"_id": 1})
    o = await db[ORGANIZATIONS].find_one({"_id": t["org_id"]}, {"name": 1, "type": 1, "status": 1})
    if not m or not o or o.get("type") not in COLLEGE_TYPES or o.get("status") == "archived":
        raise NOT_FOUND
    return t, a, o


def _score_visible(t: dict[str, Any]) -> bool:
    return bool((t.get("rules") or {}).get("show_score")) or bool(t.get("scores_shared"))


def _my_card(t: dict[str, Any], a: dict[str, Any], o: dict[str, Any], at: datetime) -> dict[str, Any]:
    res = a.get("result") if a.get("status") == "submitted" and _score_visible(t) else None
    return {"id": t["_id"], "name": t["name"], "college": o.get("name", ""), "phase": R.phase(t, at), "when": _when(t),
            "openAt": _ms(t["open_at"]), "closeAt": _ms(t["close_at"]), "minutes": t["minutes"], "totals": R.totals(t["sections"]),
            "status": a["status"], "result": {"score": res["score"], "max": res["max"], "pct": res["pct"]} if res else None}  # fmt: skip


@me.get("")
async def my_tests(db: DB, auth: CustomerAuth) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    out = []
    for a in await db[TEST_HALL_ATTEMPTS].find({"user_id": uid}).sort("created_at", -1).to_list(50):
        try:
            t, a2, o = await _mine(db, uid, a["test_id"])
        except ApiError:
            continue
        if R.on_home(t, at, bool(t.get("scores_shared")) and a2["status"] == "submitted"):
            out.append(_my_card(t, a2, o, at))
    out.sort(key=lambda c: (c["phase"] != "open", c["openAt"] or 0))
    return {"tests": out}


async def _current(db, t: dict[str, Any], a: dict[str, Any], at: datetime) -> dict[str, Any]:
    if R.overdue(a, at):
        a = await finalize(db, a, at, "time")
    return a


@me.get("/{tid}")
async def my_test(db: DB, auth: CustomerAuth, tid: str) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    t, a, o = await _mine(db, uid, tid)
    a = await _current(db, t, a, at)
    out = {"test": _my_card(t, a, o, at) | {"sections": [R.section_info(s) for s in t["sections"]], "rules": rules_view(t)},
           "privacy": R.privacy_text(o.get("name", "")), "now": _ms(at), "status": a["status"]}  # fmt: skip
    if a["status"] == "running":
        out |= {"deadline": _ms(a["deadline"]), "startedAt": _ms(a["started_at"]), "paper": await paper_view(db, a["paper"], a),
                "honesty": _honesty(a)}  # fmt: skip
    if a["status"] == "submitted":
        res = a.get("result") or {}
        out["submittedBy"] = a.get("submitted_by")
        if _score_visible(t):
            out["result"] = {"score": res.get("score"), "max": res.get("max"), "pct": res.get("pct"),
                             "sections": [{"name": s["name"], "score": s["score"], "max": s["max"]} for s in res.get("sections") or []]}  # fmt: skip
    return out


@me.post("/{tid}/start")
async def start(db: DB, auth: CustomerAuth, tid: str, body: StartIn) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    t, a, o = await _mine(db, uid, tid)
    a = await _current(db, t, a, at)
    try:
        R.can_start(t, a, at)
    except R.HallError as e:
        raise _raise(e) from None
    if a["status"] == "invited":
        if not body.agree:
            raise ApiError(422, "agree", "Please read what your college will see and agree to start.")
        pools = await problem_pools(db, at)
        paper = R.build_paper(t, uid, E.bank(), pools)
        for _ in range(2):  # extra time given at the same moment: read it again once
            extra = int(a.get("extra_minutes") or 0)
            sets = {"status": "running", "paper": paper, "started_at": at, "deadline": R.deadline_for(t, at, extra),
                    "answers": {}, "code": {}, "agreed_at": at}  # fmt: skip
            r = await db[TEST_HALL_ATTEMPTS].update_one(
                {"_id": a["_id"], "status": "invited", "extra_minutes": extra}, {"$set": sets}
            )
            if (
                r.modified_count
                or not (a := _att(await db[TEST_HALL_ATTEMPTS].find_one({"_id": a["_id"]})))
                or a["status"] != "invited"
            ):
                break
        if r.modified_count:
            await _event(db, a, "start")
    return await my_test(db, auth, tid)


async def _running(db, uid: str, tid: str, at: datetime) -> tuple[dict[str, Any], dict[str, Any]]:
    t, a, _ = await _mine(db, uid, tid)
    if a["status"] == "running" and R.overdue(a, at):
        await finalize(db, a, at, "time")
        raise TIME_OVER
    if a["status"] == "submitted":
        raise ApiError(409, "submitted", "Your test is already submitted.")
    if a["status"] != "running":
        raise ApiError(409, "not_started", "Start the test first.")
    return t, a


def _item(a: dict[str, Any], s: int, i: int, kind: tuple[str, ...]) -> dict[str, Any]:
    paper = a.get("paper") or []
    if s >= len(paper) or i >= len(paper[s]["items"]) or paper[s]["kind"] not in kind:
        raise ApiError(404, "not_found", "This question isn't in your test.")
    return paper[s]["items"][i]


@me.put("/{tid}/answers")
async def answer(db: DB, auth: CustomerAuth, tid: str, body: AnswerIn) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    t, a = await _running(db, uid, tid, at)
    it = _item(a, body.section, body.index, ("mcq",))
    if body.choice is not None and body.choice >= len(it.get("perm") or []):
        raise ApiError(422, "choice", "Pick one of the options.")
    r = await db[TEST_HALL_ATTEMPTS].update_one({"_id": a["_id"], "status": "running", "deadline": {"$gte": at - R.GRACE}},
                                                {"$set": {f"answers.{body.section}:{body.index}": body.choice, "updated_at": at}})  # fmt: skip
    if not r.matched_count:
        raise TIME_OVER
    return {"saved": True, "now": _ms(at)}


async def _judge_ctx(db, uid: str) -> SR.Judge:
    from app.site import get_site
    from app.trust.code import service as TS

    site = await get_site(db)
    provider = await TS.provider_for(db, uid, site)
    if not provider:
        raise SANDBOX_DOWN
    return SR.Judge(provider, TS.limits_of(TS.settings_of(site)))


async def _judged(db, uid: str, pid: str, body: CodeIn, samples_only: bool) -> SR.Verdict:
    from app.trust.code.providers import ProviderDown

    p = await load_problem(db, pid)
    if not p:
        raise ApiError(404, "not_found", "This problem isn't here any more.")
    try:
        return await SR.get(p.get("source") or "coding").judge(p, {"language": body.language, "code": body.code},
                                                             await _judge_ctx(db, uid), samples_only)  # fmt: skip
    except ProviderDown as e:
        raise SANDBOX_DOWN from e


@me.post("/{tid}/run")
async def run(db: DB, auth: CustomerAuth, tid: str, body: CodeIn) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    _, a = await _running(db, uid, tid, at)
    it = _item(a, body.section, body.index, R.PROBLEM_KINDS)
    key = f"test-hall-run:{uid}"
    await rate_limit.check(db, key, RUN_RULES)
    await rate_limit.record(db, key)
    return (await _judged(db, uid, it["p"], body, True)).out()


@me.post("/{tid}/code")
async def submit_code(db: DB, auth: CustomerAuth, tid: str, body: CodeIn) -> dict[str, Any]:
    """Judged with the hidden tests on the server; it counts when it reached the server in time. The best result is kept."""
    uid, at = auth.user.id, now()
    _, a = await _running(db, uid, tid, at)
    it = _item(a, body.section, body.index, R.PROBLEM_KINDS)
    key = f"test-hall-submit:{uid}"
    await rate_limit.check(db, key, SUBMIT_RULES)
    await rate_limit.record(db, key)
    v = await _judged(db, uid, it["p"], body, False)
    k = f"{body.section}:{body.index}"
    prev = (a.get("code") or {}).get(k) or {}
    kept = v.passed >= int(prev.get("passed") or 0)
    if kept:
        await db[TEST_HALL_ATTEMPTS].update_one({"_id": a["_id"], "status": "running"}, {"$set": {f"code.{k}": {
            "language": body.language, "code": body.code, "passed": v.passed, "total": v.total, "verdict": v.verdict, "at": at}}})  # fmt: skip
    return {
        "verdict": v.verdict,
        "passed": v.passed,
        "total": v.total,
        "kept": kept,
        "samples": v.samples,
        "error": v.error,
    }


@me.post("/{tid}/event")
async def event(db: DB, auth: CustomerAuth, tid: str, body: EventIn) -> dict[str, Any]:
    """A tab switch, a full-screen exit or a copy / paste try: counted for review. Tab switches at the college's limit
    submit the test (the only automatic action)."""
    uid, at = auth.user.id, now()
    t, a = await _running(db, uid, tid, at)
    a2 = _att(await db[TEST_HALL_ATTEMPTS].find_one_and_update({"_id": a["_id"], "status": "running"},
                                                              {"$inc": {f"honesty.{body.kind}": 1}}, return_document=True))  # fmt: skip
    if not a2:
        raise ApiError(409, "submitted", "Your test is already submitted.")
    await _event(db, a2, body.kind)
    limit = int((t.get("rules") or {}).get("tab_limit") or 3)
    n = int((a2.get("honesty") or {}).get("tab") or 0)
    submitted = False
    if body.kind == "tab" and n >= limit:
        await finalize(db, a2, at, "tabs")
        submitted = True
    return {"honesty": _honesty(a2), "tabLimit": limit, "submitted": submitted}


@me.post("/{tid}/submit")
async def submit(db: DB, auth: CustomerAuth, tid: str) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    t, a, _ = await _mine(db, uid, tid)
    if a["status"] == "running":
        await finalize(db, a, at, "time" if R.overdue(a, at) else "student")
    elif a["status"] != "submitted":
        raise ApiError(409, "not_started", "Start the test first.")
    return await my_test(db, auth, tid)


# ---------- readiness and DPDP ----------


def _iso(v: Any) -> Any:
    return v.isoformat() if isinstance(v, datetime) else v


async def export(db, uid: str) -> list[dict[str, Any]]:
    """For "Download my data": my test hall attempts (score, times, counts, how many answered) and their events."""
    out = []
    async for a in db[TEST_HALL_ATTEMPTS].find({"user_id": uid}).sort("created_at", 1):
        t = await db[TEST_HALL_TESTS].find_one({"_id": a["test_id"]}, {"name": 1, "org_id": 1}) or {}
        o = await db[ORGANIZATIONS].find_one({"_id": t.get("org_id")}, {"name": 1}) or {}
        events = [{"kind": e["kind"], "at": _iso(e["at"]), **({"minutes": e["minutes"]} if e.get("minutes") else {})}
                  async for e in db[TEST_HALL_EVENTS].find({"user_id": uid, "test_id": a["test_id"]}).sort("at", 1)]  # fmt: skip
        out.append({"test": t.get("name"), "college": o.get("name"), "status": a.get("status"), "startedAt": _iso(a.get("started_at")),
                    "deadline": _iso(a.get("deadline")), "finishedAt": _iso(a.get("finished_at")), "submittedBy": a.get("submitted_by"),
                    "answered": len([v for v in (a.get("answers") or {}).values() if v is not None]) + len(a.get("code") or {}),
                    "result": a.get("result"), "honesty": a.get("honesty") or {}, "extraMinutes": a.get("extra_minutes") or 0,
                    "events": events})  # fmt: skip
    return out


async def erase(db, uid: str) -> dict[str, int]:
    """With the account: my attempts and events go; tests I made as college staff stay with the college, without me."""
    n_a = (await db[TEST_HALL_ATTEMPTS].delete_many({"user_id": uid})).deleted_count
    n_e = (await db[TEST_HALL_EVENTS].delete_many({"user_id": uid})).deleted_count
    for f in ("created_by", "updated_by", "published_by"):
        await db[TEST_HALL_TESTS].update_many({f: uid}, {"$set": {f: None}})
    return {"college_test_attempts": n_a, "college_test_events": n_e}
