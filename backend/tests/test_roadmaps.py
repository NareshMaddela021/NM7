"""Learning paths 2.0: progress per roadmap (autosave), Notify me, role requests (no person), Admin counts."""

from tests.conftest import signup


async def test_progress_autosaves_and_stays_per_person(client, outbox, make_client):
    await signup(client, outbox)
    r = await client.get("/api/me/roadmaps/ai-engineer")
    assert r.status_code == 200 and r.json()["started"] is False
    body = {"level": "mid", "done": ["s1-oop", "s1-oop", "s3-tokens"]}
    r = await client.put("/api/me/roadmaps/ai-engineer", json=body)
    assert r.status_code == 200, r.text
    assert r.json()["done"] == ["s1-oop", "s3-tokens"] and r.json()["level"] == "mid"
    r = await client.put(
        "/api/me/roadmaps/ai-engineer",
        json={
            "cloud": "aws",
            "projects": {"s9-rag": {"github": "github.com/sai/rag", "demo": "https://rag.example.com"}},
        },
    )
    j = r.json()
    assert j["done"] == ["s1-oop", "s3-tokens"] and j["cloud"] == "aws"  # fields not sent are kept
    assert j["projects"]["s9-rag"]["github"] == "https://github.com/sai/rag"
    mine = (await client.get("/api/me/roadmaps")).json()
    assert [p["slug"] for p in mine["progress"]] == ["ai-engineer"]

    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Kumar")
    assert (await other.get("/api/me/roadmaps/ai-engineer")).json()["done"] == []


async def test_bad_input_is_refused(client, outbox):
    await signup(client, outbox)
    assert (await client.put("/api/me/roadmaps/ai-engineer", json={"done": ["<script>"]})).status_code == 422
    assert (await client.put("/api/me/roadmaps/ai-engineer", json={"level": "guru"})).status_code == 422
    r = await client.put("/api/me/roadmaps/ai-engineer", json={"projects": {"s9-rag": {"github": "not a link"}}})
    assert r.status_code == 422
    assert (await client.get("/api/me/roadmaps/Bad Slug!")).status_code == 404


async def test_notify_and_requests_show_in_admin(client, outbox, admin_client):
    await signup(client, outbox)
    assert (await client.post("/api/me/roadmaps/data-analyst/notify", json={"on": True})).status_code == 200
    assert (await client.post("/api/me/roadmaps/data-analyst/notify", json={"on": True})).status_code == 200
    assert (await client.get("/api/me/roadmaps")).json()["notify"] == ["data-analyst"]
    assert (await client.post("/api/me/roadmaps-request", json={"q": "  Pharmacist "})).status_code == 204
    assert (await client.post("/api/me/roadmaps-request", json={"q": "call me 9876543210"})).status_code == 400
    a = await admin_client()
    j = (await a.get("/api/admin/roadmaps")).json()
    assert j["notify"] == [{"slug": "data-analyst", "n": 1}]
    assert j["requests"][0]["q"] == "pharmacist" and j["requests"][0]["n"] == 1
    assert (await client.post("/api/me/roadmaps/data-analyst/notify", json={"on": False})).status_code == 200
    assert (await a.get("/api/admin/roadmaps")).json()["notify"] == []


async def test_signed_out_is_refused(client):
    assert (await client.get("/api/me/roadmaps")).status_code == 401
