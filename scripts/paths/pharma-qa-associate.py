#!/usr/bin/env python3
"""Pharma QA / QC Associate: writes the roadmap and quiz JSON.

python3 scripts/paths/pharma-qa-associate.py            write both files
python3 scripts/paths/pharma-qa-associate.py --verify   also check every number question by running it
"""

import json
import re
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "pharma-qa-associate"
TITLE = "Pharma QA / QC Associate"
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


def tips(pro, avoid, edge):
    return {"pro": pro, "avoid": avoid, "edge": edge}


NM7 = [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
       nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")]


def projects_step(time, milestone, projects, tp, resources):
    return {"n": 9, "title": "Projects", "time": time, "milestone": milestone,
            "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
            "projects": projects, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
            "tips": tp, "resources": resources, "id": "s9"}


def interview_step(time, framework, rounds, tp):
    return {"n": 10, "title": "Interview preparation on Nm7", "time": time, "framework": framework,
            "groups": groups(10, [("Rounds", rounds)]), "tips": tp, "resources": NM7, "id": "s10", "milestone": "", "note": ""}


def proj(title, brief):
    return {"id": f"s9-{sl(title)}", "title": title, "brief": brief}


# Q(level, question, correct, [3 wrong], why, chk=None)
# chk: a Python expression that must equal the first number in the correct option.
LV = {"e": "easy", "m": "medium", "h": "hard"}
SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, chk=None, code=""):
    q = q.replace("...", "…")
    return dict(level=LV[level], q=q, correct=correct, wrong=wrong, why=why, chk=chk, code=code)


QS = {}


# ---------------------------------------------------------------- roadmap
# Job skills only: quality systems, documentation and lab work. No medical advice.

CDSCO = web("CDSCO (Central Drugs Standard Control Organisation)", "https://cdsco.gov.in/")
ICHQ = web("ICH quality guidelines (Q1 to Q14)", "https://www.ich.org/page/quality-guidelines")
IPC = web("Indian Pharmacopoeia Commission", "https://ipc.gov.in/")
FDA = web("US FDA guidance documents for drugs", "https://www.fda.gov/drugs/guidance-compliance-regulatory-information/guidances-drugs")
PART11 = web("21 CFR Part 11: electronic records and signatures (eCFR)", "https://www.ecfr.gov/current/title-21/chapter-I/subchapter-A/part-11")
EUGMP = web("EudraLex Volume 4: EU GMP guidelines", "https://health.ec.europa.eu/medicinal-products/eudralex/eudralex-volume-4_en")
PG = web("Pharmaguideline (SOPs, GMP and QC articles)", "https://www.pharmaguideline.com/")
SP = yt("Solution Pharmacy", "SolutionPharmacy", "Hindi")
KHAN = yt("Khan Academy", "khanacademy")

S = []
S.append(step(1, "Pharma industry and GMP basics", "2 weeks",
    [("Core", ["How a medicine is made: API to finished dosage form", "QA and QC: the difference", "Dosage forms: tablets, capsules, injections, liquids",
               "GMP and why it matters", "Schedule M (Indian GMP)", "CDSCO and state drug regulators", "Personal hygiene and gowning"]),
     ("Advanced", ["WHO-GMP, US FDA and EU GMP", "ICH guidelines overview", "Pharmacopoeias: IP, BP and USP", "Pharma jobs in India: formulation, API, CRO",
                   "Quality culture"])],
    tips(["Learn the flow of one tablet batch, from raw material receipt to dispatch, and who checks what at each step.",
          "Read one real SOP every day and note why each step exists."],
         ["Thinking QA is only paperwork; every record protects a patient.", "Skipping gowning steps when no one is watching."],
         ["Explaining GMP to a new operator in five minutes", "Spotting a GMP gap during a plant walk"]),
    [CDSCO, ICHQ, IPC, PG, SP],
    note="Pharma QA and QC jobs reward people who are careful, honest with data, patient with procedures and good at writing things down."))
S.append(step(2, "Good documentation practice and data integrity", "2 weeks",
    [("Core", ["GDP rules", "ALCOA+ principles", "SOPs: writing, review and training", "Batch manufacturing record (BMR)", "Logbooks",
               "Correcting an entry the right way", "Document control and versions"]),
     ("Advanced", ["Electronic records and 21 CFR Part 11", "Audit trails in instruments", "Data integrity findings in inspections", "Archival and retention",
                   "Good practice in LIMS and ERP"])],
    tips(["Write entries at the time you do the work, in ink, with your sign and date.", "If you did not write it down, treat it as not done."],
         ["Back-dating, using correction fluid or writing on scrap paper first.", "Sharing instrument passwords or logins."],
         ["An SOP so clear a new joiner follows it with no questions", "Reviewing an audit trail and finding the change that mattered"]),
    [PART11, FDA, PG]))
S.append(step(3, "QC laboratory basics", "2-3 weeks",
    [("Core", ["Lab safety", "Analytical balance and weighing", "Volumetric glassware", "pH meter", "Preparing solutions and dilutions",
               "Reference and working standards", "Raw material testing"]),
     ("Advanced", ["Karl Fischer water content", "UV-visible spectroscopy", "Titration", "Specifications and certificate of analysis", "Sampling of materials"])],
    tips(["Check the balance and pH meter calibration status before every use.", "Label every solution with name, concentration, date, expiry and your initials."],
         ["Returning unused reagent to the stock bottle.", "Using a standard after its expiry or without its certificate."],
         ["Getting the same result as a senior analyst on a shared sample", "Writing a clear lab notebook page anyone can repeat"]),
    [IPC, KHAN, PG, SP],
    milestone="QC Trainee, QC Chemist (fresher)"))
S.append(step(4, "Instrumental analysis: HPLC, GC and dissolution", "2-3 weeks",
    [("Core", ["How HPLC works", "Mobile phase and columns", "System suitability", "Retention time and peak area", "Assay calculation", "Dissolution test",
               "Disintegration, hardness and friability"]),
     ("Advanced", ["Related substances and impurities", "GC and residual solvents", "FTIR identification", "Column care", "Instrument calibration"])],
    tips(["Run system suitability first; if it fails, stop and investigate before any sample.", "Work out every result by hand once, then check the software agrees."],
         ["Re-integrating peaks without a reason recorded in the audit trail.", "Running samples on an instrument that is out of calibration."],
         ["Finding why a peak is tailing", "An assay sheet that shows every step of the calculation"]),
    [IPC, ICHQ, KHAN, PG]))
S.append(step(5, "Quality management systems", "2-3 weeks",
    [("Core", ["Deviations", "CAPA (corrective and preventive action)", "Change control", "OOS investigations", "OOT results", "Market complaints",
               "Root cause analysis tools"]),
     ("Advanced", ["Quality risk management (ICH Q9)", "Product recalls", "Annual product quality review (APQR)", "Vendor qualification", "Quality metrics"])],
    tips(["Write deviations as facts: what, when, where, who found it and what was done at once.", "Check that every CAPA actually worked before you close it."],
         ["Calling every root cause 'human error' without asking why the error was possible.", "Retesting an OOS sample until it passes."],
         ["A CAPA that stops a repeat deviation", "An APQR trend that catches a problem early"]),
    [ICHQ, FDA, EUGMP, PG],
    milestone="QA Officer, IPQA Officer"))
S.append(step(6, "Validation and qualification", "2 weeks",
    [("Core", ["Validation master plan", "Equipment qualification: DQ, IQ, OQ, PQ", "Process validation", "Cleaning validation", "Analytical method validation",
               "Calibration programme", "Requalification"]),
     ("Advanced", ["Computer system validation", "HVAC and cleanroom qualification", "Water system validation", "Method transfer", "Continued process verification"])],
    tips(["Write acceptance criteria in the protocol before you run anything.", "Keep a calendar of calibration and requalification due dates."],
         ["Changing acceptance criteria after seeing the results.", "Using equipment whose qualification has lapsed."],
         ["A cleaning validation report that answers the auditor's first question", "A method validation summary on one page"]),
    [ICHQ, FDA, EUGMP, PG]))
S.append(step(7, "Manufacturing QA, microbiology and stability", "2 weeks",
    [("Core", ["Line clearance", "In-process checks (IPQA)", "Batch record review", "Batch release", "Cleanroom grades", "Environmental monitoring",
               "Stability studies (ICH Q1A)"]),
     ("Advanced", ["Sterility and bacterial endotoxin tests", "AQL sampling", "Packaging and label checks", "Purified water and water for injection",
                   "Shelf life and storage conditions"])],
    tips(["Do line clearance with a checklist and sign only after you have seen every point yourself.", "Review the batch record page by page, not just the signatures."],
         ["Releasing a batch with an open deviation.", "Signing for a check you did not witness."],
         ["Catching a wrong label before packing starts", "A stability summary that predicts shelf life clearly"]),
    [ICHQ, EUGMP, CDSCO, PG, SP]))
S.append(step(8, "Audits, inspections and reporting", "1-2 weeks",
    [("Core", ["Self-inspection (internal audit)", "Regulatory inspections", "Audit observations and responses", "Training records", "Quality trend reports",
               "Working with production and regulatory teams", "Inspection readiness"]),
     ("Advanced", ["US FDA Form 483 and warning letters", "Supplier audits", "Regulatory filings awareness: DMF and CTD", "Pharmacovigilance awareness",
                   "Continuous improvement"])],
    tips(["Answer auditors with facts and records; if you do not know, say you will find out.", "Read public FDA warning letters to learn common GMP failures."],
         ["Guessing or arguing during an inspection.", "Fixing records during an audit."],
         ["An audit response with root cause, CAPA and proof for each point", "A monthly quality report management actually reads"]),
    [FDA, CDSCO, EUGMP, PG],
    milestone="QA Executive, QC Executive"))

PROJECTS = [
    proj("SOP and logbook set",
         "Write an SOP for operating and calibrating an analytical balance, with a logbook format, a training record and a filled sample page that follows GDP."),
    proj("Deviation and CAPA case study",
         "Take a made-up deviation (for example a tablet weight going out of limits), write the deviation report, a 5 Whys and fishbone, the CAPA plan and how you would check it worked."),
    proj("HPLC assay and system suitability sheet",
         "A spreadsheet that calculates %RSD, tailing check and assay % of label claim from made-up peak areas, with every formula shown and a filled worked example."),
    proj("Stability study plan and trend report",
         "A plan for a made-up tablet under ICH Q1A conditions (time points, tests, limits) and a trend chart of made-up assay results with your conclusion."),
]
S.append(projects_step("2-3 weeks", "QA / QC Associate (fresher)", PROJECTS,
    tips(["Use made-up products and data, and say so on the first page.", "Follow GDP in your own project documents: versions, dates, sign-offs."],
         ["Copying a company's confidential SOP or data.", "Calculations with no units or steps shown."],
         ["A 2-minute video walking through your calculation sheet", "A review comment from a working QA person, fixed"]),
    [ICHQ, PG]))
S.append(interview_step("1 week", "Requirement -> What you checked -> What you found -> Action -> Record",
    ["HR and self-introduction", "GMP and GDP basics", "QC instruments and calculations", "QMS situations: deviation, OOS, CAPA",
     "Regulatory and audit awareness", "Explaining your own projects"],
    tips(["Practise explaining HPLC system suitability and one assay calculation on paper.", "Prepare a story of following a procedure under pressure."],
         ["Saying you would 'adjust' data to pass.", "Mixing up QA and QC duties."],
         ["Walking through an OOS investigation step by step", "Explaining ALCOA+ with examples from a lab"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Check that medicines meet quality rules: GMP, documentation and data integrity, QC lab and HPLC work, deviations and CAPA, validation, batch release, stability and audits. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Quality is built in, not tested in.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Pharm, M.Pharm, B.Sc or M.Sc (chemistry, microbiology, biotech) graduate", "time": "4-5 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in QC, QA, production or a pharma lab", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already handles QMS, validation or lab investigations", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for QC Chemist, IPQA Officer, Production Officer, Microbiologist and Documentation Executive roles. Pharma clusters in Hyderabad, Ahmedabad, Baddi, Visakhapatnam, Goa and Mumbai hire freshers, often through walk-in drives.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Follow GMP and good documentation practice", "Work safely in a QC lab and prepare solutions", "Run and calculate HPLC and dissolution results",
               "Write deviations, CAPAs and change controls", "Understand validation, batch release and stability", "Face audits with facts and records"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS["s1"] = ("pqabasic", [
    Q("e", "What is the main difference between QA and QC?", "QC tests samples; QA builds and oversees the quality system",
      ["QA tests every tablet by hand while QC only signs papers", "They are the same team; the name changes with the size of the company", "QC handles sales and QA handles HR"],
      "QC is testing; QA is the system around it."),
    Q("e", "GMP stands for...", "Good Manufacturing Practice", ["General Medicine Policy", "Global Marketing Plan", "Good Material Purchase"],
      "GMP is the set of rules for making medicines consistently."),
    Q("e", "In India, Schedule M of the Drugs and Cosmetics Rules covers...", "GMP requirements for manufacturers",
      ["Retail prices of every essential medicine sold in India", "Import duties", "Doctor registration"], "Schedule M is India's GMP."),
    Q("e", "API in pharma manufacturing means...", "Active pharmaceutical ingredient",
      ["Approved product invoice", "Automatic packing instrument", "Annual production index"], "The API is the ingredient that has the effect."),
    Q("m", "Which national body regulates drugs in India?", "CDSCO, headed by the DCGI", ["FSSAI, under the health ministry", "BIS, headed by its director general", "SEBI"],
      "CDSCO is the central drug regulator."),
    Q("m", "Why do workers gown before entering a clean area?", "To stop people from contaminating the product",
      ["To protect the gown from getting dirty in the clean area", "To look the same in photos", "To keep the room warm"],
      "People are a major source of contamination."),
    Q("m", "Which pharmacopoeia is published in India?", "Indian Pharmacopoeia (IP)", ["British Pharmacopoeia (BP)", "United States Pharmacopeia (USP)", "Japanese Pharmacopoeia (JP)"],
      "The Indian Pharmacopoeia Commission publishes the IP."),
    Q("m", "An operator says, 'Nobody checks this step, so I skip it.' What is the right response?", "Explain the risk, report it and follow the SOP",
      ["Skip it too, since it saves time and nobody checks it", "Ignore it", "Change the SOP yourself"],
      "Following the SOP protects the product and patients."),
    Q("h", "ICH Q7 gives GMP guidance for...", "Active pharmaceutical ingredients (APIs)", ["Clinical trials run in Indian hospitals", "Medical devices", "Food supplements"],
      "Q7 is GMP for APIs."),
    Q("h", "Which is the best example of quality culture?", "An analyst reports her own mistake at once without fear",
      ["A team that hides small errors to keep the monthly numbers looking good", "A manager who rewards speed over records", "Fixing errors after the audit"],
      "Open reporting lets problems be fixed."),
])
QS["s2"] = ("pqadoc", [
    Q("e", "ALCOA stands for...", "Attributable, Legible, Contemporaneous, Original, Accurate",
      ["Approved, Logged, Checked, Officially Archived", "Accurate, Lawful, Complete, Organised, Available", "Audited, Labelled, Coded, Owned, Assigned"],
      "ALCOA describes trustworthy data."),
    Q("e", "'Contemporaneous' in ALCOA means the record is made...", "At the time the work is done", ["At the end of the week", "Before the work starts", "When the shift ends and all the readings are collected together"],
      "Write it as you do it."),
    Q("e", "A BMR is...", "A batch manufacturing record of how one batch was made",
      ["A bill sent to customers after every batch is shipped out", "A balance maintenance report", "A buyer's monthly request"], "It is the history of a batch."),
    Q("e", "What is an audit trail in an HPLC software?", "A secure log of who did what and when",
      ["A list of auditors who visited the plant this year", "The path an auditor walks", "A chart of peak areas"], "Audit trails protect data integrity."),
    Q("m", "You wrote a wrong value in a logbook. What is the correct way to fix it?", "Strike it with one line, write the right value, sign, date and give a reason",
      ["Use correction fluid, then write the right value and sign beside it", "Tear out the page and rewrite it neatly", "Overwrite the number"], "The original must stay readable."),
    Q("m", "A colleague asks to use your HPLC login to save time. What should you do?", "Refuse; every user must use their own login",
      ["Share it just for today, since the colleague is trusted", "Write it on the instrument", "Share and change it later"],
      "Shared logins break attributability."),
    Q("m", "Which document controls how a task is done step by step?", "SOP", ["COA", "PO", "GRN"], "SOPs are the controlled instructions."),
    Q("m", "21 CFR Part 11 is about...", "Electronic records and electronic signatures", ["Price control of drugs", "Hiring and training rules for pharma staff", "Drug import duties"],
      "It is a US FDA regulation."),
    Q("h", "Which practice is a data integrity problem?", "Running trial injections and deleting them before the official run",
      ["Recording the balance reading straight into the logbook as soon as it is read", "Signing after doing the work", "Reviewing audit trails"],
      "Unreported trial runs hide results."),
    Q("h", "An SOP goes from version 03 to 04. What must happen before people use version 04?", "Approval, training and withdrawal of version 03",
      ["Nothing; staff can use either version as they like", "Only printing it", "Only emailing it"], "Controlled documents need approval and training."),
])
QS["s3"] = ("pqalab", [
    Q("e", "Before using an analytical balance, you should check...", "That it is level, clean and its calibration check passed",
      ["Only that the display switches on and shows zero before weighing", "The brand name", "That it is near the window"], "Balances need daily checks."),
    Q("e", "A working standard is...", "A standard qualified against a primary reference standard",
      ["Any chemical from the store shelf that looks pure and is within expiry", "A lab SOP", "A type of glassware"], "Working standards trace back to primary standards."),
    Q("e", "A certificate of analysis (CoA) shows...", "Test results of a batch against its specification",
      ["The price of the batch and the payment terms agreed", "The supplier's staff list", "Shipping times"], "The CoA proves the batch met specs."),
    Q("e", "What is Karl Fischer titration used for?", "Measuring water content", ["Measuring tablet hardness", "Counting microbes", "Checking label colour"],
      "KF is the standard method for water content."),
    Q("m", "You dilute 10 mL of a 1,000 ppm solution to 100 mL. What is the new concentration?", "100 ppm", ["10 ppm", "1,000 ppm", "10,000 ppm"],
      "C2 = C1 x V1 / V2 = 1,000 x 10 / 100.", chk="F(1000 * 10, 100)"),
    Q("m", "In a KF test, 2.5 mL of reagent (factor 5 mg water per mL) is used for a 500 mg sample. What is the water content?", "2.5%",
      ["5%", "1.25%", "0.5%"], "2.5 x 5 = 12.5 mg water; 12.5 / 500 = 2.5%.", chk="F(25, 10) * 5 / 500 * 100"),
    Q("m", "Unused reagent is left in a beaker. What should you do?", "Dispose of it as per the SOP; never pour it back",
      ["Pour it back into the stock bottle so nothing is wasted", "Leave it for tomorrow", "Give it to a colleague"],
      "Returning it can contaminate the stock."),
    Q("m", "How many grams of a substance do you need for 250 mL of a 0.4% w/v solution?", "1 g", ["0.4 g", "2.5 g", "10 g"],
      "0.4 g per 100 mL x 2.5 = 1 g.", chk="F(4, 10) * 250 / 100"),
    Q("h", "A titration uses 18.6 mL of 0.1 N titrant. Each mL of 0.1 N titrant is equivalent to 20 mg of the drug. The sample weighed 400 mg. What is the % content?", "93%",
      ["37.2%", "46.5%", "18.6%"], "18.6 x 20 = 372 mg; 372 / 400 = 93%.", chk="F(186, 10) * 20 / 400 * 100"),
    Q("h", "A pH meter's calibration check with a pH 7.00 buffer reads 7.25, outside the limit. What should you do?", "Stop, label it, recalibrate or report it before use",
      ["Use it and subtract 0.25 from every reading you take today", "Ignore it", "Use a different buffer"], "Out-of-limit instruments must not be used."),
])
QS["s4"] = ("pqahplc", [
    Q("e", "In HPLC, the retention time is...", "The time a compound takes to come out of the column",
      ["The time the analyst spends preparing the sample and mobile phase", "The column's expiry date", "The run's start time"],
      "Retention time helps identify a compound."),
    Q("e", "What does peak area in a chromatogram relate to?", "The amount of the compound", ["The colour of the compound", "The column length", "The flow direction"],
      "Area is used to calculate quantity."),
    Q("e", "System suitability is checked...", "Before samples, to show the system works well enough",
      ["After the batch is released, as the last step before closing the file", "Only once a year", "Only during audits"], "No passing system suitability, no results."),
    Q("e", "A dissolution test measures...", "How much drug dissolves from a tablet over time",
      ["How hard the tablet is when pressed between two plates", "The tablet's colour", "The tablet's weight"], "It predicts drug release."),
    Q("m", "Standard area is 2,50,000 for a 100 mcg/mL standard. The sample, prepared at a nominal 100 mcg/mL, gives 2,45,000. What is the assay?", "98.0%",
      ["102.0%", "97.5%", "95.0%"], "2,45,000 / 2,50,000 x 100 = 98.0%.", chk="F(245000, 250000) * 100"),
    Q("m", "Five standard injections give areas 1000, 1010, 990, 1005 and 995. What is the %RSD (sample standard deviation)?", "0.79%",
      ["0.71%", "1.00%", "7.91%"], "Mean 1,000; SD = 7.91; 7.91 / 1,000 = 0.79%.",
      chk="F((sum((a - 1000) ** 2 for a in [1000, 1010, 990, 1005, 995]) / 4) ** 0.5 / 1000 * 100)"),
    Q("m", "A peak tails badly in HPLC. Which is a likely cause to check?", "A worn column or a wrong mobile phase pH",
      ["The room's air conditioner being set a little too cold", "The analyst's handwriting", "The printer settings"], "Column and pH often cause tailing."),
    Q("m", "Friability: tablets weigh 6.50 g before and 6.47 g after tumbling. What is the weight loss?", "0.46%", ["0.03%", "3.0%", "0.30%"],
      "0.03 / 6.50 = 0.46%.", chk="F(650 - 647, 650) * 100"),
    Q("h", "In USP dissolution stage S1 with Q = 80%, each of 6 units must release at least...", "85%", ["80%", "75%", "90%"],
      "At S1 each unit must be at least Q + 5%."),
    Q("h", "GC is the usual method for which test?", "Residual solvents", ["Tablet hardness", "Disintegration time", "Particle colour"],
      "Volatile solvents are measured by gas chromatography."),
])
QS["s5"] = ("pqaqms", [
    Q("e", "A deviation is...", "Any departure from an approved procedure or specification",
      ["A planned improvement approved through change control in advance", "A new product launch", "A sales report"], "Unplanned departures must be recorded."),
    Q("e", "CAPA stands for...", "Corrective and preventive action", ["Central audit and performance assessment", "Calibration and process approval", "Cost and price analysis"],
      "CAPA fixes causes and stops repeats."),
    Q("e", "OOS stands for...", "Out of specification", ["Out of stock", "Order of shipment", "Owner of SOP"], "An OOS result fails the specification."),
    Q("e", "Change control is used to...", "Assess and approve a change before it is made",
      ["Record changes after they are made, only if an auditor asks", "Change shift timings", "Count cash"], "Changes are reviewed for impact first."),
    Q("m", "An assay result is OOS. What is the first step?", "A lab investigation to check for analytical error",
      ["Retest until a passing result comes, then report only that", "Release the batch", "Destroy the batch"], "Investigate first; never test into compliance."),
    Q("m", "What is the difference between corrective and preventive action?", "Corrective fixes a problem that happened; preventive stops a likely one",
      ["Corrective is done by QC staff; preventive is done only by production staff", "They mean the same", "Preventive is optional paperwork"],
      "Fix causes of real and potential problems."),
    Q("m", "Which root cause tool asks 'why' repeatedly?", "5 Whys", ["Pareto chart", "Gantt chart", "Control chart"], "Keep asking why until the real cause appears."),
    Q("m", "An OOT (out of trend) result is...", "Within specification but unlike the earlier trend",
      ["A result that fails the specification", "A result from another product's batch entered by mistake in the record", "A training record"], "OOT results are early warnings."),
    Q("h", "ICH Q9 is about...", "Quality risk management", ["Stability testing", "Analytical validation", "GMP for APIs"], "Q9 covers risk-based decisions."),
    Q("h", "A deviation report says 'root cause: human error' and the CAPA is 'retrain the operator'. The same error happens again. What is missing?",
      "Why the error was possible, such as a confusing step or no error-proofing",
      ["A stronger warning to the operator in writing", "A new operator", "Nothing; repeats are normal"], "Look for system causes."),
])
QS["s6"] = ("pqaval", [
    Q("e", "IQ in equipment qualification checks that...", "The equipment is installed correctly as specified",
      ["The operator passed an IQ test before using the machine", "The product sells well", "The invoice is paid"], "Installation qualification."),
    Q("e", "OQ checks that equipment...", "Operates within set limits across its range",
      ["Is ordered from the right vendor at the right price", "Is painted", "Has a warranty"], "Operational qualification."),
    Q("e", "PQ shows that equipment...", "Performs consistently in routine use", ["Is the cheapest", "Was delivered on time", "Has a manual"],
      "Performance qualification."),
    Q("e", "Calibration means...", "Comparing an instrument with a known standard and adjusting it if needed",
      ["Cleaning the instrument with alcohol", "Buying a new instrument", "Moving it to a new room"], "Calibration keeps readings true."),
    Q("m", "Cleaning validation proves that...", "Cleaning removes residues to safe, set limits",
      ["Cleaners finish their work within the time given on the schedule", "The room looks nice", "Detergent is cheap"],
      "It prevents carry-over into the next product."),
    Q("m", "Which parameter is part of analytical method validation?", "Accuracy", ["Price", "Colour of the report", "Analyst's age"],
      "Accuracy, precision, specificity, linearity and more."),
    Q("m", "Acceptance criteria in a validation protocol should be set...", "Before running the study", ["After seeing results", "Only if results fail", "By the vendor alone"],
      "Setting them later is a data integrity problem."),
    Q("m", "The US FDA's process validation lifecycle has stages for...", "Process design, process qualification and continued verification",
      ["Purchase, storage, dispatch and billing of every batch", "Hiring, training and appraisal", "Design, sale and recall"],
      "Validation continues through the product's life."),
    Q("h", "In linearity, five levels give responses exactly proportional to concentration (10 to 50 mcg/mL). What is the correlation coefficient r?", "1.0",
      ["0", "0.5", "0.9"], "A perfectly straight line through the points gives r = 1.", chk="1"),
    Q("h", "A balance's calibration is overdue by 2 days and it was used for 5 assays. What should you do?", "Raise a deviation and assess the impact on those results",
      ["Back-date the calibration record so it looks on time", "Ignore it", "Delete the assays"], "Assess impact and record it."),
])
QS["s7"] = ("pqamfg", [
    Q("e", "Line clearance is done...", "Before starting a new batch, to remove material from the previous one",
      ["After dispatch, to clean the truck before it returns", "Only once a year", "Only during audits"], "It prevents mix-ups."),
    Q("e", "IPQA checks are done...", "During manufacturing, at set stages", ["After the product has expired", "Only in the warehouse", "Only by the sales team"],
      "In-process checks catch problems early."),
    Q("e", "Which cleanroom grade is used for high-risk aseptic operations such as filling?", "Grade A", ["Grade D", "Grade C", "Grade B background only"],
      "Grade A is the critical zone."),
    Q("e", "Environmental monitoring in a sterile area checks...", "Microbes and particles in air and on surfaces",
      ["The outside weather and rainfall near the plant", "Staff attendance", "Electricity bills"], "It shows the area stays clean."),
    Q("m", "ICH Q1A accelerated stability condition is...", "40 C / 75% RH", ["25 C / 60% RH", "30 C / 65% RH", "5 C / ambient RH"],
      "Accelerated studies use 40 C and 75% RH."),
    Q("m", "Who releases a batch for sale?", "QA, after reviewing records and results", ["Production, as soon as packing ends", "The sales team", "The transporter"],
      "Batch release is a QA decision."),
    Q("m", "What does the bacterial endotoxin test (BET) detect?", "Endotoxins from bacteria, which injectables must control",
      ["Tablet hardness differences between batches in storage", "Water content", "Label errors"], "BET uses LAL reagent."),
    Q("m", "During packing you find cartons from the previous product on the line. What should you do?", "Stop, inform QA and redo line clearance",
      ["Pack quickly and remove the old cartons at the end of the shift", "Ignore it", "Hide them"], "Mix-ups are serious; stop the line."),
    Q("h", "A batch record shows an open deviation. Can QA release the batch?", "No, not until the deviation is closed with its impact assessed",
      ["Yes, if production signs a note saying the batch is fine", "Yes, always", "Only on weekends"], "Open deviations block release."),
    Q("h", "How long is the minimum accelerated stability study in ICH Q1A for a new registration?", "6 months", ["1 month", "3 months", "12 months"],
      "Accelerated data cover at least 6 months."),
])
QS["s8"] = ("pqaaud", [
    Q("e", "A self-inspection is...", "An internal audit by the company to check its own GMP compliance",
      ["An inspection done by the customer's purchase team", "A medical check-up", "A sales visit"], "Find gaps before regulators do."),
    Q("e", "US FDA Form 483 lists...", "Observations made during an FDA inspection", ["Drug prices", "Import licences", "Staff salaries"],
      "A 483 is issued at the end of an inspection."),
    Q("e", "Training records prove that...", "People were trained on the SOPs they use",
      ["People attended the yearly party and team outing", "People were paid", "People took leave"], "Untrained staff is a GMP gap."),
    Q("e", "CTD in regulatory filings means...", "Common technical document", ["Central testing department", "Certified trial data", "Customs tax declaration"],
      "CTD is the standard dossier format."),
    Q("m", "An auditor asks a question you cannot answer. What should you do?", "Say you will check and get back with the record",
      ["Guess an answer quickly so you look confident in front of them", "Refuse to answer", "Change the topic"], "Accurate answers only."),
    Q("m", "A good audit response for each observation includes...", "Root cause, corrective action, preventive action and proof",
      ["An apology letter only", "A promise to do better", "A reason the auditor is wrong"], "Responses must show real fixes."),
    Q("m", "Why do supplier audits matter?", "Poor materials from suppliers can cause poor products",
      ["They help the company get a lower price from each supplier", "They are optional", "They replace testing"], "Quality starts with materials."),
    Q("m", "Last year there were 48 deviations; this year there are 36. What is the percentage reduction?", "25%", ["12%", "33%", "75%"],
      "12 / 48 = 25%.", chk="F(48 - 36, 48) * 100"),
    Q("h", "A US FDA warning letter is...", "A public letter about serious violations that must be corrected",
      ["A routine letter sent to every company after any visit", "A drug approval", "A tax notice"], "Warning letters are serious and public."),
    Q("h", "Of 120 batches reviewed, 6 had a repeat label error. What is the error rate?", "5%", ["6%", "2%", "0.5%"], "6 / 120 = 5%.", chk="F(6, 120) * 100"),
])
QS["s9"] = ("pqaproj", [
    Q("e", "What makes a QA project convincing in an interview?", "Clear steps, correct GDP and calculations that can be checked",
      ["Many pages of text copied from different websites", "Only a cover page", "Photos of a lab"], "Show careful, checkable work."),
    Q("m", "Which line about your CAPA case study is strongest?", "Wrote a deviation, 5 Whys and CAPA with checks to confirm it worked",
      ["Know CAPA well", "Interested in quality assurance", "Read about deviations"], "Specific work is believable."),
    Q("e", "What data should your projects use?", "Made-up data, clearly marked",
      ["A confidential SOP from a friend's company", "Real batch records", "Data from a plant you visited"], "Never share confidential data."),
    Q("m", "How should you present your HPLC calculation sheet?", "Show inputs, formulas, units and a worked example",
      ["Show only the final answer", "Hide the formulas", "Use random numbers"], "Calculations must be traceable."),
    Q("h", "The interviewer asks what you would do if your stability trend shows assay falling faster than expected. What is the best answer?",
      "Check the data, raise it as OOT, investigate and assess shelf life",
      ["Remove the low points from the chart before sharing it", "Ignore it until it fails", "Change the limits"], "Report and investigate trends."),
])

TASKS = {
    "s1": ["Draw the flow of a tablet batch from raw material receipt to dispatch, marking where QC tests and where QA reviews.",
           "Make a one-page comparison of Schedule M, WHO-GMP and US FDA GMP: who they apply to and what they focus on."],
    "s2": ["Write an SOP for cleaning a pH meter electrode with purpose, scope, responsibility, procedure and records.",
           "Make a logbook page with 3 entries and one correct GDP correction, and list the ALCOA+ point each entry meets."],
    "s3": ["Prepare a calculation sheet for 5 dilutions and 3 w/v solutions with every step shown.",
           "Write a lab safety checklist for a QC chemistry lab, including chemical storage and waste disposal."],
    "s4": ["Draw a labelled HPLC block diagram and explain each part in one line.",
           "Make a spreadsheet that calculates %RSD and assay % from 6 made-up standard and sample areas."],
    "s5": ["Write a deviation report for a made-up event (temperature excursion in a store room) with immediate action, impact and CAPA.",
           "Make a fishbone diagram for 'tablet weight out of limits' with at least 3 causes under each head."],
    "s6": ["Write an IQ, OQ and PQ checklist outline for a tablet hardness tester.",
           "List the analytical method validation parameters for an assay method, with what each one proves."],
    "s7": ["Write a line clearance checklist for a tablet packing line.",
           "Make a stability protocol table for a made-up tablet: conditions, time points and tests."],
    "s8": ["Write responses to 3 made-up audit observations with root cause, CAPA and proof.",
           "Build a monthly quality dashboard: deviations, CAPAs open and closed, OOS and complaints, with a 3-line summary."],
}


# ---------------------------------------------------------------- build and check

def build_quiz():
    out = {"passPct": 70, "steps": {}}
    for k in range(1, 10):
        sid = f"s{k}"
        key, qs = QS[sid]
        items = []
        for i, x in enumerate(qs):
            slot = SLOTS[(i + k) % len(SLOTS)]
            opts = list(x["wrong"])
            opts.insert(slot, x["correct"])
            items.append({"id": f"{key}-{i + 1}", "level": x["level"], "q": x["q"], "code": x["code"], "options": opts, "answer": slot, "why": x["why"]})
        out["steps"][sid] = {"key": key, "questions": items, "tasks": TASKS.get(sid, [])}
    return out


def first_num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", s.replace(",", ""))
    return (F(m.group(0)), len(m.group(0).split(".")[1]) if "." in m.group(0) else 0) if m else (None, 0)


def add_days(d, n):
    return d + timedelta(days=n)


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            c = x["chk"]
            if not c:
                continue
            qid = f"{key}-{i + 1}"
            got = F(eval(c, {"F": F, "date": date, "add_days": add_days}))  # noqa: S307 - our own constant expressions
            want, dp = first_num(x["correct"])
            tol = F(1, 2 * 10 ** dp) + F(1, 10 ** 9)
            ok = want is not None and abs(got - want) <= tol
            for w in x["wrong"]:
                wn, _ = first_num(w)
                same_unit = re.sub(r"[\d.,]+", "#", w) == re.sub(r"[\d.,]+", "#", x["correct"])
                if wn is not None and abs(wn - got) <= tol and same_unit:
                    ok = False
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {qid}: got {float(got)!r} want {x['correct']!r}")
    return bad


def self_check(quiz):
    text = json.dumps(road, ensure_ascii=False) + json.dumps(quiz, ensure_ascii=False)
    bad = sorted({c for c in text if ord(c) > 127 and c not in "₹…"})
    assert not bad, bad
    for k in range(1, 9):
        lv = [x["level"] for x in QS[f"s{k}"][1]]
        assert len(lv) == 10 and lv.count("easy") == 4 and lv.count("medium") == 4 and lv.count("hard") == 2, (k, lv)
        assert len(TASKS[f"s{k}"]) == 2
    assert len(QS["s9"][1]) == 5
    longest = 0
    total = 0
    for sid, (key, qs) in QS.items():
        for x in qs:
            assert len({o.strip() for o in [x["correct"], *x["wrong"]]}) == 4 and len(x["wrong"]) == 3, x["q"]
            total += 1
            longest += len(x["correct"]) > max(len(w) for w in x["wrong"])
    assert longest <= 0.4 * total, f"right answer is the longest in {longest}/{total}"
    return longest, total


if __name__ == "__main__":
    quiz = build_quiz()
    lg, tot = self_check(quiz)
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(quiz, indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS, "longest-right", f"{lg}/{tot}")
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
