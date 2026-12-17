"""Admin → Demo college (Plan DEMO-READY, D3): what the demo college holds now, for the Demo college page and the
10-minute demo script page. Read only; admins who may open Organizations.

  GET /api/admin/demo-college   {exists, orgId, name, resetAt, counts, students, featuredId, test, drive, plans}

The buttons on those pages use endpoints that were already there or sit with the views:
  POST /api/admin/demo-org              Reset: deletes and rebuilds the demo data (fixed seed; audit log
                                        "demo_org_reset"); only demo records are touched (app/orgs/demo.py)
  POST /api/admin/views/demo {view, userId?}   Open demo (college view / student view), read-only (app/admin/views.py)

`plans` are the college plans as Admin → Plans has them now (the demo script's price step shows them and links to
the public plans table on /for-orgs); nothing here makes up a price.
"""

from typing import Any

from fastapi import APIRouter

from app.billing.plans import get_plans
from app.college import readiness_rules as RR
from app.core.db import (
    DB,
    HIRING_DRIVES,
    MEMBERSHIPS,
    ORGANIZATIONS,
    READINESS_DAYS,
    TEST_HALL_ATTEMPTS,
    TEST_HALL_TESTS,
    USERS,
)
from app.me.service import ms
from app.orgs import demo
from app.orgs import demo_story as S
from app.orgs.scope import AdminScope

router = APIRouter(prefix="/api/admin/demo-college", tags=["organizations"])
COLLEGE_PLANS = ("free", "drive", "campus")


def _plan(pid: str, p: dict[str, Any]) -> dict[str, Any]:
    return {"id": pid, "name": p.get("name") or pid, "blurb": p.get("blurb") or "", "price": p.get("price"),
            "periodDays": p.get("period_days"), "periodMonths": p.get("period_months"),
            "onSale": bool(p.get("on_sale", True))}  # fmt: skip


@router.get("")
async def status(db: DB, _: AdminScope) -> dict[str, Any]:
    plans = await get_plans(db)
    out: dict[str, Any] = {
        "exists": False,
        "orgId": demo.ORG_ID,
        "name": demo.ORG_NAME,
        "featuredId": S.FEATURED_ID,
        "plans": [_plan(k, plans[k]) for k in COLLEGE_PLANS if k in plans],
        "students": [],
        "counts": {},
        "test": None,
        "drive": None,
        "resetAt": None,
    }
    o = await db[ORGANIZATIONS].find_one({"_id": demo.ORG_ID, "demo": True})
    if not o:
        return out
    members = await db[MEMBERSHIPS].find({"org_id": demo.ORG_ID, "left_at": None}).to_list(500)
    uids = [m["user_id"] for m in members]
    names = {u["_id"]: u.get("name") or "" async for u in db[USERS].find({"_id": {"$in": uids}, "demo": True})}
    latest: dict[str, dict[str, Any]] = {}
    async for d in db[READINESS_DAYS].find({"user_id": {"$in": uids}}, {"user_id": 1, "day": 1, "overall": 1}):
        if d["user_id"] not in latest or d["day"] > latest[d["user_id"]]["day"]:
            latest[d["user_id"]] = d
    students = []
    for m in members:
        if m["user_id"] not in names:
            continue  # only the demo's own made-up people are ever listed
        score = (latest.get(m["user_id"]) or {}).get("overall")
        students.append({"id": m["user_id"], "name": names[m["user_id"]],
                         "dept": (m.get("field_values") or {}).get("branch", ""), "overall": score,
                         "band": RR.band(score)[0], "featured": m["user_id"] == S.FEATURED_ID})  # fmt: skip
    students.sort(key=lambda s: (not s["featured"], s["dept"], s["name"]))
    t = await db[TEST_HALL_TESTS].find_one({"_id": S.TEST_ID, "org_id": demo.ORG_ID}, {"name": 1})
    d = await db[HIRING_DRIVES].find_one({"_id": S.DRIVE_ID, "org_id": demo.ORG_ID}, {"company": 1})
    taken = await db[TEST_HALL_ATTEMPTS].count_documents({"test_id": S.TEST_ID, "status": "submitted"})
    out.update(
        exists=True,
        name=o.get("name") or demo.ORG_NAME,
        resetAt=ms(o.get("created_at")),
        students=students,
        counts={"students": len(students), "groups": len(demo.GROUPS), "testTaken": taken},
        test={"id": t["_id"], "name": t["name"]} if t else None,
        drive={"id": d["_id"], "company": d["company"]} if d else None,
    )
    return out
