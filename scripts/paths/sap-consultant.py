# Generator for the SAP Consultant (ABAP / FICO) learning path: writes
# frontend/src/content/roadmaps/sap-consultant.json and frontend/src/content/quizzes/sap-consultant.json.
# Run: python3 scripts/paths/sap-consultant.py
import json
import os
import re

RID = "sap-consultant"
HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(HERE, "..", "..", "frontend", "src", "content")


def sl(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40].strip("-")


def yt(name, handle, lang="English"):
    return {"kind": "youtube", "title": name, "channel": name, "url": f"https://www.youtube.com/@{handle}", "lang": lang}


def web(title, url, note=""):
    return {"kind": "web", "title": title, "url": url, **({"note": note} if note else {})}


def nm7(title, to, note=""):
    return {"kind": "nm7", "title": title, "url": to, **({"note": note} if note else {})}


def groups(n, core, adv):
    return [{"label": lab, "topics": [{"id": f"s{n}-{sl(t)}", "title": t} for t in ts]} for lab, ts in (("Core", core), ("Advanced", adv))]


def step(n, title, time, core, adv, pro, avoid, edge, res, milestone="", note=""):
    return {"n": n, "title": title, "time": time, "groups": groups(n, core, adv),
            "tips": {"pro": pro, "avoid": avoid, "edge": edge}, "resources": res,
            "id": f"s{n}", "milestone": milestone, "note": note}


def Q(level, q, opts, why, code="", lang=""):
    """opts[0] is the right answer; the builder moves it to a spread-out slot."""
    return {"level": level, "q": q, "opts": opts, "why": why, "code": code, "lang": lang}


PAT = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2]


def build_quiz(qs_by_step):
    steps = {}
    for sid, (key, qs, tasks) in qs_by_step.items():
        n = int(sid[1:])
        out = []
        for i, q in enumerate(qs):
            pos = PAT[(i + n) % len(PAT)]
            right, rest = q["opts"][0], q["opts"][1:]
            options = rest[:pos] + [right] + rest[pos:]
            out.append({"id": f"{key}-{i + 1}", "level": q["level"], "q": q["q"], "code": q["code"],
                        "options": options, "answer": pos, "why": q["why"]})
        steps[sid] = {"key": key, "questions": out, "tasks": tasks}
    return {"passPct": 70, "steps": steps}


LEARN = web("SAP Learning (free courses and learning journeys)", "https://learning.sap.com/")
HELPP = web("SAP Help Portal", "https://help.sap.com/")
COMM = web("SAP Community", "https://community.sap.com/")
TUT = web("SAP Developers tutorials", "https://developers.sap.com/tutorial-navigator.html")
ABAPDOC = web("ABAP Keyword Documentation", "https://help.sap.com/doc/abapdocu_latest_index_htm/latest/en-US/index.htm")
API = web("SAP Business Accelerator Hub (APIs)", "https://api.sap.com/")
CERT = web("SAP Certification", "https://learning.sap.com/certifications")
YT_SAP = yt("SAP", "SAP")
YT_DEV = yt("SAP Developers", "SAPDevs")
YT_CRR = yt("CA Rachana Ranade", "CARachanaRanade", "Hindi")
GSTT = web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/")

S = [
    step(1, "Business processes and accounting basics", "3 weeks",
         ["What ERP is", "Procure to pay (P2P)", "Order to cash (O2C)", "Record to report (R2R)",
          "Debit, credit and journal entries", "Financial statements basics", "GST basics for Indian businesses",
          "Master data vs transaction data"],
         ["Plan to produce", "Inventory valuation basics", "Cost accounting basics", "Company structure (group, company, plants)"],
         ["Learn how a real company buys, sells and closes its books before you open SAP.",
          "Draw each process as boxes and arrows, with the department that owns each step."],
         ["Memorising T-codes without knowing the business step behind them.",
          "Skipping accounting basics if you want FICO: every config decision rests on them."],
         ["How month-end close works in a mid-size company", "How GST input tax credit flows into payments"],
         [LEARN, YT_CRR, GSTT, YT_SAP],
         note="SAP consultants map business processes to the system. Learn the process before the screens."),
    step(2, "SAP navigation and S/4HANA basics", "3 weeks",
         ["SAP modules overview (FI, CO, MM, SD, PP)", "S/4HANA vs ECC", "SAP GUI and transaction codes",
          "SAP Fiori launchpad", "Systems and clients (DEV, QAS, PRD)", "Organizational structure",
          "Business Partner", "Material master"],
         ["SAP HANA in-memory database", "Universal Journal (ACDOCA)", "Deployment options (on-premise, private and public cloud)",
          "SAP Business Technology Platform (BTP) overview", "Clean core idea"],
         ["Keep a personal T-code sheet with one line on what each screen does.",
          "Learn both SAP GUI and Fiori: projects use both."],
         ["Learning only old ECC screens; new projects are on S/4HANA.",
          "Paying for unofficial courses before trying SAP's free learning journeys."],
         ["Where SAP stores a posting: document header and line items", "How Fiori apps call the back end through OData"],
         [LEARN, HELPP, YT_SAP, COMM]),
    step(3, "SAP FI (Financial Accounting)", "5 weeks",
         ["Enterprise structure in FI (company code, chart of accounts)", "Fiscal year and posting periods",
          "Document types and posting keys", "G/L account master", "G/L postings", "Accounts payable",
          "Accounts receivable", "Asset accounting", "Bank accounting and reconciliation", "GST setup in SAP (India localisation)"],
         ["Automatic payment program", "Dunning", "Foreign currency valuation", "Period-end closing in FI"],
         ["For every configuration, post a test document and read the accounting entry it creates.",
          "Write down each configuration step with its menu path; this becomes your config document."],
         ["Configuring without knowing the accounting entry you expect.",
          "Changing configuration directly in production."],
         ["Parallel ledgers for Ind AS and local reporting", "E-invoicing and IRN basics for GST"],
         [LEARN, HELPP, GSTT, COMM],
         milestone="SAP FICO trainee",
         note="FICO track: go deep here and in step 4. ABAP track: learn the basics so you understand what users post."),
    step(4, "SAP CO and integration", "3 weeks",
         ["Controlling area", "Cost elements", "Cost centers", "Profit centers", "Internal orders",
          "FI-MM integration (automatic account determination)", "FI-SD integration (revenue account determination)",
          "Standard reports in FI and CO"],
         ["Product costing basics", "Assessments and distributions", "Planning and budgets", "Margin analysis in S/4HANA"],
         ["Follow one purchase order and one sales order all the way to the G/L.",
          "Learn which MM and SD settings decide the G/L account; interviewers love this."],
         ["Learning FI alone and ignoring how MM and SD post into it.",
          "Leaving GR/IR differences unexplained at month-end."],
         ["Settlement of internal orders to assets", "Profitability by customer and product"],
         [LEARN, HELPP, COMM]),
    step(5, "ABAP fundamentals", "5 weeks",
         ["ABAP editors (SE38, SE80) and ADT in Eclipse", "Data types and variables",
          "ABAP Dictionary (tables, data elements, domains)", "Internal tables and work areas", "Open SQL SELECT",
          "Loops and conditions", "Modularization (function modules, methods)", "Debugging", "Selection screens",
          "Messages"],
         ["Modern ABAP syntax (inline declarations, VALUE, string templates)", "Field symbols and references",
          "Performance basics (no SELECT in loops)", "Sorted and hashed tables"],
         ["Use the free SAP BTP ABAP environment trial and Eclipse ADT to practise.",
          "Debug every program you write, line by line, at least once."],
         ["SELECT inside a LOOP.", "Copying old ABAP style (obsolete statements) from forums."],
         ["ABAP Unit tests from day one", "Clean ABAP style guide"],
         [TUT, ABAPDOC, LEARN, YT_DEV],
         milestone="ABAP trainee",
         note="ABAP track: go deep in steps 5-7. FICO track: learn enough ABAP to read a report and write a clear functional spec."),
    step(6, "Advanced ABAP: reports, forms and enhancements", "4 weeks",
         ["ABAP Objects (classes, interfaces)", "ALV reports", "SmartForms and Adobe Forms", "BAPIs",
          "Enhancements (user exits, BAdIs)", "RFC", "IDocs and ALE basics", "Transport requests"],
         ["Batch input (BDC) for legacy uploads", "Enhancement framework (implicit, explicit)", "ABAP Unit",
          "Code Inspector and ATC checks"],
         ["Search for a BAPI or BAdI before writing custom code.",
          "Release transports in the right order, with a short clear description."],
         ["Modifying SAP standard code.", "Calling a BAPI and forgetting to commit."],
         ["Output management in S/4HANA", "Error handling with exception classes"],
         [ABAPDOC, HELPP, COMM, YT_DEV]),
    step(7, "S/4HANA development: CDS, RAP and Fiori", "4 weeks",
         ["Core Data Services (CDS) views", "Annotations", "AMDP basics", "ABAP RESTful Application Programming Model (RAP)",
          "OData services", "SAP Fiori elements apps", "SAPUI5 basics", "ABAP Cloud and released APIs"],
         ["Behavior definitions", "Virtual data model (VDM)", "SAP BTP ABAP environment",
          "Side-by-side extensions with CAP"],
         ["Push calculations into CDS views instead of looping in ABAP.",
          "Build one full RAP app from a tutorial, then build a second one on your own idea."],
         ["Writing new custom code with old patterns when CDS and RAP fit.",
          "Using unreleased SAP objects in ABAP Cloud code."],
         ["Access control (DCL) for CDS views", "Analytical CDS queries"],
         [TUT, LEARN, API, YT_DEV]),
    step(8, "Project work, support and certification", "3 weeks",
         ["SAP Activate methodology", "Fit-to-standard workshops", "Configuration documents and functional specs",
          "Testing (unit, integration, UAT)", "Data migration (Migration Cockpit)", "Cutover and go-live",
          "Support tickets and SLAs", "SAP certification"],
         ["ECC to S/4HANA conversion", "Rollout projects", "Authorization roles (PFCG basics)",
          "Working with business users"],
         ["Write documents a new team member can follow without asking you.",
          "Pick the SAP Certified Associate exam for your track and study from SAP Learning."],
         ["Fixing issues in production without reproducing them in QAS.",
          "Saying yes to every change request without checking its impact."],
         ["SAP Cloud ALM for projects", "Reading business blueprints and gap lists"],
         [LEARN, CERT, COMM],
         milestone="SAP Consultant (Associate)"),
]

projects = [
    {"id": "s9-end-to-end-p2p-and-o2c-walkthrough", "title": "End-to-end P2P and O2C walkthrough",
     "brief": "Run purchase requisition to vendor payment and sales order to customer receipt in a practice system, with every document and FI entry explained."},
    {"id": "s9-company-code-configuration-document", "title": "Company code configuration document",
     "brief": "Configure (or document step by step) a company code for an Indian company: April-March fiscal year, posting periods, G/L accounts and GST tax codes."},
    {"id": "s9-abap-alv-report", "title": "ABAP ALV report",
     "brief": "A report with a selection screen, one efficient SELECT into an internal table, an ALV grid with totals, and ABAP Unit tests."},
    {"id": "s9-rap-app-on-btp-trial", "title": "RAP app on the BTP trial",
     "brief": "An expense-claim app with a CDS data model, RAP behavior (create, update, approve action) and a Fiori elements preview."},
]
S.append({"n": 9, "title": "Projects", "time": "4-6 weeks", "milestone": "SAP FICO Consultant (associate), ABAP Developer",
          "note": "A project ticks only when you add its document or code link and a demo video or screenshots link.",
          "demoLabel": "Demo video or screenshots link", "projects": projects,
          "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
          "tips": {"pro": ["FICO track: do the first two projects deeply. ABAP track: do the last two deeply.",
                           "Explain each step with screenshots and the accounting entry or code behind it."],
                   "avoid": ["Screenshots from a client system with real data.", "Copied documents you can't explain."],
                   "edge": ["A short video explaining the P2P cycle in your own words", "Linking your RAP app to a CDS view from project 3"]},
          "resources": [TUT, LEARN], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "2 weeks",
          "framework": "Business need -> Process -> Configuration or code -> Integration -> Testing -> Go-live",
          "groups": [{"label": "Rounds", "topics": [{"id": f"s10-{sl(t)}", "title": t} for t in [
              "Business process and accounting basics", "FI and CO configuration (FICO track)",
              "ABAP coding and debugging (ABAP track)", "Integration with MM and SD",
              "Project and support scenarios", "Explaining your own projects"]]}],
          "tips": {"pro": ["Explain every answer from the business need first, then the configuration or code.",
                           "Be ready to walk through P2P and O2C with the FI entry at each step."],
                   "avoid": ["Claiming project experience you don't have; say what you did in practice systems.",
                             "Answering with T-codes only, without explaining why."],
                   "edge": ["Explaining how you would debug a wrong G/L account", "Talking about S/4HANA changes like Business Partner and ACDOCA"]},
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

R = "₹"
QUIZ = {
    "s1": ("sap-biz", [
        Q("easy", "Which is the right order of the procure to pay (P2P) process?", ["Purchase requisition -> Purchase order -> Goods receipt -> Invoice -> Payment", "Invoice -> Purchase order -> Payment -> Goods receipt", "Payment -> Purchase order -> Invoice -> Goods receipt", "Goods receipt -> Purchase requisition -> Payment -> Invoice"], "Need, order, receive, bill, pay."),
        Q("easy", "Which is the right order of the order to cash (O2C) process?", ["Sales order -> Delivery -> Billing -> Customer payment", "Billing -> Sales order -> Payment -> Delivery", "Delivery -> Payment -> Sales order -> Billing", "Payment -> Billing -> Delivery -> Sales order"], "Sell, ship, bill, collect."),
        Q("easy", f"A company pays office rent of {R}50,000 by bank transfer. Which entry is right?", ["Debit Rent expense, credit Bank", "Debit Bank, credit Rent expense", "Debit Rent expense, credit Capital", "Debit Capital, credit Bank"], "Expenses are debited; the asset (bank) going down is credited."),
        Q("medium", "Which pair shows master data and transaction data correctly?", ["Vendor name, address and GSTIN is master data; a purchase order is transaction data", "A purchase order is master data; a vendor is transaction data", "Both are master data", "Both are transaction data"], "Master data is reused by many transactions."),
        Q("medium", "A Pune company sells goods to a buyer in Bengaluru. Which GST applies?", ["IGST", "CGST and SGST", "Only CGST", "No GST"], "Sales between states attract IGST."),
        Q("medium", "A Chennai company sells goods to a buyer in Coimbatore. Which GST applies?", ["CGST and SGST", "IGST", "Only IGST and cess", "No GST"], "Sales within a state are split into CGST and SGST."),
        Q("easy", "Record to report (R2R) covers…", ["recording transactions, closing the books and producing financial statements", "only hiring staff", "only shipping goods", "only buying raw material"], "It is the core of FI work."),
        Q("medium", f"An invoice total is {R}1,18,000 including 18% GST. What is the taxable value?", [f"{R}1,00,000", f"{R}96,760", f"{R}1,18,000", f"{R}82,000"], "1,18,000 / 1.18 = 1,00,000; GST is 18,000."),
        Q("hard", "Why do companies move from separate tools to an ERP like SAP?", ["One shared system, so a goods receipt updates stock and accounts at the same time", "ERP needs no configuration", "ERP removes the need for accountants", "Separate tools are always illegal"], "Integration removes double entry and mismatches."),
        Q("hard", f"In a month a company paid {R}18,000 GST on purchases (eligible input tax credit) and collected {R}27,000 GST on sales. Net GST to pay in cash, ignoring other rules?", [f"{R}9,000", f"{R}45,000", f"{R}27,000", f"{R}18,000"], "Output tax minus input tax credit: 27,000 - 18,000."),
    ], ["Draw the P2P and O2C flows and write which department owns each step in a mid-size Indian manufacturing company.",
        "Pass journal entries for 10 sample transactions of a trading firm, including GST on purchases and sales."]),
    "s2": ("sap-nav", [
        Q("easy", "A transaction code (T-code) in SAP is…", ["a short code that opens a screen directly, like VA01", "a password", "a database table", "a type of invoice"], "Type it in the command field of SAP GUI."),
        Q("easy", "The SAP Fiori launchpad is…", ["the browser-based home page with tiles for SAP apps", "a printer setting", "an ABAP keyword", "a type of company code"], "Fiori is the modern SAP user experience."),
        Q("medium", "In S/4HANA, customers and vendors are maintained as…", ["Business Partners (transaction BP)", "separate tables only through SE11", "Excel uploads only", "materials"], "BP replaced separate customer and vendor master screens."),
        Q("easy", "A standard SAP system landscape moves changes in which order?", ["DEV -> QAS -> PRD", "PRD -> QAS -> DEV", "QAS -> PRD -> DEV", "DEV -> PRD -> QAS"], "Changes travel in transport requests."),
        Q("medium", "Which organisational unit is a legal entity that produces its own balance sheet?", ["Company code", "Plant", "Storage location", "Sales organisation"], "Financial statements are drawn at company code level."),
        Q("medium", "In SAP, a plant is…", ["a place where goods are produced or stocked, like a factory or depot", "a G/L account", "a user role", "a report"], "Stock and production are managed by plant."),
        Q("medium", "The Universal Journal (table ACDOCA) in S/4HANA…", ["stores FI and CO line items together in one table", "stores only HR data", "is a printer queue", "replaced the Fiori launchpad"], "One source of truth for finance."),
        Q("easy", "S/4HANA runs on which database?", ["SAP HANA", "Microsoft Access", "Any spreadsheet", "SQLite"], "S/4HANA is built for the in-memory HANA database."),
        Q("hard", "In SAP, 'clean core' means…", ["keep standard SAP unmodified and build extensions with released APIs and extension points", "delete old data every year", "use only one module", "never use Fiori"], "It makes upgrades faster and safer."),
        Q("hard", "Two clients (for example 100 and 200) exist in the same SAP system. Which is true?", ["They share repository objects like ABAP programs but keep separate business data", "They share all business data", "They cannot run the same programs", "They must be on different databases"], "Client-dependent data is separate; cross-client objects are shared."),
    ], ["Make a one-page sheet of 20 common T-codes across FI, MM, SD and ABAP, with one line on what each does.",
        "Draw the organisational structure of a made-up company with 2 company codes, 3 plants and 2 sales organisations."]),
    "s3": ("sap-fi", [
        Q("easy", "Fiscal year variant V3, common in India, runs…", ["April to March, with 12 periods plus 4 special periods", "January to December with 12 periods", "July to June", "April to March with no special periods"], "Special periods are for year-end adjustments."),
        Q("easy", "Which T-code posts a vendor invoice directly in FI?", ["FB60", "FB70", "ME21N", "VA01"], "FB70 is the customer invoice; ME21N creates a purchase order."),
        Q("medium", "Posting keys 40 and 50 mean…", ["40 = debit to a G/L account, 50 = credit to a G/L account", "40 = vendor invoice, 50 = customer invoice", "40 = asset, 50 = material", "they are document numbers"], "Posting keys decide debit or credit and account type."),
        Q("medium", "Transaction OB52 is used to…", ["open and close posting periods", "create a vendor", "print a cheque", "run dunning"], "Closing periods stops postings into finished months."),
        Q("easy", "The automatic payment program (F110)…", ["selects due vendor invoices and creates payments in one run", "creates sales orders", "posts depreciation", "creates G/L accounts"], "It picks items by due date and payment method."),
        Q("medium", "A field status group controls…", ["which fields are required, optional or hidden when posting to a G/L account", "user passwords", "the printer", "exchange rates"], "Example: cost center required for expense accounts."),
        Q("easy", "Dunning in SAP means…", ["sending payment reminders to customers with overdue invoices", "paying vendors", "closing the year", "creating a material"], "Dunning levels get stricter over time."),
        Q("medium", "An asset under construction (AuC) is used for…", ["collecting costs while an asset is being built, then settling to the final asset", "selling old assets", "renting a building", "posting salaries"], "Example: a new factory shed being built."),
        Q("hard", "Vendor invoices post to a reconciliation account in the G/L. Which is true?", ["It updates automatically from AP postings and cannot be posted to directly", "You post to it manually every day", "It is only for customers", "It is a bank account"], "It keeps the sub-ledger and G/L in agreement."),
        Q("hard", f"A USD 1,000 vendor invoice was posted at {R}83 per USD. At month-end the rate is {R}85. Foreign currency valuation shows…", [f"an unrealised loss of {R}2,000", f"an unrealised gain of {R}2,000", "no effect", f"a loss of {R}85,000"], "The liability rose from 83,000 to 85,000."),
    ], ["In a practice system or SAP Learning simulation, set up (or document) a company code: fiscal year variant, posting period variant, chart of accounts and 5 G/L accounts.",
        "Post a vendor invoice with GST, pay it, and write down the accounting entry of each step."]),
    "s4": ("sap-co", [
        Q("easy", "A cost center is…", ["a part of the company where costs happen, like HR or the canteen", "a customer", "a bank account", "a material"], "Costs are planned and tracked by cost center."),
        Q("easy", "A profit center is used to…", ["measure profit for a part of the business, like a product line or region", "store passwords", "pay vendors", "print invoices"], "Profit centers show both revenue and cost."),
        Q("medium", "An internal order is used for…", ["collecting costs of a short task or event, like a trade fair, and then settling them", "buying raw material", "hiring staff", "creating users"], "It is settled to a cost center, asset or other receiver."),
        Q("medium", "In S/4HANA, cost elements are…", ["G/L accounts with a cost element category", "separate master data in a different module", "materials", "vendors"], "There is no separate cost element master any more."),
        Q("medium", "At goods receipt for a purchase order (MIGO), the usual entry is…", ["Debit inventory (BSX), credit GR/IR clearing (WRX)", "Debit vendor, credit bank", "Debit GR/IR, credit vendor", "Debit sales, credit customer"], "MIRO later clears GR/IR against the vendor."),
        Q("easy", "Transaction OBYC is used for…", ["automatic account determination between MM and FI", "creating sales orders", "posting payroll", "printing reports"], "It maps transaction keys like BSX and WRX to G/L accounts."),
        Q("medium", "Revenue account determination for SD billing is set up in…", ["VKOA", "OB52", "FS00", "SE38"], "It finds the revenue G/L account for billing documents."),
        Q("easy", "An assessment cycle in CO is used to…", ["share common costs like rent from one cost center to others using a key such as floor area", "pay vendors", "post GST", "create materials"], "Allocations show the true cost of each department."),
        Q("hard", "The GR/IR clearing account has a balance at month-end. The most likely reason is…", ["goods were received but not invoiced yet, or invoiced but not received", "the bank is closed", "the company code is wrong", "GST was not paid"], "Analyse and explain the open items every month."),
        Q("hard", "Margin analysis (CO-PA) in S/4HANA mainly answers…", ["which customers, products or regions are most profitable", "who is on leave", "which T-code is fastest", "how many users are logged in"], "It breaks profit down by market segments."),
    ], ["Create (or document) 5 cost centers in a standard hierarchy for a made-up company and plan their monthly costs.",
        "Walk through a P2P cycle and record the FI document at goods receipt and at invoice verification, with the account keys used."]),
    "s5": ("sap-abap", [
        Q("easy", "Transaction SE11 is the…", ["ABAP Dictionary, for tables, data elements and domains", "sales order screen", "payment run", "user creation screen"], "Database objects are defined here."),
        Q("easy", "After a READ TABLE statement finds a row, sy-subrc is…", ["0", "4", "8", "1"], "0 means success; 4 means not found."),
        Q("medium", "What does this ABAP code print?", ["3", "16", "8", "1"], "lines( ) returns the number of rows.", code="DATA lt_nums TYPE STANDARD TABLE OF i WITH EMPTY KEY.\nlt_nums = VALUE #( ( 5 ) ( 3 ) ( 8 ) ).\nDATA(lv_count) = lines( lt_nums ).\nWRITE lv_count.", lang="abap"),
        Q("medium", "Domain vs data element:", ["a domain defines the technical type and allowed values; a data element adds meaning and field labels", "they are the same", "a data element stores rows", "a domain is a program"], "Many data elements can share one domain."),
        Q("hard", "A SELECT uses FOR ALL ENTRIES IN lt_keys, and lt_keys is empty. What happens?", ["All rows of the database table are selected, so check the table is not empty first", "No rows are selected", "A short dump always happens", "Only the first row is selected"], "A classic, costly bug in production."),
        Q("easy", "An internal table in ABAP is…", ["a table in program memory used to process many rows", "a database table", "a printer", "a Fiori tile"], "Fill it with SELECT, process it with LOOP."),
        Q("medium", "What does this ABAP code print?", ["Welcome to Hyderabad!", "Welcome to { lv_city }!", "Hyderabad", "Error"], "String templates replace { } with the value.", code="DATA(lv_city) = `Hyderabad`.\nDATA(lv_msg) = |Welcome to { lv_city }!|.\nWRITE lv_msg.", lang="abap"),
        Q("easy", "A breakpoint is used to…", ["stop a program at a line so you can check variable values in the debugger", "delete a program", "speed up a program", "transport a program"], "Debugging is a daily ABAP skill."),
        Q("hard", "Why avoid a SELECT inside a LOOP?", ["Every loop pass goes to the database; read once into an internal table or use a JOIN", "SELECT is not allowed in loops", "It changes the data", "It only works in Fiori"], "Database round trips are the usual cause of slow reports."),
        Q("medium", "Which internal table type gives the fastest read by a unique key?", ["Hashed table", "Standard table read without a key", "A string", "A structure"], "Hashed tables use a hash, so access time does not grow with size."),
    ], ["Write a report on the flight demo tables (SCARR, SFLIGHT) with a selection screen for airline, reading data with one SELECT into an internal table.",
        "Debug your report: set a breakpoint, watch the internal table fill, and change a variable's value in the debugger."]),
    "s6": ("sap-adv", [
        Q("easy", "ALV in ABAP is…", ["a standard grid for report output with sorting, filters, totals and export", "a database", "a payment method", "a type of IDoc"], "Most custom reports use ALV."),
        Q("easy", "A BAPI is…", ["a standard, remote-enabled SAP function to create or read business objects, like a sales order", "a printer", "a user role", "a table"], "BAPIs are the stable way to post data from code."),
        Q("medium", "BAdIs are used to…", ["add custom logic at official hooks without changing SAP standard code", "delete standard code", "create users", "close periods"], "Find the BAdI first, then implement it."),
        Q("medium", "An IDoc is…", ["a standard data container to exchange documents like orders and invoices between systems", "a Fiori app", "an ABAP keyword for loops", "a cost center"], "IDocs travel through ALE or middleware."),
        Q("medium", "A transport request…", ["carries changed objects from DEV to QAS and PRD", "is a sales delivery", "is a type of vendor", "prints forms"], "Release it only when the change is complete and tested."),
        Q("easy", "SmartForms and Adobe Forms are used for…", ["printing documents like invoices and purchase orders", "storing passwords", "creating G/L accounts", "running payroll"], "Forms get data from a driver program."),
        Q("medium", "RFC lets…", ["one system call a function module in another system", "users reset passwords", "Fiori change colours", "a plant store stock"], "BAPIs are remote-enabled function modules."),
        Q("easy", "The ABAP Test Cockpit (ATC)…", ["runs static checks for performance, security and errors", "pays vendors", "prints labels", "creates clients"], "Many projects block transports with ATC errors."),
        Q("hard", "After calling a BAPI that creates a document, why call BAPI_TRANSACTION_COMMIT?", ["BAPIs do not commit by themselves; without a commit nothing is saved", "It deletes the document", "It prints the document", "It is only for HR"], "Check the RETURN table for errors before committing."),
        Q("hard", "Batch input (BDC) is used mainly to…", ["upload legacy data by replaying screen steps when no BAPI fits", "build Fiori apps", "design forms", "create CDS views"], "It is older and slower than BAPIs or APIs."),
    ], ["Build an ALV report on the flight demo tables with a calculated column for free seats and totals per airline.",
        "Find a BAPI for creating a sales order in SE37 or the SAP Business Accelerator Hub, and write a short note on its inputs, outputs and RETURN table."]),
    "s7": ("sap-rap", [
        Q("easy", "A CDS view is…", ["a data model defined in ABAP that runs on the database, with joins, associations and calculations", "a printer setting", "a T-code", "a user"], "CDS is the base of the S/4HANA data model."),
        Q("medium", "CDS annotations are used to…", ["add metadata like labels, UI layout and access control", "delete tables", "post invoices", "create clients"], "Fiori elements reads UI annotations."),
        Q("medium", "AMDP lets you…", ["write SQLScript database procedures inside an ABAP class method", "draw forms", "create vendors", "send IDocs"], "Use it when CDS alone cannot express the logic."),
        Q("easy", "RAP stands for…", ["ABAP RESTful Application Programming Model", "Rapid ABAP Printing", "Remote Access Protocol", "Report and Planning"], "It is SAP's model for new transactional apps."),
        Q("medium", "In RAP, the behavior definition says…", ["which operations (create, update, delete, actions) a business object supports", "the colours of the app", "the database size", "who gets paid"], "The behavior implementation holds the ABAP logic."),
        Q("easy", "OData is…", ["a REST-based protocol Fiori apps use to read and change SAP data", "a database table", "a printer", "a GST return"], "RAP services are exposed as OData."),
        Q("medium", "Fiori elements…", ["generates standard screens like a list report and object page from annotations", "is a paid add-on only", "replaces the database", "is an ABAP keyword"], "Less UI code, consistent design."),
        Q("easy", "SAPUI5 is…", ["SAP's JavaScript UI framework for Fiori apps", "a database", "an IDoc type", "a cost center"], "Fiori elements apps run on SAPUI5."),
        Q("hard", "A key rule of ABAP Cloud development is…", ["use only released APIs and objects, so upgrades do not break your code", "modify SAP standard freely", "write only SELECT in loops", "avoid CDS views"], "This supports the clean core idea."),
        Q("hard", "In RAP, a service binding…", ["publishes a service definition as an OData V2 or V4 service", "creates a transport", "deletes a CDS view", "prints a form"], "The service definition lists which entities are exposed."),
    ], ["In the free SAP BTP ABAP environment trial, build a CDS view entity with an association and preview its data.",
        "Follow an SAP Developers tutorial to build a small RAP app with a Fiori elements preview, then add one custom action."]),
    "s8": ("sap-proj", [
        Q("easy", "What is the order of the SAP Activate phases?", ["Discover, Prepare, Explore, Realize, Deploy, Run", "Prepare, Run, Explore, Deploy, Realize, Discover", "Realize, Discover, Run, Prepare, Explore, Deploy", "Run, Deploy, Realize, Explore, Prepare, Discover"], "Explore is where fit-to-standard happens."),
        Q("medium", "A fit-to-standard workshop…", ["shows business users standard SAP processes and records the gaps", "is a gym session", "only tests ABAP", "is a go-live party"], "Gaps become configuration, extensions or process changes."),
        Q("easy", "UAT means…", ["business users test real scenarios before go-live", "developers test one function", "the system upgrades itself", "users get admin rights"], "Sign-off from UAT is needed for go-live."),
        Q("medium", "A functional specification is written by…", ["the functional consultant, to explain to the ABAP developer what to build and why", "the end user only", "the database", "the auditor"], "Good specs include test cases."),
        Q("medium", "A cutover plan is…", ["a step-by-step plan of tasks, owners and timings to move from the old system to SAP at go-live", "a list of T-codes", "a CDS view", "a salary slip"], "It includes data loads, checks and sign-offs."),
        Q("easy", "In a support project, a P1 ticket usually means…", ["a critical issue, like users unable to post invoices", "a small spelling change", "a training request", "a new report idea"], "P1 tickets have the shortest response time."),
        Q("medium", "The Migration Cockpit is used to…", ["load data like vendors, customers and open balances into S/4HANA", "create users", "draw forms", "close periods"], "Templates are filled, validated and loaded."),
        Q("easy", "Transaction PFCG is used to…", ["build authorization roles", "post invoices", "create materials", "print reports"], "Roles give users exactly the access they need."),
        Q("hard", "Why are many companies running ECC to S/4HANA conversion projects now?", ["SAP's mainstream maintenance for ECC ends at the end of 2027", "ECC stops working on 1 January every year", "S/4HANA is free", "GST law requires S/4HANA"], "Extended maintenance is available at extra cost until 2030."),
        Q("hard", "A user reports a wrong G/L account on goods receipts in production. The right first step is…", ["reproduce it in QAS, check movement type and OBYC settings, fix in DEV and transport", "change configuration directly in production", "ask the user to post manually forever", "delete the documents"], "Never change configuration directly in production."),
    ], ["Write a one-page functional spec for a custom report: business need, selection fields, output columns, logic and test cases.",
        "Write a cutover checklist for a small go-live: data loads, opening balances, user access, freeze period and sign-offs."]),
    "s9": ("sap-pproj", [
        Q("easy", "You can't share an SAP system in an interview. The best way to show your project is…", ["a document with steps, screenshots and accounting entries or code, plus a short demo video", "a list of T-codes", "a certificate only", "nothing"], "Show what you did and why."),
        Q("medium", "Which way of describing an SAP practice project is strongest?", ["Configured a company code with V3 fiscal year, 30 G/L accounts and GST tax codes; ran P2P end to end and explained each FI entry", "Learnt SAP FICO", "Know many T-codes", "Did an SAP course"], "Specific and easy to check."),
        Q("easy", "You have screenshots from an internship client's SAP system. Before sharing them you should…", ["not share client data; recreate the steps in a practice system", "share them as they are", "only crop the logo", "post them online"], "Client data is confidential."),
        Q("medium", "In an interview, explain a configuration you did as…", ["business need -> configuration steps -> test -> result", "a list of menu paths only", "how long it took", "the course fee"], "Structure shows you understand the why."),
        Q("hard", "The interviewer asks about an error you hit. The best answer…", ["describes the error message, how you found the cause (like missing account determination) and the fix", "says you never had errors", "blames the system", "changes the topic"], "Real problem solving is what they look for."),
    ], []),
}


def main():
    topics = sum(len(g["topics"]) for s in S for g in s["groups"])
    ids = [t["id"] for s in S for g in s["groups"] for t in g["topics"]]
    assert len(ids) == len(set(ids)), "duplicate topic ids"
    road = {
        "id": RID, "title": "SAP Consultant (ABAP / FICO)",
        "line": f"Set up and build on SAP for finance and business processes: ERP basics, S/4HANA, FI, CO, ABAP, CDS, RAP, Fiori and project work. 10 steps, {topics} topics, practice questions in every step.",
        "motto": "Learn the business process first. SAP is how the business runs it.",
        "levels": [
            {"id": "fresher", "label": "Fresher", "who": "Commerce, MBA (finance) or engineering graduate", "time": "6-8 months"},
            {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already works in accounts or as a developer", "time": "4-5 months", "quick": ["s1"]},
            {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already an SAP end user or support consultant", "time": "2-3 months", "known": ["s1", "s2"]},
        ],
        "freshersTip": "Tip for freshers: few companies hire SAP consultants straight from college, but large IT service companies hire freshers and train them in SAP. Also apply for SAP Support Trainee, ABAP Trainee and SAP end-user roles in accounts or stores. Commerce graduates usually start in FICO, engineering graduates in ABAP.",
        "practice": {"questions": 10, "minutes": 10, "ready": True},
        "finish": ["Explain P2P, O2C and R2R with the accounting entries", "Find your way in SAP GUI, Fiori and S/4HANA",
                   "Configure core FI and CO settings", "Write ABAP reports, ALV and enhancements",
                   "Build CDS views and RAP apps for Fiori", "Work in SAP projects: specs, testing, cutover and support"],
        "steps": S,
    }
    with open(os.path.join(CONTENT, "roadmaps", f"{RID}.json"), "w") as f:
        json.dump(road, f, indent=2, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(CONTENT, "quizzes", f"{RID}.json"), "w") as f:
        json.dump(build_quiz(QUIZ), f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(RID, "topics", topics)


if __name__ == "__main__":
    main()
