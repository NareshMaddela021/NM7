# ruff: noqa: E501
"""p3a "Verified first" in Hire now: shared, live skill badges plus a complete profile rank first on the same match
(a tie-break, never a filter), with a "Verified" label and "Ready to join in N days" (omitted when unknown); an
optional "Verified only" filter; held badges stop counting but nobody is removed; only skill evidence is used."""

from datetime import timedelta

import pytest

from app.core.db import HIRE_PROFILES, SKILL_ATTEMPTS, USERS, VETTING_VERIFIED
from app.core.time import now
from app.hire import shortlist as sl
from app.hire import verified_first as VF
from tests.test_companies_apply import student
from tests.test_companies_posting import no_ai, verified  # noqa: F401
from tests.test_companies_signup import H, no_network  # noqa: F401
from tests.test_hire_shortlist import READY, post_job


@pytest.fixture(autouse=True)
def vetting_public(monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)


def test_ready_in_days_never_guesses():
    t = now()
    today = t.astimezone(sl.IST).date()
    assert VF.ready_in_days({"join_date": (today + timedelta(days=12)).isoformat(), "notice_days": 30}, t) == 12
    assert VF.ready_in_days({"join_date": (today - timedelta(days=3)).isoformat()}, t) == 0
    assert VF.ready_in_days({"notice_days": 15}, t) == 15 and VF.ready_in_days({"notice_days": 0}, t) == 0
    assert VF.ready_in_days({}, t) is None and VF.ready_in_days({"notice_days": None}, t) is None  # unknown: nothing
    assert VF.ready_in_days({"join_date": "soon"}, t) is None and VF.ready_in_days(None, t) is None


def test_label_needs_shared_badge_and_full_profile():
    assert VF.label(["SQL"], 2) == {"skills": ["SQL"]} and VF.label(["SQL"], 1)
    assert VF.label(["SQL"], 0) is None  # profile not complete
    assert VF.label([], 2) is None and VF.label(None, 4) is None  # nothing shared


def test_verified_is_a_tie_break_not_a_filter():
    def row(key, score, vf, lvl=1):
        return {"key": key, "level": {"level": lvl}, "match": {"score": score}, "reliability": {"score": None},
                "salary": {"fit": "within"}, "availability": {"joinDate": ""}, "where": "Hyderabad",
                "verifiedLabel": {"skills": ["SQL"]} if vf else None}  # fmt: skip

    rows = [row("a", 80, False), row("b", 80, True), row("c", 90, False), row("d", 70, True)]
    assert [r["key"] for r in sorted(rows, key=sl.rank_key)] == ["c", "b", "a", "d"]  # a higher match still wins
    assert [r["key"] for r in sorted(rows, key=sl.rank_key_classic)] == ["c", "b", "a", "d"]


def test_only_skill_evidence():
    """T12: the label reads badges and the profile level; no protected attribute is an input, and the new filter
    is not a proxy filter."""
    import inspect

    from app.trust.fairness import filters as F

    src = inspect.getsource(VF)
    code = src.split('"""', 2)[2]  # the code, not the docstring that names what is never used
    for word in ("gender", "age", "religion", "caste", "college", "language", "name", "photo"):
        assert f'"{word}' not in code
    assert F.hire_filters({"verifiedOnly": True}, {"title": "Data analyst", "locations": ["Hyderabad"]}) == []


async def badge(db, uid, test="SQL", share=True, **over):
    t = now()
    await db[VETTING_VERIFIED].insert_one({"user_id": uid, "test": test, "band": "1-3", "score": 80, "task_score": 80,
                                           "at": t, "expires_at": t + timedelta(days=90), **over})  # fmt: skip
    await db[SKILL_ATTEMPTS].insert_one({"user_id": uid, "skill": test, "share": share, "submitted_at": t, "score": 80})


async def test_hire_now_verified_first_label_and_filter(client, outbox, db, make_client):
    session, cid = await verified(client, outbox, db)
    job = await post_job(client, session, cid)
    for email, name in (("asha@example.com", "Asha Rao"), ("bala@example.com", "Bala Rao")):
        c = await student(make_client, outbox, email, name)
        assert (await c.put("/api/me/hire", json={**READY, "joinDate": "", "noticeDays": 20})).status_code == 200
    a, b = sorted(
        [await db[USERS].find_one({"email": e}) for e in ("asha@example.com", "bala@example.com")],
        key=lambda u: u["_id"],
    )
    # both have a live badge (same level, same match); only the later one by id shares it, so the key can't explain it
    await badge(db, a["_id"], share=False)
    await badge(db, b["_id"])
    # both "Skill verified" with a complete profile (the ladder's level, as test_vetting_levels sets it)
    await db[USERS].update_many({"_id": {"$in": [a["_id"], b["_id"]]}}, {"$set": {"vetting.level": 2}})
    url = f"/api/company/{cid}/hire/shortlist"
    out = (await client.get(url, params={"job": job}, headers=H(session))).json()
    rows = out["items"]
    assert [r["key"] for r in rows] == [b["_id"], a["_id"]]  # Verified first; the other is still shown
    assert rows[0]["match"]["score"] == rows[1]["match"]["score"]
    # #310: a badge that isn't shared is hidden from companies, so it doesn't lift the level shown either
    assert rows[1]["level"]["level"] < rows[0]["level"]["level"]
    assert rows[0]["verifiedLabel"] == {"skills": ["SQL"]} and rows[1]["verifiedLabel"] is None  # no consent: no label
    assert rows[0]["readyInDays"] == 20  # from the notice period
    only = (await client.get(url, params={"job": job, "verifiedOnly": True}, headers=H(session))).json()["items"]
    assert [r["key"] for r in only] == [b["_id"]]
    # no notice period and no join date saved: "Ready to join in N days" is left out, never guessed
    await db[HIRE_PROFILES].update_one({"_id": b["_id"]}, {"$unset": {"notice_days": ""}})
    rows = (await client.get(url, params={"job": job}, headers=H(session))).json()["items"]
    assert next(r for r in rows if r["key"] == b["_id"])["readyInDays"] is None
    # an integrity hold: the badge stops counting, but nobody is removed from Hire now
    await db[VETTING_VERIFIED].update_many({"user_id": b["_id"]}, {"$set": {"held": True}})
    rows = (await client.get(url, params={"job": job}, headers=H(session))).json()["items"]
    assert {r["key"] for r in rows} == {a["_id"], b["_id"]} and not any(r["verifiedLabel"] for r in rows)
