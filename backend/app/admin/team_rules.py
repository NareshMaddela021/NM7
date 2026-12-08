"""Team and access (PR U2): the pure rules, kept apart so they are tested without a database.

- `access_until_from_date`: the optional "access until" date -> the moment access ends (00:00 IST on that date).
- `access_ended`: checked on every admin request (app/auth/sessions.py) and by the automation pass.
- `role_issue`: a role, its Custom ticks and its end date are valid together (Owners have no end date).
- `last_owner_blocks`: there is always at least one active Owner.
- `invite_issue`: an invite link works once, for 48 hours.
"""

from collections.abc import Iterable
from datetime import date, datetime, time, timedelta
from typing import Any

from app.admin.roles import CUSTOM_SECTIONS, ROLES
from app.core.security import keyed_hash
from app.core.time import IST

INVITE_TTL = timedelta(hours=48)
INVITE_MAX_ATTEMPTS = 5  # wrong authenticator codes on one invite before it stops working
OWNER_CODE_RULES = [(5, timedelta(minutes=15))]  # the Owner's own code: wrong tries per Owner
LAST_ACCESS_DAYS = 3 * 366  # the furthest "access until" date allowed


def invite_hash(token: str) -> str:
    """The only form of an invite token that is stored (keyed with SECRET_KEY, its own purpose)."""
    return keyed_hash("admin-invite", token)


def access_until_from_date(value: str | None, today: date) -> datetime | None:
    """'YYYY-MM-DD' -> 00:00 IST on that date (access ends as the date starts). None/'' -> no end date.
    ValueError when it isn't a date, isn't after `today` (IST) or is more than about three years away."""
    if not value:
        return None
    d = date.fromisoformat(value)  # ValueError for anything else
    if d <= today:
        raise ValueError("Pick a date after today.")
    if d > today + timedelta(days=LAST_ACCESS_DAYS):
        raise ValueError("Pick a date within the next three years.")
    return datetime.combine(d, time(0, 0), tzinfo=IST)


def until_date(until: datetime | None) -> str | None:
    """The stored end -> the date people picked ('YYYY-MM-DD', IST)."""
    return until.astimezone(IST).date().isoformat() if until else None


def access_ended(until: datetime | None, at: datetime) -> bool:
    return until is not None and until <= at


def role_issue(role: str, sections: Iterable[str] | None, until: datetime | None) -> str | None:
    """None when the choice is valid, else a short reason. Custom needs at least one allowed tick (never Team and
    access); an Owner has no end date, so time alone can never leave the site without an Owner."""
    if role not in ROLES:
        return "Pick one of the roles."
    ticks = set(sections or ())
    if role == "custom":
        if not ticks:
            return "Tick at least one section for Custom."
        if not ticks <= set(CUSTOM_SECTIONS):
            return "Custom can’t include Team and access or unknown sections."
    if role == "owner" and until is not None:
        return "Owners have no end date. Pick another role for time-limited access."
    return None


def last_owner_blocks(
    member_id: str,
    member_role: str | None,
    active_owner_ids: Iterable[str],
    *,
    new_role: str | None = None,
    switching_off: bool = False,
    removing: bool = False,
) -> bool:
    """True when the change would leave no active Owner (remove, switch off or demote the last one)."""
    owners = set(active_owner_ids)
    if member_role != "owner" or member_id not in owners:
        return False
    losing = removing or switching_off or (new_role is not None and new_role != "owner")
    return losing and not (owners - {member_id})


def invite_issue(invite: dict[str, Any] | None, at: datetime) -> str | None:
    """None when the invite can still be used, else 'missing' / 'used' / 'expired' / 'locked'."""
    if not invite:
        return "missing"
    if invite.get("used_at") is not None:
        return "used"
    if invite["expires_at"] <= at:
        return "expired"
    if invite.get("attempts", 0) >= INVITE_MAX_ATTEMPTS:
        return "locked"
    return None


def member_status(doc: dict[str, Any], at: datetime) -> str:
    """What the Team and access page shows: invited (no password yet) / off / ended / active."""
    if doc.get("disabled_at") is not None:
        return "ended" if access_ended(doc.get("admin_access_until"), at) else "off"
    if access_ended(doc.get("admin_access_until"), at):
        return "ended"
    if not doc.get("password_hash") or not doc.get("totp_secret_enc"):
        return "invited"
    return "active"
