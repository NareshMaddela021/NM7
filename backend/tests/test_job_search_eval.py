"""PR C: the search's eval set. 30 real-style searches (the two PM examples, Telugu / Hindi market searches such as
"telecaller hyderabad", "fresher accounts tally", "work from home data entry") over a fixed set of 210 jobs
(tests/fixtures/job_search_eval.json), scored by precision@5: of the first five results (or fewer, when fewer jobs
are relevant), how many are relevant. The old search (the words as one piece of the title, company or skills, newest
first) is scored too, for the before / after numbers in the PR.

    TEST_MONGODB_DB=nm7_eval_test python -m pytest tests/test_job_search_eval.py -s   # prints the table

searchsense: 16 more searches (noted "searchsense") for words that mean two different jobs: warehouse / data
warehouse, sales / Salesforce Sales Cloud, support / support engineer, driver / device driver, operator / computer
operator, security / cyber security, delivery / delivery manager, architect / solution architect. Each can list
`wrong` jobs (the other sense) that must not be in its first five.
"""

import json
import re
from datetime import timedelta
from pathlib import Path
from typing import Any

from app.core.db import JOBS
from app.core.time import now
from app.jobs import service
from app.jobs.model import JobIn
from app.jobs.public import live_filter
from tests.conftest import signup

DATA = json.loads((Path(__file__).parent / "fixtures" / "job_search_eval.json").read_text())
K = 5


async def load(db, jobs=None) -> dict[str, str]:
    """The fixture's jobs in the database: fixture id -> job id."""
    t = now()
    ids = {}
    for j in DATA["jobs"] if jobs is None else jobs:
        body = {
            "title": j["title"], "company": {"name": j["company"]}, "locations": j["locations"],
            "workType": j["workType"], "jobType": j["jobType"], "experience": j["experience"], "skills": j["skills"],
            "description": j["description"], "education": j["education"], "applyMethod": "link",
            "applyUrl": f"https://jobs.example/{j['id']}", "postedAt": (t - timedelta(days=j["postedDaysAgo"],
                                                                                  minutes=len(ids))).isoformat(),
        }  # fmt: skip
        _, doc = await service.save(db, JobIn.model_validate(body), j["source"])
        if j["source"] == "collector":
            await db[JOBS].update_one({"_id": doc["_id"]}, {"$set": {"source": "collector"}})
        ids[doc["_id"]] = j["id"]
    return ids


JOB = {j["id"]: j for j in DATA["jobs"]}


def same_job(x: str) -> tuple[str, str]:
    return JOB[x]["company"].lower(), JOB[x]["title"].lower()


def precision(found: list[str], relevant: list[str]) -> float:
    """Of the first K results, how many are relevant, over min(K, the relevant jobs). The same job (title and company)
    in more cities is one job here, as on the page (one card), so it counts once (a list showing it five times is
    no better than one showing it once)."""
    top, hit = found[:K], set()
    for x in top:
        if x in relevant:
            hit.add(same_job(x))
    return len(hit) / min(K, len({same_job(x) for x in relevant}))


async def old_search(db, q: str) -> list[dict]:
    """The search before PR C (app/jobs/public.py before): the words as one regex in title, company or skills."""
    rx = {"$regex": re.escape(q.strip()), "$options": "i"}
    query = {"$and": [live_filter(), {"$or": [{"title": rx}, {"company.name": rx}, {"skills": rx}]}]}
    return await db[JOBS].find(query).sort([("posted_at", -1), ("_id", 1)]).to_list(50)


async def scores(client, db, make_client=None, outbox=None):
    """[(search, P@5 before, P@5 after, found before, found after, wrong jobs in the first five)], the means. A search
    with `as` runs signed in as a person with that target role and city (the searcher's role breaks a two-job word's
    tie; their city ranks first); `first` lists the jobs one of which must come first."""
    from app.core.db import USERS

    ids = await load(db)
    rows = []
    people: dict[str, Any] = {}
    for item in DATA["queries"]:
        c = client
        if who := item.get("as"):
            key = f"{who.get('targetRole', '')}|{who.get('cities', '')}"
            if key not in people:
                people[key] = c = make_client()
                email = f"eval{len(people)}@example.com"
                await signup(c, outbox, email=email, name="Eval Person")
                profile = {"target_role": who.get("targetRole", ""), "cities": who.get("cities", "")}
                await db[USERS].update_one({"email_lc": email}, {"$set": profile})
            c = people[key]
        r = (await c.get("/api/jobs", params={"q": item["q"]})).json()
        new = [ids[j["id"]] for j in r["items"]]
        if not new and r.get("nearby"):
            new = [ids[j["id"]] for j in r["nearby"]["items"]]
        old = [ids[j["_id"]] for j in await old_search(db, item["q"])]
        wrong = [x for x in new[:K] if x in item.get("wrong", [])]
        if item.get("distinct"):  # the same job never twice in a first five (one card, its other cities on it)
            jobs = [same_job(x) for x in new[:K]]
            wrong += [f"{x}(again)" for x, sj in zip(new[:K], jobs, strict=True) if jobs.count(sj) > 1]
        for n, key in enumerate(("first", "second")):
            if item.get(key) and (len(new) <= n or new[n] not in item[key]):
                wrong.append(f"{new[n] if len(new) > n else 'nothing'}({key})")
        rows.append((item["q"], precision(old, item["relevant"]), precision(new, item["relevant"]), len(old),
                     r["total"], wrong))  # fmt: skip
    before = sum(x[1] for x in rows) / len(rows)
    after = sum(x[2] for x in rows) / len(rows)
    return rows, before, after


async def test_eval_precision_at_5_before_and_after(client, db, make_client, outbox):
    rows, before, after = await scores(client, db, make_client, outbox)
    print(f"\n{'search':32} {'P@5 before':>10} {'P@5 after':>10} {'found before':>13} {'found after':>12}  wrong")
    for q, b, a, nb, na, wrong in rows:
        print(f"{q:32} {b:10.2f} {a:10.2f} {nb:13d} {na:12d}  {' '.join(wrong)}")
    print(f"{'mean':32} {before:10.2f} {after:10.2f}")
    assert after >= 0.85, after
    assert after > before + 0.3
    weak = [q for q, _b, a, _nb, _na, _w in rows if a < 0.6]
    assert len(weak) <= 2, weak
    # searchsense: the other sense of a two-job word is never in a first five
    assert not [(q, w) for q, *_x, w in rows if w], [(q, w) for q, *_x, w in rows if w]
    sense = {x["q"] for x in DATA["queries"] if x.get("note", "").startswith("searchsense")}
    assert len(sense) >= 16
    mean = sum(a for q, _b, a, *_x in rows if q in sense) / len(sense)
    assert mean >= 0.9, mean


async def test_pm_examples(client, db):
    ids = await load(db)

    async def top(q, n=5):
        r = (await client.get("/api/jobs", params={"q": q})).json()
        return [ids[j["id"]] for j in r["items"]][:n], r

    # "data analyst": real data analyst titles first; the careers-site "Engineering" title is not in the first five
    first, _ = await top("data analyst")
    # (daP / daR: the Pune and remote "Data Analyst" jobs the signed-in city cases added)
    assert first[0] == "da1" and set(first[:3]) <= {"da1", "da2", "daP", "daR"} and "daX" not in first
    # "customer support": the family (customer service, care, helpdesk, chat support), entry jobs above senior ones
    # (searchsense / diversity added the entry jobs sup3 and Teleperformance's tp1-tp5, shown as one card)
    first, r = await top("customer support", 7)
    entry = {"cs1", "cs2", "cs3", "cs4", "cs5", "sup3", "tp1", "tp2", "tp3", "tp4", "tp5"}
    assert first[0] == "cs1" and len(entry & set(first)) >= 5 and r["total"] >= 9
    # "telecaller hyderabad": Hyderabad's telecallers; the Pune one is not an exact match
    first, r = await top("telecaller hyderabad")
    assert set(first) == {"tc1", "tc2", "tc3"} and r["understood"]["cities"] == ["Hyderabad"]


async def test_level_cases(client, db):
    """1 Dec: the person's level (app/jobs/levelfit.py) on the board's level filter, the quick start's results: the PM's
    test user Asha (a student looking for Junior Data Analyst jobs) never gets "RTR Senior Analyst", "Senior
    Consultant" or "Automation Engineer Lead Analyst"; a fresher, an experienced and a senior person each get their own
    level first. "Senior Living", "Lead Generation" and a company called "Senior Infotech" are not senior jobs."""
    ids = await load(db, DATA["levels"]["jobs"])
    for case in DATA["levels"]["cases"]:
        r = (await client.get("/api/jobs", params={"level": case["level"]})).json()
        got = {ids[j["id"]]: j["levelRank"] for j in r["items"]}
        assert not set(case["never"]) & set(got), (case["name"], set(case["never"]) & set(got))
        assert set(case["shown"]) <= set(got), (case["name"], set(case["shown"]) - set(got))
        assert all(got[i] == 0 for i in case["first"]), (case["name"], got)
        assert all(got[i] > 0 for i in case["later"]), (case["name"], got)
    assert all("levelRank" not in j for j in (await client.get("/api/jobs")).json()["items"])  # the board as it was


IT_WAREHOUSE = {"itw1", "itw2", "itw3", "itw4"}
WAREHOUSE = {"wh1", "wh2", "wh3", "x082"}


async def test_warehouse_in_pune_is_never_a_data_warehouse_job(client, db):
    """The live bug: "warehouse" in Pune showed "Advisor, Software Development Engineering" and "DevOps Architect" (a
    data warehouse in their skills or description). Not as matches, and not as nearby jobs either."""
    ids = await load(db)
    for params in ({"q": "warehouse", "city": "Pune"}, {"q": "warehouse pune"},
                   {"q": "warehouse", "city": "Pune", "experience": "fresher"},
                   {"q": "warehouse", "city": "Pune", "experience": "5_plus"}):  # fmt: skip
        r = (await client.get("/api/jobs", params=params)).json()
        found = [ids[j["id"]] for j in r["items"]] + [ids[j["id"]] for j in (r.get("nearby") or {}).get("items", [])]
        assert found and not IT_WAREHOUSE & set(found), (params, found)
        assert set(found) <= WAREHOUSE | {"x003", "x007", "x028", "x032", "x053", "x057", "x078", "x103", "x107"}
    # "data warehouse" still finds the IT jobs (and no warehouse associate)
    r = (await client.get("/api/jobs", params={"q": "data warehouse"})).json()
    found = [ids[j["id"]] for j in r["items"]]
    assert set(found[:4]) == IT_WAREHOUSE and not WAREHOUSE & set(found)


async def test_the_searchers_own_role_breaks_the_tie(make_client, outbox, db):
    """A two-job word on its own takes the sense of the searcher's own role family (their target role): a warehouse
    associate's "warehouse" is the logistics job, a data engineer's the data warehouse. Signed out: the plain sense."""
    from app.core.db import USERS

    ids = await load(db)

    people: dict[str | None, object] = {}

    async def first(role: str | None, q: str, n: int = 3) -> list[str]:
        if role not in people:  # one signed-in person per role
            people[role] = c = make_client()
            if role is not None:
                email = f"{role.replace(' ', '').lower()}@example.com"
                await signup(c, outbox, email=email, name="Suresh Kumar")
                await db[USERS].update_one({"email_lc": email}, {"$set": {"target_role": role}})
        r = (await people[role].get("/api/jobs", params={"q": q})).json()
        return [ids[j["id"]] for j in r["items"]][:n]

    assert set(await first(None, "warehouse")) <= WAREHOUSE | {"x003", "x007", "x028", "x053", "x078", "x103"}
    assert not IT_WAREHOUSE & set(await first("Warehouse Associate", "warehouse", 10))
    assert set(await first("Data Engineer", "warehouse")) <= IT_WAREHOUSE
    # the context in the words wins over the role: a warehouse associate who types "data warehouse" gets the IT jobs
    assert set(await first("Warehouse Associate", "data warehouse")) <= IT_WAREHOUSE
    # "support": customer support first signed out; technical support first for an IT support person
    assert (await first(None, "support", 1))[0] in {"cs1", "cs2", "cs3", "cs4", "cs5", "csS", "csL", "sup3"}
    assert (await first("System Administrator", "support", 1))[0] in {"sup1", "sup2", "it1", "it2"}


async def test_fitter_as_an_iti_fitter_never_shows_medical_technicians(make_client, outbox, db):
    """PM live test: "fitter" as Nisha Iyer (ITI Fitter) ranked "Technician - Cardiology" (Apollo) first. The ITI trades
    and the medical / lab technicians are separate families now; similar roles stay inside the right one."""
    from app.core.db import USERS

    ids = await load(db)
    c = make_client()
    await signup(c, outbox, email="nisha@example.com", name="Nisha Iyer")
    await db[USERS].update_one({"email_lc": "nisha@example.com"}, {"$set": {"target_role": "ITI Fitter"}})
    medical = {"med1", "med2", "x005", "x030", "x055", "x080", "x105"}
    for q in ("fitter", "technician", "iti fitter"):
        r = (await c.get("/api/jobs", params={"q": q})).json()
        found = [ids[j["id"]] for j in r["items"]] + [ids[j["id"]] for j in (r.get("nearby") or {}).get("items", [])]
        assert found and not medical & set(found), (q, found)
    r = (await c.get("/api/jobs", params={"q": "lab technician"})).json()
    assert {ids[j["id"]] for j in r["items"][:5]} <= medical
