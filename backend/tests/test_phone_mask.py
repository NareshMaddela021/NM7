"""Masked phone numbers on shared resumes: +91 98XXX XXXXX, "Show number" counted and limited to 5 a day."""

import json

from app.core.db import SHARES
from app.me.phone_mask import mask_phone, masked_resume
from tests.conftest import signup
from tests.test_me import add_resume

FULL = "+91 98765 43210"


def test_mask_keeps_the_country_code_and_two_digits():
    assert mask_phone("+91 98765 43210") == "+91 98XXX XXXXX"
    assert mask_phone("+919876543210") == "+91 98XXXXXXXX"
    assert mask_phone("98765-43210") == "98XXX-XXXXX"
    assert mask_phone("+1 (415) 555-0100") == "+1 (41X) XXX-XXXX"
    assert mask_phone("") == ""
    d, masked = masked_resume({"personal": {"phone": FULL}, "summary": f"Call {FULL}", "exp": [{"description": FULL}]})
    assert masked and FULL not in json.dumps(d) and d["personal"]["phone"] == "+91 98XXX XXXXX"
    assert masked_resume({"personal": {"phone": ""}}) == ({"personal": {"phone": ""}}, False)


async def test_shared_page_masks_by_default_and_reveals_with_a_limit(client, outbox, make_client, db):
    await signup(client, outbox, name="Asha Rao")
    await add_resume(client, "r1", data={"personal": {"name": "Sai", "phone": FULL}, "summary": f"Phone {FULL}"})
    r = await client.put("/api/me/share", json={"on": True, "slug": "asha-rao", "resumeId": "r1"})
    assert r.json()["phoneMode"] == "masked" and r.json()["hidePhone"] is False  # the default
    viewer = make_client()
    page = await viewer.get("/api/public/resumes/asha-rao")
    assert page.json()["phoneMasked"] is True
    assert "98765" not in page.text and page.json()["data"]["personal"]["phone"] == "+91 98XXX XXXXX"

    for _ in range(5):
        r = await viewer.post("/api/public/resumes/asha-rao/phone")
        assert r.status_code == 200 and r.json() == {"phone": FULL}
    assert (await viewer.post("/api/public/resumes/asha-rao/phone")).status_code == 429  # 5 a day per visitor
    assert (await db[SHARES].find_one({"slug": "asha-rao"}))["phone_reveals"] == 5
    assert (await client.post("/api/public/resumes/asha-rao/phone")).status_code == 200  # the owner: not limited

    await client.put("/api/me/share", json={"on": True, "slug": "asha-rao", "resumeId": "r1", "phoneMode": "full"})
    page = await viewer.get("/api/public/resumes/asha-rao")
    assert page.json()["data"]["personal"]["phone"] == FULL and page.json()["phoneMasked"] is False
    assert (await viewer.post("/api/public/resumes/asha-rao/phone")).status_code == 404  # nothing to reveal

    await client.put("/api/me/share", json={"on": True, "slug": "asha-rao", "resumeId": "r1", "phoneMode": "off"})
    page = await viewer.get("/api/public/resumes/asha-rao")
    assert page.json()["data"]["personal"]["phone"] == "" and (await client.get("/api/me/share")).json()["hidePhone"]
    # an older client sending only hidePhone: False goes back to masked, not full
    await client.put("/api/me/share", json={"on": True, "slug": "asha-rao", "resumeId": "r1", "hidePhone": False})
    assert (await client.get("/api/me/share")).json()["phoneMode"] == "masked"


async def test_owner_resume_is_never_masked(client, outbox):
    await signup(client, outbox, name="Asha Rao")
    await add_resume(client, "r1", data={"personal": {"name": "Sai", "phone": FULL}})
    await client.put("/api/me/share", json={"on": True, "slug": "asha-rao", "resumeId": "r1"})
    mine = (await client.get("/api/me/resumes")).json()
    assert mine[0]["data"]["personal"]["phone"] == FULL
