"""searchsense: words that mean two different jobs in the /jobs search (search_terms.json "senses"). "warehouse" is a
logistics job and "data warehouse" an IT skill; the same for sales / Salesforce Sales Cloud, support / support
engineer, driver / device driver, operator / computer operator, security / cyber security, delivery / delivery manager
and architect / solution architect. Pure functions only (the end-to-end searches are in test_job_search_eval.py)."""

import time
from datetime import timedelta

from app.core.time import now
from app.jobs import search as S
from app.jobs import searchtext as T


def test_the_words_around_pick_the_sense():
    cases = {
        "Data Warehouse": ["data", "warehouse~it"],
        "Data Warehousing": ["data", "warehouse~it"],  # warehousing is written as warehouse everywhere
        "Warehouse Associate": ["warehouse", "associate"],
        "warehouse data entry": ["warehouse", "data", "entry"],  # "data _" is the word right after "data" only
        "Salesforce Sales Cloud": ["salesforce", "sales~crm", "cloud"],
        "Sales Executive": ["sales", "executive"],
        "IT Support Executive": ["it", "support~tech", "executive"],
        "Technical Support Engineer": ["technical", "support~tech", "engineer"],
        "Customer Support Executive": ["customer", "support", "executive"],
        "Linux Device Driver Engineer": ["linux", "device", "driver~software", "engineer"],
        "Car Driver": ["car", "driver"],
        "Computer Operator": ["computer", "operator~office"],
        "CNC Operator": ["cnc", "operator"],
        "Cyber Security Analyst": ["cyber", "security~cyber", "analyst"],
        "Security Guard": ["security", "guard"],
        "Delivery Manager": ["delivery~project", "manager"],
        "Delivery Boy": ["delivery", "boy"],
        "DevOps Architect": ["devops", "architect~it"],
        "Interior Architect": ["interior", "architect"],
    }
    for text, want in cases.items():
        assert T.tokens(text) == want, text


def test_role_families_follow_the_sense():
    fams = T.term_index()
    assert fams[("it", "support~tech")] == ("system_admin",)
    assert "customer_support" in fams[("customer", "support")]
    assert fams[("computer", "operator~office")] == ("back_office",)
    assert ("warehouse",) in {t for t, f in fams.items() if "warehouse" in f}
    # a skill "Data Warehouse" no longer makes a job a warehouse job
    assert "warehouse" not in T.family_hits(T.tokens("Data Warehouse"))
    assert "warehouse" in T.family_hits(T.tokens("Warehouse"))


def test_a_plain_search_takes_the_plain_sense():
    q = T.parse_query("warehouse")
    alts = {(a.kind, a.toks) for a in q.concepts[0].alts}
    assert ("words", ("warehouse",)) in alts and ("fam", ("fam:warehouse",)) in alts
    assert not any("~" in t for _k, toks in alts for t in toks)  # other_weight 0: the data warehouse not at all
    # "support": the customer sense, and technical support a little (other_weight 0.5)
    sup = {a.toks: a.weight for a in T.parse_query("support").concepts[0].alts}
    assert sup[("support",)] == 1.0 and sup[("support~tech",)] == 0.5


def test_context_in_the_search_makes_one_concept():
    q = T.parse_query("data warehouse")
    assert [c.text for c in q.concepts] == ["data warehouse"]
    alts = {a.toks: a.weight for a in q.concepts[0].alts}
    assert alts[("data", "warehouse~it")] == 1.0 and alts[("warehouse~it",)] == T.W_SENSE_ALONE
    for text, word in (("device driver", "driver~software"), ("cyber security", "security~cyber"),
                       ("delivery manager", "delivery~project"), ("solution architect", "architect~it")):  # fmt: skip
        q = T.parse_query(text)
        assert len(q.concepts) == 1 and (word,) in {a.toks for a in q.concepts[0].alts}, text
    # a family term wins over the merge ("it support" is the IT support family)
    q = T.parse_query("it support")
    assert ("fam", ("fam:system_admin",)) in {(a.kind, a.toks) for a in q.concepts[0].alts}


def test_the_searchers_role_family_breaks_the_tie():
    assert T.profile_families("Warehouse Associate") == {"warehouse"}
    assert T.profile_families("", "Data Engineer") == {"data_engineer"}
    assert T.parse_query("warehouse", {"warehouse"}).concepts[0].words == ("warehouse",)
    assert T.parse_query("warehouse", {"data_engineer"}).concepts[0].words == ("warehouse~it",)
    sup = T.parse_query("support", {"system_admin"}).concepts[0]
    assert sup.words == ("support~tech",) and ("support",) in {a.toks for a in sup.alts}  # the other sense, lower
    # the words typed win over the role
    assert T.parse_query("data warehouse", {"warehouse"}).concepts[0].words == ("data", "warehouse~it")
    assert T.parse_query("warehouse associate", {"data_engineer"}).concepts[0].words[0] == "warehouse"


def test_a_job_without_context_takes_its_title_sense():
    # the live bug: a DevOps Architect with "Warehouse" in its skills and description
    j = {"title": "DevOps Architect", "skills": ["AWS", "Warehouse"], "company": {"name": "Cloudtech"},
         "description": "Run the cloud platform and the warehouse that feeds our reports."}  # fmt: skip
    k = set(T.search_field(j)["k"])
    assert "warehouse~it" in k and "warehouse" not in k and "fam:warehouse" not in k
    assert "warehouse~it" in T.fields_of({**j, "search": None}).s
    # Salesforce Developer: "Sales" in the skills is Sales Cloud (a context word in the title)
    j = {"title": "Salesforce Developer", "skills": ["Sales", "Apex"], "company": {"name": "Crmworks"}}
    assert "sales~crm" in T.fields_of({**j, "search": None}).s
    # a warehouse job keeps the plain word, whatever its description says
    j = {"title": "Warehouse Executive", "skills": ["Inventory"], "company": {"name": "Bluedart"},
         "description": "Keep the warehouse stock records. Basic SQL and data entry."}  # fmt: skip
    assert {"warehouse", "fam:warehouse"} <= set(T.search_field(j)["k"])
    assert T.job_senses(["warehouse", "executive"], {"warehouse"}) == {}


def test_ranking_puts_the_logistics_job_first():
    t = now()

    def job(i, title, skills=(), desc=""):
        d = {"_id": i, "title": title, "skills": list(skills), "company": {"name": "Acme"}, "description": desc,
             "posted_at": t - timedelta(days=1 if i.startswith("it") else 20), "updated_at": t}  # fmt: skip
        return {**d, "search": T.search_field(d)}

    jobs = [job("it1", "Advisor, Software Development Engineering", ["Data Warehouse", "SQL"],
                "Design our enterprise data warehouse."),
            job("it2", "DevOps Architect", ["Warehouse", "AWS"], "Run the warehouse on Snowflake."),
            job("wh1", "Warehouse Associate", ["Picking"], "Pick and pack at the warehouse.")]  # fmt: skip
    q = T.parse_query("warehouse")
    res = {j["_id"]: S.score(j, q, t) for j in jobs}
    assert res["wh1"][1] and not res["it1"][1] and not res["it2"][1]  # only the warehouse job is a match
    assert not res["it1"][2] and not res["it2"][2]  # and the IT ones are not even description-only (nearby) matches
    q = T.parse_query("data warehouse")
    res = {j["_id"]: S.score(j, q, t) for j in jobs}
    assert res["it1"][1] and res["it2"][1] and not res["wh1"][2]


def test_known_words_and_typo_fixes_never_show_a_sense_mark():
    assert not [w for w in T.known_words() if T.SENSE in w]
    assert T.plain("warehouse~it") == "warehouse" and T.plain("warehouse") == "warehouse"
    fixed = S.corrected(T.parse_query("data warehose"), {"warehose": "warehouse"})
    assert fixed.concepts[0].words == ("data", "warehouse~it")


def test_every_sense_in_the_table_is_well_formed():
    fams = T.families()
    amb = T.ambiguous()
    assert {"warehouse", "sales", "support", "driver", "operator", "security", "delivery", "architect"} <= set(amb)
    for w, a in amb.items():
        assert len(a.senses) >= 2 and 0 <= a.other_weight <= 1, w
        for s in a.senses:
            assert s.families and s.families <= set(fams), (w, s.id, s.families - set(fams))
        for s in a.senses[1:]:
            assert s.before or s.after or s.near, (w, s.id)  # a later sense needs words that pick it


def test_fast_no_ai_calls():
    """Parsing a search and indexing a job are plain table lookups: well under a millisecond each."""
    T.parse_query("warm up")
    start = time.perf_counter()
    for _ in range(500):
        T.parse_query("data warehouse jobs in pune")
        T.tokens("Senior Linux Device Driver Engineer - Embedded, Bengaluru")
    assert (time.perf_counter() - start) / 500 < 0.002


# --- the technician family split (PM live test: "fitter" as an ITI fitter ranked "Technician - Cardiology" first) ---


def test_iti_trades_and_medical_technicians_are_separate_families():
    fams = T.families()
    assert "medical_technician" in fams and fams["technician"].label == "ITI trades / technician"
    for title, want, never in (("Technician - Cardiology", "medical_technician", "technician"),
                               ("Lab Technician", "medical_technician", "technician"),
                               ("Radiology Technician", "medical_technician", "technician"),
                               ("X-Ray Technician", "medical_technician", "technician"),
                               ("OT Technician", "medical_technician", "technician"),
                               ("Maintenance Technician", "technician", "medical_technician"),
                               ("ITI Fitter", "technician", "medical_technician"),
                               ("Welder", "technician", "medical_technician"),
                               ("Technician", "technician", "medical_technician")):  # fmt: skip
        hits = T.family_hits(T.tokens(title))
        assert want in hits and never not in hits, (title, hits)
    # similar-role expansion stays inside the family: "fitter" reaches the ITI trades, never the medical ones
    alts = {a.toks for a in T.parse_query("fitter").concepts[0].alts}
    assert ("fam:technician",) in alts and ("fam:medical_technician",) not in alts
    assert "medical_technician" not in fams["technician"].related
    assert "technician" not in fams["medical_technician"].related


def test_fitter_never_ranks_a_cardiology_technician():
    t = now()

    def job(i, title, skills=(), desc=""):
        d = {"_id": i, "title": title, "skills": list(skills), "company": {"name": "Acme"}, "description": desc,
             "posted_at": t - timedelta(days=1 if i == "med" else 20), "updated_at": t}  # fmt: skip
        return {**d, "search": T.search_field(d)}

    med = job("med", "Technician - Cardiology", ["ECG"], "Assist cardiologists at our hospital.")
    weld = job("weld", "Welder", ["Arc welding"], "ITI welder for fabrication.")
    q = T.parse_query("fitter", T.profile_families("ITI Fitter"))
    assert not S.score(med, q, t)[2]  # not a match, not even nearby
    assert S.score(weld, q, t)[1]  # a similar ITI trade is
