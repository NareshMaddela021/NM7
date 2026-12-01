"""One-time sign-in links for the load test (loadtest/README.md), for the 100 test users only.

  POST /api/public/loadtest/sign-in-link   {"n": 1..100} with the header X-Loadtest-Key: <LOADTEST_KEY>
                                            → {"token", "user"}: the same one-time token Admin → Settings → "Test
                                            users" → Open makes; the load test signs in with it at
                                            POST /api/public/demo-student, like a person opening that link.

Why it exists: the admin "Open" button needs a signed-in admin with two-step login, which an unattended GitHub Action
can't have. This is the same link, unlocked by a key the owner sets in Render instead.

Safe:
- off unless LOADTEST_KEY is set in Render (at least 32 characters); then it answers 404 like any unknown address;
- only the 100 test users (app/core/testusers.py): a number is turned into a test user's fixed id, and the account
  must still be marked demo and test_user, so no real person can ever be signed in this way;
- a wrong key looks the same as "off" (404), and 10 wrong keys from one address in an hour stop that address;
- at most 300 links an hour in all (a full run needs at most 100);
- every link is written to the audit log (actor "loadtest").
"""

import hmac
import secrets
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Header, Request
from pydantic import BaseModel, Field

from app.admin.test_users import LINK_TTL, PATH
from app.audit import audit
from app.auth.sessions import client_ip
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import DB, USERS
from app.core.errors import ApiError
from app.core.security import hash_token
from app.core.testusers import COUNT, uid_of
from app.core.time import now

router = APIRouter(prefix="/api/public/loadtest", tags=["load test"])

MIN_KEY = 32
LINKS_PER_HOUR = 300
BAD_KEYS_PER_HOUR = 10
NOT_FOUND = ApiError(404, "not_found", "Not found.")


class LinkIn(BaseModel):
    n: int = Field(ge=1, le=COUNT)


def key_ok(sent: str | None) -> bool:
    key = get_settings().loadtest_key
    if len(key) < MIN_KEY or not sent:
        return False
    return hmac.compare_digest(sent.encode(), key.encode())


@router.post("/sign-in-link")
async def sign_in_link(
    body: LinkIn, request: Request, db: DB, x_loadtest_key: str | None = Header(None)
) -> dict[str, Any]:
    if len(get_settings().loadtest_key) < MIN_KEY:
        raise NOT_FOUND  # off: nothing to see here
    ip = client_ip(request) or "unknown"
    bad = f"loadtest-bad:{ip}"
    await rate_limit.check(db, bad, [(BAD_KEYS_PER_HOUR, timedelta(hours=1))])
    if not key_ok(x_loadtest_key):
        await rate_limit.record(db, bad)
        raise NOT_FOUND
    await rate_limit.check(db, "loadtest-link:all", [(LINKS_PER_HOUR, timedelta(hours=1))])
    await rate_limit.record(db, "loadtest-link:all")
    uid = uid_of(body.n)
    token = secrets.token_urlsafe(32)
    t = now()
    done = await db[USERS].update_one(
        {"_id": uid, "demo": True, "test_user": True},  # a test user, and still made-up
        {
            "$set": {
                "demo_login_hash": hash_token(token),
                "demo_login_exp": t + LINK_TTL,
                "demo_path": PATH,
                "test_opened_at": t,  # so removing the test users erases whatever the run made
            }
        },
    )
    if not done.matched_count:
        raise ApiError(404, "not_found", "No such test user. Create the test users in Admin first.")
    await audit(db, "loadtest", "loadtest_sign_in_link", target=uid, ip=ip)
    return {"token": token, "user": uid}
