#!/usr/bin/env python3
"""Mechanical Design Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/mechanical-design-engineer.py            write both files
python3 scripts/paths/mechanical-design-engineer.py --verify   also check every number question by running it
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



ROLE = "mechanical-design-engineer"
TITLE = "Mechanical Design Engineer"


# ---------------------------------------------------------------- roadmap

NPTEL = web("NPTEL mechanical engineering courses (free, IIT faculty)", "https://nptel.ac.in/")
SWAYAM = web("SWAYAM (free government courses)", "https://swayam.gov.in/")
SW_HELP = web("SOLIDWORKS help and tutorials", "https://help.solidworks.com/")
AUTODESK = web("Autodesk Learning (free AutoCAD and Fusion courses)", "https://www.autodesk.com/learn")
ONSHAPE = web("Onshape Learning Center (free CAD courses)", "https://learn.onshape.com/")
FREECAD = web("FreeCAD (free, open-source CAD)", "https://www.freecad.org/")
ASME = web("ASME Y14.5 dimensioning and tolerancing (standard overview)", "https://www.asme.org/codes-standards/find-codes-standards/y14-5-dimensioning-tolerancing")
MITOCW = web("MIT OpenCourseWare: mechanical engineering", "https://ocw.mit.edu/")

S = []
S.append(step(1, "Engineering drawing basics", "2-3 weeks",
    [("Core", ["Orthographic projection: first and third angle", "Isometric views", "Sectional views", "Dimensioning rules", "Line types and the title block",
               "Scales and sheet sizes", "Reading assembly drawings"]),
     ("Advanced", ["BIS SP 46 drawing practice", "Auxiliary views", "Bill of materials (BOM)", "Welding symbols", "Surface finish and thread symbols"])],
    tips(["Sketch by hand first: if you cannot sketch a part in three views, CAD will not save you.", "Pick up any real drawing (a pump, a bracket) and explain every line and number on it."],
         ["Mixing first-angle and third-angle views on one sheet.", "Dimensioning the same feature twice, which creates conflicts on the shop floor."],
         ["A drawing a machinist can make the part from without calling you", "Reading a supplier drawing in five minutes"]),
    [NPTEL, web("BIS (Bureau of Indian Standards)", "https://www.bis.gov.in/"), yt("NPTEL", "nptelhrd"), yt("Engineering Funda", "EngineeringFunda", "Hindi")],
    note="Mechanical design roles start with drawings. Core companies (auto OEMs and suppliers, machine builders, design service firms) test drawing reading in almost every interview."))
S.append(step(2, "2D CAD with AutoCAD", "2 weeks",
    [("Core", ["AutoCAD interface and basic commands", "Layers and line types", "Blocks and attributes", "Dimension styles", "Layouts and plotting",
               "Drawing a machine part in 2D", "DWG and DXF files"]),
     ("Advanced", ["Drawing templates and company standards", "External references (Xrefs)", "Parametric constraints", "DXF profiles for laser and plasma cutting",
                   "Cleaning up imported drawings"])],
    tips(["Draw everything at 1:1 in model space and set scales only in layouts.", "Build a template with your layers, text and dimension styles once and reuse it."],
         ["Drawing on layer 0 and exploding every block.", "Typing dimension values over the real ones instead of fixing the geometry."],
         ["A clean DXF a laser cutter accepts first time", "A layer setup the whole team can follow"]),
    [AUTODESK, web("Autodesk product help", "https://help.autodesk.com/"), yt("Autodesk", "Autodesk"), yt("NPTEL", "nptelhrd")],
    milestone="CAD Draughtsman, Design Trainee"))
S.append(step(3, "3D CAD: SolidWorks, CATIA or Creo", "5-6 weeks",
    [("Core", ["Sketches, relations and fully defined sketches", "Extrude, revolve, sweep and loft", "Fillets, chamfers, shells and patterns", "Design intent",
               "Assemblies and mates", "Drawings from 3D models", "Configurations and design tables"]),
     ("Advanced", ["Sheet metal design", "Surface modelling basics", "Top-down assembly design", "Interference and clearance checks", "Weldments",
                   "PDM and revision control"])],
    tips(["Learn one tool deeply (SOLIDWORKS, CATIA or Creo, whichever your target companies use); the ideas carry over to the others.", "Name features and keep the feature tree short and readable."],
         ["Unconstrained sketches that break when one dimension changes.", "Copying a model from a website instead of building it yourself."],
         ["A 20-part assembly that moves the way the real one does", "Changing one size and watching the whole model update cleanly"]),
    [SW_HELP, web("MySolidWorks (free tutorials)", "https://my.solidworks.com/"), ONSHAPE, FREECAD, yt("SOLIDWORKS", "SOLIDWORKS"), yt("NPTEL", "nptelhrd")],
    note="Student licences: SOLIDWORKS and CATIA have student editions through colleges; Onshape, Fusion (personal use) and FreeCAD are free to start."))
S.append(step(4, "GD&T, limits and fits", "3 weeks",
    [("Core", ["Why tolerances exist", "Limits and fits: ISO hole-basis system", "Clearance, transition and interference fits", "Datums and the datum reference frame",
               "Feature control frame", "Form tolerances: flatness, straightness, circularity, cylindricity", "Orientation and location: perpendicularity, parallelism, position"]),
     ("Advanced", ["MMC, LMC and bonus tolerance", "Profile and runout", "Tolerance stack-up: worst case and RSS", "ASME Y14.5 and ISO GPS", "Checking GD&T on a CMM"])],
    tips(["For every tolerance you add, ask how the part will be measured.", "Pick datums that match how the part is located when it is assembled."],
         ["Tight tolerances everywhere 'to be safe': they multiply the cost of the part.", "Position tolerances without datums."],
         ["A stack-up that proves a bolt always fits", "Loosening a tolerance and saving machining cost with data"]),
    [ASME, web("ISO 286-1 limits and fits (ISO)", "https://www.iso.org/standard/45975.html"), NPTEL, yt("The Efficient Engineer", "TheEfficientEngineer")]))
S.append(step(5, "Strength of materials and machine design", "4 weeks",
    [("Core", ["Stress, strain and Hooke's law", "Young's modulus and material properties", "Factor of safety", "Bending and shear in beams", "Torsion in shafts",
               "Shafts, keys and couplings", "Bolted and welded joints"]),
     ("Advanced", ["Fatigue and endurance limit", "Stress concentration", "Theories of failure: von Mises and Tresca", "Bearing selection and L10 life", "Gears and belt drives",
                   "Springs"])],
    tips(["Do a hand calculation before every simulation; it tells you the right order of magnitude.", "Keep a design data book (PSG design data book is common in Indian colleges) on your desk."],
         ["Designing to the ultimate strength with no factor of safety.", "Forgetting units: N, mm and MPa go together; mixing m and mm gives answers 1,000 times off."],
         ["Sizing a shaft for torque and bending in one page", "Explaining why a part failed by fatigue, not overload"]),
    [NPTEL, MITOCW, yt("The Efficient Engineer", "TheEfficientEngineer"), yt("Engineering Funda", "EngineeringFunda", "Hindi")],
    milestone="Graduate Engineer Trainee (Design), Junior Design Engineer",
    note="GATE Mechanical covers this step heavily; a good GATE score also opens PSU jobs and M.Tech admissions."))
S.append(step(6, "Materials and manufacturing for designers", "2-3 weeks",
    [("Core", ["Steels, cast iron, aluminium and plastics", "Heat treatment basics", "Machining: turning, milling and drilling", "Casting and forging",
               "Sheet metal: blanking and bending", "Welding processes", "Plastic injection moulding"]),
     ("Advanced", ["DFM and DFA", "Estimating the cost of a part", "Surface treatments and coatings", "Additive manufacturing (3D printing)", "Material selection"])],
    tips(["Visit a machine shop or tool room and watch your kind of part being made.", "Ask the shop floor how they would make your part before you release the drawing."],
         ["Designing features no standard tool can make, such as sharp internal corners in pockets.", "Picking a material only because it was used in the last project."],
         ["A part redesigned to cut machining time by a third", "Choosing between casting and machining with a cost table"]),
    [NPTEL, web("Autodesk Fusion (free for personal use)", "https://www.autodesk.com/products/fusion-360/personal"), yt("Titans of CNC", "TitansofCNC"),
     yt("Lesics", "Lesics")]))
S.append(step(7, "Simulation and analysis (FEA)", "3 weeks",
    [("Core", ["What FEA does", "Meshing and element types", "Boundary conditions and loads", "Reading stress and displacement plots", "Mesh convergence",
               "Static study in SOLIDWORKS Simulation or ANSYS", "Hand-checking FEA results"]),
     ("Advanced", ["Modal analysis", "Thermal analysis", "Contact and nonlinear basics", "CFD basics", "Design optimisation"])],
    tips(["Start with a simple case you can solve by hand, such as a cantilever, and match the FEA to it.", "Report the load case, the fixtures and the mesh with every result."],
         ["Trusting a colourful plot without checking reactions and units.", "Believing the peak stress at a sharp corner or a point load."],
         ["An FEA report your senior can check in ten minutes", "Finding a resonance problem before the prototype shakes"]),
    [web("Ansys Innovation Courses (free)", "https://courses.ansys.com/"), SW_HELP, NPTEL, yt("The Efficient Engineer", "TheEfficientEngineer")]))
S.append(step(8, "Design process at work", "2 weeks",
    [("Core", ["Requirements and specifications", "Concept selection with a Pugh matrix", "Design reviews", "DFMEA (design FMEA)", "Engineering change: ECR and ECN",
               "Drawing release and revision control", "Working with suppliers and the shop floor"]),
     ("Advanced", ["PLM systems (Windchill, Teamcenter, ENOVIA)", "Design validation: DVP&R", "Cost reduction: VA/VE", "Reverse engineering", "Patents and confidentiality basics"])],
    tips(["Write the requirement list before you open CAD.", "Keep a design log: what you decided, why and with whom."],
         ["Sending drawings to suppliers by personal email outside the release system.", "Changing a released part without an ECN."],
         ["A design review where you have already answered most questions", "A DFMEA that caught a real problem early"]),
    [web("ASQ: FMEA", "https://asq.org/quality-resources/fmea"), web("AIAG (automotive quality standards)", "https://www.aiag.org/"), NPTEL, yt("Gemba Academy", "GembaAcademy")],
    milestone="Design Engineer, CAD Engineer"))

PROJECTS = [
    {"id": "s9-bench-vice-assembly-with-drawings", "title": "Bench vice assembly with drawings",
     "brief": "Model a bench vice (or a screw jack) in SOLIDWORKS, CATIA, Creo or Onshape: every part, the full assembly with motion, part drawings with tolerances and a BOM."},
    {"id": "s9-shaft-design-hand-calc-vs-fea", "title": "Shaft design: hand calculation vs FEA",
     "brief": "Size a gearbox shaft for 5 kW at 1,440 rpm: torque, bending, keyway and bearings by hand, then run FEA and explain any difference."},
    {"id": "s9-sheet-metal-enclosure", "title": "Sheet metal enclosure",
     "brief": "Design a sheet metal box for a control panel: bends, flat pattern, DXF for laser cutting, a DFM checklist and a cost estimate in rupees."},
    {"id": "s9-reverse-engineered-product", "title": "Reverse-engineered product",
     "brief": "Measure a household part (a mixer jar coupling, a bicycle part) with a vernier, model it, and make a drawing with GD&T and a short note on how it is made."},
]
S.append({"n": 9, "title": "Projects", "time": "4-5 weeks", "milestone": "Design Engineer (fresher)",
          "note": "A project ticks only when you add its link (CAD files or a drive folder) and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Show the drawings, not just shaded pictures: interviewers read drawings.", "Write the calculation sheet alongside the model."],
                       ["Downloaded models passed off as your own.", "Renders with no dimensions, tolerances or materials."],
                       ["A 2-minute video of the assembly moving", "Before and after cost or weight numbers"]),
          "resources": [SW_HELP, ONSHAPE], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1-2 weeks",
          "framework": "Requirement -> Concept -> Calculation -> CAD and drawing -> Validation -> Result",
          "groups": groups(10, [("Rounds", ["Aptitude and technical written test", "Drawing reading test", "CAD practical test", "Core technical interview: SOM and machine design",
                                            "GD&T and manufacturing questions", "Explaining your own projects", "HR round"])]),
          "tips": tips(["Practise modelling a part from a drawing in 30 minutes; many companies give exactly that test.", "Revise formulas for stress, bending, torsion and fits until you can use them without notes."],
                       ["Saying you know five CAD tools when you have used one for a week.", "Guessing a formula instead of deriving it from basics."],
                       ["Explaining one design decision with numbers", "Spotting a mistake in a drawing they hand you"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Design machine parts that can be made and that do not fail: engineering drawing, AutoCAD, 3D CAD (SOLIDWORKS, CATIA, Creo), GD&T and fits, strength of materials, manufacturing, FEA and the design process. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Draw it right, size it right, make it once.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech or diploma in mechanical, automobile or production, or a final-year student", "time": "6-8 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a draughtsman, CAD trainee or shop floor engineer", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already designs parts and releases drawings", "time": "2 months", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for CAD Engineer, Design Trainee, Graduate Engineer Trainee and Product Design roles. Auto OEMs and their suppliers, machine builders, pump and valve makers and engineering design service firms hire freshers, many in Pune, Chennai, Bengaluru and NCR.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Read and make engineering drawings to standard", "Model parts and assemblies in 3D CAD", "Apply GD&T, limits and fits",
               "Size shafts, beams, joints and bearings by hand", "Design for manufacturing and cost", "Run and check a basic FEA study"],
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
QS["s1"] = ("mdedraw", [
    Q("e", "In first-angle projection (the BIS practice in India), where is the top view placed?", "Below the front view",
      ["Above the front view", "Right of the front view", "Over the side view"], "First angle: the top view goes below the front view; third angle puts it above."),
    Q("e", "On a drawing, hidden edges are shown with...", "Short dashed lines", ["Thick continuous lines", "Thin chain lines", "Thin wavy lines"],
      "Dashed lines mean edges you cannot see from that view."),
    Q("e", "Centre lines of holes and shafts are drawn as...", "Thin long-dash dot lines", ["Thick continuous lines", "Short dashed lines", "Thin freehand lines"],
      "Chain lines mark axes and centres."),
    Q("e", "A drawing scale of 1:2 means the drawing is...", "Half the real size", ["Twice the real size", "The same as real size", "One-fifth the real size"],
      "Drawing : real = 1 : 2."),
    Q("m", "Why does a designer add a sectional view?", "To show internal features clearly", ["To show the part in colour", "To list the part materials", "To show the part's weight"],
      "Cutting the part removes confusing hidden lines."),
    Q("m", "'Ra 1.6' next to a surface on a drawing is...", "Surface roughness in micrometres", ["Hole depth in millimetres", "Hardness on the HRC scale", "Thread pitch in millimetres"],
      "Ra is the average roughness; 1.6 micrometres is a good machined finish."),
    Q("m", "What does 'M10 x 1.25' on a drawing mean?", "Metric thread, 10 mm diameter, 1.25 mm pitch",
      ["Metric thread, 1.25 mm diameter, 10 mm pitch", "Ten threads over a 1.25 mm length", "Module 10 gear with 1.25 mm face"], "M = metric, 10 = nominal diameter, 1.25 = pitch."),
    Q("m", "What does a bill of materials (BOM) list?", "Each part with number, quantity and material", ["Each operator with shift and wage", "Each machine with its price", "Each supplier with its address"],
      "The BOM tells purchase and production what goes into the assembly."),
    Q("h", "On a 1:5 scale drawing, a line measures 42 mm. What is the real length?", "210 mm", ["8.4 mm", "47 mm", "200 mm"],
      "Real = drawing length x 5 = 210 mm.", chk="42 * 5"),
    Q("h", "A common rule for the tapping drill of a metric coarse thread is major diameter minus pitch. What drill suits M10 x 1.5?", "8.5 mm",
      ["10.0 mm", "11.5 mm", "7.0 mm"], "10 - 1.5 = 8.5 mm.", chk="10 - F(3, 2)"),
])
QS["s2"] = ("mdecad", [
    Q("e", "In AutoCAD, layers help you...", "Control colour, line type and visibility by group", ["Make the file open faster on slow office computers", "Turn 2D lines into 3D solids", "Send the drawing to print"],
      "Put centre lines, hidden lines and dimensions on their own layers."),
    Q("e", "A DXF file is often used to...", "Share 2D shapes with other CAD tools and laser cutters", ["Store 3D surfaces only", "Save scanned photos and rendered images of 3D parts", "Keep machine maintenance logs"],
      "DXF is a widely read exchange format for 2D geometry."),
    Q("e", "An AutoCAD block is...", "A named group of objects you can insert many times", ["A locked layer nobody can edit", "A paper size and border setting used only for plotting", "A type of hatch pattern"],
      "Blocks keep standard items like bolts and title blocks consistent."),
    Q("e", "Which command makes a parallel copy of a line at a set distance?", "OFFSET", ["TRIM", "EXTEND", "MIRROR"], "OFFSET copies at a distance you type."),
    Q("m", "Why draw parts at 1:1 in model space?", "Sizes stay real and each layout viewport sets its own scale",
      ["AutoCAD cannot zoom in on small parts", "Plotting works only from model space", "Dimensions placed in layouts cannot be edited or scaled later"], "Real-size geometry keeps measurements correct."),
    Q("m", "You start a LINE at 0,0 and type @50<30. What is the Y coordinate of the end point?", "25", ["43.3", "30", "50"],
      "Y = 50 x sin 30 degrees = 25.", chk="50 * F(1, 2)"),
    Q("m", "From 0,0 you draw @40,0 then @0,30 and close back to the start. How long is the closing line?", "50 mm", ["70 mm", "35 mm", "60 mm"],
      "A 3-4-5 triangle: the square root of 40 squared plus 30 squared is 50.", chk="sqrt(40 ** 2 + 30 ** 2)"),
    Q("m", "A supplier drawing has many duplicate, overlapping lines. Which command removes them?", "OVERKILL", ["PURGE", "EXPLODE", "AUDIT"],
      "OVERKILL deletes duplicate and overlapping geometry; PURGE removes unused definitions."),
    Q("h", "Why attach a plant layout as an external reference (Xref) rather than copying it in?", "Changes to the layout show up wherever it is referenced",
      ["Xrefs lock the drawing so nobody else can open or edit it", "Copying in loses all layer names", "Xrefs remove the need for layers"], "One source file, many drawings that stay current."),
    Q("h", "A laser cutter charges by cut length. A 100 x 60 mm plate has four holes of 10 mm diameter. Total cut length, to the nearest mm?", "446 mm",
      ["320 mm", "571 mm", "360 mm"], "Outline 320 mm plus 4 x pi x 10 = 125.7 mm.", chk="320 + 4 * pi * 10"),
])
QS["s3"] = ("mdemodel", [
    Q("e", "A sketch is 'fully defined' when...", "Dimensions and relations fix every entity", ["All lines are drawn in black", "It has no dimensions and only uses the default grid", "It has been extruded twice"],
      "Nothing can move by accident when you change something else."),
    Q("e", "Which feature turns a 2D profile around an axis to make a shaft?", "Revolve", ["Extrude", "Shell", "Loft"], "Revolve sweeps a profile around an axis."),
    Q("e", "In an assembly, mates are used to...", "Fix how parts touch and move together", ["Change each part's material", "Set the drawing sheet size", "Render the parts in colour"],
      "Mates such as coincident and concentric remove degrees of freedom."),
    Q("e", "The shell feature...", "Hollows a solid to a set wall thickness", ["Adds a thread to a hole", "Mirrors a body about a plane and joins both halves", "Merges two assemblies"],
      "Plastic covers and boxes are often shelled solids."),
    Q("m", "'Design intent' in CAD means...", "The model changes the way you meant when sizes change", ["The model uses the company colours, fonts and title block style", "The model is saved as STEP",
      "The model has a revision block"], "Example: holes that stay centred when the plate width changes."),
    Q("m", "One part file must hold M6, M8 and M10 versions of a bolt. What is the usual way?", "Configurations driven by a design table",
      ["Three copies of the same file", "One sketch with three extrudes", "A drawing with three sheets"], "A design table drives sizes for each configuration."),
    Q("m", "A steel block is 100 x 50 x 20 mm. Steel density is 7.85 g/cm3. What is its mass?", "785 g", ["78.5 g", "7,850 g", "157 g"],
      "Volume = 100 cm3; 100 x 7.85 = 785 g.", chk="F(100 * 50 * 20, 1000) * F(785, 100)"),
    Q("m", "Why run interference detection on an assembly?", "To find parts that overlap before they are made",
      ["To count the parts in the BOM and print a parts list", "To check that sketches are defined", "To reduce the file size"], "Overlaps on screen become fitting problems on the line."),
    Q("h", "In top-down assembly design...", "Parts take sizes from a layout in the assembly", ["Each part is modelled alone first", "Only the top view is modelled",
      "Assemblies are built without mates"], "Change the layout and the linked parts update together."),
    Q("h", "Bend allowance = angle (radians) x (R + K x t). For a 90 degree bend with R = 2 mm, t = 2 mm and K = 0.44, what is it?", "About 4.52 mm",
      ["About 3.14 mm", "About 6.28 mm", "About 5.65 mm"], "(pi / 2) x (2 + 0.88) = 4.52 mm.", chk="pi / 2 * (2 + F(44, 100) * 2)"),
])
QS["s4"] = ("mdegdt", [
    Q("e", "In a '25 H7/g6' fit, the capital letter H refers to...", "The hole's tolerance zone", ["The shaft's tolerance zone", "The hole's hardness", "The part's height"],
      "Capital letters are holes; small letters are shafts."),
    Q("e", "A datum on a drawing is...", "An exact plane, axis or point to measure from", ["The date the drawing was made", "The heaviest part of the assembly, where measuring starts", "The tightest tolerance shown"],
      "Datums set the reference frame for GD&T."),
    Q("e", "Flatness is which type of geometric tolerance?", "Form", ["Location", "Runout", "Orientation"], "Form tolerances (flatness, straightness, circularity, cylindricity) need no datum."),
    Q("e", "In an interference fit...", "The shaft is always larger than the hole", ["The hole is always larger than the shaft", "The parts can slide freely",
      "The parts are glued, not pressed"], "Interference fits are pressed or shrunk together."),
    Q("m", "A hole is 25.000 to 25.021 mm and its shaft is 24.980 to 24.993 mm. What is the maximum clearance?", "0.041 mm", ["0.007 mm", "0.021 mm", "0.028 mm"],
      "Largest hole minus smallest shaft = 25.021 - 24.980.", chk="F('25.021') - F('24.980')"),
    Q("m", "What is the total tolerance of 50 +0.025/-0.015 mm?", "0.040 mm", ["0.010 mm", "0.025 mm", "0.015 mm"],
      "Upper deviation minus lower deviation = 0.025 + 0.015.", chk="F('0.025') + F('0.015')"),
    Q("m", "An 'M' in a circle after a position tolerance means...", "The tolerance applies at maximum material condition",
      ["The part must be made of metal, not plastic or composite", "The size is in millimetres", "The feature is measured by machine"], "At MMC, bonus tolerance grows as the feature departs from MMC."),
    Q("m", "Which fit suits a bronze bush pressed permanently into a housing?", "An interference fit such as H7/p6",
      ["A clearance fit such as H11/c11", "A running fit such as H8/f7", "A sliding fit such as H7/g6"], "Pressed-in parts need interference so they do not spin."),
    Q("h", "A hole is 10.0 to 10.2 mm with a position tolerance of 0.1 mm at MMC. It is made at 10.15 mm. How much position tolerance is allowed?", "0.25 mm",
      ["0.10 mm", "0.15 mm", "0.30 mm"], "Bonus = 10.15 - 10.0 = 0.15; total = 0.1 + 0.15.", chk="F('0.1') + F('10.15') - 10"),
    Q("h", "Three blocks of 20 +/-0.1 mm are stacked. With the root-sum-square (RSS) method, the stack tolerance is about...", "plus or minus 0.17 mm",
      ["plus or minus 0.30 mm", "plus or minus 0.10 mm", "plus or minus 0.03 mm"], "Square root of (3 x 0.1 squared) = 0.173; worst case would be 0.3.", chk="sqrt(3) * 0.1"),
])
QS["s5"] = ("mdesom", [
    Q("e", "Stress is...", "Internal force per unit area", ["Change in length per unit length", "Force times distance", "Mass per unit volume"],
      "Stress = force / area, usually in N/mm2 (MPa)."),
    Q("e", "Within the elastic limit, Hooke's law says...", "Stress is proportional to strain", ["Stress is constant with strain", "Strain is zero under load",
      "Stress rises with temperature"], "The constant is Young's modulus."),
    Q("e", "Factor of safety is...", "Failure or yield strength divided by working stress", ["Working stress divided by density", "Load divided by the weight of the part, measured on a scale",
      "Yield strength times working stress"], "A factor of 2 means the part can take twice the working stress before failing."),
    Q("e", "About what is Young's modulus of steel?", "About 200 GPa", ["About 70 GPa", "About 2 GPa", "About 2,000 GPa"], "Steel is near 200 GPa; aluminium near 70 GPa."),
    Q("m", "A 20 mm diameter steel rod carries a 31.4 kN pull. What is the tensile stress?", "About 100 MPa", ["About 25 MPa", "About 400 MPa", "About 1,570 MPa"],
      "Area = pi x 10 squared = 314 mm2; 31,400 / 314 = 100 MPa.", chk="31400 / (pi * 10 ** 2)"),
    Q("m", "Yield strength is 250 MPa and the working stress is 100 MPa. What is the factor of safety?", "2.5", ["0.4", "1.5", "350"],
      "250 / 100 = 2.5.", chk="F(250, 100)"),
    Q("m", "A 1 m cantilever carries 1 kN at its free end. Where is the largest bending moment and how big is it?", "1 kN m, at the fixed end",
      ["1 kN m, at the free end", "0.5 kN m, at mid-length", "2 kN m, at the fixed end"], "M = W x L = 1 kN x 1 m, largest at the support.", chk="1 * 1"),
    Q("m", "A simply supported beam 4 m long has 10 kN at its centre. What is the largest bending moment?", "10 kN m", ["40 kN m", "20 kN m", "5 kN m"],
      "M = WL / 4 = 10 x 4 / 4.", chk="F(10 * 4, 4)"),
    Q("h", "A motor gives 10 kW at 1,440 rpm. What torque does the shaft carry?", "About 66 N m", ["About 6.9 N m", "About 417 N m", "About 1,440 N m"],
      "T = P x 60 / (2 pi N) = 10,000 x 60 / (2 pi x 1,440) = 66.3 N m.", chk="10000 * 60 / (2 * pi * 1440)"),
    Q("h", "A ball bearing has a dynamic rating C = 30 kN and carries P = 10 kN. Its L10 life is (C/P) cubed million revolutions. What is it?", "27 million revolutions",
      ["3 million revolutions", "9 million revolutions", "81 million revolutions"], "(30 / 10) cubed = 27.", chk="F(30, 10) ** 3"),
])
QS["s6"] = ("mdemfg", [
    Q("e", "Which material suits a light bracket that should not rust easily?", "Aluminium alloy such as 6061", ["Grey cast iron, uncoated", "Plain mild steel, uncoated",
      "High-carbon tool steel"], "Aluminium is light and forms a protective oxide layer."),
    Q("e", "Hardening and tempering a steel shaft is done to...", "Raise strength, then restore some toughness", ["Make it easier to weld", "Lower its density",
      "Change its colour so stores can mark the batch"], "Quenching hardens; tempering reduces brittleness."),
    Q("e", "Which process shapes hot metal by squeezing it between dies, as for crankshafts?", "Forging", ["Casting", "Turning", "Injection moulding"],
      "Forging gives strong grain flow for highly loaded parts."),
    Q("e", "Injection moulding is best for...", "Many identical plastic parts", ["One-off steel prototypes", "Large welded frames", "Hand-made wooden patterns"],
      "Mould cost is high, so it pays off at volume."),
    Q("m", "DFM (design for manufacturing) means...", "Shaping parts so they are easy and cheap to make", ["Making all drawings in one fixed format and approved template", "Testing parts after they fail",
      "Buying parts only from local suppliers"], "Good DFM cuts cost before production starts."),
    Q("m", "Why do cast and moulded parts have draft angles?", "So the part releases from the mould cleanly", ["To make the part look modern", "To add strength at corners",
      "To mark the parting line"], "Straight walls drag and stick in the mould."),
    Q("m", "A 50 mm bar turns at 600 rpm. Cutting speed = pi x D x N / 1,000. What is it?", "About 94 m/min", ["About 30 m/min", "About 188 m/min", "About 9.4 m/min"],
      "pi x 50 x 600 / 1,000 = 94.2 m/min.", chk="pi * 50 * 600 / 1000"),
    Q("m", "Why give internal corners of a milled pocket a radius?", "End mills are round and cannot cut sharp inside corners",
      ["Radii make the pocket deeper", "Sharp inside corners are hard to dimension and check on a drawing", "Radii are needed only for looks"], "Match the corner radius to a standard cutter."),
    Q("h", "Material costs ₹120, machining takes 0.5 hour at ₹600 per hour, and overhead is 20% on both. What is the part cost?", "₹504", ["₹420", "₹444", "₹540"],
      "(120 + 300) x 1.2 = ₹504.", chk="(120 + 300) * F(6, 5)"),
    Q("h", "A 500 mm aluminium bar (expansion 23 x 10^-6 per degree C) warms by 40 degrees C. How much does it grow?", "0.46 mm", ["0.046 mm", "4.6 mm", "0.23 mm"],
      "500 x 23 x 10^-6 x 40 = 0.46 mm.", chk="500 * F(23, 10 ** 6) * 40"),
])
QS["s7"] = ("mdefea", [
    Q("e", "FEA splits a part into...", "Many small elements joined at nodes", ["A few large hand sketches", "Separate drawing views", "Layers of the same colour"],
      "Equations are solved for each element and combined."),
    Q("e", "A boundary condition in FEA describes...", "How the part is held or loaded", ["The colour scale of results", "The sheet size of the report", "The CAD tool used"],
      "Fixtures and loads must match how the real part works."),
    Q("e", "For a ductile metal, the von Mises stress is usually compared with...", "The yield strength", ["The density", "The thermal conductivity", "The hardness number"],
      "Von Mises below yield (with margin) means no yielding."),
    Q("e", "A mesh convergence check means...", "Refining the mesh until results stop changing much", ["Using the coarsest mesh possible", "Meshing only the surfaces",
      "Running the same study twice, unchanged, to see if it repeats"], "Results should not depend on mesh size."),
    Q("m", "Stress at a sharp inside corner keeps rising each time the mesh is refined. What is most likely?", "A singularity from the sharp corner",
      ["A real failure that will happen", "A material that is too strong", "An error in the units only"], "A perfectly sharp corner gives infinite theoretical stress; add a real fillet."),
    Q("m", "Cantilever deflection = PL^3 / (3EI). P = 1,000 N, L = 500 mm, E = 200,000 MPa, and a 20 x 40 mm section (I = bh^3/12, h = 40). What is the tip deflection?",
      "About 1.95 mm", ["About 0.65 mm", "About 5.86 mm", "About 19.5 mm"], "I = 106,667 mm4; 1,000 x 500^3 / (3 x 200,000 x 106,667) = 1.95 mm.",
      chk="F(1000 * 500 ** 3) / (3 * 200000 * F(20 * 40 ** 3, 12))"),
    Q("m", "A modal analysis tells you...", "Natural frequencies and mode shapes", ["The cost of the part", "The heat flow in the part", "The best mesh size"],
      "Used to keep the part away from resonance."),
    Q("m", "Why avoid putting a large force on a single node?", "It creates a false stress peak at that node", ["The solver cannot read forces", "It makes the mesh coarser",
      "It always lowers the stress"], "Spread loads over a realistic area."),
    Q("h", "A motor runs at 1,500 rpm. What excitation frequency should the bracket's natural frequency stay well away from?", "25 Hz", ["1,500 Hz", "150 Hz", "2.5 Hz"],
      "1,500 rev per minute / 60 = 25 Hz.", chk="F(1500, 60)"),
    Q("h", "A rectangular rib in bending shows a factor of safety of 1.4; the customer wants 2.0. Which single change helps most per kg added?", "Make the rib taller",
      ["Make the rib wider", "Add a fillet at the free end", "Paint the rib"], "Bending stiffness grows with height cubed but only linearly with width."),
])
QS["s8"] = ("mdeproc", [
    Q("e", "An ECN (engineering change notice)...", "Approves and records a change to a released design", ["Lists the parts in stock", "Starts a new project budget",
      "Records an operator's attendance and overtime on the shop floor"], "Nobody changes a released part without one."),
    Q("e", "In a classic DFMEA, the RPN is...", "Severity x occurrence x detection", ["Severity + occurrence + detection", "Cost x volume x price", "Weight x strength x safety"],
      "Each is rated 1 to 10."),
    Q("e", "The main purpose of a design review is to...", "Let others find problems before release", ["Approve the project budget", "Pick the drawing font",
      "Sign off the supplier's invoice"], "Cheap to fix on paper, costly to fix in tooling."),
    Q("e", "A Pugh matrix is used to...", "Compare concepts against a baseline", ["Plan the production schedule", "Calculate bending stress", "Order raw material"],
      "Score each concept better, same or worse on each criterion."),
    Q("m", "A failure mode has severity 8, occurrence 4 and detection 5. What is its RPN?", "160", ["17", "40", "320"], "8 x 4 x 5 = 160.", chk="8 * 4 * 5"),
    Q("m", "A supplier is machining revision B though revision C was released last week. What is the likely root cause?", "Drawings were shared outside the release system",
      ["The CAD file was too large", "The supplier's machines are old", "Revision C had no title block"], "Controlled release makes sure only the current revision is used."),
    Q("m", "What does DVP&R stand for?", "Design verification plan and report", ["Drawing version print and release", "Daily vendor price and rate", "Design value per rupee"],
      "It lists every test, its target and its result."),
    Q("m", "Value analysis / value engineering (VA/VE) aims to...", "Cut cost while keeping the needed function", ["Raise the selling price", "Add features customers did not ask for",
      "Remove all safety margins"], "Ask what each feature does and what it costs."),
    Q("h", "Why can a severity 9 failure with RPN 90 need action before a severity 3 failure with RPN 120?", "High severity means safety risk, whatever the RPN",
      ["Lower RPN is always more urgent", "Severity is ignored in FMEA", "An RPN above 100 is never acted on because it is too common"], "The AIAG-VDA approach (action priority) puts severity first."),
    Q("h", "A 2 kg steel plate (7.85 g/cm3) is remade in aluminium (2.70 g/cm3) at the same size. About what will it weigh?", "About 0.69 kg",
      ["About 1.31 kg", "About 0.27 kg", "About 2.90 kg"], "2 x 2.70 / 7.85 = 0.69 kg.", chk="2 * F(270, 785)"),
])
QS["s9"] = ("mdeproj", [
    Q("e", "What makes a CAD project convincing in an interview?", "Drawings, calculations and the reasons for choices", ["Only shaded renders, with lighting, colours and a nice background", "A list of CAD tools used",
      "A good-looking model downloaded from an online library"], "Interviewers check that you can design, not just model."),
    Q("m", "Which line about a design project is strongest?", "Cut bracket weight 18% with ribs; FEA FoS stayed above 2.0", ["Did a bracket design project", "Expert in SOLIDWORKS",
      "Learnt a lot about mechanical design during my final year"], "Specific numbers make it believable."),
    Q("e", "Your shaft FEA and hand calculation differ by 40%. What should you do first?", "Check loads, fixtures and units in both", ["Report the lower number",
      "Delete the hand calculation", "Average the two numbers"], "A large gap usually means a setup or unit mistake."),
    Q("m", "How should you present the reverse-engineering project?", "Requirement -> concept -> calculation -> CAD -> validation -> result",
      ["Only show the final render", "Read out the feature tree", "Talk only about the software features, tools and menus you used for it"], "A clear structure shows how you think."),
    Q("h", "The interviewer asks how your sheet metal box would change for 50,000 units a year. Best answer?", "Move to press tools and redesign features for stamping",
      ["Keep laser cutting every part", "Nothing changes with volume", "Switch every part to 3D printing to save tooling cost"], "Volume changes the process, and the process changes the design."),
])

TASKS = {
    "s1": ["Draw a V-block by hand in first-angle projection: front, top and side views with full dimensions and a title block.",
           "Take any assembly drawing from an NPTEL lecture or a textbook and write its BOM: part names, quantities and likely materials."],
    "s2": ["Draw a flange coupling in AutoCAD (or a free 2D CAD tool) with layers, a dimension style and an A3 layout at 1:2.",
           "Make a DXF of a 150 x 100 mm mounting plate with slots and holes, and write its total cut length for a laser cutting quote."],
    "s3": ["Model a 10-part assembly (a pedestal bearing or a pipe vice) with mates that move like the real thing, and make its exploded view.",
           "Build a bolt with configurations for M6, M8, M10 and M12 driven by a design table."],
    "s4": ["Pick three fits from an ISO 286 table (clearance, transition, interference) for a 30 mm shaft and work out each one's maximum and minimum clearance.",
           "Add datums and GD&T to your flange drawing and write how each callout would be measured."],
    "s5": ["Size a solid shaft for 7.5 kW at 960 rpm with a pulley load in the middle, using maximum shear stress theory and a factor of safety of 2.",
           "Choose a deep groove ball bearing for that shaft from a maker's catalogue and work out its L10 life in hours."],
    "s6": ["For one part in your assembly, write two ways to make it (for example casting vs machining from bar) with steps and a rough rupee cost for each.",
           "Review a friend's model with a DFM checklist: corner radii, draft, wall thickness, hole depths and standard tools."],
    "s7": ["Model a cantilever, run a static study and compare tip deflection and stress with your hand calculation; show a mesh convergence table.",
           "Run a modal study on a motor mounting bracket and compare the first natural frequency with the motor speed."],
    "s8": ["Write a requirement list and a Pugh matrix comparing three concepts for a phone stand or a bicycle carrier.",
           "Write a DFMEA with 10 rows for your vice or screw jack, with severity, occurrence, detection and actions."],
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
