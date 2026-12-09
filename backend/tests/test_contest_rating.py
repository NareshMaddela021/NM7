"""Contest rating, badges and the past-contests record (C3) with no database (runs with `pytest --noconftest`): the
Elo maths (start 1200, pairwise expected scores, K shrinking with contests taken), a finalisation that never applies
twice, disqualified entries and deleted accounts left out, unrated kinds skipped, each badge rule (the 4-week streak
over IST weeks included), the Job Profile switch off by default, the archive rows and the DPDP export / erase. The
loading code runs on the small in-memory stand-in for MongoDB (tests/points_fakedb.py). Fake people and data only."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from app.contests import badges as BG
from app.contests import kinds as K
from app.contests import rating as RT
from app.contests import record as REC
from app.core.db import (
    CONTEST_BADGES,
    CONTEST_ENTRIES,
    CONTEST_RATING_HISTORY,
    CONTEST_RATINGS,
    CONTESTS,
    JOB_PROFILES,
    USERS,
)
from app.core.time import IST
from app.profile.router import Privacy
from app.profile.service import privacy_of
from app.trust import retention as R
from tests import points_fakedb as F


def _match(doc, q):
    """points_fakedb's matcher plus $ne (all this module needs on top)."""
    plain = {}
    for k, want in q.items():
        if isinstance(want, dict) and "$ne" in want:
            if F._get(doc, k) == want["$ne"]:
                return False
            rest = {op: v for op, v in want.items() if op != "$ne"}
            if rest:
                plain[k] = rest
        else:
            plain[k] = want
    return _base_match(doc, plain)


_base_match = F._match


class Coll(F.Coll):
    async def delete_many(self, q):
        gone = [k for k, d in self.docs.items() if _match(d, q)]
        for k in gone:
            del self.docs[k]
        return type("R", (), {"deleted_count": len(gone)})()


class DB(F.FakeDB):
    def __getitem__(self, name):
        return self.colls.setdefault(name, Coll())


@pytest.fixture(autouse=True)
def _ne(monkeypatch):
    monkeypatch.setattr(F, "_match", _match)


def run(x):
    return asyncio.run(x)


def ist(y, m, d, hh=20, mm=0) -> datetime:
    return datetime(y, m, d, hh, mm, tzinfo=IST).astimezone(UTC)


SUNDAYS = [ist(2026, 11, 15), ist(2026, 11, 22), ist(2026, 11, 29), ist(2026, 12, 6), ist(2026, 12, 13)]


def contest(cid, start, kind="coding", status="final", **kw):
    return {"_id": cid, "kind": kind, "title": f"Fake contest {cid}", "start_at": start,
            "end_at": start + timedelta(minutes=90), "status": status, **kw}  # fmt: skip


def entry(cid, uid, score, time_=0, solved=None, dq=False):
    solved = solved if solved is not None else (1 if score else 0)
    return {"_id": f"{cid}:{uid}", "contest_id": cid, "user_id": uid, "score": score, "time": time_, "solved": solved,
            "submits": 1, "disqualified": dq}  # fmt: skip


def seed(db, c, rows, users=None):
    db[CONTESTS].docs[c["_id"]] = c
    for r in rows:
        db[CONTEST_ENTRIES].docs[r["_id"]] = r
        uid = r["user_id"]
        if uid not in db[USERS].docs:
            db[USERS].docs[uid] = {"_id": uid, "name": f"Fake Student {uid}", "role": "customer"}
    for u in users or []:
        db[USERS].docs[u["_id"]] = u


# ---------- the maths ----------


def test_start_k_factor_and_expected_scores():
    assert RT.START == 1200
    assert [RT.k_factor(n) for n in (0, 4, 5, 14, 15, 29, 30, 200)] == [40, 40, 32, 32, 24, 24, 16, 16]
    assert RT.win_chance(1200, 1200) == pytest.approx(0.5)
    assert RT.win_chance(1600, 1200) == pytest.approx(1 / (1 + 10**-1))  # 400 points ahead: about 0.909
    # against one equal and one 400 points better person
    assert RT.expected(1200, [1200, 1200, 1600]) == pytest.approx((0.5 + 1 / 11) / 2)
    assert RT.actual(1, [1, 2, 3]) == 1.0 and RT.actual(3, [1, 2, 3]) == 0.0
    assert RT.actual(2, [1, 2, 2, 4]) == pytest.approx((1 + 0.5) / 3)  # one below, one sharing the rank


def test_plan_new_people_start_at_1200_and_sum_to_zero_for_equal_k():
    seats = [RT.Seat("a", 1), RT.Seat("b", 2), RT.Seat("c", 3), RT.Seat("d", 4)]
    ch = RT.plan(seats)
    assert {u: c.before for u, c in ch.items()} == dict.fromkeys("abcd", 1200)
    # K 40, E = 0.5 for everyone: S - E = 0.5, 1/6, -1/6, -0.5
    assert [ch[u].delta for u in "abcd"] == [20, 7, -7, -20]
    assert ch["a"].after == 1220 and sum(c.delta for c in ch.values()) == 0
    assert RT.plan([RT.Seat("solo", 1)]) == {}  # one person: nothing changes


def test_plan_k_shrinks_and_the_favourite_gains_less():
    fresh = RT.plan([RT.Seat("a", 1, 1200, 0), RT.Seat("b", 2, 1200, 0)])
    old = RT.plan([RT.Seat("a", 1, 1200, 40), RT.Seat("b", 2, 1200, 40)])
    assert fresh["a"].delta == 20 and old["a"].delta == 8  # K 40 vs K 16
    fav = RT.plan([RT.Seat("a", 1, 1600, 40), RT.Seat("b", 2, 1200, 40)])
    assert 0 < fav["a"].delta < 8 and fav["b"].delta < 0
    upset = RT.plan([RT.Seat("a", 2, 1600, 40), RT.Seat("b", 1, 1200, 40)])
    assert upset["b"].delta > 8  # beating a much higher rating is worth more


def test_plan_is_deterministic_and_has_a_floor():
    seats = [RT.Seat(f"u{i}", i % 5 + 1, 1000 + 37 * i, i) for i in range(30)]
    assert RT.plan(seats) == RT.plan(list(reversed(seats)))
    low = RT.plan([RT.Seat("a", 1, 2400, 0), RT.Seat("b", 2, RT.FLOOR, 0)])
    assert low["b"].after == RT.FLOOR
    assert RT.round_half_away(2.5) == 3 and RT.round_half_away(-2.5) == -3


def test_rated_kinds():
    """Kind.rated (C1: extra["rated"], default True), and only public contests: never college / org ones."""
    assert RT.is_rated(K.get("coding")) is True and K.get("coding").rated is True
    assert RT.is_rated(K.Kind("sql", "SQL Challenge", "sql", "solved_time")) is True  # rated unless it says not
    assert RT.is_rated(K.Kind("beginner", "Beginner", "basics", "solved_time", extra={"rated": False})) is False
    assert RT.is_rated(K.get("coding"), {"kind": "coding"}) is True
    assert RT.is_rated(K.get("coding"), {"kind": "coding", "rated": False}) is False  # made unrated by hand
    assert RT.is_rated(K.get("coding"), {"kind": "coding", "org_id": "org1"}) is False  # an org contest
    K.register(K.Kind("college", "College contest", "coding", "solved_time", audience="college"))
    try:
        assert RT.is_rated(K.get("college"), {"kind": "college"}) is False  # not public, whatever Kind.rated says
    finally:
        K.KINDS.pop("college", None)
    assert RT.is_rated(None) is False


# ---------- finalisation ----------


def test_on_final_rates_once_and_never_twice():
    db = DB()
    c = contest("coding-2026-12-13", SUNDAYS[4])
    seed(db, c, [entry(c["_id"], "a", 19, 100), entry(c["_id"], "b", 7, 50), entry(c["_id"], "c", 3, 10),
                 entry(c["_id"], "d", 0)])  # fmt: skip
    out = run(RT.on_final(db, c))
    assert out["rated"] == 4 and out["changed"] == 4 and out["skipped"] is None
    after = {u: d["rating"] for u, d in db[CONTEST_RATINGS].docs.items()}
    assert after == {"a": 1220, "b": 1207, "c": 1193, "d": 1180}
    assert all(d["contests"] == 1 for d in db[CONTEST_RATINGS].docs.values())
    assert db[CONTESTS].docs[c["_id"]]["rating"]["at"]
    # again, with the stale dict and with the stored one: nothing moves
    assert run(RT.on_final(db, c))["changed"] == 0
    assert run(RT.on_final(db, c["_id"]))["skipped"] == "done"
    assert run(RT.rate(db, c))["changed"] == 0  # even rate() itself, past the marker: compare-and-set holds
    assert {u: d["rating"] for u, d in db[CONTEST_RATINGS].docs.items()} == after
    assert len(db[CONTEST_RATING_HISTORY].docs) == 4
    h = db[CONTEST_RATING_HISTORY].docs[f"{c['_id']}:a"]
    assert (h["before"], h["after"], h["delta"], h["rank"], h["total"], h["k"]) == (1200, 1220, 20, 1, 4, 40)


def test_a_crash_half_way_is_finished_without_double_applying():
    db = DB()
    c = contest("coding-2026-12-13", SUNDAYS[4])
    seed(db, c, [entry(c["_id"], u, s) for u, s in (("a", 9), ("b", 5), ("c", 1))])
    run(RT.rate(db, c))  # rated, but the contest marker never written (as if the process stopped)
    db[CONTEST_RATINGS].docs["b"]["rating"] = 1200  # and say b's move was lost too
    db[CONTEST_RATINGS].docs["b"]["contests"] = 0
    run(RT.on_final(db, c))
    assert db[CONTEST_RATINGS].docs["a"]["contests"] == 1 and db[CONTEST_RATINGS].docs["b"]["contests"] == 1
    assert db[CONTEST_RATINGS].docs["b"]["rating"] == db[CONTEST_RATING_HISTORY].docs[f"{c['_id']}:b"]["after"]


def test_second_contest_builds_on_the_first():
    db = DB()
    c1, c2 = contest("c1", SUNDAYS[3]), contest("c2", SUNDAYS[4])
    seed(db, c1, [entry("c1", "a", 9), entry("c1", "b", 1)])
    seed(db, c2, [entry("c2", "a", 1), entry("c2", "b", 9), entry("c2", "n", 0)])
    assert run(RT.catch_up(db)) == 2
    h = db[CONTEST_RATING_HISTORY].docs
    assert h["c2:a"]["before"] == h["c1:a"]["after"] == 1220 and h["c2:a"]["contests_before"] == 1
    assert h["c2:n"]["before"] == 1200
    assert db[CONTEST_RATINGS].docs["a"]["contests"] == 2 and db[CONTEST_RATINGS].docs["a"]["best"] == 1220
    assert run(RT.catch_up(db)) == 0


def test_disqualified_and_deleted_accounts_left_out():
    db = DB()
    c = contest("c1", SUNDAYS[4])
    seed(db, c, [entry("c1", "a", 9), entry("c1", "cheat", 19, dq=True), entry("c1", "b", 5), entry("c1", "gone", 3)],
         users=[{"_id": "gone", "name": "Fake Gone", "role": "customer", "deleted_at": SUNDAYS[4]}])  # fmt: skip
    out = run(RT.on_final(db, c))
    assert out["rated"] == 2
    assert set(db[CONTEST_RATINGS].docs) == {"a", "b"}
    assert db[CONTEST_RATING_HISTORY].docs["c1:a"]["rank"] == 1  # the disqualified 19 points did not push a down
    assert db[CONTEST_RATING_HISTORY].docs["c1:a"]["total"] == 2


def test_unrated_kinds_and_unfinished_contests_skipped():
    db = DB()
    K.register(K.Kind("practice-x", "Fake unrated contest", "coding", "solved_time", extra={"rated": False}))
    try:
        c = contest("b1", SUNDAYS[4], kind="practice-x")
        seed(db, c, [entry("b1", "a", 9), entry("b1", "b", 5)])
        out = run(RT.on_final(db, c))
        assert out["skipped"] == "unrated" and not db[CONTEST_RATINGS].docs
        assert db[CONTESTS].docs["b1"]["rating"]["rated"] is False  # marked, so catch_up leaves it
        assert run(RT.catch_up(db)) == 0
    finally:
        K.KINDS.pop("practice-x", None)
    live = contest("c9", SUNDAYS[4], status="published")
    seed(db, live, [entry("c9", "a", 9), entry("c9", "b", 5)])
    assert run(RT.on_final(db, live))["skipped"] == "not_final" and not db[CONTEST_RATINGS].docs
    hand = contest("c8", SUNDAYS[4], rated=False)
    seed(db, hand, [entry("c8", "a", 9), entry("c8", "b", 5)])
    assert run(RT.on_final(db, hand))["skipped"] == "unrated"


def test_non_public_contests_ignored_everywhere():
    """College / org contests and audiences other than "everyone": no rating, no badges, no streak week, no archive."""
    db = DB()
    K.register(K.Kind("beginner-x", "Fake beginner contest", "coding", "solved_time", audience="beginner"))
    try:
        org = contest("org1", SUNDAYS[4], org_id="college-1")
        beg = contest("beg1", SUNDAYS[4] + timedelta(hours=1), kind="beginner-x")
        rows = [entry(cid, u, s) for cid in ("org1", "beg1") for u, s in (("a", 9), ("b", 5), ("c", 1))]
        seed(db, org, [r for r in rows if r["contest_id"] == "org1"])
        seed(db, beg, [r for r in rows if r["contest_id"] == "beg1"])
        assert run(RT.on_final(db, org))["skipped"] == "not_public"
        assert run(RT.on_final(db, beg))["skipped"] == "not_public"
        assert run(RT.catch_up(db)) == 0
        assert not db[CONTEST_RATINGS].docs and not db[CONTEST_RATING_HISTORY].docs and not db[CONTEST_BADGES].docs
        assert "rating" not in db[CONTESTS].docs["org1"]  # not even marked
        assert run(REC.past(db, "a")) == ([], False)
        # an earlier org contest never makes a public one wait
        pub = contest("pub1", SUNDAYS[4] + timedelta(days=1))
        seed(db, pub, [entry("pub1", "a", 9), entry("pub1", "b", 5)])
        assert run(RT.on_final(db, pub))["skipped"] is None
        assert [r["id"] for r in run(REC.past(db, "a"))[0]] == ["pub1"]
    finally:
        K.KINDS.pop("beginner-x", None)


def test_a_later_contest_waits_for_an_earlier_one():
    db = DB()
    c1, c2 = contest("c1", SUNDAYS[3]), contest("c2", SUNDAYS[4])
    seed(db, c1, [entry("c1", "a", 9), entry("c1", "b", 5)])
    seed(db, c2, [entry("c2", "a", 9), entry("c2", "b", 5)])
    assert run(RT.on_final(db, c2))["skipped"] == "waiting" and not db[CONTEST_RATINGS].docs
    assert run(RT.catch_up(db)) == 2
    assert db[CONTEST_RATING_HISTORY].docs["c2:a"]["contests_before"] == 1


# ---------- badges ----------


def test_top_badge_rules():
    assert BG.top_badges(1, 9, 10) == []  # fewer than 10 ranked: no Top 10%
    assert BG.top_badges(1, 10, 10) == ["top10"]
    assert BG.top_badges(2, 10, 10) == []  # ceil(10 / 10) = 1
    assert BG.top_badges(11, 101, 3) == ["top10", "top100"]  # ceil(101 / 10) = 11
    assert BG.top_badges(100, 101, 3) == ["top100"] and BG.top_badges(101, 101, 3) == []
    assert BG.top_badges(5, 100, 3) == ["top10"]  # 100 ranked: everyone would be "top 100"
    assert BG.top_badges(1, 500, 0) == []  # nothing solved: no badge


def test_badges_given_once_per_contest():
    db = DB()
    c = contest("c1", SUNDAYS[4])
    seed(db, c, [entry("c1", f"u{i:03}", 200 - i, i) for i in range(120)] + [entry("c1", "x", 999, dq=True)])
    n = run(RT.on_final(db, c))["badges"]
    keys = sorted((b["user_id"], b["key"]) for b in db[CONTEST_BADGES].docs.values())
    assert ("u000", "top10") in keys and ("u011", "top10") in keys and ("u012", "top10") not in keys  # ceil(120/10)
    assert ("u099", "top100") in keys and ("u100", "top100") not in keys
    assert not any(u == "x" for u, _ in keys)
    assert n == 12 + 100
    db[CONTESTS].docs["c1"].pop("rating")
    assert run(RT.on_final(db, "c1"))["badges"] == 0


def test_ist_weeks():
    assert BG.week_of(ist(2026, 12, 13, 20)) == "2026-12-07"  # Sunday 8 pm IST: the week from Monday 7 Dec
    assert BG.week_of(ist(2026, 12, 13, 23, 59)) == "2026-12-07"  # still Sunday in India (18:29 UTC)
    assert BG.week_of(ist(2026, 12, 14, 0, 30)) == "2026-12-14"  # Monday 00:30 IST is Sunday 19:00 UTC
    assert ist(2026, 12, 14, 0, 30).weekday() == 6  # (the UTC day would still say Sunday)
    assert BG.streak_reached({"2026-12-07", "2026-11-30", "2026-11-23", "2026-11-16"}, "2026-12-07")
    assert not BG.streak_reached({"2026-12-07", "2026-11-30", "2026-11-16"}, "2026-12-07")  # a missed week
    assert not BG.streak_reached({"2026-12-07", "2026-11-30", "2026-11-23", "2026-11-16", "2026-11-09"}, "2026-12-07")


def _weeks(db, who: dict[str, list[int]]):
    """Weekly coding contests on SUNDAYS[i], finalised in order; who: uid -> the weeks they took part in."""
    for i, start in enumerate(SUNDAYS):
        c = contest(f"w{i}", start)
        rows = [entry(c["_id"], u, 5) for u, ws in who.items() if i in ws]
        rows.append(entry(c["_id"], "filler", 1))
        seed(db, c, rows)
        run(RT.on_final(db, c))


def test_four_week_streak_across_ist_weeks():
    db = DB()
    _weeks(db, {"four": [0, 1, 2, 3], "gap": [0, 1, 3, 4], "five": [0, 1, 2, 3, 4], "late": [1, 2, 3, 4]})
    got = sorted((b["user_id"], b["contest_id"]) for b in db[CONTEST_BADGES].docs.values() if b["key"] == "streak4")
    assert ("four", "w3") in got and ("five", "w3") in got and ("late", "w4") in got
    assert not any(u == "gap" for u, _ in got)
    assert ("five", "w4") not in got  # one run gives it once
    assert ("filler", "w3") in got  # took part every week too


def test_streak_needs_a_clean_coding_entry_each_week():
    db = DB()
    for i, start in enumerate(SUNDAYS[:4]):
        c = contest(f"w{i}", start)
        seed(db, c, [entry(c["_id"], "s", 5, dq=(i == 1)), entry(c["_id"], "t", 5)])
    for i in range(4):
        run(RT.on_final(db, f"w{i}"))
    got = {b["user_id"] for b in db[CONTEST_BADGES].docs.values() if b["key"] == "streak4"}
    assert got == {"t"}  # s was disqualified in week 2
    # a Monday 00:30 IST contest belongs to the next IST week, so a Sunday 20:00 one and it do not make two weeks
    db2 = DB()
    starts = [ist(2026, 11, 22), ist(2026, 11, 29), ist(2026, 11, 30, 0, 30), ist(2026, 12, 6)]
    for i, start in enumerate(starts):
        seed(db2, contest(f"m{i}", start), [entry(f"m{i}", "z", 5), entry(f"m{i}", "y", 1)])
        run(RT.on_final(db2, f"m{i}"))
    assert not any(b["key"] == "streak4" for b in db2[CONTEST_BADGES].docs.values())  # 3 IST weeks only


# ---------- the Job Profile switch ----------


def test_job_profile_switch_off_by_default():
    assert privacy_of(None)["contest_rating"] is False
    assert privacy_of({"privacy": {"basics_cert": True}})["contest_rating"] is False
    assert privacy_of({"privacy": {"contest_rating": True}})["contest_rating"] is True
    assert Privacy().contest_rating is False
    assert Privacy(**{"contestRating": True}).model_dump()["contest_rating"] is True


def test_job_profile_view_only_after_a_rated_contest():
    db = DB()
    assert run(REC.job_profile(db, "a")) is None
    c = contest("c1", SUNDAYS[4])
    seed(db, c, [entry("c1", "a", 9), entry("c1", "b", 5)])
    run(RT.on_final(db, c))
    view = run(REC.job_profile(db, "a"))
    assert view == {"rating": 1220, "contests": 1, "best": 1220, "badges": {"top10": 0, "top100": 0, "streak4": 0}}
    assert run(REC.shown_on_job_profile(db, "a")) is False
    db[JOB_PROFILES].docs["a"] = {"_id": "a", "privacy": {"contest_rating": True}}
    assert run(REC.shown_on_job_profile(db, "a")) is True


# ---------- the archive ----------


def test_archive_rows_with_my_rank_change_and_badges():
    db = DB()
    _weeks(db, {"me": [0, 1, 2, 3]})
    db[CONTESTS].docs["future"] = contest("future", SUNDAYS[4] + timedelta(days=7), status="published")
    rows, more = run(REC.past(db, "me", limit=3))
    assert more is True and [r["id"] for r in rows] == ["w4", "w3", "w2"]  # final only, newest first
    w4, w3 = rows[0], rows[1]
    assert w4["mine"] is None and w4["label"] == "Weekly Coding Contest" and w4["rated"] is True
    assert w3["mine"]["rank"] == 1 and w3["mine"]["total"] == 2 and w3["mine"]["delta"] > 0
    assert w3["mine"]["badges"] == ["streak4"] and w3["mine"]["after"] == db[CONTEST_RATINGS].docs["me"]["rating"]
    older, more2 = run(REC.past(db, "me", limit=3, before=SUNDAYS[2]))
    assert [r["id"] for r in older] == ["w1", "w0"] and more2 is False


def test_archive_disqualified_row_has_no_rank():
    db = DB()
    c = contest("c1", SUNDAYS[4])
    seed(db, c, [entry("c1", "me", 9, dq=True), entry("c1", "b", 5), entry("c1", "c", 1)])
    run(RT.on_final(db, c))
    (row,), _ = run(REC.past(db, "me"))
    assert row["mine"]["rank"] is None and row["mine"]["disqualified"] is True and row["mine"]["delta"] is None
    assert "me" not in db[CONTEST_RATINGS].docs


# ---------- DPDP ----------


def test_retention_export_and_erase():
    for key in ("contest_ratings", "contest_rating_history", "contest_badges"):
        assert key in R.TYPES and R.TYPES[key].days == 1095
    assert R.TYPES["contest_ratings"].user_field == "_id"
    db = DB()
    _weeks(db, {"me": [0, 1, 2, 3]})
    out = run(REC.export(db, "me"))
    assert out["rating"]["contests"] == 4 and len(out["history"]) == 4 and len(out["badges"]) == 1
    assert out["showOnJobProfile"] is False and "user_id" not in out["history"][0]
    gone = run(REC.erase(db, "me"))
    assert gone == {"contest_ratings": 1, "contest_rating_history": 4, "contest_badges": 1}
    assert run(REC.export(db, "me"))["rating"] is None
    assert db[CONTEST_RATINGS].docs["filler"]  # nobody else's rows


def test_rating_waits_for_the_copy_check_review():
    from app.core.db import CONTEST_FLAGS

    db = DB()
    c1, c2 = contest("c1", SUNDAYS[3]), contest("c2", SUNDAYS[4])
    seed(db, c1, [entry("c1", "a", 9), entry("c1", "b", 5), entry("c1", "x", 7)])
    seed(db, c2, [entry("c2", "a", 9), entry("c2", "b", 5)])
    db[CONTEST_FLAGS].docs["f1"] = {"_id": "f1", "contest_id": "c1", "users": ["b", "x"], "state": "open"}
    assert run(RT.on_final(db, c1))["skipped"] == "under_review"
    assert run(RT.catch_up(db)) == 0 and not db[CONTEST_RATINGS].docs  # c2 waits too: the order is kept
    db[CONTEST_FLAGS].docs["f1"]["state"] = "done"  # Admin decided: x disqualified
    db[CONTEST_ENTRIES].docs["c1:x"]["disqualified"] = True
    assert run(RT.catch_up(db)) == 2
    assert "x" not in db[CONTEST_RATINGS].docs and db[CONTEST_RATINGS].docs["a"]["contests"] == 2
