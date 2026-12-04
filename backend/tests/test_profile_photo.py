"""The Job Profile photo: private, re-encoded (no EXIF/GPS), shown to others only through the owner's switches."""

import base64
import io

from PIL import Image

from app.core.db import PROFILE_PHOTOS, RESUMES
from app.me.service import visible_resume
from tests.conftest import signup
from tests.test_me import add_resume


def jpeg_with_gps(w: int = 900, h: int = 600) -> str:
    img = Image.new("RGB", (w, h), (200, 120, 40))
    exif = Image.Exif()
    exif[0x010F] = "PhoneMaker"  # camera make
    exif[0x8825] = {2: (12.0, 58.0, 0.0), 4: (77.0, 35.0, 0.0)}  # GPS
    out = io.BytesIO()
    img.save(out, "JPEG", exif=exif)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


def decoded(url: str) -> Image.Image:
    return Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1])))


async def test_upload_cleans_resizes_and_stays_private(client, outbox, make_client, db):
    await signup(client, outbox, name="Asha Rao")
    assert (await client.get("/api/me/profile-photo")).json() == {"photo": None}
    r = await client.put("/api/me/profile-photo", json={"image": jpeg_with_gps()})
    assert r.status_code == 200 and r.headers["cache-control"] == "private, no-store"
    img = decoded(r.json()["photo"])
    assert img.format == "WEBP" and img.size == (400, 400) and not img.getexif()  # no camera or location data
    assert (await client.get("/api/me/profile-photo")).json()["photo"] == r.json()["photo"]
    assert (await make_client().get("/api/me/profile-photo")).status_code == 401  # nobody else


async def test_type_and_size_are_checked_on_the_server(client, outbox):
    await signup(client, outbox, name="Asha Rao")
    gif = io.BytesIO()
    Image.new("RGB", (10, 10)).save(gif, "GIF")
    bad = [
        "data:image/gif;base64," + base64.b64encode(gif.getvalue()).decode(),  # not an allowed type
        "data:image/png;base64," + jpeg_with_gps().split(",", 1)[1],  # says PNG, is a JPEG
        "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff" + b"0" * 100).decode(),  # not a photo
        "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff" + b"0" * (5 * 1024 * 1024)).decode(),  # over 5 MB
    ]
    for image in bad:
        r = await client.put("/api/me/profile-photo", json={"image": image})
        assert r.status_code in (400, 413), image[:30]


async def test_resume_copy_and_shared_page_follow_the_switches(client, outbox, make_client, db):
    await signup(client, outbox, name="Asha Rao")
    portrait = {"personal": {"name": "Asha"}, "design": {"preset": "portrait"}}
    await add_resume(client, "on", data={**portrait, "showPhoto": True})
    await add_resume(client, "off", data={**portrait, "showPhoto": False})
    url = (await client.put("/api/me/profile-photo", json={"image": jpeg_with_gps()})).json()["photo"]
    rows = {r["key"]: r["data"] async for r in db[RESUMES].find({})}
    assert rows["on"]["photo"] == url and "photo" not in rows["off"]

    # companies, Auto Apply and the printed text: only where the resume shows it, on a template with a photo slot
    assert visible_resume(rows["on"])["photo"] == url
    assert "photo" not in visible_resume({**rows["on"], "showPhoto": False})
    assert "photo" not in visible_resume({**rows["on"], "design": {"preset": "classic"}})

    await client.put("/api/me/share", json={"on": True, "slug": "asha-rao", "resumeId": "on"})
    page = (await make_client().get("/api/public/resumes/asha-rao")).json()
    assert page["data"].get("photo") is None and page["data"]["showPhoto"] is False  # off by default
    r = await client.put("/api/me/share", json={"on": True, "slug": "asha-rao", "resumeId": "off", "showPhoto": True})
    assert r.json()["showPhoto"] is True
    page = (await make_client().get("/api/public/resumes/asha-rao")).json()
    assert page["data"]["photo"] == url and page["data"]["showPhoto"] is True

    # Remove: gone everywhere
    assert (await client.delete("/api/me/profile-photo")).json() == {"photo": None}
    assert await db[PROFILE_PHOTOS].count_documents({}) == 0
    assert await db[RESUMES].count_documents({"data.photo": {"$exists": True}}) == 0
    page = (await make_client().get("/api/public/resumes/asha-rao")).json()
    assert page["data"].get("photo") is None
