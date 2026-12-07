#!/usr/bin/env python3
"""Quality Engineer (QA/QC): writes the roadmap and quiz JSON.

python3 scripts/paths/quality-engineer.py            write both files
python3 scripts/paths/quality-engineer.py --verify   also check every number question by running it
"""

import json
import math
import re
import sqlite3
import sys
from datetime import date, timedelta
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


def tips(pro, avoid, edge):
    return {"pro": pro, "avoid": avoid, "edge": edge}



ROLE = "quality-engineer"
TITLE = "Quality Engineer (QA/QC)"


# ---------------------------------------------------------------- roadmap

NPTEL = web("NPTEL quality and statistics courses (free)", "https://nptel.ac.in/")
ASQ = web("ASQ quality resources", "https://asq.org/quality-resources")
ASQ7 = web("ASQ: the seven basic quality tools", "https://asq.org/quality-resources/seven-basic-quality-tools")
ASQCC = web("ASQ: control charts", "https://asq.org/quality-resources/control-chart")
NIST = web("NIST/SEMATECH e-Handbook of Statistical Methods", "https://www.itl.nist.gov/div898/handbook/")
ISO9001 = web("ISO 9001 quality management (ISO)", "https://www.iso.org/iso-9001-quality-management.html")
IATF = web("IATF (automotive quality standard body)", "https://www.iatfglobaloversight.org/")
AIAG = web("AIAG (APQP, PPAP, FMEA, MSA, SPC manuals)", "https://www.aiag.org/")
MINITAB = web("Minitab support and help", "https://support.minitab.com/")

S = []
S.append(step(1, "Quality basics and the quality mindset", "2 weeks",
    [("Core", ["What quality means: meeting requirements and customer needs", "QA and QC", "Cost of quality", "Inspection: incoming, in-process and final",
               "Defect, defective and nonconformance", "Specifications and drawings", "Customer complaints"]),
     ("Advanced", ["Quality gurus: Deming, Juran, Crosby and Ishikawa", "PDCA cycle", "Quality in auto, electronics and process industries",
                   "Quality KPIs: PPM and first pass yield", "How a quality department is organised"])],
    tips(["Read the drawing and the customer's requirement before you judge any part.", "Always ask: how could this defect reach the customer?"],
         ["Passing a doubtful part 'just this once' to meet dispatch.", "Treating quality as the inspector's job only."],
         ["Explaining cost of poor quality in rupees", "Stopping a bad lot before dispatch"]),
    [ASQ, NPTEL, yt("Gemba Academy", "GembaAcademy"), yt("NPTEL", "nptelhrd")],
    note="Quality engineers work in auto OEMs and suppliers, electronics, steel, consumer goods, pharma and process plants, and with third-party inspection firms."))
S.append(step(2, "Metrology and measurement", "3 weeks",
    [("Core", ["Vernier, micrometer and dial gauge", "Height gauge and surface plate", "Limits, fits and tolerances", "Reading GD&T on drawings",
               "Gauges: go/no-go, thread, ring and plug", "Calibration and traceability (NABL)", "Least count, accuracy and precision"]),
     ("Advanced", ["CMM inspection", "Optical and vision measurement", "Surface roughness testers", "Hardness testing", "Measurement uncertainty basics"])],
    tips(["Keep instruments clean, zeroed and in their boxes; a dirty anvil is a wrong reading.", "Check the calibration sticker before every use."],
         ["Using a gauge past its calibration due date.", "Measuring with a resolution coarser than one-tenth of the tolerance."],
         ["Reading a micrometer right every time", "Finding that a gauge, not the process, caused the 'defects'"]),
    [web("NABL (accreditation of labs in India)", "https://nabl-india.org/"), NPTEL, ASQ, yt("NPTEL", "nptelhrd")]))
S.append(step(3, "7 QC tools and problem solving", "3 weeks",
    [("Core", ["Check sheet", "Histogram", "Pareto chart", "Cause and effect (fishbone) diagram", "Scatter diagram", "Control chart", "Stratification and flowcharts"]),
     ("Advanced", ["5 Whys", "8D problem solving", "Why-why analysis with verification", "Is / is-not analysis", "A3 reports"])],
    tips(["Start with data on a check sheet; opinions come later.", "Verify a root cause by turning the defect on and off, not by agreement in a meeting."],
         ["Writing 'operator error' as a root cause.", "Fishbones filled with guesses and no data."],
         ["A Pareto that changes what the plant works on", "An 8D the customer accepts first time"]),
    [ASQ7, web("ASQ: 8D problem solving", "https://asq.org/quality-resources/eight-disciplines-8d"), yt("Gemba Academy", "GembaAcademy"),
     yt("Engineering Funda", "EngineeringFunda", "Hindi")],
    milestone="Quality Inspector, QC Engineer Trainee"))
S.append(step(4, "Statistics and SPC", "3 weeks",
    [("Core", ["Mean, range and standard deviation", "Normal distribution", "X-bar and R charts", "p and np charts", "Control limits and specification limits",
               "Rules for out-of-control signals", "Process capability: Cp and Cpk"]),
     ("Advanced", ["Pp and Ppk", "Sigma level and DPMO", "Sampling plans and AQL", "Gauge R&R (MSA)", "SPC in Excel or Minitab"])],
    tips(["Plot the data before you calculate anything.", "Never put specification limits on a control chart; they answer different questions."],
         ["Reporting Cpk from 10 readings of an unstable process.", "Adjusting the machine after every reading (tampering)."],
         ["A control chart that spots a drift before parts go out", "Explaining Cp vs Cpk in one sentence"]),
    [NIST, ASQCC, MINITAB, yt("NPTEL", "nptelhrd"), yt("Engineering Funda", "EngineeringFunda", "Hindi")]))
S.append(step(5, "Quality management systems", "2-3 weeks",
    [("Core", ["ISO 9001 as a concept", "Process approach and risk-based thinking", "Documented information: procedures and records", "Internal audits",
               "Nonconformance and corrective action (CAPA)", "Management review", "Document and record control"]),
     ("Advanced", ["IATF 16949 as a concept", "ISO 14001 and ISO 45001 awareness", "Customer-specific requirements", "Writing audit findings", "Internal and lead auditor courses"])],
    tips(["Learn the idea behind each clause (why it exists) rather than memorising clause numbers.", "Write audit findings as requirement, evidence and gap."],
         ["Creating documents only for the audit and never using them.", "Closing a corrective action without checking it worked."],
         ["An internal audit finding that leads to a real fix", "A CAPA log with no overdue actions"]),
    [ISO9001, IATF, web("BIS (Bureau of Indian Standards)", "https://www.bis.gov.in/"), yt("Gemba Academy", "GembaAcademy")]))
S.append(step(6, "APQP, PPAP and FMEA", "3 weeks",
    [("Core", ["APQP phases", "Process flow diagram", "PFMEA", "Control plan", "PPAP elements and submission levels", "Initial sample inspection", "Run at rate"]),
     ("Advanced", ["DFMEA and PFMEA", "AIAG-VDA FMEA and action priority", "Special characteristics", "Part submission warrant (PSW)", "Change management and re-PPAP"])],
    tips(["Keep the process flow, PFMEA and control plan linked line by line.", "Make the control plan say exactly what the operator checks, how often and what to do if it fails."],
         ["Copying an old PFMEA to a new part without walking the process.", "Changing a supplier or process after PPAP without telling the customer."],
         ["A PPAP file approved on first submission", "A PFMEA that predicted a real problem"]),
    [AIAG, web("ASQ: FMEA", "https://asq.org/quality-resources/fmea"), IATF, yt("Gemba Academy", "GembaAcademy")]))
S.append(step(7, "Supplier and customer quality", "2 weeks",
    [("Core", ["Supplier selection and audits", "Incoming inspection", "Supplier scorecards and PPM", "Handling customer complaints", "8D reports to customers",
               "Containment actions", "Warranty returns analysis"]),
     ("Advanced", ["Supplier development", "Layered process audits", "Cost recovery from suppliers", "Field failure analysis", "Customer portals and scorecards"])],
    tips(["Contain first (stock at plant, in transit, at the customer), then investigate.", "Visit the supplier's line; the reason is usually visible there."],
         ["Sending an 8D with containment only and no root cause.", "Threatening suppliers instead of helping them fix the process."],
         ["Cutting a supplier's PPM by half in a quarter", "Closing a customer complaint within the agreed days"]),
    [ASQ, AIAG, yt("Gemba Academy", "GembaAcademy"), yt("NPTEL", "nptelhrd")],
    milestone="Quality Engineer, Supplier Quality Engineer"))
S.append(step(8, "Six Sigma and continuous improvement", "2-3 weeks",
    [("Core", ["DMAIC", "Project charter", "SIPOC", "Baseline and sigma level", "Root cause with data", "Hypothesis testing basics", "Control phase and sustaining gains"]),
     ("Advanced", ["Design of experiments (DOE) basics", "Regression basics", "Green Belt certification options", "Lean tools for quality", "Poka-yoke design"])],
    tips(["Pick a project with a clear defect, a clear owner and data you can collect weekly.", "Show savings in rupees signed off by finance."],
         ["Paying for a certificate without doing a real project.", "Running a DOE before the measurement system is checked."],
         ["A Green Belt project that cut scrap and stayed cut", "A poka-yoke that removed an inspection step"]),
    [ASQ, NIST, MINITAB, yt("Gemba Academy", "GembaAcademy")]))

PROJECTS = [
    {"id": "s9-spc-and-capability-study", "title": "SPC and capability study",
     "brief": "Measure 25 subgroups of 5 parts (bolts, pins, even biscuits by weight), build X-bar and R charts in Excel, and work out Cp and Cpk with your comments."},
    {"id": "s9-8d-report-on-a-real-defect", "title": "8D report on a real defect",
     "brief": "Take a real repeat problem (a home appliance fault, a college lab issue) and write a full 8D with check sheet, Pareto, fishbone, 5 Whys and verified actions."},
    {"id": "s9-pfmea-and-control-plan", "title": "PFMEA and control plan",
     "brief": "For a simple process (making a turned pin or assembling a pen), draw the process flow, write a PFMEA and a matching control plan."},
    {"id": "s9-supplier-quality-dashboard", "title": "Supplier quality dashboard",
     "brief": "Build an Excel dashboard for 6 made-up suppliers with PPM, on-time delivery, open 8Ds and a rating, and write notes for the worst two."},
]
S.append({"n": 9, "title": "Projects", "time": "3-4 weeks", "milestone": "Quality Engineer (fresher)",
          "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Measure things yourself; real readings make the project believable.", "Write what you would do next, not only what you found."],
                       ["Real company or customer data in shared files.", "Charts with no units, limits or comments."],
                       ["A capability study with a clear 'capable or not' verdict", "An 8D with before and after data"]),
          "resources": [ASQ, NIST], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1-2 weeks",
          "framework": "Problem -> Containment -> Data -> Root cause -> Corrective action -> Verification -> Standardise",
          "groups": groups(10, [("Rounds", ["Aptitude and technical written test", "Metrology and drawing reading", "7 QC tools and SPC numbers",
                                            "Core tools: APQP, PPAP, FMEA, MSA", "Customer complaint case", "Explaining your own projects", "HR round"])]),
          "tips": tips(["Practise Cp, Cpk, PPM and control limit sums until they are quick.", "Prepare one complaint story told with the 8D steps."],
                       ["Calling every root cause 'operator mistake'.", "Mixing up control limits and specification limits."],
                       ["Explaining a control chart you made", "Walking through a PFMEA line by line"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Make sure products are made right every time: inspection and metrology, 7 QC tools, SPC and Cp/Cpk, ISO 9001 and IATF 16949 ideas, APQP, PPAP and FMEA, supplier and customer quality, and Six Sigma. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Right first time, every time.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech or diploma in mechanical, production, electrical or chemical, or a B.Sc graduate", "time": "4-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already an inspector, QC trainee or production engineer", "time": "3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already handles quality for a line, product or supplier", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for QC Inspector, Quality Trainee, Graduate Engineer Trainee (Quality), Supplier Quality and Third-party Inspection roles. Auto suppliers, electronics plants, steel and consumer goods makers hire quality freshers in most industrial cities.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Inspect parts with the right gauges and records", "Solve problems with the 7 QC tools and 8D", "Run SPC and judge Cp and Cpk",
               "Explain ISO 9001 and IATF 16949 ideas and run an internal audit", "Prepare PFMEA, control plan and PPAP", "Handle supplier and customer complaints"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz
# Q(level, question, correct, [3 wrong], why, chk=None, code="")
# chk: a Python expression that must equal the number in the correct option, or ("sql", setup, query) whose rows must equal it.

LV = {"e": "easy", "m": "medium", "h": "hard"}
SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, chk=None, code=""):
    q = q.replace("...", "…")
    return dict(level=LV[level], q=q, correct=correct, wrong=wrong, why=why, chk=chk, code=code)



QS = {}
QS["s1"] = ("qebase", [
    Q("e", "In a factory, how do QA and QC differ?", "QA prevents defects in the process; QC finds them in the product",
      ["QA is done only by customers and QC only by suppliers", "QA checks raw material and QC checks finished goods only", "They are the same thing with two names"],
      "Assurance is about the system; control is about checking output."),
    Q("e", "Which is an internal failure cost?", "Scrap and rework in the plant", ["Training for inspectors on new gauges", "Warranty claims paid to customers",
      "Calibration of measuring instruments"], "Internal failures are found before the customer gets the product."),
    Q("e", "Incoming inspection checks...", "Material and parts received from suppliers", ["Finished goods at the customer's warehouse", "Parts between two machines on the line",
      "Only the paperwork sent by the transporter"], "It stops bad supplier material entering the line."),
    Q("e", "A 'defective' unit is one that...", "Has one or more defects that make it unacceptable", ["Has been inspected twice by different people",
      "Was made on the night shift by a new operator", "Was returned only because the customer changed their mind"], "A unit can have several defects but is one defective."),
    Q("m", "In quality work, the PDCA cycle stands for...", "Plan, Do, Check, Act", ["Process, Data, Control, Audit", "Prepare, Deliver, Close, Assess", "Plan, Design, Correct, Approve"],
      "The Deming cycle for improvement."),
    Q("m", "Which is a prevention cost of quality?", "Training operators and making a PFMEA", ["Scrapping a bad lot of castings", "Sorting returned parts at the customer",
      "Paying a penalty for a late delivery"], "Prevention spending stops defects happening."),
    Q("m", "A plant shipped 40,000 parts and the customer rejected 60. What is the PPM?", "1,500 PPM", ["150 PPM", "15,000 PPM", "667 PPM"],
      "60 / 40,000 x 1,000,000 = 1,500.", chk="F(60, 40000) * 10 ** 6"),
    Q("m", "1,000 parts were made; 940 passed first time and 60 were reworked to pass. What is the first pass yield?", "94%", ["100%", "6%", "96%"],
      "Only parts good the first time count: 940 / 1,000.", chk="F(940, 1000) * 100"),
    Q("h", "Three process steps have yields of 95%, 98% and 97%. What is the rolled throughput yield?", "About 90.3%", ["About 96.7%", "About 95.0%", "About 97.0%"],
      "0.95 x 0.98 x 0.97 = 0.903.", chk="F(95, 100) * F(98, 100) * F(97, 100) * 100"),
    Q("h", "Dispatch is due in an hour and you find a doubtful lot. The production head asks you to pass it. What do you do?", "Hold the lot, inform your manager and check it",
      ["Pass it and check the next lot more carefully", "Pass half and hold half to keep everyone happy", "Pass it and note the doubt in a private notebook"],
      "Quality decisions follow data, not deadlines."),
])
QS["s2"] = ("qemetro", [
    Q("e", "Accuracy means...", "How close a reading is to the true value", ["How close repeated readings are to each other", "How small the instrument's least count is",
      "How fast the instrument gives a reading"], "Precision is about repeatability; accuracy is about closeness to truth."),
    Q("e", "NABL accreditation for a calibration lab in India shows...", "The lab is competent and its results are traceable", ["The lab is owned by the government",
      "The lab sells measuring instruments", "The lab is the cheapest and fastest calibration service in the city"], "Accredited labs follow ISO/IEC 17025."),
    Q("e", "A thread ring gauge checks...", "An external thread", ["An internal thread", "A hole's depth", "A surface's flatness"], "Ring gauges check bolts; plug gauges check tapped holes."),
    Q("e", "A surface plate is used as...", "A flat reference surface for measurements", ["A plate to hold hot castings", "A cover for the CMM probe", "A base for painting and drying parts after machining"],
      "Height gauges and dial stands work on it."),
    Q("m", "A micrometer's main scale shows 12.5 mm and the thimble reads 23 divisions (0.01 mm each). What is the reading?", "12.73 mm", ["12.23 mm", "12.523 mm", "14.80 mm"],
      "12.5 + 23 x 0.01 = 12.73 mm.", chk="F(125, 10) + 23 * F(1, 100)"),
    Q("m", "Five readings of a 10.00 mm gauge block are 10.02 each time. The instrument is...", "Precise but not accurate", ["Accurate but not precise",
      "Both accurate and precise", "Neither accurate nor precise"], "Readings agree with each other (precise) but are off by 0.02 (bias)."),
    Q("m", "What is a CMM mainly used for?", "Measuring complex geometry and GD&T with a probe", ["Testing the hardness of heat-treated steel parts in bulk lots",
      "Checking the chemical make-up of a metal", "Weighing parts before packing"], "Coordinate measuring machines measure points in 3D."),
    Q("m", "Rockwell and Brinell tests measure...", "Hardness", ["Surface roughness", "Tensile strength directly", "Thread pitch"],
      "They measure resistance to indentation."),
    Q("h", "A shaft is specified 20.000 to 20.021 mm. Five readings: 20.010, 20.025, 20.000, 19.995, 20.021. How many are within tolerance?", "3", ["2", "4", "5"],
      "20.010, 20.000 and 20.021 are inside; limits are inclusive.",
      chk="sum(1 for x in ('20.010', '20.025', '20.000', '19.995', '20.021') if F('20.000') <= F(x) <= F('20.021'))"),
    Q("h", "A gauge R&R study shows %GRR of 35%. Under common automotive guidance, the measurement system is...", "Not acceptable; improve it first",
      ["Acceptable for all uses", "Acceptable only for final inspection", "Better than a 5% system"], "Under about 10% is good, 10-30% may be acceptable, over 30% is not."),
])
QS["s3"] = ("qetools", [
    Q("e", "Which tool sorts problems from largest to smallest to show the vital few?", "Pareto chart", ["Scatter diagram", "Check sheet", "Flowchart"],
      "About 80% of effects often come from 20% of causes."),
    Q("e", "A fishbone diagram is also called...", "A cause and effect (Ishikawa) diagram", ["A control chart", "A run chart", "A value stream map of the whole production line"],
      "Bones group causes, often by man, machine, method, material, measurement, environment."),
    Q("e", "A histogram shows...", "How measurements are spread", ["The order in which steps happen", "Who is responsible for each task", "The cost of each defect"],
      "It shows shape, centre and spread."),
    Q("e", "A scatter diagram is used to see...", "Whether two variables are related", ["How many defects each operator made", "The process steps in order",
      "Which supplier is cheapest"], "For example, oven temperature vs hardness."),
    Q("m", "Defects: scratches 45, dents 25, burrs 15, others 15. What share do the top two causes make?", "70%", ["45%", "85%", "60%"],
      "(45 + 25) / 100 = 70%.", chk="F(45 + 25, 45 + 25 + 15 + 15) * 100"),
    Q("m", "Stratification means...", "Splitting data by source, such as machine or shift", ["Drawing a fishbone with five bones", "Asking 'why' five times",
      "Adding upper and lower control limits to a run chart"], "Patterns hidden in total data show up when split."),
    Q("m", "In an 8D, D3 is about...", "Interim containment to protect the customer", ["Forming the team", "Congratulating the team and recognising their effort", "Permanent corrective action"],
      "D1 team, D2 problem, D3 containment, D4 root cause."),
    Q("m", "Why is 'operator error' a weak root cause?", "It does not explain why the process allowed the error", ["Operators never make mistakes",
      "It takes too long to write", "Customers do not read root causes in an 8D report anyway"], "Ask why again until you reach a process cause you can fix."),
    Q("h", "How do you verify a root cause in an 8D?", "Recreate the defect by switching the cause on, then remove it", ["Get the team to vote on it",
      "Accept the first answer the team gives to the 5 Whys question", "Ask the customer to choose it"], "A true cause turns the problem on and off."),
    Q("h", "In an is / is-not analysis, a defect occurs on machine 2 but not machines 1 and 3, all running the same material. What does that suggest?", "Look at what is different about machine 2",
      ["The material is the cause", "All three machines need replacing", "The defect is random and cannot be traced to any one cause"], "Compare where it is and is not to narrow down the cause."),
])
QS["s4"] = ("qespc", [
    Q("e", "In a normal distribution, about what share of values lie within plus or minus 3 standard deviations?", "99.73%", ["68.27%", "95.45%", "100%"],
      "68-95-99.7 rule."),
    Q("e", "Control limits on a chart are based on...", "The process's own variation", ["The customer's specification", "The manager's target", "The machine's price and age"],
      "Specification limits come from the customer; control limits from the data."),
    Q("e", "A p chart tracks...", "The proportion of defective units", ["The mean of a dimension", "The range within a subgroup", "The cost of scrap"],
      "p charts are attribute charts."),
    Q("e", "Cp compares...", "The specification width with the process spread", ["The mean with the target", "The cost with the price", "Two machines with each other on the same line and shift"],
      "Cp = (USL - LSL) / 6 sigma."),
    Q("m", "Readings are 4, 6 and 8. What is the sample standard deviation?", "2", ["4", "1.63", "6"],
      "Mean 6; squared deviations 4, 0, 4; 8 / (3 - 1) = 4; square root = 2.", chk="sqrt(F(4 + 0 + 4, 3 - 1))"),
    Q("m", "USL 10.06, LSL 9.94, sigma 0.015. What is Cp?", "1.33", ["0.75", "2.67", "1.00"], "0.12 / (6 x 0.015) = 1.33.",
      chk="(F('10.06') - F('9.94')) / (6 * F('0.015'))"),
    Q("m", "Same process: USL 10.06, LSL 9.94, sigma 0.015, but the mean is 10.02. What is Cpk?", "0.89", ["1.33", "1.78", "0.67"],
      "Cpk = min((10.06 - 10.02) / 0.045, (10.02 - 9.94) / 0.045) = 0.89.",
      chk="min((F('10.06') - F('10.02')) / (3 * F('0.015')), (F('10.02') - F('9.94')) / (3 * F('0.015')))"),
    Q("m", "Seven points in a row sit above the centre line on an X-bar chart, all inside the limits. What should you do?", "Treat it as a signal and look for a cause",
      ["Ignore it because no point is outside", "Widen the control limits so the run no longer stands out", "Change the specification"], "Runs show a shift even inside the limits."),
    Q("h", "X-double-bar is 50.0, R-bar is 2.0, subgroup size 5 (A2 = 0.577). What is the UCL of the X-bar chart?", "51.154", ["52.0", "50.577", "56.0"],
      "50.0 + 0.577 x 2.0 = 51.154.", chk="50 + F(577, 1000) * 2"),
    Q("h", "18 defects are found in 600 units, each with 5 defect opportunities. What is the DPMO?", "6,000", ["30,000", "3,000", "600"],
      "18 / (600 x 5) x 1,000,000 = 6,000.", chk="F(18, 600 * 5) * 10 ** 6"),
])
QS["s5"] = ("qeqms", [
    Q("e", "ISO 9001 is a standard for...", "A quality management system", ["Product safety testing only", "Environmental management", "Occupational health and safety"],
      "ISO 14001 covers environment; ISO 45001 covers health and safety."),
    Q("e", "An internal audit checks...", "Whether the system is followed and works", ["How much each employee earns", "Which customers pay late and by how many days", "Only the factory's cleanliness"],
      "Audits compare practice with requirements."),
    Q("e", "In a QMS, the letters CAPA stand for...", "Corrective and preventive action", ["Customer and partner agreement", "Cost and price analysis for purchase", "Control and process audit"],
      "Fix the cause and prevent recurrence."),
    Q("e", "Document control makes sure...", "Only current, approved versions are in use", ["All documents are printed in colour", "Nobody can read procedures",
      "Old versions stay on the shop floor as a backup for operators"], "Obsolete documents cause defects."),
    Q("m", "IATF 16949 is mainly for...", "Automotive production and service parts organisations", ["Hospitals and clinics", "Software start-ups", "Restaurants, hotels and other hospitality businesses"],
      "It builds on ISO 9001 with automotive requirements."),
    Q("m", "A good audit finding includes...", "The requirement, the objective evidence and the gap", ["Only the auditor's opinion", "The name of the person to blame for the gap that was found",
      "A guess about the cause"], "Evidence makes findings fair and fixable."),
    Q("m", "Risk-based thinking in ISO 9001 means...", "Planning for risks and opportunities in processes", ["Avoiding every possible risk at any cost",
      "Leaving risk to the finance team", "Writing a separate risk document only when an audit is due"], "Address risks where they matter to quality."),
    Q("m", "Management review in a QMS is done to...", "Let top management check the system's results and decide actions", ["Count the staff in each shift",
      "Approve leave applications", "Choose the office furniture and the canteen vendor for the next year"], "Inputs include audits, complaints, KPIs and actions."),
    Q("h", "Corrective actions from last year's audit are 'closed', but the same findings repeat. What was most likely missed?", "Checking that the actions worked",
      ["Printing the audit report", "Inviting more auditors", "Changing the audit date to a quieter month"], "Effectiveness checks are part of corrective action."),
    Q("h", "The internal audit plan has 12 processes; 9 were audited this year. What share of the plan was completed?", "75%", ["9%", "25%", "133%"],
      "9 / 12 = 75%.", chk="F(9, 12) * 100"),
])
QS["s6"] = ("qeapqp", [
    Q("e", "APQP is used to...", "Plan a new product and process so quality is built in", ["Calculate staff salaries", "Pay supplier invoices", "Run final inspection only, after the product has been fully launched"],
      "Advanced product quality planning runs from concept to launch."),
    Q("e", "PPAP is...", "The approval package showing a supplier's process can make good parts", ["A payment plan for parts", "A type of gauge",
      "A purchase order format used when buying parts from approved suppliers"], "Production part approval process."),
    Q("e", "In a PFMEA, 'severity' rates...", "How serious the effect of a failure is", ["How often the failure happens", "How likely it is to be detected by the current controls",
      "How much the part costs"], "Severity is about the effect on the customer or safety."),
    Q("e", "A control plan describes...", "What is checked, how, how often and the reaction plan", ["The plant's holiday calendar", "The marketing plan for the product",
      "The salary bands and grades of the people in the quality team"], "It keeps the process in control in production."),
    Q("m", "Which order is usual for these documents?", "Process flow -> PFMEA -> control plan", ["Control plan -> process flow -> PFMEA", "PFMEA -> PSW -> process flow",
      "PSW -> control plan -> process flow"], "Each builds on the previous one."),
    Q("m", "A PFMEA row has severity 7, occurrence 5 and detection 6. What is the RPN?", "210", ["18", "35", "42"], "7 x 5 x 6 = 210.", chk="7 * 5 * 6"),
    Q("m", "A 'run at rate' checks...", "That the process makes good parts at the planned speed", ["That the parts are painted the right colour",
      "That the operators run a race", "That the customer pays the invoice on time after the first delivery"], "Capacity and quality together."),
    Q("m", "The PSW in a PPAP is...", "The part submission warrant, the summary signed by the supplier", ["A safety warning sign", "A spare stock warehouse",
      "A process speed worksheet used to plan the line rate for each shift"], "It declares the part meets all requirements."),
    Q("h", "After PPAP approval, a supplier wants to move production to a new plant. What should happen?", "Notify the customer and get re-approval before shipping",
      ["Ship from the new plant and tell them later", "Nothing, since PPAP is already approved", "Only update the invoice address and the delivery challan format"],
      "Changes to the approved process need customer notification and often a new PPAP."),
    Q("h", "In the AIAG-VDA FMEA, action priority (AP) is used mainly because...", "It gives more weight to severity than a simple RPN does",
      ["It removes the need for any ratings", "Its score is always lower than the RPN and so easier to report", "It is used only for software"], "Equal RPNs can hide very different risks."),
])
QS["s7"] = ("qesup", [
    Q("e", "Containment in a customer complaint means...", "Stopping more bad parts reaching the customer right away", ["Writing the final report",
      "Finding the root cause", "Closing the complaint once the customer stops calling about it"], "Sort stock at plant, in transit and at the customer."),
    Q("e", "A supplier scorecard usually includes...", "PPM, delivery and responsiveness", ["The supplier's office address", "The colour of their trucks",
      "Their social media followers and online reviews"], "Score what affects your plant."),
    Q("e", "Supplier development means...", "Helping a supplier improve their process", ["Dropping suppliers after one defect", "Building a new supplier office",
      "Only asking for price cuts every year at the time of the contract"], "Good suppliers are often made, not found."),
    Q("e", "A layered process audit is...", "Short checks of key process steps by people at several levels", ["A yearly certification audit",
      "An audit of the building's floors", "A finance audit of the plant's books done once a year by outsiders"], "Supervisors, managers and leaders all check regularly."),
    Q("m", "A supplier sent 25,000 parts; 50 were rejected. What is their PPM?", "2,000", ["200", "500", "20,000"], "50 / 25,000 x 1,000,000 = 2,000.",
      chk="F(50, 25000) * 10 ** 6"),
    Q("m", "A customer reports a crack in 3 parts. What comes first?", "Contain suspect stock everywhere and inform the customer", ["Start a DOE on the process",
      "Change the supplier immediately", "Wait for more complaints so there is enough data to start analysis"], "Protect the customer, then investigate."),
    Q("m", "Warranty returns analysis mainly helps to...", "Find failure modes seen in the field", ["Set the product's price", "Plan the canteen menu", "Hire new staff for the service centres in the regions with returns"],
      "Field data shows what tests missed."),
    Q("m", "A supplier's incoming rejection rose after they changed raw material without telling you. What does that show?", "A gap in their change control",
      ["A good cost saving", "A normal process change", "A problem in your own packing and storage of their parts"], "Changes must be notified and approved."),
    Q("h", "Sorting a bad supplier lot cost 40 hours at ₹350 per hour plus ₹6,000 of scrap. How much should you claim?", "₹20,000", ["₹14,000", "₹6,350", "₹26,000"],
      "40 x 350 = ₹14,000 + ₹6,000.", chk="40 * 350 + 6000"),
    Q("h", "An 8D from a supplier lists only 'operator retrained' as the action. What should you ask for?", "A verified root cause and a process fix such as error-proofing",
      ["Nothing more", "A new operator name", "A longer report with the same content and more photos of the training"], "Training alone rarely stops a repeat."),
])
QS["s8"] = ("qesix", [
    Q("e", "DMAIC stands for...", "Define, Measure, Analyse, Improve, Control", ["Design, Make, Assemble, Inspect, Correct", "Decide, Manage, Act, Inform, Close",
      "Data, Model, Audit, Implement, Check"], "The Six Sigma improvement roadmap."),
    Q("e", "SIPOC lists...", "Suppliers, inputs, process, outputs and customers", ["Sales, inventory, price, orders, cash", "Safety, inspection, planning, operations, cost",
      "Staff, inputs, payroll, overtime, cost"], "A high-level map made in Define."),
    Q("e", "A project charter includes...", "The problem, goal, scope, team and timeline", ["Only the budget approval and the cost centre to charge", "The plant layout drawing", "The annual sales plan"],
      "It sets clear expectations."),
    Q("e", "Poka-yoke means...", "Mistake-proofing so an error cannot happen or is caught at once", ["Inspecting every part twice, by two different inspectors on each shift", "A Japanese quality award",
      "A type of control chart"], "Example: a fixture that only accepts the part the right way round."),
    Q("m", "A process has 6,210 DPMO. About what sigma level is that (with the usual 1.5 sigma shift)?", "About 4 sigma", ["About 2 sigma", "About 3 sigma", "About 6 sigma"],
      "4 sigma is about 6,210 DPMO; 6 sigma is 3.4 DPMO."),
    Q("m", "In a hypothesis test, a p-value of 0.01 (with alpha 0.05) means...", "Reject the null hypothesis; the effect is significant", ["Accept the null hypothesis",
      "The data is wrong", "The test must be ignored and repeated with a bigger sample"], "p below alpha means the result is unlikely by chance alone."),
    Q("m", "A DOE with 3 factors at 2 levels each, full factorial, needs how many runs?", "8", ["6", "9", "16"], "2 x 2 x 2 = 8.", chk="2 ** 3"),
    Q("m", "Scrap fell from 4% to 1.5% on 50,000 parts a month costing ₹60 each. What is the monthly saving?", "₹75,000", ["₹1,20,000", "₹45,000", "₹7,500"],
      "2.5% x 50,000 = 1,250 parts x ₹60.", chk="F(25, 1000) * 50000 * 60"),
    Q("h", "Before running a DOE on a dimension, what should you check first?", "That the measurement system is capable", ["That the report template is ready",
      "That all factors have 5 levels", "That the operators are new, so they follow the plan exactly"], "A noisy gauge hides real effects."),
    Q("h", "Why is the Control phase needed after a successful improvement?", "Without controls, the process drifts back to the old results",
      ["To start a new project at once", "To remove the new changes", "To reduce the data collected to zero and save the team's time on the line"], "Control plans, SPC and standard work hold the gains."),
])
QS["s9"] = ("qeproj", [
    Q("e", "What makes a quality project convincing?", "Real measurements, clear charts and a verdict", ["Long theory on quality gurus", "A copied 8D template filled with the textbook example", "Only photos of gauges"],
      "Show data and what it means."),
    Q("m", "Which line about a quality project is strongest?", "Cpk rose from 0.82 to 1.41 after fixing fixture wear; checked over 30 subgroups",
      ["Did an SPC project", "Know Six Sigma well", "Interested in quality and willing to learn on the job"], "Specific numbers and method make it believable."),
    Q("e", "What data should a supplier dashboard project use?", "Made-up but realistic data, with a note saying so", ["A real company's supplier list",
      "Data copied from an internship without permission", "No data at all"], "Never share real company data."),
    Q("m", "How should you explain your 8D project in an interview?", "Problem -> containment -> data -> root cause -> action -> verification",
      ["Read out every page", "Show only the fishbone", "Talk about the software used to make the charts and the report"], "Follow the 8D steps clearly."),
    Q("h", "The interviewer asks what you would do if your Cpk is 1.6 but the control chart shows points out of control. Best answer?", "Say the Cpk is not valid until the process is stable",
      ["Report 1.6 as capable", "Remove the out-of-control points", "Ask the customer to widen the specification so more parts pass"], "Capability needs a stable process first."),
])

TASKS = {
    "s1": ["List 10 quality costs in a made-up auto parts plant and sort them into prevention, appraisal, internal failure and external failure.",
           "Write a one-page inspection standard for a simple part (a washer or a bolt): characteristics, method, frequency and reaction."],
    "s2": ["Measure 20 parts with a vernier and a micrometer and compare the two sets; note any gauge issues.",
           "Read a drawing with GD&T and list how each callout would be checked and with which instrument."],
    "s3": ["Collect a week of data on a repeat problem with a check sheet and make a Pareto chart and a fishbone.",
           "Write a 5 Whys for one problem and show how you would verify the root cause."],
    "s4": ["Build X-bar and R charts in Excel from 25 subgroups of 5 readings and mark any out-of-control signals.",
           "Work out Cp and Cpk for your data and write in two lines whether the process is capable."],
    "s5": ["Write an internal audit checklist for document control with 10 questions and the evidence you would ask for.",
           "Write three audit findings in requirement, evidence and gap format for a made-up plant."],
    "s6": ["Draw a process flow for assembling a ball pen and write a PFMEA with at least 8 failure modes.",
           "Make a control plan for the same process matching the PFMEA."],
    "s7": ["Build a supplier scorecard for 5 made-up suppliers with PPM, delivery % and a total rating.",
           "Write a customer complaint 8D (up to D3 containment) for a made-up crack found in brackets at the customer."],
    "s8": ["Write a project charter and SIPOC for reducing scrap on a made-up machining line.",
           "Calculate monthly savings in rupees for a made-up scrap reduction and list the controls to hold the gain."],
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


def workday(d, n):
    """Like Excel WORKDAY without holidays: n weekdays after date d."""
    while n:
        d += timedelta(days=1)
        n -= d.weekday() < 5
    return d


def first_num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", s.replace(",", ""))
    return (F(m.group(0)), len(m.group(0).split(".")[1]) if "." in m.group(0) else 0) if m else (None, 0)


def fmt(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v)


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            c = x["chk"]
            if not c:
                continue
            qid = f"{key}-{i + 1}"
            if isinstance(c, tuple) and c[0] == "sql":
                db = sqlite3.connect(":memory:")
                db.executescript(c[1])
                got = ", ".join(" ".join(fmt(v) for v in r) for r in db.execute(c[2]).fetchall())
                ok = got == x["correct"] and got not in x["wrong"]
            else:
                got = F(eval(c, {"F": F, "date": date, "workday": workday, "pi": math.pi, "sqrt": math.sqrt, "log": math.log, "ceil": math.ceil}))  # noqa: S307 - our own constant expressions
                want, dp = first_num(x["correct"])
                tol = F(1, 2 * 10 ** dp) + F(1, 10 ** 9)
                ok = want is not None and abs(got - want) <= tol
                for w in x["wrong"]:
                    wn, _ = first_num(w)
                    same_unit = re.sub(r"[\d.,]+", "#", w) == re.sub(r"[\d.,]+", "#", x["correct"])
                    if wn is not None and wn == want and same_unit:
                        ok = False
                got = float(got)
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {qid}: got {got!r} want {x['correct']!r}")
    return bad


def self_check(quiz):
    text = json.dumps(road, ensure_ascii=False) + json.dumps(quiz, ensure_ascii=False)
    bad = sorted({c for c in text if ord(c) > 127 and c not in "\u20b9\u2026"})
    assert not bad, bad
    for k in range(1, 9):
        lv = [x["level"] for x in QS[f"s{k}"][1]]
        assert len(lv) == 10 and lv.count("easy") == 4 and lv.count("medium") == 4 and lv.count("hard") == 2, (k, lv)
        assert len(TASKS[f"s{k}"]) == 2
    assert len(QS["s9"][1]) == 5
    for sid, (key, qs) in QS.items():
        for x in qs:
            assert len({o.strip() for o in [x["correct"], *x["wrong"]]}) == 4 and len(x["wrong"]) == 3, x["q"]


if __name__ == "__main__":
    quiz = build_quiz()
    self_check(quiz)
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(quiz, indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS)
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
