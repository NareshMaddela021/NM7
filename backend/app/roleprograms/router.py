"""Role programs (Learning > Programs): one program per role bundles every course the role needs, bought once.

  GET  /api/me/role-programs              every visible program with my path (app/roleprograms/rules.py path()),
                                          its offer (price, buyable, owned) and the role certificate
                                          -> {programs: [...], paymentsOn}
  GET  /api/admin/role-programs           Admin > Practice > Programs ("settings" access): per program its price in
                                          rupees (None: not set), fresher pay, visible, buyers
  PUT  /api/admin/role-programs/{id}      {price: rupees | null, pay: text | null (null: the file's default),
                                          visible} -> the program's row; audit logged ("role_program.update")

Every nm7 course is free today and stays on its own: the path order is guidance on the program page only and no
course page is locked. Buying a program is an order of plan "program:<id>" (POST /api/orders; app/orders/service.py
prices it with program_items(), from Admin's price only, and it completes at once when paid, like a self-serve plan).
The program is owned while such an order is paid and not refunded or cancelled. While the price is not set, the
program is hidden, or payments are off (app/wapay/settings.payment_mode: also off while pricing is hidden) nothing can
be bought: the page shows "Price coming soon". No Auto Apply anything in programs.

The role certificate: when certificate_ready (every required built course with its course certificate, and the
capstone done) it is stored in course_certificates under course "program:<id>" with a verify code (the same records
and /verify/<code> page as course certificates), and app/lessons/router.certificates_of lists it for the Job Profile.
No capstone exists yet (capstone_done is always False), so none can be issued today.
"""

from typing import Any

from fastapi import APIRouter, Request
from pydantic import Field
from pymongo.errors import DuplicateKeyError

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.deps import CustomerAuth
from app.auth.sessions import client_ip
from app.core.db import COURSE_CERTIFICATES, DB, ORDERS, SETTINGS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.roleprograms import rules as R

me = APIRouter(prefix="/api/me/role-programs", tags=["job seekers"])
admin = APIRouter(prefix="/api/admin/role-programs", tags=["admin-role-programs"])

SETTINGS_ID = "role_programs"  # settings doc: {programs: {id: {price (paise) | None, pay | None, visible}}}
LOST = ("refunded", "cancelled")
MAX_PRICE = 100_000  # rupees
PAY_LEN = 40


# ---------- Admin's settings ----------


async def stored(db) -> dict[str, dict[str, Any]]:
    doc = await db[SETTINGS].find_one({"_id": SETTINGS_ID}) or {}
    return doc.get("programs") or {}


def setting_of(saved: dict[str, dict[str, Any]], p: dict[str, Any]) -> dict[str, Any]:
    """{price (paise) | None, pay (shown), payDefault, visible} for one program (defaults: no price, the file's pay,
    visible)."""
    s = saved.get(p["id"]) or {}
    price = s.get("price")
    return {"price": int(price) if isinstance(price, int) and price > 0 else None, "pay": s.get("pay") or p["pay"],
            "payDefault": p["pay"], "visible": s.get("visible", True) is not False}  # fmt: skip


async def program_items(db, plan: str) -> list[tuple[str, str, str, int]]:
    """The order lines of a program plan, priced only from Admin's settings (app/orders/service.build_order)."""
    pid = R.program_of_plan(plan)
    if not pid:
        raise ApiError(400, "unknown_plan", "Pick one of the plans.")
    p = R.program(pid)
    s = setting_of(await stored(db), p)
    if not s["visible"] or not s["price"]:
        raise ApiError(409, "not_on_sale", "This program's price isn't set yet.")
    return [("plan", plan, f"{p['name']} program", s["price"])]


# ---------- ownership ----------


async def owned(db, uid: str) -> set[str]:
    """The programs this account owns: an order of plan "program:<id>" paid and not refunded or cancelled (checked
    against the order itself, so a refund takes it away at once)."""
    q = {"customer_id": uid, "kind": {"$ne": "org"}, "plan": {"$regex": f"^{R.PLAN_PREFIX}"},
         "paid_at": {"$ne": None}, "status": {"$nin": list(LOST)}}  # fmt: skip
    return {pid for o in await db[ORDERS].find(q, {"plan": 1}).to_list(200) if (pid := R.program_of_plan(o["plan"]))}


async def owns(db, uid: str, pid: str) -> bool:
    return pid in await owned(db, uid)


# ---------- the role certificate ----------


async def capstone_done(db, uid: str, pid: str) -> bool:
    """The program's capstone is done. No capstone is built yet, so never (tests set it to see the rule work)."""
    return False


async def program_certs(db, uid: str) -> dict[str, dict[str, Any]]:
    """{program id: its stored certificate} for this account."""
    q = {"user_id": uid, "course": {"$regex": f"^{R.PLAN_PREFIX}"}}
    return {d["course"][len(R.PLAN_PREFIX) :]: d async for d in db[COURSE_CERTIFICATES].find(q)}


async def issue(db, uid: str, pid: str) -> dict[str, Any]:
    """Stores the role certificate once (a verify code like a course certificate's)."""
    from app.lessons import exams as EX

    course = R.plan_of(pid)
    have = await db[COURSE_CERTIFICATES].find_one({"user_id": uid, "course": course})
    if have:
        return have
    t = now()
    for _ in range(5):
        doc = {"_id": EX.new_code(), "user_id": uid, "course": course, "kind": "program", "issued_at": t,
               "created_at": t}  # fmt: skip
        try:
            await db[COURSE_CERTIFICATES].insert_one(doc)
            return doc
        except DuplicateKeyError:
            have = await db[COURSE_CERTIFICATES].find_one({"user_id": uid, "course": course})
            if have:
                return have
    raise ApiError(503, "try_again", "Please try again.")


def cert_view(p: dict[str, Any], doc: dict[str, Any] | None, req: dict[str, Any]) -> dict[str, Any]:
    from app.lessons import exam_rules
    from app.lessons import exams as EX
    from app.me.service import ms

    out = {"earned": bool(doc), "title": f"{p['name']} certificate", "passMark": exam_rules.PASS_MARK, **req,
           "capstone": bool(doc)}  # fmt: skip
    if doc:
        out.update({"code": doc["_id"], "verifyUrl": EX.verify_url(doc["_id"]), "at": ms(doc["issued_at"])})
    return out


# ---------- the student's view ----------


async def payments_on(db) -> bool:
    from app.wapay.settings import payment_mode

    return await payment_mode(db) == "razorpay"


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    from app.lessons import catalog as C
    from app.lessons.router import certificates_of, done_map

    uid = auth.user.id
    progress = C.progress(set(await done_map(db, uid)))
    certs = await certificates_of(db, uid)
    saved = await stored(db)
    mine_ = await owned(db, uid)
    issued = await program_certs(db, uid)
    on = await payments_on(db)
    built = R.built_courses()
    out = []
    for p in R.programs():
        s = setting_of(saved, p)
        if not s["visible"] and p["id"] not in mine_:
            continue
        doc = issued.get(p["id"])
        if not doc and R.certificate_ready(p, certs, await capstone_done(db, uid, p["id"]), built):
            doc = await issue(db, uid, p["id"])
        price = s["price"] if s["visible"] else None
        out.append({
            "id": p["id"], "name": p["name"], "line": p["line"], "does": p["does"], "skills": p["skills"],
            "pay": s["pay"], "price": price // 100 if price else None, "buyable": bool(price) and on,
            "owned": p["id"] in mine_, "firstCourse": R.first_course(p, built),
            **R.path(p, progress, certs, built),
            "certificate": cert_view(p, doc, R.requirement(p, certs, built)),
        })  # fmt: skip
    return {"programs": out, "paymentsOn": on}


# ---------- Admin ----------


@admin.get("")
async def overview(db: DB, _: AdminAuth("settings")) -> dict[str, Any]:
    saved = await stored(db)
    rows = []
    for p in R.programs():
        s = setting_of(saved, p)
        buyers = await db[ORDERS].count_documents({"plan": R.plan_of(p["id"]), "paid_at": {"$ne": None},
                                                   "status": {"$nin": list(LOST)}})  # fmt: skip
        rows.append({"id": p["id"], "name": p["name"], "courses": len(p["courses"]),
                     "price": s["price"] // 100 if s["price"] else None, "pay": s["pay"], "payDefault": s["payDefault"],
                     "visible": s["visible"], "buyers": buyers})  # fmt: skip
    return {"programs": rows, "paymentsOn": await payments_on(db)}


class ProgramIn(CamelModel):
    price: int | None = Field(default=None, ge=1, le=MAX_PRICE)  # rupees; None: not set (Price coming soon)
    pay: str | None = Field(default=None, max_length=PAY_LEN)  # None or "": the file's default
    visible: bool = True


@admin.put("/{pid}")
async def save(pid: str, body: ProgramIn, request: Request, db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
    p = R.program(pid) if R.ID.fullmatch(pid or "") else None
    if not p:
        raise ApiError(404, "not_found", "There is no such program.")
    pay = (body.pay or "").strip()
    if pay and any(x in pay.lower() for x in ("http", "www.", "://")):
        raise ApiError(400, "no_links", "The fresher pay can't hold a link.")
    was = setting_of(await stored(db), p)
    row = {"price": body.price * 100 if body.price else None, "pay": pay or None, "visible": body.visible}
    await db[SETTINGS].update_one({"_id": SETTINGS_ID}, {"$set": {f"programs.{pid}": row, "updated_at": now()}},
                                  upsert=True)  # fmt: skip
    await audit(db, auth.user.id, "role_program.update", target=pid,
                data={"price": row["price"], "pay": row["pay"], "visible": row["visible"],
                      "was_price": was["price"]}, ip=client_ip(request))  # fmt: skip
    s = setting_of(await stored(db), p)
    return {"id": pid, "name": p["name"], "price": s["price"] // 100 if s["price"] else None, "pay": s["pay"],
            "payDefault": s["payDefault"], "visible": s["visible"]}  # fmt: skip
