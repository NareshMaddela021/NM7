"""nm7 Practice, Prompt challenges with no database (runs with `pytest --noconftest`): the server scores like the
browser (the shared cases in frontend/src/lib/promptChallenges/parity.json and every challenge's reference prompt),
keys.json matches the role files, +10 points once at the first 90 (inside the ledger, counted for the streak and the
grid), the best attempt is kept, a token count sent too low is raised, the leaderboard order (best score, then fewest
tokens) and its privacy states, and the DPDP lines. The ledger runs on the in-memory stand-in (tests/points_fakedb.py).
Fake people only."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.core.db import COLLECTIONS, POINTS_DAYS, POINTS_LEDGER, PROMPT_CHALLENGES
from app.core.errors import ApiError
from app.prompt_challenges import match as X
from app.prompt_challenges import router as PC
from app.seek import points_rules as P
from app.social import leaderboards as LB
from app.social.ranking import Entry
from app.trust import retention as R
from tests.points_fakedb import FakeDB

UID = "u-fake-prompt"
ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content" / "promptChallenges"
PARITY = json.loads(
    (ROOT / "frontend" / "src" / "lib" / "promptChallenges" / "parity.json").read_text(encoding="utf-8")
)


def role_files() -> list[dict]:
    roles = json.loads((CONTENT / "roles.json").read_text(encoding="utf-8"))["roles"]
    return [
        json.loads((CONTENT / f"{r['id']}.json").read_text(encoding="utf-8")) for r in roles if r["status"] == "live"
    ]


def challenges() -> list[dict]:
    return [c for f in role_files() for c in f["challenges"]]


# ---------- the score is the browser's score ----------


def test_the_shared_cases_match_the_browser():
    for word, want in PARITY["stems"]:
        assert X.stem(word) == want, word
    for c in PARITY["phrases"]:
        assert X.has_phrase(X.words(c["prompt"]), c["phrase"]) is c["ok"], c
    for c in PARITY["scores"]:
        assert X.token_points(c["tokens"], c["ref"], c["met"]) == c["points"], c


def test_all_15_roles_are_live_with_exactly_750_challenges():
    roles = json.loads((CONTENT / "roles.json").read_text(encoding="utf-8"))["roles"]
    assert len(roles) == 15 and all(r["status"] == "live" for r in roles)
    files = role_files()
    assert len(files) == 15 and len(challenges()) == 750
    for f in files:
        levels = [c["level"] for c in f["challenges"]]
        assert [levels.count("easy"), levels.count("medium"), levels.count("hard")] == [20, 20, 10], f["role"]


def test_every_reference_prompt_scores_90_or_more_on_the_server():
    cs = challenges()
    assert len(cs) == 50 * len(role_files()) >= 750  # all 15 roles live from P8 on
    for c in cs:
        s = X.score(c, c["reference"], c["refTokens"])
        assert s["score"] >= X.PASS, (c["id"], s)
        # the server's lower bound never goes above the real count, so an honest count is never raised
        assert X.min_tokens(c["reference"]) <= c["refTokens"], c["id"]


def test_keys_json_matches_the_role_files():
    want = {}
    for f in role_files():
        for c in f["challenges"]:
            must = [{"id": m["id"], "concepts": m["concepts"]} for m in c["mustHaves"]]
            want[c["id"]] = {"role": f["role"], "level": c["level"], "refTokens": c["refTokens"], "mustHaves": must}
    assert PC.keys() == want, "run: cd frontend && node scripts/prompt-challenges.mjs"


def test_checklist_is_robust_to_case_order_punctuation_and_synonyms():
    c = PC.challenge("ai-e01")
    ref = next(x for x in challenges() if x["id"] == "ai-e01")["reference"]
    base = X.score(c, ref, c["refTokens"])
    assert base["score"] == 100
    shuffled = ("ONE LINE reply, format: label | reason (10 words max). Labels: other, account, technical, billing. "
                "Please categorise the support e-mail.")  # fmt: skip
    assert len(X.score(c, shuffled, c["refTokens"])["met"]) == 5
    assert X.score(c, "Help me please.", 3)["score"] == 0


# ---------- saving checks and the points ----------


def body(prompt: str, tokens: int) -> PC.CheckIn:
    return PC.CheckIn(prompt=prompt, tokens=tokens)


async def test_points_once_at_the_first_90():
    db = FakeDB()
    c = next(x for x in challenges() if x["id"] == "da-e01")
    low = await PC.save_check(db, UID, "da-e01", body("Suggest a chart.", 4))
    assert low["score"] < 90 and low["points"] == 0 and not low["first90"]
    assert not db[POINTS_LEDGER].docs
    r1 = await PC.save_check(db, UID, "da-e01", body(c["reference"], c["refTokens"]))
    assert r1["score"] == 100 and r1["first90"] and r1["points"] == P.PROMPT == 10 and r1["reached90"]
    r2 = await PC.save_check(db, UID, "da-e01", body(c["reference"] + " Thanks.", c["refTokens"] + 2))
    assert r2["score"] >= 90 and not r2["first90"] and r2["points"] == 0 and r2["reached90"]
    rows = list(db[POINTS_LEDGER].docs.values())
    assert len(rows) == 1 and rows[0]["source"] == "prompt" and rows[0]["item"] == "da-e01" and rows[0]["points"] == 10
    day = next(iter(db[POINTS_DAYS].docs.values()))
    assert day["points"] == 10 and day["count"] == 1 and day["n"]["prompt"] == 1  # an activity for the streak and grid
    doc = db[PROMPT_CHALLENGES].docs[f"{UID}:da-e01"]
    assert doc["tries"] == 3 and doc["best_score"] == 100 and doc["prompt"] == c["reference"]


async def test_the_best_attempt_is_kept():
    db = FakeDB()
    c = next(x for x in challenges() if x["id"] == "ai-e01")
    await PC.save_check(db, UID, "ai-e01", body(c["reference"], c["refTokens"] + 20))
    first = db[PROMPT_CHALLENGES].docs[f"{UID}:ai-e01"]
    assert first["best_score"] < 100
    await PC.save_check(db, UID, "ai-e01", body("Classify it.", 3))  # worse: not kept
    assert db[PROMPT_CHALLENGES].docs[f"{UID}:ai-e01"]["prompt"] == c["reference"]
    r = await PC.save_check(db, UID, "ai-e01", body(c["reference"], c["refTokens"]))  # same text, fewer tokens: kept
    doc = db[PROMPT_CHALLENGES].docs[f"{UID}:ai-e01"]
    assert r["best"] == 100 and doc["best_score"] == 100 and doc["best_tokens"] == c["refTokens"]
    assert set(doc) <= {"_id", "user_id", "challenge", "role", "created_at", "updated_at", "tries", "best_score",
                        "best_tokens", "prompt", "best_at", "reached90_at"}  # fmt: skip


async def test_a_token_count_sent_too_low_is_raised():
    db = FakeDB()
    c = next(x for x in challenges() if x["id"] == "ai-h01")
    r = await PC.save_check(db, UID, "ai-h01", body(c["reference"], 1))
    assert r["tokens"] == X.min_tokens(c["reference"]) > 1


async def test_unknown_challenge_and_long_prompt_are_refused():
    with pytest.raises(ApiError) as e:
        await PC.save_check(FakeDB(), UID, "zz-e99", body("hi", 1))
    assert e.value.status == 404
    with pytest.raises(ValueError):
        PC.CheckIn(prompt="x" * (PC.MAX_PROMPT + 1), tokens=1)


# ---------- the leaderboard ----------


def entry(uid: str, name: str) -> Entry:
    return Entry(uid=uid, name=name, college="Fake College", branch="CSE", year=2027)


def test_leaderboard_order_best_score_then_fewest_tokens():
    t = datetime(2026, 12, 1, tzinfo=UTC)
    es = [entry(u, n) for u, n in (("a", "Asha"), ("b", "Bala"), ("c", "Chitra"), ("d", "Dev"), ("e", "Esha"))]
    res = {
        "a": {"best_score": 95, "best_tokens": 40, "best_at": t},
        "b": {"best_score": 100, "best_tokens": 50, "best_at": t},
        "c": {"best_score": 95, "best_tokens": 30, "best_at": t + timedelta(hours=1)},
        "d": {"best_score": 95, "best_tokens": 30, "best_at": t},
    }
    out = PC.rank_rows(es, res, "a")
    assert [(r["name"], r["rank"]) for r in out["rows"]] == [("Bala", 1), ("Dev", 2), ("Chitra", 2), ("Asha", 4)]
    assert out["me"]["rank"] == 4 and out["me"]["me"] and out["total"] == 4  # Esha has no result: not on the board
    blocked = PC.rank_rows(es, res, "a", hide={"b"})
    assert [r["name"] for r in blocked["rows"]] == ["Dev", "Chitra", "Asha"] and blocked["me"]["rank"] == 4
    assert len(PC.rank_rows(es, res, "a", top=2)["rows"]) == 2
    assert set(out["rows"][0]) == {"rank", "name", "branch", "year", "score", "tokens", "me"}  # no ids or prompts


async def test_leaderboard_states_follow_the_college_rules(monkeypatch):
    db = FakeDB()

    async def none(_db, _uid):
        return None

    monkeypatch.setattr(LB, "my_membership", none)
    r = await PC.board(db, UID, "da-e01")
    assert r["state"] == "no_college" and r["rows"] == [] and r["hidden"] is True

    member = {"user_id": UID, "org_id": "org-fake", "left_at": None, "consent": {"given": True}, "approval": "approved",
              "college": {"status": "verified", "branch": "CSE", "year": 2027}}  # fmt: skip

    async def mine(_db, _uid):
        return member, {"_id": "org-fake", "name": "Fake College"}

    async def entries(_db, _org):
        return [entry(UID, "Me Fake"), entry("u-other", "Other Fake")]

    async def blocks(_db, _uid):
        return set()

    monkeypatch.setattr(LB, "my_membership", mine)
    monkeypatch.setattr(LB, "college_entries", entries)
    monkeypatch.setattr(LB, "blocked_with", blocks)
    PC._entries.clear()
    other = {"_id": "u-other:da-e01", "user_id": "u-other", "challenge": "da-e01", "best_score": 80, "best_tokens": 20}
    db[PROMPT_CHALLENGES].docs["u-other:da-e01"] = other
    db[PROMPT_CHALLENGES].docs[f"{UID}:da-e01"] = {"_id": f"{UID}:da-e01", "user_id": UID, "challenge": "da-e01",
                                                  "best_score": 100, "best_tokens": 33}  # fmt: skip
    r = await PC.board(db, UID, "da-e01")
    assert r["state"] == "ok" and r["college"]["name"] == "Fake College"
    assert [x["name"] for x in r["rows"]] == ["Me Fake", "Other Fake"] and r["me"]["rank"] == 1
    assert "prompt" not in r["rows"][1]
    PC._entries.clear()


# ---------- points rules and DPDP ----------


def test_points_rules_and_dpdp_lines():
    assert P.PROMPT == 10 and "prompt" in P.SOURCES
    dt = R.TYPES["prompt_challenges"]
    assert dt.collection == PROMPT_CHALLENGES and dt.days == 1095 and dt.field == "updated_at"
    assert PROMPT_CHALLENGES in COLLECTIONS
    app = ROOT / "backend" / "app"
    assert "PROMPT_CHALLENGES" in (app / "me" / "erase.py").read_text(encoding="utf-8")
    assert "promptChallenges" in (app / "hire" / "vetting" / "trust.py").read_text(encoding="utf-8")
    assert "prompt_challenges_router.me" in (app / "main.py").read_text(encoding="utf-8")
    legal = (ROOT / "frontend" / "src" / "pages" / "legal" / "Legal.jsx").read_text(encoding="utf-8")
    assert "Prompt challenges (your best score" in legal


def test_no_ai_is_called():
    src = "\n".join(
        p.read_text(encoding="utf-8") for p in (ROOT / "backend" / "app" / "prompt_challenges").glob("*.py")
    )
    assert "anthropic" not in src.lower() and "app.core.ai" not in src
