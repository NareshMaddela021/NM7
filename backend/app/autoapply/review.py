# ruff: noqa: E501  (plain-language texts)
"""The review drawer (Auto Apply 2.0): every answer Nm7 will send, or the candidate will paste, for one application,
how many are ready ("X of Y ready"), and only the questions still missing, asked one by one. Used from the Approve
tab, Jobs ready, and the Nm7 Apply helper's flow (the Jobs ready page the helper opens).

What is listed (all from the candidate's own data, nothing invented):
  - the apply kit (onetap.kit): the ready answers, the profile fields one by one and the cover note;
  - the job's own screening questions (answered from the saved answers, or missing);
  - a company form's questions Nm7 couldn't fill (A5, `form_missing`);
  - the labels the Nm7 Apply helper couldn't fill on the company's page, when the candidate switched on the
    helper's miss report (stored on their own kit by helper.misses, `helper_unfilled`).

Never guessed: a missing question is only asked, never filled in. Consent and declaration questions ("I agree to
the terms", "I confirm the above is true", any box to tick on the company's page) and personal questions (gender,
date of birth …) on a company's form are never asked and never saved: they are listed as "left for you" and the
candidate answers them on the company's page. Saving them would let a later form be ticked for them.

Saved answers go to the store Auto Apply already uses (users.auto_apply.answers, keyed by engine.norm of the
question; Vetting Trust T6's Work preferences follow a template answer), and a written answer also to the kit's
ready answers and the helper's saved answers (helper.save_answer), so the next job and the helper fill it.

Candidate (signed in, behind the 2.0 switch):
  GET  /api/me/auto-apply/v2/review/{id}                   the drawer: answers, progress, missing, left for you
  POST /api/me/auto-apply/v2/review/{id}/answers {answers} save answers to missing questions → the drawer again
"""

import re
from typing import Any

from pydantic import Field

from app.audit import audit
from app.auth.deps import CustomerAuth
from app.autoapply import engine, helper, onetap
from app.core.db import AUTO_ITEMS, DB, HELPER_ANSWERS, JOBS, USERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel

STATES = ("waiting_approval", "ready", "needs_answer", "queued")  # Approve, Jobs ready (and Waiting, read only)
MAX_TEXT = 500
# a consent, declaration or "tick to confirm" question: always the candidate's own, never asked here, never saved
CONSENT = re.compile(
    r"consent|\bagree|declar|terms (?:and|&) conditions|terms of (?:use|service)|privacy (?:policy|notice)|"
    r"acknowledg|\bi (?:hereby|confirm|certify|understand|accept|authori[sz]e)\b|\bauthori[sz]e\b|undertak|"
    r"true (?:and|&) (?:correct|complete|accurate)|best of my knowledge|background (?:check|verification)",
    re.IGNORECASE,
)
CHOICE_TYPES = {"select", "radio", "combobox", "listbutton"}


def qid(text: str) -> str:
    """A helper label as a question id (the same text → the same id)."""
    from app.autoapply.forms.page import qid as form_qid

    return "h" + form_qid(text)[1:]


def _left(text: str, where: str) -> dict[str, Any]:
    return {"text": text, "why": where}


def _known(text: str, saved: dict[str, Any], helper_saved: list[dict[str, str]]) -> str:
    """An answer the candidate already saved for this question (exact, or the helper's "similar question")."""
    v = saved.get(engine.norm(text))
    if v not in (None, ""):
        return str(v)
    best = max(helper_saved, key=lambda s: helper.similar(s["question"], text), default=None)
    if best and helper.similar(best["question"], text) >= helper.SIMILAR:
        return best["answer"]
    return ""


async def _user(db, uid: str) -> dict[str, Any]:
    return await db[USERS].find_one({"_id": uid}, {"auto_apply": 1, "email": 1, "name": 1, "demo": 1}) or {"_id": uid}


async def _load(db, uid: str, iid: str) -> tuple[dict[str, Any], dict[str, Any] | None]:
    it = await db[AUTO_ITEMS].find_one({"_id": iid, "user_id": uid, "v2": True})
    if not it or it["state"] not in STATES:
        raise ApiError(404, "not_found", "This job isn’t waiting for you any more.")
    return it, await db[JOBS].find_one({"_id": it["job_id"]})


async def questions(db, u: dict[str, Any], it: dict[str, Any], j: dict[str, Any] | None):
    """(answered questions as {label, value, source}, missing questions, left for the candidate)."""
    from app.autoapply.forms import service as forms
    from app.companies import questions as qmod

    saved = (u.get("auto_apply") or {}).get("answers") or {}
    rows = await db[HELPER_ANSWERS].find({"user_id": u["_id"]}).sort("at", -1).to_list(helper.SAVED_MAX)
    helper_saved = [{"question": r["question"], "answer": r["answer"]} for r in rows]
    answered: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    left: list[dict[str, Any]] = []
    # 1. the job's own screening questions (a company on Nm7 asked them; never a consent box)
    qs = (j or {}).get("questions") or []
    if qs:
        ok, miss = await engine.saved_answers(u, j or {})
        for q in qmod.public(qs):
            if q["id"] in ok:
                answered.append(
                    {"key": f"q:{q['id']}", "label": q["text"], "value": str(ok[q["id"]]), "source": "saved"}
                )
            elif CONSENT.search(q["text"]):
                left.append(_left(q["text"], "consent"))
            elif any(m["id"] == q["id"] for m in miss):
                missing.append({**q, "source": "job"})
    # 2. a company form's questions Nm7 couldn't fill (A5)
    open_ids = {q["id"] for q in forms.open_questions(it, u)}
    for q in it.get("form_missing") or []:
        text = str(q.get("text") or "")
        if CONSENT.search(text):
            left.append(_left(text, "consent"))
        elif helper.SENSITIVE.search(text):
            left.append(_left(text, "personal"))
        elif q["id"] in open_ids:
            missing.append(
                {"id": q["id"], "text": text, "kind": q["kind"], "options": q.get("options") or [], "source": "form"}
            )
        else:
            answered.append(
                {
                    "key": f"f:{q['id']}",
                    "label": text,
                    "value": str(saved.get(engine.norm(text), "")),
                    "source": "saved",
                }
            )
    # 3. fields the Nm7 Apply helper couldn't fill on the company's page (only with the miss report switched on)
    seen = {engine.norm(m["text"]) for m in missing}
    for x in it.get("helper_unfilled") or []:
        text, kind = str(x.get("label") or ""), str(x.get("type") or "text")
        if not text or engine.norm(text) in seen:
            continue
        seen.add(engine.norm(text))
        if kind == "checkbox" or CONSENT.search(text):
            left.append(_left(text, "consent"))  # a box to tick is always the candidate's own
        elif kind == "file":
            left.append(_left(text, "file"))
        elif helper.SENSITIVE.search(text):
            left.append(_left(text, "personal"))
        elif v := _known(text, saved, helper_saved):
            answered.append({"key": f"h:{qid(text)}", "label": text, "value": v, "source": "saved"})
        else:
            missing.append({"id": qid(text), "text": text, "kind": "number" if kind == "number" else "text",
                            "options": [], "source": "helper", "choice": kind in CHOICE_TYPES})  # fmt: skip
    return answered, missing, left


async def to_answer(db, uid: str, ids: list[str]) -> dict[str, int]:
    """How many questions each listed application still has for the candidate (the "Review answers (N)" button)."""
    items = await db[AUTO_ITEMS].find({"_id": {"$in": ids}, "user_id": uid}).to_list(len(ids) or 1)
    if not items:
        return {}
    jobs = {j["_id"]: j async for j in db[JOBS].find({"_id": {"$in": [i["job_id"] for i in items]}}, {"questions": 1})}
    u = await _user(db, uid)
    out: dict[str, int] = {}
    for it in items:
        j = jobs.get(it["job_id"])
        if it.get("helper_unfilled") or it.get("form_missing") or (j or {}).get("questions"):
            out[it["_id"]] = len((await questions(db, u, it, j))[1])
    return out


async def drawer(db, uid: str, iid: str) -> dict[str, Any]:
    u = await _user(db, uid)
    it, j = await _load(db, uid, iid)
    k = await onetap.kit(db, u, it, j)
    answered, missing, left = await questions(db, u, it, j)
    in_kit = {engine.norm(a["question"]) for a in k["answers"]}
    items: list[dict[str, Any]] = [
        *(
            {"key": f"a:{i}", "label": a["question"], "value": a["answer"], "source": "kit"}
            for i, a in enumerate(k["answers"])
        ),
        *(x for x in answered if engine.norm(x["label"]) not in in_kit),  # saved back to the kit too: listed once
        *({"key": f"p:{f['key']}", "label": f["label"], "value": f["value"], "source": "profile"} for f in k["fields"]),
    ]
    if k["coverNote"]:
        items.append({"key": "cover", "label": "Cover note", "value": k["coverNote"], "source": "cover"})
    items = [x for x in items if str(x["value"]).strip()]
    fill = it.get("helper_fill") or {}
    return {
        "id": it["_id"],
        "state": it["state"],
        "job": k["job"],
        "closed": k["closed"],
        "items": items,
        "missing": missing,
        "left": left,
        "ready": len(items),
        "total": len(items) + len(missing),
        "helperFill": {"filled": int(fill.get("filled") or 0), "total": int(fill.get("total") or 0)} if fill else None,
    }


async def save(db, uid: str, iid: str, given: dict[str, Any]) -> dict[str, Any]:
    """Answers to the missing questions only, checked like everywhere else; consent and personal ones are never saved."""
    from app.companies import questions as qmod

    u = await _user(db, uid)
    it, j = await _load(db, uid, iid)
    _, missing, _ = await questions(db, u, it, j)
    asked = [q for q in missing if q["id"] in (given or {})]
    if not asked:
        raise ApiError(400, "empty", "There is nothing to save.")
    fixed = [q for q in asked if q["kind"] in ("yesno", "number", "choice")]
    clean, problems = qmod.answers_for(fixed, given)
    for q in asked:
        if q["kind"] != "text":
            continue
        v = " ".join(str(given.get(q["id"]) or "").split())
        if not v or len(v) > MAX_TEXT:
            problems.append(f"Answer: {q['text']}")
            continue
        clean[q["id"]] = helper.plain(v)[:MAX_TEXT] or v
    if problems:
        raise ApiError(400, "answers", " ".join(problems), extra={"problems": problems})
    job_qs = [q for q in asked if q["source"] == "job" and q["id"] in clean]
    sets = {f"auto_apply.answers.{engine.norm(q['text'])}": clean[q["id"]] for q in asked if q["id"] in clean}
    await db[USERS].update_one({"_id": uid}, {"$set": sets})
    if job_qs:
        from app.trust import access as trust_access

        if await trust_access.for_user(db, uid):  # Vetting Trust T6: a template answer updates Work preferences
            from app.trust import workprefs

            full = [q for q in (j or {}).get("questions") or [] if q["id"] in {x["id"] for x in job_qs}]
            await workprefs.remember(db, uid, full, {q["id"]: clean[q["id"]] for q in job_qs})
    for q in asked:  # written answers also go to the kit and the helper's saved answers (it fills them next time)
        if q["kind"] == "text" and q["id"] in clean and not helper.SENSITIVE.search(q["text"]):
            await helper.save_answer(db, uid, iid, q["text"], clean[q["id"]], "typed")
    await audit(db, uid, "auto_apply.v2_review_saved", target=iid, data={"saved": len(clean)})
    return {**(await drawer(db, uid, iid)), "saved": len(clean)}


# ---------- endpoints ----------


class SaveIn(CamelModel):
    answers: dict[str, str | int] = Field(default_factory=dict, max_length=30)


router = onetap.router


@router.get("/review/{iid}")
async def get_review(iid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await onetap._allowed(db, auth.user.id)
    return await drawer(db, auth.user.id, iid)


@router.post("/review/{iid}/answers")
async def post_review(iid: str, body: SaveIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await onetap._allowed(db, auth.user.id)
    return await save(db, auth.user.id, iid, body.answers)
