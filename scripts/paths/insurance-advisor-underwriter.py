#!/usr/bin/env python3
"""Insurance Advisor / Underwriter: writes the roadmap and quiz JSON.

python3 scripts/paths/insurance-advisor-underwriter.py            write both files
python3 scripts/paths/insurance-advisor-underwriter.py --verify   also re-calculate every number question (exact fractions) and compare
"""

import json
import re
import sys
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "src" / "content"


def sl(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40].strip("-")


def yt(name, handle, lang="English"):
    return {"kind": "youtube", "title": name, "channel": name, "url": f"https://www.youtube.com/@{handle}", "lang": lang}


def web(title, url, note=""):
    return {"kind": "web", "title": title, "url": url, **({"note": note} if note else {})}


def nm7(title, to, note=""):
    return {"kind": "nm7", "title": title, "url": to, **({"note": note} if note else {})}


def groups(n, gs):
    return [{"label": label, "topics": [{"id": f"s{n}-{sl(t)}", "title": t} for t in topics]} for label, topics in gs]


def step(n, title, time, gs, tips, resources, milestone="", note=""):
    return {"n": n, "title": title, "time": time, "groups": groups(n, gs), "tips": tips, "resources": resources,
            "id": f"s{n}", "milestone": milestone, "note": note}


def projects_step(time, milestone, note, demo_label, projects, tips, resources):
    return {"n": 9, "title": "Projects", "time": time, "milestone": milestone, "note": note, "demoLabel": demo_label,
            "projects": projects, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
            "tips": tips, "resources": resources, "id": "s9"}


def interview_step(time, framework, rounds, tips):
    return {"n": 10, "title": "Interview preparation on Nm7", "time": time, "framework": framework,
            "groups": groups(10, [("Rounds", rounds)]), "tips": tips,
            "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                          nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
            "id": "s10", "milestone": "", "note": ""}


def proj(title, brief):
    return {"id": f"s9-{sl(title)}", "title": title, "brief": brief}


# ---------------------------------------------------------------- number helpers (used by --verify)

def inr(x):
    """Indian digit grouping with the rupee sign: 150000 -> '₹1,50,000'. Keeps up to 2 decimals if not whole."""
    x = F(x)
    neg = x < 0
    x = abs(x)
    whole = int(x)
    frac = x - whole
    s = str(whole)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    if frac:
        s += f"{float(frac):.2f}"[1:]
    return ("-" if neg else "") + "₹" + s


def npv(rate, flows):
    return sum(F(c) / (1 + F(rate)) ** t for t, c in enumerate(flows))


def irr(flows):
    lo, hi = -0.99, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        v = sum(c / (1 + mid) ** t for t, c in enumerate(flows))
        if v > 0:
            lo = mid
        else:
            hi = mid
    return mid


def emi(principal, annual_pct, months):
    r = annual_pct / 100 / 12
    return principal * r * (1 + r) ** months / ((1 + r) ** months - 1)


def emi_rate(principal, instalment, months):
    """Yearly reducing-balance rate (%) that gives this monthly instalment."""
    lo, hi = 1e-9, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if emi(principal, mid * 1200, months) < instalment:
            lo = mid
        else:
            hi = mid
    return mid * 1200


def num(x, d=2):
    """Plain number text: whole numbers without decimals, else rounded to d places."""
    x = F(x)
    if x.denominator == 1:
        return str(x.numerator)
    return f"{float(x):.{d}f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- quiz

SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, chk=None):
    """level e/m/h; chk: a Python expression that must evaluate to `correct` (checked with --verify)."""
    level = {"e": "easy", "m": "medium", "h": "hard"}[level]
    if q.endswith("..."):
        q = q[:-3] + "…"
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, chk=chk)


def build_quiz(QS, TASKS):
    out = {"passPct": 70, "steps": {}}
    for k in range(1, 10):
        sid = f"s{k}"
        key, qs = QS[sid]
        assert len(qs) == (5 if k == 9 else 10), (sid, len(qs))
        if k < 9:
            assert sum(x["level"] == "hard" for x in qs) == 2, sid
            assert len(TASKS[sid]) == 2, sid
        items = []
        for i, x in enumerate(qs):
            assert len(x["wrong"]) == 3 and len({x["correct"], *x["wrong"]}) == 4, (sid, i, x["q"])
            slot = SLOTS[(i + k) % len(SLOTS)]
            opts = list(x["wrong"])
            opts.insert(slot, x["correct"])
            items.append({"id": f"{key}-{i + 1}", "level": x["level"], "q": x["q"], "code": "", "options": opts, "answer": slot, "why": x["why"]})
        out["steps"][sid] = {"key": key, "questions": items, "tasks": TASKS.get(sid, []) if k < 9 else []}
    return out


def verify(QS):
    bad = 0
    env = {"F": F, "inr": inr, "npv": npv, "irr": irr, "emi": emi, "emi_rate": emi_rate, "num": num, "round": round}
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            if not x["chk"]:
                continue
            got = eval(x["chk"], env)  # noqa: S307 - our own constant expressions
            ok = got == x["correct"]
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {key}-{i + 1}: got {got!r} want {x['correct']!r}")
    return bad


def write(role, road, QS, TASKS):
    topics = sum(len(g["topics"]) for s in road["steps"] for g in s["groups"])
    ids = [t["id"] for s in road["steps"] for g in s["groups"] for t in g["topics"]]
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    road["line"] = road["line"].replace("{TOPICS}", str(topics))
    (OUT / "roadmaps" / f"{role}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{role}.json").write_text(json.dumps(build_quiz(QS, TASKS), indent=2, ensure_ascii=False) + "\n")
    print(role, "topics", topics)
    if "--verify" in sys.argv:
        sys.exit(1 if verify(QS) else 0)


# ---------------------------------------------------------------- shared resources
XL = web("Excel help and learning (Microsoft, free)", "https://support.microsoft.com/en-us/excel")
XL_FUNCS = web("Excel functions by category (Microsoft)", "https://support.microsoft.com/en-us/office/excel-functions-by-category-5f91f4e9-7b42-46d2-9bd1-63f26a86c0eb")
PPT = web("PowerPoint help and learning (Microsoft, free)", "https://support.microsoft.com/en-us/powerpoint")
PBI = web("Power BI training (Microsoft Learn, free)", "https://learn.microsoft.com/en-us/training/powerplatform/power-bi")
INVESTOPEDIA = web("Investopedia (finance terms explained)", "https://www.investopedia.com/")
VARSITY = web("Zerodha Varsity (free modules)", "https://zerodha.com/varsity/")
DAMODARAN = web("Damodaran Online: valuation data and notes (NYU Stern)", "https://pages.stern.nyu.edu/~adamodar/")
CFI = web("Corporate Finance Institute: free resources", "https://corporatefinanceinstitute.com/resources/")
KHAN_FIN = web("Finance and capital markets (Khan Academy, free)", "https://www.khanacademy.org/economics-finance-domain/core-finance")
NPTEL = web("NPTEL courses (free, IIT faculty)", "https://nptel.ac.in/")
SWAYAM = web("SWAYAM (free government courses)", "https://swayam.gov.in/")
ICAI_AS = web("ICAI: Accounting Standards (free)", "https://www.icai.org/post/accounting-standards")
ICAI = web("ICAI (Institute of Chartered Accountants of India)", "https://www.icai.org/")
ICAI_BOS = web("ICAI Board of Studies: free study material", "https://boslive.icai.org/")
MCA = web("Ministry of Corporate Affairs (company filings and laws)", "https://www.mca.gov.in/")
SEBI = web("SEBI (Securities and Exchange Board of India)", "https://www.sebi.gov.in/")
SEBI_INV = web("SEBI investor education", "https://investor.sebi.gov.in/")
BSE = web("BSE India: company filings and annual reports", "https://www.bseindia.com/")
NSE = web("NSE India: company announcements", "https://www.nseindia.com/")
NISM = web("NISM certifications", "https://www.nism.ac.in/")
CFA = web("CFA Institute", "https://www.cfainstitute.org/")
SCREENER = web("Screener.in (free company financials)", "https://www.screener.in/")
RBI = web("Reserve Bank of India", "https://www.rbi.org.in/")
RBI_MD = web("RBI Master Directions", "https://www.rbi.org.in/Scripts/BS_ViewMasterDirections.aspx")
RBI_FE = web("RBI financial education", "https://www.rbi.org.in/FinancialEducation/")
NPCI = web("NPCI: UPI, IMPS and other payment systems", "https://www.npci.org.in/")
IIBF = web("IIBF (JAIIB, CAIIB and banking certificates)", "https://www.iibf.org.in/")
IBPS = web("IBPS (bank recruitment exams)", "https://www.ibps.in/")
DICGC = web("DICGC (deposit insurance)", "https://www.dicgc.org.in/")
RBI_CMS = web("RBI complaint management system", "https://cms.rbi.org.in/")
CIBIL = web("TransUnion CIBIL", "https://www.cibil.com/")
CRISIL = web("CRISIL Ratings", "https://www.crisilratings.com/")
ICRA = web("ICRA", "https://www.icra.in/")
CARE = web("CareEdge Ratings", "https://www.careratings.com/")
GST = web("GST portal", "https://www.gst.gov.in/")
GST_TUT = web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/")
CBIC = web("CBIC GST", "https://cbic-gst.gov.in/")
GST_COUNCIL = web("GST Council", "https://gstcouncil.gov.in/")
EINV = web("E-invoice portal", "https://einvoice1.gst.gov.in/")
EWB = web("E-way bill portal", "https://ewaybillgst.gov.in/")
ITD = web("Income Tax e-filing portal", "https://www.incometax.gov.in/iec/foportal/")
ITD_TUT = web("Income Tax Department: tutorials", "https://www.incometax.gov.in/iec/foportal/help/all-topics/videos")
ITD_INDIA = web("Income Tax Department: Acts, rules and notifications", "https://incometaxindia.gov.in/")
TRACES = web("TRACES (TDS) help", "https://www.tdscpc.gov.in/en/home.html")
TALLY = web("TallyPrime help and learning", "https://help.tallysolutions.com/")
IRDAI = web("IRDAI (insurance regulator)", "https://irdai.gov.in/")
BIMA = web("Bima Bharosa (IRDAI grievance portal)", "https://bimabharosa.irdai.gov.in/")
OMBUDSMAN = web("Council for Insurance Ombudsmen", "https://www.cioins.co.in/")
III = web("Insurance Institute of India", "https://www.insuranceinstituteofindia.com/")
POLICYHOLDER = web("IRDAI policyholder education", "https://policyholder.gov.in/")
NCFE = web("NCFE (National Centre for Financial Education)", "https://www.ncfe.org.in/")
NFRA = web("NFRA (National Financial Reporting Authority)", "https://nfra.gov.in/")
IFRS = web("IFRS Foundation", "https://www.ifrs.org/")
IIA = web("The Institute of Internal Auditors", "https://www.theiia.org/")
COSO = web("COSO (internal control framework)", "https://www.coso.org/")
FIU = web("FIU-IND (Financial Intelligence Unit - India)", "https://fiuindia.gov.in/")
YALE_MKT = web("Financial Markets, Yale (Coursera, free to audit)", "https://www.coursera.org/learn/financial-markets-global")
WHARTON_CF = web("Introduction to Corporate Finance, Wharton (Coursera, free to audit)", "https://www.coursera.org/learn/wharton-finance")
MIT_FIN = web("Finance Theory I (MIT OpenCourseWare, free)", "https://ocw.mit.edu/courses/15-401-finance-theory-i-fall-2008/")

Y_RACHANA = yt("CA Rachana Phadke Ranade", "CARachanaRanade")
Y_GURUKUL = yt("Commerce Gurukul", "CommerceGurukul", "Hindi")
Y_EDU91 = yt("Edu91", "Edu91", "Hindi")
Y_VARSITY = yt("Zerodha Varsity", "ZerodhaVarsity")
Y_DAMODARAN = yt("Aswath Damodaran", "AswathDamodaranonValuation")
Y_KENJI = yt("Kenji Explains", "KenjiExplains")
Y_WSP = yt("Wall Street Prep", "WallStreetPrep")
Y_LLA = yt("Labour Law Advisor", "LabourLawAdvisor", "Hindi")
Y_PRANJAL = yt("Pranjal Kamra", "PranjalKamra", "Hindi")
Y_ASSETYOGI = yt("Asset Yogi", "AssetYogi", "Hindi")
Y_ADDA = yt("Adda247", "Adda247", "Hindi")
Y_KHAN = yt("Khan Academy", "khanacademy")
Y_BAGEL = yt("The Plain Bagel", "ThePlainBagel")
Y_SHARAN = yt("Finance With Sharan", "FinancewithSharan")
Y_LEILA = yt("Leila Gharani", "LeilaGharani")
Y_CHANDOO = yt("Chandoo", "chandoo_")
Y_MOTH = yt("MyOnlineTrainingHub", "MyOnlineTrainingHub")
Y_EXCELISFUN = yt("ExcelIsFun", "excelisfun")
Y_TALLY = yt("Tally Education", "TallySolutions")
Y_GUY = yt("Guy in a Cube", "GuyInACube")


# ---------------------------------------------------------------- roadmap
ROLE = "insurance-advisor-underwriter"

S = []
S.append(step(1, "Insurance basics and principles", "2-3 weeks",
    [("Core", ["How insurance and risk pooling work", "Life, health and general insurance", "Utmost good faith, insurable interest and indemnity",
               "Proximate cause, subrogation and contribution", "Premium, sum assured and sum insured", "Parts of a policy document", "IRDAI and its role"]),
     ("Advanced", ["Reinsurance basics", "Intermediaries: agents, brokers, banks and web aggregators", "Public and private insurers in India", "Insurance and tax basics",
                   "Reading a policy wording end to end"])],
    dict(pro=["Read one real policy wording fully, exclusions included, before you sell or underwrite anything.", "Explain each principle with a one-line example from daily life."],
         avoid=["Learning product names before you understand the principles.", "Telling customers 'everything is covered'."],
         edge=["Explaining average clause with a shop fire example", "Showing a customer the exclusions page before they sign"]),
    [IRDAI, POLICYHOLDER, III, Y_LLA, Y_ASSETYOGI, Y_PRANJAL],
    note="Advisors sell and serve; underwriters judge risk. Both need the same base, so everyone starts here."))
S.append(step(2, "Life insurance products", "2-3 weeks",
    [("Core", ["Term insurance", "Endowment and money-back plans", "ULIPs", "Whole life, pension and annuity plans", "Riders", "Human life value and needs analysis",
               "What drives life premiums"]),
     ("Advanced", ["Surrender value and paid-up value", "Free-look period", "Nomination and assignment", "Reviving lapsed policies", "Group life insurance"])],
    dict(pro=["Start every life insurance talk with the cover the family needs, then the budget.", "Show term cover and savings products separately so the customer sees the trade-off."],
         avoid=["Selling a savings plan with tiny cover to a young family with loans.", "Hiding surrender charges or lock-ins."],
         edge=["A simple needs analysis a customer understands in 5 minutes", "Explaining paid-up value to a customer who wants to stop paying"]),
    [POLICYHOLDER, IRDAI, Y_LLA, Y_ASSETYOGI, Y_PRANJAL]))
S.append(step(3, "Health and general insurance products", "2-3 weeks",
    [("Core", ["Individual and family floater health plans", "Waiting periods, co-pay, sub-limits and room rent limits", "Cashless and reimbursement claims",
               "Motor insurance: third-party and own damage", "IDV and no claim bonus", "Home and shop insurance", "Travel and personal accident insurance"]),
     ("Advanced", ["Critical illness and top-up plans", "Group health and corporate policies", "Fire, marine and liability basics", "Crop insurance basics (PMFBY)",
                   "Health insurance portability"])],
    dict(pro=["Compare policies on features (waiting periods, sub-limits, co-pay, network) rather than on premium alone.", "Ask customers about existing group cover from their employer."],
         avoid=["Recommending the cheapest plan without checking its limits.", "Giving any medical opinion; you explain policy terms, not health."],
         edge=["Explaining room rent limits with a clear example", "Building a base plus top-up structure on a tight budget"]),
    [POLICYHOLDER, IRDAI, Y_LLA, Y_ASSETYOGI],
    milestone="Insurance Advisor, Relationship Manager (insurance)"))
S.append(step(4, "Selling and advising", "2-3 weeks",
    [("Core", ["Agent licensing and the pre-licensing exam", "Needs-based selling", "Fact-finding with customers", "Explaining products simply", "Handling objections",
               "Benefit illustrations and disclosures", "Follow-ups and renewals"]),
     ("Advanced", ["Mis-selling and how to avoid it", "Digital and online selling", "Serving senior citizens and first-time buyers", "Building a client base ethically",
                   "Code of conduct for intermediaries"])],
    dict(pro=["Ask about dependants, income, loans and existing cover before naming any product.", "Write down what you advised and why, and share it with the customer."],
         avoid=["Promising returns on market-linked plans.", "Pushing a product because it pays a higher commission."],
         edge=["Turning a 'no' into a referral by being honest", "Renewal rates that stay high because customers trust you"]),
    [III, IRDAI, BIMA, Y_PRANJAL, Y_LLA]))
S.append(step(5, "Life and health underwriting basics", "3 weeks",
    [("Core", ["What underwriting is", "Proposal forms and disclosures", "Medical reports as underwriting inputs", "Financial underwriting",
               "Risk classes: standard, substandard and decline", "Loadings, exclusions and postponements", "Underwriting guidelines and authority limits"]),
     ("Advanced", ["Moral hazard and fraud signs", "Occupational and lifestyle risks", "Reinsurance and retention limits", "Automated underwriting rules", "Group underwriting"])],
    dict(pro=["Follow the insurer's underwriting manual and write the reason for every decision.", "Check that the cover asked for fits the person's income and needs."],
         avoid=["Deciding cases above your authority limit.", "Giving health advice to proposers; refer medical questions to the insurer's medical team."],
         edge=["Spotting over-insurance that points to fraud", "Writing decision notes a reviewer agrees with on first read"]),
    [IRDAI, III, Y_LLA, Y_ASSETYOGI],
    note="Underwriters read medical reports only as risk inputs under the insurer's rules and with its medical team; this path teaches the job process, not medicine."))
S.append(step(6, "General insurance underwriting and rating", "2-3 weeks",
    [("Core", ["Motor underwriting and premiums", "Property and fire underwriting basics", "Risk inspection reports", "Under-insurance and the average clause", "Deductibles",
               "Claims ratio and loss experience", "Pricing basics"]),
     ("Advanced", ["Marine cargo basics", "Liability insurance basics", "Catastrophe risk", "Burning cost method", "Renewal underwriting"])],
    dict(pro=["Read the inspection report and claims history before you look at the price.", "Check the sum insured against the real value to avoid under-insurance."],
         avoid=["Matching a competitor's price on a risk you have not assessed.", "Renewing a loss-making account without changing terms."],
         edge=["Using a deductible to make a hard risk insurable", "Explaining a premium increase with loss data a client accepts"]),
    [IRDAI, III, XL, Y_LLA]))
S.append(step(7, "Claims, service and grievances", "2 weeks",
    [("Core", ["Claims process from intimation to settlement", "Claim documents", "Claim settlement ratio", "Surveyors and loss assessors", "TPAs in health insurance",
               "Grievance redressal and Bima Bharosa", "Insurance Ombudsman"]),
     ("Advanced", ["Fraud signs in claims", "Claim rejections and their reasons", "Early death claims", "Talking to customers during claims", "Claim service timelines"])],
    dict(pro=["Tell customers at the time of sale exactly what to do and whom to call when a claim happens.", "Give a reference number and a next-step date in every claim update."],
         avoid=["Promising a claim will be paid before it is assessed.", "Ignoring claim complaints; they reach the Ombudsman."],
         edge=["Helping a family file a death claim with every document on the first try", "Catching a staged motor claim from photos and dates"]),
    [BIMA, OMBUDSMAN, POLICYHOLDER, Y_LLA, Y_ASSETYOGI]))
S.append(step(8, "Regulation, ethics and tools", "2 weeks",
    [("Core", ["IRDAI regulations overview", "KYC and AML in insurance", "Policyholder protection", "Customer data privacy", "Excel for premium and portfolio work",
               "CRM and policy admin systems", "Professional ethics"]),
     ("Advanced", ["Insurance Institute of India exams", "Actuarial basics for non-actuaries", "Insurance analytics", "Persistency and why it matters", "Keeping up with IRDAI circulars"])],
    dict(pro=["Check IRDAI's site for new circulars every month.", "Keep customer health and financial data on approved systems only."],
         avoid=["Sharing customer data on personal phones or chats.", "Using outdated product rules after a regulation change."],
         edge=["A persistency report that shows which sales channels need help", "Passing the Licentiate exam early in your career"]),
    [IRDAI, III, XL, Y_LEILA, Y_CHANDOO],
    milestone="Underwriter (trainee), Senior Insurance Advisor"))

PROJECTS = [
    proj("Needs analysis and recommendation for 3 families",
         "Do a needs analysis for three made-up families (young couple in Pune, single parent in Lucknow, retired couple in Kochi) and recommend life, health and other cover with reasons."),
    proj("Underwriting casebook",
         "Make 10 made-up proposals (life, health and motor) and write the decision for each: accept, load, exclude, postpone or decline, with the reason and the guideline used."),
    proj("Health and motor policy comparison",
         "Compare 3 health policies and 3 motor policies on features (waiting periods, sub-limits, co-pay, add-ons, IDV, NCB), with brand names hidden, for one made-up customer."),
    proj("Claims guide and tracker",
         "A one-page claims guide for customers (health, motor, life) and an Excel tracker with claim stages, documents pending and days open."),
]
S.append(projects_step("2-3 weeks", "Insurance Advisor (fresher), Underwriting Trainee",
    "A project ticks only when you add its file link and a short video or screenshots link.", "File or video link", PROJECTS,
    dict(pro=["Use made-up customers and data that looks real.", "Show your reasons for every recommendation and decision."],
         avoid=["Real customers' health or policy details.", "Recommendations that ignore the customer's budget."],
         edge=["A 3-minute role-play video of a needs analysis", "An underwriting note a senior would sign"]),
    [POLICYHOLDER, XL]))
S.append(interview_step("1-2 weeks", "Customer -> Risk -> Need -> Product -> Disclosure -> Service",
    ["Insurance principles", "Product knowledge", "Sales role-play", "Underwriting case", "Claims and grievances", "Explaining your own projects"],
    dict(pro=["Practise a 3-minute needs analysis role-play with a friend.", "Explain one underwriting decision with the guideline behind it."],
         avoid=["Promising returns or claims in a role-play.", "Guessing regulation numbers; say you would check IRDAI's latest rules."],
         edge=["Handling an objection honestly without pushing", "Walking through a claim you helped with, start to finish"])))

road = {
    "id": ROLE, "title": "Insurance Advisor / Underwriter",
    "line": "Help people pick the right insurance and judge insurance risk: principles, life, health and general products, needs-based selling, underwriting, rating, claims, grievances and IRDAI rules. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Right cover, honest advice, fair decisions.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate (B.Com, BBA, B.Sc, BA) or student", "time": "3-4 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in insurance sales, banking or customer service", "time": "6-8 weeks", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already advises customers or handles underwriting or claims", "time": "4-6 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Relationship Manager (bancassurance), Sales Officer, Policy Servicing, Claims Executive and Underwriting Trainee roles at life, health and general insurers. Many start in sales or service and move into underwriting.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Explain insurance principles with simple examples", "Recommend life, health and general cover based on needs", "Sell honestly with clear disclosures",
               "Make underwriting decisions with reasons", "Guide customers through claims and complaints", "Follow IRDAI rules and protect customer data"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
QS = {}
QS["s1"] = ("ins", [
    Q("e", "Insurance works mainly by...", "Pooling the risks of many to pay the losses of a few",
      ["Guaranteeing a profit to every policyholder at the end of each year", "Letting the insurer keep all premiums without paying claims", "Saving each customer's premium in a separate fixed deposit"], "Many people pay small premiums so the few who suffer losses can be paid."),
    Q("e", "The principle of utmost good faith means...", "Both sides must honestly disclose all material facts",
      ["Only the insurer must share its yearly profit details with customers", "The customer may keep back any fact the agent forgot to ask about", "Claims are paid even if facts were knowingly hidden at proposal stage"], "Hiding material facts can affect the policy and claims."),
    Q("e", "Insurable interest means...", "The buyer would lose money if the event happens",
      ["The buyer finds the insurer's products interesting", "The buyer earns interest on the premium paid", "Anyone can insure a stranger's house and gain from it"], "Without a real financial stake, there is no insurable interest."),
    Q("m", "The principle of indemnity says...", "The insured is put back in the same financial position, not a better one",
      ["The insured always receives the full sum insured, whatever the actual loss", "The insured gets double the loss as a reward for staying claim-free", "The insurer pays back the agent's commission when a claim happens"], "It applies to general insurance, where losses can be measured."),
    Q("m", "Subrogation means...", "After paying, the insurer can recover the loss from the party at fault",
      ["The insured can claim the full loss separately from each of their insurers", "The agent may sign the proposal form for the customer when they are busy", "The insurer may cancel any policy right after paying even one small claim"], "The insured can't be paid twice for the same loss."),
    Q("m", "Contribution applies when...", "The same risk is insured with more than one insurer",
      ["A customer pays premium in more than one instalment", "Two agents share the commission on one policy", "A policy has more than one nominee"], "The insurers share the loss so the insured is not paid more than the loss."),
    Q("e", "Who regulates insurance in India?", "IRDAI",
      ["SEBI", "RBI", "PFRDA"], "The Insurance Regulatory and Development Authority of India."),
    Q("m", "In a health policy, the sum insured is...", "The most the insurer pays in a policy year",
      ["The premium the customer pays each year", "The amount the hospital charges per day", "The bonus added to the cover after each claim-free year"], "Bills above it are paid by the policyholder."),
    Q("h", "A shop's stock worth ₹10 lakh is insured for only ₹6 lakh. A fire causes a loss of ₹5 lakh. With an average clause, how much is paid?", "₹3 lakh",
      ["₹5 lakh", "₹6 lakh", "₹2 lakh"], "Paid = loss x sum insured / value = 5 x 6 / 10 = 3 lakh.", "'₹' + num(F(5 * 6, 10)) + ' lakh'"),
    Q("h", "A claim comes in, and the insurer finds the person hid a known illness when buying the policy. Which principle is at the centre of the review?", "Utmost good faith",
      ["Subrogation", "Contribution", "Proximate cause"], "Non-disclosure of material facts is a utmost good faith issue; the law sets time limits on when a policy can be questioned."),
])
QS["s2"] = ("life", [
    Q("e", "A term insurance plan pays...", "The sum assured if the insured dies during the term",
      ["A guaranteed maturity amount even if the insured survives the full term", "Market-linked returns plus a fixed yearly bonus to the policyholder", "Hospital bills up to a limit during the policy term"], "Pure term plans usually have no maturity benefit."),
    Q("e", "A ULIP combines...", "Life cover with market-linked investment",
      ["Health cover with a bank fixed deposit", "Motor cover with a recurring deposit", "Home cover with a government pension"], "Returns depend on the funds chosen; there are charges and a lock-in."),
    Q("e", "A rider is...", "An add-on benefit bought for extra premium",
      ["A second agent who handles renewals", "The person who pays the premium", "A discount given for paying premiums yearly instead of monthly"], "Examples: accidental death or waiver of premium riders."),
    Q("m", "Which usually gives the highest life cover for the lowest premium?", "A pure term plan",
      ["An endowment plan with yearly bonuses", "A money-back plan that pays every 5 years", "A whole life plan with a guaranteed maturity amount"], "Term plans buy only protection, so they cost the least per rupee of cover."),
    Q("m", "Which change usually makes a term plan's premium higher?", "Buying it at an older age",
      ["Choosing a shorter policy term", "Being a non-smoker", "Choosing a lower sum assured"], "Risk rises with age at entry."),
    Q("m", "The free-look period lets a new policyholder...", "Return it within set days if they dislike its terms",
      ["Skip paying the first year's premium without any loss of cover", "Change the life assured to another family member at any time", "Get a free health check-up every month for the first year"], "A refund is given after allowed deductions."),
    Q("m", "A life policy lapses when...", "Premiums stay unpaid past the grace period",
      ["The nominee changes their address", "The policyholder moves to a new city", "The agent who sold it leaves the insurance company"], "Lapsed policies may be revived within set rules."),
    Q("e", "Nomination in a life policy...", "Names who receives the claim money",
      ["Decides the premium amount", "Names the agent for the policy", "Sets the policy term"], "It makes claim settlement smoother for the family."),
    Q("h", "Annual income ₹12 lakh, personal expenses ₹3 lakh and 20 working years left. Ignoring inflation and interest, what is a simple human life value estimate?", "₹1.8 crore",
      ["₹2.4 crore", "₹60 lakh", "₹1.2 crore"], "(12 - 3) x 20 = 180 lakh = 1.8 crore.", "'₹' + num(F((12 - 3) * 20, 100)) + ' crore'"),
    Q("h", "A 30-year-old sole earner has a ₹40 lakh home loan, two children and ₹50,000 a year to spare. What is the best first product?", "A term plan covering income needs and the loan",
      ["A ULIP with the biggest premium he can manage", "An endowment plan with a small cover for savings", "A child plan only, with no cover on his own life"], "Protection for dependants comes first when the budget is tight."),
])
QS["s3"] = ("hgen", [
    Q("e", "Third-party motor insurance is...", "Compulsory by law for vehicles on public roads",
      ["Optional for all private cars and two-wheelers in cities", "Needed only for new commercial vehicles", "Required only when the vehicle has a loan"], "The Motor Vehicles Act makes third-party cover mandatory."),
    Q("e", "A cashless health claim means...", "The insurer pays a network hospital directly",
      ["The patient pays the full bill and never claims", "The hospital gives free treatment", "The agent pays the bill and is paid back later by the insurer"], "The policyholder pays only what is not covered."),
    Q("e", "IDV in motor insurance is...", "The insured declared value of the vehicle",
      ["The invoice date of the vehicle", "The insurer's daily valuation fee", "The interest on the vehicle loan"], "It is roughly the current market value and the most paid for total loss or theft."),
    Q("e", "Health insurance portability lets a policyholder...", "Switch insurers and keep waiting period credit",
      ["Carry the policy to any country without informing the insurer", "Transfer the policy to a friend who needs cover", "Stop paying premiums for a year without losing cover"], "Waiting period credit is carried up to the old sum insured, as per rules."),
    Q("m", "A no claim bonus (NCB) in motor insurance is...", "An own-damage premium discount for claim-free years",
      ["A cash reward paid every year", "Extra cover for third-party injuries given free after each claim-free year", "A free service at the dealer"], "It belongs to the owner and can be carried to a new vehicle."),
    Q("m", "A 20% co-pay means...", "You pay 20% of each admissible claim",
      ["The insurer pays 20% of each claim", "Premium rises 20% after each claim", "Only 20% of hospitals in your city are in the insurer's network"], "Co-pay lowers premium but adds cost at claim time."),
    Q("m", "A family floater health policy...", "Shares one sum insured among all members covered",
      ["Gives each member a separate full sum insured", "Covers only the eldest member", "Covers only hospital stays abroad"], "One big claim can use up the cover for everyone that year."),
    Q("m", "PMFBY is a government scheme for...", "Crop insurance for farmers",
      ["Health cover for factory workers", "Motor cover for taxis", "Pensions for teachers"], "Pradhan Mantri Fasal Bima Yojana covers crop losses."),
    Q("h", "A policy allows room rent of ₹5,000 a day, and the patient chose an ₹8,000 room. What can happen, apart from the extra rent?", "Related charges may be cut in proportion, as per terms",
      ["Nothing; only the extra rent is ever affected", "The whole claim is always rejected", "The insurer must pay the full bill anyway, as room choice is the patient's right"], "Read the room rent clause; it can affect more than the rent."),
    Q("h", "A top-up plan has a ₹3 lakh deductible. The admissible bill is ₹5 lakh and the base policy pays ₹3 lakh. How much does the top-up pay?", "₹2 lakh",
      ["₹5 lakh", "₹3 lakh", "₹8 lakh"], "The top-up pays above the ₹3 lakh deductible: 5 - 3 = 2.", "'₹' + num(5 - 3) + ' lakh'"),
])
QS["s4"] = ("advise", [
    Q("e", "To sell insurance as an individual agent, a person needs...", "Training, the pre-licensing exam and an insurer's appointment",
      ["Only a bank account and a phone", "A law degree and five years in a hospital", "Permission from the local police station and a trade licence from the city"], "Rules for agents are set by IRDAI."),
    Q("e", "Needs-based selling starts with...", "Understanding the customer's goals, family and income",
      ["The product with the highest commission this month", "A list of the insurer's best-selling plans", "The customer's favourite brand of phone"], "Need first, product second."),
    Q("e", "A benefit illustration shows...", "Projected benefits, guaranteed and not guaranteed",
      ["The agent's commission and targets for the year", "The insurer's share price over five years", "Only the best possible return, with no conditions or assumptions"], "Non-guaranteed figures are at assumed rates, not promises."),
    Q("m", "A customer says, 'Insurance is a waste; I never claim.' What is a good reply?", "It shields the family from a loss too big to bear",
      ["Claims are always paid in double in the first year of any policy", "You will surely make a profit on the premium", "Insurance is required for every bank account"], "Explain protection honestly, without false promises."),
    Q("m", "Which is mis-selling?", "Promising fixed returns on a market-linked plan",
      ["Explaining exclusions before the sale", "Giving the customer the full policy wording before they sign", "Recording the customer's needs"], "Market-linked returns are never guaranteed."),
    Q("m", "Why do renewal reminders matter?", "A lapse can cost cover and built-up benefits",
      ["Reminders raise the premium for the next year by a fixed amount", "Insurers fine agents who send reminders", "Renewals happen automatically in every case"], "In health insurance, continuity also protects waiting period credit."),
    Q("m", "What is the lock-in period of a ULIP?", "5 years",
      ["1 year", "15 years", "No lock-in"], "Money can't be withdrawn before 5 years."),
    Q("e", "In a fact-find, which details matter most?", "Dependants, income, loans and existing cover",
      ["Favourite holiday spots and cars", "The customer's social media likes", "The names of their neighbours"], "These decide how much cover is needed."),
    Q("h", "A customer earns ₹6 lakh a year, and an agent proposes ₹2.5 lakh a year in premiums for 15 years. What is the concern?", "The premium is unaffordable and the plan may lapse",
      ["The premium is too low for such a high income", "The customer will surely get a big bonus", "Nothing; a higher premium always means better cover and returns"], "Over 40% of income in premiums is a clear suitability problem."),
    Q("h", "A customer insists on hiding his smoking habit to lower the premium. What do you do?", "Refuse false details and explain the claim risk",
      ["Fill it as he wants, since the form is his own declaration", "Write 'occasional' to keep him happy", "Skip that question in the form"], "False disclosure can lead to claim rejection; agents must not help."),
])
QS["s5"] = ("uw", [
    Q("e", "Underwriting is...", "Judging a proposal's risk to set terms",
      ["Writing the insurer's advertisements", "Collecting premiums from customers", "Paying claims to hospitals and garages after a loss"], "It decides terms and price for each risk."),
    Q("e", "Why is the proposal form important?", "It records the facts used to judge the risk",
      ["It decides the agent's commission", "It is only for the customer's own records and is never checked", "It replaces the policy document"], "Wrong facts in it can affect claims."),
    Q("e", "A 'standard' risk is...", "Accepted at normal rates with no special terms",
      ["Always declined", "Accepted only with a large loading", "Accepted only after a 5-year wait"], "Most proposals fall in this class."),
    Q("m", "An extra premium charged for higher risk is called...", "A loading",
      ["A rider", "A bonus", "A deductible"], "Loadings are set by the insurer's guidelines."),
    Q("m", "Financial underwriting checks...", "That the cover fits the person's income",
      ["The person's blood group", "The insurer's own profit", "The agent's sales target and the branch's monthly business plan"], "Cover far above need is a risk sign."),
    Q("m", "When is a decision postponed?", "When the risk can't be judged yet",
      ["When the agent is on leave", "When the customer pays the first premium by cheque", "When the policy is renewed"], "The case is reviewed after a set time."),
    Q("m", "Moral hazard means...", "Risk from the insured's conduct or intent",
      ["Risk from earthquakes and floods", "Risk that the insurer's computer systems fail during a claim", "Risk of interest rates changing"], "Physical hazards are about the object; moral hazard is about people."),
    Q("e", "Underwriting authority limits mean...", "Each underwriter can approve cases only up to a set level",
      ["Customers can buy only one policy", "Agents decide all cases", "There is no limit on any decision"], "Bigger or riskier cases go to senior underwriters."),
    Q("h", "A proposal asks for ₹5 crore of term cover from a person declaring ₹4 lakh income. What do you do?", "Ask for income proof; the cover is far above need",
      ["Accept it, since a bigger policy means more premium", "Reduce the premium to make the sale easier", "Approve it if the agent confirms in writing that the customer is genuine"], "Over-insurance is a classic fraud warning sign."),
    Q("h", "The base premium is ₹12,000 and a 50% loading applies for an occupation risk. What is the new premium?", "₹18,000",
      ["₹12,600", "₹24,000", "₹6,000"], "12,000 x 1.5 = 18,000.", "inr(12000 * 3 // 2)"),
])
QS["s6"] = ("genuw", [
    Q("e", "A risk inspection report helps the underwriter...", "See the property's real condition and hazards",
      ["Calculate the agent's commission", "Choose the policy colour", "Find the customer's credit score and past loan defaults"], "It shows fire safety, storage, wiring and more."),
    Q("e", "A deductible is...", "The part of each claim the insured pays first",
      ["A discount on renewal", "The insurer's profit share", "A bonus for no claims"], "Higher deductibles usually lower the premium."),
    Q("e", "The claims ratio (loss ratio) is...", "Claims incurred divided by premium earned",
      ["Premium divided by number of agents", "Claims rejected divided by claims paid", "Policies sold divided by policies lapsed"], "It shows how much of the premium goes to claims."),
    Q("m", "Claims incurred ₹72 lakh and earned premium ₹1.2 crore. What is the loss ratio?", "60%",
      ["72%", "40%", "167%"], "72 / 120 = 60%.", "num(F(72, 120) * 100) + '%'"),
    Q("m", "Under-insurance means...", "The sum insured is below the property's value",
      ["The premium is paid late", "The policy has too many riders", "The insurer has too few customers in that region to spread the risk"], "Claims may be cut under the average clause."),
    Q("m", "Which of these raises a fire policy's premium?", "Flammable goods with no fire safety",
      ["A building with sprinklers and alarms", "A good past claims record", "A higher deductible chosen by the client on every claim"], "More hazard means more risk."),
    Q("m", "Motor own-damage premium depends mainly on...", "IDV, vehicle type and age, zone and NCB",
      ["The owner's favourite colour", "The number of passengers on the last trip", "The dealer's sales target"], "These are standard rating factors."),
    Q("e", "Renewal underwriting looks at...", "Past claims and changes in the risk",
      ["Only the customer's new phone number and billing address", "The agent's leave record", "Nothing; renewals are automatic"], "A loss-making account may need new terms."),
    Q("h", "Claims on similar exposure in the last 5 years were ₹10, 14, 6, 12 and 8 lakh. With a 30% loading for expenses and margin, what premium does burning cost suggest?", "₹13 lakh",
      ["₹10 lakh", "₹18.2 lakh", "₹15 lakh"], "Average claims = 10 lakh; 10 x 1.3 = 13 lakh.", "'₹' + num(F(10 + 14 + 6 + 12 + 8, 5) * F(13, 10)) + ' lakh'"),
    Q("h", "A warehouse in a flood-prone area wants a fire policy with a flood add-on. What should the underwriter do?", "Price the flood risk and consider a deductible or limit",
      ["Accept at the normal rate to win the business", "Decline every risk in that district", "Remove the flood add-on without telling the client, to avoid the risk quietly"], "Hard risks can be insured with the right terms."),
])
QS["s7"] = ("claims", [
    Q("e", "What is the first step when a loss happens?", "Inform the insurer as soon as possible",
      ["Wait a few months to see if it gets worse", "Repair everything before telling anyone", "Cancel the policy and buy a new one"], "Late intimation can delay or complicate a claim."),
    Q("e", "A TPA in health insurance...", "Handles claims and cashless approvals",
      ["Sells policies door to door", "Sets the premium rates", "Treats patients in hospital and bills the insurer"], "Third party administrators work on the insurer's behalf."),
    Q("e", "The claim settlement ratio is...", "Claims settled as a share of claims received",
      ["Premium earned per agent", "Policies sold per month", "Claims rejected per hospital"], "Customers often compare insurers on it."),
    Q("m", "Why is a surveyor appointed in motor and property claims?", "To assess the cause and amount of the loss",
      ["To sell a new policy", "To collect the premium", "To change the policy terms"], "Surveyors are licensed and independent."),
    Q("m", "If a policyholder is unhappy with the insurer's reply to a complaint, they can approach...", "The Insurance Ombudsman",
      ["SEBI", "The RBI Ombudsman", "The GST Council"], "The Ombudsman handles complaints against insurers within its limits."),
    Q("m", "Bima Bharosa is...", "IRDAI's online system for insurance complaints",
      ["A new type of term plan", "A health card that hospitals accept for free treatment", "A tax-saving scheme"], "Customers can register and follow complaints there."),
    Q("m", "Why might a death claim in the first few years get extra checks?", "To confirm the facts disclosed at the proposal stage",
      ["Because early claims are never paid", "Because the nominee must be changed", "Because premiums are refunded first"], "Genuine claims are paid; checks protect all policyholders."),
    Q("e", "A customer asks about a claim's status every day. What is the best service?", "Give a reference number and regular updates",
      ["Tell them to stop calling", "Promise the payment will reach them tomorrow, to calm them down", "Ignore the calls"], "Clear updates cut anxiety and repeat calls."),
    Q("h", "An insurer received 10,000 claims: 9,600 settled, 300 rejected and 100 pending. What is the claim settlement ratio?", "96%",
      ["97%", "99%", "93%"], "9,600 / 10,000 = 96%.", "num(F(9600, 10000) * 100) + '%'"),
    Q("h", "Hospital bills show treatment dates when the patient's passport shows he was abroad. What do you do?", "Flag it for investigation before paying",
      ["Pay it since the bills look real", "Ask the customer to change the dates on the bills so they match", "Reject it without any review"], "Mismatched facts are a fraud sign; investigate properly."),
])
QS["s8"] = ("insreg", [
    Q("e", "Why does KYC apply to insurance?", "AML rules need insurers to know customers",
      ["It decides the policy colour", "It replaces the proposal form", "It is only for motor insurance and vehicle registration"], "KYC helps stop money laundering through policies."),
    Q("e", "Persistency means...", "The share of policies still in force after a set time",
      ["The number of claims paid", "The agent's working hours", "The insurer's share price"], "Low persistency often points to poor selling fit."),
    Q("e", "How should a customer's health details be handled?", "Kept confidential and used only for the policy",
      ["Shared in the team's WhatsApp group", "Posted on the branch notice board", "Given to other sellers for leads"], "Health data is highly sensitive."),
    Q("m", "Which body runs the Licentiate, Associate and Fellowship insurance exams?", "Insurance Institute of India",
      ["ICAI", "NISM", "IIBF"], "These exams build insurance knowledge and careers."),
    Q("m", "You need total premium by product from 2,000 policy rows. What is quickest?", "A pivot table",
      ["A pie chart only", "Adding with a calculator", "Sorting by customer name"], "Products in rows, premium summed in values."),
    Q("m", "A CRM in insurance helps to...", "Track leads, renewals and service requests",
      ["Decide claim amounts", "Set IRDAI rules", "Print currency notes"], "It keeps follow-ups from being missed."),
    Q("m", "Policyholder protection rules require...", "Disclosure of terms, exclusions and charges",
      ["Selling only the costliest plan", "Hiding exclusions until a claim, so the customer is not confused at sale", "Agents keeping policy documents"], "Customers must know what they are buying."),
    Q("e", "What does IRDAI issue?", "Regulations and circulars insurers must follow",
      ["Currency notes", "Company share certificates", "Passports"], "Check its site for the latest rules."),
    Q("h", "13th-month persistency is 70%. What does it mean?", "About 30% of policies stopped within a year",
      ["70% of claims were rejected in the first year of the policies", "Premiums grew 70%", "70% of agents left"], "Many early lapses usually mean customers bought the wrong product."),
    Q("h", "Premium grew 25% this year, but the loss ratio rose from 65% to 95%. What is the concern?", "Growth may come from underpriced risk",
      ["None; growth is always good, and the loss ratio will settle on its own", "Claims will fall on their own", "Raise agent targets further"], "Underpriced growth can bring losses."),
])
QS["s9"] = ("iproj", [
    Q("e", "Which insurance project description is strongest?", "Did needs analyses for 3 made-up families and recommended cover with sums, premiums and reasons",
      ["Know insurance", "Did an insurance project", "Interested in selling"], "Specific and checkable."),
    Q("m", "What data should your insurance projects use?", "Made-up customers and data that look real",
      ["Real customers' medical reports", "A friend's policy documents", "Screenshots from an insurer's system"], "Health and policy data must stay private."),
    Q("m", "The interviewer asks why you loaded one proposal by 50%. What is a strong answer?", "Explain the risk factor and the guideline you followed",
      ["It felt risky", "To earn more premium", "My friend suggested it"], "Decisions should rest on guidelines."),
    Q("e", "What should your claims tracker show?", "Claim stage, pending documents and days open",
      ["Only the customer's photo", "The agent's commission", "Policy colours"], "It helps nothing get stuck."),
    Q("h", "In your role-play the customer asks, 'Will my claim surely be paid?' What is a good reply?", "Explain claims follow policy terms, and show the key exclusions",
      ["Yes, always, guaranteed", "Never ask about claims", "Only if you buy two policies, so the insurer sees you as a loyal customer"], "Honesty about terms builds trust."),
])

TASKS = {
    "s1": ["Read one real health or motor policy wording (your family's, with permission) and list its 10 main exclusions in simple words.",
           "Write a one-line daily-life example for each principle: utmost good faith, insurable interest, indemnity, subrogation, contribution and proximate cause."],
    "s2": ["Compare a term plan, an endowment plan and a ULIP for a 30-year-old on cover, premium, lock-in and who it suits.",
           "Do a simple human life value calculation for 3 made-up people and suggest a cover amount for each."],
    "s3": ["Make a feature checklist for choosing a health policy (waiting periods, co-pay, sub-limits, network, restoration) and fill it for 2 policies.",
           "Explain IDV, NCB and add-ons for a made-up car owner in a one-page note."],
    "s4": ["Record a 3-minute needs analysis role-play with a friend and list what you would ask differently next time.",
           "Write honest answers to 5 common objections like 'I'll buy later' and 'My company gives cover'."],
    "s5": ["Write decision notes for 5 made-up life proposals (accept, load, exclude, postpone, decline) with the reason for each.",
           "List 8 signs of possible fraud or over-insurance in proposals and what an underwriter should check for each."],
    "s6": ["Calculate loss ratios for 5 made-up motor accounts and suggest renewal terms for each.",
           "Read a sample risk inspection report format and list 10 hazards an underwriter looks for in a warehouse."],
    "s7": ["Write a one-page claims guide for customers covering health, motor and life claims, with documents and whom to call.",
           "Build an Excel claims tracker with stages, pending documents and days open, with overdue claims highlighted."],
    "s8": ["Read the latest IRDAI circulars page and summarise 3 recent changes in simple words.",
           "Build a persistency report in Excel for a made-up sales team by month and channel."],
}


if __name__ == "__main__":
    write(ROLE, road, QS, TASKS)
