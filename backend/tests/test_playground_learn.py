"""Code playground STEP C: projects (file tree, tests, publish on the profile) and hidden tests with a score."""

import subprocess
import sys

import pytest

from app.core.db import PLAYGROUND_PROJECTS, PLAYGROUND_RESULTS, SHARES, USERS
from app.core.time import now
from app.me.erase import erase_user_data
from app.playground import checks as K
from app.playground import problems as PB
from app.playground import projects as PJ
from app.playground import snippets as S
from app.trust import consent as C
from app.trust import retention as R
from app.trust.code import providers as P
from tests.conftest import signup

BASE = "/api/me/playground/projects"
FILES = [{"path": "main.py", "text": "from lib.util import twice\nprint(twice(int(input())))"},
         {"path": "lib/util.py", "text": "def twice(n):\n    return 2 * n\n"}]  # fmt: skip
TESTS = [
    {"name": "two", "stdin": "2", "expected": "4"},
    {"name": "secret", "stdin": "5", "expected": "10", "hidden": True},
]


async def _make(client, **over):
    body = {"title": "Doubler", "language": "python", "files": FILES, "folders": ["lib", "data/raw"], "tests": TESTS,
            "consent": True, **over}  # fmt: skip
    return await client.post(BASE, json=body)


async def _uid(db, email="sai@example.com"):
    return (await db[USERS].find_one({"email": email}))["_id"]


# --- the practice problems --------------------------------------------------------------------------------------


@pytest.mark.parametrize("prob", PB.PROBLEMS, ids=lambda p: p["id"])
def test_every_problem_reference_passes_every_test(prob):
    """The reference solution gives the expected output for every sample and hidden test (no wrong answer ships)."""
    for case in [*prob["samples"], *prob["hidden"]]:
        r = subprocess.run([sys.executable, "-I", "-c", prob["ref"]], input=case["stdin"], capture_output=True,
                           text=True, timeout=20)  # fmt: skip
        assert r.returncode == 0, (prob["id"], r.stderr)
        assert P.same_output(r.stdout, case["expected"]), (prob["id"], case, r.stdout)


def test_problems_are_complete_and_roles_exist():
    from app.hire.vetting.roles import BY_SLUG

    assert len(PB.BY_ID) == len(PB.PROBLEMS)
    for p in PB.PROBLEMS:
        assert p["level"] in PB.LEVELS and len(p["samples"]) >= 1 and len(p["hidden"]) >= 3, p["id"]
        assert all(r == "any" or r in BY_SLUG for r in p["roles"]), p["id"]
        for f in ("title", "text"):
            assert set(p[f]) == {"en", "te", "hi"} and all(p[f].values()), (p["id"], f)
    own = [p["id"] for p in PB.for_role("devops-aws")]
    assert own[:2] == ["balanced-brackets", "valid-ipv4"] and "sum-two" in own
    assert all("any" in p["roles"] for p in PB.for_role(None))


async def test_public_problem_views_never_send_hidden_tests(client):
    r = (await client.get("/api/public/playground/problems?lang=te")).json()
    assert len(r["items"]) == len(PB.PROBLEMS) and r["items"][0]["title"] == "రెండు సంఖ్యలను కలపండి"
    one = (await client.get("/api/public/playground/problems/sum-two")).json()["item"]
    assert one["hiddenCount"] == 4 and "hidden" not in one and "ref" not in one
    hidden_inputs = [h["stdin"] for h in PB.BY_ID["sum-two"]["hidden"]]
    text = (await client.get("/api/public/playground/problems/sum-two")).text
    assert not any(f'"{x}"' in text for x in hidden_inputs)
    assert (await client.get("/api/public/playground/problems/nope")).status_code == 404


# --- hidden tests on the sandbox ----------------------------------------------------------------------------------


async def test_check_scores_hidden_tests_on_the_sandbox(client, outbox, db):
    body = {"problem": "sum-two", "language": "python", "source": "print(sum(map(int, input().split())))"}
    assert (await client.post("/api/me/playground/check", json=body)).status_code == 401
    await signup(client, outbox)
    r = await client.post("/api/me/playground/check", json=body)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["score"] == 100 and out["passed"] == out["total"] == 4 and out["best"] == 100
    assert [s["name"] for s in out["samples"]] == ["Sample 1", "Sample 2"] and all(s["passed"] for s in out["samples"])
    # the answer has the samples' outputs but nothing of a hidden test
    assert "1000000" not in r.text and "3000000" not in r.text
    # MOCK:PASSN=3 -> 2 samples + 1 hidden pass: 25 %; the best stays 100
    r = (await client.post("/api/me/playground/check", json={**body, "source": "# MOCK:PASSN=3"})).json()
    assert r["score"] == 25 and r["passed"] == 1 and r["best"] == 100
    row = await db[PLAYGROUND_RESULTS].find_one({"_id": f"{await _uid(db)}:problem:sum-two"})
    assert row["best"] == 100 and row["last"] == 25 and row["tries"] == 2 and "source" not in row
    # JavaScript gets readLine() / prompt() like the browser engine
    sent = {}

    async def spy(self, source, language, cases, limits):
        sent.update(source=source, language=language, n=len(cases), network=limits.network)
        return [P.CaseResult("ran", c.expected) for c in cases]

    P.Mock.run, old = spy, P.Mock.run
    try:
        r = await client.post(
            "/api/me/playground/check", json={**body, "language": "javascript", "source": "console.log(1)"}
        )
    finally:
        P.Mock.run = old
    assert r.status_code == 200 and "readLine" in sent["source"] and sent["n"] == 6 and sent["network"] is False
    assert (await client.post("/api/me/playground/check", json={**body, "language": "cobol"})).status_code == 400
    assert (await client.post("/api/me/playground/check", json={**body, "problem": "nope"})).status_code == 404
    assert (
        await client.post("/api/me/playground/check", json={"language": "python", "source": "x"})
    ).status_code == 400


async def test_check_sandbox_down_rate_limit_and_no_third_party(client, outbox, db, monkeypatch):
    await signup(client, outbox)
    body = {"problem": "sum-two", "language": "python", "source": "# MOCK:DOWN"}
    r = await client.post("/api/me/playground/check", json=body)
    assert r.status_code == 503 and r.json()["error"]["code"] == "sandbox_down"
    # a hosted third-party API (RapidAPI) is never used for the playground
    monkeypatch.setattr(P.Mock, "_rapid", lambda self: True, raising=False)
    r = await client.post("/api/me/playground/check", json={**body, "source": "print(1)"})
    assert r.status_code == 503
    monkeypatch.undo()
    monkeypatch.setattr(K, "RULES", [(2, K.RULES[0][1])])
    ok = {**body, "source": "print(1)"}
    assert (await client.post("/api/me/playground/check", json=ok)).status_code == 200
    assert (await client.post("/api/me/playground/check", json=ok)).status_code == 200
    assert (await client.post("/api/me/playground/check", json=ok)).status_code == 429


# --- projects ---------------------------------------------------------------------------------------------------


async def test_project_tree_consent_and_limits(client, make_client, outbox, db, monkeypatch):
    assert (await client.get(BASE)).status_code == 401
    await signup(client, outbox)
    r = (await client.get(BASE)).json()
    assert r["items"] == [] and r["consent"]["keep"]["granted"] is False and r["consent"]["publish"]["granted"] is False
    assert (await _make(client, consent=False)).json()["error"]["code"] == "consent_needed"
    r = await _make(client)
    assert r.status_code == 200, r.text
    item = r.json()["item"]
    assert item["files"] == FILES and item["folders"] == ["data/raw", "lib"] and item["tests"][1]["hidden"] is True
    assert item["pub"] is None and item["kind"] == "project"
    # the same consent as saved snippets
    assert await C.has(db, await _uid(db), S.PURPOSE)
    for bad in (["../x.py"], ["/etc/passwd"], ["a/b/c/d/e/f.py"], ["lib/"], ["a b.py"]):
        r = await _make(client, files=[{"path": bad[0], "text": ""}])
        assert r.json()["error"]["code"] == "file_name", bad
    twice = [{"path": "a.py", "text": ""}, {"path": "A.py", "text": ""}]
    assert (await _make(client, files=twice)).json()["error"]["code"] == "file_name"
    assert (await _make(client, folders=["main.py"])).json()["error"]["code"] == "file_name"
    big = [{"path": "a.py", "text": "x" * 200_000}, {"path": "b.py", "text": "y" * 200_000}]
    assert (await _make(client, files=big)).status_code == 413
    assert (await _make(client, language="cobol")).json()["error"]["code"] == "language"
    assert (await _make(client, kind="spaceship")).json()["error"]["code"] == "kind"
    pid = item["id"]
    files2 = [{"path": "main.py", "text": "print(1)"}]
    r = await client.put(f"{BASE}/{pid}", json={"title": "Renamed", "files": files2, "folders": [], "tests": []})
    assert r.json()["item"]["title"] == "Renamed" and r.json()["item"]["files"] == files2
    other = make_client()
    await signup(other, outbox, email="ravi@example.com")
    assert (await other.get(f"{BASE}/{pid}")).status_code == 404
    assert (await other.put(f"{BASE}/{pid}", json={"files": files2})).status_code == 404
    assert (await other.post(f"{BASE}/{pid}/publish", json={"on": True, "consent": True})).status_code == 404
    await other.delete(f"{BASE}/{pid}")
    assert (await client.get(f"{BASE}/{pid}")).status_code == 200
    monkeypatch.setattr(PJ, "MAX", 1)
    assert (await _make(client)).json()["error"]["code"] == "too_many"
    assert (await client.delete(f"{BASE}/{pid}")).json() == {"deleted": True}


async def test_publish_profile_fork_and_hidden_tests(client, make_client, outbox, db):
    await signup(client, outbox)
    uid = await _uid(db)
    pid = (await _make(client)).json()["item"]["id"]
    r = await client.post(f"{BASE}/{pid}/publish", json={"on": True})
    assert r.json()["error"]["code"] == "consent_needed"  # its own consent
    pub = (await client.post(f"{BASE}/{pid}/publish", json={"on": True, "consent": True})).json()["item"]["pub"]
    assert pub and len(pub) >= 12
    anon = make_client()
    r = await anon.get(f"/api/public/playground/projects/{pub}")
    item = r.json()["item"]
    assert item["files"] == FILES and item["hiddenCount"] == 1 and [t["name"] for t in item["tests"]] == ["two"]
    assert "secret" not in r.text and '"10"' not in r.text and "user_id" not in r.text and "sai@" not in r.text
    # the profile lists it only while the resume link is on
    assert (await anon.get("/api/public/playground/profile/sai-varsha")).json()["items"] == []
    await db[SHARES].insert_one({"_id": uid, "on": True, "slug": "sai-varsha"})
    items = (await anon.get("/api/public/playground/profile/sai-varsha")).json()["items"]
    assert [x["pub"] for x in items] == [pub] and items[0]["title"] == "Doubler"
    # a visitor makes their own copy: the hidden test stays with the original
    await signup(anon, outbox, email="ravi@example.com")
    copy = (await anon.post(f"{BASE}/fork", json={"pub": pub, "consent": True})).json()["item"]
    assert copy["source"] == pub and [t["name"] for t in copy["tests"]] == ["two"] and copy["pub"] is None
    # ... and checks their code against it on the sandbox: only the number passed comes back
    r = (
        await anon.post("/api/me/playground/check", json={"project": pub, "language": "python", "source": "print(1)"})
    ).json()
    assert r["total"] == 1 and r["score"] == 100 and [s["name"] for s in r["samples"]] == ["two"]
    # unpublishing stops the address, the profile entry and the hidden check; publishing again is a new address
    await client.post(f"{BASE}/{pid}/publish", json={"on": False})
    assert (await anon.get(f"/api/public/playground/projects/{pub}")).status_code == 404
    assert (await anon.get("/api/public/playground/profile/sai-varsha")).json()["items"] == []
    body = {"project": pub, "language": "python", "source": "print(1)"}
    assert (await anon.post("/api/me/playground/check", json=body)).status_code == 404
    pub2 = (await client.post(f"{BASE}/{pid}/publish", json={"on": True})).json()["item"]["pub"]
    assert pub2 != pub
    # a disabled account's projects are not shown
    await db[USERS].update_one({"_id": uid}, {"$set": {"disabled_at": now()}})
    assert (await anon.get(f"/api/public/playground/projects/{pub2}")).status_code == 404
    assert (await anon.get("/api/public/playground/profile/sai-varsha")).json()["items"] == []


async def test_withdraw_retention_and_erase(client, outbox, db):
    await signup(client, outbox)
    uid = await _uid(db)
    pid = (await _make(client)).json()["item"]["id"]
    await client.post(f"{BASE}/{pid}/publish", json={"on": True, "consent": True})
    # taking back "publish" unpublishes, the project stays
    await C.withdraw(db, uid, PJ.PUBLISH)
    p = await db[PLAYGROUND_PROJECTS].find_one({"_id": pid})
    assert p and p["pub"] is None
    dt = R.TYPES["playground_projects"]
    assert dt.purpose == S.PURPOSE and dt.days == 365 and dt.field == "updated_at"
    assert R.TYPES["playground_results"].days == 365
    # taking back keeping the code deletes the projects
    await C.withdraw(db, uid, S.PURPOSE)
    assert await db[PLAYGROUND_PROJECTS].count_documents({"user_id": uid}) == 0
    await _make(client)
    await client.post("/api/me/playground/check", json={"problem": "sum-two", "language": "python", "source": "x"})
    await erase_user_data(db, uid)
    assert await db[PLAYGROUND_PROJECTS].count_documents({"user_id": uid}) == 0
    assert await db[PLAYGROUND_RESULTS].count_documents({"user_id": uid}) == 0


async def test_notebook_is_a_project_kind(client, outbox, db):
    await signup(client, outbox)
    nb = [{"path": "notebook.json", "text": '{"v": 1, "cells": [{"type": "code", "src": "1 + 1"}]}'}]
    r = await _make(client, kind="notebook", files=nb, folders=[], tests=[])
    assert r.status_code == 200 and r.json()["item"]["kind"] == "notebook"
    assert [p["kind"] for p in (await client.get(BASE)).json()["items"]] == ["notebook"]


# --- daily challenges -------------------------------------------------------------------------------------------


async def test_daily_challenge_by_role_and_streak(client, outbox, db, monkeypatch):
    from datetime import date, timedelta

    from app.playground import daily_challenges as CH

    r = (await client.get("/api/public/playground/challenges/today?role=devops-aws&lang=hi")).json()
    assert r["role"] == "devops-aws" and "hidden" not in r["problem"] and r["problem"]["hiddenCount"] >= 3
    assert {x["slug"] for x in r["roles"]} == {x["slug"] for x in CH.TECH} and "python" in {
        x["slug"] for x in r["roles"]
    }
    assert r["problem"]["id"] in {p["id"] for p in PB.for_role("devops-aws")}
    # an unknown role gets the default; the same day and role always give the same problem; days differ
    assert (await client.get("/api/public/playground/challenges/today?role=nope")).json()["role"] == CH.DEFAULT
    d = date(2026, 11, 29)
    assert CH.pick(d, "sql") is CH.pick(d, "sql")
    assert len({CH.pick(d + timedelta(days=i), "sql")["id"] for i in range(20)}) > 1
    await signup(client, outbox)
    uid = await _uid(db)
    assert (await client.get("/api/me/playground/challenges")).json()["streak"] == 0
    # solved the day before yesterday and yesterday: a streak of 2 that still stands today
    t = CH.today()
    for i in (1, 2):
        k = CH.key_of(t - timedelta(days=i))
        await db[PLAYGROUND_RESULTS].insert_one(
            {"_id": f"{uid}:{k}", "user_id": uid, "key": k, "best": 100, "at": now()}
        )
    s = (await client.get("/api/me/playground/challenges")).json()
    assert (
        s["streak"] == 2 and s["solvedToday"] is False and [x["solved"] for x in s["days"][:3]] == [False, True, True]
    )
    body = {"role": "python", "language": "python", "source": "# MOCK:PASSN=2"}  # samples only: not solved
    r = (await client.post("/api/me/playground/challenges/check", json=body)).json()
    # not solved; the score can be above 0 when a hidden test expects empty output (the mock prints nothing for it)
    assert r["score"] < 100 and r["streak"] == 2 and r["solvedToday"] is False
    r = (await client.post("/api/me/playground/challenges/check", json={**body, "source": "print(1)"})).json()
    assert r["score"] == 100 and r["streak"] == 3 and r["solvedToday"] is True
    assert (await client.post("/api/me/playground/challenges/check", json={**body, "role": "nurse"})).status_code == 400


# --- the AI tutor -----------------------------------------------------------------------------------------------


async def test_tutor_checks_answers_and_stays_in_the_limits(client, outbox, db, monkeypatch):
    from app.core import ai_quota, claude
    from app.core.config import get_settings
    from app.playground import tutor as T

    body = {"mode": "hint", "language": "python", "code": "print(input())", "problem": "sum-two", "lang": "te"}
    assert (await client.post("/api/me/playground/tutor", json=body)).status_code == 401
    await signup(client, outbox)
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "")
    r = await client.post("/api/me/playground/tutor", json=body)
    assert r.status_code == 503 and r.json()["error"]["code"] == "no_ai"
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "test-key")
    seen = {}
    answers = iter([{"lines": ["Split the line into two parts first."]}])

    async def fake(feature, content, schema, check, **kw):
        seen["text"] = content[0]["text"]
        return check(next(answers))

    monkeypatch.setattr(claude, "ask_models", fake)
    r = (await client.post("/api/me/playground/tutor", json=body)).json()
    assert r == {"lines": ["Split the line into two parts first."], "ai": True}
    # the statement and samples go to the AI, the hidden tests never; the answer language is asked for
    assert "two whole numbers" in seen["text"] and "Telugu" in seen["text"]
    assert not any(h["stdin"] in seen["text"] for h in PB.BY_ID["sum-two"]["hidden"] if len(h["stdin"]) > 4)
    # a hint that hands over code, a code block, or too many lines is not sent
    for bad in (
        {"lines": ["a, b = map(int, input().split())"]},
        {"lines": ["```print(1)```"]},
        {"lines": ["x"] * 7},
        {"lines": []},
    ):
        with pytest.raises(claude.Unusable):
            T.check("hint")(bad)
    assert T.check("review")({"lines": ["Good names.", "for loops are fine here;"]})

    # the AI failing: 503, counted as failed
    async def down(*a, **k):
        raise claude.Unusable("unsafe")

    monkeypatch.setattr(claude, "ask_models", down)
    assert (await client.post("/api/me/playground/tutor", json=body)).status_code == 503
    # explain needs an error; unknown modes are refused
    assert (await client.post("/api/me/playground/tutor", json={**body, "mode": "explain"})).json()["error"][
        "code"
    ] == "error"
    assert (await client.post("/api/me/playground/tutor", json={**body, "mode": "solve"})).status_code == 400
    # the person's daily limit
    monkeypatch.setitem(ai_quota.PER_PERSON, "tutor", 2)
    monkeypatch.setattr(claude, "ask_models", lambda *a, **k: fake_ok())

    async def fake_ok():
        return ["ok"]

    assert (await client.post("/api/me/playground/tutor", json=body)).status_code == 429
