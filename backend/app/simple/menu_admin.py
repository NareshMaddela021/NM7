"""Admin > Setup > Dashboard menu: the site's default /me dashboard menu per role (job seekers, students).

  GET  /api/admin/me-menu             {default: {seeker, student}, customised: {seeker, student}}: Admin's default per
                                      role (None = Nm7's built-in order) and how many people have a menu of their own
  PUT  /api/admin/me-menu             {role, saved}: saves the role's default (`saved: null` = back to Nm7's original)
  POST /api/admin/me-menu/apply-all   {role, confirm: true}: clears every saved menu of that role, so everyone gets
                                      the default (the page asks "Are you sure?" first)

Owner admins ("settings"), with two-step login like every admin setting (app/admin/deps.py); every change is in the
audit log. Which menu a person sees: their own saved menu > this default > Nm7's built-in order (lib/meMenu.js). The
default is menu order only (site settings `me_menu.<role>`), no personal data; it uses the same checks as a person's
own menu (app/simple/me_menu.py).
"""

from typing import Any, Literal

from fastapi import APIRouter, Request

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.sessions import client_ip
from app.core.db import DB, USERS
from app.core.schemas import CamelModel
from app.simple.me_menu import MenuIn
from app.site import get_site, save_site

admin = APIRouter(prefix="/api/admin/me-menu", tags=["easy dashboard"])

Role = Literal["seeker", "student"]
ROLES: tuple[Role, ...] = ("seeker", "student")


async def admin_out(db) -> dict[str, Any]:
    site = await get_site(db)
    return {
        "default": site["me_menu"],
        "customised": {r: await db[USERS].count_documents({f"simple.menu.{r}": {"$exists": True}}) for r in ROLES},
    }


@admin.get("")
async def overview(db: DB, _: AdminAuth("settings")) -> dict[str, Any]:
    return await admin_out(db)


@admin.put("")
async def put_default(body: MenuIn, request: Request, db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
    before = (await get_site(db))["me_menu"][body.role]
    new = body.saved.stored() if body.saved is not None else None
    if new != before:
        await save_site(db, {f"me_menu.{body.role}": new})
        await audit(
            db,
            auth.user.id,
            "me_menu.default",
            target=f"me_menu.{body.role}",
            data={"role": body.role, "reset": new is None, "from": before, "to": new},
            ip=client_ip(request),
        )
    return await admin_out(db)


class ApplyAllIn(CamelModel):
    role: Role
    confirm: Literal[True]  # the page's inline "Are you sure?"


@admin.post("/apply-all")
async def apply_all(body: ApplyAllIn, request: Request, db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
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
