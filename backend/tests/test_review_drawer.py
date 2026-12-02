# ruff: noqa: E501  (long request bodies and expected rows)
"""The review drawer (app/autoapply/review.py): every answer for one application (the kit's ready answers, profile
fields, cover note), "X of Y ready", only the missing questions (the job's own, a company form's, and the labels the
Nm7 Apply helper couldn't fill when the miss report is on), answers saved to the saved answers (so the next job is
filled), and consent / declaration / personal questions never asked and never saved."""

from app.core.db import AUTO_COPIES, AUTO_ITEMS, HELPER_ANSWERS, JOBS, USERS
from tests.test_auto_apply_a6 import HELPER, V2, ok, paired, ready
from tests.test_auto_apply_engine import no_ai, roomy  # noqa: F401
from tests.test_companies_signup import no_network  # noqa: F401

R = f"{V2}/review"
QS = [
    {"id": "q1", "text": "Can you work from Pune?", "kind": "yesno", "options": [], "want": "yes"},
    {"id": "q2", "text": "Which shift suits you?", "kind": "choice", "options": ["Day", "Night"], "accept": []},
    {"id": "q3", "text": "I agree to the terms and conditions", "kind": "yesno", "options": []},
]


async def test_lists_every_answer_with_progress(client, outbox, db):
    _, _, items = await ready(client, outbox, db, n=1)
    iid = items[0]["_id"]
    d = ok(await client.get(f"{R}/{iid}"))
    sources = {x["source"] for x in d["items"]}
    assert {"kit", "profile", "cover"} <= sources
    assert d["missing"] == [] and d["left"] == []
    assert d["ready"] == d["total"] == len(d["items"]) and d["total"] > 3
    assert all(str(x["value"]).strip() for x in d["items"])  # nothing empty, nothing made up
    # someone else's item: not found
    await db[AUTO_ITEMS].insert_one({**items[0], "_id": "x-other", "user_id": "someone-else"})
    assert (await client.get(f"{R}/x-other")).status_code == 404
    assert (await client.post(f"{R}/x-other/answers", json={"answers": {"q1": "yes"}})).status_code == 404


async def test_asks_only_missing_job_questions_and_never_the_consent_box(client, outbox, db):
    uid, jobs, items = await ready(client, outbox, db, n=1)
    iid = items[0]["_id"]
    await db[JOBS].update_one({"_id": jobs[0]["_id"]}, {"$set": {"questions": QS}})
    await db[USERS].update_one({"_id": uid}, {"$set": {"auto_apply.answers.can you work from pune": "yes"}})
    d = ok(await client.get(f"{R}/{iid}"))
    assert [q["id"] for q in d["missing"]] == ["q2"]
    assert d["missing"][0]["kind"] == "choice" and d["missing"][0]["options"] == ["Day", "Night"]
    assert d["left"] == [{"text": "I agree to the terms and conditions", "why": "consent"}]
    assert any(x["label"] == "Can you work from Pune?" and x["value"] == "yes" for x in d["items"])
    assert d["total"] == d["ready"] + 1
    # a choice that is not an option is refused; a consent answer is never taken
    r = await client.post(f"{R}/{iid}/answers", json={"answers": {"q2": "Evening"}})
    assert r.status_code == 400
    r = await client.post(f"{R}/{iid}/answers", json={"answers": {"q3": "yes"}})
    assert r.status_code == 400 and r.json()["error"]["code"] == "empty"
    d = ok(await client.post(f"{R}/{iid}/answers", json={"answers": {"q2": "day", "q3": "yes"}}))
    assert d["saved"] == 1 and d["missing"] == [] and d["ready"] == d["total"]
    saved = (await db[USERS].find_one({"_id": uid}))["auto_apply"]["answers"]
    assert saved["which shift suits you"] == "Day"
    assert "i agree to the terms and conditions" not in saved  # never saved: never ticked for them later


async def test_form_questions_personal_and_declarations_are_left_for_the_candidate(client, outbox, db):
    uid, _, items = await ready(client, outbox, db, n=1)
    iid = items[0]["_id"]
    await db[AUTO_ITEMS].update_one({"_id": iid}, {"$set": {"form_missing": [
        {"id": "f1", "text": "How did you hear about us?", "kind": "text", "options": []},
        {"id": "f2", "text": "Gender", "kind": "choice", "options": ["Male", "Female"]},
        {"id": "f3", "text": "I confirm the above is true and correct", "kind": "yesno", "options": []},
        {"id": "f4", "text": "Years of SQL", "kind": "number", "options": []},
    ]}})  # fmt: skip
    d = ok(await client.get(f"{R}/{iid}"))
    assert [q["id"] for q in d["missing"]] == ["f1", "f4"]
    assert {x["why"] for x in d["left"]} == {"personal", "consent"}
    r = await client.post(f"{R}/{iid}/answers", json={"answers": {"f4": "lots"}})
    assert r.status_code == 400
    d = ok(await client.post(f"{R}/{iid}/answers", json={"answers": {"f1": "A friend", "f4": "2", "f2": "Male"}}))
    assert d["saved"] == 2 and d["missing"] == []
    saved = (await db[USERS].find_one({"_id": uid}))["auto_apply"]["answers"]
    assert saved["how did you hear about us"] == "A friend" and saved["years of sql"] == 2 and "gender" not in saved
    # a written answer also goes to the kit's ready answers and the helper's saved answers
    copy = await db[AUTO_COPIES].find_one({"_id": items[0]["copy_id"]})
    assert any(a["question"] == "How did you hear about us?" and a["answer"] == "A friend" for a in copy["answers"])
    assert await db[HELPER_ANSWERS].find_one({"user_id": uid, "answer": "A friend"})


async def test_labels_the_helper_could_not_fill_become_questions(client, outbox, db, make_client):
    uid, _, items = await ready(client, outbox, db, n=1)
    iid = items[0]["_id"]
    ext, _ = await paired(client, make_client)
    ok(await ext.post(f"{HELPER}/settings", json={"missReports": True}))
    ok(await ext.post(f"{HELPER}/kits/{iid}/filled", json={"filled": 10, "total": 14, "adapter": "workday"}))
    ok(await ext.post(f"{HELPER}/misses", json={"host": "acme.wd3.myworkdayjobs.com", "adapter": "workday", "items": [
        {"label": "Preferred shift", "type": "select"},
        {"label": "I accept the privacy policy", "type": "checkbox"},
        {"label": "Willing to relocate", "type": "checkbox"},
        {"label": "Date of birth", "type": "date"},
        {"label": "Upload a cover letter", "type": "file"},
    ]}))  # fmt: skip
    d = ok(await client.get(f"{R}/{iid}"))
    assert d["helperFill"] == {"filled": 10, "total": 14}
    assert [(q["text"], q["source"], q["choice"]) for q in d["missing"]] == [("Preferred shift", "helper", True)]
    assert [x["text"] for x in d["left"] if x["why"] == "consent"] == [
        "I accept the privacy policy",
        "Willing to relocate",
    ]
    assert {x["why"] for x in d["left"]} == {"consent", "personal", "file"}
    card = next(c for c in ok(await client.get(f"{V2}/onetap"))["items"] if c["id"] == iid)
    assert card["toAnswer"] == 1  # "Review answers (1 to answer)" on Jobs ready
    qid = d["missing"][0]["id"]
    d = ok(await client.post(f"{R}/{iid}/answers", json={"answers": {qid: "Day shift"}}))
    assert d["missing"] == [] and [x["value"] for x in d["items"] if x["label"] == "Preferred shift"] == ["Day shift"]
    # the helper fills it next time from the kit's ready answers
    kit = ok(await ext.get(f"{HELPER}/kits/{iid}"))
    assert {"question": "Preferred shift", "answer": "Day shift"} in kit["answers"]
    # without the miss report nothing goes to the kit
    other = items[0]["_id"]
    await db[AUTO_ITEMS].update_one({"_id": other}, {"$unset": {"helper_unfilled": ""}})
    ok(await ext.post(f"{HELPER}/settings", json={"missReports": False}))
    r = await ext.post(f"{HELPER}/misses", json={"host": "acme.com", "items": [{"label": "Shoe size", "type": "text"}]})
    assert r.status_code == 403
    assert "helper_unfilled" not in await db[AUTO_ITEMS].find_one({"_id": other})


async def test_approve_tab_items_open_too(client, outbox, db):
    _, _, items = await ready(client, outbox, db, n=1)
    iid = items[0]["_id"]
    await db[AUTO_ITEMS].update_one({"_id": iid}, {"$set": {"state": "waiting_approval"}})
    d = ok(await client.get(f"{R}/{iid}"))
    assert d["state"] == "waiting_approval" and d["items"]
    rows = ok(await client.get(f"{V2}/approvals"))["items"]
    assert [(r["id"], r["toAnswer"]) for r in rows] == [(iid, 0)]
    await db[AUTO_ITEMS].update_one({"_id": iid}, {"$set": {"state": "applied"}})
    assert (await client.get(f"{R}/{iid}")).status_code == 404
