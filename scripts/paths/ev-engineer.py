#!/usr/bin/env python3
"""EV Engineer: writes the roadmap and quiz JSON, and checks every number and code question.

python3 scripts/paths/ev-engineer.py        write both files, then verify (exit 1 on a wrong answer)
python3 scripts/paths/ev-engineer.py -v     also print every checked question
"""

import json
import math
import re
import subprocess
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


def projects_step(projects, time, milestone, tp, resources):
    ps = [{"id": f"s9-{sl(t)}", "title": t, "brief": b} for t, b in projects]
    return {"n": 9, "title": "Projects", "time": time, "milestone": milestone,
            "note": "A project ticks only when you add its link (report, drawing, code or files) and a short video or photos link.",
            "demoLabel": "Video or photos link", "projects": ps,
            "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in ps]}],
            "tips": tp, "resources": resources, "id": "s9"}


def interview_step(framework, rounds, tp):
    return {"n": 10, "title": "Interview preparation on Nm7", "time": "1-2 weeks", "framework": framework,
            "groups": groups(10, [("Rounds", rounds)]), "tips": tp,
            "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                          nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
            "id": "s10", "milestone": "", "note": ""}


# ---------------------------------------------------------------- quiz helpers
# Q(level, question, correct, [3 wrong], why, chk=None, code="")
# chk: a Python expression (math, F available) equal to the first number in the correct option,
#      or "run": run `code` with python3 and its printed output must equal the correct option exactly.

LV = {"e": "easy", "m": "medium", "h": "hard"}
SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, chk=None, code=""):
    q = q.replace("...", "…")
    return dict(level=LV[level], q=q, correct=correct, wrong=wrong, why=why, chk=chk, code=code)


def build_quiz(QS, TASKS):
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


def verify(QS):
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            c = x["chk"]
            if not c:
                continue
            qid = f"{key}-{i + 1}"
            if c == "run":
                r = subprocess.run([sys.executable, "-I", "-c", x["code"]], capture_output=True, text=True, timeout=60)
                got = r.stdout.strip()
                ok = r.returncode == 0 and got == x["correct"] and got not in x["wrong"]
            else:
                got = F(eval(c, {"F": F, "math": math}))  # noqa: S307 - our own constant expressions
                want, dp = first_num(x["correct"])
                tol = F(1, 2 * 10 ** dp) + F(1, 10 ** 9)
                ok = want is not None and abs(got - want) <= tol
                for w in x["wrong"]:
                    wn, wdp = first_num(w)
                    if wn is not None and abs(wn - got) <= F(1, 2 * 10 ** wdp):
                        ok = False
                got = float(got)
            bad += not ok
            if not ok or "-v" in sys.argv:
                print(f"{'OK ' if ok else 'BAD'} {qid}: got {got!r} want {x['correct']!r}")
    return bad


def self_check(road, quiz, QS, TASKS):
    text = json.dumps(road, ensure_ascii=False) + json.dumps(quiz, ensure_ascii=False)
    bad = sorted({c for c in text if ord(c) > 127 and c not in "₹…"})
    assert not bad, bad
    for k in range(1, 9):
        lv = [x["level"] for x in QS[f"s{k}"][1]]
        assert len(lv) == 10 and lv.count("easy") == 4 and lv.count("medium") == 4 and lv.count("hard") == 2, (k, lv)
        assert len(TASKS[f"s{k}"]) == 2
    lv = [x["level"] for x in QS["s9"][1]]
    assert len(lv) == 5 and lv.count("hard") <= 2, lv
    seen = set()
    for sid, (key, qs) in QS.items():
        for x in qs:
            assert len({o.strip() for o in [x["correct"], *x["wrong"]]}) == 4 and len(x["wrong"]) == 3, x["q"]
            k = x["q"] + x["code"]
            assert k not in seen, x["q"]
            seen.add(k)
    n = lo = 0
    for st in quiz["steps"].values():
        for x in st["questions"]:
            L = [len(o) for o in x["options"]]
            n += 1
            lo += L[x["answer"]] > max(v for i, v in enumerate(L) if i != x["answer"])
    print(f"right answer strictly longest in {lo}/{n} = {lo / n:.0%}")


def main(ROLE, road, QS, TASKS):
    road["line"] = road["line"].replace("{TOPICS}", str(sum(len(g["topics"]) for s in road["steps"] for g in s["groups"])))
    quiz = build_quiz(QS, TASKS)
    self_check(road, quiz, QS, TASKS)
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(quiz, indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", sum(len(g["topics"]) for s in road["steps"] for g in s["groups"]))
    sys.exit(1 if verify(QS) else 0)


ROLE = "ev-engineer"
TITLE = "EV Engineer"

# ---------------------------------------------------------------- roadmap

NPTEL = web("NPTEL: free electric vehicle and power electronics courses", "https://nptel.ac.in/courses")
BU = web("Battery University (Cadex)", "https://batteryuniversity.com/")
ARAI = web("ARAI (Automotive Research Association of India)", "https://www.araiindia.com/")
ICAT = web("ICAT (International Centre for Automotive Technology)", "https://www.icat.in/")
MHI = web("Ministry of Heavy Industries", "https://heavyindustries.gov.in/")
BEE = web("Bureau of Energy Efficiency (BEE): EV charging", "https://beeindia.gov.in/")
EAMRIT = web("e-AMRIT (NITI Aayog EV portal)", "https://e-amrit.niti.gov.in/")
MATLAB = web("MATLAB and Simulink Onramp (free, MathWorks)", "https://matlabacademy.mathworks.com/")
OCA = web("Open Charge Alliance (OCPP)", "https://openchargealliance.org/")
EM = yt("The Engineering Mindset", "EngineeringMindset")
EE = yt("Engineering Explained", "EngineeringExplained")
LESICS = yt("Lesics", "Lesics")
LE = yt("Learn Engineering", "LearnEngineering")
EFUNDA = yt("Engineering Funda", "EngineeringFunda", "Hindi")
MLYT = yt("MATLAB", "MATLAB")

S = []
S.append(step(1, "EV basics and vehicle dynamics", "3 weeks",
    [("Core", ["BEV, HEV and PHEV", "Two-, three- and four-wheeler EVs in India", "Main parts of an EV", "Energy and power: kWh and kW",
               "Range and Wh per km", "Road load: rolling, aero and grade forces", "Running cost per km"]),
     ("Advanced", ["Drive cycles (such as MIDC) and range testing", "Regenerative braking energy", "Vehicle weight and payload effects",
                   "Government EV policies as a concept", "Total cost of ownership"])],
    tips(["Work out road load and power for a real scooter and car from their spec sheets.", "Think in Wh per km; it links battery size to range."],
         ["Mixing up kW (power) and kWh (energy).", "Trusting brochure range without knowing the test cycle."],
         ["Estimating range from first principles", "Explaining why a heavy vehicle needs more energy per km"]),
    [NPTEL, EAMRIT, EE, EM, EFUNDA],
    note="EV engineers in India work at two- and three-wheeler makers, car makers, battery pack and BMS makers, motor and controller firms, charging companies and test labs."))
S.append(step(2, "Electrical and power electronics basics", "3 weeks",
    [("Core", ["DC and AC circuits refresher", "Power and energy calculations", "Diodes, MOSFETs and IGBTs", "Rectifiers and inverters",
               "DC-DC converters", "PWM basics", "Low-voltage 12 V system in an EV"]),
     ("Advanced", ["SiC and GaN devices", "Gate drivers", "Switching and conduction losses", "EMI and filtering", "Circuit simulation"])],
    tips(["Simulate a buck converter and an inverter leg before reading controller schematics.", "Track losses in every block; heat is the enemy."],
         ["Ignoring switching losses at high frequency.", "Probing high-voltage circuits with normal probes."],
         ["Explaining how PWM sets motor voltage", "Estimating MOSFET losses for a controller"]),
    [NPTEL, web("All About Circuits: free textbook", "https://www.allaboutcircuits.com/textbook/"), LE, EM]))
S.append(step(3, "Battery cells and packs", "4 weeks",
    [("Core", ["How a lithium-ion cell works", "Chemistries: NMC, LFP and others", "Cell formats: cylindrical, prismatic, pouch",
               "Series and parallel packs", "Capacity, energy and C-rate", "State of charge and state of health", "Battery ageing"]),
     ("Advanced", ["Thermal runaway and its causes", "Pack design: busbars, fuses, contactors", "Cell testing and grading", "Battery swapping as a concept",
                   "Second life and recycling"])],
    tips(["Practise pack sizing: cells in series for voltage, in parallel for capacity.", "Read real cell datasheets: capacity, voltage limits, C-rates, temperature."],
         ["Charging or discharging outside the cell's temperature limits.", "Mixing cells of different capacity or age in one pack."],
         ["Sizing a pack for a target range", "Explaining LFP vs NMC trade-offs"]),
    [BU, NPTEL, LESICS, EE],
    milestone="Battery Engineer (trainee), EV Graduate Engineer Trainee"))
S.append(step(4, "Battery management systems (BMS)", "3 weeks",
    [("Core", ["What a BMS does", "Cell voltage and temperature monitoring", "Over- and under-voltage protection", "Current sensing",
               "Cell balancing: passive and active", "SoC estimation by coulomb counting", "BMS communication over CAN"]),
     ("Advanced", ["SoC with voltage models and Kalman filters", "SoH estimation", "Contactor and precharge control", "Battery safety standards as a concept (such as AIS-156)",
                   "BMS fault logging"])],
    tips(["Write a small coulomb-counting script and test it with sample current data.", "Learn the precharge circuit; every HV pack has one."],
         ["Trusting SoC from voltage alone under load.", "Ignoring temperature limits in charge logic."],
         ["Explaining why a pack needs balancing", "A BMS state diagram from sleep to charging to fault"]),
    [BU, NPTEL, MLYT, LESICS]))
S.append(step(5, "Motors, controllers and drives", "4 weeks",
    [("Core", ["BLDC motors", "PMSM motors", "Induction motors in EVs", "Torque, speed and power", "Motor controllers and inverters",
               "Regenerative braking", "Gear ratio and wheel speed"]),
     ("Advanced", ["Field oriented control (FOC)", "Hall sensors, encoders and resolvers", "Motor efficiency maps", "Hub motors vs mid-drive",
                   "Motor thermal limits"])],
    tips(["Link motor torque and speed to wheel force and vehicle speed through the gear ratio.", "Study a real controller's parameter list: current limits, regen, modes."],
         ["Mixing up peak and continuous ratings.", "Forgetting gear losses when sizing a motor."],
         ["Choosing a motor and gear ratio for a hill-climbing scooter", "Explaining FOC in plain words"]),
    [NPTEL, LESICS, LE, EM, EFUNDA]))
S.append(step(6, "Charging systems and standards", "2-3 weeks",
    [("Core", ["AC and DC charging", "On-board chargers", "Charging levels and power", "Connectors: Type 2 and CCS2", "Bharat AC-001 and DC-001 as concepts",
               "Charging time calculations", "Charging station basics"]),
     ("Advanced", ["OCPP for charger management", "Charging and the grid: load and tariffs", "Smart and scheduled charging",
                   "Light EV connectors as a concept", "Charging safety and earthing"])],
    tips(["Calculate charging time with charger power, efficiency and the slow taper near full.", "Check current standards and rules on official sites; they change."],
         ["Assuming a DC fast charger always delivers its rated power.", "Ignoring the earthing and RCD needs of a charging point."],
         ["Planning chargers for a housing society", "Explaining AC vs DC charging to a customer"]),
    [BEE, OCA, EAMRIT, EE, EM],
    milestone="EV Charging Engineer, EV Service Engineer"))
S.append(step(7, "Vehicle systems, CAN and testing", "3 weeks",
    [("Core", ["Vehicle control unit (VCU)", "CAN bus basics", "Reading CAN messages and DBC files", "Diagnostics and fault codes",
               "Vehicle and component testing", "Homologation and test agencies (ARAI, ICAT) as a concept", "Modelling an EV in MATLAB/Simulink"]),
     ("Advanced", ["Drive-cycle simulation", "Data logging and analysis in Python", "Telematics and connected vehicles", "Functional safety ideas (ISO 26262)",
                   "Over-the-air updates"])],
    tips(["Decode a few CAN frames by hand: ID, bytes, scaling and offset.", "Log test data with timestamps and plot it in Python."],
         ["Changing controller settings on a test vehicle without a record.", "Testing on public roads without permission and safety gear."],
         ["A Simulink model that predicts range on a drive cycle", "Decoding pack voltage from a CAN log"]),
    [MATLAB, ARAI, ICAT, MLYT, EE]))
S.append(step(8, "HV safety, thermal management and manufacturing", "3 weeks",
    [("Core", ["High-voltage safety and PPE", "Isolation and insulation monitoring", "IP ratings for water and dust", "Battery thermal management",
               "Pack assembly and welding", "Quality checks at end of line", "EV service and troubleshooting"]),
     ("Advanced", ["Thermal runaway propagation tests", "Cooling: air, liquid and immersion", "Production quality tools: PFMEA and control plans",
                   "Battery recycling rules as a concept", "Field failure analysis"])],
    tips(["Follow the HV disconnect procedure every time, then verify zero voltage.", "Learn PFMEA; pack and motor plants use it daily."],
         ["Working on HV parts alone or without insulated tools.", "Storing damaged cells with good ones."],
         ["Writing an HV safe-work checklist", "Finding a root cause for a field battery failure"]),
    [BU, MHI, NPTEL, EM, LESICS],
    milestone="EV Engineer, Battery Pack Engineer, EV Test Engineer"))

S.append(projects_step([
    ("Range and pack sizing calculator", "A spreadsheet or Python tool: vehicle mass, Crr, CdA and speed in, road load, Wh per km, pack size, cell count and cost in rupees out."),
    ("Coulomb-counting SoC estimator", "A Python script that reads a current log, estimates SoC with coulomb counting, handles temperature limits and plots the result."),
    ("EV drive model in Simulink", "Model a scooter or small car on a drive cycle with motor, battery and regen; report Wh per km and range."),
    ("Charging plan for a society or office", "Count vehicles, choose AC and DC chargers, estimate load, earthing and cost, and write a one-page plan."),
], "3-4 weeks", "EV Engineer (fresher)",
    tips(["Use real spec sheets for cells, motors and chargers and cite them.", "Show your assumptions and a sanity check for every number."],
         ["Building or opening real HV packs without trained supervision.", "Copied models with no explanation."],
         ["A plot of SoC against time from your script", "A 2-minute video of your model running"]),
    [BU, MATLAB]))
S.append(interview_step("Requirement -> Physics -> Numbers -> Safety -> Trade-offs -> Answer",
    ["HR and self-introduction", "Battery and BMS questions", "Motors and controllers", "Charging and standards",
     "Numerical problems: range, pack, torque, charging time", "Explaining your own projects"],
    tips(["Practise 15 quick numericals: pack size, range, C-rate, torque, charging time.", "Know the products of the company you are meeting."],
         ["Bluffing about standards you have not read.", "Ignoring safety in design answers."],
         ["Sizing a pack on a whiteboard in 5 minutes", "Explaining a thermal runaway case and its lessons"])))

road = {
    "id": ROLE, "title": TITLE,
    "line": "Work on electric vehicles: vehicle dynamics, power electronics, battery cells and packs, BMS, motors and controllers, charging standards, CAN and testing, and HV safety. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Every kilometre starts with a well-designed watt-hour.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech in EEE, ECE, Mechanical or Automobile", "time": "6-8 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in automotive, electrical or electronics work", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already designs or tests vehicle or power electronics systems", "time": "2-3 months", "known": ["s1", "s2"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Battery Engineer, BMS Engineer trainee, EV Service Engineer, EV Test Engineer and Charging Engineer roles. Student teams in electric racing or e-bike builds are strong proof of hands-on skill.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Calculate road load, range and energy use", "Size battery packs and explain cell chemistries",
               "Explain BMS functions and estimate SoC", "Choose motors, controllers and gear ratios",
               "Plan AC and DC charging and calculate charging time", "Work safely with HV systems and test EVs"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("evbasic", [
    Q("e", "A BEV (battery electric vehicle) gets its driving energy from...", "Only its battery pack", ["A petrol engine and a battery",
      "Hydrogen in a fuel cell", "Overhead wires on the road"], "HEVs and PHEVs also have an engine."),
    Q("e", "Which unit measures the energy a battery stores?", "kWh", ["kW", "Nm", "rpm"], "kW is power, the rate of using energy."),
    Q("e", "A car with 30 kWh usable energy uses 150 Wh/km. What is its range?", "200 km", ["450 km", "180 km", "20 km"], "30,000 Wh / 150 Wh per km.",
      chk="F(30000, 150)"),
    Q("e", "Which force grows with the square of speed?", "Aerodynamic drag", ["Rolling resistance", "Vehicle weight", "Grade force on a hill"],
      "So highway range is lower than city range."),
    Q("m", "A 1500 kg car has rolling resistance coefficient 0.01. Using g = 9.81, what is the rolling resistance force?", "About 147 N",
      ["About 15 N", "About 1471 N", "About 1500 N"], "F = Crr x m x g = 0.01 x 1500 x 9.81.", chk="F(1, 100) * 1500 * F(981, 100)"),
    Q("m", "Air density 1.2 kg/m3, Cd 0.3, frontal area 2.2 m2, speed 20 m/s. What is the drag force?", "About 158 N", ["About 79 N", "About 8 N", "About 317 N"],
      "F = 0.5 x rho x Cd x A x v squared = 0.5 x 1.2 x 0.3 x 2.2 x 400.", chk="F(1, 2) * F(12, 10) * F(3, 10) * F(22, 10) * 400"),
    Q("m", "An EV uses 150 Wh/km and electricity costs ₹8 per unit. What is the energy cost per km?", "₹1.2", ["₹12", "₹0.12", "₹5.3"],
      "0.15 kWh x ₹8 = ₹1.20.", chk="F(15, 100) * 8"),
    Q("m", "Total road load is 300 N at 20 m/s. What power is needed at the wheels?", "6 kW", ["15 kW", "0.6 kW", "60 kW"], "P = F x v = 300 x 20 = 6000 W.",
      chk="300 * 20 / 1000"),
    Q("h", "A 1000 kg vehicle climbs a 5% grade. Using g = 9.81, about what is the grade force?", "About 490 N", ["About 50 N", "About 981 N", "About 9810 N"],
      "F = m g sin(atan 0.05), about 9810 x 0.0499.", chk="1000 * 9.81 * math.sin(math.atan(0.05))"),
    Q("h", "A 1500 kg car brakes from 20 m/s to rest and regen recovers 60% of the kinetic energy. How much is recovered?", "180 kJ",
      ["300 kJ", "120 kJ", "18 kJ"], "KE = 0.5 x 1500 x 400 = 300 kJ; 60% = 180 kJ.", chk="F(1, 2) * 1500 * 400 * F(6, 10) / 1000"),
])
QS["s2"] = ("evpe", [
    Q("e", "Which device converts the battery's DC into AC for the traction motor?", "Inverter", ["Rectifier", "Transformer", "Alternator"],
      "The motor controller contains an inverter."),
    Q("e", "In PWM, the duty cycle is...", "The fraction of each period the switch is on", ["The number of switches used in the circuit", "The voltage of the battery pack at rest",
      "The hours the motor runs each day"], "Higher duty cycle gives a higher average voltage."),
    Q("e", "What does the DC-DC converter in an EV usually do?", "Charges the 12 V system from the HV pack", ["Turns AC from the grid into DC for the pack",
      "Drives the traction motor at low speed", "Measures each cell's voltage"], "It replaces the alternator of a petrol car."),
    Q("e", "Which switching device is common in EV traction inverters?", "IGBT or MOSFET", ["Vacuum tube", "Mechanical relay", "Neon lamp"],
      "SiC MOSFETs are growing because they lose less energy."),
    Q("m", "An ideal buck converter steps 72 V down with duty cycle 0.5. What is the output?", "36 V", ["144 V", "72 V", "12 V"], "Vout = D x Vin.",
      chk="72 * F(1, 2)"),
    Q("m", "Why are SiC MOSFETs attractive for EV inverters?", "Lower losses at high voltage and frequency", ["They are the cheapest switches you can buy",
      "They need no gate driver at all", "They work only at low voltage"], "Less loss means smaller cooling and longer range."),
    Q("m", "Switching losses in a power device rise mainly with...", "Switching frequency", ["Cable colour", "Battery chemistry used", "Tyre pressure"],
      "Every on-off transition wastes a little energy."),
    Q("m", "A battery cable carries 100 A and has 0.05 ohm resistance. What power is lost as heat?", "500 W", ["5 W", "50 W", "5000 W"],
      "P = I squared R = 10,000 x 0.05.", chk="100 ** 2 * F(5, 100)"),
    Q("h", "A motor controller is 96% efficient and delivers 20 kW to the motor. About how much heat must it get rid of?", "About 0.83 kW",
      ["About 1.25 kW", "About 4 kW", "About 0.2 kW"], "Input = 20 / 0.96 = 20.83 kW; loss = 0.83 kW.", chk="F(20) / F(96, 100) - 20"),
    Q("h", "Why does a three-phase inverter need dead time between switching the upper and lower devices of a leg?", "To stop both conducting and shorting the DC bus",
      ["To let the motor windings cool between pulses", "To charge the 12 V battery from the HV bus", "To measure the cell voltages"], "Shoot-through would short the supply."),
])
QS["s3"] = ("evbatt", [
    Q("e", "Connecting cells in series increases the pack's...", "Voltage", ["Capacity in Ah", "Internal temperature", "Number of terminals per cell"],
      "Parallel connection increases capacity."),
    Q("e", "Which lithium chemistry is known for long cycle life and good thermal stability, with lower energy density?", "LFP", ["NMC", "Lead-acid", "NiCd"],
      "LFP is common in Indian 2W, 3W and buses."),
    Q("e", "What is a C-rate of 1C for a 50 Ah battery?", "50 A", ["1 A", "5 A", "500 A"], "1C empties the battery in about one hour.", chk="50"),
    Q("e", "State of health (SoH) describes...", "How much capacity is left vs when new", ["How full the battery is right now", "The voltage of one cell at rest",
      "The charger's power rating in kW"], "SoC is how full; SoH is how worn."),
    Q("m", "A pack is built as 14S4P from 3.6 V, 2.5 Ah cells. What are its nominal voltage and capacity?", "50.4 V, 10 Ah", ["14.4 V, 35 Ah",
      "12.6 V, 40 Ah", "201.6 V, 10 Ah"], "14 x 3.6 V = 50.4 V; 4 x 2.5 Ah = 10 Ah.", chk="14 * F(36, 10)"),
    Q("m", "A 72 V, 40 Ah battery stores about how much energy?", "2.88 kWh", ["0.29 kWh", "28.8 kWh", "1.8 kWh"], "72 x 40 = 2880 Wh.", chk="72 * 40 / 1000"),
    Q("m", "A 100 Ah pack is discharged at 200 A. What C-rate is that?", "2C", ["0.5C", "20C", "200C"], "200 / 100 = 2.", chk="200 / 100"),
    Q("m", "Thermal runaway is...", "A self-heating chain reaction in a cell", ["A slow loss of capacity over many years", "A cooling fan running too fast",
      "A charger switching off when full"], "It can spread from cell to cell, so packs need barriers and venting."),
    Q("h", "A scooter needs 3 kWh at 60 V nominal from 3.75 V, 5 Ah cells. How many cells in total?", "160 cells", ["16 cells", "100 cells", "200 cells"],
      "16S for 60 V; 3000 / 60 = 50 Ah, so 10P; 16 x 10 = 160.", chk="(60 / F(375, 100)) * (F(3000, 60) / 5)"),
    Q("h", "Why should cells of different capacity not be mixed in series?", "The weakest cell hits its limits first", ["The pack voltage would simply double",
      "The charger refuses all LFP cells", "Mixed cells cannot be spot welded"], "It is over-discharged or overcharged and ages fast."),
])
QS["s4"] = ("evbms", [
    Q("e", "The main job of a BMS is to...", "Keep every cell within safe limits", ["Drive the traction motor directly", "Charge the 12 V horn circuit",
      "Show music on the dashboard"], "It also estimates SoC and talks to the vehicle."),
    Q("e", "Passive cell balancing works by...", "Bleeding charge from high cells through resistors", ["Moving charge from high cells to low cells",
      "Adding new cells to the pack while driving", "Cooling only the warmest cell in the pack"], "Active balancing moves charge instead of wasting it."),
    Q("e", "Coulomb counting estimates SoC by...", "Adding up current in and out over time", ["Weighing the pack before and after a trip", "Reading the tyre pressure",
      "Counting the charging sessions"], "It drifts, so it is corrected with voltage at rest."),
    Q("e", "Which bus does a BMS commonly use to talk to the vehicle?", "CAN", ["HDMI", "VGA", "SATA"], "CAN is the standard in-vehicle network."),
    Q("m", "A 100 Ah pack at 80% SoC supplies 30 A for 1 hour. What is the new SoC (ideal coulomb counting)?", "50%", ["30%", "77%", "70%"],
      "30 Ah is 30% of 100 Ah; 80 - 30 = 50.", chk="80 - F(30 * 1, 100) * 100"),
    Q("m", "A cell rated 100 Ah now delivers 80 Ah. What is its SoH by capacity?", "80%", ["20%", "125%", "100%"], "80 / 100.", chk="F(80, 100) * 100"),
    Q("m", "Why does an HV pack use a precharge circuit?", "To charge the inverter capacitors slowly first", ["To warm the cells before winter driving",
      "To balance the cells at the factory", "To charge the 12 V battery quickly"], "Closing straight on would cause a huge inrush current."),
    Q("m", "AIS-156 is an Indian automotive standard dealing mainly with...", "Battery safety in two- and three-wheelers", ["Headlamp brightness in heavy trucks",
      "Tyre tread depth for city buses", "Seat belt colours in passenger cars"], "It was strengthened after scooter battery fires; check the latest amendment."),
    Q("h", "What does this coulomb-counting script print?", "30.0", ["70.0", "40.0", "130.0"], "80 - 20 - 40 + 10 = 30. Negative current is charging.",
      chk="run", code="soc = 80.0\ncap_ah = 50.0\nfor amps in [10, 20, -5]:  # 1 hour each\n    soc -= amps * 1 / cap_ah * 100\nprint(round(soc, 1))"),
    Q("h", "Passive balancing bleeds a 4.2 V cell through a 33 ohm resistor. About what current flows?", "About 0.13 A", ["About 1.3 A", "About 7.9 A",
      "About 0.03 A"], "I = 4.2 / 33 = 0.127 A, so balancing is slow.", chk="F(42, 10) / 33"),
])
QS["s5"] = ("evmotor", [
    Q("e", "Which motor type is most common in Indian electric scooters?", "BLDC or PMSM", ["Brushed DC series", "Stepper motor", "Universal motor"],
      "Often fitted as a hub motor or a mid-drive."),
    Q("e", "Regenerative braking...", "Runs the motor as a generator to charge the battery", ["Uses the brake pads to make electricity",
      "Turns off the motor controller fully", "Locks the wheels when parked on a slope"], "It recovers part of the kinetic energy."),
    Q("e", "Hall sensors in a BLDC motor tell the controller...", "The rotor position", ["The battery temperature", "The tyre pressure", "The road gradient"],
      "The controller uses position to switch the right phases."),
    Q("e", "A motor's peak power rating is...", "Power it can give for a short time", ["Power it can give all day long", "Power it uses when parked",
      "Power at zero speed only"], "Continuous rating is lower, limited by heat."),
    Q("m", "A motor gives 30 kW at 3000 rpm. What is its torque?", "About 95.5 Nm", ["About 10.0 Nm", "About 9.5 Nm", "About 955 Nm"],
      "T = P x 60 / (2 pi N) = 30,000 x 60 / (2 pi x 3000).", chk="30000 * 60 / (2 * math.pi * 3000)"),
    Q("m", "A motor spins at 6000 rpm through an 8:1 reduction. What is the wheel speed?", "750 rpm", ["48000 rpm", "6000 rpm", "1333 rpm"], "6000 / 8.",
      chk="F(6000, 8)"),
    Q("m", "An 8-pole PMSM is fed at 200 Hz. What is its speed?", "3000 rpm", ["1500 rpm", "6000 rpm", "1600 rpm"], "N = 120 f / P = 120 x 200 / 8.",
      chk="120 * 200 / 8"),
    Q("m", "Field oriented control (FOC) helps by...", "Controlling torque smoothly and efficiently", ["Removing the need for a battery",
      "Turning the motor into a brushed one", "Fixing the speed at one value"], "It controls the current vector in the rotor's frame."),
    Q("h", "The wheel turns at 750 rpm and its radius is 0.3 m. What is the vehicle speed?", "About 84.8 km/h", ["About 23.6 km/h", "About 47.1 km/h",
      "About 135 km/h"], "v = 750 x 2 pi x 0.3 / 60 = 23.56 m/s = 84.8 km/h.", chk="750 * 2 * math.pi * 0.3 / 60 * 3.6"),
    Q("h", "A motor gives 100 Nm through an 8:1 gearbox (95% efficient) to a 0.3 m wheel. What is the tractive force?", "About 2533 N",
      ["About 2667 N", "About 333 N", "About 253 N"], "Wheel torque = 100 x 8 x 0.95 = 760 Nm; force = 760 / 0.3.", chk="F(100 * 8 * 95, 100) / F(3, 10)"),
])
QS["s6"] = ("evcharge", [
    Q("e", "In AC charging, the AC to DC conversion happens in...", "The vehicle's on-board charger", ["The charging cable itself", "The wall socket",
      "The motor controller only"], "In DC charging, the station does the conversion."),
    Q("e", "Which DC fast charging connector is widely used by electric cars in India?", "CCS2", ["Lightning", "USB-C", "Type 1 (J1772)"],
      "Many four-wheelers in India use CCS2 for DC fast charging."),
    Q("e", "Bharat AC-001 and Bharat DC-001 are...", "Early Indian EV charger specifications", ["Battery chemistries for e-buses", "Motor efficiency classes",
      "Number plate colour codes for EVs"], "They set out low-power AC and DC charging for Indian vehicles; check current standards."),
    Q("e", "OCPP is used to...", "Connect chargers to a management system", ["Measure cell voltage in a BMS", "Control motor torque", "Tune the suspension setup"],
      "It lets operators start sessions, bill and monitor chargers."),
    Q("m", "A 10 kWh battery charges from a 3.3 kW AC charger at 90% efficiency. Ignoring the taper near full, about how long?", "About 3.4 hours",
      ["About 3.0 hours", "About 2.7 hours", "About 33 hours"], "10 / (3.3 x 0.9) = 3.37 h.", chk="10 / (F(33, 10) * F(9, 10))"),
    Q("m", "A 30 kWh pack charges 20% to 80% on a 50 kW DC charger averaging 40 kW. About how long?", "27 minutes", ["36 minutes", "45 minutes", "22 minutes"],
      "18 kWh / 40 kW = 0.45 h = 27 min.", chk="F(30 * 60, 100) / 40 * 60"),
    Q("m", "Why does DC fast charging slow down near full?", "The charger lowers current as cells reach their limit", ["The grid frequency drops a lot at night",
      "The cable cools down too much to carry current", "The car's 12 V battery is running low"], "Constant current, then constant voltage, protects the cells."),
    Q("m", "Ten 7.4 kW AC chargers in a society may all run at once. What peak load can they add?", "74 kW", ["7.4 kW", "740 kW", "17.4 kW"], "10 x 7.4.",
      chk="10 * F(74, 10)"),
    Q("h", "A 7.4 kW single-phase charger on 230 V draws about what current?", "About 32 A", ["About 16 A", "About 10 A", "About 74 A"], "7400 / 230 = 32.2 A.",
      chk="7400 / 230"),
    Q("h", "What is smart (managed) charging?", "Sharing and scheduling power across chargers", ["Charging only from rooftop solar panels",
      "Using a thicker cable to charge faster", "Charging without any earthing"], "It keeps the site within its sanctioned load."),
])
QS["s7"] = ("evcan", [
    Q("e", "CAN bus in a vehicle is used to...", "Let control units share messages", ["Carry HV power to the motor", "Cool the battery pack",
      "Charge the pack from the grid"], "BMS, VCU, motor controller and cluster all talk over CAN."),
    Q("e", "A DBC file describes...", "How to decode CAN messages into signals", ["The car's paint colours and trims", "The battery chemistry and cell maker",
      "The tyre sizes for each variant"], "It lists IDs, bit positions, scaling and units."),
    Q("e", "In India, ARAI and ICAT are...", "Testing and certification agencies", ["Battery cell makers", "Public charging networks", "Car dealers and service centres"],
      "Vehicles are tested for type approval (homologation)."),
    Q("e", "A diagnostic trouble code (DTC) is...", "A stored code that points to a fault", ["A discount code for the next service", "The vehicle's VIN",
      "A charging tariff plan"], "Read with a diagnostic tool."),
    Q("m", "How many different IDs can an 11-bit standard CAN identifier hold?", "2048", ["1024", "4096", "11"], "2 to the power 11.", chk="2 ** 11"),
    Q("m", "On a CAN bus, when two nodes send at once, which wins?", "The message with the lower ID", ["The message with the higher ID",
      "The node that is closer", "Both are lost"], "Lower ID means higher priority in arbitration."),
    Q("m", "Pack voltage is sent as raw 4000 with scale 0.1 V and offset 0. What is the voltage?", "400 V", ["40 V", "4000 V", "0.4 V"], "4000 x 0.1.",
      chk="4000 * F(1, 10)"),
    Q("m", "Why model an EV in Simulink before building it?", "To test design choices cheaply first", ["Simulink replaces all road tests",
      "It is required to drive on roads", "It makes the battery lighter"], "Models predict range and sizing early."),
    Q("h", "A CAN frame's first two data bytes are A0 0F, little-endian, scale 0.1 V. What does this print?", "400.0", ["4096.0", "41000.0", "16.0"],
      "0x0FA0 = 4000; x 0.1 = 400.0.", chk="run", code="data = bytes([0xA0, 0x0F])\nraw = int.from_bytes(data, 'little')\nprint(raw * 0.1)"),
    Q("h", "Which standard covers functional safety of electrical and electronic systems in road vehicles?", "ISO 26262", ["ISO 9001", "IEC 61131-3",
      "ISO 14001"], "It uses ASIL levels to rate safety needs; ISO 9001 is quality, ISO 14001 environment."),
])
QS["s8"] = ("evsafe", [
    Q("e", "Before working on an EV's HV system you must...", "Disconnect HV, lock it and verify zero voltage", ["Just switch off the key and start",
      "Wear normal cotton gloves and begin", "Work fast so the job finishes early"], "Follow the maker's HV disconnect procedure."),
    Q("e", "An IP67 rating means...", "Dust-tight and safe from brief immersion", ["Fire-proof up to 67 C", "67% efficient at full load",
      "Safe to touch up to 67 V"], "First digit is solids, second is water."),
    Q("e", "Battery thermal management keeps cells...", "In their ideal temperature range", ["At exactly 0 C", "Always above 60 C", "At the charger's temperature"],
      "Heat speeds ageing; cold cuts power and charging."),
    Q("e", "An insulation monitoring device in an EV checks...", "Leakage between HV and the chassis", ["Tyre pressure on all wheels", "Cabin air quality and dust", "Paint thickness on panels"],
      "Low insulation resistance is a shock risk."),
    Q("m", "Which cooling is common in high-power car packs?", "Liquid cooling with cold plates", ["No cooling at all", "Only a cabin fan",
      "Ice packs changed daily"], "Many small 2W packs use air or passive cooling."),
    Q("m", "PFMEA in a pack plant is used to...", "Find and reduce process failure risks", ["Set the selling price of each pack", "Design the car's logo and badge",
      "Pick charging tariffs"], "Each failure mode gets severity, occurrence and detection ratings."),
    Q("m", "Which joining method is common for connecting cylindrical cells to busbars?", "Laser or resistance welding", ["Soldering with a hot iron",
      "Glue alone", "Tying with wire"], "Heat must be low and joints repeatable."),
    Q("m", "A damaged or swollen cell should be...", "Isolated in a safe area and sent for proper handling", ["Stored on the shelf with the good cells",
      "Charged fully to check if it still works", "Thrown in normal waste with packaging"], "It can catch fire later."),
    Q("h", "A pack is 400 V and the insulation monitor needs at least 500 ohm per volt. What minimum insulation resistance is that?", "200 kohm",
      ["500 kohm", "20 kohm", "800 kohm"], "400 x 500 = 200,000 ohm.", chk="400 * 500 / 1000"),
    Q("h", "In an RPN (PFMEA), severity 8, occurrence 3, detection 4 gives...", "96", ["15", "32", "24"], "RPN = S x O x D.", chk="8 * 3 * 4"),
])
QS["s9"] = ("evproj", [
    Q("e", "In your range calculator project, which input most changes highway range?", "Drag (Cd x frontal area)", ["Seat fabric colour",
      "Number of speakers", "Paint finish type"], "Drag grows with speed squared."),
    Q("m", "Your calculator says 120 Wh/km and the pack is 3 kWh with 90% usable. What range does it show?", "22.5 km", ["25 km", "40 km", "2.5 km"],
      "2700 / 120 = 22.5 km.", chk="F(3000 * 9, 10) / 120"),
    Q("m", "Your SoC script drifts over a long test. What is a sensible fix?", "Reset SoC from rest voltage at times", ["Ignore the drift completely",
      "Double all the current values", "Remove the temperature limits"], "Coulomb counting errors add up over time."),
    Q("h", "In your Simulink model, adding regen lowers Wh/km most on...", "Stop-start city driving cycles", ["Constant highway speed",
      "A parked vehicle", "Charging sessions"], "More braking events give more energy to recover."),
    Q("e", "What makes a charging plan project convincing in an interview?", "Load numbers, costs and safety notes", ["Only photos of chargers you saw",
      "A list of popular car brands", "A logo design for the society"], "It shows engineering judgement."),
])

TASKS = {
    "s1": ["Pick one Indian scooter and one car; from their spec sheets, estimate road load at 40 and 80 km/h and the Wh per km.",
           "Make a table comparing BEV, HEV and PHEV: parts, energy source, charging and typical use in India."],
    "s2": ["Simulate a buck converter in a free simulator and plot output voltage for 3 duty cycles.",
           "Draw the power path of an EV from charger to wheels and label each converter."],
    "s3": ["Size a pack for a 3-wheeler: 48 V nominal, 7 kWh, using a real cell datasheet. Give S, P, cell count and weight.",
           "Write a one-page comparison of NMC and LFP: energy, life, safety, cost and Indian use cases."],
    "s4": ["Write a Python coulomb-counting script with temperature cut-offs and test it on a sample current log.",
           "Draw a BMS state diagram: sleep, standby, drive, charge, fault, with the conditions for each change."],
    "s5": ["Choose a motor and gear ratio for a scooter to climb a 10% grade at 20 km/h with 150 kg load. Show torque and power.",
           "Plot torque and power against speed for a motor from its datasheet and mark the base speed."],
    "s6": ["Calculate charging times for a 3 kWh scooter, a 10 kWh 3-wheeler and a 30 kWh car on 3.3 kW AC, 7.4 kW AC and 30 kW DC.",
           "Write a one-page charging plan for a 100-flat society: number of chargers, load, earthing and cost."],
    "s7": ["Decode 5 CAN frames by hand from a given DBC-style table (ID, start bit, length, scale, offset).",
           "Build a simple Simulink or Python EV model and run it on a drive cycle to get Wh per km."],
    "s8": ["Write an HV safe-work checklist for removing a battery pack from a car.",
           "Do a PFMEA for 5 steps of pack assembly with S, O, D and RPN, and suggest actions for the top two."],
}


if __name__ == "__main__":
    main(ROLE, road, QS, TASKS)
