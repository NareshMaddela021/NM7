"""College test hall (PR T; needs MongoDB, runs in CI): set-up with section picking and the live totals, publish
(email only, never WhatsApp / SMS; only consenting students in scope), each student's own paper, the server's timing
(late answers refused, auto-submit at the deadline), one attempt only, tab-switch flags and auto-submit after the
limit, extra time (Activity log), the results ranking, the export rows (formula-safe), sharing scores (each student
sees only their own), consent (students who stop sharing drop out of the college's view), roles (owner and
coordinators manage, viewers only look, other colleges and other kinds of organization 404), readiness, Download my
data and erase. The test sandbox (mock) judges code. Made-up people and data only."""

import inspect
from datetime import timedelta

import pytest

from app.college import readiness as RD
from app.college import reminders as WA
from app.college import testhall as TH
from app.core.db import AUDIT_LOG, MEMBERSHIPS, TEST_HALL_ATTEMPTS, TEST_HALL_EVENTS, TEST_HALL_TESTS, USERS
from app.core.time import IST, now
from app.hire.vetting.trust import data_export
from app.me.erase import erase_account
from app.seek.mock import engine as E
from app.trust.code.providers import same_output
from tests.test_college_drives import students
from tests.test_college_readiness import college
from tests.test_orgs_phase2 import coordinator, second_org

# Field names that would carry an answer. The check looks at keys only: a question's own text may contain the word
# "answer" (the bank picks questions at random), which once made this test fail now and then.
_ANSWER_KEYS = {"answer", "answers", "correct", "correctIndex", "solution", "explain", "explanation"}


def _keys(obj) -> set[str]:
    """Every dict key anywhere inside obj."""
    if isinstance(obj, dict):
        return set(obj) | set().union(*(_keys(v) for v in obj.values()))
    if isinstance(obj, (list, tuple)):
        return set().union(*(_keys(v) for v in obj))
    return set()


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


@pytest.fixture
def no_whatsapp(monkeypatch):
    """Any use of the WhatsApp / SMS reminders path fails the test."""

    def boom(*a, **k):
        raise AssertionError("the WhatsApp / SMS path was used")

    class Gateway:
        available = True

        async def send(self, to, text):
            boom()

    monkeypatch.setattr(WA, "GATEWAY", Gateway())
    monkeypatch.setattr(WA, "wa_link", boom)
    monkeypatch.setattr(WA, "sms_link", boom)


def base(oid):
    return f"/api/org/{oid}/test-hall"


def body(**kw):
    day = (now() + timedelta(days=1)).astimezone(IST).date().isoformat()
    b = {"name": "Mid-term placement test", "day": day, "openTime": "10:00", "closeTime": "13:00", "minutes": 60,
         "sections": [{"key": "quant", "count": 10, "level": "mixed"}, {"key": "verbal", "count": 5, "level": "easy"},
                      {"key": "coding", "count": 1, "level": "easy"}],
         "tabLimit": 3, "shuffle": True, "blockCopy": True, "showScore": False, "cutoff": 50}  # fmt: skip
    return b | kw


async def published(owner, oid, **kw):
    r = await owner.post(base(oid), json=body(**kw))
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    r = await owner.post(f"{base(oid)}/{tid}/publish")
    assert r.status_code == 200, r.text
    return tid, r.json()


async def go_live(db, tid, ago=10, hours=2):
    t = now()
    await db[TEST_HALL_TESTS].update_one(
        {"_id": tid}, {"$set": {"open_at": t - timedelta(minutes=ago), "close_at": t + timedelta(hours=hours)}}
    )


async def move(db, tid, open_h, close_h):
    t = now()
    await db[TEST_HALL_TESTS].update_one(
        {"_id": tid}, {"$set": {"open_at": t + timedelta(hours=open_h), "close_at": t + timedelta(hours=close_h)}}
    )


def ids_of(paper):
    return [q.get("text") or q.get("title") for s in paper for q in s["items"]]


async def answer_all_right(db, c, tid, uid, n=None):
    a = await db[TEST_HALL_ATTEMPTS].find_one({"_id": f"{tid}:{uid}"})
    bank = E.bank()
    k = 0
    for si, sec in enumerate(a["paper"]):
        if sec["kind"] != "mcq":
            continue
        for qi, it in enumerate(sec["items"]):
            if n is not None and k >= n:
                return
            choice = it["perm"].index(bank["byId"][it["q"]]["answer"])
            r = await c.put(f"/api/me/college-tests/{tid}/answers", json={"section": si, "index": qi, "choice": choice})
            assert r.status_code == 200, r.text
            k += 1


async def test_setup_totals_publish_email_only_and_consent(owner, make_client, outbox, db, no_whatsapp):
    org, g, people, uids = await college(owner, make_client, outbox, db)
    oid = org["id"]
    d = (await owner.get(base(oid))).json()
    keys = [s["key"] for s in d["catalog"]]
    assert keys == ["quant", "logical", "verbal", "sql", "coding", "technical", "di"]
    assert d["catalog"][0]["bank"]["easy"] > 10 and d["canManage"] and d["rules"]["tabLimits"] == [3, 5]
    r = await owner.post(base(oid), json=body())
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["totals"] == {"sections": 3, "questions": 16, "minutes": 10 + 5 + 20, "marks": 10 + 5 + 10}
    assert t["phase"] == "draft" and t["rules"]["fullscreen"] and t["rules"]["oneAttempt"]
    # validation: a section twice, a section the bank can't fill at publish, a closed window
    bad = body(sections=[{"key": "quant", "count": 5, "level": "easy"}, {"key": "quant", "count": 5, "level": "hard"}])
    assert (await owner.post(base(oid), json=bad)).status_code == 422
    assert (await owner.post(base(oid), json=body(minutes=500))).status_code == 422
    sql = (await owner.post(base(oid), json=body(sections=[{"key": "sql", "count": 1, "level": "easy"}]))).json()
    r = await owner.post(f"{base(oid)}/{sql['id']}/publish")
    assert r.status_code == 422 and r.json()["error"]["code"] == "bank"  # no finished SQL contest in this database
    # the preview: a sample paper without answers
    pv = (await owner.get(f"{base(oid)}/{t['id']}/preview")).json()
    assert len(pv["paper"]) == 3 and "answer" not in pv["paper"][0]["items"][0]
    assert "hidden" not in pv["paper"][2]["items"][0]
    assert "don't see your answers" in pv["privacy"]
    outbox.sent.clear()
    r = await owner.post(f"{base(oid)}/{t['id']}/publish")
    assert r.status_code == 200, r.text
    p = r.json()
    assert p["invited"] == 2 and p["emailed"]["sent"] == 2  # u0, u1 share; u2 stopped, u3 left, u4 rejected
    mails = [m for m in outbox.sent if "Mid-term placement test" in m.subject]
    assert sorted(m.to for m in mails) == ["s0@example.com", "s1@example.com"]
    assert f"/me/test-hall/{t['id']}" in mails[0].text and "%" not in mails[0].text
    entry = await db[AUDIT_LOG].find_one({"action": "test_hall_publish"})
    assert entry["data"]["students"] == 2 and entry["data"]["channel"] == "email"
    assert await db[AUDIT_LOG].count_documents({"action": "test_hall_create"}) == 2
    assert (await owner.post(f"{base(oid)}/{t['id']}/publish")).status_code == 409
    assert (await owner.put(f"{base(oid)}/{t['id']}", json=body())).status_code == 409
    # Home: from a day before it opens (it opens tomorrow at 10:00 IST: within a day only after 10:00 IST today)
    s0 = people[0][0]
    await move(db, t["id"], 20, 23)
    home = (await s0.get("/api/me/college-tests")).json()["tests"]
    assert [x["id"] for x in home] == [t["id"]] and home[0]["phase"] == "scheduled"
    assert (await s0.post(f"/api/me/college-tests/{t['id']}/start", json={"agree": True})).status_code == 409
    await move(db, t["id"], 25, 28)
    assert (await s0.get("/api/me/college-tests")).json()["tests"] == []
    # students who weren't picked, or who stopped sharing, get 404
    assert (await people[2][0].get(f"/api/me/college-tests/{t['id']}")).status_code == 404
    await db[MEMBERSHIPS].update_one({"_id": people[1][1]}, {"$set": {"consent.given": False}})
    assert (await people[1][0].get(f"/api/me/college-tests/{t['id']}")).status_code == 404


async def test_each_student_own_paper_timing_late_answers_and_one_attempt(owner, make_client, outbox, db):
    org, g, people, uids = await college(owner, make_client, outbox, db)
    oid = org["id"]
    tid, _ = await published(owner, oid)
    await go_live(db, tid)
    (s0, _), (s1, _) = people[0], people[1]
    v = (await s0.get(f"/api/me/college-tests/{tid}")).json()
    assert v["status"] == "invited" and "placement staff" in v["privacy"] and "paper" not in v
    assert (await s0.post(f"/api/me/college-tests/{tid}/start", json={"agree": False})).status_code == 422
    r = await s0.post(f"/api/me/college-tests/{tid}/start", json={"agree": True})
    assert r.status_code == 200, r.text
    a = r.json()
    assert a["status"] == "running" and a["deadline"] - a["startedAt"] == 60 * 60 * 1000
    assert [len(s["items"]) for s in a["paper"]] == [10, 5, 1]
    assert not _keys(a["paper"][0]["items"]) & _ANSWER_KEYS and "hidden" not in a["paper"][2]["items"][0]
    assert a["paper"][2]["items"][0]["hiddenCount"] >= 1
    b = (await s1.post(f"/api/me/college-tests/{tid}/start", json={"agree": True})).json()
    assert ids_of(a["paper"]) != ids_of(b["paper"])  # a different mix of the same difficulty
    assert [[q["level"] for q in s["items"]] for s in a["paper"]] != [] and sorted(
        q["level"] for q in a["paper"][0]["items"]) == sorted(q["level"] for q in b["paper"][0]["items"])  # fmt: skip
    again = (await s0.post(f"/api/me/college-tests/{tid}/start", json={"agree": True})).json()
    assert ids_of(again["paper"]) == ids_of(a["paper"]) and again["deadline"] == a["deadline"]  # resumes, same paper
    # answers are saved on the server; the code is judged there with the hidden tests
    await answer_all_right(db, s0, tid, uids[0], n=3)
    r = await s0.post(f"/api/me/college-tests/{tid}/code", json={"section": 2, "index": 0, "language": "python",
                                                                 "code": "print(1)  # MOCK:PASSN=2"})  # fmt: skip
    assert r.status_code == 200, r.text
    # the first 2 cases print the expected output; a later case whose expected output is empty (fizzbuzz has one)
    # passes too, because the mock prints nothing for it. Count exactly, for whichever problem this paper drew.
    row = await db[TEST_HALL_ATTEMPTS].find_one({"_id": f"{tid}:{uids[0]}"})
    prob = await TH.load_problem(db, row["paper"][2]["items"][0]["p"])
    cases = [*prob["samples"], *prob["hidden"]]
    want = sum(1 for i, c in enumerate(cases) if i < 2 or same_output("", c["expected"]))
    assert r.json()["passed"] == want and r.json()["kept"]
    # past the deadline: a late answer is refused and the server submits the test
    await db[TEST_HALL_ATTEMPTS].update_one({"_id": f"{tid}:{uids[0]}"},
                                            {"$set": {"deadline": now() - timedelta(seconds=10)}})  # fmt: skip
    r = await s0.put(f"/api/me/college-tests/{tid}/answers", json={"section": 0, "index": 5, "choice": 1})
    assert r.status_code == 409 and r.json()["error"]["code"] == "time_over"
    a0 = await db[TEST_HALL_ATTEMPTS].find_one({"_id": f"{tid}:{uids[0]}"})
    assert a0["status"] == "submitted" and a0["submitted_by"] == "time" and "0:5" not in a0["answers"]
    assert a0["result"]["sections"][0]["score"] == 3 and a0["result"]["sections"][2]["score"] > 0
    v = (await s0.get(f"/api/me/college-tests/{tid}")).json()
    assert v["status"] == "submitted" and "result" not in v  # show score is off and scores aren't shared yet
    r = await s0.post(f"/api/me/college-tests/{tid}/start", json={"agree": True})
    assert r.status_code == 409 and r.json()["error"]["code"] == "one_attempt"
    # the automation pass submits a running attempt nobody opens
    await db[TEST_HALL_ATTEMPTS].update_one({"_id": f"{tid}:{uids[1]}"},
                                            {"$set": {"deadline": now() - timedelta(minutes=1)}})  # fmt: skip
    assert await TH.pass_(db) == 1
    assert (await db[TEST_HALL_ATTEMPTS].find_one({"_id": f"{tid}:{uids[1]}"}))["status"] == "submitted"


async def test_tab_switch_flags_auto_submit_and_extra_time(owner, make_client, outbox, db):
    org, g, people, uids = await college(owner, make_client, outbox, db)
    oid = org["id"]
    tid, _ = await published(owner, oid, tabLimit=3, showScore=True)
    await go_live(db, tid)
    (s0, m0), (s1, m1) = people[0], people[1]
    # extra time before the start counts from the start
    r = await owner.post(f"{base(oid)}/{tid}/extra-time", json={"id": m1, "minutes": 15})
    assert r.status_code == 200, r.text
    for c in (s0, s1):
        assert (await c.post(f"/api/me/college-tests/{tid}/start", json={"agree": True})).status_code == 200
    a1 = (await s1.get(f"/api/me/college-tests/{tid}")).json()
    assert a1["deadline"] - a1["startedAt"] == 75 * 60 * 1000
    r = await owner.post(f"{base(oid)}/{tid}/extra-time", json={"id": m1, "minutes": 5})
    assert r.json()["extraMinutes"] == 20
    assert await db[AUDIT_LOG].count_documents({"action": "test_hall_extra_time"}) == 2
    assert await db[TEST_HALL_EVENTS].count_documents({"kind": "extra_time", "user_id": uids[1]}) == 2
    # tab switches: warnings, then the test submits itself at the limit
    await answer_all_right(db, s0, tid, uids[0], n=2)
    for n in (1, 2):
        r = (await s0.post(f"/api/me/college-tests/{tid}/event", json={"kind": "tab"})).json()
        assert r["honesty"]["tab"] == n and not r["submitted"] and r["tabLimit"] == 3
    await s0.post(f"/api/me/college-tests/{tid}/event", json={"kind": "paste"})
    live = (await owner.get(f"{base(oid)}/{tid}/live")).json()
    assert live["counts"] == {
        "invited": 2,
        "started": 2,
        "submitted": 0,
        "inProgress": 2,
        "notStarted": 0,
        "flagged": 1,
    }
    row = next(x for x in live["rows"] if x["id"] == m0)
    assert row["tab"] == 2 and row["copyPaste"] == 1 and row["flagged"] and live["refreshSeconds"] == 30
    r = (await s0.post(f"/api/me/college-tests/{tid}/event", json={"kind": "tab"})).json()
    assert r["submitted"]
    a0 = await db[TEST_HALL_ATTEMPTS].find_one({"_id": f"{tid}:{uids[0]}"})
    assert a0["submitted_by"] == "tabs" and a0["result"]["sections"][0]["score"] == 2  # the score stands as earned
    v = (await s0.get(f"/api/me/college-tests/{tid}")).json()
    assert v["result"]["score"] == 2 and v["submittedBy"] == "tabs"  # show score right after: on
    assert (await owner.post(f"{base(oid)}/{tid}/extra-time", json={"id": m0, "minutes": 5})).status_code == 409


async def test_results_ranking_export_share_and_consent(owner, make_client, outbox, db):
    org, g, people, uids = await college(owner, make_client, outbox, db)
    oid = org["id"]
    tid, _ = await published(owner, oid, cutoff=10)
    await go_live(db, tid)
    (s0, m0), (s1, m1) = people[0], people[1]
    await db[USERS].update_one({"_id": uids[1]}, {"$set": {"name": '=HYPERLINK("x")'}})
    for c in (s0, s1):
        await c.post(f"/api/me/college-tests/{tid}/start", json={"agree": True})
    await answer_all_right(db, s0, tid, uids[0], n=4)
    await answer_all_right(db, s1, tid, uids[1], n=6)
    await s1.post(f"/api/me/college-tests/{tid}/event", json={"kind": "fullscreen"})
    for c in (s0, s1):
        assert (await c.post(f"/api/me/college-tests/{tid}/submit")).status_code == 200
    res = (await owner.get(f"{base(oid)}/{tid}/results")).json()
    assert [(r["id"], r["rank"], r["score"]) for r in res["rows"]] == [(m1, 1, 6), (m0, 2, 4)]
    assert res["rows"][0]["flags"][0]["key"] == "fullscreen" and len(res["rows"][0]["sections"]) == 3
    st = res["stats"]
    assert (st["submitted"], st["highest"], st["average"], st["flagged"], st["cleared"]) == (2, 6, 5.0, 1, 2)
    ex = await owner.get(f"{base(oid)}/{tid}/export")
    assert ex.status_code == 200, ex.text
    rows = ex.json()["rows"]
    assert rows[0][1] == '\'=HYPERLINK("x")' and not any(str(c).startswith("=") for r in rows for c in r)
    assert ex.json()["head"][:3] == ["Rank", "Name", "Roll number"]
    assert (await db[AUDIT_LOG].find_one({"action": "test_hall_export"}))["data"]["rows"] == 2
    # scores shared: each student sees only their own
    assert "result" not in (await s0.get(f"/api/me/college-tests/{tid}")).json()
    assert (await owner.post(f"{base(oid)}/{tid}/share", json={"on": True})).status_code == 200
    mine = (await s0.get(f"/api/me/college-tests/{tid}")).json()
    assert mine["result"]["score"] == 4 and "HYPERLINK" not in repr(mine) and "rows" not in mine
    assert (await s0.get("/api/me/college-tests")).json()["tests"][0]["result"]["score"] == 4
    # a student who stops sharing drops out of the college's results and export at once
    await db[MEMBERSHIPS].update_one({"_id": m1}, {"$set": {"consent.given": False}})
    res = (await owner.get(f"{base(oid)}/{tid}/results")).json()
    assert [r["id"] for r in res["rows"]] == [m0] and res["stats"]["invited"] == 1
    assert len((await owner.get(f"{base(oid)}/{tid}/export")).json()["rows"]) == 1
    # readiness: the test counts as a source for the students' aptitude / coding
    ins = await RD.inputs(db, [uids[0]], now())
    assert ins[uids[0]]["aptitude"]["college_tests"] and ins[uids[0]]["coding"]["college_tests"]


async def test_roles_scope_and_other_orgs(owner, make_client, outbox, db):
    org, g, people, uids = await college(owner, make_client, outbox, db)
    oid = org["id"]
    g2 = (await owner.post(f"/api/admin/orgs/{oid}/groups", json={"name": "MCA 2027", "code": "MCA27"})).json()
    more = await students(make_client, outbox, 1, code="MCA27", prefix="t")
    c, _ = await coordinator(owner, make_client, outbox, oid, group_ids=[g2["id"]])
    r = await c.post(base(oid), json=body())
    assert r.status_code == 201, r.text
    assert r.json()["groupIds"] == [g2["id"]]  # a limited coordinator's test is for their groups only
    assert (await c.post(base(oid), json=body(groupIds=[g["id"]]))).status_code == 404
    r = await c.post(f"{base(oid)}/{r.json()['id']}/publish")
    assert r.status_code == 200 and r.json()["invited"] == 1  # only their student
    own, _ = await published(owner, oid)
    assert (await c.get(f"{base(oid)}/{own}")).status_code == 404  # a whole-college test is not theirs
    assert [t["id"] for t in (await c.get(base(oid))).json()["tests"]] != [own]
    assert (await people[0][0].get(f"/api/me/college-tests/{own}")).status_code == 200
    assert (await more[0][0].get(f"/api/me/college-tests/{own}")).status_code == 200
    v, _ = await coordinator(owner, make_client, outbox, oid, email="viewer@example.com", role="viewer")
    assert (await v.post(base(oid), json=body())).status_code == 403
    assert (await v.get(f"{base(oid)}/{own}/results")).status_code == 200
    assert (await v.get(f"{base(oid)}/{own}/export")).status_code == 403
    assert (await v.post(f"{base(oid)}/{own}/share", json={"on": True})).status_code == 403
    assert (await people[0][0].get(base(oid))).status_code == 404  # a student is not staff
    o2, _ = await second_org(owner)  # not a college
    assert (await owner.get(base(o2["id"]))).status_code == 404


async def test_download_my_data_erase_and_retention(owner, make_client, outbox, db):
    from app.trust import retention as RT

    org, g, people, uids = await college(owner, make_client, outbox, db)
    oid = org["id"]
    tid, _ = await published(owner, oid)
    await go_live(db, tid)
    s0 = people[0][0]
    await s0.post(f"/api/me/college-tests/{tid}/start", json={"agree": True})
    await s0.post(f"/api/me/college-tests/{tid}/event", json={"kind": "tab"})
    await s0.post(f"/api/me/college-tests/{tid}/submit")
    out = await TH.export(db, uids[0])
    assert out[0]["test"] == "Mid-term placement test" and out[0]["honesty"]["tab"] == 1
    assert sorted(e["kind"] for e in out[0]["events"]) == ["start", "submit", "tab"]
    for k in ("college_tests", "college_test_attempts", "college_test_events"):
        assert k in RT.TYPES
    assert '"collegeTests": await college_test_hall.export(db, uid)' in inspect.getsource(data_export)
    counts = await erase_account(db, uids[0])
    assert counts["college_test_attempts"] == 1 and counts["college_test_events"] == 3
    assert await db[TEST_HALL_ATTEMPTS].count_documents({"user_id": uids[0]}) == 0
    assert await db[TEST_HALL_TESTS].count_documents({"_id": tid}) == 1  # the college's test stays
