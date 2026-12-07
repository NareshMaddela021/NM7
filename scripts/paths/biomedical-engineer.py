#!/usr/bin/env python3
"""Biomedical Engineer: writes the roadmap and quiz JSON, and checks every number and code question.

python3 scripts/paths/biomedical-engineer.py        write both files, then verify (exit 1 on a wrong answer)
python3 scripts/paths/biomedical-engineer.py -v     also print every checked question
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


ROLE = "biomedical-engineer"
TITLE = "Biomedical Engineer"

# ---------------------------------------------------------------- roadmap

NPTEL = web("NPTEL: free biomedical engineering courses", "https://nptel.ac.in/courses")
CDSCO = web("CDSCO: medical devices (official)", "https://cdsco.gov.in/")
AERB = web("AERB (Atomic Energy Regulatory Board)", "https://www.aerb.gov.in/")
NABH = web("NABH (hospital accreditation)", "https://nabh.co/")
NABL = web("NABL (lab and calibration accreditation)", "https://nabl-india.org/")
NHSRC = web("NHSRC: health technology and equipment resources", "https://nhsrcindia.org/")
WHO = web("WHO: medical devices", "https://www.who.int/health-topics/medical-devices")
ISO13485 = web("ISO 13485 overview (ISO)", "https://www.iso.org/standard/59752.html")
IPC = web("Indian Pharmacopoeia Commission (materiovigilance)", "https://ipc.gov.in/")
MITOCW = yt("MIT OpenCourseWare", "mitocw")
NPTELYT = yt("NPTEL", "nptelhrd")
EM = yt("The Engineering Mindset", "EngineeringMindset")
LE = yt("Learn Engineering", "LearnEngineering")
EKEEDA = yt("Ekeeda", "Ekeeda", "Hindi")

S = []
S.append(step(1, "Body systems and medical equipment basics", "3 weeks",
    [("Core", ["Body systems an engineer should know", "Bioelectric signals: ECG, EEG, EMG", "Vital signs that monitors measure", "Hospital departments and their equipment",
               "Life-support vs diagnostic vs therapeutic equipment", "Working with clinical staff", "Infection control around equipment"]),
     ("Advanced", ["Medical terms used in service reports", "Patient safety culture", "Equipment in ICU, OT and emergency", "Home-care and portable devices",
                   "Where biomedical engineers work in India"])],
    tips(["Learn what each device measures or does before learning how to repair it.", "Spend time in an ICU or OT (with permission) to see equipment in use."],
         ["Giving clinical advice; your job is the equipment, not the treatment.", "Touching equipment connected to a patient without staff permission."],
         ["Explaining a device's job in one sentence to a nurse", "Knowing which devices are life-support"]),
    [NPTEL, WHO, MITOCW, NPTELYT],
    note="Biomedical engineers in India work in hospital biomedical departments, device makers and distributors (installation and field service), calibration labs, regulatory and quality teams, and government health programmes."))
S.append(step(2, "Biomedical instrumentation and electronics", "4 weeks",
    [("Core", ["Sensors and transducers", "Electrodes", "Instrumentation amplifiers", "Filters: low-pass, high-pass, notch", "Analog to digital conversion",
               "ECG machine block diagram", "Pulse oximetry principle"]),
     ("Advanced", ["Common-mode rejection and noise", "Patient isolation in circuits", "Signal sampling and Nyquist", "Blood pressure measurement principles",
                   "Microcontrollers in medical devices"])],
    tips(["Draw the block diagram of every device you study: sensor, amplifier, filter, ADC, display.", "Simulate a simple ECG amplifier and filter."],
         ["Ignoring 50 Hz mains interference in signal circuits.", "Skipping isolation; it is what keeps patients safe."],
         ["Explaining why ECG needs a high CMRR", "Spotting electrode problems from a noisy trace"]),
    [NPTEL, web("All About Circuits: free textbook", "https://www.allaboutcircuits.com/textbook/"), NPTELYT, EKEEDA]))
S.append(step(3, "Hospital equipment: working and troubleshooting", "4 weeks",
    [("Core", ["Multipara patient monitors", "Ventilators", "Defibrillators", "Infusion and syringe pumps", "ECG machines", "Suction and oxygen concentrators",
               "Autoclaves and sterilisers"]),
     ("Advanced", ["Dialysis machines (overview)", "Anaesthesia workstations (overview)", "Medical gas pipeline systems", "OT lights and tables",
                   "Lab analysers (overview)"])],
    tips(["Read the service manual's troubleshooting chart before opening any device.", "Run the device's self-test and check error logs first."],
         ["Opening equipment under warranty or contract without the vendor.", "Returning a device to use without a functional and safety check."],
         ["Fixing a monitor's SpO2 fault from its error log", "A clear service report a nurse can understand"]),
    [WHO, NHSRC, NPTEL, LE],
    milestone="Biomedical Engineer (trainee), Service Engineer Trainee"))
S.append(step(4, "Medical imaging equipment basics", "3 weeks",
    [("Core", ["X-ray machines", "CT scanners", "MRI basics", "Ultrasound", "Digital radiography and PACS", "Radiation safety basics",
               "AERB licensing as a concept"]),
     ("Advanced", ["Image quality checks", "Quality assurance tests for X-ray", "MRI safety zones", "Cooling and power for imaging rooms", "Service contracts for imaging"])],
    tips(["Learn the main blocks of each machine: source, detector, processing, display.", "Follow radiation and MRI safety rules every single time."],
         ["Taking metal tools into an MRI room.", "Working on X-ray equipment without a dosimeter or authorisation."],
         ["Explaining why MRI rooms need shielding", "Explaining what a QA test on an X-ray unit checks"]),
    [AERB, NPTEL, MITOCW, LE]))
S.append(step(5, "Equipment maintenance management", "3 weeks",
    [("Core", ["Preventive maintenance schedules", "Breakdown maintenance", "Equipment inventory and asset tags", "CMMS software", "AMC and CMC contracts",
               "Uptime and downtime", "Spare parts management"]),
     ("Advanced", ["Risk-based maintenance planning", "Condemnation and disposal", "Biomedical equipment maintenance programmes as a concept",
                   "Vendor management", "Budget and cost of ownership"])],
    tips(["Keep a history card for every device: purchase, PM, repairs, calibration.", "Track uptime for critical equipment and report it monthly."],
         ["Signing PM as done without doing the checks.", "Letting AMC contracts expire unnoticed."],
         ["Raising uptime with a better spares plan", "A clean inventory that matches the floor"]),
    [NHSRC, WHO, NABH, EM]))
S.append(step(6, "Calibration and electrical safety testing", "3 weeks",
    [("Core", ["What calibration means", "Traceability to national standards", "NABL-accredited calibration", "Test equipment: analysers and simulators",
               "Electrical safety testing ideas (IEC 60601)", "Leakage current and earth bond tests", "Calibration certificates and records"]),
     ("Advanced", ["Measurement uncertainty basics", "Calibration intervals", "Patient simulators for monitors", "Defibrillator and infusion pump analysers",
                   "Acting on out-of-tolerance results"])],
    tips(["Check every analyser's own calibration date before using it.", "Record readings, limits and pass/fail; a test without a record did not happen."],
         ["Adjusting a device without recording the 'as found' value.", "Using a test result after the device's calibration is due."],
         ["A complete calibration record an auditor accepts", "Explaining traceability in simple words"]),
    [NABL, web("IEC (International Electrotechnical Commission)", "https://www.iec.ch/"), NHSRC, EM]))
S.append(step(7, "Regulations, quality and standards", "3 weeks",
    [("Core", ["CDSCO and medical device regulation as a concept", "Medical Device Rules risk classes", "ISO 13485 quality management", "ISO 14971 risk management",
               "NABH equipment standards", "Materiovigilance and adverse event reporting", "Documentation and records"]),
     ("Advanced", ["Device registration and licensing process as a concept", "Software as a medical device (IEC 62304 idea)", "Usability engineering idea",
                   "Internal audits and CAPA", "Recalls and field safety notices"])],
    tips(["Read the official CDSCO and NABH pages for the current rules; they get updated.", "Learn CAPA well; every quality job uses it."],
         ["Quoting old rule numbers or deadlines from memory.", "Treating documentation as optional paperwork."],
         ["Writing a CAPA for a repeat equipment failure", "Explaining device risk classes with examples"]),
    [CDSCO, ISO13485, NABH, IPC, WHO],
    note="Regulatory rules change. Always check the latest notifications on official sites before quoting a rule or a date."))
S.append(step(8, "Installation, field service and customer work", "3 weeks",
    [("Core", ["Site readiness before installation", "Installation and commissioning", "User training for clinical staff", "Service reports and call logs",
               "Customer communication", "Travel and on-call work", "Application support basics"]),
     ("Advanced", ["Tender specifications for equipment", "Technical sales support", "Remote diagnostics", "Handling complaints and escalations",
                   "Career paths: hospital, OEM, regulatory, sales"])],
    tips(["Check power, earthing, space and environment before the device arrives.", "Train users with a short checklist they can keep near the device."],
         ["Promising repair times you cannot meet.", "Leaving a site without a signed service report."],
         ["A smooth installation with trained users", "Turning a complaint into a contract renewal"]),
    [WHO, NHSRC, NPTEL, EKEEDA],
    milestone="Biomedical Engineer, Field Service Engineer, Clinical Engineer"))

S.append(projects_step([
    ("Equipment inventory and PM plan", "A spreadsheet inventory of 40 devices for a made-up 50-bed hospital with risk ranking, PM schedule, AMC status and uptime summary."),
    ("Simple ECG front end", "Build or simulate an instrumentation amplifier with filters on a signal simulator (never a person), and show the trace and noise before and after filtering."),
    ("Calibration and safety test records", "Template records for a patient monitor and an infusion pump: tests, limits, as-found and as-left values, pass/fail and traceability."),
    ("Regulatory and quality case study", "Pick a device class, explain the risk class, quality system (ISO 13485), risk file (ISO 14971) and how an adverse event would be reported, as a concept."),
], "3-4 weeks", "Biomedical Engineer (fresher)",
    tips(["Use made-up hospital data; never real patient information.", "Cite the official sources you used."],
         ["Testing circuits on people.", "Copying templates without understanding each field."],
         ["A 2-minute video walking through your PM dashboard", "Photos of your ECG simulator traces"]),
    [NHSRC, WHO]))
S.append(interview_step("Device purpose -> Safety first -> Check -> Fix -> Test -> Document",
    ["HR and self-introduction", "Biomedical instrumentation basics", "Equipment troubleshooting scenarios", "Calibration and safety testing",
     "Regulation and quality concepts", "Explaining your own projects"],
    tips(["Prepare 5 troubleshooting stories: symptom, checks, cause, fix, test.", "Know the main products of the company or hospital you are meeting."],
         ["Answering with medical advice; stay on the equipment.", "Skipping safety checks in your answers."],
         ["Walking through a PM checklist for a ventilator", "Explaining traceable calibration clearly"])))

road = {
    "id": ROLE, "title": TITLE,
    "line": "Install, maintain and test medical equipment: instrumentation, hospital and imaging equipment, maintenance management, calibration and electrical safety, regulation and quality, and field service. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Safe, working equipment for every patient, every time.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech or diploma in Biomedical, EIE, ECE or EEE", "time": "4-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in a hospital biomedical department or field service", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already manages equipment or service teams", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Service Engineer, Field Application Specialist, Calibration Engineer, Clinical Engineer and Regulatory Affairs Associate roles. Device makers, distributors and large hospital chains hire freshers in many cities.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Explain how common hospital equipment works", "Troubleshoot monitors, pumps and other devices safely",
               "Plan preventive maintenance and track uptime", "Calibrate and safety-test equipment with records",
               "Explain device regulation and quality systems as concepts", "Install equipment and train users"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("bmebasic", [
    Q("e", "An ECG machine records...", "The heart's electrical activity", ["The brain's electrical activity", "Blood sugar levels",
      "Lung air volumes"], "EEG records the brain; EMG records muscles."),
    Q("e", "Which device is life-support equipment?", "Ventilator", ["Weighing scale", "X-ray film viewer", "Desk printer"],
      "Life-support devices get the highest maintenance priority."),
    Q("e", "A biomedical engineer in a hospital mainly looks after...", "Safe, working equipment", ["Patient diagnosis and treatment",
      "Hospital billing and insurance", "Doctors' duty rosters"], "Clinical decisions belong to clinicians."),
    Q("e", "Which department relies most on ventilators, monitors and infusion pumps?", "ICU", ["Medical records", "Kitchen", "Laundry"],
      "Critical care units use many life-support devices."),
    Q("m", "A nurse asks you which drug dose to set on an infusion pump. What do you do?", "Refer to the clinician; you check the pump", ["Suggest the dose most patients get",
      "Look it up online and set it yourself", "Set the pump's factory default value"], "Your role is the equipment, not clinical decisions."),
    Q("m", "Before servicing a monitor in the ICU, you should first...", "Ask staff to take it off the patient", ["Unplug it while it is in use",
      "Open the cover at the bedside", "Swap it without telling anyone"], "Coordinate with clinical staff and give a replacement if needed."),
    Q("m", "Therapeutic equipment is used to...", "Treat or support the patient", ["Only store patient records", "Only show images",
      "Only measure room temperature"], "Examples: defibrillators, ventilators, infusion pumps."),
    Q("m", "Why must equipment be cleaned before it is sent for repair?", "To protect staff from infection", ["To make it look new again",
      "To remove its serial number label", "To speed up its battery charging"], "Follow the hospital's decontamination process."),
    Q("h", "Which pair is diagnostic, not therapeutic, equipment?", "Ultrasound and ECG machine", ["Defibrillator and ventilator",
      "Infusion pump and dialysis machine", "Surgical diathermy and laser"], "Diagnostic devices measure or image."),
    Q("h", "An adult's resting ECG shows 75 beats per minute on a monitor. What is the time between beats?", "0.8 s", ["1.25 s", "0.75 s", "1.33 s"],
      "60 s / 75 = 0.8 s. (A signal question, not a clinical one.)", chk="F(60, 75)"),
])
QS["s2"] = ("bmeinst", [
    Q("e", "A transducer...", "Converts one form of energy into another", ["Stores patient data for later use", "Prints reports for the ward", "Sterilises tools before surgery"],
      "Example: a pressure transducer gives a voltage."),
    Q("e", "Which filter removes 50 Hz mains interference from an ECG?", "Notch filter", ["High-gain amplifier", "Voltage regulator", "Rectifier"],
      "A notch filter cuts one narrow frequency band."),
    Q("e", "Pulse oximeters work by...", "Shining red and infrared light", ["Measuring sound echoes in tissue", "Using low-dose X-rays", "Weighing the finger"],
      "Absorption differs between oxygenated and deoxygenated blood."),
    Q("e", "An ADC in a device...", "Turns analog into numbers", ["Turns numbers into sound only", "Cleans up the screen image",
      "Charges the backup battery"], "The processor can then filter and display them."),
    Q("m", "An instrumentation amplifier has a gain of 1000. A 1 mV ECG signal becomes...", "1 V", ["0.001 V", "10 V", "0.1 V"], "1 mV x 1000.",
      chk="F(1, 1000) * 1000"),
    Q("m", "By Nyquist, a signal with content up to 150 Hz must be sampled faster than...", "300 Hz", ["150 Hz", "75 Hz", "50 Hz"], "At least twice the highest frequency.",
      chk="2 * 150"),
    Q("m", "A 12-bit ADC spans 0-5 V. About what voltage is one step?", "About 1.22 mV", ["About 0.42 V", "About 4.88 mV", "About 12.2 mV"],
      "5 / 4096 = 1.22 mV.", chk="F(5, 4096) * 1000"),
    Q("m", "High CMRR in an ECG amplifier helps by...", "Rejecting common noise on leads", ["Making the signal larger only",
      "Charging the battery much faster", "Printing a clearer paper report"], "Mains hum appears equally on both inputs."),
    Q("h", "An amplifier has differential gain 1000 and common-mode gain 0.01. What is the CMRR in dB?", "100 dB", ["50 dB", "1000 dB", "10 dB"],
      "CMRR = 20 log10(1000 / 0.01) = 20 x 5.", chk="20 * math.log10(1000 / 0.01)"),
    Q("h", "Why are patient-connected circuits electrically isolated?", "To keep fault currents out of the patient", ["To make the devices lighter to carry",
      "To raise the screen brightness", "To speed up data transfer to PCs"], "Isolation barriers limit leakage current through the patient."),
])
QS["s3"] = ("bmeequip", [
    Q("e", "A defibrillator delivers...", "A controlled shock", ["A measured dose of oxygen", "A dose of radiation", "A puff of air"],
      "Its energy output is tested with a defibrillator analyser."),
    Q("e", "An infusion pump controls...", "The flow rate of fluid", ["Room temperature", "Blood pressure readings", "X-ray exposure"],
      "Flow accuracy is checked during PM with an analyser."),
    Q("e", "An autoclave sterilises with...", "Steam under pressure", ["Cold water", "Ultraviolet light only", "Compressed air"],
      "Temperature, pressure and time must all be reached."),
    Q("e", "A patient monitor's first step when it shows an error is to...", "Check its error log and self-test", ["Replace its main board",
      "Throw it away", "Change the hospital's power supply"], "Start simple, then go deeper."),
    Q("m", "An SpO2 probe reads 'no signal' on several patients. What is the likely first check?", "The probe and its cable", ["The hospital's Wi-Fi",
      "The patient's bed height", "The room's paint"], "Probes and cables fail far more often than main boards."),
    Q("m", "During PM, an infusion pump set to 100 mL/h delivers 48 mL in 30 minutes. What is its flow error?", "-4%", ["+4%", "-2%", "-52%"],
      "Measured 96 mL/h vs 100 set: (96 - 100) / 100.", chk="(F(48 * 2) - 100) / 100 * 100"),
    Q("m", "A defibrillator set to 200 J measures 190 J on the analyser. What is the error?", "-5%", ["-10%", "+5%", "-19%"], "(190 - 200) / 200.",
      chk="F(190 - 200, 200) * 100"),
    Q("m", "Before returning a repaired ventilator to use, you must...", "Functional and safety checks", ["Only clean the screen and body",
      "Only update the asset sticker", "Only reset the clock"], "Life-support devices need full checks and records."),
    Q("h", "A defibrillator's capacitor is 32 microfarad charged to 5000 V. What energy does it store?", "400 J", ["80 J", "160 J", "800 J"],
      "E = 0.5 x C x V squared = 0.5 x 32e-6 x 25e6.", chk="F(1, 2) * F(32, 10 ** 6) * 5000 ** 2"),
    Q("h", "An oxygen concentrator alarms for low purity. What is a sensible order of checks?", "Filters, sieve beds, compressor", ["Replace the whole unit at once",
      "Silence the alarm and leave it running", "Raise the flow setting to maximum"], "Clogged filters are common; sieve beds wear out over time."),
])
QS["s4"] = ("bmeimg", [
    Q("e", "Which imaging method uses no ionising radiation?", "Ultrasound", ["X-ray", "CT", "Fluoroscopy"], "MRI also uses no ionising radiation."),
    Q("e", "MRI uses...", "A strong magnet and radio waves", ["X-rays and a film cassette", "High-frequency sound waves only", "Radioactive dye only"],
      "That is why metal objects are dangerous near it."),
    Q("e", "In India, X-ray and CT installations are regulated for radiation safety by...", "AERB", ["NABH", "BIS", "CDSCO only"],
      "AERB licenses and inspects radiation equipment."),
    Q("e", "PACS is used to...", "Store and share medical images", ["Cool the MRI magnet with helium", "Generate X-rays for CT", "Sterilise ultrasound probes"],
      "Picture archiving and communication system."),
    Q("m", "Why must metal tools stay out of an MRI room?", "The magnet can pull them in with force", ["They spoil the room's wall paint",
      "They make the images too bright", "They cool the magnet too much"], "Projectiles are a serious hazard; the magnet is always on."),
    Q("m", "A CT scanner works by...", "Rotating X-rays and reconstructing slices", ["Using sound echoes from organs", "Measuring body heat with sensors",
      "Using a strong magnet alone"], "A computer builds cross-sections from many angles."),
    Q("m", "A radiation worker wears a dosimeter to...", "Record the dose they receive", ["Charge their phone at work", "Measure their blood pressure",
      "Show the time of the shift"], "Doses are tracked against limits."),
    Q("m", "An X-ray QA test checks things like...", "kV accuracy, timer and output consistency", ["The colour of the operator console",
      "The room's Wi-Fi speed for PACS", "The technician's handwriting"], "QA ensures image quality and safe doses."),
    Q("h", "An ultrasound wave travels at 1540 m/s in tissue. An echo returns after 65 microseconds. How deep is the reflector?", "About 5 cm",
      ["About 10 cm", "About 2.5 cm", "About 50 cm"], "Depth = speed x time / 2 = 1540 x 65e-6 / 2 = 0.050 m.", chk="1540 * 65e-6 / 2 * 100"),
    Q("h", "Radiation dose falls with the square of distance. Moving from 1 m to 2 m from a source changes dose to about...", "A quarter",
      ["One half", "Double", "Unchanged"], "Inverse square law: (1/2) squared = 1/4."),
])
QS["s5"] = ("bmemaint", [
    Q("e", "Preventive maintenance (PM) is...", "Scheduled checks", ["Repairs only after failure", "Buying new devices",
      "Cleaning the ward floor"], "PM follows the maker's schedule and risk."),
    Q("e", "A CMC differs from an AMC because a CMC usually...", "Includes spare parts", ["Covers only cleaning", "Lasts only one day",
      "Excludes all repairs"], "AMC often covers labour and PM; CMC adds parts. Check each contract."),
    Q("e", "An asset tag on equipment helps to...", "Track it in the inventory", ["Increase its power output", "Sterilise it between uses", "Hide its model number"],
      "Each device's history links to its tag."),
    Q("e", "CMMS software is used to...", "Plan and log maintenance", ["Edit and enhance X-ray images", "Bill patients for tests", "Book doctor appointments"],
      "Computerised maintenance management system."),
    Q("m", "A monitor was down 36 hours in a 720-hour month. What was its uptime?", "95%", ["5%", "90%", "98%"], "(720 - 36) / 720 = 0.95.",
      chk="F(720 - 36, 720) * 100"),
    Q("m", "Which device should get the highest PM priority?", "A ventilator", ["A wall clock", "A waiting-room TV", "An office printer"],
      "Risk-based plans put life-support first."),
    Q("m", "An AMC costs 8% a year of a ₹25,00,000 device. What is the yearly AMC?", "₹2,00,000", ["₹20,000", "₹3,12,500", "₹80,000"],
      "0.08 x 25,00,000.", chk="F(8, 100) * 2500000"),
    Q("m", "When is a device usually considered for condemnation?", "Repairs are uneconomical or unsafe", ["It is dusty and needs cleaning",
      "Its user manual has been lost", "It was bought last month"], "Follow the hospital's condemnation committee process."),
    Q("h", "A pump has MTBF 2000 hours and MTTR 50 hours. What is its availability?", "About 97.6%", ["About 98.5%", "About 95.0%", "About 99.0%"],
      "2000 / (2000 + 50) = 0.9756.", chk="F(2000, 2050) * 100"),
    Q("h", "Spares for a critical device should be planned from...", "Failure history and supplier lead time", ["The colour and size of the device",
      "The cheapest supplier's price list", "Guesses made at the start of each year"], "Stock what fails often and takes long to arrive."),
])
QS["s6"] = ("bmecal", [
    Q("e", "Calibrating a medical device means...", "Comparing with a known standard", ["Painting the device in hospital colours", "Replacing its battery every year",
      "Cleaning its screen and probes"], "Then adjusting if needed and recording results."),
    Q("e", "Traceability means a measurement links back to...", "National or international standards", ["The vendor's sales brochure",
      "The previous engineer's guess", "The device's purchase price"], "Through an unbroken chain of calibrations."),
    Q("e", "In India, calibration labs are accredited by...", "NABL", ["AERB", "RBI", "SEBI"], "NABL accredits testing and calibration labs."),
    Q("e", "A patient simulator is used to...", "Give monitors known signals", ["Train surgeons in the OT", "Replace patients in the wards",
      "Clean and disinfect probes"], "It gives known ECG, SpO2 and NIBP values."),
    Q("m", "A thermometer reads 37.4 C against a 37.0 C reference. What is the error?", "+0.4 C", ["-0.4 C", "+4.0 C", "+0.04 C"], "37.4 - 37.0.",
      chk="F(374, 10) - 37"),
    Q("m", "IEC 60601 is a family of standards about...", "Safety and performance of medical electrical equipment", ["Hospital building design and fire exits",
      "Labelling of medicine packs and bottles", "Licensing of private ambulance services"], "It sets limits such as leakage currents."),
    Q("m", "Why record 'as found' readings before adjusting?", "To judge past results", ["To make the report look longer",
      "To raise the device's resale price", "To change the device serial number"], "Out-of-tolerance findings may need follow-up."),
    Q("m", "An earth bond test checks...", "Low resistance from the plug earth to metal parts", ["The battery charge level under load",
      "The screen brightness in a dark room", "The device's weight on its trolley"], "A high reading means a broken or poor earth."),
    Q("h", "A device chassis has 2 megohm insulation to earth and the supply is 230 V. What leakage current flows through it?", "0.115 mA",
      ["1.15 mA", "11.5 mA", "0.0115 mA"], "I = V / R = 230 / 2,000,000 A.", chk="F(230, 2000000) * 1000"),
    Q("h", "A pressure meter's limit is +-3 mmHg. At 100 mmHg it reads 104. What should you do?", "Fail it; adjust or remove it", ["Pass it, because it is close enough",
      "Change the limit to +-5 and pass it", "Record 100 instead of 104"], "4 mmHg is outside +-3, so it fails."),
])
QS["s7"] = ("bmereg", [
    Q("e", "Which body regulates medical devices at the national level in India?", "CDSCO", ["NABL", "AERB only", "BIS only"],
      "Under the Medical Device Rules, with state authorities for some classes."),
    Q("e", "ISO 13485 is a standard for...", "Quality management for device makers", ["Hospital kitchen food safety", "Car manufacturing plants",
      "Bank branch security systems"], "It covers design, production and service of devices."),
    Q("e", "ISO 14971 deals with...", "Device risk management", ["Accreditation of calibration labs", "Hospital fire exit design", "Data backup for hospital IT"],
      "Hazards are identified, estimated, controlled and reviewed."),
    Q("e", "NABH is linked to...", "Accreditation of hospitals", ["Testing car engines", "Licensing pilots", "Grading schools"],
      "Its standards include equipment management."),
    Q("m", "Under the Medical Device Rules, devices are grouped into classes by...", "Risk to the patient and user", ["Price of the device",
      "Colour of packaging", "Country of the buyer"], "Class A is lowest risk, Class D highest."),
    Q("m", "In a device quality system, CAPA means...", "Corrective and preventive action", ["Cost and price analysis", "Calibration and power audit",
      "Contract and purchase approval"], "Find root cause, fix it, stop it recurring."),
    Q("m", "An adverse event with a device in a hospital should be...", "Reported through the hospital to the vigilance system", ["Kept quiet to avoid trouble for the team",
      "Posted on social media to warn others", "Fixed quickly and then forgotten about"], "India has a materiovigilance programme for device events."),
    Q("m", "Which device is likely in the highest risk class?", "An implantable pacemaker", ["A tongue depressor", "A bandage",
      "A thermometer strip"], "Implantable, life-sustaining devices are highest risk."),
    Q("h", "IEC 62304 applies to...", "Software life cycle for medical device software", ["Battery chemistry for portable devices", "Handling of hospital biomedical waste",
      "Paint finishes on device housings"], "It sets processes based on software safety class."),
    Q("h", "In a risk file, risk is usually estimated from...", "Severity of harm and its probability", ["The device price and its weight",
      "Its colour and its size", "The vendor and the country of origin"], "Then controls reduce it to an acceptable level."),
])
QS["s8"] = ("bmefield", [
    Q("e", "Before installing a new device, a site readiness check covers...", "Power, earthing, space and environment", ["Only the paint colour of the room",
      "The staff canteen menu and timings", "Parking space for visitors"], "Missing these delays installation."),
    Q("e", "User training after installation should cover...", "Safe use, cleaning, alarms", ["Only the device price and warranty",
      "The vendor's company history", "Internal circuit design details"], "Short checklists help staff remember."),
    Q("e", "A service report should include...", "Fault, action, parts and test results", ["Only your name and phone number", "Only the date and time of visit",
      "The customer's salary details"], "Get it signed by the user."),
    Q("e", "Remote diagnostics lets an engineer...", "Read device logs without visiting", ["Repair broken parts over the phone", "Skip all safety checks after repair",
      "Change hospital rules"], "It speeds up fault finding."),
    Q("m", "A customer is angry about repeated breakdowns. What is the best first step?", "Listen, log the history and plan a root-cause fix", ["Blame the nurses for misuse",
      "Promise a brand new device at once", "Avoid their calls until it settles"], "Data and a clear plan rebuild trust."),
    Q("m", "In a tender specification, you should avoid...", "Specs that only one brand can meet", ["Clear performance needs",
      "Warranty and service terms", "Training requirements"], "Fair tenders state needs, not brands."),
    Q("m", "A field engineer covers 4 hospitals with 3 calls each a week, 2 hours each. How many hours of calls a week?", "24 hours", ["12 hours", "9 hours",
      "48 hours"], "4 x 3 x 2.", chk="4 * 3 * 2"),
    Q("m", "Which skill matters most for an application specialist?", "Explaining device use to clinicians", ["Repairing power supplies",
      "Writing tender rules", "Managing payroll"], "They train users and support clinical use of the device."),
    Q("h", "A service SLA promises a 4-hour response. A call logged at 10:30 gets an engineer at 15:00. Was the SLA met?", "No, it took 4.5 hours",
      ["Yes, it took 3.5 hours", "Yes, it was on time", "No, it took 5.5 hours"], "10:30 to 15:00 is 4.5 hours.", chk="F(15 * 60 - (10 * 60 + 30), 60)"),
    Q("h", "A device fails with the same fault at 3 hospitals. What should the field team do?", "Report it to the maker for analysis", ["Fix each one quietly",
      "Tell customers it is normal", "Stop servicing that model"], "It may lead to a field safety notice."),
])
QS["s9"] = ("bmeproj", [
    Q("e", "In your inventory project, which column helps plan PM priority?", "Risk ranking of each device", ["Colour of each device",
      "Who signed the purchase order", "Room paint shade"], "Risk-based plans put critical devices first."),
    Q("m", "Your PM plan has 40 devices, each needing 2 PM visits a year of 1.5 hours. How many PM hours a year?", "120 hours", ["80 hours",
      "60 hours", "240 hours"], "40 x 2 x 1.5.", chk="40 * 2 * F(3, 2)"),
    Q("m", "Your ECG front-end project should be tested with...", "A signal simulator, never a person", ["A volunteer classmate",
      "Your own body", "A hospital patient"], "Never connect home-made circuits to people."),
    Q("h", "In your calibration template, why have separate 'as found' and 'as left' columns?", "To show the state before and after adjustment", ["To fill more space on the sheet",
      "To hide errors from the auditor", "To match the hospital's template logo"], "Auditors need both."),
    Q("e", "What makes the regulatory case study strong in an interview?", "Clear concepts with official sources cited", ["Long paragraphs copied from websites",
      "Rule numbers guessed from memory", "No references, to keep it short"], "Accuracy and sources matter in regulatory work."),
])

TASKS = {
    "s1": ["Make a table of 15 hospital devices: department, what it does, and whether it is life-support, diagnostic or therapeutic.",
           "Write one page on how a biomedical engineer works with nurses and doctors without giving clinical advice."],
    "s2": ["Draw block diagrams of an ECG machine and a pulse oximeter, labelling each stage.",
           "Simulate an instrumentation amplifier with a 50 Hz notch filter and show the effect on a noisy test signal."],
    "s3": ["Write a troubleshooting flowchart for a patient monitor with 'no SpO2 reading'.",
           "Write a PM checklist for an infusion pump: visual checks, flow test, occlusion alarm, battery and safety test."],
    "s4": ["Make a one-page comparison of X-ray, CT, MRI and ultrasound: principle, main parts, safety points.",
           "List the safety rules for working near an MRI and an X-ray room, as a checklist."],
    "s5": ["Build an equipment inventory for a 50-bed hospital with asset tags, risk rank, PM due dates and AMC/CMC status.",
           "Calculate uptime for 5 devices from a sample breakdown log and suggest one improvement each."],
    "s6": ["Make a calibration record template for a patient monitor with test points, limits, as-found, as-left and traceability.",
           "Write a one-page note on electrical safety tests (earth bond, insulation, leakage) as concepts, with why each matters."],
    "s7": ["Make a table of 8 example devices with their likely risk class and the reason, using official CDSCO guidance as your source.",
           "Write a CAPA for a repeated infusion pump occlusion alarm fault: problem, root cause, correction, prevention, check."],
    "s8": ["Write a site readiness checklist for installing a digital X-ray unit.",
           "Write a 10-point user training checklist for a new defibrillator (daily checks, cleaning, alarms, who to call)."],
}


if __name__ == "__main__":
    main(ROLE, road, QS, TASKS)
