#!/usr/bin/env python3
"""Electrical Engineer: writes the roadmap and quiz JSON, and checks every number and code question.

python3 scripts/paths/electrical-engineer.py        write both files, then verify (exit 1 on a wrong answer)
python3 scripts/paths/electrical-engineer.py -v     also print every checked question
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


ROLE = "electrical-engineer"
TITLE = "Electrical Engineer"

# ---------------------------------------------------------------- roadmap

NPTEL = web("NPTEL: free IIT and IISc electrical courses", "https://nptel.ac.in/courses")
SWAYAM = web("SWAYAM (free government courses)", "https://swayam.gov.in/")
AAC = web("All About Circuits: free textbook", "https://www.allaboutcircuits.com/textbook/")
ETUT = web("Electronics Tutorials", "https://www.electronics-tutorials.ws/")
CEA = web("Central Electricity Authority (CEA)", "https://cea.nic.in/")
BIS = web("Bureau of Indian Standards (BIS)", "https://www.bis.gov.in/")
BEE = web("Bureau of Energy Efficiency (BEE)", "https://beeindia.gov.in/")
GRID = web("Grid Controller of India (Grid-India)", "https://grid-india.in/")
NESO = yt("Neso Academy", "nesoacademy")
EM = yt("The Engineering Mindset", "EngineeringMindset")
LE = yt("Learn Engineering", "LearnEngineering")
EKEEDA = yt("Ekeeda", "Ekeeda", "Hindi")
EFUNDA = yt("Engineering Funda", "EngineeringFunda", "Hindi")

S = []
S.append(step(1, "Circuit fundamentals", "3-4 weeks",
    [("Core", ["Voltage, current, resistance and power", "Ohm's law", "Series and parallel circuits", "Kirchhoff's current and voltage laws",
               "Voltage and current dividers", "Nodal and mesh analysis", "Capacitors, inductors and time constants"]),
     ("Advanced", ["Thevenin and Norton theorems", "Superposition", "Maximum power transfer", "Transients in RC and RL circuits", "Circuit simulation in LTspice"])],
    tips(["Solve every problem twice: once by hand, once in a simulator, and compare.", "Write units on every line; most wrong answers are unit mistakes."],
         ["Memorising formulas without drawing the circuit.", "Skipping network theorems; GATE and PSU papers test them every year."],
         ["Explaining a theorem with a circuit you drew yourself", "Spotting a wrong answer because its units do not match"]),
    [AAC, ETUT, NPTEL, web("LTspice simulator (Analog Devices)", "https://www.analog.com/en/resources/design-tools-and-calculators/ltspice-simulator.html"),
     NESO, EKEEDA],
    note="Electrical engineers in India work in state DISCOMs and transmission companies, PSUs, EPC contractors, panel builders, factories, solar and building services firms."))
S.append(step(2, "AC circuits, power and three-phase", "3 weeks",
    [("Core", ["Sine waves, RMS and peak values", "Phasors and impedance", "Real, reactive and apparent power", "Power factor",
               "Three-phase star and delta", "Line and phase values", "Energy units and electricity bills"]),
     ("Advanced", ["Resonance in RLC circuits", "Power factor correction with capacitors", "Measuring three-phase power", "Unbalanced loads and neutral current",
                   "Tariffs: kVAh billing and demand charges"])],
    tips(["Draw a power triangle for every power question.", "Read your home electricity bill and work out each line of it."],
         ["Mixing up line and phase voltage in star and delta.", "Forgetting the square root of 3 in three-phase power."],
         ["Calculating the capacitor kVAr a factory needs", "Explaining why a low power factor costs money"]),
    [AAC, NPTEL, BEE, NESO, EM, EFUNDA]))
S.append(step(3, "Electrical machines", "4 weeks",
    [("Core", ["Transformer principle and construction", "Transformer losses and efficiency", "Open-circuit and short-circuit tests", "Three-phase induction motors",
               "Synchronous speed and slip", "Motor starters: DOL and star-delta", "DC machines basics"]),
     ("Advanced", ["Synchronous generators and alternators", "Transformer vector groups", "Parallel operation of transformers", "Motor nameplate reading",
                   "Single-phase motors and capacitors"])],
    tips(["Visit a substation or a factory motor room and read real nameplates.", "Link every test to the loss or value it finds."],
         ["Mixing up synchronous speed and rotor speed.", "Learning machines only from theory with no nameplate practice."],
         ["Working out slip and losses from a nameplate", "Explaining why a motor draws high starting current"]),
    [NPTEL, web("Electrical Machines notes (Electronics Tutorials)", "https://www.electronics-tutorials.ws/transformer/transformer-basics.html"), LE, EM, EKEEDA],
    milestone="Graduate Engineer Trainee (Electrical), Electrical Maintenance Trainee"))
S.append(step(4, "Power systems and protection", "4 weeks",
    [("Core", ["Generation: thermal, hydro, nuclear, solar, wind", "Transmission voltages and lines", "Distribution: 33 kV, 11 kV and LT",
               "Substation equipment", "Circuit breakers and isolators", "Relays and protection basics", "Load dispatch and the grid"]),
     ("Advanced", ["Per-unit system", "Fault level and short-circuit current", "Differential and distance protection", "Load factor and demand",
                   "Power quality: sags, swells and harmonics"])],
    tips(["Learn one 33/11 kV substation fully: every bay, breaker, CT, PT and relay.", "Follow grid news to see how load dispatch works in practice."],
         ["Treating protection as only theory; it is daily work in DISCOMs.", "Ignoring fault level when choosing breakers."],
         ["Explaining how a fault on a feeder is cleared step by step", "Calculating a transformer's short-circuit current"]),
    [NPTEL, CEA, GRID, web("Ministry of Power", "https://powermin.gov.in/"), NESO, EKEEDA]))
S.append(step(5, "Electrical safety and standards", "2 weeks",
    [("Core", ["Electric shock and its effects", "Earthing systems", "MCB, RCCB and fuses", "Lockout/tagout (LOTO)", "Permit to work",
               "PPE for electrical work", "IS and IEC standards as a concept"]),
     ("Advanced", ["CEA safety regulations as a concept", "National Electrical Code of India", "Arc flash basics", "Lightning protection", "Earth resistance values and testing"])],
    tips(["Always isolate, lock, tag and test before touching, even on a 'dead' panel.", "Know which standard covers what (earthing, wiring, panels) and look up the latest edition."],
         ["Bypassing an RCCB because it 'trips too often'.", "Quoting old rule numbers from memory; check the current edition."],
         ["Writing a permit-to-work and LOTO checklist", "Explaining touch voltage with a simple calculation"]),
    [BIS, CEA, web("IEC (International Electrotechnical Commission)", "https://www.iec.ch/"), EM, EFUNDA],
    note="Safety rules and standard editions change. Always check the latest CEA regulations and BIS standards before using a number at work."))
S.append(step(6, "Building electrical design and estimation", "3-4 weeks",
    [("Core", ["Load calculation and maximum demand", "Single-line diagrams (SLD)", "Cable sizing and voltage drop", "Distribution boards and MCB selection",
               "Lighting design and lux levels", "AutoCAD Electrical basics", "Bill of quantities (BOQ) and estimation"]),
     ("Advanced", ["Diversity and demand factors", "DG sets and changeover", "Transformer and HT panel sizing", "ETAP or similar power-system software",
                   "Tender documents and specifications"])],
    tips(["Design the wiring of your own home or hostel floor as practice.", "Use manufacturer catalogues for cable ratings and derating factors."],
         ["Sizing cables on current alone and ignoring voltage drop.", "Copying a BOQ without checking quantities from the drawing."],
         ["An SLD with every rating marked", "A BOQ that matches the drawing item by item"]),
    [web("AutoCAD Electrical (Autodesk)", "https://www.autodesk.com/products/autocad/included-toolsets/autocad-electrical"),
     web("ETAP power system software", "https://etap.com/"), BIS, yt("Autodesk AutoCAD", "autodeskautocad"), EFUNDA],
    milestone="Electrical Design Engineer (trainee), Site Engineer (Electrical)"))
S.append(step(7, "Power electronics, drives and renewables", "3 weeks",
    [("Core", ["Diodes, thyristors, MOSFETs and IGBTs", "Rectifiers", "Inverters", "DC-DC converters", "Variable frequency drives (VFD)",
               "UPS and battery backup", "Solar PV basics"]),
     ("Advanced", ["Harmonics and filters", "Rooftop solar and net metering", "Grid-tied inverters", "Energy efficiency: affinity laws for pumps and fans",
                   "Battery energy storage basics"])],
    tips(["Size a small rooftop solar system for a real house with its bills.", "Watch a VFD's parameters change motor speed on a demo kit if you can."],
         ["Ignoring harmonics when many drives share one transformer.", "Sizing batteries without depth of discharge and efficiency."],
         ["Showing the energy saved by a VFD on a pump", "A solar sizing sheet with payback in years"]),
    [NPTEL, web("MNRE (Ministry of New and Renewable Energy)", "https://mnre.gov.in/"), BEE, LE, EM]))
S.append(step(8, "Testing, maintenance and career exams", "3-4 weeks",
    [("Core", ["Multimeter, clamp meter and megger", "Insulation resistance and PI test", "Earth resistance testing", "Preventive and predictive maintenance",
               "Thermography", "Transformer oil testing", "Energy audit basics"]),
     ("Advanced", ["Relay testing and coordination", "Maintenance records and SAP PM basics", "GATE EE syllabus and practice", "PSU and state utility exams",
                   "Shift work in substations and plants"])],
    tips(["Keep a test log for every machine: date, readings, trend.", "Plan GATE preparation alongside work; many PSUs shortlist on GATE scores."],
         ["Recording readings without temperature or test voltage.", "Relying on one reading instead of a trend."],
         ["Predicting a motor failure from insulation trends", "An energy audit with savings in rupees"]),
    [NPTEL, BEE, web("Fluke India: testers and application notes", "https://www.fluke.com/en-in"), EM, EKEEDA],
    milestone="Electrical Engineer, Maintenance Engineer, Junior Engineer (utility)"))

S.append(projects_step([
    ("Home or hostel electrical design", "Load list, SLD, DB schedule, cable sizes with voltage drop, earthing plan and a BOQ in rupees for a 2BHK flat or a hostel floor."),
    ("Rooftop solar sizing and payback", "Size a rooftop system for a real house or college block from 12 months of bills: kWp, panels, inverter, generation, net metering and payback."),
    ("Motor starter panel (DOL or star-delta)", "Power and control drawings with interlocks, a component list and a working demo on a trainer kit or a simulator."),
    ("Energy audit of a building", "Measure loads, running hours and power factor in a college block or shop, and suggest savings with rupee payback for each."),
], "3-4 weeks", "Electrical Engineer (fresher)",
    tips(["Use real ratings from catalogues and real tariffs from your DISCOM's website.", "Show calculations step by step, with units."],
         ["Live work on real panels without a qualified supervisor.", "Copied drawings with no calculations behind them."],
         ["A 2-minute video walking through your SLD", "Photos of readings taken with a clamp meter"]),
    [AAC, BEE]))
S.append(interview_step("Draw -> Formula -> Numbers -> Units -> Safety check -> Answer",
    ["HR and self-introduction", "Technical: circuits and machines", "Power systems and protection", "Safety and standards situations",
     "Numerical problems on paper", "Explaining your own projects"],
    tips(["Revise 20 standard numericals: power, pf, slip, efficiency, voltage drop, fault level.", "Say how you would do a job safely before saying how you would do it fast."],
         ["Answering safety questions with shortcuts.", "Guessing numbers without showing the formula."],
         ["Drawing a clear SLD on a whiteboard", "Explaining a real fault you found during training"])))

road = {
    "id": ROLE, "title": TITLE,
    "line": "Design, install and maintain electrical systems: circuits, AC and three-phase power, machines, power systems and protection, safety and standards, building design and estimation, drives and solar, testing and maintenance. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Safe power, every time the switch is pressed.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech EEE student, new graduate or diploma holder", "time": "6-8 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in maintenance, site work or a panel shop", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already designs or runs electrical systems", "time": "2 months", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Graduate Engineer Trainee, Site Engineer (Electrical), Maintenance Engineer, Solar Design Engineer and Junior Engineer roles. Write GATE EE; many PSUs shortlist on GATE scores, and state utilities hold their own exams.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Solve DC, AC and three-phase circuit problems", "Explain transformers, motors and their tests", "Read and draw single-line diagrams",
               "Work safely with isolation, LOTO and earthing", "Size cables, breakers and lighting for a building", "Test, maintain and audit electrical equipment"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("elecbasic", [
    Q("e", "A 4 ohm resistor is connected across a 12 V battery. What current flows?", "3 A", ["48 A", "0.33 A", "16 A"], "I = V / R = 12 / 4 = 3 A.", chk="F(12, 4)"),
    Q("e", "Kirchhoff's current law says...", "Current into a node equals current out of it", ["Voltages around any loop add to zero", "Resistance rises with temperature",
      "Power equals voltage times current"], "Charge is not stored at a node, so what enters must leave."),
    Q("e", "Three 6 ohm resistors are connected in parallel. What is the total resistance?", "2 ohm", ["18 ohm", "6 ohm", "3 ohm"],
      "1/R = 1/6 + 1/6 + 1/6 = 1/2, so R = 2 ohm.", chk="1 / (F(1, 6) * 3)"),
    Q("e", "The 'unit' on an Indian electricity bill is...", "1 kWh of energy", ["1 kW of power", "1 kVA of load", "1 ampere for one hour"],
      "One unit = 1 kilowatt-hour."),
    Q("m", "A 230 V heater is rated 1000 W. What is its resistance when hot?", "52.9 ohm", ["4.35 ohm", "230 ohm", "0.23 ohm"],
      "R = V squared / P = 52,900 / 1000 = 52.9 ohm.", chk="F(230 ** 2, 1000)"),
    Q("m", "A 10 kohm and a 5 kohm resistor are in series across 15 V. What is the voltage across the 5 kohm resistor?", "5 V", ["10 V", "7.5 V", "3 V"],
      "Divider: 15 x 5 / (10 + 5) = 5 V.", chk="F(15 * 5, 15)"),
    Q("m", "Thevenin's theorem lets you replace a linear network by...", "One voltage source in series with one resistance",
      ["One current source in series with a capacitor", "Two voltage sources connected in parallel always", "One resistance alone, with every source removed"],
      "Norton uses a current source in parallel instead."),
    Q("m", "R = 10 kohm and C = 100 microfarad. What is the RC time constant?", "1 s", ["0.1 s", "10 s", "1000 s"], "tau = R x C = 10,000 x 0.0001 = 1 s.",
      chk="F(10000) * F(100, 10 ** 6)"),
    Q("h", "A 12 V source has 4 ohm internal resistance. What is the most power it can give a load, and at what load?", "9 W at a 4 ohm load",
      ["36 W at a 4 ohm load", "18 W at a 2 ohm load", "8 W at an 8 ohm load"], "Maximum power when R load = R source: P = V squared / 4R = 144 / 16 = 9 W.",
      chk="F(144, 16)"),
    Q("h", "Superposition can be used to find...", "Currents and voltages in a linear circuit", ["Power directly, by adding each source's power",
      "Only circuits with a single DC source", "Currents in circuits with diodes"], "Power is not linear (it goes with I squared), so add currents first."),
])
QS["s2"] = ("elecac", [
    Q("e", "What is the standard supply frequency in India?", "50 Hz", ["60 Hz", "25 Hz", "100 Hz"], "The Indian grid runs at 50 Hz."),
    Q("e", "Power factor is the ratio of...", "Real power (kW) to apparent power (kVA)", ["Voltage to current at the load", "Reactive power (kVAr) to kW",
      "Peak voltage to RMS voltage"], "pf = kW / kVA = cos of the phase angle for sine waves."),
    Q("e", "A sine wave has a peak of 325 V. What is its RMS value?", "About 230 V", ["About 325 V", "About 460 V", "About 163 V"],
      "RMS = peak / square root of 2 = 325 / 1.414.", chk="325 / math.sqrt(2)"),
    Q("e", "In a pure inductor, the current lags the voltage by...", "90 degrees", ["0 degrees", "45 degrees", "180 degrees"], "In a pure capacitor it leads by 90."),
    Q("m", "A 10 kW load runs at power factor 0.8. What is its apparent power?", "12.5 kVA", ["8.0 kVA", "10.0 kVA", "6.25 kVA"], "kVA = kW / pf = 10 / 0.8.",
      chk="F(10) / F(8, 10)"),
    Q("m", "A star-connected supply has 415 V between lines. What is the voltage from each line to neutral?", "About 240 V",
      ["About 415 V", "About 719 V", "About 138 V"], "Phase voltage = line voltage / square root of 3.", chk="415 / math.sqrt(3)"),
    Q("m", "A 2 kW air conditioner runs 5 hours a day for 30 days. How many units does it use?", "300 units", ["10 units", "150 units", "60 units"],
      "2 kW x 5 h x 30 = 300 kWh.", chk="2 * 5 * 30"),
    Q("m", "Why do factories install capacitor banks?", "To improve power factor and draw less kVAr from the grid", ["To raise the supply frequency above 50 Hz",
      "To store energy for use during the night", "To reduce the resistance of the earth pit"], "Capacitors supply the reactive power motors need."),
    Q("h", "A three-phase motor draws 20 A at 415 V with power factor 0.85. What is its input power?", "About 12.2 kW",
      ["About 7.1 kW", "About 14.4 kW", "About 21.2 kW"], "P = square root of 3 x V x I x pf = 1.732 x 415 x 20 x 0.85.",
      chk="math.sqrt(3) * 415 * 20 * 0.85 / 1000"),
    Q("h", "A 100 kW load at power factor 0.7 must be raised to 0.95. About how much capacitor kVAr is needed?", "About 69 kVAr",
      ["About 25 kVAr", "About 102 kVAr", "About 33 kVAr"], "kVAr = P x (tan phi1 - tan phi2) = 100 x (1.020 - 0.329).",
      chk="100 * (math.tan(math.acos(0.7)) - math.tan(math.acos(0.95)))"),
])
QS["s3"] = ("elecmach", [
    Q("e", "A transformer works on the principle of...", "Mutual induction between windings", ["Electrostatic attraction of plates", "Thermionic emission from a cathode",
      "The Hall effect in a semiconductor"], "A changing flux from one winding induces voltage in the other."),
    Q("e", "Why does a transformer not work on steady DC?", "Steady DC makes no changing flux to induce voltage", ["DC voltage is always too high for windings",
      "Copper windings cannot carry direct current", "The core material blocks any direct current"], "Induction needs a changing flux."),
    Q("e", "Which motor drives most pumps, fans and compressors in Indian industry?", "Squirrel cage induction motor", ["Brushed DC series motor drive",
      "Stepper motor with its driver", "Universal (AC/DC) motor"], "It is rugged, cheap and needs little maintenance."),
    Q("e", "What is the synchronous speed of a 4-pole motor on 50 Hz?", "1500 rpm", ["3000 rpm", "1440 rpm", "750 rpm"], "Ns = 120 f / P = 120 x 50 / 4.",
      chk="120 * 50 / 4"),
    Q("m", "A 4-pole, 50 Hz induction motor runs at 1440 rpm. What is its slip?", "4%", ["6%", "2.5%", "40%"], "Slip = (1500 - 1440) / 1500 = 0.04.",
      chk="F(1500 - 1440, 1500) * 100"),
    Q("m", "An 11 kV / 433 V distribution transformer has about what turns ratio?", "About 25.4 to 1", ["About 11 to 1", "About 433 to 1", "About 2.54 to 1"],
      "11,000 / 433 = 25.4.", chk="11000 / 433"),
    Q("m", "A star-delta starter is used to...", "Cut an induction motor's starting current to about a third", ["Raise the motor's speed above synchronous",
      "Reverse the direction of rotation on demand", "Improve the motor's full-load efficiency"], "Starting in star puts lower voltage on each winding."),
    Q("m", "The open-circuit test on a transformer measures mainly...", "Core (iron) losses", ["Copper losses at full load", "Insulation resistance of windings",
      "Power factor of the load"], "With no load current, almost all input is iron loss."),
    Q("h", "A 100 kVA transformer has 1 kW iron loss and 1.5 kW full-load copper loss. What is its efficiency at full load, pf 0.8?", "About 97.0%",
      ["About 98.8%", "About 98.2%", "About 97.6%"], "Output 80 kW; efficiency = 80 / (80 + 1 + 1.5).", chk="F(80, 80 + F(5, 2)) * 100"),
    Q("h", "A transformer's efficiency is highest when...", "Copper loss equals iron loss", ["Iron loss falls to zero", "The load is twice the rating",
      "Copper loss is double the iron loss"], "This sets the load at which a transformer runs most efficiently."),
])
QS["s4"] = ("elecpower", [
    Q("e", "Why is power transmitted at high voltage?", "Lower current for the same power, so lower line losses", ["Higher voltage always makes current larger",
      "High-voltage lines do not need insulators", "It changes the frequency to suit motors"], "Loss = I squared R, so less current means much less loss."),
    Q("e", "Which voltage commonly feeds the transformers in Indian towns and colonies?", "11 kV", ["415 kV", "1.1 kV", "230 kV"],
      "11 kV feeders are stepped down to 415/240 V for consumers."),
    Q("e", "What does a circuit breaker do?", "Opens the circuit on a fault and can be closed again", ["Steps voltage up or down for transmission",
      "Measures the energy a consumer uses", "Stores reactive power for the grid"], "Unlike a fuse, it is reset, not replaced."),
    Q("e", "In protection, a relay...", "Senses a fault and tells the breaker to trip", ["Carries the full fault current itself", "Raises the line voltage after a fault",
      "Replaces the need for a breaker"], "Relays are the brain; breakers are the muscle."),
    Q("m", "A three-phase line carries 100 A, with 0.5 ohm resistance per conductor. What is the total line loss?", "15 kW", ["5 kW", "50 kW", "1.5 kW"],
      "Loss = 3 x I squared x R = 3 x 10,000 x 0.5 = 15,000 W.", chk="3 * 100 ** 2 * F(1, 2) / 1000"),
    Q("m", "A Buchholz relay protects...", "Oil-filled transformers from internal faults", ["Overhead lines from lightning strikes", "Generators from overspeed trips",
      "Underground cables from water entry"], "Gas from an internal fault collects in the relay and trips it."),
    Q("m", "A feeder's average load is 600 kW and its peak is 1000 kW. What is the load factor?", "60%", ["40%", "167%", "6%"], "Load factor = average / peak.",
      chk="F(600, 1000) * 100"),
    Q("m", "Who runs national and regional load dispatch for the Indian grid?", "Grid-India, with state load dispatch centres", ["Each power plant on its own",
      "The Bureau of Indian Standards", "Consumers through their smart meters"], "Grid-India (formerly POSOCO) runs NLDC and RLDCs; states run SLDCs."),
    Q("h", "A 1000 kVA, 433 V transformer has 5% impedance. About what is its short-circuit current at the LV terminals (infinite source)?", "About 26.7 kA",
      ["About 1.3 kA", "About 66.7 kA", "About 13.3 kA"], "Full-load current about 1333 A; divide by 0.05.", chk="1000e3 / (math.sqrt(3) * 433) / 0.05 / 1000"),
    Q("h", "Transformer differential protection trips when...", "Currents into and out of the zone differ too much", ["Voltage rises above the rated value",
      "Oil temperature reaches room level", "Load current falls to zero"], "A difference means current is going somewhere it should not: an internal fault."),
])
QS["s5"] = ("elecsafe", [
    Q("e", "The main purpose of earthing is to...", "Carry fault current safely so protection trips", ["Raise the supply voltage at the load",
      "Cut the monthly electricity bill", "Keep cables cool in summer"], "It also keeps touch voltage on metal parts low."),
    Q("e", "An RCCB (RCD) trips when...", "Leakage to earth exceeds its rating, e.g. 30 mA", ["Overload current flows with no leakage", "Supply voltage drops below 200 V",
      "The frequency changes from 50 Hz"], "It compares phase and neutral current."),
    Q("e", "LOTO in electrical safety stands for...", "Lockout/tagout", ["Load-on/trip-off", "Line-out/test-on", "Lock-on/turn-off"],
      "Lock the isolator and tag it so nobody switches it on."),
    Q("e", "Which Indian Standard is the code of practice for earthing?", "IS 3043", ["IS 456", "IS 800", "IS 1200"],
      "IS 456 is concrete, IS 800 steel and IS 1200 measurement of works."),
    Q("m", "Before working on a panel that is 'off', what is the right order?", "Isolate, lock and tag, then test for no voltage", ["Touch it quickly with the back of a hand",
      "Switch off at the panel and start at once", "Ask a colleague whether it is off"], "Never assume; prove it is dead with a tested tester."),
    Q("m", "The National Electrical Code of India is published by...", "BIS", ["NABL", "Ministry of Railways", "Each DISCOM separately"],
      "BIS publishes it (SP 30)."),
    Q("m", "Which device protects home circuits against overload and short circuit?", "MCB", ["RCCB alone", "Surge arrester", "Isolator"],
      "An RCCB alone protects against leakage, not overload."),
    Q("m", "Arc flash PPE should be chosen from...", "The incident energy found in an arc flash study", ["The colour and make of the panel",
      "The worker's height and weight", "The brand of cable used inside"], "PPE rating must exceed the energy a fault can release."),
    Q("h", "A 20 A earth fault flows through a 10 ohm earth path. What voltage can appear on the metal body?", "200 V", ["2 V", "20 V", "0.5 V"],
      "V = I x R = 20 x 10. This is why low earth resistance and fast tripping matter.", chk="20 * 10"),
    Q("h", "Why is a 30 mA RCD used for protecting people?", "It trips on small leakage long before an MCB would", ["It trips only on faults above 10 kA",
      "It replaces the earth wire completely", "It stops voltage spikes from lightning"], "A few tens of mA through the body can be dangerous; an MCB needs amps."),
])
QS["s6"] = ("elecdesign", [
    Q("e", "A single-line diagram (SLD) shows...", "The power system with one line for all phases", ["Each wire's exact route in the wall",
      "Only the earthing pits of a building", "The PLC program of a machine"], "It shows sources, breakers, cables and loads with ratings."),
    Q("e", "Demand factor is...", "Maximum demand divided by connected load", ["Connected load divided by maximum demand", "Energy used divided by days",
      "Voltage divided by current"], "Not every load runs at full power at once."),
    Q("e", "AutoCAD Electrical is mainly used for...", "Control and wiring schematics with tags", ["Simulating power flow in a grid", "Writing PLC firmware in C",
      "Billing electricity customers"], "It numbers wires and makes reports like terminal lists."),
    Q("e", "What colour is the protective earth conductor in Indian and IEC wiring?", "Green or green-yellow", ["Red, the same as phase", "Black or dark grey", "Light blue only"],
      "Red, yellow, blue are phases; black or blue is neutral, depending on the colour scheme."),
    Q("m", "A building has 50 kW connected load and a demand factor of 0.6. What is its maximum demand?", "30 kW", ["83 kW", "50 kW", "20 kW"],
      "50 x 0.6 = 30 kW.", chk="50 * F(6, 10)"),
    Q("m", "A 4.6 kW single-phase load at unity power factor runs on 230 V. What current does it draw?", "20 A", ["4.6 A", "46 A", "10 A"], "I = P / V.",
      chk="F(4600, 230)"),
    Q("m", "A 230 V circuit runs 50 m in copper cable of 7.41 ohm/km per conductor and carries 20 A. Ignoring reactance, what is the voltage drop?", "About 14.8 V",
      ["About 7.4 V", "About 29.6 V", "About 1.5 V"], "Loop length 100 m: 20 A x 0.741 ohm.", chk="20 * 2 * 50 * F(741, 100) / 1000"),
    Q("m", "A BOQ (bill of quantities) lists...", "Items, quantities and rates for a job", ["Every worker's attendance for each day", "Only the drawing numbers",
      "Test results of each cable"], "It is the base for estimates and tenders."),
    Q("h", "A cable size is right only after checking...", "Derated current rating, voltage drop and short-circuit rating", ["Only the colour of its outer sheath",
      "Only the lowest price per metre", "Only the voltage printed on it"], "Grouping and temperature reduce how much current a cable can carry."),
    Q("h", "A 10 m x 8 m room needs 300 lux. Each luminaire gives 4000 lumens, utilisation factor 0.6 and maintenance factor 0.8. How many luminaires?",
      "13 luminaires", ["12 luminaires", "8 luminaires", "20 luminaires"], "N = E x A / (lumens x UF x MF) = 24,000 / 1920 = 12.5, round up.",
      chk="math.ceil(F(300 * 80) / (4000 * F(6, 10) * F(8, 10)))"),
])
QS["s7"] = ("elecpe", [
    Q("e", "A VFD changes an induction motor's speed by changing...", "The supply frequency, with voltage", ["The number of poles", "The rotor bar material",
      "The shaft diameter"], "Speed follows frequency; V/f is kept steady."),
    Q("e", "An inverter converts...", "DC to AC", ["AC to DC", "AC to AC at one frequency", "DC to a higher DC"], "A rectifier does AC to DC."),
    Q("e", "With net metering on rooftop solar...", "Exported units offset imported units on the bill", ["The panels stop working at night by law",
      "The DISCOM owns the consumer's panels", "Solar power cannot reach the grid"], "A bidirectional meter records both directions."),
    Q("e", "Solar panels are rated in...", "Watt-peak (Wp)", ["kVAr (reactive)", "Ampere-hours (Ah)", "Lux at the panel"], "Wp is output at standard test conditions."),
    Q("m", "A 5 kWp rooftop system gives 4 kWh per kWp per day. About how much energy per day?", "20 kWh", ["5 kWh", "4 kWh", "125 kWh"], "5 x 4 = 20 kWh.",
      chk="5 * 4"),
    Q("m", "A pump's speed is cut to 80% with a VFD. By the affinity laws, its power falls to about...", "51%", ["80%", "64%", "41%"],
      "Power goes with speed cubed: 0.8 cubed = 0.512.", chk="F(8, 10) ** 3 * 100"),
    Q("m", "An online (double-conversion) UPS...", "Runs the load from its inverter at all times", ["Switches to battery only after a gap",
      "Has no battery at all", "Feeds the load straight from the mains"], "So there is no transfer time when the mains fails."),
    Q("m", "Harmonics from many VFDs can cause...", "Extra heating in transformers and cables", ["Lower electricity bills for the whole plant", "Higher supply frequency",
      "Better power factor on their own"], "Harmonic currents add losses and distort voltage."),
    Q("h", "An ideal buck converter has 24 V input and duty cycle 0.25. What is the output voltage?", "6 V", ["96 V", "18 V", "32 V"], "Vout = D x Vin.",
      chk="24 * F(1, 4)"),
    Q("h", "A 48 V, 200 Ah battery bank (80% usable) feeds a 1 kW load through a 90% efficient inverter. About how long will it last?", "About 6.9 hours",
      ["About 9.6 hours", "About 7.7 hours", "About 4.8 hours"], "48 x 200 x 0.8 x 0.9 = 6912 Wh, divided by 1000 W.",
      chk="F(48 * 200) * F(8, 10) * F(9, 10) / 1000"),
])
QS["s8"] = ("elecmaint", [
    Q("e", "Which instrument checks the insulation of a motor winding?", "Insulation resistance tester (megger)", ["Clamp meter (tong tester)", "Lux meter for light levels", "Tachometer for shaft speed"],
      "It applies a high DC test voltage and reads megohms."),
    Q("e", "A clamp meter is handy because it measures current...", "Without breaking the circuit", ["Only in DC circuits below 12 V", "Only when the power is switched off",
      "By touching the earth pit"], "It senses the magnetic field around one conductor."),
    Q("e", "Preventive maintenance means...", "Planned checks done before a failure", ["Repairs done only after a breakdown", "Buying new machines every year",
      "Running machines without any checks"], "It is based on time or running hours."),
    Q("e", "Why do many engineering graduates in India write GATE?", "Many PSUs shortlist using GATE scores", ["It is needed to get a driving licence",
      "It is a private test from one company", "It is meant only for diploma holders"], "It is also used for M.Tech admissions."),
    Q("m", "Insulation resistance is 200 megohm at 1 minute and 500 megohm at 10 minutes. What is the polarisation index?", "2.5", ["0.4", "300", "7"],
      "PI = IR at 10 min / IR at 1 min.", chk="F(500, 200)"),
    Q("m", "A thermal camera survey is used to...", "Find hot joints while equipment runs", ["Measure insulation in megohms", "Count the motor's poles",
      "Check the meter's billing data"], "Loose or overloaded joints show up hot."),
    Q("m", "Earth resistance is commonly tested by...", "The fall-of-potential method with two spikes", ["Reading the main energy meter", "Using a lux meter at the pit",
      "Checking the colour of the earth wire"], "Current and potential spikes are driven at set distances."),
    Q("m", "A 15 kW motor output runs 4800 hours a year. Going from 88% to 92% efficiency saves about how many units a year?", "About 3,557 kWh",
      ["About 4,800 kWh", "About 960 kWh", "About 1,186 kWh"], "Input falls from 17.05 kW to 16.30 kW: 0.741 kW x 4800 h.",
      chk="(F(15) / F(88, 100) - F(15) / F(92, 100)) * 4800"),
    Q("h", "Relay coordination means...", "The nearest device trips first; upstream backs it up after a delay", ["Every breaker trips together on a fault",
      "Upstream breakers always trip before downstream ones", "Relays are set to the same time everywhere"], "It isolates only the faulty part."),
    Q("h", "A breakdown voltage (BDV) test on transformer oil checks...", "The oil's dielectric strength, which moisture lowers", ["The oil's colour for the report",
      "The transformer's turns ratio", "The tank's earthing resistance"], "Low BDV means the oil needs filtering or replacing."),
])
QS["s9"] = ("elecproj", [
    Q("e", "For a home wiring design, what should you prepare first?", "A load list of points and ratings per room", ["A colour scheme for the switchboards",
      "A tender for the cable supplier", "A brochure for the builder"], "Every later calculation starts from the loads."),
    Q("m", "A rooftop solar system costs ₹3,00,000 and saves ₹45,000 a year. What is its simple payback?", "About 6.7 years", ["About 4.5 years",
      "About 15 years", "About 3 years"], "300,000 / 45,000 = 6.67 years.", chk="F(300000, 45000)"),
    Q("e", "When you show an SLD in an interview, what must it include?", "Ratings of sources, breakers, cables and loads", ["Only the company logo and title block",
      "A 3D picture of the whole building", "Prices of items from many shops"], "Ratings show the design thinking behind the drawing."),
    Q("h", "In a forward-reverse motor starter project, the interlock...", "Stops both contactors closing together", ["Doubles the motor's speed",
      "Removes the need for an overload relay", "Keeps the motor running after a trip"], "Both closed would short two phases."),
    Q("m", "For an energy audit of a college block, what data comes first?", "Connected loads, running hours and past bills", ["Colours of the walls in each classroom",
      "Number of students in each class", "The building's construction year only"], "Savings are worked out from these."),
])

TASKS = {
    "s1": ["Solve 10 series-parallel and divider problems by hand, then check each in LTspice and note any differences.",
           "Find the Thevenin equivalent of a 3-resistor bridge circuit and verify it by simulation with two different loads."],
    "s2": ["Take your home's last electricity bill and explain each line: units, fixed charge, energy charge and taxes.",
           "Build a spreadsheet that takes kW and power factor and gives kVA, kVAr and the capacitor kVAr needed to reach 0.95."],
    "s3": ["Photograph 3 motor or transformer nameplates and work out synchronous speed, slip and full-load current for each.",
           "Write a one-page note on the OC and SC tests: setup, readings and what each finds, with a sample calculation."],
    "s4": ["Draw the single-line diagram of a 33/11 kV substation with breakers, CTs, PTs, relays and feeders.",
           "Calculate the short-circuit current at the LV side of 3 transformer sizes and choose a breaker rating for each."],
    "s5": ["Write a permit-to-work and LOTO checklist for replacing an MCB in a distribution board.",
           "Make a table of 8 IS/IEC standards an electrical engineer uses (earthing, wiring, panels, cables) with what each covers."],
    "s6": ["Make a load list, SLD and DB schedule for a 2BHK flat with cable sizes and MCB ratings.",
           "Calculate voltage drop for 5 circuits of different lengths and loads and flag any that need a bigger cable."],
    "s7": ["Size a rooftop solar system for a house using 12 months of bills: kWp, panel count, inverter size and yearly generation.",
           "Use the affinity laws to estimate the energy saved by running a 22 kW pump at 85% speed for 6000 hours a year."],
    "s8": ["Make a preventive maintenance checklist and test log for a 500 kVA transformer and a 30 kW motor.",
           "Do a walk-through energy audit of one room or lab and list three savings with rupee payback."],
}


if __name__ == "__main__":
    main(ROLE, road, QS, TASKS)
