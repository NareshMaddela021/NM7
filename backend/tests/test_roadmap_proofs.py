"""Hands-on task proof in learning paths: the done-lock, uploads (sniffed type, 5 MB, owner only), the Job Profile's
"Projects from learning paths" (shown vs not shown, files only while shown), old progress, export, erase and retention.
Every person, link and file here is made up."""

import io
from datetime import timedelta

from PIL import Image

from app.core.db import ROADMAP_PROGRESS, ROADMAP_PROOFS
from app.core.time import now
from app.me.erase import erase_user_data
from app.trust import retention as R
from tests.conftest import approved_expert, buy, signup

BASE = "/api/me/roadmaps/data-analyst"
T1, T2 = "s1-task-1", "s1-task-2"
WORDS40 = " ".join(["insight"] * 40)
GH = "https://github.com/asha-test/sales-tracker"
RAW = {"Content-Type": "application/octet-stream"}
PDF = b"%PDF-1.4\n1 0 obj << >> endobj\ntrailer << >>\n%%EOF\n"


def err(r):
    return r.json()["error"]["code"]


def jpeg() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (60, 40), (200, 50, 50)).save(out, "JPEG")
    return out.getvalue()


async def upload(c, tid, data, name="proof.jpg", headers=RAW, slug="data-analyst"):
    return await c.put(f"/api/me/roadmap-proofs/{slug}/{tid}", params={"name": name}, content=data, headers=headers)


async def proof(c, tid, kind, value):
    return await c.put(f"{BASE}/tasks/{tid}/proof", json={"type": kind, "value": value})


async def done(c, tid, on=True):
    return await c.post(f"{BASE}/tasks/{tid}/done", json={"done": on})


async def show(c, tid, on=True):
    return await c.post(f"{BASE}/tasks/{tid}/show", json={"show": on})


async def test_done_needs_proof_and_proof_is_checked_on_the_server(client, outbox):
    await signup(client, outbox, name="Asha Rao")
    r = await done(client, T1)
    assert r.status_code == 409 and err(r) == "proof_needed"
    assert (await show(client, T1)).status_code == 409
    for kind, value in [("github", "https://gitlab.com/a/b"), ("github", "http://github.com/a/b"),
                        ("link", "http://example.com/x"), ("link", "not a link"),
                        ("text", " ".join(["word"] * 39)), ("text", "word " * 700)]:  # fmt: skip
        r = await proof(client, T1, kind, value)
        assert r.status_code == 400 and err(r) == "bad_proof", (kind, value)
    assert (await proof(client, T1, "video", "https://example.com")).status_code == 422
    assert (await proof(client, "py-1", "link", "https://example.com")).status_code == 404  # not a task id

    r = await proof(client, T1, "github", GH)
    assert r.status_code == 200, r.text
    t = r.json()["tasks"][T1]
    assert t["proof"]["type"] == "github" and t["proof"]["url"] == GH and t["done"] is False
    assert (await done(client, T1)).json()["tasks"][T1]["done"] is True
    r = await proof(client, T2, "text", WORDS40)
    assert r.json()["tasks"][T2]["proof"]["text"] == WORDS40 and r.json()["tasks"][T1]["done"] is True
    # an old page that still sends ticks in the autosave can't get round the lock
    r = await client.put(BASE, json={"tasks": {T2: {"done": True}}, "level": "mid"})
    assert r.status_code == 200 and r.json()["tasks"][T2]["done"] is False and r.json()["level"] == "mid"

    # removing the proof undoes done
    r = await client.delete(f"{BASE}/tasks/{T1}/proof")
    assert r.json()["tasks"][T1] == {"done": False, "proof": None, "show": False, "needsProof": False}


async def test_upload_type_size_owner_only_and_replace(client, outbox, make_client, db):
    await signup(client, outbox, name="Asha Rao")
    gif = io.BytesIO()
    Image.new("RGB", (5, 5)).save(gif, "GIF")
    for data, headers in [(gif.getvalue(), {"Content-Type": "image/jpeg"}),  # says JPEG, is a GIF
                          (b"<html><script>alert(1)</script></html>", {"Content-Type": "application/pdf"}),
                          (b"\x89PNG\r\n\x1a\n" + b"0" * 64, RAW)]:  # a PNG header and nothing else  # fmt: skip
        r = await upload(client, T1, data, name="work.jpg", headers=headers)
        assert r.status_code == 400 and err(r) == "bad_file"
    r = await upload(client, T1, PDF + b"0" * (5 * 1024 * 1024))
    assert r.status_code == 413
    assert await db[ROADMAP_PROOFS].count_documents({}) == 0

    r = await upload(client, T1, jpeg(), name="My sketch!!.png")  # the name's extension is not trusted
    assert r.status_code == 200, r.text
    f = r.json()["tasks"][T1]["proof"]["file"]
    assert f["type"] == "image/jpeg" and f["name"] == "My_sketch.jpg" and f["size"] > 0
    got = await client.get(f"/api/me/roadmap-proofs/file/{f['id']}")
    assert got.status_code == 200 and got.headers["content-type"] == "image/jpeg"
    assert got.headers["x-content-type-options"] == "nosniff" and got.headers["content-disposition"].startswith(
        "inline"
    )
    assert got.headers["cache-control"] == "private, no-store"

    other = make_client()
    await signup(other, outbox, "ravi@example.com", name="Ravi Kumar")
    assert (await other.get(f"/api/me/roadmap-proofs/file/{f['id']}")).status_code == 404
    assert (await make_client().get(f"/api/me/roadmap-proofs/file/{f['id']}")).status_code == 401
    assert (await upload(make_client(), T1, jpeg())).status_code == 401

    # replacing the proof deletes the old file
    r = await upload(client, T1, PDF, name="notes.pdf")
    f2 = r.json()["tasks"][T1]["proof"]["file"]
    assert f2["type"] == "application/pdf" and await db[ROADMAP_PROOFS].count_documents({"_id": f["id"]}) == 0
    got = await client.get(f"/api/me/roadmap-proofs/file/{f2['id']}")
    assert got.headers["content-disposition"].startswith("attachment") and got.content == PDF
    await proof(client, T1, "link", "https://www.figma.com/file/made-up")
    assert await db[ROADMAP_PROOFS].count_documents({}) == 0


async def test_another_kind_of_proof_is_stored_and_switching_keeps_done(client, outbox, db):
    await signup(client, outbox, name="Asha Rao")
    # the suggested kind is only the default: a GitHub link, a file and a written answer all work on the same task
    r = await proof(client, T1, "github", GH)
    p = r.json()["tasks"][T1]["proof"]
    assert p["type"] == "github" and p["url"] == GH
    assert (await done(client, T1)).status_code == 200
    r = await upload(client, T1, PDF, name="plan.pdf")
    t = r.json()["tasks"][T1]
    assert t["proof"]["type"] == "file" and t["done"] is True  # replacing keeps the task done
    fid = t["proof"]["file"]["id"]
    assert await db[ROADMAP_PROOFS].count_documents({"_id": fid}) == 1
    r = await proof(client, T1, "text", WORDS40)
    t = r.json()["tasks"][T1]
    assert t["proof"]["type"] == "text" and t["done"] is True
    assert await db[ROADMAP_PROOFS].count_documents({"_id": fid}) == 0  # the old file is gone
    doc = await db[ROADMAP_PROGRESS].find_one({})
    assert doc["tasks"][T1]["proof"]["type"] == "text"
    got = await client.get(BASE)
    assert got.json()["tasks"][T1]["proof"]["type"] == "text"  # the stored kind comes back
    r = await proof(client, T1, "github", "https://example.com/not-github")  # checked by the kind chosen
    assert r.status_code == 400 and err(r) == "bad_proof"


async def test_profile_shows_only_ticked_tasks_and_files_only_while_shown(
    client, outbox, make_client, db, razorpay, admin_client
):
    await signup(client, outbox, name="Asha Rao")
    _, order = await buy(client)
    oid = order["id"]
    expert, expert_id = await approved_expert(make_client, outbox, db)
    await (await admin_client("ops")).post(f"/api/admin/orders/{oid}/assign", json={"expertId": expert_id})
    await client.put("/api/me/job-profile", json={"data": {"personal": {"name": "Asha Rao"}}})

    fid = (await upload(client, T1, jpeg())).json()["tasks"][T1]["proof"]["file"]["id"]
    await proof(client, T2, "text", WORDS40)
    await done(client, T1)
    await done(client, T2)
    file_url = f"/api/work/{oid}/profile/proofs/{fid}"
    # not shared with the expert yet: nothing at all
    assert err(await expert.get(file_url)) == "no_consent"
    await client.put(
        "/api/me/job-profile", json={"data": {"personal": {"name": "Asha Rao"}}, "privacy": {"experts": True}}
    )
    seen = (await expert.get(f"/api/work/{oid}/profile")).json()
    assert seen["learnProjects"] == [] and "learnProjects" not in seen["data"]  # off by default
    assert (await expert.get(file_url)).status_code == 404
    assert (await client.get("/api/me/roadmaps-shown")).json() == {"items": []}

    assert (await show(client, T1)).json()["tasks"][T1]["show"] is True
    items = (await expert.get(f"/api/work/{oid}/profile")).json()["learnProjects"]
    assert [(i["slug"], i["taskId"], i["proof"]["type"]) for i in items] == [("data-analyst", T1, "file")]
    got = await expert.get(file_url)
    assert got.status_code == 200 and got.headers["x-content-type-options"] == "nosniff"
    assert (await client.get("/api/me/roadmaps-shown")).json()["items"][0]["taskId"] == T1
    other, _ = await approved_expert(make_client, outbox, db, "e2@example.com", "Other Expert")
    assert (await other.get(file_url)).status_code == 404  # not their order
    # the Job Profile itself is never written to
    assert (await client.get("/api/me/job-profile")).json()["data"] == {"personal": {"name": "Asha Rao"}}

    # undo done hides it again (and turns the switch off)
    r = await done(client, T1, False)
    assert r.json()["tasks"][T1]["show"] is False
    assert (await expert.get(file_url)).status_code == 404
    assert (await expert.get(f"/api/work/{oid}/profile")).json()["learnProjects"] == []
    # un-showing hides it too
    await show(client, T2)
    assert len((await expert.get(f"/api/work/{oid}/profile")).json()["learnProjects"]) == 1
    await show(client, T2, False)
    assert (await expert.get(f"/api/work/{oid}/profile")).json()["learnProjects"] == []


async def test_old_ticks_and_links_still_work(client, outbox, db):
    me = await signup(client, outbox, name="Asha Rao")
    uid = me["id"]
    tasks = {
        T1: {"done": True, "github": ""},
        T2: {"done": True, "github": GH},
        "s2-task-1": {"done": True, "github": "http://old.example.com/x"},
    }
    await db[ROADMAP_PROGRESS].insert_one({"_id": f"{uid}:data-analyst", "user_id": uid, "slug": "data-analyst",
                                           "tasks": tasks, "updated_at": now(), "started_at": now()})  # fmt: skip
    got = (await client.get(BASE)).json()["tasks"]
    assert got[T1] == {"done": True, "proof": None, "show": False, "needsProof": True}  # kept done: "Add proof"
    assert got[T2]["proof"] == {"type": "github", "url": GH} and got[T2]["needsProof"] is False
    assert got["s2-task-1"]["needsProof"] is True and got["s2-task-1"]["github"] == "http://old.example.com/x"
    r = await show(client, T1)
    assert r.status_code == 409 and err(r) == "not_done"  # no proof: not on the Job Profile
    assert (await show(client, T2)).status_code == 200
    r = await proof(client, T1, "link", "https://docs.example.com/my-notes")
    t = r.json()["tasks"][T1]
    assert t["done"] is True and t["needsProof"] is False
    assert (await show(client, T1)).json()["tasks"][T1]["show"] is True
    raw = (await db[ROADMAP_PROGRESS].find_one({"_id": f"{uid}:data-analyst"}))["tasks"][T1]
    assert "github" not in raw  # the old field goes once there is proof


async def test_export_erase_and_retention_include_the_files(client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    me = await signup(client, outbox, name="Asha Rao")
    uid = me["id"]
    await upload(client, T1, jpeg())
    await proof(client, T2, "link", "https://www.canva.com/design/made-up")
    exp = (await client.get("/api/me/data-export")).json()["learningPaths"]
    assert len(exp["proofFiles"]) == 1 and exp["proofFiles"][0]["task"] == T1 and "data" not in exp["proofFiles"][0]
    assert exp["progress"][0]["tasks"][T2]["proof"]["url"] == "https://www.canva.com/design/made-up"
    assert "roadmap_proofs" in {x["key"] for x in await R.schedule(db)}

    # retention: progress untouched for 3 years goes with its files
    old = now() - timedelta(days=1100)
    await db[ROADMAP_PROGRESS].update_one({"_id": f"{uid}:data-analyst"}, {"$set": {"updated_at": old}})
    await db[ROADMAP_PROOFS].update_many({}, {"$set": {"created_at": old}})
    counts = await R.run_types(db, "trust")
    assert counts["roadmap_progress"] == 1 and await db[ROADMAP_PROOFS].count_documents({}) == 0

    # erase with the account: the stored files too
    await upload(client, T1, jpeg())
    assert await db[ROADMAP_PROOFS].count_documents({"user_id": uid}) == 1
    out = await erase_user_data(db, uid)
    assert out["roadmap_proofs"] == 1 and await db[ROADMAP_PROOFS].count_documents({}) == 0
    assert await db[ROADMAP_PROGRESS].count_documents({"user_id": uid}) == 0
