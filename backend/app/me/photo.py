# ruff: noqa: E501  (the plain-language consent text and the retention line)
"""The Job Profile photo: optional, private, and shown only where the owner switches it on.

Stored in Mongo (`profile_photos`, _id = user id) as a 400x400 WebP that the server re-encodes from what the browser
sends, so EXIF data (camera, GPS location, time) never stays. It is never a public URL: only the owner reads it here.
Others see it only through a switch the owner turned on:
  - a resume with "Show photo on this resume" on (`showPhoto`, on a template with a photo slot): the resume keeps a
    copy (`data.photo`), which goes to companies, Auto Apply and the PDF/Word file; `visible_resume` drops it otherwise;
  - the shared resume page, when "Show my photo on my shared page" is on (shares.show_photo);
  - the assigned expert, when Privacy allows the Job Profile and personal information (app/work/router.py).
Remove deletes the photo and every resume copy. Retention (DPDP): kept until removed or the account is erased, and at
most 3 years after it was last changed (daily retention job). Saving one records the "profile_photo" consent.

  GET    /api/me/profile-photo   {photo: data URL | null}
  PUT    /api/me/profile-photo   {image: data URL}  JPG, PNG or WebP up to 5 MB
  DELETE /api/me/profile-photo
"""

import base64
import binascii
import io
import re
from datetime import datetime
from typing import Any

from bson import Binary
from fastapi import APIRouter, Response
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core.db import DB, PROFILE_PHOTOS, RESUMES
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.trust import consent as C
from app.trust import retention as R

router = APIRouter(prefix="/api/me/profile-photo", tags=["me"])

MAX_BYTES = 5 * 1024 * 1024
SIZE = 400
FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
DATA_URL = re.compile(r"^data:(image/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=\s]+)$")
BAD = ApiError(400, "bad_photo", "Use a JPG, PNG or WebP photo up to 5 MB.")
PURPOSE = "profile_photo"


def clean_photo(data_url: str) -> bytes:
    """The photo as a fresh 400x400 WebP: type and size checked, turned upright, cropped square, metadata gone."""
    m = DATA_URL.match(data_url or "")
    if not m:
        raise BAD
    try:
        raw = base64.b64decode(re.sub(r"\s", "", m.group(2)), validate=True)
    except (binascii.Error, ValueError):
        raise BAD from None
    if not raw or len(raw) > MAX_BYTES:
        raise BAD
    try:
        img = Image.open(io.BytesIO(raw))
        if img.format not in FORMATS or FORMATS[img.format] != m.group(1):
            raise BAD
        if img.width * img.height > 50_000_000:
            raise BAD  # a decompression bomb, not a photo
        img = ImageOps.exif_transpose(img)
        img = ImageOps.fit(img.convert("RGB"), (SIZE, SIZE), Image.Resampling.LANCZOS)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise BAD from None
    out = io.BytesIO()
    img.save(out, "WEBP", quality=85)  # a new file: no EXIF, no GPS, no ICC from the camera
    return out.getvalue()


def as_data_url(doc: dict[str, Any] | None) -> str | None:
    if not doc or not doc.get("data"):
        return None
    return f"data:{doc.get('type') or 'image/webp'};base64,{base64.b64encode(bytes(doc['data'])).decode()}"


async def photo_of(db, uid: str) -> str | None:
    """The owner's photo as a data URL, for the places the owner allowed (share page, expert)."""
    return as_data_url(await db[PROFILE_PHOTOS].find_one({"_id": uid}))


async def erase(db, uid: str) -> int:
    """The photo and every resume copy of it."""
    n = (await db[PROFILE_PHOTOS].delete_one({"_id": uid})).deleted_count
    await db[RESUMES].update_many({"user_id": uid, "data.photo": {"$exists": True}}, {"$unset": {"data.photo": ""}})
    return n


async def _old(db, cutoff: datetime, cap: int) -> int:
    n = 0
    async for d in db[PROFILE_PHOTOS].find({"updated_at": {"$lt": cutoff}}, {"_id": 1}).limit(cap):
        n += await erase(db, d["_id"])
    return n


R.register(R.DataType(PURPOSE, "Profile photo", 1095, 365, 1095, purpose=PURPOSE, clean=_old, erase=erase, runner="trust",
                      note="Until you remove it or delete your account; the daily job removes one not changed for this long"))  # fmt: skip
C.add_purpose(C.Purpose(PURPOSE, "Profile photo",
    "You chose to add a photo to your Job Profile. We keep it private: it shows on your account and dashboard, and to others only where you switch it on "
    "(a resume with “Show photo on this resume”, your shared page, or your expert if you allow personal information). "
    "We remove location and camera details from it. It is kept until you remove it or delete your account, and at most {days} days after you last changed it.", 1, PURPOSE))  # fmt: skip


class PhotoIn(CamelModel):
    image: str = Field(max_length=7_100_000)


class PhotoOut(CamelModel):
    photo: str | None


@router.get("")
async def get_photo(auth: CustomerAuth, db: DB, response: Response) -> PhotoOut:
    response.headers["Cache-Control"] = "private, no-store"
    return PhotoOut(photo=await photo_of(db, auth.user.id))


@router.put("")
async def put_photo(body: PhotoIn, auth: CustomerAuth, db: DB, response: Response) -> PhotoOut:
    uid = auth.user.id
    webp = clean_photo(body.image)
    t = now()
    await db[PROFILE_PHOTOS].update_one(
        {"_id": uid},
        {"$set": {"user_id": uid, "data": Binary(webp), "type": "image/webp", "updated_at": t},
         "$setOnInsert": {"created_at": t}},
        upsert=True,
    )  # fmt: skip
    url = as_data_url({"data": webp, "type": "image/webp"})
    # resumes that show the photo get the new one (the others keep none)
    await db[RESUMES].update_many({"user_id": uid, "data.showPhoto": True}, {"$set": {"data.photo": url}})
    await C.grant(db, uid, PURPOSE, channel="flow", age_gate=False)
    response.headers["Cache-Control"] = "private, no-store"
    return PhotoOut(photo=url)


@router.delete("")
async def delete_photo(auth: CustomerAuth, db: DB) -> PhotoOut:
    """Removes it everywhere: the photo, the copies on resumes, and the consent (withdrawn, which erases again)."""
    await erase(db, auth.user.id)
    await C.withdraw(db, auth.user.id, PURPOSE)
    return PhotoOut(photo=None)
