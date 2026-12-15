"""Auto Apply v2 phase B: Ready to send, the review before sending (every answer with its source, unsure and risky
ones confirmed, the Job Profile name, the resume with Change, the truth tick never pre-ticked), Submit locked until all
is checked and ticked (the server refuses too), confirmed answers remembered for next time, the helper filling exactly
the checked answers, and the proof receipt in My applications (sources, timeline, the optional consented screenshot,
in Download my data, erased with the account, Mark as interview)."""

import base64

import pytest

from app.autoapply import sendcheck as S
from app.core.db import APPLICATIONS, AUDIT_LOG, AUTO_ITEMS, RECEIPT_SHOTS, SEND_REVIEWS, USERS
from tests.test_always_ask import export_open  # noqa: F401
from tests.test_auto_apply_a6 import HELPER, ok, paired, ready
from tests.test_auto_apply_engine import roomy  # noqa: F401
from tests.test_auto_apply_v2 import V2
from tests.test_companies_posting import no_ai  # noqa: F401
from tests.test_companies_signup import no_network  # noqa: F401

SEND = f"{V2}/send"
NAME = "Sai V Reddy"  # the Job Profile name (the account's username is "Sai Varsha")
ANSWERS = {
    "experience": {"experience": {"years": 0, "months": 0}},
    "current_ctc": {"currentCtc": 0},
    "expected_ctc": {"expectedCtc": 4.5},
    "notice": {"notice": "30_days"},
    "relocate": {"relocate": "yes"},
    "work_auth": {"workAuth": "india"},
}
PNG = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\x00" * 64).decode()


async def setup(client, outbox, db, n=2):
    uid, jobs, items = await ready(client, outbox, db, n=n)
    ok(await client.put("/api/me/job-profile", json={"data": {"personal": {"name": NAME}}}))
    return uid, jobs, items


async def check_all(client, iid, d=None):
    """Confirms every answer that must be checked (Always ask me answers in their own form)."""
    d = d or ok(await client.get(f"{SEND}/{iid}"))
    for r in [x for x in d["items"] if x["must"] and not x["confirmed"]]:
        if r["kind"] == "always":
            body = {"key": r["key"], "answer": ANSWERS[r["field"]]}
        else:
            body = {"key": r["key"], "value": r["value"] or ((r.get("options") or ["Yes"])[0])}
        d = ok(await client.post(f"{SEND}/{iid}/confirm", json=body))
    return d


async def test_ready_to_send_list(client, outbox, db):
    _, _, items = await setup(client, outbox, db)
    d = ok(await client.get(SEND))
    assert {x["id"] for x in d["items"]} == {it["_id"] for it in items}
    x = d["items"][0]
    assert x["system"] == "site" and x["systemLabel"] == "Company site"  # zeta.in: the company's own site
    assert x["score"] is not None and x["toCheck"] >= 6 and x["allChecked"] is False and x["ready"] is False
    assert S.system_of("acme.wd3.myworkdayjobs.com") == ("workday", "Workday")
    assert S.system_of("boards.greenhouse.io") == ("greenhouse", "Greenhouse")
    assert S.system_of("jobs.lever.co")[1] == "Lever" and S.system_of("careers-x.icims.com")[0] == "icims"


async def test_review_sources_name_risky_and_resume(client, outbox, db):
    uid, _, items = await setup(client, outbox, db)
    d = ok(await client.get(f"{SEND}/{items[0]['_id']}"))
    rows = {r["key"]: r for r in d["items"]}
    assert rows["name"]["value"] == NAME and rows["name"]["source"] == "profile"  # never the username
    assert all(r["source"] in S.SOURCES for r in d["items"])
    assert all(r["source"] in ("profile", "resume") for k, r in rows.items() if k.startswith("p:"))
    for k in ("experience", "current_ctc", "expected_ctc", "notice", "relocate", "work_auth"):
        r = rows[f"aa:{k}"]
        assert r["must"] and not r["confirmed"] and r["source"] == "unsure" and r["value"] == ""  # never guessed
    assert "p:notice" not in rows and "p:salary" not in rows  # the Always ask me answers replace them
    assert d["truthful"] is False and d["locked"] is True and d["toCheck"] >= 6  # never pre-ticked
    assert d["resume"]["tailored"] is True and d["resume"]["name"].endswith("_Resume.pdf")
    assert d["resume"]["options"]  # the candidate's own resumes, for Change
    assert S.risky("Expected CTC (in lakhs)") and S.risky("Do you need visa sponsorship?") and not S.risky("City")


async def test_submit_locked_until_all_checked_and_ticked(client, outbox, db):
    _, _, items = await setup(client, outbox, db)
    iid = items[0]["_id"]
    r = await client.post(f"{SEND}/{iid}/submit")
    assert r.status_code == 409 and r.json()["error"]["code"] == "locked"
    ok(await client.post(f"{SEND}/{iid}/truth", json={"truthful": True}))  # ticked, but answers left
    r = await client.post(f"{SEND}/{iid}/submit")
    err = r.json()["error"]
    assert r.status_code == 409 and err["code"] == "locked" and "still to check" in err["message"]
    d = await check_all(client, iid)
    assert d["toCheck"] == 0 and d["allChecked"] and d["truthful"] is False and d["locked"]  # a change unticks it
    r = await client.post(f"{SEND}/{iid}/submit")
    assert r.status_code == 409 and "Everything above is true about me" in r.json()["error"]["message"]
    d = ok(await client.post(f"{SEND}/{iid}/truth", json={"truthful": True}))
    assert d["locked"] is False
    d = ok(await client.post(f"{SEND}/{iid}/submit"))
    assert d["submittedAt"] and all(r["source"] == "checked" for r in d["items"] if r["must"])
    assert (await db[AUTO_ITEMS].find_one({"_id": iid}))["send_checked_at"]
    listed = {x["id"]: x for x in ok(await client.get(SEND))["items"]}
    assert listed[iid]["ready"] is True and listed[iid]["allChecked"] is True
    # any change afterwards unlocks it again and unticks the box
    d = ok(await client.post(f"{SEND}/{iid}/confirm", json={"key": "aa:notice", "answer": {"notice": "15_days"}}))
    assert d["truthful"] is False and d["submittedAt"] is None and d["locked"]
    assert (await client.post(f"{SEND}/{iid}/submit")).status_code == 409


async def test_confirm_checks_and_skip(client, outbox, db):
    _, _, items = await setup(client, outbox, db)
    iid = items[0]["_id"]
    r = await client.post(f"{SEND}/{iid}/confirm", json={"key": "aa:notice"})  # nothing saved, nothing given
    assert r.status_code == 400 and r.json()["error"]["code"] == "answer_needed"
    r = await client.post(f"{SEND}/{iid}/confirm", json={"key": "aa:notice", "answer": {"notice": "tomorrow"}})
    assert r.status_code == 422
    r = await client.post(f"{SEND}/{iid}/confirm", json={"key": "name", "skip": True})
    assert r.status_code == 400 and r.json()["error"]["code"] == "name_needed"
    assert (await client.post(f"{SEND}/{iid}/confirm", json={"key": "nope"})).status_code == 404
    d = ok(await client.post(f"{SEND}/{iid}/confirm", json={"key": "aa:current_ctc", "skip": True}))
    row = next(r for r in d["items"] if r["key"] == "aa:current_ctc")
    assert row["confirmed"] and row["skipped"] and row["source"] == "checked"
    rows = await db[AUDIT_LOG].find({"action": "auto_apply.v2_send_checked"}).to_list(None)
    assert len(rows) == 1 and "value" not in rows[0]["data"]


async def test_confirmed_answers_are_remembered_for_next_time(client, outbox, db):
    uid, _, items = await setup(client, outbox, db)
    await check_all(client, items[0]["_id"])
    aa = ok(await client.get("/api/me/job-profile/always-ask"))["answers"]
    assert aa["notice"] == "30_days" and aa["expectedCtc"] == 4.5 and aa["workAuth"] == "india"
    d = ok(await client.get(f"{SEND}/{items[1]['_id']}"))
    rows = {r["key"]: r for r in d["items"]}
    # remembered, shown with its source, and still asked again (Always ask me)
    assert rows["aa:notice"]["value"] == "30 days" and rows["aa:notice"]["source"] == "profile"
    assert rows["aa:notice"]["must"] and not rows["aa:notice"]["confirmed"]
    d = ok(await client.post(f"{SEND}/{items[1]['_id']}/confirm", json={"key": "aa:notice"}))  # kept as it is
    assert next(r for r in d["items"] if r["key"] == "aa:notice")["value"] == "30 days"


@pytest.mark.usefixtures("export_open")
async def test_helper_fills_exactly_the_checked_answers_and_the_receipt(client, outbox, db, make_client):
    uid, _, items = await setup(client, outbox, db)
    iid = items[0]["_id"]
    ext, _ = await paired(client, make_client)
    before = ok(await ext.get(f"{HELPER}/kits/{iid}"))
    assert before["checked"] is False
    await check_all(client, iid)
    ok(await client.post(f"{SEND}/{iid}/truth", json={"truthful": True}))
    ok(await client.post(f"{SEND}/{iid}/submit"))
    k = ok(await ext.get(f"{HELPER}/kits/{iid}"))
    f = {x["key"]: x["value"] for x in k["fields"]}
    assert k["checked"] is True and f["full_name"] == NAME and f["first_name"] == "Sai" and f["last_name"] == "V Reddy"
    assert f["notice"] == "30 days" and f["salary"] == "₹4.5 lakh a year"
    qa = {a["question"]: a["answer"] for a in k["answers"]}
    assert qa["Total experience"] == "Fresher (no work experience)" and qa["Willing to relocate"].startswith("Yes")
    # the helper took a screenshot: only with the tick, PNG / JPEG only
    r = await ext.post(f"{HELPER}/kits/{iid}/screenshot", json={"image": PNG})
    assert r.status_code == 400 and r.json()["error"]["code"] == "consent_needed"
    r = await ext.post(f"{HELPER}/kits/{iid}/screenshot", json={"image": "data:image/png;base64,AAAA", "consent": True})
    assert r.status_code == 400 and r.json()["error"]["code"] == "bad_image"
    got = ok(await ext.post(f"{HELPER}/kits/{iid}/screenshot", json={"image": PNG, "consent": True}))
    assert got["keepDays"] == 180
    # the candidate pressed Submit on the company's site and said so
    ok(await ext.post(f"{HELPER}/kits/{iid}/applied"))
    a = await db[APPLICATIONS].find_one({"user_id": uid, "auto_item_id": iid})
    assert a["receipt"]["sent"]
    rc = ok(await client.get(f"{V2}/receipt/{a['key']}"))
    assert rc["company"] == "Zeta Retail" and rc["system"] == "Company site" and rc["screenshot"]["size"] > 0
    ans = {x["label"]: x for x in rc["answers"]}
    assert ans["Full name"]["value"] == NAME and ans["Notice period"]["source"] == "checked"
    assert {s["step"] for s in rc["timeline"]} >= {"prepared", "checked", "applied"}
    assert rc["canMark"] is True
    shot = await client.get(f"{V2}/receipt/{a['key']}/screenshot")
    assert shot.status_code == 200 and shot.headers["content-type"] == "image/png"
    assert shot.content.startswith(b"\x89PNG")
    # Mark as interview (the tracker's own PATCH): on the receipt's timeline
    ok(await client.patch(f"/api/me/applications/{a['key']}", json={"status": "interview"}))
    rc = ok(await client.get(f"{V2}/receipt/{a['key']}"))
    assert rc["status"] == "interview" and rc["timeline"][-1]["step"] == "interview"
    # in Download my data (the screenshot too), then deleted
    ex = ok(await client.get("/api/me/data-export"))["autoApplyChecks"]
    assert ex["checks"][0]["sent"] and ex["screenshots"][0]["image"].startswith("data:image/png;base64,")
    rc = ok(await client.delete(f"{V2}/receipt/{a['key']}/screenshot"))
    assert rc["screenshot"] is None and await db[RECEIPT_SHOTS].count_documents({}) == 0


async def test_application_says_it_has_a_receipt(client, outbox, db):
    uid, _, items = await setup(client, outbox, db)
    iid = items[0]["_id"]
    await check_all(client, iid)
    ok(await client.post(f"{SEND}/{iid}/truth", json={"truthful": True}))
    ok(await client.post(f"{SEND}/{iid}/submit"))
    ok(await client.post(f"{V2}/onetap/{iid}/applied"))
    ok(await client.post(f"{V2}/onetap/{items[1]['_id']}/applied"))  # applied without the review: no receipt
    apps = ok(await client.get("/api/me/state"))["apps"]
    flags = {a["role"]: a["hasReceipt"] for a in apps}
    assert sorted(flags.values()) == [False, True]
    a2 = await db[APPLICATIONS].find_one({"user_id": uid, "auto_item_id": items[1]["_id"]})
    assert (await client.get(f"{V2}/receipt/{a2['key']}")).status_code == 404


async def test_change_resume(client, outbox, db):
    _, _, items = await setup(client, outbox, db)
    iid = items[0]["_id"]
    d = ok(await client.get(f"{SEND}/{iid}"))
    rid = d["resume"]["options"][0]["id"]
    d = ok(await client.post(f"{SEND}/{iid}/resume", json={"resumeId": rid}))
    assert d["resume"]["tailored"] is False and d["resume"]["id"] == rid
    pdf = await client.get(f"{V2}/onetap/{iid}/resume.pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert (await client.post(f"{SEND}/{iid}/resume", json={"resumeId": "not-mine"})).status_code == 404
    d = ok(await client.post(f"{SEND}/{iid}/resume", json={"resumeId": ""}))
    assert d["resume"]["tailored"] is True


async def test_erased_with_the_account_and_retention(client, outbox, db, make_client):
    from app.me.erase import erase_user_data
    from app.trust import retention as R

    uid, _, items = await setup(client, outbox, db)
    iid = items[0]["_id"]
    await check_all(client, iid)
    ext, _ = await paired(client, make_client)
    ok(await ext.post(f"{HELPER}/kits/{iid}/screenshot", json={"image": PNG, "consent": True}))
    assert await db[SEND_REVIEWS].count_documents({}) == 1 and await db[RECEIPT_SHOTS].count_documents({}) == 1
    assert R.TYPES[S.SHOT_TYPE].days == 180 and R.TYPES[S.SHOT_TYPE].purpose == S.SHOT_PURPOSE
    await erase_user_data(db, uid)
    assert await db[SEND_REVIEWS].count_documents({}) == 0 and await db[RECEIPT_SHOTS].count_documents({}) == 0
    assert await db[USERS].count_documents({"_id": uid}) == 1  # (the account row itself goes in erase_account)
