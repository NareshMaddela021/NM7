#!/usr/bin/env python3
"""Automobile / Service Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/automobile-service-engineer.py            write both files
python3 scripts/paths/automobile-service-engineer.py --verify   also check every number question by running it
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



ROLE = "automobile-service-engineer"
TITLE = "Automobile / Service Engineer"


# ---------------------------------------------------------------- roadmap

NPTEL = web("NPTEL automobile and IC engine courses (free)", "https://nptel.ac.in/")
ASDC = web("ASDC (Automotive Skills Development Council)", "https://www.asdc.org.in/")
ARAI = web("ARAI (Automotive Research Association of India)", "https://www.araiindia.com/")
MORTH = web("Ministry of Road Transport and Highways", "https://morth.nic.in/")
PARIVAHAN = web("Parivahan Sewa (vehicle and PUC services)", "https://parivahan.gov.in/")
SIAM = web("SIAM (Society of Indian Automobile Manufacturers)", "https://www.siam.in/")

S = []
S.append(step(1, "Vehicle basics and workshop safety", "2 weeks",
    [("Core", ["Main systems of a vehicle", "Petrol and diesel engines: the four-stroke cycle", "Two-wheelers, cars and commercial vehicles", "Workshop safety and PPE",
               "Hand tools and the torque wrench", "Lifting and jacking safely", "Using the owner's and service manual"]),
     ("Advanced", ["Vehicle identification number (VIN)", "Engine specs: bore, stroke, cc and compression ratio", "Fluids and their specifications",
                   "Disposing of used oil and batteries", "Roles in a dealership workshop"])],
    tips(["Always look up the torque value and sequence in the service manual; never tighten 'by feel'.", "Put axle stands under a lifted car before you go under it."],
         ["Working under a vehicle held only by a jack.", "Mixing coolant or oil grades because 'it is all the same'."],
         ["Explaining the four-stroke cycle with a real engine in front of you", "A clean, labelled tool board in your bay"]),
    [NPTEL, ASDC, yt("Engineering Explained", "EngineeringExplained"), yt("Lesics", "Lesics")],
    note="Service engineers work in car and two-wheeler dealerships, commercial vehicle and tractor service networks, fleet operators and OEM field service teams."))
S.append(step(2, "Engine systems", "3 weeks",
    [("Core", ["Engine parts: block, head, piston and crankshaft", "Valve train and timing belt or chain", "Lubrication and engine oil grades", "Cooling system",
               "Fuel injection: MPFI and common rail diesel (CRDI)", "Ignition system", "Air intake and turbocharger"]),
     ("Advanced", ["Compression and leak-down tests", "Engine overhaul basics", "Variable valve timing", "Diagnosing engine noises", "Oil consumption complaints"])],
    tips(["Learn what each sound means: a tick, a knock and a whine come from different places.", "Replace timing belts at the interval in the manual, not when they break."],
         ["Opening a hot radiator cap.", "Topping up oil without finding why the level dropped."],
         ["Finding a weak cylinder with a compression test", "Explaining a 5W-30 oil grade to a customer"]),
    [NPTEL, yt("Engineering Explained", "EngineeringExplained"), yt("ChrisFix", "chrisfix"), yt("Engineering Funda", "EngineeringFunda", "Hindi")]))
S.append(step(3, "Transmission, brakes, steering and suspension", "3 weeks",
    [("Core", ["Clutch and manual gearbox", "Automatic transmissions: AT, AMT, CVT and DCT", "Differential and drive shafts", "Brakes: disc, drum and hydraulics",
               "Steering and electric power steering", "Suspension and shock absorbers", "Tyres, wheel balancing and alignment"]),
     ("Advanced", ["ABS and ESP", "Brake fluid and bleeding", "Tyre size codes", "Noise, vibration and harshness (NVH) complaints", "Four-wheel drive systems"])],
    tips(["Road test before and after any brake, steering or suspension job.", "Measure disc thickness and pad wear; write the numbers on the job card."],
         ["Reusing brake fluid or leaving air in the lines.", "Aligning wheels without checking worn suspension parts first."],
         ["Curing a steering pull with alignment and tyre rotation", "Telling a clutch slip from a gearbox fault"]),
    [NPTEL, yt("Engineering Explained", "EngineeringExplained"), yt("Lesics", "Lesics"), yt("ChrisFix", "chrisfix")],
    milestone="Service Technician, Workshop Trainee"))
S.append(step(4, "Auto electricals and electronics", "3 weeks",
    [("Core", ["Battery testing and care", "Starting and charging systems", "Using a multimeter", "Reading wiring diagrams", "Fuses, relays and earth points",
               "Sensors and actuators", "ECU basics"]),
     ("Advanced", ["CAN bus basics", "Lighting and body electricals", "Parasitic battery drain", "Immobiliser and infotainment", "Air conditioning system"])],
    tips(["Check battery voltage and earth connections before you suspect any expensive part.", "Follow the wiring diagram wire by wire; do not guess colours."],
         ["Replacing a blown fuse with a higher rating.", "Disconnecting the battery with the ignition on."],
         ["Finding a parasitic drain with a multimeter", "Tracing a fault to a single corroded earth point"]),
    [NPTEL, yt("The Engineering Mindset", "EngineeringMindset"), yt("Engineering Explained", "EngineeringExplained"), ASDC]))
S.append(step(5, "Diagnostics, OBD and emissions", "3 weeks",
    [("Core", ["OBD-II and diagnostic trouble codes", "Scan tool: live data and freeze frame", "A systematic diagnosis method", "Check engine light (MIL)", "Fuel trims",
               "Oxygen sensor readings", "Emission tests and the PUC certificate"]),
     ("Advanced", ["BS-VI as a concept: catalytic converter, DPF, SCR and AdBlue", "EGR system", "Intermittent faults", "Oscilloscope basics", "OEM diagnostic tools"])],
    tips(["A trouble code points to a circuit or a symptom, not always to the part: test before you replace.", "Save the freeze frame data before clearing any code."],
         ["Clearing codes to make the light go off without fixing the cause.", "Replacing parts one by one until the fault goes away at the customer's cost."],
         ["Fixing a lean code by finding a small vacuum leak", "Reading live data to prove a sensor is fine"]),
    [PARIVAHAN, MORTH, ARAI, yt("Engineering Explained", "EngineeringExplained"), yt("ChrisFix", "chrisfix")],
    note="India moved to BS-VI emission norms from April 2020. Learn what each emission part does; details of the latest rules can change, so check the OEM service manual."))
S.append(step(6, "Periodic service and repair process", "2 weeks",
    [("Core", ["Periodic maintenance schedule", "Job card", "Pre-delivery inspection (PDI)", "Oil and filter change", "Brake and clutch service",
               "Final quality check before delivery", "Road test"]),
     ("Advanced", ["Warranty claims and parts return", "Standard labour times", "Repeat repair analysis", "Accident repair and insurance survey basics",
                   "Calibrating workshop tools"])],
    tips(["Write the customer's complaint in their own words on the job card.", "Keep old parts for the customer to see unless they say otherwise."],
         ["Doing extra work without the customer's approval.", "Delivering a vehicle without a final check and road test."],
         ["A job card a warranty auditor accepts with no questions", "Zero repeat repairs for a month"]),
    [ASDC, SIAM, yt("ChrisFix", "chrisfix"), yt("Engineering Explained", "EngineeringExplained")],
    milestone="Service Engineer, Service Advisor"))
S.append(step(7, "EV and hybrid basics", "2 weeks",
    [("Core", ["EV parts: battery, motor, controller and BMS", "High-voltage safety", "Charging types: AC and DC", "Battery state of charge and state of health",
               "Regenerative braking", "Hybrid types", "How EV service differs"]),
     ("Advanced", ["Battery thermal management", "Insulation testing", "EV diagnostic codes", "Two- and three-wheeler EVs in India", "Battery swapping"])],
    tips(["Only work on high-voltage parts after OEM training, with insulated gloves and the service disconnect removed.", "Learn the orange cables: they mean high voltage."],
         ["Touching orange high-voltage cables without isolation.", "Assuming an EV needs no service at all."],
         ["Explaining range loss in winter or with AC to a customer", "Reading battery health from the diagnostic tool"]),
    [NPTEL, web("e-AMRIT (NITI Aayog EV portal)", "https://e-amrit.niti.gov.in/"), yt("Engineering Explained", "EngineeringExplained"), yt("The Engineering Mindset", "EngineeringMindset")]))
S.append(step(8, "Customers and workshop management", "2 weeks",
    [("Core", ["The service advisor's role", "Explaining repairs to customers", "Estimates and approvals", "Workshop KPIs: throughput and comeback rate",
               "Parts ordering and stock", "Dealer management system (DMS)", "Customer follow-up calls"]),
     ("Advanced", ["Bay planning and technician loading", "Extended warranty and AMC", "Handling complaints", "Field service for commercial vehicles", "Leading a workshop team"])],
    tips(["Give the customer a clear estimate and a time, and call before either changes.", "Explain the repair in plain words, with the old part in hand."],
         ["Promising a delivery time before checking parts availability.", "Using technical words to confuse a customer."],
         ["A customer who asks for you by name next time", "Raising bay utilisation with better planning"]),
    [ASDC, SIAM, yt("Engineering Explained", "EngineeringExplained"), yt("Lesics", "Lesics")]))

PROJECTS = [
    {"id": "s9-full-periodic-service-record", "title": "Full periodic service record",
     "brief": "Do (or assist with) a periodic service on a two-wheeler or car and record it: job card, checklist, measurements, parts used, torque values and photos."},
    {"id": "s9-obd-diagnosis-case", "title": "OBD diagnosis case",
     "brief": "Read codes and live data with a low-cost OBD scanner on a friend's car, write what each value means and your diagnosis steps for one fault or a healthy report."},
    {"id": "s9-wiring-fault-tracing", "title": "Wiring fault tracing",
     "brief": "Pick a lighting or horn circuit, draw its wiring diagram, make voltage-drop measurements and write how you would trace an open or short."},
    {"id": "s9-workshop-kpi-tracker", "title": "Workshop KPI tracker",
     "brief": "Build an Excel tracker for a made-up workshop: vehicles in, labour hours sold, comebacks, parts delays and customer ratings, with three actions."},
]
S.append({"n": 9, "title": "Projects", "time": "3 weeks", "milestone": "Service Engineer (fresher)",
          "note": "A project ticks only when you add its file link and a short video or photos link.", "demoLabel": "Video or photos link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Get the vehicle owner's permission and take clear photos of each step.", "Write the measured numbers, not just 'checked OK'."],
                       ["Working on brakes or high-voltage parts without supervision.", "Sharing the owner's number plate or personal details."],
                       ["A short video explaining one repair", "A job card that a service manager would sign"]),
          "resources": [ASDC, NPTEL], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Complaint -> Verify -> Test -> Root cause -> Repair -> Confirm",
          "groups": groups(10, [("Rounds", ["Aptitude and technical written test", "Engine and vehicle systems questions", "Diagnosis scenario round",
                                            "Practical or trade test in a workshop", "Customer handling role-play", "Explaining your own projects", "HR round"])]),
          "tips": tips(["Practise explaining a diagnosis with the framework, out loud, in under two minutes.", "Revise the four-stroke cycle, brakes, battery tests and common OBD codes."],
                       ["Saying you would 'change the part and see' as your first step.", "Claiming EV repair skills without any training."],
                       ["Talking through a real fault you found", "Showing a job card or project photos"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Check, diagnose and fix cars, bikes and commercial vehicles: engines, transmission, brakes, electricals, OBD diagnostics and BS-VI emission parts, periodic service, EV basics and customer handling. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Find the cause, fix it once.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech, diploma or ITI in automobile or mechanical, or a final-year student", "time": "4-5 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a technician or trainee in a workshop", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already diagnoses and repairs vehicles or leads a bay", "time": "6 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Service Trainee, Workshop Engineer, Service Advisor, Warranty Executive and Field Service Engineer roles. Car and two-wheeler dealerships, commercial vehicle and tractor service networks, EV makers and fleet operators hire freshers in most cities.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Work safely in a workshop with the right tools", "Explain and check engine and driveline systems", "Test batteries, circuits and sensors",
               "Diagnose faults with OBD data", "Run periodic service with a clean job card", "Explain repairs and estimates to customers"],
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
QS["s1"] = ("avsbase", [
    Q("e", "In a four-stroke engine, the strokes in order are...", "Intake, compression, power, exhaust", ["Compression, intake, exhaust, power", "Power, intake, exhaust, compression",
      "Intake, power, compression, exhaust"], "One power stroke every two crankshaft turns."),
    Q("e", "A diesel engine ignites its fuel by...", "Heat from high compression", ["A spark plug in each cylinder", "A glow from the exhaust pipe", "A flame from the fuel pump"],
      "Air is compressed until it is hot enough to ignite injected diesel."),
    Q("e", "Before working under a car raised on a jack, you must...", "Put axle stands under it", ["Keep the engine running", "Open all the doors", "Release the handbrake and put it in neutral"],
      "Jacks can slip; stands hold the load."),
    Q("e", "A torque wrench is used to...", "Tighten bolts to a set value", ["Measure tyre pressure", "Remove rusted nuts fast without any heat", "Check battery voltage"],
      "Under or over-tightening both cause failures."),
    Q("m", "A VIN (vehicle identification number) has how many characters?", "17", ["10", "12", "21"], "A standard VIN has 17 characters."),
    Q("m", "Used engine oil from the workshop should be...", "Stored and given to an authorised recycler", ["Poured into the drain with water", "Burnt in an open drum behind the workshop at night",
      "Mixed with fresh oil and reused"], "Used oil is hazardous waste and must be disposed of properly."),
    Q("m", "Bore is 75 mm, stroke 90 mm, 4 cylinders. About what is the engine displacement?", "About 1,590 cc", ["About 398 cc", "About 2,120 cc", "About 1,060 cc"],
      "pi / 4 x 7.5 squared x 9 x 4 = 1,590 cm3.", chk="pi / 4 * F(75, 10) ** 2 * 9 * 4"),
    Q("m", "Swept volume per cylinder is 400 cc and clearance volume 40 cc. What is the compression ratio?", "11:1", ["10:1", "9:1", "12:1"],
      "(400 + 40) / 40 = 11.", chk="F(400 + 40, 40)"),
    Q("h", "A wheel nut needs 110 N m. Your torque wrench handle is 0.5 m long. About what force at the end of the handle gives this torque?", "220 N", ["55 N", "110 N", "440 N"],
      "Force = torque / length = 110 / 0.5.", chk="F(110) / F(1, 2)"),
    Q("h", "The service manual gives a tightening sequence for cylinder head bolts. Why?", "So the head clamps evenly and does not warp",
      ["So the bolts are easier to remove later", "So the job takes less time", "So fewer bolts are needed and the gasket can be reused"], "Uneven clamping can warp the head and blow the gasket."),
])
QS["s2"] = ("avseng", [
    Q("e", "The radiator and coolant mainly...", "Carry engine heat away", ["Clean the engine oil", "Charge the battery", "Supply fuel to the injectors"],
      "The coolant takes heat from the engine to the radiator."),
    Q("e", "In an engine oil grade like 5W-30, the '5W' describes...", "How the oil flows when cold", ["The oil's price band", "The oil change interval", "How much oil the engine takes"],
      "W is for winter: a lower number flows better when cold."),
    Q("e", "A turbocharger is driven by...", "Exhaust gases", ["The timing belt", "The alternator", "The fuel pump"], "Exhaust spins a turbine that drives the compressor."),
    Q("e", "If a timing belt breaks on an interference engine...", "Valves can hit the pistons", ["The horn stops working", "The battery drains", "Only the AC and the music system stop working"],
      "That is why the replacement interval matters."),
    Q("m", "A compression test shows 165, 160, 110 and 162 psi. What does it suggest?", "Cylinder 3 is losing compression", ["All cylinders are healthy",
      "The battery is weak and cranks the engine too slowly", "The fuel tank is nearly empty"], "One cylinder far below the others points to valves, rings or the gasket."),
    Q("m", "White smoke with a sweet smell and falling coolant level suggests...", "Coolant burning, possibly a head gasket leak",
      ["A rich fuel mixture", "Worn piston rings burning oil", "A blocked air filter starving the engine of air"], "Coolant in the chamber makes white, sweet-smelling exhaust."),
    Q("m", "Common rail diesel (CRDI) systems are known for...", "Very high injection pressure controlled by the ECU", ["Carburettors on each cylinder",
      "Spark plugs that fire the fuel at very high voltage", "Fuel fed by gravity only"], "High pressure and electronic control give fine atomisation."),
    Q("m", "Blue smoke from the exhaust usually means...", "Oil is being burnt", ["Too much coolant", "Normal water vapour", "A loose fuel cap"],
      "Worn rings, valve seals or a turbo seal can let oil in."),
    Q("h", "An engine has 4 litres of oil. A customer says it needs 1 litre top-up every 1,000 km. About how much oil per 100 km is that?", "100 ml",
      ["10 ml", "250 ml", "1,000 ml"], "1,000 ml / 1,000 km x 100 km = 100 ml.", chk="F(1000, 1000) * 100"),
    Q("h", "In a leak-down test, air escapes from the radiator filler neck. Where is the leak most likely?", "Head gasket or cracked head",
      ["Intake valve", "Exhaust valve", "Worn piston rings on one cylinder"], "Air into the cooling system means the chamber is leaking into a water jacket."),
])
QS["s3"] = ("avsdrive", [
    Q("e", "The clutch in a manual car...", "Connects and disconnects the engine from the gearbox", ["Stops the wheels", "Steers the front wheels", "Charges the battery when the car is moving downhill"],
      "Pressing the pedal disconnects the drive."),
    Q("e", "An AMT is...", "A manual gearbox with automated clutch and shifting", ["A gearbox with no gears", "A brake type", "A type of tyre made for rough Indian roads in the rainy season"],
      "Automated manual transmissions are common in Indian small cars."),
    Q("e", "The differential lets...", "The wheels on one axle turn at different speeds", ["The engine run at idle", "The car brake harder", "The steering wheel return to the centre after a turn"],
      "The outer wheel travels farther in a turn."),
    Q("e", "ABS helps by...", "Stopping the wheels from locking under hard braking", ["Making the car go faster when you press the brake pedal", "Saving fuel at idle", "Cooling the brake fluid during long downhill drives in the hills"],
      "Steering control stays possible while braking hard."),
    Q("m", "A spongy brake pedal most often means...", "Air in the brake lines", ["New brake pads", "Too much tyre pressure", "A strong battery"],
      "Air compresses; fluid does not. Bleed the system."),
    Q("m", "The car pulls to one side and the front tyres wear on the outer edges. What do you check?", "Wheel alignment and suspension parts",
      ["Engine oil level", "Battery terminals", "Fuel injector timing and the throttle body condition"], "Uneven tyre wear and pull point to alignment."),
    Q("m", "In the tyre size 195/55 R16, what is the sidewall height?", "About 107 mm", ["About 55 mm", "About 195 mm", "About 160 mm"],
      "55% of 195 mm = 107.25 mm.", chk="195 * F(55, 100)"),
    Q("m", "Brake fluid is changed at intervals because it...", "Absorbs moisture, which lowers its boiling point", ["Gets thicker in summer",
      "Evaporates within weeks", "Changes colour after a few months but works the same"], "Wet fluid can boil under hard braking."),
    Q("h", "First gear ratio is 3.5:1 and the final drive is 4.1:1. What is the overall ratio in first gear?", "14.35:1", ["7.6:1", "0.85:1", "12.25:1"],
      "3.5 x 4.1 = 14.35.", chk="F(35, 10) * F(41, 10)"),
    Q("h", "What is the overall diameter of a 195/55 R16 tyre?", "About 621 mm", ["About 513 mm", "About 406 mm", "About 728 mm"],
      "16 x 25.4 = 406.4 mm rim + 2 x 107.25 mm sidewall = 620.9 mm.", chk="16 * F(254, 10) + 2 * 195 * F(55, 100)"),
])
QS["s4"] = ("avselec", [
    Q("e", "A fully charged 12 V lead-acid battery at rest reads about...", "12.6 V", ["10.5 V", "14.4 V", "9.0 V"], "Around 12.6 V at rest; about 14 V with the engine running."),
    Q("e", "The alternator...", "Charges the battery while the engine runs", ["Starts the engine", "Stores fuel", "Controls the brakes and the ABS pump when you stop"], "The starter cranks; the alternator charges."),
    Q("e", "To measure current with a multimeter, it must be connected...", "In series with the circuit", ["In parallel with the battery", "Across the fuse holder only",
      "Between the two battery posts"], "Current must flow through the meter."),
    Q("e", "A relay lets...", "A small current switch a large current", ["The battery charge faster", "The fuse carry more current", "The ECU run without power"],
      "Horns, fans and headlamps often use relays."),
    Q("m", "A 12 V bulb draws 4 A. What is its resistance when lit?", "3 ohms", ["48 ohms", "0.33 ohms", "16 ohms"], "R = V / I = 12 / 4.", chk="F(12, 4)"),
    Q("m", "A 60 W headlamp bulb on a 12 V system draws...", "5 A", ["720 A", "0.2 A", "48 A"], "I = P / V = 60 / 12.", chk="F(60, 12)"),
    Q("m", "With the engine running, the battery reads 12.1 V. What is most likely?", "The charging system is not charging", ["The battery is overcharging",
      "The engine oil is low", "The fuel pump is weak"], "Expect around 13.8 to 14.5 V when charging."),
    Q("m", "A fuse keeps blowing as soon as a circuit is switched on. The likely cause is...", "A short to earth in that circuit", ["A weak battery that cannot hold its full charge overnight",
      "A loose wheel nut", "Low engine coolant"], "Find the short; never fit a bigger fuse."),
    Q("h", "A car has a 50 mA parasitic drain. How many amp-hours does it use in 30 days?", "36 Ah", ["1.5 Ah", "15 Ah", "360 Ah"],
      "0.05 A x 24 x 30 = 36 Ah.", chk="F(5, 100) * 24 * 30"),
    Q("h", "On a starter motor circuit, you measure a 1.2 V drop across the battery earth cable while cranking. What does it suggest?", "A poor earth connection",
      ["A healthy circuit", "An overcharged battery", "A blown headlamp fuse"], "A good cable drops only a small fraction of a volt while cranking."),
])
QS["s5"] = ("avsobd", [
    Q("e", "When the check engine light (MIL) is on, the ECU has...", "Stored a fault related to emissions or the engine", ["Finished the service interval",
      "Locked the doors", "Switched off the fuel pump to protect the engine from damage"], "Read the code with a scan tool."),
    Q("e", "In an OBD-II code like P0300, the letter P stands for...", "Powertrain", ["Pressure", "Parking", "Primary"], "P = powertrain, B = body, C = chassis, U = network."),
    Q("e", "Freeze frame data shows...", "Sensor values at the moment the fault was stored", ["The car's service history", "The owner's address, phone number and insurance details", "The tyre pressures only"],
      "It helps you recreate the conditions."),
    Q("e", "A PUC certificate in India shows that...", "The vehicle's emissions were tested within limits", ["The insurance is paid", "The road tax is paid",
      "The vehicle has a valid licence plate"], "PUC = pollution under control."),
    Q("m", "Code P0171 (system too lean, bank 1) is often caused by...", "An unmetered air leak, such as a vacuum leak", ["A blocked exhaust tailpipe tip",
      "A worn clutch plate slipping under load on hills", "Low tyre pressure"], "Extra air the sensor did not measure makes the mixture lean."),
    Q("m", "Long-term fuel trim is +18% at idle and near 0% at higher speed. What does that point to?", "A vacuum leak", ["A weak fuel pump", "A clogged catalytic converter",
      "A faulty speedometer"], "A leak matters most at idle when airflow is low."),
    Q("m", "Code P0420 refers to...", "Catalyst efficiency below threshold", ["A random misfire", "Low battery voltage", "A brake light fault"],
      "The downstream oxygen sensor shows the catalyst is not working well."),
    Q("m", "What is the right order after reading a fault code?", "Check freeze frame, test the circuit, then repair", ["Clear it and return the car",
      "Replace the named sensor at once", "Ask the customer to ignore it unless the car stops running"], "Codes point to where to test, not what to buy."),
    Q("h", "In BS-VI diesel vehicles, AdBlue is used by which system?", "SCR, to cut NOx", ["DPF, to burn soot", "EGR, to cool the intake", "The turbo, to add boost"],
      "AdBlue (a urea solution) reacts in the SCR catalyst to turn NOx into nitrogen and water."),
    Q("h", "A diesel car used only for short city trips shows a DPF warning. What is a likely cause?", "The DPF could not regenerate on short trips",
      ["The AdBlue tank is overfilled", "The tyres are worn", "The horn relay failed and drained the battery overnight"], "Regeneration needs sustained exhaust heat."),
])
QS["s6"] = ("avsserv", [
    Q("e", "A job card records...", "The complaint, the work done, the parts used and approvals", ["Only the bill amount", "The technician's salary, incentive and the hours worked this month", "The showroom's sales targets"],
      "It is the legal and warranty record of the job."),
    Q("e", "PDI (pre-delivery inspection) is done...", "Before a new vehicle is handed over", ["After 50,000 km", "Only for accident cars", "When the warranty ends"],
      "It catches transport damage and missing items."),
    Q("e", "During an oil change, what else is normally replaced?", "The oil filter", ["The timing belt", "The clutch plate", "The battery"], "A new filter keeps the new oil clean."),
    Q("e", "Before delivery after a brake job, you should...", "Road test and check the pedal feel", ["Only wash the car", "Remove the brake fluid cap", "Disconnect the ABS fuse"],
      "Confirm the brakes work before the customer drives."),
    Q("m", "During a service you find worn brake pads that were not on the estimate. What should you do?", "Call the customer, explain and get approval",
      ["Replace them and add to the bill", "Leave them, since they were not on the estimate given earlier", "Tell the customer after delivery"], "No extra work without approval."),
    Q("m", "A labour job is rated 2.5 hours at ₹800 per hour. What is the labour charge before tax?", "₹2,000", ["₹320", "₹1,600", "₹2,500"],
      "2.5 x 800 = ₹2,000.", chk="F(5, 2) * 800"),
    Q("m", "A customer returns with the same complaint 3 days after a repair. This is counted as...", "A comeback (repeat repair)", ["A new sale", "A pre-delivery inspection",
      "A periodic service"], "Comebacks show diagnosis or workmanship gaps."),
    Q("m", "For a warranty claim, the OEM usually needs...", "The job card, the failed part and diagnostic evidence", ["Only the customer's phone number",
      "A photo of the showroom", "The technician's attendance and the workshop's monthly sales report"], "Claims are checked against evidence."),
    Q("h", "A workshop did 400 jobs last month; 12 came back for the same fault. What is the comeback rate?", "3%", ["12%", "0.3%", "33%"],
      "12 / 400 = 3%.", chk="F(12, 400) * 100"),
    Q("h", "A technician clocked 160 hours and billed 136 standard labour hours. What is the efficiency?", "85%", ["118%", "15%", "76%"],
      "136 / 160 = 85%.", chk="F(136, 160) * 100"),
])
QS["s7"] = ("avsev", [
    Q("e", "The BMS in an electric vehicle...", "Monitors and protects the battery cells", ["Controls the wipers", "Pumps the fuel", "Adjusts the seats, mirrors and steering for each driver"],
      "It watches cell voltages, temperatures and current."),
    Q("e", "High-voltage cables in most EVs are coloured...", "Orange", ["Green", "Blue", "White"], "Orange marks high voltage."),
    Q("e", "In an EV, regenerative braking...", "Uses the motor to charge the battery while slowing", ["Burns extra fuel to slow down", "Locks the wheels", "Turns off the motor controller so the car coasts freely"],
      "Kinetic energy goes back into the battery."),
    Q("e", "DC fast charging differs from AC charging because...", "DC power goes straight to the battery", ["It uses petrol", "It needs no cable", "It works only at night when electricity demand is low"],
      "The on-board charger converts AC; a DC charger bypasses it."),
    Q("m", "A 30 kWh battery charges from 20% to 80% on a 7.2 kW charger (ignore losses). How long?", "2.5 hours", ["4.2 hours", "3.3 hours", "1.5 hours"],
      "0.6 x 30 = 18 kWh; 18 / 7.2 = 2.5 hours.", chk="F(6, 10) * 30 / F(72, 10)"),
    Q("m", "An EV uses 150 Wh per km. With 24 kWh usable, what is the range?", "160 km", ["240 km", "120 km", "200 km"], "24,000 / 150 = 160 km.", chk="F(24000, 150)"),
    Q("m", "State of health (SOH) of a battery tells you...", "How much capacity it has left compared with new", ["How full it is right now",
      "How fast it can charge today at a public DC fast charger", "How much the battery costs"], "SOC is how full; SOH is how worn."),
    Q("m", "Before working on high-voltage parts, a trained technician must...", "Remove the service disconnect and confirm zero voltage", ["Only switch off the radio",
      "Keep the car in drive mode", "Just open the bonnet and wait a few minutes for the parts to cool"], "Isolate, wait and verify."),
    Q("h", "A customer's EV range drops a lot on highway trips at 110 km/h. Why?", "Air drag rises sharply with speed", ["Regenerative braking works better",
      "The battery gets bigger", "The tyres lose weight"], "Aerodynamic drag grows with the square of speed."),
    Q("h", "In a series hybrid...", "The engine only drives a generator; the motor drives the wheels", ["The engine alone drives the wheels",
      "There is no battery", "The electric motor runs on petrol through a small converter"], "In a parallel hybrid both can drive the wheels."),
])
QS["s8"] = ("avsmgmt", [
    Q("e", "A service advisor mainly...", "Takes the customer's complaint and keeps them updated", ["Repairs engines in the bay", "Paints cars", "Sells insurance and extended warranty plans to customers only"],
      "The advisor links the customer and the workshop."),
    Q("e", "A DMS (dealer management system) is used for...", "Job cards, parts, billing and customer records", ["Designing new cars", "Testing engines", "Training drivers and issuing licences for new car buyers"],
      "It runs the dealership's daily records."),
    Q("e", "When explaining a repair, a good advisor...", "Uses plain words and shows the old part", ["Uses as much jargon as possible", "Avoids giving any price until the car is fully repaired and washed",
      "Talks only to the technician"], "Customers trust what they can understand."),
    Q("e", "A follow-up call after delivery is made to...", "Check the customer is happy and the fault is fixed", ["Sell a new car at once", "Ask for a loan", "Collect old parts and ask the customer to pay the pending balance"],
      "It catches comebacks early."),
    Q("m", "A part will take 3 extra days. What should the advisor do?", "Tell the customer now with a new date and options", ["Wait until they call",
      "Fit a used part from another car quietly to save the time", "Close the job card"], "Early, honest updates keep trust."),
    Q("m", "A workshop has 8 bays, works 9 hours a day, and bays were busy 54 hours yesterday. What was bay utilisation?", "75%", ["67%", "54%", "85%"],
      "54 / (8 x 9) = 75%.", chk="F(54, 8 * 9) * 100"),
    Q("m", "An estimate is ₹8,000 and the final bill is ₹11,500 without any approval call. What went wrong?", "Extra work was done without approval",
      ["The parts were too cheap", "The customer paid early", "The car was washed"], "Any change to the estimate needs approval."),
    Q("m", "Which KPI tells you how many vehicles the workshop handles?", "Throughput (vehicles per day)", ["Fuel price", "Showroom footfall and test drives booked in the month", "Number of brochures"],
      "Throughput shows workshop capacity in use."),
    Q("h", "A fleet truck breaks down 300 km away. The field engineer should first...", "Get symptoms, codes and photos by phone to plan parts and tools",
      ["Drive out with no information", "Tell the driver to keep driving slowly to the nearest town workshop", "Close the call"], "Remote triage saves a wasted trip."),
    Q("h", "An angry customer says the car was returned dirty and late. Best response?", "Listen, apologise, fix it now and explain the delay honestly",
      ["Argue politely that the car was delivered on time as per the job card", "Blame the technician in front of them", "Offer nothing"], "Calm ownership turns complaints around."),
])
QS["s9"] = ("avsproj", [
    Q("e", "What makes a service project convincing?", "Measured values, photos and the steps you followed", ["A list of car brands you like", "Only the bill amount",
      "A copied service checklist from the internet with your name on it"], "Show what you checked and found."),
    Q("m", "Which line about a service project is strongest?", "Traced a P0171 code to a cracked intake hose; fuel trim fell from +17% to +2%",
      ["Did an OBD project", "Know car diagnostics", "Like working on cars and have done many repairs at home"], "Specific numbers make it believable."),
    Q("e", "What should you hide in project photos?", "The owner's number plate and personal details", ["The tools you used", "The measurements", "The old and new parts replaced during the job"],
      "Protect the owner's privacy."),
    Q("m", "How should you explain your diagnosis case in an interview?", "Complaint -> verify -> test -> root cause -> repair -> confirm",
      ["Read the code list aloud", "Show only the scanner brand", "Talk about the car's price, model and the features it comes with"], "A clear structure shows sound diagnosis."),
    Q("h", "The interviewer asks what you would do if your OBD scan showed no codes but the customer reports hesitation. Best answer?", "Check live data and fuel trims, road test and test likely parts",
      ["Tell the customer nothing is wrong", "Replace the spark plugs and injectors", "Clear the ECU memory and ask the customer to drive it for a week"], "No code does not mean no fault."),
])

TASKS = {
    "s1": ["Find the torque values, oil grade and capacities for one car or two-wheeler from its owner's or service manual and make a one-page spec sheet.",
           "List the safety steps for lifting a car on a jack and stands, and practise them under a trained person's supervision."],
    "s2": ["Watch (or assist) an oil and filter change and write each step with quantities and torque values.",
           "Make a table of 6 engine noises or smoke colours, their likely causes and the test you would do for each."],
    "s3": ["Measure tread depth and tyre pressures on 4 vehicles and write what each tyre's wear pattern tells you.",
           "Write the steps for bleeding brakes on a car with ABS, using a service manual or official training video."],
    "s4": ["Test a battery: resting voltage, cranking voltage and charging voltage, and write what each reading means.",
           "Draw the wiring diagram of a horn or headlamp circuit with fuse, relay and switch, and mark where you would measure."],
    "s5": ["Connect a low-cost OBD scanner to a car (with permission) and record live data at idle and 2,500 rpm with notes on each value.",
           "Make a table of 10 common OBD-II codes, their meaning and the first test for each."],
    "s6": ["Fill a sample job card for a 10,000 km periodic service with complaint, checks, parts, labour and road test notes.",
           "Write a PDI checklist for a new two-wheeler with at least 25 checks."],
    "s7": ["Compare two EVs sold in India (a scooter and a car): battery size, range, charging time and service interval, from official brochures.",
           "Write a high-voltage safety checklist a technician should follow before working on an EV."],
    "s8": ["Role-play a customer call explaining an extra repair and its cost; write the script and what you would improve.",
           "Build a workshop KPI sheet with daily vehicles in, labour hours, comebacks and customer ratings for a made-up month."],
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
