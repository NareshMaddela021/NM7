"""Auto Apply 2.0: one-tap approve links, for the emails that list jobs waiting for approval (the morning email, today's
summary, the weekly list) and, later, WhatsApp (the channel calls `approve_link`).

A link is for ONE person, ONE item and ONE action (approve or skip). It is signed with the app's secret (keyed_hash),
stops working after LINK_TTL, and works once: the first confirm stores a "used" marker (AUTO_LINK_USES, removed by a
TTL index a day after the link expires). The token rides in the address fragment (/auto-apply/confirm#t=…), so it never
reaches server logs.

Opening the link never changes anything: mail scanners open (prefetch) links. The page shows the job and what will be
sent, read with POST /view (read-only), and the change happens only when the person taps Confirm (POST /confirm).
Signed out, the confirm still works with the token, for that one action only: no session is made. Signed in as someone
else, the link is refused. Both endpoints are rate-limited per address.

  POST /api/public/auto-apply/link/view    {token}   the job, the action and what will be sent (read-only)
  POST /api/public/auto-apply/link/confirm {token}   do the one action (approve: send it now; skip: don't send)
"""

import base64
import json
import secrets
import time as _time
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, BackgroundTasks, Request
from pydantic import Field
from pymongo.errors import DuplicateKeyError

from app.audit import audit
from app.auth.deps import MaybeAuth
from app.auth.sessions import client_ip
from app.autoapply import access, tailoring
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import AUTO_COPIES, AUTO_ITEMS, AUTO_LINK_USES, DB
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.security import keyed_hash, same
from app.core.time import now

public = APIRouter(prefix="/api/public/auto-apply/link", tags=["auto apply 2.0"])

LINK_TTL = timedelta(hours=48)
ACTIONS = ("approve", "skip")
PATH = "/auto-apply/confirm"
VIEW_RULES = [(60, timedelta(hours=1))]  # page opens per address
CONFIRM_RULES = [(10, timedelta(minutes=10)), (30, timedelta(hours=1))]  # confirms per address
WAITING = "waiting_approval"


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _sig(body: str) -> str:
    return keyed_hash("autoapply-approve-link", body)[:32]


def make_token(user_id: str, item_id: str, action: str, at: datetime | None = None) -> str:
    """A signed token for one person × one item × one action, good for LINK_TTL."""
    if action not in ACTIONS:
        raise ValueError(f"unknown action {action!r}")
    exp = int(((at or now()) + LINK_TTL).timestamp())
    payload = {"u": user_id, "i": item_id, "a": action, "e": exp, "n": secrets.token_urlsafe(6)}
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    return f"{body}.{_sig(body)}"


def approve_link(user_id: str, item_id: str, action: str) -> str:
    """The full nm7.si link for one action on one item. For the emails here and the WhatsApp channel (later)."""
    return f"{get_settings().site_url.rstrip('/')}{PATH}#t={make_token(user_id, item_id, action)}"


def read_token(token: str, at: float | None = None) -> tuple[str, dict[str, Any] | None]:
    """("ok", payload) · ("expired", payload) · ("invalid", None). Tampered or malformed → invalid."""
    body, _, sig = (token or "").partition(".")
    if not body or not sig or not same(sig, _sig(body)):
        return "invalid", None
    try:
        p = json.loads(_unb64(body))
    except (ValueError, UnicodeDecodeError):
        return "invalid", None
    if (
        not isinstance(p, dict)
        or p.get("a") not in ACTIONS
        or not isinstance(p.get("u"), str)
        or not isinstance(p.get("i"), str)
        or not isinstance(p.get("e"), int)
    ):
        return "invalid", None
    if p["e"] < (at if at is not None else _time.time()):
        return "expired", p
    return "ok", p


def _use_id(token: str) -> str:
    return keyed_hash("autoapply-approve-link-use", token.partition(".")[2])[:40]


class TokenIn(CamelModel):
    token: str = Field(min_length=20, max_length=600)


async def _limit(db, request: Request, kind: str, rules: list[tuple[int, timedelta]]) -> None:
    key = f"aa-link-{kind}:{client_ip(request) or '-'}"
    await rate_limit.check(db, key, rules)
    await rate_limit.record(db, key)


async def _check(db, token: str, auth) -> tuple[str, dict[str, Any] | None, dict[str, Any] | None]:
    """(status, payload, item). status: ok · invalid · expired · used · wrong_user · done (no longer waiting)."""
    status, p = read_token(token)
    if status != "ok" or not p:
        return status, p, None
    if auth is not None and auth.user.id != p["u"]:
        return "wrong_user", p, None
    if await db[AUTO_LINK_USES].find_one({"_id": _use_id(token)}, {"_id": 1}):
        return "used", p, None
    if not await access.for_user(db, p["u"]):
        return "invalid", None, None  # Auto Apply 2.0 isn't open to this person (the launch switch)
    it = await db[AUTO_ITEMS].find_one({"_id": p["i"], "user_id": p["u"]})
    if not it:
        return "invalid", None, None
    if it.get("state") != WAITING:
        return "done", p, it
    return "ok", p, it


async def _what(db, it: dict[str, Any]) -> dict[str, Any]:
    """The job and what will be sent (the tailored version: resume name, cover note, ready answers). No contact
    details are shown: the link may be opened on a shared phone."""
    from app.autoapply import v2engine

    copy = await db[AUTO_COPIES].find_one({"_id": it["copy_id"]}) if it.get("copy_id") else None
    version = tailoring.public(copy)
    return {
        "job": {"title": it.get("title") or "", "company": it.get("company") or "", "slug": it.get("slug") or None},
        "channel": it.get("channel_v2") or v2engine.channel_of(it.get("channel")),
        "score": it.get("score"),
        "coverNote": (version or {}).get("coverNote") or [],
        "answers": (version or {}).get("answers") or [],
        "resumeName": (version or {}).get("name") or None,
    }


@public.post("/view")
async def view(body: TokenIn, request: Request, db: DB, auth: MaybeAuth) -> dict[str, Any]:
    """Read-only: nothing is changed or marked here (mail scanners and link previews call it too)."""
    await _limit(db, request, "view", VIEW_RULES)
    status, p, it = await _check(db, body.token, auth)
    out: dict[str, Any] = {"status": status, "action": (p or {}).get("a")}
    if status in ("ok", "done") and it:
        out.update(await _what(db, it))
        out["expiresAt"] = int(p["e"]) * 1000
    return out


@public.post("/confirm")
async def confirm(body: TokenIn, request: Request, db: DB, auth: MaybeAuth, background: BackgroundTasks) -> dict:
    await _limit(db, request, "confirm", CONFIRM_RULES)
    status, p, it = await _check(db, body.token, auth)
    if status != "ok" or not p:
        raise ApiError(410 if status in ("expired", "used", "done") else 403 if status == "wrong_user" else 404,
                       f"link_{status}", _MESSAGES[status])  # fmt: skip
    use = _use_id(body.token)
    try:  # claimed first, so two taps at once can't both act
        await db[AUTO_LINK_USES].insert_one(
            {"_id": use, "user_id": p["u"], "item_id": p["i"], "action": p["a"], "at": now(),
             "expires_at": datetime.fromtimestamp(p["e"], UTC)}
        )  # fmt: skip
    except DuplicateKeyError:
        raise ApiError(410, "link_used", _MESSAGES["used"]) from None
    try:
        state = await _do(db, p["u"], p["i"], p["a"])
    except ApiError:
        await db[AUTO_LINK_USES].delete_one({"_id": use})  # nothing happened: the link may be tried again
        raise
    await audit(db, p["u"], f"auto_apply.v2_{p['a']}", target=p["i"], data={"state": state, "via": "link"})
    if p["a"] == "approve":
        from app.autoapply.v2 import _partner_kick

        background.add_task(_partner_kick, db)
    return {"state": state, "action": p["a"]}


async def _do(db, uid: str, iid: str, action: Literal["approve", "skip"] | str) -> str:
    from app.autoapply import v2

    if action == "approve":
        return await v2._approve_one(db, uid, iid)  # the same checks and path as the Approve button
    return await v2.skip_one(db, uid, iid, (WAITING,))


_MESSAGES = {
    "invalid": "This link doesn’t work. Open Jobs ready on Nm7 to see what is waiting.",
    "expired": "This link has expired. Open Jobs ready on Nm7 to see what is waiting.",
    "used": "This link was already used. Open Jobs ready on Nm7 to see what is waiting.",
    "done": "This job isn’t waiting for your approval any more.",
    "wrong_user": "This link is for another Nm7 account. Sign out, or open Jobs ready.",
}


# ---------- the emails ----------

EMAIL_MAX = 5  # jobs with their own Approve / Skip links in one email


async def email_rows(db, uid: str, limit: int = EMAIL_MAX) -> list[tuple[str, list[tuple[str, str]]]]:
    """The jobs waiting for approval (best match first), each with its Approve and Skip links, for summary._mail."""
    rows = []
    async for it in (
        db[AUTO_ITEMS]
        .find({"user_id": uid, "state": WAITING, "v2": True}, {"title": 1, "company": 1, "score": 1})
        .sort([("score", -1), ("updated_at", -1)])
        .limit(limit)
    ):
        name = f"{it.get('title') or 'A job'} at {it.get('company') or 'a company'}"
        if it.get("score") is not None:
            name += f" (match {it['score']})"
        rows.append((name, [("Approve", approve_link(uid, it["_id"], "approve")),
                            ("Skip", approve_link(uid, it["_id"], "skip"))]))  # fmt: skip
    return rows
