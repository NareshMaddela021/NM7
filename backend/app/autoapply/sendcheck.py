# ruff: noqa: E501  (plain-language texts)
"""Auto Apply v2 phase B: review before sending, and the proof receipt. Works with today's Chrome helper; Nm7 never
applies on a company's site itself: the helper fills the page and the candidate presses Submit there.

"Ready to send" (GET .../send): every prepared job (an open Jobs ready kit) with its hiring system (Workday,
Greenhouse, Lever ...), its match % and "All checked" or "N to check".

The review (GET .../send/{id}): every answer the helper will fill, each with where it came from:
  - "profile"  From your profile: the Job Profile (the name), the account email, your saved answers, your Always ask
               me answers (app/profile/always_ask.py);
  - "resume"   From your resume: the tailored resume's facts, the kit's ready answers and the cover note;
  - "unsure"   nm7 is not sure: a question with no saved answer (never guessed: the box is empty);
  - "checked"  Checked by you: an answer the candidate confirmed or changed here.
Unsure answers and risky ones (experience, CTC, salary, notice period, eligibility, work authorisation, visa,
relocation, disability) must be confirmed one by one (MUST). The name on the form is the Job Profile's name, never
the username. The resume is shown with Change (the tailored one, or one of the candidate's own resumes). Personal and
consent questions (gender, date of birth, disability ..., "I agree", "I confirm") are never filled: they are listed as
left for the candidate on the company's page.

Locked until done: "Send to the helper" stays locked until every MUST answer is checked AND the candidate ticked
"Everything above is true about me" (never pre-ticked). The server checks both again (409 "locked"). Any change after
that unticks the box and unlocks the answers again. Confirmed answers are remembered for next time (Always ask me
answers in the Job Profile, the rest in the saved answers and the helper's saved answers), and are still shown for
confirmation next time.

Once locked in, the kit the helper reads (onetap.kit) carries exactly those answers; the candidate still presses
Submit on the company's site. When they mark it applied (the page or the helper), the application in My applications
gets a receipt: the answers sent with their sources, the system, the resume, the timeline, and the optional screenshot
the helper took of the filled form (its own consent "receipt_screenshot", kept 180 days, in Download my data, erased
with the account). The candidate marks the application as interview or rejected from the receipt (the tracker's own
PATCH /api/me/applications/{key}).

Candidate (signed in; the list and the review behind the 2.0 switch):
  GET  /api/me/auto-apply/v2/send                         Ready to send
  GET  /api/me/auto-apply/v2/send/{id}                    the review
  POST /api/me/auto-apply/v2/send/{id}/confirm {key, value | answer | skip}   check one answer (remembered)
  POST /api/me/auto-apply/v2/send/{id}/resume {resumeId}  change the resume ("" = the tailored one)
  POST /api/me/auto-apply/v2/send/{id}/truth {truthful}   the tick
  POST /api/me/auto-apply/v2/send/{id}/submit             lock it in for the helper (409 "locked" until all is done)
  GET  /api/me/auto-apply/v2/receipt/{appKey}             the receipt of an application
  GET  /api/me/auto-apply/v2/receipt/{appKey}/screenshot  its screenshot (image)
  DELETE /api/me/auto-apply/v2/receipt/{appKey}/screenshot
Nm7 Apply helper (Authorization: Bearer nm7h_…):
  POST /api/helper/kits/{id}/screenshot {image, consent}  a JPEG / PNG of the filled form, only with the tick
"""

import base64
import re
import uuid
from typing import Any

from fastapi import Request, Response
from pydantic import Field

from app.audit import audit
from app.auth.deps import CustomerAuth
from app.autoapply import engine, helper, onetap, review
from app.core.db import APPLICATIONS, AUTO_ITEMS, DB, JOB_PROFILES, JOBS, RECEIPT_SHOTS, RESUMES, SEND_REVIEWS, USERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.profile import always_ask as AA
from app.trust import consent as C
from app.trust import retention as R

router = onetap.router
helper_router = onetap.helper

SOURCES = ("profile", "resume", "unsure", "checked")
RISKY = re.compile(
    r"experience|\bctc\b|salary|compensation|\bpay\b|notice|eligib|authori[sz]|visa|sponsor|disab|relocat|"
    r"citizen|nationality|\bwork permit\b",
    re.IGNORECASE,
)
MAX_VALUE = 2000
LIST_MAX = 25
SHOT_PURPOSE = "receipt_screenshot"
SHOT_TYPE = "receipt_screenshots"
SHOT_DAYS = 180
SHOT_MAX = 2_000_000  # bytes, decoded
REVIEW_TYPE = "send_reviews"
SKIPPED = "Left for you to fill on the company's page"

SYSTEMS = [  # (key, label, host pattern): the hiring system behind an apply link
    ("workday", "Workday", r"(^|\.)(myworkdayjobs|myworkdaysite|myworkday)\.com$"),
    ("greenhouse", "Greenhouse", r"(^|\.)greenhouse\.io$"),
    ("lever", "Lever", r"(^|\.)lever\.co$"),
    ("ashby", "Ashby", r"(^|\.)ashbyhq\.com$"),
    ("successfactors", "SuccessFactors", r"(^|\.)(successfactors\.(com|eu)|sapsf\.(com|eu|cn)|jobs\.sap\.com)$"),
    ("icims", "iCIMS", r"(^|\.)icims\.com$"),
    ("taleo", "Taleo", r"(^|\.)taleo\.net$"),
    ("smartrecruiters", "SmartRecruiters", r"(^|\.)smartrecruiters\.com$"),
    ("zoho", "Zoho Recruit", r"(^|\.)zohorecruit\.(com|in)$"),
    ("darwinbox", "Darwinbox", r"(^|\.)darwinbox\.(in|com)$"),
    ("keka", "Keka", r"(^|\.)keka\.com$"),
]

C.add_purpose(C.Purpose(SHOT_PURPOSE, "Screenshot of a filled application form",
    "When you tap it in the Nm7 Apply helper, it takes one picture of the company's form you filled and Nm7 keeps it "
    "with that application's receipt in My applications, only for you. We delete it after {days} days, at once when "
    "you delete it, and with your account.", 1, SHOT_TYPE))  # fmt: skip
R.register(R.DataType(SHOT_TYPE, "Screenshots of filled application forms (receipts)", SHOT_DAYS, 30, 365,
                      collection=RECEIPT_SHOTS, purpose=SHOT_PURPOSE,
                      note="Deleted 180 days after it was taken, at once when you delete it, and with the account"))  # fmt: skip
R.register(R.DataType(REVIEW_TYPE, "Your checks before sending (Auto Apply review)", 365, 90, 730,
                      collection=SEND_REVIEWS, field="updated_at",
                      note="Deleted a year after the last change; the receipt on the application stays with it"))  # fmt: skip


def system_of(host: str) -> tuple[str, str]:
    h = str(host or "").lower().removeprefix("www.")
    for key, label, pat in SYSTEMS:
        if h and re.search(pat, h):
            return key, label
    return "site", "Company site"


def risky(label: str) -> bool:
    return bool(RISKY.search(label or ""))


# ---------- building the review ----------


async def _job_profile_name(db, uid: str) -> str:
    jp = await db[JOB_PROFILES].find_one({"_id": uid}, {"data.personal.name": 1}) or {}
    return " ".join(str(((jp.get("data") or {}).get("personal") or {}).get("name") or "").split())[:120]


Q = {"q": True}  # a question (not a profile fact): a checked answer is remembered for next time


def qkey(label: str) -> str:
    """A question's row key from its words, so a check stays with the question wherever it comes from next."""
    return "x:" + review.qid(engine.norm(label))[1:]


def _row(
    key: str, label: str, value: str, source: str, *, must: bool = False, kind: str = "text", extra: dict | None = None
) -> dict[str, Any]:
    return {"key": key, "label": label, "value": str(value or "")[:MAX_VALUE], "source": source, "must": must,
            "kind": kind, **(extra or {})}  # fmt: skip


async def _base(db, u: dict[str, Any], it: dict[str, Any], j: dict[str, Any] | None) -> dict[str, Any]:
    """Every answer before the candidate's checks, the kit, and the personal / consent questions left for them."""
    uid = u["_id"]
    k = await onetap.kit(db, u, it, j, checked=False)
    answered, missing, left = await review.questions(db, u, it, j)
    rows: list[dict[str, Any]] = []
    # the name on the form: the Job Profile's name, never the username
    jp_name = await _job_profile_name(db, uid)
    resume_name = next((f["value"] for f in k["fields"] if f["key"] == "full_name"), "")
    if jp_name:
        rows.append(_row("name", "Full name", jp_name, "profile"))
    elif resume_name:
        rows.append(_row("name", "Full name", resume_name, "resume"))
    else:
        rows.append(_row("name", "Full name", "", "unsure", must=True))
    for f in k["fields"]:
        if f["key"] in ("full_name", "first_name", "last_name", "notice", "salary"):
            continue  # the name above; notice and salary are Always ask me answers below
        src = "profile" if f["key"] in ("email", "profile") else "resume"
        rows.append(_row(f"p:{f['key']}", f["label"], f["value"], src, must=risky(f["label"])))
    # the Always ask me answers: always shown, always confirmed, never guessed
    saved = await AA.get_answers(db, uid)
    for key in AA.KEYS:
        v = saved.get(key)
        rows.append(_row(f"aa:{key}", AA.LABELS[key], AA.text_of(key, v), "profile" if v not in (None, "") else "unsure",
                         must=True, kind="always", extra={"field": key, "saved": v}))  # fmt: skip
    seen = {engine.norm(r["label"]) for r in rows}
    for a in k["answers"]:
        if engine.norm(a["question"]) in seen:
            continue
        seen.add(engine.norm(a["question"]))
        rows.append(_row(qkey(a["question"]), a["question"], a["answer"], "resume", must=risky(a["question"]), extra=Q))
    for x in answered:
        if engine.norm(x["label"]) in seen:
            continue
        seen.add(engine.norm(x["label"]))
        rows.append(_row(qkey(x["label"]), x["label"], x["value"], "profile" if x["value"] else "unsure",
                         must=risky(x["label"]) or not x["value"], extra=Q))  # fmt: skip
    for q in missing:
        if engine.norm(q["text"]) in seen:
            continue
        seen.add(engine.norm(q["text"]))
        opts = [str(o.get("label") if isinstance(o, dict) else o) for o in q.get("options") or []][:30]
        rows.append(_row(qkey(q["text"]), q["text"], "", "unsure", must=True, extra={**Q, "options": opts}))
    if k["coverNote"]:
        rows.append(_row("cover", "Cover note", k["coverNote"], "resume", kind="long"))
    return {"kit": k, "rows": rows, "left": left}


async def _doc(db, uid: str, iid: str) -> dict[str, Any]:
    return await db[SEND_REVIEWS].find_one({"_id": iid, "user_id": uid}) or {}


def _apply_checks(rows: list[dict[str, Any]], doc: dict[str, Any]) -> list[dict[str, Any]]:
    checked = doc.get("checked") or {}
    out = []
    for r in rows:
        c = checked.get(_safe(r["key"]))
        if c:
            r = {**r, "value": SKIPPED if c.get("skip") else str(c.get("value") or ""), "source": "checked",
                 "skipped": bool(c.get("skip")), "checkedAt": ms(c.get("at"))}  # fmt: skip
        r["confirmed"] = bool(c)
        out.append(r)
    return out


async def _resumes(db, uid: str) -> list[dict[str, str]]:
    return [{"id": r["key"], "name": str(r.get("name") or "Resume")[:80]}
            async for r in db[RESUMES].find({"user_id": uid}, {"key": 1, "name": 1}).sort("created_at", 1).limit(20)]  # fmt: skip


async def _load(db, uid: str, iid: str, states: tuple[str, ...] = ("ready",)) -> tuple[dict, dict, dict | None]:
    u = await db[USERS].find_one({"_id": uid}, {"auto_apply": 1, "email": 1, "name": 1, "demo": 1}) or {"_id": uid}
    it = await db[AUTO_ITEMS].find_one({"_id": iid, "user_id": uid, "v2": True})
    if not it or it["state"] not in states:
        raise ApiError(404, "not_found", "This job isn’t waiting for you any more.")
    return u, it, await db[JOBS].find_one({"_id": it["job_id"]})


async def build(db, uid: str, iid: str) -> dict[str, Any]:
    u, it, j = await _load(db, uid, iid)
    base = await _base(db, u, it, j)
    doc = await _doc(db, uid, iid)
    rows = _apply_checks(base["rows"], doc)
    k = base["kit"]
    left = sum(1 for r in rows if r["must"] and not r["confirmed"])
    truthful = bool(doc.get("truthful"))
    sys_key, sys_label = system_of(k["applyHost"])
    resume_key = doc.get("resume_key") or ""
    resumes = await _resumes(db, uid)
    chosen = next((r for r in resumes if r["id"] == resume_key), None)
    return {
        "id": iid,
        "job": k["job"],
        "score": it.get("score"),
        "system": sys_key,
        "systemLabel": sys_label,
        "applyUrl": k["applyUrl"],
        "closed": k["closed"],
        "items": rows,
        "left": [{"text": x["text"], "why": x["why"]} for x in base["left"]],
        "toCheck": left,
        "allChecked": left == 0,
        "truthful": truthful,
        "locked": left > 0 or not truthful,
        "submittedAt": ms(doc.get("submitted_at")),
        "resume": {
            "id": chosen["id"] if chosen else "",
            "name": chosen["name"] if chosen else ((k["resume"] or {}).get("name") or ""),
            "tailored": not chosen,
            "options": resumes,
        },  # fmt: skip
    }


# ---------- the list ----------


async def listing(db, uid: str) -> dict[str, Any]:
    cards = [c for c in await onetap.cards(db, uid) if not c["closed"]][:LIST_MAX]
    docs = {
        d["_id"]: d async for d in db[SEND_REVIEWS].find({"_id": {"$in": [c["id"] for c in cards]}, "user_id": uid})
    }
    out = []
    for c in cards:
        try:
            b = await build(db, uid, c["id"])
        except ApiError:
            continue
        key, label = b["system"], b["systemLabel"]
        out.append({"id": c["id"], "job": c["job"], "score": c.get("score"), "system": key, "systemLabel": label,
                    "toCheck": b["toCheck"], "allChecked": b["allChecked"],
                    "ready": bool((docs.get(c["id"]) or {}).get("submitted_at"))})  # fmt: skip
    return {"items": out}


# ---------- the candidate's checks ----------


async def _touch(db, uid: str, it: dict[str, Any], sets: dict[str, Any], unset: dict[str, Any] | None = None) -> None:
    """Any change unticks "Everything above is true about me" and unlocks the answers again."""
    t = now()
    update: dict[str, Any] = {
        "$set": {
            **sets,
            "user_id": uid,
            "item_id": it["_id"],
            "job_id": it["job_id"],
            "truthful": False,
            "updated_at": t,
        },
        "$unset": {"submitted_at": "", "sent": "", **(unset or {})},
        "$setOnInsert": {"created_at": t},
    }
    await db[SEND_REVIEWS].update_one({"_id": it["_id"]}, update, upsert=True)
    await db[AUTO_ITEMS].update_one({"_id": it["_id"]}, {"$unset": {"send_checked_at": ""}})


class ConfirmIn(CamelModel):
    key: str = Field(min_length=1, max_length=80)
    value: str | None = Field(None, max_length=MAX_VALUE)  # kept as shown when left out
    answer: AA.AnswersIn | None = None  # an Always ask me answer, in its own form
    skip: bool = False  # leave it for me on the company's page (never filled)


async def confirm(db, uid: str, iid: str, body: ConfirmIn) -> dict[str, Any]:
    u, it, j = await _load(db, uid, iid)
    base = await _base(db, u, it, j)
    row = next((r for r in base["rows"] if r["key"] == body.key), None)
    if not row:
        raise ApiError(404, "not_found", "That answer isn’t on this application any more.")
    remembered: list[str] = []
    if body.skip:
        if row["key"] == "name":
            raise ApiError(400, "name_needed", "Your name is needed on every application.")
        value = ""
    elif row["kind"] == "always":
        field = row["field"]
        given = body.answer.model_dump(exclude_none=True) if body.answer else {}
        if field in given:
            v = given[field]
            if field in ("current_ctc", "expected_ctc"):
                v = round(float(v), 2)
            value = AA.text_of(field, v)
            remembered = await AA.remember(db, uid, {field: v})  # remembered in the Job Profile for next time
        elif row["value"]:
            value = row["value"]  # the saved answer, confirmed as it is
        else:
            raise ApiError(400, "answer_needed", f"Answer “{row['label']}”, or leave it for the company's page.")
    else:
        value = (
            " ".join(str(body.value if body.value is not None else row["value"]).split())
            if row["kind"] != "long"
            else str(body.value if body.value is not None else row["value"]).strip()
        )
        if not value:
            raise ApiError(400, "answer_needed", f"Answer “{row['label']}”, or leave it for the company's page.")
        if row.get("options") and value not in row["options"]:
            raise ApiError(400, "pick_one", "Pick one of the choices the company gives.")
        value = helper.plain(value)[:MAX_VALUE] if row["kind"] != "long" else value[:MAX_VALUE]
        if row.get("q") and not helper.SENSITIVE.search(row["label"]):
            # remembered for next time: the saved answers (Auto Apply) and the helper's saved answers
            await db[USERS].update_one(
                {"_id": uid}, {"$set": {f"auto_apply.answers.{engine.norm(row['label'])}": value}}
            )
            await helper.save_answer(db, uid, iid, row["label"], value, "typed")
            remembered = [row["label"]]
    await _touch(db, uid, it, {f"checked.{_safe(body.key)}": {"value": value, "skip": body.skip, "at": now()}})
    await audit(db, uid, "auto_apply.v2_send_checked", target=iid, data={"key": body.key, "skip": body.skip})
    return {**(await build(db, uid, iid)), "remembered": remembered}


def _safe(key: str) -> str:
    """A row key as a Mongo field name (no dots, no leading $)."""
    return key.replace(".", "_").replace("$", "_")


async def set_resume(db, uid: str, iid: str, resume_id: str) -> dict[str, Any]:
    _, it, _ = await _load(db, uid, iid)
    if resume_id and not await db[RESUMES].find_one({"user_id": uid, "key": resume_id}, {"_id": 1}):
        raise ApiError(404, "not_found", "That resume isn’t in your account.")
    await _touch(db, uid, it, {"resume_key": resume_id} if resume_id else {}, None if resume_id else {"resume_key": ""})
    return await build(db, uid, iid)


async def set_truth(db, uid: str, iid: str, truthful: bool) -> dict[str, Any]:
    _, it, _ = await _load(db, uid, iid)
    if truthful:
        t = now()
        await db[SEND_REVIEWS].update_one(
            {"_id": iid},
            {"$set": {"user_id": uid, "item_id": iid, "job_id": it["job_id"], "truthful": True, "truthful_at": t, "updated_at": t},
             "$setOnInsert": {"created_at": t}},
            upsert=True,
        )  # fmt: skip
    else:
        await _touch(db, uid, it, {})
    return await build(db, uid, iid)


async def submit(db, uid: str, iid: str) -> dict[str, Any]:
    """Locks the checked answers in for the helper. Refused until every MUST answer is checked and the box ticked."""
    b = await build(db, uid, iid)
    if b["closed"]:
        raise ApiError(409, "closed", "This job has closed.")
    if b["locked"]:
        why = f"{b['toCheck']} answer{'s' if b['toCheck'] != 1 else ''} still to check." if b["toCheck"] else ""
        why += (" " if why else "") + ("" if b["truthful"] else "Tick “Everything above is true about me”.")
        raise ApiError(409, "locked", why.strip(), extra={"toCheck": b["toCheck"], "truthful": b["truthful"]})
    t = now()
    sent = [{"key": r["key"], "label": r["label"], "value": r["value"], "source": r["source"],
             **({"skipped": True} if r.get("skipped") else {})} for r in b["items"]]  # fmt: skip
    await db[SEND_REVIEWS].update_one(
        {"_id": iid, "user_id": uid},
        {
            "$set": {
                "submitted_at": t,
                "sent": sent,
                "system": b["system"],
                "resume_name": b["resume"]["name"],
                "updated_at": t,
            }
        },
    )
    await db[AUTO_ITEMS].update_one({"_id": iid}, {"$set": {"send_checked_at": t}})
    await audit(db, uid, "auto_apply.v2_send_locked", target=iid, data={"answers": len(sent)})
    return {**b, "submittedAt": ms(t), "locked": False}


# ---------- the kit the helper reads ----------


FIELD_OF = {"aa:notice": "notice", "aa:expected_ctc": "salary"}


async def override_kit(db, uid: str, iid: str, k: dict[str, Any]) -> dict[str, Any]:
    """Once locked in, the kit carries exactly the answers the candidate checked: the helper fills those."""
    doc = await db[SEND_REVIEWS].find_one({"_id": iid, "user_id": uid}, {"sent": 1, "submitted_at": 1})
    if not doc or not doc.get("submitted_at"):
        return {**k, "checked": False}
    fields = {f["key"]: dict(f) for f in k["fields"]}
    labels = {key: (label, ac) for key, label, ac in onetap.FIELDS}
    answers: list[dict[str, str]] = []
    for r in doc.get("sent") or []:
        key, value = r["key"], "" if r.get("skipped") else r["value"]
        if key == "name":
            parts = value.split()
            for fk, fv in (
                ("full_name", value),
                ("first_name", parts[0] if parts else ""),
                ("last_name", " ".join(parts[1:])),
            ):
                fields[fk] = {"key": fk, "label": labels[fk][0], "value": fv, "autocomplete": labels[fk][1]}
        elif key.startswith("p:") or key in FIELD_OF:
            fk = FIELD_OF.get(key) or key[2:]
            if fk in labels:
                fields[fk] = {"key": fk, "label": labels[fk][0], "value": value, "autocomplete": labels[fk][1]}
        elif key == "cover":
            k = {**k, "coverNote": value}
        elif value:
            answers.append({"question": r["label"], "answer": value})
    return {
        **k,
        "fields": [f for f in fields.values() if str(f.get("value") or "").strip()],
        "answers": answers,
        "checked": True,
    }


async def chosen_resume(db, uid: str, iid: str) -> dict[str, Any] | None:
    """The candidate's own resume chosen with Change (None = the tailored one)."""
    doc = await db[SEND_REVIEWS].find_one({"_id": iid, "user_id": uid}, {"resume_key": 1})
    if not doc or not doc.get("resume_key"):
        return None
    return await db[RESUMES].find_one({"user_id": uid, "key": doc["resume_key"]}, {"data": 1, "name": 1})


# ---------- the receipt ----------


async def receipt_for(db, uid: str, iid: str) -> dict[str, Any] | None:
    """What goes on the application when it is marked applied (None when the answers were never locked in)."""
    doc = await db[SEND_REVIEWS].find_one({"_id": iid, "user_id": uid})
    if not doc or not doc.get("submitted_at"):
        return None
    it = await db[AUTO_ITEMS].find_one({"_id": iid}, {"created_at": 1, "helper_fill": 1}) or {}
    return {"item_id": iid, "sent": doc.get("sent") or [], "system": doc.get("system") or "site",
            "resume_name": doc.get("resume_name") or "", "prepared_at": it.get("created_at"),
            "checked_at": doc["submitted_at"], "truthful_at": doc.get("truthful_at"),
            "filled_at": (it.get("helper_fill") or {}).get("at")}  # fmt: skip


STEP = {"prepared": "Prepared by nm7", "checked": "Checked by you", "filled": "Filled by the Chrome helper",
        "applied": "You pressed Submit on the company's site", "interview": "Interview", "rejected": "Rejected",
        "offer": "Offer", "shortlisted": "Shortlisted", "viewed": "Viewed", "saved": "Saved", "opened": "Opened",
        "no_reply": "No reply"}  # fmt: skip


async def receipt(db, uid: str, key: str) -> dict[str, Any]:
    a = await db[APPLICATIONS].find_one({"user_id": uid, "key": key})
    if not a or not a.get("receipt"):
        raise ApiError(404, "not_found", "There is no receipt for this application.")
    r = a["receipt"]
    steps = [("prepared", r.get("prepared_at")), ("checked", r.get("checked_at")), ("filled", r.get("filled_at"))]
    steps += [(s.get("status"), s.get("at")) for s in a.get("timeline") or []]
    timeline = [
        {"step": s, "label": STEP.get(s, str(s).replace("_", " ").capitalize()), "at": ms(t)}
        for s, t in steps
        if s and t
    ]
    timeline.sort(key=lambda x: x["at"] or 0)
    shot = await db[RECEIPT_SHOTS].find_one({"user_id": uid, "item_id": r.get("item_id")}, {"data": 0})
    return {
        "key": key,
        "company": a.get("company") or "",
        "role": a.get("role") or "",
        "status": a.get("status") or "",
        "system": system_label(r.get("system")),
        "resumeName": r.get("resume_name") or a.get("resume_name") or "",
        "answers": [
            {
                "label": x["label"],
                "value": x["value"],
                "source": x["source"] if x["source"] in SOURCES else "resume",
                "skipped": bool(x.get("skipped")),
            }
            for x in r.get("sent") or []
            if x.get("key") != "cover"
        ],  # fmt: skip
        "coverNote": next((x["value"] for x in r.get("sent") or [] if x.get("key") == "cover"), ""),
        "timeline": timeline,
        "screenshot": {"at": ms(shot["created_at"]), "size": shot.get("size", 0)} if shot else None,
        "screenshotDays": R.days_for(await _site(db), SHOT_TYPE),
        "canMark": a.get("channel") != "nm7",
    }


async def _site(db) -> dict[str, Any]:
    from app.site import get_site

    return await get_site(db)


def system_label(key: str | None) -> str:
    return next((label for k, label, _ in SYSTEMS if k == key), "Company site")


# ---------- the screenshot ----------


def _image(data_url: str) -> tuple[str, bytes]:
    m = re.match(r"^data:(image/(?:png|jpeg));base64,([A-Za-z0-9+/=\s]+)$", data_url or "")
    if not m:
        raise ApiError(400, "bad_image", "Only a PNG or JPEG picture can be saved.")
    try:
        raw = base64.b64decode(m.group(2), validate=False)
    except ValueError:
        raise ApiError(400, "bad_image", "Only a PNG or JPEG picture can be saved.") from None
    if len(raw) > SHOT_MAX:
        raise ApiError(413, "too_large", "The picture is too large.")
    ok = raw.startswith(b"\x89PNG\r\n\x1a\n") if m.group(1) == "image/png" else raw.startswith(b"\xff\xd8\xff")
    if not ok:
        raise ApiError(400, "bad_image", "Only a PNG or JPEG picture can be saved.")
    return m.group(1), raw


async def save_shot(db, uid: str, iid: str, data_url: str, consent: bool) -> dict[str, Any]:
    it = await db[AUTO_ITEMS].find_one({"_id": iid, "user_id": uid, "v2": True}, {"_id": 1})
    if not it:
        raise ApiError(404, "not_found", "This job isn’t waiting for you any more.")
    if not await C.has(db, uid, SHOT_PURPOSE):
        if not consent:
            raise ApiError(400, "consent_needed", "Tick the box to agree first.")
        await C.grant(db, uid, SHOT_PURPOSE, "helper", age_gate=False)
    mime, raw = _image(data_url)
    await db[RECEIPT_SHOTS].delete_many({"user_id": uid, "item_id": iid})
    await db[RECEIPT_SHOTS].insert_one({"_id": uuid.uuid4().hex, "user_id": uid, "item_id": iid, "mime": mime,
                                         "data": raw, "size": len(raw), "created_at": now()})  # fmt: skip
    await audit(db, uid, "auto_apply.v2_receipt_screenshot", target=iid, data={"size": len(raw)})
    return {"saved": True, "keepDays": R.days_for(await _site(db), SHOT_TYPE)}


async def _shot_of(db, uid: str, key: str) -> dict[str, Any] | None:
    a = await db[APPLICATIONS].find_one({"user_id": uid, "key": key}, {"receipt.item_id": 1})
    iid = ((a or {}).get("receipt") or {}).get("item_id")
    return await db[RECEIPT_SHOTS].find_one({"user_id": uid, "item_id": iid}) if iid else None


async def export(db, uid: str) -> dict[str, Any]:
    """For "Download my data": the checks before sending, and each screenshot (the picture itself, as a data URL)."""
    from app.hire.vetting.trust import _clean

    shots = [{"itemId": s["item_id"], "at": s["created_at"].isoformat(), "mime": s["mime"], "size": s.get("size", 0),
              "image": f"data:{s['mime']};base64,{base64.b64encode(s['data']).decode()}"}
             async for s in db[RECEIPT_SHOTS].find({"user_id": uid})]  # fmt: skip
    return {
        "checks": [_clean(d, ("user_id",)) async for d in db[SEND_REVIEWS].find({"user_id": uid})],
        "screenshots": shots,
    }


# ---------- endpoints ----------


@router.get("/send")
async def get_send(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await onetap._allowed(db, auth.user.id)
    return await listing(db, auth.user.id)


@router.get("/send/{iid}")
async def get_send_one(iid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await onetap._allowed(db, auth.user.id)
    return await build(db, auth.user.id, iid)


@router.post("/send/{iid}/confirm")
async def post_confirm(iid: str, body: ConfirmIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await onetap._allowed(db, auth.user.id)
    return await confirm(db, auth.user.id, iid, body)


class ResumeIn(CamelModel):
    resume_id: str = Field("", max_length=40)


@router.post("/send/{iid}/resume")
async def post_resume(iid: str, body: ResumeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await onetap._allowed(db, auth.user.id)
    return await set_resume(db, auth.user.id, iid, body.resume_id)


class TruthIn(CamelModel):
    truthful: bool = False


@router.post("/send/{iid}/truth")
async def post_truth(iid: str, body: TruthIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await onetap._allowed(db, auth.user.id)
    return await set_truth(db, auth.user.id, iid, body.truthful)


@router.post("/send/{iid}/submit")
async def post_submit(iid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await onetap._allowed(db, auth.user.id)
    return await submit(db, auth.user.id, iid)


@router.get("/receipt/{key}")
async def get_receipt(key: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await receipt(db, auth.user.id, key)


@router.get("/receipt/{key}/screenshot")
async def get_shot(key: str, auth: CustomerAuth, db: DB) -> Response:
    s = await _shot_of(db, auth.user.id, key)
    if not s:
        raise ApiError(404, "not_found", "No screenshot for this application.")
    return Response(s["data"], media_type=s["mime"], headers={"Cache-Control": "private, no-store"})


@router.delete("/receipt/{key}/screenshot")
async def delete_shot(key: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    s = await _shot_of(db, auth.user.id, key)
    if s:
        await db[RECEIPT_SHOTS].delete_one({"_id": s["_id"]})
        await audit(db, auth.user.id, "auto_apply.v2_receipt_screenshot_deleted", target=s["item_id"])
    return await receipt(db, auth.user.id, key)


class ShotIn(CamelModel):
    image: str = Field(max_length=3_000_000)
    consent: bool = False


@helper_router.post("/kits/{iid}/screenshot")
async def helper_shot(iid: str, body: ShotIn, request: Request, db: DB) -> dict[str, Any]:
    tok = await onetap.helper_token(request, db, "applied:write")
    return await save_shot(db, tok["user_id"], iid, body.image, body.consent)
