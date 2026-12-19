"""Plan DEMO-READY (D3): what makes the demo college (app/orgs/demo.py) worth a 10-minute demo. Called by
create_demo while it builds every record in memory, so a reset stays a few database round trips.

  practice     8 weeks of practice days for every student (points_days: the activity squares, points and streaks),
               busier for students further along; the readiness snapshots' points are worked out from the same days
  course       nm7's SQL course: lessons done over the 8 weeks (lesson_progress, and lesson_steps with every part
               done, SCF-3), more for students further along
  departments  ECE a little behind CSE, so "readiness by department" has something to show
  featured     one student (FEATURED_ID) whose journey is the demo's story: a course, then practice, then readiness
               climbing from "Building up" to "Placement ready" over the 8 weeks, with a resume, in the hiring drive
  test hall    one finished TCS NQT-style mock (Quantitative, Logical, Verbal from nm7's own question bank, Coding from
               the code playground's own practice problems; never contest problems), with each student's paper,
               answers and server-graded result, so Results, the ranked table and the export are full
  hiring drive a posted drive from a made-up company (COMPANY) with students at every funnel stage: opted in, shared,
               shortlisted, interviewed, offered (the offers land on the college's Offers page) and not selected

Every record here is marked demo: true and belongs to the demo college (org_id) or a demo student (user_id), so a
reset deletes exactly these (BY_ORG, by_people) and nothing real. No email is ever sent: nothing here calls a mailer,
the addresses are @demo.nm7.invalid (app/core/email.py never sends there) and the test hall and drive emails skip demo
people and demo colleges. Same data every time: one fixed random seed, dates relative to today.
"""

import random
import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from datetime import time as dtime
from typing import Any

from app.core.db import (
    HIRING_DRIVE_STUDENTS,
    HIRING_DRIVES,
    LESSON_PROGRESS,
    LESSON_STEPS,
    OFFERS,
    POINTS_DAYS,
    POINTS_LEDGER,
    READINESS_DAYS,
    RESUMES,
    TEST_HALL_ATTEMPTS,
    TEST_HALL_EVENTS,
    TEST_HALL_TESTS,
    USERS,
)
from app.core.time import IST, now

ORG_ID = "demo-engineering-college"  # app/orgs/demo.py ORG_ID (not imported: demo.py imports this module)


def student_id(branch: str, n: int) -> str:
    """A demo student's account id: a fixed UUID (account ids are UUIDs, and the read-only student view shows the
    account as it is) made from "demo-u-cse-001" and so on, the same on every reset."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"nm7-demo:demo-u-{branch.lower()}-{n:03d}"))


FEATURED_ID = student_id("cse", 1)  # the student whose journey the demo script follows
TEST_ID = "demo-test-tcs-nqt"
TEST_NAME = "TCS NQT-style mock (demo)"
DRIVE_ID = "demo-hiring-drive"
COMPANY = "Brightleaf Software (demo)"  # made up: no real company, no logo
DRIVE_ROLE = "Graduate Engineer Trainee"
ABOUT = "Made-up company for the demo: a graduate trainee role in software and embedded teams."
DAYS = 56  # 8 weeks of practice
ECE_BEHIND = 6  # points ECE's skill scores sit below CSE's
COURSE = "sql"
SOURCES = ("coding", "sql", "mcq", "daily", "mock", "lesson")

# a reset deletes these (only this demo college's records)
BY_ORG = (
    (TEST_HALL_TESTS, {"org_id": ORG_ID}),
    (TEST_HALL_ATTEMPTS, {"org_id": ORG_ID}),
    (TEST_HALL_EVENTS, {"org_id": ORG_ID}),
    (HIRING_DRIVES, {"org_id": ORG_ID}),
    (HIRING_DRIVE_STUDENTS, {"org_id": ORG_ID}),
)


def by_people(uids: list) -> tuple:
    """(collection, query) pairs for the demo people's own practice records (deleted with them on a reset)."""
    return (
        (POINTS_DAYS, {"user_id": {"$in": uids}}),
        (POINTS_LEDGER, {"user_id": {"$in": uids}}),
        (LESSON_PROGRESS, {"user_id": {"$in": uids}}),
        (LESSON_STEPS, {"user_id": {"$in": uids}}),
    )


Docs = defaultdict[str, list[dict[str, Any]]]


def seed(docs: Docs, members: list[dict[str, Any]], seed_: int) -> None:
    rng = random.Random(seed_ + 31)  # its own random numbers: the rest of the demo data stays as it was
    by_user = {m["user_id"]: m for m in members}
    _departments(docs, by_user)
    _featured(docs, by_user, rng)
    overall = _today_overall(docs)
    _practice(docs, members, overall, rng)
    _course(docs, members, overall, rng)
    _test_hall(docs, members, overall, rng)
    _hiring_drive(docs, members, overall, rng)


# ---------- readiness: departments and the featured student ----------


def _overall(scores: dict[str, int | None]) -> int | None:
    from app.college import readiness_rules as RR

    have = [v for v in scores.values() if v is not None]
    return round(sum(have) / len(have)) if len(have) >= RR.MIN_SKILLS else None


def _departments(docs: Docs, by_user: dict[str, dict[str, Any]]) -> None:
    """ECE a few points behind CSE on every skill (the college sees departments differ)."""
    for d in docs[READINESS_DAYS]:
        m = by_user.get(d["user_id"])
        if not m or m["field_values"].get("branch") != "ECE":
            continue
        d["scores"] = {k: (None if v is None else max(5, v - ECE_BEHIND)) for k, v in d["scores"].items()}
        d["overall"] = _overall(d["scores"])


# the featured student's skills 8 weeks ago and today: course and practice first, readiness follows
FEATURED_FROM = {"aptitude": 46, "coding": 38, "sql": 30, "resume": 55, "interview": 40}
FEATURED_TO = {"aptitude": 78, "coding": 76, "sql": 84, "resume": 82, "interview": 68}


def _featured(docs: Docs, by_user: dict[str, dict[str, Any]], rng: random.Random) -> None:
    m = by_user.get(FEATURED_ID)
    if not m:
        return
    # in good standing with the college: approved, sharing, open to recruiters, a resume marked ready
    m.update(approval="approved", recruiter_opt_in=True, review_status="ready", review_note="")
    if not any(r["user_id"] == FEATURED_ID for r in docs[RESUMES]):
        from app.orgs import demo

        u = next(u for u in docs[USERS] if u["_id"] == FEATURED_ID)
        t = now()
        docs[RESUMES].append({"key": f"demo-r-{FEATURED_ID}", "user_id": FEATURED_ID, "name": "Placement resume",
                              "active": True, "pages": 1, "data": demo._resume(rng, u["name"], "CSE", u["email"], 3),
                              "created_at": t - timedelta(days=50), "updated_at": t - timedelta(days=2),
                              "demo": True})  # fmt: skip
        m["resume_id"] = f"demo-r-{FEATURED_ID}"
    for d in docs[READINESS_DAYS]:
        if d["user_id"] != FEATURED_ID:
            continue
        back = (now().astimezone(IST).date() - datetime.fromisoformat(d["day"]).date()).days
        f = max(0.0, min(1.0, 1 - back / DAYS))
        d["scores"] = {k: round(FEATURED_FROM[k] + (FEATURED_TO[k] - FEATURED_FROM[k]) * f) for k in FEATURED_FROM}
        d["overall"] = _overall(d["scores"])


def _today_overall(docs: Docs) -> dict[str, int | None]:
    """{uid: Overall readiness on the latest seeded day}."""
    latest: dict[str, dict[str, Any]] = {}
    for d in docs[READINESS_DAYS]:
        if d["user_id"] not in latest or d["day"] > latest[d["user_id"]]["day"]:
            latest[d["user_id"]] = d
    return {u: d.get("overall") for u, d in latest.items()}


def _level(score: int | None) -> float:
    """How busy a student is, 0.1 (no score yet) to 1 (placement ready)."""
    return 0.1 if score is None else max(0.15, min(1.0, score / 85))


# ---------- practice days, and the snapshots' points from them ----------


def _practice(docs: Docs, members: list[dict[str, Any]], overall: dict[str, int | None], rng: random.Random) -> None:
    from app.seek import points_rules as P

    t = now()
    today = P.ist_day(t)
    rows_by: dict[str, dict[str, dict[str, Any]]] = {}
    for m in members:
        uid = m["user_id"]
        lv = 0.9 if uid == FEATURED_ID else _level(overall.get(uid))
        rows: dict[str, dict[str, Any]] = {}
        for back in range(DAYS):
            ramp = 1 - back / DAYS if uid == FEATURED_ID else 0.6 + 0.4 * (1 - back / DAYS)  # busier lately
            if rng.random() > 0.08 + 0.72 * lv * ramp:
                continue
            day = P.shift(today, -back)
            n_src = rng.randint(1, 3)
            srcs = rng.sample(SOURCES, n_src)
            n = {s: rng.randint(1, 4) for s in srcs}
            p = {s: n[s] * rng.choice((2, 5, 10, 10, 20)) for s in srcs}
            total = min(P.CAP, sum(p.values()))
            at = datetime.combine(datetime.fromisoformat(day).date(), dtime(18, 0), IST)
            rows[day] = {"_id": f"{uid}:{day}", "user_id": uid, "day": day, "points": total,
                         "count": sum(n.values()), "n": n, "p": p, "updated_at": at, "demo": True}  # fmt: skip
        rows_by[uid] = rows
        docs[POINTS_DAYS].extend(rows.values())
    # the readiness snapshots' points, week points and streak: from the same days (what the college sees matches)
    for d in docs[READINESS_DAYS]:
        rows = {k: v for k, v in rows_by.get(d["user_id"], {}).items() if k <= d["day"]}
        st = P.stats(rows, d["day"])
        d["points"] = {"total": st["total"], "week": st["week"]}
        d["streak"] = st["currentStreak"]
        src: dict[str, int] = {}
        for r in rows.values():
            for s, v in r["p"].items():
                src[s] = src.get(s, 0) + v
        d["sources"] = dict(sorted(src.items(), key=lambda kv: -kv[1]))


def _course(docs: Docs, members: list[dict[str, Any]], overall: dict[str, int | None], rng: random.Random) -> None:
    """nm7's SQL course: lessons done in order over the 8 weeks (SCF-3: with every part really done)."""
    from app.lessons import catalog as C
    from app.lessons import finished as F

    lessons = C.LESSONS[COURSE]
    t = now()
    for m in members:
        uid = m["user_id"]
        n = 26 if uid == FEATURED_ID else int(len(lessons) * 0.45 * _level(overall.get(uid)) * rng.uniform(0.3, 1.0))
        for i, lesson in enumerate(lessons[:n]):
            at = t - timedelta(days=DAYS - 2 - (DAYS - 4) * i // max(1, n), hours=rng.randint(0, 6))
            docs[LESSON_PROGRESS].append({"_id": f"{uid}:{lesson}", "user_id": uid, "course": COURSE, "lesson": lesson,
                                          "done_at": at, "tries": rng.randint(0, 3), "created_at": at, "updated_at": at,
                                          "demo": True})  # fmt: skip
            docs[LESSON_STEPS].append({**F.all_parts_record(uid, lesson, at), "demo": True})


# ---------- Test hall: one finished TCS NQT-style mock ----------

TEST_SECTIONS = (
    {"key": "quant", "count": 10, "level": "mixed"},
    {"key": "logical", "count": 10, "level": "mixed"},
    {"key": "verbal", "count": 10, "level": "mixed"},
    {"key": "coding", "count": 2, "level": "easy"},
)


def _pools() -> dict[str, list[dict[str, Any]]]:
    """nm7's own coding problems only (the code playground's practice set): never contest problems."""
    from app.playground import problems as PG

    return {"coding": [{"id": f"pg:{p['id']}", "level": p["level"]} for p in PG.PROBLEMS], "sql": []}


def test_doc() -> dict[str, Any]:
    """The test as the college set it up (dates relative to today: it ran 6 days ago and is closed)."""
    t = now()
    day = t.astimezone(IST).date() - timedelta(days=6)
    open_at = datetime.combine(day, dtime(10, 0), IST)
    return {"_id": TEST_ID, "org_id": ORG_ID, "name": TEST_NAME, "group_ids": None, "batch": 2027, "dept": "",
            "open_at": open_at, "close_at": open_at + timedelta(hours=3), "minutes": 90,
            "sections": [dict(s) for s in TEST_SECTIONS],
            "rules": {"fullscreen": True, "tab_limit": 3, "shuffle": True, "block_copy": True, "show_score": False,
                      "one_attempt": True},
            "cutoff": 60, "status": "published", "seed": "demo-tcs-nqt-2027", "invited": 0,
            "emailed": {"sent": 0, "failed": 0, "skipped": 0, "overLimit": 0}, "scores_shared": True,
            "scores_shared_at": open_at + timedelta(days=1), "published_at": open_at - timedelta(days=3),
            "published_by": None, "created_by": None, "created_at": open_at - timedelta(days=4),
            "updated_at": open_at - timedelta(days=3), "demo": True}  # fmt: skip


def _test_hall(docs: Docs, members: list[dict[str, Any]], overall: dict[str, int | None], rng: random.Random) -> None:
    from app.college import testhall_rules as R
    from app.seek.mock import engine as E

    bank, pools = E.bank(), _pools()
    t = test_doc()
    people = [m for m in members if m["approval"] == "approved"]
    t["invited"] = len(people)
    t["emailed"]["skipped"] = len(people)  # demo people are never emailed
    docs[TEST_HALL_TESTS].append(t)
    for i, m in enumerate(people):
        uid = m["user_id"]
        base = {"_id": f"{TEST_ID}:{uid}", "test_id": TEST_ID, "org_id": ORG_ID, "user_id": uid,
                "membership_id": m["_id"], "group_id": m["group_id"], "extra_minutes": 0, "honesty": {},
                "created_at": t["published_at"], "demo": True}  # fmt: skip
        if i % 11 == 7:  # a few never started
            docs[TEST_HALL_ATTEMPTS].append({**base, "status": "invited"})
            continue
        sc = overall.get(uid)
        acc = 0.85 if uid == FEATURED_ID else max(0.25, min(0.9, (sc if sc is not None else 35) / 100 + 0.05))
        paper = R.build_paper(t, uid, bank, pools)
        answers: dict[str, int] = {}
        code: dict[str, dict[str, Any]] = {}
        for si, sec in enumerate(paper):
            for qi, item in enumerate(sec["items"]):
                k = f"{si}:{qi}"
                if sec["kind"] == "mcq":
                    if rng.random() < 0.06:
                        continue  # left blank
                    right = item["perm"].index(bank["byId"][item["q"]]["answer"])
                    wrong = [j for j in range(len(item["perm"])) if j != right]
                    answers[k] = right if rng.random() < acc else rng.choice(wrong)
                elif rng.random() < 0.3 + acc * 0.6:
                    total = 5
                    passed = min(total, max(0, round(total * acc + rng.uniform(-1.5, 1.5))))
                    code[k] = {"language": "python", "code": "# demo answer (made up)", "passed": passed,
                               "total": total, "at": t["open_at"]}  # fmt: skip
        started = t["open_at"] + timedelta(minutes=rng.randint(0, 40))
        used = timedelta(minutes=rng.randint(55, 90))
        tabs = rng.choices((0, 0, 0, 1, 2, 4), k=1)[0]
        a = {**base, "status": "submitted", "paper": paper, "answers": answers, "code": code, "started_at": started,
             "deadline": started + timedelta(minutes=t["minutes"]), "finished_at": started + used,
             "submitted_by": "time" if used >= timedelta(minutes=90) else "student", "agreed_at": started,
             "honesty": {"tab": tabs, "fullscreen": 1 if tabs > 2 else 0, "copy": 0, "paste": 0}}  # fmt: skip
        a["result"] = R.grade(a, bank)
        docs[TEST_HALL_ATTEMPTS].append(a)


# ---------- the hiring drive ----------


def _hiring_drive(docs: Docs, members: list[dict[str, Any]], overall: dict[str, int | None], rng: random.Random
                  ) -> None:  # fmt: skip
    import secrets

    from app.core.security import keyed_hash

    t = now()
    today = t.astimezone(IST).date()
    post = {"role": DRIVE_ROLE, "salary_lpa": 4.5, "salary_max_lpa": 6.0, "city": "Demo City", "batch": 2027,
            "departments": ["CSE", "ECE"], "min_readiness": 45, "drive_date": (today + timedelta(days=9)).isoformat(),
            "about": ABOUT}  # fmt: skip
    ok = [
        m for m in members if m["approval"] == "approved" and (overall.get(m["user_id"]) or 0) >= post["min_readiness"]
    ]
    ok.sort(key=lambda m: (m["user_id"] != FEATURED_ID, -(overall.get(m["user_id"]) or 0), m["user_id"]))
    # the funnel: most opt in, the college shares them, the company moves them along
    stages = ["offered", "offered", "interviewed", "interviewed", "shortlisted", "shortlisted", "shortlisted",
              "not_selected", "none", "none"]  # fmt: skip
    rows, offers, first_round = [], [], []
    for i, m in enumerate(ok):
        uid = m["user_id"]
        if i == len(ok) - 1 and len(ok) > 3:
            continue  # eligible, hasn't opted in yet
        shared = i < len(stages) + 1
        stage = stages[i] if i < len(stages) else "none"
        opted = t - timedelta(days=rng.randint(4, 8))
        row = {"_id": f"{DRIVE_ID}:{uid}", "drive_id": DRIVE_ID, "org_id": ORG_ID, "user_id": uid,
               "cid": f"demo{i:03d}{rng.getrandbits(32):08x}", "stage": stage if shared else "none", "opted_in": True,
               "opted_at": opted, "withdrawn_at": None, "membership_id": m["_id"], "group_id": m["group_id"],
               "shared_at": opted + timedelta(days=1) if shared else None, "stage_at": t - timedelta(days=1),
               "ends_at": datetime.combine(today + timedelta(days=9), dtime(), IST), "created_at": opted,
               "demo": True}  # fmt: skip
        if shared and stage == "offered":
            oid = f"demo-drive-offer-{i}"
            row["offer_id"] = oid
            offers.append({"_id": oid, "org_id": ORG_ID, "membership_id": m["_id"], "user_id": uid,
                           "group_id": m["group_id"], "company": COMPANY, "role": DRIVE_ROLE, "ctc_lpa": 5.2,
                           "type": "full_time", "offer_date": (today - timedelta(days=1)).isoformat(),
                           "status": "offered", "source": "hiring_drive", "drive_id": DRIVE_ID,
                           "created_by": "recruiter:demo", "created_at": t, "updated_at": t, "demo": True})  # fmt: skip
        if shared:
            first_round.append(m["_id"])
        rows.append(row)
    docs[HIRING_DRIVE_STUDENTS].extend(rows)
    docs[OFFERS].extend(offers)
    email = "recruiter@demo.nm7.invalid"
    docs[HIRING_DRIVES].append(
        {"_id": DRIVE_ID, "org_id": ORG_ID, "company": COMPANY, "role": DRIVE_ROLE, "contact_name": "Demo Recruiter",
         "contact_email": email, "contact_email_lc": email,
         "token_hash": keyed_hash("hiring-drive", secrets.token_urlsafe(32)),  # nobody holds the link
         "invite_expires_at": t + timedelta(days=5), "status": "posted", "post": post,
         "posted_at": t - timedelta(days=10), "posted_by": None,
         "rounds": [{"id": "demo-round-1", "name": "Online test", "date": (today - timedelta(days=3)).isoformat(),
                     "time": "10:00", "place": "Lab 1 (demo)", "membership_ids": first_round, "by": None,
                     "at": t - timedelta(days=5), "sent": 0}],
         "shared_at": t - timedelta(days=6), "ends_at": datetime.combine(today + timedelta(days=9), dtime(), IST),
         "created_by": None, "created_at": t - timedelta(days=12), "updated_at": t, "demo": True}
    )  # fmt: skip
