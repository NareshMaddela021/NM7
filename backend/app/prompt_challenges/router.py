"""nm7 Practice, Prompt challenges: my results, the +10 points once at 90, and each challenge's leaderboard. Free:
no AI is ever called anywhere in this feature. The challenges are frontend data
(frontend/src/content/promptChallenges/<role>.json, format in the README.md there); the server keeps its own copy of
what the score needs (keys.json, written by frontend/scripts/prompt-challenges.mjs) and works the score out again
(match.py) from the prompt text, so a score sent by a browser is never trusted.

  GET  /api/me/prompt-challenges               {results: {challenge: {best, tokens, tries, reached90}}}
  GET  /api/me/prompt-challenges/{id}          {result: {best, tokens, prompt, tries, reached90} | null}
  POST /api/me/prompt-challenges/{id}/check {prompt, tokens}
        One "Check my prompt". The server scores the prompt (checklist from the text, the token part from the count
        the browser's tokenizer sent, never below match.min_tokens) and keeps my best attempt only: its score, its
        token count and its prompt text (a higher score wins; an equal score with fewer tokens wins). The first time
        the score reaches 90 the points ledger gives +10 (source "prompt", item = challenge id: once ever, it counts for
        the activity streak and grid like any practice award).
        -> {score, checklist, tokenPoints, met, tokens, best, bestTokens, reached90, first90, points}
  GET  /api/me/prompt-challenges/{id}/leaderboard
        My college's board for this challenge: best score, then fewest tokens. The same people and the same privacy
        rules as the college leaderboard (app/social/leaderboards.py): verified, consented members of my college who
        agreed to be shown, only their name, branch and year, only to verified members of that college; blocked people
        are left out after ranking. -> {state: ok | no_college | unverified, college, rows, me, total, hidden}

Checks are unlimited for people (the browser scores every check on its own, instantly); the server keeps at most 60
saves a minute and 2,000 a day per person (app/core/rate_limit) so a script cannot flood it. A prompt is at most
2,000 characters.

DPDP: prompt_challenges holds, per person and challenge, only the best score, its token count, its prompt text, the
number of checks and the times. In the retention schedule (3 years after the last change), erased with the account
(app/me/erase.py), in "Download my data" (app/hire/vetting/trust.py) and on the privacy page. The page warns never to
paste personal or customer data into a prompt.
"""

import json
import time
from datetime import timedelta
from functools import cache
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core import rate_limit as rl
from app.core.db import DB, PROMPT_CHALLENGES, USERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.prompt_challenges import match as X
from app.seek import points as PTS
from app.social import ranking as RK
from app.trust import retention as R

me = APIRouter(prefix="/api/me/prompt-challenges", tags=["job seekers"])

MAX_PROMPT = 2000
MAX_TOKENS = 20000
TOP = 20  # rows on a challenge board (my own row is always added)
RATE = [(60, timedelta(minutes=1)), (2000, timedelta(days=1))]
BOARD_TTL = 60.0  # seconds a college's entries are kept in memory per challenge board read
_entries: dict[str, tuple[float, list[RK.Entry]]] = {}

R.register(R.DataType("prompt_challenges",
                      "Prompt challenges (per challenge: your best score, its tokens and prompt text, how many checks)",
                      1095, 90, 1825, PROMPT_CHALLENGES, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip


@cache
def keys() -> dict[str, dict[str, Any]]:
    return json.loads(Path(__file__).with_name("keys.json").read_text(encoding="utf-8"))["challenges"]


def challenge(cid: str) -> dict[str, Any]:
    c = keys().get(cid or "")
    if not c:
        raise ApiError(404, "not_found", "This challenge isn't here.")
    return c


class CheckIn(CamelModel):
    prompt: str = Field(max_length=MAX_PROMPT)
    tokens: int = Field(0, ge=0, le=MAX_TOKENS)


def view(d: dict[str, Any] | None, with_prompt: bool = False) -> dict[str, Any] | None:
    if not d:
        return None
    out = {"best": int(d.get("best_score") or 0), "tokens": int(d.get("best_tokens") or 0),
           "tries": int(d.get("tries") or 0), "reached90": bool(d.get("reached90_at"))}  # fmt: skip
    if with_prompt:
        out["prompt"] = d.get("prompt") or ""
        out["reached90At"] = ms(d.get("reached90_at")) if d.get("reached90_at") else None
    return out


def better(score: int, tokens: int, doc: dict[str, Any] | None) -> bool:
    """A new attempt replaces the kept one when it scores higher, or the same with fewer tokens."""
    if not doc or doc.get("best_score") is None:
        return True
    best, best_tokens = int(doc.get("best_score") or 0), int(doc.get("best_tokens") or 0)
    return score > best or (score == best and tokens < best_tokens)


async def save_check(db, uid: str, cid: str, body: CheckIn) -> dict[str, Any]:
    """The check endpoint's work without the rate limit (tests call this with the in-memory database)."""
    c = challenge(cid)
    prompt = body.prompt.strip()
    tokens = max(int(body.tokens or 0), X.min_tokens(prompt))
    s = X.score(c, prompt, tokens)
    t = now()
    _id = f"{uid}:{cid}"
    doc = await db[PROMPT_CHALLENGES].find_one({"_id": _id})
    upd: dict[str, Any] = {
        "$set": {"updated_at": t},
        "$inc": {"tries": 1},
        "$setOnInsert": {"user_id": uid, "challenge": cid, "role": c["role"], "created_at": t},
    }
    keep = bool(prompt) and better(s["score"], tokens, doc)
    if keep:
        upd["$set"].update({"best_score": s["score"], "best_tokens": tokens, "prompt": prompt, "best_at": t})
    first90 = s["score"] >= X.PASS and not (doc or {}).get("reached90_at")
    if first90:
        upd["$set"]["reached90_at"] = t
    await db[PROMPT_CHALLENGES].update_one({"_id": _id}, upd, upsert=True)
    points = 0
    if first90:
        points = await PTS.on_prompt(db, uid, cid, t)
    best = s["score"] if keep else int((doc or {}).get("best_score") or 0)
    best_tokens = tokens if keep else int((doc or {}).get("best_tokens") or 0)
    reached = first90 or bool((doc or {}).get("reached90_at"))
    return {**s, "tokens": tokens, "best": best, "bestTokens": best_tokens, "reached90": reached, "first90": first90,
            "points": points}  # fmt: skip


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    out = {}
    async for d in db[PROMPT_CHALLENGES].find({"user_id": auth.user.id}):
        out[d["challenge"]] = view(d)
    return {"results": out}


@me.get("/{cid}")
async def one(cid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    challenge(cid)
    return {"result": view(await db[PROMPT_CHALLENGES].find_one({"_id": f"{auth.user.id}:{cid}"}), with_prompt=True)}


@me.post("/{cid}/check")
async def check(cid: str, body: CheckIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    challenge(cid)
    uid = auth.user.id
    key = f"prompt-challenges:{uid}"
    await rl.check(db, key, RATE, "That's a lot of checks in a short time. Wait a minute and try again.")
    await rl.record(db, key)
    return await save_check(db, uid, cid, body)


# ---------- the leaderboard ----------


def rank_rows(entries: list[RK.Entry], results: dict[str, dict[str, Any]], me_uid: str,
              hide: set[str] | None = None, top: int = TOP) -> dict[str, Any]:  # fmt: skip
    """Ranks the entries that have a result: best score first, then fewest tokens, then who got there first (then
    name and id, so the order never changes between reads). Equal score and tokens share a rank (1, 2, 2, 4). People
    in `hide` (blocks) are left out after ranking, so ranks stay the same for everyone. -> {rows, me, total}"""
    hide = hide or set()
    scored = [(results[e.uid], e) for e in entries if e.uid in results and results[e.uid].get("best_score") is not None]
    scored.sort(key=lambda x: (-int(x[0]["best_score"]), int(x[0].get("best_tokens") or 0),
                               x[0].get("best_at") or now(), x[1].name.casefold(), x[1].uid))  # fmt: skip
    rows: list[dict[str, Any]] = []
    mine = None
    prev, rank = None, 0
    for i, (r, e) in enumerate(scored):
        key = (int(r["best_score"]), int(r.get("best_tokens") or 0))
        if key != prev:
            rank, prev = i + 1, key
        row = {"rank": rank, "name": e.name, "branch": e.branch, "year": e.year, "score": key[0], "tokens": key[1],
               "me": e.uid == me_uid}  # fmt: skip
        if e.uid == me_uid:
            mine = row
        if e.uid not in hide and len(rows) < top:
            rows.append(row)
    return {"rows": rows, "me": mine, "total": len(scored)}


async def _college_entries(db, org_id: str) -> list[RK.Entry]:
    from app.social import leaderboards as LB

    hit = _entries.get(org_id)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    es = await LB.college_entries(db, org_id)
    _entries[org_id] = (time.monotonic() + BOARD_TTL, es)
    return es


async def board(db, uid: str, cid: str) -> dict[str, Any]:
    from app.social import leaderboards as LB

    challenge(cid)
    u = await db[USERS].find_one({"_id": uid}, {"leaderboard_show": 1})
    mine_doc = await db[PROMPT_CHALLENGES].find_one({"_id": f"{uid}:{cid}"})
    base: dict[str, Any] = {"college": None, "rows": [], "me": None, "total": 0, "hidden": not RK.shown(u),
                            "mine": view(mine_doc)}  # fmt: skip
    found = await LB.my_membership(db, uid)
    if not found:
        return {**base, "state": "no_college"}
    m, o = found
    college = {"id": o["_id"], "name": o["name"]}
    if not RK.eligible_member(m):
        return {**base, "state": "unverified", "college": college}
    es = await _college_entries(db, o["_id"])
    ids = [e.uid for e in es]
    results: dict[str, dict[str, Any]] = {}
    for i in range(0, len(ids), 1000):
        q = {"challenge": cid, "user_id": {"$in": ids[i : i + 1000]}}
        async for d in db[PROMPT_CHALLENGES].find(q, {"user_id": 1, "best_score": 1, "best_tokens": 1, "best_at": 1}):
            results[d["user_id"]] = d
    hide = await LB.blocked_with(db, uid)
    out = rank_rows(es, results, uid, hide)
    return {**base, **out, "state": "ok", "college": college}


@me.get("/{cid}/leaderboard")
async def leaderboard(cid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await board(db, auth.user.id, cid)
