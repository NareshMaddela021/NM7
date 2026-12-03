# ruff: noqa: E501  (dense response lines)
"""Code playground STEP D (part 2): company coding tests from Hire now, on the timed-round engine (coding.py).

A Verified company picks a problem (T14's active, validated ones), the languages and a time limit, and sends the test
to people it has shortlisted (its applications at Shortlisted / Interview / Offer: the people who already agreed to be
seen by it, through the instant shortlist's invites or by applying). Each person gets the existing invite email (when
they want Hire emails) and sees the test in "My coding tests" (/playground/tests). The clock starts only when they
press Start; the score comes only from the hidden tests on Nm7's server.

What the company sees: each person's state and score (X of Y hidden tests). The final code and the editor replay only
when the person turned on "Share my code and replay with <company>" for that test (their own choice, off until they
turn it on, can be turned off any time: the code then disappears from the company's view at once). The replay also
needs the person's "Coding replay" consent. Integrity flags are never shown to companies (Nm7 reviews them; nothing is
rejected on a flag). Every view of code is in the audit log.

Company (header X-Recruiter-Account; any team role reads, posting roles create and send):
  GET  /api/company/{cid}/playground/tests/problems
  GET  /api/company/{cid}/playground/tests              the company's tests
  POST /api/company/{cid}/playground/tests              {title, problem, languages, minutes, job}
  GET  /api/company/{cid}/playground/tests/{tid}/people  the shortlisted people it can be sent to
  POST /api/company/{cid}/playground/tests/{tid}/send    {people}
  GET  /api/company/{cid}/playground/tests/{tid}/results
  GET  /api/company/{cid}/playground/tests/{tid}/results/{uid}   score, and code + replay only with the consent
Candidate (signed in):
  GET  /api/me/playground/tests                          my company tests and college sets / drive rounds
  POST /api/me/playground/tests/{tid}/start              opens the round (or the running one)
  PUT  /api/me/playground/tests/{tid}/share {on}         share my code and replay of this test with the company
"""

from datetime import timedelta
from typing import Any

from bson import ObjectId
from fastapi import APIRouter, Header
from pydantic import Field

from app.audit import audit
from app.auth.deps import CustomerAuth
from app.companies.model import POST
from app.companies.signup import company_for
from app.core import rate_limit
from app.core.db import APPLICATIONS, COMPANIES, DB, JOBS, PLAYGROUND_TEST_SETS, PLAYGROUND_TESTS, USERS
from app.core.email import Email, MailerDep, send_safely
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.playground import coding as K
from app.trust import retention as R

company = APIRouter(prefix="/api/company/{cid}/playground/tests", tags=["playground"])
me = APIRouter(prefix="/api/me/playground/tests", tags=["playground"])

SEEN = ("shortlisted", "interview", "offer")  # the company's own applicants it moved forward
MAX_SENT = 500
SEND_RULES = [(200, timedelta(days=1))]
SHARE_VERSION = 1
SHARE_TEXT = ("Share my final code and the replay of my typing in this test with {company}. They always see my score. "
              "I can turn this off any time; they then no longer see my code or replay.")  # fmt: skip


async def _erase(db, uid: str) -> int:
    """The person leaves every company's "sent to" list (their rounds go with playground_tests)."""
    r = await db[PLAYGROUND_TEST_SETS].update_many({"sent.user_id": uid}, {"$pull": {"sent": {"user_id": uid}}})
    return r.modified_count


async def _clean(db, cutoff, cap: int) -> int:
    r = await db[PLAYGROUND_TEST_SETS].delete_many({"created_at": {"$lt": cutoff}})
    return r.deleted_count


R.register(R.DataType("playground_test_sets", "Coding tests and practice sets made by companies and colleges (who they were sent to)",
                      365, 90, 730, clean=_clean, erase=_erase, note="Deleted by the daily job; a person is taken off the list with their account"))  # fmt: skip


class TestIn(CamelModel):
    title: str = Field(min_length=1, max_length=80)
    problem: str = Field(min_length=1, max_length=60)
    languages: list[str] = Field(default_factory=list, max_length=10)
    minutes: int = Field(45, ge=K.MIN_MINUTES, le=K.MAX_MINUTES)
    job: str = Field("", max_length=40)


class SendIn(CamelModel):
    people: list[str] = Field(min_length=1, max_length=100)


class ShareIn(CamelModel):
    on: bool


def name_of(c: dict[str, Any]) -> str:
    return (c.get("details") or {}).get("legal_name") or "The company"


def test_out(s: dict[str, Any]) -> dict[str, Any]:
    return {"id": s["_id"], "title": s["title"], "problem": s["problem_title"], "languages": list(s["languages"]), "minutes": s["minutes"],
            "job": s.get("job_id") or "", "sent": len(s.get("sent") or []), "createdAt": ms(s["created_at"])}  # fmt: skip


async def _verified_company(db, cid: str, acc_header: str | None, perm=None):
    from app.hire.shortlist import _verified

    acc, c, _ = await (company_for(db, cid, acc_header, perm) if perm else company_for(db, cid, acc_header))
    _verified(c)
    return acc, c


async def _test(db, cid: str, tid: str) -> dict[str, Any]:
    s = await db[PLAYGROUND_TEST_SETS].find_one({"_id": tid, "owner": "company", "company_id": cid})
    if not s:
        raise ApiError(404, "not_found", "That coding test isn’t here.")
    return s


async def shortlisted(db, cid: str) -> dict[str, dict[str, Any]]:
    """The people this company has moved forward (one row each, newest first): who a test may be sent to."""
    out: dict[str, dict[str, Any]] = {}
    async for a in (
        db[APPLICATIONS]
        .find({"company_id": cid, "status": {"$in": list(SEEN)}, "company_removed_at": None})
        .sort("updated_at", -1)
        .limit(1000)
    ):
        out.setdefault(a["user_id"], a)
    return out


@company.get("/problems")
async def problems(cid: str, db: DB, x_recruiter_account: str | None = Header(None)) -> dict[str, Any]:
    from app.playground import challenges as CH

    await _verified_company(db, cid, x_recruiter_account)
    return {
        "problems": await K.problems(db),
        "challenges": await CH.approved_for(db, cid),
        "minutes": [K.MIN_MINUTES, K.MAX_MINUTES],
    }


@company.get("")
async def tests(cid: str, db: DB, x_recruiter_account: str | None = Header(None)) -> list[dict[str, Any]]:
    await _verified_company(db, cid, x_recruiter_account)
    return [
        test_out(s)
        async for s in db[PLAYGROUND_TEST_SETS]
        .find({"owner": "company", "company_id": cid})
        .sort("created_at", -1)
        .limit(100)
    ]


@company.post("", status_code=201)
async def create(cid: str, body: TestIn, db: DB, x_recruiter_account: str | None = Header(None)) -> dict[str, Any]:
    from app.playground import challenges as CH

    acc, c = await _verified_company(db, cid, x_recruiter_account, POST)
    own = CH.is_challenge(body.problem)  # the company's own challenge: only its own, only once Nm7 approved it
    p = await CH.problem_for_test(db, cid, body.problem) if own else await K.problem(db, body.problem)
    snap = K.snapshot(p, body.languages or None)  # 400 when none of the languages is offered
    if body.job and not await db[JOBS].find_one({"_id": body.job, "company_id": cid}, {"_id": 1}):
        raise ApiError(404, "no_job", "That job isn’t one of yours.")
    s = {"_id": str(ObjectId()), "owner": "company", "company_id": cid, "kind": "company", "title": body.title.strip(), "problem_id": p["_id"],
         "problem_title": p["title"], "languages": list(snap["languages"]), "minutes": K.minutes_ok(body.minutes), "job_id": body.job or None,
         "sent": [], "created_by": acc["email_lc"], "created_at": now()}  # fmt: skip
    if own:  # the copy the test keeps (server side only: test_out never shows it; a later edit never changes it)
        s["challenge"] = p
    await db[PLAYGROUND_TEST_SETS].insert_one(s)
    await audit(
        db,
        None,
        "playground.company_test_created",
        target=cid,
        data={"by": acc["email_lc"], "test": s["_id"], "problem": p["_id"]},
    )
    return test_out(s)


@company.get("/{tid}/people")
async def people(cid: str, tid: str, db: DB, x_recruiter_account: str | None = Header(None)) -> list[dict[str, Any]]:
    await _verified_company(db, cid, x_recruiter_account)
    s = await _test(db, cid, tid)
    sent = {x["user_id"] for x in s.get("sent") or []}
    out = []
    for uid, a in (await shortlisted(db, cid)).items():
        u = await db[USERS].find_one({"_id": uid}, {"name": 1}) or {}
        out.append(
            {
                "key": uid,
                "name": u.get("name") or "Candidate",
                "role": a.get("role", ""),
                "status": a.get("status"),
                "sent": uid in sent,
            }
        )
    return out


def invite_email(u: dict[str, Any], company_name: str, title: str, minutes: int) -> Email:
    from app.core.config import get_settings

    link = f"{get_settings().site_url.rstrip('/')}/playground/tests"
    first = (u.get("name") or "").split(" ")[0] or "there"
    text = "\n".join([f"Hi {first},", "", f"{company_name} sent you a coding test: {title} ({minutes} minutes).",
                      "The timer starts only when you press Start.", f"Open it here: {link}", "", "Nm7 · nm7.si"])  # fmt: skip
    from html import escape

    html = (f"<p>Hi {escape(first)},</p><p><strong>{escape(company_name)}</strong> sent you a coding test: <strong>{escape(title)}</strong> "
            f"({minutes} minutes). The timer starts only when you press Start.</p><p><a href=\"{escape(link)}\">Open my coding tests</a></p>")  # fmt: skip
    return Email(
        to=u["email"], to_name=u.get("name", ""), subject=f"{company_name} sent you a coding test", text=text, html=html
    )


@company.post("/{tid}/send")
async def send(
    cid: str, tid: str, body: SendIn, db: DB, mailer: MailerDep, x_recruiter_account: str | None = Header(None)
) -> dict[str, Any]:
    from app.hire.available import wants_email

    acc, c = await _verified_company(db, cid, x_recruiter_account, POST)
    s = await _test(db, cid, tid)
    await rate_limit.check(
        db, f"pg-ctest:{cid}", SEND_RULES, "You sent many coding tests today. Please try again tomorrow."
    )
    ok = await shortlisted(db, cid)
    already = {x["user_id"] for x in s.get("sent") or []}
    t = now()
    sent, skipped = [], []
    for uid in dict.fromkeys(body.people):
        if uid not in ok:
            skipped.append({"key": uid, "why": "not_shortlisted"})  # only people the company moved forward
        elif uid in already:
            skipped.append({"key": uid, "why": "sent"})
        elif len(already) + len(sent) >= MAX_SENT:
            skipped.append({"key": uid, "why": "limit"})
        else:
            sent.append(uid)
    if sent:
        await db[PLAYGROUND_TEST_SETS].update_one(
            {"_id": tid}, {"$push": {"sent": {"$each": [{"user_id": u, "at": t} for u in sent]}}}
        )
        await rate_limit.record(db, *[f"pg-ctest:{cid}"] * len(sent))
        for uid in sent:
            u = await db[USERS].find_one({"_id": uid})
            if u and wants_email(u):
                await send_safely(mailer, invite_email(u, name_of(c), s["title"], s["minutes"]))
    await audit(
        db, None, "playground.company_test_sent", target=cid, data={"by": acc["email_lc"], "test": tid, "n": len(sent)}
    )
    return {"sent": len(sent), "skipped": skipped}


async def _round(db, tid: str, uid: str) -> dict[str, Any] | None:
    return await db[PLAYGROUND_TESTS].find_one({"user_id": uid, "kind": "company", "ref": tid})


@company.get("/{tid}/results")
async def results(cid: str, tid: str, db: DB, x_recruiter_account: str | None = Header(None)) -> list[dict[str, Any]]:
    await _verified_company(db, cid, x_recruiter_account)
    s = await _test(db, cid, tid)
    out = []
    for x in s.get("sent") or []:
        u = await db[USERS].find_one({"_id": x["user_id"]}, {"name": 1}) or {}
        d = await _round(db, tid, x["user_id"])
        if d:
            d = await K.expire(db, d)
        row = {"key": x["user_id"], "name": u.get("name") or "Candidate", "sentAt": ms(x["at"])}
        row.update(K.result_row(d) if d else {"status": "not_started"})
        row["shared"] = bool(d and (d.get("share") or {}).get("on"))
        out.append(row)
    return out


@company.get("/{tid}/results/{uid}")
async def result(
    cid: str, tid: str, uid: str, db: DB, x_recruiter_account: str | None = Header(None)
) -> dict[str, Any]:
    acc, c = await _verified_company(db, cid, x_recruiter_account)
    s = await _test(db, cid, tid)
    if uid not in {x["user_id"] for x in s.get("sent") or []}:
        raise ApiError(404, "not_found", "That person wasn’t sent this test.")
    d = await _round(db, tid, uid)
    if not d:
        return {"status": "not_started", "shared": False}
    d = await K.expire(db, d)
    o = {
        **K.result_row(d),
        "title": s["title"],
        "problem": s["problem_title"],
        "shared": bool((d.get("share") or {}).get("on")),
    }
    sub = d.get("submission") or {}
    if o["shared"] and sub.get("status") == "done":  # only with the person's choice, for this company and this test
        o["source"] = sub.get("source", "")
        o["replay"] = await K.replay_of(db, d)
    await audit(db, None, "playground.company_test_viewed", target=uid,
                data={"by": (acc or {}).get("email_lc"), "company": cid, "test": tid, "code": "source" in o})  # fmt: skip
    return o


# --- the candidate's side ---------------------------------------------------------------------------------------


async def _mine(db, uid: str, tid: str) -> tuple[dict[str, Any], dict[str, Any]]:
    s = await db[PLAYGROUND_TEST_SETS].find_one({"_id": tid, "owner": "company", "sent.user_id": uid})
    if not s:
        raise ApiError(404, "not_found", "That coding test isn’t here.")
    c = await db[COMPANIES].find_one({"_id": s["company_id"]}, {"details.legal_name": 1}) or {}
    return s, c


async def my_company_tests(db, uid: str) -> list[dict[str, Any]]:
    out = []
    async for s in (
        db[PLAYGROUND_TEST_SETS].find({"owner": "company", "sent.user_id": uid}).sort("created_at", -1).limit(100)
    ):
        c = await db[COMPANIES].find_one({"_id": s["company_id"]}, {"details.legal_name": 1}) or {}
        d = await _round(db, s["_id"], uid)
        out.append({"id": s["_id"], "kind": "company", "title": s["title"], "by": name_of(c), "minutes": s["minutes"], "problem": s["problem_title"],
                    "roundId": str(d["_id"]) if d else None, "state": K.result_row(d)["status"] if d else "not_started",
                    "share": {"on": bool(d and (d.get("share") or {}).get("on")), "text": SHARE_TEXT.format(company=name_of(c))}})  # fmt: skip
    return out


@me.get("")
async def mine(db: DB, auth: CustomerAuth) -> dict[str, Any]:
    from app.playground import college_tests

    return {
        "company": await my_company_tests(db, auth.user.id),
        "college": await college_tests.my_sets(db, auth.user.id),
    }


@me.post("/{tid}/start")
async def start(tid: str, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    uid = auth.user.id
    s, c = await _mine(db, uid, tid)
    st, _ = await K.sandbox(db, uid)
    p = s.get("challenge") or await K.problem(db, s["problem_id"])
    d = await K.open_round(db, uid, "company", K.snapshot(p, s["languages"]), s["minutes"], ref=tid,
                           extra={"label": name_of(c), "company_id": s["company_id"], "share": {"on": False}})  # fmt: skip
    return await K.view(db, d, st)


@me.put("/{tid}/share")
async def share(tid: str, body: ShareIn, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    """The person's own choice for this test and this company (DPDP: its own purpose, shown with its words)."""
    uid = auth.user.id
    s, c = await _mine(db, uid, tid)
    d = await _round(db, tid, uid)
    if not d:
        raise ApiError(409, "not_started", "Start the test first.")
    sh = {"on": body.on, "at": now(), "version": SHARE_VERSION, "text": SHARE_TEXT.format(company=name_of(c))}
    await db[PLAYGROUND_TESTS].update_one({"_id": d["_id"]}, {"$set": {"share": sh}})
    await audit(
        db, uid, "playground.company_share_" + ("on" if body.on else "off"), target=s["company_id"], data={"test": tid}
    )
    return {"on": body.on, "text": sh["text"]}
