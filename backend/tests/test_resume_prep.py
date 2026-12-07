"""A ready resume's mock interview note (`prep`: the weakness answer). It is saved on the resume record, outside the
resume content, so it is never printed, on the public link or sent to a company; it is in "Download my data", it
goes with the resume when the resume is deleted, and with everything else when the account is erased."""

import pytest
from pydantic import ValidationError

from app.core.db import RESUMES
from app.me.erase import erase_user_data
from app.me.schemas import ResumeIn, ResumePatch
from tests.conftest import signup

WEAK = "I hesitate to speak up in meetings, so I now present every week."
DATA = {"personal": {"name": "Ravi Teja", "email": "ravi.teja@example.com", "phone": "+91 98765 43210"}, "summary": "x"}


def test_prep_is_a_small_note_for_mock_interviews_only():
    r = ResumeIn(id="r1", name="Main", data=DATA, prep={"weakness": WEAK})
    assert r.prep.weakness == WEAK and r.prep.purpose == "mock_interview"
    assert ResumeIn(id="r1", name="Main", data=DATA).prep is None
    with pytest.raises(ValidationError):
        ResumeIn(id="r1", name="Main", data=DATA, prep={"weakness": "x" * 501})
    with pytest.raises(ValidationError):
        ResumeIn(id="r1", name="Main", data=DATA, prep={"weakness": WEAK, "purpose": "ads"})
    assert ResumePatch(prep=None).model_dump(exclude_unset=True) == {"prep": None}  # null clears it


async def _two_resumes(client, outbox):
    await signup(client, outbox, "ravi@example.com", name="Ravi Teja")
    body = {"id": "r1", "name": "Ready", "data": DATA, "prep": {"weakness": WEAK}}
    r = await client.post("/api/me/resumes", json=body)
    assert r.status_code == 201
    assert (await client.post("/api/me/resumes", json={"id": "r2", "name": "Other", "data": DATA})).status_code == 201
    return r.json(), (await client.get("/api/auth/me")).json()["id"]


async def test_saved_outside_the_resume_content_and_never_public(client, outbox, make_client, db):
    out, uid = await _two_resumes(client, outbox)
    assert out["prep"] == {"weakness": WEAK, "purpose": "mock_interview"}
    assert WEAK not in str(out["data"])
    doc = await db[RESUMES].find_one({"user_id": uid, "key": "r1"})
    assert doc["prep"]["weakness"] == WEAK and "prep" not in doc["data"]
    # the shared link prints `data` only
    await client.put("/api/me/share", json={"on": True, "slug": "ravi-teja", "resumeId": "r1"})
    pub = await make_client().get("/api/public/resumes/ravi-teja")
    assert pub.status_code == 200 and "hesitate" not in pub.text
    # it can be changed and cleared
    r = await client.patch("/api/me/resumes/r1", json={"prep": None})
    assert r.status_code == 200 and r.json()["prep"] is None


async def test_in_download_my_data(client, outbox, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)
    await _two_resumes(client, outbox)
    ex = (await client.get("/api/me/data-export")).json()
    ready = next(r for r in ex["resumes"] if r["key"] == "r1")
    assert ready["prep"]["weakness"] == WEAK


async def test_deleted_with_the_resume_and_with_the_account(client, outbox, db):
    _, uid = await _two_resumes(client, outbox)
    assert (await client.delete("/api/me/resumes/r1")).status_code == 204
    assert await db[RESUMES].count_documents({"user_id": uid, "prep.weakness": WEAK}) == 0
    await client.patch("/api/me/resumes/r2", json={"prep": {"weakness": WEAK}})
    assert await db[RESUMES].count_documents({"user_id": uid, "prep.weakness": WEAK}) == 1
    await erase_user_data(db, uid)
    assert await db[RESUMES].count_documents({"user_id": uid}) == 0
