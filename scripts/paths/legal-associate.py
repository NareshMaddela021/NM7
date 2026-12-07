#!/usr/bin/env python3
"""Legal Associate (LLB): writes the roadmap and quiz JSON.

python3 scripts/paths/legal-associate.py            write both files
python3 scripts/paths/legal-associate.py --verify   also check every number question by running it
"""

import json
import re
import sqlite3
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "legal-associate"
TITLE = "Legal Associate (LLB)"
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



# ---------------------------------------------------------------- roadmap

INDIACODE = web("India Code (official text of central and state Acts)", "https://www.indiacode.nic.in/")
SCI = web("Supreme Court of India (judgments, cause lists)", "https://www.sci.gov.in/")
ECOURTS = web("eCourts Services (case status, orders, cause lists)", "https://ecourts.gov.in/")
EFILING = web("eCourts e-filing portal", "https://efiling.ecourts.gov.in/")
KANOON = web("Indian Kanoon (free judgment search)", "https://indiankanoon.org/")
LEGIS = web("Legislative Department, Ministry of Law and Justice", "https://legislative.gov.in/")
BCI = web("Bar Council of India (rules, AIBE)", "https://www.barcouncilofindia.org/")
NALSA = web("NALSA (legal aid)", "https://nalsa.gov.in/")
MHA = web("Ministry of Home Affairs (new criminal laws)", "https://www.mha.gov.in/")
SWAYAM = web("SWAYAM free courses (search: law)", "https://swayam.gov.in/")
NJDG = web("National Judicial Data Grid", "https://njdg.ecourts.gov.in/")
PLAIN = web("Plain language guidelines", "https://www.plainlanguage.gov/guidelines/")
MEITY = web("MeitY (Digital Personal Data Protection Act)", "https://www.meity.gov.in/")

S = []
S.append(step(1, "The Indian legal system for a working associate", "2 weeks",
    [("Core", ["What a legal associate does in a firm or chamber", "The Constitution and the three organs of the State", "Court hierarchy: Supreme Court, High Courts, district courts",
               "Tribunals and their role", "Sources of law: statutes, rules, judgments", "Bar Council enrolment and the AIBE", "New criminal laws: BNS, BNSS and BSA from 1 July 2024"]),
     ("Advanced", ["Law firm vs chamber vs in-house legal team", "Central and state laws", "Delegated legislation: rules, regulations, notifications", "Legal aid and Lok Adalats",
                   "Practice areas: litigation, corporate, IP, tax, labour"])],
    tips(["Read one Supreme Court judgment summary a day and note the court, the question and the answer.", "Learn which court or tribunal hears which kind of matter."],
         ["Citing the IPC, CrPC or Evidence Act for events on or after 1 July 2024 without checking the new law.", "Treating a news report as the text of a judgment."],
         ["Explaining the court hierarchy in a 2-minute chat with a client", "Knowing which old section maps to which new one for your practice area"]),
    [INDIACODE, LEGIS, MHA, BCI, NALSA, yt("NPTEL", "nptelhrd")],
    note="This path covers job skills for associates who help advocates. It is not legal advice; always check the current text of the law and the senior's instructions."))
S.append(step(2, "Legal research", "3 weeks",
    [("Core", ["Finding the current text of an Act", "Searching judgments by issue", "Reading a judgment: facts, issues, reasoning, decision", "Ratio decidendi and obiter dicta",
               "Binding and persuasive precedent", "Citations and law reports", "Writing a research note"]),
     ("Advanced", ["Checking whether a judgment is overruled or followed", "Amendments and their dates", "Using paid databases well", "Legislative history and reports",
                   "Research using AI tools and verifying every result"])],
    tips(["Always read the full judgment, not only the headnote or a summary.", "Note the bench strength; a larger bench's view binds a smaller one."],
         ["Citing a judgment you have not checked for later reversal.", "Pasting AI-written case names without opening the actual judgment."],
         ["A one-page research note your senior can use in court", "Finding the latest binding judgment on a narrow point"]),
    [INDIACODE, KANOON, SCI, SWAYAM, yt("NPTEL", "nptelhrd")],
    milestone="Legal Intern, Junior Associate (research)"))
S.append(step(3, "Legal drafting basics", "3 weeks",
    [("Core", ["Plain, precise legal language", "Structure of a pleading", "Legal notice", "Affidavit", "Vakalatnama", "Plaint and written statement", "Applications and their prayers"]),
     ("Advanced", ["Writ petitions: structure", "Replies and rejoinders", "Lists of dates and synopsis", "Drafting with templates safely", "Proof-reading and indexing a paper book"])],
    tips(["Start every draft with a list of dates and the exact relief sought.", "Number paragraphs and keep one idea per paragraph."],
         ["Copying a template without changing names, dates and facts.", "Long sentences that hide the main point."],
         ["A legal notice that is clear, firm and accurate", "A list of dates the senior uses as-is in court"]),
    [PLAIN, INDIACODE, ECOURTS, SWAYAM]))
S.append(step(4, "Contracts and commercial documents", "3 weeks",
    [("Core", ["Essentials of a valid contract", "Parts of a contract", "Key clauses: term, payment, termination", "Indemnity and limitation of liability", "Confidentiality and NDAs",
               "Dispute resolution and arbitration clauses", "Stamping and execution basics"]),
     ("Advanced", ["Redlining and comparing drafts", "Force majeure", "Governing law and jurisdiction", "E-signatures and electronic records", "Contract checklists and playbooks"])],
    tips(["Read the whole contract once before you mark anything.", "Keep a clause checklist for each type of contract you review."],
         ["Changing a client's commercial terms without flagging it.", "Leaving blanks or wrong party names in the final copy."],
         ["A redline with short comments a client understands", "Catching a one-sided indemnity before signing"]),
    [INDIACODE, KANOON, PLAIN, yt("NPTEL", "nptelhrd")],
    milestone="Legal Associate (contracts)"))
S.append(step(5, "Court procedure and litigation support", "3 weeks",
    [("Core", ["Stages of a civil suit", "Stages of a criminal case under the BNSS", "Filing, scrutiny and objections", "Cause lists and case status", "Court fees and stamp papers: concept",
               "Limitation: why dates matter", "Court etiquette and dress"]),
     ("Advanced", ["E-filing and virtual hearings", "Caveats", "Interim applications", "Appeals and revisions: concept", "Preparing a brief and a court file"])],
    tips(["Check the cause list every evening for the next day's matters.", "Keep a diary of every date, order and next step."],
         ["Missing a filing deadline because the date was in someone's head.", "Arguing with court staff instead of fixing the objection."],
         ["A court file a senior can pick up and argue from", "Getting an objection cured the same day"]),
    [ECOURTS, EFILING, NJDG, SCI]))
S.append(step(6, "Corporate, compliance and due diligence support", "2-3 weeks",
    [("Core", ["Due diligence: what and why", "Company law basics for lawyers", "Employment documents", "Intellectual property basics", "Consumer complaints: process",
               "Property documents: title and encumbrance basics", "Data protection basics"]),
     ("Advanced", ["Data room review and issue lists", "Regulatory filings: concept", "Arbitration process basics", "Corporate notices and resolutions", "Compliance calendars"])],
    tips(["Make an issue list as you read: document, issue, risk, suggested fix.", "Ask the senior early when a document is missing."],
         ["Saying 'no issues' when you have not seen all documents.", "Mixing up versions of the same document."],
         ["A clean due diligence report with risk ratings", "Spotting a missing approval in a property chain"]),
    [web("Ministry of Corporate Affairs", "https://www.mca.gov.in/"), web("Intellectual Property India", "https://ipindia.gov.in/"), MEITY, yt("Labour Law Advisor", "LabourLawAdvisor", "Hindi")]))
S.append(step(7, "Client handling, ethics and professional conduct", "1-2 weeks",
    [("Core", ["Client confidentiality", "Conflicts of interest", "Bar Council rules on conduct", "No soliciting or advertising for work", "Taking instructions and notes",
               "Time sheets and billing", "Updating clients in writing"]),
     ("Advanced", ["Managing deadlines across matters", "Handling difficult clients", "Working with seniors and partners", "Pro bono and legal aid work", "Keeping files and records"])],
    tips(["Confirm instructions by email after every client call.", "Record time daily; memory at month-end is poor."],
         ["Discussing a client's matter with friends or on social media.", "Promising a client a result."],
         ["A client update that is short, clear and on time", "Flagging a conflict before taking a new matter"]),
    [BCI, NALSA, PLAIN, SWAYAM]))
S.append(step(8, "Legal tech and practice management", "1-2 weeks",
    [("Core", ["eCourts services and case status", "E-filing portals", "Document management and naming", "Case diaries and reminders", "Using Word well: styles, track changes, comments",
               "Research databases", "Using AI tools safely and checking their output"]),
     ("Advanced", ["Contract management tools", "Data privacy in legal work", "Virtual hearings set-up", "Templates and clause libraries", "Simple trackers in Excel"])],
    tips(["Use one file-naming rule: date, matter, document, version.", "Set two reminders for every deadline."],
         ["Uploading client documents to unknown free tools.", "Filing an AI draft without reading every line and citation."],
         ["A matter tracker that never misses a date", "Finding any document in your files in 30 seconds"]),
    [ECOURTS, EFILING, MEITY, web("Microsoft Word help", "https://support.microsoft.com/en-us/word"), yt("Kevin Stratvert", "KevinStratvert")],
    milestone="Legal Associate"))

PROJECTS = [
    {"id": "s9-research-memo", "title": "Research memo",
     "brief": "A 2-page research note on a made-up client question (for example, a consumer complaint about a delayed flat), citing current law from India Code and judgments you have read in full."},
    {"id": "s9-legal-notice-and-reply", "title": "Legal notice and reply",
     "brief": "Draft a legal notice for a made-up unpaid invoice of ₹3,40,000 and a reply from the other side, with a list of dates."},
    {"id": "s9-contract-review-redline", "title": "Contract review and redline",
     "brief": "Review a sample service agreement, redline 10 clauses with comments and write a one-page summary of risks for a made-up client."},
    {"id": "s9-matter-tracker", "title": "Matter and deadline tracker",
     "brief": "A spreadsheet tracker for 15 made-up matters with court, case number, next date, stage, tasks and reminders, plus a weekly report."},
]
S.append({"n": 9, "title": "Projects", "time": "2-3 weeks", "milestone": "Legal Associate (fresher)",
          "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Use made-up clients and facts; never real client papers.", "Cite only law and judgments you have checked in the original."],
                       ["Submitting drafts copied from the internet.", "Citing repealed sections for current events."],
                       ["A 2-minute video walking through your redline", "A research note with a clear answer on page one"]),
          "resources": [INDIACODE, KANOON], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Facts -> Issue -> Law -> Application -> Conclusion -> Next steps",
          "groups": groups(10, [("Rounds", ["HR and self-introduction", "Legal research task", "Drafting test", "Law basics and current changes",
                                            "Situation questions: deadlines, ethics and clients", "Explaining your own projects"])]),
          "tips": tips(["Practise a 30-minute drafting test: a legal notice or a short reply.", "Know the new criminal laws and when they came into force."],
                       ["Bluffing a section number; say you would check India Code.", "Talking about cases you have not read."],
                       ["Explaining a judgment you read in full and why it matters", "Showing a redline you made and the risks you found"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Help lawyers with research, drafting and cases: the legal system, research, drafting, contracts, court procedure, due diligence, ethics and legal tech. Job skills only, not legal advice. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Read it in full, check it twice, file it on time.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "LLB (3-year or 5-year) final-year student or graduate", "time": "5-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already interning or working with an advocate, firm or legal team", "time": "3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already handles research, drafting and court work", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Junior Associate, Legal Executive, Legal Researcher, Contract Analyst and Paralegal roles. Law firms, chambers, company legal teams and legal process outsourcing firms hire LLB freshers; clear the AIBE to practise in court.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Find the current law and the binding judgments on a point", "Write research notes seniors can use", "Draft notices, affidavits and basic pleadings",
               "Review and redline contracts", "Support filings and track every court date", "Handle clients with confidentiality and care"],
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
QS["s1"] = ("labasic", [
    Q("e", "Which law replaced the Indian Penal Code from 1 July 2024?", "The Bharatiya Nyaya Sanhita, 2023",
      ["The Bharatiya Sakshya Adhiniyam, 2023", "The Bharatiya Nagarik Suraksha Sanhita, 2023", "The Code of Civil Procedure, 1908"],
      "BNS replaced the IPC; BNSS replaced the CrPC; BSA replaced the Evidence Act."),
    Q("e", "Which law replaced the Code of Criminal Procedure from 1 July 2024?", "The Bharatiya Nagarik Suraksha Sanhita, 2023",
      ["The Bharatiya Nyaya Sanhita, 2023", "The Bharatiya Sakshya Adhiniyam, 2023", "The Limitation Act, 1963"], "BNSS deals with criminal procedure."),
    Q("e", "Which is the highest court in India?", "The Supreme Court of India",
      ["The High Court of each state, for its own state", "The National Consumer Disputes Redressal Commission", "The district court of the capital"],
      "The Supreme Court is the apex court."),
    Q("e", "What must a law graduate generally clear, after enrolment with a State Bar Council, to get a certificate of practice?", "The All India Bar Examination (AIBE)",
      ["The Common Law Admission Test (CLAT)", "The UPSC civil services exam", "The CA foundation exam"], "AIBE is run by the Bar Council of India."),
    Q("m", "Which law replaced the Indian Evidence Act, 1872?", "The Bharatiya Sakshya Adhiniyam, 2023",
      ["The Information Technology Act, 2000", "The Bharatiya Nyaya Sanhita, 2023", "The Indian Contract Act, 1872"], "BSA governs evidence from 1 July 2024."),
    Q("m", "An offence happened in May 2024 and the trial is running now. Why must you check carefully which criminal law applies?",
      "The old codes generally govern events and proceedings that began before 1 July 2024, under the savings rules",
      ["The new laws apply to every case from 1 July 2024, whatever the date of the offence or the stage of the trial", "Old cases are closed automatically under the new laws", "The date never matters in criminal law"],
      "Transition and savings provisions decide which law applies; check them for each matter."),
    Q("m", "Which of these is delegated legislation?", "Rules made by a ministry under powers given by an Act",
      ["An Act passed by Parliament and signed by the President of India", "A Supreme Court judgment", "An article in the Constitution"], "Rules, regulations and notifications are made under a parent Act."),
    Q("m", "What does a Lok Adalat mainly do?", "Settles disputes by agreement between the parties",
      ["Hears criminal trials for serious offences and passes sentences", "Makes new laws for states", "Registers companies and partnerships"], "Lok Adalats work on settlement."),
    Q("h", "Under Article 141 of the Constitution, whose declared law is binding on all courts in India?", "The Supreme Court's",
      ["Any High Court's, on all other High Courts", "The Law Commission's", "The Attorney General's opinions"], "Article 141 makes the Supreme Court's law binding on all courts."),
    Q("h", "A client asks which court hears a writ petition about a state government order. Where are such writs usually filed?", "The High Court, under Article 226",
      ["The district court, under the CPC", "The Lok Adalat", "The police station"], "High Courts hear writs under Article 226; the Supreme Court under Article 32."),
])
QS["s2"] = ("laresearch", [
    Q("e", "Where can you find the official text of central Acts online for free?", "India Code",
      ["A law student's blog", "A news website", "A social media page"], "India Code is the official repository."),
    Q("e", "What is the ratio decidendi of a judgment?", "The legal reason necessary for the decision",
      ["Remarks the judge made in passing while discussing the facts", "The list of advocates who appeared", "The date the judgment was signed"], "The ratio is the binding part."),
    Q("e", "What are obiter dicta?", "Remarks made in passing that are not needed for the decision",
      ["The binding rule of the case that lower courts must follow in every later matter", "The facts agreed by both parties", "The final order on costs"], "Obiter can persuade but does not bind."),
    Q("e", "Why should you not rely only on a headnote?", "It is a summary by the reporter, not the court's own words, and can be wrong",
      ["Headnotes are secret notes of the judges and cannot be cited or read by advocates", "Headnotes are secret and cannot be cited", "Headnotes are written by the losing party"], "Read the judgment itself."),
    Q("m", "A 2-judge bench and a 5-judge bench of the Supreme Court took different views on the same point. Which generally binds?", "The 5-judge bench",
      ["The 2-judge bench, because it is newer", "Whichever the client prefers", "Neither; the High Court decides"], "A larger bench's view binds smaller benches."),
    Q("m", "You find a perfect 2005 High Court judgment for your point. What should you check before citing it?", "Whether it was later overruled, reversed or the law amended",
      ["Only the number of pages", "Whether the judge who wrote it has since retired or moved to another High Court", "Whether it was reported in a newspaper"], "Check the judgment is still good law."),
    Q("m", "An AI tool gives you three case names on your point. What should you do?", "Find and read each judgment in an official or trusted source before using it",
      ["Paste them into the draft as given", "Use only the one with the longest name", "Ask the AI tool whether it is sure, and cite them if it says yes with confidence"], "AI tools can invent cases; verify every citation."),
    Q("m", "How should a research note for a senior begin?", "With the question and a short answer, then the law and reasons",
      ["With a long history of the Act and every amendment made to it since it was passed", "With every case found, in date order", "With the student's personal opinion"], "Busy seniors need the answer first."),
    Q("h", "Your research note must be within 1,500 words. The draft has 2,280 words. By what percentage must you cut it?", "About 34.2%",
      ["About 52%", "About 66%", "About 25%"], "780 / 2,280 = 34.2%.", chk="F(2280 - 1500, 2280) * 100"),
    Q("h", "A High Court judgment from another state supports your point in a matter in your state's courts. How is it treated?", "As persuasive, not binding",
      ["As binding on your state's High Court", "As having no value at all", "As binding on the Supreme Court"], "Other High Courts' judgments persuade but do not bind."),
])
QS["s3"] = ("ladraft", [
    Q("e", "What is a vakalatnama?", "A document authorising an advocate to act for a party in a case",
      ["A court's final decree", "A police report of an offence, sent to the magistrate for further action", "A notice from the tax department"], "It is filed to appear for a client."),
    Q("e", "What is an affidavit?", "A written statement of facts sworn or affirmed before an authorised person",
      ["An unsigned draft of a contract kept on file by the advocate for the client's record", "A judge's order on costs", "A letter from a client to a friend"], "False affidavits have serious consequences."),
    Q("e", "In a civil suit, what is the plaint?", "The document by which the plaintiff starts the suit",
      ["The defendant's written reply to the suit, filed after summons are served", "The judge's final judgment", "The list of court holidays"], "The defendant replies with a written statement."),
    Q("e", "What does the 'prayer' in a petition or application state?", "The exact relief asked from the court",
      ["The list of witnesses and documents the party wants to rely on", "The advocate's fees", "The names of witnesses"], "The prayer must be clear and complete."),
    Q("m", "What should come first when preparing a pleading from a client's papers?", "A list of dates and events built from the documents",
      ["The prayer, written from memory of the client's first meeting, so the relief is fixed early", "The advocate's signature", "The court fee calculation"], "Dates organise facts and reveal gaps."),
    Q("m", "Which sentence is better legal drafting?", "The Respondent did not pay the invoice dated 5 January 2026 for ₹2,40,000.",
      ["The Respondent most shockingly and deliberately failed to pay the huge amounts due on time.", "Some money was not paid at some point.", "The other side is a cheat."],
      "Precise, factual and dated."),
    Q("m", "You use a firm template for a legal notice. What is the biggest risk?", "Old names, dates or amounts left over from an earlier matter",
      ["The font and spacing being too modern for a formal court document", "The notice being too short", "Using paragraph numbers"], "Check every detail against this matter."),
    Q("m", "Who usually replies to a plaint with a written statement?", "The defendant",
      ["The plaintiff", "The court clerk", "The police"], "The defendant answers the plaint."),
    Q("h", "A notice received on 10 March 2026 asks for a reply within 15 days, counting from the day after receipt. What is the last day?", "25 March 2026",
      ["24 March 2026", "26 March 2026", "31 March 2026"], "Excluding the first day, 15 days after 10 March is 25 March.", chk="(date(2026, 3, 10) + timedelta(days=15)).day"),
    Q("h", "A paper book has an index of 6 documents with 12, 8, 25, 4, 16 and 9 pages, starting at page 1. On which page does the 5th document begin?", "50",
      ["49", "66", "65"], "12 + 8 + 25 + 4 = 49 pages before it, so it starts at page 50.", chk="12 + 8 + 25 + 4 + 1"),
])
QS["s4"] = ("lacontract", [
    Q("e", "Which is an essential of a valid contract under the Indian Contract Act, 1872?", "Free consent of competent parties",
      ["A stamp paper of at least ₹1,000 and signatures of two witnesses", "Signature in blue ink", "A lawyer's signature"], "Offer, acceptance, consideration, free consent, capacity and lawful object."),
    Q("e", "What does a confidentiality clause do?", "Stops a party from sharing the other's confidential information",
      ["Fixes the price of the contract and the dates on which each payment falls due", "Ends the contract at once", "Names the court for disputes"], "NDAs and confidentiality clauses protect information."),
    Q("e", "What is redlining?", "Marking changes to a draft so others see what was added or removed",
      ["Cancelling a signed contract by striking it out with red ink and initials", "Printing a contract in colour", "Signing a contract in red"], "Track changes is the usual tool."),
    Q("e", "What does a termination clause set out?", "How and when a party can end the contract, and what happens after",
      ["Who drafted the contract", "The colour of the company logo", "The names of the lawyers who drafted the contract and their office addresses"], "Termination clauses avoid fights at exit."),
    Q("m", "What does an indemnity clause usually do?", "Makes one party cover the other's losses from stated events",
      ["Fixes the date of signing", "Allows either party to delay payment when its own cash flow is tight", "Sets the font size of the contract"], "Indemnities shift risk; read them carefully."),
    Q("m", "A force majeure clause covers…", "Events beyond a party's control, such as floods or war, that stop performance",
      ["Late payment because a party forgot", "Price changes the parties dislike, or late payment because a party forgot", "A party changing its mind"], "It excuses or suspends duties for listed events."),
    Q("m", "A client's draft says liability is capped at 'fees paid in the last 12 months'. Fees are ₹1,50,000 a month and 8 months have been paid. What is the cap today?", "₹12,00,000",
      ["₹18,00,000", "₹1,50,000", "₹6,00,000"], "8 x 1,50,000 = 12,00,000.", chk="8 * 150000"),
    Q("m", "Two drafts of an agreement are circulating. What is the safest practice?", "Name versions clearly and compare them before sending any further changes",
      ["Edit whichever copy opens first and send it out quickly so the deal moves on", "Merge them from memory", "Send both to the client to choose"], "Version control prevents agreed points being lost."),
    Q("h", "A contract with a minor (under 18) for a loan is generally…", "Void",
      ["Valid if the amount is small", "Valid if signed on stamp paper", "Valid if the minor's friend signs"], "A minor's agreement is void under Indian contract law."),
    Q("h", "A clause says disputes go to arbitration seated in Mumbai and the contract is governed by Indian law. What is the 'seat' mainly about?",
      "The legal home of the arbitration, which decides which courts supervise it",
      ["Where the arbitrator likes to sit", "The city where the parties live, which decides the language of the hearing", "The language of the contract"], "The seat fixes the supervising courts."),
])
QS["s5"] = ("lacourt", [
    Q("e", "What is a cause list?", "The list of cases listed for hearing in a court on a day",
      ["The list of reasons a case was filed, attached to the plaint", "The court's yearly budget", "The list of judges retiring"], "Check it daily for your matters."),
    Q("e", "Where can you check a case's status and orders online in most district courts?", "eCourts Services",
      ["The company's website", "The railway enquiry site", "The GST portal"], "eCourts gives status, orders and cause lists."),
    Q("e", "What is a caveat in civil practice?", "A notice asking the court to hear you before passing any order in a case expected against you",
      ["A request to the court to transfer a case to another district", "A type of court fee", "A final judgment"], "A caveat avoids surprise orders without hearing."),
    Q("e", "What happens when the registry raises an objection to a filing?", "The defect must be cured and the papers refiled",
      ["The case is listed before the judge at once and the registry fixes the defect itself", "The judge decides it the same day", "The other party pays a fine"], "Objections are fixed at scrutiny."),
    Q("m", "Why does limitation matter so much in litigation?", "A suit filed after the limitation period is liable to be dismissed, even if the other side does not raise it",
      ["It only decides the court fee payable and the number of copies to be filed", "It is about the length of the plaint", "It applies only to criminal cases"], "Courts must check limitation."),
    Q("m", "The next date in a matter is 14 days away and the senior needs a brief 3 days before. Today is day 0. By which day must the brief be ready?", "Day 11",
      ["Day 14", "Day 3", "Day 17"], "14 - 3 = day 11.", chk="14 - 3"),
    Q("m", "Under the new criminal laws, which code sets out the procedure for investigation and trial?", "The BNSS",
      ["The BNS", "The BSA", "The CPC"], "BNSS is the procedure code; BNS defines offences; BSA is evidence."),
    Q("m", "What should a court diary entry record after a hearing?", "Date, what happened, the order, the next date and the next task",
      ["Only the opposing advocate's name and the time you spent waiting outside the court", "Only the time spent waiting", "Only the opposing advocate's name"], "A complete diary keeps the matter on track."),
    Q("h", "A senior asks you to file an interim application on a matter listed tomorrow. The registry closes in 2 hours. What do you do first?",
      "Check the format and documents needed, prepare and verify the papers, and file early enough to cure objections",
      ["Wait until tomorrow morning and mention the application orally to the judge without filing it", "File without the affidavit to save time", "Ask the client to file it"], "Plan for scrutiny time."),
    Q("h", "Before suing the government in a civil court, which step is usually needed under the CPC?", "A prior notice to the government under section 80",
      ["A complaint to the police station of the area where the government office is located", "Approval from the Lok Adalat", "Nothing at all"], "Section 80 CPC requires prior notice, subject to its exceptions."),
])
QS["s6"] = ("ladd", [
    Q("e", "What is legal due diligence?", "Reviewing documents to find legal risks before a deal",
      ["Filing a suit in a hurry before the other party can file one first", "Arguing a bail matter", "Drafting a will for free"], "It feeds the deal's risk and pricing."),
    Q("e", "What is an encumbrance on property?", "A charge or claim such as a mortgage or lien on it",
      ["The registered value of the property for stamp duty", "The property's postal code", "The name of the architect"], "Encumbrances affect a clean title."),
    Q("e", "Which law protects digital personal data in India?", "The Digital Personal Data Protection Act, 2023",
      ["The Indian Contract Act, 1872", "The Bharatiya Nyaya Sanhita, 2023", "The Arbitration and Conciliation Act, 1996"], "DPDP Act governs digital personal data."),
    Q("e", "A trademark protects…", "Brand names, logos and signs that identify goods or services",
      ["Inventions, new machines and processes that are new and useful", "Land and buildings", "Bank deposits"], "Patents protect inventions; trademarks protect brands."),
    Q("m", "What should an issue list in a due diligence report contain?", "Document, issue, risk level and suggested fix",
      ["Only the list of documents that look fine, so the client is reassured", "Only the client's name", "Only page counts"], "A clear format lets clients act."),
    Q("m", "A company's documents are missing a board resolution for a large loan. What should you do?", "Flag it as an issue and ask for the resolution or a confirmation",
      ["Assume it exists", "Draft a resolution yourself and add it to the data room so the file is complete", "Ignore it"], "Never assume missing approvals."),
    Q("m", "In a data room of 420 documents, you have reviewed 294. What share is done?", "70%",
      ["30%", "42%", "64%"], "294 / 420 = 70%.", chk="F(294, 420) * 100"),
    Q("m", "Where should a consumer complaint about a defective product usually be filed?", "Before the consumer commission with the right jurisdiction",
      ["Before the Supreme Court directly, as consumer cases are of national importance", "At the company's head office only", "At the income tax office"], "Consumer commissions hear such complaints."),
    Q("h", "A property title chain has 4 sales over 30 years, but one sale deed is unregistered. Why is this a red flag?",
      "An unregistered sale deed may not transfer title, breaking the chain",
      ["It only means the stamp duty was lower, which the buyer can pay later", "It makes the property tax-free", "It is normal and needs no comment"], "Flag breaks in the chain for the senior."),
    Q("h", "A client's app collects users' phone numbers and locations. What is a sensible first step for the legal team?",
      "Map what data is collected, why, and with what notice and consent, then check gaps against the DPDP framework",
      ["Delete the app", "Ignore it as only big companies are covered", "Copy a well-known app's privacy policy and publish it on the website the same day"], "Start with a data map."),
])
QS["s7"] = ("laethics", [
    Q("e", "A friend asks about a client's case at dinner. What should you do?", "Politely decline; client matters are confidential",
      ["Share the facts but not the names, since that keeps the client anonymous", "Share everything; it is a friend", "Post a short summary online"], "Confidentiality covers all client information."),
    Q("e", "Under Bar Council rules, can advocates advertise or solicit work?", "No; soliciting and advertising for work are not allowed",
      ["Yes, with billboards, paid ads and social media promotions, like any business", "Yes, if they are new", "Yes, on TV only"], "Advocates may not solicit work."),
    Q("e", "What is a conflict of interest?", "When acting for one client could harm another client or your own interest",
      ["A difference of opinion between two advocates in the same firm on a legal point", "A disagreement with court staff", "A fight between two judges"], "Check conflicts before taking matters."),
    Q("e", "Why confirm a client's instructions by email after a call?", "So there is a written record of what was agreed",
      ["To increase the bill by adding time for each email sent to the client", "Because calls are not allowed", "To avoid talking to the client again"], "Written records prevent misunderstandings."),
    Q("m", "A client asks you to promise they will win. What do you say?", "No one can promise a result; explain the strengths, risks and next steps",
      ["Promise a win to keep them happy, since clients want confidence from their lawyers", "Say yes if they pay more", "Refuse to talk about the case"], "Never promise outcomes."),
    Q("m", "You find the other side in a new matter is an existing client of the firm. What should you do?", "Tell your senior at once so a conflict check is done before any work",
      ["Start work now and mention it to the senior later, once the draft is ready", "Keep it to yourself", "Call the other side to ask"], "Conflicts must be cleared first."),
    Q("m", "Your time sheet shows 1 h 15 min, 2 h 30 min and 45 min on a matter. What is the total time?", "4.5 hours",
      ["4 hours", "3.5 hours", "5 hours"], "1.25 + 2.5 + 0.75 = 4.5.", chk="F(5, 4) + F(5, 2) + F(3, 4)"),
    Q("m", "The firm bills an associate's time at ₹3,000 an hour. You worked 4.5 hours on a matter. What is the time charge?", "₹13,500",
      ["₹12,000", "₹15,000", "₹10,500"], "4.5 x 3,000 = 13,500.", chk="F(9, 2) * 3000"),
    Q("h", "A senior asks you to backdate a document. What should you do?", "Refuse politely and explain it is improper, and escalate if pressed",
      ["Do it quietly", "Do it but keep a copy", "Do it quietly but keep a copy of the original date in your own records"], "Integrity matters more than convenience."),
    Q("h", "You realise you missed a filing deadline yesterday. What is the right step?",
      "Tell your senior at once and help find the remedy, such as a condonation application",
      ["Hide it and hope no one notices", "Hide it, file the papers today and hope that no one notices the date", "Backdate the papers"], "Early disclosure limits damage."),
])
QS["s8"] = ("latech", [
    Q("e", "Which is a good file name for a draft?", "2026-03-12 ABC v XYZ - Reply - v3",
      ["final reply draft new - use this one (2)", "doc1", "reply latest"], "Date, matter, document and version."),
    Q("e", "In Word, which feature shows each edit to a draft?", "Track changes",
      ["Word count", "Page colour", "Spell check"], "Track changes shows insertions and deletions."),
    Q("e", "What should you do with an AI-written draft before it goes out?", "Read every line and check every fact and citation",
      ["Send it as it is", "Change only the font", "Add a signature and file"], "You are responsible for what is filed."),
    Q("e", "Where would you file a case online in many courts?", "The eCourts e-filing portal",
      ["A social media page", "An email to the judge", "A messaging group"], "Use the official e-filing system."),
    Q("m", "A free online tool asks you to upload a client's agreement to 'summarise' it. What should you do?", "Use only tools your firm has approved for client data",
      ["Upload it after deleting the client's name on the first page", "Upload it, since free tools are widely used and the summary saves hours", "Email it to your personal account first"], "Client confidentiality applies to tools too."),
    Q("m", "How many reminders should you set for an important filing deadline?", "At least two, well before the date",
      ["None, memory is enough", "One on the day itself", "Only after the date passes"], "Layered reminders catch misses."),
    Q("m", "A tracker shows 18 matters: 6 listed this week, 4 awaiting filing and the rest at evidence stage. How many are at evidence stage?", "8",
      ["10", "12", "6"], "18 - 6 - 4 = 8.", chk="18 - 6 - 4"),
    Q("m", "Before a virtual hearing, what should you check?", "The link, audio, video, documents open and a quiet, formal setting",
      ["Only your phone battery and whether the judge has joined", "Only the weather", "Nothing; it is informal"], "Treat a virtual hearing like a court room."),
    Q("h", "In a 'compare documents' result, you see a changed number in a payment clause that no one discussed. What do you do?",
      "Flag it to the senior and the other side and confirm the agreed figure",
      ["Accept it silently, since the other side probably had a reason for it", "Change it back without telling anyone", "Delete the clause"], "Unexplained changes must be raised."),
    Q("h", "Your matter tracker's 'days to next date' column should turn red within 7 days. Today is 1 April 2026 and the next date is 6 April 2026. Should it be red?", "Yes, 5 days left",
      ["No, 7 days left", "No, 9 days left", "Yes, 0 days left"], "6 April - 1 April = 5 days, within 7.", chk="(date(2026, 4, 6) - date(2026, 4, 1)).days"),
])
QS["s9"] = ("laproj", [
    Q("e", "What makes a research memo project convincing?", "A clear question, a short answer and law you have checked in full",
      ["Many pages of copied headnotes from several databases, with no answer", "Only case names with no reasons", "A summary from a blog"], "Show careful research."),
    Q("m", "Which line about your contract review project is strongest?", "Redlined a 12-page service agreement with 10 comments and a 1-page risk summary",
      ["Did a detailed contract project during my law school internship last year", "Know contract law", "Interested in corporate law"], "Specific details make it believable."),
    Q("e", "What facts should your legal notice project use?", "Made-up but realistic facts, with a note saying so",
      ["A real client's papers from your internship, with the names blacked out", "A friend's family dispute", "No facts at all"], "Never share real client papers."),
    Q("m", "How should you present your research memo in an interview?", "Facts -> issue -> law -> application -> conclusion -> next steps",
      ["Read it aloud word by word, so the interviewer hears every point you made", "Only show the case list", "Talk about your marks"], "A clear structure shows clear thinking."),
    Q("h", "The interviewer asks how your 15-matter tracker would work for a firm with 600 matters. What is the best answer?",
      "Move to practice management software with alerts and roles, keeping the same fields and checks",
      ["Make 40 copies of the same sheet and give one to each associate in the firm", "Say big firms do not track dates", "Say it would work the same"], "Show you know how tools scale."),
])

TASKS = {
    "s1": ["Make a one-page chart of the Indian court hierarchy with 2 examples of matters each court or tribunal hears.",
           "Make a table of 10 commonly used IPC, CrPC or Evidence Act provisions and their new BNS, BNSS or BSA counterparts, using official sources only."],
    "s2": ["Find and read in full one recent Supreme Court judgment; write a one-page note: facts, issue, decision, ratio and one obiter.",
           "Pick a narrow question (for example, delay in a flat handover) and write a 1-page research note citing the Act from India Code and 2 judgments you have read."],
    "s3": ["Draft a legal notice for a made-up unpaid invoice with a list of dates and a clear demand.",
           "Draft an affidavit and a short application with a precise prayer for a made-up matter, then proof-read and index them."],
    "s4": ["Review a sample NDA and redline 5 clauses with short comments for the client.",
           "Make a contract review checklist for service agreements with 15 points."],
    "s5": ["Look up 3 cases on eCourts Services and note their stage, last order and next date.",
           "Prepare a court file index and a hearing note for a made-up civil matter."],
    "s6": ["Make a due diligence issue list template and fill it with 8 made-up issues from a company's documents.",
           "Write a one-page data map for a made-up app: data collected, purpose, notice and consent."],
    "s7": ["Write a client update email after a hearing: what happened, next date, next steps, in under 150 words.",
           "Keep a time sheet for a week of study or internship work in 15-minute units and total it."],
    "s8": ["Set up a matter tracker in Excel with next dates, stages, tasks and a red flag for dates within 7 days.",
           "Create a folder and file-naming system for 3 made-up matters and write the rules on one page."],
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
                got = F(eval(c, {"F": F, "date": date, "timedelta": timedelta, "workday": workday}))  # noqa: S307 - our own constant expressions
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
