#!/usr/bin/env python3
"""PLC / SCADA Engineer: writes the roadmap and quiz JSON, and checks every number and code question.

python3 scripts/paths/plc-scada-engineer.py        write both files, then verify (exit 1 on a wrong answer)
python3 scripts/paths/plc-scada-engineer.py -v     also print every checked question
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


ROLE = "plc-scada-engineer"
TITLE = "PLC / SCADA Engineer"

# ---------------------------------------------------------------- roadmap

NPTEL = web("NPTEL: free industrial automation and control courses", "https://nptel.ac.in/courses")
TIA = web("Siemens TIA Portal", "https://www.siemens.com/tia-portal")
SITRAIN = web("Siemens SITRAIN India (training)", "https://www.siemens.com/in/en/products/services/digital-enterprise-services/training-services.html")
ROK = web("Rockwell Automation Literature Library", "https://literature.rockwellautomation.com/")
PLCOPEN = web("PLCopen (IEC 61131-3)", "https://plcopen.org/")
CODESYS = web("CODESYS (free IEC 61131-3 IDE)", "https://www.codesys.com/")
OPENPLC = web("OpenPLC (free, open-source PLC)", "https://autonomylogic.com/")
MODBUS = web("Modbus Organization: specifications", "https://www.modbus.org/")
OPC = web("OPC Foundation (OPC UA)", "https://opcfoundation.org/")
IU = web("Inductive University (free Ignition SCADA training)", "https://inductiveuniversity.com/")
ISA = web("ISA (International Society of Automation)", "https://www.isa.org/")
REALPARS = yt("RealPars", "RealPars")
EM = yt("The Engineering Mindset", "EngineeringMindset")
EFUNDA = yt("Engineering Funda", "EngineeringFunda", "Hindi")
EKEEDA = yt("Ekeeda", "Ekeeda", "Hindi")
NPTELYT = yt("NPTEL", "nptelhrd")

S = []
S.append(step(1, "Electrical and instrumentation basics for automation", "3 weeks",
    [("Core", ["24 V DC control circuits", "Relays, contactors and overloads", "Push buttons, selector switches and lamps", "NO and NC contacts",
               "Proximity, photoelectric and limit switches", "4-20 mA transmitters", "Reading electrical control drawings"]),
     ("Advanced", ["PNP and NPN sensors", "Pressure, level, flow and temperature measurement", "RTDs and thermocouples", "Solenoid valves and actuators",
                   "Panel wiring practice and ferruling"])],
    tips(["Wire a DOL starter with start/stop and a lamp on a trainer board before touching a PLC.", "Learn to read a control drawing: every wire number, terminal and device tag."],
         ["Mixing up PNP and NPN sensors with the input card type.", "Working inside live panels without isolation and a supervisor."],
         ["Finding a wiring fault with a multimeter in minutes", "Explaining why 4 mA is the live zero"]),
    [NPTEL, REALPARS, EM, EFUNDA],
    note="PLC and SCADA engineers in India work at system integrators, OEM machine builders, panel shops, and plants in automotive, pharma, FMCG, cement, steel, water boards and power utilities."))
S.append(step(2, "PLC hardware and IO", "2-3 weeks",
    [("Core", ["What a PLC is", "CPU, power supply and racks", "Digital inputs and outputs", "Analog inputs and outputs", "The scan cycle",
               "Relay and transistor outputs", "Addressing and IO lists"]),
     ("Advanced", ["Sinking and sourcing IO", "Remote IO", "High-speed counters", "Memory, retentive data and backups", "Choosing a PLC for a job"])],
    tips(["Make an IO list (tag, address, description, signal type) before writing any logic.", "Install a free simulator so you can practise without hardware."],
         ["Driving a big contactor coil straight from a small transistor output.", "Ignoring scan time when inputs are very short pulses."],
         ["An IO list a panel builder can wire from", "Choosing modules and spares for a 60-IO machine"]),
    [TIA, ROK, OPENPLC, REALPARS, EKEEDA]))
S.append(step(3, "Ladder logic programming", "4 weeks",
    [("Core", ["Contacts and coils", "Series (AND) and parallel (OR) logic", "Start-stop seal-in circuit", "Set and reset (latch and unlatch)",
               "On-delay and off-delay timers", "Up and down counters", "Compare and move instructions"]),
     ("Advanced", ["Edge detection (one-shots)", "Forward-reverse interlocks", "Star-delta starter logic", "Sequencers and state logic",
                   "Fault and alarm logic"])],
    tips(["Write each rung's purpose as a comment before you write the rung.", "Test every rung in a simulator with all input combinations."],
         ["Using the same output coil in two rungs.", "Putting safety stops only in software."],
         ["A traffic-light or conveyor program that never misbehaves", "Explaining a rung to an operator in plain words"]),
    [OPENPLC, CODESYS, ROK, REALPARS, EFUNDA],
    milestone="PLC Programmer (trainee), Automation Engineer Trainee"))
S.append(step(4, "IEC 61131-3 and structured programming", "3 weeks",
    [("Core", ["The five IEC 61131-3 languages", "Data types and tags", "Function Block Diagram (FBD)", "Structured Text (ST) basics",
               "Sequential Function Chart (SFC)", "Functions and function blocks", "Program organisation units"]),
     ("Advanced", ["Reusable motor and valve blocks", "Arrays and user-defined types", "Loops and conditions in ST", "Naming standards and comments",
                   "Version control for PLC projects"])],
    tips(["Build one motor block and reuse it for every motor in the project.", "Use SFC or a clear state machine for any sequence with more than 4 steps."],
         ["One huge routine with no structure.", "Copy-pasting logic for each motor instead of using block instances."],
         ["A library block other engineers can reuse", "A sequence that restarts cleanly after a stop"]),
    [PLCOPEN, CODESYS, TIA, REALPARS]))
S.append(step(5, "Analog control, PID and drives", "3 weeks",
    [("Core", ["Scaling analog signals", "Open and closed loop control", "PID: proportional, integral, derivative", "Tuning a loop", "VFD basics and wiring",
               "Controlling a VFD from a PLC", "Alarms on analog values"]),
     ("Advanced", ["Integral windup and anti-windup", "Cascade and ratio control", "Servo and motion basics", "Encoder feedback", "Soft starters"])],
    tips(["Tune loops on a simulated tank first, then on the real process with the operator present.", "Always scale in engineering units and show them on the HMI."],
         ["Changing PID gains on a running plant without notes.", "Ignoring sensor faults (below 3.8 mA or above 20.5 mA) in the logic."],
         ["A tuned level loop with a trend to prove it", "Running a VFD over Modbus or Profinet from your PLC"]),
    [NPTEL, ISA, REALPARS, EM]))
S.append(step(6, "Industrial networks and communication", "3 weeks",
    [("Core", ["RS-232 and RS-485", "Modbus RTU and Modbus TCP", "PROFINET and EtherNet/IP", "OPC UA", "IP addressing for plant networks",
               "Connecting PLC, HMI and drives", "Network diagnostics"]),
     ("Advanced", ["Profibus and fieldbus basics", "Industrial switches and VLANs", "MQTT and IIoT gateways", "Data formats: integers, floats and byte order",
                   "Redundant networks"])],
    tips(["Read a Modbus register map and build a test request with a free Modbus tool.", "Draw the network: every device, IP address and protocol."],
         ["Putting the plant network on the office network with no separation.", "Forgetting termination resistors on RS-485."],
         ["Decoding a float from two Modbus registers", "Finding a duplicate IP address on a machine network"]),
    [MODBUS, OPC, web("PROFIBUS and PROFINET International", "https://www.profibus.com/"), REALPARS]))
S.append(step(7, "SCADA and HMI", "3-4 weeks",
    [("Core", ["What SCADA does", "HMI screens and navigation", "Tags and data sources", "Alarms and events", "Trends and historians",
               "Reports", "User logins and access levels"]),
     ("Advanced", ["Alarm management ideas (ISA-18.2)", "High-performance HMI ideas (ISA-101)", "RTUs and remote sites", "Redundant SCADA servers",
                   "SCADA in power, water and pipelines"])],
    tips(["Build a small SCADA project in a free trial (Ignition, WinCC or similar) connected to a simulator.", "Design screens for the operator's job, not to look pretty."],
         ["Hundreds of alarms nobody acts on.", "Bright animations everywhere so real problems do not stand out."],
         ["An alarm list where every alarm has a response", "A trend that shows why a batch failed"]),
    [IU, ISA, web("Siemens WinCC", "https://www.siemens.com/wincc"), REALPARS],
    milestone="SCADA Engineer (junior), Automation Engineer"))
S.append(step(8, "Commissioning, safety and cybersecurity", "3 weeks",
    [("Core", ["FAT and SAT", "IO and loop checks", "Commissioning steps", "Troubleshooting with online monitoring", "Program backups and change records",
               "Machine safety basics", "Emergency stop circuits"]),
     ("Advanced", ["Functional safety ideas (IEC 61508, IEC 61511)", "Safety PLCs and safety relays", "Industrial cybersecurity (IEC 62443 concepts)",
                   "Site documentation and handover", "Working at site: permits and shifts"])],
    tips(["Keep a commissioning log: every change, why, who approved it.", "Back up the program before and after every site visit."],
         ["Forcing IO and forgetting to remove the force.", "Leaving default passwords on PLCs and HMIs."],
         ["A clean SAT with a signed checklist", "Finding a fault from the PLC's online view in minutes"]),
    [ISA, web("IEC (International Electrotechnical Commission)", "https://www.iec.ch/"), REALPARS, EM],
    milestone="PLC / SCADA Engineer, Commissioning Engineer"))

S.append(projects_step([
    ("Traffic signal or conveyor controller", "A ladder program for a 4-way junction or a sorting conveyor with timers, counters, interlocks and fault alarms, tested in a simulator."),
    ("Tank level control with PID", "Simulated tank with a 4-20 mA level sensor, scaled values, a tuned PID loop driving a pump or valve, and alarms."),
    ("Bottle filling line with HMI", "Sequence (SFC or state machine) for conveyor, fill and cap stations, a counter, and an HMI screen with start, stop and alarms."),
    ("Mini SCADA with Modbus", "A SCADA or HMI project reading a PLC or Modbus simulator: overview screen, trends, alarm list and a shift report."),
], "3-4 weeks", "PLC / SCADA Engineer (fresher)",
    tips(["Make an IO list, a short functional description and comments for every project.", "Show the program running with a screen recording."],
         ["Projects with no fault handling.", "Unexplained copied code."],
         ["A 2-minute video of the HMI driving the simulation", "A test sheet showing every case you checked"]),
    [OPENPLC, IU]))
S.append(interview_step("Understand the process -> IO list -> Logic -> Faults and safety -> Test -> Explain",
    ["HR and self-introduction", "Electrical and instrumentation basics", "Ladder logic on paper", "PID, drives and networks",
     "SCADA and HMI questions", "Explaining your own projects"],
    tips(["Practise writing a start-stop, star-delta and forward-reverse rung on paper in 5 minutes each.", "Know the PLC brands your target company uses."],
         ["Saying you know a brand you have never opened.", "Forgetting safety in a logic answer."],
         ["Drawing a 4-20 mA loop and scaling it", "Explaining how you found a real fault"])))

road = {
    "id": ROLE, "title": TITLE,
    "line": "Automate machines and plants: control wiring and sensors, PLC hardware, ladder logic, IEC 61131-3, PID and drives, industrial networks, SCADA and HMI, and safe commissioning. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Logic that runs the plant, safely, every scan.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech or diploma in EEE, EIE, ECE or Mechatronics", "time": "4-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in maintenance, panel wiring or instrumentation", "time": "3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already programs PLCs on site", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Automation Engineer Trainee, Commissioning Engineer, Instrumentation Engineer, Maintenance Engineer and Field Service Engineer roles. System integrators and machine builders hire freshers who can show a working simulator project.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Read control drawings and wire sensors and starters", "Write ladder logic with timers, counters and interlocks",
               "Structure programs with IEC 61131-3 blocks, ST and SFC", "Scale analog signals and tune PID loops",
               "Connect PLCs, HMIs and drives over Modbus, PROFINET and OPC UA", "Build SCADA screens and commission systems safely"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("plcbasic", [
    Q("e", "Which signal is the most common standard for analog field transmitters?", "4-20 mA current loop", ["0-230 V AC mains signal", "50 Hz pulse train signal",
      "4-20 V AC voltage loop"], "Current signals are not affected by wire resistance over long runs."),
    Q("e", "A normally open (NO) contact is...", "Open at rest, closes when operated", ["Closed at rest, opens when operated", "Closed whatever the state",
      "Open only when power fails"], "NC is the opposite: closed at rest."),
    Q("e", "Which control voltage is most common for PLC inputs in Indian machine panels?", "24 V DC", ["230 V DC", "5 V AC", "415 V AC"],
      "24 V DC is safe to work near and suits sensors."),
    Q("e", "An inductive proximity sensor detects...", "Metal objects without touching them", ["Clear plastic film from far away", "Sound levels in a busy room",
      "The pH of a liquid in a tank"], "It senses metal through a changing magnetic field."),
    Q("m", "Why does the 4-20 mA signal use 4 mA, not 0 mA, as its zero?", "So a broken wire (0 mA) shows up as a fault", ["Because 0 mA damages most transmitters",
      "Because 4 mA is cheaper for makers to generate", "So the loop can run on 230 V AC power"], "A live zero lets the PLC tell a real zero from a cut wire."),
    Q("m", "Why is a contactor used rather than a small relay to start a motor?", "It is built to switch high motor currents", ["It works only on DC control voltages",
      "It needs no coil supply of any kind", "It measures and displays motor speed"], "Contactors have heavy contacts and arc chutes for power loads."),
    Q("m", "A 0-10 bar pressure transmitter gives 4-20 mA. It reads 12 mA. What is the pressure?", "5 bar", ["6 bar", "7.5 bar", "1.2 bar"],
      "(12 - 4) / 16 x 10 = 5 bar.", chk="F(12 - 4, 16) * 10"),
    Q("m", "A thermal overload relay in a starter protects...", "The motor from long over-current", ["The PLC from voltage spikes", "The operator from touch voltage",
      "The cable from rodents and damp"], "It trips when current stays too high long enough to overheat the motor."),
    Q("h", "A 0-150 C temperature transmitter (4-20 mA) reads 15.2 mA. What is the temperature?", "105 C", ["114 C", "95 C", "101 C"],
      "(15.2 - 4) / 16 x 150 = 105 C.", chk="(F(152, 10) - 4) / 16 * 150"),
    Q("h", "A PNP sensor switches +24 V to the PLC input. Which input card type does it need?", "Sinking input (current flows into the card)",
      ["Sourcing input (the card supplies the current)", "AC input rated for 230 V mains", "Analog 4-20 mA input card only"], "PNP sources current, so the input must sink it."),
])
QS["s2"] = ("plchw", [
    Q("e", "PLC stands for...", "Programmable logic controller", ["Power line carrier", "Process level computer", "Programmable load circuit breaker"],
      "A rugged computer that controls machines."),
    Q("e", "What is the usual order of a PLC scan?", "Read inputs, run the program, write outputs", ["Write outputs, read inputs, then stop",
      "Run the program only when an input changes", "Read the inputs once at power-on only"], "This repeats every few milliseconds."),
    Q("e", "A digital output module typically drives...", "Contactor coils, solenoid valves and lamps", ["Thermocouples connected directly to it",
      "4-20 mA transmitters as signal sources", "The plant's Ethernet switches and routers"], "Thermocouples and transmitters go to input modules."),
    Q("e", "Compared with relay outputs, transistor outputs...", "Switch faster and suit DC loads", ["Switch AC and DC equally well always",
      "Can carry far more current", "Need no power supply at all"], "Relays switch AC or DC but are slow and wear out."),
    Q("m", "A PLC has a 20 ms scan time. How many scans does it make per second?", "50", ["20", "200", "5"], "1000 ms / 20 ms = 50.", chk="F(1000, 20)"),
    Q("m", "A 12-bit analog input converts the signal into how many steps?", "4096", ["1024", "12", "65536"], "2 to the power 12 = 4096.", chk="2 ** 12"),
    Q("m", "Why add an interposing relay between a PLC output and a big load?", "The load needs more than the output can switch", ["The PLC output is not able to drive any coil",
      "It makes the program scan much faster", "It turns digital outputs into analog ones"], "The small relay protects the PLC output."),
    Q("m", "Retentive memory in a PLC keeps its value...", "Through a power off and on", ["Only during one scan", "Only while an input stays on",
      "Only until the next output update"], "Used for counters and totals that must survive power cuts."),
    Q("h", "What is the largest value a 16-bit signed integer (INT) can hold?", "32767", ["65535", "32768", "16383"], "2 to the power 15, minus 1.",
      chk="2 ** 15 - 1"),
    Q("h", "A sensor gives 5 ms pulses but the PLC scan is 20 ms. What is the best fix?", "Use a high-speed counter or interrupt input", ["Make the program longer to slow it down",
      "Use a 4-20 mA analog input instead", "Add a second normal input wired in parallel"], "Normal inputs are read once per scan and can miss short pulses."),
])
QS["s3"] = ("plcladder", [
    Q("e", "In ladder logic, the symbol -| |- is...", "A normally open contact", ["A normally closed contact", "An output coil", "A timer preset"],
      "Also called XIC (examine if closed) on Rockwell PLCs."),
    Q("e", "A start-stop seal-in rung keeps the motor running by...", "A motor contact in parallel with Start", ["A second Stop wired in parallel with Stop",
      "A timer that restarts every second", "The operator holding Start down"], "Once the coil is on, its own contact holds it on."),
    Q("e", "An on-delay timer (TON) output turns on...", "After the input stays on for the preset", ["As soon as the input turns off again", "Once per second for as long as power is on",
      "When a counter reaches its preset"], "If the input drops early, the timer resets."),
    Q("e", "Why is a Stop push button usually wired normally closed?", "A broken wire then stops the machine", ["NC buttons are much cheaper to buy",
      "The PLC cannot read NO push buttons", "It makes the Stop button light up red"], "This fails safe."),
    Q("m", "Rung: A (NO) in series with B (NC), that pair in parallel with C (NO), driving coil Y. A = 1, B = 1, C = 0. What is Y?", "Y = 0 (off)",
      ["Y = 1 (on)", "Y toggles every scan", "Y keeps its last value"], "Y = (A AND NOT B) OR C = (1 AND 0) OR 0 = 0.", chk="int((1 and not 1) or 0)"),
    Q("m", "A CTU counter has a preset of 10. When does its done bit turn on?", "When the count reaches 10", ["After the 9th pulse", "After 10 seconds",
      "When the input stays on for 10 scans"], "The done bit is on when count is greater than or equal to the preset."),
    Q("m", "A TON timer has a 5 s preset. Its input is on for 3 s, then off. What happens?", "It resets; the output never turns on", ["The output turns on for 2 s",
      "The output turns on after 5 s anyway", "It keeps 3 s and adds the next time"], "TON is not retentive; use a retentive timer to keep time."),
    Q("m", "An off-delay timer (TOF) output...", "Stays on for the preset after the input goes off", ["Turns on only after the preset time has passed",
      "Counts input pulses until it reaches the preset", "Goes off at exactly the same time as the input"], "Used for run-on fans and conveyors."),
    Q("h", "Rung: Run = (Start OR Run) AND NOT Stop AND NOT Overload. Start was pressed and released, Stop is not pressed, then Overload trips (1). What is Run?",
      "0, the motor stops", ["1, the seal-in holds it", "It toggles each scan", "1 until Stop is pressed"], "NOT Overload becomes 0, so the whole rung goes false.",
      chk="int((0 or 1) and not 0 and not 1)"),
    Q("h", "A rising-edge (one-shot) instruction gives...", "True for one scan when a signal goes 0 to 1", ["True for as long as the signal stays on",
      "True once every second while the signal is on", "True only when the signal goes from 1 to 0"], "Used so one button press counts once."),
])
QS["s4"] = ("plciec", [
    Q("e", "IEC 61131-3 is the standard for...", "PLC programming languages", ["Panel wiring colour codes", "Robot safety fence heights", "Ethernet cable categories"],
      "It also defines data types and program structure."),
    Q("e", "Which IEC 61131-3 language is text-based like Pascal?", "Structured Text (ST)", ["Ladder Diagram (LD)", "Function Block Diagram (FBD)",
      "Sequential Function Chart (SFC)"], "LD, FBD and SFC are graphical."),
    Q("e", "Sequential Function Chart (SFC) is best for...", "Step-by-step machine sequences", ["Wiring field sensors to cards", "Scaling analog values only",
      "Drawing panel layouts to scale"], "Steps, transitions and actions map neatly onto a cycle."),
    Q("e", "How does a function block differ from a function?", "A function block keeps memory between calls", ["A function block can never have any inputs",
      "A function always runs on its own task", "A function block works only in Ladder"], "Each instance of a block has its own stored data."),
    Q("m", "What is x after this Structured Text runs?", "10", ["4", "6", "15"], "It adds 1 + 2 + 3 + 4.", chk="sum(range(1, 5))",
      code="x := 0;\nFOR i := 1 TO 4 DO\n    x := x + i;\nEND_FOR;"),
    Q("m", "Level is 50 and Pump was TRUE before this scan. What is Pump after this ST code?", "Pump stays TRUE", ["Pump becomes FALSE", "Pump toggles every scan",
      "The code does not compile"], "Neither condition is true, so Pump keeps its value: this gives hysteresis.",
      code="IF Level > 80 THEN\n    Pump := TRUE;\nELSIF Level < 20 THEN\n    Pump := FALSE;\nEND_IF;"),
    Q("m", "Which data type suits a scaled temperature such as 72.5?", "REAL", ["BOOL", "INT", "TIME"], "REAL holds decimal (floating point) values."),
    Q("m", "In Structured Text, the assignment operator is...", ":=", ["==", "=>", "<-"], "= is used for comparison in ST."),
    Q("h", "a and b are INT, a := 7 and b := 2. What is a / b in Structured Text?", "3", ["3.5", "4", "1"], "Integer division drops the fraction.",
      chk="7 // 2"),
    Q("h", "Why create one function block instance per motor?", "Each motor keeps its own timers and faults", ["It brings the PLC scan time down to zero",
      "IEC 61131-3 forbids sharing any code", "Block instances need no memory at all"], "The same code, separate data for each motor."),
])
QS["s5"] = ("plcpid", [
    Q("e", "In PID, the P (proportional) term...", "Changes output in proportion to the error", ["Adds up all the past errors over time", "Reacts to how fast the error is changing",
      "Holds the output at a fixed value"], "I sums past error; D reacts to its rate of change."),
    Q("e", "Setpoint is 60 C and the measured value is 52 C. What is the error (SP - PV)?", "8 C", ["-8 C", "112 C", "52 C"], "60 - 52 = 8.", chk="60 - 52"),
    Q("e", "A PLC commonly sets a VFD's speed using...", "A 4-20 mA or 0-10 V signal, or a fieldbus", ["The motor's nameplate data alone", "A change in its 415 V supply voltage only",
      "Its emergency stop circuit wiring"], "Start, stop and faults can be wired or sent over the network."),
    Q("e", "Integral action in a PID loop removes...", "Steady offset error", ["Measurement noise", "The need for a sensor", "All overshoot"],
      "It keeps acting until the error is zero."),
    Q("m", "A P-only controller has Kp = 2 and 50% bias. The error is 5%. What is its output?", "60%", ["55%", "52%", "100%"], "Output = bias + Kp x error = 50 + 10.",
      chk="50 + 2 * 5"),
    Q("m", "An analog input reads 0 to 27648 counts over its range (as on Siemens S7). A 0-200 m3/h flow meter gives 13824. What is the flow?", "100 m3/h",
      ["138 m3/h", "50 m3/h", "200 m3/h"], "13824 / 27648 = 0.5 of range.", chk="F(13824, 27648) * 200"),
    Q("m", "Too much derivative gain usually...", "Amplifies noise and makes output jumpy", ["Removes offset error much faster", "Makes the loop slower but smooth",
      "Has no effect at all on noise"], "D reacts to rate of change, and noise changes fast."),
    Q("m", "In cascade control...", "An outer loop sets an inner loop's setpoint", ["Two loops share one output valve", "One of the loops runs only at night",
      "The two loops must run on two PLCs"], "Example: temperature loop sets a steam flow loop."),
    Q("h", "A loop oscillates steadily at ultimate gain Ku = 4 with period 10 s. What Kp does the classic Ziegler-Nichols PID rule give?", "2.4",
      ["2.0", "1.8", "4.0"], "Kp = 0.6 x Ku. (0.5 Ku is the P-only rule, 0.45 Ku the PI rule.)", chk="F(6, 10) * 4"),
    Q("h", "Integral windup happens when...", "The output is saturated but the integral keeps growing", ["The sensor is read faster than the loop",
      "The derivative gain is set to zero", "The setpoint never changes all day long"], "It causes big overshoot; anti-windup stops the integral."),
])
QS["s6"] = ("plcnet", [
    Q("e", "Modbus RTU usually runs over...", "RS-485 serial lines", ["Wi-Fi links only", "Optical fibre only", "USB cables only (2.0)"], "Modbus TCP runs over Ethernet."),
    Q("e", "Which TCP port does Modbus TCP use by default?", "502", ["80", "443", "21"], "Port 502 is registered for Modbus."),
    Q("e", "OPC UA is...", "A vendor-neutral standard for secure data exchange", ["A Siemens-only shielded cable type", "A graphical PLC programming language",
      "A kind of proximity sensor for metal"], "It connects PLCs, SCADA and IT systems from different vendors."),
    Q("e", "PROFINET is...", "An industrial Ethernet protocol", ["A serial RS-232 protocol", "A wireless sensor battery pack", "A type of motor starter"],
      "Widely used with Siemens PLCs; managed by PROFIBUS and PROFINET International."),
    Q("m", "Holding register 40001 in the old 5-digit Modbus notation is sent on the wire as which address?", "0", ["1", "40001", "40000"],
      "The 4x prefix shows the table; the protocol address starts at 0.", chk="40001 - 40001"),
    Q("m", "Modbus function code 03 means...", "Read holding registers", ["Write single coil", "Read discrete inputs", "Write multiple coils at once"],
      "05 writes a single coil; 02 reads discrete inputs; 15 writes multiple coils."),
    Q("m", "Where do RS-485 termination resistors go?", "At both ends of the bus", ["At every device on the bus", "Only at the master",
      "In the middle of the cable"], "They stop signal reflections on long lines."),
    Q("m", "A 32-bit float over Modbus is sent as...", "Two 16-bit registers in a row", ["One 16-bit register only", "Four separate coils", "An ASCII text string of digits"],
      "Word order varies by device, so check the manual."),
    Q("h", "A 32-bit counter arrives as high word 0x0001 and low word 0x86A0. What does this Python print?", "100000", ["34464", "65536", "100001"],
      "65536 + 34464 = 100000.", chk="run", code="hi, lo = 0x0001, 0x86A0\nprint((hi << 16) | lo)"),
    Q("h", "Two Modbus registers hold the bytes 42 C8 00 00 (big-endian float). What does this print?", "100.0", ["42.0", "200.0", "17096.0"],
      "0x42C80000 is 100.0 as an IEEE 754 float.", chk="run", code="import struct\nprint(struct.unpack('>f', bytes.fromhex('42C80000'))[0])"),
])
QS["s7"] = ("plcscada", [
    Q("e", "SCADA stands for...", "Supervisory control and data acquisition", ["System control and digital automation", "Safe control of all drives and alarm systems",
      "Serial communication and data access"], "It watches and controls whole plants or networks."),
    Q("e", "An HMI is...", "The operator's screen to view and control a machine", ["The PLC's 24 V DC power supply module", "A network cable that joins two PLCs together",
      "A type of field sensor for level"], "Human-machine interface."),
    Q("e", "A historian in SCADA stores...", "Time-stamped values for trends and reports", ["Only the latest PLC program backup", "The operators' salary and leave data",
      "Network passwords for all switches"], "It lets engineers look back at what happened."),
    Q("e", "A good alarm is one where...", "The operator has a clear action to take", ["It sounds every few minutes all shift", "It shows only when engineers log in",
      "Nobody knows who should respond"], "If no action is needed, it should be an event, not an alarm."),
    Q("m", "In a SCADA system, an RTU is...", "A remote unit collecting data at a far site", ["A report template for the shift team", "A user role with admin rights in the HMI",
      "A type of PID tuning rule"], "Used at pumping stations, substations and pipeline valves."),
    Q("m", "An 'alarm flood' means...", "Too many alarms too fast for operators to handle", ["A sensor sitting in a flooded cable pit", "An alarm on a water tank level only",
      "One alarm that repeats once a day"], "Alarm management (ISA-18.2) aims to prevent this."),
    Q("m", "A deadband on an analog alarm stops...", "Chattering when the value hovers at the limit", ["The historian from saving any data", "Operators from logging in to the HMI",
      "The PLC from scanning its inputs"], "The alarm clears only after the value moves back past the band."),
    Q("m", "High-performance HMI ideas (ISA-101) suggest...", "Muted colours so abnormal states stand out", ["Bright colours on every object shown",
      "3D photos of every machine on the line", "Flashing animation on all running motors"], "Colour is kept for things that need attention."),
    Q("h", "A SCADA polls 2000 tags of 4 bytes each every 2 seconds. Ignoring overhead, what is the data rate?", "4000 bytes per second",
      ["8000 bytes per second", "16000 bytes per second", "1000 bytes per second"], "2000 x 4 / 2 = 4000.", chk="2000 * 4 / 2"),
    Q("h", "'Report by exception' means...", "Devices send data only when it changes past a deadband", ["Only errors are written into the daily report",
      "Operators report faults to the engineer by phone", "The SCADA never polls any device"], "This saves bandwidth on slow radio or GPRS links."),
])
QS["s8"] = ("plccomm", [
    Q("e", "A FAT (factory acceptance test) is done...", "At the panel builder before shipping", ["After the plant has run for a year", "Only by the insurance company",
      "During the client's audit of accounts"], "The SAT is done at site after installation."),
    Q("e", "An IO (loop) check confirms...", "Each field device is wired to the right address", ["The HMI colours match the company brand", "The PLC memory battery is brand new",
      "The program has no comments left in it"], "Done before any logic is tested on the real plant."),
    Q("e", "An emergency stop should...", "Cut power through hardwired safety devices", ["Only send a message to the HMI", "Be handled by normal PLC logic alone",
      "Pause the PLC program for a moment"], "Safety must not depend on standard software alone."),
    Q("e", "When should you back up a PLC program?", "Before and after every change", ["Only when the plant is first built", "Once every five years",
      "Never, the PLC keeps it"], "With version notes, so you can roll back."),
    Q("m", "The PLC output LED is on but the motor does not run. What should you check first?", "Voltage at the contactor coil and its wiring", ["The HMI screen colours and fonts",
      "The PLC's IP address and subnet", "The motor's paint and nameplate"], "Work outwards from the output to the field device."),
    Q("m", "IEC 62443 deals with...", "Cybersecurity of industrial control systems", ["Colour codes for PLC signal cables", "Motor efficiency classes (IE2, IE3)",
      "Earthing of control panels on site"], "Zones, conduits and security levels for OT networks."),
    Q("m", "A Safety Integrity Level (SIL) describes...", "How reliable a safety function must be", ["The speed of a network switch port", "The number of slots in a PLC rack",
      "The brightness of an HMI screen"], "Defined in functional safety standards such as IEC 61508 and IEC 61511."),
    Q("m", "Forcing IO during commissioning is acceptable only when...", "It is approved, logged and removed after", ["The operator is away on a break",
      "Nobody else is present at site", "The force is left on for safety"], "Forgotten forces cause accidents."),
    Q("h", "A system has MTBF 990 hours and MTTR 10 hours. What is its availability?", "99%", ["99.9%", "98%", "90%"], "990 / (990 + 10) = 0.99.",
      chk="F(990, 1000) * 100"),
    Q("h", "A machine guard door must stop the machine when opened. What is the best design?", "A safety interlock switch into a safety relay",
      ["A normal limit switch read by the PLC", "A sign asking people to keep the door shut", "A camera recording who opens the door"],
      "Safety-rated parts are chosen from a risk assessment."),
])
QS["s9"] = ("plcproj", [
    Q("e", "In a traffic signal PLC project, what is the simplest way to time each light?", "On-delay timers in sequence", ["An analog input card per lamp",
      "A PID loop for each signal", "A Modbus register map"], "Each timer's done bit starts the next phase."),
    Q("m", "A 0-5 m level sensor (4-20 mA) reads 8 mA in your tank project. What is the level?", "1.25 m", ["1.60 m", "2.50 m", "0.80 m"],
      "(8 - 4) / 16 x 5 = 1.25 m.", chk="F(8 - 4, 16) * 5"),
    Q("m", "In a bottle filling project, how do you count bottles?", "A sensor input into an up counter", ["An analog output to the conveyor drive",
      "A timer shown on the HMI screen", "An RTD mounted at the filler"], "Use an edge so one bottle counts once."),
    Q("h", "In a star-delta starter program, why add a short delay between star off and delta on?", "To avoid a short while contactors change over",
      ["To let the HMI refresh its screen first", "To save PLC memory and scan time", "To make the motor reach speed faster"], "Both contactors closed at once would short the supply."),
    Q("e", "What best shows your PLC project in an interview?", "A short video of it running, with the IO list", ["A list of software names you have heard of",
      "A photo of the PLC box on a table", "A copied page from the PLC manual"], "It proves the logic works."),
])

TASKS = {
    "s1": ["Draw the control circuit of a DOL starter with start, stop, overload and run lamp, and label every wire number and terminal.",
           "Make a table of 8 field devices (sensors and actuators) with signal type, voltage and whether they go to DI, DO, AI or AO."],
    "s2": ["Write an IO list for a 2-conveyor machine with 16 DI, 10 DO and 4 AI: tag, address, description and signal type.",
           "Install a free PLC simulator (OpenPLC, CODESYS or a vendor trial) and run a one-rung program."],
    "s3": ["Write and test start-stop, forward-reverse with interlock, and star-delta rungs in a simulator.",
           "Build a 4-way traffic signal in ladder logic with timers and a pedestrian button, and test every case."],
    "s4": ["Write a reusable motor function block (start, stop, feedback fault, run hours) and use 3 instances of it.",
           "Write a 5-step SFC or ST state machine for a mixing tank: fill, heat, mix, drain, done."],
    "s5": ["Scale a 4-20 mA level signal to 0-5 m in your PLC and raise high and low alarms with a deadband.",
           "Tune a PID loop on a simulated tank and save trends before and after tuning."],
    "s6": ["Read and write registers of a free Modbus TCP simulator from your PLC or a Python script.",
           "Draw a plant network diagram with PLC, HMI, 2 VFDs and a SCADA PC, with IP addresses and protocols."],
    "s7": ["Build an HMI overview screen, an alarm list and a trend for your tank or conveyor project.",
           "Write an alarm list of 10 alarms with priority, cause and operator action for each."],
    "s8": ["Write a SAT checklist for a small machine: IO checks, interlocks, alarms, E-stop and handover documents.",
           "Write a one-page note on 5 cybersecurity steps for a plant PLC network (passwords, separation, backups, updates, remote access)."],
}


if __name__ == "__main__":
    main(ROLE, road, QS, TASKS)
