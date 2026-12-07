#!/usr/bin/env python3
"""GST & Tax Assistant: writes the roadmap and quiz JSON.

python3 scripts/paths/gst-tax-assistant.py            write both files
python3 scripts/paths/gst-tax-assistant.py --verify   also re-calculate every number question (exact fractions) and compare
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
ROLE = "gst-tax-assistant"

S = []
S.append(step(1, "Accounting and business basics for tax work", "2-3 weeks",
    [("Core", ["Accounting equation and journal entries", "Sales and purchase invoices", "Ledgers and trial balance", "Debit notes and credit notes",
               "Business types (proprietor, partnership, LLP, company)", "PAN, TAN, GSTIN and Aadhaar basics", "Financial year and the new tax year"]),
     ("Advanced", ["Cash vs accrual basis", "Bank reconciliation basics", "Documents a tax office collects", "Talking to clients clearly", "Keeping client data private"])],
    dict(pro=["Pass 20 journal entries for a small trader by hand before you touch software.", "Learn to read a GSTIN: state code, PAN and check digit."],
         avoid=["Starting with returns before you understand invoices and ledgers.", "Keeping client PAN and Aadhaar copies in open WhatsApp groups."],
         edge=["Spotting a missing purchase bill from the ledger alone", "Explaining a credit note to a shop owner in simple words"]),
    [ICAI_BOS, TALLY, Y_GURUKUL, Y_RACHANA, Y_EDU91],
    note="Most tax assistants start in a CA firm or a company's accounts team. Accounting basics come first."))
S.append(step(2, "GST fundamentals", "3 weeks",
    [("Core", ["What GST is and who must register", "CGST, SGST, UTGST and IGST", "Place of supply basics", "Time and value of supply",
               "GST rates, HSN and SAC codes", "Tax invoice rules", "Input tax credit (ITC) basics"]),
     ("Advanced", ["Blocked credits", "Reverse charge mechanism", "Composition scheme", "Exempt, nil-rated and zero-rated supplies", "Reading GST notifications and rate changes"])],
    dict(pro=["Check every rate on the official CBIC or GST Council site; rates were reworked in 2025 and can change again.", "Ask 'where is the supplier, where is the place of supply?' before choosing IGST or CGST plus SGST."],
         avoid=["Using rate charts from old blog posts or forwarded PDFs.", "Claiming ITC on items the law blocks, like food for staff parties."],
         edge=["Explaining bill-to ship-to cases correctly", "Finding the right HSN code for a tricky product"]),
    [CBIC, GST_COUNCIL, GST_TUT, Y_RACHANA, Y_GURUKUL, Y_ASSETYOGI]))
S.append(step(3, "GST returns and compliance", "3-4 weeks",
    [("Core", ["GST registration on the portal", "GSTR-1: outward supplies", "GSTR-3B: summary return and payment", "GSTR-2B and ITC matching",
               "Electronic cash, credit and liability ledgers", "Paying GST through a challan", "Due date calendar and QRMP"]),
     ("Advanced", ["Adding missed invoices in later returns", "Interest and late fees basics", "GSTR-9 annual return basics", "Invoice Management System (IMS)",
                   "Cancellation and revocation of registration"])],
    dict(pro=["Reconcile GSTR-2B with the purchase register every month before filing GSTR-3B.", "Keep a due date sheet for every client and check it each morning."],
         avoid=["Filing GSTR-3B from memory without matching it to GSTR-1.", "Waiting for the last day, when the portal is slow."],
         edge=["Using IGST credit in the right order across CGST and SGST", "Clearing a client's backlog of 6 months of returns"]),
    [GST, GST_TUT, Y_RACHANA, Y_ASSETYOGI, Y_EDU91],
    milestone="GST Assistant, Tax Assistant (trainee)"))
S.append(step(4, "E-invoicing, e-way bills and GST in Tally", "2-3 weeks",
    [("Core", ["E-invoicing and IRN", "E-way bill basics", "GST setup in TallyPrime", "Recording GST sales and purchases in Tally",
               "GST reports in Tally", "Exporting data for returns", "Excel reconciliation of books vs GSTR-2B"]),
     ("Advanced", ["Zoho Books or Busy basics", "E-way bill validity and extension", "Offline tools and bulk upload", "Credit notes in returns", "Fixing errors before filing"])],
    dict(pro=["Set up GST masters (ledgers, stock items, rates) carefully once; most errors start there.", "Reconcile Tally GST reports with the portal before you file."],
         avoid=["Editing filed-period vouchers in Tally without telling anyone.", "Moving goods without a valid e-way bill when one is needed."],
         edge=["A one-click export from Tally that matches GSTR-1 line by line", "Catching a wrong HSN in masters before it reaches 200 invoices"]),
    [TALLY, EINV, EWB, Y_TALLY, Y_GURUKUL],
    note="Practise on the free educational mode of TallyPrime with a made-up company."))
S.append(step(5, "Income tax basics", "3 weeks",
    [("Core", ["Heads of income", "Residential status basics", "Old vs new tax regime", "Common deductions in the old regime",
               "Income Tax e-filing portal", "AIS, TIS and Form 26AS", "Choosing the right ITR form"]),
     ("Advanced", ["Capital gains basics", "Advance tax basics", "Income-tax Act, 2025: what changed", "Refunds and rectification", "Presumptive taxation basics"])],
    dict(pro=["Compare every client's AIS with their documents before preparing the return.", "Check the current Finance Act for slabs and limits each year; they change in the Budget."],
         avoid=["Quoting old section numbers to clients without checking the new Act.", "Filing with income that does not match the AIS without a reason."],
         edge=["Showing a salaried client their tax under both regimes in one sheet", "Handling a refund that got stuck because of a bank account error"]),
    [ITD, ITD_TUT, ITD_INDIA, Y_LLA, Y_ASSETYOGI, Y_RACHANA],
    note="The Income-tax Act, 2025 applies from 1 April 2026 and uses the term 'tax year'. Always check which Act and year a question is about."))
S.append(step(6, "TDS and TCS", "2-3 weeks",
    [("Core", ["What TDS is and who deducts", "TAN and deductor registration", "Common TDS payments (salary, contractor, professional fees, rent, interest)",
               "Depositing TDS", "Quarterly TDS returns", "TDS certificates for employees and vendors", "TRACES portal"]),
     ("Advanced", ["TCS basics", "Lower deduction certificates", "Defaults, interest and correction statements", "TDS on purchase of goods", "PAN errors and higher-rate deduction"])],
    dict(pro=["Keep a TDS register: payee, PAN, nature of payment, rate, amount, challan and due date.", "Check the PAN before the first payment to any new vendor."],
         avoid=["Depositing TDS late; interest starts from the due date.", "Typing a wrong PAN or challan detail in the TDS return."],
         edge=["Clearing a TRACES default notice with a correction statement", "Explaining to a vendor why their TDS is missing from their AIS"]),
    [TRACES, ITD, ITD_INDIA, Y_LLA, Y_GURUKUL]))
S.append(step(7, "Excel and office skills for tax work", "2 weeks",
    [("Core", ["Lookups for reconciliations (XLOOKUP, VLOOKUP)", "Pivot tables for GST summaries", "Cleaning portal downloads", "Conditional formatting for mismatches",
               "Client document checklists", "File naming and folders", "Clear emails and messages to clients"]),
     ("Advanced", ["Power Query for monthly downloads", "Templates for return workings", "Due date tracker for many clients", "Protecting client files", "Accounting software exports"])],
    dict(pro=["Build one reconciliation template and reuse it for every client and month.", "Name files the same way every time: client, return, period, version."],
         avoid=["Typing totals by hand into a working that feeds a return.", "Emailing a client's file to the wrong address; check before you send."],
         edge=["A 2B vs books recon that runs in minutes with Power Query", "A due date tracker that turns red 3 days before a deadline"]),
    [XL, XL_FUNCS, web("Power Query documentation (Microsoft)", "https://learn.microsoft.com/en-us/power-query/"), Y_LEILA, Y_CHANDOO]))
S.append(step(8, "Notices, records and professional practice", "2 weeks",
    [("Core", ["Types of GST notices", "Replying to a notice with documents", "Income tax intimations and notices", "Record keeping rules",
               "Ethics and confidentiality", "Working in a CA firm", "Keeping up with law changes"]),
     ("Advanced", ["GST audits and assessments basics", "Appeals overview", "Tax audit basics", "Free tax courses (ICAI, NPTEL, SWAYAM)", "Handling many clients in peak season"])],
    dict(pro=["Note the reply due date of every notice the day it arrives.", "Answer notices with facts and documents, reviewed by your CA or senior."],
         avoid=["Ignoring a notice because it looks automated.", "Changing records after a notice to make them match."],
         edge=["Closing a mismatch notice with a clean reconciliation", "Spotting a fake supplier pattern before a client loses ITC"]),
    [GST_TUT, ITD, ICAI, SWAYAM, Y_RACHANA, Y_ASSETYOGI],
    milestone="GST and Tax Executive, Tax Associate"))

PROJECTS = [
    proj("GST return workings for a made-up trader",
         "One quarter of sales and purchase data for a made-up Hyderabad trader: GSTR-1 and GSTR-3B workings, a GSTR-2B reconciliation and a note on every difference."),
    proj("GST books in TallyPrime",
         "Set up a made-up company with GST in TallyPrime, record a month of sales, purchases, credit notes and expenses, and match the GST reports to your Excel working."),
    proj("Income tax computation for 3 taxpayers",
         "Compute tax for three made-up people (salaried, small business, retired with interest income) under both regimes, with a check against their AIS-style data."),
    proj("TDS register and quarterly working",
         "A TDS register for a made-up company with 30 payments, challan details, a quarterly return working and a list of vendors with PAN problems."),
]
S.append(projects_step("3-4 weeks", "GST Assistant (fresher), Tax Assistant (fresher)",
    "A project ticks only when you add its file link and a short video or screenshots link.", "File or video link", PROJECTS,
    dict(pro=["Use made-up names, GSTINs and PANs; never real client data.", "Show your workings and checks, not only final numbers."],
         avoid=["Screenshots of portal pages with real details.", "Numbers that don't tie between the working and the return."],
         edge=["A 2-minute screen recording of your recon finding a difference", "A one-page checklist you used before filing"]),
    [GST_TUT, TALLY, XL]))
S.append(interview_step("1-2 weeks", "Transaction -> Law -> Rate and place of supply -> Entry -> Return -> Reconcile",
    ["GST concepts round", "GST returns and portal practical", "Income tax and ITR basics", "TDS questions", "Excel or Tally test", "Explaining your own work"],
    dict(pro=["Practise explaining IGST vs CGST plus SGST with three quick examples.", "Say you would check the latest notification when unsure of a rate; that is the right habit."],
         avoid=["Guessing rates or due dates in an interview.", "Claiming you filed returns if you only watched someone do it."],
         edge=["Walking through a GSTR-2B reconciliation you did", "Doing a quick tax computation live in Excel"])))

road = {
    "id": ROLE, "title": "GST & Tax Assistant",
    "line": "File GST and income tax work right and on time: accounting basics, GST law and returns, e-invoices and e-way bills, Tally, income tax, TDS, Excel reconciliations and notices. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Right rate, right return, right on time.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Com, BBA or M.Com student or graduate, or CA/CMA student", "time": "4-5 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already does accounts or data entry", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already files GST returns for clients", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: small and mid-size CA firms hire GST and tax assistants all year, and more during return seasons. Also apply for Accounts Assistant, GST Executive and Tax Associate roles.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Apply GST rules on rates, place of supply and ITC", "Prepare and file GSTR-1 and GSTR-3B workings", "Reconcile books with GSTR-2B",
               "Record GST entries and reports in Tally", "Prepare income tax and TDS workings", "Reply to simple notices with documents"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
QS = {}
QS["s1"] = ("gbase", [
    Q("e", "A trader sells goods on credit to Ravi. Which journal entry is right?", "Ravi Dr, Sales Cr",
      ["Sales Dr, Ravi Cr", "Cash Dr, Sales Cr", "Purchases Dr, Ravi Cr"], "Ravi becomes a debtor (debit); sales income is credited."),
    Q("e", "A customer returns goods. Which document does the seller issue to reduce the earlier invoice?", "Credit note",
      ["Debit note", "Delivery challan", "Purchase order"], "A credit note reduces the amount the customer owes."),
    Q("e", "Who issues a PAN?", "The Income Tax Department",
      ["GSTN", "RBI", "The Ministry of Corporate Affairs"], "PAN is a 10-character ID from the Income Tax Department."),
    Q("e", "What do the first two digits of a GSTIN show?", "The state code",
      ["The year of registration", "The GST rate", "The number of branches"], "For example 36 is Telangana and 29 is Karnataka; the next 10 characters are the PAN."),
    Q("m", "A purchase invoice is ₹50,000 plus 18% GST, paid by bank. How much is paid?", "₹59,000",
      ["₹50,000", "₹68,000", "₹41,000"], "GST = 9,000, so the total is 59,000.", "inr(50000 + 50000 * 18 // 100)"),
    Q("m", "With which authority is an LLP registered?", "The Registrar of Companies (MCA)",
      ["The GST Council", "SEBI", "The local municipal office where it trades"], "LLPs are registered under the LLP Act, through the MCA."),
    Q("m", "The trial balance does not tally. What do you check first?", "One-sided postings, wrong amounts and totals",
      ["The GST rate chart", "The client's PAN", "Last year's income tax return and its computation sheet"], "A trial balance mismatch comes from posting or adding errors."),
    Q("m", "From 1 April 2026, which term does the Income-tax Act, 2025 use in place of 'previous year' and 'assessment year'?", "Tax year",
      ["Fiscal quarter", "Return year", "Calendar year"], "The new Act uses a single 'tax year' to make the timeline simpler."),
    Q("h", "Opening debtors ₹2,00,000, credit sales ₹5,00,000, cash received ₹4,20,000 and credit notes ₹30,000. What are closing debtors?", "₹2,50,000",
      ["₹3,10,000", "₹2,80,000", "₹1,90,000"], "2,00,000 + 5,00,000 - 4,20,000 - 30,000 = 2,50,000.", "inr(200000 + 500000 - 420000 - 30000)"),
    Q("h", "Books show a bank balance of ₹1,45,000 and the bank statement shows ₹1,60,000. A ₹20,000 cheque issued is not yet presented, and ₹5,000 bank charges are not booked. Does it reconcile?", "Yes: 1,45,000 - 5,000 + 20,000 = 1,60,000",
      ["No: there is a ₹15,000 gap left", "Yes: 1,45,000 + 5,000 + 20,000 = 1,60,000", "No: there is a ₹25,000 gap left"], "Book the charges first, then add back the cheque the bank has not paid yet.",
      "'Yes: 1,45,000 - 5,000 + 20,000 = ' + inr(145000 - 5000 + 20000)[1:] if 145000 - 5000 + 20000 == 160000 else 'no'"),
])
QS["s2"] = ("gstlaw", [
    Q("e", "A seller in Telangana sells goods to a registered buyer in Karnataka, delivered in Karnataka. Which tax applies?", "IGST",
      ["CGST and SGST", "Only CGST", "No GST"], "Inter-state supply attracts IGST."),
    Q("e", "SAC codes are used to classify...", "Services",
      ["Goods", "Bank accounts", "Employees"], "HSN codes classify goods; SAC codes classify services."),
    Q("m", "An intra-state sale of ₹1,00,000 at 18% GST. What are CGST and SGST?", "₹9,000 each",
      ["₹18,000 each", "₹4,500 each", "₹18,000 CGST only"], "18% is split equally: 9% CGST and 9% SGST.", "inr(100000 * 9 // 100) + ' each'"),
    Q("e", "GST paid on business purchases that can be set off against GST on sales is called...", "Input tax credit (ITC)",
      ["Output tax", "Reverse charge", "Late fee"], "ITC lowers the cash GST payable."),
    Q("m", "Output GST for the month is ₹72,000 and eligible ITC is ₹51,500. How much GST is payable in cash?", "₹20,500",
      ["₹1,23,500", "₹51,500", "₹72,000"], "72,000 - 51,500 = 20,500.", "inr(72000 - 51500)"),
    Q("m", "A company takes legal services from an individual advocate. Who usually pays the GST on this service?", "The company, under reverse charge",
      ["The advocate, under forward charge", "Nobody; legal services are outside GST", "The court"], "Legal services by an advocate to a business entity are notified under reverse charge."),
    Q("e", "Export of goods is treated under GST as a...", "Zero-rated supply",
      ["Blocked supply", "Composition supply", "Reverse charge supply"], "Exports are zero-rated, so the exporter can get ITC refunded or export under LUT."),
    Q("m", "Which of these is generally a blocked credit (ITC not allowed)?", "Food and drinks for an office party",
      ["Raw material used to make goods for sale", "Office rent with GST", "A computer bought for the business"], "Food and beverages are in the blocked list, except in a few cases set by law."),
    Q("h", "Which is true for a dealer under the composition scheme?", "They cannot charge GST on invoices or claim ITC",
      ["They pay no tax at all", "They can claim double ITC", "They must file GSTR-1 and GSTR-3B every single week"], "Composition dealers pay tax at a set rate on turnover from their own pocket and issue a bill of supply."),
    Q("h", "A Mumbai seller ships goods to a buyer's site in Pune, but the buyer (bill-to party) is registered in Gujarat. Which tax applies?", "IGST, as the place of supply is Gujarat",
      ["CGST and SGST of Maharashtra, as goods move within the state", "No GST", "CGST and SGST of Gujarat"], "In bill-to ship-to cases, the place of supply is the principal place of business of the buyer who directs the delivery."),
])
QS["s3"] = ("gstr", [
    Q("e", "Which GST return gives invoice-wise details of sales?", "GSTR-1",
      ["GSTR-3B", "GSTR-2B", "GSTR-9"], "GSTR-1 reports outward supplies."),
    Q("e", "GSTR-3B is...", "A summary return in which tax is paid",
      ["A list of purchase orders", "An income tax return", "A registration form"], "It summarises sales, ITC and the tax paid for the period."),
    Q("m", "For a monthly filer, GSTR-3B for a month is generally due by...", "The 20th of the next month",
      ["The 7th of the next month", "The last day of the same month", "The 31st of March"], "Monthly GSTR-3B is due on the 20th; quarterly filers have state-wise dates."),
    Q("m", "GSTR-2B is...", "A monthly ITC statement from suppliers' filings",
      ["Your own sales return, filed invoice by invoice each month", "A payment challan", "An annual return"], "It is a fixed statement each month that shows ITC you may claim."),
    Q("m", "The QRMP scheme lets eligible small taxpayers...", "File returns quarterly but pay tax monthly",
      ["Skip GST for a year", "Pay tax once a year", "Claim ITC without invoices"], "QRMP means quarterly returns with monthly payment."),
    Q("e", "A supplier's invoice is in your purchase register but not in GSTR-2B. What do you do?", "Ask the supplier to report it; claim ITC once it shows",
      ["Claim the ITC anyway", "Claim it now, since the invoice is in your purchase register", "Pay the supplier's GST yourself"], "ITC depends on the invoice appearing in your GSTR-2B."),
    Q("e", "Which ledger on the GST portal shows the ITC you have available?", "Electronic credit ledger",
      ["Electronic cash ledger", "Electronic liability register", "Bank pass book"], "The cash ledger holds deposits; the credit ledger holds ITC."),
    Q("h", "Output tax: IGST ₹10,000, CGST ₹5,000, SGST ₹5,000. ITC: IGST ₹12,000 only. How much cash must be paid in total?", "₹8,000",
      ["₹10,000", "₹2,000", "₹20,000"], "IGST credit is used first for IGST (10,000), then the extra 2,000 for CGST or SGST: 20,000 - 12,000 = 8,000.", "inr(10000 + 5000 + 5000 - 12000)"),
    Q("m", "The Invoice Management System (IMS) on the GST portal lets a buyer...", "Accept, reject or hold invoices suppliers upload",
      ["File income tax returns", "Change a supplier's GSTIN or address when it is wrong on an invoice", "Print e-way bills"], "Actions in IMS feed into the buyer's ITC statement."),
    Q("h", "You find a sales invoice missing from last month's GSTR-1, which is already filed. What do you do?", "Report it in this period's GSTR-1 and pay the tax, with interest",
      ["Revise last month's GSTR-1", "Ignore it; once a month's GSTR-1 is filed, that month is closed for good", "Cancel the invoice"], "GST returns can't be revised; missed items go into a later return."),
])
QS["s4"] = ("einv", [
    Q("e", "E-invoicing gives each registered invoice a unique number called...", "IRN (Invoice Reference Number)",
      ["ARN", "TAN", "UTR"], "The IRN and a signed QR code come back from the invoice registration portal."),
    Q("e", "Where is an e-invoice registered?", "On the Invoice Registration Portal (IRP)",
      ["On the Income Tax portal", "In the RBI system", "Only inside Tally"], "The IRP validates the invoice and returns the IRN."),
    Q("m", "Part B of an e-way bill holds...", "Transport details such as the vehicle number",
      ["The buyer's bank account details for payment", "The GST return number", "The HSN code list"], "Part A has invoice details; Part B has vehicle or transport details."),
    Q("m", "For normal cargo, how much validity does an e-way bill get?", "1 day for every 200 km or part of it",
      ["30 days fixed", "1 day for every 20 km, for every kind of cargo", "No limit"], "Over-dimensional cargo gets less distance per day."),
    Q("e", "In TallyPrime, where do you turn on GST for a company?", "Company features (F11)",
      ["Day Book", "Balance Sheet", "Stock Summary"], "F11 opens company features, where GST is enabled."),
    Q("e", "Which key opens a Purchase voucher in TallyPrime?", "F9",
      ["F8", "F5", "F4"], "F8 is Sales, F5 Payment, F4 Contra and F9 Purchase."),
    Q("m", "Books show ITC of ₹1,20,000 but GSTR-2B shows ₹1,05,000. What is the best next step?", "Reconcile invoice by invoice and follow up with suppliers",
      ["Claim ₹1,20,000", "Claim nothing this month", "Change the books to ₹1,05,000 without checking which bills differ"], "A line-by-line match shows which suppliers have not reported."),
    Q("m", "A credit note issued to a customer and reported in GSTR-1 does what to your GST?", "Reduces your output tax liability",
      ["Increases your output tax", "Increases your ITC", "Has no effect"], "It lowers the value of the original sale and the tax on it."),
    Q("h", "In an Excel match of books vs GSTR-2B on GSTIN and invoice number, many rows fail though they look the same. What is the likely cause?", "Invoice numbers typed differently (spaces, slashes, zeros)",
      ["The GST rate is wrong", "Excel cannot compare text columns, only numbers, in any lookup", "The file is too large"], "Clean both columns to one format before matching."),
    Q("h", "An inter-state sale of goods for ₹2,00,000 at 18%, with ₹10,000 freight charged on the same invoice. What are the taxable value and IGST?", "₹2,10,000 and ₹37,800",
      ["₹2,00,000 and ₹36,000", "₹2,10,000 and ₹36,000", "₹2,00,000 and ₹37,800"], "Freight charged by the supplier on the invoice is part of the value of supply.",
      "inr(210000) + ' and ' + inr(210000 * 18 // 100)"),
])
QS["s5"] = ("itax", [
    Q("e", "Interest from a savings bank account is taxed under which head?", "Income from other sources",
      ["Salaries", "Capital gains", "Income from house property"], "Bank interest falls under other sources."),
    Q("e", "If an individual does not choose a tax regime, which applies by default?", "The new tax regime",
      ["The old tax regime", "No tax applies", "The composition scheme"], "The new regime has been the default for individuals for some years now."),
    Q("e", "What does the Annual Information Statement (AIS) show?", "Reported data like TDS, interest, dividends and big transactions",
      ["Only the taxpayer's GST returns and e-way bills for the year", "The taxpayer's credit score", "The company's balance sheet"], "Compare it with the client's own records before filing."),
    Q("m", "An individual with only salary and interest income usually can choose between the old and new regime...", "Every year, when filing the return",
      ["Only once in their life", "Never", "Only with GST approval"], "People with business income have stricter rules on switching."),
    Q("m", "Rent received from letting out a flat is taxed under...", "Income from house property",
      ["Income from other sources", "Salaries", "Capital gains"], "Rent from buildings is house property income."),
    Q("m", "Selling listed equity shares held for more than 12 months gives...", "Long-term capital gain",
      ["Short-term capital gain", "Salary income", "Business income always"], "For listed equity, the long-term holding period is more than 12 months."),
    Q("m", "What is advance tax?", "Tax paid in instalments during the year",
      ["Tax an employer pays on top of a festival bonus", "A loan from the tax department", "GST paid before a sale"], "It is paid on set dates during the year if the tax due crosses the limit."),
    Q("e", "After uploading an ITR, what must the taxpayer still do?", "Verify it within the time limit, for example by Aadhaar OTP",
      ["Nothing more", "Send a signed printed copy to the RBI office in their state by post", "File GSTR-1"], "An unverified return is treated as not filed."),
    Q("h", "While preparing a return, you see FD interest of ₹40,000 in the client's AIS that the client forgot to mention. What do you do?", "Confirm with the client, then show it and claim its TDS",
      ["Leave it out since the client did not mention it in the documents", "Report it as salary", "Ask the bank to delete it"], "Leaving it out creates a mismatch and can bring a notice."),
    Q("h", "Tax on income is ₹52,000, plus 4% health and education cess. TDS already deducted is ₹60,000. What is the refund?", "₹5,920",
      ["₹8,000", "₹2,080", "₹10,080"], "52,000 x 1.04 = 54,080; 60,000 - 54,080 = 5,920.", "inr(60000 - 52000 * 104 // 100)"),
])
QS["s6"] = ("tds", [
    Q("e", "TDS means the payer...", "Cuts tax from the payment and deposits it with the government",
      ["Adds GST to the bill", "Pays the payee's full income tax for the year out of their own pocket", "Collects tax from the buyer at sale"], "The payee gets credit for the TDS against their PAN."),
    Q("e", "A CA firm client asks what the TRACES portal is for. What do you say?", "TDS certificates, defaults and corrections",
      ["Filing GST returns", "Opening a bank account", "Registering a company and getting its CIN"], "TRACES is the TDS reconciliation portal."),
    Q("m", "A payer deducts TDS on time but deposits it late. What follows?", "Interest for late payment, and possible penalties",
      ["Nothing, if deducted on time", "The payee pays the interest", "A GST late fee"], "Interest runs from the date of deduction to the date of deposit."),
    Q("m", "TDS deducted from an employee's salary shows in the employee's records when...", "The employer deposits it and files the TDS return",
      ["The employee files GSTR-1 and claims the TDS in it every month", "The bank approves it", "The employee asks the RBI"], "Credit flows to AIS and Form 26AS from the deductor's TDS return."),
    Q("m", "A vendor does not give a PAN. What generally happens to TDS?", "It is deducted at a higher rate",
      ["No TDS is deducted", "The vendor is paid in cash", "GST is doubled"], "The law sets a higher TDS rate when a valid PAN is not given."),
    Q("m", "What does a quarterly TDS return report?", "Payee-wise PAN, payment, TDS and challan details",
      ["Only the total salary bill and the head count of staff for the quarter", "Sales invoices for GST", "The company's profit"], "These details give each payee their TDS credit."),
    Q("e", "TCS is collected by...", "The seller, from the buyer, on certain sales",
      ["The buyer, from the seller", "The bank, from the RBI", "The employer, from the employee"], "Tax collected at source is the seller's duty on notified items."),
    Q("e", "Which number must every deductor quote on TDS challans and returns?", "TAN",
      ["GSTIN", "IFSC", "CIN"], "TAN is the Tax Deduction and Collection Account Number."),
    Q("h", "A contractor bills ₹1,00,000 plus 18% GST shown separately. TDS at 2% is deducted on the amount without GST. How much is paid to the contractor?", "₹1,16,000",
      ["₹1,18,000", "₹1,15,640", "₹98,000"], "TDS = 2% of 1,00,000 = 2,000; paid 1,18,000 - 2,000 = 1,16,000.", "inr(118000 - 100000 * 2 // 100)"),
    Q("h", "A vendor gives you a lower deduction certificate. What does it allow?", "TDS at the certificate's lower or nil rate, for that payee within its limits",
      ["Never deducting TDS from any vendor again, for every type of payment", "Deducting at a higher rate", "Skipping the TDS return"], "The certificate is payee-specific and has limits."),
])
QS["s7"] = ("taxxl", [
    Q("e", "Which Excel function helps find purchase invoices in your books that are missing from GSTR-2B?", "XLOOKUP (or VLOOKUP) with IFNA",
      ["SUM", "UPPER", "TODAY"], "Look up each invoice in the other list; #N/A means it is missing."),
    Q("e", "How do you make differences above ₹100 stand out in red automatically?", "Conditional formatting",
      ["Freeze panes", "Merge cells", "Spell check"], "A rule like 'greater than 100' colours the cell."),
    Q("e", "You need taxable value and tax totals for each GST rate from 800 invoice rows. What is the fastest way?", "A pivot table",
      ["Adding each row with a calculator", "Sorting and typing totals", "A chart only"], "Put the rate in rows and the amounts in values."),
    Q("m", "A downloaded GSTR-2B Excel file has amounts stored as text. How do you fix them?", "Convert them with VALUE or Text to Columns",
      ["Make the column bold", "Retype all of them by hand into a fresh column", "Delete the column"], "Text numbers will not add up until converted."),
    Q("m", "What is the best key for matching books with GSTR-2B line by line?", "Supplier GSTIN plus invoice number",
      ["Invoice amount only", "Supplier name only", "Invoice date only"], "Names and amounts repeat; GSTIN plus invoice number is close to unique."),
    Q("m", "A client sends invoice photos on WhatsApp every month. What is a better practice?", "A shared folder with fixed names and a checklist",
      ["Keep using random chats", "Ask for nothing and estimate purchases from last year's numbers", "Print every photo"], "A system means nothing gets lost at filing time."),
    Q("m", "What does =ROUND(1234.567,0) return?", "1235",
      ["1234", "1234.57", "1230"], "Rounding to 0 decimals gives the nearest whole number.", "str(round(1234.567))"),
    Q("h", "Books show tax of ₹18,000.00 on an invoice and GSTR-2B shows ₹17,999.99. Your recon flags hundreds of such rows. What is the right fix?", "Compare rounded values or allow a small tolerance like ₹1",
      ["Change the GST rate", "Delete these rows", "Claim no ITC on them"], "Tiny rounding gaps are not real mismatches."),
    Q("h", "You track returns for 40 clients. Which setup works best?", "One tracker sheet with due dates, status and ARN, overdue rows highlighted",
      ["Memory and sticky notes", "One email folder per client, and searching mails before each due date", "A new file every day"], "One tracker shows what is due and what is done at a glance."),
    Q("e", "Before emailing a client their GST working, what should you check?", "The recipient's address, and that it has only their data",
      ["The font size", "That the file is over 10 MB, so the client sees it is complete", "That it has no totals"], "Sending tax data to the wrong person is a serious privacy problem."),
])
QS["s8"] = ("notice", [
    Q("e", "A GST notice arrives. What is the first step?", "Read it and note the reason, period and reply date",
      ["Ignore it", "Pay whatever amount it shows at once, before reading the reasons", "Delete the client's records"], "The due date decides your plan."),
    Q("m", "Under GST law, books and records generally must be kept for...", "72 months from the due date of the annual return for that year",
      ["12 months", "Until the next return is filed", "Forever, with no rule"], "The law sets 72 months, longer if there are pending proceedings."),
    Q("e", "A client asks you to backdate an invoice so they can claim ITC in an earlier month. What do you do?", "Refuse and tell your CA or senior",
      ["Do it once", "Do it if the amount is small", "Ask the supplier to do it instead"], "Backdating invoices is false documentation."),
    Q("m", "A notice says tax paid in GSTR-3B is lower than the liability in GSTR-1. How do you reply?", "Reconcile both; explain genuine reasons or pay the gap with interest",
      ["Say the portal is wrong", "File a new registration", "Do nothing until a second notice comes, since the first one is often automatic"], "A clear reconciliation is the best reply."),
    Q("m", "An income tax intimation after the ITR is processed tells the taxpayer...", "Whether its computation matches, and any refund or demand",
      ["Their GST rate", "Their credit score and the loans they can get from banks", "Their bank balance"], "Check every difference it shows."),
    Q("e", "How should a client's GST portal password be handled?", "Kept confidential and shared only through a safe, agreed method",
      ["Posted in the office WhatsApp group", "Written on the client's file cover", "Emailed to all staff"], "Login details let anyone file returns in the client's name."),
    Q("m", "Where do you confirm whether a GST rate has changed?", "Official notifications on the CBIC or GST Council websites",
      ["A forwarded message", "A competitor's invoice", "An old textbook"], "Rates change by notification; check the source."),
    Q("h", "The portal shows a return as not filed and a notice follows, but you have its ARN and acknowledgement. What do you do?", "Reply in time with the ARN and acknowledgement, asking to drop it",
      ["File the return again", "Pay the late fee and penalty shown, to close it quickly without a reply", "Ignore it"], "Proof of filing settles it."),
    Q("h", "Two of your firm's clients share an address and phone, and one shows large sales to the other with big ITC claims. What do you do?", "Flag it to your CA or senior to check if the supplies are genuine",
      ["Nothing; it's not your business", "Help them claim more ITC", "Tell the clients you suspect them"], "Fake invoicing patterns put clients and the firm at risk."),
    Q("e", "Thirty client returns are due on the same date. What is the best plan?", "Collect data early, use a checklist and file as each client is ready",
      ["Start on the due date", "File all with estimated numbers", "Skip the smaller clients"], "Peak season needs early data and a steady pace."),
])
QS["s9"] = ("gproj", [
    Q("e", "Which GST project description stands out most to a CA firm?", "Prepared GSTR-1 and GSTR-3B workings for a made-up trader with 300 invoices, reconciled GSTR-2B and explained all 12 differences",
      ["Know GST", "Did a GST project", "Learnt Tally"], "Specific, measured and checkable."),
    Q("m", "What data should your project files use?", "Made-up names, GSTINs and PANs",
      ["A real client's data", "A friend's tax returns", "Screenshots of your employer's portal with names blurred"], "Never share real tax data."),
    Q("m", "The interviewer asks how you checked your GSTR-3B working. What is a strong answer?", "Tied sales to GSTR-1 and ITC to GSTR-2B, then matched the tax paid in the ledgers",
      ["I trusted the software", "I didn't need to check", "My friend checked it"], "Show the checks, not just the result."),
    Q("e", "What should a short video of your GST project show?", "The data, the working, one reconciliation and how you found a difference",
      ["Only the title slide", "Music with no explanation", "Your login screen"], "Two minutes of real work beats long slides."),
    Q("h", "During a demo, your Tally GST report does not match your Excel working. What do you say?", "Trace it (rates, missing vouchers, credit notes) and fix the cause",
      ["Say the software is wrong", "Change the Excel working to match the Tally report without checking why", "End the demo"], "Calm tracing is exactly the job."),
])

TASKS = {
    "s1": ["Pass 25 journal entries for a made-up kirana wholesaler for one month, including GST on sales and purchases, and prepare a trial balance.",
           "Write down 5 GSTINs from public invoices you have at home and decode the state code and PAN part of each."],
    "s2": ["Make a table of 15 example sales (intra-state, inter-state, export, bill-to ship-to, reverse charge) and write the tax type and reason for each.",
           "Find the official GST rate for 10 everyday products on the CBIC site and note the notification you used."],
    "s3": ["Prepare one month's GSTR-1 and GSTR-3B workings in Excel for a made-up trader with 50 sales and 30 purchase invoices.",
           "Build a due date calendar for the next 3 months for 5 made-up clients (some monthly, some QRMP)."],
    "s4": ["Create a company in TallyPrime (educational mode), enable GST, record 20 sales and 15 purchases and print the GSTR-1 report.",
           "Build an Excel reconciliation that matches 60 book invoices with a GSTR-2B-style list and shows matched, missing and amount differences."],
    "s5": ["Compute tax for a salaried person under both regimes in Excel and write which one is lower and why (use the current slabs from the official site).",
           "Download your own (or a family member's, with permission) AIS and list each type of information it shows."],
    "s6": ["Make a TDS register for 20 made-up payments (salary, rent, contractor, professional fees) with PAN, rate from the official site, TDS and due date.",
           "Write a short note on what goes wrong when a PAN is wrong in a TDS return and how a correction fixes it."],
    "s7": ["Use Power Query to combine 3 months of GSTR-2B-style files and refresh a summary pivot by supplier.",
           "Build a client due date tracker with conditional formatting for due in 3 days and overdue."],
    "s8": ["Draft a reply to a made-up GST mismatch notice, with a reconciliation table and a list of attached documents.",
           "Write a one-page checklist for filing a client's monthly GST return, from data collection to saving the acknowledgement."],
}


if __name__ == "__main__":
    write(ROLE, road, QS, TASKS)
