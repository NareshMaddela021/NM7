"""Auto Apply 2.0 and the 10-minute check's Verified tag (app/autoapply/verified.py): only when the person ticked "Add
my Verified tag" for Auto Apply (OFF by default), every channel the 2.0 engine sends carries the tag (an application on
Nm7, the email letter, the company's own form, the partner's cover note, the apply kit's cover note and the one-tap
application); never when it is not ticked, never for a job no check matches, and never when the tag ended, waits for a
person or was held (revoked)."""

from datetime import timedelta

from app.autoapply import emailing, verified
from app.autoapply.ats.base import Submission
from app.autoapply.forms import service as forms
from app.core.db import APPLICATIONS, AUDIT_LOG, AUTO_COPIES, AUTO_ITEMS, USERS, VETTING_QUICK
from app.core.time import now
from tests.test_auto_apply_a6 import OT, ok, ready
from tests.test_auto_apply_engine import company_job, no_ai, roomy  # noqa: F401
from tests.test_auto_apply_v2 import V2, run, tester
from tests.test_companies_posting import verified as verified_company
from tests.test_companies_signup import no_network  # noqa: F401

TOKEN = "tok" + "x" * 21


async def give_tag(db, uid, status="verified", days=90, test="SQL", score=84):
    t = now()
    await db[VETTING_QUICK].update_one(
        {"user_id": uid, "test": test},
        {"$set": {"user_id": uid, "test": test, "status": status, "score": score, "at": t - timedelta(days=1),
                  "expires_at": t + timedelta(days=days), "delete_at": t + timedelta(days=days + 30),
                  "attempt_id": "att1", "token": TOKEN}},
        upsert=True,
    )  # fmt: skip


async def tick(client, on=True):
    return ok(await client.put(f"{V2}/verified-tag", json={"on": on}))


async def test_off_by_default_then_internal_applications_carry_it(client, outbox, db):
    session, cid = await verified_company(client, outbox, db)
    a = await company_job(client, session, cid, "Junior Data Analyst")
    uid = await tester(client, outbox, db, mode="full_auto")
    await give_tag(db, uid)
    st = ok(await client.get(f"{V2}/verified-tag"))
    assert st["on"] is False and st["tags"][0]["status"] == "verified" and st["tags"][0]["score"] == 84
    await run(db)
    app = await db[APPLICATIONS].find_one({"user_id": uid, "job_id": a["id"]})
    assert app and "verified_tag" not in app  # not ticked: never attached
    # ticked: the next Auto Apply application to a matching job carries it (with the consent time)
    st = await tick(client)
    assert st["on"] is True
    assert await db[AUDIT_LOG].count_documents({"action": "auto_apply.v2_verified_tag"}) == 1
    b = await company_job(client, session, cid, "Data Analyst Trainee")
    await db[AUTO_ITEMS].update_many({"user_id": uid}, {"$set": {"counted_day": "2000-01-01"}})
    await run(db)
    app = await db[APPLICATIONS].find_one({"user_id": uid, "job_id": b["id"]})
    tag = app["verified_tag"]
    assert tag["test"] == "SQL" and tag["score"] == 84 and tag["token"] == TOKEN and tag["via"] == "auto_apply"
    assert tag["consent_at"]
    # the company sees it on the applicant (the same field and view as the apply step's tick)
    from app.hire.vetting.quick import application_out

    seen = application_out(tag)
    assert seen["score"] == 84 and seen["url"].endswith(f"/verified/{TOKEN}")
    # turned off again: nothing from now on
    assert (await tick(client, on=False))["on"] is False
    u = await db[USERS].find_one({"_id": uid})
    assert await verified.tag_for(db, u, {"title": "Data Analyst Intern"}) is None


async def test_never_when_ended_held_waiting_or_no_matching_check(client, outbox, db):
    uid = await tester(client, outbox, db)
    await tick(client)
    u = await db[USERS].find_one({"_id": uid})
    sql_job = {"title": "Junior Data Analyst"}
    await give_tag(db, uid)
    assert (await verified.tag_for(db, u, sql_job))["score"] == 84
    assert await verified.tag_for(db, u, {"title": "Python Developer"}) is None  # no check matches this job
    assert await verified.tag_for(db, u, {"title": "Field Sales Executive"}) is None  # no Sales tag
    for status, days in (("held", 90), ("review", 90), ("verified", -1)):
        await give_tag(db, uid, status=status, days=days)
        assert await verified.tag_for(db, u, sql_job) is None, status
        assert await verified.line_for(db, u, sql_job) == ""
    # a snapshot made earlier no longer stands once the tag is held or ended (partner deliveries check again)
    await give_tag(db, uid)
    snap = await verified.tag_for(db, u, sql_job)
    assert await verified.still_valid(db, uid, snap)
    await give_tag(db, uid, status="held")
    assert not await verified.still_valid(db, uid, snap)
    assert not await verified.still_valid(db, uid, None)
    # not ticked (or another person's choice): nothing
    await give_tag(db, uid)
    assert await verified.tag_for(db, {**u, "auto_apply": {}}, sql_job) is None


async def test_email_letter_partner_note_and_company_form_carry_the_line(client, outbox, db):
    uid = await tester(client, outbox, db)
    await give_tag(db, uid)
    u = await db[USERS].find_one({"_id": uid})
    job = {"_id": "j1", "title": "Junior Data Analyst"}
    copy = {"_id": "c1", "cover_note": ["I like data."], "data": {"personal": {"name": "Sai Varsha"}}}
    # not ticked: no line anywhere
    assert await verified.line_for(db, u, job) == ""
    f = await forms.facts(db, u, job, copy)
    assert f.verified == "" and "Verified by Nm7" not in f.cover
    await tick(client)
    u = await db[USERS].find_one({"_id": uid})
    line = await verified.line_for(db, u, job)
    assert line.startswith("Verified by Nm7: I passed the 10-minute") and "(84/100)" in line and TOKEN in line
    # the email letter
    _, text, html = emailing.application_letter("Sai Varsha", "Acme", "Junior Data Analyst", ["Hi."], "", "", line)
    assert line in text and TOKEN in html
    _, text, _ = emailing.application_letter("Sai Varsha", "Acme", "Junior Data Analyst", ["Hi."], "", "")
    assert "Verified by Nm7" not in text
    # the partner's cover note
    s = Submission(
        job_id="p1", first_name="Sai", last_name="V", email="s@example.com", cover_note=["Hi."], verified=line
    )
    assert line in s.note()
    assert "Verified by Nm7" not in Submission(job_id="p1", first_name="Sai", last_name="V", email="s@x.in").note()
    # the company's own form (the cover letter box)
    f = await forms.facts(db, u, job, copy)
    assert f.verified == line and line in f.cover


async def test_apply_kit_and_one_tap_application(client, outbox, db):
    uid, jobs, items = await ready(client, outbox, db, n=1)
    await give_tag(db, uid)
    k = ok(await client.get(f"{OT}/{items[0]['_id']}/kit"))
    assert "Verified by Nm7" not in k["coverNote"]  # not ticked
    await tick(client)
    k = ok(await client.get(f"{OT}/{items[0]['_id']}/kit"))
    assert "Verified by Nm7: I passed the 10-minute" in k["coverNote"] and TOKEN in k["coverNote"]
    # a held tag: the kit stops carrying it
    await give_tag(db, uid, status="held")
    k = ok(await client.get(f"{OT}/{items[0]['_id']}/kit"))
    assert "Verified by Nm7" not in k["coverNote"]
    # valid again, then marked applied: the one-tap application carries the snapshot
    await give_tag(db, uid)
    ok(await client.post(f"{OT}/{items[0]['_id']}/applied"))
    app = await db[APPLICATIONS].find_one({"user_id": uid, "job_id": jobs[0]["_id"]})
    assert app["channel_v2"] == "one_tap" and app["verified_tag"]["token"] == TOKEN
    assert await db[AUTO_COPIES].count_documents({"user_id": uid}) == 1


async def test_setting_needs_auto_apply_2_access(client, outbox, db):
    from tests.conftest import signup

    await signup(client, outbox, email="real@example.com")
    assert (await client.put(f"{V2}/verified-tag", json={"on": True})).status_code == 404
    assert (await client.get(f"{V2}/verified-tag")).status_code == 404
