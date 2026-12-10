"""Company prep packs (Learning > Company prep): the API. The rules are in app/prep/rules.py, the default packs in
app/prep/packs.json.

Students (/api/me/prep, signed in):
  GET  ""                     the packs Admin hasn't hidden, each with my progress
  GET  /{id}                  one pack: the test pattern (a Practise link per section), the 4-week plan with each
                              task's done state, the mocks (2 full mocks and the section tests) with my finished
                              attempts, interview questions with model answers, the checklist and my progress
  PUT  /{id}/checklist {key, done}
                              tick or untick one of my own checklist items (portal, documents, device, rules);
                              the ATS and mock items are worked out, never ticked

Mocks run on the mock company test engine: POST /api/me/mock/attempts {testId: "pack:<id>"} (full mock) or
"pack:<id>~<section>" (one section test); app/seek/mock/router.py asks `mock_test` here for the test. Points follow
the existing mock test rule (once per test per IST day; a section test counts as its pack's test).

Admin (/api/admin/prep-packs, the "jobs" permission like Admin > Practice; every change audit logged):
  GET  ""                     every pack (also hidden ones) as Admin's changes leave it, and the topics a section
                              may use
  POST "" {id, name, company, role}
                              add a pack (starts from the common campus pattern)          audit prep.pack_create
  PUT  /{id} {pack?, hidden?, reset?}
                              change the pattern (and the date it was last checked), hide or show, or put a default
                              pack back to the file                                       audit prep.pack_update

Collections:
  prep_packs       _id = pack id {pack?: the whole changed pack, hidden, custom, created_*, updated_by, updated_at}
                   (Admin's changes; the file's packs need no row)
  prep_checklist   _id = user:pack {user_id, pack_id, ticks: {key: when}, updated_at} (the student's own ticks)

DPDP: checklist ticks are in the retention schedule (1 year after the last change, 30 days to 2 years), in Download my
data (`prepChecklists`) and erased with the account. Plan and mock progress is never stored: it is worked out from the
practice records and mock attempts the student already has. nm7 never creates or signs in to company accounts: the
careers portal item is the student's own tick.
"""

from typing import Any

from fastapi import APIRouter, Request
from pydantic import Field

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.deps import CustomerAuth
from app.auth.sessions import client_ip
from app.core.db import ATS_CHECKS, DB, MOCK_ATTEMPTS, PREP_CHECKLIST, PREP_PACKS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.prep import rules as R
from app.seek import points_rules as P
from app.trust import retention as RT

me = APIRouter(prefix="/api/me/prep", tags=["job seekers"])
admin = APIRouter(prefix="/api/admin/prep-packs", tags=["admin"])

NOTE = "Not affiliated with these companies. Company names are used only to say which test a pack prepares for."
CHECKED = ("Pattern checked by the nm7 team in {month}. Companies change their tests; always confirm with your "
           "placement office.")  # fmt: skip
NOT_FOUND = ApiError(404, "not_found", "This prep pack isn't here.")
ATS_LAST = 5  # the ATS item: the best of my latest 5 checks

RT.register(
    RT.DataType(
        "prep_checklist",
        "Company prep pack checklists (the items you ticked and when)",
        365,
        30,
        730,
        PREP_CHECKLIST,
        field="updated_at",
        note="Deleted 1 year after your last change, or with the account",
    )
)


def _today() -> str:
    return P.ist_day(now())


def _topics() -> tuple[set[str], set[str], set[str]]:
    from app.seek.mock.engine import bank

    b = bank()
    topics = {t["id"] for t in b["topics"] if t.get("live")}
    coding = {t if isinstance(t, str) else t["id"] for t in b["codingTopics"]}
    sql = {t if isinstance(t, str) else t["id"] for t in b["sqlTopics"]}
    return topics, coding, sql


async def _overrides(db) -> dict[str, dict[str, Any]]:
    return {o["_id"]: o async for o in db[PREP_PACKS].find({})}


async def all_packs(db) -> list[dict[str, Any]]:
    """Every pack with Admin's changes (hidden ones too)."""
    return R.merge(await _overrides(db))


async def live_packs(db) -> list[dict[str, Any]]:
    return [p for p in await all_packs(db) if not p["hidden"]]


async def pack(db, pid: str) -> dict[str, Any] | None:
    """One pack students can see (None when unknown or hidden)."""
    return next((p for p in await live_packs(db) if p["id"] == pid), None)


async def mock_test(db, test_id: str) -> dict[str, Any] | None:
    """The mock engine's test for a pack mock id ("pack:<id>" or "pack:<id>~<section>"), None when there is none."""
    got = R.parse_mock_id(test_id)
    if not got:
        return None
    p = await pack(db, got[0])
    return R.mock_test(p, got[1]) if p else None


# ---------- the student's state (read only, from existing records) ----------


async def _mock_state(db, uid: str, pids: list[str]) -> dict[str, dict[str, Any]]:
    """{pack id: {full, sections: {test id: True}, attempts: [...], running}} from my mock attempts."""
    out: dict[str, dict[str, Any]] = {p: {"full": 0, "sections": {}, "attempts": [], "running": None} for p in pids}
    q = {"user_id": uid, "test_id": {"$regex": f"^{R.MOCK_PREFIX}"}}
    cur = db[MOCK_ATTEMPTS].find(q, {"test_id": 1, "status": 1, "summary": 1, "created_at": 1, "name": 1})
    async for a in cur.sort("created_at", 1):
        got = R.parse_mock_id(a.get("test_id"))
        if not got or got[0] not in out:
            continue
        st = out[got[0]]
        row = {"id": str(a["_id"]), "testId": a["test_id"], "name": a.get("name") or "", "status": a.get("status"),
               "pct": (a.get("summary") or {}).get("pct"),
               "at": a["created_at"].isoformat() if hasattr(a.get("created_at"), "isoformat") else None}  # fmt: skip
        if a.get("status") == "running":
            st["running"] = row
            continue
        if a.get("status") != "finished":
            continue
        st["attempts"].append(row)
        if got[1]:
            st["sections"][a["test_id"]] = True
        else:
            st["full"] += 1
    return out


async def _acts(db, uid: str, today: str) -> dict[str, set[str]]:
    from app.college.sprints import activity_days

    return (await activity_days(db, [uid], P.shift(today, -(R.PLAN_DAYS - 1)), today))[uid]


async def _ats_best(db, uid: str) -> int | None:
    rows = (
        await db[ATS_CHECKS]
        .find({"user_id": uid, "score": {"$ne": None}}, {"score": 1})
        .sort("at", -1)
        .limit(ATS_LAST)
        .to_list(None)
    )
    scores = [int(r["score"]) for r in rows if isinstance(r.get("score"), int | float)]
    return max(scores) if scores else None


async def _ticks(db, uid: str, pids: list[str]) -> dict[str, dict[str, Any]]:
    cur = db[PREP_CHECKLIST].find({"user_id": uid, "pack_id": {"$in": pids}}, {"pack_id": 1, "ticks": 1})
    return {d["pack_id"]: d.get("ticks") or {} async for d in cur}


def _state(p, acts, mocks, ticks, ats) -> tuple[list, set[str], list, dict[str, int]]:
    weeks = R.plan(p)
    done = R.plan_done(weeks, acts, mocks)
    items = R.checklist(ticks, ats, mocks["full"])
    return weeks, done, items, R.progress(weeks, done, items)


# ---------- students ----------


@me.get("")
async def my_packs(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    today = _today()
    packs = await live_packs(db)
    pids = [p["id"] for p in packs]
    acts = await _acts(db, uid, today)
    mocks = await _mock_state(db, uid, pids)
    ticks = await _ticks(db, uid, pids)
    ats = await _ats_best(db, uid)
    out = []
    for p in packs:
        *_, pr = _state(p, acts, mocks[p["id"]], ticks.get(p["id"], {}), ats)
        out.append({**R.card(p), "progress": pr, "mocksDone": min(mocks[p["id"]]["full"], R.FULL_MOCKS)})
    return {"today": today, "packs": out, "note": NOTE}


@me.get("/{pid}")
async def my_pack(pid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    p = await pack(db, pid)
    if not p:
        raise NOT_FOUND
    today = _today()
    acts = await _acts(db, uid, today)
    mocks = (await _mock_state(db, uid, [pid]))[pid]
    ticks = (await _ticks(db, uid, [pid])).get(pid, {})
    weeks, done, items, pr = _state(p, acts, mocks, ticks, await _ats_best(db, uid))
    full = R.mock_test(p)
    sections = []
    for s in p["sections"]:
        t = R.mock_test(p, s["id"])
        if t:
            best = [a["pct"] for a in mocks["attempts"] if a["testId"] == t["id"] and a["pct"] is not None]
            sections.append({"id": s["id"], "testId": t["id"], "name": s["name"], "questions": s["questions"],
                             "minutes": s["minutes"], "done": t["id"] in mocks["sections"],
                             "best": max(best) if best else None})  # fmt: skip
    fulls = [a for a in mocks["attempts"] if a["testId"] == R.mock_id(pid)]
    return {
        **R.card(p),
        "note": NOTE,
        "checkedLine": CHECKED.format(month=R.month(p["lastChecked"])),
        "progress": pr,
        "pattern": [R.section_view(s) for s in p["sections"]],
        "rounds": p.get("rounds") or [],
        "notInMock": p.get("notInMock") or [],
        "notes": p.get("notes") or [],
        "plan": [
            {
                **w,
                "tasks": [
                    {k: t[k] for k in ("id", "kind", "title", "link", "minutes")} | {"done": t["id"] in done}
                    for t in w["tasks"]
                ],
            }
            for w in weeks
        ],  # fmt: skip
        "mocks": {
            "testId": full["id"] if full else None,
            "minutes": sum(int(s["minutes"]) for s in (full or {}).get("sections", [])),
            "notIncluded": (full or {}).get("notIncluded", []),
            "full": [
                {"n": n, "done": len(fulls) >= n, "attempt": fulls[n - 1] if len(fulls) >= n else None}
                for n in range(1, R.FULL_MOCKS + 1)
            ],  # fmt: skip
            "sections": sections,
            "running": mocks["running"],
        },
        "interview": R.interview(p),
        "checklist": items,
    }


class TickIn(CamelModel):
    key: str = Field(max_length=20)
    done: bool


@me.put("/{pid}/checklist")
async def tick(pid: str, body: TickIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    if not await pack(db, pid):
        raise NOT_FOUND
    if body.key not in R.TICKABLE:
        raise ApiError(422, "not_tickable", "This item is worked out by nm7; it can't be ticked.")
    t = now()
    op = {"$set": {f"ticks.{body.key}": t}} if body.done else {"$unset": {f"ticks.{body.key}": ""}}
    op.setdefault("$set", {}).update({"user_id": uid, "pack_id": pid, "updated_at": t})
    await db[PREP_CHECKLIST].update_one({"_id": f"{uid}:{pid}"}, op, upsert=True)
    mocks = (await _mock_state(db, uid, [pid]))[pid]
    ticks = (await _ticks(db, uid, [pid])).get(pid, {})
    return {"checklist": R.checklist(ticks, await _ats_best(db, uid), mocks["full"])}


# ---------- admin ----------


def _admin_view(p: dict[str, Any], o: dict[str, Any] | None) -> dict[str, Any]:
    o = o or {}
    at = o.get("updated_at")
    return {**p, "checkedMonth": R.month(p.get("lastChecked")),
            "updatedAt": at.isoformat() if hasattr(at, "isoformat") else None}  # fmt: skip


@admin.get("")
async def admin_list(db: DB, _: AdminAuth("jobs")) -> dict[str, Any]:
    ov = await _overrides(db)
    topics, coding, sql = _topics()
    return {
        "packs": [_admin_view(p, ov.get(p["id"])) for p in R.merge(ov)],
        "topics": [{"id": t, "name": R.TOPIC_NAMES.get(t, t)} for t in R.TOPIC_NAMES if t in topics],
        "codingTopics": sorted(coding),
        "sqlTopics": sorted(sql),
        "kinds": list(R.KINDS),
        "today": _today(),
        "maxPacks": R.MAX_PACKS,
    }


def _check(p: dict[str, Any]) -> dict[str, Any]:
    p = R.tidy(p)
    topics, coding, sql = _topics()
    bad = R.validate(p, topics, coding, sql, _today())
    if bad:
        raise ApiError(422, "invalid", "Fix these first: " + "; ".join(bad[:6]))
    return p


class NewPackIn(CamelModel):
    id: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=2, max_length=40)
    company: str = Field(min_length=2, max_length=40)
    role: str = Field(min_length=2, max_length=80)


@admin.post("", status_code=201)
async def admin_create(body: NewPackIn, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    pid = body.id.strip().lower()
    if not R.ID.match(pid):
        raise ApiError(422, "id", "Use lowercase letters, digits and dashes for the id.")
    ov = await _overrides(db)
    if pid in R.default_packs() or pid in ov:
        raise ApiError(409, "taken", "A pack with this id is already here.")
    if len(R.merge(ov)) >= R.MAX_PACKS:
        raise ApiError(422, "too_many", f"At most {R.MAX_PACKS} packs.")
    p = _check(R.starter(pid, body.name, body.company, body.role, _today()))
    t = now()
    doc = {"_id": pid, "pack": p, "hidden": False, "custom": True, "created_by": auth.user.id, "created_at": t,
           "updated_by": auth.user.id, "updated_at": t}  # fmt: skip
    await db[PREP_PACKS].insert_one(doc)
    await audit(db, auth.user.id, "prep.pack_create", target=pid,
                data={"name": p["name"], "company": p["company"]}, ip=client_ip(request))  # fmt: skip
    return _admin_view({**p, "hidden": False, "custom": True, "edited": True}, doc)


class PackEditIn(CamelModel):
    pack: dict[str, Any] | None = None
    hidden: bool | None = None
    reset: bool = False


def _changed(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    return sorted(k for k in R.PACK_KEYS if old.get(k) != new.get(k))


@admin.put("/{pid}")
async def admin_edit(pid: str, body: PackEditIn, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    ov = await _overrides(db)
    cur = next((p for p in R.merge(ov) if p["id"] == pid), None)
    if not cur:
        raise NOT_FOUND
    o = ov.get(pid) or {}
    sets: dict[str, Any] = {"updated_by": auth.user.id, "updated_at": now()}
    data: dict[str, Any] = {}
    unset: dict[str, str] = {}
    if body.reset:
        if cur["custom"]:
            raise ApiError(422, "custom", "Packs added in Admin have no file to go back to.")
        base = R.default_packs()[pid]
        unset["pack"] = ""
        data.update({"reset": True, "fields": _changed(cur, base), "lastChecked": base["lastChecked"]})
        new = base
    elif body.pack is not None:
        p = _check({**body.pack, "id": pid})
        data.update({"fields": _changed(cur, p), "lastChecked": p["lastChecked"]})
        if p["lastChecked"] != cur.get("lastChecked"):
            data["lastCheckedBefore"] = cur.get("lastChecked")
        sets["pack"] = p
        new = p
    else:
        new = cur
    if body.hidden is not None and body.hidden != cur["hidden"]:
        sets["hidden"] = body.hidden
        data["hidden"] = body.hidden
    if not data:
        return _admin_view(cur, o)
    op: dict[str, Any] = {"$set": sets, "$setOnInsert": {"custom": False, "created_at": sets["updated_at"]}}
    if unset:
        op["$unset"] = unset
    await db[PREP_PACKS].update_one({"_id": pid}, op, upsert=True)
    await audit(db, auth.user.id, "prep.pack_update", target=pid, data=data, ip=client_ip(request))
    hidden = sets.get("hidden", cur["hidden"])
    return _admin_view({**{k: v for k, v in new.items() if k in R.PACK_KEYS}, "id": pid, "hidden": hidden,
                        "custom": cur["custom"], "edited": "pack" in sets or (cur["edited"] and not unset)},
                       {**o, **sets})  # fmt: skip


# ---------- DPDP ----------


async def export(db, uid: str) -> list[dict[str, Any]]:
    """For "Download my data": my checklist ticks per pack."""
    out = []
    async for d in db[PREP_CHECKLIST].find({"user_id": uid}).sort("pack_id", 1):
        out.append({
            "pack": d.get("pack_id"),
            "ticked": {k: v.isoformat() if hasattr(v, "isoformat") else v for k, v in (d.get("ticks") or {}).items()},
            "updatedAt": d["updated_at"].isoformat() if hasattr(d.get("updated_at"), "isoformat") else None,
        })  # fmt: skip
    return out


async def erase(db, uid: str) -> dict[str, int]:
    return {"prep_checklist": (await db[PREP_CHECKLIST].delete_many({"user_id": uid})).deleted_count}
