#!/usr/bin/env python3
"""Production / Manufacturing Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/production-engineer.py            write both files
python3 scripts/paths/production-engineer.py --verify   also check every number question by running it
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



ROLE = "production-engineer"
TITLE = "Production / Manufacturing Engineer"


# ---------------------------------------------------------------- roadmap

NPTEL = web("NPTEL manufacturing and industrial engineering courses (free)", "https://nptel.ac.in/")
SWAYAM = web("SWAYAM (free government courses)", "https://swayam.gov.in/")
LEI = web("Lean Enterprise Institute: lean lexicon and articles", "https://www.lean.org/lexicon-terms/")
TPS = web("Toyota Production System (Toyota)", "https://global.toyota/en/company/vision-and-philosophy/production-system/")
ASQ = web("ASQ quality resources (7 QC tools, control charts, 8D)", "https://asq.org/quality-resources")
HAAS = web("Haas CNC: tips, videos and learning", "https://www.haascnc.com/")

S = []
S.append(step(1, "Manufacturing basics and the shop floor", "2 weeks",
    [("Core", ["What a production engineer does", "Types of production: job, batch, mass and flow", "Plant layout: process, product and cellular",
               "Reading drawings and process sheets", "Shop floor safety and PPE", "Shift production reports", "Units, measurement and basic shop maths"]),
     ("Advanced", ["Make-to-stock and make-to-order", "Auto supply chain: OEM, Tier 1 and Tier 2", "Factories Act awareness", "Lockout-tagout (LOTO)", "Gemba walks"])],
    tips(["Walk the line at the start of every shift and talk to the operators before you open your laptop.", "Learn the route of one part from raw material to dispatch."],
         ["Standing near running machines without guards, shoes or glasses.", "Changing a process on the floor without telling the shift supervisor."],
         ["A shift report your manager reads in one minute", "Spotting an unsafe practice and fixing it the same day"]),
    [NPTEL, yt("NPTEL", "nptelhrd"), yt("Gemba Academy", "GembaAcademy"), yt("Engineering Funda", "EngineeringFunda", "Hindi")],
    note="Production engineers in India work in auto OEMs and suppliers, engineering goods, electronics assembly, consumer durables and process plants, usually in shifts."))
S.append(step(2, "Manufacturing processes and machines", "3 weeks",
    [("Core", ["Lathe and turning", "Milling and drilling", "Grinding and finishing", "Press tools and sheet metal", "Welding: MIG, TIG and spot",
               "Casting and forging", "Cutting tools and tool life"]),
     ("Advanced", ["Cutting speed, feed and depth of cut", "Jigs and fixtures", "Heat treatment in production", "Assembly lines", "Plastic moulding"])],
    tips(["Stand next to each machine type for a full cycle and note what the operator does.", "Keep a pocket sheet of speeds and feeds for your common materials."],
         ["Running a new tool at catalogue speeds without a trial.", "Ignoring burrs and small defects 'because the next station will handle it'."],
         ["Raising tool life by tuning speed and coolant", "A fixture idea that halves loading time"]),
    [NPTEL, web("Sandvik Coromant (machining knowledge)", "https://www.sandvik.coromant.com/"), yt("Titans of CNC", "TitansofCNC"), yt("Lesics", "Lesics")]))
S.append(step(3, "CNC and automation", "3 weeks",
    [("Core", ["CNC machine parts and axes", "G-codes and M-codes", "Work offsets and tool offsets", "CNC turning and milling programs", "Setting up a job",
               "CAM basics", "Cycle time from a program"]),
     ("Advanced", ["VMC and HMC", "PLC and sensor basics", "Robots for welding and handling", "Industry 4.0 and machine monitoring", "Program storage and control (DNC)"])],
    tips(["Dry-run every new program with the tool lifted and single-block on.", "Learn to read a program line by line before you learn CAM."],
         ["Editing a proven program on the machine without saving the old version.", "Skipping the first-piece check after a tool change."],
         ["Cutting cycle time by removing air cuts", "A setup sheet any operator can follow"]),
    [HAAS, web("Autodesk Fusion (free for personal use, has CAM)", "https://www.autodesk.com/products/fusion-360/personal"), yt("Haas Automation", "HaasAutomation"),
     yt("Titans of CNC", "TitansofCNC")],
    milestone="Graduate Engineer Trainee (Production), CNC Programmer"))
S.append(step(4, "Metrology and inspection on the line", "2 weeks",
    [("Core", ["Vernier caliper and micrometer", "Dial gauge and height gauge", "Go/no-go gauges", "Limits, fits and tolerances", "Surface roughness",
               "First-piece, in-process and final inspection", "Gauge calibration"]),
     ("Advanced", ["CMM basics", "Measurement system analysis (gauge R&R)", "Reading GD&T callouts", "Poka-yoke at stations", "Inspection check sheets"])],
    tips(["Practise reading a micrometer until you are right every time in under 10 seconds.", "Check the calibration tag before you trust any gauge."],
         ["Measuring a hot part straight off the machine.", "Using a gauge whose calibration date has passed."],
         ["Catching a drifting dimension before it goes out of tolerance", "A go/no-go gauge that stops a repeat defect"]),
    [NPTEL, web("NABL (calibration lab accreditation)", "https://nabl-india.org/"), ASQ, yt("NPTEL", "nptelhrd")]))
S.append(step(5, "Production planning and line balancing", "3 weeks",
    [("Core", ["Takt time", "Cycle time and lead time", "Capacity calculation", "Line balancing", "Production plan and schedule", "Bottlenecks",
               "Work in progress (WIP)"]),
     ("Advanced", ["MRP and BOM explosion", "Kanban", "Changeover planning", "ERP production module (SAP PP)", "Heijunka (levelling)"])],
    tips(["Start every planning problem with takt time: the customer's pace.", "Find the bottleneck first; an hour lost there is an hour lost for the plant."],
         ["Planning to 100% of machine hours with no allowance for breakdowns.", "Building ahead on non-bottleneck machines and piling up WIP."],
         ["Re-balancing a line so one station stops waiting", "A weekly plan that survives a machine breakdown"]),
    [NPTEL, LEI, web("SAP Learning (free courses)", "https://learning.sap.com/"), yt("Gemba Academy", "GembaAcademy")]))
S.append(step(6, "Lean manufacturing and productivity", "3 weeks",
    [("Core", ["Seven wastes (TIMWOOD)", "5S", "Value stream mapping", "Kaizen", "SMED (quick changeover)", "Standard work", "Visual management"]),
     ("Advanced", ["Toyota Production System", "Jidoka", "Pull and push systems", "Time and motion study", "Spaghetti diagram"])],
    tips(["Measure before and after every kaizen with a stopwatch and a count.", "Turn every good change into standard work, or it will slip back."],
         ["5S as a painting drive before an audit.", "Copying lean tools without asking what problem they solve."],
         ["A changeover cut from 45 to 15 minutes", "A value stream map that shows where the lead time goes"]),
    [LEI, TPS, yt("Gemba Academy", "GembaAcademy"), yt("Engineering Funda", "EngineeringFunda", "Hindi")]))
S.append(step(7, "OEE, maintenance and quality on the line", "2-3 weeks",
    [("Core", ["OEE: availability, performance and quality", "Six big losses", "Preventive maintenance", "TPM pillars", "Downtime analysis",
               "Scrap and rework tracking", "7 QC tools on the shop floor"]),
     ("Advanced", ["MTBF and MTTR", "Predictive maintenance basics", "Autonomous maintenance", "SPC charts on the line", "8D problem solving"])],
    tips(["Record downtime with a reason code every time; OEE is only as good as its data.", "Fix the top loss on the Pareto chart first."],
         ["Calling a line 'efficient' because it ran all shift while making scrap.", "Restarting a machine after a breakdown without finding the cause."],
         ["Raising OEE by attacking minor stops", "An 8D that stops a defect for good"]),
    [ASQ, web("JIPM (Japan Institute of Plant Maintenance)", "https://www.jipm.or.jp/en/"), yt("Gemba Academy", "GembaAcademy"), yt("NPTEL", "nptelhrd")],
    milestone="Production Engineer, Shift Engineer"))
S.append(step(8, "Cost, people and improvement projects", "2 weeks",
    [("Core", ["Cost per part", "Manpower planning", "Leading operators and contract workers", "Daily production meeting", "Safety incidents and near misses",
               "Process change control", "Improvement project report"]),
     ("Advanced", ["New product introduction (NPI)", "PFMEA and control plan basics", "Capex and payback", "Energy saving on the shop floor",
                   "Six Sigma Green Belt basics"])],
    tips(["Show every improvement in rupees saved per month as well as minutes or pieces.", "Treat operators as experts on their machines; ask before you change their work."],
         ["Blaming the operator when the process allows the mistake.", "Changing a process step without updating the control plan and work instruction."],
         ["A one-page kaizen sheet with savings in rupees", "Running a 10-minute daily meeting that actually solves problems"]),
    [NPTEL, ASQ, web("Bureau of Energy Efficiency (BEE)", "https://beeindia.gov.in/"), yt("Gemba Academy", "GembaAcademy")]))

PROJECTS = [
    {"id": "s9-line-balancing-study", "title": "Line balancing study",
     "brief": "Take an assembly sequence (a ceiling fan, a pump or a made-up one with 12 tasks), work out takt time, balance it into stations and show efficiency before and after."},
    {"id": "s9-oee-dashboard-for-a-machine-shop", "title": "OEE dashboard for a machine shop",
     "brief": "Build an Excel OEE tracker for 5 made-up CNC machines over 2 weeks with downtime reason codes, a loss Pareto and three actions."},
    {"id": "s9-smed-changeover-case", "title": "SMED changeover case",
     "brief": "Film or observe a changeover (a press, a CNC, even a kitchen task), split internal and external steps and show a new sequence with time saved."},
    {"id": "s9-cnc-program-and-process-sheet", "title": "CNC program and process sheet",
     "brief": "Write a CNC turning or milling program for a simple part, simulate it in a free tool, and make the process sheet with tools, speeds, feeds and cycle time."},
]
S.append({"n": 9, "title": "Projects", "time": "3-4 weeks", "milestone": "Production Engineer (fresher)",
          "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Use real timings you measured yourself, even from a small workshop or your college lab.", "Show the numbers before and after, and the rupee value."],
                       ["Real company data or photos without permission.", "Templates copied without your own data."],
                       ["A short video of a changeover before and after", "A balanced line chart on one page"]),
          "resources": [LEI, HAAS], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1-2 weeks",
          "framework": "Problem -> Data -> Root cause -> Countermeasure -> Result -> Standardise",
          "groups": groups(10, [("Rounds", ["Aptitude and technical written test", "Manufacturing processes and machines", "Lean, OEE and planning numbers",
                                            "Quality and problem-solving case", "Shop floor situation questions", "Explaining your own projects", "HR round"])]),
          "tips": tips(["Practise takt time, OEE, line balancing and cutting speed sums until you can do them in your head.", "Prepare two stories of solving a shop floor problem with data."],
                       ["Talking about lean only as words with no numbers.", "Saying you will 'push the operators harder' to raise output."],
                       ["Explaining how you would raise OEE on one machine", "Showing a kaizen sheet you made"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Run factory production and make it better every week: processes and machines, CNC, metrology, takt time and line balancing, lean, OEE and maintenance, cost and people. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Safe, right first time, on takt.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech or diploma in mechanical, production or industrial engineering, or a final-year student", "time": "5-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a trainee, supervisor or operator on a shop floor", "time": "3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already runs a line or a shift", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Graduate Engineer Trainee, Diploma Engineer Trainee, Shift Engineer, Process Engineer (manufacturing) and Industrial Engineer roles. Auto OEMs and suppliers in Pune, Chennai, NCR, Sanand and Hosur, plus electronics and consumer durables plants, hire freshers.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Run a line safely and report each shift", "Set speeds, feeds and CNC programs", "Measure parts and control inspection",
               "Plan production with takt time and line balancing", "Raise OEE with lean and TPM", "Cost an improvement and show its payback"],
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
QS["s1"] = ("mfgbase", [
    Q("e", "Which type of production makes very large volumes of one product on dedicated lines?", "Mass production", ["Job production", "Batch production", "Project production"],
      "Car engines and two-wheeler frames are mass produced."),
    Q("e", "In a product layout, machines are arranged...", "In the order the product needs them", ["By machine type in separate shops", "Wherever there is free floor space",
      "Around one fixed product, like a ship"], "Product layouts suit high-volume, low-variety work."),
    Q("e", "LOTO (lockout-tagout) is done...", "Before maintenance, to isolate all energy", ["After every shift, to count parts", "Before audits, to clean the area",
      "During breaks, to save electricity"], "Locked isolation stops a machine starting while someone works on it."),
    Q("e", "In the auto industry, a Tier 1 supplier...", "Supplies parts directly to the vehicle maker", ["Sells cars to customers", "Supplies only raw steel and coal to the big steel mills",
      "Repairs vehicles after sale"], "Tier 2 suppliers supply the Tier 1 companies."),
    Q("m", "A cellular layout groups...", "The machines needed for a family of similar parts", ["All lathes in one bay and all mills in another", "Only the newest machines, kept in a separate clean room",
      "Machines by their purchase date"], "Cells cut handling and waiting between machines."),
    Q("m", "A 'gemba walk' means...", "Going to the shop floor to see the work first-hand", ["Walking to a meeting room to review slides", "A yearly safety march around the factory with banners and slogans",
      "A visit to a supplier's office"], "Gemba is the real place where value is made."),
    Q("m", "A process sheet (route card) tells the shop floor...", "The sequence of operations, machines and tools", ["The operator's salary, grade and overtime for the month", "The price quoted to the customer",
      "The canteen menu for the shift"], "It is the recipe for making the part."),
    Q("m", "A part is shown as 2.5 inches on an old drawing. In millimetres that is...", "63.5 mm", ["25.4 mm", "6.35 mm", "65.0 mm"],
      "1 inch = 25.4 mm exactly; 2.5 x 25.4 = 63.5.", chk="F(5, 2) * F(254, 10)"),
    Q("h", "A shift planned 480 parts; it made 450, of which 18 were rejected. What share of the plan was met with good parts?", "90%",
      ["93.75%", "96%", "86%"], "Good parts = 432; 432 / 480 = 90%.", chk="F(450 - 18, 480) * 100"),
    Q("h", "An operator reports that a machine guard is broken but the shift is behind plan. What should you do?", "Stop the machine until the guard is fixed",
      ["Run it carefully until the shift ends", "Ask the operator to work slower for now", "Move a new operator to the machine"], "Safety comes before output, always."),
])
QS["s2"] = ("mfgproc", [
    Q("e", "Which machine is mainly used to make round parts like shafts?", "Lathe", ["Shaper", "Surface grinder", "Power press"], "The work rotates on a lathe."),
    Q("e", "Spot welding is common in...", "Car body sheet metal joining", ["Joining thick pipelines laid across long distances", "Casting engine blocks", "Machining gear teeth"],
      "Robots make thousands of spot welds on each car body."),
    Q("e", "A jig differs from a fixture because a jig...", "Also guides the cutting tool", ["Only holds the part loosely while it is being painted", "Is used only for welding", "Cannot be reused"],
      "Drill jigs have bushes that guide the drill."),
    Q("e", "Grinding is mainly used to...", "Get close tolerances and fine finish", ["Remove large amounts of metal fast in rough cutting", "Join two parts together", "Bend sheet metal"],
      "It is usually a finishing operation."),
    Q("m", "What spindle speed gives 150 m/min cutting speed on a 60 mm bar? (N = 1,000 V / (pi D))", "About 796 rpm", ["About 2,500 rpm", "About 250 rpm", "About 9,000 rpm"],
      "1,000 x 150 / (pi x 60) = 795.8 rpm.", chk="1000 * 150 / (pi * 60)"),
    Q("m", "A 100 mm long turning pass uses 0.2 mm/rev feed at 500 rpm. How long does the cut take?", "1 minute", ["0.1 minute", "10 minutes", "2.5 minutes"],
      "Time = length / (feed x rpm) = 100 / (0.2 x 500) = 1 minute.", chk="F(100) / (F(2, 10) * 500)"),
    Q("m", "Tool wear rises suddenly on a turning job after a new bar lot arrives. What should you check first?", "The hardness and material certificate of the new lot",
      ["The colour and brand of the coolant tank on the machine", "The operator's attendance", "The machine's paint condition"], "A material change often changes tool life."),
    Q("m", "Why are press tools used for brackets made 2 lakh times a year?", "They make each part in seconds at low cost", ["They need no maintenance at all",
      "They give the best finish of any process", "They are cheaper to build than any fixture"], "High tool cost is spread over high volume."),
    Q("h", "A tool lasts 400 parts and costs ₹1,200 including regrinds. What is the tool cost per part?", "₹3", ["₹0.33", "₹30", "₹12"],
      "1,200 / 400 = ₹3.", chk="F(1200, 400)"),
    Q("h", "Taylor's tool life rule is V x T^n = C. If n = 0.25 and cutting speed is halved, tool life becomes...", "16 times longer", ["2 times longer", "4 times longer",
      "8 times longer"], "T is proportional to (1/V)^(1/n) = 2^4 = 16.", chk="2 ** 4"),
])
QS["s3"] = ("mfgcnc", [
    Q("e", "In CNC code, G01 means...", "Straight-line move at a set feed", ["Rapid move to a position", "Clockwise arc at the programmed radius", "Spindle stop"],
      "G00 is rapid; G01 is linear feed; G02 and G03 are arcs."),
    Q("e", "M03 in most CNC programs...", "Starts the spindle clockwise", ["Ends the program", "Turns coolant off at the end of a cycle", "Changes the tool"], "M05 stops the spindle."),
    Q("e", "On a vertical machining centre, the Z axis is usually...", "Along the spindle, up and down", ["Left and right across the table", "Front to back of the table",
      "A rotary axis around X"], "Z is along the spindle axis."),
    Q("e", "A work offset such as G54 tells the machine...", "Where the part zero is", ["How fast to run the spindle", "Which coolant to use", "How many parts to make"],
      "It shifts the program's zero to the part's position on the table."),
    Q("m", "Why do a single-block dry run of a new program?", "To check moves safely before cutting metal", ["To warm the coolant", "To count tool changes so the job can be billed to the customer",
      "To save the program to the machine"], "Mistakes in a program can crash tools and spindles."),
    Q("m", "A tool length offset is used because...", "Each tool sticks out a different length", ["All tools are the same length", "The table moves only in X",
      "The program has no Z moves"], "The control adds each tool's length so Z positions stay correct."),
    Q("m", "Cutting moves total 180 mm at a feed of 120 mm/min, and rapids and tool changes take 30 seconds. What is the cycle time?", "2 minutes",
      ["1.5 minutes", "2.5 minutes", "3 minutes"], "180 / 120 = 1.5 min cutting + 0.5 min = 2 minutes.", chk="F(180, 120) + F(30, 60)"),
    Q("m", "What does CAM software do?", "Makes toolpaths and CNC code from a 3D model", ["Draws 2D sketches and prints them for the shop floor", "Schedules shift workers", "Measures parts on a CMM"],
      "A post-processor turns toolpaths into code for a given machine."),
    Q("h", "A part needs machining on 4 sides. Which machine usually does this in fewer setups?", "A horizontal machining centre with an indexing table",
      ["A manual lathe", "A vertical machining centre with a plain vice", "A pillar drill with a fixture"], "The rotary table presents each side to the spindle."),
    Q("h", "A CNC machine runs 20 hours a day; monitoring shows the spindle cuts for 11 of them. What is the spindle utilisation?", "55%", ["45%", "65%", "11%"],
      "11 / 20 = 55%.", chk="F(11, 20) * 100"),
])
QS["s4"] = ("mfgmetro", [
    Q("e", "The least count of a common metric micrometer is...", "0.01 mm", ["0.1 mm", "0.02 mm", "1 mm"], "0.5 mm pitch / 50 thimble divisions = 0.01 mm."),
    Q("e", "A go/no-go plug gauge checks a hole by...", "The go end entering and the no-go end not entering", ["Measuring the exact size of the hole in microns on a digital display",
      "Checking the hole's surface colour", "Marking the hole with paint"], "It gives a quick pass or fail."),
    Q("e", "A dial gauge is typically used to check...", "Runout and small height differences", ["Thread pitch", "Weight of the part", "Hardness of steel after heat treatment"],
      "The pointer shows small movements of the plunger."),
    Q("e", "Calibration of a gauge means...", "Comparing it with a traceable standard", ["Cleaning it with oil", "Painting its handle", "Locking it in a cupboard"],
      "Traceable calibration (for example from an NABL lab) keeps measurements trustworthy."),
    Q("m", "A vernier has 0.02 mm least count. The main scale reads 24 mm and the 17th vernier line matches. What is the reading?", "24.34 mm", ["24.17 mm", "24.017 mm",
      "25.70 mm"], "24 + 17 x 0.02 = 24.34 mm.", chk="24 + 17 * F(2, 100)"),
    Q("m", "Why not measure a part straight after a long machining cycle?", "Heat makes it larger than at room temperature", ["Hot parts weigh more", "The gauge reads backwards when the part is warm",
      "Hot parts are always softer"], "Metals expand when warm; measure at a stable temperature."),
    Q("m", "First-piece inspection is done...", "After a setup, before running the batch", ["Only at the end of the year", "Only when a customer complains",
      "After the batch is dispatched"], "It confirms the setup is right before parts pile up."),
    Q("m", "A gauge R&R study checks...", "How much of the variation comes from the measuring system", ["How fast the operator works", "How much the gauge cost compared with the budget for the year",
      "How many parts are scrapped"], "If the gauge varies too much, you cannot trust its readings."),
    Q("h", "A bore is specified as 30.000 to 30.033 mm. Readings are 30.012, 30.041 and 29.998. How many parts are out of tolerance?", "2", ["1", "0", "3"],
      "30.041 is above the upper limit; 29.998 is below the lower limit.",
      chk="sum(1 for x in (F('30.012'), F('30.041'), F('29.998')) if not F('30.000') <= x <= F('30.033'))"),
    Q("h", "A part tolerance is 0.05 mm. Using the common 10:1 rule, what resolution should the gauge have?", "0.005 mm", ["0.05 mm", "0.5 mm", "0.01 mm"],
      "The gauge should resolve one-tenth of the tolerance.", chk="F(5, 100) / 10"),
])
QS["s5"] = ("mfgplan", [
    Q("e", "Takt time is...", "Available time divided by customer demand", ["Time one operator takes to finish one part", "Total time from order to delivery", "Time a machine is down"],
      "Takt sets the pace the line must keep."),
    Q("e", "A bottleneck is...", "The step that limits the output of the whole line", ["The fastest machine on the line, which sets the speed for all", "The first step of the process", "The store room"],
      "Output can never be higher than the bottleneck's."),
    Q("e", "WIP stands for...", "Work in progress", ["Weekly inspection plan", "Worker incentive pay", "Waste in production"], "Parts started but not finished."),
    Q("e", "A kanban card...", "Signals that a part should be made or moved", ["Records an operator's leave, shift and overtime details", "Shows the machine's price", "Lists safety rules"],
      "Kanban pulls production based on use."),
    Q("m", "A plant runs 2 shifts of 8 hours with 30 minutes of breaks per shift. Daily demand is 450 parts. What is the takt time?", "2 minutes", ["2.13 minutes",
      "1.5 minutes", "4 minutes"], "Available = 2 x 450 = 900 min; 900 / 450 = 2 minutes.", chk="F(2 * (8 * 60 - 30), 450)"),
    Q("m", "Task times total 10 minutes and the takt time is 2.5 minutes. What is the least number of stations?", "4", ["3", "5", "25"],
      "10 / 2.5 = 4 stations at best.", chk="ceil(F(10) / F(5, 2))"),
    Q("m", "The line is set up with 5 stations at a 2.5 minute cycle and 10 minutes of total work. What is the balance efficiency?", "80%", ["100%", "75%", "125%"],
      "10 / (5 x 2.5) = 80%.", chk="F(10, 5 * F(5, 2)) * 100"),
    Q("m", "3 machines run 2 shifts of 450 minutes; each part takes 3 minutes. What is the daily capacity?", "900 parts", ["300 parts", "450 parts", "2,700 parts"],
      "3 x 2 x 450 / 3 = 900.", chk="3 * 2 * 450 // 3"),
    Q("h", "Daily use is 400 parts, replenishment lead time is 0.5 day, safety factor is 25% and each bin holds 50 parts. How many kanban bins are needed?", "5",
      ["4", "6", "10"], "400 x 0.5 x 1.25 / 50 = 5.", chk="F(400) * F(1, 2) * F(5, 4) / 50"),
    Q("h", "MRP: a fan needs 3 blades. 200 fans are due and 150 blades are in stock. How many blades must be ordered?", "450", ["600", "150", "50"],
      "Gross need 600 minus stock 150 = 450.", chk="200 * 3 - 150"),
])
QS["s6"] = ("mfglean", [
    Q("e", "In lean, TIMWOOD lists...", "The seven wastes", ["Seven safety rules", "Seven machine types", "Seven quality awards"],
      "Transport, inventory, motion, waiting, overproduction, over-processing and defects."),
    Q("e", "The 5S steps are Sort, Set in order, Shine, Standardise and...", "Sustain", ["Simplify", "Supervise", "Schedule"], "Sustain keeps the first four going."),
    Q("e", "SMED is a method to...", "Cut changeover time", ["Raise machine speed", "Hire more operators", "Order raw material"], "Single-minute exchange of die."),
    Q("e", "In a lean plant, kaizen means...", "Small, continuous improvement by everyone", ["A large one-time investment in new automation and robots", "A Japanese machine brand", "A yearly audit"],
      "Many small changes add up."),
    Q("m", "Which is an example of the waste 'overproduction'?", "Making 500 parts when the order is for 300", ["Waiting for a crane", "Walking to get tools",
      "Reworking a weld that failed the inspection check"], "Overproduction hides other problems and ties up cash."),
    Q("m", "In SMED, an 'external' step is one that...", "Can be done while the machine is still running", ["Must be done with the machine stopped", "Is done by an outside supplier at its own factory site",
      "Is done outside the factory"], "Move steps to external to shorten the stop."),
    Q("m", "A value stream map mainly shows...", "Material and information flow with times", ["The plant's electrical wiring", "The salary structure of each department and grade", "The canteen layout"],
      "It shows where lead time is wasted."),
    Q("m", "Jidoka means...", "Machines stop on their own when a problem occurs", ["Machines never stop for any reason", "Only robots do the work, with no operators on the line", "Inspection at the end only"],
      "Stop and fix, so defects do not flow on."),
    Q("h", "A changeover takes 60 minutes; 36 minutes are moved to external work. By what percentage does the machine stop shrink?", "60%", ["36%", "40%", "24%"],
      "36 / 60 = 60% shorter stop.", chk="F(36, 60) * 100"),
    Q("h", "Lead time is 12 days but value-added time is 3 hours. With 24-hour days, what is the value-added ratio?", "About 1%", ["About 25%", "About 12%", "About 3%"],
      "3 / (12 x 24) = 1.04%.", chk="F(3, 12 * 24) * 100"),
])
QS["s7"] = ("mfgoee", [
    Q("e", "OEE is the product of...", "Availability, performance and quality", ["Cost, speed and safety", "Output, energy and effort", "Availability, price and delivery"],
      "Each factor is a percentage."),
    Q("e", "Which is an availability loss?", "A 40-minute breakdown", ["Running slower than the ideal speed", "Making scrap parts", "Short idling stops"],
      "Breakdowns and setups cut availability."),
    Q("e", "Preventive maintenance is done...", "On a schedule, before failure", ["Only after a breakdown", "Only when a customer complains", "Only during audits"],
      "Planned care avoids surprise stops."),
    Q("e", "MTTR stands for...", "Mean time to repair", ["Machine total time running", "Maximum time to reach", "Mean time to replace tools"], "Lower MTTR means faster recovery."),
    Q("m", "Planned time 480 min, downtime 60 min, ideal cycle 1 min/part, 378 parts made, 360 good. What is the OEE?", "75%", ["87.5%", "90%", "79%"],
      "OEE = good parts x ideal cycle / planned time = 360 / 480.", chk="F(360 * 1, 480) * 100"),
    Q("m", "A machine ran 420 minutes and failed 3 times. What is its MTBF?", "140 minutes", ["420 minutes", "126 minutes", "1,260 minutes"],
      "MTBF = running time / failures = 420 / 3.", chk="F(420, 3)"),
    Q("m", "In TPM, autonomous maintenance means...", "Operators do daily cleaning, checks and lubrication", ["Maintenance staff run production", "Machines repair themselves using built-in sensors and software",
      "Outside vendors do all upkeep"], "Operators spot early signs of trouble."),
    Q("m", "Which QC tool best shows the few causes behind most downtime?", "Pareto chart", ["Scatter diagram", "Flow chart", "Histogram"], "Sort losses from largest to smallest."),
    Q("h", "Availability is 90% and quality is 98%. What performance is needed for an OEE of 85%?", "About 96%", ["About 85%", "About 92%", "About 99%"],
      "0.85 / (0.90 x 0.98) = 0.964.", chk="F(85, 100) / (F(90, 100) * F(98, 100)) * 100"),
    Q("h", "In an 8D, what comes right after containing the problem?", "Finding and verifying the root cause", ["Closing the report", "Thanking the team and closing the meeting with a summary note", "Training new joiners"],
      "D3 contains; D4 finds the root cause; D5 and D6 fix and verify."),
])
QS["s8"] = ("mfgcost", [
    Q("e", "On the shop floor, a near miss is...", "An event that could have hurt someone but did not", ["A part slightly out of tolerance", "A delivery missed by one day",
      "A target almost reached"], "Reporting near misses prevents real injuries."),
    Q("e", "A daily production meeting should mainly cover...", "Yesterday's output, losses, safety and today's actions", ["Everyone's weekend plans",
      "A full review of the year's budget and capex with finance", "Only the canteen issues"], "Short, data-led, action-based."),
    Q("e", "In NPI, a 'pilot run' is...", "A small trial batch before full production", ["The first shift of a new worker", "A test of the fire alarm",
      "A sales demo for customers"], "It proves the process before volume."),
    Q("e", "A control plan lists...", "What to check, how, how often and the reaction", ["Who gets a bonus", "Which suppliers to pay first", "The plant's holiday list"],
      "It keeps the process in control."),
    Q("m", "Material ₹80, machining 6 minutes at ₹900 per machine hour, and ₹10 overhead. What is the cost per part?", "₹180", ["₹170", "₹990", "₹90"],
      "Machining = 6 / 60 x 900 = ₹90; 80 + 90 + 10 = ₹180.", chk="80 + F(6, 60) * 900 + 10"),
    Q("m", "A fixture costing ₹6 lakh saves ₹25,000 a month. What is the simple payback period?", "24 months", ["4 months", "12 months", "36 months"],
      "6,00,000 / 25,000 = 24 months.", chk="F(600000, 25000)"),
    Q("m", "Output is 1,200 parts a shift; each part needs 4 operator-minutes; a shift has 450 working minutes. How many operators are needed?", "11", ["10", "12", "9"],
      "1,200 x 4 / 450 = 10.7, round up to 11.", chk="ceil(F(1200 * 4, 450))"),
    Q("m", "A process change is proposed to save time. What must happen before it runs?", "Review, update the PFMEA and work instruction, then approve",
      ["Start it on night shift quietly", "Ask only the operator who suggested it", "Run it now and update the papers at the next yearly audit"], "Uncontrolled changes create defects."),
    Q("h", "A compressor leak wastes 5 kW for 6,000 hours a year at ₹8 per kWh. What does it cost per year?", "₹2,40,000", ["₹24,000", "₹48,000", "₹4,80,000"],
      "5 x 6,000 x 8 = ₹2,40,000.", chk="5 * 6000 * 8"),
    Q("h", "Two operators on different shifts make the same defect at one station. What is the best response?", "Look for a process cause and add error-proofing",
      ["Warn both operators in writing", "Move both to another line", "Add one more final inspector at the end of the line only"], "Repeat errors across people point to the process."),
])
QS["s9"] = ("mfgproj", [
    Q("e", "What makes a production project convincing?", "Measured data before and after, and what you changed", ["A long essay on the history of lean and the Toyota Production System", "Photos of machines only",
      "A copied kaizen sheet"], "Show the change and its measured effect."),
    Q("m", "Which line about a production project is strongest?", "Cut changeover from 48 to 19 minutes with SMED over 3 weeks", ["Did a SMED project", "Know lean manufacturing",
      "Very interested in production and keen to learn on the shop floor"], "Specific numbers and time make it believable."),
    Q("e", "Where can you get real timings for a line balancing project without a factory job?", "Your college workshop, a local unit or your own timed study",
      ["Copy timings from a random website", "Guess the timings", "Use a competitor's internal data"], "Measured data shows real effort."),
    Q("m", "How should you explain your OEE dashboard in an interview?", "Problem -> data -> root cause -> countermeasure -> result",
      ["Read each formula aloud", "Show only the chart colours", "Talk about the Excel shortcuts and formulas used to build the sheet"], "Structure shows how you think."),
    Q("h", "The interviewer asks how your line balance changes if demand rises 25%. Best answer?", "Recompute takt, rebalance stations and check the bottleneck",
      ["Nothing changes", "Ask operators to work faster", "Add overtime on every shift with no other changes to the line"], "Takt changes with demand, so the balance must change."),
])

TASKS = {
    "s1": ["Draw the layout of a workshop you can visit (college lab or local unit) and mark the flow of one part from raw material to dispatch.",
           "Make a shift production report template: plan, actual, rejects, downtime with reasons, safety and actions."],
    "s2": ["Make a speeds and feeds table for turning mild steel, aluminium and stainless steel with a carbide insert from a maker's catalogue.",
           "Watch a full cycle of one machine (lathe, press or welder) and write its process steps, tools and checks."],
    "s3": ["Write a CNC turning program for a stepped shaft with a chamfer and a groove and simulate it in a free simulator or CAM tool.",
           "Make a setup sheet for that job: work offset, tools, offsets, first-piece checks and cycle time."],
    "s4": ["Measure 10 parts (bolts, pins or bushes) with a vernier and a micrometer, record readings and check them against a drawing tolerance.",
           "Write an inspection check sheet for a turned part with first-piece, in-process and final checks."],
    "s5": ["Take 12 assembly tasks with times and precedence, compute takt for a given demand and balance them into stations with a chart.",
           "Make a weekly production plan in Excel for 3 products on 2 machines with capacity checks and a bottleneck note."],
    "s6": ["Do a 5S on a shared space (lab bench, store shelf) with before and after photos and a standard to sustain it.",
           "Map the value stream of a simple process you can observe (a canteen order, a print shop job) with times and wastes."],
    "s7": ["Build an OEE sheet for one machine over 10 days with downtime reasons, a Pareto of losses and the OEE trend.",
           "Write a preventive maintenance checklist for a lathe or a compressor with daily, weekly and monthly tasks."],
    "s8": ["Cost a small part (material, machining, overhead) and show how a cycle time cut changes cost per part in rupees.",
           "Write a one-page kaizen sheet for a made-up improvement with problem, root cause, change, result and savings per month."],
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
