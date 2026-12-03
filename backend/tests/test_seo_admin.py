"""Admin → SEO: the AI visibility log (hand-written; owner only; every change audit-logged) and the AI referral
counters (referrer host only, aggregated per day, off by default, deleted after 13 months)."""

from datetime import timedelta

import pytest

from app.core.db import AI_REFERRALS, AI_VISIBILITY, AUDIT_LOG, SETTINGS
from app.core.time import ist_day, now
from app.seo import referrals as R
from app.seo import visibility as V
from tests.conftest import signup

# ---------- access ----------


async def test_only_admins_with_the_seo_permission_get_in(client, make_client, admin_client, outbox):
    paths = ["/api/admin/seo/questions", "/api/admin/seo/ai-log", "/api/admin/seo/referrals"]
    for p in paths:
        assert (await client.get(p)).status_code in (401, 403), p  # signed out
    person = make_client()
    await signup(person, outbox, "seeker@example.com")
    for p in paths:
        assert (await person.get(p)).status_code == 403, p  # a job seeker
    ops = await admin_client("ops")
    for p in paths:
        r = await ops.get(p)
        assert r.status_code == 403 and r.json()["error"]["code"] == "no_permission", p  # an admin without "seo"
    assert (await ops.put("/api/admin/seo/referrals", json={"on": True})).status_code == 403
    owner = await admin_client("owner")
    for p in paths:
        assert (await owner.get(p)).status_code == 200, p


# ---------- questions ----------


async def test_question_list_starts_with_20_and_edits_are_audited(admin_client, db):
    owner = await admin_client("owner")
    qs = (await owner.get("/api/admin/seo/questions")).json()["questions"]
    assert len(qs) == 20 and qs[0]["text"] == "best AI auto apply job tool in India for freshers"
    assert any(q["text"] == "what is nm7.si" for q in qs)
    edited = [{"id": qs[0]["id"], "text": "best AI auto apply tool in India for freshers"}] + qs[2:]
    edited.append({"text": "  nm7   reviews  "})
    edited.append({"text": "NM7 REVIEWS"})  # a duplicate: kept once
    edited.append({"text": "   "})  # blank: dropped
    out = (await owner.put("/api/admin/seo/questions", json={"questions": edited})).json()["questions"]
    assert len(out) == 20
    assert out[0] == {"id": qs[0]["id"], "text": "best AI auto apply tool in India for freshers"}  # same id kept
    assert out[-1]["text"] == "nm7 reviews" and out[-1]["id"] not in {q["id"] for q in qs}
    entry = await db[AUDIT_LOG].find_one({"action": "seo.questions"})
    assert entry["data"]["added"] == ["nm7 reviews"]
    assert entry["data"]["removed"] == [qs[1]["text"]]
    assert entry["data"]["changed"] == [{"from": qs[0]["text"], "to": out[0]["text"]}]
    # saving the same list again changes nothing and writes no second entry
    await owner.put("/api/admin/seo/questions", json={"questions": out})
    assert await db[AUDIT_LOG].count_documents({"action": "seo.questions"}) == 1
    # an empty list, or more than the limit, is refused
    assert (await owner.put("/api/admin/seo/questions", json={"questions": [{"text": " "}]})).status_code == 400
    many = [{"text": f"q {i}"} for i in range(V.MAX_QUESTIONS + 1)]
    assert (await owner.put("/api/admin/seo/questions", json={"questions": many})).status_code == 422
    assert (await db[SETTINGS].find_one({"_id": "seo"}))["questions"] == out


# ---------- the monthly log ----------


async def test_log_cells_save_clear_and_audit_with_shares_and_trend(admin_client, db):
    owner = await admin_client("owner")
    month = V.this_month()
    prev = V.prev_months(month, 2)[0]
    q1, q2 = "q01", "q03"
    cells = [
        {"q": q1, "engine": "perplexity", "try": 1, "cited": False, "who": "Naukri, Internshala", "note": "old post"},
        {"q": q1, "engine": "perplexity", "try": 2, "cited": True, "who": "Nm7", "note": ""},
        {"q": q2, "engine": "perplexity", "try": 1, "cited": True, "who": "", "note": ""},
        {"q": q2, "engine": "perplexity", "try": 2, "cited": True, "who": "", "note": ""},
        {"q": q1, "engine": "chatgpt", "try": 1, "cited": False, "who": "", "note": ""},
        {"q": q1, "engine": "google_aio", "try": 3, "cited": None, "who": "", "note": "no AI Overview shown"},
    ]
    out = (await owner.put(f"/api/admin/seo/ai-log/{month}", json={"cells": cells})).json()
    assert len(out["cells"]) == 6
    assert out["summary"]["perplexity"] == {"logged": 4, "cited": 3, "share": 75}
    assert out["summary"]["chatgpt"] == {"logged": 1, "cited": 0, "share": 0}
    assert out["summary"]["google_aio"] == {"logged": 0, "cited": 0, "share": None}  # a note alone isn't a try
    entry = await db[AUDIT_LOG].find_one({"action": "seo.ai_log"})
    assert entry["target"] == month and len(entry["data"]["saved"]) == 6
    row = await db[AI_VISIBILITY].find_one({"_id": f"{month}|{q1}|perplexity|1"})
    assert row["who"] == "Naukri, Internshala" and row["by"] and row["note"] == "old post"

    # last month: perplexity 1 of 4 -> the trend shows +50 points
    old = [{"q": q1, "engine": "perplexity", "try": t, "cited": t == 1} for t in (1, 2, 3)]
    old.append({"q": q2, "engine": "perplexity", "try": 1, "cited": False})
    await owner.put(f"/api/admin/seo/ai-log/{prev}", json={"cells": old})
    view = (await owner.get(f"/api/admin/seo/ai-log?month={month}")).json()
    assert [t["month"] for t in view["trend"]][-2:] == [prev, month]
    assert view["trend"][-2]["engines"]["perplexity"]["share"] == 25
    assert view["trend"][-1]["engines"]["perplexity"]["change"] == 50
    assert view["trend"][-1]["engines"]["chatgpt"]["change"] is None  # nothing logged last month

    # update a cell, clear a cell by blanking it, delete another one
    edit = [
        {"q": q1, "engine": "chatgpt", "try": 1, "cited": True, "who": "Nm7", "note": ""},
        {"q": q1, "engine": "google_aio", "try": 3, "cited": None, "who": "", "note": ""},
    ]
    out = (await owner.put(f"/api/admin/seo/ai-log/{month}", json={"cells": edit})).json()
    assert out["summary"]["chatgpt"]["share"] == 100 and len(out["cells"]) == 5
    out = (await owner.delete(f"/api/admin/seo/ai-log/{month}/{q2}/perplexity/2")).json()
    assert len(out["cells"]) == 4
    assert await db[AUDIT_LOG].count_documents({"action": "seo.ai_log.clear"}) == 1
    last = await db[AUDIT_LOG].find({"action": "seo.ai_log"}).sort("at", -1).to_list(1)
    assert last[0]["data"]["cleared"] == [f"{month}|{q1}|google_aio|3"]


async def test_log_refuses_bad_input(admin_client):
    owner = await admin_client("owner")
    month = V.this_month()
    bad = [
        ("2026-13", [{"q": "q01", "engine": "chatgpt", "try": 1, "cited": True}], 400),
        ("2999-01", [{"q": "q01", "engine": "chatgpt", "try": 1, "cited": True}], 400),  # the future
        (month, [{"q": "q01", "engine": "bing", "try": 1, "cited": True}], 400),
        (month, [{"q": "nope", "engine": "chatgpt", "try": 1, "cited": True}], 400),
        (month, [{"q": "q01", "engine": "chatgpt", "try": 4, "cited": True}], 422),
        (month, [{"q": "q01", "engine": "chatgpt", "try": 1, "cited": True, "note": "x" * 501}], 422),
    ]
    for m, cells, code in bad:
        assert (await owner.put(f"/api/admin/seo/ai-log/{m}", json={"cells": cells})).status_code == code, (m, cells)
    assert (await owner.get("/api/admin/seo/ai-log?month=26-01")).status_code in (400, 422)


# ---------- referral host classification (no database) ----------


@pytest.mark.parametrize(
    ("ref", "want"),
    [
        ("chatgpt.com", "chatgpt"),
        ("https://chatgpt.com/c/abc?x=1", "chatgpt"),
        ("chat.openai.com", "chatgpt"),
        ("www.perplexity.ai", "perplexity"),
        ("perplexity.ai", "perplexity"),
        ("claude.ai", "claude"),
        ("gemini.google.com", "gemini"),
        ("copilot.microsoft.com", "copilot"),
        ("CHAT.DEEPSEEK.COM.", "deepseek"),
        ("www.google.com", None),  # plain search is not an AI assistant
        ("google.com", None),
        ("bing.com", None),
        ("chatgpt.com.evil.example", None),  # look-alikes
        ("notchatgpt.com", None),
        ("perplexity.ai.example.net", None),
        ("", None),
        (None, None),
        ("user@chatgpt.com:443", "chatgpt"),
        ("<script>", None),
    ],
)
def test_classify_host(ref, want):
    assert R.classify_host(ref) == want


def test_utm_and_source_of():
    assert R.classify_utm("chatgpt.com") == "chatgpt"
    assert R.classify_utm("ChatGPT") == "chatgpt"
    assert R.classify_utm("perplexity") == "perplexity"
    assert R.classify_utm("newsletter") is None
    assert R.source_of("perplexity.ai", "chatgpt.com") == ("perplexity", "referrer")  # the referrer wins
    assert R.source_of("www.google.com", "chatgpt.com") == ("chatgpt", "utm")
    assert R.source_of("www.google.com", "") is None


def test_clean_path_keeps_public_pages_only():
    assert R.clean_path("/") == "/"
    assert R.clean_path("/jobs/python-developer-zensar-rpg-38deed?utm_source=chatgpt.com#top") == (
        "/jobs/python-developer-zensar-rpg-38deed"
    )
    assert R.clean_path("/Blog/nsr-registration/") == "/blog/nsr-registration"
    assert R.clean_path("/pricing") == "/pricing"
    for private in ("/r/sai-varsha", "/me/settings", "/recruiter/tok123", "/org/invite/abc", "/join/CODE1",
                    "/verify/token", "/jobs/../me", "/kiosk/x", "relative", "/a" * 100):  # fmt: skip
        assert R.clean_path(private) == R.OTHER, private


def test_weekly_groups_days_into_monday_weeks():
    rows = [
        {"day": "2026-11-30", "source": "chatgpt", "via": "referrer", "path": "/", "n": 3},  # a Monday
        {"day": "2026-12-06", "source": "perplexity", "via": "referrer", "path": "/jobs", "n": 2},  # its Sunday
        {"day": "2026-12-06", "source": "chatgpt", "via": "utm", "path": "/", "n": 1},
        {"day": "2026-11-29", "source": "claude", "via": "referrer", "path": "/blog/x", "n": 5},  # the week before
    ]
    out = R.weekly(rows)
    assert [w["week"] for w in out] == ["2026-11-30", "2026-11-23"]
    assert out[0]["total"] == 6 and out[0]["bySource"] == {"chatgpt": 4, "perplexity": 2}
    assert out[0]["byVia"] == {"referrer": 5, "utm": 1}
    assert out[0]["pages"] == [{"path": "/", "n": 4}, {"path": "/jobs", "n": 2}]
    assert out[1]["bySource"] == {"claude": 5}


# ---------- referral capture, aggregation and retention ----------


async def test_visits_count_only_when_on_and_keep_nothing_personal(client, admin_client, db):
    visit = {"ref": "chatgpt.com", "utm": "", "path": "/jobs/python-developer-zensar-rpg-38deed"}
    r = await client.post("/api/public/ai-visit", json=visit)
    assert r.status_code == 204
    assert await db[AI_REFERRALS].count_documents({}) == 0  # off by default: nothing stored

    owner = await admin_client("owner")
    out = (await owner.put("/api/admin/seo/referrals", json={"on": True})).json()
    assert out["on"] is True and out["retentionDays"] == R.RETENTION_DAYS
    entry = await db[AUDIT_LOG].find_one({"action": "seo.referrals"})
    assert entry["data"] == {"from": False, "to": True}

    await client.post("/api/public/ai-visit", json=visit)
    await client.post("/api/public/ai-visit", json=visit)
    await client.post("/api/public/ai-visit", json={"ref": "www.perplexity.ai", "path": "/r/sai-varsha"})
    await client.post("/api/public/ai-visit", json={"ref": "www.google.com", "utm": "chatgpt.com", "path": "/"})
    await client.post("/api/public/ai-visit", json={"ref": "www.google.com", "path": "/"})  # not AI: ignored
    await client.post("/api/public/ai-visit", json={"ref": "evil.example", "utm": "spam", "path": "/"})
    r = await client.post("/api/public/ai-visit", json={"ref": "x" * 300, "path": "/"})
    assert r.status_code == 422  # oversized: refused

    rows = {r["_id"]: r for r in await db[AI_REFERRALS].find().to_list(None)}
    day = ist_day()
    assert rows[f"{day}|chatgpt|referrer|/jobs/python-developer-zensar-rpg-38deed"]["n"] == 2
    assert rows[f"{day}|perplexity|referrer|(other)"]["n"] == 1  # a private link is never stored
    assert rows[f"{day}|chatgpt|utm|/"]["n"] == 1
    assert len(rows) == 3
    assert all(set(r) == {"_id", "day", "source", "via", "path", "n"} for r in rows.values())  # no ip, user, url
    assert "set-cookie" not in r.headers

    rep = (await owner.get("/api/admin/seo/referrals?weeks=4")).json()
    wk = rep["weeks"][0]
    assert wk["total"] == 4 and wk["bySource"] == {"chatgpt": 3, "perplexity": 1}
    assert wk["pages"][0] == {"path": "/jobs/python-developer-zensar-rpg-38deed", "n": 2}

    await owner.put("/api/admin/seo/referrals", json={"on": False})
    await client.post("/api/public/ai-visit", json=visit)
    assert sum(r["n"] for r in await db[AI_REFERRALS].find().to_list(None)) == 4  # off again: not counted


async def test_visits_are_rate_limited_per_address(client, admin_client, db, monkeypatch):
    owner = await admin_client("owner")
    await owner.put("/api/admin/seo/referrals", json={"on": True})
    monkeypatch.setattr("app.seo.router.VISIT_RULES", [(3, timedelta(hours=1))])
    for _ in range(6):
        assert (await client.post("/api/public/ai-visit", json={"ref": "claude.ai", "path": "/"})).status_code == 204
    assert sum(r["n"] for r in await db[AI_REFERRALS].find().to_list(None)) == 3


async def test_too_many_distinct_pages_in_a_day_fold_into_other(db, monkeypatch):
    monkeypatch.setattr(R, "MAX_ROWS_PER_DAY", 2)
    for p in ("/jobs/a", "/jobs/b", "/jobs/c", "/jobs/d"):
        await R.count(db, "chatgpt", "referrer", p)
    paths = sorted(r["path"] for r in await db[AI_REFERRALS].find().to_list(None))
    assert paths == ["(other)", "/jobs/a", "/jobs/b"]
    assert (await db[AI_REFERRALS].find_one({"path": "(other)"}))["n"] == 2


async def test_counters_older_than_13_months_are_deleted(db):
    old = ist_day(now() - timedelta(days=R.RETENTION_DAYS + 1))
    edge = ist_day(now() - timedelta(days=R.RETENTION_DAYS - 1))
    for d in (old, edge, ist_day()):
        await db[AI_REFERRALS].insert_one({"_id": f"{d}|chatgpt|referrer|/", "day": d, "source": "chatgpt",
                                           "via": "referrer", "path": "/", "n": 1})  # fmt: skip
    assert await R.purge_old(db) == 1
    assert sorted(r["day"] for r in await db[AI_REFERRALS].find().to_list(None)) == sorted([edge, ist_day()])


async def test_the_automation_pass_runs_the_purge(db):
    from app import automation

    d = ist_day(now() - timedelta(days=R.RETENTION_DAYS + 30))
    await db[AI_REFERRALS].insert_one({"_id": "x", "day": d, "source": "chatgpt", "via": "utm", "path": "/", "n": 1})
    done = await automation.run_rules(db)
    assert done["ai_referrals_purged"] == 1
