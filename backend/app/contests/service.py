# ruff: noqa: E501  (plain texts and dense response shapes)
"""Contests with the database: register, Run / Submit through the code sandbox, honesty counts, the board, results,
reminders, the weekly contest and Admin. The rules live in rules.py, scoring.py, copycheck.py and sources.py.

Hidden until start: problems live only in contest_problems. Every student response goes through rules.problem_view
(nothing before start; never the hidden tests; reference solutions and explanations only once ended) or rules.outline
(letter, level, points). Admin responses (admin_problem) are the only ones with tests and solutions.

The timer is the server's: a counted submit is checked (rules.require_live) with the time the request reached the
server, before judging, so a late request never counts even when the judging finishes later. Practise-after submits
(mode "practice") are allowed only once the contest has ended: they are judged and kept (practice: true) but never
ranked and never give points.

Activity points (app/seek/points.py, source "contest", item = the contest id, once per person per contest, within the
300-a-day cap): given when the results are final, for everyone ranked who is not under a copy-check flag; a flagged
person's points wait for Admin: Keep gives them, Disqualify gives none and takes the entry out of the final ranks
(others' ranks move up for display; points already given stay as they were).

Reminders to registered people: an email about an hour before (REMIND_EMAIL) and a site notice 10 minutes before
(REMIND_SITE: shown on the Practice and Contests pages while the contest is near or live). WhatsApp is never used.
The automation pass runs every 10 minutes, so each reminder goes within that window.

Choices: drafts of code stay in the browser (localStorage); the server keeps only submitted code. Practise-after
solves give no points and do not touch the activity streak (the streak counts days with a points award).
"""

import asyncio
import inspect
import logging
from datetime import datetime, timedelta
from html import escape
from typing import Any

from pymongo.errors import DuplicateKeyError

from app.audit import audit
from app.contests import board as B
from app.contests import copycheck as CC
from app.contests import kinds as K
from app.contests import rules as RU
from app.contests import scoring as S
from app.contests import sources as SR
from app.contests.schedule import ist_day, ist_text, utc
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import (
    CONTEST_ENTRIES,
    CONTEST_FLAGS,
    CONTEST_PROBLEMS,
    CONTEST_REGISTRATIONS,
    CONTEST_SUBMISSIONS,
    CONTESTS,
    USERS,
)
from app.core.email import Email, Mailer, send_safely
from app.core.errors import ApiError
from app.core.time import now
from app.me.service import ms
from app.trust import retention as R

log = logging.getLogger("nm7.contests")

REMIND_EMAIL = timedelta(hours=1)
REMIND_SITE = timedelta(minutes=10)
RUN_RULES = [(10, timedelta(minutes=1)), (300, timedelta(days=1))]
SUBMIT_RULES = [(6, timedelta(minutes=1)), (200, timedelta(days=1))]
PAST_SHOWN = 20
KEEP_CODE = 20_000
_slots = asyncio.Semaphore(4)  # sandbox calls at once from this server

RULES = [
    "The contest runs for 90 minutes, Sunday 8:00 to 9:30 pm IST. The timer is the server's: at the end everything locks.",
    "Register free before the start. Problems open only at the start.",
    "Each solved problem gives its points: Easy 3, Medium 4 or 5, Hard 7. All hidden tests must pass; there is no partial credit.",
    "Ties are broken by total time: the time from the start to each accepted submit, plus 5 minutes for every wrong submit on a problem you solved. Wrong submits on a problem you did not solve cost nothing, and a program that does not compile costs nothing.",
    "Run checks your code on the sample tests. Submit checks it on the hidden tests too.",
    "Write your own code. Pasting into the contest editor is turned off. Leaving the tab or full screen is counted.",
    "After the contest, solutions are compared. Code that looks copied is checked by our team before results are final for those people; nobody is removed without a person deciding.",
    "Taking part gives 20 activity points; the top 3 get 50, 30 or 20 more, and the top 10% get 10 more (within the 300 points a day limit). There are no prizes.",
    "On the leaderboard others see your rank, name, college, score, problems solved and time. Choose Show as Anonymous to hide your name and college.",
    "After the contest you can practise the problems and read the solutions. Practice after the end does not change ranks or points.",
]

R.register(R.DataType("contest_registrations", "Contest registrations (which contests you registered for, Show as Anonymous, reminders sent, tab-switch and full-screen counts)",
                      1095, 90, 1825, CONTEST_REGISTRATIONS, field="at",
                      note="Deleted 3 years after the contest, or with the account"))  # fmt: skip
R.register(R.DataType("contest_submissions", "Contest submissions (your code or chosen answer, language, result and time for each Submit)",
                      1095, 90, 1825, CONTEST_SUBMISSIONS, field="at",
                      note="Deleted 3 years after the contest, or with the account"))  # fmt: skip
R.register(R.DataType("contest_entries", "Contest results (your rank, score, problems solved and time in each contest)",
                      1095, 90, 1825, CONTEST_ENTRIES, field="created_at",
                      note="Deleted 3 years after the contest, or with the account"))  # fmt: skip
R.register(R.DataType("contest_flags", "Contest copy-check flags (which problem, how alike, tab switches, the review)",
                      365, 90, 1095, CONTEST_FLAGS, field="created_at", user_field="users",
                      note="Deleted 1 year after the contest, or with the account"))  # fmt: skip


# ---------- reading ----------


async def contest_or_404(db, cid: str, admin: bool = False) -> dict[str, Any]:
    c = await db[CONTESTS].find_one({"_id": str(cid)[:80]})
    if not c or (not admin and (c.get("status") == "draft" or not RU.is_public(c))):
        raise ApiError(404, "not_found", "This contest isn't here.")
    return c


def generic_only(c: dict[str, Any]) -> None:
    """The generic problem, Run and Submit routes serve only kinds without pages of their own (rules.own_page): an
    Aptitude Sprint or SQL Challenge answered here would skip its own rules (registration lock, finishing, hidden
    verdicts) and scoring, so it is not found here."""
    if RU.own_page(c):
        raise ApiError(404, "not_found", "This contest isn't here.")


async def problems_of(db, cid: str) -> list[dict[str, Any]]:
    return [p async for p in db[CONTEST_PROBLEMS].find({"contest_id": cid}).sort([("order", 1), ("_id", 1)])]


async def registration(db, cid: str, uid: str) -> dict[str, Any] | None:
    return await db[CONTEST_REGISTRATIONS].find_one({"_id": f"{cid}:{uid}"})


def card(
    c: dict[str, Any], at: datetime, reg: dict[str, Any] | None = None, registered_count: int | None = None
) -> dict[str, Any]:
    ph = RU.phase(c, at)
    kind = K.KINDS.get(c.get("kind") or "")
    return {
        "id": c["_id"], "kind": c.get("kind"), "kindLabel": kind.label if kind else "Contest", "title": c.get("title"),
        "startAt": ms(utc(c["start_at"])), "endAt": ms(utc(c["end_at"])), "when": ist_text(c["start_at"]),
        "minutes": int((utc(c["end_at"]) - utc(c["start_at"])).total_seconds() // 60), "phase": ph,
        "secondsToStart": RU.seconds_to_start(c, at), "secondsLeft": RU.seconds_left(c, at) if ph == "live" else 0,
        "registered": bool(reg), "anonymous": bool((reg or {}).get("anonymous")), "canRegister": RU.can_register(c, at),
        "registeredCount": registered_count,
    }  # fmt: skip


async def _count_regs(db, cid: str) -> int:
    return await db[CONTEST_REGISTRATIONS].count_documents({"contest_id": cid})


def this_week(probs: list[dict[str, Any]], c: dict[str, Any], t: datetime) -> list[dict[str, Any]]:
    """The contest's list: letter, level and points before the start; with the titles once it has started."""
    if not RU.started(c, t):
        return RU.outline(probs)
    return [
        {
            k: v
            for k, v in (RU.problem_view(p, c, t, i) or {}).items()
            if k in ("id", "letter", "level", "points", "title")
        }
        for i, p in enumerate(probs)
    ]


async def overview(db, uid: str, at: datetime | None = None) -> dict[str, Any]:
    """The Contests page: the next (or live) contest with a countdown, this week's list, past contests, rules, and the
    site notice when a registered contest is about to start."""
    t = at or now()
    upcoming = [
        c
        async for c in db[CONTESTS]
        .find({"status": "published", "end_at": {"$gt": t}, **RU.public_query()})
        .sort("start_at", 1)
        .limit(5)
    ]
    nxt = upcoming[0] if upcoming else None
    out: dict[str, Any] = {
        "rules": RULES,
        "next": None,
        "thisWeek": [],
        "past": [],
        "alert": None,
        "schedule": "Every Sunday, 8:00 to 9:30 pm IST",
    }
    if nxt:
        reg = await registration(db, nxt["_id"], uid)
        out["next"] = card(nxt, t, reg, await _count_regs(db, nxt["_id"]))
        probs = await problems_of(db, nxt["_id"])
        out["thisWeek"] = this_week(probs, nxt, t)
        if reg and (reg.get("site_at") or RU.phase(nxt, t) == "live"):
            ph = RU.phase(nxt, t)
            out["alert"] = {"contest": nxt["_id"], "kind": nxt.get("kind"), "phase": ph, "text": ("Your contest has started. Good luck!" if ph == "live"
                            else f"Your contest starts at {ist_text(nxt['start_at'])}. Get ready.")}  # fmt: skip
    past = [
        c
        async for c in db[CONTESTS]
        .find({"status": {"$in": ["published", "final"]}, "end_at": {"$lte": t}, **RU.public_query()})
        .sort("start_at", -1)
        .limit(PAST_SHOWN)
    ]
    mine = {
        e["contest_id"]: e
        async for e in db[CONTEST_ENTRIES].find({"user_id": uid, "contest_id": {"$in": [c["_id"] for c in past]}})
    }
    for c in past:
        e = mine.get(c["_id"])
        out["past"].append(
            {
                **card(c, t),
                "myRank": None if not e or e.get("disqualified") else e.get("rank"),
                "myScore": (e or {}).get("score"),
            }
        )
    return out


async def detail(db, cid: str, uid: str, at: datetime | None = None) -> dict[str, Any]:
    t = at or now()
    c = await contest_or_404(db, cid)
    reg = await registration(db, cid, uid)
    probs = await problems_of(db, cid)
    ph = RU.phase(c, t)
    mine: dict[str, dict[str, Any]] = {}
    async for s in db[CONTEST_SUBMISSIONS].find(
        {"contest_id": cid, "user_id": uid}, {"pid": 1, "verdict": 1, "practice": 1}
    ):
        m = mine.setdefault(s["pid"], {"tries": 0, "solved": False, "practiceSolved": False})
        if s.get("practice"):
            m["practiceSolved"] = m["practiceSolved"] or s.get("verdict") == "accepted"
        else:
            m["tries"] += 1
            m["solved"] = m["solved"] or s.get("verdict") == "accepted"
    if RU.hides_verdicts(c, t):
        mine = {}  # nothing says whether an answer is right until the end
    if RU.started(c, t):
        plist = []
        for i, p in enumerate(probs):
            v = RU.problem_view(p, c, t, i) or {}
            plist.append(
                {k: v.get(k) for k in ("id", "letter", "level", "points", "title")} | {"mine": mine.get(p["_id"])}
            )
    else:
        plist = RU.outline(probs)
    entry = await db[CONTEST_ENTRIES].find_one({"_id": f"{cid}:{uid}"})
    result = None
    if entry and c.get("status") == "final":
        result = {"rank": None if entry.get("disqualified") else entry.get("rank"), "total": c.get("ranked") or 0, "score": entry.get("score"),
                  "solved": entry.get("solved"), "time": entry.get("time"), "points": entry.get("points") or 0,
                  "underReview": entry.get("review") == "pending", "disqualified": bool(entry.get("disqualified"))}  # fmt: skip
    return {"contest": card(c, t, reg, await _count_regs(db, cid)), "problems": plist, "rules": RULES, "result": result,
            "honesty": dict((reg or {}).get("honesty") or {}), "pasteBlocked": True, "practice": ph in ("ended", "final")}  # fmt: skip


async def problem(db, cid: str, pid: str, uid: str, at: datetime | None = None) -> dict[str, Any]:
    t = at or now()
    c = await contest_or_404(db, cid)
    generic_only(c)
    if not RU.started(c, t):
        raise ApiError(409, "not_started", RU.TEXT["not_started"])
    probs = await problems_of(db, cid)
    idx = next((i for i, p in enumerate(probs) if p["_id"] == pid), None)
    if idx is None:
        raise ApiError(404, "not_found", "This problem isn't here.")
    view = RU.problem_view(probs[idx], c, t, idx)
    subs = [
        s
        async for s in db[CONTEST_SUBMISSIONS]
        .find({"contest_id": cid, "user_id": uid, "pid": pid})
        .sort("at", -1)
        .limit(30)
    ]
    reg = await registration(db, cid, uid)
    return {
        "contest": card(c, t, reg), "problem": view, "pasteBlocked": True,
        "submissions": [{"language": s.get("language"), "verdict": s.get("verdict"), "passed": s.get("passed"), "total": s.get("total"),
                         "at": ms(utc(s["at"])), "practice": bool(s.get("practice"))} for s in subs],
        "others": [{"id": p["_id"], "letter": RU.letter(i)} for i, p in enumerate(probs)],
    }  # fmt: skip


# ---------- registering ----------


async def entry_check(db, c: dict[str, Any], uid: str) -> None:
    """The kind's own entry rule (kind.extra["entry_check"]), when it has one: 403 not_eligible with its message."""
    kind = K.KINDS.get(c.get("kind") or "")
    hook = kind.extra.get("entry_check") if kind else None
    if not hook:
        return
    user = await db[USERS].find_one({"_id": uid}) or {"_id": uid}
    out = hook(db, user, c)
    if inspect.isawaitable(out):
        out = await out
    msg = K.refusal_of(out)
    if msg:
        raise ApiError(403, "not_eligible", msg)


async def register(db, cid: str, uid: str, anonymous: bool = False, at: datetime | None = None) -> dict[str, Any]:
    t = at or now()
    c = await contest_or_404(db, cid)
    await entry_check(db, c, uid)
    if not RU.can_register(c, t):
        raise ApiError(409, "registration_closed", RU.TEXT["registration_closed"])
    try:
        await db[CONTEST_REGISTRATIONS].insert_one({"_id": f"{cid}:{uid}", "contest_id": cid, "user_id": uid, "anonymous": bool(anonymous),
                                                    "at": t, "honesty": {"tab": 0, "fullscreen": 0}})  # fmt: skip
    except DuplicateKeyError:
        await db[CONTEST_REGISTRATIONS].update_one({"_id": f"{cid}:{uid}"}, {"$set": {"anonymous": bool(anonymous)}})
    return card(c, t, await registration(db, cid, uid), await _count_regs(db, cid))


async def unregister(db, cid: str, uid: str, at: datetime | None = None) -> dict[str, Any]:
    t = at or now()
    c = await contest_or_404(db, cid)
    if not RU.can_register(c, t):
        raise ApiError(409, "registration_closed", "The contest has started, so registration can't change now.")
    await db[CONTEST_REGISTRATIONS].delete_one({"_id": f"{cid}:{uid}"})
    return card(c, t, None, await _count_regs(db, cid))


async def set_anonymous(db, cid: str, uid: str, anonymous: bool) -> dict[str, Any]:
    c = await contest_or_404(db, cid)
    r = await db[CONTEST_REGISTRATIONS].update_one({"_id": f"{cid}:{uid}"}, {"$set": {"anonymous": bool(anonymous)}})
    if not r.matched_count:
        raise ApiError(409, "not_registered", RU.TEXT["not_registered"])
    B.forget(cid)
    if c.get("status") == "final":
        await db[CONTEST_ENTRIES].update_one({"_id": f"{cid}:{uid}"}, {"$set": {"anonymous": bool(anonymous)}})
    return {"anonymous": bool(anonymous)}


async def honesty(db, cid: str, uid: str, kind: str, at: datetime | None = None) -> dict[str, Any]:
    """A warning only (as in mock tests): counted while the contest is live; nothing is refused because of it."""
    t = at or now()
    c = await contest_or_404(db, cid)
    if RU.phase(c, t) == "live":
        await db[CONTEST_REGISTRATIONS].update_one(
            {"_id": f"{cid}:{uid}", f"honesty.{kind}": {"$lt": 1000}}, {"$inc": {f"honesty.{kind}": 1}}
        )
    reg = await registration(db, cid, uid)
    return {"honesty": dict((reg or {}).get("honesty") or {})}


# ---------- Run and Submit ----------


async def judge_ctx(db, uid: str) -> SR.Judge:
    """The code sandbox chosen for coding tasks (Admin -> Vetting Trust -> Coding tasks), with its limits. The test
    sandbox only where app/trust/code/service.provider_for allows it (never for real students on the live site)."""
    from app.site import get_site
    from app.trust.code import service as TC

    site = await get_site(db)
    prov = await TC.provider_for(db, uid, site)
    if not prov:
        raise ApiError(
            503, "sandbox_not_ready", "The code checker isn't available right now. Please try again in a few minutes."
        )
    return SR.Judge(prov, TC.limits_of(TC.settings_of(site)))


async def _problem_for_answer(db, c: dict[str, Any], pid: str) -> dict[str, Any]:
    p = await db[CONTEST_PROBLEMS].find_one({"_id": pid, "contest_id": c["_id"]})
    if not p:
        raise ApiError(404, "not_found", "This problem isn't here.")
    return p


async def _judge(src, p, answer, ctx, samples_only=False):
    from app.trust.code.providers import ProviderDown

    try:
        async with _slots:
            return await src.judge(p, answer, ctx, samples_only)
    except ProviderDown:
        raise ApiError(
            503,
            "sandbox_down",
            "The code checker didn't answer. Nothing was counted; please press it again in a moment.",
            headers={"Retry-After": "10"},
        ) from None


async def run(db, cid: str, pid: str, uid: str, language: str, code: str, at: datetime | None = None) -> dict[str, Any]:
    """Run: the visible samples only. While live only for registered people; after the end for anyone (practice)."""
    t = at or now()
    c = await contest_or_404(db, cid)
    generic_only(c)
    await entry_check(db, c, uid)
    ph = RU.phase(c, t)
    if ph == "upcoming":
        raise ApiError(409, "not_started", RU.TEXT["not_started"])
    if ph == "live" and not await registration(db, cid, uid):
        raise ApiError(403, "not_registered", RU.TEXT["not_registered"])
    p = await _problem_for_answer(db, c, pid)
    key = f"contest-run:{uid}"
    await rate_limit.check(db, key, RUN_RULES, "You ran code many times in a short while. Please wait a little.")
    await rate_limit.record(db, key)
    src = SR.get(p.get("source") or "coding")
    v = await _judge(src, p, {"language": language, "code": code}, await judge_ctx(db, uid), samples_only=True)
    return {"kind": "run", **v.out()}


async def submit(
    db, cid: str, pid: str, uid: str, language: str, code: str, mode: str = "contest", at: datetime | None = None
) -> dict[str, Any]:
    """Submit: samples + hidden tests. mode "contest" counts only while live (the server's clock at arrival); mode
    "practice" only after the end (no rank, no points). The answer says how many tests passed, never which hidden ones."""
    t = at or now()
    c = await contest_or_404(db, cid)
    generic_only(c)
    await entry_check(db, c, uid)
    if mode == "practice":
        if not RU.over(c, t):
            raise ApiError(409, "not_over", "Practice opens when the contest ends.")
    else:
        RU.require_live(c, t)
        if not await registration(db, cid, uid):
            raise ApiError(403, "not_registered", RU.TEXT["not_registered"])
    p = await _problem_for_answer(db, c, pid)
    if mode != "practice" and await db[CONTEST_SUBMISSIONS].find_one(
        {"contest_id": cid, "user_id": uid, "pid": pid, "verdict": "accepted", "practice": {"$ne": True}}, {"_id": 1}
    ):
        raise ApiError(409, "already_solved", "You already solved this problem. Try another one.")
    key = f"contest-submit:{uid}"
    await rate_limit.check(db, key, SUBMIT_RULES, "You submitted many times in a short while. Please wait a little.")
    await rate_limit.record(db, key)
    src = SR.get(p.get("source") or "coding")
    v = await _judge(src, p, {"language": language, "code": code}, await judge_ctx(db, uid))
    doc = {"contest_id": cid, "user_id": uid, "pid": pid, "language": language, "code": str(code)[:KEEP_CODE], "verdict": v.verdict,
           "passed": v.passed, "total": v.total, "at": t, "judged_at": now(), "practice": mode == "practice"}  # fmt: skip
    await db[CONTEST_SUBMISSIONS].insert_one(doc)
    B.forget(cid)
    return {"kind": "submit", "practice": mode == "practice", "counted": mode != "practice", **v.out()}


# ---------- the board ----------


async def board(db, cid: str, uid: str, at: datetime | None = None) -> dict[str, Any]:
    t = at or now()
    c = await contest_or_404(db, cid)
    if not RU.started(c, t):
        return {"rows": [], "me": None, "total": 0, "phase": RU.phase(c, t), "refreshSeconds": 30}
    if RU.hides_verdicts(c, t):  # a live score would say whether each answer is right: the board opens at the end
        return {"rows": [], "me": None, "total": 0, "phase": RU.phase(c, t), "final": False, "hidden": True,
                "refreshSeconds": 30}  # fmt: skip
    out = await B.view(db, c, uid)
    return {**out, "phase": RU.phase(c, t), "final": c.get("status") == "final", "refreshSeconds": 30}


async def share_line(db, cid: str, uid: str) -> dict[str, Any]:
    """'Rank N of M' for the share card: only from a final, not disqualified result."""
    c = await contest_or_404(db, cid)
    e = await db[CONTEST_ENTRIES].find_one({"_id": f"{cid}:{uid}"})
    if c.get("status") != "final" or not e or e.get("disqualified") or not e.get("rank"):
        raise ApiError(404, "not_ranked", "Your result can be shared once the final results are out.")
    label = (K.KINDS.get(c.get("kind") or "") or K.CODING).label
    return {"rank": int(e["rank"]), "total": int(c.get("ranked") or 0), "score": int(e.get("score") or 0), "solved": int(e.get("solved") or 0),
            "title": c.get("title") or label, "text": f"Rank {int(e['rank'])} of {int(c.get('ranked') or 0)} in the {label}"}  # fmt: skip


# ---------- results ----------


async def finalise(db, c: dict[str, Any], at: datetime | None = None) -> dict[str, int]:
    """Results ~15 minutes after the end: copy check (flags for Admin), final rows, activity points. Taken once
    (status published -> finalising -> final), so two passes never do it twice."""
    from app.seek import points

    t = at or now()
    got = await db[CONTESTS].find_one_and_update(
        {"_id": c["_id"], "status": "published"}, {"$set": {"status": "finalising", "finalising_at": t}}
    )
    if not got:
        return {}
    cid = c["_id"]
    subs = [s async for s in db[CONTEST_SUBMISSIONS].find({"contest_id": cid, "practice": {"$ne": True}})]
    tabs = {r["user_id"]: int((r.get("honesty") or {}).get("tab") or 0) + int((r.get("honesty") or {}).get("fullscreen") or 0)
            async for r in db[CONTEST_REGISTRATIONS].find({"contest_id": cid}, {"user_id": 1, "honesty": 1})}  # fmt: skip
    flags = CC.check(subs, tabs)
    flagged: set[str] = set()
    for f in flags:
        try:
            await db[CONTEST_FLAGS].insert_one({"_id": f"{cid}:{f['pid']}:{f['language']}:{f['users'][0]}:{f['users'][1]}", "contest_id": cid,
                                                **f, "state": "open", "created_at": t})  # fmt: skip
        except DuplicateKeyError:
            pass
        flagged.update(f["users"])
    pts = await B.points_of(db, cid)
    rs = S.results(subs, c["start_at"], pts, B.scoring_of(c))
    ppl = await B.people(db, cid, [r.uid for r in rs])
    rs = [r for r in rs if r.uid in ppl]
    ranked = S.rank(rs, ppl)
    total = len(ranked)
    given = 0
    for r in ranked:
        res: S.Result = r["result"]
        want = K.get(c["kind"]).points_for(r["rank"], total, res.score)
        pending = res.uid in flagged
        doc = {"_id": f"{cid}:{res.uid}", "contest_id": cid, "user_id": res.uid, "rank": r["rank"], "score": res.score, "solved": res.solved,
               "time": res.time, "problems": res.problems, "submits": res.submits, "anonymous": ppl[res.uid].anonymous, "want": want,
               "points": 0, "review": "pending" if pending else None, "disqualified": False, "created_at": t}  # fmt: skip
        await db[CONTEST_ENTRIES].replace_one({"_id": doc["_id"]}, doc, upsert=True)
        if want and not pending:
            n = await points.award(db, res.uid, "contest", cid, want, t, meta={"rank": r["rank"], "of": total})
            await db[CONTEST_ENTRIES].update_one({"_id": doc["_id"]}, {"$set": {"points": n}})
            given += 1
    await db[CONTESTS].update_one(
        {"_id": cid}, {"$set": {"status": "final", "finalised_at": t, "ranked": total, "flags": len(flags)}}
    )
    B.forget(cid)
    log.info("contests: %s final (%d ranked, %d flags)", cid, total, len(flags))
    rated = await _rate_final(db, cid, t)
    return {"ranked": total, "flags": len(flags), "points": given, "rated": rated}


async def _rate_waiting(db) -> int:
    """C3: contests whose rating waited (for a review or an earlier contest), oldest first (rating.catch_up)."""
    from app.contests import rating

    try:
        return await rating.catch_up(db)
    except Exception:
        log.exception("contests: rating catch-up failed; the automation pass tries again")
        return 0


async def _rate_final(db, cid: str, t: datetime) -> int:
    """C3: the contest rating and badges, now that the results are final (rating.on_final: public contests of a rated
    kind only, idempotent, waits while copy-check flags are open). A failure never undoes the results: the automation
    pass's rating.catch_up tries again. Returns how many people were rated."""
    from app.contests import rating

    try:
        return int((await rating.on_final(db, cid, t)).get("rated") or 0)
    except Exception:
        log.exception("contests: rating %s failed; the automation pass tries again", cid)
        return 0


async def rerank(db, cid: str) -> int:
    """After a Disqualify: final ranks again without disqualified entries (shared ranks kept). Returns how many ranked."""
    rs, dq = await B.stored_results(db, cid)
    ppl = {r.uid: S.Person(r.uid, "") for r in rs}
    ranked = S.rank(rs, ppl, dq)
    for r in ranked:
        await db[CONTEST_ENTRIES].update_one({"_id": f"{cid}:{r['result'].uid}"}, {"$set": {"rank": r["rank"]}})
    await db[CONTEST_ENTRIES].update_many({"contest_id": cid, "disqualified": True}, {"$set": {"rank": None}})
    await db[CONTESTS].update_one({"_id": cid}, {"$set": {"ranked": len(ranked)}})
    B.forget(cid)
    return len(ranked)


# ---------- reminders and the weekly contest ----------


def reminder_email(u: dict[str, Any], c: dict[str, Any]) -> Email:
    site = get_settings().site_url.rstrip("/")
    first = (u.get("name") or "").split(" ")[0] or "there"
    link = f"{site}{RU.contest_path(c)}"  # the kind's own page (Sprint, SQL, Beginner) or the generic contest page
    kind = K.KINDS.get(c.get("kind") or "")
    path = (kind.extra.get("path") if kind else None) or "/me/practice/contests"  # a college contest has its own pages
    link = f"{site}{path}/{c['_id']}"
    when = ist_text(c["start_at"])
    title = c.get("title") or "the contest"
    text = "\n".join([f"Hi {first},", "", f"{title} starts at {when}, in about an hour.", "", f"Open the contest: {link}", "",
                      "You get this because you registered for this contest on Nm7."])  # fmt: skip
    html = (f'<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.5"><p>Hi {escape(first)},</p>'
            f"<p>{escape(title)} starts at {escape(when)}, in about an hour.</p><p><a href=\"{escape(link)}\">Open the contest</a></p>"
            '<p style="color:#666;font-size:13px">You get this because you registered for this contest on Nm7.</p></div>')  # fmt: skip
    return Email(
        to=u["email"], to_name=u.get("name") or "", subject=f"Starts in an hour: {title}", text=text, html=html
    )


async def reminders(db, mailer: Mailer, at: datetime | None = None) -> dict[str, int]:
    """Email about an hour before, the site notice 10 minutes before (registered people only; never WhatsApp)."""
    t = at or now()
    sent = site = 0
    async for c in db[CONTESTS].find({"status": "published", "start_at": {"$gt": t, "$lte": t + REMIND_EMAIL}}):
        soon = utc(c["start_at"]) - t <= REMIND_SITE
        async for r in db[CONTEST_REGISTRATIONS].find(
            {"contest_id": c["_id"], "$or": [{"email_at": None}, {"site_at": None}]}
        ):
            if soon and not r.get("site_at"):
                await db[CONTEST_REGISTRATIONS].update_one({"_id": r["_id"]}, {"$set": {"site_at": t}})
                site += 1
            if r.get("email_at"):
                continue
            took = await db[CONTEST_REGISTRATIONS].update_one(
                {"_id": r["_id"], "email_at": None}, {"$set": {"email_at": t}}
            )
            if not took.modified_count:
                continue
            u = await db[USERS].find_one({"_id": r["user_id"], "email_verified_at": {"$ne": None}, "email_bounced": {"$ne": True},
                                          "deleted_at": None, "notify.email.contests": {"$ne": False}}, {"email": 1, "name": 1})  # fmt: skip
            if u and u.get("email") and await send_safely(mailer, reminder_email(u, c)):
                sent += 1
    return {"emails": sent, "site": site}


async def ensure_weekly(db, at: datetime | None = None) -> int:
    """Each weekly kind's next contest exists, as an empty draft Admin fills (Admin -> Contests, or the importer with a
    file kept outside the repository) and publishes. Returns how many were made."""
    t = at or now()
    made = 0
    for kind in K.weekly():
        start, end = kind.schedule.next_start(t)
        day = ist_day(start)
        cid = f"{kind.key}-{day}"
        try:
            await db[CONTESTS].insert_one({"_id": cid, "kind": kind.key, "title": kind.title_for(day), "start_at": start, "end_at": end,
                                           "status": "draft", "scoring": kind.scoring, "auto": True, "created_at": t, "created_by": None})  # fmt: skip
        except DuplicateKeyError:
            continue
        made += 1
    return made


async def pass_(db, mailer: Mailer, at: datetime | None = None) -> dict[str, int]:
    """The automation pass (every 10 minutes): the weekly contest, reminders, final results 15 minutes after the end."""
    t = at or now()
    out = {"made": await ensure_weekly(db, t)}
    out.update({f"remind_{k}": v for k, v in (await reminders(db, mailer, t)).items()})
    finals = 0
    async for c in db[CONTESTS].find({"status": "published", "end_at": {"$lte": t - RU.FINAL_AFTER}}):
        if await finalise(db, c, t):
            finals += 1
    out["final"] = finals
    return out


# ---------- Admin ----------


def admin_problem(p: dict[str, Any]) -> dict[str, Any]:
    v = p.get("validated") or {}
    return {
        "id": p["_id"], "order": p.get("order", 0), "source": p.get("source") or "coding", "title": p.get("title") or str(p.get("statement") or "")[:80], "level": p.get("level"),
        "points": p.get("points"), "statement": p.get("statement"), "inputFormat": p.get("input_format") or "", "outputFormat": p.get("output_format") or "",
        "constraints": p.get("constraints") or "", "samples": p.get("samples") or [], "hidden": p.get("hidden") or [],
        "reference": p.get("reference") or {}, "explanation": p.get("explanation") or "",
        "validated": {"ok": bool(v.get("ok")), "by": v.get("by"), "at": ms(v.get("at")), "languages": v.get("languages") or {}, "note": v.get("note") or ""},
        "issues": SR.get(p.get("source") or "coding").check(p),
    }  # fmt: skip


async def admin_card(db, c: dict[str, Any], t: datetime) -> dict[str, Any]:
    live = await db[CONTEST_SUBMISSIONS].distinct("user_id", {"contest_id": c["_id"], "practice": {"$ne": True}})
    return {**card(c, t, None, await _count_regs(db, c["_id"])), "status": c.get("status"), "participants": len(live),
            "problemCount": await db[CONTEST_PROBLEMS].count_documents({"contest_id": c["_id"]}),
            "openFlags": await db[CONTEST_FLAGS].count_documents({"contest_id": c["_id"], "state": "open"})}  # fmt: skip


def publish_issues(c: dict[str, Any], probs: list[dict[str, Any]], at: datetime) -> list[str]:
    """The publish gate: problems present and each one checked and VALIDATED (every reference passed every test), then
    the kind's own kind.extra["publish_check"](problems) -> [issue], when it has one."""
    out = []
    if utc(c["start_at"]) <= at:
        out.append("The start time has passed. Pick a later start.")
    if not probs:
        out.append("Add at least one problem.")
    kind = K.KINDS.get(c.get("kind") or "")
    for i, p in enumerate(probs):
        name = f"Problem {RU.letter(i)}"
        src = p.get("source") or "coding"
        if kind and RU.own_page(c) and src != kind.source:
            out.append(f"{name}: the {kind.label} takes only {kind.source} problems, not {src}.")
            continue
        out += [f"{name}: {x}" for x in SR.get(src).check(p)]
        if not (p.get("validated") or {}).get("ok"):
            out.append(f"{name}: every reference solution must pass its tests. Press Validate.")
    kind = K.KINDS.get(c.get("kind") or "")
    hook = kind.extra.get("publish_check") if kind else None
    if hook:  # the kind's own rules for a whole contest (the Beginner Contest: exactly 4 basics problems, none Hard)
        out += [m for m in (str(x) for x in hook(probs) or []) if m not in out]
    return out


async def validate(db, c: dict[str, Any], actor: str) -> dict[str, Any]:
    """Runs every reference solution of every problem through the chosen sandbox; stores the result per problem."""
    probs = await problems_of(db, c["_id"])
    # the code sandbox only when a problem needs it: aptitude and SQL problems are checked on this server
    needs = any(getattr(SR.get(p.get("source") or "coding"), "sandbox", True) for p in probs)
    ctx = await judge_ctx(db, actor) if needs else None
    out = {}
    for p in probs:
        src = SR.get(p.get("source") or "coding")
        if src.check(p):
            res = {"ok": False, "languages": {}, "note": "Fix the problem's issues first."}
        else:
            from app.trust.code.providers import ProviderDown

            try:
                res = await src.validate(p, ctx)
            except ProviderDown:
                raise ApiError(
                    503, "sandbox_down", "The code sandbox didn't answer. Try Validate again in a moment."
                ) from None
        v = {
            "ok": bool(res["ok"]),
            "by": ctx.provider.key if ctx else "server",
            "at": now(),
            "languages": res.get("languages") or {},
            "note": res.get("note") or "",
        }
        await db[CONTEST_PROBLEMS].update_one({"_id": p["_id"]}, {"$set": {"validated": v}})
        out[p["_id"]] = {"ok": v["ok"], "languages": v["languages"]}
    await audit(
        db,
        actor,
        "contest.validated",
        target=c["_id"],
        data={"ok": all(x["ok"] for x in out.values()) if out else False},
    )
    return out


async def decide_flag(db, fid: str, decision: str, reason: str, actor: str, ip: str | None = None) -> dict[str, Any]:
    """Keep or Disqualify, with a reason, in the admin audit log. Disqualify takes the named person's entry out of the
    final ranks (one of the pair, or both with "both")."""
    from app.seek import points

    f = await db[CONTEST_FLAGS].find_one({"_id": fid})
    if not f:
        raise ApiError(404, "not_found", "This flag isn't here.")
    reason = " ".join(str(reason or "").split())
    if len(reason) < 5:
        raise ApiError(400, "reason", "Write a short reason (at least 5 characters).")
    who = (
        f["users"]
        if decision in ("keep", "both")
        else [decision.split(":", 1)[1]]
        if decision.startswith("disqualify:")
        else []
    )
    if decision.startswith("disqualify:") and who[0] not in f["users"]:
        raise ApiError(400, "who", "Pick one of the two people on this flag.")
    t = now()
    dq = [] if decision == "keep" else (f["users"] if decision == "both" else who)
    await db[CONTEST_FLAGS].update_one({"_id": fid}, {"$set": {"state": "kept" if decision == "keep" else "disqualified", "decision": decision,
                                                                "reason": reason[:500], "by": actor, "decided_at": t, "disqualified": dq}})  # fmt: skip
    cid = f["contest_id"]
    for uid in dq:
        await db[CONTEST_ENTRIES].update_one(
            {"_id": f"{cid}:{uid}"}, {"$set": {"disqualified": True, "review": "disqualified", "rank": None}}
        )
    if dq:
        await rerank(db, cid)
    # people on this flag who are not disqualified and have no other open flag: their held points now
    for uid in f["users"]:
        if uid in dq:
            continue
        e = await db[CONTEST_ENTRIES].find_one({"_id": f"{cid}:{uid}"})
        if not e or e.get("disqualified") or e.get("review") != "pending":
            continue
        if await db[CONTEST_FLAGS].find_one({"contest_id": cid, "users": uid, "state": "open"}, {"_id": 1}):
            continue
        n = (
            await points.award(
                db, uid, "contest", cid, int(e.get("want") or 0), t, meta={"rank": e.get("rank"), "after_review": True}
            )
            if e.get("want")
            else 0
        )
        await db[CONTEST_ENTRIES].update_one({"_id": e["_id"]}, {"$set": {"review": "kept", "points": n}})
    await audit(db, actor, "contest.flag_" + ("kept" if decision == "keep" else "disqualified"), target=fid,
                data={"contest": cid, "users": f["users"], "disqualified": dq, "reason": reason[:500]}, ip=ip)  # fmt: skip
    if not await db[CONTEST_FLAGS].find_one({"contest_id": cid, "state": "open"}, {"_id": 1}):
        await _rate_waiting(db)  # C3: the review is done, so the rating that waited for it can go now
    return {"id": fid, "state": "kept" if decision == "keep" else "disqualified", "disqualified": dq}


# ---------- DPDP ----------


async def export(db, uid: str) -> dict[str, Any]:
    """For "Download my data": my registrations (with every honesty count on the row, whichever kind wrote it), my
    submissions (with my code, or the answer I chose: the "choice" field later kinds store), results and the copy-check
    flags about me (the other person on a flag is not named)."""
    regs = [{"contest": r["contest_id"], "anonymous": bool(r.get("anonymous")), "registeredAt": ms(r.get("at")), "honesty": r.get("honesty") or {},
             "emailReminderAt": ms(r.get("email_at")), "siteReminderAt": ms(r.get("site_at")),
             **({"finishedAt": ms(r.get("finished_at"))} if r.get("finished_at") else {})}
            async for r in db[CONTEST_REGISTRATIONS].find({"user_id": uid}).sort("at", 1)]  # fmt: skip
    subs = [{"contest": s["contest_id"], "problem": s["pid"], "language": s.get("language"), "code": s.get("code"), "verdict": s.get("verdict"),
             "passed": s.get("passed"), "total": s.get("total"), "at": ms(s.get("at")), "practice": bool(s.get("practice")),
             **({"choice": s.get("choice")} if "choice" in s else {})}
            async for s in db[CONTEST_SUBMISSIONS].find({"user_id": uid}).sort("at", 1)]  # fmt: skip
    entries = [{"contest": e["contest_id"], "rank": e.get("rank"), "score": e.get("score"), "solved": e.get("solved"), "time": e.get("time"),
                "points": e.get("points") or 0, "disqualified": bool(e.get("disqualified")), "review": e.get("review")}
               async for e in db[CONTEST_ENTRIES].find({"user_id": uid}).sort("created_at", 1)]  # fmt: skip
    flags = [{"contest": f["contest_id"], "problem": f["pid"], "similarity": f.get("similarity"), "myTabSwitches": (f.get("tabs") or {}).get(uid, 0),
              "state": f.get("state"), "reason": f.get("reason"), "at": ms(f.get("created_at"))}
             async for f in db[CONTEST_FLAGS].find({"users": uid}).sort("created_at", 1)]  # fmt: skip
    return {"registrations": regs, "submissions": subs, "results": entries, "copyCheckFlags": flags}


async def erase(db, uid: str) -> dict[str, int]:
    """With the account: my registrations, submissions, results and the flags about me."""
    out = {}
    for name, coll, q in (("contest_registrations", CONTEST_REGISTRATIONS, {"user_id": uid}), ("contest_submissions", CONTEST_SUBMISSIONS, {"user_id": uid}),
                          ("contest_entries", CONTEST_ENTRIES, {"user_id": uid}), ("contest_flags", CONTEST_FLAGS, {"users": uid})):  # fmt: skip
        out[name] = (await db[coll].delete_many(q)).deleted_count
    B.forget()
    return out
