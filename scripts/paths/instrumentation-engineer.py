#!/usr/bin/env python3
"""Instrumentation Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/instrumentation-engineer.py            write both files
python3 scripts/paths/instrumentation-engineer.py --verify   also check every number used in the questions
"""

import json
import math
import re
import sys
from fractions import Fraction as F
from pathlib import Path

ROLE = "instrumentation-engineer"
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


NPTEL = web("NPTEL (free IIT courses: Industrial Instrumentation, Process Control, Sensors)", "https://nptel.ac.in/")
NPTELYT = yt("NPTEL", "nptelhrd")
ISA = web("ISA (International Society of Automation)", "https://www.isa.org/")
ITOOLS = web("Instrumentation Tools (articles on transmitters, calibration, control)", "https://instrumentationtools.com/")
REALPARS = yt("RealPars", "RealPars")
TEM = yt("The Engineering Mindset", "TheEngineeringMindset")

# ---------------------------------------------------------------- roadmap

S = []
S.append(dict(n=1, title="Measurement fundamentals", time="3 weeks",
    note="Keep a small notebook of formulas and conversions (bar, kPa, mmWC, mA to %); you will use them every day on site.",
    groups=groups(1, [("Core", ["Parts of a measurement system", "Accuracy, precision and resolution", "Range, span and sensitivity", "Errors (systematic and random)", "Units and conversions",
                                "Standard signals (4-20 mA, 0-10 V)", "Reading P&IDs and ISA symbols", "Instrument tag numbers (PT, TT, FT, LT)"]),
                      ("Advanced", ["Hysteresis and repeatability", "Measurement uncertainty basics", "Response time and damping"])]),
    tips=dict(pro=["Practise converting between mA, % and engineering units until it is automatic.", "Get a real P&ID (from NPTEL material or a textbook) and name every instrument on it."],
              avoid=["Confusing range (limits) with span (difference).", "Quoting accuracy without saying 'of span' or 'of reading'."],
              edge=["ISA-5.1 symbols and tag letters", "Why live zero (4 mA) matters for fault detection"]),
    resources=[NPTEL, ISA, ITOOLS, NPTELYT]))
S.append(dict(n=2, title="Pressure and temperature measurement", time="3 weeks",
    groups=groups(2, [("Core", ["Pressure types (gauge, absolute, differential)", "Bourdon tube gauges", "Pressure transmitters", "RTDs (Pt100)", "Thermocouples (types J, K)", "Thermowells", "Temperature transmitters"]),
                      ("Advanced", ["Cold junction compensation", "2, 3 and 4-wire RTDs", "Diaphragm seals and capillaries"])]),
    tips=dict(pro=["Know when to pick an RTD (accuracy, below about 600 C) and when a thermocouple (high temperature, rugged).", "Always check the impulse line and isolation valves before blaming a transmitter."],
              avoid=["Using copper wire to extend a thermocouple; use the right extension cable.", "Over-ranging a gauge beyond its maximum pressure."],
              edge=["Reading Pt100 tables and thermocouple mV tables", "Seal systems for corrosive or viscous fluids"]),
    resources=[ITOOLS, REALPARS, TEM, NPTEL]))
S.append(dict(n=3, title="Flow and level measurement", time="4 weeks",
    groups=groups(3, [("Core", ["Flow measurement basics", "Differential pressure flow (orifice plate)", "Magnetic flowmeters", "Coriolis flowmeters", "Vortex and ultrasonic flowmeters",
                                "Level measurement methods", "DP level measurement", "Radar and ultrasonic level"]),
                      ("Advanced", ["Square-root extraction", "Flow totalisation", "Interface level and density effects"])]),
    tips=dict(pro=["Choose a flowmeter from the fluid: conductive liquid, gas, steam, slurry or oil.", "Draw the DP level set-up for open and closed tanks and work out the range."],
              avoid=["Putting a magnetic flowmeter on oil or a non-conductive liquid.", "Ignoring straight pipe length before and after a flowmeter."],
              edge=["Wet leg and dry leg level set-ups", "Mass vs volume flow for billing (custody transfer)"]),
    resources=[ITOOLS, REALPARS, TEM, web("Engineering ToolBox (fluid data and conversions)", "https://www.engineeringtoolbox.com/"), NPTEL]))
S.append(dict(n=4, title="Transmitters, loops and wiring", time="3 weeks", milestone="Instrumentation Trainee, Graduate Engineer Trainee (C&I)",
    groups=groups(4, [("Core", ["How a 4-20 mA loop works", "Loop-powered and 4-wire devices", "Live zero and fault detection", "Loop drawings and wiring", "HART communication", "Junction boxes, cables and glands", "Earthing and shielding"]),
                      ("Advanced", ["NAMUR NE43 signal limits", "Fieldbus (FOUNDATION Fieldbus, PROFIBUS PA)", "Wireless instruments (WirelessHART)"])]),
    tips=dict(pro=["Use a multimeter or loop calibrator to measure loop current on a bench before you touch a plant.", "Read loop drawings end to end: field device, junction box, marshalling, I/O card."],
              avoid=["Earthing a cable shield at both ends, which can create ground loops.", "Opening a live loop in a hazardous area without a permit."],
              edge=["HART diagnostics from a handheld communicator", "Maximum loop resistance sums"]),
    resources=[web("FieldComm Group (HART and FOUNDATION Fieldbus)", "https://www.fieldcommgroup.org/"), web("PROFIBUS and PROFINET International", "https://www.profibus.com/"), ITOOLS, REALPARS]))
S.append(dict(n=5, title="Calibration", time="4 weeks",
    groups=groups(5, [("Core", ["Why calibrate", "Calibration traceability", "As-found and as-left readings", "5-point calibration", "Calibrators and HART communicators", "Zero and span adjustment", "Calibration certificates and records"]),
                      ("Advanced", ["NABL and ISO/IEC 17025", "Calibration intervals", "Test uncertainty ratio (TUR)"])]),
    tips=dict(pro=["Always record as-found readings before adjusting anything.", "Work out the error as % of span at each point and compare with the tolerance."],
              avoid=["Adjusting first and writing only the good as-left readings.", "Using a reference standard whose own certificate has expired."],
              edge=["Calibration management software and due-date tracking", "How pharma plants handle out-of-tolerance results"]),
    resources=[web("NABL (National Accreditation Board for Testing and Calibration Laboratories)", "https://nabl-india.org/"), web("CSIR-National Physical Laboratory (India's measurement standards)", "https://www.nplindia.org/"),
               ITOOLS, NPTEL]))
S.append(dict(n=6, title="Process control, PLC and DCS", time="4 weeks",
    groups=groups(6, [("Core", ["Open and closed loop control", "PID control", "Tuning PID loops", "Control valves and actuators", "Valve positioners", "Cascade and ratio control", "PLC basics", "DCS basics"]),
                      ("Advanced", ["Feedforward control", "Split-range control", "Fail-safe valve positions"])]),
    tips=dict(pro=["Simulate a PID loop (in a free simulator, Python or a spreadsheet) and see what P, I and D each do.", "Learn one PLC or DCS environment well; the ideas carry over to others."],
              avoid=["Tuning a loop in auto during production without telling operations.", "Fixing a valve problem by retuning instead of checking the valve and positioner."],
              edge=["Valve stiction and how to spot it on a trend", "Reading control narratives and cause-and-effect charts"]),
    resources=[REALPARS, TEM, ISA, NPTEL]))
S.append(dict(n=7, title="Safety, hazardous areas and SIS", time="3 weeks", milestone="Instrumentation Engineer, C&I Engineer",
    groups=groups(7, [("Core", ["Hazardous area zones", "Intrinsic safety and barriers", "Flameproof (Ex d) equipment", "Safety instrumented systems (SIS)", "SIL basics", "Interlocks and trips", "Permit to work"]),
                      ("Advanced", ["Alarm management", "Functional safety standards (IEC 61508, IEC 61511)", "PESO approvals in India"])]),
    tips=dict(pro=["Learn the plant's permit-to-work and lock-out rules before any field job.", "Check the Ex marking and certificate of every device in a hazardous area."],
              avoid=["Bypassing a trip or interlock without written approval.", "Replacing an Ex device with an uncertified 'equivalent'."],
              edge=["2oo3 voting and proof testing", "Cause-and-effect matrices"]),
    resources=[web("PESO (Petroleum and Explosives Safety Organisation)", "https://peso.gov.in/"), ISA, ITOOLS, TEM]))
S.append(dict(n=8, title="Documents, commissioning and industries", time="3 weeks",
    groups=groups(8, [("Core", ["Instrument datasheets", "Instrument index and hook-up drawings", "Loop checks and commissioning", "FAT and SAT", "Maintenance and troubleshooting", "Plant types (refinery, power, pharma, steel)"]),
                      ("Advanced", ["Control valve sizing (flow coefficient Kv)", "SCADA and historians", "GATE IN, PSU and core company routes"])]),
    tips=dict(pro=["Learn to read the instrument index, datasheet, hook-up and loop drawing for one loop together.", "Refineries, power plants, pharma, steel, cement and water projects hire instrumentation engineers across India."],
              avoid=["Signing a loop check you did not watch yourself.", "Ignoring site safety training as 'paperwork'."],
              edge=["Instrument design in EPC companies (SmartPlant-type tools, as concepts)", "Preventive maintenance plans from failure history"]),
    resources=[ITOOLS, ISA, NPTEL, REALPARS]))
projects = [
    {"id": "s9-calibration-record-system", "title": "Calibration record system", "brief": "A spreadsheet or small app that stores as-found and as-left readings, works out % span error, flags out-of-tolerance results and shows due dates."},
    {"id": "s9-bench-temperature-pid-loop", "title": "Bench temperature PID loop", "brief": "A small heater, a temperature sensor and an Arduino or PLC running PID; show trends before and after tuning."},
    {"id": "s9-tank-farm-instrument-package", "title": "Tank farm instrument package", "brief": "Instrument index, datasheets, a P&ID sketch and loop drawings for level, pressure and temperature on 3 storage tanks."},
    {"id": "s9-dp-flow-and-level-calculator", "title": "DP flow and level calculator", "brief": "A sheet that works out DP transmitter ranges for tank levels and orifice flow, with square-root scaling and worked examples."},
]
S.append(dict(n=9, title="Projects", time="4-5 weeks", milestone="Instrumentation Engineer (fresher), Calibration Engineer",
    note="A project ticks only when you add its file link (Drive or GitHub) and a photo, video or drawing link.", demoLabel="Photo, video or drawing link", projects=projects,
    groups=[{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
    tips=dict(pro=["Show your working: formulas, ranges and why you chose each instrument.", "Use real instrument datasheets from makers' websites for ranges and accuracy."],
              avoid=["Copying a plant's confidential drawings from an internship.", "Numbers with no units."],
              edge=["A short video of your PID loop settling after a setpoint change", "Comparing two instrument choices with cost in rupees"]),
    resources=[web("GitHub", "https://github.com/"), web("Arduino documentation", "https://docs.arduino.cc/"), ITOOLS]))
S.append(dict(n=10, title="Interview preparation on Nm7", time="2 weeks", framework="Process need -> Instrument choice -> Loop and wiring -> Calibration -> Control and safety -> Documentation",
    groups=groups(10, [("Rounds", ["Measurement and sensors", "Transmitters and 4-20 mA", "Calibration", "Control loops and valves", "Safety and hazardous areas", "Explaining your own projects"])]),
    tips=dict(pro=["Solve mA to % to engineering unit sums out loud, quickly.", "Explain a loop from field sensor to DCS screen and back to the valve."],
              avoid=["Guessing safety answers; say how you would check the procedure.", "Mixing up fail-open and fail-close reasoning."],
              edge=["Walking through a real troubleshooting case step by step", "Explaining why a valve should fail open or closed in a given service"]),
    resources=[nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"), nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")]))
for s in S:
    s["id"] = f"s{s['n']}"
    s.setdefault("milestone", "")
    s.setdefault("note", "")

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
TIME = "5-6 months"
road = {
    "id": ROLE,
    "title": "Instrumentation Engineer",
    "line": f"Set up and look after the sensors and control systems that run plants: measurement basics, pressure, temperature, flow and level, 4-20 mA loops, calibration, PID control with PLC and DCS, hazardous-area safety and commissioning. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "If you cannot measure it, you cannot control it.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Tech/diploma EIE, EEE, ECE or ICE student or new graduate", "time": TIME},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in maintenance, calibration or field service", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already works on plant instruments or control systems", "time": "5-6 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Calibration Engineer, Field Service Engineer, C&I Trainee, Commissioning Engineer and Maintenance Engineer (Instrumentation) roles. Refineries, power plants, pharma, steel, cement, water and EPC companies hire instrumentation freshers; a good GATE IN score opens some PSU and M.Tech routes.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Read P&IDs and instrument tags", "Pick and install pressure, temperature, flow and level instruments", "Work with 4-20 mA and HART loops",
               "Calibrate instruments with proper records", "Tune PID loops and set up control valves", "Work safely in hazardous areas and with SIS"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

SLOTS = [3, 0, 2, 1, 0, 3, 1, 2, 2, 0, 3, 1]


def Q(level, q, correct, wrong, why):
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, code="")


QS = {}
QS["s1"] = ("instmeas", [
    Q("easy", "How are accuracy and precision different?", "Accuracy is closeness to the true value; precision is how close repeated readings are", ["Accuracy is how close repeated readings are; precision is closeness to the true value", "They mean the same thing and are used in place of each other on datasheets", "Accuracy is the smallest change a meter shows; precision is its full range"], "A meter can be precise (repeatable) but not accurate (offset)."),
    Q("easy", "A temperature transmitter is ranged -50 to 150 C. What is its span?", "200 C", ["150 C", "100 C", "-50 C"], "Span = upper range - lower range = 150 - (-50)."),
    Q("medium", "A 0-10 bar transmitter has an accuracy of +/- 0.5% of span. What is the error band?", "+/- 0.05 bar", ["+/- 0.5 bar", "+/- 0.005 bar", "+/- 5 bar"], "0.5% of 10 bar = 0.05 bar."),
    Q("medium", "On a P&ID, the tag FT-101 is…", "a flow transmitter in loop 101", ["a fire temperature switch on line 101", "a flow totaliser fitted at pump number 101", "a field terminal box serving cable 101"], "First letter = measured variable (F = flow); next letters = function (T = transmit)."),
    Q("easy", "Why does the standard signal start at 4 mA, not 0 mA?", "A live zero lets you tell a real 0% from a broken wire", ["4 mA is the lowest current copper wire can carry over long distances", "0 mA signals are banned by law in Indian plants", "Transmitters cannot measure anything below 4 bar"], "0 mA then means a fault such as an open loop or lost power."),
    Q("medium", "Hysteresis in an instrument means…", "different readings for the same input when it is rising or falling", ["the reading changes slowly when the input changes suddenly", "the reading is always higher than the true value by a fixed amount", "the instrument cannot measure values below 10% of its range"], "Check it by calibrating both upwards and downwards."),
    Q("medium", "Which is an example of a systematic error?", "A gauge that always reads 0.2 bar high because its zero has shifted", ["Readings that scatter a little around the true value each time you measure", "A reading taken once by a new trainee on a night shift", "A gauge that shows a different value after each tap on its glass"], "Systematic errors repeat in the same direction; calibration corrects them."),
    Q("easy", "A transmitter's output is 4-20 mA for 0-100%. What current means 50%?", "12 mA", ["10 mA", "8 mA", "16 mA"], "4 + 0.5 x 16 = 12 mA."),
    Q("hard", "A pressure transmitter is ranged -1 to 9 bar. The loop reads 10 mA. What is the pressure?", "2.75 bar", ["3.75 bar", "4.0 bar", "1.75 bar"], "(10 - 4) / 16 = 37.5% of a 10 bar span = 3.75 bar above -1 bar, so 2.75 bar."),
    Q("hard", "Repeated readings are 25.0, 25.1 and 24.9 C, but the reference shows 26.0 C. The instrument is…", "precise but not accurate", ["accurate but not precise", "both accurate and precise", "neither repeatable nor readable"], "Readings agree closely with each other but are about 1 C away from the truth."),
])
QS["s2"] = ("instpt", [
    Q("easy", "How are absolute and gauge pressure related?", "Absolute = gauge + atmospheric pressure", ["Gauge = absolute + atmospheric pressure", "Absolute = gauge - atmospheric pressure", "They are always equal at sea level and differ only on hills"], "Gauge pressure reads 0 at atmosphere."),
    Q("easy", "What is the resistance of a Pt100 RTD at 0 C?", "100 ohm", ["0 ohm", "138.5 ohm", "1000 ohm"], "Pt100 means 100 ohm at 0 C; Pt1000 is 1000 ohm."),
    Q("medium", "With alpha = 0.00385 per C, about what is a Pt100's resistance at 100 C?", "138.5 ohm", ["100.4 ohm", "385 ohm", "238.5 ohm"], "R = 100 x (1 + 0.00385 x 100) = 138.5 ohm."),
    Q("medium", "Why use a 3-wire connection for an RTD?", "It cancels most of the lead-wire resistance error", ["It lets one RTD measure three temperatures at the same time", "It makes the RTD respond three times faster to changes", "It is needed only when the RTD is used on AC supply"], "A 4-wire connection removes lead effects fully; 2-wire adds them to the reading."),
    Q("easy", "A thermocouple produces a signal because…", "two different metals joined together give a small voltage that depends on temperature", ["its resistance rises with temperature like an RTD", "it has a small battery inside the sensing tip that runs down as it gets hotter", "it changes colour when heated and a camera reads it"], "This is the Seebeck effect."),
    Q("medium", "Cold junction compensation in a thermocouple transmitter…", "corrects for the temperature at the terminals where the wires connect", ["cools the measuring tip so it does not melt", "adds a fixed offset of 10 C to every reading so that the result is never negative", "switches the sensor off when the process is cold"], "The thermocouple voltage depends on the difference between the hot and cold junctions."),
    Q("medium", "A thermowell is used to…", "protect the sensor and allow removal without stopping the process", ["make the temperature reading respond much faster than a bare sensor", "convert the sensor signal into 4-20 mA for the DCS", "cool the process fluid near the sensor"], "It does slow the response a little."),
    Q("easy", "A Bourdon tube pressure gauge works because…", "the curved tube straightens with pressure and moves the pointer", ["a crystal inside makes a voltage that drives the pointer", "a spring inside is heated by the process pressure and expands to move the needle", "the fluid flows through it and spins a small turbine"], "It needs no power, so it is common for local indication."),
    Q("hard", "A gauge reads 2.5 bar and atmospheric pressure is 1.013 bar. What is the absolute pressure?", "3.513 bar(a)", ["1.487 bar(a)", "2.5 bar(a)", "2.513 bar(a)"], "Absolute = gauge + atmospheric."),
    Q("hard", "For DP level on a closed, pressurised tank, why connect the low-pressure side to the vapour space at the top?", "So the tank pressure cancels and only the liquid head is measured", ["So the transmitter gets power from the tank's vapour pressure", "So the tank can be filled faster with no venting at all", "So the transmitter can read the vapour temperature as well as the level"], "Without it, any change in tank pressure would look like a level change."),
])
QS["s3"] = ("instflow", [
    Q("easy", "An orifice plate measures flow by…", "creating a pressure drop that grows with flow", ["counting the number of drops passing through it each minute", "heating the fluid and measuring how fast it cools", "spinning a small wheel that sends one pulse per litre"], "Flow is proportional to the square root of the DP."),
    Q("medium", "An orifice DP transmitter reads 25% of its DP range. What % of maximum flow is that?", "50%", ["25%", "6.25%", "75%"], "Flow ~ square root of DP: sqrt(0.25) = 0.5."),
    Q("medium", "Why can't a magnetic flowmeter measure diesel?", "It needs a liquid that conducts electricity", ["It works only on gases like air and steam", "Diesel is too heavy for the meter's magnets to lift", "It can only measure liquids flowing upwards"], "Mag meters suit water, slurries and most acids; not oils or pure demineralised water."),
    Q("easy", "A Coriolis meter measures…", "mass flow directly, and density too", ["only the level in a tank", "only the temperature of the fluid", "flow by counting bubbles in the liquid"], "It is used for accurate dosing and custody transfer."),
    Q("medium", "A vortex flowmeter works by…", "counting vortices shed by a bluff body, whose frequency rises with velocity", ["weighing the pipe section with the fluid in it every second and comparing the results", "measuring the colour change of the fluid as it flows", "timing how long it takes to fill a bucket"], "Common on steam and clean liquids."),
    Q("easy", "A radar level transmitter…", "measures the travel time of microwaves to the liquid surface and back", ["touches the liquid with a float that hangs on a long steel rod from the roof", "weighs the whole tank on load cells", "uses the colour of the liquid seen through a glass"], "It is non-contact and copes with vapour and temperature changes."),
    Q("medium", "Water (density 1000 kg/m3) stands 2 m above a DP level transmitter's tapping. About what DP does it see?", "0.196 bar (19.6 kPa)", ["2 bar (200 kPa)", "0.02 bar (2 kPa)", "1.96 bar (196 kPa)"], "P = rho x g x h = 1000 x 9.81 x 2 = 19,620 Pa."),
    Q("easy", "Which problem often spoils ultrasonic level readings?", "Foam, vapour or dust in the tank", ["The tank being painted white", "The tank being outdoors in sunshine", "The liquid being clear like water"], "They scatter or absorb the sound pulse; radar copes better."),
    Q("hard", "A flowmeter shows a steady 120 m3/h for 45 minutes. How much has the totaliser added?", "90 m3", ["120 m3", "54 m3", "160 m3"], "120 x 45 / 60 = 90 m3."),
    Q("hard", "A tank holds oil of density 800 kg/m3. What DP does a 3 m liquid column give?", "About 23.5 kPa", ["About 29.4 kPa", "About 2.4 kPa", "About 235 kPa"], "800 x 9.81 x 3 = 23,544 Pa. If the density changes, a DP level reading shifts too."),
])
QS["s4"] = ("instloop", [
    Q("easy", "Which resistor turns a 4-20 mA signal into 1-5 V for an input card?", "250 ohm", ["500 ohm", "100 ohm", "4.7 kilo-ohm"], "V = I x R: 0.004 x 250 = 1 V and 0.020 x 250 = 5 V."),
    Q("easy", "A 2-wire (loop-powered) transmitter…", "takes its power and sends its signal on the same two wires", ["needs a separate 230 V supply cable laid to it out in the field", "sends a voltage signal instead of current", "works only with a wireless gateway nearby"], "The 24 V DC usually comes from the control system."),
    Q("medium", "A 0-10 bar transmitter sends 12 mA. What pressure is that?", "5 bar", ["6 bar", "4 bar", "7.5 bar"], "(12 - 4) / 16 = 50% of 10 bar."),
    Q("medium", "A 0-200 C temperature transmitter sees 150 C. What should the loop current be?", "16 mA", ["15 mA", "12 mA", "18 mA"], "4 + 16 x 150 / 200 = 16 mA."),
    Q("medium", "A transmitter loop reads a steady 3.2 mA. What does that usually show?", "A fault signal, below the normal measuring range", ["A valid reading of exactly 0% of the range", "A reading of about 10% of the range", "Normal output during calibration mode"], "Under NAMUR NE43, currents below 3.6 mA mean a device or loop failure."),
    Q("easy", "HART communication…", "puts a digital signal on top of the 4-20 mA analog signal", ["replaces the 4-20 mA signal with Wi-Fi in the plant", "needs a separate fibre optic cable run out to each transmitter", "works only with thermocouples and RTDs"], "It lets you read diagnostics and change ranges remotely."),
    Q("medium", "A loop has a 24 V supply and the transmitter needs at least 12 V at 20 mA. What is the most loop resistance allowed?", "600 ohm", ["1200 ohm", "250 ohm", "480 ohm"], "(24 - 12) / 0.020 = 600 ohm, including the input resistor and the cable."),
    Q("easy", "The shield of an instrument signal cable is usually earthed…", "at one end only, normally in the control room", ["at both ends to get the best earthing possible", "nowhere, since the shield works best floating", "at every junction box along the cable route"], "Earthing at both ends can create ground loops and noise."),
    Q("hard", "A DCS shows a level of -25% for a 4-20 mA loop. What does this tell you?", "The loop current is 0 mA: an open circuit or no power", ["The tank is overfilled and the level is above the top", "The transmitter is in calibration and is fine", "The level is low but the reading is valid"], "(0 - 4) / 16 = -25%."),
    Q("hard", "What is the main advantage of a fieldbus such as FOUNDATION Fieldbus or PROFIBUS PA over 4-20 mA?", "Many devices share one cable with digital values and diagnostics", ["Each device needs its own pair of copper wires running all the way to the DCS", "It removes the need for any power supply in the field", "It works only with pneumatic valves and gauges"], "It cuts cabling but needs careful segment design."),
])
QS["s5"] = ("instcal", [
    Q("easy", "Why are instruments calibrated regularly?", "Their readings drift over time and must be checked against a standard", ["To make them look new for audits and visitors", "Because the law requires every instrument in a plant to be replaced each year", "To raise the plant's output by 10% each time"], "Drift comes from wear, heat, vibration and ageing."),
    Q("easy", "Calibration traceability means…", "an unbroken chain of calibrations back to national standards", ["writing the calibration date on the instrument with a marker", "keeping the old instrument in the store after replacing it", "using the same technician for every calibration"], "In India, national measurement standards are kept by CSIR-NPL."),
    Q("medium", "In a 5-point calibration of a 4-20 mA transmitter (0, 25, 50, 75, 100%), what currents are expected?", "4, 8, 12, 16, 20 mA", ["4, 9, 12, 15, 20 mA", "0, 5, 10, 15, 20 mA", "4, 6, 8, 10, 12 mA"], "Each 25% step adds 4 mA (16 mA span / 4)."),
    Q("medium", "What are as-found and as-left readings?", "Readings before any adjustment, and readings after adjustment", ["Readings from the left and right sides of the instrument display", "Readings taken by two different technicians", "Readings at the lowest and highest points only"], "As-found data tells you whether the instrument was out of tolerance in service."),
    Q("medium", "A 0-10 bar transmitter at 5 bar input gives 12.24 mA. What is the error as % of span?", "1.5%", ["2.0%", "0.24%", "2.4%"], "Expected 12 mA; error 0.24 mA of a 16 mA span = 1.5%."),
    Q("easy", "When calibrating, the zero adjustment…", "shifts the whole output up or down", ["changes the slope of the output line", "changes the units shown on the display", "switches the instrument between mA and volts"], "Span changes the slope; adjust zero first, then span, and repeat."),
    Q("medium", "NABL-accredited calibration labs in India work to which standard?", "ISO/IEC 17025", ["ISO 9001 only", "ISO 14001", "IEC 61511"], "ISO 9001 is quality management; ISO 14001 is environmental; IEC 61511 is process safety."),
    Q("easy", "A calibration certificate should include…", "the standard used and its traceability, readings, errors, uncertainty and dates", ["only the technician's signature and the instrument colour", "the price of the instrument and the supplier's address", "the plant's production figures for the month and the names of the shift operators"], "Auditors check these details."),
    Q("hard", "A transmitter's tolerance is +/- 0.4% of span. With a 4:1 test uncertainty ratio, how good must the reference standard be?", "+/- 0.1% of span or better", ["+/- 0.4% of span or better", "+/- 1.6% of span or better", "+/- 0.04% of span or better"], "TUR 4:1 means the standard is at least four times more accurate than the tolerance."),
    Q("hard", "An as-found reading in a pharma plant is out of tolerance. What should happen besides adjusting it?", "Record it and assess the effect on product made since the last good calibration", ["Throw away the as-found data so the record looks clean", "Adjust it quietly and record only the as-left values so that the audit trail stays tidy", "Ignore it if the as-left readings are within tolerance"], "Often a deviation is raised and the calibration interval reviewed."),
])
QS["s6"] = ("instctrl", [
    Q("easy", "A closed-loop control system…", "measures the output and corrects using feedback", ["runs on a timer without any measurement", "can never use a control valve or any feedback signal", "works only with manual operators"], "Example: a level controller opening a valve as the level changes."),
    Q("easy", "Using only proportional (P) control usually leaves…", "a steady offset from the setpoint", ["no error at all once it settles", "a valve that never moves at all", "a loop that runs only in manual"], "Integral action removes the offset."),
    Q("medium", "What does integral (I) action do in a PID controller?", "Removes steady offset, but too much causes oscillation", ["Reacts only to how fast the error is changing", "Stops the controller output from ever changing", "Converts the controller to manual mode"], "Integral keeps adding up the error over time."),
    Q("medium", "Why is derivative (D) action often kept small or off on flow loops?", "It reacts to rate of change, so noisy signals make the valve jump", ["It makes the valve move slower than the process", "It removes the setpoint from the controller", "It only works on temperature transmitters"], "Derivative helps slow loops like temperature more than fast noisy ones."),
    Q("medium", "A fuel gas valve to a furnace should usually be…", "fail-closed, so air or power loss shuts off the fuel", ["fail-open, so the furnace keeps burning during a power cut", "fail-last-position, so nothing changes during the fault", "left with no fail-safe action at all"], "Cooling water valves are often fail-open for the same safety reason."),
    Q("easy", "A valve positioner…", "makes the valve reach the position the controller asks for", ["measures the flow through the valve", "closes the valve when the plant is shut", "sends alarms to the operator's phone"], "It overcomes friction and process forces."),
    Q("medium", "A reactor temperature loop is set up as a cascade. What does that mean?", "an outer (master) controller sets the setpoint of an inner (slave) loop", ["two valves are placed in series on the same line", "one controller runs two plants at the same time", "the controller output is split between two valves"], "Example: reactor temperature master setting a jacket flow slave."),
    Q("easy", "How are PLCs and DCS usually used?", "PLCs for machines and fast logic; DCS for large continuous process plants", ["PLCs only for offices and DCS only for homes", "PLCs for billing and DCS for payroll", "Both are only used for fire alarms"], "The line between them is blurring, but this is the usual split."),
    Q("hard", "After tuning, a loop keeps oscillating at a steady rhythm. What is a sensible first step?", "Lower the controller gain or slow the integral action, then test again", ["Raise the gain further so the loop reacts faster and the cycling dies out by itself", "Remove the transmitter from the loop", "Change the setpoint every few minutes"], "Also check the valve for stiction; it can cause a similar cycle."),
    Q("hard", "Feedforward control…", "measures a disturbance and acts before it upsets the controlled variable", ["waits for the error to grow large before it acts on the valve output", "is the same as running the loop in manual", "can only be used on level loops"], "It is usually combined with feedback to trim the remaining error."),
])
QS["s7"] = ("instsafe", [
    Q("easy", "A Zone 0 hazardous area is where a flammable gas atmosphere is…", "present all the time or for long periods", ["present only during rare faults", "never present under any condition", "present only outside the plant fence"], "Zone 1: likely in normal operation; Zone 2: unlikely and short."),
    Q("easy", "Intrinsic safety (Ex i) protects by…", "limiting energy so a spark or hot surface cannot ignite the gas", ["putting the device inside a very thick metal box that can hold an explosion", "filling the device with water at all times", "switching the device off every hour"], "Barriers or isolators in the safe area limit the energy."),
    Q("medium", "A flameproof (Ex d) enclosure…", "contains an explosion inside it so it cannot ignite the outside gas", ["stops gas from ever entering the enclosure at all", "limits the energy in the circuit to a safe level", "cools the device with nitrogen at all times"], "Flame paths and cable glands must be kept in good condition."),
    Q("medium", "Why is a safety instrumented system (SIS) kept separate from the normal control system?", "So a control system failure cannot also stop the safety function", ["So the SIS can run the plant faster than normal", "Because SIS hardware is cheaper when separate", "So operators can change trip settings at any time without needing permission"], "IEC 61511 asks for independence between BPCS and SIS."),
    Q("medium", "A higher SIL (safety integrity level) means…", "more risk reduction is needed, with stricter design and testing", ["a cheaper and simpler safety function", "the instrument works at a higher supply voltage than normal ones", "the alarm sound is louder on site"], "SIL 1 to SIL 4; SIL 4 is rare in process plants."),
    Q("easy", "Before working on a live instrument in a plant, you need…", "a permit to work and the agreed isolation", ["only a verbal OK from a friend on another shift", "nothing, if the job takes under ten minutes", "a photo of the instrument for social media"], "The permit lists hazards, isolations and who is responsible."),
    Q("medium", "A trip interlock must be bypassed for maintenance. What is the right way?", "Get written authorisation, log the bypass, limit its time and remove it after", ["Bypass it and tell the next shift if they ask", "Disconnect the wires and leave a note in the box", "Bypass it permanently so it does not trip again"], "Bypass registers are checked in audits."),
    Q("easy", "In India, Ex equipment for petroleum and explosives areas needs approval from…", "PESO", ["TRAI", "FSSAI", "SEBI"], "PESO is the Petroleum and Explosives Safety Organisation."),
    Q("hard", "Three transmitters feed a trip with 2oo3 voting. What happens?", "The trip acts if any two agree, so one failed transmitter neither trips nor blocks it", ["The trip acts only if all three agree at the same moment", "The trip acts as soon as any single transmitter changes value", "The trip acts only after an operator presses the reset key"], "2oo3 balances safety and spurious trips."),
    Q("hard", "How do IEC 61508 and IEC 61511 differ?", "61508 is the general functional safety standard; 61511 applies it to the process industry", ["61508 is for cars and 61511 is for medical devices only", "61508 is about calibration and 61511 is about cabling", "They are two names for exactly the same document"], "Device makers often certify to 61508; plant SIS work follows 61511."),
])
QS["s8"] = ("instdoc", [
    Q("easy", "An instrument index is…", "a list of every instrument with its tag, service, range and location", ["the price list of instruments from one supplier, with delivery dates and discounts", "a book of PID tuning values only", "the attendance register of the instrument team"], "It is the master list for design, purchase and commissioning."),
    Q("easy", "A hook-up drawing shows…", "how an instrument connects to the process: tubing, valves and fittings", ["the electrical power layout of the whole plant, including the substations and lighting", "the shift roster for the control room", "the logo and colours for the instrument"], "It is used by the installation team."),
    Q("medium", "A loop check during commissioning…", "confirms the signal path from field device to DCS display and back to the final element", ["checks only that the cable drum is the right colour", "measures the noise level in the control room", "tests the plant's fire alarm sirens"], "It catches wiring, range and tag mistakes before start-up."),
    Q("medium", "What is the difference between FAT and SAT?", "FAT is tested at the maker's works before dispatch; SAT is tested at site after installation", ["FAT is for small systems and SAT is only for large plants", "FAT is done by the customer alone and SAT by nobody", "FAT is a training course and SAT is an exam"], "Both follow written test procedures."),
    Q("medium", "A control valve's flow coefficient Kv is…", "the flow of water in m3/h through the valve at a 1 bar pressure drop", ["the valve's maximum pressure rating in bar", "the closing time of the valve in seconds", "the weight of the valve in kilograms"], "It is used to size valves for the needed flow."),
    Q("easy", "Before removing a transmitter for calibration, you should…", "get the permit, inform the control room, isolate and depressurise it", ["remove it quickly while the process is running", "ask the operator to turn off the whole plant", "cut the cable to save time"], "Put the loop in manual or bypass only as approved."),
    Q("medium", "A process historian is used to…", "store process data over time for trends and analysis", ["print calibration stickers for instruments", "control valves directly in the field", "store the plant's drawings in paper form"], "Trends help find slow drifts and repeat faults."),
    Q("easy", "Which GATE paper is closest to instrumentation engineering?", "Instrumentation Engineering (IN)", ["Civil Engineering (CE)", "Biotechnology (BT)", "Mining Engineering (MN)"], "Many EIE graduates also take EE or EC; check each PSU's notice for the paper it accepts."),
    Q("hard", "Using Q = Kv x sqrt(dP / SG), what flow does a valve with Kv 10 pass with a 4 bar drop on water (SG 1)?", "20 m3/h", ["40 m3/h", "10 m3/h", "2.5 m3/h"], "10 x sqrt(4 / 1) = 10 x 2 = 20 m3/h. The US unit system uses a similar coefficient in gpm and psi."),
    Q("hard", "During commissioning, the DCS shows pressure rising when the field gauge shows it falling. What do you check first?", "Reversed range or action in the configuration, or swapped HP/LP impulse lines", ["The colour of the DCS display graphics", "The size of the control room monitors", "The make of the cable glands used"], "Check the transmitter set-up, the DCS scaling and the tubing against the hook-up drawing."),
])
QS["s9"] = ("instproj", [
    Q("easy", "What makes an instrumentation project convincing in an interview?", "Clear calculations, drawings and test results you can explain", ["A collection of instrument photos found online", "A long list of instrument brand names and system names you have heard of", "A training certificate without any work shown"], "Show how you chose ranges and instruments."),
    Q("medium", "Which line about an instrumentation project is strongest?", "Built a bench PID temperature loop; tuning cut overshoot from 8 C to 1.5 C", ["Did a project on PID control in final year", "Know DCS, PLC, SCADA, HART, Fieldbus, SIS, calibration and every major instrument brand", "Worked on sensors and some instruments"], "Before and after numbers show real work."),
    Q("easy", "A calibration record project should show…", "as-found and as-left readings, % span errors and pass/fail against tolerance", ["only the date of the calibration", "the price of the calibrator used", "the technician's favourite instrument"], "That is what auditors look for."),
    Q("medium", "Which order works best to explain an instrumentation design?", "Process need, instrument choice, loop and wiring, calibration, control and safety, documents", ["Start with the cost of the control room furniture", "Read out the datasheet of one transmitter", "List the brands and skip the reasons"], "It follows how real plant projects run."),
    Q("hard", "You used drawings from an internship plant. What must you do before sharing your project?", "Get permission and remove plant names, tags and confidential details, or redraw from your own data", ["Share them as they are, since all drawings are public", "Remove only the title block and keep everything else", "Post them online as they are so that seniors can give you feedback quickly"], "Company drawings are usually confidential."),
])

TASKS = {
    "s1": ["Make a conversion sheet for 4-20 mA to % to engineering units for 5 different ranges, and check each value with a calculator or Python.",
           "Take a P&ID from a textbook or NPTEL course and list every instrument tag with what it measures and does."],
    "s2": ["Look up a Pt100 table and a type K thermocouple table; note the values at 0, 100, 200 and 400 C and compare how each changes.",
           "Draw an RTD in 2-wire, 3-wire and 4-wire connection and explain the lead resistance error in each."],
    "s3": ["Make a table choosing a flowmeter for water, steam, diesel, slurry and natural gas, with a reason for each.",
           "Work out the DP range for a closed tank level transmitter with 4 m of liquid (density 900 kg/m3) and a 0.5 m tapping offset."],
    "s4": ["Build a simple 4-20 mA loop on a bench (24 V supply, transmitter or loop simulator, 250 ohm resistor) and measure current and voltage at 0, 50 and 100%.",
           "Draw a loop drawing for one transmitter: field device, junction box, multicore, marshalling and DCS input card."],
    "s5": ["Fill a 5-point calibration sheet (up and down) for a sample transmitter and work out the % span error and pass/fail at each point.",
           "Write a short calibration procedure for a pressure gauge using a dead-weight tester or pressure calibrator."],
    "s6": ["Simulate a first-order process with a PID controller in Python or a spreadsheet and show the effect of changing P, I and D.",
           "Write a short control narrative for a tank level loop with a high-level trip, including the valve fail-safe position."],
    "s7": ["Make a table of hazardous area zones and suitable protection types (Ex i, Ex d, Ex e) with an example device for each.",
           "Read a sample cause-and-effect chart and explain what happens when a high-pressure trip acts."],
    "s8": ["Make an instrument index for 10 instruments on a small process: tag, service, range, signal, location and type.",
           "Write a loop check sheet for one pressure loop: checks from the field to the DCS and the results to record."],
}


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


def ma(pct):
    return 4 + 16 * F(pct, 100)


def verify():
    checks = [
        150 - (-50) == 200, F(5, 1000) * 10 == F(5, 100), ma(50) == 12, -1 + F(10 - 4, 16) * 10 == F(275, 100),
        100 * (1 + F(385, 100000) * 100) == F(1385, 10), F(2500 + 1013, 1000) == F(3513, 1000), math.isclose(math.sqrt(0.25), 0.5),
        abs(1000 * 9.81 * 2 - 19620) < 1, F(120 * 45, 60) == 90, abs(800 * 9.81 * 3 - 23544) < 1,
        F(4, 1000) * 250 == 1 and F(20, 1000) * 250 == 5, F(12 - 4, 16) * 10 == 5, ma(F(150 * 100, 200)) == 16,
        F(24 - 12) / F(20, 1000) == 600, F(0 - 4, 16) * 100 == -25, [ma(p) for p in (0, 25, 50, 75, 100)] == [4, 8, 12, 16, 20],
        F(1224 - 1200, 100) / 16 * 100 == F(3, 2), F(4, 10) / 4 == F(1, 10), 10 * math.sqrt(4 / 1) == 20,
    ]
    bad = 0
    for n, c in enumerate(checks):
        if not c:
            bad += 1
            print("BAD number check", n)
    print("number checks:", len(checks) - bad, "OK of", len(checks))
    return bad


if __name__ == "__main__":
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(build_quiz(), indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS)
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
