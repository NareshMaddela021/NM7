"""PR C: the /jobs search. Tokens, role families, typo fixes, filters that combine, facets, sorts, the "No exact match"
fallback, the per-job search tokens (and jobs not indexed yet), suggestions, the Atlas engine's fallback, saved
searches and their daily alert (the test outbox: no real email)."""

from datetime import timedelta

from app.core.db import JOBS, SAVED_SEARCHES, TRUST_CONSENTS, USERS
from app.core.time import now
from app.jobs import saved_searches as SS
from app.jobs import search as S
from app.jobs import searchtext as T
from app.jobs import suggest
from app.trust import retention as R
from tests.conftest import signup
from tests.test_jobs_public import add as add_job

# --- words ------------------------------------------------------------------------------------------------------------


def test_tokens_fold_abbreviations_and_plurals():
    assert T.tokens("Sr. Java Dev (Hyderabad)") == ["senior", "java", "developer", "hyderabad"]
    assert T.tokens("C++ / C# / .NET, Node.js, B.Tech") == ["cplusplus", "csharp", "dotnet", "node", "btech"]
    assert T.tokens("Developers, Vacancies") == ["developer", "vacancy"]
    assert T.tokens("Accounts Sales") == ["accounts", "sales"]  # "accounts executive" is not "account executive"
    assert T.tokens("Non-Voice Process") == ["non", "voice", "process"]
    assert T.content(T.tokens("jobs for freshers in pune")) == ["fresher", "pune"]


def test_query_families_hints_and_nothing_to_find():
    q = T.parse_query("customer support")
    assert [c.text for c in q.concepts] == ["customer support"]
    assert ("fam", ("fam:customer_support",)) in [(a.kind, a.toks) for a in q.concepts[0].alts]
    q = T.parse_query("telecaller hyderabad")
    assert [c.text for c in q.concepts] == ["telecaller"] and q.cities == ["Hyderabad"]
    q = T.parse_query("fresher accounts tally")
    assert q.experience == ["fresher"] and [c.text for c in q.concepts] == ["accounts", "tally"]
    q = T.parse_query("work from home data entry")
    assert q.work == ["remote"] and [c.text for c in q.concepts] == ["data entry"]
    q = T.parse_query("jobs in Bangalore")
    assert q.concepts == [] and q.cities == ["Bengaluru"]
    assert T.parse_query("(").concepts == [] and T.parse_query("(").typed
    # a term in two families counts more for the family it names
    alts = {a.toks[0]: a.weight for a in T.parse_query("bpo").concepts[0].alts if a.kind == "fam"}
    assert alts["fam:bpo"] > alts["fam:customer_support"]


def test_families_data_file_is_sound():
    fams = T.families()
    assert len(fams) >= 30
    for f in fams.values():
        assert f.terms and all(r in fams for r in f.related), f.id
    need = {"customer_support", "data_analyst", "software_developer", "java_developer", "frontend_developer",
            "sales_executive", "accountant", "hr_recruiter", "teacher", "nurse", "delivery", "driver", "electrician",
            "mechanical_engineer", "civil_engineer", "digital_marketing", "graphic_designer", "content_writer", "bpo",
            "telecaller", "back_office"}  # fmt: skip
    assert need <= set(fams)
    cs = {" ".join(t) for t in fams["customer_support"].terms}
    assert {"customer service", "cse" if False else "customer support executive", "help desk", "bpo", "voice process",
            "non voice"} <= cs  # fmt: skip
    da = {" ".join(t) for t in fams["data_analyst"].terms}
    assert {"mis", "business analyst", "reporting analyst", "data analytics"} <= da
    assert T.tokens("CSE") == ["customer", "support", "executive"]  # the abbreviation, written out


def test_typo_candidates():
    sp = T.Speller(dict.fromkeys(T.known_words(), 1))
    for typed, want in (("analist", "analyst"), ("devloper", "developer"), ("custmer", "customer"),
                        ("telecaler", "telecaller"), ("acountant", "accountant")):  # fmt: skip
        assert sp.candidates(typed)[0][0] == want, typed
    assert sp.candidates("abc") == [] and sp.candidates("desktopm3x9") == []  # short words and codes: never
    assert T.distance("analist", "analyst") == 1 and T.distance("ab", "ba") == 1
    # a rare word is only "fixed" to a far more common one
    rare = T.Speller({"analyst": 30, "analist": 0})
    assert rare.corrections("analist", typed_jobs=1) == ["analyst"]
    assert T.Speller({"analyst": 6}).corrections("analist", typed_jobs=2) == []


def test_search_field_of_a_job():
    f = T.search_field({"title": "Customer Care Executive - Voice Process", "skills": ["MS Excel"],
                        "company": {"name": "Teleperformance"},
                        "description": "Inbound calls. Tally is a plus. B.Tech CSE welcome."})  # fmt: skip
    assert f["v"] == T.VERSION
    assert {"customer", "care", "voice", "process", "excel", "teleperformance", "tally"} <= set(f["k"])
    assert {"fam:customer_support", "fam:bpo"} <= set(f["k"])
    assert "welcome" not in f["k"]  # description words outside the job vocabulary are not indexed


# --- filters and facets -----------------------------------------------------------------------------------------------


def _job(i, **over):
    j = {"_id": f"j{i}", "experience": "fresher", "locations": ["Hyderabad"], "remote": False, "work_type": "onsite",
         "job_type": "full_time", "salary": None, "education": "", "skills": [], "company": {"name": "Acme"},
         "posted_at": now() - timedelta(hours=1)}  # fmt: skip
    return {**j, **over}


def test_filters_combine():
    t = now()
    jobs = [
        _job(1),
        _job(2, experience="1_3", locations=["Pune"], salary={"min": 30000, "max": 40000, "period": "monthly"}),
        _job(3, experience="3_plus", work_type="remote", remote=True, locations=[], skills=["Tally"]),
        _job(4, experience_min=2, experience_max=5, experience="1_3", posted_at=t - timedelta(days=5),
             education="12th", company={"name": "Bluepeak"}),
        _job(5, job_type="internship", experience="internship", salary={"min": 500000, "period": "yearly"}),
    ]  # fmt: skip

    def ids(**kw):
        return [j["_id"] for j in S.apply(jobs, S.Filters(**kw), t)]

    assert ids(experience=["fresher"]) == ["j1"]
    assert ids(experience=["3_5"]) == ["j3", "j4"]  # 3+ years, and 2–5 years overlaps 3–5 (PR A's numbers)
    assert ids(cities=["Pune"]) == ["j2"]
    assert ids(remote=True) == ["j3"] and ids(remote=True, cities=["Pune"]) == ["j2", "j3"]
    assert ids(work=["remote"]) == ["j3"]
    assert ids(salary_min=400000) == ["j2", "j5"]  # 40,000 a month = 4.8 L a year
    assert ids(salary_max=400000) == ["j2"]  # the bottom of the range at most 4 L (5 L only: no)
    assert ids(posted="3d") == ["j1", "j2", "j3", "j5"]
    assert ids(companies=["bluepeak"]) == ["j4"] and ids(skills=["tally"]) == ["j3"]
    assert ids(education="10th") == ["j1", "j2", "j3", "j5"] and "j4" in ids(education="12th")
    assert ids(experience=["fresher", "internship"], job_type=["internship"]) == ["j5"]


def test_facets_count_each_value_with_the_other_filters():
    t = now()
    jobs = [_job(1), _job(2, locations=["Pune"]), _job(3, locations=["Pune"], experience="1_3"),
            _job(4, work_type="remote", remote=True, locations=[])]  # fmt: skip
    fa = S.facets(jobs, S.Filters(cities=["Pune"]), t)
    by = {k: {v["value"]: v["count"] for v in rows} for k, rows in fa.items()}
    assert by["city"] == {"Hyderabad": 1, "Pune": 2}  # the city facet ignores the city filter
    assert by["experience"] == {"fresher": 1, "1_3": 1}  # the others count the Pune jobs only
    assert by["work"] == {"onsite": 2} and by["posted"]["24h"] == 2
    fa = S.facets(jobs, S.Filters(cities=["Pune"], experience=["fresher"]), t)
    by = {k: {v["value"]: v["count"] for v in rows} for k, rows in fa.items()}
    assert by["city"] == {"Hyderabad": 1, "Pune": 1} and by["experience"] == {"fresher": 1, "1_3": 1}


# --- the endpoint -----------------------------------------------------------------------------------------------------


async def board(db):
    async def add(db, **kw):  # one city each unless said (the shared JOB has two)
        return await add_job(db, **{"locations": ["Hyderabad"], "skills": ["Communication"], **kw})

    await add(db, title="Customer Support Executive", skills=["Communication"], applyUrl="https://a.example/1")
    await add(db, title="Customer Care Executive - Voice Process", skills=["Telugu"], experience="0_1",
              applyUrl="https://a.example/2")  # fmt: skip
    await add(
        db, title="Helpdesk Executive", skills=["Ticketing"], locations=["Chennai"], applyUrl="https://a.example/3"
    )
    await add(db, title="Senior Customer Support Manager", experience="8_12", applyUrl="https://a.example/4")
    await add(db, title="Data Analyst", skills=["SQL", "Power BI"], applyUrl="https://a.example/5")
    await add(db, title="MIS Executive", skills=["Excel"], locations=["Pune"], applyUrl="https://a.example/6")
    await add(db, title="Java Developer", skills=["Java"], experience="1_3", locations=["Chennai"],
              applyUrl="https://a.example/7")  # fmt: skip


def titles_of(items):
    return [j["title"] for j in items]


def titles(r):
    assert r.status_code == 200, r.text
    return [j["title"] for j in r.json()["items"]]


async def test_relevance_families_typos_and_facets(client, db):
    await board(db)
    r = await client.get("/api/jobs", params={"q": "customer support"})
    got = titles(r)
    assert got[0] == "Customer Support Executive" and "Helpdesk Executive" in got and len(got) == 4
    body = r.json()
    assert (
        body["sort"] == "relevance"
        and body["engine"] == "builtin"
        and body["understood"]["families"] == ["Customer support"]
    )
    assert {"value": "Hyderabad", "count": 3} in body["facets"]["city"]
    # typos: a word no job has is fixed to a close job word, and the page is told
    r = await client.get("/api/jobs", params={"q": "analist"})
    assert titles(r)[0] == "Data Analyst"
    assert r.json()["understood"]["corrected"] == [{"from": "analist", "to": "analyst"}]
    assert titles(await client.get("/api/jobs", params={"q": "custmer support"}))[0] == "Customer Support Executive"
    assert titles(await client.get("/api/jobs", params={"q": "devloper"})) == ["Java Developer"]
    # the family: MIS is a data analyst job (below the exact title)
    assert titles(await client.get("/api/jobs", params={"q": "data analyst"})) == ["Data Analyst", "MIS Executive"]
    # words in the box that are filters
    r = await client.get("/api/jobs", params={"q": "helpdesk chennai"})
    assert titles(r) == ["Helpdesk Executive"] and r.json()["understood"]["cities"] == ["Chennai"]
    # newest instead
    r = await client.get("/api/jobs", params={"q": "executive", "sort": "new"})
    assert r.json()["sort"] == "new" and titles(r)[0] == "MIS Executive"


async def test_new_filters_and_multi_city(client, db):
    await board(db)

    async def f(**p):
        return sorted(titles(await client.get("/api/jobs", params=p)))

    assert await f(city="Chennai,Pune") == ["Helpdesk Executive", "Java Developer", "MIS Executive"]
    assert await f(company="ACME analytics") == await f()  # the company's name, any case
    assert await f(skills="sql,java") == ["Data Analyst", "Java Developer"]
    assert await f(q="executive", experience="0_1") == ["Customer Care Executive - Voice Process"]
    assert await f(posted="3d", experience="8_12") == ["Senior Customer Support Manager"]
    r = (await client.get("/api/jobs", params={"education": "graduate", "salaryMax": 400000})).json()
    assert r["total"] == 7  # the board's jobs are 3–4.5 L a year and open to graduates
    assert (await client.get("/api/jobs", params={"salaryMax": 200000})).json()["total"] == 0


async def test_no_exact_match_shows_nearby_and_says_what_changed(client, db):
    await board(db)
    # nearby experience first
    r = (await client.get("/api/jobs", params={"q": "java developer", "experience": "3_5"})).json()
    assert r["total"] == 0 and r["items"] == []
    assert [j["title"] for j in r["nearby"]["items"]] == ["Java Developer"]
    assert r["nearby"]["relaxed"][0] == {"kind": "experience", "values": ["1_3", "5_8", "not_stated"]}
    # then the least important filter, then the city (remote first)
    r = (await client.get("/api/jobs", params={"q": "helpdesk", "city": "Pune", "posted": "24h"})).json()
    assert r["total"] == 0 and r["nearby"]["items"][0]["title"] == "Helpdesk Executive"
    kinds = [x.get("filter") or x["kind"] for x in r["nearby"]["relaxed"]]
    assert kinds == ["posted", "remote", "city"]
    # then any of the words and the families next to them
    r = (await client.get("/api/jobs", params={"q": "customer support nightshift"})).json()
    assert r["total"] == 0 and r["nearby"]["relaxed"][-1]["kind"] == "words"
    assert r["nearby"]["items"][0]["title"] == "Customer Support Executive"
    # one or two exact results: nearby jobs below them (not in the count)
    r = (await client.get("/api/jobs", params={"q": "customer support", "city": "Chennai"})).json()
    assert titles_of(r["items"]) == ["Helpdesk Executive"] and r["total"] == 1
    assert "Customer Support Executive" in titles_of(r["nearby"]["items"])
    assert "Helpdesk Executive" not in titles_of(r["nearby"]["items"])
    # nothing to look for at all: no nearby
    assert (await client.get("/api/jobs", params={"q": "("})).json()["nearby"] is None


async def test_unindexed_and_changed_jobs(client, db):
    await board(db)
    await db[JOBS].update_many({}, {"$unset": {"search": ""}})  # as before PR C's first start
    assert titles(await client.get("/api/jobs", params={"q": "java"})) == ["Java Developer"]  # found the old way
    assert await S.reindex(db) == 7 and await S.reindex(db) == 0
    j = await db[JOBS].find_one({"title": "Java Developer"})
    await db[JOBS].update_one({"_id": j["_id"]}, {"$set": {"title": "Kotlin Developer", "updated_at": now()}})
    assert await S.reindex(db) == 1  # any writer that changes updated_at is picked up
    assert titles(await client.get("/api/jobs", params={"q": "kotlin"})) == ["Kotlin Developer"]


async def test_atlas_engine_falls_back_to_builtin(client, db, monkeypatch):
    from app.core.config import get_settings

    await board(db)
    monkeypatch.setattr(get_settings(), "jobs_search_engine", "atlas")
    r = (await client.get("/api/jobs", params={"q": "customer support"})).json()
    assert r["engine"] == "builtin" and r["items"][0]["title"] == "Customer Support Executive"  # no $search here
    pipe = S.atlas_pipeline(T.parse_query("custmer support"), {"status": "active"}, 100)
    should = pipe[0]["$search"]["compound"]["should"]
    assert any("fuzzy" in c.get("text", {}) for c in should) and any(c.get("text", {}).get("synonyms") for c in should)
    assert pipe[1] == {"$match": {"status": "active"}}
    syn = S.atlas_synonyms()
    assert any(d["_id"] == "family:customer_support" and "help desk" in d["synonyms"] for d in syn)
    assert {"mappingType": "explicit", "input": ["sr"], "synonyms": ["sr", "senior"], "_id": "abbr:sr"} in syn


async def test_suggest(client, db):
    await board(db)
    suggest.reset()
    r = await client.get("/api/jobs/suggest", params={"q": "data an"})
    assert r.headers["cache-control"] == "public, max-age=300"
    items = r.json()["items"]
    assert items[0] == {"kind": "role", "label": "Data analyst"}
    assert any(i["kind"] == "city" and i["label"] == "Hyderabad" and i["count"] >= 1 for i in
               (await client.get("/api/jobs/suggest", params={"q": "hyd"})).json()["items"])  # fmt: skip
    assert any(i["kind"] == "company" and i["label"] == "Acme Analytics" for i in
               (await client.get("/api/jobs/suggest", params={"q": "acme"})).json()["items"])  # fmt: skip

    async def words(q):
        return (await client.get("/api/jobs/suggest", params={"q": q})).json()["items"]

    assert any(i["kind"] == "skill" and i["label"] == "Power BI" for i in await words("power b"))
    assert any("eveloper" in i["label"] for i in await words("devlo"))  # a typo in the start
    assert (await client.get("/api/jobs/suggest", params={"q": " "})).json() == {"items": []}


# --- saved searches and alerts ----------------------------------------------------------------------------------------


async def test_saved_searches_consent_and_limits(client, outbox, db):
    assert (await client.get("/api/me/saved-searches")).status_code == 401
    await signup(client, outbox)
    r = (await client.get("/api/me/saved-searches")).json()
    assert r["items"] == [] and r["consent"]["granted"] is False and "365 days" in r["consent"]["text"]
    r = await client.post("/api/me/saved-searches", json={"query": "q=data+analyst&city=Hyderabad,Pune&foo=1"})
    assert r.status_code == 200, r.text
    item = r.json()["item"]
    assert item["query"] == "q=data+analyst&city=Hyderabad%2CPune" and item["name"] == "Data analyst · Hyderabad, Pune"
    assert item["alert"] is False
    assert (await client.post("/api/me/saved-searches", json={"query": "city=Hyderabad,Pune&q=data+analyst"})).json()[
        "error"
    ]["code"] == "already_saved"
    # an alert needs the consent: ticked now (recorded once), or given before
    r = await client.patch(f"/api/me/saved-searches/{item['id']}", json={"alert": True})
    assert r.json()["error"]["code"] == "consent_needed"
    r = await client.patch(f"/api/me/saved-searches/{item['id']}", json={"alert": True, "consent": True})
    assert r.json()["item"]["alert"] is True and r.json()["consent"]["granted"] is True
    row = await db[TRUST_CONSENTS].find_one({"purpose": SS.PURPOSE})
    assert row["channel"] == "flow" and row["withdrawn_at"] is None
    r = await client.post("/api/me/saved-searches", json={"query": "q=java", "alert": True})  # consent given before
    assert r.json()["item"]["alert"] is True
    r = await client.post("/api/me/saved-searches", json={"query": "q=nurse", "channels": ["email", "whatsapp"]})
    assert r.json()["error"]["code"] == "whatsapp_soon"
    for i in range(8):
        assert (await client.post("/api/me/saved-searches", json={"query": f"q=role{i}"})).status_code == 200
    r = await client.post("/api/me/saved-searches", json={"query": "q=one+more"})
    assert r.json()["error"]["code"] == "too_many"
    r = await client.patch(f"/api/me/saved-searches/{item['id']}", json={"name": "  My   search "})
    assert r.json()["item"]["name"] == "My search"
    assert (await client.delete(f"/api/me/saved-searches/{item['id']}")).json() == {"deleted": True}
    assert len((await client.get("/api/me/saved-searches")).json()["items"]) == 9
    assert "saved_searches" in R.TYPES and R.TYPES["saved_searches"].days == 365


async def test_daily_alert_email(client, outbox, db):
    await signup(client, outbox, email="sai@example.com", name="Sai Varsha")
    uid = (await db[USERS].find_one({"email": "sai@example.com"}))["_id"]
    body = {"query": "q=customer+support&city=Hyderabad", "alert": True, "consent": True}
    r = await client.post("/api/me/saved-searches", json=body)
    sid = r.json()["item"]["id"]
    await db[SAVED_SEARCHES].update_one({"_id": sid}, {"$set": {"alert_ran_at": now() - timedelta(days=1)}})
    await board(db)
    outbox.sent.clear()
    assert await SS.send_alerts(db, outbox) == 1
    mail = outbox.sent[-1]
    assert mail.to == "sai@example.com" and mail.subject == "3 new jobs for your saved searches"
    assert "Customer Support Executive" in mail.text and "Helpdesk" not in mail.text  # Chennai: not this search
    assert "/jobs?q=customer+support&city=Hyderabad" in mail.text and "k=searches" in mail.text
    # at most once a day; the same jobs never twice
    assert await SS.send_alerts(db, outbox) == 0
    await db[USERS].update_one({"_id": uid}, {"$unset": {"search_alert_day": ""}})
    await db[SAVED_SEARCHES].update_one({"_id": sid}, {"$set": {"alert_ran_at": now() - timedelta(days=1)}})
    assert await SS.send_alerts(db, outbox) == 0
    # "Stop these emails": every alert off and the consent taken back
    token = mail.text.split("#t=")[1].split("&")[0]
    assert (await client.post("/api/public/jobs/stop-search-alerts", json={"token": token})).json() == {"ok": True}
    assert (await db[SAVED_SEARCHES].find_one({"_id": sid}))["alert"] is False
    assert (await client.get("/api/me/saved-searches")).json()["consent"]["granted"] is False
    bad = (await client.post("/api/public/jobs/stop-search-alerts", json={"token": "nobody.0123456789abcdef"})).json()
    assert bad["error"]["code"] == "invalid_link"


async def test_no_alert_without_consent_or_confirmed_email(client, outbox, db):
    await signup(client, outbox, email="sai@example.com", name="Sai Varsha")
    r = await client.post("/api/me/saved-searches", json={"query": "q=data+analyst", "alert": True, "consent": True})
    sid = r.json()["item"]["id"]
    await db[SAVED_SEARCHES].update_one({"_id": sid}, {"$set": {"alert_ran_at": now() - timedelta(days=1)}})
    await board(db)
    await db[TRUST_CONSENTS].update_many({}, {"$set": {"withdrawn_at": now()}})
    outbox.sent.clear()
    assert await SS.send_alerts(db, outbox) == 0 and outbox.sent == []
    assert await SS.notify_whatsapp(db, {}, []) is False  # the WhatsApp hook sends nothing yet
