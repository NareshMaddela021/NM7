"""Admin > Setup > Dashboard menu: the site's default /me dashboard menu per role (job seekers, students).

  GET  /api/admin/me-menu             {default: {seeker, student}, customised: {seeker, student}, undo: {seeker,
                                      student}, today}: Admin's default per role (None = Nm7's built-in order), how
                                      many people have a menu of their own, and when "Undo last save" closes
  PUT  /api/admin/me-menu             {role, saved, code}: saves the role's default (`saved: null` = back to Nm7's
                                      original); the version before is kept for "Undo last save"
  POST /api/admin/me-menu/undo        {role, code}: puts back the version before the last save, within 7 days
  POST /api/admin/me-menu/apply-all   {role, confirm: true, code}: clears every saved menu of that role, so everyone
                                      gets the default (the page asks "Are you sure?" first)

Owner only (admin role "owner", checked here, so a Custom role ticked for Settings can't change it), with two-step
login like every admin setting (app/admin/deps.py), and every change also needs the Owner's two-step code from their
authenticator app (claim_totp: each code works once). Every change is in the audit log: the whole menu before and
after, plus one entry per rename, add, remove and "Move to section" with its old and new value
(me_menu.menu_changes). Which menu a person sees: their own saved menu (its order and hiding, with Admin's names,
sections and items) > this default > Nm7's built-in order (lib/meMenu.js mergeMenu). The default is menu content
only, no personal data; its rules are in app/simple/me_menu.py (AdminMenu). The admin console's own menu is not
part of this.
"""

from datetime import timedelta
from typing import Any, Literal

from fastapi import APIRouter, Request
from pydantic import Field

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.admin_service import claim_totp
from app.auth.deps import Auth
from app.auth.sessions import client_ip
from app.core.db import DB, SETTINGS, USERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.simple.me_menu import UNDO_DAYS, AdminMenuIn, menu_changes, menu_today, undo_open
from app.site import SITE, get_site, save_site

admin = APIRouter(prefix="/api/admin/me-menu", tags=["easy dashboard"])

Role = Literal["seeker", "student"]
ROLES: tuple[Role, ...] = ("seeker", "student")
MAX_CHANGE_ENTRIES = 100  # audit entries per save (a save holds far fewer changes)


def owner_only(auth: Auth) -> None:
    if auth.user.admin_role != "owner":
        raise ApiError(403, "owner_only", "Only the Owner can change the dashboard menu.")


async def check_code(db, auth: Auth, code: str) -> None:
    """The Owner's two-step code, for every change (the same check as two-step login; a code works once)."""
    if not auth.user.totp_secret_enc:
        raise ApiError(403, "two_step_not_set_up", "Set up two-step login first.")
    if not code.strip():
        raise ApiError(403, "code_needed", "Enter your two-step code to save.")
    if not await claim_totp(db, auth.user, code.strip()):
        raise ApiError(403, "code_wrong", "That two-step code is not right, or was already used. Try the next one.")


async def previous(db) -> dict[str, Any]:
    """The version before each role's last save: {role: {menu, at, by}} (kept for "Undo last save")."""
    doc = await db[SETTINGS].find_one({"_id": SITE}, {"me_menu_prev": 1}) or {}
    prev = doc.get("me_menu_prev")
    return prev if isinstance(prev, dict) else {}


async def admin_out(db) -> dict[str, Any]:
    site = await get_site(db)
    prev = await previous(db)
    undo: dict[str, Any] = {}
    for r in ROLES:
        p = prev.get(r)
        at = p.get("at") if isinstance(p, dict) else None
        undo[r] = (
            {"at": at.isoformat(), "until": (at + timedelta(days=UNDO_DAYS)).isoformat()} if undo_open(at) else None
        )
    return {
        "default": site["me_menu"],
        "customised": {r: await db[USERS].count_documents({f"simple.menu.{r}": {"$exists": True}}) for r in ROLES},
        "undo": undo,
        "today": menu_today().isoformat(),  # the "New" tags count by the server's date
    }


async def log_changes(db, auth: Auth, request: Request, role: str, action: str, before, after, extra=None) -> None:
    ip = client_ip(request)
    target = f"me_menu.{role}"
    data = {"role": role, "reset": after is None, "from": before, "to": after, **(extra or {})}
    await audit(db, auth.user.id, action, target=target, data=data, ip=ip)
    for c in menu_changes(before, after, role)[:MAX_CHANGE_ENTRIES]:
        await audit(db, auth.user.id, "me_menu.change", target=target, data={"role": role, "via": action, **c}, ip=ip)


@admin.get("")
async def overview(db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
    owner_only(auth)
    return await admin_out(db)


@admin.put("")
async def put_default(body: AdminMenuIn, request: Request, db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
    owner_only(auth)
    await check_code(db, auth, body.code)
    before = (await get_site(db))["me_menu"][body.role]
    new = body.saved.stored() if body.saved is not None else None
    if new != before:
        prev = {"menu": before, "at": now(), "by": auth.user.id}
        await save_site(db, {f"me_menu.{body.role}": new, f"me_menu_prev.{body.role}": prev})
        await log_changes(db, auth, request, body.role, "me_menu.default", before, new)
    return await admin_out(db)


class UndoIn(CamelModel):
    role: Role
    code: str = Field("", max_length=12)


@admin.post("/undo")
async def undo_last(body: UndoIn, request: Request, db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
    """Puts back the version before the last save (one step; the undone version is not kept)."""
    owner_only(auth)
    prev = (await previous(db)).get(body.role)
    if not isinstance(prev, dict) or not undo_open(prev.get("at")):
        raise ApiError(409, "nothing_to_undo", f"There is no save from the last {UNDO_DAYS} days to undo.")
    await check_code(db, auth, body.code)
    before = (await get_site(db))["me_menu"][body.role]
    back = prev.get("menu") if isinstance(prev.get("menu"), dict) else None
    await db[SETTINGS].update_one(
        {"_id": SITE},
        {"$set": {f"me_menu.{body.role}": back}, "$unset": {f"me_menu_prev.{body.role}": ""}},
        upsert=True,
    )
    await log_changes(db, auth, request, body.role, "me_menu.undo", before, back, {"saved_at": prev["at"].isoformat()})
    return await admin_out(db)


class ApplyAllIn(CamelModel):
    role: Role
    confirm: Literal[True]  # the page's inline "Are you sure?"
    code: str = Field("", max_length=12)


@admin.post("/apply-all")
async def apply_all(body: ApplyAllIn, request: Request, db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
    owner_only(auth)
    await check_code(db, auth, body.code)
    key = f"simple.menu.{body.role}"
    r = await db[USERS].update_many({key: {"$exists": True}}, {"$unset": {key: ""}})
    await audit(
        db,
        auth.user.id,
        "me_menu.apply_all",
        target=f"me_menu.{body.role}",
        data={"role": body.role, "cleared": r.modified_count},
        ip=client_ip(request),
    )
    return {**await admin_out(db), "cleared": r.modified_count}
