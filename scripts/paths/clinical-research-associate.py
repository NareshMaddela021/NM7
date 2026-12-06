#!/usr/bin/env python3
"""Clinical Research Associate: writes the roadmap and quiz JSON.

python3 scripts/paths/clinical-research-associate.py            write both files
python3 scripts/paths/clinical-research-associate.py --verify   also check every number question by running it
"""

import json
import re
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "clinical-research-associate"
TITLE = "Clinical Research Associate"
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


NM7 = [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
       nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")]


def projects_step(time, milestone, projects, tp, resources):
    return {"n": 9, "title": "Projects", "time": time, "milestone": milestone,
            "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
            "projects": projects, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
            "tips": tp, "resources": resources, "id": "s9"}


def interview_step(time, framework, rounds, tp):
    return {"n": 10, "title": "Interview preparation on Nm7", "time": time, "framework": framework,
            "groups": groups(10, [("Rounds", rounds)]), "tips": tp, "resources": NM7, "id": "s10", "milestone": "", "note": ""}


def proj(title, brief):
    return {"id": f"s9-{sl(title)}", "title": title, "brief": brief}


# Q(level, question, correct, [3 wrong], why, chk=None)
# chk: a Python expression that must equal the first number in the correct option.
LV = {"e": "easy", "m": "medium", "h": "hard"}
SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, chk=None, code=""):
    q = q.replace("...", "…")
    return dict(level=LV[level], q=q, correct=correct, wrong=wrong, why=why, chk=chk, code=code)


QS = {}


# ---------------------------------------------------------------- roadmap
# Job skills only: trial processes, ethics, regulations, monitoring and records. No medical advice.

ICHE = web("ICH efficacy guidelines (including E6 GCP)", "https://www.ich.org/page/efficacy-guidelines")
CDSCO = web("CDSCO (Central Drugs Standard Control Organisation)", "https://cdsco.gov.in/")
CTRI = web("Clinical Trials Registry - India (CTRI)", "https://ctri.nic.in/")
ICMR = web("Indian Council of Medical Research (ICMR)", "https://www.icmr.gov.in/")
NIDA = web("Good Clinical Practice course (NIDA Clinical Trials Network, free)", "https://gcp.nihtraining.com/")
GHTC = web("Global Health Training Centre (free GCP and research courses)", "https://globalhealthtrainingcentre.tghn.org/")
JHU = web("Design and Interpretation of Clinical Trials (Coursera, free to audit)", "https://www.coursera.org/learn/clinical-trials")
FDA = web("US FDA: clinical trials guidance documents", "https://www.fda.gov/science-research/clinical-trials-and-human-subject-protection/clinical-trials-guidance-documents")
MEDDRA = web("MedDRA (Medical Dictionary for Regulatory Activities)", "https://www.meddra.org/")
OSM = yt("Osmosis from Elsevier", "osmosis")
SP = yt("Solution Pharmacy", "SolutionPharmacy", "Hindi")

S = []
S.append(step(1, "Clinical research basics", "2 weeks",
    [("Core", ["How a new medicine is developed", "Phases of clinical trials (I to IV)", "Sponsor, CRO, site and investigator", "Roles: CRC, CRA, CTA and data manager",
               "The clinical trial protocol", "Key terms: endpoint, placebo, randomisation, blinding", "Clinical research in India"]),
     ("Advanced", ["Trial designs: parallel and crossover", "BA/BE studies", "Observational and interventional studies", "Medical terminology basics",
                   "Reading a research paper"])],
    tips(["Read one real protocol synopsis on CTRI every week and note its phase, design, endpoints and number of participants.",
          "Build a glossary of trial terms in your own words."],
         ["Thinking CRAs give treatment; CRAs check that the trial follows the protocol, GCP and the rules.", "Memorising terms without knowing why they matter."],
         ["Explaining a protocol's design in two minutes", "Telling a CRC's work from a CRA's in an interview"]),
    [JHU, CTRI, OSM, SP],
    note="CRA jobs reward people who are careful with details, honest, good at writing reports and comfortable working with doctors and site staff."))
S.append(step(2, "Ethics and Good Clinical Practice", "2 weeks",
    [("Core", ["Why GCP exists", "ICH E6 GCP principles", "Rights, safety and well-being of participants", "Ethics committees", "Informed consent process",
               "Vulnerable participants", "Confidentiality"]),
     ("Advanced", ["ICH E6(R3) and risk-based quality", "ICMR national ethical guidelines", "Declaration of Helsinki", "Compensation for trial-related injury (concept)",
                   "Re-consent after protocol changes"])],
    tips(["Complete a free GCP course and keep the certificate.", "Remember the order of priority: participant safety and rights first, then data quality."],
         ["Treating consent as a signature only; it is a process of understanding.", "Sharing participant names or details outside the trial team."],
         ["Spotting a missing page in a consent form during a visit", "Explaining GCP principles with real examples"]),
    [ICHE, NIDA, GHTC, ICMR]))
S.append(step(3, "Indian regulations and trial start-up", "2 weeks",
    [("Core", ["CDSCO and the DCGI", "New Drugs and Clinical Trials Rules, 2019", "CTRI registration", "Ethics committee submissions", "Site feasibility",
               "Site selection", "Essential documents before start"]),
     ("Advanced", ["Clinical trial agreement and budget basics", "Licences to import trial drugs (concept)", "Tracking regulatory submissions",
                   "Global regulators: US FDA and EMA", "Site start-up timelines"])],
    tips(["Keep a start-up tracker per site: documents, submissions, approvals and dates.", "Check that every approval names the right protocol version."],
         ["Enrolling before every approval and registration is in place.", "Losing track of which document version the ethics committee approved."],
         ["A site activated on time with a complete file", "A feasibility report that predicts recruitment well"]),
    [CDSCO, CTRI, ICMR, FDA],
    milestone="Clinical Trial Assistant, Clinical Research Coordinator"))
S.append(step(4, "Site monitoring visits", "2-3 weeks",
    [("Core", ["Types of monitoring visits", "Site qualification visit", "Site initiation visit", "Routine monitoring visit", "Close-out visit",
               "Monitoring visit report", "Follow-up letters and action items"]),
     ("Advanced", ["Risk-based monitoring", "Remote and centralised monitoring", "The monitoring plan", "Site performance metrics", "Managing difficult sites"])],
    tips(["Prepare an agenda and a checklist before every visit and send it to the site.", "Write the visit report within the timeline in your monitoring plan."],
         ["Leaving action items open for months without escalation.", "Doing the site's work for them instead of training them."],
         ["A visit report the project manager can act on in five minutes", "Turning around a slow-recruiting site"]),
    [ICHE, NIDA, GHTC, JHU]))
S.append(step(5, "Source data verification and data quality", "2 weeks",
    [("Core", ["Source documents", "CRFs and eCRFs", "Source data verification (SDV)", "EDC systems", "Query management", "ALCOA+ for clinical data",
               "Protocol deviations"]),
     ("Advanced", ["Source data review (SDR)", "Data cleaning and database lock", "Medical coding awareness: MedDRA and WHO Drug", "Audit trails in EDC",
                   "Data privacy"])],
    tips(["Compare every key data point (consent, eligibility, endpoints, safety) with the source.", "Write queries that are neutral and specific."],
         ["Leading queries that suggest an answer.", "Correcting site data yourself in the EDC."],
         ["Finding an eligibility error before the participant is dosed", "A site with fewer queries after your training"]),
    [ICHE, MEDDRA, NIDA, GHTC],
    milestone="CRA I, In-house CRA"))
S.append(step(6, "Safety reporting", "2 weeks",
    [("Core", ["AE and SAE", "Seriousness criteria", "Causality and expectedness", "SAE reporting timelines", "SUSARs", "Recording AEs in the CRF",
               "Safety follow-ups"]),
     ("Advanced", ["Pharmacovigilance basics", "Reference safety information: the Investigator's Brochure", "The DSMB's role", "Unblinding for safety",
                   "SAE reconciliation"])],
    tips(["Check at every visit that every AE in the source is in the CRF, and every SAE was reported on time.", "Know your study's reporting timelines by heart."],
         ["Confusing 'serious' with 'severe'.", "Judging causality yourself; that is the investigator's call."],
         ["Catching an unreported SAE in hospital records", "An SAE reconciliation with zero mismatches"]),
    [ICHE, CDSCO, MEDDRA, GHTC]))
S.append(step(7, "Investigational product and trial master file", "2 weeks",
    [("Core", ["IP receipt and storage", "Temperature logs and excursions", "IP accountability and dispensing", "Randomisation and IWRS", "Trial master file (TMF)",
               "Investigator site file (ISF)", "Maintaining essential documents"]),
     ("Advanced", ["eTMF systems", "IP return and destruction", "Keeping the blind", "Lab samples and shipping", "Audit-ready files"])],
    tips(["Count IP yourself and reconcile dispensed, returned and remaining stock at each visit.", "File documents in the TMF as you go, not at close-out."],
         ["Ignoring a temperature excursion because 'it was only for a short time'.", "Missing signatures and dates on delegation logs."],
         ["An IP reconciliation that balances to the last tablet", "A TMF that passes a sponsor audit"]),
    [ICHE, NIDA, GHTC, FDA]))
S.append(step(8, "Audits, inspections and CRA skills", "1-2 weeks",
    [("Core", ["Sponsor audits", "Regulatory inspections", "CAPA for site findings", "Communicating with site staff", "Managing time and travel",
               "Writing clear reports", "Escalating to the project manager"]),
     ("Advanced", ["Inspection readiness", "Signs of fraud and misconduct", "Clinical trial metrics", "Working with a CTMS", "Career path: CRC to CRA to CTL"])],
    tips(["Keep a running issues log per site with owner and due date.", "Be polite and firm with sites; escalate early when issues repeat."],
         ["Hiding a site problem from the sponsor to avoid conflict.", "Writing vague reports like 'some issues found'."],
         ["A site that passes an inspection with no major findings", "Spotting data that looks too perfect"]),
    [ICHE, CDSCO, FDA, GHTC],
    milestone="Clinical Research Associate, Senior CRA"))

PROJECTS = [
    proj("Mock monitoring visit report",
         "Write a routine monitoring visit report for a made-up site: attendees, enrolment status, SDV done, findings, protocol deviations, IP status and action items with due dates."),
    proj("Informed consent checklist and process note",
         "A checklist a CRA uses to review consent at a site (versions, signatures, dates, copies, re-consent) and a one-page note on a good consent process."),
    proj("SAE case narrative and reporting timeline",
         "For a made-up SAE, write a short narrative, fill a reporting timeline under the study's rules and list what the CRA checks at the next visit."),
    proj("Site feasibility and recruitment tracker",
         "A sheet comparing 5 made-up Indian sites on patient pool, staff, past performance and start-up time, plus a recruitment tracker with screen failure rate."),
]
S.append(projects_step("2-3 weeks", "CTA / CRC / In-house CRA (fresher)", PROJECTS,
    tips(["Use made-up sites, participants and data, and say so on the first page.", "Use participant IDs, never names, even in made-up examples."],
         ["Copying a company's confidential templates.", "Vague findings with no action, owner or date."],
         ["A 2-minute video walking through your visit report", "Comments from a working CRA on one project, fixed"]),
    [ICHE, CTRI]))
S.append(interview_step("1 week", "Situation -> Rule (protocol, GCP, regulation) -> What you checked -> Action -> Follow-up",
    ["HR and self-introduction", "Clinical research and GCP basics", "Indian regulations awareness", "Monitoring and SDV situations",
     "Safety reporting questions", "Explaining your own projects"],
    tips(["Practise explaining the types of monitoring visits and what you do in each.", "Prepare a story of finding and fixing an error, using the framework."],
         ["Giving medical opinions; stick to process and rules.", "Saying you would fix site data yourself."],
         ["Walking through an SAE from site awareness to reporting", "Explaining how you would handle a site that keeps missing visits"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Help run trials of new medicines: trial basics, GCP and ethics, Indian rules and start-up, monitoring visits, source data checks, safety reporting, trial drugs and files, and audits. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Participants first, data right, every visit.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Pharm, Pharm.D, M.Pharm, life sciences, biotech or nursing graduate", "time": "4-5 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a CRC, CTA, data coordinator or in pharmacovigilance", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already monitors sites or coordinates trials", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: many CRAs start as Clinical Research Coordinators, Clinical Trial Assistants or In-house CRAs. Also apply for clinical data and pharmacovigilance roles. CROs and pharma companies in Bengaluru, Hyderabad, Mumbai, Pune, Ahmedabad and Chennai hire freshers.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Explain trial phases, designs and roles", "Apply GCP and informed consent rules", "Follow Indian trial rules and start up a site",
               "Plan and report monitoring visits", "Verify source data and manage queries", "Check safety reporting, IP and trial files"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS["s1"] = ("crabasic", [
    Q("e", "What does a CRA mainly do?", "Monitors trial sites to check the protocol, GCP and rules are followed",
      ["Treats trial participants and prescribes the trial medicine to them", "Sells the trial medicine to pharmacies and hospitals once the trial ends", "Designs the drug's packaging"],
      "CRAs oversee site conduct and data quality."),
    Q("e", "Which phase usually tests a new drug in a small group, often healthy volunteers, for safety and dosing?", "Phase I",
      ["Phase III", "Phase IV", "Phase II"], "Phase I focuses on safety and dose."),
    Q("e", "A CRO is...", "A contract research organisation that runs trial work for sponsors",
      ["A central regulatory office", "A clinical records officer", "A company that sells trial drugs to retail pharmacies across India"], "Sponsors often hire CROs."),
    Q("e", "A placebo is...", "A dummy treatment with no active drug, used for comparison",
      ["A stronger version of the trial drug given to the sickest participants", "A type of consent form", "A lab test"],
      "Placebos help show the drug's real effect."),
    Q("m", "Phase IV studies happen...", "After the drug is approved and on the market", ["Before any human testing", "Before Phase III, as a final check on dosing in a small group of patients", "Before Phase I"],
      "Phase IV is post-marketing."),
    Q("m", "In a double-blind trial, who does not know which treatment each participant gets?", "Both the participants and the investigators",
      ["Only the participants; the investigators and site staff always know", "Only the sponsor", "Nobody is blinded"], "Double-blind hides it from both."),
    Q("m", "What is a primary endpoint?", "The main outcome the trial is designed to measure",
      ["The last day on which a participant can join the trial at a site", "The hospital's exit", "The final payment"],
      "Endpoints define what success means."),
    Q("m", "A BA/BE study usually compares...", "How a generic and a reference product are absorbed",
      ["Prices of two brands", "Prices and packaging of two brands sold in the same pharmacy chain", "Packaging colours"], "Bioavailability and bioequivalence."),
    Q("h", "In a crossover design, each participant...", "Receives both treatments in sequence, often with a washout in between",
      ["Gets one treatment only and stays on it for the whole study", "Changes sites every month", "Chooses their own drug"],
      "Each person acts as their own control."),
    Q("h", "A protocol plans 300 participants across 12 sites. If enrolment is equal, how many per site?", "25", ["30", "24", "36"],
      "300 / 12 = 25.", chk="F(300, 12)"),
])
QS["s2"] = ("craethics", [
    Q("e", "GCP stands for...", "Good Clinical Practice", ["General Clinical Procedure", "Good Care Policy", "Global Clinical Protocol"],
      "GCP is the ethical and scientific standard for trials."),
    Q("e", "The top priority under GCP is...", "The rights, safety and well-being of participants",
      ["Finishing recruitment as fast as possible", "Keeping the sponsor's costs low and the timelines on track", "Publishing quickly"], "Participants come before science and speed."),
    Q("e", "An ethics committee reviews a trial to...", "Protect participants' rights, safety and well-being",
      ["Decide the sponsor's marketing budget for the new drug", "Hire site staff", "Set drug prices"], "ECs approve and oversee trials."),
    Q("e", "Informed consent must be taken...", "Before any trial procedure", ["After the first dose", "At the end of the trial", "Only if the participant asks"],
      "No procedure before consent."),
    Q("m", "During a visit you see a consent form signed after the screening blood test. What is it?", "A serious GCP issue to report and correct",
      ["A small filing matter that the site can fix later at close-out", "Normal practice", "Not your concern"],
      "Procedures before consent violate GCP."),
    Q("m", "A participant wants to leave the trial. What applies?", "They can withdraw at any time without giving a reason",
      ["They must finish the trial once they have signed the consent form", "They pay a penalty", "They need the sponsor's approval"],
      "Withdrawal is a basic right."),
    Q("m", "The protocol is amended with a new risk. What must happen for enrolled participants?", "Re-consent with the approved updated form",
      ["Nothing until the trial ends", "Only inform the sponsor; participants already consented once", "Tell them verbally only"], "Participants must learn new information."),
    Q("m", "Which document sets out India's national ethical guidelines for health research?", "ICMR National Ethical Guidelines",
      ["The GST Act", "The Companies Act, as amended for pharma companies", "The Factories Act"], "ICMR publishes them."),
    Q("h", "ICH E6(R3) puts more stress on...", "Risk-based, proportionate quality management",
      ["More paper copies of every record kept at the site", "Removing ethics review", "Monitoring every data point at 100%"],
      "R3 focuses on what matters most for quality."),
    Q("h", "A participant cannot read. What is a GCP-compliant way to take consent?", "An impartial witness is present during the whole discussion and signs",
      ["A relative signs instead and the participant does not need to be told", "Skip consent", "The investigator signs for them"],
      "An impartial witness protects the participant."),
])
QS["s3"] = ("crareg", [
    Q("e", "Which body approves clinical trials of new drugs in India?", "CDSCO, headed by the DCGI", ["FSSAI", "RBI", "The state health ministry where the site is, with no central approval"],
      "CDSCO is the central licensing authority."),
    Q("e", "CTRI is...", "India's public registry of clinical trials", ["A drug price list", "A chain of trial hospitals run by the government in each state", "A CRO"], "Trials must be registered on CTRI."),
    Q("e", "Site feasibility checks...", "Whether a site has the patients, staff and facilities for the trial",
      ["Whether the site's canteen and parking can handle visiting monitors", "The site's share price", "The CRA's travel budget"],
      "Feasibility predicts site performance."),
    Q("e", "Which rules govern new drug trials in India today?", "New Drugs and Clinical Trials Rules, 2019",
      ["Factories Act, 1948", "Consumer Protection Act, 2019, with its rules for medicines", "Motor Vehicles Act"], "These rules cover clinical trials in India."),
    Q("m", "When must a trial be registered on CTRI?", "Before the first participant is enrolled", ["After the trial ends", "Only if published", "Within a year of starting, once early results are available"],
      "Registration comes before enrolment."),
    Q("m", "Ethics committees reviewing trials in India must be...", "Registered with the Central Licensing Authority",
      ["Run only by the sponsor's own employees", "Located in Delhi and approved only by the DCGI's office in person", "Paid by participants"], "EC registration is required."),
    Q("m", "Which document is usually needed before a site can start?", "Ethics committee approval of the protocol and consent form",
      ["The final study report", "The data management plan signed after the last participant's visit", "The close-out letter"], "Approvals come first."),
    Q("m", "A site's start-up tracker shows EC approval on version 2 but the site has version 3. What should you do?", "Stop use of version 3 until it is approved",
      ["Let the site use version 3, since it is the newest", "Ignore it", "Approve it yourself"], "Only approved versions may be used."),
    Q("h", "A site received approval on 3 March and the first participant was enrolled on 14 April 2026. How many days from approval to first enrolment?", "42",
      ["41", "43", "45"], "28 days left in March plus 14 in April = 42.", chk="(date(2026, 4, 14) - date(2026, 3, 3)).days"),
    Q("h", "Five sites each expect to screen 8 patients a month with a 25% screen failure rate. How many randomised per month in total?", "30",
      ["40", "10", "32"], "5 x 8 = 40 screened; 75% pass = 30.", chk="5 * 8 * F(75, 100)"),
])
QS["s4"] = ("cramon", [
    Q("e", "A site initiation visit (SIV) is done to...", "Train the site on the protocol and procedures before enrolment",
      ["Close the site and collect unused trial drug at the end", "Hire the investigator", "Pay the site"], "SIV prepares the site."),
    Q("e", "A close-out visit happens...", "At the end of the trial at that site", ["Before enrolment starts", "At every monthly visit, to close that month's data and files", "When the CRA changes"],
      "COV closes the site properly."),
    Q("e", "A monitoring visit report records...", "What was checked, findings and actions with owners and dates",
      ["The CRA's travel expenses and hotel bills for the trip", "The site's staff salaries", "Participants' home addresses"],
      "The report documents oversight."),
    Q("e", "A follow-up letter to the site lists...", "Findings and action items from the visit", ["The CRA's leave plan", "The sponsor's drug prices and the site's payment schedule for the year", "Hospital menus"],
      "Sites need written actions."),
    Q("m", "Risk-based monitoring means...", "Focusing monitoring effort on the data and processes that matter most",
      ["Visiting every site every week and checking every page at 100%", "No monitoring at all", "Monitoring only by phone"],
      "It targets critical data and risks."),
    Q("m", "During a routine visit, the investigator is never available. What should you do?", "Document it, discuss with site staff and escalate if it continues",
      ["Sign documents on the investigator's behalf", "Ignore it", "Close the site at once"], "Investigator oversight is required."),
    Q("m", "A site qualification visit checks...", "Whether the site can run the trial", ["The final data", "Monthly payments made to the site for completed visits", "Drug destruction"],
      "It happens before site selection."),
    Q("m", "Your monitoring plan says reports are due 10 working days after a visit on Monday 2 March 2026. When is the report due (weekends off, no holidays)?", "Monday 16 March",
      ["Thursday 12 March", "Friday 13 March", "Wednesday 18 March"], "10 working days after Monday 2 March is Monday 16 March.", chk=None),
    Q("h", "A site has 4 open action items from 3 visits ago. What is the best step?", "Escalate to the project manager with a plan and due dates",
      ["Close them in the system to keep the metrics looking good", "Wait another visit", "Do the work for the site"], "Repeat issues need escalation."),
    Q("h", "You planned 100% SDV on 40 participants but have finished 30. What percentage is done?", "75%", ["70%", "30%", "80%"],
      "30 / 40 = 75%.", chk="F(30, 40) * 100"),
])
QS["s5"] = ("crasdv", [
    Q("e", "Source documents are...", "The original records where data were first recorded",
      ["The CRF pages after the data manager has cleaned them", "The protocol", "The sponsor's budget"], "Hospital notes and lab reports are examples."),
    Q("e", "SDV means...", "Comparing CRF data with source documents", ["Site document vault", "Safety data value, a score of how safe the trial drug is", "Study drug verification"],
      "SDV checks data accuracy."),
    Q("e", "EDC stands for...", "Electronic data capture", ["Ethics document centre", "Early drug candidate, a new molecule before human testing", "External data checker"],
      "EDC systems hold eCRFs."),
    Q("e", "A data query asks the site to...", "Clarify or correct a data point", ["Pay a fine", "Enrol more patients to make up for the ones who dropped out", "Change the protocol"],
      "Queries clean the data."),
    Q("m", "Which query is written well?", "'Weight recorded as 7 kg on 12 March; please check against source.'",
      ["'Weight is wrong, change it to 70 kg as it should be.'", "'Fix this.'", "'??'"], "Neutral, specific queries; never lead."),
    Q("m", "A site enrolled a participant who did not meet an inclusion criterion. What is it?", "A protocol deviation to report and assess",
      ["A minor note that can be fixed quietly in the eCRF later", "Normal", "A data entry choice"], "Eligibility breaches are important deviations."),
    Q("m", "You find an error in the eCRF. Who corrects it?", "Site staff, after you raise a query", ["You, directly in the EDC", "The sponsor's sales team", "The data manager at the sponsor, without telling the site"],
      "CRAs query; sites correct."),
    Q("m", "A CRA raised 120 queries on 2,400 data points. What is the query rate?", "5%", ["0.5%", "2%", "20%"],
      "120 / 2,400 = 5%.", chk="F(120, 2400) * 100"),
    Q("h", "MedDRA is used to...", "Code medical terms such as adverse events in a standard way",
      ["Calculate site payments and investigator fees each month", "Randomise participants into treatment groups at the site", "Track drug shipments"], "MedDRA standardises terms."),
    Q("h", "Data in the source look identical for many participants, with the same times and values. What should a CRA do?", "Treat it as a possible data integrity issue and escalate",
      ["Praise the site for very neat and consistent work", "Ignore it", "Delete the duplicate entries in the EDC so the data look clean"], "Too-perfect data can signal fabrication."),
])
QS["s6"] = ("crasafe", [
    Q("e", "An adverse event (AE) is...", "Any unwanted medical event in a participant, related to the drug or not",
      ["Only an event proven to be caused by the trial drug", "A protocol amendment", "A site visit"], "AEs are recorded whatever the cause."),
    Q("e", "Which makes an AE 'serious'?", "It needs or prolongs hospital stay", ["It is mild", "It lasts one hour", "It happens at night while the participant is at home"],
      "Hospitalisation is a seriousness criterion."),
    Q("e", "SUSAR stands for...", "Suspected unexpected serious adverse reaction", ["Standard unit safety and risk", "Site update summary and report", "Serious unusual site audit result"],
      "SUSARs need expedited reporting."),
    Q("e", "Who judges whether an AE is related to the trial drug at the site?", "The investigator", ["The CRA", "The participant's employer", "The pharmacy"],
      "Causality is a medical judgement by the investigator."),
    Q("m", "'Severe' and 'serious' in AE reporting...", "Mean different things: severity is intensity, seriousness is about outcome",
      ["Mean the same thing and can be used one for the other", "Are both only about abnormal lab values found during a visit", "Apply only to deaths"],
      "A severe headache may not be serious."),
    Q("m", "Under India's NDCT Rules, 2019, the investigator should report an SAE within...", "24 hours of becoming aware of it", ["7 days", "30 days", "At the next scheduled monitoring visit by the CRA"],
      "Initial SAE reports are due within 24 hours."),
    Q("m", "Expectedness of an adverse reaction is judged against...", "The reference safety information, such as the Investigator's Brochure",
      ["The participant's own opinion about what they expected to feel", "News reports and social media posts about the drug", "The CRA's notes"], "RSI defines what is expected."),
    Q("m", "During SDV you find a hospital admission in the notes with no SAE report. What should you do?", "Raise it with the investigator at once so it is assessed and reported",
      ["Wait for the next routine visit to raise it", "Report it yourself as the investigator", "Ignore it"], "Unreported SAEs are serious findings."),
    Q("h", "The site learned of an SAE at 10:00 on 5 May. What is the latest time for the 24-hour report?", "10:00 on 6 May", ["10:00 on 5 May", "23:59 on 5 May", "10:00 on 12 May"],
      "24 hours after awareness."),
    Q("h", "SAE reconciliation compares...", "SAEs in the safety database with those in the clinical database",
      ["SAE counts in two different trials run by the same sponsor", "Trial costs with the budgets agreed in the site contract", "Staff lists with training records"], "Both databases must match."),
])
QS["s7"] = ("craip", [
    Q("e", "IP in a clinical trial means...", "Investigational product", ["Intellectual property", "Internet protocol", "Inpatient"],
      "IP is the trial drug or comparator."),
    Q("e", "The investigator site file (ISF) holds...", "The site's essential trial documents", ["The site's tax records", "Staff salaries", "The hospital's tax, salary and canteen records for the year"],
      "The ISF mirrors parts of the TMF."),
    Q("e", "IWRS is commonly used for...", "Randomisation and drug assignment", ["Paying staff", "Booking the CRA's flights and hotels for site visits", "Writing reports"],
      "Interactive web response systems assign treatment."),
    Q("e", "A temperature log for IP shows...", "Storage temperatures over time", ["Participants' body temperature", "Room bookings", "Staff attendance"],
      "IP must stay within its storage range."),
    Q("m", "IP must be stored at 2-8 C, but the logger showed 11 C for 3 hours. What should the site do?", "Quarantine the IP, report the excursion and wait for the sponsor's decision",
      ["Use it, since three hours is too short to matter", "Throw it away immediately", "Put it in a freezer"], "Do not use until assessed."),
    Q("m", "A participant should take 2 tablets a day for 28 days. 60 were dispensed and 6 returned. What is compliance?", "96.4%",
      ["90.0%", "100.0%", "93.3%"], "Taken = 54; expected = 56; 54 / 56 = 96.4%.", chk="F(60 - 6, 2 * 28) * 100"),
    Q("m", "The TMF is...", "The full set of essential trial documents for the sponsor", ["A temperature monitoring form", "A travel management file listing every CRA visit and expense", "A training manual"],
      "TMF shows the trial was run properly."),
    Q("m", "A site received 200 tablets, dispensed 150 and has 40 left with no return records. How many are unaccounted for?", "10",
      ["50", "40", "0"], "200 - 150 - 40 = 10.", chk="200 - 150 - 40"),
    Q("h", "Why should the CRA avoid seeing the randomisation list in a blinded trial?", "To protect the blind and avoid bias",
      ["Because the list is too long for the CRA to read on a visit", "Because it is optional", "Because sites keep it secret from sponsors"], "Blinding protects the results."),
    Q("h", "A delegation log lists a nurse doing consent, but she has no GCP training record in the ISF. What should you do?", "Raise it as a finding and ensure training is done and filed",
      ["Ignore it if the nurse is experienced", "Remove her name from the delegation log yourself and tell no one", "Train her and back-date the record"], "Only trained, delegated staff may do tasks."),
])
QS["s8"] = ("craaud", [
    Q("e", "A sponsor audit is...", "An independent check of trial conduct by the sponsor's quality team",
      ["A routine visit by the CRA to check data each month", "A tax audit", "A participant visit"], "Audits are separate from monitoring."),
    Q("e", "A CTMS is used to...", "Track trial sites, visits and metrics", ["Store hospital bills", "Run payroll and leave records for hospital staff", "Diagnose patients"],
      "Clinical trial management systems hold operational data."),
    Q("e", "When should a CRA escalate a site issue?", "When it is serious or keeps repeating", ["Never", "Only at close-out", "Only if the site agrees in writing that it is a problem"],
      "Early escalation protects participants and data."),
    Q("e", "A CAPA for a site finding includes...", "The root cause, a fix, steps to prevent repeats and a check",
      ["Only an apology letter from the site staff to the sponsor", "A fine", "A new CRA"], "CAPA closes findings properly."),
    Q("m", "A site screened 80 people and randomised 52. What is the screen failure rate?", "35%", ["65%", "28%", "52%"],
      "28 failed; 28 / 80 = 35%.", chk="F(80 - 52, 80) * 100"),
    Q("m", "A site recruited 18 participants in 6 months. What is its monthly recruitment rate?", "3", ["6", "2", "4"], "18 / 6 = 3.", chk="F(18, 6)"),
    Q("m", "Which is a sign of possible misconduct at a site?", "Signatures on many forms that look copied", ["A busy clinic", "A new coordinator joining after the old one resigned", "A change of address"],
      "Copied signatures need investigation."),
    Q("m", "Which writing style suits a visit report?", "Clear facts: what was checked, what was found, who acts, by when",
      ["Long stories with opinions about site staff and their attitude", "Only short bullet points with no details, owners or dates", "Emojis and slang"],
      "Reports must be factual and actionable."),
    Q("h", "An inspector asks a site coordinator a question she cannot answer. What should she do?", "Say she will find the record and come back",
      ["Make up a likely answer so the inspection moves on", "Call the CRA to answer", "Refuse to answer"], "Never guess with inspectors."),
    Q("h", "A CRA manages 6 sites, each needing one monitoring visit every 6 weeks. How many visits in a 12-week quarter?", "12", ["6", "18", "24"],
      "Each site needs 2 visits in 12 weeks; 6 x 2 = 12.", chk="6 * F(12, 6)"),
])
QS["s9"] = ("craproj", [
    Q("e", "What makes a CRA project convincing in an interview?", "Correct GCP terms, clear findings and actions with owners and dates",
      ["A long report full of general theory about clinical research", "Only a GCP certificate and a list of courses you completed", "A copied template"], "Show work a CRA really does."),
    Q("m", "Which line about your mock visit report is strongest?", "Wrote a visit report with 6 findings, each with owner and due date",
      ["Know monitoring well", "Interested in clinical research and keen to learn monitoring", "Read about visit reports"], "Specific work is believable."),
    Q("e", "How should participants appear in your project documents?", "By made-up participant IDs only", ["By real names", "By initials and date of birth, so the reader can follow each case", "By photos"],
      "Confidentiality applies even in practice work."),
    Q("m", "How should you explain your SAE case project?", "Situation, rule, what you checked, action and follow-up",
      ["Read the narrative aloud word by word from start to end", "Give your medical opinion", "Talk only about the template"],
      "Use the framework; avoid medical opinions."),
    Q("h", "The interviewer asks how your recruitment tracker would help a struggling site. What is the best answer?",
      "Show the screen failure reasons and agree a plan with the site",
      ["Tell the site to enrol anyone who comes", "Close the site at once", "Change the eligibility criteria yourself"], "Use data to support the site."),
])

TASKS = {
    "s1": ["Pick 3 trials on CTRI and write, for each, the phase, design, endpoints, sample size and sponsor.",
           "Make a one-page chart of trial roles (sponsor, CRO, CRA, CRC, investigator, EC) and who reports to whom."],
    "s2": ["Complete a free GCP course and write 5 things you learnt, each with a site example.",
           "Write a checklist for reviewing an informed consent form at a site."],
    "s3": ["Make a site start-up tracker with documents, submissions, approvals and dates for 3 made-up sites.",
           "Write a feasibility questionnaire with 12 questions for a made-up diabetes trial site."],
    "s4": ["Write an agenda and checklist for a routine monitoring visit.",
           "Write a follow-up letter to a made-up site with 5 findings and action items."],
    "s5": ["Write 6 neutral, specific data queries for made-up CRF errors.",
           "Make a protocol deviation log with 5 made-up deviations, each classified and with actions."],
    "s6": ["Make a one-page guide comparing AE, SAE and SUSAR with examples and reporting steps.",
           "Write an SAE reporting timeline for a made-up case with every party and deadline under the study's rules."],
    "s7": ["Make an IP accountability log for 5 made-up participants and reconcile dispensed, returned and remaining stock.",
           "Write a checklist for reviewing an investigator site file."],
    "s8": ["Build a site metrics sheet for 6 made-up sites: screened, randomised, screen failure rate, queries and open actions.",
           "Write a CAPA for a made-up audit finding (consent taken by untrained staff)."],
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


def first_num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", s.replace(",", ""))
    return (F(m.group(0)), len(m.group(0).split(".")[1]) if "." in m.group(0) else 0) if m else (None, 0)


def add_days(d, n):
    return d + timedelta(days=n)


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            c = x["chk"]
            if not c:
                continue
            qid = f"{key}-{i + 1}"
            got = F(eval(c, {"F": F, "date": date, "add_days": add_days}))  # noqa: S307 - our own constant expressions
            want, dp = first_num(x["correct"])
            tol = F(1, 2 * 10 ** dp) + F(1, 10 ** 9)
            ok = want is not None and abs(got - want) <= tol
            for w in x["wrong"]:
                wn, _ = first_num(w)
                same_unit = re.sub(r"[\d.,]+", "#", w) == re.sub(r"[\d.,]+", "#", x["correct"])
                if wn is not None and abs(wn - got) <= tol and same_unit:
                    ok = False
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {qid}: got {float(got)!r} want {x['correct']!r}")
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
    total = 0
    for sid, (key, qs) in QS.items():
        for x in qs:
            assert len({o.strip() for o in [x["correct"], *x["wrong"]]}) == 4 and len(x["wrong"]) == 3, x["q"]
            total += 1
            longest += len(x["correct"]) > max(len(w) for w in x["wrong"])
    assert longest <= 0.4 * total, f"right answer is the longest in {longest}/{total}"
    return longest, total


if __name__ == "__main__":
    quiz = build_quiz()
    lg, tot = self_check(quiz)
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(quiz, indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS, "longest-right", f"{lg}/{tot}")
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
