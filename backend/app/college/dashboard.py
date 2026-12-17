"""The college Dashboard's readiness parts (Plan C, C2): key numbers, the department x skill grid, the ready bar and
the 8-week trend, for Org > Dashboard. The rules are in app/college/dashboard_rules.py.

  GET /api/org/{org_id}/readiness/dashboard?group=&batch=&dept=
      group: one group id (the existing "Showing" picker; outside the viewer's groups: 404), batch: passing year,
      dept: department (branch). Every part follows all three.

Who may look (server-side, every request): staff of this college or institute through the Scope (app/orgs/scope.py;
anyone else, and any other kind of organization, gets 404). Every plan (no plan switch), every staff role (only
numbers for groups of students, like the Dashboard's tiles). A coordinator limited to some groups sees only those.

Who is counted: only the students readiness.consenting_students returns (active, agreed to share, not rejected,
account not disabled; one per person): students who stopped sharing or left never count. Read only: snapshots
(readiness_days) and the points ledger (points_days) of those students; nothing is stored, nothing is logged.
"""

from typing import Any

from fastapi import APIRouter, Query

from app.billing.subscription import limits_of
from app.college import dashboard_rules as D
from app.college import readiness as RD
from app.college.common import scoped_groups
from app.core.db import DB, ORGANIZATIONS, POINTS_DAYS
from app.core.time import now
from app.orgs.scope import NOT_FOUND, OrgScope, Scope
from app.seek import points_rules as P

staff = APIRouter(prefix="/api/org/{org_id}/readiness", tags=["org-college"])

COLLEGE_TYPES = ("college", "institute")
CHUNK = 1000


async def _org(db, scope: Scope) -> dict[str, Any]:
    o = await db[ORGANIZATIONS].find_one({"_id": scope.org_id})
    if not o or o.get("type") not in COLLEGE_TYPES:
        raise NOT_FOUND
    return o


async def live_days(db, uids: list[str], start: str, today: str) -> dict[str, dict[str, int]]:
    """{uid: {day: points}} of the days start..today with a practice activity (only uids from consenting_students)."""
    out: dict[str, dict[str, int]] = {}
    for i in range(0, len(uids), CHUNK):
        q = {"user_id": {"$in": uids[i : i + CHUNK]}, "day": {"$gte": start, "$lte": today}, "count": {"$gt": 0}}
        async for d in db[POINTS_DAYS].find(q, {"user_id": 1, "day": 1, "points": 1}):
            out.setdefault(d["user_id"], {})[d["day"]] = int(d.get("points") or 0)
    return out


@staff.get("/dashboard")
async def dashboard(
    db: DB,
    scope: OrgScope,
    group: str | None = Query(None, max_length=64),
    batch: int | None = Query(None, ge=1990, le=2100),
    dept: str = Query("", max_length=80),
) -> dict[str, Any]:
    o = await _org(db, scope)
    group_ids = [group] if group else None
    everyone = await RD.consenting_students(db, scope, group_ids)  # the only door to students; other groups: 404
    people = D.apply_filters(everyone, batch, dept)
    uids = [p["user_id"] for p in people]
    today = P.ist_day(now())
    snaps = await RD.latest_snapshots(db, uids, today)
    history = await RD.snapshots_between(db, uids, P.shift(today, -7 * D.TREND_WEEKS), today)
    live = await live_days(db, uids, min(P.monday(today), P.shift(today, -D.INACTIVE_DAYS)), today)
    from app.college import course_assign as CA

    behind = await CA.behind_map(db, scope.org_id, uids, today)  # PR L4: behind on a course counts as at risk
    return {
        "today": today,
        "filters": {"group": group, "batch": batch, "dept": " ".join(dept.split()) or None},
        "options": {
            "groups": [{"id": g["_id"], "name": g["name"]} for g in await scoped_groups(db, scope)],
            **D.options(everyone),
        },  # fmt: skip
        **D.dashboard(people, snaps, history, live, today, limits_of(o)["members"], behind),
        "rules": D.rules(),
    }
