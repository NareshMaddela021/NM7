#!/usr/bin/env python3
"""Audit Associate (Articleship / Big 4): writes the roadmap and quiz JSON.

python3 scripts/paths/audit-associate.py            write both files
python3 scripts/paths/audit-associate.py --verify   also re-calculate every number question (exact fractions) and compare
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
ROLE = "audit-associate"

S = []
S.append(step(1, "Accounting and accounting standards", "3 weeks",
    [("Core", ["Accounting principles and concepts", "Journal, ledger and trial balance", "Company final accounts (Schedule III)", "Accounting Standards and Ind AS overview",
               "Revenue recognition (Ind AS 115 basics)", "Inventory valuation", "Property, plant and equipment and depreciation"]),
     ("Advanced", ["Provisions and contingent liabilities", "Leases basics", "Financial instruments basics", "Consolidation basics", "Related party disclosures"])],
    dict(pro=["Read one listed company's accounting policies note and match each policy to a standard.", "Prepare final accounts from a trial balance by hand at least twice."],
         avoid=["Learning standards as numbers only; know what problem each one solves.", "Mixing AS and Ind AS rules without checking which applies to the client."],
         edge=["Explaining revenue recognition for a contract with two promises", "Spotting a provision that should have been booked"]),
    [ICAI_AS, ICAI_BOS, MCA, Y_RACHANA, Y_GURUKUL, Y_EDU91],
    note="Audit is checking accounts, so accounting comes first. CA students can use their ICAI study material here."))
S.append(step(2, "Audit fundamentals and Standards on Auditing", "3 weeks",
    [("Core", ["What an audit is and why", "Types of audit (statutory, internal, tax, stock, concurrent)", "Standards on Auditing (SAs) overview",
               "Audit evidence (SA 500)", "Materiality (SA 320)", "Audit risk", "Audit documentation (SA 230)"]),
     ("Advanced", ["Professional scepticism", "Fraud and the auditor (SA 240)", "Going concern (SA 570)", "Written representations (SA 580)", "Using internal auditors' work (SA 610)"])],
    dict(pro=["For each SA you read, write one real situation where it would apply.", "Ask 'how do I know this is true?' for every number you check."],
         avoid=["Accepting management's word without evidence.", "Treating documentation as paperwork; if it isn't documented, it isn't done."],
         edge=["Explaining materiality to a client in plain words", "Spotting going concern signs early in an audit"]),
    [ICAI_BOS, ICAI, NFRA, Y_RACHANA, Y_EDU91],
    milestone="Audit Assistant, Article Assistant"))
S.append(step(3, "Audit planning and risk assessment", "2-3 weeks",
    [("Core", ["Engagement letter and acceptance", "Understanding the entity", "Risk of material misstatement (SA 315)", "Financial statement assertions",
               "Audit strategy and plan", "Analytical procedures (SA 520)", "Team briefings and timelines"]),
     ("Advanced", ["Significant risks", "Group audit basics", "IT environment and IT general controls", "Data analytics in planning", "Talking to management and the audit committee"])],
    dict(pro=["Link every planned procedure to a risk and an assertion.", "Run a quick ratio and trend check before fieldwork; it points you to risks."],
         avoid=["Copying last year's plan without asking what changed.", "Planning only easy tests and skipping the risky areas."],
         edge=["Finding the one area that could make the accounts wrong", "A planning memo a manager signs off without changes"]),
    [ICAI_BOS, COSO, Y_RACHANA, Y_EDU91]))
S.append(step(4, "Internal controls and testing", "3 weeks",
    [("Core", ["Internal control components (COSO)", "Walkthroughs", "Tests of controls", "Segregation of duties", "Control deficiencies",
               "Internal financial controls (IFC) reporting", "Process flowcharts"]),
     ("Advanced", ["IT general controls: access and change management", "SOX basics for MNC clients", "Sampling for controls", "Remediation follow-up", "Control self-assessment"])],
    dict(pro=["Draw each process (sales, purchases, payroll) as a flowchart and mark the controls.", "Test a control by seeing evidence it worked, not by asking if it exists."],
         avoid=["Calling a control effective after testing one example.", "Ignoring IT access rights; many frauds start there."],
         edge=["Finding a gap where one person can create and pay a vendor", "Writing a control deficiency that management agrees to fix"]),
    [COSO, IIA, ICAI_BOS, Y_EDU91, Y_RACHANA]))
S.append(step(5, "Substantive testing by area", "4 weeks",
    [("Core", ["Vouching and verification", "Revenue and receivables", "Purchases and payables", "Inventory and stock counts", "Fixed assets",
               "Cash and bank with confirmations", "Payroll and expenses"]),
     ("Advanced", ["Audit sampling (SA 530)", "External confirmations (SA 505)", "Cut-off testing", "Journal entry testing", "Testing estimates and provisions"])],
    dict(pro=["Know the direction of testing: books to documents for existence, documents to books for completeness.", "Send and receive confirmations yourself; never through the client."],
         avoid=["Picking only the samples that are easy to find.", "Ticking vouchers without checking dates, approvals and amounts."],
         edge=["Catching a cut-off error worth crores at year end", "Finding unrecorded liabilities from payments made after year end"]),
    [ICAI_BOS, XL, Y_RACHANA, Y_EDU91, Y_GURUKUL],
    milestone="Audit Associate, Audit Senior (with experience)"))
S.append(step(6, "Audit reports and company law", "2-3 weeks",
    [("Core", ["Auditor's report (SA 700)", "Modified opinions (SA 705)", "Emphasis of matter and other matter (SA 706)", "Key audit matters (SA 701)",
               "Companies Act, 2013: audit sections", "CARO 2020", "Auditor appointment and rotation"]),
     ("Advanced", ["NFRA and audit quality reviews", "Reporting on internal financial controls", "Management letters", "Audit committee communication",
                   "Ethics and independence (ICAI Code of Ethics)"])],
    dict(pro=["Read 5 real auditor's reports of listed companies and note each KAM and modification.", "Keep a CARO checklist and fill it with evidence references."],
         avoid=["Mixing up qualified, adverse and disclaimer opinions.", "Accepting gifts or favours from audit clients."],
         edge=["Drafting a KAM paragraph a partner keeps as it is", "Explaining why a matter is an emphasis of matter, not a qualification"]),
    [MCA, NFRA, ICAI, BSE, Y_RACHANA, Y_EDU91]))
S.append(step(7, "Tax and other audits", "2 weeks",
    [("Core", ["GST checks for auditors", "TDS compliance checks", "Tax audit basics", "Internal audit", "Bank and concurrent audits", "Stock audits", "Forensic audit basics"]),
     ("Advanced", ["Books vs GST returns reconciliation", "Deferred tax checks", "Revenue leakage reviews", "Stock audit reports for banks", "Audits of trusts and NGOs basics"])],
    dict(pro=["Reconcile turnover in books with GST returns in every audit.", "Learn drawing power calculations; bank stock audits ask for them all the time."],
         avoid=["Assuming the client's tax filings match the books.", "Signing off stock statements without a physical check."],
         edge=["Finding a GST difference before the department does", "Writing a stock audit report a bank manager can act on"]),
    [GST_TUT, ITD, RBI, ICAI_BOS, Y_RACHANA, Y_ASSETYOGI]))
S.append(step(8, "Tools, working papers and articleship skills", "2 weeks",
    [("Core", ["Excel for auditors", "Working papers and referencing", "Tally and ERP navigation (SAP basics)", "Audit software and data analytics",
               "Client requests and PBC lists", "Time management in busy season", "Professional behaviour at client sites"]),
     ("Advanced", ["Data analytics tools for audits", "Pivot-based journal analysis", "Protecting client data", "Writing clear audit observations", "Balancing articleship with CA exams"])],
    dict(pro=["Reference every number in your working paper to its source.", "Send PBC lists early and follow up politely every two days."],
         avoid=["Copying client data to personal drives or phones.", "Leaving review notes open at the end of an engagement."],
         edge=["A pivot that finds weekend journal entries by senior users", "Working papers a reviewer can follow without asking you"]),
    [XL, TALLY, ICAI, Y_LEILA, Y_TALLY, Y_CHANDOO],
    milestone="Audit Associate (Big 4 or mid-size firm)"))

PROJECTS = [
    proj("Audit planning file for a made-up company",
         "A planning memo for a made-up Pune manufacturing company: understanding the business, materiality, risk assessment by assertion and an audit plan."),
    proj("Revenue and receivables testing",
         "Select a sample from a made-up sales register, vouch it, test cut-off, track confirmations and write up exceptions with conclusions."),
    proj("Purchase-to-pay control testing",
         "A process flowchart, a risk and control matrix, a test of 3 key controls with samples and a list of deficiencies with recommendations."),
    proj("Draft auditor's report and CARO checklist",
         "For a made-up company with one material issue, draft the auditor's report with the right opinion, an emphasis of matter (if needed) and a filled CARO 2020 checklist."),
]
S.append(projects_step("3-4 weeks", "Audit Associate (fresher), Article Assistant",
    "A project ticks only when you add its file link and a short video or screenshots link.", "Working paper or video link", PROJECTS,
    dict(pro=["Use made-up companies and numbers; never client data from articleship.", "Reference every conclusion to the evidence in your file."],
         avoid=["Files with only ticks and no conclusions.", "Copying ICAI case studies word for word."],
         edge=["A 2-minute video walking through one exception you found", "A risk matrix that links every risk to a test"]),
    [ICAI_BOS, XL]))
S.append(interview_step("1-2 weeks", "Risk -> Assertion -> Procedure -> Evidence -> Conclusion -> Report",
    ["Accounting and Ind AS basics", "Standards on Auditing", "Audit procedures by area", "Internal controls scenarios", "Excel or data test", "Explaining your own work"],
    dict(pro=["For each audit area, prepare the risks, assertions and 3 procedures you would run.", "Practise explaining one exception you found in articleship without naming the client."],
         avoid=["Naming clients or sharing their details in interviews.", "Reciting SA numbers without knowing how they apply."],
         edge=["Walking through a stock count you attended", "Explaining how data analytics found something manual testing missed"])))

road = {
    "id": ROLE, "title": "Audit Associate (Articleship / Big 4)",
    "line": "Check company accounts and controls with an audit team: accounting standards, Standards on Auditing, planning and risk, internal controls, substantive testing, audit reports, tax and other audits, and audit tools. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Ask how you know. Find the evidence. Write it down.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Com or M.Com graduate, or CA student starting articleship", "time": "4-5 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Article assistant or accounts executive", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already does statutory or internal audits", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: Big 4 and mid-size firms hire B.Com graduates and CA students as audit associates and article assistants in cities like Mumbai, Bengaluru, Hyderabad, Chennai, Pune and Gurugram. Also apply for internal audit, risk advisory and assurance analyst roles.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Apply accounting standards to real transactions", "Plan audits using risk, materiality and assertions", "Test internal controls and report deficiencies",
               "Run substantive tests on key audit areas", "Understand audit reports, CARO and company law basics", "Keep clean, referenced working papers"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
QS = {}
QS["s1"] = ("aacct", [
    Q("e", "The going concern assumption means...", "The entity will keep operating in the near future",
      ["The entity will close next month", "Assets are shown at the value they would fetch in a quick sale", "Profits are guaranteed"], "Accounts are prepared on this basis unless there is evidence otherwise."),
    Q("e", "Inventory is usually valued at...", "The lower of cost and net realisable value",
      ["Selling price", "The higher of cost and current market value on the balance sheet date", "Replacement cost always"], "This avoids showing stock above what it can bring in."),
    Q("e", "A prepaid expense is shown as...", "An asset",
      ["A liability", "Income", "Share capital"], "The benefit is still to come."),
    Q("m", "A machine costs ₹10,00,000, with a residual value of ₹1,00,000 and a 9-year life. What is yearly straight-line depreciation?", "₹1,00,000",
      ["₹1,11,111", "₹90,000", "₹1,10,000"], "(10,00,000 - 1,00,000) / 9 = 1,00,000.", "inr(F(1000000 - 100000, 9))"),
    Q("m", "Under Ind AS 115, revenue is recognised when...", "Control passes to the customer",
      ["Cash is received", "The order is placed", "The invoice is printed and sent"], "Transfer of control is the key test."),
    Q("m", "A provision is recognised when...", "A past event creates an obligation, payment is probable and can be estimated",
      ["Management wants to set aside profit in a good year for the bad years ahead", "A future loss is possible", "Cash is set aside in a bank"], "Possible but not probable obligations are contingent liabilities instead."),
    Q("e", "Which of these is capital expenditure?", "Buying a delivery truck",
      ["Paying monthly rent", "Paying electricity bills", "Paying staff salaries"], "It gives benefit over many years."),
    Q("m", "Accrued expenses at year end are...", "Costs incurred but unpaid, shown as a liability",
      ["Expenses paid in advance for next year, shown as an asset", "Income received early", "Fixed assets"], "They make sure the year bears its own costs."),
    Q("h", "Inventory cost ₹5,00,000; expected selling price ₹4,80,000; costs to sell ₹30,000. At what value is it carried?", "₹4,50,000",
      ["₹5,00,000", "₹4,80,000", "₹5,30,000"], "NRV = 4,80,000 - 30,000 = 4,50,000, which is below cost.", "inr(min(500000, 480000 - 30000))"),
    Q("h", "An asset costing ₹5,00,000 is depreciated at 20% a year on written-down value. What is its book value after 2 years?", "₹3,20,000",
      ["₹3,00,000", "₹4,00,000", "₹2,00,000"], "5,00,000 x 0.8 x 0.8 = 3,20,000.", "inr(500000 * F(4, 5) ** 2)"),
])
QS["s2"] = ("afund", [
    Q("e", "The main objective of a statutory audit is to...", "Give an opinion on whether the accounts are true and fair",
      ["Find every fraud", "Prepare the accounts", "Calculate the company's tax and make sure every fraud is found"], "The opinion gives reasonable, not absolute, assurance."),
    Q("e", "Standards on Auditing in India are issued by...", "ICAI, through its Auditing and Assurance Standards Board",
      ["RBI", "SEBI", "The GST Council"], "SAs set out how auditors plan, gather evidence and report."),
    Q("e", "SA 230 deals with...", "Audit documentation",
      ["Going concern", "Materiality", "Audit sampling"], "Working papers must show what was done, found and concluded."),
    Q("m", "Materiality in an audit means...", "Errors big enough to change users' decisions",
      ["Any error, however small", "Only errors above ₹1 crore, a limit fixed by law for all companies", "Only frauds"], "It guides how much testing is needed and what matters."),
    Q("m", "Audit risk is made up of...", "Inherent risk, control risk and detection risk",
      ["Only the auditor's fees", "Market risk, credit risk and the interest rate risk of the client", "Tax risk only"], "The auditor controls detection risk through the procedures chosen."),
    Q("m", "Which audit evidence is generally the most reliable?", "A confirmation sent directly to the auditor by the bank",
      ["A photocopy given by the client", "A verbal statement from the client's chief accountant, given in a meeting", "An unsigned spreadsheet"], "External, direct and written evidence is stronger."),
    Q("m", "Professional scepticism means...", "A questioning mind, alert to signs of misstatement",
      ["Assuming the client is dishonest and testing every single entry", "Trusting management fully", "Doing extra work for fun"], "Neither assume dishonesty nor unquestioned honesty."),
    Q("e", "SA 240 covers the auditor's responsibilities relating to...", "Fraud",
      ["Payroll taxes", "IT hardware", "Office rent"], "It covers fraud risk assessment and response."),
    Q("h", "Profit before tax is ₹4 crore and the team sets overall materiality at 5% of it. What is materiality?", "₹20 lakh",
      ["₹2 lakh", "₹40 lakh", "₹5 lakh"], "5% of 4 crore = 0.2 crore = 20 lakh.", "'₹' + num(F(400, 1) * F(5, 100)) + ' lakh'"),
    Q("h", "A client has losses for 3 years, has defaulted on a loan and has lost its key customer. Which SA mainly guides your work?", "SA 570 on going concern",
      ["SA 530 on sampling", "SA 230 on documentation", "SA 505 on confirmations"], "These are classic going concern warning signs."),
])
QS["s3"] = ("aplan", [
    Q("e", "Before an audit begins, the terms are agreed in...", "An engagement letter",
      ["A GST return", "A board resolution of the auditor's firm", "A bank statement"], "SA 210 covers agreeing the terms of engagement."),
    Q("e", "Analytical procedures compare...", "Figures with expectations and trends to spot unusual items",
      ["Two auditors' handwriting", "Only cash balances", "The client's website and brochures with those of its competitors"], "They are used in planning, testing and final review."),
    Q("e", "The 'existence' assertion means...", "Assets and liabilities in the books really exist on the reporting date",
      ["All transactions are recorded", "Amounts are rounded", "Disclosures are short"], "Testing goes from the books to the evidence."),
    Q("m", "How is completeness of trade payables best tested?", "Search for unrecorded liabilities after year end",
      ["Vouch only the large balances already recorded in the payables ledger", "Count the cash", "Check fixed asset invoices"], "Completeness tests look for what is missing from the books."),
    Q("m", "Revenue rose 40% but receivables rose 120%. What does this suggest?", "A revenue or collection risk to test further",
      ["Everything is normal", "The company is collecting cash faster than ever from its customers", "Tax is overpaid"], "Receivables growing much faster than sales is a red flag."),
    Q("m", "SA 315 is about...", "Assessing risks of material misstatement",
      ["Auditor's fees", "Audit report format", "Sending and receiving external confirmations from banks and customers"], "Understanding the business drives the plan."),
    Q("m", "IT general controls cover...", "Access to systems, program changes and IT operations",
      ["Office furniture", "Employee birthdays", "Product pricing"], "Weak ITGCs can make automated controls unreliable."),
    Q("e", "In a company, 'those charged with governance' are usually...", "The board of directors and its audit committee",
      ["The junior accountants", "The customers", "The auditors"], "Auditors communicate key matters to them."),
    Q("h", "Gross margin has been about 25% for years; this year it is 38% with no price change. What do you plan?", "Treat it as a risk: test inventory, cut-off and costs",
      ["Congratulate management and move on", "Reduce testing, since higher profit shows controls have clearly improved", "Test only cash"], "Unexplained jumps often hide errors in stock or cut-off."),
    Q("h", "You expect sales from 9.5 lakh units at an average ₹1,050 each. The books show ₹118 crore. By about how much do the books exceed your expectation?", "About 18.3%",
      ["About 12.0%", "About 24.2%", "About 5.6%"], "Expectation = 99.75 crore; (118 - 99.75) / 99.75 = 18.3%.", "f'About {float((F(118) - F(95, 10) * F(1050, 100)) / (F(95, 10) * F(1050, 100)) * 100):.1f}%'"),
])
QS["s4"] = ("actrl", [
    Q("e", "Segregation of duties means...", "Different people authorise, record and hold assets",
      ["One trusted person handles every step so nothing is missed", "Duties change every day", "Only the auditor records entries"], "It makes errors and fraud harder."),
    Q("e", "A walkthrough means...", "Following one transaction from start to end",
      ["Walking around the client's office and warehouse to meet the staff", "Counting cash only", "Reading the annual report"], "It confirms your understanding of the process and controls."),
    Q("e", "How many components of internal control does the COSO framework have?", "Five",
      ["Three", "Seven", "Ten"], "Control environment, risk assessment, control activities, information and communication, and monitoring."),
    Q("m", "A test of controls checks...", "Whether a control worked through the period",
      ["Whether the year-end balance is correct and fully supported", "The client's share price", "The tax rate"], "Substantive tests check the numbers; tests of controls check the process."),
    Q("m", "Under the Companies Act, 2013, auditors of many companies also report on...", "Internal financial controls over financial reporting",
      ["The company's marketing plan", "Employees' personal tax", "The share price target"], "This covers both design and operating effectiveness."),
    Q("m", "The same employee can create vendors and approve payments to them. What is this?", "A segregation of duties gap with a fraud risk",
      ["A strong control", "A normal practice", "A tax benefit"], "One person could create and pay a fake vendor."),
    Q("m", "A user access review checks that...", "Only authorised people have access, and leavers are removed",
      ["Users like the software", "Passwords are written down", "All staff have admin rights so that work never stops when someone is away"], "It is a key IT general control."),
    Q("e", "In a purchase-to-pay process, a three-way match compares...", "Purchase order, goods receipt and invoice",
      ["Bank statement, cash book and petty cash book", "Sales order, delivery note and receipt", "Budget, forecast and actual"], "Payment is made only when all three agree."),
    Q("h", "The control says a manager approves POs above ₹1 lakh. In a sample of 25, 3 had no approval. What do you conclude?", "The control failed; record a deficiency and do more substantive testing",
      ["The control is effective, because 22 of the 25 POs were properly approved", "Ignore the 3", "Ask the manager to sign them now"], "Exceptions mean the control can't be relied on as planned."),
    Q("h", "Which data test best helps find fake vendors?", "Matching vendor bank details with employee records",
      ["Sorting vendors by name", "Counting vendors per city and comparing with last year's count", "Checking vendor logos"], "Shared details between vendors and staff are a strong red flag."),
])
QS["s5"] = ("asub", [
    Q("e", "Vouching means...", "Checking book entries against their documents",
      ["Writing new entries in the books for items the client missed", "Counting staff", "Filing tax returns"], "It tests that recorded entries are real and correct."),
    Q("e", "A bank balance confirmation should be...", "Sent by the auditor and returned directly to the auditor",
      ["Collected by the client and handed over", "Skipped if the bank statement is available", "Sent on WhatsApp by the accountant"], "Direct confirmation avoids tampering."),
    Q("e", "Attending a physical stock count is mainly evidence for...", "Existence of inventory",
      ["Revenue", "Share capital", "Tax payable"], "Seeing the stock confirms it is there."),
    Q("m", "Cut-off testing checks...", "That entries fall in the right period",
      ["That the cash counter is closed on time", "That staff leave on time", "That invoices are printed in colour"], "Errors around year end move profit between years."),
    Q("m", "To test completeness of sales, you trace from...", "Dispatch notes to invoices and the ledger",
      ["The ledger to dispatch documents", "The bank statement to purchase orders and goods receipt notes", "The payroll to sales invoices"], "For completeness, start from source documents and look for them in the books."),
    Q("m", "Which is the best evidence for the existence of trade receivables?", "External confirmations from customers",
      ["The client's ageing report only", "A verbal promise from sales staff", "Last year's audit file"], "SA 505 covers external confirmations."),
    Q("m", "Journal entry testing focuses on...", "Unusual entries, like weekend or round-sum manual ones",
      ["Only entries below ₹100", "Entries made by auditors", "Entries approved by customers and suppliers through their own portals"], "Management override often shows up in such entries."),
    Q("e", "Physical verification of fixed assets checks...", "That the assets exist and their condition",
      ["The assets' market share", "The supplier's GST", "The company's brand value"], "Damaged or missing assets may need write-offs."),
    Q("h", "Using monetary unit sampling, a population of ₹5 crore and a sample size of 50 gives what sampling interval?", "₹10 lakh",
      ["₹1 lakh", "₹25 lakh", "₹50 lakh"], "5 crore / 50 = 0.1 crore = 10 lakh.", "'₹' + num(F(500, 50)) + ' lakh'"),
    Q("h", "Year end is 31 March. Goods were dispatched on 2 April but the invoice is dated 30 March and booked as a March sale. What is it?", "A cut-off error that overstates this year's revenue",
      ["Correct, because the invoice date always decides the period of a sale", "A purchase error", "A fixed asset error"], "Control passed after year end, so revenue belongs to the next year."),
])
QS["s6"] = ("areport", [
    Q("e", "SA 700 deals with...", "Forming an opinion and reporting on financial statements",
      ["Stock counts", "Fraud risk", "Auditor's fees"], "It sets the format and content of the auditor's report."),
    Q("e", "An unmodified (clean) opinion means...", "The accounts are true and fair in all material respects",
      ["The auditor found no errors at all, however small, in the accounts", "The company made a profit", "The company paid all taxes"], "Small, immaterial errors may still exist."),
    Q("e", "Under CARO 2020, the auditor...", "Reports on extra specified matters",
      ["Prepares the company's tax return and signs it", "Sets the share price", "Approves loans"], "Matters include fixed assets, inventory, loans and statutory dues."),
    Q("e", "Who normally appoints a company's statutory auditor, after the first auditor?", "Shareholders at the annual general meeting",
      ["The company's accountant", "The tax department", "The bank"], "Shareholders appoint; the board appoints the first auditor."),
    Q("m", "A material misstatement that is not pervasive leads to...", "A qualified opinion",
      ["An adverse opinion", "A clean opinion", "No report"], "The rest of the statements are fine except for that matter."),
    Q("m", "A misstatement that is both material and pervasive leads to...", "An adverse opinion",
      ["A qualified opinion", "An emphasis of matter only", "A clean opinion"], "The statements as a whole do not show a true and fair view."),
    Q("m", "The auditor cannot get enough evidence, and the possible effects are material and pervasive. What follows?", "A disclaimer of opinion",
      ["A clean opinion", "An adverse opinion", "A qualified opinion always"], "The auditor cannot form an opinion."),
    Q("m", "Key audit matters (SA 701) must be reported in audits of...", "Listed entities, and others when required",
      ["Only sole proprietors", "Only charitable trusts", "No entity"], "KAMs are the matters of most significance in the audit."),
    Q("h", "An emphasis of matter paragraph...", "Highlights a disclosed matter without changing the opinion",
      ["Qualifies the opinion", "Reports a fraud to the police and the audit committee", "Replaces the opinion"], "It highlights; it does not modify."),
    Q("h", "Under auditor rotation rules in the Companies Act, 2013, an audit firm can be appointed for a listed company for at most...", "Two terms of five consecutive years",
      ["One term of three years", "Ten terms of one year each without a break", "There is no limit"], "An individual auditor can serve one term of five years; then a cooling-off period applies."),
])
QS["s7"] = ("atax", [
    Q("e", "Internal audit is mainly done to...", "Review risks, controls and processes for management",
      ["Give the statutory audit opinion", "File GST returns", "Approve bank loans"], "It may be done by staff or an outside firm."),
    Q("e", "A stock audit for a bank checks...", "A borrower's stock and debtors against its bank statements",
      ["The bank's own cash", "The borrower's personal tax returns and investments for the last three years", "The bank's share price"], "It supports the drawing power for working capital loans."),
    Q("e", "Concurrent audit in banks means...", "Auditing transactions close to when they happen",
      ["Auditing once every 5 years", "Auditing only at year end", "Auditing the RBI"], "It catches problems quickly."),
    Q("e", "When checking ITC claimed, auditors compare it with...", "GSTR-2B and purchase records",
      ["The sales register only", "The salary sheet", "The fixed asset register only"], "ITC should be backed by invoices that show in GSTR-2B."),
    Q("m", "Sales in books are ₹12 crore but GSTR-1 shows ₹11.4 crore. What do you do?", "Reconcile the gap and find the reason for each part",
      ["Ignore it", "Change the books to match", "Assume the GST return is right, since it was filed on the government portal"], "Every difference needs a reason or an adjustment."),
    Q("m", "TDS was not deducted on a contractor payment. What can the impact be?", "Interest, penalties and a possible disallowance of expense",
      ["No impact at all", "A GST refund", "Higher depreciation on the contractor's machines in the next year"], "TDS defaults have tax costs; flag them in the audit."),
    Q("m", "How is a forensic audit different from a statutory audit?", "It digs into suspected fraud for evidence usable in court",
      ["It is shorter and simpler", "It only checks GST", "It gives a true and fair opinion on the accounts, like every other audit"], "It has a specific question to answer."),
    Q("m", "A tax audit report under income tax law is signed by...", "A chartered accountant in practice",
      ["The company's accountant", "Any graduate", "The bank manager"], "It is needed for businesses above set limits."),
    Q("h", "Stock ₹80 lakh, eligible debtors ₹40 lakh, creditors ₹20 lakh and a margin of 25%. What is the drawing power?", "₹75 lakh",
      ["₹100 lakh", "₹90 lakh", "₹60 lakh"], "(80 + 40 - 20) x 75% = 75 lakh.", "'₹' + num((80 + 40 - 20) * F(3, 4)) + ' lakh'"),
    Q("h", "Book depreciation is ₹10 lakh and tax depreciation is ₹16 lakh for the year; tax rate 25%. What does this create?", "A deferred tax liability of ₹1.5 lakh",
      ["A deferred tax asset of ₹1.5 lakh", "A deferred tax liability of ₹6 lakh", "Nothing"], "Tax paid now is lower than book tax; (16 - 10) x 25% = 1.5 lakh to be paid later.",
      "'A deferred tax liability of ₹' + num((16 - 10) * F(1, 4)) + ' lakh'"),
])
QS["s8"] = ("atools", [
    Q("e", "A PBC list is...", "A list of documents the client prepares for the audit",
      ["A list of the audit firm's bills that the client must pay before fieldwork", "A tax form", "A bank statement"], "PBC means prepared by client."),
    Q("e", "Why do auditors reference working papers?", "So a reviewer can trace each number to its evidence",
      ["To make files longer", "Because clients ask for it", "To save paper"], "Referencing makes review fast and reliable."),
    Q("e", "The client's accountant asks you to skip a test so the audit can finish early. What do you do?", "Follow the audit plan and discuss it with your senior",
      ["Skip it quietly", "Ask for a gift in return", "Mark it done without doing it"], "Only the engagement team can change the plan, with reasons."),
    Q("m", "How do you find duplicate invoice numbers in 10,000 rows in Excel?", "COUNTIF above 1, or duplicate highlighting",
      ["Read every row", "Use SUM", "Sort by amount only and look for rows with the same total"], "Duplicates may mean double payments."),
    Q("m", "A pivot of journal entries by user and day helps find...", "Unusual patterns, like weekend postings by senior staff",
      ["The client's GST rate", "Employee birthdays", "Office rent"], "Patterns point to entries worth testing."),
    Q("m", "What is a good structure for an audit observation?", "Condition, criteria, cause, effect and recommendation",
      ["Only the auditor's opinion of staff", "A list of numbers with no text", "A joke to keep it light"], "It tells management what is wrong, why it matters and what to do."),
    Q("m", "You copied a client's ledger to your personal pen drive to work at home. What is the problem?", "It breaks confidentiality; use only firm systems",
      ["No problem, as long as you delete it once the audit is signed off", "Only a problem if you lose it", "It saves time, so it's fine"], "Client data must stay in approved systems."),
    Q("e", "Three clients' deadlines collide in busy season. What do you do?", "Tell your senior early and agree on a plan",
      ["Work on the one you like", "Miss one quietly", "Ask the client to do your work"], "Early warning helps the team plan."),
    Q("h", "In journal entry testing, Benford's law looks at...", "How often each first digit appears",
      ["The number of employees", "Interest rates", "The order and time of entries in the ledger"], "Made-up numbers often break the expected first-digit pattern."),
    Q("h", "From 4,000 invoices you pick 40 that are easy to find in one file. What is wrong?", "Selection bias; use random or systematic selection",
      ["Nothing; 40 is enough", "The sample is too large and should be cut to 10 to save time", "Only the file colour matters"], "Every item should have a chance to be selected."),
])
QS["s9"] = ("aproj", [
    Q("e", "Which audit project description is strongest?", "Planned the audit of a made-up manufacturer: set materiality, mapped 12 risks to assertions and designed 20 procedures",
      ["Did audit work", "Know auditing", "Ticked vouchers"], "Specific and shows judgement."),
    Q("m", "Can you use real client files from articleship in your project?", "No; use made-up companies and numbers",
      ["Yes, if you remove the logo", "Yes, if the client is small", "Yes, if your friend approves"], "Client confidentiality applies even after you leave."),
    Q("m", "The interviewer asks why you chose 5% of profit before tax as materiality. What is a strong answer?", "Explain why the benchmark suits the company and its risks",
      ["Everyone uses it, so it needs no explanation in the file or the interview", "My senior said so", "I picked it at random"], "Show reasoning, not habit."),
    Q("e", "What should your control testing file show?", "Controls, samples, exceptions and conclusions",
      ["Only the client's logo", "Only a detailed flowchart of the process, with no tests or samples", "Your attendance"], "Reviewers want evidence and conclusions."),
    Q("h", "Your draft report has a qualified opinion. The interviewer asks why not adverse. What do you say?", "It is material but not pervasive",
      ["Adverse sounds too harsh for a client we want to keep", "Clients prefer qualified", "There is no difference"], "Pervasiveness decides between qualified and adverse."),
])

TASKS = {
    "s1": ["Prepare a company's balance sheet and P&L in Schedule III format from a 30-line trial balance you make up.",
           "Read the accounting policies note of a listed company and list which standard each policy relates to."],
    "s2": ["Make a one-page summary table of 10 key SAs: number, topic and one real-life example each.",
           "Calculate materiality for 3 made-up companies using different benchmarks and explain which one you would pick."],
    "s3": ["Write a 2-page planning memo for a made-up FMCG distributor with materiality, 8 risks and the assertion each affects.",
           "Do analytical procedures on 3 years of a listed company's accounts and list 5 items you would investigate."],
    "s4": ["Draw a flowchart of the sales-to-cash process for a made-up company and mark 6 controls on it.",
           "Build a risk and control matrix for purchases with 8 risks, the controls and how you would test each."],
    "s5": ["Select a sample of 25 from a made-up 500-line sales register using random selection in Excel and vouch them against made-up invoices.",
           "Design a cut-off test for 5 days before and after year end and write up 2 exceptions."],
    "s6": ["Read 5 auditor's reports of listed Indian companies and make a table of their KAMs and any modifications.",
           "Draft an auditor's report with a qualified opinion for a made-up company with one material inventory issue."],
    "s7": ["Reconcile a made-up company's book turnover with its GST returns for 12 months and explain every difference.",
           "Prepare a drawing power statement for a made-up borrower with stock, debtors, creditors and margins."],
    "s8": ["Use a pivot table on a made-up journal entries file to find weekend entries, round amounts and entries by senior users.",
           "Write 3 audit observations in the condition, criteria, cause, effect and recommendation format."],
}


if __name__ == "__main__":
    write(ROLE, road, QS, TASKS)
