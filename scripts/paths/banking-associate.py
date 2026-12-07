#!/usr/bin/env python3
"""Banking Associate: writes the roadmap and quiz JSON.

python3 scripts/paths/banking-associate.py            write both files
python3 scripts/paths/banking-associate.py --verify   also re-calculate every number question (exact fractions) and compare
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
ROLE = "banking-associate"

S = []
S.append(step(1, "Banking basics and the Indian banking system", "2-3 weeks",
    [("Core", ["What banks do: deposits, loans and payments", "RBI and its role", "Types of banks (public, private, small finance, payments, co-operative, RRB)",
               "CRR, SLR and repo rate", "Deposit accounts (savings, current, FD, RD)", "How deposit interest is calculated", "Deposit insurance (DICGC)"]),
     ("Advanced", ["Financial inclusion schemes (Jan Dhan, PMJJBY, PMSBY, APY)", "Priority sector lending basics", "RBI Integrated Ombudsman Scheme",
                   "Banking terms: CASA, NIM, NPA", "Bank exams and certificates (IBPS, SBI, JAIIB)"])],
    dict(pro=["Read one RBI press release a week and explain it to a friend in two lines.", "Learn the products of one public and one private bank from their websites."],
         avoid=["Memorising current rates without understanding what they do; rates change.", "Mixing up RBI's job with SEBI's or IRDAI's."],
         edge=["Explaining how a repo rate cut reaches a home loan EMI", "Knowing which customers each financial inclusion scheme is for"]),
    [RBI, RBI_FE, DICGC, IIBF, Y_ADDA, Y_PRANJAL],
    note="Banking associates work in branches, call centres and bank operations hubs. Bank exams also test this step."))
S.append(step(2, "KYC, AML and account opening", "2 weeks",
    [("Core", ["KYC documents (OVDs)", "Aadhaar e-KYC and Video KYC", "Central KYC (CKYC)", "Customer due diligence", "Account opening process", "Nomination",
               "Periodic KYC updation"]),
     ("Advanced", ["Anti-money laundering (AML) basics", "Suspicious transaction reporting", "Politically exposed persons and enhanced due diligence",
                   "Minor, joint and NRI accounts", "Inoperative accounts and unclaimed deposits"])],
    dict(pro=["Check every document against the original or the digital source; never accept a copy you can't verify.", "Always offer nomination when opening an account."],
         avoid=["Opening an account 'now' and collecting KYC 'later'.", "Tipping off a customer about a suspicious transaction report."],
         edge=["Spotting a mule account pattern at account opening", "Explaining NRE vs NRO accounts to an NRI customer"]),
    [RBI_MD, FIU, RBI, Y_ADDA, Y_ASSETYOGI],
    milestone="Banking Associate (trainee), Customer Service Associate"))
S.append(step(3, "Payments and branch operations", "2-3 weeks",
    [("Core", ["Cash handling and fake note detection", "Cheques and CTS clearing", "NEFT, RTGS and IMPS", "UPI", "Debit and credit cards",
               "Branch day: day begin, day end and cash balancing", "Core banking system basics"]),
     ("Advanced", ["Demand drafts and pay orders", "Standing instructions and NACH mandates", "Locker operations", "Cheque returns and their handling",
                   "Net banking and mobile banking support"])],
    dict(pro=["Count cash twice and in front of the customer.", "Know the cut-offs, limits and timings of each payment system your branch uses."],
         avoid=["Leaving the cash counter or system logged in when you step away.", "Accepting a cheque with overwriting or a mismatched amount in words and figures."],
         edge=["Balancing cash at day end on the first try every day", "Guiding a senior citizen through their first UPI payment safely"]),
    [NPCI, RBI, RBI_FE, Y_ADDA, Y_LLA]))
S.append(step(4, "Loans and credit products", "3 weeks",
    [("Core", ["Retail loans: home, car, personal, education and gold", "MSME loans and working capital", "Interest rates and EMI", "Secured vs unsecured loans",
               "Credit scores (CIBIL) basics", "Loan documents and process", "NPA and SMA classification"]),
     ("Advanced", ["External benchmark rates (EBLR) and MCLR", "Collateral, margin and LTV", "MUDRA loans and Kisan Credit Card", "Loan eligibility (FOIR)",
                   "Fair recovery practices"])],
    dict(pro=["Explain EMI, tenure and total interest with a quick calculation in front of the customer.", "Check the credit report before promising anything."],
         avoid=["Promising a loan approval at the counter.", "Hiding processing fees or charges until the end."],
         edge=["Showing a customer how a shorter tenure saves interest", "Flagging an account as it moves into SMA-1, before it becomes an NPA"]),
    [RBI_MD, CIBIL, RBI, Y_ASSETYOGI, Y_PRANJAL, Y_ADDA],
    milestone="Loan Officer (trainee), Sales Officer"))
S.append(step(5, "Customer service and sales", "2-3 weeks",
    [("Core", ["Welcoming walk-in customers", "Needs-based selling", "Cross-selling cards, insurance and investments", "Handling complaints",
               "Grievance redressal and RBI Ombudsman", "Speaking in English and the local language", "Service standards and turnaround time"]),
     ("Advanced", ["Relationship management basics", "Mis-selling and suitability", "Serving senior citizens and persons with disabilities", "Meeting targets ethically",
                   "CRM tools and lead tracking"])],
    dict(pro=["Ask two questions about the customer's need before you suggest any product.", "Note every complaint with a reference number and a promised date."],
         avoid=["Selling a product only because it has a target this month.", "Arguing with an angry customer at the counter."],
         edge=["Turning a complaint into a loyal customer", "Growing CASA in your book month after month without mis-selling"]),
    [RBI_CMS, RBI_FE, NCFE, Y_PRANJAL, Y_LLA]))
S.append(step(6, "Investments, insurance and other bank products", "2 weeks",
    [("Core", ["Bancassurance basics", "Licences for selling insurance", "Mutual funds basics", "NISM Series V-A for mutual fund distribution",
               "Small savings: PPF, Sukanya Samriddhi, Senior Citizens' Savings Scheme", "NPS basics", "Customer risk profiling"]),
     ("Advanced", ["SIPs", "Disclosing charges and commissions", "Comparing products for a customer", "Tax basics on deposits and investments", "Foreign remittance basics"])],
    dict(pro=["Use the customer's goal and time frame to pick the product, not the product to pick the customer.", "Clear the NISM Series V-A exam early; many banks ask for it."],
         avoid=["Calling market-linked products 'safe like an FD'.", "Selling a long lock-in product to someone who needs money soon."],
         edge=["Building a simple goal plan for a young family", "Explaining PPF, FD and a debt fund side by side"]),
    [NISM, SEBI_INV, IRDAI, VARSITY, Y_PRANJAL, Y_ASSETYOGI]))
S.append(step(7, "Banking maths, Excel and computer skills", "2 weeks",
    [("Core", ["Simple and compound interest", "EMI calculations", "Percentages and ratios", "Excel for branch reports", "Typing and data entry accuracy",
               "Reading account statements", "Banking software navigation"]),
     ("Advanced", ["Flat vs reducing interest rates", "FD maturity with quarterly compounding", "Loan eligibility calculations", "Branch MIS and target tracking", "Cyber hygiene at work"])],
    dict(pro=["Practise 15 minutes of interest and percentage sums daily; bank exams and branch work both need speed.", "Use Excel's PMT to check every EMI you quote."],
         avoid=["Typing account numbers without reading them back.", "Writing passwords on paper at the desk."],
         edge=["Explaining why a 'flat 10%' loan costs much more than 10%", "A one-page Excel MIS for the branch manager every morning"]),
    [XL, XL_FUNCS, KHAN_FIN, Y_ADDA, Y_CHANDOO]))
S.append(step(8, "Risk, compliance and fraud prevention", "2 weeks",
    [("Core", ["Operational risk in branches", "Common frauds: phishing, vishing, SIM swap, fake KYC", "Customer data privacy", "Reporting suspicious activity",
               "Audits and inspections", "Maker-checker and dual control", "Cyber security at the branch"]),
     ("Advanced", ["Customer liability in unauthorised electronic transactions", "Reading RBI circulars and master directions", "Business continuity",
                   "Court and agency orders (freeze, attachment)", "Digital lending rules basics"])],
    dict(pro=["Tell every customer: the bank never asks for OTP, PIN or CVV.", "Escalate anything odd the same day; small signs catch big frauds."],
         avoid=["Sharing your login or letting a colleague use it.", "Skipping a checker step because the queue is long."],
         edge=["Stopping a mule account before money leaves it", "Helping a fraud victim report within the time that protects them"]),
    [RBI_MD, RBI_FE, FIU, Y_LLA, Y_ADDA],
    milestone="Banking Associate, Relationship Executive"))

PROJECTS = [
    proj("Account opening and KYC pack",
         "A process flow and checklist for opening 5 kinds of accounts (individual, minor, joint, NRI, small business) with the documents, checks and nomination for each."),
    proj("Loan EMI and eligibility calculator",
         "An Excel tool that gives EMI, total interest, an amortisation table and maximum loan from income and existing EMIs, with a flat vs reducing rate comparison."),
    proj("Branch daily MIS report",
         "A one-page Excel report for a made-up branch: deposits, CASA ratio, loans, new accounts and targets vs achievement, with a short summary for the manager."),
    proj("Customer product guide and role-play",
         "Compare FD, RD, PPF and a SIP for three made-up customers (student, young couple, retired teacher), and record a 3-minute role-play of one conversation."),
]
S.append(projects_step("2-3 weeks", "Banking Associate (fresher), Customer Service Associate (fresher)",
    "A project ticks only when you add its file link and a short video or screenshots link.", "File or video link", PROJECTS,
    dict(pro=["Use made-up customers and rupee amounts that look real.", "Show how your checks stop mistakes (wrong KYC, wrong EMI)."],
         avoid=["Real customer names, account numbers or documents.", "Product advice that ignores the customer's need."],
         edge=["A role-play video where you handle an objection politely", "A calculator that a branch colleague could use tomorrow"]),
    [XL, RBI_FE]))
S.append(interview_step("1-2 weeks", "Customer -> Need -> Product -> Rules (KYC, RBI) -> Process -> Follow-up",
    ["Banking awareness round", "KYC and operations questions", "Loans and products", "Customer service role-play", "Banking maths and aptitude",
     "Explaining your own projects"],
    dict(pro=["Practise a 2-minute role-play: an angry customer with a wrong charge.", "Revise current RBI policy news the week before the interview."],
         avoid=["Saying you will 'push' products to meet targets.", "Guessing numbers like limits or rates; say where you would check."],
         edge=["Explaining a fraud you helped stop or would spot", "Doing an EMI or interest sum quickly in your head"])))

road = {
    "id": ROLE, "title": "Banking Associate",
    "line": "Serve bank customers well and safely: the Indian banking system, KYC, payments, branch operations, loans, customer service, bank products, banking maths and fraud prevention. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Serve the customer, follow the rules, protect every rupee.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate (B.Com, BBA, BA, B.Sc) or student", "time": "3-4 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already works in a bank, NBFC or financial sales", "time": "6-8 weeks", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already handles branch operations or customers", "time": "4-6 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Customer Service Associate, Teller, Sales Officer and Phone Banking roles in private banks, small finance banks and NBFCs. Public sector banks hire through exams like IBPS and SBI.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Explain banking products and RBI basics clearly", "Open accounts with correct KYC and nomination", "Handle cash, cheques and digital payments",
               "Explain loans, EMIs and credit scores", "Serve and help customers, and resolve complaints", "Spot and stop common frauds"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz
QS = {}
QS["s1"] = ("bkbase", [
    Q("e", "Which body regulates banks in India?", "Reserve Bank of India",
      ["SEBI", "IRDAI", "NITI Aayog"], "RBI licenses and supervises banks."),
    Q("e", "In banking, CASA stands for...", "Current account and savings account",
      ["Cash and securities account", "Credit and saving advance", "Capital asset sale account"], "A high CASA share means cheaper deposits for the bank."),
    Q("e", "Which account suits a shop owner with many deposits and payments every day?", "Current account",
      ["Recurring deposit", "Fixed deposit", "PPF account"], "Current accounts are made for frequent business transactions."),
    Q("m", "When RBI raises the repo rate, banks' lending rates usually...", "Rise",
      ["Fall", "Stay fixed by law", "Become zero"], "Costlier funds for banks pass on to borrowers, especially in repo-linked loans."),
    Q("m", "What does DICGC insurance cover?", "Bank deposits, up to a limit per depositor per bank",
      ["Stock market losses", "Loan defaults by customers who stop paying their EMIs", "Gold kept in lockers"], "It protects depositors if a bank fails."),
    Q("m", "CRR (cash reserve ratio) is...", "The share of deposits banks must keep with RBI as cash",
      ["The interest rate on savings", "The share of loans a bank must give to farmers and small firms", "The bank's profit margin"], "SLR is kept in liquid assets like government securities; CRR is kept with RBI."),
    Q("e", "A recurring deposit (RD) means...", "A fixed amount deposited every month for a set period",
      ["One lump sum for a fixed period", "A loan repaid monthly", "A current account with an overdraft limit for monthly bills"], "RDs build savings in small monthly amounts."),
    Q("m", "Accounts under Pradhan Mantri Jan Dhan Yojana are mainly meant for...", "Bringing people without bank accounts into banking",
      ["Large companies", "Foreign investors", "Only government employees"], "Jan Dhan accounts are basic savings accounts for financial inclusion."),
    Q("h", "₹1,00,000 is deposited at 8% a year, compounded quarterly, for 1 year. What is the maturity amount, roughly?", "About ₹1,08,243",
      ["₹1,08,000", "About ₹1,32,000", "About ₹1,02,000"], "100000 x (1 + 0.08/4)^4 = 1,08,243.", "'About ' + inr(round(100000 * (1 + F(8, 400)) ** 4))"),
    Q("h", "Interest earned ₹900 crore, interest paid ₹500 crore and average earning assets ₹10,000 crore. What is the net interest margin?", "4%",
      ["9%", "5%", "14%"], "(900 - 500) / 10,000 = 4%.", "num(F(900 - 500, 10000) * 100) + '%'"),
])
QS["s2"] = ("kyc", [
    Q("e", "KYC stands for...", "Know Your Customer",
      ["Keep Your Cash", "Key Year Credit", "Know Your Credit"], "KYC confirms who the customer is and where they live."),
    Q("e", "Which of these is an officially valid document (OVD) for KYC?", "Passport",
      ["Office visiting card", "Library card", "Restaurant bill"], "OVDs include passport, driving licence, voter ID and proof of Aadhaar possession, among others."),
    Q("e", "Central KYC (CKYC) means...", "A central KYC record with an ID other institutions can use",
      ["A KYC done only at the bank's central office, never at branches", "A credit score", "A tax return"], "It saves customers from giving the same documents again and again."),
    Q("m", "Video KYC (V-CIP) lets a bank...", "Do KYC on a live video call with an official, under RBI rules",
      ["Skip KYC for video app users", "Open accounts from recorded videos that customers send on WhatsApp", "Do KYC without any documents"], "It has rules on live capture, location and document checks."),
    Q("m", "A savings account with no customer-made transaction for over two years is classified as...", "Inoperative",
      ["Closed automatically", "NPA", "Frozen by the police"], "The customer can reactivate it after KYC; the money stays theirs."),
    Q("e", "Why is nomination important in a deposit account?", "The nominee can get the money smoothly if the depositor dies",
      ["It raises the interest rate", "It removes the need for KYC", "It gives the nominee a cheque book and the right to withdraw any time"], "Always offer and record nomination at account opening."),
    Q("m", "An NRI wants to keep his foreign earnings in India in rupees, fully repatriable. Which account fits?", "NRE account",
      ["NRO account", "Basic savings account", "PPF account"], "NRE balances are freely repatriable; NRO is mainly for income earned in India."),
    Q("h", "A customer deposits cash just below the reporting threshold on many days in a row, with no clear business reason. What do you do?", "Report it inside the bank as suspicious, without tipping off",
      ["Ask the customer to split the cash into even smaller deposits to stay safe", "Ignore it since each deposit is small", "Close the account on the spot"], "Splitting deposits to avoid reporting is a known money laundering sign; tipping off is not allowed."),
    Q("h", "A politically exposed person wants to open an account. What applies?", "Enhanced due diligence and senior management approval",
      ["Normal KYC only", "The account cannot be opened at all", "Only a phone number is needed"], "RBI's KYC rules ask for extra checks on PEPs."),
    Q("m", "How often is a customer's KYC updated?", "At intervals set by risk level; high-risk ones more often",
      ["Never after account opening", "Every month for everyone", "Only when the customer asks for it or visits the branch for a new product"], "Periodic updation depends on the risk category."),
])
QS["s3"] = ("pay", [
    Q("e", "Which payment system runs 24x7 and settles in half-hourly batches?", "NEFT",
      ["RTGS", "Cheque clearing", "Demand draft"], "NEFT settles in batches; RTGS settles each payment in real time."),
    Q("e", "What is the minimum amount for an RTGS transfer?", "₹2 lakh",
      ["₹1", "₹10,000", "₹50 lakh"], "RTGS is meant for larger payments; there is no upper limit set by RBI."),
    Q("e", "Who runs UPI in India?", "NPCI (National Payments Corporation of India)",
      ["SEBI", "SBI", "IRDAI"], "NPCI runs UPI, IMPS, RuPay and NACH."),
    Q("m", "For how long is a cheque valid from its date?", "3 months",
      ["1 month", "6 months", "1 year"], "After 3 months it becomes stale and banks won't pay it."),
    Q("m", "CTS (Cheque Truncation System) means...", "Cheques clear using their images, not the paper",
      ["Cheques are cut in half after use", "Only cash is accepted", "Cheques are sent by courier to the paying branch for clearing"], "Images travel; the paper stays with the presenting bank."),
    Q("m", "A customer's cheque bounces for lack of funds. What does the bank do?", "Returns it with a memo giving the reason",
      ["Pays it from the bank's own money and recovers it later from the drawer", "Keeps the cheque and says nothing", "Closes the payee's account"], "The memo helps the payee take next steps."),
    Q("e", "At day end, a teller's physical cash must match...", "The cash balance shown in the system",
      ["Yesterday's balance", "The branch target", "The ATM balance"], "Any difference must be found and reported before closing."),
    Q("m", "A NACH mandate is mostly used for...", "Recurring auto-debits like EMIs and SIPs",
      ["Opening a locker", "Issuing a demand draft", "Filing income tax"], "The customer authorises the debit once; it runs each cycle."),
    Q("h", "Teller's opening cash ₹5,00,000, cash received ₹3,20,000 and cash paid ₹4,10,000. What should the closing cash be?", "₹4,10,000",
      ["₹3,20,000", "₹12,30,000", "₹5,90,000"], "5,00,000 + 3,20,000 - 4,10,000 = 4,10,000.", "inr(500000 + 320000 - 410000)"),
    Q("h", "While counting, you find a ₹500 note with no security thread and no colour shift. What do you do?", "Impound it, give a receipt and report it as per RBI rules",
      ["Give it back to the customer quietly", "Accept it and pass it on to the next customer who asks for cash", "Tear it up"], "Banks must not return counterfeit notes to circulation."),
])
QS["s4"] = ("loan", [
    Q("e", "A home loan is a...", "Secured loan, backed by the property",
      ["Unsecured loan", "Credit card limit", "Fixed deposit"], "The house is the security for the loan."),
    Q("e", "Personal loans are usually...", "Unsecured",
      ["Backed by gold", "Backed by a house", "Interest-free"], "No collateral, so they usually cost more than secured loans."),
    Q("e", "A CIBIL score ranges from...", "300 to 900",
      ["0 to 100", "1 to 10", "500 to 1,500"], "Higher is better; lenders look closely at it."),
    Q("m", "A loan becomes an NPA when interest or instalments are overdue for more than...", "90 days",
      ["30 days", "7 days", "365 days"], "This is the standard 90-day rule for most loans."),
    Q("m", "An SMA-1 account is overdue for...", "31 to 60 days",
      ["1 to 30 days", "61 to 90 days", "More than 180 days"], "SMA-0 is up to 30 days and SMA-2 is 61 to 90 days."),
    Q("m", "EBLR loans have rates linked to...", "An external benchmark, such as RBI's repo rate",
      ["The bank's share price", "The customer's age", "Gold prices"], "When the benchmark moves, the loan rate resets as per the terms."),
    Q("m", "A ₹40 lakh loan against a property valued at ₹50 lakh. What is the loan-to-value (LTV) ratio?", "80%",
      ["125%", "20%", "40%"], "40 / 50 = 80%.", "num(F(40, 50) * 100) + '%'"),
    Q("e", "MUDRA loans are mainly for...", "Micro and small businesses",
      ["Buying luxury cars", "Large companies", "Stock market trading"], "MUDRA loans come in categories by loan size, starting with Shishu for the smallest."),
    Q("h", "What is the EMI on ₹5,00,000 at 12% a year for 12 months, roughly?", "About ₹44,424",
      ["About ₹41,667", "About ₹46,667", "About ₹50,000"], "Using the EMI formula with 1% a month for 12 months.", "'About ' + inr(round(emi(500000, 12, 12)))"),
    Q("h", "Net monthly income ₹60,000, existing EMIs ₹10,000, and the bank allows total EMIs up to 50% of income (FOIR). What is the largest new EMI allowed?", "₹20,000",
      ["₹30,000", "₹25,000", "₹10,000"], "50% of 60,000 = 30,000; minus existing 10,000 = 20,000.", "inr(60000 // 2 - 10000)"),
])
QS["s5"] = ("cserv", [
    Q("e", "A customer is angry about a wrong charge. What is your first step?", "Listen calmly, say sorry and note the details",
      ["Tell them to come back tomorrow", "Explain firmly that the system never makes wrong charges", "Ask them to leave the branch"], "Listening first calms things down and gets the facts."),
    Q("e", "Cross-selling means...", "Offering other suitable products to an existing customer",
      ["Selling to a competitor bank", "Selling only loans", "Refusing to sell"], "It should match what the customer needs."),
    Q("m", "A 72-year-old customer wants regular income, but you are pushed to sell a product with a long lock-in. What do you do?", "Suggest what suits their need and explain lock-in and charges",
      ["Sell the long lock-in product, since targets come first this month", "Avoid telling them about the lock-in", "Refuse to talk to them"], "Suitability comes before targets."),
    Q("m", "If a bank does not resolve a complaint within 30 days, the customer can approach...", "The RBI Ombudsman",
      ["SEBI", "The police first", "Nobody"], "The RBI Integrated Ombudsman Scheme covers banks; complaints go through RBI's CMS portal."),
    Q("e", "TAT in banking service means...", "Turnaround time",
      ["Total account tax", "Teller audit trail", "Time after transfer"], "It is the promised time to finish a request."),
    Q("e", "At a Hyderabad branch, a customer is more comfortable in Telugu. What do you do?", "Speak in Telugu, or bring a colleague who can",
      ["Insist on English", "Ask them to bring a family member to translate on their next visit", "Give them a form and walk away"], "Serving in the customer's language builds trust."),
    Q("m", "Before suggesting any investment, what must you know about the customer?", "Their goal, time frame and risk appetite",
      ["Only their age", "Only their salary", "Their neighbour's investments"], "These decide which products are suitable."),
    Q("m", "A lead in the CRM has had no follow-up for a week. What is the best practice?", "Log each contact and set the next follow-up date in the CRM",
      ["Delete the lead", "Call 10 times in one day", "Wait for the customer to call"], "A steady, recorded follow-up wins more customers."),
    Q("h", "A customer says they were told their insurance policy was an FD. What do you do?", "Record it as a possible mis-selling complaint and escalate it",
      ["Tell them it's their fault for signing", "Promise a full refund on the spot, without checking the policy or the sale", "Ignore it if the policy is old"], "Mis-selling complaints need proper handling and records."),
    Q("h", "A customer in a wheelchair can't reach the high counter and the queue is long. What do you do?", "Serve them at an accessible spot without the queue",
      ["Ask them to come back in the afternoon when the branch is less busy", "Ask another customer to help them", "Tell them to use the ATM"], "Banks must make services accessible to persons with disabilities."),
])
QS["s6"] = ("tpp", [
    Q("e", "Bancassurance means...", "A bank selling insurance products of an insurer",
      ["A bank insuring its own loans only", "A type of bank account", "An insurance company opening a bank"], "The bank acts as a distribution partner."),
    Q("e", "Which NISM certificate is needed to distribute mutual funds?", "NISM Series V-A",
      ["NISM Series VIII", "NISM Series III-A", "JAIIB"], "Series V-A is the mutual fund distributors certification."),
    Q("e", "What is the lock-in period of a PPF account?", "15 years",
      ["3 years", "5 years", "1 year"], "Partial withdrawals and extensions follow set rules."),
    Q("e", "An SIP means...", "Investing a fixed amount in a mutual fund at regular intervals",
      ["A special interest pension", "A one-time large investment", "A type of loan"], "SIPs help build the habit of investing."),
    Q("m", "Mutual fund returns are...", "Market-linked and not guaranteed",
      ["Guaranteed by RBI", "Fixed like an FD", "Insured by DICGC"], "Always state this clearly to customers."),
    Q("m", "A Sukanya Samriddhi account is opened for...", "A girl child",
      ["A senior citizen", "A company", "An NRI"], "It is a small savings scheme for girls' education and marriage needs."),
    Q("m", "Customer risk profiling helps to...", "Match products to how much risk the customer can take",
      ["Raise the bank's targets", "Decide the customer's loan rate and credit card limit for the year", "Skip KYC"], "It guides suitable advice."),
    Q("m", "Who regulates the National Pension System (NPS)?", "PFRDA",
      ["IRDAI", "SEBI", "NABARD"], "PFRDA is the pension regulator."),
    Q("h", "A customer has ₹2 lakh needed for a wedding in 6 months. What is the most suitable suggestion?", "A short-term deposit or similar low-risk option",
      ["An equity fund, since high returns can grow the money faster in 6 months", "A 15-year PPF", "A long lock-in insurance plan"], "Short goals need safety and access, not market risk."),
    Q("h", "A conservative customer insists on a high-risk equity fund. What do you do?", "Explain the mismatch and risks, and record their informed choice",
      ["Refuse to open anything", "Sell it and say it is safe", "Change their risk profile to aggressive without asking, so the system allows it"], "Clear disclosure and records protect both customer and bank."),
])
QS["s7"] = ("bmath", [
    Q("e", "What is the simple interest on ₹50,000 at 6% a year for 2 years?", "₹6,000",
      ["₹3,000", "₹6,180", "₹12,000"], "50,000 x 6% x 2 = 6,000.", "inr(50000 * 6 * 2 // 100)"),
    Q("e", "What is 25% of ₹3,200?", "₹800",
      ["₹640", "₹750", "₹1,280"], "3,200 / 4 = 800.", "inr(3200 // 4)"),
    Q("m", "₹2,00,000 in an FD at 7% compounded yearly for 2 years. What is the maturity amount?", "₹2,28,980",
      ["₹2,28,000", "₹2,14,000", "₹2,30,000"], "2,00,000 x 1.07 x 1.07 = 2,28,980.", "inr(200000 * F(107, 100) ** 2)"),
    Q("m", "A loan of ₹1,00,000 at a flat 10% a year for 2 years. What is the total interest?", "₹20,000",
      ["₹10,000", "₹21,000", "₹11,000"], "Flat interest is on the full amount every year: 1,00,000 x 10% x 2.", "inr(100000 * 10 * 2 // 100)"),
    Q("e", "Which Excel function adds deposit amounts only where the account type is 'Savings'?", "SUMIF",
      ["COUNT", "MAX", "LEN"], "SUMIF adds values that meet one condition."),
    Q("e", "Why does typing accuracy matter so much in banking?", "One wrong digit can send money to the wrong account",
      ["Speed is all that matters", "Mistakes are fixed by the system on their own within a day", "Customers never check"], "Read back numbers before you submit."),
    Q("m", "The branch target is ₹5 crore of deposits and ₹4.2 crore is achieved. What is the achievement percentage?", "84%",
      ["80%", "42%", "16%"], "4.2 / 5 = 84%.", "num(F(42, 50) * 100) + '%'"),
    Q("m", "Which is a good password habit at work?", "A long, unique password you never share",
      ["Your date of birth", "The same password for every system", "Sharing it with one trusted colleague for days when you are on leave"], "Your login is your responsibility."),
    Q("h", "A 'flat 10%' loan of ₹1,00,000 for 2 years has an EMI of ₹5,000. What is the reducing-balance rate it equals, roughly?", "About 18%",
      ["10%", "About 12%", "About 25%"], "Solving the EMI formula for ₹5,000 over 24 months gives about 18% a year.", "f'About {round(emi_rate(100000, 5000, 24))}%'"),
    Q("h", "₹1,00,000 in an FD at 7.5% a year, compounded quarterly, for 2 years. What is the maturity amount, roughly?", "About ₹1,16,022",
      ["₹1,15,000", "About ₹1,15,563", "About ₹1,17,500"], "100000 x (1 + 0.075/4)^8 = about 1,16,022.", "'About ' + inr(round(100000 * (1 + F(75, 4000)) ** 8))"),
])
QS["s8"] = ("frisk", [
    Q("e", "A caller says he is from the bank and asks the customer for an OTP. This is...", "A fraud; banks never ask for OTP, PIN or CVV",
      ["A normal bank check", "Needed for KYC", "Safe if the caller knows the customer's name"], "This is vishing (voice phishing)."),
    Q("e", "Maker-checker means...", "One person enters a transaction and another approves it",
      ["The customer makes and checks their own entry at the counter with the teller", "Only the manager can enter transactions", "The system approves everything"], "Two people reduce errors and fraud."),
    Q("e", "Phishing usually arrives as...", "Fake emails or SMS with links that steal login details",
      ["A letter from RBI", "A branch visit", "A passbook entry"], "Never click unknown links; type the bank's address yourself."),
    Q("m", "SIM swap fraud lets fraudsters...", "Take over the customer's mobile number and receive their OTPs",
      ["Swap two customers' accounts", "Change the bank's interest rate", "Print fake cheque books"], "A sudden loss of mobile signal can be a warning sign."),
    Q("m", "A customer reports an unauthorised UPI debit within 3 working days. It was caused by a third-party breach, not the customer's fault. What is the customer's liability under RBI rules?", "Zero",
      ["The full amount", "Half the amount", "Only the GST on it"], "Prompt reporting of a third-party breach gives zero customer liability."),
    Q("m", "An order from a court or tax authority to freeze an account reaches the branch. What do you do?", "Pass it at once to the manager and follow the procedure",
      ["Call the customer to warn them so they can move the money first", "Keep it in a drawer", "Ignore it until a second letter"], "Legal orders must be handled quickly and correctly."),
    Q("e", "Who may be told a customer's account balance?", "Only the customer or someone authorised by them or by law",
      ["Any relative who asks", "Anyone with the account number", "Callers who sound official"], "Customer data is confidential."),
    Q("m", "Branch strong room keys and the cash safe are handled under...", "Dual (joint) custody",
      ["One person only", "The security guard alone", "The customer"], "Two officials together control access."),
    Q("h", "A new account gets many small credits from different people, and the money is withdrawn the same day. What is this likely to be?", "A money mule account; report it as suspicious",
      ["A normal salary account", "A dormant account", "A fixed deposit"], "Mule accounts move fraud money quickly."),
    Q("h", "Under RBI rules, a customer reports an unauthorised electronic transaction from a third-party breach after 4 to 7 working days. What is their liability?", "Limited to the lower of the transaction value or an RBI cap",
      ["Zero in every case", "The full amount plus a fine", "Decided by the branch manager alone, based on how long the customer has banked"], "Later reporting brings limited liability; the cap depends on the account type."),
])
QS["s9"] = ("bproj", [
    Q("e", "Which banking project description is strongest?", "Built an Excel EMI and eligibility calculator with an amortisation table and flat vs reducing comparison, tested on 10 made-up customers",
      ["Know banking", "Did a bank project", "Interested in loans"], "Specific and checkable."),
    Q("m", "What data should your banking projects use?", "Made-up customers and amounts that look real",
      ["Real customers from a branch where you interned", "A friend's bank statement", "Screenshots of a bank's internal system"], "Customer data must never be shared."),
    Q("m", "An interviewer asks how your KYC checklist prevents fraud. What is a strong answer?", "Walk through its checks and red flags with an example",
      ["It looks neat", "I copied it from a website, so it must cover every fraud anyone has seen", "I'm not sure"], "Show how the checks work in practice."),
    Q("e", "What should your role-play video show?", "Understanding the need, suggesting a suitable product and explaining charges clearly",
      ["Only a product brochure", "You reading a script fast", "Music and slides"], "It should show real service skills."),
    Q("h", "In your role-play, the customer says 'Your bank's FD rate is lower than another bank's'. What is a good reply?", "Accept the point, explain your bank's strengths honestly and fit the need",
      ["Say the other bank is unsafe", "Promise to match the other bank's rate even though you can't give it", "End the conversation"], "Honest, calm answers build trust."),
])

TASKS = {
    "s1": ["Visit the websites of one public and one private bank and make a table of 8 products each with who they suit.",
           "Read the latest RBI monetary policy press release and explain in 5 lines what changed and what it means for borrowers and depositors."],
    "s2": ["Make a KYC checklist for 5 customer types (salaried, student, minor, NRI, small shop owner) with the documents and checks for each.",
           "Write a one-page note on 5 red flags of a money mule account and what a branch should do about each."],
    "s3": ["Make a comparison table of NEFT, RTGS, IMPS and UPI: timings, limits, speed and best use.",
           "Write a step-by-step day begin and day end checklist for a cash counter."],
    "s4": ["Build an Excel EMI table for home, car and personal loans for 3 tenures each and note the total interest for each.",
           "Write a customer-friendly note explaining NPA, SMA and how a missed EMI affects a credit score."],
    "s5": ["Record a 3-minute role-play of handling an angry customer with a wrong charge, then list 3 things to do better.",
           "Write the steps a customer follows to escalate a complaint from the branch to the RBI Ombudsman."],
    "s6": ["Compare FD, RD, PPF, NPS and a mutual fund SIP on risk, lock-in, returns type and best use in one table.",
           "Take the free sample material for NISM Series V-A from the NISM site and summarise 10 key points."],
    "s7": ["Solve 30 interest, percentage and EMI sums with a timer and check each with Excel.",
           "Build a branch MIS in Excel with deposits, CASA ratio, loans and target achievement for 6 months."],
    "s8": ["Make a fraud awareness poster or one-page leaflet in simple English and your local language for branch customers.",
           "Write the steps a branch should follow when a customer reports an unauthorised digital transaction."],
}


if __name__ == "__main__":
    write(ROLE, road, QS, TASKS)
