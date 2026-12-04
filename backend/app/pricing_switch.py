"""Free for now (Naresh, 4 Dec): one Admin switch, "Pricing visible" (Admin → Settings → Pricing), OFF by default.

OFF (the default):
- no price is sent to the website (GET /api/public/prices and /api/public/org-plans say `visible: false` and give no
  amounts), so nm7.si shows no prices anywhere; colleges and organizations see "Talk to us";
- nothing can be bought: the payment mode is "off" (app/wapay/settings.payment_mode), whatever the Razorpay keys;
- the features the student prices unlocked are free for every signed-in account: PDF and Word downloads (already
  free while payments are off), the Tailor pack, the Interview pack and the LinkedIn pack. AI use stays inside the
  per-person daily limits in app/core/ai_quota.py and the site-wide daily cap;
- Expert rewrite and Career Launch are not offered (they need real experts): no new orders, no free codes for them.
ON: everything as before: prices, paywalls and checkout come back with this one switch, no code change.
"""

from typing import Any

from pymongo.asynchronous.database import AsyncDatabase

EXPERT_PLANS = ("expert", "launch")  # hidden while pricing is hidden
SHIPPED_DEFAULT = False  # what a fresh site starts with: prices hidden
DEFAULT_VISIBLE = SHIPPED_DEFAULT  # the tests set this to True so the paid flows keep their tests


def visible_in(site: dict[str, Any]) -> bool:
    return bool((site.get("pricing") or {}).get("visible"))


async def pricing_visible(db: AsyncDatabase) -> bool:
    from app.site import get_site

    return visible_in(await get_site(db))
