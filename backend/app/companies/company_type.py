"""Company-type tags on job cards (p2d): MNC, startup, staffing agency, listed. Shown only where the type is KNOWN,
never guessed from a name's look ("Solutions", "Consultancy") or from what a company says about itself in sign-up.

Where a type comes from, first match wins:
  1. Admin → Companies: `company_type` on a company account (a list of TYPES; unset = not known). Its jobs use it.
  2. SEED below: a short, hand-checked list of well-known companies, matched by the company name on the job
     (collected jobs and admin-posted jobs have no company account). Nothing else.
  3. Otherwise no tag.

The job search's "Exclude staffing agencies" (excludeStaffing=true) drops jobs whose company is a staffing agency by
the same two sources, in the database query (base_query), so counts and "nearby" jobs agree with the list.
"""

import re
from typing import Any

from app.core.db import COMPANIES

TYPES = ("mnc", "startup", "staffing", "listed")

# Sources: listed = traded on NSE/BSE or a major foreign exchange (nseindia.com, bseindia.com, the company's investor
# relations page); MNC = operates in many countries (the company's own site / annual report); staffing = a staffing or
# recruitment agency by its own description of its business; startup = a privately held young company that calls
# itself a startup. Checked November 2026. Add a company only with a source like these; when in doubt, leave it out.
SEED: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    # (names as they appear on jobs, tags)
    (("Tata Consultancy Services", "TCS"), ("mnc", "listed")),
    (("Infosys",), ("mnc", "listed")),
    (("Wipro",), ("mnc", "listed")),
    (("HCLTech", "HCL Technologies"), ("mnc", "listed")),
    (("Tech Mahindra",), ("mnc", "listed")),
    (("LTIMindtree",), ("mnc", "listed")),
    (("Accenture",), ("mnc", "listed")),
    (("Cognizant", "Cognizant Technology Solutions"), ("mnc", "listed")),
    (("Capgemini",), ("mnc", "listed")),
    (("IBM",), ("mnc", "listed")),
    (("Amazon",), ("mnc", "listed")),
    (("Google",), ("mnc", "listed")),
    (("Microsoft",), ("mnc", "listed")),
    (("Oracle",), ("mnc", "listed")),
    (("Deloitte",), ("mnc",)),  # a partnership: not listed
    (("KPMG",), ("mnc",)),
    (("PwC", "PricewaterhouseCoopers"), ("mnc",)),
    (("EY", "Ernst and Young"), ("mnc",)),
    (("TeamLease", "TeamLease Services"), ("staffing", "listed")),
    (("Quess", "Quess Corp"), ("staffing", "listed")),
    (("Randstad",), ("staffing", "mnc", "listed")),
    (("Adecco",), ("staffing", "mnc", "listed")),
    (("ManpowerGroup",), ("staffing", "mnc", "listed")),
    (("Kelly Services",), ("staffing", "mnc", "listed")),
    (("Allegis Group",), ("staffing", "mnc")),  # privately held
    (("Razorpay",), ("startup",)),
    (("CRED",), ("startup",)),
)

# words at the end of a company name that don't change which company it is
_TAIL = {"ltd", "limited", "pvt", "private", "inc", "llp", "plc", "corp", "corporation", "co", "india"}


def words(name: str) -> list[str]:
    """A company name as plain lowercase words, legal-form words at the end dropped: "Infosys Ltd." -> [infosys]."""
    w = re.sub(r"[^a-z0-9]+", " ", str(name or "").lower().replace("&", " and ")).split()
    while w and w[-1] in _TAIL:
        w.pop()
    return w


_BY_NAME: dict[str, list[str]] = {" ".join(words(n)): list(tags) for names, tags in SEED for n in names}


def seed_types(name: str) -> list[str]:
    """The seed list's tags for this company name, or [] when it isn't on the list."""
    return list(_BY_NAME.get(" ".join(words(name)), []))


def _name_pattern(name: str) -> re.Pattern[str]:
    """Matches the same company name as words() does (any punctuation between words, legal-form words after it)."""
    sep = r"[^a-z0-9]+"
    body = sep.join(re.escape(x) for x in words(name))
    tail = "|".join(sorted(_TAIL))
    return re.compile(rf"^[^a-z0-9]*{body}(?:{sep}(?:{tail}))*[^a-z0-9]*$", re.IGNORECASE)


STAFFING_PATTERNS = [_name_pattern(n) for names, tags in SEED if "staffing" in tags for n in names]


def clean(types: list[str] | None) -> list[str]:
    return [t for t in TYPES if t in set(types or [])]


async def account_types(db, company_ids: list[str]) -> dict[str, list[str]]:
    """company id -> its admin-set types, only for accounts that have them."""
    ids = [i for i in dict.fromkeys(company_ids) if i]
    if not ids:
        return {}
    q = {"_id": {"$in": ids}, "company_type.0": {"$exists": True}}
    return {c["_id"]: clean(c["company_type"]) async for c in db[COMPANIES].find(q, {"company_type": 1})}


def types_for(job: dict[str, Any], accounts: dict[str, list[str]]) -> list[str]:
    """The known tags for this job's company (admin-set first, then the seed list), else []."""
    cid = job.get("company_id")
    if cid and cid in accounts:
        return accounts[cid]
    return seed_types((job.get("company") or {}).get("name") or "")


async def for_jobs(db, jobs: list[dict[str, Any]]) -> dict[str, list[str]]:
    """job id -> its known tags (jobs with none are left out). One small query for the page."""
    accounts = await account_types(db, [j.get("company_id") for j in jobs])
    return {j["_id"]: t for j in jobs if (t := types_for(j, accounts))}


async def staffing_exclusion(db) -> dict[str, Any]:
    """A query part that drops staffing agencies' jobs: accounts Admin marked as one, and the seed list's agencies by
    name (unless Admin set that account's types without staffing)."""
    marked, cleared = [], []
    async for c in db[COMPANIES].find({"company_type.0": {"$exists": True}}, {"company_type": 1}):
        (marked if "staffing" in (c.get("company_type") or []) else cleared).append(c["_id"])
    by_name: dict[str, Any] = {"company.name": {"$in": STAFFING_PATTERNS}}
    if cleared:
        by_name["company_id"] = {"$nin": cleared}
    nor: list[dict[str, Any]] = [by_name]
    if marked:
        nor.append({"company_id": {"$in": marked}})
    return {"$nor": nor}


def company_exclusion(names: list[str]) -> dict[str, Any]:
    """A query part that drops jobs of these companies (the name as shown, any letter case)."""
    pats = [re.compile(rf"^\s*{re.escape(n.strip())}\s*$", re.IGNORECASE) for n in names if n.strip()]
    return {"company.name": {"$nin": pats}} if pats else {}
