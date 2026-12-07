#!/usr/bin/env python3
"""Financial Analyst: writes the roadmap and quiz JSON.

python3 scripts/paths/financial-analyst.py            write both files
python3 scripts/paths/financial-analyst.py --verify   also re-calculate every number question (exact fractions) and compare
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
ROLE = "financial-analyst"

S = []
S.append(step(1, "Accounting and financial statements", "3 weeks",
    [("Core", ["Accounting equation and double entry", "Statement of profit and loss", "Balance sheet", "Cash flow statement",
               "How the three statements link", "Accrual vs cash basis", "Schedule III format for Indian companies"]),
     ("Advanced", ["Ind AS basics", "Notes to accounts", "Revenue recognition basics", "Depreciation and amortisation", "Working capital items"])],
    dict(pro=["Read one real annual report of a listed Indian company end to end, notes included.", "Trace one number (say, profit) from the P&L into the balance sheet and the cash flow statement."],
         avoid=["Treating profit and cash as the same thing.", "Skipping the notes to accounts; the real story is often there."],
         edge=["Explaining why a profitable company can run out of cash", "Spotting a big change in receivables before anyone asks"]),
    [ICAI_AS, ICAI_BOS, KHAN_FIN, Y_RACHANA, Y_GURUKUL, Y_KHAN],
    note="Finance analysis stands on accounting. If you are from B.Com you may know much of this; still do the quiz."))
S.append(step(2, "Excel for finance", "3 weeks",
    [("Core", ["Cell references and clean formulas", "SUMIFS, XLOOKUP and INDEX-MATCH", "Financial functions (NPV, XNPV, IRR, XIRR, PMT)",
               "Pivot tables for finance data", "Charts for finance", "Keyboard shortcuts", "Model formatting conventions"]),
     ("Advanced", ["Data tables for sensitivity", "Goal Seek and Scenario Manager", "Power Query basics", "Formula auditing tools", "Named ranges"])],
    dict(pro=["Use the keyboard more than the mouse; speed shows in Excel tests.", "Keep inputs in one place and colour them, so anyone can change an assumption."],
         avoid=["Typing numbers inside formulas, like =B5*1.18.", "Merging cells in data you will filter or pivot."],
         edge=["A two-way data table of value vs growth and discount rate", "Checking a colleague's sheet with Trace Precedents in minutes"]),
    [XL, XL_FUNCS, Y_LEILA, Y_CHANDOO, Y_KENJI, Y_MOTH],
    milestone="Finance Executive, Junior Financial Analyst"))
S.append(step(3, "Financial statement analysis", "3 weeks",
    [("Core", ["Horizontal and vertical analysis", "Profitability ratios", "Liquidity ratios", "Leverage and coverage ratios",
               "Efficiency ratios and days", "Return ratios (ROE, ROCE)", "DuPont analysis"]),
     ("Advanced", ["Cash conversion cycle", "Quality of earnings", "Peer comparison", "Reading an annual report", "Red flags in accounts"])],
    dict(pro=["Always compare a ratio with the company's own past and with 3-4 peers.", "Write one line of 'why' next to every ratio that moved."],
         avoid=["Calculating 30 ratios and explaining none.", "Comparing a bank's ratios with a cement company's."],
         edge=["Showing that profit growth came from one-time other income", "Linking a rise in debtor days to a change in credit policy"]),
    [SCREENER, BSE, VARSITY, Y_VARSITY, Y_RACHANA, Y_SHARAN]))
S.append(step(4, "Corporate finance and valuation", "3-4 weeks",
    [("Core", ["Time value of money", "NPV and IRR", "Cost of equity (CAPM)", "WACC", "Free cash flow", "DCF valuation", "Terminal value"]),
     ("Advanced", ["Relative valuation (P/E, EV/EBITDA)", "Enterprise value vs equity value", "Capital budgeting decisions", "Dividends and buybacks", "Valuation sensitivity"])],
    dict(pro=["Write every assumption with its source: risk-free rate, beta, growth, margins.", "Cross-check a DCF with 2-3 peer multiples."],
         avoid=["Terminal growth higher than the long-run growth of the economy.", "Mixing nominal cash flows with a real discount rate."],
         edge=["Explaining what you must believe for the market price to be right", "Reading Damodaran's data sets for industry betas and margins"]),
    [DAMODARAN, WHARTON_CF, MIT_FIN, Y_DAMODARAN, Y_KENJI, Y_WSP],
    milestone="Financial Analyst"))
S.append(step(5, "Financial modelling", "4 weeks",
    [("Core", ["Model structure: inputs, calculations, outputs", "Revenue build-up", "Cost and margin forecasts", "Three-statement model",
               "Debt and interest schedule", "Fixed asset and depreciation schedule", "Balance checks"]),
     ("Advanced", ["Circular references and iteration", "Scenario switches", "Model documentation", "Version control for models", "Model review checklist"])],
    dict(pro=["Build one model from a blank sheet; don't only fill in templates.", "Add a check row that turns red if the balance sheet does not balance."],
         avoid=["One giant sheet with inputs mixed into formulas.", "Hiding errors with IFERROR instead of fixing them."],
         edge=["A model a stranger can follow without asking you", "A scenario switch that flips the whole model between base, bull and bear"]),
    [CFI, XL, Y_WSP, Y_KENJI, Y_LEILA],
    note="Use a real listed company for practice; its annual report gives you the history to build from."))
S.append(step(6, "Budgeting, forecasting and FP&A", "3 weeks",
    [("Core", ["Annual budget process", "Rolling forecasts", "Variance analysis", "Cost centres and profit centres", "Fixed and variable costs",
               "Break-even analysis", "Monthly MIS reporting"]),
     ("Advanced", ["Zero-based budgeting", "Driver-based planning", "Unit economics (CAC, LTV)", "Cash flow forecasting", "KPI dashboards"])],
    dict(pro=["Explain every variance with a cause and an owner, not just a number.", "Tie the forecast to drivers people understand: stores, orders, price, headcount."],
         avoid=["Budgets copied from last year plus 10%.", "Reporting a variance without checking if the actual is booked right."],
         edge=["A flexed budget that separates volume effects from price effects", "A 13-week cash forecast for a tight month"]),
    [XL, PBI, CFI, Y_KENJI, Y_GUY, Y_LEILA],
    milestone="FP&A Analyst, Business Finance Analyst"))
S.append(step(7, "Markets, economy and industry analysis", "2-3 weeks",
    [("Core", ["Indian financial system (RBI, SEBI)", "Equity markets (NSE, BSE)", "Debt markets and bond yields", "Mutual funds basics",
               "Interest rates and inflation", "Taxes in financial analysis (GST, income tax)", "Industry analysis (Porter's five forces)"]),
     ("Advanced", ["Credit ratings (CRISIL, ICRA, CARE)", "Macro indicators (GDP, CPI, IIP)", "Reading RBI policy and SEBI updates", "Sector KPIs", "Company filings on BSE and NSE"])],
    dict(pro=["Read one business newspaper daily and note one number that matters to your sector.", "Learn the 4-5 KPIs that drive your industry (for banks: NIM, NPA, CASA)."],
         avoid=["Giving stock tips; analysts explain, they don't promise returns.", "Using old rates or data without checking the date."],
         edge=["Explaining how a repo rate change flows into a company's interest cost", "Building a sector note with 5 peers on one page"]),
    [RBI, SEBI, SEBI_INV, YALE_MKT, VARSITY, Y_VARSITY, Y_PRANJAL, Y_BAGEL]))
S.append(step(8, "Reporting, tools and communication", "2-3 weeks",
    [("Core", ["PowerPoint for finance", "Writing a short finance memo", "Charts that tell the story", "Power BI basics for finance",
               "Presenting to managers", "ERP basics (SAP, Oracle, Tally)", "Data accuracy checks"]),
     ("Advanced", ["SQL basics for finance data", "Python basics for finance (pandas)", "Automating monthly reports", "Certifications (CFA Program, NISM)",
                   "Ethics, confidentiality and insider rules"])],
    dict(pro=["Lead with the answer: the first line of a memo is the recommendation.", "Show numbers in the unit your audience uses (lakh, crore) and say so on every chart."],
         avoid=["Slides full of tables with no message.", "Sharing unpublished company results with anyone outside the need-to-know group."],
         edge=["A 5-slide deck that gets a decision in one meeting", "A Power BI report that replaces a weekly Excel pack"]),
    [PPT, PBI, CFA, NISM, Y_GUY, Y_LEILA],
    milestone="Financial Analyst, Senior Financial Analyst"))

PROJECTS = [
    proj("Ratio analysis of a listed company",
         "Take 5 years of a listed Indian company (say, an FMCG or IT firm) from its annual reports, compute 15 key ratios, compare with 3 peers and write a one-page note."),
    proj("Three-statement model",
         "Build a linked P&L, balance sheet and cash flow model with a 5-year forecast, a debt schedule and a balance check that stays at zero."),
    proj("DCF valuation with sensitivity",
         "Value the same company with a DCF and peer multiples, show a data table of value vs WACC and terminal growth, and compare with the market price."),
    proj("Budget vs actual dashboard",
         "A monthly budget vs actual report for a made-up retail chain in rupees, with variance by store and cost head, a waterfall chart and a short summary."),
]
S.append(projects_step("4-5 weeks", "Financial Analyst (fresher), FP&A Analyst (fresher)",
    "A project ticks only when you add its file link and a short video or report link.", "Report or video link", PROJECTS,
    dict(pro=["Use public data (annual reports, BSE or NSE filings) and list every source.", "Keep an assumptions sheet and explain each number in one line."],
         avoid=["Templates downloaded and filled in without understanding.", "Real employer data in files you share."],
         edge=["A 2-minute video walking through your model's checks", "A one-page investment note with a clear view and risks"]),
    [BSE, SCREENER, XL]))
S.append(interview_step("1-2 weeks", "Question -> Data -> Analysis -> Numbers -> Insight -> Recommendation",
    ["Accounting and statements round", "Excel or modelling test", "Valuation and corporate finance questions", "Company case study",
     "Business sense and guesstimates", "Explaining your own projects"],
    dict(pro=["Practise walking through the three statements when depreciation goes up by ₹10, out loud.", "Explain each project with the framework in 3 minutes."],
         avoid=["Memorised formulas you can't apply to a real company.", "Claiming modelling skills you can't show in a live Excel test."],
         edge=["Pitching one stock or company with a clear view and two risks", "Doing a quick ratio analysis live from an annual report"])))

TOPICS_LINE = "Turn numbers into decisions: financial statements, Excel, ratio analysis, valuation, financial modelling, budgeting and FP&A, markets and clear reporting. 10 steps, {TOPICS} topics, practice questions in every step."
road = {
    "id": ROLE, "title": "Financial Analyst", "line": TOPICS_LINE,
    "motto": "Every number tells a story. Find it, check it, explain it.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Com, BBA, BMS, MBA Finance or economics student or graduate", "time": "5-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already works in accounts, MIS or finance operations", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already does analysis or reporting in a finance team", "time": "2 months", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Finance Executive, MIS Analyst, FP&A trainee and equity research associate roles. Many analysts start in finance operations at large companies and shared service centres in Bengaluru, Hyderabad, Pune, Mumbai and Gurugram.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Read and link the three financial statements", "Analyse a company with ratios and peer comparison", "Value a business with DCF and multiples",
               "Build a three-statement financial model in Excel", "Prepare budgets, forecasts and variance reports", "Present findings in a clear memo or deck"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
QS = {}
QS["s1"] = ("fs", [
    Q("e", "A company buys machinery worth ₹5,00,000 on credit. What happens to the accounting equation?", "Assets and liabilities both rise by ₹5,00,000",
      ["Assets rise and capital falls by ₹5,00,000", "Only assets rise by ₹5,00,000; nothing else changes", "Liabilities rise and capital rises"], "A new asset comes in and a creditor (liability) is created for the same amount."),
    Q("e", "Which statement shows what a company owns and owes on one date?", "Balance sheet",
      ["Statement of profit and loss", "Cash flow statement", "Sales budget"], "The balance sheet is a snapshot on a date; the P&L covers a period."),
    Q("m", "Revenue ₹10,00,000, cost of goods sold ₹6,00,000 and operating expenses ₹2,50,000. What is operating profit (EBIT)?", "₹1,50,000",
      ["₹4,00,000", "₹3,50,000", "₹2,50,000"], "10,00,000 - 6,00,000 - 2,50,000 = 1,50,000.", "inr(1000000-600000-250000)"),
    Q("e", "In an indirect-method cash flow statement, what do you do with depreciation?", "Add it back to net profit",
      ["Subtract it from net profit", "Show it under investing activities", "Ignore it"], "Depreciation reduced profit but no cash left the business."),
    Q("m", "Net profit rose this year but operating cash flow fell sharply. What is the most likely reason?", "Receivables or inventory grew a lot",
      ["The company paid a dividend", "Depreciation went up", "The company raised a large new bank loan this year"], "Money stuck in debtors and stock lowers operating cash even when profit rises."),
    Q("m", "A customer pays ₹1,20,000 in March for a one-year service that starts in April. In the March accounts this amount is...", "A liability (advance received from customer)",
      ["Revenue for March, since the cash has already come in", "An expense for March", "Share capital"], "Revenue is earned only when the service is given; till then it is owed."),
    Q("e", "Which law's Schedule III sets the format of financial statements for Indian companies?", "Companies Act, 2013",
      ["GST Act", "SEBI Act", "Indian Contract Act"], "Schedule III of the Companies Act, 2013 gives the balance sheet and P&L format."),
    Q("m", "A company buys a delivery van for cash. Where does this show in the cash flow statement?", "Investing activities",
      ["Operating activities", "Financing activities", "It does not show"], "Buying long-term assets is an investing outflow."),
    Q("h", "Inventory goes up by ₹2 lakh and trade payables go up by ₹3 lakh. Ignoring everything else, what is the effect on operating cash flow?", "Up by ₹1 lakh",
      ["Down by ₹5 lakh", "Up by ₹5 lakh", "Down by ₹1 lakh"], "More stock uses ₹2 lakh; paying suppliers later saves ₹3 lakh: net +₹1 lakh.", "'Up by ₹' + num(-2+3) + ' lakh'"),
    Q("h", "Net profit ₹8 lakh, depreciation ₹2 lakh, receivables up ₹3 lakh and a loan of ₹4 lakh repaid. What is cash flow from operations?", "₹7 lakh",
      ["₹3 lakh", "₹13 lakh", "₹10 lakh"], "8 + 2 - 3 = 7. The loan repayment is a financing flow, not operating.", "'₹' + num(8+2-3) + ' lakh'"),
])
QS["s2"] = ("fxl", [
    Q("e", "The interest rate is in B1. A formula in C5 must keep pointing to B1 when copied down. Which reference do you use?", "$B$1",
      ["B1", "B$1$", "#B1"], "Dollar signs fix both the column and the row."),
    Q("e", "Which Excel function gives the NPV of cash flows that come on irregular dates?", "XNPV",
      ["NPV", "PMT", "RATE"], "XNPV takes a list of dates; NPV assumes equal periods."),
    Q("m", "What does =PMT(10%/12, 12, -120000) calculate?", "The monthly EMI on ₹1,20,000 for 12 months at 10% a year",
      ["The total interest for one year", "The yearly payment on ₹1,20,000 over 12 years at 10% a year", "The value of ₹1,20,000 after 12 years"], "Monthly rate, 12 monthly periods, present value 1,20,000."),
    Q("m", "In most finance models, what does a blue font colour on a number usually mean?", "It is a hard-coded input or assumption",
      ["It is a formula", "It is a formula linking to another sheet or file", "It is an error"], "The common convention: blue inputs, black formulas, green links to other sheets."),
    Q("e", "Which tool shows how NPV changes for many values of growth and discount rate at once?", "Data table (What-If Analysis)",
      ["Goal Seek", "Flash Fill", "Freeze Panes"], "A two-way data table fills a grid of results for two changing inputs."),
    Q("m", "You need the growth rate that makes NPV exactly zero, quickly, for one case. Which tool fits?", "Goal Seek",
      ["Data table", "Remove Duplicates", "Text to Columns"], "Goal Seek changes one input until a formula hits a target value."),
    Q("e", "Which Formulas-tab tool draws arrows to the cells a formula uses?", "Trace Precedents",
      ["Trace Dependents", "Evaluate Sum", "Show Values"], "Precedents feed the formula; dependents use its result."),
    Q("m", "A SIP had cash flows on different dates over 3 years. Which function gives the correct annual return?", "XIRR with the cash flows and their dates",
      ["IRR with the cash flows only, ignoring the dates", "AVERAGE of yearly returns", "NPV at 12%"], "XIRR uses the real dates, so uneven gaps are handled."),
    Q("h", "Cash flows are -1,000 now, then 300, 400 and 500 at the end of years 1, 2 and 3. What is the IRR, roughly?", "About 8.9%",
      ["About 20.0%", "About 6.7%", "About 12.5%"], "8.9% is the rate at which the discounted inflows equal 1,000.", "f'About {irr([-1000, 300, 400, 500]) * 100:.1f}%'"),
    Q("h", "B1 has the year-0 outflow of -1,000 and B2:B4 have the inflows of years 1-3. Which formula gives the correct NPV at 10%?", "=NPV(10%,B2:B4)+B1",
      ["=NPV(10%,B1:B4)", "=NPV(10%,B2:B4)-B1", "=NPV(B1:B4,10%)"], "Excel's NPV treats its first value as one period away, so add the year-0 flow outside it."),
])
QS["s3"] = ("ratio", [
    Q("e", "The current ratio is...", "Current assets divided by current liabilities",
      ["Current liabilities divided by equity", "Net profit divided by sales", "Total debt divided by total assets"], "It shows if short-term assets cover short-term dues."),
    Q("m", "Current assets ₹6 lakh (of which inventory ₹2 lakh) and current liabilities ₹4 lakh. What is the quick ratio?", "1.0",
      ["1.5", "0.5", "2.0"], "(6 - 2) / 4 = 1.0. Inventory is left out because it takes time to turn into cash.", "f'{(6 - 2) / 4:.1f}'"),
    Q("e", "A debt-to-equity ratio of 2.5 means...", "Debt is 2.5 times shareholders' equity",
      ["Equity is 2.5 times debt", "The company has no debt", "Profit is 2.5 times debt"], "It compares borrowed money with owners' money."),
    Q("m", "EBIT is ₹12 crore and interest expense is ₹3 crore. What is the interest coverage ratio?", "4 times",
      ["3 times", "9 times", "0.25 times"], "12 / 3 = 4. Lenders like this comfortably above 1.", "num(F(12, 3)) + ' times'"),
    Q("m", "Trade receivables are ₹30 lakh and yearly credit sales are ₹3.65 crore. What are debtor days, using 365 days?", "30 days",
      ["10 days", "45 days", "73 days"], "30 / 365 x 365 = 30 days (3.65 crore = 365 lakh).", "num(F(30, 365) * 365) + ' days'"),
    Q("e", "Which ratio shows the profit made for each rupee of shareholders' equity?", "Return on equity (ROE)",
      ["Current ratio", "Asset turnover", "Debtor days"], "ROE = net profit / shareholders' equity."),
    Q("h", "Net profit margin 10%, asset turnover 1.5 times and equity multiplier 2. What is ROE by DuPont analysis?", "30%",
      ["13.5%", "15%", "20%"], "ROE = margin x turnover x equity multiplier = 10% x 1.5 x 2.", "num(F(10) * F(3, 2) * 2) + '%'"),
    Q("m", "Gross margin fell from 40% to 34% while sales grew. What do you check first?", "Raw material costs, selling prices and discounts",
      ["Interest cost", "Depreciation method", "Number of shareholders"], "Gross margin depends on price and direct costs, not on finance or overheads."),
    Q("e", "In vertical analysis of a P&L, each line is shown as a percentage of...", "Revenue",
      ["Total assets", "Last year's same line", "Net profit"], "Common-size P&L divides each line by revenue; horizontal analysis compares years."),
    Q("h", "Inventory days 60, receivable days 45 and payable days 40. What is the cash conversion cycle?", "65 days",
      ["145 days", "25 days", "55 days"], "60 + 45 - 40 = 65 days of cash tied up in operations.", "num(60 + 45 - 40) + ' days'"),
])
QS["s4"] = ("val", [
    Q("e", "Why is ₹1,00,000 today worth more than ₹1,00,000 a year from now?", "Money today can be invested to earn a return",
      ["Prices always fall over time", "Banks charge for keeping money", "It is not; they are equal"], "This is the time value of money."),
    Q("m", "What is the present value of ₹1,21,000 received in 2 years at 10% a year?", "₹1,00,000",
      ["₹1,10,000", "₹96,800", "₹1,21,000"], "1,21,000 / 1.1 / 1.1 = 1,00,000.", "inr(F(121000) / F(11, 10) ** 2)"),
    Q("e", "Under the NPV rule, accept an independent project when NPV is...", "Greater than zero",
      ["Less than zero", "Equal to the IRR", "Greater than the payback period"], "Positive NPV means it earns more than the required return."),
    Q("m", "Risk-free rate 7%, beta 1.2 and expected market return 12%. What is the cost of equity by CAPM?", "13%",
      ["12%", "14.4%", "8.4%"], "7% + 1.2 x (12% - 7%) = 13%.", "num(7 + F(6, 5) * (12 - 7)) + '%'"),
    Q("m", "Equity is 60% of capital at 14%, debt is 40% at 10% before tax, tax rate 25%. What is WACC?", "11.4%",
      ["12.4%", "12%", "10.6%"], "0.6 x 14 + 0.4 x 10 x (1 - 0.25) = 8.4 + 3.0 = 11.4%.", "num(F(6, 10) * 14 + F(4, 10) * 10 * (1 - F(1, 4))) + '%'"),
    Q("e", "Free cash flow to the firm is roughly...", "EBIT after tax + depreciation - capex - increase in working capital",
      ["Net profit + dividends", "Revenue - all expenses", "Cash in the bank at year end"], "It is the cash left for all providers of capital."),
    Q("h", "The first free cash flow after the forecast period is ₹110 crore, WACC is 12% and long-term growth is 2%. What is the terminal value by the growth model?", "₹1,100 crore",
      ["₹917 crore", "₹786 crore", "₹1,122 crore"], "TV = FCF / (WACC - g) = 110 / 0.10.", "'₹' + num(F(110) / (F(12, 100) - F(2, 100))).replace('1100', '1,100') + ' crore'"),
    Q("m", "Enterprise value ₹1,000 crore, debt ₹300 crore and cash ₹100 crore. What is the equity value?", "₹800 crore",
      ["₹1,200 crore", "₹600 crore", "₹1,400 crore"], "Equity = EV - debt + cash.", "'₹' + num(1000 - 300 + 100) + ' crore'"),
    Q("e", "The P/E ratio is...", "Share price divided by earnings per share",
      ["Earnings per share divided by dividend", "Price divided by book value", "Profit divided by equity"], "It shows how many rupees investors pay for one rupee of yearly earnings."),
    Q("h", "Peers trade at 10x EV/EBITDA. Your company's EBITDA is ₹50 crore, net debt ₹120 crore and it has 10 crore shares. What is the value per share?", "₹38",
      ["₹50", "₹62", "₹12"], "EV = 500; equity = 500 - 120 = 380; per share = 380 / 10.", "'₹' + num(F(10 * 50 - 120, 10))"),
])
QS["s5"] = ("model", [
    Q("e", "A well-built financial model keeps which three parts separate?", "Inputs, calculations and outputs",
      ["Charts, colours and fonts", "Sales, purchases and payroll", "Monthly, quarterly and yearly tabs"], "Separation makes the model easy to change and check."),
    Q("e", "A balance check row in a model should show what in every period?", "Zero (assets minus liabilities and equity)",
      ["The cash balance", "Total revenue", "The tax rate"], "Any number other than zero means something is not linked."),
    Q("m", "For a retail chain, a bottom-up revenue forecast is usually built as...", "Number of stores x revenue per store",
      ["Last year's revenue + 10%", "Total market size only", "Net profit / margin"], "Driver-based builds use numbers managers can check and change."),
    Q("m", "In a debt schedule, closing debt equals...", "Opening debt + new borrowing - repayments",
      ["Opening debt + interest", "Interest / rate", "Opening debt - interest"], "Interest is an expense; it does not change the loan balance unless it is added to it."),
    Q("m", "Interest is calculated on average debt, while debt depends on cash after interest. What does this create?", "A circular reference; use a switch and iteration",
      ["A #N/A error that you hide with IFERROR", "A pivot table refresh", "Nothing; Excel ignores it"], "A circuit-breaker switch lets you break the loop if the model goes wrong."),
    Q("e", "Closing net fixed assets equal...", "Opening net fixed assets + capex - depreciation",
      ["Opening + depreciation - capex", "Capex only", "Revenue x asset turnover always"], "This is the basic fixed asset roll-forward."),
    Q("h", "Your balance sheet is off each year by exactly the yearly change in one cash flow line. What is the most likely cause?", "A cash flow line not linked (or wrongly signed) to the balance sheet",
      ["The tax rate is too high", "Excel's calculation is set to manual, so it needs a full recalculation", "Revenue growth is too fast"], "Every cash flow line must move a balance sheet item; a missing link shows up as this gap."),
    Q("e", "Why avoid typing numbers inside formulas, like =C5*1.07?", "The assumption is hidden and hard to find or change",
      ["Excel calculates much slower when formulas contain typed numbers", "It always gives an error", "It cannot be printed"], "Put the 7% in a labelled input cell and point to it."),
    Q("m", "A switch cell holds 1, 2 or 3 for base, bull and bear cases. Which formula picks the right growth rate?", "CHOOSE (or INDEX) driven by the switch cell",
      ["VLOOKUP on the sheet name", "CONCAT of the three rates", "SUM of the three rates"], "CHOOSE(switch, base, bull, bear) returns the case you select."),
    Q("h", "Opening debt ₹100 crore, ₹20 crore repaid at year end, interest 10% on average debt. What is the interest for the year?", "₹9 crore",
      ["₹10 crore", "₹8 crore", "₹12 crore"], "Average debt = (100 + 80) / 2 = 90; 10% of 90 = 9.", "'₹' + num(F(100 + 80, 2) / 10) + ' crore'"),
])
QS["s6"] = ("fpa", [
    Q("e", "Sales budget ₹100 lakh; actual sales ₹95 lakh. What is the variance?", "₹5 lakh adverse",
      ["₹5 lakh favourable", "₹95 lakh adverse", "No variance"], "Lower sales than budget is unfavourable (adverse).", "'₹' + num(100 - 95) + ' lakh adverse'"),
    Q("m", "Fixed costs ₹6 lakh a month, selling price ₹500 and variable cost ₹300 per unit. What is the break-even volume?", "3,000 units",
      ["1,200 units", "2,000 units", "12,000 units"], "6,00,000 / (500 - 300) = 3,000 units.", "f'{600000 // (500 - 300):,} units'"),
    Q("e", "A rolling forecast means...", "Updating it often so it always looks a fixed period ahead",
      ["Locking the annual budget and comparing actuals to it all year", "Forecasting only the last month", "Copying last year's numbers"], "For example, each month you add a new month so you always see 12 months ahead."),
    Q("h", "Budgeted fully variable expense ₹40 lakh; volume was 25% above budget; actual expense ₹48 lakh. What is the flexed budget variance?", "₹2 lakh favourable",
      ["₹8 lakh adverse", "₹2 lakh adverse", "₹10 lakh favourable"], "Flexed budget = 40 x 1.25 = 50; actual 48 is 2 below it.", "'₹' + num(40 * F(5, 4) - 48) + ' lakh favourable'"),
    Q("e", "Which of these is usually a fixed cost for a factory?", "Factory rent",
      ["Raw material", "Packing material", "Sales commission"], "Rent stays the same whatever the output in the short term."),
    Q("m", "Selling price ₹200 and variable cost ₹120 per unit. What is the contribution margin ratio?", "40%",
      ["60%", "80%", "25%"], "(200 - 120) / 200 = 40%.", "num(F(200 - 120, 200) * 100) + '%'"),
    Q("m", "Zero-based budgeting means...", "Every expense must be justified from zero each budget cycle",
      ["Every cost line is set at zero growth over last year's actual spend", "Only zero-cost items are allowed", "Last year's budget is reused"], "It avoids carrying old costs forward without asking why."),
    Q("e", "An HR department in a manufacturing company is usually treated as a...", "Cost centre",
      ["Profit centre", "Investment centre", "Revenue centre"], "It incurs costs but does not earn revenue directly."),
    Q("h", "Customer acquisition cost ₹2,000; gross margin per customer ₹250 a month; customers stay 16 months on average. What is the LTV to CAC ratio?", "2x",
      ["8x", "0.5x", "1.25x"], "LTV = 250 x 16 = 4,000; 4,000 / 2,000 = 2.", "num(F(250 * 16, 2000)) + 'x'"),
    Q("m", "Your cash flow forecast shows a shortfall in month 4. What is the best first action?", "Flag it early; plan collections, payment timing or a working capital line",
      ["Wait until month 4 to see whether the shortfall really happens before telling anyone", "Cut the forecast so it looks fine", "Stop all salaries"], "Early warning gives management options; hiding it removes them."),
])
QS["s7"] = ("mkt", [
    Q("e", "Who regulates the securities market in India?", "SEBI",
      ["RBI", "IRDAI", "NABARD"], "SEBI regulates stock exchanges, brokers, mutual funds and listed companies' disclosures."),
    Q("e", "Who decides the repo rate in India?", "RBI's Monetary Policy Committee",
      ["SEBI board", "Ministry of Corporate Affairs", "NSE"], "The MPC sets the policy repo rate."),
    Q("m", "When market interest rates rise, the prices of existing fixed-coupon bonds usually...", "Fall",
      ["Rise", "Stay the same", "Double"], "New bonds pay more, so old bonds must get cheaper to compete."),
    Q("m", "A bond with face value ₹1,000 and an 8% annual coupon trades at ₹800. What is its current yield?", "10%",
      ["8%", "6.4%", "12.5%"], "Coupon ₹80 / price ₹800 = 10%.", "num(F(80, 800) * 100) + '%'"),
    Q("e", "Nifty 50 is an index of...", "50 large companies listed on NSE",
      ["50 banks in India", "50 mutual funds", "50 government bonds"], "Sensex is BSE's 30-stock index."),
    Q("m", "RBI's inflation target is set in terms of which measure?", "CPI (consumer price) inflation",
      ["WPI (wholesale price) inflation", "IIP growth", "GDP growth"], "India's flexible inflation targeting uses headline CPI."),
    Q("h", "A bond with face value ₹1,000 pays an 8% annual coupon and has 2 years left. The market yield is 10%. What is its price, roughly?", "About ₹965",
      ["About ₹1,000", "About ₹1,035", "About ₹800"], "80 / 1.1 + 1,080 / 1.1^2 = 72.7 + 892.6 = about 965.", "'About ₹' + str(round(float(F(80) / F(11, 10) + F(1080) / F(11, 10) ** 2)))"),
    Q("e", "Porter's five forces are used to...", "Analyse how competitive and profitable an industry is",
      ["Calculate WACC", "Prepare a cash flow statement", "File GST returns"], "Rivalry, new entrants, substitutes, buyer power and supplier power."),
    Q("m", "A rating agency downgrades a company from AA to A. What usually happens to its new borrowing?", "It costs more (higher interest rate)",
      ["It costs less", "It is banned", "Nothing changes"], "Lower rating means higher perceived risk, so lenders ask for more."),
    Q("h", "Market cap ₹2,000 crore, net cash ₹200 crore and EBITDA ₹200 crore. What is EV/EBITDA?", "9x",
      ["10x", "11x", "1x"], "EV = 2,000 - 200 (net cash) = 1,800; 1,800 / 200 = 9.", "num(F(2000 - 200, 200)) + 'x'"),
])
QS["s8"] = ("comm", [
    Q("e", "A one-page memo to a busy manager should start with...", "The answer or recommendation",
      ["The history of the company", "A list of formulas used", "Your job title"], "Lead with the conclusion, then give the support."),
    Q("e", "What is the best chart for monthly revenue over 24 months?", "Line chart",
      ["Pie chart", "Radar chart", "3D donut chart"], "Line charts show a trend over time clearly."),
    Q("m", "Before sending a finance report, what should you always do?", "Tie totals to the source and check signs and units",
      ["Add more colours", "Delete the working sheets", "Send it to everyone in the company"], "One wrong total can cost the report its credibility."),
    Q("m", "Your forecast missed actuals by 15%. In the review you should...", "Explain which drivers moved, what you learnt and how the forecast will change",
      ["Say forecasts are always wrong", "Blame the sales team", "Quietly change last month's forecast so the variance disappears from the report"], "Owning the miss and fixing the method builds trust."),
    Q("e", "A waterfall chart is best for showing...", "How you get from budget profit to actual profit, item by item",
      ["Market share of five brands", "A list of employees", "Daily share price"], "Each bar adds or subtracts one cause."),
    Q("m", "In SQL, which clause totals revenue for each region?", "GROUP BY",
      ["ORDER BY", "WHERE", "LIMIT"], "GROUP BY with SUM gives one total per region."),
    Q("m", "A friend asks you for your listed employer's results before they are announced. What do you do?", "Refuse; it is unpublished price-sensitive information under SEBI rules",
      ["Share only the profit number", "Share it only if the friend promises in writing not to trade in the shares", "Post a hint on social media"], "Sharing UPSI is against SEBI rules and company policy."),
    Q("e", "In a finance deck, what should each slide title carry?", "The one key message of that slide",
      ["Only the date", "The file name", "The word 'Analysis'"], "Busy readers should get the point from titles alone."),
    Q("h", "₹3,75,00,000 is how much in crore and in million?", "3.75 crore and 37.5 million",
      ["37.5 crore and 3.75 million", "3.75 crore and 3.75 million", "375 crore and 37.5 million"], "1 crore = 10 million, so 3.75 crore = 37.5 million.",
      "num(F(37500000, 10**7)) + ' crore and ' + num(F(37500000, 10**6)) + ' million'"),
    Q("h", "Your dashboard shows revenue up 20%, but the CFO says revenue fell. You find one region's data loaded twice. What do you do?", "Fix the load, re-check totals with the source, tell users and add a duplicate check",
      ["Delete the region from the report", "Keep the number for now and fix the double load quietly next month without telling anyone", "Change the chart type"], "Correct, communicate and stop it happening again."),
])
QS["s9"] = ("fproj", [
    Q("e", "Which project description is strongest in an interview?", "Built a 5-year three-statement model for a listed FMCG company from its annual reports, with a debt schedule, balance check and sensitivity table",
      ["Did a finance project", "Know financial modelling", "Made an Excel sheet"], "Specific, checkable work beats general claims."),
    Q("m", "Where should data for a company valuation project come from?", "Public annual reports and exchange filings, with sources listed",
      ["Your employer's internal files", "Tips from social media", "Made-up numbers with no source"], "Public, cited data keeps the work honest and shareable."),
    Q("m", "The interviewer asks why you used a 12% WACC. What is a strong answer?", "Explain the risk-free rate, beta, premium, debt cost and weights, with sources",
      ["A senior told me", "It is the standard number most analysts use for Indian companies, so it needs no reasoning", "I don't remember"], "Every assumption should have a reason you can explain."),
    Q("e", "What should your model file include besides the outputs?", "An assumptions sheet, sources and check rows",
      ["Only the final value", "Your bank details", "Hidden sheets with no labels"], "Reviewers want to see how you got there."),
    Q("h", "Your DCF value is 3 times the market price. What do you say?", "Show the sensitivity and explain what must be true for your value to hold",
      ["The market is wrong, buy now", "Change the inputs until the DCF value matches the market price, then present it", "Hide the result"], "Testing your own assumptions shows judgement."),
])

TASKS = {
    "s1": ["Download the latest annual report of a listed Indian company and write down revenue, EBITDA, net profit, total debt, cash and operating cash flow for two years.",
           "Draw on paper how a ₹10 rise in depreciation changes the P&L, balance sheet and cash flow statement (tax 25%), then check it in a small Excel sheet."],
    "s2": ["Build a loan sheet with PMT, an amortisation table and a chart of interest vs principal for a ₹10 lakh loan over 5 years.",
           "Make a two-way data table of NPV for 5 discount rates and 5 growth rates for a simple 5-year cash flow."],
    "s3": ["Compute 15 ratios for 5 years of one listed company and its 3 peers in Excel, and write one line of reasoning for each big change.",
           "Find one company whose profit grew but operating cash flow fell, and explain why from its annual report."],
    "s4": ["Calculate the cost of equity and WACC for a listed company, listing the source for each input.",
           "Build a simple 5-year DCF with a terminal value and compare the value per share with the market price."],
    "s5": ["Build a three-statement model for a listed company with 3 years of history and 5 years of forecast, ending with a balance check of zero.",
           "Add a debt schedule with interest on average debt, a circularity switch and a base, bull and bear scenario switch."],
    "s6": ["Make a 12-month budget for a made-up cafe chain with 5 outlets, then enter 3 months of actuals and explain every variance above 5%.",
           "Build a 13-week cash flow forecast for a small trading firm and mark the weeks where cash goes below a safe level."],
    "s7": ["Read the latest RBI monetary policy statement and write 5 lines on how it may affect a bank, a car maker and a real estate company.",
           "Prepare a one-page industry note on one sector with five forces, 4 key KPIs and 5 listed peers compared."],
    "s8": ["Turn your ratio analysis into a 5-slide deck with one message per slide and a clear recommendation on slide 1.",
           "Write a 200-word memo explaining a budget vs actual result to a manager who has only 2 minutes."],
}


if __name__ == "__main__":
    write(ROLE, road, QS, TASKS)
