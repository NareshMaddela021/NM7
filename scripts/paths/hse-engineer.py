#!/usr/bin/env python3
"""HSE / Safety Engineer: writes the roadmap and quiz JSON.

python3 scripts/paths/hse-engineer.py            write both files
python3 scripts/paths/hse-engineer.py --verify   also check every number question by running it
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

ROLE = "hse-engineer"
TITLE = "HSE / Safety Engineer"
SHIFT = 3

# ---------------------------------------------------------------- roadmap

ISO45001 = web("ISO 45001: occupational health and safety (ISO)", "https://www.iso.org/iso-45001-occupational-health-and-safety.html")
ISO14001 = web("ISO 14001: environmental management (ISO)", "https://www.iso.org/iso-14001-environmental-management.html")
OSHA = web("OSHA (US): free safety topics and guides", "https://www.osha.gov/")
HSEUK = web("HSE (UK): free guidance on workplace safety", "https://www.hse.gov.uk/")
NSC = web("National Safety Council of India", "https://www.nsc.org.in/")
DGFASLI = web("DGFASLI (Ministry of Labour and Employment)", "https://dgfasli.gov.in/")
LABOUR = web("Ministry of Labour and Employment", "https://labour.gov.in/")
NEBOSH = web("NEBOSH qualifications", "https://www.nebosh.org.uk/")
CSB = web("US Chemical Safety Board: incident reports", "https://www.csb.gov/")
CSBYT = yt("USCSB", "USCSB")
CPCB = web("Central Pollution Control Board", "https://cpcb.nic.in/")
NDMA = web("NDMA: disaster management guidelines", "https://ndma.gov.in/")
PRAC = yt("Practical Engineering", "PracticalEngineeringChannel")

S = []
S.append(step(1, "Safety basics and the Indian context", "2 weeks",
    [("Core", ["What an HSE engineer does", "Hazard, risk and control", "Unsafe acts and unsafe conditions", "Accident causation models in short",
               "Safety culture and leadership", "PPE: types and limits", "Safety signs and colour codes"]),
     ("Advanced", ["Kinds of employers: construction, oil and gas, chemical plants, manufacturing, infra", "Indian safety laws as concepts: Factories Act, BOCW Act, OSH Code",
                   "Role of safety committees", "Behaviour-based safety", "Certifications: NEBOSH, IOSH, diploma courses in industrial safety"])],
    tips(["Spend your first weeks on the floor: watch how work is really done before writing rules.", "Learn every worker's language basics; safety talks work best in the local language."],
         ["Treating PPE as the first and only control.", "Quoting legal sections you have not checked; ask the company's legal or compliance team."],
         ["Workers coming to you with hazards on their own", "A site walk where you spot ten hazards in ten minutes"]),
    [NSC, DGFASLI, LABOUR, HSEUK, NPTELYT],
    note="This path teaches job skills. For legal duties on a real site, follow your company's compliance team and the current law."))
S.append(step(2, "Hazard identification and risk assessment", "3 weeks",
    [("Core", ["HIRA (hazard identification and risk assessment)", "Job safety analysis (JSA)", "Risk matrix: likelihood x severity", "Hierarchy of controls",
               "Residual risk", "Method statements", "Safety observations and walk-downs"]),
     ("Advanced", ["HAZOP in short", "What-if and checklist reviews", "Bow-tie diagrams in short", "Management of change (MOC)", "Risk registers"])],
    tips(["Write a JSA with the crew who will do the job, not alone at a desk.", "Push every control up the hierarchy before settling for PPE."],
         ["Copying last year's risk assessment without visiting the job.", "Rating every risk 'medium' so nobody has to act."],
         ["A JSA the crew actually uses on the job", "Removing a hazard by changing the method, not adding PPE"]),
    [HSEUK, OSHA, ISO45001, NPTEL],
    milestone="Safety Trainee, Safety Steward"))
S.append(step(3, "Permit to work and safe systems", "2-3 weeks",
    [("Core", ["How a permit-to-work system works", "Hot work permits", "Confined space entry", "Work at height permits", "Electrical isolation and lockout-tagout (LOTO)",
               "Gas testing: oxygen, flammables and toxics", "Permit closure and handover"]),
     ("Advanced", ["Excavation permits", "Simultaneous operations (SIMOPS)", "Isolation certificates", "Permit audits", "Rescue plans for confined spaces and height"])],
    tips(["Visit the job before signing any permit; paper alone is not a check.", "Make sure every permit has a clear end time and is closed at the job."],
         ["Signing permits in the office for jobs you have not seen.", "Allowing entry into a confined space with no attendant or rescue plan."],
         ["A permit audit that finds and fixes gaps", "Zero permit violations in a shutdown"]),
    [HSEUK, OSHA, CSB, CSBYT]))
S.append(step(4, "Construction safety", "3 weeks",
    [("Core", ["Scaffolding: erection, inspection and tags", "Ladders and safe use", "Fall protection: harness, lifelines, guardrails, nets", "Excavation safety",
               "Cranes and lifting operations", "Housekeeping and barricading", "Toolbox talks and induction"]),
     ("Advanced", ["Lifting plans and critical lifts", "Formwork and slab pour safety", "Temporary electrical safety on sites", "Demolition safety in short",
                   "Labour camp welfare and hygiene"])],
    tips(["Check scaffold tags on every round; a missing tag means nobody inspected it.", "Run toolbox talks on yesterday's near misses, not on generic topics."],
         ["Letting workers climb scaffold frames instead of ladders.", "Standing under a suspended load to guide it."],
         ["A month with no falls from height", "A lifting plan the crane crew understands and follows"]),
    [HSEUK, OSHA, NSC, PRAC]))
S.append(step(5, "Fire safety and emergency response", "2 weeks",
    [("Core", ["Fire triangle and fire tetrahedron", "Classes of fire", "Choosing the right extinguisher", "Using an extinguisher: PASS", "Fire detection and alarm systems",
               "Emergency response plan", "Evacuation drills and assembly points"]),
     ("Advanced", ["Fire hydrants and sprinklers in short", "Fire load and storage of flammables", "NBC fire and life safety as a reference", "First aid arrangements and first aiders",
                   "Disaster management: earthquakes and floods in short"])],
    tips(["Time every drill and fix the slowest part next time.", "Walk escape routes weekly; they fill up with material quietly."],
         ["Locked or blocked emergency exits.", "Using water on an electrical or oil fire."],
         ["A drill where everyone is counted at the assembly point fast", "Extinguishers inspected and tagged every month"]),
    [NSC, NDMA, BIS, HSEUK]))
S.append(step(6, "Industrial safety and occupational health", "3 weeks",
    [("Core", ["Chemical handling and storage", "Safety data sheets (SDS)", "GHS hazard pictograms and labels", "Machine guarding", "Noise and hearing protection",
               "Ergonomics and manual handling", "Heat stress and working in hot weather"]),
     ("Advanced", ["Process safety basics", "Pressure vessels and boilers in short", "Industrial hygiene monitoring", "Occupational health checks as a programme",
                   "Electrical safety in plants"])],
    tips(["Keep SDS for every chemical where it is used, in a language workers read.", "Measure noise and heat; do not guess."],
         ["Removing a guard 'just for a minute' to clear a jam while the machine is live.", "Storing incompatible chemicals together."],
         ["A chemical store a visitor can audit without findings", "A heat stress plan with water, shade and rest that cuts complaints"]),
    [OSHA, HSEUK, CSB, CSBYT, NPTEL],
    milestone="Safety Officer, HSE Engineer"))
S.append(step(7, "Incident investigation and safety statistics", "2-3 weeks",
    [("Core", ["Near miss, first aid case, medical treatment case, lost time injury", "Incident reporting and the first 24 hours", "Root cause analysis: 5 Whys",
               "Fishbone diagram", "Corrective and preventive actions (CAPA)", "LTIFR and severity rate", "Leading and lagging indicators"]),
     ("Advanced", ["TRIR and other rates", "Interviewing witnesses", "Evidence: photos, sketches, documents", "Lessons learned and safety alerts", "Monthly HSE reports and dashboards"])],
    tips(["Ask 'why did the system allow this?', not 'who did it?'.", "Close every action with proof, such as a photo or a revised procedure."],
         ["Ending an investigation at 'worker was careless'.", "Hiding near misses to keep the numbers clean."],
         ["An investigation that changes a procedure for good", "Near-miss reporting going up while injuries go down"]),
    [CSB, HSEUK, OSHA, ISO45001],
    milestone="HSE Engineer, Senior Safety Officer"))
S.append(step(8, "HSE management systems and environment", "2-3 weeks",
    [("Core", ["ISO 45001: structure and PDCA", "HSE policy, objectives and plans", "Inspections and audits", "Training needs and records", "Contractor safety management",
               "ISO 14001: aspects and impacts", "Waste management and segregation"]),
     ("Advanced", ["Pollution control consents as a concept", "Environmental monitoring: air, water, noise in short", "Management review", "Legal register as a concept",
                   "Sustainability and ESG reporting in short"])],
    tips(["Link every audit finding to an owner and a date.", "Train supervisors first; they carry safety to the crew every day."],
         ["Building a perfect manual nobody on site reads.", "Mixing hazardous waste with general waste."],
         ["An external audit with no major findings", "A contractor whose safety score improved after your coaching"]),
    [ISO45001, ISO14001, CPCB, NEBOSH, NSC]))

PROJECTS = [
    P("HIRA and JSA pack for a building site", "Prepare a HIRA for a made-up G+5 building site and JSAs for three jobs: scaffold erection, slab pour and welding, with controls by hierarchy."),
    P("Permit-to-work system design", "Design a permit form set (hot work, confined space, height, electrical isolation) with a flow chart, roles and a permit audit checklist."),
    P("Incident investigation report", "Pick a published incident case (for example a public CSB report), rewrite it as an investigation with timeline, 5 Whys, fishbone and CAPA."),
    P("Monthly HSE dashboard", "Build an Excel dashboard for a made-up site: man-hours, LTIFR, near misses, inspections, training hours, open actions and a short commentary."),
]
S.append(projects_step(PROJECTS,
    tips(["Use made-up but realistic sites, crews and numbers.", "Show how each control follows the hierarchy of controls."],
         ["Photos of real workers or sites without permission.", "Copying a template JSA with no job-specific steps."],
         ["A 2-minute video explaining your permit flow", "An investigation that ends in system fixes, not blame"]),
    [ISO45001, CSB], "HSE Engineer (fresher)", demo="Documents, photos or video link"))
S.append(interview_step("Hazard -> Risk -> Control -> Check -> Learn",
    ["HR and self-introduction", "Safety basics and hierarchy of controls", "Permits and high-risk work", "Fire and emergency questions",
     "Incident investigation case", "Explaining your projects and certifications"],
    tips(["Prepare 3 stories: a hazard you spotted, a job you stopped, and an investigation you joined or studied.",
          "Revise LTIFR, permit types, gas testing ranges, extinguisher types and ISO 45001 basics."],
         ["Answering legal questions with guesses; say how you would check the current rule.", "Blaming workers in your examples."],
         ["Explaining how you would get a reluctant supervisor to follow a permit", "Working out a safety rate on the spot"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Keep workplaces safe: hazards and risk assessment, JSA, permits to work, construction and fire safety, industrial safety and health, incident investigation, safety statistics, ISO 45001 and environment basics. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Everyone goes home safe.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech or diploma in any engineering branch, or B.Sc, interested in safety", "time": "4-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a safety steward, supervisor or junior safety officer", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already runs safety on a site or a plant section", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Safety Officer trainee, Safety Steward, Fire and Safety Officer and EHS Executive roles. Construction contractors, refineries, chemical and pharma plants, manufacturing and infra companies hire safety staff across India and the Gulf; a recognised diploma in industrial safety or a NEBOSH or IOSH course helps.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Identify hazards and write HIRA and JSA", "Run a permit-to-work system", "Control construction and work-at-height risks",
               "Plan fire safety and emergency response", "Investigate incidents and report safety statistics",
               "Support ISO 45001 and ISO 14001 systems, audits and training"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("hsebasic", [
    Q("e", "What is the difference between a hazard and a risk?", "A hazard can cause harm; risk is the chance and severity of that harm happening",
      ["They mean exactly the same thing, so safety reports can use either word for any danger", "A hazard is always minor and a risk is always serious", "Risk is the hazard's cost in rupees"],
      "Hazard = source of harm; risk = likelihood x consequence."),
    Q("e", "Which of these is an unsafe condition rather than an unsafe act?", "An open floor edge with no guardrail", ["A worker removing his helmet",
      "A driver speeding inside the plant", "A fitter skipping lockout"], "Conditions are about the workplace; acts are about behaviour."),
    Q("e", "In safety sign colours, a blue circular sign usually means...", "A mandatory action, such as 'wear ear protection'", ["Fire equipment is located here",
      "A prohibited action, such as 'no smoking'", "A safe condition, such as an exit route"], "Blue = mandatory; red = prohibition or fire; green = safe condition."),
    Q("e", "Why is PPE called the last line of defence?", "It protects only the wearer and only if worn right, while the hazard stays", ["It is the cheapest control to buy, so it is used only when the budget has run out",
      "It is used only at the end of a project", "It is required only after an accident"], "Higher controls remove or reduce the hazard itself."),
    Q("m", "Which Indian law brings together many older labour safety laws such as the Factories Act and the BOCW Act?", "The Occupational Safety, Health and Working Conditions Code, 2020",
      ["The Motor Vehicles Act, which covers drivers and vehicles on public roads", "The Indian Contract Act, 1872", "The Consumer Protection Act, 2019"], "The OSH Code consolidates several safety and welfare laws."),
    Q("m", "On which date is National Safety Day observed in India?", "4 March", ["15 August", "1 May", "26 January"],
      "It marks the founding day of the National Safety Council of India."),
    Q("m", "A supervisor says 'we have had no accidents in years, so our site is safe'. What is the best reply?", "Lack of accidents is not proof; look at near misses, inspections and leading indicators",
      ["Agree, and reduce inspections since the record shows the controls are clearly working well", "Ask workers to report fewer near misses", "Remove all safety signs since they are not needed"],
      "Lagging numbers alone hide risk."),
    Q("m", "What does behaviour-based safety focus on?", "Observing and improving how people actually work, with feedback", ["Punishing workers after every mistake so that others learn to be careful",
      "Buying more PPE every month", "Writing longer safety manuals"], "Positive observation and feedback change habits."),
    Q("h", "A manager asks you for the exact legal penalty for a violation. What is the right response?", "Give the safety facts and refer the legal question to the compliance or legal team",
      ["Give the number you remember from your diploma, so the manager gets a quick answer today", "Say there is no penalty for any safety issue", "Copy a figure from an old forum post"],
      "Safety engineers advise on hazards; legal advice needs qualified people and the current law."),
    Q("h", "Why is a safety committee with both management and worker members useful?", "Workers know the real hazards and management can approve fixes, so action is faster",
      ["It lets management avoid talking to workers directly, since the committee passes all messages on", "It replaces the need for risk assessments", "It is only for celebrating safety week"],
      "Participation brings both knowledge and authority."),
])
QS["s2"] = ("hserisk", [
    Q("e", "What is the top level of the hierarchy of controls?", "Elimination", ["PPE", "Administrative controls", "Warning signs"],
      "Order: elimination, substitution, engineering, administrative, PPE."),
    Q("e", "A job safety analysis (JSA) breaks a job into...", "Steps, the hazards in each step and the controls for each", ["Workers' names, their trades and the daily wage for each one",
      "Material quantities and rates", "Drawings and their revisions"], "JSA is step-by-step hazard control."),
    Q("e", "Replacing a solvent-based paint with a water-based one is an example of...", "Substitution", ["Elimination", "PPE", "Administrative control"],
      "A less hazardous material replaces a more hazardous one."),
    Q("e", "Fitting a fixed guard over a moving belt is an example of...", "An engineering control", ["An administrative control", "PPE", "Elimination"],
      "It isolates people from the hazard physically."),
    Q("m", "On a 5 x 5 risk matrix, a hazard has likelihood 4 and severity 5. What is the risk score?", "20", ["9", "25", "1"],
      "Risk = likelihood x severity = 4 x 5 = 20.", chk="4 * 5"),
    Q("m", "After adding controls, likelihood falls from 4 to 2 and severity stays at 5. By what percentage did the risk score fall?", "50%", ["40%", "25%", "60%"],
      "From 20 to 10 is a 50% fall.", chk="F(20 - 10, 20) * 100"),
    Q("m", "Job rotation to limit time in a noisy area is which kind of control?", "Administrative control", ["Engineering control", "Elimination", "Substitution"],
      "It changes how work is organised, not the hazard."),
    Q("m", "A plant wants to change a pump's material to a cheaper type. Which process should be used?", "Management of change (MOC) with a risk review",
      ["No process is needed; it is only a purchase decision for stores", "A fire drill", "A toolbox talk after it is installed"], "Changes can bring new hazards; MOC reviews them first."),
    Q("h", "In a HAZOP study, what do guide words like 'more', 'less' and 'no' do?", "Apply to process parameters to find deviations, their causes and consequences",
      ["Rate how much the plant costs to build and how long the project will take", "Describe the colour of the pipes", "Rank workers by experience"], "Guide word + parameter = deviation to study."),
    Q("h", "The crew says a JSA step is impractical and they do it differently. What should you do?", "Watch the job with them, find a safe practical method and update the JSA",
      ["Insist they follow the written JSA exactly as it is and walk away from the job", "Delete the step so the JSA is shorter", "Let them do it their way with no review"],
      "JSAs must match how work is really done, safely."),
])
QS["s3"] = ("hseptw", [
    Q("e", "What is the purpose of a permit-to-work system?", "To control high-risk jobs with checks, isolations and sign-offs before and after work",
      ["To record workers' attendance at the gate and the hours worked by each contractor's crew", "To book meeting rooms for safety talks", "To list materials that need to be bought"],
      "Permits make sure hazards are controlled before work starts."),
    Q("e", "Which job usually needs a hot work permit?", "Welding near a fuel tank area", ["Typing a report in the office", "Painting with a brush on the ground floor",
      "Sweeping a canteen"], "Hot work = sparks, flames or heat that can ignite."),
    Q("e", "LOTO stands for...", "Lockout-tagout", ["Load-off take-off", "Lift-over tag-on", "Low-oxygen test-out"],
      "Energy is isolated, locked and tagged before work."),
    Q("e", "Who should stay outside a confined space during entry?", "A trained attendant (standby) who keeps contact and can raise the alarm",
      ["Nobody, as long as the entrant carries a charged phone and calls every ten minutes", "Only the permit issuer in the office", "A visitor who happens to be nearby"],
      "The attendant never enters to rescue without the rescue plan."),
    Q("m", "Gas test before confined space entry shows oxygen at 18.0%. What should happen?", "No entry; ventilate and retest, since oxygen is below the usual 19.5% minimum",
      ["Allow entry, since 18% is close to normal air and the job is short, under fifteen minutes", "Allow entry if the worker wears a dust mask", "Allow entry for 10 minutes only"],
      "Oxygen deficiency is a killer; the common safe range is 19.5% to 23.5%."),
    Q("m", "Gas test shows oxygen at 25%. Is that safe for hot work?", "No; oxygen enrichment makes things burn far more easily", ["Yes; more oxygen is always better for the welder's breathing",
      "Yes, if the welder wears gloves", "Only if the fire watch is outside"], "Above about 23.5% oxygen, fire risk rises sharply."),
    Q("m", "A permit was issued for a shift, but work runs into the next shift. What should happen?", "Hand over or revalidate the permit with the new crew and checks",
      ["Continue on the old permit with no changes, since the job itself has not changed at all", "Start a new job without any permit", "Let the night crew decide on their own"], "Permits have time limits and handovers."),
    Q("m", "Why does a hot work job often need a fire watch after the work ends?", "Smouldering material can ignite later, so someone watches for a period after work",
      ["To return the welding machine and cables to the store and sign the issue register", "To check the welder's attendance", "To repaint the welded area"], "Many fires start after the hot work finishes."),
    Q("h", "Two crews have permits in the same area: one for hot work, one for draining a solvent line. What is the issue?", "Conflicting permits (SIMOPS): the solvent vapour can be ignited by the hot work",
      ["No issue, since each crew has its own valid permit signed by its own supervisor", "Only the drain crew needs a helmet", "The hot work crew should work faster"],
      "Permit coordinators must check for conflicts between jobs."),
    Q("h", "An electrician's lock is on an isolator, but the electrician has gone home with the key. What should happen?", "Follow the site's formal lock-removal procedure with checks and authorisation",
      ["Cut the lock, since production is waiting, and inform the electrician the next morning", "Ask any worker to remove it", "Leave it forever and buy a new machine"],
      "Only a controlled process may remove another person's lock."),
])
QS["s4"] = ("hsecon", [
    Q("e", "A green tag on a scaffold usually means...", "Inspected and safe to use", ["Unsafe, do not use it at all", "Under erection", "For materials only"],
      "Green = safe, red = do not use (systems vary; follow the site's)."),
    Q("e", "Which item is part of a personal fall arrest system?", "Full body harness with lanyard and a suitable anchor point", ["A safety helmet with a chin strap and a reflective jacket for the worker",
      "Steel-toe boots", "Reflective jacket"], "Harness, connector and anchor work together."),
    Q("e", "Why should spoil from an excavation be kept back from the edge?", "Its weight can make the trench wall collapse and it can fall on workers", ["It dries faster away from the edge and is easier to load into trucks later",
      "It is easier to measure later", "It looks neater on photos"], "Surcharge near edges causes collapses."),
    Q("e", "What is a tag line used for in lifting?", "To control a swinging load from a safe distance", ["To tie the crane to the ground",
      "To measure the weight of the load before the lift starts", "To mark the crane operator's seat"], "It keeps hands away from the load."),
    Q("m", "Using the 4 to 1 rule, how far from the wall should the base of a ladder be if it rests 6 m up the wall?", "1.5 m", ["3 m", "1 m", "2.5 m"],
      "1 out for every 4 up: 6 / 4 = 1.5 m.", chk="F(6, 4)"),
    Q("m", "A crane's load chart allows 10 t at the planned radius. The load is 8.2 t. What percentage of capacity is that?", "82%", ["18%", "92%", "75%"],
      "8.2 / 10 = 82%; many sites treat lifts this close to capacity as critical lifts needing a detailed plan.", chk="F(82, 100) * 100"),
    Q("m", "Workers on a slab edge clip their harness to a plastic water pipe. What should you do?", "Stop the work and provide a rated anchor or lifeline before they continue",
      ["Allow it since they are at least wearing a harness", "Ask them to hold the pipe tightly", "Remove the harness to avoid tripping"],
      "Anchors must be strong enough to hold a fall."),
    Q("m", "Why are 100% tie-off twin lanyards used when moving on steel structures?", "One hook stays connected while the other is moved", ["They are cheaper than single lanyards and last twice as long",
      "They let two workers share one harness", "They are needed only for carrying tools"], "Continuous attachment prevents gaps in protection."),
    Q("h", "A worker is working 1.5 m below ground in a narrow trench in soft soil with no support. What is the best action?", "Get him out, then shore, bench or slope the trench as per the method before work restarts",
      ["Let him continue, since the trench is shallow and the job will finish within the hour anyway", "Give him a helmet and continue", "Wait for rain to make the soil firmer"],
      "Soft soil can collapse even in shallow trenches."),
    Q("h", "A site has 400 workers and runs one 10-hour shift for 26 days in a month. How many man-hours is that for the month?", "1,04,000 man-hours",
      ["10,400 man-hours", "1,20,000 man-hours", "4,000 man-hours"], "400 x 10 x 26 = 104,000.", chk="400 * 10 * 26"),
])
QS["s5"] = ("hsefire", [
    Q("e", "What are the three sides of the fire triangle?", "Heat, fuel and oxygen", ["Water, sand and foam", "Smoke, flame and ash", "Alarm, exit and drill"],
      "Remove any one and the fire goes out."),
    Q("e", "A Class A fire involves...", "Ordinary solids such as wood, paper and cloth", ["Flammable liquids such as petrol", "Burning metals such as magnesium powder",
      "Only gases such as LPG"], "Class A = solid carbon-based materials."),
    Q("e", "Which extinguisher is commonly used on a fire in a live electrical panel?", "Carbon dioxide (CO2)", ["Water", "Foam", "Wet sand mixed with water"],
      "CO2 does not conduct electricity and leaves no residue."),
    Q("e", "In PASS for using an extinguisher, the first S stands for...", "Squeeze the handle", ["Shout for help", "Stand on a chair", "Spray at the smoke"],
      "Pull, Aim, Squeeze, Sweep."),
    Q("m", "Why should water not be used on a burning oil fire?", "Water sinks and turns to steam, spreading burning oil", ["Water is too costly to waste",
      "Water cools the oil too slowly, so the fire takes longer to go out", "Water puts out only paper fires by law"], "Use foam, dry powder or CO2 as suitable."),
    Q("m", "An evacuation drill took 6 minutes against a target of 4. What is the overrun as a percentage of the target?", "50%", ["33%", "20%", "150%"],
      "2 / 4 = 50%.", chk="F(6 - 4, 4) * 100"),
    Q("m", "At the assembly point after an alarm, what is the most important first task?", "Head count against the list of people on site", ["Taking group photos for the drill report",
      "Restarting the machines", "Collecting lunch boxes"], "Missing people must be known fast for rescue."),
    Q("m", "A store keeps thinner drums next to the welding bay. What is the right fix?", "Move flammables to a proper store away from ignition sources", ["Cover the drums with a cloth",
      "Weld faster near the drums", "Put up a large no-smoking sign near the drums and the bay"], "Separate fuel from heat."),
    Q("h", "Which item on a fire extinguisher check shows it is ready to use?", "Pressure gauge in the green zone, seal and pin intact, and valid inspection tag",
      ["Shiny paint, a new label and a place on the wall near the main door", "It is kept inside a locked cupboard", "It was bought in the last month"], "Monthly checks confirm readiness."),
    Q("h", "In the fire tetrahedron, which fourth element is added to the triangle?", "The chemical chain reaction", ["Water vapour from the fuel", "Carbon dioxide", "Nitrogen"],
      "Some agents, such as dry chemical powders, work by breaking the chain reaction."),
])
QS["s6"] = ("hseind", [
    Q("e", "How many sections does a GHS-format safety data sheet (SDS) have?", "16", ["8", "12", "20"],
      "GHS SDS have 16 standard sections."),
    Q("e", "What is the main purpose of a machine guard?", "To stop body parts from reaching moving or dangerous parts", ["To make the machine look new",
      "To reduce the machine's electricity bills and noise", "To hold spare tools"], "Guards separate people from hazards."),
    Q("e", "Which hazard is a GHS flame pictogram warning about?", "Flammable material", ["Toxic to fish", "Gas under pressure", "Corrosive to skin"],
      "The flame symbol marks flammables."),
    Q("e", "Good manual handling practice includes...", "Keeping the load close, bending knees and avoiding twisting", ["Lifting quickly with a bent back so the job is over sooner",
      "Carrying loads above head height", "Twisting while lifting to save time"], "Good posture reduces back injuries."),
    Q("m", "Two machines each produce 90 dB(A) at a point. What is the combined level, to the nearest dB?", "93 dB(A)", ["180 dB(A)", "90 dB(A)", "96 dB(A)"],
      "Decibels add on a log scale: doubling the sound energy adds about 3 dB.", chk="10 * math.log10(2 * 10 ** 9)"),
    Q("m", "Why should acids and alkalis not be stored together?", "They can react violently if they leak and mix", ["They have the same colour labels and workers may confuse the two",
      "They need the same shelf height", "They both expire in a week"], "Segregate incompatible chemicals."),
    Q("m", "A fitter wants to clear a jam with the conveyor running 'just for a second'. What should you insist on?", "Stop and isolate (LOTO) the conveyor before clearing",
      ["Use a longer stick while it runs", "Wear gloves and do it quickly", "Ask a colleague to watch the switch"], "Never reach into live machinery."),
    Q("m", "During a heat wave, which plan best reduces heat stress on an outdoor site?", "Water, shade, rest breaks, shifting heavy work to cooler hours and watching for symptoms",
      ["Longer shifts with fewer days, so that the work and the hot season finish earlier", "Removing breaks to save time", "Only giving workers caps"], "Plan hydration, rest and timing."),
    Q("h", "What does process safety mainly aim to prevent?", "Major accidents such as fires, explosions and toxic releases from loss of containment",
      ["Minor slips and trips in the canteen and on office staircases", "Late attendance of workers", "Paper cuts in the office"], "Process safety focuses on high-consequence events."),
    Q("h", "A worker reports dizziness while using a solvent in a small room. What is the right safety response?", "Move him to fresh air, get first aid or medical help, stop the job and check ventilation and the SDS",
      ["Ask him to continue after a tea break, and open the door a little for some air", "Give him a stronger solvent", "Close the windows to keep dust out"],
      "Treat it as an exposure: person first, then the cause."),
])
QS["s7"] = ("hseinv", [
    Q("e", "On a site, which event counts as a near miss?", "A bundle of rods falls from height and lands beside a worker without hitting anyone", ["A worker cuts a finger and needs stitches at a nearby clinic",
      "A planned fire evacuation drill held at the end of the month", "A complaint from workers about the canteen food quality"], "Near misses are free lessons."),
    Q("e", "A lost time injury (LTI) is usually...", "An injury where the person cannot return to work on the next shift", ["Any first aid case, like a small cut that is cleaned and dressed on site",
      "A near miss reported late", "Property damage with no injury"], "Definitions vary slightly; follow the company's."),
    Q("e", "Which of these is a leading indicator?", "Number of safety inspections completed", ["Number of lost time injuries", "Days lost to injuries",
      "Number of fatalities"], "Leading indicators measure activity before harm."),
    Q("e", "The 5 Whys method helps to...", "Dig past the first cause to a root cause", ["Count the number of witnesses", "Price the damaged equipment",
      "Choose who to blame quickly"], "Keep asking why until a system cause appears."),
    Q("m", "A site worked 1,500,000 man-hours with 3 LTIs. What is the LTIFR per million man-hours?", "2.0", ["0.2", "4.5", "5.0"],
      "3 x 1,000,000 / 1,500,000 = 2.0.", chk="F(3 * 1000000, 1500000)"),
    Q("m", "A site recorded 6 recordable injuries in 800,000 hours. What is the TRIR per 200,000 hours?", "1.5", ["0.75", "3.0", "7.5"],
      "6 x 200,000 / 800,000 = 1.5.", chk="F(6 * 200000, 800000)"),
    Q("m", "120 days were lost to injuries in 1,200,000 man-hours. What is the severity rate per million man-hours?", "100", ["10", "1,000", "144"],
      "120 x 1,000,000 / 1,200,000 = 100.", chk="F(120 * 1000000, 1200000)"),
    Q("m", "An investigation concludes 'worker was careless'. What is wrong with this?", "It stops at blame and misses system causes like training, design or supervision",
      ["Nothing; carelessness explains every accident, so the report is complete and can be closed", "It is too long for a report", "It should name more workers"], "Look for what allowed the error."),
    Q("h", "What should be done first after a serious incident on site?", "Make the area safe, care for the injured and preserve the scene for investigation",
      ["Clean the area fully so work can restart and the client does not see the damage", "Write the final report before talking to anyone", "Post photos on social media"],
      "People first, then secure evidence."),
    Q("h", "Near-miss reports rose from 20 to 60 a month after a campaign, while injuries fell. How should you read this?", "Reporting culture improved; more hazards are being caught and fixed early",
      ["The site became three times more dangerous, so all work should stop until the numbers drop", "Workers are inventing reports for fun", "The campaign failed and should stop"],
      "More reporting with fewer injuries is a good sign."),
])
QS["s8"] = ("hsems", [
    Q("e", "ISO 45001 is an international standard for...", "Occupational health and safety management systems", ["Quality management systems",
      "Information security management systems for company data", "Environmental management systems"], "ISO 9001 is quality; ISO 14001 environment; ISO 27001 information security."),
    Q("e", "In ISO 45001, the improvement cycle the standard is built around is called PDCA. What does it stand for?", "Plan, Do, Check, Act", ["Prepare, Draw, Calculate, Approve", "Permit, Drill, Check, Alarm", "Plan, Deliver, Close, Audit"],
      "The improvement cycle used in ISO management systems."),
    Q("e", "ISO 14001 uses 'aspects and impacts'. An example of an environmental aspect is...", "Diesel spills from a generator", ["The colour of the office walls",
      "The number of meeting rooms", "The company's brand logo"], "An aspect is an activity that can affect the environment."),
    Q("e", "Why are training records kept?", "To show who was trained on what, when, and when refresher training is due", ["To decide workers' salaries and yearly increments based on how many courses they have attended",
      "To fill the office shelves", "To replace the need for supervision"], "Records prove competence and plan refreshers."),
    Q("m", "Which standard did ISO 45001 replace for many organisations?", "OHSAS 18001", ["ISO 9001", "ISO 50001", "ISO 22000"],
      "ISO 45001 (2018) replaced the older OHSAS 18001."),
    Q("m", "A contractor has a poor safety record but the lowest bid. What is a sound approach?", "Assess their safety system before award and set clear HSE requirements and monitoring",
      ["Award it, since price matters most, and deal with any safety problems as they come up on site", "Reject all contractors forever", "Award it but stop all inspections"], "Contractor safety starts at selection."),
    Q("m", "In an internal audit, you find that 12 of 40 sampled permits were not closed properly. What percentage is non-compliant?", "30%", ["12%", "28%", "40%"],
      "12 / 40 = 30%.", chk="F(12, 40) * 100"),
    Q("m", "Used oil and oily rags from a workshop should be...", "Segregated as hazardous waste and sent through an authorised handler", ["Mixed with canteen waste",
      "Burned in the open behind the site, since that removes the oil completely", "Buried in the backfill"], "Hazardous waste needs authorised disposal."),
    Q("h", "In ISO 45001, why is worker consultation and participation stressed?", "Workers know the hazards best, and their input makes controls work in practice",
      ["It lets managers hand over their safety leadership duties fully to the worker representatives", "It is only needed for office staff", "It replaces the need for risk assessment"],
      "Participation is a core requirement of the standard."),
    Q("h", "An audit finds the same housekeeping issue for the third month in a row. What is the best action?", "Find the root cause, assign an owner and a deadline, and check the fix",
      ["Write the same finding again next month, since repeating it shows the audit is consistent", "Remove housekeeping from the checklist", "Blame the cleaning staff in the report"],
      "Repeat findings mean the system fix has not happened."),
])
QS["s9"] = ("hseproj", [
    Q("e", "What makes an HSE project strong in an interview?", "Job-specific hazards, controls by hierarchy, and clear records or numbers",
      ["A generic JSA downloaded from the internet, with the company name and logo changed", "A list of safety slogans with pictures", "Only certificates from courses, with no documents or work shown"],
      "Show real thinking about real jobs."),
    Q("m", "In your incident project, the interviewer asks what the root cause was. What is a strong answer?", "A system cause, such as a missing isolation step in the procedure, with evidence",
      ["The worker was careless on that day and was given a written warning by the supervisor", "Bad luck on that day", "The weather"], "Root causes are about systems."),
    Q("e", "What data should your HSE dashboard use?", "Made-up but realistic numbers, clearly marked as made up", ["A real company's injury data without permission",
      "Random numbers with no units", "Only the final LTIFR with no man-hours"], "Never share real injury data without permission."),
    Q("m", "How should you explain your permit-to-work project?", "Hazard -> risk -> control -> check -> learn, with the permit flow", ["Read the form aloud",
      "Show only the cover page", "Talk only about the layout, printing and paper used for the permit forms"], "A clear structure shows clear thinking."),
    Q("h", "The interviewer asks how your HIRA for a G+5 site changes for a 30-storey tower. What is the best answer?", "More height and lifting risk: tower cranes, climbing formwork, edge protection systems and rescue at height",
      ["Nothing changes except the number of floors, so the same HIRA is copied for each floor", "Only more PPE is needed, because the work is the same at every height above the ground", "Fewer inspections because work is repetitive"],
      "Scale and height change the main hazards."),
])

TASKS = {
    "s1": ["Walk around your college, home building or a workshop and list 15 hazards, marking each as an unsafe act or an unsafe condition.",
           "Make a one-page sheet of common safety signs with their colours and meanings."],
    "s2": ["Write a HIRA for a small workshop with 10 hazards, risk scores before and after controls.",
           "Write a JSA for changing a tube light from a ladder, step by step, with controls."],
    "s3": ["Design a hot work permit form with pre-checks, gas test, fire watch and closure.",
           "Write a confined space entry plan for cleaning a water tank, including attendant duties and a rescue plan."],
    "s4": ["Make a scaffold inspection checklist and use it on any scaffold you can safely see (or in a video).",
           "Prepare a lifting plan for a made-up 5 t load with crane position, radius, capacity check and exclusion zone."],
    "s5": ["Draw a fire evacuation plan for your college floor with exits, extinguishers and the assembly point.",
           "Make an extinguisher selection table for 8 places: office, kitchen, electrical room, store, workshop and others."],
    "s6": ["Read the SDS of a common chemical (for example a thinner) and summarise hazards, PPE, storage and spill response.",
           "Write a heat stress plan for an outdoor site for May and June."],
    "s7": ["Investigate a made-up fall from a ladder: timeline, 5 Whys, fishbone and CAPA with owners and dates.",
           "Build an Excel sheet that works out LTIFR, TRIR and severity rate from monthly man-hours and incidents."],
    "s8": ["Write a one-page HSE policy and 5 measurable HSE objectives for a made-up construction company.",
           "Make an internal audit checklist of 20 points for a site and audit a made-up site report against it."],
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
