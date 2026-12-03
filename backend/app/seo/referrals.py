"""AI referral visits (Admin → SEO): how many visits arrive from AI assistants (ChatGPT, Perplexity, Claude, Gemini,
Copilot, ...) and on which public page they land.

Privacy (DPDP): the browser sends only the referrer's host name (never the full link) and the landing path, and only
when that host is an AI assistant (or the link carries utm_source=chatgpt.com and the like). Nothing is sent for a
browser where someone has signed in, and no cookie goes with it. The server keeps one counter per
day x source x landing page: no IP address, user, cookie, device or full URL. Landing paths outside a short list of
public pages are stored as "(other)", so a private link (a share link, an invite token) never reaches the database.
Counters older than RETENTION_DAYS are deleted by the daily automation pass. Off until the owner turns it on.
"""

import re
from datetime import date, timedelta
from typing import Any

from pymongo.asynchronous.database import AsyncDatabase

from app.core.db import AI_REFERRALS
from app.core.time import ist_day, now

RETENTION_DAYS = 395  # 13 months: a year of weeks plus the month before, then deleted
MAX_ROWS_PER_DAY = 1000  # more distinct pages than this in one day: the rest count under "(other)"
OTHER = "(other)"

# Source key -> (label, hosts). A host matches itself and its sub-domains (www.perplexity.ai), never a look-alike
# (chatgpt.com.example.net, notchatgpt.com).
SOURCES: dict[str, tuple[str, tuple[str, ...]]] = {
    "chatgpt": ("ChatGPT", ("chatgpt.com", "chat.openai.com")),
    "perplexity": ("Perplexity", ("perplexity.ai",)),
    "claude": ("Claude", ("claude.ai",)),
    "gemini": ("Gemini", ("gemini.google.com", "bard.google.com")),
    "copilot": ("Copilot", ("copilot.microsoft.com", "copilot.cloud.microsoft")),
    "deepseek": ("DeepSeek", ("chat.deepseek.com",)),
    "meta_ai": ("Meta AI", ("meta.ai",)),
    "grok": ("Grok", ("grok.com",)),
    "mistral": ("Mistral", ("chat.mistral.ai",)),
    "you": ("You.com", ("you.com",)),
    "phind": ("Phind", ("phind.com",)),
    "poe": ("Poe", ("poe.com",)),
}
# utm_source values some assistants add to links (lower case). Hosts above also count as utm values.
UTM_WORDS = {
    "chatgpt": "chatgpt",
    "openai": "chatgpt",
    "perplexity": "perplexity",
    "claude": "claude",
    "gemini": "gemini",
    "copilot": "copilot",
    "deepseek": "deepseek",
}

_HOST_RE = re.compile(r"^[a-z0-9.-]{1,253}$")


def clean_host(raw: str | None) -> str:
    """A bare lower-case host: drops a scheme, path, port, user info or trailing dot if a caller sent one."""
    h = (raw or "").strip().lower()
    if "://" in h:
        h = h.split("://", 1)[1]
    h = h.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    h = h.rsplit("@", 1)[-1].split(":", 1)[0].rstrip(".")
    return h if _HOST_RE.match(h) else ""


def classify_host(raw: str | None) -> str | None:
    """The source key for a referrer host, or None when it isn't a known AI assistant."""
    h = clean_host(raw)
    if not h:
        return None
    for key, (_, hosts) in SOURCES.items():
        if any(h == d or h.endswith("." + d) for d in hosts):
            return key
    return None


def classify_utm(raw: str | None) -> str | None:
    """The source key for a utm_source value (chatgpt.com, perplexity, ...), or None."""
    v = (raw or "").strip().lower()[:60]
    if not v:
        return None
    return classify_host(v) or UTM_WORDS.get(v)


# Public pages a visit may land on, kept as they are; anything else is stored as "(other)".
PUBLIC_PAGES = {
    "/", "/scan", "/builder", "/templates", "/linkedin", "/jobs", "/salaries", "/playground", "/for-companies",
    "/company", "/blog", "/pricing", "/for-orgs", "/status", "/accessibility", "/partners", "/terms", "/privacy",
    "/refund-policy", "/delivery-policy", "/expert-terms", "/company-terms", "/contact", "/grievance", "/signup",
    "/login",
}  # fmt: skip
PUBLIC_PREFIXES = ("/jobs/", "/salaries/", "/companies/", "/blog/")
_PATH_RE = re.compile(r"^/[a-z0-9/_.-]{0,119}$")


def clean_path(raw: str | None) -> str:
    """The landing page without query or fragment, if it's one of the public pages; else "(other)"."""
    p = (raw or "").strip().lower().split("?", 1)[0].split("#", 1)[0]
    if len(p) > 1:
        p = p.rstrip("/")
    if not _PATH_RE.match(p) or "//" in p or ".." in p:
        return OTHER
    if p in PUBLIC_PAGES or any(p.startswith(x) and len(p) > len(x) for x in PUBLIC_PREFIXES):
        return p
    return OTHER


def source_of(ref_host: str | None, utm: str | None) -> tuple[str, str] | None:
    """(source, via) for a visit: the referrer wins, then utm_source; None when neither is an AI assistant."""
    if src := classify_host(ref_host):
        return src, "referrer"
    if src := classify_utm(utm):
        return src, "utm"
    return None


async def count(db: AsyncDatabase, source: str, via: str, path: str) -> None:
    """One visit: +1 on today's (IST) counter for this source and landing page."""
    day = ist_day()
    if path != OTHER and await db[AI_REFERRALS].count_documents({"day": day}, limit=MAX_ROWS_PER_DAY) >= (
        MAX_ROWS_PER_DAY
    ):
        path = OTHER
    await db[AI_REFERRALS].update_one(
        {"_id": f"{day}|{source}|{via}|{path}"},
        {"$inc": {"n": 1}, "$setOnInsert": {"day": day, "source": source, "via": via, "path": path}},
        upsert=True,
    )


async def purge_old(db: AsyncDatabase) -> int:
    """Deletes counters older than RETENTION_DAYS. Cheap; runs on every automation pass."""
    cutoff = ist_day(now() - timedelta(days=RETENTION_DAYS))
    return (await db[AI_REFERRALS].delete_many({"day": {"$lt": cutoff}})).deleted_count


def week_of(day: str) -> str:
    """The Monday (YYYY-MM-DD) of the week a day falls in."""
    d = date.fromisoformat(day)
    return (d - timedelta(days=d.weekday())).isoformat()


def weekly(rows: list[dict[str, Any]], top: int = 10) -> list[dict[str, Any]]:
    """Daily counters -> one entry per week (newest first): total, per source, per way (referrer / utm), top pages."""
    weeks: dict[str, dict[str, Any]] = {}
    for r in rows:
        w = weeks.setdefault(week_of(r["day"]), {"total": 0, "bySource": {}, "byVia": {}, "pages": {}})
        n = int(r.get("n", 0))
        w["total"] += n
        w["bySource"][r["source"]] = w["bySource"].get(r["source"], 0) + n
        w["byVia"][r["via"]] = w["byVia"].get(r["via"], 0) + n
        w["pages"][r["path"]] = w["pages"].get(r["path"], 0) + n
    out = []
    for wk in sorted(weeks, reverse=True):
        w = weeks[wk]
        pages = sorted(w["pages"].items(), key=lambda kv: (-kv[1], kv[0]))[:top]
        out.append(
            {
                "week": wk,
                "total": w["total"],
                "bySource": w["bySource"],
                "byVia": w["byVia"],
                "pages": [{"path": p, "n": n} for p, n in pages],
            }
        )
    return out


async def report(db: AsyncDatabase, weeks: int = 12) -> list[dict[str, Any]]:
    since = week_of(ist_day(now() - timedelta(weeks=weeks - 1)))
    rows = await db[AI_REFERRALS].find({"day": {"$gte": since}}, {"_id": 0}).to_list(None)
    return weekly(rows)
