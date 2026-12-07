#!/usr/bin/env python3
"""Structural Design Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/structural-design-engineer.py            write both files
python3 scripts/paths/structural-design-engineer.py --verify   also check every number question by running it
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

ROLE = "structural-design-engineer"
TITLE = "Structural Design Engineer"
SHIFT = 1

# ---------------------------------------------------------------- roadmap

AUTODESK = web("Autodesk Learn: free AutoCAD and Revit lessons", "https://www.autodesk.com/learn")
STAAD = web("STAAD (Bentley): product page and learning", "https://www.bentley.com/software/staad/")
BENTLEYEDU = web("Bentley Education (free student access and courses)", "https://education.bentley.com/")
ETABS = web("ETABS (CSI): product page and tutorials", "https://www.csiamerica.com/products/etabs")
CSIWIKI = web("CSI Knowledge Base (ETABS, SAP2000, SAFE)", "https://wiki.csiamerica.com/")
ISTRUCTE = web("Institution of Structural Engineers (free resources)", "https://www.istructe.org/")
EFF = yt("The Efficient Engineer", "TheEfficientEngineer")
PRAC = yt("Practical Engineering", "PracticalEngineeringChannel")
E4F = yt("Engineer4Free", "Engineer4Free")
GURU = yt("Civil Guruji", "CivilGuruji", "Hindi")
REVIT = yt("Balkan Architect", "BalkanArchitect")

S = []
S.append(step(1, "Mechanics and structural analysis basics", "3-4 weeks",
    [("Core", ["Forces, moments and equilibrium", "Supports and reactions", "Shear force and bending moment diagrams", "Stress, strain and Young's modulus",
               "Moment of inertia and section modulus", "Bending and shear stresses", "Deflection of beams"]),
     ("Advanced", ["Determinate and indeterminate structures", "Moment distribution and slope deflection in short", "Influence lines", "Trusses: method of joints",
                   "Buckling and Euler load"])],
    tips(["Draw the free body diagram first, every time, before any formula.", "Check every answer for units and for a rough size you expect."],
         ["Memorising formulas without knowing the support conditions they assume.", "Skipping the sign convention and mixing sagging and hogging."],
         ["Sketching a BMD in seconds for common beams", "Spotting a wrong software result by hand calculation"]),
    [NPTEL, NPTELYT, E4F, EFF, GURU],
    note="Design offices test hand calculations first; software comes after you can check it."))
S.append(step(2, "Loads and load combinations", "2 weeks",
    [("Core", ["Dead loads and unit weights", "Imposed (live) loads by occupancy", "Wind load basics", "Earthquake load basics", "Load path from slab to foundation",
               "Limit state method and partial safety factors", "Load combinations"]),
     ("Advanced", ["IS 875 parts: what each covers", "Floor finishes, partitions and services loads", "Snow, temperature and other loads in short",
                   "Pattern loading", "Serviceability: deflection and cracking"])],
    tips(["Make a load sheet for each project and get it checked before modelling.", "Trace the load path by hand on a plan before you open the software."],
         ["Forgetting wall loads on beams or the floor finish on slabs.", "Using the wrong occupancy live load, such as residential for a storage floor."],
         ["A clean load sheet a senior signs without changes", "Knowing which combination governs each member"]),
    [BIS, NPTEL, EFF, NPTELYT],
    milestone="Trainee Structural Engineer"))
S.append(step(3, "RCC design: beams and slabs (IS 456)", "4 weeks",
    [("Core", ["Limit state of collapse in flexure", "Singly reinforced beam design", "Doubly reinforced beams", "Shear design and stirrups",
               "One-way and two-way slabs", "Span to depth ratios for deflection", "Minimum and maximum steel"]),
     ("Advanced", ["Flanged (T and L) beams", "Development length and anchorage", "Continuous beams and moment redistribution in short",
                   "Flat slabs in short", "Crack width and durability: cover and exposure"])],
    tips(["Size members from span to depth rules first, then design; it saves rework.", "Keep a one-page design sheet for a beam in Excel and check it against a textbook example."],
         ["Designing over-reinforced sections because they 'have more steel'.", "Ignoring torsion in edge beams that carry cantilever slabs."],
         ["A beam design you can do by hand in 15 minutes", "Explaining why the neutral axis depth is limited"]),
    [BIS, NPTEL, NPTELYT, EFF, GURU]))
S.append(step(4, "Columns, footings and detailing", "3-4 weeks",
    [("Core", ["Short and slender columns", "Axially loaded column design", "Columns with moments and interaction diagrams", "Isolated footing design",
               "Bearing capacity from the soil report", "Staircase design", "Reinforcement detailing drawings"]),
     ("Advanced", ["Combined footings and rafts", "Pile caps in short", "Ductile detailing for earthquakes", "Retaining walls", "Water tanks in short"])],
    tips(["Read the geotechnical report fully before choosing a foundation type.", "Draw the column-beam joint steel at full scale once; congestion shows up quickly."],
         ["Using a bearing capacity value from another site.", "Lapping column bars in the zone the code wants kept free for confinement."],
         ["A footing design with one-way and punching shear both checked", "A detailing drawing a site can build without calling you"]),
    [BIS, NPTEL, NPTELYT, PRAC, GURU],
    milestone="Junior Structural Design Engineer"))
S.append(step(5, "Steel design (IS 800)", "3 weeks",
    [("Core", ["Rolled sections and their properties", "Tension members", "Compression members and slenderness", "Beams and lateral torsional buckling in short",
               "Bolted connections", "Welded connections", "Roof trusses"]),
     ("Advanced", ["Pre-engineered buildings (PEB)", "Base plates and anchor bolts", "Composite steel-concrete construction in short", "Fire and corrosion protection",
                   "Industrial sheds and crane girders in short"])],
    tips(["Check connections as carefully as members; most failures start there.", "Use section tables, not memory, for area and radius of gyration."],
         ["Ignoring slenderness limits for bracing members.", "Specifying weld sizes the fabricator cannot do on site."],
         ["A truss design with every member and joint checked", "A base plate detail that matches the anchor bolt layout on site"]),
    [BIS, NPTEL, NPTELYT, EFF]))
S.append(step(6, "Earthquake and wind design", "3 weeks",
    [("Core", ["How earthquakes load buildings", "Seismic zones and zone factor", "Base shear: the idea behind it", "Response reduction and importance factors",
               "Irregular buildings: soft storey, torsion, re-entrant corners", "Wind speed, terrain and pressure", "Drift and stiffness checks"]),
     ("Advanced", ["Response spectrum analysis", "Shear walls and dual systems", "Strong column, weak beam", "IS 1893 and IS 13920 as references",
                   "Tall building checks in short"])],
    tips(["Read the earthquake and wind code commentary, not just the formulas.", "Check that the mass and stiffness centres are close in plan."],
         ["Accepting an open ground storey without checking the soft storey effect.", "Using an old code edition or zone map without checking the current one."],
         ["Explaining base shear to a client in two sentences", "Spotting a torsion problem from the plan before analysis"]),
    [BIS, NPTEL, web("NDMA: earthquake guidelines", "https://ndma.gov.in/"), PRAC, NPTELYT]))
S.append(step(7, "Design software: STAAD.Pro, ETABS and CAD", "4 weeks",
    [("Core", ["STAAD.Pro: nodes, members, supports, loads", "ETABS: grids, stories, slabs and diaphragms", "Applying load cases and combinations in software",
               "Reading analysis results", "Design checks in software", "AutoCAD for structural drawings", "Checking software output by hand"]),
     ("Advanced", ["SAFE or slab and raft design modules", "Revit Structure and BIM basics", "P-delta and modal analysis settings", "Spreadsheets for design checks",
                   "Interoperability: CAD, Revit and analysis models"])],
    tips(["Run a tiny model you can solve by hand to learn each software command.", "Keep a modelling checklist: units, supports, releases, loads, combinations."],
         ["Trusting colourful results without checking reactions against total load.", "Leaving default material grades or units unchanged."],
         ["Sum of reactions matching total load within 1%", "A model a colleague can open and understand quickly"]),
    [STAAD, BENTLEYEDU, ETABS, CSIWIKI, AUTODESK, REVIT],
    milestone="Structural Design Engineer"))
S.append(step(8, "Design office practice", "2-3 weeks",
    [("Core", ["Design basis report", "Calculation reports and checking", "Structural drawings and general notes", "Coordinating with architects and MEP",
               "Answering site queries", "Revisions and drawing control", "National Building Code (NBC) as a reference"]),
     ("Advanced", ["Peer review and proof checking", "Retrofitting and strengthening in short", "Value engineering", "Site visits and inspections",
                   "Professional growth: GATE, M.Tech and chartered status"])],
    tips(["Write assumptions at the top of every calculation.", "Issue drawings with a revision cloud and a revision note every time."],
         ["Answering site queries by phone without a written record.", "Changing a member size on a drawing without updating the calculation."],
         ["A design basis report the checker accepts first time", "A site query answered with a clear sketch the same day"]),
    [BIS, ISTRUCTE, NPTEL, AUTODESK]))

PROJECTS = [
    P("G+3 residential building design", "Model a made-up G+3 RCC building in ETABS or STAAD.Pro, apply dead, live and seismic loads, design beams, columns and footings and write a short report."),
    P("Hand design of a beam, slab and column", "Design one beam, one two-way slab and one column by hand to IS 456 and compare with your software results; explain any difference."),
    P("Steel roof truss for an industrial shed", "Design a steel roof truss for a made-up 20 m span shed: loads, member forces, sections, a bolted joint and a base plate."),
    P("Structural drawing set", "Prepare AutoCAD or Revit drawings for your G+3 building: foundation plan, column schedule, beam and slab details with general notes."),
]
S.append(projects_step(PROJECTS,
    tips(["Show hand checks next to software results.", "List every assumption: grades, loads, soil bearing value, code editions."],
         ["Screenshots of software with no explanation.", "Using one project's numbers across all four projects without thought."],
         ["A 3-minute video walking through your model and checks", "A report a senior could check in 20 minutes"]),
    [STAAD, ETABS, AUTODESK], "Structural Design Engineer (fresher)", time="4-6 weeks", demo="Report, drawings or video link"))
S.append(interview_step("Problem -> Assumptions -> Load path -> Calculation -> Check -> Result",
    ["HR and self-introduction", "Structural analysis basics", "RCC and steel design questions", "Earthquake and wind concepts",
     "Software test: STAAD.Pro or ETABS", "Explaining your projects"],
    tips(["Revise BMD and SFD of standard beams, limit state basics, column and footing design steps.",
          "Be ready to model a small frame in STAAD.Pro or ETABS during a test."],
         ["Quoting clause numbers you are not sure of; explain the idea instead.", "Saying 'the software designs it' without knowing the checks."],
         ["Doing a quick beam moment check on paper", "Explaining why a soft storey is dangerous"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Design safe RCC and steel structures: analysis basics, loads, IS 456 beams, slabs, columns and footings, IS 800 steel, earthquake and wind design, STAAD.Pro and ETABS, drawings and design office practice. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Load path first, software second.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech or M.Tech in civil or structural engineering, or final-year student", "time": "6-9 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a trainee or junior engineer in a design office", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already designs buildings and checks juniors' work", "time": "2 months", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Graduate Engineer Trainee (design), Structural Draughtsman, Detailing Engineer, BIM Modeller and Site Engineer roles. Structural consultancies, EPC companies, PEB makers and infra design firms hire in Mumbai, Pune, Bengaluru, Hyderabad, Chennai and NCR; GATE and an M.Tech in structures help a lot.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Analyse beams, frames and trusses by hand", "Work out loads and load combinations", "Design RCC beams, slabs, columns and footings",
               "Design steel members and connections", "Apply earthquake and wind design concepts",
               "Model, design and check buildings in STAAD.Pro or ETABS and issue drawings"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("sdmech", [
    Q("e", "A simply supported beam of span 6 m carries a UDL of 20 kN/m. What is the maximum bending moment?", "90 kNm", ["120 kNm", "60 kNm", "360 kNm"],
      "wL squared / 8 = 20 x 36 / 8 = 90 kNm.", chk="F(20 * 6 * 6, 8)"),
    Q("e", "For the same beam (6 m span, 20 kN/m UDL), what is the support reaction at each end?", "60 kN", ["120 kN", "30 kN", "90 kN"],
      "Total load 120 kN shared equally: 60 kN.", chk="20 * 6 / 2"),
    Q("e", "How many reaction components does a fixed support in a 2D frame have?", "Three: two forces and one moment", ["One: a vertical force only",
      "Two: a vertical and a horizontal force", "Four: three forces and one moment"], "A fixed end resists both translations and rotation."),
    Q("e", "Bending moment is maximum at the point where shear force is...", "Zero (changes sign)", ["Maximum", "Equal to the reaction", "Equal to the load"],
      "dM/dx = V, so M peaks where V crosses zero."),
    Q("m", "What is the moment of inertia of a 300 mm wide x 600 mm deep rectangle about its centroidal horizontal axis?", "5.4 x 10^9 mm4",
      ["1.35 x 10^9 mm4", "1.8 x 10^7 mm4", "10.8 x 10^9 mm4"], "b d cubed / 12 = 300 x 600^3 / 12 = 5.4 x 10^9.", chk="F(300 * 600 ** 3, 12) / 10 ** 9"),
    Q("m", "A 4 m cantilever carries a point load of 15 kN at its free end. What is the moment at the fixed end?", "60 kNm", ["30 kNm", "120 kNm", "15 kNm"],
      "P x L = 15 x 4 = 60 kNm.", chk="15 * 4"),
    Q("m", "A simply supported beam of span 5 m has a 40 kN point load at mid-span. What is the maximum moment?", "50 kNm", ["100 kNm", "200 kNm", "25 kNm"],
      "PL / 4 = 40 x 5 / 4 = 50 kNm.", chk="F(40 * 5, 4)"),
    Q("m", "A beam has section modulus 1.8 x 10^7 mm3 and carries a moment of 90 kNm. What is the maximum bending stress?", "5 N/mm2", ["50 N/mm2", "0.5 N/mm2", "16.2 N/mm2"],
      "M / Z = 90 x 10^6 / 1.8 x 10^7 = 5 N/mm2.", chk="F(90 * 10 ** 6, 18 * 10 ** 6)"),
    Q("h", "If the span of a simply supported beam with UDL is doubled (same load per metre, same section), the mid-span deflection becomes...", "16 times",
      ["2 times", "4 times", "8 times"], "Deflection = 5wL^4/384EI, so doubling L gives 2^4 = 16.", chk="2 ** 4"),
    Q("h", "A pin-ended steel column has EI = 2,000 kNm2 and length 4 m. What is its Euler buckling load (1 decimal)?", "1233.7 kN",
      ["493.5 kN", "4934.8 kN", "308.4 kN"], "pi squared EI / L squared = 9.8696 x 2000 / 16 = 1233.7 kN.", chk="F(math.pi ** 2 * 2000 / 16)"),
])
QS["s2"] = ("sdload", [
    Q("e", "Using 25 kN/m3 for reinforced concrete, what is the self weight of a 150 mm thick slab?", "3.75 kN/m2", ["1.5 kN/m2", "37.5 kN/m2", "6.0 kN/m2"],
      "0.15 x 25 = 3.75 kN/m2.", chk="F(15, 100) * 25"),
    Q("e", "Which load comes from people, furniture and movable items?", "Imposed (live) load", ["Dead load", "Wind load", "Earthquake load"],
      "Live loads vary with use; dead loads are permanent."),
    Q("e", "In the limit state method, the usual partial safety factor on dead plus imposed load for collapse is...", "1.5", ["1.0", "1.15", "2.0"],
      "IS 456 uses 1.5 (DL + LL) for the basic collapse combination."),
    Q("e", "What is the load path of a typical RCC frame building?", "Slab to beams to columns to footings to soil", ["Soil to footings to slab to beams",
      "Columns to slab to beams to roof", "Beams to walls to roof to footings"], "Loads flow downward through stiffer elements to the ground."),
    Q("m", "A beam is 300 mm wide and 600 mm deep. Using 25 kN/m3, what is its self weight per metre?", "4.5 kN/m", ["45 kN/m", "1.8 kN/m", "7.5 kN/m"],
      "0.3 x 0.6 x 25 = 4.5 kN/m.", chk="F(3, 10) * F(6, 10) * 25"),
    Q("m", "A beam carries 10 kN/m dead load and 4 kN/m live load. What is the factored load for the 1.5 (DL + LL) combination?", "21 kN/m", ["14 kN/m", "28 kN/m", "16.1 kN/m"],
      "1.5 x 14 = 21 kN/m.", chk="F(15, 10) * (10 + 4)"),
    Q("m", "A 230 mm brick wall, 3 m high, sits on a beam. Using 20 kN/m3 for brickwork, what line load does it put on the beam?", "13.8 kN/m",
      ["6.9 kN/m", "60 kN/m", "4.6 kN/m"], "0.23 x 3 x 20 = 13.8 kN/m.", chk="F(23, 100) * 3 * 20"),
    Q("m", "Which Indian Standard has separate parts for dead, imposed, wind, snow and load combinations?", "IS 875", ["IS 456", "IS 800", "IS 2386"],
      "IS 875 Parts 1 to 5 cover these loads."),
    Q("h", "Why is pattern loading used for continuous beams?", "Live load on alternate spans can give larger span and support moments than full loading",
      ["It lowers the total weight on the frame, so smaller and lighter beams can be used everywhere", "It is only needed when there is no dead load", "It replaces the need for load combinations"],
      "Some spans loaded and others empty can govern."),
    Q("h", "A slab has 3.75 kN/m2 self weight, 1.0 kN/m2 finishes and 2.0 kN/m2 live load. What is the factored load at 1.5 (DL + LL)?", "10.125 kN/m2",
      ["6.75 kN/m2", "8.625 kN/m2", "13.5 kN/m2"], "1.5 x (3.75 + 1.0 + 2.0) = 10.125.", chk="F(15, 10) * (F(375, 100) + 1 + 2)"),
])
QS["s3"] = ("sdrcc", [
    Q("e", "In IS 456 limit state design, what is the design yield stress of Fe 500 steel?", "435 N/mm2", ["500 N/mm2", "415 N/mm2", "250 N/mm2"],
      "0.87 fy = 0.87 x 500 = 435.", chk="F(87, 100) * 500"),
    Q("e", "Using Ec = 5000 x square root of fck, what is the modulus of elasticity of M25 concrete?", "25,000 N/mm2", ["5,000 N/mm2", "125,000 N/mm2", "12,500 N/mm2"],
      "5000 x 5 = 25,000 N/mm2.", chk="5000 * math.isqrt(25)"),
    Q("e", "A slab whose long span is more than twice its short span usually behaves as a...", "One-way slab", ["Two-way slab", "Flat slab", "Cantilever slab"],
      "Load goes mainly along the short span."),
    Q("e", "What do stirrups in a beam mainly resist?", "Shear", ["Axial compression", "Temperature change", "Direct tension in the top bars"],
      "Stirrups carry shear beyond what concrete can take."),
    Q("m", "Using the basic span to effective depth ratio of 20 for a simply supported beam, what is the minimum effective depth for a 5 m span before modification factors?",
      "250 mm", ["100 mm", "500 mm", "400 mm"], "5000 / 20 = 250 mm.", chk="F(5000, 20)"),
    Q("m", "Why does IS 456 limit the neutral axis depth (xu,max) in flexure?", "So the steel yields before concrete crushes, giving a ductile failure with warning",
      ["So the beam uses the least concrete possible and the formwork cost stays as low as it can be", "So shear reinforcement is never needed", "So the beam can be cast without any formwork"],
      "Under-reinforced sections fail slowly with visible cracking."),
    Q("m", "Minimum tension steel in a beam is 0.85 b d / fy. For b = 230 mm, d = 400 mm and Fe 500, what is it (1 decimal)?", "156.4 mm2",
      ["184.0 mm2", "78.2 mm2", "312.8 mm2"], "0.85 x 230 x 400 / 500 = 156.4.", chk="F(85, 100) * 230 * 400 / 500"),
    Q("m", "For high-strength deformed bars in a slab, the minimum steel is commonly taken as 0.12% of the gross area. For a 1 m strip of 150 mm slab, that is...",
      "180 mm2 per metre", ["120 mm2 per metre", "1800 mm2 per metre", "225 mm2 per metre"], "0.0012 x 1000 x 150 = 180.", chk="F(12, 10000) * 1000 * 150"),
    Q("h", "Mu,lim = 0.133 fck b d squared for Fe 500. For M25, b = 300 mm, d = 550 mm, what is Mu,lim (nearest kNm)?", "302 kNm", ["251 kNm", "354 kNm", "201 kNm"],
      "0.133 x 25 x 300 x 550^2 = 301.7 x 10^6 Nmm.", chk="F(133, 1000) * 25 * 300 * 550 ** 2 / 10 ** 6"),
    Q("h", "When is a doubly reinforced beam used?", "When the factored moment is more than the limiting moment and the depth cannot be increased",
      ["When the beam has no live load at all and carries only its own self weight and floor finish", "When the beam is shorter than 1 m in span", "When the concrete grade is higher than M40"],
      "Compression steel adds capacity when depth is fixed."),
])
QS["s4"] = ("sdcol", [
    Q("e", "A column is usually treated as short when its effective length to least lateral dimension ratio is...", "Less than 12", ["More than 30", "Exactly 50",
      "More than 12 always"], "Below 12 it is short; above, slenderness effects need checking."),
    Q("e", "The range of longitudinal steel in an RCC column per IS 456 is...", "0.8% to 6% of gross area (about 4% in practice)", ["0.12% to 0.5% of gross area",
      "10% to 15% of gross area", "Any amount with no limits at all"], "Limits ensure ductility and allow concreting."),
    Q("e", "What do you need from the geotechnical report to size a footing?", "The safe bearing capacity of the soil at the founding depth",
      ["The colour and smell of the soil at the surface of the plot", "The cement brand used on site", "The live load on the roof slab"], "Footing area depends on allowable soil pressure."),
    Q("e", "Lateral ties in a column...", "Hold the main bars in place and stop them buckling outward", ["Carry most of the axial load alone, so the main bars can be thinner", "Replace the need for cover",
      "Add weight so the column is stable"], "Ties restrain bars and confine concrete."),
    Q("m", "Pu = 0.4 fck Ac + 0.67 fy Asc. A 400 x 400 mm column, M25, Fe 500, Asc = 1,600 mm2. What is Pu (nearest kN)?", "2120 kN", ["1600 kN", "2584 kN", "1856 kN"],
      "Ac = 160,000 - 1,600 = 158,400. 0.4 x 25 x 158,400 + 0.67 x 500 x 1,600 = 2,120,000 N.", chk="(F(4, 10) * 25 * (160000 - 1600) + F(67, 100) * 500 * 1600) / 1000"),
    Q("m", "A column carries 900 kN service load. Adding 10% for footing self weight and with safe bearing capacity 200 kN/m2, what footing area is needed?", "4.95 m2",
      ["4.5 m2", "9.9 m2", "5.5 m2"], "990 / 200 = 4.95 m2.", chk="F(900 * 11, 10) / 200"),
    Q("m", "Which checks are critical when deciding the depth of an isolated footing?", "One-way shear and punching shear", ["Wind drift and torsion",
      "Fire rating and acoustics", "Slump and cube strength"], "Footing depth is usually governed by shear."),
    Q("m", "Why is a column with moments designed using an interaction diagram?", "Axial load and bending act together, and the safe pairs form a curve",
      ["Because columns never carry axial load", "Because it removes the need for ties", "Because footings, slabs and beams are all designed on that same chart"],
      "Capacity in bending changes with axial load."),
    Q("h", "In ductile detailing for earthquake zones, why are ties placed closer near beam-column joints?", "To confine concrete where plastic hinges and high shear are expected",
      ["To save steel in the middle of the column", "To make the column look thicker on drawings", "Because concrete at mid-height is always weaker and needs more steel to hold"],
      "Close ties give ductility at the column ends."),
    Q("h", "The soil report gives safe bearing capacity at 2 m depth, but site excavation finds soft filled soil at that level. What should the designer do?",
      "Stop and get the soil checked, then revise the founding level or foundation type", ["Keep the same design, since the soil report is already signed and approved by the client",
      "Increase concrete grade only and continue", "Ask the site to add more steel in the column"], "Design must match the real ground."),
])
QS["s5"] = ("sdsteel", [
    Q("e", "What is the yield stress of E250 structural steel?", "250 N/mm2", ["410 N/mm2", "500 N/mm2", "200 N/mm2"],
      "E250 means fy = 250 MPa."),
    Q("e", "For a bolt of property class 8.8, the ultimate tensile strength is about...", "800 N/mm2", ["88 N/mm2", "640 N/mm2", "880 N/mm2"],
      "The first number x 100 = 800 MPa; yield is 0.8 x 800 = 640.", chk="8 * 100"),
    Q("e", "What is the slenderness ratio of a compression member?", "Effective length divided by the least radius of gyration",
      ["Cross-section area divided by the total member length", "Depth divided by the width", "Load divided by the area"], "Higher slenderness means lower buckling strength."),
    Q("e", "Which steel building type uses tapered built-up frames and cold-formed purlins for sheds?", "Pre-engineered building (PEB)", ["Flat slab building",
      "Load-bearing masonry", "Shell roof"], "PEB members are made in a factory to suit the moments."),
    Q("m", "A tension member has gross area 2,000 mm2 and fy = 250 N/mm2. Using gamma_m0 = 1.10, what is its design strength in yielding (1 decimal)?", "454.5 kN",
      ["500.0 kN", "550.0 kN", "400.0 kN"], "2000 x 250 / 1.10 = 454,545 N.", chk="F(2000 * 250, 1) / F(110, 100) / 1000"),
    Q("m", "A strut has effective length 3,000 mm and least radius of gyration 30 mm. What is its slenderness ratio?", "100", ["90", "10", "1000"],
      "3000 / 30 = 100.", chk="3000 // 30"),
    Q("m", "Lateral torsional buckling in a steel beam is reduced by...", "Restraining the compression flange at closer intervals", ["Painting the whole beam with a thick fire-protection paint",
      "Using longer bolts at the supports", "Removing the web stiffeners"], "Closer restraints raise the buckling moment."),
    Q("m", "A fillet weld has a leg size of 6 mm. What is its effective throat thickness (taking 0.7 x leg, 1 decimal)?", "4.2 mm", ["6.0 mm", "8.5 mm", "3.0 mm"],
      "0.7 x 6 = 4.2 mm.", chk="F(7, 10) * 6"),
    Q("h", "If the effective length of a pin-ended strut is halved, its elastic (Euler) buckling load becomes...", "4 times", ["2 times", "Half", "8 times"],
      "Euler load is proportional to 1 / L squared.", chk="2 ** 2"),
    Q("h", "Why are slip-critical (friction grip) bolted joints used in some connections?", "Where slip under load or load reversal is not acceptable",
      ["Because they need no tightening at all", "Because they are cheaper than every other joint", "Because welding is not allowed anywhere"],
      "Friction connections stop movement in fatigue or reversal cases."),
])
QS["s6"] = ("sdeq", [
    Q("e", "An open ground storey used for parking, with infilled floors above, can create a...", "Soft storey", ["Strong storey", "Rigid diaphragm", "Shear wall"],
      "The ground floor is far less stiff, so damage concentrates there."),
    Q("e", "Earthquake forces on a building mainly depend on its...", "Mass and stiffness", ["Paint colour and finishes", "Number of windows only",
      "Plot boundary wall"], "Inertia force depends on mass; response depends on stiffness."),
    Q("e", "Which element is very effective at resisting lateral earthquake and wind loads in tall RCC buildings?", "Shear walls", ["Lintels", "Parapets", "Sunshades"],
      "Walls give large lateral stiffness and strength."),
    Q("e", "Strong column, weak beam design means...", "Beams should yield before columns, so the building does not collapse storey-wise",
      ["Columns should be made weaker, so they bend first and absorb the energy safely", "Beams can be left out in upper floors", "Only beams need steel; columns need none"],
      "Hinges in beams keep columns standing."),
    Q("m", "Using Ah = (Z/2)(I/R)(Sa/g) with Z = 0.16, I = 1, R = 5, Sa/g = 2.5, what is Ah?", "0.04", ["0.08", "0.4", "0.02"],
      "0.08 x 0.2 x 2.5 = 0.04.", chk="F(16, 200) * F(1, 5) * F(25, 10)"),
    Q("m", "With Ah = 0.04 and seismic weight W = 20,000 kN, what is the design base shear?", "800 kN", ["400 kN", "8,000 kN", "500 kN"],
      "Vb = Ah x W = 800 kN.", chk="F(4, 100) * 20000"),
    Q("m", "Wind pressure pz = 0.6 Vz squared (N/m2). For Vz = 44 m/s, what is pz (1 decimal)?", "1161.6 N/m2", ["26.4 N/m2", "1936.0 N/m2", "774.4 N/m2"],
      "0.6 x 44^2 = 0.6 x 1936 = 1161.6.", chk="F(6, 10) * 44 ** 2"),
    Q("m", "Why is a higher importance factor used for hospitals and fire stations?", "They must stay usable after an earthquake, so they are designed for larger forces",
      ["They are lighter than homes, so they need extra design load added to stay down", "They are always built on rock", "They have fewer floors than other buildings"],
      "Critical buildings get extra margin."),
    Q("h", "In plan, the centre of mass is far from the centre of stiffness. What does this cause in an earthquake?", "Torsion: the building twists and edge columns get extra force",
      ["The building becomes lighter and safer", "Only vertical loads increase, and the columns at the centre take all of it", "No effect, as long as columns are large"], "Eccentricity creates torsional response."),
    Q("h", "A storey is 3.2 m high and the code drift limit is 0.004 times storey height. What is the allowed storey drift?", "12.8 mm", ["1.28 mm", "128 mm", "8.0 mm"],
      "0.004 x 3200 = 12.8 mm.", chk="F(4, 1000) * 3200"),
])
QS["s7"] = ("sdsoft", [
    Q("e", "In STAAD.Pro, a member is connected between...", "Two nodes", ["Two load cases", "Two materials", "Two drawings"],
      "Members are defined by start and end nodes."),
    Q("e", "In ETABS, buildings are usually modelled by defining...", "Grids and storey levels first", ["Rebar shapes first", "Cost rates first",
      "Paint finishes first"], "Grids and stories set up the whole model."),
    Q("e", "What is the simplest first check of an analysis model?", "Sum of support reactions equals the total applied load", ["The model looks colourful",
      "The file size is small", "The analysis ran to the end without stopping or giving any warning message"], "Equilibrium catches missing or doubled loads."),
    Q("e", "Which software is commonly used to make structural drawings from design results?", "AutoCAD or Revit", ["Tally", "Photoshop", "Outlook"],
      "CAD and BIM tools produce drawings."),
    Q("m", "A one-bay frame model shows total vertical reactions of 480 kN, but your load sheet totals 520 kN. What is the most likely issue?",
      "Some load was not applied, or applied to the wrong members or case", ["The software always shows lower values", "Reactions never match loads in frames",
      "The steel grade was set too high, which always lowers the reactions shown"], "A 40 kN gap means missing load."),
    Q("m", "A rigid diaphragm assumption in ETABS means...", "The floor slab moves as one unit in its own plane", ["The slab carries no gravity load",
      "Columns are pinned at both ends", "Beams have no stiffness"], "In-plane, all floor points move together."),
    Q("m", "Member end releases in STAAD.Pro are used to...", "Model pinned connections that do not carry moment", ["Delete members from the model",
      "Change the concrete grade of the selected members", "Speed up printing"], "Releases tell the program which forces a joint cannot transfer."),
    Q("m", "Why is modal analysis run before a response spectrum earthquake analysis?", "To find the building's natural periods and mode shapes",
      ["To work out the total steel quantity for the project", "To draw the column schedule", "To check the slump of concrete"], "Spectrum analysis combines modal responses."),
    Q("h", "P-delta analysis is important when...", "Large axial loads act on a building that sways, so extra moments build up",
      ["The building has only one storey and no sway", "All loads are perfectly vertical and the frame is braced fully", "Only the roof has live load"],
      "Second-order effects grow with sway and axial load."),
    Q("h", "Your ETABS model shows a beam with a moment 3 times the hand estimate. What should you do?", "Check loads, units, releases and supports before trusting either number",
      ["Use the software number since it is always right", "Use the hand number, since it is smaller and gives a more economical beam", "Average the two and continue"],
      "Find the cause of the difference."),
])
QS["s8"] = ("sdoffice", [
    Q("e", "What goes into a design basis report?", "Codes, materials, loads, soil data, analysis method and key assumptions", ["Only the final drawings",
      "The office leave policy", "The project's sales brochure and the flat prices per square foot"], "It fixes the design rules before design starts."),
    Q("e", "Why is a revision cloud used on a drawing?", "To show exactly what changed in the new revision", ["To decorate the title block",
      "To hide old dimensions that the site no longer needs to read", "To mark areas still not designed"], "Site teams need to see changes at a glance."),
    Q("e", "General notes on structural drawings usually include...", "Concrete grades, steel grade, cover, lap lengths and design codes",
      ["The architect's personal phone number", "The current market rates of steel and cement in the city", "Daily labour attendance"], "Notes give site the rules for all members."),
    Q("e", "The National Building Code of India (NBC) is published by...", "The Bureau of Indian Standards (BIS)", ["The Reserve Bank of India",
      "The Indian Roads Congress", "The Central Pollution Control Board"], "BIS publishes NBC and IS codes."),
    Q("m", "The architect asks to remove a column to open up a hall. What is the right response?", "Check the load path, propose a transfer beam or other option, and show the cost and depth impact",
      ["Agree at once, delete it from the model and tell the architect it is done", "Refuse without giving any reason", "Ask the site to remove it during construction"],
      "Offer safe options with their trade-offs."),
    Q("m", "A site engineer asks by phone if a beam can be cast with 2 bars instead of 3. What should you do?", "Check the design and reply in writing with a sketch",
      ["Say yes to save time", "Say yes, as long as the two bars used are a little thicker than before", "Ignore the call until the next visit"], "Every change needs a check and a record."),
    Q("m", "Value engineering in structural design means...", "Reducing cost without reducing safety or function", ["Using the cheapest steel brand available, whatever its grade",
      "Removing all safety factors", "Designing only for dead load"], "Better choices, not lower standards."),
    Q("m", "A drawing was issued as Rev 2. Site is still using Rev 1 for a footing. What is the risk and fix?", "Wrong work is built; withdraw old copies and confirm Rev 2 is on site",
      ["No risk; revisions are only for the office", "Fix it later during finishing work, when the site is less busy than now", "Ask the site to mix both revisions"], "Drawing control prevents rework."),
    Q("h", "An old building needs an extra floor. What should the designer check first?", "The existing structure's real strength, detailing and foundations, by survey and tests",
      ["Only the new floor's beams and slab", "The paint condition of the outer walls", "The market price of the extra flats and how fast they can be sold to buyers"],
      "The old frame and footings must carry the new load."),
    Q("h", "A checker finds that your column design used fck of M30 but the drawings say M25. What should happen?", "Redo the design with M25 or change the drawings with approval, and record it",
      ["Leave it as it is, because 5 MPa makes no real difference to a column", "Change the site cube results to M30", "Remove the grade note from the drawings"],
      "Design and drawings must match."),
])
QS["s9"] = ("sdproj", [
    Q("e", "What makes a structural design project strong in an interview?", "Clear assumptions, loads, hand checks and drawings that match the model",
      ["Many software screenshots with coloured results but no explanation of what they mean", "A report copied from a textbook example", "Only a 3D picture of the building"], "Show you can check your own work."),
    Q("m", "Your hand design and software give 8% different moments for a beam. How do you explain this?", "Explain the reasons, such as continuity, load distribution or self weight, and which you trust",
      ["Say the software is always wrong", "Hide the hand design from the report", "Say a difference is normal between hand and software results, and stop there without reasons"], "Explaining differences shows understanding."),
    Q("e", "Which items should your G+3 building report list at the start?", "Codes, grades, loads, soil bearing value and software used", ["Your college fee receipts",
      "The colour scheme and the materials used on the front elevation", "Only the total steel weight"], "Assumptions come first."),
    Q("m", "How should you present your steel truss project?", "Loads -> member forces -> section choice -> connection check -> drawing", ["Start with the final drawing only",
      "Talk only about the software menus and commands you used for the model", "Show the total weight and stop"], "Follow the design flow."),
    Q("h", "The interviewer asks how your G+3 design changes for G+15. What is the best answer?", "Lateral loads govern more: add shear walls, check drift, P-delta and foundations",
      ["Nothing changes except adding more floors in the model and running the same design again", "Only the slab thickness increases", "Columns can get smaller at the base"],
      "Taller buildings need lateral systems and more checks."),
])

TASKS = {
    "s1": ["Draw SFD and BMD by hand for 5 beams: simply supported with UDL, with a point load, a cantilever, an overhanging beam and a fixed beam.",
           "Build an Excel sheet that gives I, Z and bending stress for any rectangular section and moment."],
    "s2": ["Make a load sheet for a made-up residential floor: slab self weight, finishes, walls, live load and factored loads.",
           "Trace the load path of a simple 3-bay building plan by hand and mark loads on every beam."],
    "s3": ["Design a simply supported RCC beam and a two-way slab by hand for a made-up house, and check against an Excel sheet.",
           "Make an Excel sheet for singly reinforced beam design: Mu,lim, steel area, minimum and maximum steel checks."],
    "s4": ["Design a short axially loaded column and its isolated footing by hand, including punching shear.",
           "Draw a column schedule and a footing detail in AutoCAD for 6 columns."],
    "s5": ["Find member forces of a 12 m span Pratt truss by the method of joints and choose angle sections from section tables.",
           "Design a bolted connection for a tension member and sketch it with bolt spacing and edge distances."],
    "s6": ["Work out seismic base shear for a made-up G+4 building by the equivalent static idea and distribute it over the floors.",
           "List the irregularities in 3 building plans (L-shape, open ground floor, off-centre lift core) and suggest fixes."],
    "s7": ["Model a 2-bay, 2-storey frame in STAAD.Pro or ETABS, apply loads and compare reactions and one beam moment with hand results.",
           "Write a one-page modelling checklist you will use on every project."],
    "s8": ["Write a 2-page design basis report for a made-up G+4 residential building.",
           "Prepare a drawing register with revision numbers, dates and issue status for 10 structural drawings."],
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
