#!/usr/bin/env python3
"""Quantity Surveyor / Estimation Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/quantity-surveyor.py            write both files
python3 scripts/paths/quantity-surveyor.py --verify   also check every number question by running it
"""

import json
import math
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


def tips(pro, avoid, edge):
    return {"pro": pro, "avoid": avoid, "edge": edge}


def projects_step(projects, tp, resources, milestone, time="3-4 weeks", demo="Photos, drawings or video link"):
    return {"n": 9, "title": "Projects", "time": time, "milestone": milestone,
            "note": "A project ticks only when you add its link (files or drawings) and a short video or photos link.", "demoLabel": demo,
            "projects": projects, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
            "tips": tp, "resources": resources, "id": "s9"}


def interview_step(framework, rounds, tp):
    return {"n": 10, "title": "Interview preparation on Nm7", "time": "1 week", "framework": framework,
            "groups": groups(10, [("Rounds", rounds)]), "tips": tp,
            "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                          nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
            "id": "s10", "milestone": "", "note": ""}


def P(title, brief):
    return {"id": f"s9-{sl(title)}", "title": title, "brief": brief}


NPTEL = web("NPTEL free engineering courses (IITs and IISc)", "https://nptel.ac.in/")
NPTELYT = yt("NPTEL", "nptelhrd")
BIS = web("Bureau of Indian Standards (IS codes, NBC)", "https://www.bis.gov.in/")
CPWD = web("CPWD: specifications, schedules of rates and manuals", "https://cpwd.gov.in/")

# Q(level, question, correct, [3 wrong], why, chk=None)
# chk: a Python expression that must equal the first number in the correct option.
LV = {"e": "easy", "m": "medium", "h": "hard"}
SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, chk=None):
    q = q.replace("...", "…")
    return dict(level=LV[level], q=q, correct=correct, wrong=wrong, why=why, chk=chk)

ROLE = "quantity-surveyor"
TITLE = "Quantity Surveyor / Estimation Engineer"
SHIFT = 2

# ---------------------------------------------------------------- roadmap

AUTODESK = web("Autodesk Learn: free AutoCAD lessons", "https://www.autodesk.com/learn")
RICS = web("RICS: quantity surveying and cost management", "https://www.rics.org/")
COURSERA_CM = web("Columbia: Construction Management (Coursera, free to audit)", "https://www.coursera.org/specializations/construction-management")
XL = web("Excel help and learning (Microsoft)", "https://support.microsoft.com/en-us/excel")
MSP = web("Microsoft Project help", "https://support.microsoft.com/en-us/project")
GURU = yt("Civil Guruji", "CivilGuruji", "Hindi")
LEILA = yt("Leila Gharani", "LeilaGharani")
EXCELISFUN = yt("ExcelIsFun", "excelisfun")
PRAC = yt("Practical Engineering", "PracticalEngineeringChannel")

S = []
S.append(step(1, "Quantity surveying basics", "2 weeks",
    [("Core", ["What a QS and estimation engineer does", "Pre-contract and post-contract work", "Reading architectural and structural drawings for quantities",
               "Units of measurement: cum, sqm, rmt, kg, nos", "What a BOQ is", "Specifications and how they link to items", "IS 1200 as the measurement reference"]),
     ("Advanced", ["Kinds of employers: contractors, developers, consultants, CPWD and PWD", "Cost of a building: where the money goes", "QS on building vs road and infra projects",
                   "Professional bodies and courses: RICS, NICMAR and others", "Ethics: honest measurement"])],
    tips(["Pick one small house drawing and take off every item you can see; repeat until it feels easy.", "Write the unit next to every number you calculate."],
         ["Measuring from a drawing without checking its revision.", "Mixing sqm and sqft in one sheet."],
         ["A take-off sheet anyone can follow line by line", "Knowing which items cost the most in a typical building"]),
    [CPWD, BIS, RICS, COURSERA_CM, GURU],
    note="QS jobs reward accuracy, clear working sheets and knowing the contract."))
S.append(step(2, "Measurement of building works", "3-4 weeks",
    [("Core", ["Earthwork in excavation and filling", "PCC and RCC by member", "Brickwork and blockwork", "Centre line method", "Long wall and short wall method",
               "Plastering and painting areas", "Flooring, skirting and tiling"]),
     ("Advanced", ["Deductions for openings: the measurement rules", "Formwork (shuttering) areas", "Doors, windows and joinery schedules", "Waterproofing items",
                   "Measurement sheets: the dimension paper format"])],
    tips(["Measure in the same order every time: substructure, superstructure, finishes, services.", "Keep a separate column for deductions so checks are easy."],
         ["Counting corners twice in wall lengths.", "Forgetting skirting, sills and chajjas because they are small."],
         ["A take-off that a checker can verify in minutes", "Matching your quantities to a senior's within 2%"]),
    [BIS, CPWD, XL, GURU, LEILA],
    milestone="Trainee QS, Junior Estimation Engineer"))
S.append(step(3, "Reinforcement quantities and BBS", "2-3 weeks",
    [("Core", ["Unit weight of bars: D squared by 162", "Taking off steel from drawings", "Bar bending schedule for beams, columns and slabs", "Laps, hooks and bend deductions",
               "Steel by diameter summary", "Steel ratios in kg per cubic metre", "Checking a contractor's BBS"]),
     ("Advanced", ["Couplers and their measurement", "Structural steel take-off in kg", "Binding wire and wastage allowances", "Steel reconciliation",
                   "BBS in Excel with formulas"])],
    tips(["Summarise steel by diameter; purchase and billing both need it.", "Compare kg per cubic metre for each member type to catch big errors."],
         ["Billing steel by BBS weight without checking what is in the drawing.", "Using rounded unit weights for large quantities without saying so."],
         ["A BBS sheet that totals steel by member and diameter", "Spotting an inflated BBS before it is billed"]),
    [BIS, XL, EXCELISFUN, GURU]))
S.append(step(4, "Estimates: approximate and detailed", "2-3 weeks",
    [("Core", ["Types of estimates", "Plinth area rate method", "Cubic content method", "Detailed estimate", "Abstract of cost", "Material constants: cement, sand, aggregate, bricks",
               "Contingencies and work-charged items"]),
     ("Advanced", ["Estimates for road works", "Estimating services: plumbing and electrical in short", "Cost per square foot for real estate projects",
                   "Life-cycle cost in short", "Benchmarking against past projects"])],
    tips(["Start every estimate with a list of assumptions and exclusions.", "Cross-check a detailed estimate with a plinth area rate; a big gap means a missed item."],
         ["Copying old rates without updating for location and year.", "Forgetting external works such as compound wall, drains and paving."],
         ["An estimate within a few percent of the final cost", "A clear abstract a client can read on one page"]),
    [CPWD, BIS, XL, COURSERA_CM, GURU]))
S.append(step(5, "Rate analysis", "3 weeks",
    [("Core", ["What rate analysis is", "Material cost per unit of work", "Labour and productivity", "Machinery and hire charges", "Overheads and profit",
               "Schedules of rates: CPWD DSR and state SORs", "Analysis of rates (DAR) as a model"]),
     ("Advanced", ["Market rate analysis", "Lead and lift", "Carriage and wastage", "Taxes in rate analysis as a concept (GST)", "Rate analysis for road items"])],
    tips(["Build each rate from quantity per unit x unit price; never guess a lump sum.", "Check labour outputs with your site team, not only the book."],
         ["Using a state SOR rate for another state's project.", "Adding overheads twice: once in labour and again at the end."],
         ["A rate analysis sheet that updates when you change a material price", "Defending a rate in a negotiation with numbers"]),
    [CPWD, XL, LEILA, GURU]))
S.append(step(6, "BOQ, tendering and contracts", "3 weeks",
    [("Core", ["Preparing a BOQ with item descriptions", "Tender documents", "Bid preparation and pricing", "Item rate, lump sum, percentage rate and EPC contracts",
               "Earnest money and performance security", "Comparative statements of bids", "Contract conditions: what the QS reads first"]),
     ("Advanced", ["FIDIC and standard contract forms in short", "Liquidated damages and defect liability period", "Pre-bid queries", "Subcontract packages",
                   "E-tendering portals: how they work"])],
    tips(["Write BOQ descriptions so that a bidder cannot price them two ways.", "Compare bids item by item, not only the total."],
         ["Leaving 'as directed' items with no quantity.", "Ignoring unusually low rates in a bid; they lead to claims later."],
         ["A comparative statement that shows the real lowest bid", "A BOQ with no disputes in the first RA bill"]),
    [CPWD, COURSERA_CM, RICS, XL],
    milestone="QS Engineer, Estimation Engineer"))
S.append(step(7, "Billing, variations and cost control", "3-4 weeks",
    [("Core", ["Measurement book entries", "Running account (RA) bills to the client", "Subcontractor and labour contractor bills", "Variations and extra items",
               "Deviation statements", "Retention, advances and recoveries", "Material reconciliation"]),
     ("Advanced", ["Price escalation clauses", "Claims and their records", "Cost reports: budget vs actual", "Cash flow forecasts", "Earned value: CPI and SPI"])],
    tips(["Keep backup for every billed quantity: MB page, drawing and photos.", "Raise variation notices as soon as scope changes, not at the final bill."],
         ["Billing ahead of work done to help cash flow.", "Paying a subcontractor more than the client paid for the same quantity without a reason."],
         ["An RA bill certified without cuts", "A cost report that warns of overrun months early"]),
    [CPWD, XL, MSP, RICS, LEILA],
    milestone="Billing Engineer, Senior QS"))
S.append(step(8, "Tools: Excel, CAD take-off and reports", "2-3 weeks",
    [("Core", ["Excel formulas for take-off sheets", "SUMIFS and pivot tables for BOQ summaries", "Measuring lengths and areas in AutoCAD", "PDF take-off tools in short",
               "Bill and BOQ templates", "Quantity reports for site and management", "Version control of estimates"]),
     ("Advanced", ["5D BIM: quantities from Revit models in short", "Dedicated estimating software (CostX, Candy and similar) in short", "MS Project or Primavera for cash flow",
                   "Dashboards for cost reports", "Checking formulas and locking cells"])],
    tips(["Keep inputs, calculations and summaries on separate sheets.", "Lock formula cells before sharing a BOQ with bidders."],
         ["Typing numbers over formulas.", "Emailing ten versions of an estimate with no version numbers."],
         ["A BOQ workbook that totals itself and flags errors", "Measuring a full floor plan in AutoCAD in under an hour"]),
    [XL, AUTODESK, LEILA, EXCELISFUN, MSP]))

PROJECTS = [
    P("Detailed estimate of a G+1 house", "Take a made-up G+1 house drawing, prepare measurement sheets for all civil items, an abstract of cost in rupees and a list of assumptions."),
    P("Rate analysis for five items", "Prepare rate analysis for PCC, RCC M25, brickwork, internal plaster and vitrified tiles with material, labour, machinery, overheads and profit."),
    P("BOQ and bid comparison", "Write a BOQ of 25 items for a small commercial building, price it with three made-up bids and prepare a comparative statement with your recommendation."),
    P("RA bill and variation pack", "Prepare two RA bills for your house project with MB extracts, an extra item, a deviation statement, retention and recoveries."),
]
S.append(projects_step(PROJECTS,
    tips(["Show your measurement sheets, not only totals.", "Use realistic rupee rates and note where each came from."],
         ["Real tender documents shared without permission.", "Totals with no units or no item descriptions."],
         ["A 2-minute video walking through your estimate workbook", "A checker can trace any total back to a drawing"]),
    [XL, CPWD], "QS / Estimation Engineer (fresher)", demo="Workbook, PDF or video link"))
S.append(interview_step("Item -> Drawing -> Measurement -> Rate -> Amount -> Check",
    ["HR and self-introduction", "Measurement and take-off test", "Rate analysis questions", "BOQ, tender and contract basics",
     "Billing and variation situations", "Excel test and explaining your projects"],
    tips(["Practise taking off a small plan in 30 minutes with clear working.", "Revise steel unit weights, centre line method and the parts of a rate analysis."],
         ["Saying a rate without explaining what is included.", "Ignoring deductions and openings in a quick take-off."],
         ["Explaining how you would handle a disputed quantity", "Building a quick rate in Excel during the interview"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Estimate materials and costs for construction projects: measurement of works, steel and BBS, estimates, rate analysis, BOQ and tenders, billing, variations, cost control and Excel and CAD take-off. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Measure twice, bill once.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech or diploma in civil engineering, or final-year student", "time": "4-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a site, billing or junior QS engineer", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already prepares estimates or client bills", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Billing Engineer, Planning and Billing trainee, Tendering Engineer, Cost Controller trainee and Site Engineer roles. Contractors, real estate developers, cost consultancies and infra companies hire QS freshers in most cities, and Indian QS engineers are also hired by Gulf consultancies.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Take off quantities from drawings by standard methods", "Prepare BBS and steel summaries", "Prepare approximate and detailed estimates",
               "Do rate analysis from first principles", "Prepare BOQs and compare bids",
               "Prepare RA bills, variations and cost reports"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("qsbasic", [
    Q("e", "What is a bill of quantities (BOQ)?", "A list of work items with descriptions, units and quantities, priced by bidders",
      ["A list of the workers on site with their bank details, used for paying weekly wages", "A drawing that shows the column layout of the building", "A bank guarantee that bidders submit with a tender"],
      "The BOQ is the priced list that most contracts are built on."),
    Q("e", "Which unit is usually used for RCC work in a BOQ?", "Cubic metre", ["Running metre", "Square metre", "Number"],
      "Concrete is measured by volume."),
    Q("e", "Which unit is usually used for plastering in a BOQ?", "Square metre", ["Cubic metre", "Kilogram", "Running metre"],
      "Plaster is measured by area of surface."),
    Q("e", "Which Indian Standard is the usual reference for the method of measurement of building and civil works?", "IS 1200", ["IS 456", "IS 800", "IS 875"],
      "IS 1200 has parts for each kind of work."),
    Q("m", "Pre-contract QS work mainly includes...", "Estimates, BOQ preparation, tender documents and bid comparison",
      ["RA bills, variations, MB entries, the final account and recovering retention money", "Concrete testing, cube results and pour cards", "Payroll, attendance and leave records"],
      "Post-contract work covers billing and variations."),
    Q("m", "A drawing in your take-off is Rev 3 but the latest issued is Rev 5. What should you do?", "Get Rev 5 and redo or check the affected quantities",
      ["Continue with Rev 3 and adjust in the final bill", "Average the quantities from both revisions", "Use whichever revision gives the larger quantity"],
      "Quantities must match the current drawings."),
    Q("m", "A room is 4.2 m x 3.6 m. What is its floor area in square feet (1 decimal)?", "162.8 sq ft", ["151.2 sq ft", "15.1 sq ft", "175.4 sq ft"],
      "4.2 x 3.6 = 15.12 sq m x 10.764 = 162.8 sq ft.", chk="F(42, 10) * F(36, 10) / F(3048, 10000) ** 2"),
    Q("m", "In a typical RCC building, which two items usually take the largest share of civil cost?", "Concrete and reinforcement steel", ["Paint and door handles",
      "Site office stationery and tea", "Survey pegs and line dori"], "Structure is the biggest civil cost head."),
    Q("h", "A contractor asks you to add 5% to measured quantities 'for wastage' in the client bill. What is right?", "Bill the measured net quantity; wastage is already priced into the rate",
      ["Add it, since every site has some wastage", "Add it only for steel and cement items", "Add it but hide it inside an extra item"],
      "Rates include normal wastage; billing is on net measured work."),
    Q("h", "An item reads 'Brickwork in CM 1:6 in superstructure' with no thickness or floor level. What problem can this cause?", "Bidders may price it differently, leading to disputes later",
      ["No problem at all, because all brickwork costs the same on every floor and thickness", "It makes the BOQ shorter, which bidders prefer", "It forces bidders to quote a lower rate"],
      "Clear descriptions avoid different interpretations."),
])
QS["s2"] = ("qsmeas", [
    Q("e", "In the centre line method, wall quantities are found from...", "The total centre line length of walls x thickness x height",
      ["The outer perimeter of the building only, ignoring all the inner walls", "The floor area x number of floors", "The number of doors and windows"],
      "Centre line length works when wall sections are the same."),
    Q("e", "Earthwork in excavation is usually measured in...", "Cubic metres", ["Square metres", "Kilograms", "Running metres"],
      "Excavation is a volume."),
    Q("e", "Skirting is usually measured in...", "Running metres", ["Cubic metres", "Kilograms", "Square kilometres"],
      "It is a narrow strip measured by length (or area, if the BOQ says so)."),
    Q("e", "Why is a deductions column kept on a measurement sheet?", "So openings and overlaps are subtracted clearly and can be checked",
      ["So the sheet looks longer and more detailed", "So the contractor gets paid extra for every door and window opening left", "Because every item must have a negative entry"],
      "Clear deductions make checking easy."),
    Q("m", "A one-room building has centre line dimensions 10 m x 6 m. Walls are 0.23 m thick and 3 m high. What is the brickwork volume (no openings)?",
      "22.08 cubic metres", ["13.8 cubic metres", "44.16 cubic metres", "41.4 cubic metres"], "Centre line 2 x (10 + 6) = 32 m x 0.23 x 3 = 22.08.", chk="2 * (10 + 6) * F(23, 100) * 3"),
    Q("m", "Trench excavation for the same building: centre line 32 m, trench 0.9 m wide and 1.0 m deep. What volume?", "28.8 cubic metres",
      ["32.0 cubic metres", "2.88 cubic metres", "25.6 cubic metres"], "32 x 0.9 x 1.0 = 28.8.", chk="32 * F(9, 10) * 1"),
    Q("m", "A room 5 m x 4 m is tiled with 600 x 600 mm tiles. How many tiles are needed before wastage (round up)?", "56 tiles", ["20 tiles", "34 tiles", "60 tiles"],
      "20 / 0.36 = 55.6, so 56.", chk="math.ceil(F(20, 1) / F(36, 100))"),
    Q("m", "A beam is 0.3 m wide, 0.6 m deep and 5 m long. Formwork is on both sides and the bottom (ignore the slab). What is the formwork area?", "7.5 square metres",
      ["9.0 square metres", "4.5 square metres", "6.0 square metres"], "Sides 2 x 0.6 x 5 = 6.0 + bottom 0.3 x 5 = 1.5 = 7.5.", chk="2 * F(6, 10) * 5 + F(3, 10) * 5"),
    Q("h", "In the long wall and short wall method, how is the long wall length usually taken?", "Centre-to-centre length plus one wall thickness (out-to-out)",
      ["Centre-to-centre length minus one wall thickness", "Only the inside clear length of the room, measured between the plastered faces", "The length of the longest diagonal of the plan"],
      "Long walls are measured out-to-out; short walls in-to-in."),
    Q("h", "Twelve columns are 0.3 m x 0.45 m and 3.0 m high each. What is their total concrete volume (2 decimals)?", "4.86 cubic metres",
      ["0.41 cubic metres", "5.40 cubic metres", "8.10 cubic metres"], "0.3 x 0.45 x 3 = 0.405 x 12 = 4.86.", chk="F(3, 10) * F(45, 100) * 3 * 12"),
])
QS["s3"] = ("qssteel", [
    Q("e", "What is the unit weight of a 10 mm bar using D squared / 162 (2 decimals)?", "0.62 kg/m", ["0.89 kg/m", "0.39 kg/m", "1.00 kg/m"],
      "100 / 162 = 0.617 kg/m.", chk="F(100, 162)"),
    Q("e", "In which unit is reinforcement steel usually billed?", "Kilogram or metric tonne", ["Cubic metre", "Square metre", "Number of bars"],
      "Steel is paid by weight."),
    Q("e", "Why is a steel summary prepared by bar diameter?", "Purchase, cutting and billing all work by diameter", ["Because drawings never show diameters",
      "To make the BBS look shorter", "Because all bar sizes weigh the same per metre, so one total is enough"], "Each diameter is bought and checked separately."),
    Q("e", "What is a common check on a contractor's BBS?", "Compare bar counts and lengths with the structural drawings", ["Check the colour of the paint on the bars",
      "Check how many pages the BBS has", "Check the brand of the bending machine"], "The BBS must match the drawing."),
    Q("m", "Thirty 20 mm bars, each 6 m long. What is their weight (1 decimal) using D squared / 162?", "444.4 kg", ["222.2 kg", "555.6 kg", "246.9 kg"],
      "400 / 162 = 2.469 kg/m x 180 m = 444.4 kg.", chk="F(400, 162) * 180"),
    Q("m", "Slabs on a floor total 60 cubic metres. Using an expected steel ratio of 85 kg per cubic metre, about how much steel is expected?", "5.1 tonnes",
      ["51 tonnes", "0.51 tonnes", "8.5 tonnes"], "60 x 85 = 5,100 kg.", chk="F(60 * 85, 1000)"),
    Q("m", "A column BBS shows 45 kg of steel per cubic metre of concrete, while similar columns on the project are around 180 kg per cubic metre. What should you do?",
      "Check the take-off for missing bars, laps or ties before accepting it", ["Accept it, since a lower steel number saves the client money and nobody will check it later",
      "Double it so it matches the other columns", "Ask the site to add bars to match the BBS"], "Big ratio gaps point to take-off errors."),
    Q("m", "Lap lengths in a BBS should come from...", "The drawing notes or the design, as specified for that bar", ["Whatever length the bar bender prefers, based on his experience on earlier sites",
      "A fixed 300 mm for every bar size", "The length of offcuts left in the yard"], "Laps are a design requirement."),
    Q("h", "Steel received is 82.4 t, steel in BBS of completed work is 78.0 t and stock on site is 2.6 t. What is the wastage as a percentage of BBS weight (1 decimal)?",
      "2.3%", ["5.6%", "3.3%", "1.8%"], "82.4 - 78.0 - 2.6 = 1.8 t; 1.8 / 78.0 = 2.31%.", chk="(F(824, 10) - 78 - F(26, 10)) / 78 * 100"),
    Q("h", "A slab bar is 5.0 m between ends and has two 90-degree bends at 12 mm diameter. Using 2d per 90-degree bend, what is its cutting length (3 decimals)?", "4.952 m",
      ["5.048 m", "4.976 m", "5.000 m"], "5.0 - 2 x 2 x 0.012 = 4.952 m.", chk="5 - 2 * 2 * F(12, 1000)"),
])
QS["s4"] = ("qsest", [
    Q("e", "The plinth area rate method estimates cost by...", "Built-up (plinth) area x a rate per square metre", ["Number of floors x number of rooms x an average cost per room",
      "Concrete volume x steel weight", "Height x number of windows"], "Quick estimate for early budgeting."),
    Q("e", "An abstract of cost lists...", "Each item's quantity, rate and amount, with the total", ["Only the drawings and their revision numbers",
      "The labour attendance for each day", "The list of approved brands"], "It turns measurements into money."),
    Q("e", "Why are contingencies added to an estimate?", "To cover small unforeseen items and price changes", ["To pay the estimator and the QS team a bonus at the end of the job",
      "To replace the need for rate analysis", "To increase the contractor's profit"], "Estimates cannot foresee everything."),
    Q("e", "A detailed estimate is prepared from...", "Full drawings, measurements of each item and rates", ["A rough area and a rate per sq ft only",
      "Photos of a similar building", "The number of flats in the project"], "It is item-by-item."),
    Q("m", "A house has a plinth area of 150 sq m. With a plinth area rate of ₹18,000 per sq m, what is the estimate?", "₹27,00,000", ["₹2,70,000", "₹18,00,000", "₹1,20,000"],
      "150 x 18,000 = 27,00,000.", chk="150 * 18000"),
    Q("m", "A warehouse is 40 m x 25 m in plan and 8 m high. At ₹2,500 per cubic metre (cubic content method), what is the estimate?", "₹2,00,00,000",
      ["₹25,00,000", "₹20,00,000", "₹2,50,00,000"], "40 x 25 x 8 = 8,000 cubic metres x 2,500 = 2 crore.", chk="40 * 25 * 8 * 2500"),
    Q("m", "Using about 500 modular bricks per cubic metre (with mortar) and 5% wastage, how many bricks are needed for 12 cubic metres of brickwork?", "6,300 bricks",
      ["6,000 bricks", "5,700 bricks", "6,500 bricks"], "12 x 500 = 6,000 x 1.05 = 6,300.", chk="12 * 500 * F(105, 100)"),
    Q("m", "A detailed estimate is 25% higher than the plinth area estimate for the same building. What is a sensible first step?", "Look for items that are double counted or not in the plinth rate, such as external works",
      ["Accept the higher figure without checking, since detailed estimates are never wrong", "Cut 25% from every item rate", "Use the lower figure so the client is happy"],
      "Find the reason for the gap."),
    Q("h", "Civil work items total ₹80,00,000. Add 3% contingencies and then 2% for work-charged establishment on the civil total. What is the final estimate?", "₹84,00,000",
      ["₹82,40,000", "₹84,04,800", "₹81,60,000"], "3% + 2% of 80 lakh = 4 lakh; 80 + 4 = 84 lakh.", chk="80_00_000 * F(105, 100)"),
    Q("h", "A road estimate needs earthwork for an embankment 100 m long, 2 m high, top width 10 m, side slopes 2 horizontal : 1 vertical. What volume?", "2,800 cubic metres",
      ["2,000 cubic metres", "3,600 cubic metres", "1,400 cubic metres"], "Bottom width = 10 + 2 x 2 x 2 = 18; area = (10 + 18) / 2 x 2 = 28 sq m x 100 = 2,800.",
      chk="F(10 + 18, 2) * 2 * 100"),
])
QS["s5"] = ("qsrate", [
    Q("e", "Rate analysis works out...", "The cost of one unit of an item from materials, labour, machinery, overheads and profit",
      ["The interest rate the bank charges on the construction loan taken for the project", "The speed at which concrete sets", "The salary rate of the project manager"],
      "It builds a unit rate from its parts."),
    Q("e", "CPWD DSR is...", "The Delhi Schedule of Rates published by CPWD", ["A design software for steel structures",
      "A safety rule book for scaffolding", "A road code from the Indian Roads Congress"], "Many departments use it as a base for estimates."),
    Q("e", "Labour output in rate analysis means...", "How much work a gang does per day, such as cubic metres of brickwork", ["The number of hours a worker spends on site each day, including breaks and travel",
      "The wage paid per hour of overtime", "The size of the labour colony"], "Output drives labour cost per unit."),
    Q("e", "Lead in rate analysis refers to...", "The distance materials are carried from source or stack to the work", ["The lead metal content allowed in the paints and primers used on site",
      "The person leading the labour gang", "The first item in the BOQ"], "Longer lead adds carriage cost."),
    Q("m", "For 1 cubic metre of an item: materials ₹4,200, labour ₹1,300, machinery ₹500. Add 15% for overheads and profit. What is the rate?", "₹6,900 per cubic metre",
      ["₹6,000 per cubic metre", "₹6,750 per cubic metre", "₹7,200 per cubic metre"], "6,000 x 1.15 = 6,900.", chk="(4200 + 1300 + 500) * F(115, 100)"),
    Q("m", "A gang of 1 mason (₹900/day) and 2 helpers (₹600/day each) lays 1.5 cubic metres of brickwork a day. What is the labour cost per cubic metre?", "₹1,400",
      ["₹2,100", "₹1,000", "₹1,800"], "(900 + 1,200) / 1.5 = 1,400.", chk="F(900 + 2 * 600, 1) / F(15, 10)"),
    Q("m", "Cement costs ₹380 per bag and an item needs 6.4 bags per cubic metre. What is the cement cost per cubic metre?", "₹2,432", ["₹2,280", "₹2,560", "₹594"],
      "6.4 x 380 = 2,432.", chk="F(64, 10) * 380"),
    Q("m", "Why should you not use a state SOR rate directly for a project in a different state?", "Labour, material prices, taxes and leads differ between places",
      ["SOR rates are fixed to be the same in every state by a central law", "Rates are only allowed for road work", "SORs are written only for private projects"],
      "Rates are local; adjust or analyse afresh."),
    Q("h", "In your rate analysis sheet, overheads are added to labour as 10% and again 15% on the total. What is the mistake?", "Overheads are counted twice, which inflates the rate",
      ["There is no mistake, as long as the client has agreed to the final total", "Overheads must be zero in rate analysis", "Overheads should be added only to machinery"],
      "Add overheads and profit once, as the method says."),
    Q("h", "Sand price rises from ₹1,800 to ₹2,250 per cubic metre. An item uses 0.45 cubic metre of sand per unit. By how much does its rate rise per unit (before overheads)?", "₹202.50",
      ["₹450.00", "₹101.25", "₹1,012.50"], "Rise 450 x 0.45 = 202.50.", chk="(2250 - 1800) * F(45, 100)"),
])
QS["s6"] = ("qstender", [
    Q("e", "In a lump sum contract, the contractor is paid...", "A fixed total price for the defined scope of work", ["Per unit of each item as measured",
      "Only for materials, with labour by the client", "A daily rate for each worker"], "Quantity risk sits with the contractor for the defined scope."),
    Q("e", "Earnest money deposit (EMD) in a tender is meant to...", "Show the bidder is serious; it can be forfeited if they back out", ["Pay the contractor's first RA bill in advance, before any work starts",
      "Cover the cost of drawings", "Buy cement for the site"], "EMD protects the owner during bidding."),
    Q("e", "A comparative statement of bids shows...", "Each bidder's rates and amounts item by item, with totals", ["Only the name of the lowest bidder",
      "The history of each bidding company and the names of its directors", "The client's own estimate only"], "It allows a fair, detailed comparison."),
    Q("e", "In a percentage rate tender, bidders quote...", "A percentage above or below the estimated cost (often the schedule rates)", ["A completely new rate for every single item in the BOQ, line by line",
      "A lump sum for each floor", "A rate per worker per day"], "One percentage applies to the whole estimate."),
    Q("m", "Bid A totals ₹5.20 crore and bid B ₹5.05 crore, but B has an RCC rate 40% below market while other rates are high. What is the risk?", "An unbalanced bid that can lead to claims or losses when quantities change",
      ["No risk; the lowest total must always be chosen", "Bid B must be rejected only because of its total", "Bid A is invalid because it is higher"],
      "Check item rates, not only totals."),
    Q("m", "A contract has liquidated damages for delay. What does that mean?", "A pre-agreed amount the contractor pays for each period of delay",
      ["A bonus paid for finishing early", "Damage caused by rain to materials stored on site, paid by the insurance company", "A fee paid to the architect for drawings"],
      "LDs are agreed in advance for delay."),
    Q("m", "During the defect liability period, the contractor must...", "Repair defects that appear in the completed work at their own cost",
      ["Build any extra work the client wants on the building, free of charge", "Pay for the client's electricity bills", "Repaint the whole building every month"],
      "Defects found in this period are the contractor's to fix."),
    Q("m", "A bid is ₹4.50 crore and performance security is 5% of the contract value. What is the performance security?", "₹22,50,000", ["₹2,25,000", "₹45,00,000", "₹4,50,000"],
      "5% of 4.5 crore = 22.5 lakh.", chk="4_50_00_000 * F(5, 100)"),
    Q("h", "A bidder asks in a pre-bid query whether 'shuttering' is included in the RCC item. The BOQ is silent. What should the QS do?", "Issue a written clarification to all bidders so everyone prices the same scope",
      ["Answer only that bidder by phone", "Ignore it; bidders can assume what they like", "Tell only that bidder to add shuttering as a separate lump sum in the bid"],
      "Clarifications go to all bidders in writing."),
    Q("h", "Under an EPC contract, who mainly carries the risk of quantities being more than the contractor's estimate?", "The EPC contractor, for the defined scope and performance",
      ["The client, who pays for every extra quantity found later", "The cement supplier", "The local municipality"], "EPC transfers design and quantity risk to the contractor."),
])
QS["s7"] = ("qsbill", [
    Q("e", "Retention money in a contract is...", "A part of each bill held back until the defect period ends", ["A bonus paid for early completion",
      "The money kept aside to pay the salary of the contractor's QS team", "Money paid to the bank as a loan fee"], "It secures the contractor's obligations."),
    Q("e", "An extra item is...", "Work not in the original BOQ that the client orders", ["An item done twice by mistake that must be removed from the bill", "Any item with a rate above ₹1,000",
      "Materials left over after the job"], "Extra items need new rates and approval."),
    Q("e", "Which record usually supports quantities in an RA bill?", "The measurement book (MB) and drawings", ["The site's tea and snacks register",
      "The labour colony map", "The cement supplier's brochure"], "Bills rest on signed measurements."),
    Q("e", "Material reconciliation compares...", "Material issued with the theoretical quantity needed for the work done", ["Material brands with their advertising",
      "Material prices across different cities, to choose the cheapest supplier", "The weight of trucks at the gate"], "It shows wastage or theft."),
    Q("m", "An RA bill's gross value is ₹20,00,000 and the contract retains 5%. How much is retained from this bill?", "₹1,00,000", ["₹10,000", "₹2,00,000", "₹50,000"],
      "5% of 20 lakh = 1 lakh.", chk="2000000 * F(5, 100)"),
    Q("m", "A BOQ item has 1,200 sq m at ₹450. The actual work done is 1,380 sq m. What is the deviation in amount?", "₹81,000", ["₹62,100", "₹5,40,000", "₹1,80,000"],
      "180 sq m extra x 450 = 81,000.", chk="(1380 - 1200) * 450"),
    Q("m", "Planned value is ₹50 lakh, earned value ₹45 lakh and actual cost ₹48 lakh. What is the cost performance index (CPI), to 2 decimals?", "0.94",
      ["0.90", "1.07", "0.96"], "CPI = EV / AC = 45 / 48 = 0.9375.", chk="F(45, 48)"),
    Q("m", "For the same numbers (PV ₹50 lakh, EV ₹45 lakh), what is the schedule performance index (SPI)?", "0.90", ["0.94", "1.11", "0.85"],
      "SPI = EV / PV = 45 / 50 = 0.90.", chk="F(45, 50)"),
    Q("h", "A price variation clause gives cement a 40% share of the bill amount. The cement index rose from 120 to 132. For a bill of ₹10,00,000, what is the cement escalation?",
      "₹40,000", ["₹1,00,000", "₹48,000", "₹4,000"], "Rise = 12/120 = 10%; 10,00,000 x 0.40 x 0.10 = 40,000.", chk="1000000 * F(40, 100) * F(132 - 120, 120)"),
    Q("h", "The client changes floor tiles from ceramic to large-format vitrified after the BOQ was signed. What should the QS do first?", "Raise a variation with a new rate analysis and get written approval before billing",
      ["Bill the new tiles at the old ceramic rate quietly, so the client is not troubled with paperwork", "Wait for the final bill to discuss it", "Ask the site to lay ceramic anyway"],
      "Variations are agreed before they are billed."),
])
QS["s8"] = ("qstools", [
    Q("e", "Which AutoCAD command gives the area of a closed shape?", "AREA (or MEASUREGEOM)", ["HATCH", "OFFSET", "MIRROR"],
      "AREA and MEASUREGEOM report areas and perimeters."),
    Q("e", "Which Excel feature quickly summarises BOQ amounts by trade?", "A pivot table", ["Spell check", "Freeze panes", "Text wrap"],
      "Pivots group and total rows."),
    Q("e", "Why keep inputs, calculations and summary on separate sheets in an estimate workbook?", "So changes and checks are easy and formulas are not overwritten",
      ["So the file needs more printing paper", "Because Excel always needs at least three sheets in a workbook to calculate totals", "So only the client can open the summary"],
      "Clear structure prevents errors."),
    Q("e", "5D BIM adds which information to a 3D model?", "Cost", ["Colour", "Sound", "Weather"], "4D adds time; 5D adds cost."),
    Q("m", "In Excel, B2:B6 hold quantities 10, 20, 30, 40, 50 and C2:C6 hold rates 5, 4, 3, 2, 1. What does =SUMPRODUCT(B2:B6,C2:C6) return?", "350",
      ["150", "750", "200"], "50 + 80 + 90 + 80 + 50 = 350.", chk="sum(q * r for q, r in zip([10, 20, 30, 40, 50], [5, 4, 3, 2, 1]))"),
    Q("m", "Column A has trades and column D has amounts. Which formula totals amounts for 'Masonry' only?", "=SUMIFS(D:D,A:A,\"Masonry\")",
      ["=COUNTIF(A:A,\"Masonry\")", "=SUM(D:D)/\"Masonry\"", "=VLOOKUP(\"Masonry\",D:D,1)"], "SUMIFS adds values that meet a condition."),
    Q("m", "A shared BOQ has rate cells that bidders keep typing over the formulas in. What is the fix?", "Lock formula cells and protect the sheet, leaving only rate cells open",
      ["Email the BOQ as a photo instead", "Delete all the formulas and send the BOQ with typed totals that bidders cannot change", "Ask bidders to be careful"], "Protection keeps formulas safe."),
    Q("m", "Why add a version number and date to every estimate file name?", "So everyone knows which estimate is current and changes can be traced",
      ["Because Excel cannot open or save files that do not have dates in their names", "To make the file size smaller", "So the file sorts first in email"], "Version control avoids using old numbers."),
    Q("h", "A take-off sheet multiplies length x width x depth, but one row has width typed in mm instead of m. If the correct width is 0.23 m, by what factor is that row's volume wrong?",
      "1000 times too large", ["10 times too large", "100 times too large", "230 times too large"], "230 mm typed as 230 instead of 0.23 is 1,000 times bigger.",
      chk="F(230, 1) / F(23, 100)"),
    Q("h", "A Revit model gives slab concrete as 412 cubic metres; your hand take-off gives 380. What is the best next step?", "Compare by level and element to find where the 32 cubic metres differ",
      ["Use the model figure for billing, since a software quantity is always exact", "Use your figure since it is smaller", "Average the two and bill that"],
      "Find the cause before choosing a number."),
])
QS["s9"] = ("qsproj", [
    Q("e", "What makes a QS project convincing in an interview?", "Measurement sheets traceable to drawings, clear rates and checked totals",
      ["Only the final total in rupees on one slide", "A printed copy of a published schedule of rates", "A long list of software names and certificates, with no measurement work attached"],
      "Traceability shows real skill."),
    Q("m", "The interviewer asks where your brickwork rate came from. What is the best answer?", "Walk through material, labour, machinery, overheads and profit with sources",
      ["Say you copied it from a friend's sheet, since rates are common knowledge on every site", "Say all rates are the same in India", "Say the software gave it automatically"], "Show the rate analysis."),
    Q("e", "Which rates should your project use?", "Realistic rupee rates with a note on source and date", ["Random numbers with no units",
      "Rates from another country with no conversion", "Rates you remember from years ago"], "Note sources so anyone can check."),
    Q("m", "How should you present your bid comparison project?", "Item-by-item table, unusual rates flagged and a reasoned recommendation", ["Only the lowest total, since the cheapest bid always wins the work in every tender",
      "Only the bidder names", "A chart with no numbers"], "Show your judgement, not just arithmetic."),
    Q("h", "In your RA bill project, the interviewer asks how you would handle a disputed quantity with the client. What is the best answer?",
      "Re-measure jointly, check the drawing and MB, and record the agreed figure", ["Bill your own figure and let the client argue about it later, at the final bill stage",
      "Remove the item from all bills", "Accept the client's figure without checking"], "Joint measurement settles disputes fairly."),
])

TASKS = {
    "s1": ["List 30 BOQ items for a simple house from its drawings, with the right unit for each.",
           "Read one tender BOQ from a public tender portal and note 5 descriptions that are clear and 5 that could be priced two ways."],
    "s2": ["Take off earthwork, PCC, footing concrete, plinth beam and brickwork for a one-room house by the centre line method and check it by the long wall and short wall method.",
           "Prepare plaster, painting, flooring and skirting quantities for a 2BHK flat with deductions for doors and windows."],
    "s3": ["Prepare a BBS in Excel for a slab, two beams and four columns with a summary by diameter.",
           "Work out kg of steel per cubic metre for each member type in your BBS and compare them."],
    "s4": ["Prepare a plinth area estimate and a detailed estimate for a made-up G+1 house and explain the difference.",
           "Work out cement, sand, aggregate and bricks for the house using material constants, with 3% wastage."],
    "s5": ["Do rate analysis for 1 cubic metre of RCC M25, 1 cubic metre of brickwork and 10 sq m of plaster with your city's market prices.",
           "Make the rate analysis sheet update automatically when the cement or sand price changes."],
    "s6": ["Write a 20-item BOQ for a small shop with clear descriptions and units.",
           "Price it with three made-up bids and prepare a comparative statement; flag unbalanced rates."],
    "s7": ["Prepare an RA bill with previous, this-bill and cumulative quantities, retention and a mobilisation advance recovery.",
           "Prepare a variation for a change in flooring with a new rate analysis and an approval note."],
    "s8": ["Measure a floor plan in AutoCAD (walls, floors, openings) and link the quantities to an Excel BOQ.",
           "Build a cost report dashboard in Excel: budget, committed, actual, forecast and variance by trade."],
}


# ---------------------------------------------------------------- build and check

def build_quiz():
    out = {"passPct": 70, "steps": {}}
    for k in range(1, 10):
        sid = f"s{k}"
        key, qs = QS[sid]
        items = []
        for i, x in enumerate(qs):
            slot = SLOTS[(i + k + SHIFT) % len(SLOTS)]
            opts = list(x["wrong"])
            opts.insert(slot, x["correct"])
            items.append({"id": f"{key}-{i + 1}", "level": x["level"], "q": x["q"], "code": "", "options": opts, "answer": slot, "why": x["why"]})
        out["steps"][sid] = {"key": key, "questions": items, "tasks": TASKS.get(sid, [])}
    return out


def first_num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", s.replace(",", ""))
    return (F(m.group(0)), len(m.group(0).split(".")[1]) if "." in m.group(0) else 0) if m else (None, 0)


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            c = x["chk"]
            if not c:
                continue
            got = F(eval(c, {"F": F, "math": math}))  # noqa: S307 - our own constant expressions
            want, dp = first_num(x["correct"])
            tol = F(1, 2 * 10 ** dp) + F(1, 10 ** 9)
            ok = want is not None and abs(got - want) <= tol
            for w in x["wrong"]:
                wn, _ = first_num(w)
                if wn is not None and abs(wn - got) <= tol:
                    ok = False
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {key}-{i + 1}: got {float(got)!r} want {x['correct']!r}")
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
    for sid, (key, qs) in QS.items():
        for x in qs:
            assert len({o.strip() for o in [x["correct"], *x["wrong"]]}) == 4 and len(x["wrong"]) == 3, x["q"]
            longest += all(len(x["correct"]) > len(w) for w in x["wrong"])
    total = sum(len(qs) for _, qs in QS.values())
    print(f"right answer is the longest option in {longest}/{total} = {100 * longest // total}%")


if __name__ == "__main__":
    quiz = build_quiz()
    self_check(quiz)
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(quiz, indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS)
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
