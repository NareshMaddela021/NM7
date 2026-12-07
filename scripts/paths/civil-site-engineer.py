#!/usr/bin/env python3
"""Civil Site Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/civil-site-engineer.py            write both files
python3 scripts/paths/civil-site-engineer.py --verify   also check every number question by running it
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

ROLE = "civil-site-engineer"
TITLE = "Civil Site Engineer"
SHIFT = 0

# ---------------------------------------------------------------- roadmap

AUTODESK = web("Autodesk Learn: free AutoCAD and Revit lessons", "https://www.autodesk.com/learn")
COURSERA_CM = web("Columbia: Construction Management (Coursera, free to audit)", "https://www.coursera.org/specializations/construction-management")
IRC = web("Indian Roads Congress (IRC codes and guidelines)", "https://www.irc.nic.in/")
MORTH = web("MoRTH: road specifications and circulars", "https://morth.nic.in/")
PRAC = yt("Practical Engineering", "PracticalEngineeringChannel")
EFF = yt("The Efficient Engineer", "TheEfficientEngineer")
GURU = yt("Civil Guruji", "CivilGuruji", "Hindi")
XL = web("Excel help and learning (Microsoft)", "https://support.microsoft.com/en-us/excel")
MSP = web("Microsoft Project help", "https://support.microsoft.com/en-us/project")

S = []
S.append(step(1, "Civil engineering and site basics", "2 weeks",
    [("Core", ["What a site engineer does all day", "Who is who on site: PM, engineer, foreman, subcontractor", "Stages of a building project",
               "Types of drawings: architectural, structural, MEP", "Units and conversions: m, sqft, cft, kN", "Site diary and daily report",
               "Basic site tools: tape, plumb bob, spirit level, line dori"]),
     ("Advanced", ["Kinds of employers: contractors, developers, CPWD and PWD, infra companies", "Contracts in short: item rate, lump sum, EPC",
                   "Work permits and approvals before starting", "Reading a project schedule", "Talking to labour and foremen"])],
    tips(["Walk the whole site every morning before the first meeting and note what changed since yesterday.",
          "Carry a pocket notebook and the latest drawing set; write every instruction you give and get."],
         ["Starting any work from an old or unsigned drawing.", "Giving verbal changes to a foreman without telling your senior."],
         ["A daily report your PM can read in one minute", "Knowing the drawing revision of every area you supervise"]),
    [NPTEL, NPTELYT, COURSERA_CM, PRAC, GURU],
    note="Site engineers are hired for being on time, checking before concrete goes in, and keeping clear records."))
S.append(step(2, "Drawings, AutoCAD and setting out", "3 weeks",
    [("Core", ["Reading plans, sections and elevations", "Grid lines, levels and dimensions", "Scales and drawing title blocks", "AutoCAD basics: lines, layers, dimensions",
               "Taking measurements from a CAD drawing", "Levelling with an auto level", "Reduced levels: HI and rise-fall methods"]),
     ("Advanced", ["Total station basics", "Centre line marking of footings", "Checking right angles with 3-4-5", "Benchmarks and temporary benchmarks",
                   "Drawing revisions and RFIs"])],
    tips(["Before marking a column, check its grid distances from two directions.", "Close every levelling run back to the benchmark to catch mistakes."],
         ["Scaling a printed drawing with a ruler instead of reading dimensions.", "Moving the instrument in the middle of a levelling run without a change point."],
         ["A footing layout that matches the drawing within a few millimetres", "An RFI that gets a clear answer from the designer"]),
    [AUTODESK, NPTEL, GURU, NPTELYT],
    milestone="Trainee Site Engineer, Junior Engineer (site)"))
S.append(step(3, "Building materials and field tests", "2-3 weeks",
    [("Core", ["Cement types: OPC, PPC, PSC", "Storing cement on site", "Fine and coarse aggregates", "Bricks, AAC blocks and fly ash bricks",
               "Reinforcement steel: Fe 500 and TMT bars", "Water for construction", "Material receipt and inspection"]),
     ("Advanced", ["Slump test", "Cube test for concrete", "Silt content and bulking of sand", "Sieve analysis basics", "Test certificates and third-party labs"])],
    tips(["Check the cement manufacturing week on the bag and use old stock first.", "Do a quick silt test on every new sand load before you unload it on site."],
         ["Storing cement bags directly on the floor or against a damp wall.", "Accepting steel without checking the brand, grade and test certificate."],
         ["Rejecting a bad sand load before it is mixed", "A material register that matches the store stock"]),
    [BIS, NPTEL, EFF, PRAC, GURU]))
S.append(step(4, "Concrete: mix, placing and curing", "3 weeks",
    [("Core", ["Concrete grades: M20, M25 and above", "Nominal mix and design mix", "Water-cement ratio", "Batching and mixing on site",
               "Ready-mix concrete (RMC) orders and checks", "Placing and compacting with a needle vibrator", "Curing methods and duration"]),
     ("Advanced", ["Formwork and shuttering checks", "Removing formwork safely", "Construction joints and cold joints", "Defects: honeycombing, segregation, cracks",
                   "Admixtures: plasticisers and retarders"])],
    tips(["Never allow extra water at the pour point; ask for a plasticiser decision from the engineer instead.",
          "Fill a pour card before every slab: shuttering, steel, cover, embedded pipes and cube moulds checked."],
         ["Pouring concrete from a big height so the stones separate.", "Stopping curing after two days because the slab looks hard."],
         ["A slab with no honeycombing after deshuttering", "Cube results tracked for every pour with the location"]),
    [BIS, NPTEL, EFF, PRAC, GURU],
    milestone="Site Engineer (building works)"))
S.append(step(5, "Reinforcement and bar bending schedule", "2-3 weeks",
    [("Core", ["Reading reinforcement drawings", "Bar marks and bar shapes", "Weight of steel: D squared by 162", "Clear cover and cover blocks",
               "Lap length and where to lap", "Stirrups, ties and hooks", "Preparing a bar bending schedule (BBS)"]),
     ("Advanced", ["Cutting length with bend deductions", "Chairs and spacer bars in slabs", "Steel wastage and reconciliation", "Couplers instead of laps",
                   "Checking steel before a pour"])],
    tips(["Count bars against the BBS in each beam before you sign the pour card.", "Keep offcuts sorted by diameter; they make chairs and short bars."],
         ["Lapping all bars at the same place.", "Using broken stones or wood pieces as cover blocks."],
         ["A BBS in Excel that gives steel weight per member", "Steel wastage kept under the project target"]),
    [BIS, XL, NPTEL, GURU, yt("Leila Gharani", "LeilaGharani")]))
S.append(step(6, "Foundations, masonry and finishes", "3 weeks",
    [("Core", ["Excavation and shoring", "Anti-termite treatment and PCC", "Isolated, combined and raft footings", "Plinth beam and DPC",
               "Brick and block masonry", "Plastering: internal and external", "Flooring and tiling"]),
     ("Advanced", ["Pile foundations in short", "Waterproofing of roofs, toilets and basements", "Door and window frames", "Coordinating plumbing and electrical sleeves",
                   "Snagging and handover"])],
    tips(["Check the excavation bottom level and soil with the designer before PCC.", "Fix sleeves for pipes before concrete, not by breaking it later."],
         ["Keeping excavated soil right at the edge of the pit.", "Plastering on dry walls without wetting or hacking concrete surfaces."],
         ["A toilet that passes the ponding test the first time", "A snag list closed before the client walk-through"]),
    [BIS, CPWD, NPTEL, PRAC, GURU]))
S.append(step(7, "Roads and infrastructure works", "2-3 weeks",
    [("Core", ["Road layers: subgrade, GSB, WMM, bituminous layers", "Earthwork and compaction", "Proctor test: OMC and MDD", "Field density tests",
               "CBR in short", "Prime coat and tack coat", "Drainage: side drains and culverts"]),
     ("Advanced", ["Rigid (concrete) pavements", "Camber and super-elevation basics", "IRC and MoRTH specifications as references",
                   "Traffic diversion and safety on roads", "Hot mix plant and paver basics"])],
    tips(["Get the field density result before the next layer goes on.", "Check camber with a template or string line every few metres."],
         ["Rolling a layer that is far too wet or too dry.", "Laying bitumen on a dusty surface without cleaning and tack coat."],
         ["A road stretch with no water ponding after rain", "Density records for every layer and chainage"]),
    [IRC, MORTH, NPTEL, PRAC, NPTELYT],
    milestone="Site Engineer (roads and infrastructure)"))
S.append(step(8, "Planning, billing, quality and safety on site", "3 weeks",
    [("Core", ["Measurement book and site measurements", "BOQ items and quantities", "Running account (RA) bills", "Daily progress report and labour report",
               "Bar charts and the critical path", "Quality checklists and pour cards", "Site safety: PPE, toolbox talks, barricading"]),
     ("Advanced", ["MS Project or Primavera basics", "Material reconciliation: cement and steel", "Non-conformance reports (NCR)", "Managing subcontractors",
                   "Work at height and scaffolding checks"])],
    tips(["Measure jointly with the client engineer and get the MB signed on the same day.", "Plan tomorrow's labour and material before you leave site today."],
         ["Billing work that is not finished or not checked.", "Letting work at height continue without guardrails or harness use."],
         ["An RA bill that the client clears without cuts", "A month with zero lost-time injuries on your floors"]),
    [MSP, XL, CPWD, COURSERA_CM, GURU],
    milestone="Site Engineer, Senior Site Engineer"))

PROJECTS = [
    P("Footing layout and levels plan", "Take a made-up G+2 house plan, mark grid lines and footing centre lines in AutoCAD, and prepare a levelling sheet from a benchmark to all footing tops."),
    P("BBS for a beam and slab", "Prepare an Excel bar bending schedule for one beam and one slab panel with bar marks, shapes, cutting lengths and total steel weight by diameter."),
    P("Concrete pour plan and pour card", "Plan a 40 cubic metre slab pour with RMC: truck schedule, labour, vibrators, cube sampling, curing plan and a filled pour card checklist."),
    P("Site progress report pack", "A two-week made-up site diary, daily progress reports, a bar chart against plan and a cement and steel reconciliation sheet."),
]
S.append(projects_step(PROJECTS,
    tips(["Use made-up but realistic numbers: rupees, Indian grades like M25 and Fe 500, real units.", "Show your checks, not only the final numbers."],
         ["Copying a BBS template without understanding the formulas.", "Photos of a real site without permission."],
         ["A 2-minute video walking through your BBS formulas", "A pour plan a site in-charge could actually use"]),
    [XL, AUTODESK], "Site Engineer (fresher)"))
S.append(interview_step("Situation on site -> Check -> Action -> Result -> Record",
    ["HR and self-introduction", "Technical basics: concrete, steel, materials", "Drawing reading test", "Quantity and BBS calculations",
     "Site situation questions", "Explaining your projects and internships"],
    tips(["Revise concrete grades, curing, slump, cube tests, cover and lap; these come up in almost every interview.",
          "Practise 5 quick calculations: concrete volume, cement bags, steel weight, bricks and number of bars."],
         ["Claiming site experience you cannot describe in detail.", "Guessing a code rule; say how you would check it in the code or drawing."],
         ["Describing one site problem you saw and how it was solved", "Doing a steel weight sum in your head"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Run building and road work on site: drawings and setting out, materials and tests, concrete and curing, steel and BBS, foundations and finishes, road layers, measurement, billing, quality and safety. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Check before you pour.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech or diploma in civil engineering, or final-year student", "time": "4-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a trainee or junior engineer on a building or road site", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already handles a floor, a block or a road stretch on site", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Graduate Engineer Trainee, Junior Engineer, QA/QC Engineer trainee and Billing Engineer trainee roles. Building contractors, real estate developers and road and metro contractors hire civil freshers in most cities; government jobs come through exams such as GATE, state AE and JE exams and SSC JE.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Read drawings and set out footings and levels", "Check materials and do field tests", "Supervise concrete from batching to curing",
               "Prepare and check a bar bending schedule", "Supervise foundations, masonry, finishes and road layers",
               "Measure work, support billing and run a safe, well-recorded site"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("csbasic", [
    Q("e", "On a building site, who usually gives day-to-day instructions to the labour gang on how to do a task?", "The foreman or mistri, guided by the site engineer",
      ["The client's finance team, through the monthly bill", "The architect, on every visit to the site", "The cement supplier, when material is delivered"],
      "The site engineer plans and checks; the foreman runs the gang."),
    Q("e", "Which drawing shows the size and reinforcement of beams and columns?", "The structural drawing",
      ["The architectural furniture layout", "The landscape and garden plan", "The electrical lighting layout"], "Structural drawings carry member sizes and steel."),
    Q("e", "How many square feet are in 1 square metre (rounded)?", "10.76 sq ft", ["3.28 sq ft", "9.29 sq ft", "35.31 sq ft"],
      "1 m = 3.2808 ft, so 1 square metre = 3.2808 squared = 10.76 sq ft.", chk="F(1, 1) / (F(3048, 10000) ** 2)"),
    Q("e", "What is the main purpose of a site diary?", "To record each day's work, weather, labour, visitors, instructions and problems",
      ["To store the company's tax papers and bank records", "To list the names, phone numbers and salaries of all the engineers on the payroll", "To keep personal notes that nobody else reads"],
      "It is the factual record of what happened on site each day."),
    Q("m", "A slab is 4.5 m x 6 m and 150 mm thick. What is its concrete volume?", "4.05 cubic metres", ["40.5 cubic metres", "27 cubic metres", "0.405 cubic metres"],
      "4.5 x 6 x 0.15 = 4.05 m3.", chk="F(45, 10) * 6 * F(15, 100)"),
    Q("m", "In an item rate contract, how is the contractor paid?", "Quoted rate for each BOQ item multiplied by the quantity actually done",
      ["One fixed sum for the whole job, whatever quantity is finally done on site", "A monthly salary for each engineer on the site", "Only the cost of materials with no labour"],
      "Item rate pays per measured unit of each item."),
    Q("m", "The foreman says the column size on site differs from the latest drawing. What should you do first?", "Stop that work, check the drawing revision and confirm with the designer",
      ["Let the foreman continue and adjust it after the slab is cast", "Cast it as the foreman says, because he has more years on site than you have", "Ask labour to vote on which size looks right"],
      "Work stops until the correct revision is confirmed."),
    Q("m", "How many cubic feet are in 1 cubic metre (rounded)?", "35.31 cft", ["10.76 cft", "28.32 cft", "3.28 cft"],
      "3.2808 cubed = 35.31.", chk="F(1, 1) / (F(3048, 10000) ** 3)"),
    Q("h", "An EPC contract on a highway project means...", "One contractor does engineering design, procurement and construction under one contract",
      ["The client designs and buys all material, and the contractor only builds with it on site", "Each layer of the road is given to a different small contractor",
       "Payment is made only on a daily wage basis for labour"], "EPC puts design, buying and building with one party."),
    Q("h", "A wall is shown as 230 mm on the drawing but your labour builds it 250 mm thick. On a 40 m long, 3 m high wall, how much extra volume of masonry is that?",
      "2.4 cubic metres", ["0.24 cubic metres", "24 cubic metres", "1.2 cubic metres"], "Extra thickness 0.02 m x 40 x 3 = 2.4 m3.", chk="F(20, 1000) * 40 * 3"),
])
QS["s2"] = ("csdraw", [
    Q("e", "Which AutoCAD feature lets you show or hide all column lines at once?", "Layers", ["Hatch", "Fillet", "Trim"],
      "Keep each element type on its own layer and toggle it."),
    Q("e", "A section drawing shows...", "A vertical cut through the building showing heights, floor levels and member depths",
      ["Only the outside colours, textures and finishes of the building as seen from the road", "A list of materials with their market prices", "The site location on a city map"],
      "Sections show what you would see if the building was sliced."),
    Q("e", "Which instrument is mainly used on a building site to transfer levels?", "Auto level (dumpy level) with a staff", ["Vernier caliper", "Rebound hammer", "Slump cone"],
      "The auto level and staff give level differences."),
    Q("e", "What is a benchmark in levelling?", "A fixed point of known reduced level used as the reference for all other levels",
      ["The highest point on the site after excavation, used for the plinth height of every building", "The bench where drawings are kept in the site office", "The point where the total station is stored"],
      "All RLs are worked from a benchmark."),
    Q("m", "Benchmark RL = 100.000 m. Back sight on it = 1.250 m. Fore sight on a footing top = 2.105 m. What is the RL of the footing top?", "99.145 m",
      ["101.250 m", "103.355 m", "98.895 m"], "HI = 100.000 + 1.250 = 101.250; RL = 101.250 - 2.105 = 99.145.", chk="F(100000 + 1250 - 2105, 1000)"),
    Q("m", "To check a right angle at a building corner with a tape, you mark 3 m on one side and 4 m on the other. The diagonal should be...", "5 m",
      ["7 m", "6 m", "4 m"], "3-4-5 triangle: 3 squared + 4 squared = 5 squared.", chk="math.isqrt(3 * 3 + 4 * 4)"),
    Q("m", "On a drawing at scale 1:100, a beam measures 45 mm. What is its real length?", "4.5 m", ["45 m", "0.45 m", "450 m"],
      "45 mm x 100 = 4,500 mm = 4.5 m.", chk="F(45 * 100, 1000)"),
    Q("m", "The structural and architectural drawings show different window lintel levels. What should you raise?", "An RFI (request for information) to the designer",
      ["A purchase order to the steel supplier for both", "A running account bill for the extra work", "A safety permit for the window fixing gang"],
      "RFIs get a written answer to drawing conflicts."),
    Q("h", "In a levelling run the sum of back sights is 8.420 m and the sum of fore sights is 9.105 m. Start RL is 150.000 m. What is the last point's RL?", "149.315 m",
      ["150.685 m", "167.525 m", "148.315 m"], "Last RL = first RL + sum BS - sum FS = 150.000 + 8.420 - 9.105 = 149.315.", chk="F(150000 + 8420 - 9105, 1000)"),
    Q("h", "Why should a levelling run be closed back on the benchmark?", "So the closing error shows up and can be checked against the allowed limit",
      ["So the staff can be stored at the starting point", "Because the instrument works only on known points", "So the fore sights can be skipped on the next run, which saves time for the survey team"],
      "A closed loop proves the readings; an open run hides mistakes."),
])
QS["s3"] = ("csmat", [
    Q("e", "Which test checks the workability of fresh concrete on site?", "Slump test", ["Cube compression test", "Vicat test", "Le Chatelier test"],
      "The slump cone shows how easily concrete flows and compacts."),
    Q("e", "What size cube mould is commonly used for concrete compressive strength tests in India?", "150 mm cube", ["100 mm x 50 mm cylinder", "300 mm cube", "50 mm cube"],
      "Standard cubes are 150 x 150 x 150 mm."),
    Q("e", "How should cement bags be stored on site?", "On a raised platform in a dry shed, away from walls, used first-in-first-out",
      ["In the open on bare soil under a plastic sheet, close to the mixer so it is quick to use", "Stacked against the outer wall to save room", "Mixed with old lumpy bags so they get used up"],
      "Moisture ruins cement; old stock should be used first."),
    Q("e", "TMT bars marked Fe 500 have...", "A characteristic yield strength of 500 N/mm2", ["A weight of 500 kg per bar", "A length of 500 cm", "A diameter of 50.0 mm"],
      "The number is the grade's yield strength in MPa."),
    Q("m", "A cube of 150 mm fails at 562.5 kN. What is its compressive strength?", "25 N/mm2", ["37.5 N/mm2", "2.5 N/mm2", "15 N/mm2"],
      "562,500 N / (150 x 150) mm2 = 25 N/mm2.", chk="F(562500, 150 * 150)"),
    Q("m", "Damp sand takes more volume than the same sand when dry. This is called...", "Bulking of sand", ["Segregation", "Bleeding", "Efflorescence"],
      "Volume batching must allow for bulking."),
    Q("m", "Why is PPC often preferred for mass concrete and plastering?", "It gains strength slowly with lower heat of hydration and good long-term durability",
      ["It sets within five minutes of mixing, so the masons can finish the work much faster", "It needs no curing at all after placing", "It is the only cement allowed in buildings"],
      "Pozzolana gives lower heat and better durability, with slower early strength."),
    Q("m", "In a field silt test, 200 ml of sand is shaken in salt water and 12 ml of silt settles on top of the sand. What is the silt content by volume?", "6%",
      ["12%", "1.2%", "16.7%"], "12 / 200 = 6%.", chk="F(12, 200) * 100"),
    Q("h", "The minimum initial setting time required for ordinary Portland cement is commonly given as...", "30 minutes", ["5 minutes", "10 hours", "24 hours"],
      "Cement must stay workable long enough to mix, carry and place."),
    Q("h", "Steel arrives with a mill test certificate but the bar tags show a different heat number. What do you do?", "Hold the lot, inform QA and ask for correct papers or a lab test",
      ["Accept it, since the brand name is printed on the bars", "Use it, but only in the columns, where the load is high and better steel is needed", "Cut off the tags so the mismatch is not noticed"],
      "Traceability must match before steel is used."),
])
QS["s4"] = ("csconc", [
    Q("e", "What does M25 concrete mean?", "Characteristic compressive strength of 25 N/mm2 at 28 days", ["25 bags of cement in every cubic metre of the concrete", "Mix ratio of 1:2:5",
      "Concrete for buildings up to 25 floors"], "M = mix; the number is fck in MPa at 28 days."),
    Q("e", "If the water-cement ratio goes up while everything else stays the same, the concrete strength will...", "Go down", ["Go up", "Stay exactly the same", "Double"],
      "More water leaves more pores; strength falls."),
    Q("e", "For concrete made with OPC, exposed surfaces should be kept moist for at least...", "7 days", ["1 day", "3 hours", "60 days"],
      "Curing at least 7 days for OPC; longer for blended cements or hot weather."),
    Q("e", "What is the job of a needle vibrator?", "To remove trapped air so concrete compacts around the steel", ["To mix cement and sand together properly before water is added",
      "To cool the concrete in hot weather", "To cut steel bars to length"], "Compaction removes voids and honeycombs."),
    Q("m", "A nominal M20 mix is 1:1.5:3. Using a dry volume factor of 1.54, about how many 50 kg cement bags are needed for 1 cubic metre? (cement 1440 kg/m3)",
      "8 bags", ["6 bags", "11 bags", "14 bags"], "1.54 / 5.5 = 0.28 m3 x 1440 = 403 kg, about 8 bags.", chk="F(154, 100) / F(55, 10) * 1440 / 50"),
    Q("m", "Concrete falls 3 m from a chute into a column and stones collect at the bottom. This defect is...", "Segregation", ["Bulking", "Creep", "Efflorescence"],
      "High free fall separates coarse aggregate from mortar."),
    Q("m", "An RMC truck arrives late and the slump is far below the order. The driver offers to add water. What should you do?", "Refuse the water; reject or treat the load as per the agreed procedure",
      ["Let him add water until it flows well, since the pour is already running late", "Accept it and pour it only in the beams", "Add cement bags by hand inside the truck"],
      "Adding water at site lowers strength."),
    Q("m", "Where should a construction joint in a slab usually be placed?", "Near the middle of the span where shear is low", ["Right at the face of the support", "Over a column top",
      "At any place where the shift happens to end"], "Joints go where shear is lowest, as planned with the designer."),
    Q("h", "A slab pour needs 36 cubic metres and each RMC truck carries 6 cubic metres. If one truck is unloaded every 30 minutes, how long will the pour take?", "3 hours",
      ["6 hours", "2 hours", "4.5 hours"], "36 / 6 = 6 trucks x 30 minutes = 180 minutes.", chk="F(36, 6) * 30 / 60"),
    Q("h", "After deshuttering, a column shows honeycombing exposing steel. What is the right first step?", "Report it, get the designer's repair method and record the location",
      ["Plaster over it the same day so nobody sees it", "Ignore it if the slab above is already cast, since the load path is complete now", "Break the whole column without asking anyone"],
      "Defects need an approved repair, not a cover-up."),
])
QS["s5"] = ("csbbs", [
    Q("e", "What is the weight per metre of a 12 mm bar using D squared / 162?", "0.89 kg/m", ["1.12 kg/m", "0.62 kg/m", "1.58 kg/m"],
      "144 / 162 = 0.889 kg/m.", chk="F(144, 162)"),
    Q("e", "Why is clear cover provided to reinforcement?", "To protect steel from corrosion and fire and to give bond", ["To reduce the weight of the slab",
      "To make the concrete set faster and reach its full strength earlier", "To save cement in the mix"], "Cover keeps steel durable and bonded."),
    Q("e", "What are chairs used for in a slab?", "To hold the top steel at its correct height", ["To support the shuttering plywood", "To lift cement bags",
      "To join two bars end to end"], "Chairs keep top bars from being pressed down."),
    Q("e", "A bar bending schedule (BBS) lists...", "Bar marks, diameters, shapes, number of bars, cutting lengths and weights",
      ["Concrete grades and slump values for each pour", "Labour names and their daily wages", "Cement brands and their rates"],
      "BBS is the cutting and bending list for steel."),
    Q("m", "Ten 16 mm bars, each 12 m long. What is their total weight using D squared / 162?", "189.6 kg", ["158.0 kg", "237.0 kg", "18.96 kg"],
      "256 / 162 = 1.580 kg/m x 120 m = 189.6 kg.", chk="F(256, 162) * 120"),
    Q("m", "A slab panel is 3,050 mm long. Bars run across it at 150 mm spacing with 25 mm cover at each end. How many bars are needed?", "21 bars",
      ["20 bars", "22 bars", "19 bars"], "(3050 - 50) / 150 = 20 spaces, so 20 + 1 = 21 bars.", chk="(3050 - 2 * 25) // 150 + 1"),
    Q("m", "Why should laps not all be at the same section of a beam?", "It creates a weak zone; staggering spreads the transfer of force",
      ["It makes the bar bending schedule longer and much harder to read", "It uses more cover blocks than needed", "It makes the beam lighter than designed"],
      "Staggered laps avoid a weak plane."),
    Q("m", "In earthquake-resistant detailing, stirrup and tie ends are usually bent to...", "135 degrees", ["45 degrees", "90 degrees only", "180 degrees with no extension"],
      "135-degree hooks stay anchored when cover spalls."),
    Q("h", "A straight bar is 4.2 m long and needs two 90-degree bends. Using a site deduction of 2d per 90-degree bend for a 10 mm bar, what is the cutting length?",
      "4.16 m", ["4.24 m", "4.18 m", "4.20 m"], "4.2 - 2 x (2 x 0.010) = 4.16 m.", chk="F(42, 10) - 2 * 2 * F(10, 1000)"),
    Q("h", "Steel issued to a tower was 52.0 t and the BBS weight of work done is 50.2 t. What is the wastage percentage on BBS weight (1 decimal)?", "3.6%",
      ["1.8%", "3.5%", "4.0%"], "1.8 / 50.2 = 3.59%, about 3.6%.", chk="F(18, 10) / F(502, 10) * 100"),
])
QS["s6"] = ("csfound", [
    Q("e", "Why is a PCC bed laid below a footing?", "To give a level, clean base and stop soil mixing into the footing concrete",
      ["To act as the main load-carrying layer, so the footing above can be made thinner", "To replace the need for any footing", "To make the column taller"], "PCC is a levelling and blinding layer."),
    Q("e", "A damp proof course (DPC) is laid...", "At plinth level to stop ground moisture rising into the walls", ["On the roof to drain rain water", "Inside each column",
      "On top of the parapet wall to stop rain water entering the wall from above"], "DPC blocks rising damp."),
    Q("e", "Why are clay bricks soaked in water before laying?", "So they do not suck water out of the mortar", ["To make them lighter to carry", "To wash off their colour",
      "To make them stronger than designed"], "Dry bricks steal mortar water and weaken the bond."),
    Q("e", "A ponding test on a toilet floor checks...", "Whether the waterproofing leaks before tiles are laid", ["The strength and evenness of the floor tiles after they are laid", "The level of the ceiling",
      "The flow of drinking water"], "Water is held for a set time and leaks are watched for."),
    Q("m", "A wall 5 m long, 3 m high and 0.2 m thick is built with modular bricks (about 500 per cubic metre with mortar). About how many bricks are needed, before wastage?",
      "1,500 bricks", ["3,000 bricks", "750 bricks", "15,000 bricks"], "5 x 3 x 0.2 = 3 m3 x 500 = 1,500.", chk="5 * 3 * F(2, 10) * 500"),
    Q("m", "An isolated footing is 1.8 m x 1.8 m x 0.5 m. How much concrete is needed for 12 such footings?", "19.44 cubic metres", ["1.62 cubic metres",
      "21.6 cubic metres", "38.88 cubic metres"], "1.8 x 1.8 x 0.5 = 1.62 m3 x 12 = 19.44.", chk="F(18, 10) * F(18, 10) * F(5, 10) * 12"),
    Q("m", "Soil from a 2.5 m deep pit is being dumped right at its edge. What is the risk?", "The extra load can make the pit side collapse on workers",
      ["The soil will set like concrete overnight", "The water table will drop too fast and the pit bottom will crack open", "The pit will become too shallow"],
      "Spoil and machines must stay back from the edge; deep pits need shoring or sloping."),
    Q("m", "Before plastering a concrete column surface, you should...", "Hack or roughen it and wet it so the plaster bonds",
      ["Paint it with oil so the plaster slides on", "Dry it with a blower for a whole day", "Cover it with plastic sheet"], "Smooth dry concrete gives poor bond."),
    Q("h", "When is a raft foundation usually chosen over isolated footings?", "When soil is weak or loads are heavy, so footings would cover most of the plan area",
      ["When the building is a single-storey shed on rock", "When the client wants to save all excavation", "When columns are far apart and the soil below them is very strong rock"],
      "A raft spreads load over the whole area."),
    Q("h", "Internal plaster 12 mm thick is done on 450 sq m of wall. What wet volume of mortar is that?", "5.4 cubic metres", ["54 cubic metres", "0.54 cubic metres",
      "3.6 cubic metres"], "450 x 0.012 = 5.4 m3 (before adding for dry volume and wastage).", chk="450 * F(12, 1000)"),
])
QS["s7"] = ("csroad", [
    Q("e", "In a flexible road, which layer lies directly on the compacted subgrade?", "Granular sub-base (GSB)", ["Bituminous concrete (BC)", "Tack coat",
      "Road marking paint"], "Order from bottom: subgrade, GSB, WMM, bituminous layers."),
    Q("e", "The Proctor compaction test gives...", "Optimum moisture content and maximum dry density", ["Bitumen content and Marshall stability of the mix", "Slump and air content",
      "Cement setting time"], "OMC and MDD are the targets for field compaction."),
    Q("e", "A tack coat is sprayed...", "Between an existing bituminous layer and the next bituminous layer", ["On the compacted subgrade, just before the GSB is spread on top", "On the shuttering before concrete",
      "On steel bars before concreting"], "Tack coat bonds bituminous layers together."),
    Q("e", "Why is camber given to a road?", "To drain rain water off the surface to the sides", ["To make the road look wider", "To slow down vehicles before they reach a junction",
      "To save bitumen in the centre"], "Cross slope sheds water."),
    Q("m", "Field dry density is 1.86 g/cc and the lab MDD is 1.95 g/cc. What is the degree of compaction (1 decimal)?", "95.4%", ["104.8%", "93.0%", "96.4%"],
      "1.86 / 1.95 = 95.38%.", chk="F(186, 195) * 100"),
    Q("m", "Which test is commonly used on site to find the field density of a compacted soil layer?", "Sand replacement test", ["Slump test", "Los Angeles abrasion test",
      "Vicat needle test"], "Sand replacement (or core cutter) measures in-place density."),
    Q("m", "A prime coat is applied...", "On a granular base like WMM before the first bituminous layer", ["Between two bituminous layers", "On the finished road before opening",
      "On a concrete slab before tiling"], "Prime coat seals and binds the granular surface."),
    Q("m", "A road stretch is 500 m long and 7 m wide. WMM is laid 250 mm thick (compacted). What compacted volume is that?", "875 cubic metres",
      ["87.5 cubic metres", "1,750 cubic metres", "8,750 cubic metres"], "500 x 7 x 0.25 = 875 m3.", chk="500 * 7 * F(25, 100)"),
    Q("h", "A 7 m wide two-lane road has a camber of 2.5% from the centre to each edge. How much lower is each edge than the crown?", "87.5 mm", ["175 mm", "25 mm", "70 mm"],
      "Half width 3.5 m x 0.025 = 0.0875 m.", chk="F(35, 10) * F(25, 1000) * 1000"),
    Q("h", "The soil being compacted is well above OMC after rain. What is the right action?", "Spread and dry it (aerate) to near OMC before rolling",
      ["Roll it more times with a heavier roller at once", "Lay the next layer on top quickly to trap the water", "Add bitumen to make it dry faster"],
      "Very wet soil cannot reach the target density."),
])
QS["s8"] = ("csplan", [
    Q("e", "What is a measurement book (MB) used for?", "Recording measured quantities of work done, which are the basis for bills",
      ["Recording every worker's daily attendance, overtime and leave taken", "Writing the safety induction topics", "Listing cement brands approved for use"], "Bills are paid from MB entries."),
    Q("e", "A running account (RA) bill is...", "A part payment for work done up to a date, before the final bill", ["The tender document sent to bidders",
      "A fine imposed on the contractor for delay, deducted from the final bill", "The bank statement of the site account"], "RA bills pay progress during the job."),
    Q("e", "What is a toolbox talk?", "A short safety briefing for the crew before work starts", ["A meeting to buy new tools", "A training on AutoCAD tools",
      "A talk about the budget with the client"], "Five to ten minutes on today's hazards."),
    Q("e", "In planning, the critical path is...", "The longest chain of dependent activities, which sets the project end date",
      ["The path workers walk to the canteen", "The list of activities that need the most labour and the most machines", "The cheapest order to do the activities"],
      "Any delay on it delays the project."),
    Q("m", "Activities: A (3 days), then B (5 days) and C (4 days) both after A, then D (2 days) after both B and C. What is the shortest project duration?", "10 days",
      ["14 days", "9 days", "12 days"], "A-B-D = 3 + 5 + 2 = 10 is the longest path.", chk="3 + max(5, 4) + 2"),
    Q("m", "Theoretical cement for work done is 400 bags but 412 bags were used. What is the extra consumption?", "3.0%", ["12.0%", "0.3%", "1.2%"],
      "12 / 400 = 3% over the theoretical quantity.", chk="F(412 - 400, 400) * 100"),
    Q("m", "A pour card is signed by...", "The responsible engineers after checking formwork, steel, cover, embedments and readiness",
      ["The RMC truck driver after unloading", "The client's accounts team, after the payment for that pour has been released", "Any worker who is free at that time"],
      "No pour without a signed checklist."),
    Q("m", "A scaffold has a red tag hanging on it. What does that usually mean?", "Do not use: it is unsafe or not yet inspected", ["Safe for use by everyone",
      "Only for carrying materials, not people", "Reserved for the painting contractor"], "Tag systems show scaffold status at a glance."),
    Q("h", "A brickwork gang of 1 mason and 2 helpers lays 1.25 cubic metres a day. How many gang-days are needed for 30 cubic metres?", "24 gang-days",
      ["37.5 gang-days", "20 gang-days", "28 gang-days"], "30 / 1.25 = 24.", chk="F(30, 1) / F(125, 100)"),
    Q("h", "The QA engineer finds a slab cast with cover far less than specified. What document records this?", "A non-conformance report (NCR) with the agreed correction",
      ["A daily labour report with the gang names", "A purchase requisition for new steel", "A gate pass for the RMC truck"],
      "NCRs track deviations until they are closed."),
])
QS["s9"] = ("csproj", [
    Q("e", "What makes a site engineer project convincing in an interview?", "Clear drawings or sheets with your own checks, numbers and the reasons behind them",
      ["Many photos of buildings taken from the road", "A long essay on construction methods, with neat figures copied from a textbook", "A certificate with no work attached"], "Show the working, not just the answer."),
    Q("m", "In your BBS project, the interviewer asks why you added 1 to the number of spaces. What is the right answer?", "Bars sit at both ends, so bars are always one more than spaces",
      ["It is an extra bar added to cover cutting wastage on site", "The software adds it automatically", "Because cover is 25 mm"], "n spaces need n + 1 bars."),
    Q("e", "What data should your site progress report project use?", "Made-up but realistic data, clearly marked as made up",
      ["A real company's internal reports without permission", "Numbers chosen at random with no units", "Only the final total with no daily entries"],
      "Never share real project data without permission."),
    Q("m", "How should you explain your pour plan project?", "Situation -> checks -> action -> result -> record, with the numbers",
      ["Read out the checklist line by line", "Talk only about the concrete brand", "Say the plan was approved by your guide, without going into any details at all"], "Structure shows clear thinking."),
    Q("h", "The interviewer asks how your 40 cubic metre pour plan changes for 400 cubic metres. What is the best answer?",
      "Plan pumps, more trucks and crews, shifts, planned joints and a backup supply, and explain why",
      ["Nothing changes; it just takes ten times longer with the same crew, truck and vibrator count", "Ask for permission to add water to speed it up", "Split it into ten random small pours"],
      "Scale changes logistics and joint planning."),
])

TASKS = {
    "s1": ["Visit any building site you can safely see (or watch two site walk-through videos) and write a one-page daily report: work done, labour, materials, problems.",
           "Make a conversion sheet in Excel for m, ft, sq m, sq ft, cubic m and cft, and convert 10 room sizes from a plan."],
    "s2": ["Draw a single-floor house plan in AutoCAD with grid lines, layers for walls, columns and dimensions, and print it to PDF at 1:100.",
           "Do a levelling exercise (on campus or from a textbook table): book readings and work out RLs by both HI and rise-fall methods, with the arithmetic check."],
    "s3": ["Do a silt content test and a bulking test on a sand sample (or a demo video) and write the readings and result.",
           "Make a material receipt checklist for cement, sand, aggregate, bricks and steel with what to check for each."],
    "s4": ["Work out cement, sand and aggregate for 10 cubic metres of M20 nominal mix and M15 nominal mix in Excel.",
           "Write a pour card and a curing plan for a 30 cubic metre slab: checks before, during and after the pour."],
    "s5": ["Prepare a BBS in Excel for a simply supported beam: bottom bars, top bars and stirrups with cutting lengths and weight by diameter.",
           "Work out the number of bars and steel weight for a 4 m x 5 m two-way slab panel with given spacing and cover."],
    "s6": ["Work out excavation, PCC, footing concrete and backfill quantities for 8 isolated footings from a made-up plan.",
           "Make a waterproofing and ponding test checklist for a toilet, from surface preparation to handover."],
    "s7": ["Draw a cross-section of a two-lane flexible road showing each layer with thickness and camber.",
           "Make a field density register for 10 chainages: field density, MDD, degree of compaction and pass or fail."],
    "s8": ["Build a bar chart in Excel or MS Project for a G+1 house with 15 activities and mark the critical path.",
           "Prepare a monthly cement and steel reconciliation sheet with theoretical quantity, actual issue and variance percentage."],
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
