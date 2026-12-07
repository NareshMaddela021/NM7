#!/usr/bin/env python3
"""Process Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/process-engineer.py            write both files
python3 scripts/paths/process-engineer.py --verify   also check every number question by running it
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



ROLE = "process-engineer"
TITLE = "Process Engineer"


# ---------------------------------------------------------------- roadmap

NPTEL = web("NPTEL chemical engineering courses (free, IIT faculty)", "https://nptel.ac.in/")
LEARNCHEME = web("LearnChemE (free chemical engineering screencasts)", "https://learncheme.com/")
DWSIM = web("DWSIM (free, open-source process simulator)", "https://dwsim.org/")
FOSSEE = web("DWSIM flowsheeting projects (FOSSEE, IIT Bombay)", "https://dwsim.fossee.in/")
NISTWB = web("NIST Chemistry WebBook (property data)", "https://webbook.nist.gov/chemistry/")
CCPS = web("CCPS process safety resources (AIChE)", "https://www.aiche.org/ccps")
OSHA = web("OSHA: process safety management", "https://www.osha.gov/process-safety-management")
CSB = web("US Chemical Safety Board (incident investigations)", "https://www.csb.gov/")
IICHE = web("IIChE (Indian Institute of Chemical Engineers)", "https://www.iiche.org.in/")

S = []
S.append(step(1, "Chemical engineering fundamentals", "3 weeks",
    [("Core", ["Units and conversions", "Material properties: density and viscosity", "Ideal gas law", "Vapour pressure and boiling", "Moles, mass and composition",
               "Flow basics and Reynolds number", "Gauge and absolute pressure"]),
     ("Advanced", ["Steam tables", "Thermodynamics refresher", "Phase diagrams", "GATE chemical engineering syllabus",
                   "Plant types: refinery, petrochemical, fertiliser, pharma and specialty chemicals"])],
    tips(["Write units on every line of a calculation; most plant mistakes are unit mistakes.", "Keep a one-page sheet of conversions and constants you use daily."],
         ["Mixing gauge and absolute pressure in gas calculations.", "Using mass and mole fractions as if they were the same."],
         ["Estimating a gas density in your head", "Spotting a unit error in someone's sheet"]),
    [NPTEL, LEARNCHEME, NISTWB, yt("LearnChemE", "LearnChemE"), yt("NPTEL", "nptelhrd")],
    note="Process engineers in India work in refineries, petrochemicals, fertilisers, pharma and API plants, specialty chemicals, paints, FMCG and EPC design firms. GATE Chemical is the route to PSU jobs."))
S.append(step(2, "Mass and energy balances", "3 weeks",
    [("Core", ["Reading a process flow diagram (PFD)", "Material balance on a unit", "Recycle, bypass and purge", "Balances with reactions: conversion, yield and selectivity",
               "Energy balance: sensible and latent heat", "Heat of reaction", "Degrees of freedom"]),
     ("Advanced", ["Combustion and excess air", "Plant balance in a spreadsheet", "Data reconciliation", "Steam and utility balances", "Loss accounting"])],
    tips(["Draw a box, label every stream, then write 'in = out + accumulation' before any number.", "Check your answer with an overall balance around the whole plant."],
         ["Starting to calculate before choosing a basis.", "Forgetting accumulation in a batch or a filling tank."],
         ["Closing a plant balance within 1-2%", "Finding a loss by doing a balance nobody had done"]),
    [NPTEL, LEARNCHEME, yt("LearnChemE", "LearnChemE"), yt("Chemical Engineering Guy", "ChemicalEngineeringGuy")]))
S.append(step(3, "Unit operations", "4 weeks",
    [("Core", ["Fluid flow, pumps and pressure drop", "Heat exchangers: duty and LMTD", "Distillation basics", "Absorption and stripping", "Drying and evaporation",
               "Filtration and centrifuges", "Mixing and agitation"]),
     ("Advanced", ["McCabe-Thiele method", "Pump curves and NPSH", "Heat exchanger fouling", "Crystallisation", "Cooling towers"])],
    tips(["Learn each unit with three numbers: what goes in, what comes out, and what drives it (pressure, temperature or concentration difference).",
          "Walk the plant and match each P&ID unit to the real equipment."],
         ["Ignoring NPSH and then wondering why a pump cavitates.", "Running exchangers without tracking fouling."],
         ["Sizing a heat exchanger duty by hand", "Explaining why a column floods"]),
    [NPTEL, LEARNCHEME, yt("LearnChemE", "LearnChemE"), yt("Chemical Engineering Guy", "ChemicalEngineeringGuy"), yt("The Engineering Mindset", "EngineeringMindset")],
    milestone="Graduate Engineer Trainee (Process), Shift Engineer"))
S.append(step(4, "Reactors and process chemistry", "2 weeks",
    [("Core", ["Reaction rate and order", "Batch, CSTR and PFR", "Residence time", "Conversion and yield", "Catalysts", "Temperature effects: Arrhenius",
               "Exothermic reactions and runaway risk"]),
     ("Advanced", ["Scale-up from lab to plant", "Batch cycle time", "Reactor heating and cooling", "Catalyst deactivation", "Kinetics from plant data"])],
    tips(["Always ask how much heat the reaction gives and how fast you can remove it.", "Track batch cycle time step by step; most gains hide in charging and cleaning."],
         ["Scaling up a lab recipe without checking heat removal.", "Adding reactants faster to save time on an exothermic batch."],
         ["Cutting batch cycle time with data", "Explaining CSTR vs PFR with a sketch"]),
    [NPTEL, LEARNCHEME, yt("LearnChemE", "LearnChemE"), yt("NPTEL", "nptelhrd")]))
S.append(step(5, "P&IDs, instruments and control", "3 weeks",
    [("Core", ["Reading P&ID symbols", "Line numbers and specifications", "Valves: gate, globe, ball, check and control", "Instruments: pressure, temperature, flow and level",
               "Control loops: PID basics", "DCS and alarms", "Interlocks and trips"]),
     ("Advanced", ["Pressure safety valves", "Cascade and ratio control", "ISA tag numbers such as FIC-101", "Control valve sizing basics", "Instrument datasheets"])],
    tips(["Trace one line on a P&ID from tank to tank and say what every symbol does.", "Learn what each alarm means and what the operator should do."],
         ["Bypassing an interlock to keep running.", "Changing PID tuning without recording the old values."],
         ["Explaining a control loop on a real P&ID", "Finding a wrong valve position from the P&ID"]),
    [web("ISA (International Society of Automation)", "https://www.isa.org/"), NPTEL, yt("The Engineering Mindset", "EngineeringMindset"),
     yt("RealPars", "RealPars")]))
S.append(step(6, "Process safety", "3 weeks",
    [("Core", ["Hazards: flammability, toxicity and pressure", "HAZOP as a concept: nodes and guidewords", "Permit to work", "Lockout-tagout (LOTO)",
               "Safety data sheets (SDS)", "Management of change (MOC)", "Incident investigation"]),
     ("Advanced", ["Layers of protection (LOPA as a concept)", "Fire triangle and flammable limits", "Relief and flare systems", "Lessons from Bhopal and other incidents",
                   "Process safety management elements"])],
    tips(["Read one incident report a week and ask what would have stopped it in your plant.", "Treat every change, even a 'like for like' part, as a possible MOC."],
         ["Starting work without a valid permit.", "Treating near misses as luck instead of warnings."],
         ["A HAZOP action you closed properly", "Spotting a missing isolation in a permit"]),
    [CCPS, OSHA, CSB, yt("USCSB", "USCSB"), web("PESO (Petroleum and Explosives Safety Organisation)", "https://peso.gov.in/")]))
S.append(step(7, "Plant operations and troubleshooting", "3 weeks",
    [("Core", ["Start-up and shutdown procedures", "Operating windows and SOPs", "Daily plant report", "Troubleshooting with trends", "Yield and consumption norms",
               "Utilities: steam, cooling water and compressed air", "Shift handover in a plant"]),
     ("Advanced", ["Debottlenecking", "Energy efficiency and pinch basics", "Effluent treatment and pollution norms", "Root cause analysis for plant upsets",
                   "Turnaround (shutdown) planning"])],
    tips(["Look at trends over days, not single readings, before you change a setpoint.", "Know the norms: raw material, steam and power per tonne of product."],
         ["Changing two things at once and not knowing which one worked.", "Ignoring a slow drift because it is still inside limits."],
         ["Saving steam per tonne with a small change", "Finding the cause of an upset from historian trends"]),
    [web("Bureau of Energy Efficiency (BEE)", "https://beeindia.gov.in/"), web("Central Pollution Control Board", "https://cpcb.nic.in/"), NPTEL, yt("Chemical Engineering Guy", "ChemicalEngineeringGuy")],
    milestone="Process Engineer, Production Engineer (chemical)"))
S.append(step(8, "Simulation, data and improvement", "2-3 weeks",
    [("Core", ["Process simulation basics: DWSIM and Aspen as tools", "Thermodynamic property packages", "Simulating a flash drum and a distillation column",
               "Excel for process calculations", "Trend and historian data", "Six Sigma in process plants", "Process improvement reports"]),
     ("Advanced", ["Python for plant data", "Equipment sizing basics", "Cost estimation and payback", "Design basis documents", "Process validation in pharma"])],
    tips(["Check a simulation against a hand balance before you trust it.", "Pick the property package for your chemicals on purpose; it changes the answer."],
         ["Treating simulator output as truth without plant data.", "Spreadsheets with hard-typed numbers and no units."],
         ["A DWSIM flowsheet that matches plant data", "A payback calculation a manager accepts"]),
    [DWSIM, FOSSEE, IICHE, yt("LearnChemE", "LearnChemE"), yt("Chemical Engineering Guy", "ChemicalEngineeringGuy")]))

PROJECTS = [
    {"id": "s9-plant-mass-and-energy-balance", "title": "Plant mass and energy balance",
     "brief": "Make an Excel balance for a simple process (salt evaporation or ethanol from molasses): streams, compositions, steam use and a check that the totals close."},
    {"id": "s9-dwsim-distillation-flowsheet", "title": "DWSIM distillation flowsheet",
     "brief": "Simulate a benzene-toluene column in DWSIM, vary reflux ratio and stages, and plot purity and reboiler duty with your conclusions."},
    {"id": "s9-heat-exchanger-design-check", "title": "Heat exchanger design check",
     "brief": "Size a shell and tube exchanger duty and area by hand (LMTD method) for a given service, then compare with a simulator and note fouling allowance."},
    {"id": "s9-hazop-style-review", "title": "HAZOP-style review",
     "brief": "Take one node of a simple P&ID (a storage tank with a pump) and write a HAZOP-style table with guidewords, causes, consequences, safeguards and actions."},
]
S.append({"n": 9, "title": "Projects", "time": "3-4 weeks", "milestone": "Process Engineer (fresher)",
          "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["State the basis, the assumptions and the property data source on page one.", "Show a check: does the balance close, does the simulation match a hand number?"],
                       ["Copying a textbook example without changing anything.", "Plant data from an internship shared without permission."],
                       ["A short video walking through your flowsheet", "A HAZOP table with clear actions"]),
          "resources": [DWSIM, LEARNCHEME], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1-2 weeks",
          "framework": "Observation -> Data and trends -> Balance check -> Root cause -> Change (with MOC) -> Result",
          "groups": groups(10, [("Rounds", ["Aptitude and technical written test", "Fundamentals: thermodynamics, fluids and heat transfer", "Mass and energy balance numbers",
                                            "Unit operations and P&ID reading", "Process safety questions", "Explaining your own projects", "HR round"])]),
          "tips": tips(["Practise balance, LMTD, Reynolds number and gas law sums until they are quick and clean.", "Prepare one troubleshooting story with the framework."],
                       ["Answering safety questions with 'we would be careful'.", "Quoting simulator results you cannot explain."],
                       ["Reading a P&ID they hand you", "Explaining a HAZOP action from your project"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Run and improve chemical plant processes: fundamentals, mass and energy balances, unit operations, reactors, P&IDs and control, process safety and HAZOP ideas, plant troubleshooting and simulation. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Balance it, control it, run it safe.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech or diploma in chemical engineering, or a final-year student", "time": "6-7 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a shift or production engineer in a plant", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already runs a section of a plant or does process design", "time": "2 months", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Graduate Engineer Trainee, Shift Engineer, Production Engineer (chemical) and Process Design Trainee roles. Refineries, fertiliser and petrochemical plants, pharma and API makers, specialty chemicals in Gujarat, Maharashtra and Andhra Pradesh, and EPC design firms hire freshers.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Do mass and energy balances by hand and in Excel", "Explain and size key unit operations", "Read P&IDs and control loops",
               "Apply process safety ideas: permits, MOC and HAZOP", "Troubleshoot a plant with trends and norms", "Build and check a simple process simulation"],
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
QS["s1"] = ("cpebase", [
    Q("e", "Gauge pressure is...", "Pressure measured above the local atmospheric pressure", ["Pressure measured above a perfect vacuum",
      "Pressure inside a pressure gauge's casing only", "Pressure of the atmosphere at sea level on a standard day, in bar"], "Absolute = gauge + atmospheric."),
    Q("e", "Viscosity is a measure of...", "A fluid's resistance to flow", ["A fluid's mass per unit volume", "A fluid's boiling temperature", "A fluid's heat capacity"],
      "Honey is more viscous than water."),
    Q("e", "A liquid boils when its vapour pressure equals...", "The surrounding pressure", ["Its own density", "The critical pressure", "Half the surrounding pressure"],
      "That is why water boils at a lower temperature at high altitude."),
    Q("e", "A Reynolds number above about 4,000 in a pipe usually means the flow is...", "Turbulent", ["Laminar", "Stagnant", "Supersonic"],
      "Below about 2,100 is laminar; in between is transition."),
    Q("m", "A pressure gauge reads 3 bar(g). With atmospheric pressure 1.013 bar, what is the absolute pressure?", "4.013 bar(a)", ["1.987 bar(a)", "3.000 bar(a)",
      "3.039 bar(a)"], "Absolute = gauge + atmospheric.", chk="3 + F('1.013')"),
    Q("m", "Water (density 1,000 kg/m3, viscosity 0.001 Pa s) flows at 2 m/s in a 50 mm pipe. What is the Reynolds number?", "100,000", ["10,000", "1,000,000", "2,500"],
      "Re = rho v D / mu = 1,000 x 2 x 0.05 / 0.001.", chk="1000 * 2 * F(5, 100) / F(1, 1000)"),
    Q("m", "About what is the density of methane (M = 16 kg/kmol) at 0 degrees C and 1 atm, where 1 kmol occupies 22.4 m3?", "About 0.71 kg/m3", ["About 1.40 kg/m3",
      "About 16 kg/m3", "About 0.36 kg/m3"], "16 / 22.4 = 0.714 kg/m3.", chk="F(16) / F(224, 10)"),
    Q("m", "A mixture has 32 kg of O2 (M = 32) and 28 kg of N2 (M = 28). What is the mole fraction of O2?", "0.5", ["0.53", "0.47", "0.33"],
      "1 kmol each, so 1 / 2 = 0.5.", chk="F(32, 32) / (F(32, 32) + F(28, 28))"),
    Q("h", "Using PV = nRT with R = 8.314 kJ/(kmol K), how many kmol of gas are in a 10 m3 vessel at 200 kPa(a) and 300 K?", "About 0.80 kmol",
      ["About 8.0 kmol", "About 0.08 kmol", "About 2.4 kmol"], "n = 200 x 10 / (8.314 x 300) = 0.80 kmol.", chk="200 * 10 / (F(8314, 1000) * 300)"),
    Q("h", "A tank holds 20 m3 of liquid with a specific gravity of 0.8. What is its mass?", "16 tonnes", ["25 tonnes", "20 tonnes", "1.6 tonnes"],
      "20 m3 x 800 kg/m3 = 16,000 kg.", chk="20 * F(8, 10)"),
])
QS["s2"] = ("cpebal", [
    Q("e", "The general balance equation is...", "In - out + generation - consumption = accumulation", ["In + out = accumulation - generation",
      "In x out = generation x consumption", "Accumulation is always zero in every process, batch or continuous"], "At steady state with no reaction, in = out."),
    Q("e", "A purge stream is used in a recycle loop to...", "Stop inerts or impurities building up", ["Add fresh catalyst to the reactor",
      "Raise the recycle flow rate", "Cool the product stream before it goes to storage tanks"], "Without a purge, inerts would accumulate."),
    Q("e", "Sensible heat changes...", "A substance's temperature without changing its phase", ["A substance's phase at constant temperature",
      "A substance's chemical make-up through a reaction with another", "Only the pressure of a gas"], "Latent heat is for phase change."),
    Q("e", "A PFD (process flow diagram) mainly shows...", "Major equipment, main streams and operating conditions", ["Every small valve and instrument",
      "The plant's electrical wiring", "The plant's staff structure and the reporting lines in each shift"], "P&IDs show the full detail."),
    Q("m", "1,000 kg/h of 20% salt solution is evaporated to 50% salt. How much water is removed?", "600 kg/h", ["400 kg/h", "500 kg/h", "300 kg/h"],
      "Salt = 200 kg/h; product = 200 / 0.5 = 400 kg/h; water out = 600.", chk="1000 - F(1000 * 20, 100) / F(50, 100)"),
    Q("m", "100 kg of 10% acid is mixed with 300 kg of 50% acid. What is the strength of the mix?", "40%", ["30%", "35%", "45%"],
      "(10 + 150) / 400 = 40%.", chk="F(10 + 150, 400) * 100"),
    Q("m", "100 kmol of A is fed and 20 kmol of A leaves unreacted. What is the conversion?", "80%", ["20%", "100%", "125%"],
      "(100 - 20) / 100 = 80%.", chk="F(100 - 20, 100) * 100"),
    Q("m", "2 kg/s of water (cp 4.18 kJ/kg K) is heated from 30 to 80 degrees C. What is the heat duty?", "418 kW", ["209 kW", "836 kW", "41.8 kW"],
      "Q = m cp dT = 2 x 4.18 x 50.", chk="2 * F(418, 100) * 50"),
    Q("h", "Methane burns: CH4 + 2 O2 -> CO2 + 2 H2O, with 20% excess air (21% O2). How many kmol of air are fed per kmol of CH4?", "About 11.4 kmol",
      ["About 9.5 kmol", "About 2.4 kmol", "About 12.0 kmol"], "O2 = 2 x 1.2 = 2.4 kmol; air = 2.4 / 0.21 = 11.43.", chk="2 * F(12, 10) / F(21, 100)"),
    Q("h", "A reactor makes 60 kmol of desired product and 20 kmol of by-product. What is the selectivity (desired / undesired)?", "3", ["0.75", "0.33", "80"],
      "60 / 20 = 3.", chk="F(60, 20)"),
])
QS["s3"] = ("cpeunit", [
    Q("e", "Distillation separates liquids by differences in...", "Volatility (boiling points)", ["Colour", "Particle size of the dissolved solids", "Electrical charge"],
      "The more volatile component goes up the column."),
    Q("e", "Cavitation in a pump happens when...", "Liquid pressure at the inlet falls below its vapour pressure", ["The pump runs too slowly",
      "The outlet valve is fully open", "The motor is too large for the pump and draws extra current from the supply"], "Vapour bubbles form and collapse, damaging the impeller."),
    Q("e", "In a counter-current heat exchanger, the two fluids...", "Flow in opposite directions", ["Flow in the same direction", "Mix together inside the shell before leaving", "Do not move"],
      "Counter-current gives the largest mean temperature difference."),
    Q("e", "Absorption removes a gas component by...", "Dissolving it into a liquid", ["Burning it", "Freezing it", "Filtering it through cloth bags in a baghouse"],
      "Example: CO2 absorbed into an amine solution."),
    Q("m", "Hot fluid cools from 150 to 90 degrees C; cold fluid heats from 30 to 70 degrees C, counter-current. What is the LMTD?", "About 69.5 degrees C",
      ["About 70.0 degrees C", "About 60.0 degrees C", "About 80.0 degrees C"], "dT1 = 80, dT2 = 60; (80 - 60) / ln(80/60) = 69.5.", chk="(80 - 60) / log(F(80, 60))"),
    Q("m", "A pump moves 0.01 m3/s against 500 kPa at 70% efficiency. What shaft power is needed?", "About 7.1 kW", ["About 5.0 kW", "About 3.5 kW", "About 35 kW"],
      "Hydraulic power = 0.01 x 500 = 5 kW; 5 / 0.7 = 7.14 kW.", chk="F(1, 100) * 500 / F(7, 10)"),
    Q("m", "Raising the reflux ratio in a distillation column usually...", "Raises top purity but uses more reboiler energy", ["Lowers both purity and energy use",
      "Has no effect on purity", "Removes the need for a condenser at the top of the column"], "More reflux, better separation, more heat."),
    Q("m", "An exchanger's outlet temperature drifts over months at the same flows. What is most likely?", "Fouling on the tube surfaces", ["A faster pump",
      "Lower feed viscosity", "A new control valve fitted on the bypass line"], "Fouling adds resistance to heat transfer."),
    Q("h", "In NPSH terms, a pump runs safely when...", "NPSH available is greater than NPSH required, with margin", ["NPSH required is greater than available",
      "Both are zero", "NPSH does not matter for liquids, only for gases and vapours"], "Margin prevents cavitation."),
    Q("h", "A heat exchanger has U = 500 W/m2 K, area 20 m2 and LMTD 40 K. What is the duty?", "400 kW", ["40 kW", "4,000 kW", "200 kW"],
      "Q = U A LMTD = 500 x 20 x 40 = 400,000 W.", chk="F(500 * 20 * 40, 1000)"),
])
QS["s4"] = ("cperxn", [
    Q("e", "A CSTR is...", "A continuous stirred tank reactor", ["A catalytic steam turbine reactor", "A cooled solid transfer reactor", "A closed static test reactor"],
      "It is well mixed: outlet = tank contents."),
    Q("e", "A catalyst...", "Speeds up a reaction without being used up", ["Is consumed as a raw material", "Shifts the equilibrium so that more products are formed",
      "Always lowers the yield"], "It lowers the activation energy."),
    Q("e", "In an exothermic reaction...", "Heat is released", ["Heat is absorbed", "No energy changes", "Only light is given off"], "It needs cooling to stay in control."),
    Q("e", "Residence time in a continuous reactor is...", "Reactor volume divided by volumetric flow", ["Flow multiplied by volume", "The time to fill the reactor once only",
      "The time between maintenance shutdowns"], "tau = V / Q."),
    Q("m", "A 10 m3 reactor is fed 2 m3/h. What is the residence time?", "5 hours", ["20 hours", "0.2 hours", "12 hours"], "10 / 2 = 5 h.", chk="F(10, 2)"),
    Q("m", "A first-order reaction in a CSTR has k = 0.2 per hour and residence time 5 hours. Conversion is k tau / (1 + k tau). What is it?", "50%", ["100%", "63%", "20%"],
      "k tau = 1, so 1 / 2 = 50%.", chk="F(2, 10) * 5 / (1 + F(2, 10) * 5) * 100"),
    Q("m", "Why is runaway a risk in a large exothermic batch reactor?", "Heat generation can outpace heat removal as temperature rises",
      ["Large reactors cannot be heated at all", "Catalysts stop working when cold", "The reactor gets lighter as it reacts, so the agitator speeds up and overheats"], "Rate rises fast with temperature; cooling does not."),
    Q("m", "When scaling up a reactor, the surface area per unit volume...", "Falls, so heat removal gets harder", ["Rises, so cooling gets easier",
      "Stays the same at any size", "Does not affect heat removal at all in a jacketed vessel"], "Volume grows faster than surface area."),
    Q("h", "A batch takes 1 h to charge, 6 h to react, 1.5 h to discharge and 1.5 h to clean. How many batches can run in 30 days of 24 hours?", "72", ["120", "80", "60"],
      "Cycle = 10 h; 720 / 10 = 72.", chk="F(30 * 24, 1 + 6 + F(3, 2) + F(3, 2))"),
    Q("h", "A common rule of thumb says a reaction rate roughly doubles for every 10 degrees C rise. From 60 to 80 degrees C the rate becomes about...", "4 times",
      ["2 times", "8 times", "20 times"], "Two 10-degree steps: 2 x 2 = 4. Real reactions vary; Arrhenius gives the exact effect.", chk="2 ** 2"),
])
QS["s5"] = ("cpepid", [
    Q("e", "On a P&ID, the tag 'FIC-101' most likely means...", "A flow indicating controller, loop 101", ["A fire isolation cabinet number 101",
      "A filter inlet connection 101", "A feed inventory count of 101 drums in the store"], "First letter F = flow; I = indicating; C = controller."),
    Q("e", "A check (non-return) valve...", "Lets flow go in one direction only", ["Controls flow rate precisely", "Measures the flow rate", "Opens only at high temperature to protect the line"],
      "It stops backflow."),
    Q("e", "A pressure safety valve (PSV) is fitted to...", "Protect equipment from overpressure", ["Measure the line pressure", "Control the flow rate", "Drain the vessel completely before a planned shutdown"],
      "It opens at its set pressure."),
    Q("e", "In a PID controller, the 'I' (integral) action...", "Removes steady offset over time", ["Reacts to the rate of change", "Turns the controller off",
      "Sets the high and low alarm limits for the operator"], "P gives a fast response; I removes offset; D damps fast changes."),
    Q("m", "Which valve type is commonly used for throttling (flow control)?", "Globe valve", ["Gate valve", "Check valve", "Butterfly valve used as a strainer"],
      "Gate valves are meant to be fully open or fully closed."),
    Q("m", "A level transmitter reads 4 mA at 0% and 20 mA at 100%. What level does 12 mA mean?", "50%", ["60%", "75%", "40%"],
      "(12 - 4) / (20 - 4) = 50%.", chk="F(12 - 4, 20 - 4) * 100"),
    Q("m", "An interlock in a plant...", "Automatically trips or blocks an action when a condition is unsafe", ["Locks the control room door at night",
      "Records operator log-ins and log-outs at the DCS console", "Adjusts setpoints for best profit"], "Example: stop the feed pump on high-high level."),
    Q("m", "On a reactor P&ID, cascade control means...", "One controller's output sets another controller's setpoint", ["Two controllers fight over the same valve in turns",
      "Water flows down steps", "Controllers are removed"], "Example: reactor temperature sets the jacket temperature controller."),
    Q("h", "A temperature transmitter has a 0 to 200 degrees C range on 4-20 mA. What current means 150 degrees C?", "16 mA", ["15 mA", "12 mA", "18 mA"],
      "4 + 16 x 150 / 200 = 16 mA.", chk="4 + 16 * F(150, 200)"),
    Q("h", "Operators want to bypass a high-pressure trip that 'keeps tripping falsely'. What is right?", "Use MOC with a risk review and find why it trips",
      ["Bypass it and tell the next shift", "Remove the transmitter", "Raise the trip setpoint quietly so it stops tripping on the shift"], "Bypassing safety trips needs formal approval and a fix."),
])
QS["s6"] = ("cpesafe", [
    Q("e", "In a HAZOP, guidewords such as 'more', 'less' and 'no' are applied to...", "Process parameters like flow, pressure and temperature at each node",
      ["Staff names on the shift roster", "Paragraphs of the plant's SOP", "The colour of each pipe and the painting schedule for the plant"], "Example: 'no flow', 'more pressure'."),
    Q("e", "The fire triangle has fuel, heat and...", "Oxygen", ["Water", "Nitrogen", "Carbon dioxide"], "Remove any one and the fire goes out."),
    Q("e", "A safety data sheet (SDS) gives...", "A chemical's hazards, handling and first-response information", ["The chemical's selling price",
      "The supplier's sales targets", "The plant's production plan and the dispatch schedule for the month"], "Read it before handling a chemical."),
    Q("e", "A permit to work is needed...", "Before non-routine or hazardous work such as hot work or vessel entry", ["Only for office work",
      "After the job is finished", "Only on public holidays when the plant is running with fewer staff"], "It makes hazards, isolations and checks explicit."),
    Q("m", "Management of change (MOC) applies to...", "Any change in equipment, chemicals, procedures or settings beyond approved limits",
      ["Only new buildings", "Only changes in staff salaries", "Only changes that customers ask for in the product specification"], "Uncontrolled changes are a common cause of incidents."),
    Q("m", "The lower flammable limit (LFL) of a gas is...", "The lowest concentration in air that can burn", ["The lowest temperature it can be stored at",
      "The lowest pressure in the pipeline", "The smallest leak that a gas sensor in the area can detect"], "Below LFL, the mixture is too lean to burn."),
    Q("m", "Methane's LFL is about 5% by volume. A detector shows 20% of LFL. What concentration is that?", "About 1% methane", ["About 20% methane",
      "About 4% methane", "About 0.25% methane"], "0.20 x 5% = 1%.", chk="F(20, 100) * 5"),
    Q("m", "Layers of protection in a plant include...", "Design, control system, alarms, trips, relief valves and emergency response",
      ["Only the fire brigade", "Only operator experience", "Only insurance cover and the plant's emergency contact numbers for the area"], "Each layer reduces risk independently."),
    Q("h", "Which lesson from the Bhopal disaster (1984) is most taught in process safety?", "Safety systems must be maintained and working, and hazardous stock kept small",
      ["Plants should never store any chemical", "Only operators were at fault", "Safety audits are not needed if the operators are experienced and well trained"], "Several safety systems were not working; a large toxic inventory was stored."),
    Q("h", "Before entering a vessel for inspection, which is essential?", "Isolation, purging, gas testing, a permit and a standby person",
      ["A quick look inside with a torch", "Only wearing safety shoes", "Entering fast with a dust mask before any gas can return to the vessel"], "Confined spaces kill would-be rescuers too."),
])
QS["s7"] = ("cpeops", [
    Q("e", "A daily plant report usually covers...", "Production, yields, consumptions, downtime and safety", ["Only the canteen menu", "Staff birthdays", "The share price and the company news of the day"],
      "It shows how the plant ran and what needs action."),
    Q("e", "A consumption norm is...", "The planned use of a raw material or utility per tonne of product", ["The maximum number of workers per shift",
      "The minimum price of the product", "The tank's paint schedule and the inspection dates for the year"], "Compare actual use with the norm daily."),
    Q("e", "Debottlenecking means...", "Raising capacity by removing the limiting equipment or step", ["Removing all bottles from the plant", "Shutting down for good",
      "Hiring more managers to watch each section of the plant"], "Find the constraint first."),
    Q("e", "During shift handover in a plant, you must pass on...", "Plant status, abnormal conditions, open permits and pending actions",
      ["Only production numbers", "Nothing if all is normal", "Only the canteen and transport issues from the shift"], "The next shift must know every hazard."),
    Q("m", "Steam use was 3.2 tonnes per tonne of product against a norm of 2.8. By what percentage is it above norm?", "About 14.3%", ["About 12.5%",
      "About 40%", "About 0.4%"], "(3.2 - 2.8) / 2.8 = 14.3%.", chk="F(32 - 28, 28) * 100"),
    Q("m", "A column's pressure drop rises steadily and top purity falls. What is a likely cause?", "Flooding or fouling of trays or packing",
      ["Too little feed", "A broken level gauge on a far tank", "A new paint coat on the column shell and the ladder"], "Rising pressure drop points to liquid holdup or deposits."),
    Q("m", "Feed of 10 tonnes gives 8.5 tonnes of product; the theoretical yield is 9.0 tonnes. What is the yield as a percentage of theoretical?", "About 94.4%",
      ["About 85.0%", "About 90.0%", "About 105.9%"], "8.5 / 9.0 = 94.4%.", chk="F(85, 90) * 100"),
    Q("m", "Before changing a setpoint to fix a drift, you should...", "Check trends, recent changes and instrument health", ["Change several setpoints together",
      "Wait for the next turnaround", "Ask the operator to guess and change it if the drift continues"], "Know the cause before acting."),
    Q("h", "A steam trap leak wastes 50 kg/h of steam for 8,000 hours a year at ₹2,500 per tonne. What is the yearly loss?", "₹10,00,000", ["₹1,00,000",
      "₹4,00,000", "₹20,00,000"], "50 x 8,000 = 400 tonnes x ₹2,500 = ₹10 lakh.", chk="F(50 * 8000, 1000) * 2500"),
    Q("h", "During start-up of a heater, why is the firebox purged before lighting?", "To remove any fuel gas that could explode on ignition",
      ["To heat the tubes faster", "To clean the stack paint", "To test the flame colour and burner shape before full firing"], "Ignition with fuel in the box can cause an explosion."),
])
QS["s8"] = ("cpesim", [
    Q("e", "DWSIM is...", "A free, open-source process simulator", ["A paid accounting package", "A plant's DCS brand", "A pump maker that also sells simulation tools"],
      "It is used in many Indian colleges through FOSSEE."),
    Q("e", "In a simulator, the property package (such as Peng-Robinson or NRTL)...", "Sets how physical and phase properties are calculated",
      ["Chooses the colour of streams", "Sets the user's licence type and the number of seats allowed", "Draws the plant layout"], "A wrong package gives wrong answers."),
    Q("e", "A flash drum separates a stream into...", "Vapour and liquid at set conditions", ["Solid and gas only", "Three products by colour", "Steam and electricity for the plant's utility system"],
      "It is the simplest phase separation."),
    Q("e", "A historian in a plant stores...", "Time-stamped process data such as temperatures and flows", ["Old books in the library", "Staff records",
      "Only alarm sounds and the operator's voice messages"], "Used for trends and troubleshooting."),
    Q("m", "For non-ideal liquid mixtures like ethanol-water, which property package type is usually chosen?", "An activity coefficient model such as NRTL",
      ["The ideal gas law alone", "Raoult's law with no corrections", "A steam table only, since most liquids behave like water"], "Activity models handle liquid non-ideality and azeotropes."),
    Q("m", "Your simulation says 99.9% purity but the plant gets 97%. What should you do first?", "Check feed data, property package and tray efficiency",
      ["Trust the simulation and blame operators", "Publish the result", "Delete the plant data that does not match the simulation result"], "Models must match reality before use."),
    Q("m", "A heat recovery project costs ₹40 lakh and saves ₹1.6 lakh per month. What is the simple payback?", "25 months", ["16 months", "40 months", "4 months"],
      "40 / 1.6 = 25 months.", chk="F(40, F(16, 10))"),
    Q("m", "Why should Excel process sheets avoid hard-typed numbers inside formulas?", "So inputs can be changed and checked in one place",
      ["So the file is smaller", "So nobody can read it", "So charts and tables look better when the file is printed"], "Separate inputs, calculations and results."),
    Q("h", "A pump's flow and power scale with speed (flow ~ N, power ~ N cubed). If speed drops by 20%, power falls to about...", "51% of the original",
      ["80% of the original", "64% of the original", "20% of the original"], "0.8 cubed = 0.512.", chk="F(8, 10) ** 3 * 100"),
    Q("h", "In pharma process validation, a process is shown to be consistent by...", "Running batches that meet all quality targets under the defined process",
      ["Running one batch quickly", "Testing only the raw materials", "Skipping documentation to save time once the batches look fine"], "Consistency must be shown with data and records."),
])
QS["s9"] = ("cpeproj", [
    Q("e", "What makes a process engineering project convincing?", "A stated basis, a closed balance and checks", ["A long theory chapter",
      "Only screenshots of a simulator", "A copied textbook example with the numbers changed slightly"], "Show your method and that the numbers close."),
    Q("m", "Which line about a process engineering project is strongest?", "Raised column purity from 95% to 98.5% in DWSIM by tuning reflux; reboiler duty rose 12%",
      ["Did a DWSIM project", "Know Aspen and DWSIM", "Interested in process engineering and keen to work in a refinery"], "Specific numbers and trade-offs make it believable."),
    Q("e", "Your plant balance does not close by 6%. What should you do?", "Recheck stream data, units and compositions", ["Add a fake stream to close it",
      "Ignore the gap", "Round all numbers to zero decimals so the totals look closer"], "A gap means a missing stream or an error."),
    Q("m", "How should you present your HAZOP-style project?", "Node, guideword, cause, consequence, safeguards and actions", ["Only a P&ID picture",
      "A list of chemicals", "A story of the review with no table, causes or actions listed"], "That is the standard HAZOP structure."),
    Q("h", "The interviewer asks how your exchanger design changes if fouling doubles. Best answer?", "U falls, so more area or cleaning is needed to keep duty",
      ["Nothing changes", "Duty rises", "Use a smaller exchanger since less heat can be transferred anyway"], "Fouling adds resistance and lowers U."),
])

TASKS = {
    "s1": ["Make a one-page conversion and constants sheet (pressure, energy, R values, densities) and test it on 10 sums.",
           "Calculate Reynolds numbers for water and a viscous oil in the same pipe and say which flow regime each is in."],
    "s2": ["Do a full material balance for an evaporator and a mixer in Excel with a check that totals close.",
           "Work out the steam needed to heat a stream with sensible heat, then the steam latent heat from steam tables."],
    "s3": ["Calculate LMTD and duty for a counter-current exchanger, then the area for a given U.",
           "Draw a pump curve and a system curve from given data and find the operating point."],
    "s4": ["Compare CSTR and PFR volumes for the same first-order reaction and conversion, with a short explanation.",
           "Break down a made-up batch cycle into steps and propose two ways to shorten it."],
    "s5": ["Take a sample P&ID (from a textbook or an open course) and list every instrument tag and what it does.",
           "Draw a simple level control loop on a tank and explain what happens if the controller fails."],
    "s6": ["Read one Chemical Safety Board investigation summary and write what failed and which safeguard would have helped.",
           "Write a permit to work checklist for hot work near a solvent tank."],
    "s7": ["Make a daily plant report template with production, yields, norms, downtime and safety.",
           "From a made-up trend of temperature and flow, write the likely cause of an upset and your next checks."],
    "s8": ["Simulate a flash drum in DWSIM for a propane-butane mix and change pressure to see the vapour fraction.",
           "Build a payback sheet in Excel for an energy-saving project with inputs on one tab and results on another."],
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
