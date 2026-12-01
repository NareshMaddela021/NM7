"""PR C: the search's eval set. 30 real-style searches (the two PM examples, Telugu / Hindi market searches such as
"telecaller hyderabad", "fresher accounts tally", "work from home data entry") over a fixed set of 210 jobs
(tests/fixtures/job_search_eval.json), scored by precision@5: of the first five results (or fewer, when fewer jobs
are relevant), how many are relevant. The old search (the words as one piece of the title, company or skills, newest
first) is scored too, for the before / after numbers in the PR.

    TEST_MONGODB_DB=nm7_eval_test python -m pytest tests/test_job_search_eval.py -s   # prints the table
"""

import json
import re
from datetime import timedelta
from pathlib import Path

from app.core.db import JOBS
from app.core.time import now
from app.jobs import service
from app.jobs.model import JobIn
from app.jobs.public import live_filter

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


def precision(found: list[str], relevant: list[str]) -> float:
    top = found[:K]
    return sum(x in relevant for x in top) / min(K, len(relevant))


async def old_search(db, q: str) -> list[dict]:
    """The search before PR C (app/jobs/public.py before): the words as one regex in title, company or skills."""
    rx = {"$regex": re.escape(q.strip()), "$options": "i"}
    query = {"$and": [live_filter(), {"$or": [{"title": rx}, {"company.name": rx}, {"skills": rx}]}]}
    return await db[JOBS].find(query).sort([("posted_at", -1), ("_id", 1)]).to_list(50)


async def scores(client, db) -> tuple[list[tuple[str, float, float, int, int]], float, float]:
    ids = await load(db)
    rows = []
    for item in DATA["queries"]:
        r = (await client.get("/api/jobs", params={"q": item["q"]})).json()
        new = [ids[j["id"]] for j in r["items"]]
        if not new and r.get("nearby"):
            new = [ids[j["id"]] for j in r["nearby"]["items"]]
        old = [ids[j["_id"]] for j in await old_search(db, item["q"])]
        rows.append((item["q"], precision(old, item["relevant"]), precision(new, item["relevant"]), len(old),
                     r["total"]))  # fmt: skip
    before = sum(x[1] for x in rows) / len(rows)
    after = sum(x[2] for x in rows) / len(rows)
    return rows, before, after


async def test_eval_precision_at_5_before_and_after(client, db):
    rows, before, after = await scores(client, db)
    print(f"\n{'search':32} {'P@5 before':>10} {'P@5 after':>10} {'found before':>13} {'found after':>12}")
    for q, b, a, nb, na in rows:
        print(f"{q:32} {b:10.2f} {a:10.2f} {nb:13d} {na:12d}")
    print(f"{'mean':32} {before:10.2f} {after:10.2f}")
    assert after >= 0.85, after
    assert after > before + 0.3
    weak = [q for q, _b, a, _nb, _na in rows if a < 0.6]
    assert len(weak) <= 2, weak


async def test_pm_examples(client, db):
    ids = await load(db)

    async def top(q, n=5):
        r = (await client.get("/api/jobs", params={"q": q})).json()
        return [ids[j["id"]] for j in r["items"]][:n], r

    # "data analyst": real data analyst titles first; the careers-site "Engineering" title is not in the first five
    first, _ = await top("data analyst")
    assert first[:2] == ["da1", "da2"] and "daX" not in first
    # "customer support": the family (customer service, care, helpdesk, chat support), entry jobs above senior ones
    first, r = await top("customer support", 7)
    assert first[0] == "cs1" and len({"cs1", "cs2", "cs3", "cs4", "cs5"} & set(first)) >= 4 and r["total"] >= 9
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
