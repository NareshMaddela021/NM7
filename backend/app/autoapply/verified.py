"""Auto Apply 2.0 and the 10-minute check's Verified tag (app/hire/vetting/quick.py).

The person's own choice, OFF by default: Auto Apply 2.0 → Rules → "Add my Verified tag" (auto_apply.add_verified).
Ticking it is the same consent as ticking "Add my Verified tag" on one application, given for every Auto Apply
application to a job that matches one of their 10-minute checks. Then each channel the 2.0 engine sends carries the
tag (role, score, date and the verification link /verified/<token>, quick.letter_line):

  - an application on Nm7 (and the company's hiring system it goes on to): the tag snapshot on the application
    (`verified_tag`, the same field as the apply step's tick), which the company's applicant view shows; the partner
    gets one line in its cover note (app/autoapply/ats);
  - an email application: one line in the letter (app/autoapply/emailing.application_letter);
  - the company's own simple form: one line in the cover letter box (app/autoapply/forms, Facts.cover);
  - the apply kit / one-tap kit: one line in the cover note to copy (app/autoapply/onetap.kit), and the snapshot on
    the tracker's application once the person marks it applied.

Never when it is not ticked, never for a job that matches none of their checks, and never when the tag is not current:
ended (90 days), waiting for a person (review) or held. A partner delivery that goes out later checks again
(still_valid). Nothing new is stored about the person beyond the switch itself (with its time, in the audit log).

  GET /api/me/auto-apply/v2/verified-tag     {on, tags: [the person's tags, quick.tag_out]}
  PUT /api/me/auto-apply/v2/verified-tag     {on}
"""

from datetime import datetime
from typing import Any

from app.core.db import USERS
from app.core.time import now
from app.hire.vetting import quick


async def _auto_apply(db, u: dict[str, Any]) -> dict[str, Any]:
    if "auto_apply" in u:
        return u.get("auto_apply") or {}
    got = await db[USERS].find_one({"_id": u["_id"]}, {"auto_apply.add_verified": 1}) or {}
    return got.get("auto_apply") or {}


async def opted_in(db, u: dict[str, Any]) -> bool:
    return (await _auto_apply(db, u)).get("add_verified") is True


async def tag_for(db, u: dict[str, Any], j: dict[str, Any], t: datetime | None = None) -> dict[str, Any] | None:
    """The tag snapshot to attach to this Auto Apply application, or None (not ticked, no matching check, or the tag
    is not current)."""
    if not u or not j or not await opted_in(db, u):
        return None
    snap = await quick.for_application(db, u["_id"], j, t or now())
    return {**snap, "via": "auto_apply"} if snap else None


async def still_valid(db, uid: str, snap: dict[str, Any] | None) -> bool:
    """A snapshot made earlier still stands: the same tag (token), still verified and not ended."""
    if not snap or not snap.get("test"):
        return False
    tag = await quick.current(db, uid, snap["test"])
    return bool(tag and tag.get("token") == snap.get("token"))


def line(snap: dict[str, Any] | None) -> str:
    """The one line for a letter, a cover note or a form ("" without a tag)."""
    return quick.letter_line(snap) if snap else ""


async def line_for(db, u: dict[str, Any], j: dict[str, Any]) -> str:
    return line(await tag_for(db, u, j))


async def status(db, uid: str) -> dict[str, Any]:
    from app.core.db import VETTING_QUICK

    u = await db[USERS].find_one({"_id": uid}, {"auto_apply.add_verified": 1}) or {}
    tags = [quick.tag_out(t) async for t in db[VETTING_QUICK].find({"user_id": uid}).limit(10)]
    return {"on": (u.get("auto_apply") or {}).get("add_verified") is True, "tags": [t for t in tags if t]}
