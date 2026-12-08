"""Admin → Users and the user page (PR U1). Replaces the Customers list in Customers & support (the old
/admin/customers address still opens it).

  GET  /api/admin/users?q=&plan=&joined=&college=&activity=     the list: search by name, email, phone, user ID, nm7 ID
                                                                 (any case, with or without dashes) or college roll no.
  GET  /api/admin/users/colleges                                  colleges for the filter
  GET  /api/admin/users/{id}?tab=overview                         one tab of the user page (logged: who, which tab)
  POST /api/admin/users/{id}/phone {reason}                       the full phone number (audit-logged with the reason)
  POST /api/admin/users/{id}/expert-messages {reason}             messages with experts: only with an open ticket or an
                                                                 open refund on their order (audit-logged)
  GET  /api/admin/users/{id}/notes, POST {text}                   internal notes (team only; stored apart)
  POST /api/admin/users/{id}/actions/{action} {reason, ...}       resend verification, pause, unpause, sign out
                                                                 everywhere, open a ticket, data export, deletion

Rules: the page needs the "customers" section, and each role sees only its tabs and actions (app/admin/roles.py
USER_TABS / USER_ACTIONS); the server refuses the rest with 403. Every answer goes through strip_secrets: no password,
authenticator secret, token, card details or ID document ever leaves. Every page view is written to admin_user_views
(a cheap log kept 2 years, not the audit log, which stays for changes); every reveal and action goes to the audit log.
Admin accounts and made-up demo people are not users here.
"""

import logging
import re
from datetime import timedelta
from html import escape
from typing import Any, Literal

from fastapi import APIRouter, Query, Request
from pydantic import Field
from pymongo import DESCENDING

from app.admin.deps import AdminAuth
from app.admin.roles import user_actions, user_tabs
from app.admin.user_rules import (
    classify_query,
    college_fields,
    device_label,
    mask_phone,
    sign_in_methods,
    status_of,
    strip_secrets,
)
from app.audit import audit
from app.auth import emails as auth_emails
from app.auth.models import User
from app.auth.nm7id import normalize
from app.auth.service import issue_code
from app.auth.sessions import client_ip, revoke_all
from app.core.db import (
    ADMIN_USER_NOTES,
    ADMIN_USER_VIEWS,
    APPLICATIONS,
    APTITUDE_ANSWERS,
    ATS_CHECKS,
    AUDIT_LOG,
    CERTIFICATES,
    CODING_PROGRESS,
    COUPON_USES,
    DAILY_PROGRESS,
    DB,
    ESSAYS,
    FEATURE_GRANTS,
    JOB_PROFILES,
    LEARN_PROGRESS,
    MEMBERSHIPS,
    MOCK_ATTEMPTS,
    ORDER_WORK,
    ORDERS,
    ORG_GROUPS,
    ORGANIZATIONS,
    PAYMENTS,
    POINTS_DAYS,
    REFUNDS,
    RESUMES,
    ROADMAP_PROGRESS,
    ROLL_LISTS,
    SAVED_SEARCHES,
    SESSIONS,
    SHARES,
    SQUAD_CREDITS,
    TICKETS,
    USERS,
    next_number,
)
from app.core.email import Email, MailerDep, send_safely
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms

log = logging.getLogger("nm7.admin.users")
router = APIRouter(prefix="/api/admin/users", tags=["admin"])

# every account type but admin; real people only (no demo / test people, no erased accounts)
PEOPLE: dict[str, Any] = {"role": {"$ne": "admin"}, "demo": {"$ne": True}, "deleted_at": None}
PASS_PLAN = "annual_pass"
LOST = ("refunded", "cancelled")
REFUND_OPEN = ("review", "approved")
PLAN_LABEL = {"free": "Free", "paid": "Paid", "pass": "Annual pass"}
NO_TAB = ApiError(403, "no_permission", "Your admin role can’t open this tab.")
NO_ACTION = ApiError(403, "no_permission", "Your admin role can’t do this.")


def _ip(request: Request) -> str | None:
    return client_ip(request)


def _like(s: str) -> dict[str, str]:
    return {"$regex": re.escape(s.strip()), "$options": "i"}


def _exact_ci(s: str) -> dict[str, str]:
    return {"$regex": f"^{re.escape(s.strip())}$", "$options": "i"}


# ---------- the list ----------


async def _paid_ids(db, ids: list[str] | None = None) -> set[str]:
    q: dict[str, Any] = {"paid_at": {"$ne": None}, "kind": {"$ne": "org"}, "status": {"$nin": list(LOST)}}
    if ids is not None:
        q["customer_id"] = {"$in": ids}
    return set(await db[ORDERS].distinct("customer_id", q))


async def _pass_ids(db, ids: list[str] | None = None) -> set[str]:
    # a pass runs 12 months from the payment (a second pass bought early runs on: the user page shows the exact end)
    since = now() - timedelta(days=365)
    q: dict[str, Any] = {
        "plan": PASS_PLAN,
        "paid_at": {"$gte": since},
        "kind": {"$ne": "org"},
        "status": {"$nin": list(LOST)},
    }
    if ids is not None:
        q["customer_id"] = {"$in": ids}
    out = set(await db[ORDERS].distinct("customer_id", q))
    g: dict[str, Any] = {"feature": "pass", "until": {"$gt": now()}}
    if ids is not None:
        g["user_id"] = {"$in": ids}
    out |= set(await db[FEATURE_GRANTS].distinct("user_id", g))
    return out


async def _roll_keys(db) -> set[str]:
    """The keys of every group question that holds a roll / registration / enrolment number."""
    keys: set[str] = set()
    async for g in db[ORG_GROUPS].find({"custom_fields": {"$exists": True, "$ne": []}}, {"custom_fields": 1}):
        for f in g.get("custom_fields") or []:
            if isinstance(f, dict) and re.search(
                r"roll|reg(istration)?\s*(no|number)|enrol", f"{f.get('key', '')} {f.get('label', '')}", re.I
            ):
                keys.add(str(f.get("key")))
    return keys


async def roll_matches(db, roll: str, org_ids: list[str] | None = None) -> list[dict[str, Any]]:
    """People whose college roll number is `roll` (any case): from memberships (the group's roll question) and from
    roll lists (matched to accounts by email). [{user_id, org_id, college, roll}]. `org_ids` limits it to some
    colleges (a coordinator sees only their own college's roll numbers)."""
    roll = roll.strip()
    if not roll or len(roll) > 40:
        return []
    out: list[dict[str, Any]] = []
    keys = await _roll_keys(db)
    if keys:
        q: dict[str, Any] = {"$or": [{f"field_values.{k}": _exact_ci(roll)} for k in keys], "left_at": None}
        if org_ids is not None:
            q["org_id"] = {"$in": org_ids}
        async for m in db[MEMBERSHIPS].find(q, {"user_id": 1, "org_id": 1, "field_values": 1}).limit(20):
            val = next((str(m["field_values"].get(k)) for k in keys if (m.get("field_values") or {}).get(k)), roll)
            out.append({"user_id": m["user_id"], "org_id": m.get("org_id"), "roll": val})
    rq: dict[str, Any] = {"rows.roll": _exact_ci(roll)}
    if org_ids is not None:
        rq["org_id"] = {"$in": org_ids}
    emails: dict[str, tuple[str, str]] = {}
    async for doc in db[ROLL_LISTS].find(rq, {"org_id": 1, "rows": 1}).limit(20):
        for r in doc.get("rows") or []:
            if str(r.get("roll", "")).strip().lower() == roll.lower() and r.get("email"):
                emails[str(r["email"]).strip().lower()] = (doc.get("org_id"), str(r["roll"]))
    if emails:
        async for u in db[USERS].find({"email_lc": {"$in": list(emails)}}, {"email_lc": 1}):
            org_id, val = emails[u["email_lc"]]
            if not any(o["user_id"] == u["_id"] and o["org_id"] == org_id for o in out):
                out.append({"user_id": u["_id"], "org_id": org_id, "roll": val})
    names = await _org_names(db, [o["org_id"] for o in out if o.get("org_id")])
    return [{**o, "college": names.get(o["org_id"], "")} for o in out]


async def _org_names(db, ids: list[str]) -> dict[str, str]:
    if not ids:
        return {}
    return {
        o["_id"]: o.get("name", "") async for o in db[ORGANIZATIONS].find({"_id": {"$in": list(set(ids))}}, {"name": 1})
    }


async def _colleges_of(db, ids: list[str]) -> dict[str, str]:
    """{user id: the college name} (their newest membership still on)."""
    rows = (
        await db[MEMBERSHIPS]
        .find({"user_id": {"$in": ids}, "left_at": None}, {"user_id": 1, "org_id": 1, "joined_at": 1})
        .to_list(None)
    )
    rows.sort(key=lambda m: str(m.get("joined_at") or ""))
    names = await _org_names(db, [m.get("org_id") for m in rows if m.get("org_id")])
    return {m["user_id"]: names.get(m.get("org_id"), "") for m in rows}


async def _points_of(db, ids: list[str]) -> dict[str, int]:
    out = dict.fromkeys(ids, 0)
    cur = await db[POINTS_DAYS].aggregate(
        [{"$match": {"user_id": {"$in": ids}}}, {"$group": {"_id": "$user_id", "n": {"$sum": "$points"}}}]
    )
    async for r in cur:
        out[r["_id"]] = int(r["n"])
    return out


async def _orders_of(db, ids: list[str]) -> dict[str, int]:
    out = dict.fromkeys(ids, 0)
    cur = await db[ORDERS].aggregate(
        [
            {"$match": {"customer_id": {"$in": ids}, "paid_at": {"$ne": None}, "kind": {"$ne": "org"}}},
            {"$group": {"_id": "$customer_id", "n": {"$sum": 1}}},
        ]
    )
    async for r in cur:
        out[r["_id"]] = int(r["n"])
    return out


@router.get("")
async def users(
    request: Request,
    db: DB,
    auth: AdminAuth("customers"),
    q: str | None = Query(None, max_length=100),
    plan: Literal["free", "paid", "pass"] | None = None,
    joined: Literal["7", "30", "90", "365"] | None = None,
    college: str | None = Query(None, max_length=60),
    activity: Literal["active7", "inactive30"] | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    match: dict[str, Any] = dict(PEOPLE)
    ands: list[dict[str, Any]] = []
    rolls: dict[str, dict[str, Any]] = {}
    kind, value = classify_query(q)
    if kind == "nm7":
        ands.append({"nm7_id": value})
        await audit(db, auth.user.id, "users.lookup_nm7", data={"nm7Id": value}, ip=_ip(request))
    elif kind:
        ors: list[dict[str, Any]] = [{"name": _like(value)}, {"email": _like(value)}, {"_id": value.strip()}]
        if kind == "phone":
            ors.append({"phone": {"$regex": r"\D*".join(value)}})
        else:
            ors.append({"phone": _like(value)})
        if kind == "text" and " " not in value.strip():
            for r in await roll_matches(db, value):
                rolls[r["user_id"]] = r
            if rolls:
                ors.append({"_id": {"$in": list(rolls)}})
                await audit(
                    db, auth.user.id, "users.lookup_roll", data={"roll": value, "found": len(rolls)}, ip=_ip(request)
                )
        ands.append({"$or": ors})
    if plan:
        paid = await _paid_ids(db)
        if plan == "pass":
            ands.append({"_id": {"$in": list(await _pass_ids(db))}})
        elif plan == "paid":
            ands.append({"_id": {"$in": list(paid)}})
        else:
            ands.append({"_id": {"$nin": list(paid)}})
    if joined:
        ands.append({"created_at": {"$gte": now() - timedelta(days=int(joined))}})
    if college:
        ids = await db[MEMBERSHIPS].distinct("user_id", {"org_id": college, "left_at": None})
        ands.append({"_id": {"$in": ids}})
    if activity == "active7":
        ands.append({"last_active_at": {"$gte": now() - timedelta(days=7)}})
    elif activity == "inactive30":
        ands.append({"$or": [{"last_active_at": None}, {"last_active_at": {"$lt": now() - timedelta(days=30)}}]})
    if ands:
        match["$and"] = ands
    total = await db[USERS].count_documents(match)
    fields = {"name": 1, "email": 1, "nm7_id": 1, "created_at": 1, "last_active_at": 1, "disabled_at": 1,
              "email_verified_at": 1, "deletion": 1, "role": 1}  # fmt: skip
    rows = await db[USERS].find(match, fields).sort("created_at", DESCENDING).skip(offset).limit(limit).to_list(None)
    ids = [u["_id"] for u in rows]
    colleges, points, orders = await _colleges_of(db, ids), await _points_of(db, ids), await _orders_of(db, ids)
    passes, paid = await _pass_ids(db, ids), await _paid_ids(db, ids)
    items = [
        {
            "id": u["_id"],
            "nm7Id": u.get("nm7_id"),
            "name": u.get("name", ""),
            "email": u.get("email", ""),
            "joined": ms(u.get("created_at")),
            "lastActive": ms(u.get("last_active_at")),
            "college": colleges.get(u["_id"], ""),
            "plan": "pass" if u["_id"] in passes else "paid" if u["_id"] in paid else "free",
            "points": points.get(u["_id"], 0),
            "orders": orders.get(u["_id"], 0),
            "status": status_of(u),
            "match": {"roll": rolls[u["_id"]]["roll"], "college": rolls[u["_id"]]["college"]}
            if u["_id"] in rolls
            else None,
        }
        for u in rows
    ]
    return {"items": items, "total": total, "searchKind": kind or None}


@router.get("/colleges")
async def colleges(db: DB, _: AdminAuth("customers")) -> list[dict[str, str]]:
    cur = db[ORGANIZATIONS].find({"status": {"$ne": "archived"}, "demo": {"$ne": True}}, {"name": 1}).sort("name", 1)
    return [{"id": o["_id"], "name": o.get("name", "")} async for o in cur.limit(500)]


# ---------- the user page ----------


async def target(db, request: Request, auth, key: str) -> dict[str, Any]:
    """The person behind a user id or an nm7 ID (any case, dashes or not; that lookup is audit-logged)."""
    nid = normalize(key)
    q = {"nm7_id": nid} if nid else {"_id": key}
    u = await db[USERS].find_one({**q, **PEOPLE})
    if nid:
        await audit(
            db, auth.user.id, "users.lookup_nm7", target=(u or {}).get("_id"), data={"nm7Id": nid}, ip=_ip(request)
        )
    if not u:
        raise ApiError(404, "not_found", "No such user.")
    return u


async def _plan(db, uid: str) -> dict[str, Any]:
    from app.me import student_pass

    p = await student_pass.active(db, uid)
    if p:
        return {"kind": "pass", "label": PLAN_LABEL["pass"], "until": ms(p["until"])}
    if uid in await _paid_ids(db, [uid]):
        return {"kind": "paid", "label": PLAN_LABEL["paid"], "until": None}
    return {"kind": "free", "label": PLAN_LABEL["free"], "until": None}


def _header(u: dict[str, Any], role: str | None, sections: list[str] | None = None) -> dict[str, Any]:
    return {
        "id": u["_id"],
        "nm7Id": u.get("nm7_id"),
        "name": u.get("name", ""),
        "email": u.get("email", ""),
        "status": status_of(u),
        "roles": u.get("roles") or [],
        "tabs": list(user_tabs(role, sections)),
        "actions": list(user_actions(role, sections)),
        "teamMember": None,  # PR U2: the Team member badge (role, added by, date), filled in by user_page
        "canMakeTeamMember": role == "owner",  # PR U2: only Owners see "Make team member" (the server checks again)
    }


async def _overview(db, u: dict[str, Any]) -> dict[str, Any]:
    last = await db[SESSIONS].find_one({"user_id": u["_id"]}, sort=[("last_seen_at", DESCENDING)])
    return {
        "name": u.get("name", ""),
        "email": u.get("email", ""),
        "verified": u.get("email_verified_at") is not None,
        "phone": mask_phone(u.get("phone")),
        "hasPhone": bool(u.get("phone")),
        "city": u.get("cities", ""),
        "signIn": sign_in_methods(u),
        "plan": await _plan(db, u["_id"]),
        "joined": ms(u.get("created_at")),
        "lastActive": ms(u.get("last_active_at") or (last or {}).get("last_seen_at")),
        "device": device_label((last or {}).get("user_agent")),
        "status": status_of(u),
        "deletion": {"eraseAt": ms((u.get("deletion") or {}).get("erase_at"))} if u.get("deletion") else None,
    }


def _skills(data: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for g in data.get("skillGroups") or []:
        if isinstance(g, dict) and isinstance(g.get("value"), str):
            out += [s.strip() for s in re.split(r"[,;\n]", g["value"]) if s.strip()]
    if isinstance(data.get("skills"), str):
        out += [s.strip() for s in re.split(r"[,;\n]", data["skills"]) if s.strip()]
    elif isinstance(data.get("skills"), list):
        out += [str(s).strip() for s in data["skills"] if str(s).strip()]
    return list(dict.fromkeys(out))[:40]


async def _profile(db, u: dict[str, Any]) -> dict[str, Any]:
    uid = u["_id"]
    ms_ = await db[MEMBERSHIPS].find({"user_id": uid}).sort("joined_at", DESCENDING).to_list(20)
    groups = {g["_id"]: g async for g in db[ORG_GROUPS].find({"_id": {"$in": [m.get("group_id") for m in ms_]}})}
    names = await _org_names(db, [m.get("org_id") for m in ms_ if m.get("org_id")])
    colleges = []
    for m in ms_:
        g = groups.get(m.get("group_id")) or {}
        f = college_fields(m.get("field_values"), g.get("custom_fields"))
        ac = m.get("academic") or {}
        colleges.append(
            {
                "college": names.get(m.get("org_id"), ""),
                "group": g.get("name", ""),
                "approval": m.get("approval") or "approved",
                # PR #502 adds the joining method (code, email, roll list); until then: approved by the college,
                # and marks verified by the college when they are
                "verified": "marks verified by college" if ac.get("verified_at") else (m.get("approval") or "approved"),
                "branch": f["branch"],
                "year": f["year"] or (str(ac["year"]) if ac.get("year") else ""),
                "roll": f["roll"],
                "joined": ms(m.get("joined_at")),
                "left": ms(m.get("left_at")),
            }
        )
    jp = await db[JOB_PROFILES].find_one({"_id": uid}, {"data": 1, "privacy": 1, "updated_at": 1}) or {}
    share = await db[SHARES].find_one({"_id": uid}, {"on": 1, "slug": 1}) or {}
    privacy = jp.get("privacy") or {}
    return {
        "colleges": colleges,
        "targetRoles": [r.strip() for r in re.split(r"[,;]", u.get("target_role") or "") if r.strip()],
        "skills": _skills(jp.get("data") or {}),
        "jobProfile": {
            "exists": bool(jp),
            "updated": ms(jp.get("updated_at")),
            "publicLink": f"/r/{share['slug']}" if share.get("slug") else None,
            "shared": bool(share.get("on")),
            "sharedWithExperts": bool(privacy.get("experts")),
        },
        "showActivity": bool(privacy.get("activity")),
    }


async def _resumes(db, u: dict[str, Any]) -> dict[str, Any]:
    uid = u["_id"]
    scores: dict[str, int] = {}
    async for c in db[ATS_CHECKS].find({"user_id": uid}).sort("at", 1):
        scores[c.get("resume_id") or ""] = c.get("score")
    out = []
    async for r in db[RESUMES].find({"user_id": uid}, {"key": 1, "name": 1, "data.design": 1, "updated_at": 1,
                                                       "active": 1, "downloads": 1, "created_at": 1}):  # fmt: skip
        out.append(
            {
                "id": r.get("key"),
                "name": r.get("name") or "Resume",
                "template": ((r.get("data") or {}).get("design") or {}).get("preset") or "",
                "ats": scores.get(r.get("key")),
                "edited": ms(r.get("updated_at")),
                "created": ms(r.get("created_at")),
                "active": bool(r.get("active")),
                "downloads": r.get("downloads"),  # not counted per resume yet: shown as "not counted"
            }
        )
    out.sort(key=lambda r: -(r["edited"] or 0))
    return {"resumes": out, "lastAts": scores.get("") if "" in scores else None}


async def _practice(db, u: dict[str, Any]) -> dict[str, Any]:
    from app.seek import points

    uid = u["_id"]
    s = await points.summary(db, uid)
    coding = await db[CODING_PROGRESS].count_documents({"user_id": uid, "solved": True})
    sql = await db[CODING_PROGRESS].count_documents({"user_id": uid, "solved": True, "_id": {"$regex": ":sql"}})
    correct = await db[APTITUDE_ANSWERS].count_documents({"user_id": uid, "correct": True})
    answered = await db[APTITUDE_ANSWERS].count_documents({"user_id": uid})
    mocks = await db[MOCK_ATTEMPTS].find({"user_id": uid}, {"score": 1, "pct": 1, "percent": 1}).to_list(200)
    scores = [m.get("pct") or m.get("percent") or m.get("score") for m in mocks]
    scores = [x for x in scores if isinstance(x, (int, float))]
    topics: dict[str, list[int]] = {}
    async for a in db[APTITUDE_ANSWERS].find({"user_id": uid}, {"topic": 1, "correct": 1}).limit(2000):
        if a.get("topic"):
            t = topics.setdefault(str(a["topic"]), [0, 0])
            t[0] += 1 if a.get("correct") else 0
            t[1] += 1
    weak = sorted(((k, c / n) for k, (c, n) in topics.items() if n >= 3), key=lambda x: x[1])[:3]
    return {
        "points": s.get("stats"),
        "grid": s.get("grid"),
        "codingSolved": coding,
        "sqlSolved": sql,
        "aptitudeCorrect": correct,
        "aptitudeAnswered": answered,
        "mocks": len(mocks),
        "mockAverage": round(sum(scores) / len(scores)) if scores else None,
        "essaysChecked": await db[ESSAYS].count_documents({"user_id": uid, "feedback": {"$ne": None}}),
        "dailySets": await db[DAILY_PROGRESS].count_documents({"user_id": uid}),
        "weakestTopics": [{"topic": k, "correct": round(p * 100)} for k, p in weak],
    }


async def _jobs(db, u: dict[str, Any]) -> dict[str, Any]:
    uid = u["_id"]
    apps = []
    async for a in db[APPLICATIONS].find({"user_id": uid}).sort("created_at", DESCENDING).limit(100):
        apps.append(
            {
                "id": a.get("key"),
                "company": a.get("company", ""),
                "role": a.get("role") or a.get("title", ""),
                "how": "Auto Apply" if a.get("origin") == "auto" else (a.get("channel") or "manual"),
                "status": a.get("status", ""),
                "at": ms(a.get("created_at")),
            }
        )
    aa = u.get("auto_apply") or {}
    searches = [
        {"name": s.get("name", ""), "alert": bool(s.get("alert")), "at": ms(s.get("created_at"))}
        async for s in db[SAVED_SEARCHES].find({"user_id": uid}).sort("created_at", DESCENDING).limit(50)
    ]
    alert = u.get("job_alert") or {}
    return {
        "applications": apps,
        "autoApply": {
            "on": bool(aa.get("on")),
            "dailyLimit": aa.get("daily_limit"),
            "minScore": aa.get("min_score"),
            "roles": aa.get("roles") or [],
            "paused": ms(aa.get("paused_at")),
        },  # fmt: skip
        "savedSearches": searches,
        "alert": {"on": bool(alert.get("on")), "frequency": alert.get("frequency"), "roles": alert.get("roles") or []},
    }


async def _money(db, u: dict[str, Any]) -> dict[str, Any]:
    from app.admin.console import _job_packs_out, _pack_out, _pass_out
    from app.me.rewards import friends

    uid = u["_id"]
    orders = await db[ORDERS].find({"customer_id": uid}).sort("created_at", DESCENDING).to_list(200)
    oids = [o["_id"] for o in orders]
    payments = [
        {
            "id": str(p.get("_id")),
            "orderId": p.get("order_id"),
            "amount": p.get("amount", 0),
            "status": p.get("status"),
            "method": p.get("method") if isinstance(p.get("method"), str) else None,
            "at": ms(p.get("captured_at") or p.get("created_at")),
        }
        async for p in db[PAYMENTS].find({"order_id": {"$in": oids}}).sort("created_at", DESCENDING).limit(200)
    ]  # fmt: skip — the method's name only (card / upi / ...): never the card, account or VPA details
    refunds = [
        {"id": str(r.get("_id")), "orderId": r.get("order_id"), "amount": r.get("amount", 0), "status": r.get("status"),
         "at": ms(r.get("created_at"))}
        async for r in db[REFUNDS].find({"order_id": {"$in": oids}}).sort("created_at", DESCENDING).limit(100)
    ]  # fmt: skip
    codes = [
        {"code": c.get("code") or str(c.get("_id", "")).split(":")[0], "item": c.get("item"),
         "at": ms(c.get("at") or c.get("used_at"))}
        async for c in db[COUPON_USES].find({"user_id": uid}).limit(100)
    ]  # fmt: skip
    squad = await db[SQUAD_CREDITS].find_one({"_id": uid}, {"status": 1, "inviter_id": 1})
    return {
        "orders": [
            {
                "id": o["_id"],
                "plan": o.get("plan"),
                "amount": o.get("amount", 0),
                "status": o.get("status"),
                "paid": ms(o.get("paid_at")),
                "created": ms(o.get("created_at")),
                "invoice": o.get("invoice_no"),
            }
            for o in orders
        ],  # fmt: skip
        "payments": payments,
        "refunds": refunds,
        "codes": codes,
        "referrals": [
            {"name": f["name"], "at": ms(f["at"]), "counts": f["counts"], "why": f["why"]}
            for f in await friends(db, uid)
        ],
        "referredBy": bool(u.get("referred_by")),
        "squad": {"status": (squad or {}).get("status")} if squad else None,
        "linkedinPack": await _pack_out(db, uid),
        "jobPacks": await _job_packs_out(db, uid),
        "annualPass": await _pass_out(db, uid),
    }


async def _learning(db, u: dict[str, Any]) -> dict[str, Any]:
    uid = u["_id"]
    paths = []
    tasks = []
    async for d in db[ROADMAP_PROGRESS].find({"user_id": uid}).sort("updated_at", DESCENDING).limit(30):
        paths.append({"slug": d.get("slug"), "level": d.get("level") or "", "done": len(d.get("done") or []),
                      "updated": ms(d.get("updated_at"))})  # fmt: skip
        for tid, t in (d.get("tasks") or {}).items():
            if isinstance(t, dict) and t.get("proof"):
                p = t["proof"] if isinstance(t["proof"], dict) else {}
                tasks.append({"path": d.get("slug"), "task": tid, "done": bool(t.get("done")),
                              "proof": p.get("type") or "proof",
                              "at": ms(t.get("at") or p.get("at"))})  # fmt: skip
    courses = [
        {"role": d.get("role"), "courses": len(d.get("courses") or []), "verified": ms(d.get("verified_at"))}
        async for d in db[LEARN_PROGRESS].find({"user_id": uid}).limit(30)
    ]
    certs = [
        {
            "title": c.get("title", ""),
            "issuer": c.get("issuer", ""),
            "date": c.get("date"),
            "at": ms(c.get("created_at")),
        }
        async for c in db[CERTIFICATES].find({"user_id": uid}, {"title": 1, "issuer": 1, "date": 1, "created_at": 1})
    ]
    return {"paths": paths, "tasks": tasks[:100], "certificates": certs, "courses": courses}


async def messages_unlocked(db, uid: str) -> dict[str, Any]:
    """Messages with experts open only with an open ticket, or an open refund on one of their orders."""
    ticket = await db[TICKETS].find_one({"user_id": uid, "status": "open"}, {"_id": 1})
    oids = await db[ORDERS].distinct("_id", {"customer_id": uid})
    refund = await db[REFUNDS].find_one({"order_id": {"$in": oids}, "status": {"$in": list(REFUND_OPEN)}}, {"_id": 1})
    return {"open": bool(ticket or refund), "ticket": (ticket or {}).get("_id"), "refund": bool(refund)}


async def _support(db, u: dict[str, Any]) -> dict[str, Any]:
    uid = u["_id"]
    tickets = [
        {"id": t["_id"], "topic": t.get("topic"), "orderId": t.get("order_id"), "text": t.get("text", ""),
         "status": t.get("status"), "reply": t.get("reply"), "at": ms(t.get("created_at")),
         "openedByTeam": bool(t.get("opened_by"))}
        async for t in db[TICKETS].find({"user_id": uid}).sort("created_at", DESCENDING).limit(100)
    ]  # fmt: skip
    return {"tickets": tickets, "expertMessages": await messages_unlocked(db, uid)}


async def _activity(db, u: dict[str, Any]) -> dict[str, Any]:
    uid = u["_id"]
    items = []
    async for s in db[SESSIONS].find({"user_id": uid}).sort("created_at", DESCENDING).limit(30):
        items.append({"kind": "sign_in", "at": ms(s.get("created_at")), "device": device_label(s.get("user_agent")),
                      "byTeam": False, "what": "Signed in" + (" (ended)" if s.get("revoked_at") else "")})  # fmt: skip
    rows = (
        await db[AUDIT_LOG]
        .find({"$or": [{"target": uid}, {"actor_id": uid}]})
        .sort("_id", DESCENDING)
        .limit(100)
        .to_list(None)
    )
    admins = {
        a["_id"]: a.get("name", "")
        async for a in db[USERS].find(
            {"_id": {"$in": [r.get("actor_id") for r in rows if r.get("actor_id")]}, "role": "admin"}, {"name": 1}
        )
    }
    for r in rows:
        by_team = r.get("actor_id") in admins
        data = r.get("data") or {}
        items.append(
            {
                "kind": "admin" if by_team else "action",
                "at": ms(r.get("at")),
                "what": r.get("action", ""),
                "by": admins.get(r.get("actor_id")) if by_team else None,
                "reason": data.get("reason") if by_team else None,
                "byTeam": by_team,
            }
        )
    items.sort(key=lambda x: -(x["at"] or 0))
    return {"items": items[:120]}


TABS = {
    "overview": _overview,
    "profile": _profile,
    "resumes": _resumes,
    "practice": _practice,
    "jobs": _jobs,
    "money": _money,
    "learning": _learning,
    "support": _support,
    "activity": _activity,
}


@router.get("/{key}")
async def user_page(
    key: str,
    request: Request,
    db: DB,
    auth: AdminAuth("customers"),
    tab: Literal[
        "overview", "profile", "resumes", "practice", "jobs", "money", "learning", "support", "activity"
    ] = "overview",
) -> dict[str, Any]:
    allowed = user_tabs(auth.user.admin_role, auth.user.admin_sections)
    if tab not in allowed:
        raise NO_TAB
    u = await target(db, request, auth, key)
    await db[ADMIN_USER_VIEWS].insert_one({"admin_id": auth.user.id, "user_id": u["_id"], "tab": tab, "at": now()})
    data = await TABS[tab](db, u)
    from app.admin.team import team_badge

    head = {**_header(u, auth.user.admin_role, auth.user.admin_sections), "teamMember": await team_badge(db, u["_id"])}
    return strip_secrets({**head, "tab": tab, "data": data})


class ReasonIn(CamelModel):
    reason: str = Field(min_length=5, max_length=300)


@router.post("/{key}/phone")
async def show_phone(
    key: str, body: ReasonIn, request: Request, db: DB, auth: AdminAuth("customers")
) -> dict[str, Any]:
    if "overview" not in user_tabs(auth.user.admin_role, auth.user.admin_sections):
        raise NO_TAB
    u = await target(db, request, auth, key)
    await audit(
        db, auth.user.id, "user.phone_shown", target=u["_id"], data={"reason": body.reason.strip()}, ip=_ip(request)
    )
    return {"phone": u.get("phone") or ""}


@router.post("/{key}/expert-messages")
async def expert_messages(key: str, body: ReasonIn, request: Request, db: DB, auth: AdminAuth("customers")) -> dict:
    if "support" not in user_tabs(auth.user.admin_role, auth.user.admin_sections):
        raise NO_TAB
    u = await target(db, request, auth, key)
    gate = await messages_unlocked(db, u["_id"])
    if not gate["open"]:
        raise ApiError(
            403, "no_open_issue", "Messages with experts open only while this person has an open ticket or order issue."
        )
    oids = await db[ORDERS].distinct("_id", {"customer_id": u["_id"]})
    out = []
    async for w in db[ORDER_WORK].find({"_id": {"$in": oids}}, {"data.messages": 1}):
        msgs = ((w.get("data") or {}).get("messages")) or []
        if msgs:
            out.append(
                {
                    "orderId": w["_id"],
                    "messages": [
                        {"from": m.get("from"), "text": m.get("text", ""), "at": m.get("at")} for m in msgs[-200:]
                    ],
                }
            )
    await audit(db, auth.user.id, "user.expert_messages_opened", target=u["_id"],
                data={"reason": body.reason.strip(), "ticket": gate["ticket"], "refund": gate["refund"]},
                ip=_ip(request))  # fmt: skip
    return strip_secrets({"orders": out})


# ---------- internal notes (team only) ----------


class NoteIn(CamelModel):
    text: str = Field(min_length=1, max_length=2000)


async def _notes(db, uid: str) -> list[dict[str, Any]]:
    rows = await db[ADMIN_USER_NOTES].find({"user_id": uid}).sort("at", DESCENDING).to_list(200)
    names = {
        a["_id"]: a.get("name", "")
        async for a in db[USERS].find({"_id": {"$in": [r["by"] for r in rows]}}, {"name": 1})
    }
    out = [{"id": str(r["_id"]), "text": r["text"], "by": names.get(r["by"], ""), "at": ms(r["at"])} for r in rows]
    legacy = (await db[USERS].find_one({"_id": uid}, {"admin_notes": 1}) or {}).get("admin_notes")
    if legacy:  # the one note field of the old Customers panel
        out.append({"id": "legacy", "text": legacy, "by": "", "at": None})
    return out


@router.get("/{key}/notes")
async def notes(key: str, request: Request, db: DB, auth: AdminAuth("customers")) -> list[dict[str, Any]]:
    if not user_tabs(auth.user.admin_role, auth.user.admin_sections):
        raise NO_TAB
    u = await target(db, request, auth, key)
    return await _notes(db, u["_id"])


@router.post("/{key}/notes", status_code=201)
async def add_note(key: str, body: NoteIn, request: Request, db: DB, auth: AdminAuth("customers")) -> list[dict]:
    if not user_tabs(auth.user.admin_role, auth.user.admin_sections):
        raise NO_TAB
    u = await target(db, request, auth, key)
    from app.auth.models import new_id

    await db[ADMIN_USER_NOTES].insert_one(
        {"_id": new_id(), "user_id": u["_id"], "text": body.text.strip(), "by": auth.user.id, "at": now()}
    )
    await audit(db, auth.user.id, "user.note_added", target=u["_id"], ip=_ip(request))
    return await _notes(db, u["_id"])


# ---------- actions (each with a reason, each audit-logged) ----------


class ActionIn(ReasonIn):
    topic: str = Field("Account", max_length=40)  # open_ticket
    text: str = Field("", max_length=5000)  # open_ticket: what the ticket is about


def _export_email(to: str, name: str) -> Email:
    text = (
        f"Hi {name},\n\nOur support team started your data export. Download it any time: sign in, open Profile & "
        "settings and choose Download my data. It holds everything Nm7 keeps about you, as one file.\n\nNm7 · nm7.si"
    )
    html = (
        f"<p>Hi {escape(name)},</p><p>Our support team started your data export. Download it any time: sign in, open "
        "<b>Profile &amp; settings</b> and choose <b>Download my data</b>. It holds everything Nm7 keeps about you, as "
        "one file.</p>"
    )
    return Email(to, name, "Your Nm7 data export", text, html)


ACTIONS = ("resend_verification", "pause", "unpause", "sign_out", "open_ticket", "export", "delete")


@router.post("/{key}/actions/{action}")
async def act(
    key: str,
    action: Literal["resend_verification", "pause", "unpause", "sign_out", "open_ticket", "export", "delete"],
    body: ActionIn,
    request: Request,
    db: DB,
    mailer: MailerDep,
    auth: AdminAuth("customers"),
) -> dict[str, Any]:
    if action not in user_actions(auth.user.admin_role, auth.user.admin_sections):
        raise NO_ACTION
    raw = await target(db, request, auth, key)
    u = User.load(raw)
    reason = body.reason.strip()
    data: dict[str, Any] = {"reason": reason}
    out: dict[str, Any] = {"ok": True}
    t = now()
    if action == "resend_verification":
        if u.verified or u.disabled_at:
            raise ApiError(409, "not_needed", "This email is already confirmed, or the account is paused.")
        code = await issue_code(db, u, "verify_email", _ip(request))
        out["emailed"] = await send_safely(mailer, auth_emails.verify_email(u.email, u.name, code))
    elif action in ("pause", "unpause"):
        await db[USERS].update_one(
            {"_id": u.id}, {"$set": {"disabled_at": t if action == "pause" else None, "updated_at": t}}
        )
        if action == "pause":
            await revoke_all(db, u.id)
    elif action == "sign_out":
        await revoke_all(db, u.id)
    elif action == "open_ticket":
        if len(body.text.strip()) < 5:
            raise ApiError(400, "text_required", "Write what the ticket is about (at least 5 letters).")
        n = await next_number(db, "ticket", 1001)
        doc = {"_id": f"T-{n}", "user_id": u.id, "topic": body.topic.strip() or "Account", "order_id": None,
               "text": body.text.strip(), "status": "open", "reply": None, "created_at": t, "replied_at": None,
               "opened_by": auth.user.id}  # fmt: skip
        await db[TICKETS].insert_one(doc)
        out["ticket"] = doc["_id"]
        data["ticket"] = doc["_id"]
    elif action == "export":  # the person downloads it themself (signed in): no copy of their data goes to staff
        out["emailed"] = await send_safely(mailer, _export_email(u.email, u.name))
    elif action == "delete":
        from app.me.delete import owner_of, start_deletion

        if raw.get("deletion"):
            raise ApiError(409, "already", "This account is already set to be deleted.")
        if await owner_of(db, u.id):
            raise ApiError(409, "owner_first", "This person owns an organization. They transfer it first (Org > Team).")
        out["eraseAt"] = ms(await start_deletion(db, mailer, u))
    await audit(db, auth.user.id, f"user.{action}", target=u.id, data=data, ip=_ip(request))
    return out
