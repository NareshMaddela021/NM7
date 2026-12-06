#!/usr/bin/env python3
"""Credit Analyst: writes the roadmap and quiz JSON.

python3 scripts/paths/credit-analyst.py            write both files
python3 scripts/paths/credit-analyst.py --verify   also re-calculate every number question (exact fractions) and compare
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
ROLE = "credit-analyst"

S = []
S.append(step(1, "Financial statements for credit", "3 weeks",
    [("Core", ["Balance sheet, P&L and cash flow", "Reading audited accounts", "Schedule III format", "Working capital items", "Types of debt",
               "Contingent liabilities", "Related parties and group companies"]),
     ("Advanced", ["Ind AS effects on ratios", "Quality of earnings", "Red flags in the auditor's report", "Standalone vs consolidated accounts", "Off-balance-sheet exposures"])],
    dict(pro=["Start every file with the cash flow statement: can the business pay its debts from its own cash?", "Read the auditor's report and notes before the ratios."],
         avoid=["Lending on profit alone when cash flow is negative.", "Missing guarantees given for group companies."],
         edge=["Finding a large related party receivable that changes the risk", "Explaining why consolidated debt matters more than standalone debt"]),
    [ICAI_AS, MCA, BSE, Y_RACHANA, Y_GURUKUL],
    note="Credit analysts work in banks, NBFCs, rating agencies and fintech lenders. Strong accounting is the base."))
S.append(step(2, "Ratio analysis for lending", "3 weeks",
    [("Core", ["Liquidity ratios", "Leverage: debt-equity and TOL/TNW", "Coverage: ISCR and DSCR", "Profitability ratios", "Turnover ratios and holding periods",
               "Cash flow adequacy", "Trend and peer analysis"]),
     ("Advanced", ["Debt to EBITDA", "Fixed asset coverage ratio", "Adjusted tangible net worth", "Sensitivity analysis", "Industry benchmarks"])],
    dict(pro=["Look at 3 years of trend, not one year's ratio.", "Stress the DSCR: what if sales fall 20% or rates rise 2%?"],
         avoid=["Accepting projections that are far better than history without proof.", "Calculating ratios without checking how the bank's policy defines them."],
         edge=["A one-page ratio sheet that shows the risk at a glance", "Spotting a coverage ratio that only works with a one-time gain"]),
    [CFI, XL, SCREENER, Y_KENJI, Y_SHARAN]))
S.append(step(3, "Retail credit", "2-3 weeks",
    [("Core", ["Retail loan products", "Income assessment: salaried and self-employed", "FOIR and loan eligibility", "Credit bureau reports",
               "LTV and collateral", "Documents and verification", "Credit scorecards"]),
     ("Advanced", ["Banking and GST-based income programmes", "Fraud signs in applications", "Co-applicants and guarantors", "Policy deviations", "Digital lending and account aggregators"])],
    dict(pro=["Read the full bureau report, not just the score: enquiries, overdues, settled accounts.", "Match income from three sources: slips or returns, bank statements and bureau obligations."],
         avoid=["Approving a deviation without writing the reason and the approver.", "Ignoring small signs like edited PDFs or mismatched fonts."],
         edge=["Catching a fake salary slip from the bank statement", "Explaining a decline to sales in a way they can tell the customer"]),
    [CIBIL, RBI_MD, RBI, Y_ASSETYOGI, Y_PRANJAL],
    milestone="Credit Officer (retail), Credit Underwriter"))
S.append(step(4, "MSME and corporate credit appraisal", "4 weeks",
    [("Core", ["Credit appraisal process", "Promoter and management assessment", "Business and industry risk", "Financial risk", "Working capital assessment",
               "Term loan appraisal", "Credit appraisal memo (CAM)"]),
     ("Advanced", ["CMA data", "Turnover method and MPBF", "Project finance basics", "Group exposure", "Consortium and multiple banking"])],
    dict(pro=["Use the 5 Cs (character, capacity, capital, collateral, conditions) to structure every note.", "Visit the unit when you can; a site visit tells you what the numbers can't."],
         avoid=["Copy-pasting industry text from old notes.", "Sizing working capital limits from the borrower's request instead of the cycle."],
         edge=["A CAM a credit committee approves with no open questions", "Right-sizing a limit after finding stretched debtor days"]),
    [RBI_MD, CRISIL, ICRA, IIBF, Y_SHARAN, Y_KENJI],
    milestone="Credit Analyst (MSME or corporate)"))
S.append(step(5, "Security, documentation and loan structuring", "2-3 weeks",
    [("Core", ["Hypothecation, pledge and mortgage", "Guarantees", "Covenants", "Loan documentation", "Margin and drawing power", "Repayment structuring",
               "Risk-based pricing"]),
     ("Advanced", ["Charge registration (ROC and CERSAI)", "Valuation and legal reports", "Moratorium periods", "Escrow and cash flow trapping", "Taking over loans from other lenders"])],
    dict(pro=["Match the repayment schedule to the borrower's cash flows.", "Check that every security in the sanction is actually created and registered."],
         avoid=["Relying on collateral to approve a loan the cash flow can't repay.", "Releasing funds before key documents are signed."],
         edge=["Structuring seasonal repayments for a seasonal business", "Spotting a valuation report that looks copied"]),
    [web("CERSAI (central registry of security interests)", "https://www.cersai.org.in/"), MCA, RBI_MD, Y_ASSETYOGI]))
S.append(step(6, "Ratings, risk models and regulation", "2-3 weeks",
    [("Core", ["Credit rating agencies and scales", "Internal rating models", "PD, LGD and EAD", "Expected loss", "RBI income recognition and asset classification (IRAC)",
               "Asset classification and provisioning basics", "Basel norms basics"]),
     ("Advanced", ["Expected credit loss (Ind AS 109) basics", "Concentration risk", "Stress testing", "Early warning signals", "Large exposure rules"])],
    dict(pro=["Read rating rationales from CRISIL, ICRA and CARE for companies in your sector.", "Learn your lender's internal rating sheet line by line."],
         avoid=["Treating an external rating as a replacement for your own analysis.", "Ignoring a negative outlook because the rating is still good."],
         edge=["Explaining expected loss to a sales head in two lines", "Using early warning signals to act before an account slips"]),
    [CRISIL, ICRA, CARE, RBI_MD, Y_SHARAN]))
S.append(step(7, "Monitoring, collections and NPA management", "2 weeks",
    [("Core", ["Post-disbursement monitoring", "Stock statements and stock audits", "Early warning signals and SMA", "Annual review and renewal", "Collections basics",
               "NPA classification and upgrade", "Restructuring basics"]),
     ("Advanced", ["SARFAESI Act basics", "Insolvency and Bankruptcy Code basics", "Compromise settlements", "Fraud classification basics", "Recovery agents and fair practices"])],
    dict(pro=["Track SMA accounts weekly and call the borrower before the next due date.", "Check end use of funds in the first months after disbursement."],
         avoid=["Renewing limits without a fresh look at the numbers.", "Harsh collection behaviour; it breaks RBI's fair practice rules."],
         edge=["Pulling an account back from SMA-2 to regular", "Finding stock diversion from a stock audit gap"]),
    [RBI_MD, web("Insolvency and Bankruptcy Board of India", "https://ibbi.gov.in/"), RBI, Y_LLA, Y_ASSETYOGI]))
S.append(step(8, "Tools, reporting and professional skills", "2 weeks",
    [("Core", ["Excel for credit analysis", "Writing a credit note", "Presenting to a credit committee", "Loan origination systems", "Industry research sources",
               "Site visits and personal discussions", "Ethics and conflicts of interest"]),
     ("Advanced", ["SQL or Python basics for credit data", "Bureau and portfolio data analysis", "Portfolio dashboards", "Certifications (IIBF credit courses, CFA Program, FRM)",
                   "Handling pressure from sales teams"])],
    dict(pro=["Write a one-paragraph summary at the top of every note: proposal, key risks, mitigants and your view.", "Keep an Excel template for spreading financials and ratios."],
         avoid=["Long notes that never say yes or no.", "Approving a file because sales says the customer is important."],
         edge=["A portfolio dashboard that shows early default trends by channel", "Defending a decline calmly in a credit committee"]),
    [XL, PBI, IIBF, CFA, Y_LEILA, Y_GUY],
    milestone="Credit Analyst, Senior Credit Analyst"))

PROJECTS = [
    proj("Credit appraisal memo for an MSME",
         "A full CAM for a made-up auto-parts maker in Chennai: 3 years of financials, ratios, working capital assessment, security, risks and a clear recommendation."),
    proj("Retail loan eligibility and scorecard",
         "An Excel tool that checks FOIR, LTV and bureau rules for home and personal loans, with a simple points scorecard and a decision for 10 made-up applicants."),
    proj("Listed company credit review",
         "A credit review of a listed Indian company from its annual reports and rating rationale: leverage, coverage, liquidity, outlook and a lending view."),
    proj("Early warning dashboard for a loan book",
         "A dashboard for a made-up loan book of 500 accounts with DPD buckets, SMA trends, concentration by sector and a list of accounts to call this week."),
]
S.append(projects_step("3-4 weeks", "Credit Analyst (fresher), Credit Underwriter (fresher)",
    "A project ticks only when you add its file link and a short video or report link.", "Report or video link", PROJECTS,
    dict(pro=["Use public data or made-up borrowers; never real customer files.", "End every project with a clear decision and the reasons."],
         avoid=["Notes that only describe and never decide.", "Real names, PANs or bank statements in shared files."],
         edge=["A 2-minute video presenting your CAM as if to a credit committee", "A sensitivity table that shows when the loan stops being safe"]),
    [BSE, CRISIL, XL]))
S.append(interview_step("1-2 weeks", "Character -> Capacity -> Capital -> Collateral -> Conditions -> Recommendation",
    ["Accounting and ratios round", "Retail credit case", "MSME or corporate appraisal case", "RBI norms and NPA questions", "Excel spreading test", "Explaining your own projects"],
    dict(pro=["Practise a 5-minute verbal CAM on any listed company using the 5 Cs.", "Know the main RBI asset classification terms and how SMA and NPA work."],
         avoid=["Saying collateral alone makes a loan safe.", "Guessing current policy numbers; say how you'd check the lender's policy."],
         edge=["Explaining a case you declined and why", "Doing a quick DSCR and FOIR calculation live"])))

road = {
    "id": ROLE, "title": "Credit Analyst",
    "line": "Decide if a person or business can repay a loan: financial statements, lending ratios, retail credit, MSME and corporate appraisal, security and structuring, ratings and RBI norms, monitoring and NPAs. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Lend on cash flow, protect with security, watch every account.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Com, BBA, MBA Finance or CA/CMA student or graduate", "time": "4-5 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in banking operations, loan processing or accounts", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already appraises or underwrites loans", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: banks, NBFCs and fintech lenders hire freshers as credit processing officers, retail underwriters and credit trainees in cities like Mumbai, Bengaluru, Chennai, Hyderabad and Pune. Rating agencies also hire analysts with strong accounting.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Read financial statements the way lenders do", "Calculate and explain lending ratios like DSCR and FOIR", "Underwrite retail loans with bureau and income checks",
               "Write a credit appraisal memo for an MSME or company", "Structure security, covenants and repayments", "Monitor accounts and apply RBI NPA norms"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
QS = {}
QS["s1"] = ("cacct", [
    Q("e", "Which statement best shows whether a business makes enough cash to repay loans?", "Cash flow statement",
      ["List of shareholders", "Statement of changes in equity only", "Directors' report"], "Profit can be high while cash is weak; lenders repay from cash."),
    Q("e", "Trade receivables are...", "Money customers owe the business",
      ["Money the business owes suppliers", "Bank loans", "Cash in hand"], "High receivables tie up cash."),
    Q("e", "Why do corporate guarantees given for group companies matter to a lender?", "They can become real debt if the group firm defaults",
      ["They raise the borrower's profit through guarantee fees each year", "They are always cancelled", "They reduce tax"], "Check contingent liabilities in the notes."),
    Q("m", "A company's net worth is ₹5 crore, including ₹1 crore of intangible assets. What is its tangible net worth?", "₹4 crore",
      ["₹6 crore", "₹5 crore", "₹1 crore"], "Lenders remove intangibles: 5 - 1 = 4.", "'₹' + num(5 - 1) + ' crore'"),
    Q("m", "Why look at consolidated accounts, not just standalone, for a group borrower?", "Subsidiaries' debt and losses show up there",
      ["Consolidated accounts always show smaller debt than standalone ones", "Standalone accounts are not audited", "Only consolidated accounts show GST"], "Group stress can pull down the borrower."),
    Q("m", "The auditor's report has a 'material uncertainty related to going concern'. What does this mean for a lender?", "A serious red flag about whether it can continue",
      ["Nothing important", "The company is very profitable and the audit found no issues at all", "The audit was not done"], "It needs deep review before any lending."),
    Q("m", "Revenue grew, but debtor days jumped from 45 to 110. What is the concern?", "Sales may be inflated or stuck, with weak collections",
      ["The company is collecting cash from customers much faster than before", "Inventory is falling", "Interest cost has gone down"], "Slow collections strain working capital and may hide bad sales."),
    Q("e", "Short-term borrowings in a balance sheet usually include...", "Working capital loans like cash credit",
      ["Share capital", "Long-term term loans only", "Trade payables"], "Cash credit and overdraft are short-term borrowings."),
    Q("h", "Equity is ₹6 crore and promoters have lent ₹2 crore as unsecured loans, formally subordinated to the bank. If the lender's policy treats such loans as quasi-equity, what is adjusted TNW?", "₹8 crore",
      ["₹6 crore", "₹4 crore", "₹2 crore"], "Subordinated promoter loans can be added: 6 + 2 = 8, if policy allows.", "'₹' + num(6 + 2) + ' crore'"),
    Q("h", "Operating profit is ₹10 crore but operating cash flow is -₹3 crore, as inventory and receivables rose ₹14 crore. What do you conclude?", "Growth is locking cash in stock and debtors; check why",
      ["The company is very liquid, since operating profit is well above interest", "Depreciation is too high", "The tax rate is wrong"], "Profits are stuck in stock and debtors."),
])
QS["s2"] = ("cratio", [
    Q("e", "A current ratio below 1 means...", "Current liabilities are higher than current assets",
      ["The company has no debt", "Profit is negative", "Fixed assets are high"], "Short-term dues exceed short-term assets: a liquidity concern."),
    Q("e", "DSCR (debt service coverage ratio) measures...", "Cash available to pay interest and principal due",
      ["Sales growth", "Share price", "Number of employees"], "Most lenders want it comfortably above 1."),
    Q("e", "A higher debt-equity ratio means...", "More borrowing per rupee of owners' money: more risk",
      ["Less risk", "More cash in the bank", "Lower interest cost always, since debt is cheaper than equity for any company"], "Owners have less of their own money at stake."),
    Q("m", "Net profit ₹30 lakh, depreciation ₹10 lakh, interest ₹15 lakh and principal repayment ₹25 lakh. What is DSCR?", "1.38",
      ["1.0", "2.2", "0.73"], "(30 + 10 + 15) / (15 + 25) = 55 / 40 = 1.375, about 1.38.", "f'{55 / 40:.2f}' if 30 + 10 + 15 == 55 and 15 + 25 == 40 else ''"),
    Q("m", "EBITDA ₹60 lakh and interest ₹20 lakh. What is the interest service coverage ratio?", "3.0",
      ["0.33", "2.0", "4.0"], "60 / 20 = 3.", "f'{60 / 20:.1f}'"),
    Q("m", "Total outside liabilities ₹12 crore and tangible net worth ₹4 crore. What is TOL/TNW?", "3",
      ["0.33", "16", "8"], "12 / 4 = 3. Lower is safer.", "num(F(12, 4))"),
    Q("m", "Total debt ₹50 crore and EBITDA ₹12.5 crore. What is debt to EBITDA?", "4x",
      ["2.5x", "6.25x", "0.25x"], "50 / 12.5 = 4 years of EBITDA to repay debt.", "num(F(50) / F(125, 10)) + 'x'"),
    Q("e", "The inventory holding period in days is...", "Inventory / cost of goods sold x 365",
      ["Sales / inventory", "Inventory x 365", "Profit / inventory x 100"], "It shows how long stock sits before it is sold."),
    Q("h", "A borrower's DSCR is 1.6. If cash available for debt service falls 25% and debt service stays the same, what is the new DSCR?", "1.2",
      ["1.35", "1.0", "1.4"], "1.6 x 0.75 = 1.2.", "num(F(16, 10) * F(3, 4))"),
    Q("h", "The peer median current ratio is 1.3. The borrower's has fallen from 1.25 to 1.05 over 3 years. What do you conclude?", "Liquidity is tightening; probe working capital",
      ["It is fine, because any current ratio above 1 is safe for a lender", "The borrower is better than peers", "Ratios don't matter for lending"], "Direction and peer gap both matter."),
])
QS["s3"] = ("retail", [
    Q("e", "FOIR stands for...", "Fixed obligations to income ratio",
      ["Fixed overdraft interest rate", "Final offer of interest rate", "Foreign income ratio"], "It is the share of income going to EMIs and fixed dues."),
    Q("e", "How many credit information companies are licensed in India?", "Four",
      ["One", "Two", "Ten"], "TransUnion CIBIL, Experian, Equifax and CRIF High Mark."),
    Q("e", "For a salaried applicant, which documents best prove income?", "Salary slips, bank statements and tax returns",
      ["A visiting card", "A rent agreement and a letter from the landlord about rent paid", "A college degree"], "Match them with each other."),
    Q("m", "Monthly income ₹80,000, existing EMIs ₹12,000 and policy FOIR 55%. What is the largest new EMI allowed?", "₹32,000",
      ["₹44,000", "₹36,000", "₹20,000"], "55% of 80,000 = 44,000; minus 12,000 = 32,000.", "inr(80000 * 55 // 100 - 12000)"),
    Q("m", "A credit report shows 3 hard enquiries at different lenders in the last month. What does this suggest?", "The applicant may be hungry for credit",
      ["The applicant is very creditworthy, since many lenders want to lend", "Nothing at all", "The report is wrong"], "Many recent enquiries can mean stress or rejected applications."),
    Q("m", "A self-employed applicant shows low income in returns but high bank credits. What is the right approach?", "Use only approved surrogate programmes, with checks",
      ["Approve on the bank credits alone", "Add all bank credits to the declared income and assess on the total", "Decline without looking"], "Surrogate programmes exist, with rules."),
    Q("m", "Property value ₹60 lakh, loan asked ₹51 lakh and policy maximum LTV 80%. What should you do?", "Offer at most ₹48 lakh",
      ["Approve ₹51 lakh", "Offer ₹60 lakh", "Offer ₹40.8 lakh"], "80% of 60 lakh = 48 lakh.", "'Offer at most ₹' + num(60 * F(80, 100)) + ' lakh'"),
    Q("e", "A co-applicant is added to a loan mainly to...", "Add income or ownership and share repayment duty",
      ["Get a lower GST rate", "Skip KYC", "Avoid a credit check on the main applicant, whose score is low"], "Both are liable for the loan."),
    Q("h", "Salary slips for different months use different fonts, and the employer can't be found online. What do you do?", "Treat it as possible fraud: verify and refer it",
      ["Approve, since the salary numbers match the declared income in the form", "Ask the customer to print new slips", "Ignore the fonts"], "Document tampering is a common fraud sign."),
    Q("h", "At 9% for 20 years, the EMI is about ₹900 per ₹1 lakh. The applicant can pay at most ₹27,000 a month. What is the largest loan, roughly?", "₹30 lakh",
      ["₹27 lakh", "₹24.3 lakh", "₹33 lakh"], "27,000 / 900 = 30, so about 30 lakh.", "'₹' + num(F(27000, 900)) + ' lakh'"),
])
QS["s4"] = ("msme", [
    Q("e", "In lending, CAM stands for...", "Credit appraisal memorandum",
      ["Current account maintenance", "Customer asset manager", "Cash allocation method"], "The CAM sets out the proposal, analysis and recommendation."),
    Q("e", "A cash credit limit is mainly used for...", "Working capital needs like stock and debtors",
      ["Buying land", "Paying dividends", "Long-term projects"], "It funds the operating cycle."),
    Q("e", "A term loan is usually taken for...", "Buying fixed assets or funding a project",
      ["Daily cash needs", "Paying salaries every month", "Short-term trade only"], "It is repaid in instalments over years."),
    Q("m", "The working capital gap is...", "Current assets minus non-bank current liabilities",
      ["Total assets minus equity", "Sales minus profit", "Fixed assets minus depreciation, plus the stock held on the last day"], "Bank finance and margin money fund this gap."),
    Q("m", "A promoter has many cheque bounces and pending fraud cases. Which of the 5 Cs does this hit most?", "Character",
      ["Collateral", "Capital", "Conditions"], "Character is about willingness and integrity to repay."),
    Q("m", "CMA data is...", "Past and projected financials in the bank's format",
      ["A GST return", "A bank statement", "A customer complaint register that banks check before giving limits"], "It includes operating statements, balance sheets and fund flows."),
    Q("m", "Why check a borrower's sister concerns?", "Funds can move between them; group stress spreads",
      ["They usually pay the borrower's taxes and salaries in tough months", "They are never related", "It is only for marketing"], "Group exposure and fund diversion are real risks."),
    Q("e", "Industry risk includes...", "Demand cycles, regulation and competition",
      ["The promoter's handwriting", "The bank's office location", "The colour of the logo"], "It affects every company in the sector."),
    Q("h", "Using the second method of lending (MPBF), current assets are ₹10 crore and current liabilities other than bank borrowings are ₹3 crore. What is the MPBF?", "₹4.5 crore",
      ["₹7 crore", "₹7.5 crore", "₹5.25 crore"], "MPBF = 75% of current assets - other current liabilities = 7.5 - 3.", "'₹' + num(F(3, 4) * 10 - 3) + ' crore'"),
    Q("h", "A borrower projects sales doubling from ₹20 crore to ₹40 crore next year, while the industry grows about 8%. What do you do?", "Challenge it with capacity, orders in hand and history",
      ["Accept it to keep the customer happy, as projections are the promoter's call", "Double the limit at once", "Ignore projections completely"], "Projections must be backed by evidence."),
])
QS["s5"] = ("secure", [
    Q("e", "Hypothecation means...", "A charge on movables; the borrower keeps them",
      ["The lender takes and keeps the goods in its own godown till repaid", "A charge on land", "A personal guarantee"], "Stock and vehicles are often hypothecated."),
    Q("e", "In a pledge...", "Possession of movable goods is given to the lender",
      ["The borrower keeps the goods", "Land is mortgaged", "No security is given"], "Gold loans are a common example."),
    Q("e", "A mortgage is a charge on...", "Immovable property such as land or a building",
      ["Shares only", "Stock in trade", "A salary"], "Movable assets use hypothecation or pledge."),
    Q("m", "Stock is ₹50 lakh and the margin is 25%. What is the drawing power on stock?", "₹37.5 lakh",
      ["₹50 lakh", "₹12.5 lakh", "₹62.5 lakh"], "50 x 75% = 37.5.", "'₹' + num(50 * F(3, 4)) + ' lakh'"),
    Q("m", "A covenant like 'DSCR at least 1.25' helps the lender by...", "Early warning and a right to act on a breach",
      ["Lowering the borrower's tax", "Removing the need for any security or guarantee on the loan", "Fixing the share price"], "Covenants are tripwires."),
    Q("m", "A personal guarantee from the promoter means...", "The promoter must pay personally if the company can't",
      ["The promoter gets a discount", "The company needs no security", "The bank guarantees the promoter's personal loans and credit cards"], "It aligns the promoter with repayment."),
    Q("m", "A charge on a company's assets must be registered with...", "The ROC, and CERSAI where it applies",
      ["The GST portal only", "The local police station and the district court", "SEBI only"], "Registration protects the lender's priority."),
    Q("e", "Under risk-based pricing, riskier borrowers usually get...", "A higher interest rate",
      ["A lower interest rate", "No interest", "The same rate as everyone"], "The rate reflects the expected loss and risk."),
    Q("h", "A business earns almost all its cash in 5 months of the year. How should its term loan repayment be structured?", "Instalments timed to the months cash comes in",
      ["Equal monthly EMIs all year", "One bullet payment at the end of 10 years, with interest paid only then", "Weekly payments"], "Match repayments to cash flows to avoid false defaults."),
    Q("h", "Two valuers value the collateral at ₹2 crore and ₹1.4 crore; policy says use the lower value. The loan is ₹1.2 crore. What is the LTV?", "About 85.7%",
      ["60%", "About 70.6%", "About 116.7%"], "1.2 / 1.4 = 85.7%.", "f'About {float(F(12, 14) * 100):.1f}%'"),
])
QS["s6"] = ("rating", [
    Q("e", "Which of these is a SEBI-registered credit rating agency in India?", "CRISIL",
      ["NPCI", "CIBIL", "NABARD"], "CRISIL, ICRA, CARE and India Ratings are among them; CIBIL is a credit bureau."),
    Q("e", "On a long-term rating scale, 'D' means...", "Default",
      ["Very strong", "Developing", "Domestic"], "AAA is the highest; D means the issuer has defaulted."),
    Q("m", "Expected loss is calculated as...", "PD x LGD x EAD",
      ["PD + LGD + EAD", "Interest x tenure", "Sales x margin"], "Probability of default, loss given default and exposure at default."),
    Q("m", "PD 2%, LGD 40% and EAD ₹50 crore. What is the expected loss?", "₹40 lakh",
      ["₹1 crore", "₹20 crore", "₹4 lakh"], "0.02 x 0.40 x 50 crore = 0.4 crore = 40 lakh.", "'₹' + num(F(2, 100) * F(40, 100) * 50 * 100) + ' lakh'"),
    Q("e", "On Indian rating scales, the lowest investment grade rating is...", "BBB-",
      ["AAA", "BB+", "D"], "Ratings below BBB- are sub-investment grade."),
    Q("m", "Basel norms mainly set...", "Minimum capital banks hold against risks",
      ["Interest rates on savings and fixed deposits for all banks", "GST rates", "Share prices"], "Capital absorbs losses."),
    Q("m", "Under RBI's IRAC norms, a substandard asset is...", "An NPA that has been an NPA for up to 12 months",
      ["A loan that is never overdue", "Any loan above ₹1 crore", "A loan written off"], "After 12 months as substandard it becomes doubtful."),
    Q("e", "Which is an early warning signal in a working capital account?", "Late stock statements and frequent overdrawing",
      ["Paying EMIs early", "Rising sales with timely payments", "Regular stock audits with no issues and EMIs paid on the due date"], "Small signs come before defaults."),
    Q("h", "An account has been an NPA for 20 months. What is its IRAC class?", "Doubtful (D1)",
      ["Substandard", "Standard", "Loss"], "Substandard for the first 12 months; then doubtful D1 for the next 12."),
    Q("h", "An agency downgrades a borrower from A to BBB- with a negative outlook. What should the lender do?", "Review the exposure and tighten monitoring",
      ["Nothing; it is still investment grade, so no action is needed", "Increase the limit at once", "Ignore outlooks"], "It is one notch above sub-investment grade and heading down."),
])
QS["s7"] = ("monitor", [
    Q("e", "Post-disbursement monitoring checks...", "End use of funds and repayment behaviour",
      ["Only the borrower's address", "The loan officer's attendance", "The borrower's social media"], "Problems are cheaper to fix early."),
    Q("e", "A stock statement is...", "A borrower's regular stock and debtors statement",
      ["A share price report", "A bank's own inventory list of stationery and cash at each branch", "A GST return"], "Usually submitted monthly for working capital limits."),
    Q("e", "An SMA-2 account is overdue for...", "61 to 90 days",
      ["1 to 30 days", "31 to 60 days", "More than 1 year"], "After 90 days it becomes an NPA."),
    Q("m", "When can an NPA loan generally be upgraded to standard?", "When all arrears are fully paid",
      ["When the borrower pays one EMI and promises to pay the rest soon", "After any partial payment", "When the borrower asks"], "RBI rules need the full arrears cleared."),
    Q("m", "The SARFAESI Act lets secured lenders...", "Enforce security without a court, for eligible loans",
      ["Charge any interest they like", "Avoid RBI rules", "Seize any asset of the borrower's relatives, secured or not, without notice"], "It speeds up recovery from secured assets."),
    Q("m", "Under the IBC, a financial creditor files an insolvency application with...", "The NCLT",
      ["The RBI", "The local police", "The rating agency"], "The National Company Law Tribunal handles corporate insolvency."),
    Q("m", "Restructuring a loan means...", "Changing terms like tenure or rate for a stressed borrower",
      ["Closing the loan at once", "Selling the borrower's house", "Raising the interest rate as a penalty and calling back the loan in full"], "It follows RBI rules and affects classification."),
    Q("e", "How must recovery agents behave?", "No threats or harassment; calls only at reasonable hours",
      ["Call at any hour", "Visit relatives and neighbours to shame the borrower into paying quickly", "Use force if needed"], "RBI rules protect borrowers from coercive recovery."),
    Q("h", "A stock statement shows stock of ₹2 crore, but a stock audit finds only ₹1.3 crore. What do you do?", "Recompute drawing power and check for diversion",
      ["Ignore the audit", "Increase the limit", "Trust the borrower's statement, since it is signed by the promoter"], "A big gap may mean inflated statements or diverted stock."),
    Q("h", "How is interest income on NPA accounts treated by banks?", "It is not booked as income until it is actually received",
      ["It is booked every month as usual", "It is doubled", "It is booked in advance"], "Income recognition on NPAs is on a cash basis under RBI rules."),
])
QS["s8"] = ("ctools", [
    Q("e", "A credit note should start with...", "A short summary of the proposal, risks and your view",
      ["The company's full history from its founding, year by year", "A list of all documents", "The analyst's name only"], "Committees read the top first."),
    Q("e", "A site visit and personal discussion help to...", "Check that the business is real and judge the management",
      ["Skip financial analysis", "Get a gift from the borrower", "Avoid documentation"], "You see the factory, stock and people."),
    Q("e", "Sales pushes you to approve a weak file before month end. What do you do?", "Assess it on merit and escalate the pressure",
      ["Approve it to help sales, then watch the account closely after disbursal", "Approve with no notes", "Delay without reason"], "Credit independence protects the lender."),
    Q("m", "In Excel, how do you quickly find accounts with more than 60 days past due?", "A filter or IF formula on the DPD column",
      ["Read every row", "Use a pie chart", "Sort by customer name and scan the rows for large amounts"], "Simple formulas flag risky accounts fast."),
    Q("m", "A credit committee asks, 'What is the biggest risk here?' What is a good answer?", "Name the main risk clearly and the mitigant in place",
      ["There are no risks", "List 20 minor risks", "Say you are not sure"], "Clarity shows you understand the case."),
    Q("m", "Which metrics belong on a loan portfolio dashboard?", "DPD buckets, NPA %, sector concentration and approval rates",
      ["Office electricity use", "Staff birthdays", "Share price of the lender only"], "They show risk and trends at a glance."),
    Q("m", "Where can you read why a listed borrower got its credit rating?", "The rating rationale on the rating agency's website",
      ["The borrower's ads", "A WhatsApp forward", "The GST portal"], "Rationales explain strengths, weaknesses and outlook."),
    Q("e", "Your relative applies for a loan that would come to you for appraisal. What do you do?", "Declare the conflict and step away from the file",
      ["Appraise it quickly", "Approve it without checks", "Hide the relation"], "Conflicts must be declared."),
    Q("h", "Vintage analysis shows loans from one sourcing channel default 3 times more within 6 months. What do you recommend?", "Investigate that channel and tighten its rules",
      ["Increase business from that channel, since it brings the most volume", "Ignore it; defaults are normal", "Stop all lending"], "Early defaults by channel often point to sourcing problems."),
    Q("h", "After a policy change, the approval rate rose from 40% to 70%, but early defaults doubled. What do you suggest?", "Review and tune the cut-offs to balance growth with losses",
      ["Keep it; more approvals are always good", "Hide the default data", "Approve everyone"], "Growth that costs more in losses than it earns is not growth."),
])
QS["s9"] = ("cproj", [
    Q("e", "Which credit project description is strongest?", "Wrote a CAM for a made-up auto-parts MSME with 3-year ratios, working capital assessment, a DSCR stress test and a clear sanction view",
      ["Did a credit project", "Know credit", "Interested in banking"], "Specific, measured and decisive."),
    Q("m", "What data should your credit projects use?", "Public annual reports or made-up borrowers",
      ["Real customer files from an internship", "A friend's bank statements", "Screenshots of a lender's system"], "Borrower data is confidential."),
    Q("m", "The interviewer asks why you recommended a lower limit than requested. What is a strong answer?", "Show the cycle and DSCR behind your limit",
      ["The customer seemed nervous during the personal discussion", "I always cut limits", "My senior said so"], "Numbers should back the decision."),
    Q("e", "What should your retail scorecard file show?", "The rules, points, cut-off and decisions for each applicant",
      ["Only the final total", "Real applicants' PANs", "A logo"], "Reviewers want to see the logic."),
    Q("h", "Your listed company review says 'avoid' but its rating is AA. What do you say?", "Explain the risks you found and what would change your view",
      ["Ratings are always wrong", "Change your view to match the rating, since agencies have more information than you", "Hide the rating"], "Independent, reasoned views are valued."),
])

TASKS = {
    "s1": ["Take a listed company's annual report and list its debt, guarantees, related party balances and any auditor remarks a lender should know.",
           "Compare its standalone and consolidated debt and explain the difference in 5 lines."],
    "s2": ["Build an Excel sheet that spreads 3 years of financials and calculates 12 lending ratios for any company.",
           "Stress the DSCR of one company for a 20% fall in sales and a 2% rise in interest rates."],
    "s3": ["Make a retail loan checklist for salaried and self-employed applicants with documents, checks and red flags.",
           "Calculate eligibility (FOIR and LTV) for 10 made-up home loan applicants in Excel and give a decision for each."],
    "s4": ["Write a 3-page CAM for a made-up MSME using the 5 Cs, with ratios, working capital assessment and a recommendation.",
           "Prepare a simple CMA-style operating statement with 2 years of actuals and 2 years of projections for the same MSME."],
    "s5": ["Make a table of security types (hypothecation, pledge, mortgage, guarantee) with an example, possession and registration for each.",
           "Design a repayment schedule for a seasonal business and compare its DSCR with equal EMIs."],
    "s6": ["Read 3 rating rationales from different agencies for companies in one sector and list the key strengths and weaknesses of each.",
           "Calculate expected loss for a made-up portfolio of 10 loans with PD, LGD and EAD in Excel."],
    "s7": ["Build an SMA and NPA tracker for 50 made-up accounts that shows each account's bucket from days past due.",
           "Write a one-page note on the steps a lender takes from SMA-0 to recovery, in plain words."],
    "s8": ["Present your CAM in a 5-minute recorded talk as if to a credit committee, then note 3 questions they might ask.",
           "Build a small portfolio dashboard with DPD buckets, sector concentration and monthly approval rates."],
}


if __name__ == "__main__":
    write(ROLE, road, QS, TASKS)
