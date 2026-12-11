"""College sign-up (PR CL): the extra details /college/signup collects when a placement office starts its college.

The college itself is made by the existing "Start free" API (POST /api/me/orgs, app/billing/router.py): the page
sends these details with it as `college`. What is stored, and where:

- on the Owner's staff row (org_staff): `role_title` (Training and placement officer, Principal / director, ...)
  and `contact_mobile` (+91, 10 digits starting 6-9; saved, NOT verified; no SMS is sent);
- on the organization: `final_year_band` (how many final-year students, as a band), `terms_accepted`
  ({version, at, user_id}: the Terms for companies and colleges, ticked on the page, never pre-ticked) and, when the
  Owner's confirmed email is on an academic domain (.ac.in / .edu.in), `academic_domain` ({domain, at, user_id}).
  Nm7 has no Verified college badge yet: the domain is only recorded so the college can be badged later. It is NOT
  added to the college's student email domains (an address on a domain is not proof of running the college).

DPDP: the retention type "college_signup" below (cleared a year after the person leaves the college team, or with
the account), `export` for Download my data and `erase` for account deletion. The privacy page names them.
"""

from datetime import timedelta
from typing import Any, Literal

from pydantic import Field

from app.companies.checks import email_domain, registrable
from app.core.errors import ApiError
from app.core.phone import national
from app.core.schemas import CamelModel

# The "Last updated" date of the Terms for companies and colleges the person agreed to (frontend lib/legal.js
# LEGAL_UPDATED). Change it when those terms change, so each acceptance records which version it was.
COMPANY_TERMS_VERSION = "2026-12-08"

RoleTitle = Literal["tpo", "principal", "hod", "faculty", "other"]
FinalYearBand = Literal["up_to_50", "50_500", "500_3000", "3000_plus"]
ROLE_TITLES = {
    "tpo": "Training and placement officer",
    "principal": "Principal / director",
    "hod": "Department head",
    "faculty": "Faculty coordinator",
    "other": "Other",
}
BANDS = {"up_to_50": "Up to 50", "50_500": "50-500", "500_3000": "500-3,000", "3000_plus": "3,000+"}
ACADEMIC_SUFFIXES = ("ac.in", "edu.in")
SIGNUP_IP_RULES = [(10, timedelta(days=1))]  # colleges started from one caller address a day
STAFF_FIELDS = {"role_title": "", "contact_mobile": ""}


class CollegeSignupIn(CamelModel):
    role_title: RoleTitle
    mobile: str = Field(max_length=20)
    final_year_band: FinalYearBand
    terms_accepted: bool = False


def clean_mobile(raw: str) -> str:
    """+91 and 10 digits starting 6-9, as E.164 ("+919876543210"); a 400 otherwise. Saved, never verified."""
    d = national(raw)
    if not d:
        raise ApiError(400, "invalid_phone", "Enter a 10-digit mobile number starting with 6, 7, 8 or 9.")
    return f"+91{d}"


def academic_domain(email: str) -> str | None:
    """jntua.ac.in for registrar@cse.jntua.ac.in; None for any other address (gmail.com, college.edu, a bare ac.in)."""
    d = email_domain(email)
    if not any(d.endswith("." + s) for s in ACADEMIC_SUFFIXES):
        return None
    reg = registrable(d)
    return None if reg in ACADEMIC_SUFFIXES else reg


def check(body: CollegeSignupIn) -> str:
    """The page's rules again on the server: the terms box ticked and a valid mobile. Returns the E.164 mobile."""
    if not body.terms_accepted:
        raise ApiError(400, "terms_required", "Please agree to the Terms for companies and colleges.")
    return clean_mobile(body.mobile)


def org_fields(body: CollegeSignupIn, user: Any, t: Any) -> dict[str, Any]:
    """What the organization keeps from the sign-up (the email must be confirmed for the academic domain)."""
    out: dict[str, Any] = {
        "final_year_band": body.final_year_band,
        "terms_accepted": {"version": COMPANY_TERMS_VERSION, "at": t, "user_id": user.id},
        "signup_source": "college_signup",
    }
    dom = academic_domain(user.email) if user.email_verified_at else None
    if dom:
        out["academic_domain"] = {"domain": dom, "at": t, "user_id": user.id}
    return out


def staff_fields(body: CollegeSignupIn, mobile: str) -> dict[str, Any]:
    return {"role_title": body.role_title, "contact_mobile": mobile}


# ---------- DPDP ----------
async def export(db, uid: str) -> dict[str, Any]:
    """Download my data: my role title and contact mobile on each college team, and what the colleges I started
    recorded about my sign-up (final-year students band, the terms I accepted, the academic domain)."""
    from app.core.db import ORG_STAFF, ORGANIZATIONS
    from app.me.service import ms

    rows = (
        await db[ORG_STAFF]
        .find(
            {"user_id": uid, "$or": [{k: {"$exists": True}} for k in STAFF_FIELDS]},
            {"org_id": 1, "role": 1, "role_title": 1, "contact_mobile": 1},
        )
        .to_list(None)
    )
    orgs = (
        await db[ORGANIZATIONS]
        .find(
            {
                "$or": [
                    {"_id": {"$in": [r["org_id"] for r in rows]}},
                    {"terms_accepted.user_id": uid},
                    {"academic_domain.user_id": uid},
                ]
            },  # fmt: skip
            {"name": 1, "final_year_band": 1, "terms_accepted": 1, "academic_domain": 1},
        )
        .to_list(None)
    )
    names = {o["_id"]: o.get("name") or "" for o in orgs}
    staff = [
        {
            "college": names.get(r["org_id"], ""),
            "role": r.get("role"),
            "roleTitle": ROLE_TITLES.get(r.get("role_title") or "", r.get("role_title") or ""),
            "contactMobile": r.get("contact_mobile") or "",
        }
        for r in rows
    ]
    colleges = []
    for o in orgs:
        ta = o.get("terms_accepted") or {}
        ad = o.get("academic_domain") or {}
        item: dict[str, Any] = {"college": o.get("name") or ""}
        if o.get("final_year_band"):
            item["finalYearStudents"] = BANDS.get(o["final_year_band"], o["final_year_band"])
        if ta.get("user_id") == uid:
            item["termsAccepted"] = {"version": ta.get("version"), "at": ms(ta.get("at"))}
        if ad.get("user_id") == uid:
            item["academicDomain"] = {"domain": ad.get("domain"), "at": ms(ad.get("at"))}
        colleges.append(item)
    return {"staff": staff, "colleges": colleges}


async def erase(db, uid: str) -> int:
    """Account erase: my role title and contact mobile go from every college team; the colleges keep the band and
    the version and time the terms were accepted (the college's own record), but no longer point to me."""
    from app.core.db import ORG_STAFF, ORGANIZATIONS

    n = (await db[ORG_STAFF].update_many({"user_id": uid}, {"$unset": STAFF_FIELDS})).modified_count
    await db[ORGANIZATIONS].update_many({"terms_accepted.user_id": uid}, {"$set": {"terms_accepted.user_id": None}})
    await db[ORGANIZATIONS].update_many({"academic_domain.user_id": uid}, {"$set": {"academic_domain.user_id": None}})
    return n


async def _clean_removed(db, cutoff: Any, cap: int) -> int:
    """Left the college team: the role title and contact mobile are cleared a while after removal."""
    from app.core.db import ORG_STAFF

    q = {"status": "removed", "removed_at": {"$lt": cutoff},
         "$or": [{k: {"$exists": True}} for k in STAFF_FIELDS]}  # fmt: skip
    ids = [d["_id"] async for d in db[ORG_STAFF].find(q, {"_id": 1}).limit(cap)]
    if not ids:
        return 0
    return (await db[ORG_STAFF].update_many({"_id": {"$in": ids}}, {"$unset": STAFF_FIELDS})).modified_count


def _register() -> None:
    from app.trust import retention as RT

    RT.register(
        RT.DataType(
            "college_signup",
            "College sign-up details (your role title and contact mobile; the college's final-year students band "
            "and Terms acceptance)",
            365,
            30,
            1095,
            clean=_clean_removed,
            erase=erase,
            note="Kept while you help run the college; cleared by the daily job a year after you leave its team, "
            "or with the account",
        )
    )


_register()
