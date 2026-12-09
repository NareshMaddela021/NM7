"""nm7 practice API and the course How the web works and APIs, with no database (runs with `pytest --noconftest`): the
sandbox answers like a small real API (CRUD, filters, errors, limits, login, ETag), the judge agrees with the frontend's
(content/courses/web/judge-cases.json), every API practice task's right request passes, its wrong one fails on a fresh
sandbox, every web lesson's Try it is right with its solution and wrong (with a hint) with its starter, the reference
lesson's Try it (all jobs nudges, job 9 is a 404, job 2 is right), the send endpoint keeps each student's sandbox apart
and saves a solve, a web lesson is done only after an API task is solved, and the DPDP lines. Runs on the in-memory
stand-in (tests/points_fakedb.py). Fake people and fake data only."""

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core import body_limit
from app.core.db import API_PRACTICE, COLLECTIONS, INDEXES, PRACTICE_API_SANDBOX
from app.core.errors import ApiError
from app.lessons import catalog as C
from app.lessons import router as L
from app.practice_api import judge as J
from app.practice_api import router as P
from app.practice_api import sandbox as S
from app.practice_api import tasks as T
from app.trust import retention as R
from tests.points_fakedb import FakeDB

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "frontend" / "src" / "content" / "courses" / "web"
BASE = "https://practice.nm7.si"
JSON_H = {"Content-Type": "application/json"}


def go(state, method, path, body=None, headers=None):
    text = body if isinstance(body, str) else (json.dumps(body) if body is not None else "")
    h = headers if headers is not None else (JSON_H if body is not None else {})
    return S.handle(state, method, BASE + path, h, text)


def run_req(state, r):
    return S.handle(
        state, r["method"], r["url"], {h["name"]: h["value"] for h in r.get("headers", [])}, r.get("body", "")
    )


def verdict(check, out):
    if not out["ok"]:
        return {"passed": False, "failed": "path"}
    after = out["state"]
    return J.judge(check, out["request"], out["response"], lambda m, p: S.handle(after, m, p)["response"])


def hint_for(task, out, v):
    """The frontend's hintFor (lib/lessons/web/judge.js), for the tests."""
    for h in task.get("hints", []):
        w = h["when"]
        ok = True
        for k, val in w.items():
            if k == "error":
                ok = ok and out.get("error") == val
            elif not out["ok"]:
                ok = False
            elif k == "path":
                ok = ok and re.search(val, out["request"]["path"].rstrip("/") or "/", re.I) is not None
            elif k == "status":
                ok = ok and out["response"]["status"] == val
            elif k == "method":
                ok = ok and out["request"]["method"] == val.upper()
            elif k == "failed":
                ok = ok and v["failed"] == val
        if w and ok:
            return h["text"]
    return None


# ---------------- the sandbox ----------------


def test_reading_lists_and_items():
    s = S.seed()
    r = go(s, "GET", "/api/jobs")["response"]
    assert r["status"] == 200 and len(r["json"]) == 6 and r["headers"]["X-Total-Count"] == "6"
    assert go(s, "GET", "/api/jobs/2")["response"]["json"]["title"] == "Frontend developer"
    assert go(s, "GET", "/api/jobs/9")["response"]["status"] == 404
    assert go(s, "GET", "/api/jobs/two")["response"]["status"] == 400
    assert go(s, "GET", "/api/jobz")["response"]["status"] == 404
    assert go(s, "GET", "/jobs")["response"]["status"] == 404
    assert go(s, "GET", "/api/broken")["response"]["status"] == 500
    assert go(s, "GET", "/api")["response"]["json"]["resources"][0] == "/api/jobs"
    assert [a["id"] for a in go(s, "GET", "/api/students/1/applications")["response"]["json"]] == [1, 2]


def test_filters_search_sort_and_pages():
    s = S.seed()
    assert {j["city"] for j in go(s, "GET", "/api/jobs?city=hyderabad")["response"]["json"]} == {"Hyderabad"}
    assert [j["id"] for j in go(s, "GET", "/api/jobs?q=data")["response"]["json"]] == [1, 6]
    assert [j["id"] for j in go(s, "GET", "/api/jobs?skill=python")["response"]["json"]] == [3, 6]
    assert go(s, "GET", "/api/jobs?sort=-salaryLpa")["response"]["json"][0]["id"] == 3
    r = go(s, "GET", "/api/jobs?limit=2&page=2")["response"]
    assert [j["id"] for j in r["json"]] == [3, 4] and r["headers"]["X-Total-Count"] == "6"
    assert go(s, "GET", "/api/jobs?limit=0")["response"]["status"] == 400
    assert go(s, "GET", "/api/jobs?colour=red")["response"]["status"] == 400
    v2 = go(s, "GET", "/api/v2/jobs?limit=2")["response"]["json"]
    assert v2["total"] == 6 and len(v2["data"]) == 2
    assert go(s, "GET", "/api/v1/jobs/2")["response"]["json"]["id"] == 2


def test_create_replace_delete_change_only_my_copy():
    s = S.seed()
    out = go(s, "POST", "/api/jobs", {"title": "QA intern", "company": "Testwise", "city": "Pune"})
    assert (
        out["response"]["status"] == 201 and out["response"]["headers"]["Location"] == "/api/jobs/7" and out["changed"]
    )
    assert len(s["jobs"]) == 6  # the state given in is never changed; the new one comes back
    s2 = out["state"]
    assert go(s2, "GET", "/api/jobs/7")["response"]["json"]["type"] == "full-time"
    put = go(s2, "PUT", "/api/jobs/4", {"title": "QA intern", "company": "Testwise", "city": "Hyderabad"})
    assert put["response"]["json"] == {
        "id": 4,
        "title": "QA intern",
        "company": "Testwise",
        "city": "Hyderabad",
        "type": "full-time",
        "skills": [],
    }
    d = go(put["state"], "DELETE", "/api/jobs/4")
    assert (
        d["response"]["status"] == 204
        and d["response"]["body"] == ""
        and "Content-Type" not in d["response"]["headers"]
    )
    assert go(d["state"], "GET", "/api/jobs/4")["response"]["status"] == 404
    assert go(d["state"], "DELETE", "/api/jobs/4")["response"]["status"] == 404
    assert S.seed()["jobs"][3]["city"] == "Chennai"  # Reset data is untouched


def test_the_errors_a_student_meets():
    s = S.seed()
    assert go(s, "POST", "/api/students", {"name": "Lata"}, headers={})["response"]["status"] == 415
    assert go(s, "POST", "/api/students", {"name": "Lata"})["response"]["json"]["field"] == "email"
    assert go(s, "POST", "/api/jobs", '{"title": "x"')["response"]["status"] == 400
    assert go(s, "POST", "/api/jobs", "")["response"]["status"] == 400
    assert go(s, "POST", "/api/applications", {"studentId": 1, "jobId": 99})["response"]["status"] == 422
    assert (
        go(s, "POST", "/api/applications", {"studentId": 1, "jobId": 2, "status": "Shortlisted"})["response"]["status"]
        == 422
    )
    r = go(s, "DELETE", "/api/jobs")["response"]
    assert r["status"] == 405 and r["headers"]["Allow"] == "GET, POST"
    assert go(s, "POST", "/api/jobs/2", {})["response"]["status"] == 405
    assert go(s, "PATCH", "/api/jobs/2", {})["response"]["status"] == 405
    assert go(s, "PUT", "/api/jobs/99", {"title": "a", "company": "b", "city": "c"})["response"]["status"] == 404


def test_limits():
    s = S.seed()
    big = {"title": "x" * 100, "company": "y", "city": "z", "skills": ["a" * 40] * 20, "pad": "p" * S.BODY_LIMIT}
    assert go(s, "POST", "/api/jobs", big)["response"]["status"] == 413
    for _ in range(S.ITEM_CAP - 6):
        s = go(s, "POST", "/api/jobs", {"title": "t", "company": "c", "city": "x"})["state"]
    assert len(s["jobs"]) == S.ITEM_CAP
    assert go(s, "POST", "/api/jobs", {"title": "t", "company": "c", "city": "x"})["response"]["status"] == 409
    assert (
        go(s, "GET", "/api/jobs", headers={f"X-{i}": "1" for i in range(S.HEADER_LIMIT + 1)})["response"]["status"]
        == 400
    )


def test_login_token_and_me():
    s = S.seed()
    ok = go(s, "POST", "/api/login", {"email": "asha@example.test", "password": S.PASSWORD})["response"]
    assert ok["status"] == 200 and ok["json"]["token"] == "practice-token-1"
    assert go(s, "POST", "/api/login", {"email": "asha@example.test", "password": "nope"})["response"]["status"] == 401
    no = go(s, "GET", "/api/me")["response"]
    assert no["status"] == 401 and no["headers"]["WWW-Authenticate"] == "Bearer"
    assert (
        go(s, "GET", "/api/me", headers={"Authorization": "Bearer practice-token-1"})["response"]["json"]["name"]
        == "Asha Rao"
    )
    assert go(s, "GET", "/api/me", headers={"Authorization": "Bearer practice-token-77"})["response"]["status"] == 401


def test_etag_gives_304():
    s = S.seed()
    tag = go(s, "GET", "/api/jobs/2")["response"]["headers"]["ETag"]
    r = go(s, "GET", "/api/jobs/2", headers={"If-None-Match": tag})["response"]
    assert r["status"] == 304 and r["body"] == ""
    assert go(s, "GET", "/api/jobs/3", headers={"If-None-Match": tag})["response"]["status"] == 200


def test_the_address_the_lessons_show_is_answered_here():
    s = S.seed()
    for url in (
        "https://practice.nm7.si/api/jobs/2",
        "practice.nm7.si/api/jobs/2",
        "/api/jobs/2",
        "HTTPS://Practice.NM7.si/api/jobs/2",
    ):
        assert S.handle(s, "GET", url)["response"]["json"]["id"] == 2, url
    assert S.handle(s, "GET", "http://practice.nm7.si/api/jobs/2")["request"]["secure"] is False
    for url in (
        "https://practise.nm7.si/api/jobs",
        "https://practice.nm7.sl/api/jobs",
        "https://practice.nm7.si:8080/api/jobs",
        "https://example.test/api/jobs",
        "ftp://practice.nm7.si/api",
        "",
        "https://practice.nm7.si/api/ jobs",
    ):
        out = S.handle(s, "GET", url)
        assert out["ok"] is False and out["error"] == "unknown_host", url
    raw = S.handle(s, "GET", BASE + "/api/jobs?city=Pune")["request"]["raw"]
    assert raw.startswith("GET /api/jobs?city=Pune HTTP/1.1\nHost: practice.nm7.si")


# ---------------- the judge ----------------


@pytest.mark.parametrize(
    "case", json.loads((WEB / "judge-cases.json").read_text(encoding="utf-8"))["cases"], ids=lambda c: c["name"]
)
def test_the_judge_agrees_with_the_frontend(case):
    again = (lambda m, p: case["again"]) if case.get("again") else None
    assert J.judge(case["check"], case["request"], case["response"], again) == case["expect"]


# ---------------- the API practice bank ----------------


def test_every_task_passes_with_its_right_request_and_fails_with_its_wrong_one():
    bank = T.bank()
    assert len([t for t in bank.values() if t["level"] == "easy"]) >= 30
    for tid, t in bank.items():
        for kind, want in (("solution", True), ("wrong", False)):
            s = S.seed()
            for r in t.get("setup", []):
                s = run_req(s, r)["state"]
            out = run_req(s, t[kind])
            assert verdict(t["check"], out)["passed"] is want, (tid, kind, out.get("response", {}).get("status"))


def test_the_hard_tasks_w3():
    """About a third of the bank is Hard (W3), each one solvable from the starting data (plus its setup)."""
    hard = {k: t for k, t in T.bank().items() if t["level"] == "hard"}
    assert len(hard) >= 30 and list(hard) == [f"api-h{n}" for n in range(1, len(hard) + 1)]
    for lid in [x for x in C.LESSONS["web"] if x.split("-")[1] in ("7", "8", "9")]:
        assert any(p in hard for p in C.PRACTICE[lid]), lid


def test_the_bank_words_and_checks_have_the_same_tasks():
    for p in sorted((WEB / "practice").glob("*.json")):
        front = json.loads(p.read_text(encoding="utf-8"))
        back = json.loads((T.DIR / p.name).read_text(encoding="utf-8"))
        assert front["level"] == back["level"] == p.stem
        assert [t["id"] for t in front["tasks"]] == list(back["tasks"]), p.name


READY = {"api-e1", "api-e30", "api-e34"}  # "press Send as it is" tasks (api-e30 is right only on the second Send)


def test_the_tester_starts_each_task_wrong_or_unfinished():
    words = {
        t["id"]: t
        for p in (WEB / "practice").glob("*.json")
        for t in json.loads(p.read_text(encoding="utf-8"))["tasks"]
    }
    for tid, t in T.bank().items():
        out = run_req(S.seed(), words[tid]["start"])
        if tid not in READY:
            assert verdict(t["check"], out)["passed"] is False, tid


# ---------------- the web lessons' Try it ----------------

LESSONS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((WEB / "lessons").glob("*.json"))}


@pytest.mark.parametrize("lid", sorted(LESSONS))
def test_try_it_is_right_with_its_solution_and_wrong_with_a_hint_with_its_starter(lid):
    t = LESSONS[lid]["tryIt"]
    assert verdict(t["check"], run_req(S.seed(), t["solution"]))["passed"] is True
    out = run_req(S.seed(), t["start"])
    v = verdict(t["check"], out)
    assert v["passed"] is False
    assert hint_for(t, out, v), "the starter's mistake gets one of the lesson's hints"


def test_the_reference_lesson_try_it():
    t = LESSONS["web-3-1"]["tryIt"]
    assert t["start"]["url"] == BASE + "/api/jobs"
    s = S.seed()
    all_jobs = go(s, "GET", "/api/jobs")
    assert all_jobs["response"]["status"] == 200
    v = verdict(t["check"], all_jobs)
    assert v == {"passed": False, "failed": "path"} and "every job" in hint_for(t, all_jobs, v)
    nine = go(s, "GET", "/api/jobs/9")
    v = verdict(t["check"], nine)
    assert nine["response"]["status"] == 404 and hint_for(t, nine, v).startswith("404")
    assert verdict(t["check"], go(s, "GET", "/api/jobs/2"))["passed"] is True


# ---------------- the endpoints (in-memory database) ----------------

A, B = "u-fake-web-a", "u-fake-web-b"


def send(**kw):
    return P.SendIn(**{"headers": [], "body": "", **kw})


async def test_each_student_has_their_own_sandbox():
    db = FakeDB()
    out = await P.run(db, A, send(method="DELETE", url=BASE + "/api/jobs/6"))
    assert out["response"]["status"] == 204 and "verdict" not in out
    assert len(db[PRACTICE_API_SANDBOX].docs[A]["jobs"]) == 5
    assert (await P.run(db, A, send(method="GET", url=BASE + "/api/jobs/6")))["response"]["status"] == 404
    assert (await P.run(db, B, send(method="GET", url=BASE + "/api/jobs/6")))["response"]["status"] == 200
    assert B not in db[PRACTICE_API_SANDBOX].docs  # reading saves nothing
    assert db[API_PRACTICE].docs == {}
    await P.reset(SimpleNamespace(user=SimpleNamespace(id=A)), db)
    assert (await P.run(db, A, send(method="GET", url=BASE + "/api/jobs/6")))["response"]["status"] == 200


async def test_a_task_send_is_checked_and_a_pass_is_saved_once():
    db = FakeDB()
    wrong = await P.run(db, A, send(method="GET", url=BASE + "/api/jobs", task="api-e4"))
    assert wrong["verdict"] == {"passed": False, "failed": "path"} and wrong["solved"] is False
    right = await P.run(db, A, send(method="GET", url=BASE + "/api/jobs/3", task="api-e4"))
    assert right["solved"] is True
    doc = db[API_PRACTICE].docs[f"{A}:api-e4"]
    assert doc["solved"] is True and doc["tries"] == 2 and doc["level"] == "easy" and doc["user_id"] == A
    first = doc["solved_at"]
    await P.run(db, A, send(method="GET", url=BASE + "/api/jobs/3", task="api-e4"))
    assert db[API_PRACTICE].docs[f"{A}:api-e4"]["solved_at"] == first
    assert await P.solved_ids(db, A) == ["api-e4"] and await P.solved_ids(db, B) == []
    bad_host = await P.run(db, A, send(method="GET", url="https://example.test/api/jobs/3", task="api-e5"))
    assert bad_host["ok"] is False and bad_host["solved"] is False
    with pytest.raises(ApiError) as e:
        await P.run(db, A, send(method="GET", url=BASE + "/api", task="api-x1"))
    assert e.value.code == "not_found"


async def test_a_web_lesson_is_done_only_after_an_api_task_is_solved():
    db = FakeDB()
    auth = SimpleNamespace(user=SimpleNamespace(id=A))
    with pytest.raises(ApiError) as e:
        await L.finish("web-3-1", L.DoneIn(tries=0), auth, db)
    assert e.value.code == "practice_first"
    await P.run(db, A, send(method="GET", url=BASE + "/api/jobs/5", task="api-e5"))  # solved, but not one of web-3-1's
    with pytest.raises(ApiError):
        await L.finish("web-3-1", L.DoneIn(tries=0), auth, db)
    await P.run(db, A, send(method="GET", url=BASE + "/api/jobs/99", task="api-e6"))
    out = await L.finish("web-3-1", L.DoneIn(tries=1), auth, db)
    assert out["first"] is True and out["points"] == 5
    live = len(C.LESSONS["web"])  # 16 from W1, 30 with W3, 44 once W2 is in too
    assert out["courses"]["web"] == {"done": 1, "live": live, "total": 44, "finished": False}


def test_the_web_lessons_on_the_server():
    assert C.course_of("web-3-1") == "web" and "web" in C.API_PRACTICE_COURSES
    for lid in C.LESSONS["web"]:
        assert all(p in T.bank() for p in C.PRACTICE[lid]), lid


# ---------------- DPDP and limits ----------------


def test_dpdp_retention_erase_and_export():
    sand, prog = R.TYPES["practice_api_sandbox"], R.TYPES["api_practice"]
    assert sand.collection == PRACTICE_API_SANDBOX and sand.days == 7 and sand.max_days <= 30
    assert prog.collection == API_PRACTICE and prog.days == 1095
    ttl = [i for i in INDEXES[PRACTICE_API_SANDBOX] if i.document.get("expireAfterSeconds")]
    assert ttl and ttl[0].document["expireAfterSeconds"] == 30 * 86400
    assert PRACTICE_API_SANDBOX in COLLECTIONS and API_PRACTICE in COLLECTIONS
    app = ROOT / "backend" / "app"
    erase = (app / "me" / "erase.py").read_text(encoding="utf-8")
    assert "gone(PRACTICE_API_SANDBOX, mine)" in erase and "gone(API_PRACTICE, mine)" in erase
    export = (app / "hire" / "vetting" / "trust.py").read_text(encoding="utf-8")
    assert '"practiceApiSandbox"' in export and '"apiPractice"' in export


def test_request_size_limit_and_rate_limit():
    assert body_limit.limit_for("/api/practice-api/send") == 16 * 1024
    assert P.RATE[0][0] == 30
