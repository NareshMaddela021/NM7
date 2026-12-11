"""Integrations, card 2: "Your login for company job sites" (step B, I2; Auto Apply v2 phase A).

One email and one password per person that they use when they create an account on, or sign in to, a company's
careers site (Workday, SuccessFactors, iCIMS, Taleo, Greenhouse, Lever, Ashby and the like). The email is the
person's own account email by default; they may choose their Nm7 application address instead (EMAIL_CHOICES). The
password is one the person chooses and types twice (MIN_LENGTH or more, letters and a number). It is NOT their Nm7,
Gmail, bank, Naukri, Foundit or LinkedIn password: the page says so, Nm7 refuses the person's own Nm7 password (checked
against the stored password hash), and refuses job boards and email sites in its "sites used" list.

Kept safe:
- Envelope encryption, per person: a fresh 256-bit data key per person encrypts the password (AES-256-GCM); the data
  key itself is stored only encrypted by the master key (AES-256-GCM, the env var SITE_PASSWORD_MASTER_KEY). Both
  layers are bound to the person's id (associated data), so a stored box copied to another account does not open.
  Without the master key nothing can be read; with a wrong one, opening fails.
- Never in a normal answer (the Integrations page shows only that it is saved, when, and the sites used), never in a
  log, never in the audit log.
- Shown only after a FRESH re-check of who you are: your Nm7 password (and your authenticator code, if your account
  has one), or, for an account without a password (Google sign-in), a 6-digit code sent to your confirmed email in
  the last 5 minutes. That opens a 5-minute window (UNLOCK): in it the page may show it (same browser only) and the
  Chrome helper may fetch it once per tap. Each show and each helper fetch is audit-logged (never the password).
- Its own consent purpose ("site_password"), deleted after a year without use (retention), deleted at once when the
  person deletes it (the consent is withdrawn), and erased with the account. "Download my data" says only that one is
  set, when, which email and the sites used: never the password (export()).
- Behind Admin's switch site["integrations"]["site_password_on"] (OFF by default: only the listed testers). Until the
  server has SITE_PASSWORD_MASTER_KEY, the card says calmly that it is not available yet and every call answers 404
  "not_available" (never a 500).
"""

import base64
import hashlib
import os
import re
from datetime import timedelta
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.autoapply.forms.polite import is_job_board
from app.core.config import get_settings
from app.core.db import SITE_SECRETS
from app.core.time import now
from app.trust import consent as C
from app.trust import retention as R

PURPOSE = "site_password"
DATA_TYPE = "site_password"
KEEP_DAYS = 365  # deleted after a year without use
UNLOCK = timedelta(minutes=5)  # the window a fresh re-check opens
CODE_FRESH = timedelta(minutes=5)  # an email code older than this does not unlock
MAX_SITES = 100
MIN_LENGTH = 8
MAX_LENGTH = 64
VERSION = 1  # the box format
EMAIL_CHOICES = ("account", "address")  # your own account email (the default), or your Nm7 application address

C.add_purpose(C.Purpose(PURPOSE, "Your login for company job sites",
    "Nm7 keeps one password you choose, with your email (or your Nm7 application address), for you to use when you "
    "create an account on or sign in to company job sites (like Workday). It is not your Nm7, Gmail, bank, Naukri or "
    "LinkedIn password. It is stored encrypted, only for you. Nm7 shows it, or lets the Chrome helper type it on a "
    "company's sign-up or sign-in page, only after you confirm it is you. The helper never presses a button: Nm7 "
    "never signs in, creates an account or applies anywhere for you. We delete it after {days} days without use, and "
    "at once when you delete it.",
    2, DATA_TYPE))  # fmt: skip

R.register(R.DataType(DATA_TYPE, "Your saved password for company job sites", KEEP_DAYS, 30, 730,
                      collection=SITE_SECRETS, field="used_at", purpose=PURPOSE,
                      note="Deleted after a year without use, or at once when the person deletes it"))  # fmt: skip

# job boards (the helper's and the collector's list) and email / social sites: never labelled as a place this
# password is for (it is only for companies' own careers sites)
NOT_FOR = ("gmail.com", "google.com", "googlemail.com", "outlook.com", "live.com", "hotmail.com", "office.com",
           "microsoft.com", "microsoftonline.com", "yahoo.com", "yahoo.co.in", "rediffmail.com", "rediff.com",
           "icloud.com", "apple.com", "proton.me", "protonmail.com", "zoho.com", "zohomail.in", "nm7.si")  # fmt: skip
HOST_RE = re.compile(r"^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


# ---------- the site switch ----------


def allowed(site: dict[str, Any], user: dict[str, Any] | None) -> bool:
    """Everyone while Admin's switch is on; while it is off only the listed testers. Never demo accounts."""
    if not user or user.get("demo"):
        return False
    sw = site.get("integrations") or {}
    if sw.get("site_password_on"):
        return True
    email = str(user.get("email_lc") or user.get("email") or "").lower()
    return bool(email) and email in {str(e).lower() for e in sw.get("testers") or []}


# ---------- envelope encryption ----------


class NoKey(Exception):
    """SITE_PASSWORD_MASTER_KEY is missing or not 32 bytes of URL-safe base64."""


def parse_key(raw: str) -> bytes:
    try:
        k = base64.urlsafe_b64decode((raw or "").strip().encode())
    except (ValueError, TypeError):
        raise NoKey() from None
    if len(k) != 32:
        raise NoKey()
    return k


def master_key() -> bytes:
    return parse_key(get_settings().site_password_master_key)


def server_off() -> bool:
    try:
        master_key()
    except NoKey:
        return True
    return False


def key_id(master: bytes) -> str:
    """Which master key made a box (not secret: a short hash), so a changed key is told apart from a broken box."""
    return hashlib.sha256(b"nm7-site-password-kid|" + master).hexdigest()[:12]


def _b64(b: bytes) -> str:
    return base64.b64encode(b).decode()


def seal(uid: str, secret: str, master: bytes) -> dict[str, Any]:
    """A new data key for this person encrypts `secret`; the master key encrypts the data key."""
    dek = AESGCM.generate_key(bit_length=256)
    n1, n2 = os.urandom(12), os.urandom(12)
    wrapped = AESGCM(master).encrypt(n1, dek, f"nm7-site-password-dek|{uid}".encode())
    ct = AESGCM(dek).encrypt(n2, secret.encode(), f"nm7-site-password|{uid}".encode())
    return {"v": VERSION, "kid": key_id(master), "dek": _b64(n1 + wrapped), "ct": _b64(n2 + ct)}


def unseal(uid: str, box: dict[str, Any], master: bytes) -> str:
    """The password, or InvalidTag when the key, the person or the box is wrong."""
    raw_dek = base64.b64decode(box["dek"])
    dek = AESGCM(master).decrypt(raw_dek[:12], raw_dek[12:], f"nm7-site-password-dek|{uid}".encode())
    raw = base64.b64decode(box["ct"])
    return AESGCM(dek).decrypt(raw[:12], raw[12:], f"nm7-site-password|{uid}".encode()).decode()


# ---------- the password itself ----------

COMMON = {"password", "password1", "password123", "qwerty", "qwerty123", "123456789", "1234567890", "iloveyou",
          "welcome123", "admin123", "letmein", "india123", "abc12345"}  # fmt: skip


def issue(password: str) -> str | None:
    """Why a password the person typed can't be saved (None = fine)."""
    if len(password) < MIN_LENGTH:
        return f"Use at least {MIN_LENGTH} characters."
    if len(password) > MAX_LENGTH:
        return f"Use at most {MAX_LENGTH} characters."
    if password != password.strip():
        return "Remove the spaces at the start or end."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Use letters and at least one number."
    if password.lower() in COMMON:
        return "That password is too easy to guess."
    return None


# ---------- sites used ----------


def clean_host(raw: str) -> str:
    h = str(raw or "").strip().lower()
    h = re.sub(r"^[a-z]+://", "", h).split("/")[0].split("?")[0].split(":")[0].rstrip(".")
    return h[4:] if h.startswith("www.") else h


def host_issue(host: str) -> str | None:
    if not HOST_RE.match(host):
        return "Type the site's address, like company.wd3.myworkdayjobs.com."
    if is_job_board(host) or any(host == b or host.endswith("." + b) for b in NOT_FOR):
        return "This password is only for company job sites, not for job boards like Naukri or LinkedIn, or your email."
    return None


# ---------- storage ----------


async def get(db, uid: str) -> dict[str, Any] | None:
    return await db[SITE_SECRETS].find_one({"_id": uid})


async def save(db, uid: str, secret: str, source: str, email_choice: str = "account") -> None:
    """Saves (or replaces) the password. Replacing keeps the sites list and closes any open window."""
    box = seal(uid, secret, master_key())
    t = now()
    choice = email_choice if email_choice in EMAIL_CHOICES else "account"
    await db[SITE_SECRETS].update_one(
        {"_id": uid},
        {
            "$set": {
                "user_id": uid,
                "box": box,
                "source": source,
                "email_choice": choice,
                "updated_at": t,
                "used_at": t,
            },
            "$unset": {"unlocked_until": "", "unlocked_session": ""},
            "$setOnInsert": {"created_at": t, "sites": []},
        },
        upsert=True,
    )


async def read(db, uid: str, doc: dict[str, Any] | None = None) -> str | None:
    """The password (callers check the window first). None when there is none or it can't be opened (the master
    key changed): the person then makes a new one."""
    doc = doc or await get(db, uid)
    if not doc or not doc.get("box"):
        return None
    try:
        return unseal(uid, doc["box"], master_key())
    except (InvalidTag, NoKey, KeyError, ValueError):
        return None


async def unlock(db, uid: str, session_id: str) -> Any:
    until = now() + UNLOCK
    await db[SITE_SECRETS].update_one({"_id": uid}, {"$set": {"unlocked_until": until, "unlocked_session": session_id}})
    return until


async def lock(db, uid: str) -> None:
    await db[SITE_SECRETS].update_one({"_id": uid}, {"$unset": {"unlocked_until": "", "unlocked_session": ""}})


def is_unlocked(doc: dict[str, Any] | None, session_id: str | None = None) -> bool:
    if not doc or not doc.get("unlocked_until") or doc["unlocked_until"] <= now():
        return False
    return session_id is None or doc.get("unlocked_session") == session_id


async def used(db, uid: str) -> None:
    await db[SITE_SECRETS].update_one({"_id": uid}, {"$set": {"used_at": now()}})


async def add_site(db, uid: str, host: str, via: str) -> bool:
    """Adds a host to "sites used" (the newest first, each host once, at most MAX_SITES). False: nothing saved."""
    doc = await get(db, uid)
    if not doc:
        return False
    t = now()
    rows = [s for s in doc.get("sites") or [] if s.get("host") != host]
    rows.insert(0, {"host": host, "at": t, "via": via})
    await db[SITE_SECRETS].update_one({"_id": uid}, {"$set": {"sites": rows[:MAX_SITES], "used_at": t}})
    return True


async def remove_site(db, uid: str, host: str) -> bool:
    r = await db[SITE_SECRETS].update_one({"_id": uid}, {"$pull": {"sites": {"host": host}}})
    return bool(r.modified_count)


async def set_email_choice(db, uid: str, choice: str) -> bool:
    if choice not in EMAIL_CHOICES:
        return False
    r = await db[SITE_SECRETS].update_one({"_id": uid}, {"$set": {"email_choice": choice, "updated_at": now()}})
    return bool(r.matched_count)


def email_choice(doc: dict[str, Any] | None) -> str:
    c = (doc or {}).get("email_choice")
    return c if c in EMAIL_CHOICES else "account"


async def export(db, uid: str) -> dict[str, Any] | None:
    """For "Download my data": that a password is set (never the password, never the encrypted box), which email it
    goes with, when it was set and last used, and the sites used."""
    doc = await get(db, uid)
    if not doc:
        return None

    def iso(t: Any) -> str | None:
        return t.isoformat() if t else None

    return {
        "passwordSet": bool(doc.get("box")),
        "email": "Nm7 application address" if email_choice(doc) == "address" else "your account email",
        "source": doc.get("source") or "",
        "createdAt": iso(doc.get("created_at")),
        "updatedAt": iso(doc.get("updated_at")),
        "usedAt": iso(doc.get("used_at")),
        "sites": [{"host": s.get("host"), "at": iso(s.get("at")), "via": s.get("via")} for s in doc.get("sites") or []],
    }


async def erase(db, uid: str) -> int:
    return (await db[SITE_SECRETS].delete_many({"user_id": uid})).deleted_count
