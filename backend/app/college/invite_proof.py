"""Joined through a college's bulk invite (PR IV): the read-time view of a membership's `college`.

A student who joined with the personal link a college emailed to their own address from its student list
(app/college/bulk_invite.py) is verified by the college's list, and the list's department and batch are their branch
and year of passing unless they gave their own. Joins from now on store that on the membership (`college`, method
"invite"); memberships that joined through an invite before that get the same view here, from the stored invite
record (status "joined", with the membership and the account it joined), so nothing has to be migrated.

Every place that reads `college` for a verified check, a board, a count or a branch / year goes through
`apply_invites` (or `invited_membership_ids` to find them in a database query), so the one rule
(app/college/joinrules.is_verified / with_invite) holds everywhere.
"""

from typing import Any

from app.college import joinrules as J
from app.core.db import STUDENT_INVITES
from app.core.time import IST, now

CHUNK = 500
PROJ = {"membership_id": 1, "user_id": 1, "department": 1, "batch": 1, "joined_at": 1}


def _needs(m: dict[str, Any]) -> bool:
    c = m.get("college") or {}
    return not (J.is_verified(c) and c.get("branch") and c.get("year"))


async def joined_invites(db, memberships: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """{membership id: the joined invite it came through} (only the invite's own account and membership count)."""
    want = {m["_id"]: m.get("user_id") for m in memberships if m.get("_id") and _needs(m)}
    out: dict[str, dict[str, Any]] = {}
    ids = list(want)
    for i in range(0, len(ids), CHUNK):
        q = {"membership_id": {"$in": ids[i : i + CHUNK]}, "status": "joined"}
        async for inv in db[STUDENT_INVITES].find(q, PROJ):
            mid = inv.get("membership_id")
            if mid in want and (want[mid] is None or inv.get("user_id") == want[mid]):
                out.setdefault(mid, inv)
    return out


async def apply_invites(db, memberships: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The memberships with `college` as read (copies where it changes; the stored documents are never written)."""
    found = await joined_invites(db, memberships)
    if not found:
        return memberships
    year = now().astimezone(IST).year
    return [{**m, "college": J.with_invite(m.get("college"), found[m["_id"]], year)} if m["_id"] in found else m
            for m in memberships]  # fmt: skip


async def invited_membership_ids(db, org_id: str | None = None) -> list[str]:
    """Memberships that joined through a bulk invite (of one college, or every college): for database queries that
    pick verified members, next to `college.status`."""
    q: dict[str, Any] = {"status": "joined", "membership_id": {"$ne": None}}
    if org_id:
        q["org_id"] = org_id
    return [d["membership_id"] async for d in db[STUDENT_INVITES].find(q, {"membership_id": 1})]


def verified_query(invited: list[str]) -> dict[str, Any]:
    """A memberships query part: verified as stored, or joined through a bulk invite."""
    if not invited:
        return {"college.status": J.VERIFIED}
    return {"$or": [{"college.status": J.VERIFIED}, {"_id": {"$in": invited}}]}
