"""Integrations step E1: OAuth 2.0 with Google and Microsoft, and the only HTTP client the step uses.

Two providers (google, microsoft), two kinds of connection each (mail, calendar), each its own OAuth grant with the
smallest scopes:

  google    mail      gmail.readonly                        (read-only: never send, delete, label or change mail)
  google    calendar  calendar.events                       (only to add the interviews the person taps)
  microsoft mail      Mail.Read + offline_access            (read-only)
  microsoft calendar  Calendars.ReadWrite + offline_access  (only to add the interviews the person taps)

The flow is the authorization-code flow with PKCE (S256) and a one-time `state`: a random 32-byte value that is
kept only as a keyed hash, with the person it was made for, the provider and kind, and the PKCE verifier encrypted.
It works once (deleted when used) and for 15 minutes. The callback is accepted only when the signed-in person is the
one who started it, so nobody can attach their mailbox to someone else's account (or the other way round).

Tokens are kept encrypted at rest with the same Fernet key as the site's other secrets (app/core/security.encrypt:
ENCRYPTION_KEY, else SECRET_KEY), refreshed when they are about to expire, and revoked at Google when the person
disconnects. Microsoft has no endpoint that revokes one app's tokens: on disconnect the tokens are deleted here and
the page links to the Microsoft account page where the person can remove Nm7's access.

Read-only by construction: every request goes through `call`, which refuses anything that is not on the ALLOWED list
for that kind of connection. Mail connections may only GET the message list and single messages; there is no path in
this code that can send, delete, move, label or change a mail.
"""

import base64
import hashlib
import json
import re
import secrets
from datetime import timedelta
from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings
from app.core.db import INT_OAUTH
from app.core.security import decrypt, encrypt, keyed_hash
from app.core.time import now

HTTP_CLIENT = None  # tests put a mock transport here: no real network call is ever made in tests
TIMEOUT = 15
STATE_MINUTES = 15

PROVIDERS = ("google", "microsoft")
KINDS = ("mail", "calendar")

GOOGLE_AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
GOOGLE_REVOKE = "https://oauth2.googleapis.com/revoke"
GMAIL = "https://gmail.googleapis.com/gmail/v1/users/me"
GCAL = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
GRAPH = "https://graph.microsoft.com/v1.0/me"
MS_LOGIN = "https://login.microsoftonline.com"
MS_REMOVE_ACCESS = "https://account.live.com/consent/Manage"  # personal accounts; work accounts: myapps.microsoft.com

SCOPES: dict[tuple[str, str], list[str]] = {
    ("google", "mail"): ["openid", "email", "https://www.googleapis.com/auth/gmail.readonly"],
    ("google", "calendar"): ["openid", "email", "https://www.googleapis.com/auth/calendar.events"],
    ("microsoft", "mail"): ["openid", "email", "offline_access", "https://graph.microsoft.com/Mail.Read"],
    ("microsoft", "calendar"): ["openid", "email", "offline_access", "https://graph.microsoft.com/Calendars.ReadWrite"],
}


class Blocked(Exception):
    """A request that is not on the allowed list (for example sending or deleting a mail). Never sent."""


class OAuthError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(code)
        self.code = code
        self.message = message


# ---------- the allowed list: the only requests this step can make ----------

_ID = r"[A-Za-z0-9_=-]{1,300}"


def _tenant_token() -> str:
    return rf"^{re.escape(MS_LOGIN)}/[A-Za-z0-9.-]+/oauth2/v2\.0/token$"


def allowed_calls() -> dict[str, list[tuple[str, str]]]:
    """kind → [(method, full-match URL pattern)]. "auth" is the token endpoints (exchange, refresh, revoke)."""
    return {
        "auth": [
            ("POST", rf"^{re.escape(GOOGLE_TOKEN)}$"),
            ("POST", rf"^{re.escape(GOOGLE_REVOKE)}$"),
            ("POST", _tenant_token()),
        ],
        "mail": [  # read only: the list of messages and one message. Nothing else, and never anything but GET.
            ("GET", rf"^{re.escape(GMAIL)}/messages$"),
            ("GET", rf"^{re.escape(GMAIL)}/messages/{_ID}$"),
            ("GET", rf"^{re.escape(GRAPH)}/messages$"),
            ("GET", rf"^{re.escape(GRAPH)}/messages/{_ID}$"),
        ],
        "calendar": [  # only adding one event to the person's own calendar
            ("POST", rf"^{re.escape(GCAL)}$"),
            ("POST", rf"^{re.escape(GRAPH)}/events$"),
        ],
    }


def is_allowed(kind: str, method: str, url: str) -> bool:
    base = url.split("?", 1)[0]
    return any(method.upper() == m and re.fullmatch(p, base) for m, p in allowed_calls().get(kind, []))


async def call(kind: str, method: str, url: str, **kw: Any) -> httpx.Response:
    """The one way this step talks to Google or Microsoft. Anything not on the allowed list raises Blocked."""
    if not is_allowed(kind, method, url):
        raise Blocked(f"{method} {url.split('?', 1)[0]}")
    async with httpx.AsyncClient(timeout=TIMEOUT, transport=HTTP_CLIENT) as client:
        return await client.request(method.upper(), url, **kw)


# ---------- settings ----------


def client_of(provider: str) -> tuple[str, str]:
    s = get_settings()
    if provider == "google":
        return s.int_google_client_id.strip(), s.int_google_client_secret.strip()
    if provider == "microsoft":
        return s.int_microsoft_client_id.strip(), s.int_microsoft_client_secret.strip()
    return "", ""


def configured(provider: str) -> bool:
    cid, secret = client_of(provider)
    return bool(cid and secret)


def tenant() -> str:
    t = (get_settings().int_microsoft_tenant or "common").strip()
    return t if re.fullmatch(r"[A-Za-z0-9.-]{1,64}", t) else "common"


def redirect_uri(provider: str) -> str:
    return f"{get_settings().api_public_url.rstrip('/')}/api/public/integrations/oauth/{provider}/callback"


def token_url(provider: str) -> str:
    return GOOGLE_TOKEN if provider == "google" else f"{MS_LOGIN}/{tenant()}/oauth2/v2.0/token"


# ---------- PKCE and state ----------


def new_verifier() -> str:
    return secrets.token_urlsafe(64)[:96]  # 43–128 characters (RFC 7636)


def challenge(verifier: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()


def state_key(state: str) -> str:
    return keyed_hash("int-oauth-state", state)


async def new_state(db, uid: str, provider: str, kind: str) -> tuple[str, str]:
    """→ (state, verifier). Kept as a hash (the state) and encrypted (the verifier), one use, 15 minutes."""
    state = secrets.token_urlsafe(32)
    verifier = new_verifier()
    await db[INT_OAUTH].insert_one({"_id": state_key(state), "user_id": uid, "provider": provider, "kind": kind,
                                    "verifier_enc": encrypt(verifier), "created_at": now()})  # fmt: skip
    return state, verifier


async def take_state(db, state: str, provider: str, uid: str | None) -> dict[str, Any]:
    """Uses the state up (once) and checks it: made for this provider, by this signed-in person, in the last 15
    minutes. → {user_id, provider, kind, verifier}. Raises OAuthError otherwise."""
    if not state or len(state) > 200:
        raise OAuthError("bad_state")
    row = await db[INT_OAUTH].find_one_and_delete({"_id": state_key(state)})
    if not row:
        raise OAuthError("bad_state")  # unknown, changed or already used
    created = row["created_at"]
    if created.tzinfo is None:
        from datetime import UTC

        created = created.replace(tzinfo=UTC)
    if created < now() - timedelta(minutes=STATE_MINUTES):
        raise OAuthError("expired_state")
    if row.get("provider") != provider:
        raise OAuthError("bad_state")
    if not uid or uid != row.get("user_id"):
        raise OAuthError("wrong_person")  # signed out, or someone else's link
    verifier = decrypt(row["verifier_enc"])
    return {"user_id": row["user_id"], "provider": provider, "kind": row["kind"], "verifier": verifier}


def auth_url(provider: str, kind: str, state: str, verifier: str) -> str:
    cid, _ = client_of(provider)
    q = {
        "client_id": cid,
        "redirect_uri": redirect_uri(provider),
        "response_type": "code",
        "scope": " ".join(SCOPES[(provider, kind)]),
        "state": state,
        "code_challenge": challenge(verifier),
        "code_challenge_method": "S256",
    }
    if provider == "google":
        q |= {"access_type": "offline", "prompt": "consent"}  # a refresh token every time
        return f"{GOOGLE_AUTH}?{urlencode(q)}"
    q |= {"response_mode": "query", "prompt": "select_account"}
    return f"{MS_LOGIN}/{tenant()}/oauth2/v2.0/authorize?{urlencode(q)}"


# ---------- tokens ----------


async def _token_call(provider: str, data: dict[str, str]) -> dict[str, Any]:
    cid, secret = client_of(provider)
    if not (cid and secret):
        raise OAuthError("not_configured")
    try:
        r = await call("auth", "POST", token_url(provider), data={**data, "client_id": cid, "client_secret": secret})
    except httpx.HTTPError as e:
        raise OAuthError("network") from e
    try:
        body = r.json()
    except ValueError:
        body = {}
    if r.status_code >= 400 or not body.get("access_token"):
        raise OAuthError(str(body.get("error") or "token_error"))
    return body


async def exchange(provider: str, kind: str, code: str, verifier: str) -> dict[str, Any]:
    data = {"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri(provider),
            "code_verifier": verifier}  # fmt: skip
    if provider == "microsoft":
        data["scope"] = " ".join(SCOPES[(provider, kind)])
    return await _token_call(provider, data)


async def refresh(provider: str, kind: str, refresh_token: str) -> dict[str, Any]:
    data = {"grant_type": "refresh_token", "refresh_token": refresh_token}
    if provider == "microsoft":
        data["scope"] = " ".join(SCOPES[(provider, kind)])
    return await _token_call(provider, data)


async def revoke(provider: str, token: str) -> bool:
    """Cancels Nm7's access at the provider. Google: its revoke endpoint. Microsoft: no such endpoint for one app's
    tokens (False: the tokens are deleted here and the person is shown where to remove access)."""
    if provider != "google" or not token:
        return False
    try:
        r = await call("auth", "POST", GOOGLE_REVOKE, data={"token": token})
        return r.status_code in (200, 400)  # 400: already revoked or expired; either way it no longer works
    except httpx.HTTPError:
        return False


def id_claims(tokens: dict[str, Any]) -> dict[str, Any]:
    """The id_token's claims. It came straight from the provider's token endpoint over HTTPS in exchange for our code
    (OpenID Connect allows TLS in place of the signature check here); only used to show which account is connected."""
    raw = str(tokens.get("id_token") or "")
    try:
        part = raw.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    except (IndexError, ValueError):
        return {}


def account_of(tokens: dict[str, Any]) -> str:
    c = id_claims(tokens)
    return str(c.get("email") or c.get("preferred_username") or "")[:254].lower()


def sealed(tokens: dict[str, Any], old_refresh_enc: str | None = None) -> dict[str, Any]:
    """The fields kept on the connection: both tokens encrypted, when the access token expires."""
    out = {
        "access_enc": encrypt(str(tokens["access_token"])),
        "expires_at": now() + timedelta(seconds=max(60, int(tokens.get("expires_in") or 3600))),
    }
    if tokens.get("refresh_token"):
        out["refresh_enc"] = encrypt(str(tokens["refresh_token"]))  # Microsoft sends a new one each time
    elif old_refresh_enc:
        out["refresh_enc"] = old_refresh_enc
    return out
