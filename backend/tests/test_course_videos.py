"""Admin -> Courses -> SQL -> Lesson videos (app/courses/videos.py): signed upload addresses for Cloudflare R2, saving,
replacing and removing a lesson's video, the public {lesson: url} map course mode reads, and storage not set up.
R2 is a stand-in: signed addresses come from a real (offline) boto3 client with fake keys; head_object and
delete_object read and change an in-memory bucket. Fake people only."""

from urllib.parse import parse_qs, urlparse

import pytest
from botocore.exceptions import ClientError

from app.core.config import get_settings
from app.core.db import AUDIT_LOG, COURSE_VIDEOS
from app.courses import videos as V
from tests.conftest import signup

BASE = "/api/admin/course-videos/sql"
PUBLIC_BASE = "https://pub-fake.r2.dev"
MB = 1024 * 1024


class FakeR2:
    """head_object / delete_object over a dict {key: (size, type)}; presigning by a real boto3 client, no network."""

    def __init__(self):
        self.objects: dict[str, tuple[int, str]] = {}
        self.deleted: list[str] = []
        self.fail_delete = False
        self.heads = 0
        self.real = V._client("fakeaccount", "fake-key-id", "fake-secret")

    def generate_presigned_url(self, *a, **kw):
        return self.real.generate_presigned_url(*a, **kw)

    def head_object(self, Bucket, Key):  # noqa: N803 - boto3's names
        self.heads += 1
        if Key not in self.objects:
            raise ClientError({"Error": {"Code": "404", "Message": "Not Found"}}, "HeadObject")
        size, kind = self.objects[Key]
        return {"ContentLength": size, "ContentType": kind}

    def delete_object(self, Bucket, Key):  # noqa: N803
        if self.fail_delete:
            raise ClientError({"Error": {"Code": "500", "Message": "boom"}}, "DeleteObject")
        self.deleted.append(Key)
        self.objects.pop(Key, None)
        return {}


@pytest.fixture
def r2(monkeypatch):
    s = get_settings()
    for name, value in {"r2_account_id": "fakeaccount", "r2_access_key_id": "fake-key-id",
                        "r2_secret_access_key": "fake-secret", "r2_bucket": "nm7-course-videos",
                        "r2_public_base_url": PUBLIC_BASE + "/"}.items():  # fmt: skip
        monkeypatch.setattr(s, name, value)
    fake = FakeR2()
    monkeypatch.setattr(V, "s3_client", lambda: fake)
    V.MAP.clear()
    yield fake
    V.MAP.clear()


async def upload(c, fake: FakeR2, lesson="sql-3-2", size=12 * MB, kind="video/mp4", duration=312.44):
    r = await c.post(f"{BASE}/{lesson}/upload-url", json={"contentType": kind, "sizeBytes": size})
    assert r.status_code == 200, r.text
    key = r.json()["key"]
    fake.objects[key] = (size, kind)  # the browser's PUT
    r = await c.put(f"{BASE}/{lesson}", json={"key": key, "sizeBytes": size, "durationS": duration})
    assert r.status_code == 200, r.text
    return r.json()


# ---------- who may call ----------


async def test_admin_only(client, make_client, outbox, r2):
    calls = [("get", BASE, None), ("post", f"{BASE}/sql-3-2/upload-url", {"contentType": "video/mp4", "sizeBytes": 9}),
             ("put", f"{BASE}/sql-3-2", {"key": "courses/sql/sql-3-2/1797584017000.mp4", "sizeBytes": 9}),
             ("delete", f"{BASE}/sql-3-2", None)]  # fmt: skip
    for method, url, body in calls:
        kw = {"json": body} if body is not None else {}
        assert (await getattr(client, method)(url, **kw)).status_code == 401
    student = make_client()
    await signup(student, outbox, email="asha@example.com", name="Asha Reddy")
    for method, url, body in calls:
        kw = {"json": body} if body is not None else {}
        r = await getattr(student, method)(url, **kw)
        assert r.status_code == 403 and r.json()["error"]["code"] == "admin_only"
    assert r2.heads == 0 and r2.deleted == []


# ---------- signed upload address ----------


async def test_upload_url_is_signed_for_the_exact_type_and_size(admin_client, r2):
    owner = await admin_client("owner")
    r = await owner.post(f"{BASE}/sql-3-2/upload-url", json={"contentType": "video/mp4", "sizeBytes": 12 * MB})
    assert r.status_code == 200
    body = r.json()
    assert body["key"].startswith("courses/sql/sql-3-2/") and body["key"].endswith(".mp4")
    assert body["headers"] == {"Content-Type": "video/mp4"} and body["expiresIn"] == 900
    url = urlparse(body["uploadUrl"])
    assert url.netloc == "fakeaccount.r2.cloudflarestorage.com"
    assert url.path == f"/nm7-course-videos/{body['key']}"
    q = parse_qs(url.query)
    assert q["X-Amz-SignedHeaders"] == ["content-length;content-type;host"]
    assert q["X-Amz-Expires"] == ["900"] and "/auto/s3/" in q["X-Amz-Credential"][0]
    assert "fake-secret" not in r.text
    r = await owner.post(f"{BASE}/sql-5-views/upload-url", json={"contentType": "video/webm", "sizeBytes": 5})
    assert r.status_code == 200 and r.json()["key"].endswith(".webm")


async def test_upload_url_refuses_wrong_type_too_big_and_unknown_lessons(admin_client, r2):
    owner = await admin_client("owner")

    async def ask(lesson, kind, size, course="sql"):
        url = f"/api/admin/course-videos/{course}/{lesson}/upload-url"
        return await owner.post(url, json={"contentType": kind, "sizeBytes": size})

    r = await ask("sql-3-2", "video/quicktime", MB)
    assert r.status_code == 415 and r.json()["error"]["code"] == "bad_type"
    r = await ask("sql-3-2", "image/png", MB)
    assert r.status_code == 415
    r = await ask("sql-3-2", "video/mp4", 500 * MB + 1)
    assert r.status_code == 413 and r.json()["error"]["code"] == "too_large"
    assert (await ask("sql-3-2", "video/mp4", 500 * MB)).status_code == 200  # exactly 500 MB is fine
    assert (await ask("sql-3-2", "video/mp4", 0)).status_code == 400
    assert (await ask("sql-99-1", "video/mp4", MB)).status_code == 404
    assert (await ask("dsa-1-1", "video/mp4", MB)).status_code == 404  # a lesson of another course
    assert (await ask("sql-1-1", "video/mp4", MB, course="cooking")).status_code == 404


# ---------- save, replace, remove ----------


async def test_save_checks_the_object_and_builds_the_url_itself(admin_client, r2, db):
    owner = await admin_client("owner")
    r = await owner.post(f"{BASE}/sql-3-2/upload-url", json={"contentType": "video/mp4", "sizeBytes": 12 * MB})
    key = r.json()["key"]

    async def save(**body):
        return await owner.put(f"{BASE}/sql-3-2", json={"key": key, "sizeBytes": 12 * MB, **body})

    r = await save()
    assert r.status_code == 400 and r.json()["error"]["code"] == "not_uploaded"  # nothing in the bucket yet
    r2.objects[key] = (12 * MB - 1, "video/mp4")
    r = await save()
    assert r.status_code == 400 and r.json()["error"]["code"] == "size_mismatch"
    r2.objects[key] = (12 * MB, "text/html")
    assert (await save()).json()["error"]["code"] == "bad_type"
    r2.objects[key] = (12 * MB, "video/mp4")
    other = key.replace("sql-3-2", "sql-3-3")
    r2.objects[other] = (12 * MB, "video/mp4")
    r = await owner.put(f"{BASE}/sql-3-2", json={"key": other, "sizeBytes": 12 * MB})
    assert r.status_code == 400 and r.json()["error"]["code"] == "bad_key"  # another lesson's prefix
    for bad in ("videos/x.mp4", f"../{key}", key.replace(".mp4", ".mov"), "courses/sql/sql-3-2/abc.mp4"):
        r = await owner.put(f"{BASE}/sql-3-2", json={"key": bad, "sizeBytes": 12 * MB})
        assert r.status_code == 400, bad
    assert (await save(durationS=-3)).status_code == 400
    assert await db[COURSE_VIDEOS].count_documents({}) == 0

    r = await save(durationS=312.44, url="https://evil.example/x.mp4")  # a sent url is ignored
    assert r.status_code == 200
    v = r.json()
    assert v["url"] == f"{PUBLIC_BASE}/{key}" and v["sizeBytes"] == 12 * MB and v["durationS"] == 312.4
    doc = await db[COURSE_VIDEOS].find_one({"_id": "sql:sql-3-2"})
    assert set(doc) == {"_id", "course", "lesson_id", "url", "key", "size_bytes", "duration_s", "content_type",
                        "uploaded_by", "uploaded_at"}  # fmt: skip
    assert doc["course"] == "sql" and doc["lesson_id"] == "sql-3-2" and doc["uploaded_by"]
    entry = await db[AUDIT_LOG].find_one({"action": "course_video.save"})
    assert entry["target"] == "sql-3-2" and entry["data"]["key"] == key
    listed = (await owner.get(BASE)).json()
    assert listed["configured"] is True and listed["maxBytes"] == 500 * MB
    assert listed["videos"]["sql-3-2"]["sizeBytes"] == 12 * MB


async def test_replace_deletes_the_old_object_and_remove_deletes_both(admin_client, r2, db):
    owner = await admin_client("owner")
    first = await upload(owner, r2)
    second = await upload(owner, r2, size=20 * MB, kind="video/webm")
    assert second["key"] != first["key"] and second["key"].endswith(".webm")
    assert r2.deleted == [first["key"]] and first["key"] not in r2.objects
    assert await db[COURSE_VIDEOS].count_documents({}) == 1
    entry = await db[AUDIT_LOG].find_one({"action": "course_video.replace"})
    assert entry["data"]["replaced_key"] == first["key"] and entry["data"]["old_deleted"] is True

    r2.fail_delete = True  # R2 refuses: nothing changes
    r = await owner.delete(f"{BASE}/sql-3-2")
    assert r.status_code == 502 and await db[COURSE_VIDEOS].count_documents({}) == 1
    r2.fail_delete = False
    r = await owner.delete(f"{BASE}/sql-3-2")
    assert r.status_code == 200 and r.json() == {"removed": True}
    assert r2.deleted[-1] == second["key"] and await db[COURSE_VIDEOS].count_documents({}) == 0
    assert await db[AUDIT_LOG].find_one({"action": "course_video.remove", "target": "sql-3-2"})
    assert (await owner.delete(f"{BASE}/sql-3-2")).status_code == 404


# ---------- the public map ----------


async def test_public_map_is_cached_and_cleared_on_save_and_remove(admin_client, client, r2, db):
    owner = await admin_client("owner")
    assert (await client.get("/api/public/course-videos/sql")).json() == {}
    v = await upload(owner, r2)
    await upload(owner, r2, lesson="sql-1-1")
    r = await client.get("/api/public/course-videos/sql")
    assert r.status_code == 200 and r.json() == {
        "sql-3-2": v["url"],
        "sql-1-1": f"{PUBLIC_BASE}/" + (await db[COURSE_VIDEOS].find_one({"_id": "sql:sql-1-1"}))["key"],
    }
    await db[COURSE_VIDEOS].delete_many({})  # behind the API's back: the cached map is still served
    assert set((await client.get("/api/public/course-videos/sql")).json()) == {"sql-3-2", "sql-1-1"}
    V.MAP.clear()
    assert (await client.get("/api/public/course-videos/sql")).json() == {}
    await upload(owner, r2, lesson="sql-2-1")  # a save clears the map
    assert set((await client.get("/api/public/course-videos/sql")).json()) == {"sql-2-1"}
    await owner.delete(f"{BASE}/sql-2-1")  # and so does a remove
    assert (await client.get("/api/public/course-videos/sql")).json() == {}
    assert (await client.get("/api/public/course-videos/cooking")).json() == {}


async def test_detail_map_carries_each_length_and_the_start_here_video(admin_client, client, r2, db):
    owner = await admin_client("owner")
    v = await upload(owner, r2, duration=312.44)
    s = await upload(owner, r2, lesson="start-video", duration=241.0)
    assert s["lessonId"] == "start-video" and s["key"].startswith("courses/sql/start-video/")
    assert (await db[COURSE_VIDEOS].find_one({"_id": "sql:start-video"}))["duration_s"] == 241.0
    r = await client.get("/api/public/course-videos/sql?detail=1")
    assert r.status_code == 200 and r.json() == {
        "sql-3-2": {"url": v["url"], "durationS": 312.4},
        "start-video": {"url": s["url"], "durationS": 241.0},
    }
    # the first shape is unchanged for any reader of {lesson: url}
    assert (await client.get("/api/public/course-videos/sql")).json() == {"sql-3-2": v["url"], "start-video": s["url"]}
    assert set((await owner.get(BASE)).json()["videos"]) == {"sql-3-2", "start-video"}
    # only the course's own Start here ids: another id is still refused
    r = await owner.post(f"{BASE}/start-nothing/upload-url", json={"contentType": "video/mp4", "sizeBytes": MB})
    assert r.status_code == 404
    assert (await owner.delete(f"{BASE}/start-video")).status_code == 200
    assert "start-video" not in (await client.get("/api/public/course-videos/sql?detail=1")).json()


# ---------- storage not set up ----------


async def test_not_configured_answers_503_and_the_public_map_is_empty(admin_client, client, db, monkeypatch):
    monkeypatch.setattr(get_settings(), "r2_bucket", "")
    V.MAP.clear()
    owner = await admin_client("owner")
    r = await owner.get(BASE)
    assert r.status_code == 200 and r.json()["configured"] is False and "not set up" in r.json()["message"]
    for method, url, body in [
        ("post", f"{BASE}/sql-3-2/upload-url", {"contentType": "video/mp4", "sizeBytes": MB}),
        ("put", f"{BASE}/sql-3-2", {"key": "courses/sql/sql-3-2/1797584017000.mp4", "sizeBytes": MB}),
        ("delete", f"{BASE}/sql-3-2", None),
    ]:
        kw = {"json": body} if body is not None else {}
        r = await getattr(owner, method)(url, **kw)
        assert r.status_code == 503 and r.json()["error"]["code"] == "video_storage_not_configured"
    await db[COURSE_VIDEOS].insert_one({"_id": "sql:sql-3-2", "course": "sql", "lesson_id": "sql-3-2",
                                        "url": "https://pub-old.r2.dev/x.mp4", "key": "x"})  # fmt: skip
    r = await client.get("/api/public/course-videos/sql")
    assert r.status_code == 200 and r.json() == {}


def test_videos_are_not_personal_data():
    from app.trust import retention as R

    assert all(t.collection != COURSE_VIDEOS for t in R.TYPES.values())
    assert "Not personal data" in (V.__doc__ or "")
