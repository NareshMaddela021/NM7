# ruff: noqa: E501  (dense synthetic rows)
"""PR C: how fast GET /api/jobs is on ~10,000 jobs (the target: p95 under 500 ms). Local only.

    cd backend && MONGODB_URI=mongodb://127.0.0.1:27017/?replicaSet=rs0 python scripts/bench_job_search.py [--jobs 10000]

Fills its own database (nm7_bench_search, dropped first) with synthetic jobs built from the eval fixture's titles and
the role families (titles, skills, cities, levels, salaries and descriptions mixed at random, a fixed seed), indexes
them, then times the whole endpoint (search, filters, facets, ranking, the page's cards) through the app for a mix
of searches: browsing, words, role families, typos, words with filters, and searches that fall back to nearby jobs.
Prints p50 / p95 / max per kind and overall.
"""

import argparse
import asyncio
import gc
import json
import os
import random
import statistics
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("SECRET_KEY", "bench-only")
os.environ["MONGODB_DB"] = "nm7_bench_search"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from httpx import ASGITransport, AsyncClient  # noqa: E402

FIXTURE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "job_search_eval.json"
SEARCHES = {
    "browse": [{}, {"experience": "fresher"}, {"city": "Hyderabad"}, {"workType": "remote"}, {"posted": "3d"}],
    "words": [{"q": "data analyst"}, {"q": "customer support"}, {"q": "java developer"}, {"q": "sales executive"},
              {"q": "teacher"}, {"q": "delivery boy"}, {"q": "accountant gst"}, {"q": "bpo"}],
    "typos": [{"q": "analist"}, {"q": "devloper"}, {"q": "custmer support"}, {"q": "acountant"}],
    "hints": [{"q": "telecaller hyderabad"}, {"q": "fresher accounts tally"}, {"q": "work from home data entry"}],
    "filters": [{"q": "developer", "city": "Bengaluru,Pune", "experience": "1_3,3_5", "salary": "500000"},
                {"q": "customer support", "workType": "onsite,hybrid", "posted": "7d", "education": "12th"},
                {"q": "engineer", "jobType": "full_time", "skills": "AutoCAD"}],
    "nearby": [{"q": "java developer", "city": "Warangal", "experience": "15_plus"},
               {"q": "zzqx unknownword"}, {"q": "telecaller kurnool", "salary": "1200000"}],
}  # fmt: skip


def synthetic(n: int, seed: int = 11) -> list[dict]:
    from app.jobs.searchtext import families

    rnd = random.Random(seed)
    fx = json.loads(FIXTURE.read_text())["jobs"]
    titles = [j["title"] for j in fx] + [t.title() for f in families().values() for t in
                                         (" ".join(x) for x in f.terms) if len(t.split()) > 1]  # fmt: skip
    skills = sorted({s for j in fx for s in j["skills"]})
    cities = ["Hyderabad", "Bengaluru", "Chennai", "Pune", "Mumbai", "Delhi", "Kolkata", "Vijayawada",
              "Visakhapatnam", "Noida", "Gurugram", "Warangal", "Coimbatore", "Kochi", "Jaipur", "Lucknow"]  # fmt: skip
    levels = ["internship", "fresher", "0_1", "1_3", "3_5", "5_8", "8_12", "not_stated"]
    words = " ".join(j["description"] for j in fx).split()
    now = datetime.now(UTC)
    out = []
    for i in range(n):
        title = rnd.choice(titles)
        if rnd.random() < 0.15:
            title = f"{rnd.choice(['Senior', 'Junior', 'Lead', 'Trainee'])} {title}"
        work = rnd.choices(["onsite", "hybrid", "remote"], [7, 2, 1])[0]
        lo = rnd.choice([10000, 15000, 20000, 30000, 50000])
        out.append({
            "_id": f"b{i:05d}", "slug": f"bench-{i}", "title": title[:120], "company": {"name": f"Company {rnd.randint(1, 900)}"},
            "locations": [] if work == "remote" else rnd.sample(cities, rnd.choice([1, 1, 1, 2])), "remote": work == "remote",
            "work_type": work, "job_type": rnd.choices(["full_time", "internship", "contract", "part_time"], [8, 1, 1, 1])[0],
            "experience": rnd.choice(levels), "salary": rnd.choice([None, {"min": lo, "max": lo * 2, "period": "monthly"}]),
            "education": rnd.choice(["", "", "10th", "12th", "graduate", "diploma"]), "skills": rnd.sample(skills, 4),
            "description": " ".join(rnd.choices(words, k=120)), "status": "active", "demo": False,
            "apply": {"method": "link", "url": f"https://example.com/{i}", "email": ""}, "source": "admin",
            "posted_at": now - timedelta(hours=rnd.randint(0, 24 * 40)), "created_at": now, "updated_at": now,
            "closes_at": None, "dedupe_key": f"bench{i}",
        })  # fmt: skip
    return out


async def main(n: int, rounds: int) -> None:
    from app.core.db import JOBS, ensure_indexes, get_client, get_database
    from app.jobs import search as S
    from app.main import create_app

    await get_client().drop_database("nm7_bench_search")
    db = get_database()
    await ensure_indexes(db)
    rows = synthetic(n)
    for i in range(0, len(rows), 1000):
        await db[JOBS].insert_many(rows[i : i + 1000])
    t0 = time.perf_counter()
    done = await S.reindex(db, limit=n + 10)
    print(f"{n} jobs inserted, {done} indexed in {time.perf_counter() - t0:.1f} s")
    app = create_app()
    await S.warm(db)
    gc.freeze()  # as the server does after its start-up work (app/main.py after_start)
    times: dict[str, list[float]] = {k: [] for k in SEARCHES}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://bench") as c:
        for params in SEARCHES.values():  # warm up (code paths, caches, the connection pool)
            for p in params:
                (await c.get("/api/jobs", params=p)).raise_for_status()
        for _ in range(rounds):
            for kind, params in SEARCHES.items():
                for p in params:
                    t = time.perf_counter()
                    r = await c.get("/api/jobs", params=p)
                    times[kind].append((time.perf_counter() - t) * 1000)
                    r.raise_for_status()
    every = [x for v in times.values() for x in v]

    def line(name: str, xs: list[float]) -> str:
        xs = sorted(xs)
        p95 = xs[min(len(xs) - 1, int(round(0.95 * (len(xs) - 1))))]
        return f"{name:10} n={len(xs):4d}  p50={statistics.median(xs):6.0f} ms  p95={p95:6.0f} ms  max={xs[-1]:6.0f} ms"

    for kind, xs in times.items():
        print(line(kind, xs))
    print(line("all", every))
    await get_client().drop_database("nm7_bench_search")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=10000)
    ap.add_argument("--rounds", type=int, default=8)
    a = ap.parse_args()
    asyncio.run(main(a.jobs, a.rounds))
