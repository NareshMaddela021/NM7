"""Integrations, card 1: the Nm7 application address (step A, I1).

A job seeker can turn on one address of their own, for example `sai.x7k2@apply.nm7.si` (their first name as a safe
slug, a dot, four random lowercase letters/digits; unique, made once and kept). They type it on company job sites,
so the companies' mails come to Nm7: each mail is labelled like an Auto Apply reply, shown in the Replies inbox and on
the Integrations page, and forwarded to the person's own confirmed email.

It is the same address Auto Apply 2.0 sends email applications from (app/autoapply/emailing.apply_address: one
address per person, never reused), and mail reaches it through the same Resend webhook and reply path
(app/autoapply/inbound.on_reply). This module adds what the address needs on its own:

- Opt-in, with its own consent purpose ("apply_address"). Turning it off takes the consent back: the address stops
  accepting mail at once, and the mails it got are deleted (the retention framework's withdraw path).
- Mail is accepted only while the address is on, the person's consent stands and the site switch lets them have it
  (Admin → Settings → Integrations; OFF by default: only listed testers). Any other mail is refused and nothing of it
  is stored. (One exception, unchanged from Auto Apply 2.0: when Auto Apply 2.0 already emailed companies from this
  address, the companies' replies to those emails keep coming under Auto Apply's own consent.)
- Before anything is stored: the provider's spam / virus verdicts and the SPF, DKIM and DMARC results when the mail
  carries them, obvious spam phrases, too many links, a size limit, and rate limits per address and for the whole
  site. Attachments are never stored (only how many there were).
- "Verify your email" / "confirm your account" mails are spotted by plain rules and shown as "Open this link to
  verify" with the link for the person to tap. Nm7 never opens, fetches or follows any link in a mail.
- Kept 180 days (the retention data type "apply_address_mail", deleted by the daily retention job), and erased with
  the account (app/me/erase.py removes every reply and the address).
"""

import logging
import re
from datetime import datetime, timedelta
from html import escape
from typing import Any

from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import AUTO_ALIASES, AUTO_REPLIES
from app.core.email import Email
from app.core.reviewer import is_reviewer
from app.core.time import now
from app.trust import consent as C
from app.trust import retention as R

log = logging.getLogger("nm7.integrations")

PURPOSE = "apply_address"
DATA_TYPE = "apply_address_mail"
SOURCE = "address"  # auto_replies.source of a mail that came in through the Integrations address
KEEP_DAYS = 180

PER_ADDRESS_HOUR = 30  # mails one address may receive in an hour
PER_ADDRESS_DAY = 150  # … in a day
SITE_DAY = 3000  # mails all addresses together may receive in a day
MAX_TEXT_IN = 200_000  # characters of text: a bigger mail is refused (only the first 20,000 are ever kept)
MAX_ATTACHMENTS = 10
MAX_ATTACHMENT_BYTES = 10_000_000  # all attachments together (they are never stored, but huge mails are refused)
MAX_LINKS = 40
RECENT = 20

C.add_purpose(C.Purpose(PURPOSE, "Nm7 application address",
    "You get your own address, like name.x7k2@apply.nm7.si, to use on company job sites. Mails sent to it come to Nm7: "
    "we check them for spam, sort them (interview, task, offer and so on, with our rules and with AI only when the "
    "rules can't tell), show them in your dashboard and forward them to your own email. Nm7 never opens links in "
    "these mails and never signs in or applies anywhere for you. We keep the mails for {days} days, then delete them. "
    "If you take this back, the address stops getting mail at once and its mails are deleted now.",
    1, DATA_TYPE))  # fmt: skip


async def _clean(db, cutoff: datetime, cap: int) -> int:
    q = {"source": SOURCE, "received_at": {"$lt": cutoff}}
    ids = [d["_id"] async for d in db[AUTO_REPLIES].find(q, {"_id": 1}).limit(cap)]
    n = 0
    for i in range(0, len(ids), R.BATCH):
        n += (await db[AUTO_REPLIES].delete_many({"_id": {"$in": ids[i : i + R.BATCH]}, **q})).deleted_count
    return n


async def _erase(db, uid: str) -> int:
    return (await db[AUTO_REPLIES].delete_many({"user_id": uid, "source": SOURCE})).deleted_count


R.register(R.DataType(DATA_TYPE, "Mail to your Nm7 application address", KEEP_DAYS, 30, KEEP_DAYS, clean=_clean,
                      erase=_erase, purpose=PURPOSE, note="Deleted by the daily job, or at once when the address is "
                      "turned off"))  # fmt: skip


@R.on_withdraw(PURPOSE)
async def _stop_address(db, uid: str) -> int:
    """The consent taken back (here, in Privacy & consent or by a signed link): the address stops accepting mail."""
    await db[AUTO_ALIASES].update_one(
        {"user_id": uid, "integration.on": True}, {"$set": {"integration.on": False, "integration.off_at": now()}}
    )
    return 0


# ---------- the site switch ----------


def switch(site: dict[str, Any]) -> dict[str, Any]:
    return site.get("integrations") or {}


def allowed(site: dict[str, Any], user: dict[str, Any] | None) -> bool:
    """May this person have the address? Everyone while Admin's switch is on; while it is off only the listed testers.
    Demo accounts and the Chrome Web Store review account never (no real mail goes to them)."""
    if not user or user.get("demo") or is_reviewer(user):
        return False
    sw = switch(site)
    if sw.get("address_on"):
        return True
    email = str(user.get("email_lc") or user.get("email") or "").lower()
    return bool(email) and email in {str(e).lower() for e in sw.get("testers") or []}


def server_off() -> str | None:
    """Why mail can't reach the address on this server (None = it can): the same settings as the Auto Apply 2.0
    email channel (Resend key, the apply domain, the webhook's signing secret)."""
    from app.autoapply import emailing

    return emailing.channel_off()


def keep_days(site: dict[str, Any]) -> int:
    return R.days_for(site, DATA_TYPE)


# ---------- turning it on and off ----------


async def alias_of(db, uid: str) -> dict[str, Any] | None:
    return await db[AUTO_ALIASES].find_one({"user_id": uid})


def full_address(local: str) -> str:
    return f"{local}@{get_settings().autoapply_email_domain.strip().lower()}"


async def is_on(db, uid: str) -> bool:
    a = await alias_of(db, uid)
    return bool(a and (a.get("integration") or {}).get("on")) and await C.has(db, uid, PURPOSE)


async def turn_on(db, user: dict[str, Any]) -> str:
    """The person's consent is given (the caller checked the tick): the address is made (or the kept one reused) and
    starts accepting mail now. → the address."""
    from app.autoapply import emailing

    await C.grant(db, user["_id"], PURPOSE, "settings", age_gate=False)
    addr = await emailing.apply_address(db, user)
    t = now()
    sets = {"$set": {"integration.on": True, "integration.on_at": t}, "$unset": {"integration.off_at": ""}}
    await db[AUTO_ALIASES].update_one({"user_id": user["_id"]}, sets)
    return addr


async def turn_off(db, uid: str, channel: str = "settings") -> int:
    """Stops the address at once and deletes its mails (the consent taken back). → mails deleted."""
    await _stop_address(db, uid)
    got = await C.withdraw(db, uid, PURPOSE, channel)
    return int(got.get("deleted") or 0)


async def accepting(db, alias: dict[str, Any], user: dict[str, Any], site: dict[str, Any]) -> bool:
    """Does this address take mail through Integrations right now?"""
    return (
        bool((alias.get("integration") or {}).get("on"))
        and allowed(site, user)
        and not user.get("disabled_at")
        and await C.has(db, user["_id"], PURPOSE)
    )


# ---------- what comes in: checks before anything is stored ----------


def headers_of(data: dict[str, Any]) -> dict[str, str]:
    """The mail's headers, lower-case names (Resend gives a dict or a list of {name, value})."""
    h = data.get("headers") or {}
    out: dict[str, str] = {}
    if isinstance(h, dict):
        items = h.items()
    elif isinstance(h, list):
        items = [(x.get("name") or x.get("key"), x.get("value")) for x in h if isinstance(x, dict)]
    else:
        items = []
    for k, v in items:
        if k:
            out[str(k).lower()] = " ".join(map(str, v)) if isinstance(v, list) else str(v or "")
    return out


async def rate_reason(db, local: str) -> str | None:
    if await rate_limit.count(db, f"intmail:{local}", timedelta(hours=1)) >= PER_ADDRESS_HOUR:
        return "rate_address"
    if await rate_limit.count(db, f"intmail:{local}", timedelta(days=1)) >= PER_ADDRESS_DAY:
        return "rate_address"
    if await rate_limit.count(db, "intmail-all:site", timedelta(days=1)) >= SITE_DAY:
        return "rate_site"
    return None


async def count_in(db, local: str) -> None:
    await rate_limit.record(db, f"intmail:{local}", "intmail-all:site")


def size_reason(data: dict[str, Any]) -> str | None:
    atts = data.get("attachments") or []
    if not isinstance(atts, list):
        atts = []
    if len(atts) > MAX_ATTACHMENTS:
        return "too_big"
    total = 0
    for a in atts:
        try:
            total += int((a or {}).get("size") or 0) if isinstance(a, dict) else 0
        except (TypeError, ValueError):
            continue
    if total > MAX_ATTACHMENT_BYTES:
        return "too_big"
    raw = str(data.get("text") or "") + str(data.get("html") or "")
    return "too_big" if len(raw) > MAX_TEXT_IN * 3 else None


_SPAM = re.compile(
    r"\b(lottery|you have won|you('ve| have) been selected for a (cash )?prize|claim your (prize|reward)|jackpot|"
    r"casino|viagra|cialis|crypto(currency)? (giveaway|investment)|bitcoin (giveaway|investment|doubl\w*)|"
    r"double your (money|bitcoin)|western union|money ?gram|inheritance (fund|claim)|nigerian prince|"
    r"send (us )?your (bank|card) details|wire transfer fee|"
    r"pay (a |the )?registration fee to (get|receive) (the |your )?(job|offer)|guaranteed job (after|on) payment)\b",
    re.I,
)
_LINK = re.compile(r"https?://[^\s<>\"'()\[\]]+", re.I)


def spam_reason(subject: str, text: str, headers: dict[str, str], data: dict[str, Any]) -> str | None:
    """Why this mail is refused as spam (None = it is fine). Verdicts the provider gives win; then plain patterns."""
    verdict = str(data.get("spam_verdict") or data.get("spamVerdict") or headers.get("x-ses-spam-verdict") or "")
    if verdict.upper() == "FAIL" or str(headers.get("x-spam-flag") or "").upper() == "YES" or data.get("spam") is True:
        return "spam_verdict"
    if str(data.get("virus_verdict") or headers.get("x-ses-virus-verdict") or "").upper() == "FAIL":
        return "virus"
    auth = " ".join([headers.get("authentication-results", ""), headers.get("arc-authentication-results", "")]).lower()
    if str(headers.get("x-ses-dmarc-verdict") or "").upper() == "FAIL" or re.search(r"\bdmarc=fail\b", auth):
        return "dmarc_fail"
    spf = str(headers.get("x-ses-spf-verdict") or "").upper() == "FAIL" or bool(re.search(r"\bspf=fail\b", auth))
    dkim = str(headers.get("x-ses-dkim-verdict") or "").upper() == "FAIL" or bool(re.search(r"\bdkim=fail\b", auth))
    if spf and dkim:
        return "auth_fail"  # neither the sender's server nor its signature checks out
    if _SPAM.search(f"{subject}\n{text}"):
        return "spam_words"
    if len(_LINK.findall(text)) > MAX_LINKS:
        return "too_many_links"
    return None


# ---------- "verify your email" mails ----------

_VERIFY = re.compile(
    r"\b((verify|confirm|activate|validate) (your |my |the )?(email|e-mail|mail|email address|account|registration|"
    r"sign[- ]?up|profile)|email (address )?(verification|confirmation)|account (activation|verification|"
    r"confirmation)|verification link|confirmation link|activation link|confirm (that )?(it'?s|it is) you)\b",
    re.I,
)
_VERIFY_URL = re.compile(r"verif|confirm|activat|validat|token|signup|register|auth", re.I)


def _links(text: str) -> list[str]:
    out = []
    for u in _LINK.findall(text or ""):
        u = u.rstrip(".,;:!?")
        if u.lower().startswith("https://") and len(u) <= 2000 and u not in out:
            out.append(u)
    return out


def is_verification(subject: str, text: str) -> bool:
    return bool(_VERIFY.search(f"{subject}\n{text}"))


def verify_link(subject: str, text: str) -> str:
    """The link a "verify your email" mail asks the person to open ('' = not such a mail, or no https link). Only
    read from the text: Nm7 never opens, fetches or follows it. The person taps it themselves."""
    if not is_verification(subject, text):
        return ""
    links = _links(text)
    best = [u for u in links if _VERIFY_URL.search(u)]
    return (best or links or [""])[0]


# ---------- forwarding to the person's own email ----------


def forward_why(u: dict[str, Any]) -> str:
    """'ok' when the mail may be forwarded to the person's own email, else why not."""
    if u.get("disabled_at") or not u.get("email"):
        return "no_inbox"
    if u.get("demo") or is_reviewer(u):
        return "demo"
    if not u.get("email_verified_at"):
        return "not_confirmed"
    if u.get("email_bounced"):
        return "bounced"
    return "ok"


def forward_email(u: dict[str, Any], r: dict[str, Any], addr: str) -> Email:
    site = get_settings().site_url.rstrip("/")
    who = f"{r['from_name']} <{r['from']}>" if r.get("from_name") else r["from"]
    link = r.get("verify_link") or ""
    lines = [f"A mail came to your Nm7 application address ({addr}).", f"From: {who}", f"Subject: {r['subject']}", ""]
    if link:
        lines += [
            'This looks like a "verify your email" mail. Nm7 did not open the link. If you signed up on this site, '
            "open this link to verify:",
            link,
            "",
        ]
    lines += [
        r.get("text") or "(no text)",
        "",
        "--",
        f"Reply to this email to answer them directly. See your mails and turn the address off: {site}/me/integrations",
    ]
    text = "\n".join(lines)

    def para(x: str) -> str:
        t = escape(x)
        return f'<a href="{t}">{t}</a>' if x == link and link else t

    html = (
        '<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.5;color:#111">'
        + "".join(f"<p>{para(x)}</p>" if x else "" for x in lines)
        + "</div>"
    )
    label = "Verify your email · " if link else ("Interview invitation · " if r.get("kind") == "interview" else "")
    return Email(
        to=u["email"],
        to_name=u.get("name", ""),
        subject=(label + f"Mail from {r.get('from_name') or r['from']}: {r['subject']}")[:200],
        text=text,
        html=html,
        reply_to=r["from"],
    )


# ---------- what the page shows ----------


async def recent(db, uid: str, limit: int = RECENT) -> list[dict[str, Any]]:
    from app.autoapply.replies import label_of
    from app.me.service import ms

    rows = db[AUTO_REPLIES].find({"user_id": uid, "source": SOURCE}).sort("received_at", -1).limit(limit)
    return [
        {
            "id": r["_id"], "from": r.get("from") or "", "fromName": r.get("from_name") or "",
            "subject": r.get("subject") or "", "snippet": " ".join((r.get("text") or "").split())[:200],
            "at": ms(r.get("received_at")), "label": label_of(r), "labelBy": r.get("label_by") or "rules",
            "verifyLink": r.get("verify_link") or "", "forwarded": bool(r.get("forwarded")),
            "itemId": r.get("item_id"),
        }
        async for r in rows
    ]  # fmt: skip
