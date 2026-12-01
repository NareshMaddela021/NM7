"""One-time sign-in links for the load test (loadtest/README.md), for the test users only.

  POST /api/public/loadtest/sign-in-link   {"n": 1..COUNT} with the header X-Loadtest-Key: <LOADTEST_KEY>
                                            → {"token", "user"}: the same one-time token Admin → Settings → "Test
                                            users" → Open makes; the load test signs in with it at
                                            POST /api/public/demo-student, like a person opening that link.

Why it exists: the admin "Open" button needs a signed-in admin with two-step login, which an unattended GitHub Action
can't have. This is the same link, unlocked by a key the owner sets in Render instead.

Safe:
- off unless LOADTEST_KEY is set in Render (at least 32 characters); then it answers 404 like any unknown address;
- only test users (app/core/testusers.py, however many Admin made): a number is turned into a test user's fixed id,
  and the account must still be marked demo and test_user with an address on @test.nm7.invalid, so no real person
  can ever be signed in this way;
- a wrong key looks the same as "off" (404), and 10 wrong keys from one address in an hour stop that address;
- at most 500 links an hour in all (a run needs one per virtual user, up to the number of test users);
- every link is written to the audit log (actor "loadtest").
"""

import hmac
import re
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
from app.core.testusers import COUNT, DOMAIN, is_test_user, uid_of
from app.core.time import now

router = APIRouter(prefix="/api/public/loadtest", tags=["load test"])

MIN_KEY = 32
LINKS_PER_HOUR = 500
BAD_KEYS_PER_HOUR = 10
NOT_FOUND = ApiError(404, "not_found", "Not found.")
# the load test reads up from test user 1 and stops at the first number that doesn't exist
NO_SUCH = ApiError(404, "no_test_user", "No such test user. Create the test users in Admin first.")
TEST_ADDRESS = f"@{re.escape(DOMAIN)}$"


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
    if not is_test_user(uid):  # the fixed test user ids only (app/core/testusers.py), however many there are
        raise NO_SUCH
    token = secrets.token_urlsafe(32)
    t = now()
    done = await db[USERS].update_one(
        # a test user that is still made-up: marked demo and test user, with an address on @test.nm7.invalid
        {"_id": uid, "demo": True, "test_user": True, "email_lc": {"$regex": TEST_ADDRESS}},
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
        raise NO_SUCH
    await audit(db, "loadtest", "loadtest_sign_in_link", target=uid, ip=ip)
    return {"token": token, "user": uid}
