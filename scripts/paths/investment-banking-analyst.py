#!/usr/bin/env python3
"""Investment Banking Analyst: writes the roadmap and quiz JSON.

python3 scripts/paths/investment-banking-analyst.py            write both files
python3 scripts/paths/investment-banking-analyst.py --verify   also re-calculate every number question (exact fractions) and compare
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
ROLE = "investment-banking-analyst"

S = []
S.append(step(1, "Accounting for deal work", "3 weeks",
    [("Core", ["Three statements and how they link", "Ind AS and IFRS basics", "Working capital and net debt", "EBITDA and adjustments", "Non-recurring items",
               "Reading annual reports and quarterly results", "Schedule III and notes to accounts"]),
     ("Advanced", ["Consolidation and minority interest", "Lease accounting (Ind AS 116) basics", "Deferred tax basics", "Contingent liabilities", "Related party transactions"])],
    dict(pro=["Walk through the three statements for a change in depreciation, debt or inventory until you can do it in your sleep.", "Read the notes before trusting any headline number."],
         avoid=["Taking reported EBITDA at face value without checking one-offs.", "Ignoring lease liabilities and minority interest when you build net debt."],
         edge=["Building a clean 'adjusted EBITDA' bridge from the annual report", "Spotting a related party deal that changes the story"]),
    [ICAI_AS, IFRS, BSE, Y_RACHANA, Y_WSP, Y_KENJI],
    note="Most IB analysts in India join after a CA, an MBA (finance) or a few years in audit, equity research or transaction advisory."))
S.append(step(2, "Excel and PowerPoint for banking", "3 weeks",
    [("Core", ["Excel shortcuts for speed", "Formulas used in models", "Formatting standards", "Data tables and sensitivity", "PowerPoint slide structure",
               "Charts and football fields", "Formatting a pitch book page"]),
     ("Advanced", ["Error checks and auditing", "Linking Excel to PowerPoint", "Templates and style guides", "Proof-reading numbers in decks", "Version control and file naming"])],
    dict(pro=["Learn Excel without the mouse; analysts are judged on speed and accuracy.", "Check every number on a slide against the model before it goes out."],
         avoid=["Different numbers for the same item on two pages.", "Overwriting the only copy of a model; save versions."],
         edge=["A football field built and formatted in 15 minutes", "A deck where every number ties to one model"]),
    [XL, XL_FUNCS, PPT, Y_WSP, Y_KENJI, Y_LEILA]))
S.append(step(3, "Valuation", "4 weeks",
    [("Core", ["Enterprise value and equity value", "Trading comparables", "Precedent transactions", "DCF valuation", "WACC and cost of capital",
               "Terminal value methods", "Football field summary"]),
     ("Advanced", ["Sum-of-the-parts valuation", "Valuing banks and financial companies", "Control premium and synergies", "Valuing loss-making and young companies",
                   "Fairness opinions basics"])],
    dict(pro=["Use at least three methods and explain why they differ.", "Keep a source for every multiple and input, with the date."],
         avoid=["Picking peers that only make the number look good.", "Using EV multiples with equity numbers like net profit."],
         edge=["Explaining a valuation range to a promoter in plain words", "Using Damodaran's industry data to sanity-check your inputs"]),
    [DAMODARAN, CFI, WHARTON_CF, Y_DAMODARAN, Y_WSP, Y_KENJI],
    milestone="Valuation Analyst, Transaction Advisory Analyst"))
S.append(step(4, "Financial modelling for deals", "4 weeks",
    [("Core", ["Three-statement operating model", "Revenue and cost drivers", "Debt schedules", "Merger model: accretion and dilution", "LBO model basics",
               "Sources and uses", "Scenario and sensitivity analysis"]),
     ("Advanced", ["Purchase price allocation basics", "Earn-outs", "Returns analysis (IRR and money multiple)", "Model checks and stress tests", "Quick paper LBO"])],
    dict(pro=["Build each model once from a blank sheet before using templates.", "Add checks (balance sheet, cash, sources equal uses) that you can see on one screen."],
         avoid=["Hard-coded plugs to make the balance sheet balance.", "Models only you can follow."],
         edge=["Doing a paper LBO in 10 minutes with round numbers", "Explaining why a deal is dilutive and what would make it accretive"]),
    [CFI, XL, Y_WSP, Y_KENJI]))
S.append(step(5, "M&A process and deal rules", "3 weeks",
    [("Core", ["Buy-side and sell-side mandates", "Deal timeline", "Teaser and information memorandum", "NDA", "Due diligence", "Virtual data rooms",
               "Term sheet and share purchase agreement basics"]),
     ("Advanced", ["Competition Commission of India approval basics", "SEBI Takeover Regulations and open offers", "Schemes of arrangement through NCLT",
                   "Cross-border deals and FEMA basics", "Post-merger integration"])],
    dict(pro=["Keep a live process tracker: parties, NDAs signed, data room access, bids, next steps.", "Read the press releases and offer letters of recent Indian deals."],
         avoid=["Sending the information memorandum before an NDA is signed.", "Giving legal views; flag issues to the lawyers on the deal."],
         edge=["Building a clean bid comparison for a seller", "Spotting a diligence issue that changes the price"]),
    [SEBI, web("Competition Commission of India", "https://www.cci.gov.in/"), MCA, Y_WSP, Y_SHARAN]))
S.append(step(6, "Capital markets: equity and debt", "3 weeks",
    [("Core", ["IPO process in India", "DRHP and RHP", "Book building and price band", "Anchor investors", "QIPs and rights issues", "Debt raising: loans, bonds and NCDs",
               "Credit ratings in debt deals"]),
     ("Advanced", ["SEBI ICDR basics", "SME IPOs", "REITs and InvITs", "Private equity and venture capital", "Block deals and offers for sale"])],
    dict(pro=["Read one DRHP fully: the business, risks, financials and objects of the issue.", "Track recent IPOs: size, fresh issue vs OFS, subscription and listing."],
         avoid=["Treating IPO listing gains as the measure of a good deal.", "Confusing fresh issue money (to the company) with OFS money (to sellers)."],
         edge=["Explaining why a company chose a QIP over a rights issue", "Building a quick peer valuation table for an IPO"]),
    [SEBI, NSE, BSE, CRISIL, VARSITY, Y_VARSITY]))
S.append(step(7, "Industry research and pitching", "3 weeks",
    [("Core", ["Industry and company research", "Market sizing", "Reading equity research reports", "Building a company profile", "Pitch book structure",
               "Buyer and investor lists", "Deal and news tracking"]),
     ("Advanced", ["Sector deep dives", "Financial databases basics", "Writing an investment thesis", "Preparing for management meetings", "Precedent deal research"])],
    dict(pro=["Pick two sectors and follow every deal and result in them for three months.", "Write a one-paragraph thesis for every company you profile."],
         avoid=["Copying research reports without checking the numbers.", "Pitch pages with facts and no 'so what'."],
         edge=["A one-page profile a director can read in the car", "A buyer list with a real reason for each name"]),
    [BSE, SCREENER, VARSITY, Y_VARSITY, Y_BAGEL, Y_SHARAN],
    milestone="Investment Banking Analyst, M&A Analyst"))
S.append(step(8, "Professional skills, ethics and compliance", "2 weeks",
    [("Core", ["Attention to detail", "Working long deal hours sustainably", "Emails and calls with clients", "Confidentiality and insider trading rules",
               "Chinese walls", "Taking feedback from seniors", "Handling many tasks at once"]),
     ("Advanced", ["Certifications (CFA Program, NISM Series IX Merchant Banking)", "Conflict checks", "Restricted lists", "Ethics in valuation work", "Networking and internships"])],
    dict(pro=["Keep a personal error checklist and run it before every send.", "Confirm the ask, the format and the deadline before you start a task."],
         avoid=["Talking about live deals outside the team, even without names.", "Trading in any stock on your firm's restricted list."],
         edge=["Being the analyst seniors trust to send without re-checking", "Turning round a clean deck overnight without errors"]),
    [SEBI, CFA, NISM, Y_SHARAN, Y_WSP],
    milestone="Investment Banking Analyst, Associate (with experience)"))

PROJECTS = [
    proj("Sell-side pitch book",
         "A 12-15 page pitch for a made-up mandate to sell a listed Indian mid-cap (public data only): situation, company profile, valuation, buyer list and process."),
    proj("Comps, precedents and DCF football field",
         "Value one listed company with trading comps, precedent deals and a DCF, and show the ranges in a football field with a one-page summary."),
    proj("Merger model",
         "An accretion and dilution model for a hypothetical deal between two listed companies, with cash, stock and mixed funding and a synergy sensitivity table."),
    proj("LBO model",
         "An LBO of a made-up company with sources and uses, a debt schedule, cash sweep and returns (IRR, money multiple) under three exit cases."),
]
S.append(projects_step("4-6 weeks", "Investment Banking Analyst, Transaction Advisory Analyst",
    "A project ticks only when you add its file link and a short video or deck link.", "Deck or model link", PROJECTS,
    dict(pro=["Use public data only and cite every source on the page.", "Make the deck look like a real bank's: one message per page, tidy charts, footnotes."],
         avoid=["Templates with someone else's numbers.", "Confidential information from internships or past employers."],
         edge=["A 3-minute video walking through your football field", "A model a stranger can audit with your check sheet"]),
    [BSE, XL, PPT]))
S.append(interview_step("2-3 weeks", "Situation -> Valuation -> Deal structure -> Numbers -> Risks -> Recommendation",
    ["Accounting technicals", "Valuation technicals", "Modelling test", "Deals and markets discussion", "Fit and why investment banking", "Explaining your own projects"],
    dict(pro=["Practise the classic technicals out loud until each answer takes under a minute.", "Know 3 recent Indian deals well: who, why, how much, and your view."],
         avoid=["Memorised answers that fall apart on a follow-up question.", "Talking about confidential deals from past roles."],
         edge=["Doing a paper LBO live with round numbers", "Pitching one company as a buy-side idea with clear reasons"])))

road = {
    "id": ROLE, "title": "Investment Banking Analyst",
    "line": "Help companies raise money and buy or sell businesses: deal accounting, Excel and decks, valuation, deal models, the M&A process, equity and debt markets, research and pitching. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Get the numbers right, tell the story, close the deal.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "CA, MBA (finance) or CFA candidate, or a strong finance graduate", "time": "6-8 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in audit, equity research, valuation or corporate finance", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already builds models or works on transactions", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip: front-office IB roles usually hire from CA, MBA or a few years of related work. Freshers should also apply for transaction advisory, valuation, equity research and IB support roles at banks, Big 4 firms and research centres in Mumbai, Bengaluru, Gurugram and Hyderabad.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Read company accounts the way deal teams do", "Value companies with comps, precedents and DCF", "Build merger and LBO models",
               "Explain the M&A, IPO and debt raising process in India", "Make clear, error-free pitch books", "Handle confidential information correctly"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
QS = {}
QS["s1"] = ("ibacct", [
    Q("e", "Net debt is usually...", "Total borrowings minus cash and cash equivalents",
      ["Total assets minus equity", "Current liabilities only", "Total borrowings plus cash and bank balances"], "Lease liabilities are often added too; say what you include."),
    Q("e", "EBITDA stands for...", "Earnings before interest, tax, depreciation and amortisation",
      ["Earnings before investment, tax, debt and assets", "Equity before interest, tax and dividends", "Expenses before income, tax and depreciation"], "It is a common proxy for operating cash profit."),
    Q("h", "Depreciation rises by ₹100 and the tax rate is 25%. Ignoring all else, what happens to net income and cash?", "Net income falls by ₹75 and cash rises by ₹25",
      ["Net income falls by ₹100 and cash falls by ₹100", "Net income falls by ₹75 and cash falls by ₹75", "No change to either"], "Pre-tax income falls 100, tax falls 25; depreciation is added back, so cash gains the 25 tax saved.",
      "'Net income falls by ₹' + num(100 * F(3, 4)) + ' and cash rises by ₹' + num(100 * F(1, 4))"),
    Q("m", "Why would you remove a one-time legal settlement from EBITDA in a valuation?", "To show the earnings the business can repeat",
      ["To make the company look smaller", "Because the law requires it", "Because legal costs are never real business expenses"], "Buyers pay for recurring earnings."),
    Q("m", "Non-controlling (minority) interest appears in consolidated accounts because...", "The parent fully consolidates a subsidiary it does not fully own",
      ["Minority shareholders lent money to the parent company at a low rate", "It is a tax item", "The subsidiary is loss-making"], "The part owned by others is shown separately."),
    Q("e", "Where do you find the terms of a company's borrowings?", "Notes to the accounts",
      ["The chairman's letter", "The cover page", "The share price chart"], "Notes give rates, security and repayment schedules."),
    Q("m", "Under Ind AS 116, most leases for a lessee...", "Come on the balance sheet as an asset and a lease liability",
      ["Stay fully off the balance sheet, shown only as rent in the P&L", "Are shown only in the cash flow", "Are treated as revenue"], "This moves rent out of EBITDA into depreciation and interest."),
    Q("e", "Contingent liabilities are...", "Possible obligations that depend on future events",
      ["Loans already overdue", "Salaries payable", "Cash kept aside in a separate account for emergencies"], "Large ones, like tax disputes, matter in a deal."),
    Q("m", "Why do related party transactions matter in due diligence?", "They may not be at fair terms and can shift profit",
      ["They are always illegal", "They never affect numbers", "They only matter for GST and stamp duty, not for valuation"], "Check prices, volumes and approvals."),
    Q("h", "Revenue ₹500 crore, EBITDA margin 20%, D&A ₹30 crore, interest ₹20 crore and tax 25%. What is net profit?", "₹37.5 crore",
      ["₹50 crore", "₹75 crore", "₹52.5 crore"], "EBITDA 100 - D&A 30 = EBIT 70; - interest 20 = PBT 50; - tax 12.5 = 37.5.",
      "'₹' + num((F(500) * F(20, 100) - 30 - 20) * F(3, 4)) + ' crore'"),
])
QS["s2"] = ("ibxl", [
    Q("e", "Which shortcut opens Paste Special in Excel on Windows?", "Ctrl + Alt + V",
      ["Ctrl + Shift + P", "Alt + F4", "Ctrl + Z"], "Paste Special lets you paste values, formats or formulas only."),
    Q("e", "In a pitch book, each page title should...", "State the main takeaway of the page",
      ["Repeat the company name", "Be left blank", "List every number on the page"], "Seniors read titles first; make them tell the story."),
    Q("e", "A football field chart shows...", "Valuation ranges from different methods side by side",
      ["A sports team's results", "Monthly sales only", "The company's org chart with each team's headcount and cost"], "It summarises comps, precedents and DCF ranges."),
    Q("m", "Your deck shows revenue of ₹1,250 crore on page 3 and ₹1,205 crore on page 9. What do you do?", "Check the source, fix it and re-check every page using it",
      ["Leave it; nobody will notice", "Delete page 9", "Average the two numbers and add a footnote saying figures are rounded"], "One wrong number can cost the team the client's trust."),
    Q("m", "You pasted model charts into PowerPoint, then the model changed. What is the risk?", "Slides may show old numbers until you update them",
      ["None; pasted charts always update themselves the moment the model changes", "The model gets deleted", "PowerPoint stops working"], "Re-tie every number after model changes."),
    Q("m", "Which custom number format shows crores with one decimal and negatives in brackets?", "#,##0.0;(#,##0.0)",
      ["0%", "dd-mm-yyyy", "@"], "The part after the semicolon formats negative numbers."),
    Q("e", "Which tool shows the cells that depend on the selected cell?", "Trace Dependents",
      ["Trace Precedents", "Flash Fill", "Sort A to Z"], "Dependents use this cell's value."),
    Q("m", "What is the safest habit for saving models during a live deal?", "Save numbered, dated versions of the file",
      ["Always overwrite one file", "Save only at the end of the deal", "Keep one master copy on your desktop and overwrite it each night"], "You can always go back to a working version."),
    Q("h", "A two-way data table in your DCF shows the same value in every cell. What is the likely cause?", "Calculation skips data tables, or the input cells are wrong",
      ["The discount rate is too high for the table to show any change in value", "The chart is missing", "The file name is too long"], "Press F9 or set calculation to Automatic, and check the input cell links."),
    Q("h", "In a comps table, one peer trades at 95x P/E while the others are at 15-25x. What do you do?", "Check for one-off low earnings; treat it as an outlier and footnote it",
      ["Include it in the mean without comment, since every peer must be counted equally", "Delete the peer silently", "Use 95x for the valuation"], "Outliers distort means; explain how you handle them."),
])
QS["s3"] = ("ibval", [
    Q("e", "Enterprise value is...", "The value of the business to all capital providers",
      ["The value of equity only", "Cash in the bank", "The book value of all assets on the latest balance sheet"], "EV = equity value + net debt + minority interest, roughly."),
    Q("e", "Trading comparables value a company using...", "Multiples of similar listed companies",
      ["Only the company's past dividends", "The founder's estimate", "The company's GST returns"], "For example EV/EBITDA or P/E of peers."),
    Q("m", "Precedent transaction multiples are often higher than trading multiples because...", "Buyers paid a control premium in those deals",
      ["Old deals were done in a different currency and need converting", "They ignore debt", "They are always wrong"], "Taking control is worth extra to a buyer."),
    Q("m", "Which multiple is most used for valuing banks?", "Price to book value (P/B)",
      ["EV/EBITDA", "EV/Sales", "Price per store"], "For banks, debt is raw material, so EV-based multiples don't fit well."),
    Q("m", "Which multiple mixes up enterprise and equity numbers?", "EV / net profit",
      ["EV / EBITDA", "Price / EPS", "EV / Sales"], "EV belongs to all capital; net profit belongs only to equity."),
    Q("e", "In a DCF using unlevered free cash flows, you discount at...", "WACC",
      ["The cost of equity only", "The GST rate", "The inflation rate only"], "Unlevered cash flows belong to all capital providers."),
    Q("m", "The exit multiple method for terminal value uses...", "A multiple applied to final-year EBITDA",
      ["The first forecast year's revenue, grown at the long-term rate", "The current share price", "The dividend yield"], "The growth method uses FCF / (WACC - g) instead."),
    Q("e", "Sum-of-the-parts valuation suits...", "A conglomerate with very different businesses",
      ["A company with one product", "A new startup with no revenue yet and only one product in testing", "A bank account"], "Each part is valued with the method that fits it."),
    Q("h", "Share price ₹250, 40 crore shares, debt ₹3,000 crore, cash ₹1,000 crore and minority interest ₹500 crore. What is the enterprise value?", "₹12,500 crore",
      ["₹10,000 crore", "₹14,500 crore", "₹11,500 crore"], "10,000 + 3,000 - 1,000 + 500 = 12,500.", "'₹' + f'{250 * 40 + 3000 - 1000 + 500:,}' + ' crore'"),
    Q("h", "Target EBITDA ₹400 crore, precedent EV/EBITDA 12x, net debt ₹1,800 crore and 30 crore shares. What is the implied value per share?", "₹100",
      ["₹160", "₹220", "₹60"], "EV = 4,800; equity = 4,800 - 1,800 = 3,000; per share = 100.", "'₹' + num(F(400 * 12 - 1800, 30))"),
])
QS["s4"] = ("ibmodel", [
    Q("e", "A sources and uses table shows...", "Where deal money comes from and goes; both totals match",
      ["The company's monthly sales split by product and region for the deal", "Only the legal fees", "Employee salaries"], "Sources must equal uses."),
    Q("e", "In a leveraged buyout, most of the purchase price is usually funded by...", "Debt",
      ["Government grants", "Customer advances", "Only the buyer's own cash"], "Debt raises equity returns, and risk."),
    Q("e", "A deal is 'accretive' when...", "The buyer's earnings per share go up after the deal",
      ["The buyer's share price falls", "The target loses money", "The buyer pays only cash"], "Dilutive means EPS goes down."),
    Q("m", "All-stock deal, no synergies: the buyer trades at 20x P/E and pays 25x P/E for the target. The deal is...", "Dilutive",
      ["Accretive", "Neutral always", "Impossible to tell"], "Paying a higher P/E with lower P/E shares lowers EPS."),
    Q("h", "All-cash deal funded by debt at 8% before tax (tax 25%). The target is bought at 12.5x P/E, an earnings yield of 8%. No synergies. Is it accretive?", "Accretive: 6% after-tax debt cost is below the 8% yield",
      ["Dilutive, because 8% equals 8%", "Neutral, because the rates are the same", "Dilutive, because all cash deals are dilutive"], "Compare the after-tax cost of funding with the target's earnings yield."),
    Q("m", "A fund invests ₹100 crore of equity and gets ₹250 crore at exit. What is the money multiple (MoM)?", "2.5x",
      ["1.5x", "250x", "0.4x"], "250 / 100 = 2.5x.", "num(F(250, 100)) + 'x'"),
    Q("h", "Equity of ₹100 crore grows to ₹200 crore in 5 years. What is the IRR, roughly?", "About 15%",
      ["20%", "About 10%", "About 25%"], "2^(1/5) - 1 = 14.9%, about 15%.", "f'About {round((2 ** (1 / 5) - 1) * 100)}%'"),
    Q("m", "Goodwill in an acquisition equals...", "Price paid minus fair value of net identifiable assets",
      ["Revenue minus costs", "Cash paid minus debt", "The target's share capital plus all reserves on its balance sheet"], "It reflects what is paid above identifiable assets."),
    Q("e", "An earn-out is...", "Part of the price paid later if targets are met",
      ["A bonus for bankers", "A tax refund", "A loan the buyer gives the seller, repaid out of future profits"], "It bridges price gaps between buyer and seller."),
    Q("m", "In an LBO, why does paying down debt raise equity value at exit?", "Lower net debt leaves more of EV for equity",
      ["It raises EBITDA directly", "It raises the exit multiple that buyers will pay for the business", "Debt does not affect equity"], "Equity = EV - net debt."),
])
QS["s5"] = ("ma", [
    Q("e", "On a sell-side mandate, the bank advises...", "The company or owners who are selling",
      ["The buyer", "The regulator", "The tax department"], "Buy-side means advising the buyer."),
    Q("e", "A teaser is...", "A short, anonymous summary sent to possible buyers",
      ["The final sale contract", "A legal notice", "A tax return"], "Interested parties sign an NDA to see more."),
    Q("e", "Why is an NDA signed before sharing the information memorandum?", "To protect the seller's confidential information",
      ["To fix the price", "To register the deal", "To pay stamp duty"], "The IM holds sensitive details."),
    Q("m", "A virtual data room is used to...", "Share diligence files with tracked access",
      ["Store the bank's own staff records and payroll files", "Host the company's website", "File tax returns"], "It shows who saw what and when."),
    Q("m", "Under SEBI's Takeover Regulations, acquiring 25% or more of the voting rights in a listed company generally triggers...", "An open offer to public shareholders",
      ["Delisting at once", "A rights issue", "Nothing at all"], "Public shareholders get a chance to sell at the offer price."),
    Q("m", "Mergers above certain size thresholds need approval from...", "The Competition Commission of India",
      ["RBI only", "The stock exchange only", "The GST Council"], "CCI checks if the deal harms competition."),
    Q("m", "A scheme of amalgamation between companies is approved by...", "The National Company Law Tribunal (NCLT)",
      ["SEBI alone", "The Income Tax Department", "The company's auditor"], "Shareholders and creditors also vote on it."),
    Q("e", "Due diligence checks...", "Financial, legal, tax and business facts before closing",
      ["Only the target's brand, logo and marketing plans for next year", "The bankers' fees", "The buyer's website"], "It confirms what the buyer is paying for."),
    Q("h", "In diligence you find the target's largest customer, 40% of revenue, has a contract ending in 3 months with no renewal talks. What do you do?", "Flag it to the deal team now; it may change price or terms",
      ["Keep it quiet so the deal closes on time, and mention it after signing", "Ignore it; 3 months is long", "Delete it from the data room"], "Big risks change price and terms."),
    Q("h", "Bidder A offers ₹500 crore all cash with committed funding. Bidder B offers ₹540 crore, of which ₹100 crore is a hard earn-out, and funding is not committed. What is a fair view for the seller?", "A may be better: surer cash now and no funding risk",
      ["B is better, since ₹540 crore is clearly more than ₹500 crore", "Both are the same", "Reject both"], "Compare certain value: B's sure part is 440 and its funding may fail."),
])
QS["s6"] = ("ecm", [
    Q("e", "In India, a DRHP is filed with...", "SEBI and the stock exchanges",
      ["RBI", "The GST Council", "The Income Tax Department"], "The draft red herring prospectus is SEBI's first look at the IPO."),
    Q("e", "Book building in an IPO means...", "The price is found from investor bids within a price band",
      ["The company prints a book", "The price is fixed by RBI", "Only employees can bid"], "Demand at each price helps set the final price."),
    Q("e", "A QIP is...", "A listed company's share issue to institutions (QIBs)",
      ["A loan from a bank", "A government bond", "A type of mutual fund that only invests in new IPO shares"], "QIPs are quick ways to raise equity from institutions."),
    Q("m", "Anchor investors in an Indian IPO are...", "Institutions allotted shares before the issue opens",
      ["Retail investors who bid on the last day of the issue at the cut-off price", "The company's founders", "Bankers who get free shares"], "They signal demand; their shares have a lock-in after listing."),
    Q("m", "In an IPO, an offer for sale (OFS) means...", "Existing holders sell shares; the company gets no money",
      ["The company issues new shares to raise money for its expansion plans", "The company buys back shares", "Debt is converted to equity"], "Fresh issue money goes to the company; OFS money goes to sellers."),
    Q("m", "A rights issue offers new shares to...", "Existing shareholders, in proportion",
      ["Only new foreign investors who apply through a bank", "Only employees", "Only banks"], "Shareholders can take up or give up their rights."),
    Q("m", "NCDs are...", "Debentures that cannot be converted into shares",
      ["Shares with no voting rights", "Bank deposits", "Government grants"], "They are a common way for companies and NBFCs to raise debt."),
    Q("e", "In a bond issue, a higher credit rating usually means...", "A lower interest cost for the company",
      ["A higher interest cost", "No interest at all", "The bond cannot be sold"], "Lower risk means investors accept a lower yield."),
    Q("h", "An IPO has a fresh issue of ₹600 crore and an OFS of ₹400 crore at ₹200 a share. Pre-issue shares are 20 crore. How many shares are there after the IPO?", "23 crore",
      ["25 crore", "20 crore", "22 crore"], "Only the fresh issue creates new shares: 600 / 200 = 3 crore new.", "num(20 + F(600, 200)) + ' crore'"),
    Q("h", "Pre-money value is ₹4,000 crore and the company raises a fresh ₹1,000 crore. What share do the new investors own?", "20%",
      ["25%", "15%", "10%"], "Post-money = 5,000; 1,000 / 5,000 = 20%.", "num(F(1000, 5000) * 100) + '%'"),
])
QS["s7"] = ("pitch", [
    Q("e", "A pitch book is...", "A deck bankers use to win a mandate or pitch a deal",
      ["A company's annual report with its audited accounts and notes", "A tax filing", "A legal contract"], "It shows the bank's view, ideas and credentials."),
    Q("e", "A top-down market size estimate starts from...", "The total market and narrows it down",
      ["One customer and adds up", "The company's last invoice", "A random guess"], "Bottom-up starts from units and price."),
    Q("e", "Where do a listed Indian company's quarterly results appear first?", "Stock exchange filings and the company's investor page",
      ["Social media rumours", "A competitor's website", "The GST portal"], "Always use the official filing."),
    Q("m", "A buyer list for a sell-side pitch should include...", "Strategic and financial buyers, each with a reason",
      ["Every company in India", "Only the client's friends and family who have money to invest", "Only foreign companies"], "Reasons make the list believable."),
    Q("m", "A company profile page usually covers...", "Business, financials, shareholders, management and news",
      ["Only the logo", "The CEO's interviews, hobbies and social media posts", "Employee salaries"], "It should fit on one page."),
    Q("m", "An investment thesis is...", "The few main reasons why a deal or investment makes sense",
      ["A 100-page research paper", "A list of all risks only", "The company's mission statement"], "Clear reasons drive the pitch."),
    Q("m", "How should you use equity research reports?", "For estimates and views, checked against your own work",
      ["Copy them word for word", "Ignore them always", "Treat their numbers as audited figures that need no further checking"], "They are useful inputs, not facts."),
    Q("e", "Which KPI matters most for a quick-service restaurant chain?", "Same-store sales growth",
      ["Net interest margin", "Loan-to-value ratio", "Claims ratio"], "It shows growth from existing stores, not just new openings."),
    Q("h", "A city has 25 lakh households; 40% own a two-wheeler, and owners replace it every 8 years. What is the yearly replacement demand?", "1.25 lakh two-wheelers",
      ["10 lakh two-wheelers", "3.2 lakh two-wheelers", "80,000 two-wheelers"], "25 lakh x 40% = 10 lakh owners; 10 lakh / 8 = 1.25 lakh a year.", "num(F(25 * 40, 100) / 8) + ' lakh two-wheelers'"),
    Q("h", "You pitch to a promoter who is unsure about selling. Which page is most persuasive?", "Likely value and buyers, backed by recent similar deals",
      ["The bank's office photos", "A list of all your past deals with no link to this one", "Generic market news"], "Show value and buyer interest with evidence."),
])
QS["s8"] = ("ibprof", [
    Q("e", "At 11 pm a director asks for changes to a deck due at 8 am. What is the best response?", "Confirm the changes and priority, and give a realistic time",
      ["Say yes and start at once without asking anything, to look keen", "Ignore it till morning", "Pass it to an intern silently"], "Clear scope avoids wasted hours."),
    Q("e", "You learn unpublished information about a listed client. What may you do?", "Not trade or share it, and follow the firm's restricted list rules",
      ["Buy its shares quietly", "Tell family to buy", "Post a hint online"], "This is insider information under SEBI rules."),
    Q("e", "A 'Chinese wall' in a bank separates...", "Teams with inside information from sales and research",
      ["The canteen from the office", "Two buildings", "Clients from their lawyers, so that legal advice stays independent"], "It stops inside information from leaking."),
    Q("m", "You find a mistake in a deck already sent to the client. What do you do?", "Tell your senior, fix it and resend with their approval",
      ["Hope nobody notices", "Fix it quietly in your own copy and use the right number from next time", "Blame the associate"], "Owning errors fast protects the client and the team."),
    Q("m", "A restricted list means...", "Stocks staff can't trade due to live deals",
      ["Clients who owe the bank fees from earlier deals", "Banned office websites", "Stocks with low prices"], "Check it before any personal trade."),
    Q("m", "Before taking a new mandate, a bank runs...", "Conflict checks",
      ["A marketing campaign", "A GST audit", "A credit score check of the analyst"], "It must not act against existing clients' interests."),
    Q("m", "NISM Series IX certification relates to...", "Merchant banking",
      ["Mutual fund distribution", "Insurance selling", "Banking teller work"], "It covers issue management and related SEBI rules."),
    Q("e", "An associate marks 15 errors in your first model. What is the best approach?", "Fix all of them and add each type to your own checklist",
      ["Argue about each one", "Fix only the big ones", "Stop building models"], "A checklist stops repeat errors."),
    Q("h", "For a fairness opinion, the MD asks you to 'make the value work' to reach a certain number. What do you do?", "Re-check honestly, show what must be true, and escalate if pushed",
      ["Change inputs until it matches, since the MD knows the client best", "Refuse to speak to the MD", "Quietly change the peer set"], "Valuations must be defensible; independence matters."),
    Q("h", "Three seniors give you urgent tasks at the same time. What do you do?", "Tell each senior about the others and ask who sets priority",
      ["Do the easiest one first and say nothing about the other two tasks", "Work on all three at once", "Pick one and ignore the others"], "Transparent prioritising avoids missed deadlines."),
])
QS["s9"] = ("ibproj", [
    Q("e", "Which IB project description is strongest?", "Built comps, precedents and a DCF for a listed mid-cap from public filings, with a football field showing a ₹380-₹460 per share range",
      ["Interested in investment banking", "Know valuation", "Made a deck"], "Specific, checkable and relevant."),
    Q("m", "What data can go into your shared pitch book project?", "Public filings, annual reports and news, with sources on each page",
      ["Confidential internship documents", "A client's data room files", "Made-up numbers with no source"], "Public, cited data keeps it shareable and honest."),
    Q("m", "An interviewer asks why your merger model shows dilution. What is a strong answer?", "Explain the P/E gap, funding mix and what would make it accretive",
      ["The model must be wrong", "Dilution is always fine because synergies will surely fix it in year one", "I used a template"], "Show you understand the drivers."),
    Q("e", "What should your LBO file include besides returns?", "Sources and uses, a debt schedule, checks and clear assumptions",
      ["Only the IRR", "A cover photo", "Your bank login"], "Reviewers want to see the build."),
    Q("h", "Your football field range is far from the current share price. What do you say?", "Explain the driving method, key assumptions and what the market prices in",
      ["The market is irrational", "Change the ranges so they line up with the current share price before sharing", "Hide the share price"], "Judgement matters more than one number."),
])

TASKS = {
    "s1": ["Take a listed company's annual report and build an adjusted EBITDA bridge and a net debt table (with leases and minority interest) from the notes.",
           "Write out the three-statement effects of a ₹100 rise in depreciation, inventory and debt, then check them in a small linked model."],
    "s2": ["Format a 6-page mini pitch (cover, summary, profile, financials, valuation, next steps) with consistent fonts, footnotes and page titles that state the takeaway.",
           "Do a 30-minute Excel speed drill: rebuild a simple P&L forecast using only the keyboard and time yourself each week."],
    "s3": ["Build a trading comps table for 6 peers of a listed Indian company with EV/EBITDA and P/E, including mean, median and a note on outliers.",
           "Value the same company with a DCF and draw a football field comparing it with comps and precedent deals."],
    "s4": ["Build a merger model for two listed companies with cash, stock and mixed funding and an accretion and dilution table by synergy level.",
           "Do a paper LBO on one page with round numbers, then build it in Excel and compare."],
    "s5": ["Read the public announcements of one recent Indian M&A deal and write a one-page timeline: parties, price, structure, approvals and open offer (if any).",
           "Make a sell-side process tracker template with buyers, NDA status, data room access, bids and next steps."],
    "s6": ["Read a recent DRHP and write a one-page summary: business, objects of the issue, fresh issue vs OFS, key risks and peers.",
           "Make a table of 5 recent Indian IPOs with issue size, fresh issue and OFS split, subscription and listing performance."],
    "s7": ["Write a one-page company profile and a 5-line investment thesis for a listed company in a sector you like.",
           "Build a buyer list of 10 strategic and financial buyers for a made-up Indian consumer brand with a reason for each."],
    "s8": ["Write your personal pre-send checklist for decks and models with at least 15 checks, and use it on your last project.",
           "Read SEBI's insider trading rules summary on the SEBI site and write 5 do's and don'ts for an analyst."],
}


if __name__ == "__main__":
    write(ROLE, road, QS, TASKS)
