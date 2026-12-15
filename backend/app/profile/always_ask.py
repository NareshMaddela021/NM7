"""Auto Apply v2 phase A: the "Always ask me" answers, saved once in the Job Profile.

Six answers company forms ask again and again and that Nm7 must never guess: total experience, current CTC, expected
CTC, notice period, willing to relocate, and work authorisation. The candidate types them once here; Auto Apply and
the review before sending (phase B) show them for confirmation every time ("Always ask me"), never fill them silently.

Kept apart from the Job Profile's own data on purpose: they are never on a share link, never shown to an expert and
never in a resume. Sensitive (CTC): stored only for the person, changes are audit-logged with the names of the answers
only (never the values), in "Download my data" (export), erased with the account (the retention schedule's erase),
and deleted after KEEP_DAYS without a change (retention).

Candidate (signed in):
  GET    /api/me/job-profile/always-ask             the answers (as saved and as the words a form gets) and the choices
  PUT    /api/me/job-profile/always-ask {answers, clear}   save some (each checked), clear some
  DELETE /api/me/job-profile/always-ask             forget them all
"""

from typing import Any, Literal

from fastapi import APIRouter, Request
from pydantic import Field

from app.audit import audit
from app.auth.deps import CustomerAuth
from app.auth.sessions import client_ip
from app.core.db import ALWAYS_ASK, DB
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.trust import retention as R

router = APIRouter(prefix="/api/me/job-profile/always-ask", tags=["job profile"])

DATA_TYPE = "always_ask"
KEEP_DAYS = 730  # two years without a change

KEYS = ("experience", "current_ctc", "expected_ctc", "notice", "relocate", "work_auth")
LABELS = {
    "experience": "Total experience",
    "current_ctc": "Current CTC",
    "expected_ctc": "Expected CTC",
    "notice": "Notice period",
    "relocate": "Willing to relocate",
    "work_auth": "Work authorisation",
}
NOTICE = {
    "immediate": "Can join immediately",
    "15_days": "15 days",
    "30_days": "30 days",
    "60_days": "60 days",
    "90_days": "90 days",
    "more_90": "More than 90 days",
}
RELOCATE = {"yes": "Yes, willing to relocate", "no": "No, not willing to relocate"}
WORK_AUTH = {
    "india": "Authorised to work in India, no sponsorship needed",
    "sponsorship": "Needs a visa or sponsorship to work in India",
}
CTC_MAX = 500.0  # lakh a year

R.register(
    R.DataType(
        DATA_TYPE,
        "Your Always ask me answers (experience, CTC, notice period, relocation, work authorisation)",
        KEEP_DAYS,
        180,
        1825,
        collection=ALWAYS_ASK,
        field="updated_at",
        note="Deleted two years after the last change, at once when you clear them, and with the account",
    )
)


def _lakh(v: float) -> str:
    return f"₹{v:.1f} lakh a year".replace(".0 lakh", " lakh")


def text_of(key: str, value: Any) -> str:
    """The words a company form gets for a saved answer ("" when there is none)."""
    if value in (None, ""):
        return ""
    if key == "experience":
        y, m = int(value.get("years") or 0), int(value.get("months") or 0)
        if not y and not m:
            return "Fresher (no work experience)"
        parts = ([f"{y} year" + ("s" if y != 1 else "")] if y else []) + (
            [f"{m} month" + ("s" if m != 1 else "")] if m else []
        )
        return " ".join(parts)
    if key == "current_ctc":
        return "No current salary" if float(value) == 0 else _lakh(float(value))
    if key == "expected_ctc":
        return _lakh(float(value))
    if key == "notice":
        return NOTICE.get(str(value), "")
    if key == "relocate":
        return RELOCATE.get(str(value), "")
    if key == "work_auth":
        return WORK_AUTH.get(str(value), "")
    return ""


async def get_answers(db, uid: str) -> dict[str, Any]:
    """{key: saved value} (only the ones saved)."""
    doc = await db[ALWAYS_ASK].find_one({"_id": uid}) or {}
    return {k: v for k, v in (doc.get("answers") or {}).items() if k in KEYS and v not in (None, "")}


async def texts(db, uid: str) -> dict[str, str]:
    """{key: the words a form gets} for the saved ones."""
    return {k: text_of(k, v) for k, v in (await get_answers(db, uid)).items()}


async def remember(db, uid: str, values: dict[str, Any]) -> list[str]:
    """Saves already-checked values (from the review before sending): the keys saved."""
    if not values:
        return []
    t = now()
    sets = {f"answers.{k}": v for k, v in values.items() if k in KEYS}
    if not sets:
        return []
    await db[ALWAYS_ASK].update_one(
        {"_id": uid},
        {"$set": {**sets, "user_id": uid, "updated_at": t}, "$setOnInsert": {"created_at": t}},
        upsert=True,
    )
    return [k.split(".", 1)[1] for k in sets]


async def export(db, uid: str) -> dict[str, Any] | None:
    """For "Download my data": each saved answer as saved and in words, and when it last changed."""
    doc = await db[ALWAYS_ASK].find_one({"_id": uid})
    if not doc:
        return None
    a = doc.get("answers") or {}
    return {
        "answers": {LABELS[k]: {"saved": a[k], "words": text_of(k, a[k])} for k in KEYS if a.get(k) not in (None, "")},
        "updatedAt": doc["updated_at"].isoformat() if doc.get("updated_at") else None,
    }


# ---------- endpoints ----------


class Experience(CamelModel):
    years: int = Field(ge=0, le=50)
    months: int = Field(0, ge=0, le=11)


class AnswersIn(CamelModel):
    experience: Experience | None = None
    current_ctc: float | None = Field(None, ge=0, le=CTC_MAX)  # lakh a year; 0 = no current salary
    expected_ctc: float | None = Field(None, gt=0, le=CTC_MAX)
    notice: Literal["immediate", "15_days", "30_days", "60_days", "90_days", "more_90"] | None = None
    relocate: Literal["yes", "no"] | None = None
    work_auth: Literal["india", "sponsorship"] | None = None


class SaveIn(CamelModel):
    answers: AnswersIn = Field(default_factory=AnswersIn)
    clear: list[Literal["experience", "current_ctc", "expected_ctc", "notice", "relocate", "work_auth"]] = Field(
        default_factory=list, max_length=6
    )


def _camel(k: str) -> str:
    head, *rest = k.split("_")
    return head + "".join(x.title() for x in rest)


async def state(db, uid: str) -> dict[str, Any]:
    doc = await db[ALWAYS_ASK].find_one({"_id": uid}) or {}
    a = doc.get("answers") or {}
    return {
        "answers": {_camel(k): a.get(k) for k in KEYS},
        "texts": {_camel(k): text_of(k, a.get(k)) for k in KEYS},
        "labels": {_camel(k): LABELS[k] for k in KEYS},
        "options": {
            "notice": [{"value": k, "label": v} for k, v in NOTICE.items()],
            "relocate": [{"value": k, "label": v} for k, v in RELOCATE.items()],
            "workAuth": [{"value": k, "label": v} for k, v in WORK_AUTH.items()],
        },
        "updatedAt": ms(doc.get("updated_at")),
        "keepDays": KEEP_DAYS,
    }


@router.get("")
async def get_always_ask(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await state(db, auth.user.id)


@router.put("")
async def put_always_ask(body: SaveIn, auth: CustomerAuth, request: Request, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    given = body.answers.model_dump(exclude_none=True)
    clear = [k for k in body.clear if k not in given]
    if not given and not clear:
        raise ApiError(400, "empty", "There is nothing to save.")
    if "current_ctc" in given:
        given["current_ctc"] = round(float(given["current_ctc"]), 2)
    if "expected_ctc" in given:
        given["expected_ctc"] = round(float(given["expected_ctc"]), 2)
    t = now()
    update: dict[str, Any] = {
        "$set": {**{f"answers.{k}": v for k, v in given.items()}, "user_id": uid, "updated_at": t},
        "$setOnInsert": {"created_at": t},
    }
    if clear:
        update["$unset"] = {f"answers.{k}": "" for k in clear}
    await db[ALWAYS_ASK].update_one({"_id": uid}, update, upsert=True)
    data = {"saved": sorted(given), "cleared": clear}  # names only, never the values
    await audit(db, uid, "job_profile.always_ask_saved", target=uid, data=data, ip=client_ip(request))
    return await state(db, uid)


@router.delete("")
async def delete_always_ask(auth: CustomerAuth, request: Request, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    gone = (await db[ALWAYS_ASK].delete_many({"user_id": uid})).deleted_count
    await audit(db, uid, "job_profile.always_ask_deleted", target=uid, data={"rows": gone}, ip=client_ip(request))
    return await state(db, uid)
