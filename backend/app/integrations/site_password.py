"""Integrations, card 2: the saved password for company job sites (step B, I2).

One password per person that they use, with their Nm7 application address, when they create an account on a
company's careers site (Workday, SuccessFactors, iCIMS, Taleo, Greenhouse, Lever, Ashby and the like). Nm7 makes a
strong one, or the person sets their own. It is NOT their Naukri, Foundit, LinkedIn or email password: the page says
so, Nm7 refuses job boards and email sites in its "sites used" list, and refuses the person's own Nm7 password.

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
  person deletes it (the consent is withdrawn), and erased with the account.
- Behind Admin's switch site["integrations"]["site_password_on"] (OFF by default: only the listed testers).
"""

import base64
import hashlib
import os
import re
import secrets
import string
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
GEN_LENGTH = 16
MIN_LENGTH = 10
MAX_LENGTH = 64
VERSION = 1  # the box format

C.add_purpose(C.Purpose(PURPOSE, "Saved password for company job sites",
    "Nm7 keeps one password for you to use with your Nm7 application address when you create accounts on company "
    "job sites (like Workday). It is not your Naukri, LinkedIn or email password. It is stored encrypted, only for "
    "you. Nm7 shows it, or lets the Chrome helper type it on a company's sign-up page, only after you confirm it is "
    "you. Nm7 never signs in or applies anywhere for you. We delete it after {days} days without use, and at once "
    "when you delete it.",
    1, DATA_TYPE))  # fmt: skip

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

SYMBOLS = "!@#$%*-_+=?"


def generate(length: int = GEN_LENGTH) -> str:
    """Strong and accepted by the common hiring systems' rules: upper and lower case letters, digits and a symbol,
    no look-alike characters, no spaces."""
    upper = "".join(c for c in string.ascii_uppercase if c not in "IO")
    lower = "".join(c for c in string.ascii_lowercase if c not in "lo")
    digits = "23456789"
    pool = upper + lower + digits + SYMBOLS
    chars = [secrets.choice(upper), secrets.choice(lower), secrets.choice(digits), secrets.choice(SYMBOLS)]
    chars += [secrets.choice(pool) for _ in range(length - len(chars))]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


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


async def save(db, uid: str, secret: str, source: str) -> None:
    """Saves (or replaces) the password. Replacing keeps the sites list and closes any open window."""
    box = seal(uid, secret, master_key())
    t = now()
    await db[SITE_SECRETS].update_one(
        {"_id": uid},
        {
            "$set": {"user_id": uid, "box": box, "source": source, "updated_at": t, "used_at": t},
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


async def erase(db, uid: str) -> int:
    return (await db[SITE_SECRETS].delete_many({"user_id": uid})).deleted_count
