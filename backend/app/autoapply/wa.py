# ruff: noqa: E501  (dense response lines)
"""WhatsApp updates: the job seeker's own WhatsApp channel for Auto Apply 2.0, behind its own Admin switch (Admin →
Auto Apply → WhatsApp updates; OFF by default and kept OFF until Meta has approved the templates in
docs/whatsapp/templates.md). While it is OFF nothing is sent, the person's endpoints answer 404 and taps on old
messages only get "paused" (a Stop always works).

What it sends (templates, so they reach people outside WhatsApp's 24-hour window):
  nm7_jobs_today  once a day: "N new jobs fit you" with Show jobs / Stop. Show jobs answers with one message per job
                  (up to CARDS), each with Approve / Skip reply buttons that act on that one Auto Apply 2.0 item through
                  the same code as the Approve / Skip buttons on Nm7 (app/autoapply/v2.py). "Approve each" stays the
                  rule: one tap is one application, nothing is approved in bulk and nothing is sent without a tap.
  nm7_question    "one question needs you" when a job waits for an answer Nm7 doesn't have (once per job)
  nm7_reply       a company replied (the A7 replies inbox, app/autoapply/replies.py; once per new reply)
  nm7_week        the weekly summary (app/autoapply/weekly.py) on the weekly day
  nm7_verify      the opt-in code (AUTHENTICATION), sent to the number the person types

Rules, checked right before every template: the switch; the person's consent "whatsapp_updates"; a number they proved
with the code (the existing one-time code store, app/auth/service.issue_code / check_code); not stopped; not in the
quiet hours (the calling agent's, app/trust/agent: default 9 PM–9 AM IST); at most `per_day` templates a day for each
person (Admin, default 3); Auto Apply 2.0's mail rule (while 2.0 is hidden: its listed testers only). STOP (or "band
karo" / "aapu", the calling agent's words) or the Stop button turns the channel off at once, with one last
confirmation. The provider is the calling agent's (the Meta Cloud API client in app/trust/agent/meta.py, or its test
provider) and the webhook is its signed webhook (/api/public/trust/agent/whatsapp, X-Hub-Signature-256): Meta has one
webhook per app, so button payloads starting "nm7u:" come here and everything else goes on to the calling agent.

Stored (additive collections):
  wa_update_prefs  _id = user id: on, wa_id (the proved number, digits with 91), pending_wa_id, lang, verified_at,
                   opt_out_at, daily_day, week_key, replies_after (the newest reply already told)
  wa_update_logs   one row per message sent or tap received: kind, the text (never the code), day; kept 90 days
                   (Admin can change it, 7–180), deleted at once when the consent is taken back
  auto_items       wa_told_at (counted in a daily message), wa_question_at (the question message went)
"""

import logging
import re
from datetime import datetime
from typing import Any

from app.audit import audit
from app.autoapply import access
from app.autoapply import wa_texts as T
from app.core.db import AUTO_ITEMS, USERS, WA_UPDATE_LOGS, WA_UPDATE_PREFS
from app.core.time import ist_day, now
from app.me.service import ms
from app.trust import consent as C
from app.trust import retention as R
from app.trust.agent import providers as P
from app.trust.agent import service as S
from app.trust.agent.texts import is_stop

log = logging.getLogger("nm7.autoapply.wa")

PURPOSE = "whatsapp_updates"
OTP_PURPOSE = "wa_optin"  # the one-time code's purpose in email_codes (the existing code store)
DEFAULTS: dict[str, Any] = {"on": False, "per_day": 3}
CARDS = 5  # job cards answered to one Show jobs tap
BATCH = 300  # people per pass
TEMPLATE_KINDS = ("jobs_today", "question", "reply", "week")
USER_FIELDS = {**S.USER_FIELDS, "email_bounced": 1}

C.add_purpose(C.Purpose(PURPOSE, "WhatsApp updates",
    "Nm7 sends WhatsApp messages to the number you proved with a code: once a day how many new jobs fit your Auto Apply rules, "
    "with Approve and Skip buttons for each job (nothing is sent to a company until you tap Approve), when one question needs your answer, "
    "when a company replies, and a weekly summary. Never between 9 PM and 9 AM and at most 3 a day. Reply STOP any time and they stop at once. "
    "We keep the text of these messages for {days} days. If you take this back, those texts are deleted now and the messages stop.",
    1, "wa_update_logs"))  # fmt: skip


async def _no_clean(_db, _cutoff, _cap) -> int:
    return 0


R.register(R.DataType("wa_update_logs", "WhatsApp updates: the messages sent and the buttons tapped", 90, 7, 180,
                      WA_UPDATE_LOGS, purpose=PURPOSE, note="Deleted by the daily job; at once when the consent is taken back"))  # fmt: skip
R.register(R.DataType("wa_update_prefs", "WhatsApp updates: the proved number, language and Stop", 3650, 3650, 3650, WA_UPDATE_PREFS,
                      user_field="_id", clean=_no_clean, note="Kept while the account exists, so a Stop is never forgotten; deleted with the account"))  # fmt: skip


@R.on_withdraw(PURPOSE)
async def _withdrawn(db, uid: str) -> int:
    """Consent taken back: the texts go (the data type above), the channel goes off and the number must be proved again."""
    r = await db[WA_UPDATE_PREFS].update_one(
        {"_id": uid}, {"$set": {"on": False, "verified_at": None, "updated_at": now()}}
    )
    return r.modified_count


# --- settings and the person's choices -----------------------------------------------------------------------------------


def settings(site: dict[str, Any]) -> dict[str, Any]:
    return {**DEFAULTS, **(site.get("wa_updates") or {})}


def is_on(site: dict[str, Any]) -> bool:
    return bool(settings(site)["on"])


async def prefs(db, u: dict[str, Any]) -> dict[str, Any]:
    p = await db[WA_UPDATE_PREFS].find_one({"_id": u["_id"]}) or {}
    return {"on": bool(p.get("on")), "wa_id": p.get("wa_id") or "", "pending_wa_id": p.get("pending_wa_id") or "",
            "lang": T.lang_of(p.get("lang") or S.default_lang(u)), "verified_at": p.get("verified_at"),
            "opt_out_at": p.get("opt_out_at"), "daily_day": p.get("daily_day"), "week_key": p.get("week_key"),
            "replies_after": int(p.get("replies_after") or 0)}  # fmt: skip


async def set_prefs(db, uid: str, **sets: Any) -> None:
    t = now()
    await db[WA_UPDATE_PREFS].update_one(
        {"_id": uid}, {"$set": {**sets, "updated_at": t}, "$setOnInsert": {"created_at": t}}, upsert=True
    )


async def opt_out(db, uid: str, how: str) -> None:
    await set_prefs(db, uid, on=False, opt_out_at=now())
    await audit(db, uid, "wa_updates.opt_out", target=uid, data={"how": how})


async def _log(
    db, uid: str, kind: str, text: str = "", direction: str = "out", msg_id: str = "", t: datetime | None = None
) -> None:
    """One row of the message log (only while the consent stands: nothing is kept without it)."""
    if not await C.has(db, uid, PURPOSE):
        return
    t = t or now()
    await db[WA_UPDATE_LOGS].insert_one({"user_id": uid, "kind": kind, "dir": direction, "text": text[:2000],
                                         "msg_id": msg_id or None, "day": ist_day(t), "created_at": t})  # fmt: skip


async def sent_today(db, uid: str, t: datetime) -> int:
    return await db[WA_UPDATE_LOGS].count_documents(
        {"user_id": uid, "day": ist_day(t), "dir": "out", "kind": {"$in": list(TEMPLATE_KINDS)}}
    )


def _first(u: dict[str, Any]) -> str:
    return (u.get("name") or "").split(" ")[0] or "there"


# --- the gate before every template --------------------------------------------------------------------------------------


async def blocker(db, u: dict[str, Any] | None, p: dict[str, Any], site: dict[str, Any], t: datetime) -> str | None:
    """Why this person can't get a template right now (None = go). quiet_hours / daily_cap mean later."""
    if not is_on(site):
        return "switch_off"
    if not u or u.get("disabled_at") or u.get("deleted_at"):
        return "account"
    if not await C.has(db, u["_id"], PURPOSE):
        return "no_consent"
    if p["opt_out_at"] and not p["on"]:
        return "opted_out"
    if not p["on"] or not p["verified_at"] or not p["wa_id"]:
        return "not_on"
    if not access.may_mail(u, site["auto_apply_v2"]):
        return "aa2_hidden"
    if S.whatsapp_for(site, u) is None:
        return "no_provider"
    if S.quiet_now(t, S.agent_settings(site)):
        return "quiet_hours"
    if await sent_today(db, u["_id"], t) >= int(settings(site)["per_day"]):
        return "daily_cap"
    return None


async def _template(
    db, u: dict[str, Any], p: dict[str, Any], site: dict[str, Any], kind: str, params: list[str], t: datetime
) -> bool:
    name = f"nm7_{kind}"
    wa = S.whatsapp_for(site, u)
    if wa is None:
        return False
    params = [str(x)[:200] for x in params]
    try:
        mid = await wa.send_template(p["wa_id"], p["lang"], params, T.PAYLOADS[name], name=name)
    except P.SendError:
        log.warning("whatsapp updates: a %s message failed", kind)  # never the number or the token
        return False
    await _log(db, u["_id"], kind, T.template_text(name, p["lang"], params), msg_id=mid, t=t)
    return True


async def _text(db, u: dict[str, Any], p: dict[str, Any], site: dict[str, Any], kind: str, text: str,
                buttons: list[tuple[str, str]] | None = None) -> bool:  # fmt: skip
    """A reply inside the 24-hour window the person's tap opened (no template needed; not counted in the daily cap)."""
    wa = S.whatsapp_for(site, u)
    if wa is None or not p["wa_id"]:
        return False
    try:
        await wa.send_text(p["wa_id"], text, buttons)
    except P.SendError:
        log.warning("whatsapp updates: a reply failed")
        return False
    await _log(db, u["_id"], kind, text + "".join(f"\n[{b[1]}]" for b in buttons or []))
    return True


# --- opting in with a code -----------------------------------------------------------------------------------------------


async def send_code(db, u: dict[str, Any], site: dict[str, Any], number: str, lang: str, code: str) -> bool:
    """The code goes to the typed number over WhatsApp (nm7_verify). The log keeps only that a code was sent."""
    wa = S.whatsapp_for(site, u)
    if wa is None:
        return False
    try:
        mid = await wa.send_template(number, lang, [code], [], name="nm7_verify", url_params=[code])
    except P.SendError:
        log.warning("whatsapp updates: the code message failed")
        return False
    await set_prefs(db, u["_id"], pending_wa_id=number, lang=lang)
    await _log(db, u["_id"], "verify", "Verification code sent", msg_id=mid)
    return True


async def verified(db, u: dict[str, Any], p: dict[str, Any]) -> None:
    """The code matched: this number is theirs. Another account that had proved the same number loses it (the number
    moved), and replies, questions and jobs from before today are never told (no burst of old news)."""
    t = now()
    num = p["pending_wa_id"]
    await db[WA_UPDATE_PREFS].update_many(
        {"wa_id": num, "_id": {"$ne": u["_id"]}},
        {"$set": {"on": False, "wa_id": "", "verified_at": None, "updated_at": t}},
    )
    await set_prefs(
        db, u["_id"], wa_id=num, pending_wa_id="", verified_at=t, on=True, opt_out_at=None, replies_after=ms(t)
    )
    await db[AUTO_ITEMS].update_many(
        {"user_id": u["_id"], "state": "needs_answer", "wa_question_at": None}, {"$set": {"wa_question_at": t}}
    )
    await audit(db, u["_id"], "wa_updates.verified", target=u["_id"], data={"lang": p["lang"]})


# --- the daily pass ------------------------------------------------------------------------------------------------------


async def _reply_alert(db, u, p, site, t) -> bool:
    from app.autoapply import replies

    rows = [e for e in await replies.entries(db, u["_id"]) if (e["at"] or 0) > p["replies_after"] and not e.get("demo")]
    if not rows:
        return False
    newest = max(rows, key=lambda e: e["at"] or 0)
    ok = await _template(
        db, u, p, site, "reply", [_first(u), newest["company"] or "A company", newest["title"] or "your job"], t
    )
    if ok:
        await set_prefs(db, u["_id"], replies_after=int(newest["at"] or 0))
        p["replies_after"] = int(newest["at"] or 0)
    return ok


async def _question_alert(db, u, p, site, t) -> bool:
    it = await db[AUTO_ITEMS].find_one(
        {"user_id": u["_id"], "state": "needs_answer", "wa_question_at": None}, sort=[("updated_at", 1)]
    )
    if not it:
        return False
    ok = await _template(
        db, u, p, site, "question", [_first(u), it.get("title") or "a job", it.get("company") or "the company"], t
    )
    if ok:
        await db[AUTO_ITEMS].update_one({"_id": it["_id"]}, {"$set": {"wa_question_at": t}})
    return ok


async def _daily(db, u, p, site, t) -> bool:
    day = ist_day(t)
    if p["daily_day"] == day:
        return False
    new = (
        await db[AUTO_ITEMS]
        .find({"user_id": u["_id"], "state": "waiting_approval", "wa_told_at": None})
        .sort("score", -1)
        .to_list(200)
    )
    if not new:
        return False
    top = new[0]
    ok = await _template(
        db,
        u,
        p,
        site,
        "jobs_today",
        [_first(u), str(len(new)), top.get("title") or "a job", top.get("company") or "a company"],
        t,
    )
    if ok:
        await set_prefs(db, u["_id"], daily_day=day)
        await db[AUTO_ITEMS].update_many({"_id": {"$in": [i["_id"] for i in new]}}, {"$set": {"wa_told_at": t}})
    return ok


async def _weekly(db, u, p, site, t) -> bool:
    from app.autoapply import weekly

    wk = weekly.week_key(t)
    if not weekly.weekly_day(t) or p["week_key"] == wk:
        return False
    w = await weekly.week(db, u["_id"], t)
    if not weekly.worth_sending(w):
        return False
    ok = await _template(
        db,
        u,
        p,
        site,
        "week",
        [_first(u), str(w["sent"]), str(w["replies"]), str(w["interviews"]), str(w["approvals"])],
        t,
    )
    if ok:
        await set_prefs(db, u["_id"], week_key=wk)
    return ok


async def run(db, t: datetime | None = None) -> dict[str, int]:
    """Every automation pass: for each person with the channel on, at most per_day templates today, the most useful
    first (a reply, a question, today's jobs, the week). Nothing at all while the switch is OFF."""
    from app.site import get_site

    site = await get_site(db)
    counts: dict[str, int] = {}
    if not is_on(site):
        return counts
    t = t or now()
    async for row in db[WA_UPDATE_PREFS].find({"on": True, "verified_at": {"$ne": None}}).limit(BATCH):
        u = await db[USERS].find_one({"_id": row["_id"]}, USER_FIELDS)
        if not u:
            continue
        p = await prefs(db, u)
        for kind, step in (
            ("reply", _reply_alert),
            ("question", _question_alert),
            ("jobs_today", _daily),
            ("week", _weekly),
        ):
            why = await blocker(db, u, p, site, t)
            if why:
                counts[why] = counts.get(why, 0) + 1
                break
            try:
                if await step(db, u, p, site, t):
                    counts[kind] = counts.get(kind, 0) + 1
            except Exception:  # noqa: BLE001 — one person's problem never stops the pass
                log.exception("whatsapp updates: one step failed")
                counts["error"] = counts.get("error", 0) + 1
    return counts


# --- taps and replies (the signed webhook) -------------------------------------------------------------------------------

PAYLOAD = re.compile(r"nm7u:(show|stop|a|s)(?::([\w-]{1,64}))?")


def ours(inb: P.Inbound) -> bool:
    return (inb.payload or "").startswith("nm7u:")


async def _card(db, u, p, site, it: dict[str, Any]) -> bool:
    where = ""
    if it.get("job_id"):
        from app.core.db import JOBS

        j = await db[JOBS].find_one({"_id": it["job_id"]}, {"locations": 1, "remote": 1}) or {}
        where = ", ".join(j.get("locations") or []) or ("Remote" if j.get("remote") else "")
    text = T.msg(p["lang"], "card", title=it.get("title") or "", company=it.get("company") or "", where=f" ({where})" if where else "",
                 score=it.get("score") if it.get("score") is not None else "-")  # fmt: skip
    yes, no = T.CARD_BUTTONS[p["lang"]]
    return await _text(db, u, p, site, "card", text, [(f"nm7u:a:{it['_id']}", yes), (f"nm7u:s:{it['_id']}", no)])


async def _show(db, u, p, site) -> str:
    items = (
        await db[AUTO_ITEMS]
        .find({"user_id": u["_id"], "state": "waiting_approval"})
        .sort([("score", -1), ("updated_at", -1)])
        .to_list(CARDS + 50)
    )
    if not items:
        await _text(db, u, p, site, "none", T.msg(p["lang"], "none"))
        return "none_waiting"
    for it in items[:CARDS]:
        await _card(db, u, p, site, it)
    if len(items) > CARDS:
        await _text(db, u, p, site, "more", T.msg(p["lang"], "more", n=len(items) - CARDS))
    return "shown"


async def _approve(db, u, p, site, iid: str) -> str:
    """One tap = one application, through Auto Apply 2.0's own Approve (its checks, today's limit, the send)."""
    from app.autoapply import v2
    from app.core.errors import ApiError

    it = await db[AUTO_ITEMS].find_one({"_id": iid, "user_id": u["_id"]}, {"title": 1, "company": 1})
    if not it:
        await _text(db, u, p, site, "gone", T.msg(p["lang"], "gone"))
        return "gone"
    kw = {"title": it.get("title") or "", "company": it.get("company") or ""}
    try:
        state = await v2._approve_one(db, u["_id"], iid)
    except ApiError as e:
        if e.status == 404:
            await _text(db, u, p, site, "gone", T.msg(p["lang"], "gone"))
            return "gone"
        await _text(db, u, p, site, "not_now", T.msg(p["lang"], "not_now", why=e.message))
        return "approve_refused"
    await audit(db, u["_id"], "auto_apply.v2_approve", target=iid, data={"state": state, "via": "whatsapp"})
    try:
        await v2._partner_kick(db)
    except Exception:  # noqa: BLE001 — the application is approved either way; the background passes retry
        log.exception("whatsapp updates: the partner pass after an approval failed")
    await _text(db, u, p, site, "approved", T.msg(p["lang"], "queued" if state == "queued" else "approved", **kw))
    return "approved"


async def _skip(db, u, p, site, iid: str) -> str:
    from app.autoapply import v2

    it = await db[AUTO_ITEMS].find_one({"_id": iid, "user_id": u["_id"]}, {"title": 1, "company": 1})
    if not it or not await access.for_user(db, u["_id"], site) or not await v2.skip_item(db, u["_id"], iid):
        await _text(db, u, p, site, "gone", T.msg(p["lang"], "gone"))
        return "gone"
    await audit(db, u["_id"], "auto_apply.v2_skip", target=iid, data={"via": "whatsapp"})
    await _text(
        db,
        u,
        p,
        site,
        "skipped",
        T.msg(p["lang"], "skipped", title=it.get("title") or "", company=it.get("company") or ""),
    )
    return "skipped"


async def on_inbound(db, inb: P.Inbound) -> str | None:
    """A message from someone who proved their number for WhatsApp updates. → what happened, or None when it isn't
    for this channel (the calling agent reads it instead)."""
    from app.site import get_site

    mine = ours(inb)
    stop = inb.payload == "nm7u:stop" or (not inb.payload and is_stop(inb.text))
    if not mine and not stop:
        return None
    if inb.msg_id and await db[WA_UPDATE_LOGS].find_one({"msg_id": inb.msg_id}, {"_id": 1}):
        return "duplicate"  # Meta retries webhooks
    row = await db[WA_UPDATE_PREFS].find_one({"wa_id": S.wa_id(inb.phone), "verified_at": {"$ne": None}}, {"_id": 1})
    u = await db[USERS].find_one({"_id": row["_id"]}, USER_FIELDS) if row else None
    if not u:
        return "unknown_number" if mine else None
    site = await get_site(db)
    p = await prefs(db, u)
    m = PAYLOAD.fullmatch(inb.payload or "")
    action = m.group(1) if m else ""
    await _log(
        db, u["_id"], f"tap_{action}" if action else "text", inb.text or action, direction="in", msg_id=inb.msg_id
    )
    if stop:
        if not p["on"] and p["opt_out_at"]:
            return "already_stopped"
        await opt_out(db, u["_id"], "button" if inb.payload else "words")
        await _text(db, u, p, site, "stopped", T.msg(p["lang"], "stopped"))
        return "updates_stopped"
    if not is_on(site):
        return "updates_off"  # the switch is OFF: nothing is sent, not even a reply (a Stop above still counts)
    if not p["on"] or not await C.has(db, u["_id"], PURPOSE):
        await _text(db, u, p, site, "off", T.msg(p["lang"], "off"))
        return "updates_off"
    if action == "show":
        return await _show(db, u, p, site)
    if action in ("a", "s") and m and m.group(2):
        return await (_approve if action == "a" else _skip)(db, u, p, site, m.group(2))
    return "unknown_button"


# --- views ---------------------------------------------------------------------------------------------------------------


async def counts(db, since: datetime) -> dict[str, int]:
    out: dict[str, int] = {}
    async for r in await db[WA_UPDATE_LOGS].aggregate([
        {"$match": {"created_at": {"$gte": since}}}, {"$group": {"_id": {"k": "$kind", "d": "$dir"}, "n": {"$sum": 1}}},
    ]):  # fmt: skip
        k = r["_id"]["k"] if r["_id"]["d"] == "out" or str(r["_id"]["k"]).startswith("tap_") else f"in_{r['_id']['k']}"
        out[k] = out.get(k, 0) + int(r["n"])
    return out
