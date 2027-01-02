"""Role programs (app/roleprograms): the file and its frontend copy, the path rules (finished anywhere counts
everywhere, the optional course, Coming soon never blocks), Admin's price (unset: not buyable), the order priced only
by the server, ownership and refunds, the role certificate rule, and the menu item."""

import json
from pathlib import Path

import pytest

from app.core.db import COURSE_CERTIFICATES, ORDERS, SETTINGS
from app.lessons import catalog as C
from app.roleprograms import router as RPR
from app.roleprograms import rules as R
from tests.conftest import buy, signup
from tests.test_coupons import set_mode

FRONT = Path(__file__).resolve().parents[2] / "frontend" / "src" / "content" / "programs" / "programs.json"

ORDER = [
    ("data-analyst", ["py", "excel", "sql", "st", "da", "pb", "git", "capstone"]),
    ("bi-developer", ["excel", "sql", "pb", "py", "git", "capstone"]),
    ("data-scientist", ["py", "sql", "st", "da", "ml", "dl", "git", "capstone"]),
    ("ml-engineer", ["py", "dsa", "sql", "st", "da", "ml", "dl", "mlops", "cloud", "capstone"]),
    ("data-engineer", ["py", "sql", "dsa", "da", "de", "cloud", "mlops", "git", "capstone"]),
    ("mlops-engineer", ["py", "sql", "ml", "cloud", "mlops", "git", "capstone"]),
    ("ai-engineer", ["py", "dsa", "sql", "da", "ml", "pe", "ge", "ag", "cloud", "mlops", "capstone"]),
    ("genai-engineer", ["py", "sql", "pe", "ge", "dl", "mlops", "capstone"]),
    ("agentic-ai-engineer", ["py", "pe", "ge", "ag", "js", "git", "capstone"]),
    ("forward-deployed-engineer", ["py", "sql", "js", "pe", "ge", "ag", "cloud", "mlops", "git", "capstone"]),
    ("ai-product-manager", ["pm", "pe", "ge", "sql", "capstone"]),
    ("prompt-engineer", ["py", "pe", "ge", "git", "capstone"]),
]


def prog(**courses):
    """catalog.progress-like rows: name=(done, total) or name="finished"."""
    out = {}
    for c, v in courses.items():
        if v == "finished":
            out[c] = {"done": 10, "total": 10, "finished": True}
        else:
            out[c] = {"done": v[0], "total": v[1], "finished": v[0] == v[1]}
    return out


def statuses(path):
    return [(s["id"], s["status"]) for s in path["steps"]]


# ---------- the file ----------


def test_the_file_matches_the_frontend_copy_and_the_owners_list():
    assert json.loads(FRONT.read_text(encoding="utf-8")) == R.data()
    assert [(p["id"], [s["id"] for s in p["courses"]]) for p in R.programs()] == ORDER
    built, holders = R.built_courses(), set(R.data()["placeholders"])
    for p in R.programs():
        assert R.ID.fullmatch(p["id"]) and p["name"] and p["line"] and p["does"] and p["skills"] and "LPA" in p["pay"]
        for s in p["courses"]:
            assert s["id"] == R.CAPSTONE or s["id"] in built or s["id"] in holders, s["id"]
            assert s["id"] == R.CAPSTONE or R.data()["courses"][s["id"]]["about"]
        assert p["courses"][-1]["id"] == R.CAPSTONE
    optional = [(p["id"], s["id"]) for p in R.programs() for s in p["courses"] if s.get("optional")]
    assert optional == [("agentic-ai-engineer", "js")]
    assert not holders & built  # a placeholder is never a built course


# ---------- the path rules ----------


def test_statuses_in_order_and_coming_soon_never_blocks():
    p = R.program("data-scientist")
    path = R.path(p, prog(py="finished", sql="finished", st=(10, 23), da=(0, 21), ml=(0, 92), dl=(0, 67), git=(3, 32)))
    assert statuses(path) == [("py", "done"), ("sql", "done"), ("st", "now"), ("da", "next"), ("ml", "locked"),
                              ("dl", "locked"), ("git", "locked"), ("capstone", "soon")]  # fmt: skip
    st = path["steps"][2]
    assert (st["done"], st["total"]) == (10, 23)
    assert path["steps"][3]["after"] == "Statistics"
    assert path["steps"][6]["done"] == 3  # a later course already started keeps its own progress bar
    assert path["steps"][7]["title"] == "Final project: Data Scientist capstone"
    assert path["finished"] == 2 and path["courses"] == 8
    assert (path["lessonsDone"], path["lessonsTotal"]) == (
        10 + 10 + 10 + 0 + 0 + 0 + 3,
        10 + 10 + 23 + 21 + 92 + 67 + 32,
    )
    assert path["percent"] == round(33 * 100 / 255)
    # Data analysis finished: Machine learning (built) is the current one, Deep learning opens after it
    path = R.path(
        p, prog(py="finished", sql="finished", st="finished", da="finished", ml=(0, 92), dl=(0, 67), git=(0, 32))
    )
    assert statuses(path)[4:] == [("ml", "now"), ("dl", "next"), ("git", "locked"), ("capstone", "soon")]
    # Machine learning finished: Deep learning (built) is the current one, Git opens after it
    path = R.path(
        p, prog(py="finished", sql="finished", st="finished", da="finished", ml="finished", dl=(0, 67), git=(0, 32))
    )
    assert statuses(path)[4:] == [("ml", "done"), ("dl", "now"), ("git", "next"), ("capstone", "soon")]
    # every course finished but Git: Git is the current one, the capstone is Coming soon
    path = R.path(
        p, prog(py="finished", sql="finished", st="finished", da="finished", ml="finished", dl="finished", git=(0, 32))
    )
    assert statuses(path)[4:] == [("ml", "done"), ("dl", "done"), ("git", "now"), ("capstone", "soon")]
    # Coming soon never blocks: in Data Engineer, MLOps (built) is the current one past two Coming soon courses
    path = R.path(
        R.program("data-engineer"),
        prog(py="finished", sql="finished", dsa="finished", da="finished", mlops=(0, 37), git=(0, 32)),
    )
    assert statuses(path)[4:] == [
        ("de", "soon"),
        ("cloud", "soon"),
        ("mlops", "now"),
        ("git", "next"),
        ("capstone", "soon"),
    ]
    # MLOps finished: Git is the current one
    path = R.path(
        R.program("data-engineer"),
        prog(py="finished", sql="finished", dsa="finished", da="finished", mlops="finished", git=(0, 32)),
    )
    assert statuses(path)[4:] == [
        ("de", "soon"),
        ("cloud", "soon"),
        ("mlops", "done"),
        ("git", "now"),
        ("capstone", "soon"),
    ]


def test_a_course_finished_anywhere_counts_in_every_program():
    progress = prog(py="finished", sql=(5, 64))
    for pid in ("data-analyst", "ml-engineer", "prompt-engineer"):
        path = R.path(R.program(pid), progress)
        assert dict(statuses(path))["py"] == "done"
    # a course certificate counts as finished too (even with fewer lessons done than planned now)
    path = R.path(R.program("bi-developer"), prog(excel=(49, 71)), certs={"excel": {"earned": True}})
    assert statuses(path)[:3] == [("excel", "done"), ("sql", "now"), ("pb", "next")]
    assert path["steps"][0]["done"] == 71


def test_the_optional_course_never_blocks():
    p = R.program("agentic-ai-engineer")
    path = R.path(p, prog(py="finished", pe=(3, 39)))
    assert statuses(path) == [("py", "done"), ("pe", "now"), ("ge", "next"), ("ag", "locked"), ("js", "locked"),
                              ("git", "locked"), ("capstone", "soon")]  # fmt: skip
    assert path["steps"][4]["optional"] is True
    # Agentic AI done: JavaScript (optional) is open, and so is Git; JavaScript is not needed for Git
    path = R.path(p, prog(py="finished", pe="finished", ge="finished", ag="finished", js=(0, 75), git=(0, 32)))
    assert statuses(path)[4:] == [("js", "now"), ("git", "now"), ("capstone", "soon")]
    assert path["lessonsTotal"] == 40 + 32 and path["lessons"] == 40 + 32 + 75  # the bar: required courses only
    # every required course finished, JavaScript not: the certificate does not need it
    certs = {c: {"earned": True} for c in ("py", "pe", "ge", "ag", "git")}
    assert R.certificate_ready(p, certs, capstone_done=True)
    assert not R.certificate_ready(p, certs, capstone_done=False)
    assert not R.certificate_ready(p, {**certs, "git": {"earned": False}}, capstone_done=True)


def test_plan_ids():
    assert R.program_of_plan("program:data-analyst") == "data-analyst"
    assert R.program_of_plan("program:nope") is None and R.program_of_plan("diy") is None
    assert R.first_course(R.program("bi-developer")) == "excel"


# ---------- the API ----------


@pytest.fixture
def progress(monkeypatch):
    """Sets this test's finished lessons: {course: lessons done (first n), or "all"}."""
    state: dict[str, object] = {}

    async def fake_done(db, uid):
        out = {}
        for c, n in state.items():
            ids = C.LESSONS[c]
            for x in ids if n == "all" else ids[:n]:
                out[x] = None
        return out

    monkeypatch.setattr("app.lessons.router.done_map", fake_done)
    return state


async def student(make_client, outbox, email="sai@example.com"):
    c = make_client()
    me = await signup(c, outbox, email)
    return c, me["id"]


def one(body, pid):
    return next(p for p in body["programs"] if p["id"] == pid)


async def test_my_programs_with_statuses_and_no_price(make_client, outbox, db, progress):
    c, _ = await student(make_client, outbox)
    progress.update(py="all", sql=10)
    r = await c.get("/api/me/role-programs")
    assert r.status_code == 200, r.text
    body = r.json()
    assert [p["id"] for p in body["programs"]] == [pid for pid, _ in ORDER]
    ds = one(body, "data-scientist")
    assert [(s["id"], s["status"]) for s in ds["steps"]][:4] == [("py", "done"), ("sql", "now"), ("st", "next"),
                                                                   ("da", "locked")]  # fmt: skip
    assert ds["steps"][1]["done"] == 10 and ds["steps"][1]["total"] == 64
    assert ds["price"] is None and ds["buyable"] is False and ds["owned"] is False
    assert ds["pay"] == "5 to 9 LPA" and ds["firstCourse"] == "py" and ds["started"] is True
    # py, sql, st, da, ml, dl and git are built
    assert ds["certificate"]["earned"] is False and ds["certificate"]["coursesNeeded"] == 7
    assert one(body, "data-analyst")["finished"] == 1  # Python, finished in the other program too
    # no price: the order is refused
    r = await c.post("/api/orders", json={"planId": "program:data-scientist", "addons": []})
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_on_sale"


async def test_admin_price_order_ownership_and_refund(admin_client, make_client, outbox, db, razorpay, progress):
    owner = await admin_client("owner")
    r = await owner.get("/api/admin/role-programs")
    assert r.status_code == 200 and len(r.json()["programs"]) == 12
    assert (await owner.put("/api/admin/role-programs/nope", json={"price": 999})).status_code == 404
    bad = await owner.put("/api/admin/role-programs/data-analyst", json={"price": 999, "pay": "see www.x.com"})
    assert bad.status_code == 400
    assert (await owner.put("/api/admin/role-programs/data-analyst", json={"price": 0})).status_code == 422
    r = await owner.put("/api/admin/role-programs/data-analyst", json={"price": 2999, "pay": "4 to 6 LPA"})
    assert r.status_code == 200 and r.json()["price"] == 2999 and r.json()["pay"] == "4 to 6 LPA"
    assert (await db[SETTINGS].find_one({"_id": RPR.SETTINGS_ID}))["programs"]["data-analyst"]["price"] == 2999_00

    c, uid = await student(make_client, outbox)
    da = one((await c.get("/api/me/role-programs")).json(), "data-analyst")
    assert da["price"] == 2999 and da["buyable"] is True and da["pay"] == "4 to 6 LPA"
    # codes, add-ons and unknown programs are refused; the amount is the server's
    r = await c.post("/api/orders", json={"planId": "program:data-analyst", "code": "FREE", "addons": []})
    assert r.status_code == 400 and r.json()["error"]["code"] == "not_for_programs"
    r = await c.post("/api/orders", json={"planId": "program:nope", "addons": []})
    assert r.status_code == 400
    assert (await c.post("/api/orders", json={"planId": "program:../x", "addons": []})).status_code == 422
    created, _ = await buy(c, plan="program:data-analyst", role=None)
    assert created["amount"] == 2999_00 and razorpay.last_json(razorpay.orders)["amount"] == 2999_00
    order = await db[ORDERS].find_one({"_id": created["orderId"]})
    assert order["status"] == "done" and order["plan"] == "program:data-analyst"
    assert order["items"][0]["name"] == "Data Analyst program"
    assert one((await c.get("/api/me/role-programs")).json(), "data-analyst")["owned"] is True
    mine = (await c.get("/api/orders")).json()
    assert mine[0]["planName"] == "Data Analyst program"
    r = await c.post("/api/orders", json={"planId": "program:data-analyst", "addons": []})
    assert r.status_code == 409 and r.json()["error"]["code"] == "already_owned"
    assert (await owner.get("/api/admin/role-programs")).json()["programs"][0]["buyers"] == 1
    # a refund takes it away at once
    r = await owner.post(f"/api/admin/orders/{created['orderId']}/razorpay-refund", json={"reason": "other"})
    assert r.status_code == 200, r.text
    assert one((await c.get("/api/me/role-programs")).json(), "data-analyst")["owned"] is False


async def test_payments_off_or_hidden_means_not_buyable(admin_client, make_client, outbox, db, progress):
    owner = await admin_client("owner")
    await owner.put("/api/admin/role-programs/prompt-engineer", json={"price": 999})
    await owner.put("/api/admin/role-programs/bi-developer", json={"price": 999, "visible": False})
    await set_mode(owner, "off")
    c, _ = await student(make_client, outbox)
    body = (await c.get("/api/me/role-programs")).json()
    assert body["paymentsOn"] is False
    pe = one(body, "prompt-engineer")
    assert pe["price"] == 999 and pe["buyable"] is False
    assert "bi-developer" not in [p["id"] for p in body["programs"]]  # hidden from students
    r = await c.post("/api/orders", json={"planId": "program:prompt-engineer", "addons": []})
    assert r.status_code == 503


async def test_the_role_certificate_needs_every_course_certificate_and_the_capstone(
    make_client, outbox, db, progress, monkeypatch
):
    c, uid = await student(make_client, outbox)
    progress.update(py="all", pe="all", ge="all", git="all")
    earned = {x: {"earned": True} for x in ("py", "pe", "ge", "git")}

    async def certs(db, u):
        return dict(earned)

    monkeypatch.setattr("app.lessons.router.certificates_of", certs)
    pe = one((await c.get("/api/me/role-programs")).json(), "prompt-engineer")
    assert pe["certificate"]["earned"] is False and pe["certificate"]["coursesWithCertificate"] == 4
    assert await db[COURSE_CERTIFICATES].count_documents({}) == 0  # no capstone yet: none can be issued

    async def capstone(db, u, pid):
        return pid == "prompt-engineer"

    monkeypatch.setattr(RPR, "capstone_done", capstone)
    pe = one((await c.get("/api/me/role-programs")).json(), "prompt-engineer")
    cert = pe["certificate"]
    assert cert["earned"] is True and cert["code"].startswith("NMC-") and cert["verifyUrl"].endswith(cert["code"])
    doc = await db[COURSE_CERTIFICATES].find_one({"_id": cert["code"]})
    assert doc["course"] == "program:prompt-engineer" and doc["user_id"] == uid
    # once only; and it shows with the course certificates (Job Profile) and on the public verify page
    await c.get("/api/me/role-programs")
    assert await db[COURSE_CERTIFICATES].count_documents({}) == 1
    monkeypatch.undo()
    from app.lessons.router import certificates_of

    shown = (await certificates_of(db, uid))["program:prompt-engineer"]
    assert shown["earned"] and shown["kind"] == "program" and shown["title"] == "Prompt Engineer program"
    v = await c.get(f"/api/public/certificates/{cert['code']}")
    assert v.status_code == 200 and v.json()["kind"] == "program" and v.json()["title"] == "Prompt Engineer program"


def test_the_menu_has_programs_in_learning():
    from app.simple.me_menu import DEFAULT_GROUPS, KEYS, TARGETS

    assert "roleprograms" in KEYS and "/me/role-programs" in TARGETS
    for role in ("seeker", "student"):
        g = DEFAULT_GROUPS[role]
        assert g["roleprograms"] == "Learning" and g["courses"] == "Learning"
