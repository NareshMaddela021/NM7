#!/usr/bin/env python3
"""Company Secretary Assistant: writes the roadmap and quiz JSON.

python3 scripts/paths/company-secretary-assistant.py            write both files
python3 scripts/paths/company-secretary-assistant.py --verify   also check every number question by running it
"""

import json
import re
import sqlite3
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "company-secretary-assistant"
TITLE = "Company Secretary Assistant"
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

MCA = web("Ministry of Corporate Affairs (MCA portal, forms, fees)", "https://www.mca.gov.in/")
ICSI = web("ICSI (Secretarial Standards, CS course, guidance notes)", "https://www.icsi.edu/")
SEBI = web("SEBI (listing regulations, insider trading rules)", "https://www.sebi.gov.in/")
INDIACODE = web("India Code: Companies Act, 2013 and rules", "https://www.indiacode.nic.in/")
BSE = web("BSE: corporate filings and announcements", "https://www.bseindia.com/")
NSE = web("NSE: corporate filings", "https://www.nseindia.com/")
RBI = web("Reserve Bank of India (FEMA)", "https://www.rbi.org.in/")
XL = web("Excel help and learning (Microsoft)", "https://support.microsoft.com/en-us/excel")
WORD = web("Microsoft Word help", "https://support.microsoft.com/en-us/word")

S = []
S.append(step(1, "Company law basics and the secretarial role", "2 weeks",
    [("Core", ["What a company secretary assistant does", "Companies Act, 2013 and its rules", "MCA, ROC and their roles", "Types of companies: private, public, OPC, small, listed",
               "Company secretary as key managerial personnel", "ICSI and the CS course stages", "Corporate identity: CIN, DIN, PAN"]),
     ("Advanced", ["Holding, subsidiary and associate companies", "Section 8 (not-for-profit) companies", "LLP vs company: basics", "Where the law lives: Act, rules, notifications, circulars",
                   "Secretarial work in firms vs in companies"])],
    tips(["Read the Act and rules from India Code and MCA, not from summaries.", "Keep a glossary: CIN, DIN, DSC, ROC, KMP, AGM, EGM."],
         ["Quoting a form number or fee from memory without checking the current MCA page.", "Treating secretarial work as only filing forms; it is records and governance."],
         ["Explaining private vs public company in one minute", "Knowing exactly where to find the current rule on MCA"]),
    [INDIACODE, MCA, ICSI, yt("NPTEL", "nptelhrd")],
    note="This path covers job skills for secretarial assistants and trainees. Always check the current Act, rules, forms and fees on MCA and ICSI before acting."))
S.append(step(2, "Incorporation and company documents", "2 weeks",
    [("Core", ["Steps to incorporate a company", "Name reservation basics", "Memorandum of association (MoA)", "Articles of association (AoA)", "Certificate of incorporation",
               "Registered office and its proof", "Digital signature certificate (DSC)"]),
     ("Advanced", ["Commencement of business filing: concept", "Changing name, objects or registered office", "Altering the AoA", "Converting company types: concept",
                   "Keeping a company's master file"])],
    tips(["Keep a clean digital master file: incorporation documents, MoA, AoA, PAN, TAN and registers.", "Check names against existing companies and trademarks before proposing them."],
         ["Using a director's expired DSC on a filing.", "Proposing names close to famous brands."],
         ["An incorporation checklist a client can follow", "Spotting an MoA object clause that blocks a new business line"]),
    [MCA, INDIACODE, web("Intellectual Property India (trademark search)", "https://ipindia.gov.in/"), ICSI],
    milestone="Secretarial Trainee"))
S.append(step(3, "Board meetings and minutes", "3 weeks",
    [("Core", ["Notice and agenda of board meetings", "Quorum for board meetings", "Board resolutions", "Resolutions by circulation", "Drafting minutes",
               "Secretarial Standard on board meetings (SS-1)", "Attendance register"]),
     ("Advanced", ["Meetings by video conferencing", "Committee meetings: audit, nomination, CSR", "Interested directors and disclosures", "Minutes book and its signing",
                   "Board meeting calendar for the year"])],
    tips(["Send notice and agenda papers on time, with draft resolutions attached.", "Write minutes the same day while the discussion is fresh."],
         ["Recording opinions or gossip in minutes; record decisions and key points.", "Holding a meeting without checking quorum at the start and throughout."],
         ["Minutes a director signs without a single change", "A board calendar that never breaks the gap rule"]),
    [ICSI, INDIACODE, WORD, MCA]))
S.append(step(4, "General meetings and resolutions", "2-3 weeks",
    [("Core", ["Annual general meeting (AGM)", "Extraordinary general meeting (EGM)", "Notice of general meetings", "Ordinary and special resolutions", "Proxies",
               "Secretarial Standard on general meetings (SS-2)", "Minutes of general meetings"]),
     ("Advanced", ["Postal ballot and e-voting: concept", "Scrutiniser and results", "Explanatory statement", "Shorter notice: concept", "AGM checklist and timeline"])],
    tips(["Make a backward timeline from the AGM date: board approval, notice, dispatch, meeting, filings.", "Count votes carefully and keep the working papers."],
         ["Sending notice late and having to redo the meeting.", "Mixing up ordinary and special resolution majorities."],
         ["An AGM run to the minute with every document ready", "A clear voting result sheet the chair can read out"]),
    [ICSI, INDIACODE, MCA, yt("CA Rachana Ranade", "CARachanaRanade", "Hindi")],
    milestone="Secretarial Assistant"))
S.append(step(5, "MCA filings and the compliance calendar", "3 weeks",
    [("Core", ["The MCA portal and user roles", "DSC and filing basics", "Annual filings: financial statements and annual return", "Director KYC", "Event-based filings",
               "Filing resolutions with the ROC", "Compliance calendar in Excel"]),
     ("Advanced", ["Auditor appointment filing", "Change in directors and registered office filings", "Late filing and additional fees: concept", "Checking filed documents and challans",
                   "Keeping SRNs and filing proofs"])],
    tips(["Keep a calendar with every due date, owner and status for each company you handle.", "Download and file the challan and filed form in the master folder at once."],
         ["Filing with old data copied from last year's form.", "Leaving filings to the last day when the portal is slow."],
         ["A compliance calendar with zero late filings", "Finding a past filing's SRN in seconds"]),
    [MCA, ICSI, XL, yt("Leila Gharani", "LeilaGharani")]))
S.append(step(6, "Statutory registers and share work", "2-3 weeks",
    [("Core", ["Register of members", "Register of directors and KMP", "Register of charges", "Share capital: authorised, issued, paid-up", "Allotment of shares",
               "Share transfer and transmission", "Share certificates and demat"]),
     ("Advanced", ["Rights and bonus issues: concept", "Dividends: process", "Charges: creation and satisfaction", "Beneficial ownership: concept", "Updating registers after every event"])],
    tips(["Update registers the same week an event happens.", "Reconcile the register of members with the shareholding in filings every year."],
         ["Recording a share transfer without the signed transfer form and stamp duty proof.", "Letting registers fall years behind."],
         ["A cap table that matches the register to the last share", "Closing a satisfied charge on time"]),
    [MCA, INDIACODE, XL, ICSI]))
S.append(step(7, "Directors, KMP and governance compliance", "2 weeks",
    [("Core", ["Appointing and removing directors", "DIN and director KYC", "Director disclosures of interest", "Resignation of directors", "KMP appointments",
               "Auditor appointment basics", "Related party transactions: concept"]),
     ("Advanced", ["Independent directors: concept", "CSR applicability and committee: concept", "Loans, guarantees and investments: concept", "Board evaluation: concept",
                   "Annual disclosure checklist for directors"])],
    tips(["Collect directors' disclosures at the first board meeting of each financial year.", "Keep consent letters and declarations before any appointment."],
         ["Appointing a director without checking DIN status and eligibility.", "Missing related party approvals before a contract is signed."],
         ["A directors' file with every consent, disclosure and KYC up to date", "Flagging a related party deal before it is signed"]),
    [MCA, ICSI, INDIACODE, yt("NPTEL", "nptelhrd")]))
S.append(step(8, "Listed company, SEBI and other compliance basics", "2 weeks",
    [("Core", ["What changes when a company is listed", "SEBI listing regulations: concept", "Stock exchange disclosures", "Insider trading rules: trading window and designated persons",
               "Shareholding pattern: concept", "Investor complaints basics", "Secretarial audit: concept"]),
     ("Advanced", ["FEMA basics for foreign investment", "LLP compliance basics", "Compliance software and trackers", "Annual report sections the CS team prepares",
                   "Working with auditors, lawyers and RTAs"])],
    tips(["Read real disclosures on BSE or NSE to learn the format and tone.", "Keep the insider list and trading window notices updated."],
         ["Telling friends about results before they are public.", "Uploading a disclosure without the approved final text."],
         ["A disclosure filed on time with the right wording", "A clean secretarial audit with no observations"]),
    [SEBI, BSE, NSE, RBI],
    milestone="Company Secretary Assistant, Compliance Executive"))

PROJECTS = [
    {"id": "s9-compliance-calendar", "title": "Annual compliance calendar",
     "brief": "An Excel compliance calendar for 3 made-up private companies with board meetings, AGM, annual filings, director KYC and event-based filings, with status and owners."},
    {"id": "s9-board-meeting-pack", "title": "Board meeting pack",
     "brief": "Notice, agenda, draft resolutions, attendance sheet and minutes for a made-up board meeting that approves accounts and appoints a director."},
    {"id": "s9-agm-kit", "title": "AGM kit and timeline",
     "brief": "A backward timeline, AGM notice with explanatory statement, voting result sheet and post-AGM filing list for a made-up unlisted public company."},
    {"id": "s9-statutory-registers", "title": "Statutory registers set",
     "brief": "Registers of members, directors and KMP and charges for a made-up company, updated for one allotment, one transfer and one director change."},
]
S.append({"n": 9, "title": "Projects", "time": "2-3 weeks", "milestone": "Company Secretary Assistant (fresher)",
          "note": "A project ticks only when you add its file link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Use made-up companies and directors; never real DINs, PANs or client records.", "Check every rule you use against the current Act, rules or Secretarial Standard."],
                       ["Copying a real company's minutes.", "Using old form names without checking the MCA site."],
                       ["A 2-minute video walking through your compliance calendar", "Minutes that read clearly and record every decision"]),
          "resources": [MCA, ICSI], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Event -> Rule -> Approvals -> Documents -> Filing -> Record",
          "groups": groups(10, [("Rounds", ["HR and self-introduction", "Company law basics", "Drafting test: notice, resolution or minutes", "MCA filings and calendar questions",
                                            "Situation questions: deadlines and errors", "Explaining your own projects"])]),
          "tips": tips(["Practise drafting a board resolution and short minutes in 20 minutes.", "Know the meeting rules (notice, quorum, gaps) and where to check them."],
                       ["Guessing a form number or fee; say you would check MCA.", "Talking only about the CS exam and not about work."],
                       ["Walking through an AGM timeline from memory", "Showing a compliance calendar you built"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Help with company law filings, meetings and records: company basics, incorporation, board and general meetings, minutes, MCA filings, registers, directors and listed company compliance. Job skills only. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Right meeting, right minutes, filed on time.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Com, BBA, BA LLB or LLB graduate, or a CS Executive student", "time": "4-5 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a CS trainee, compliance or legal assistant", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already handles meetings, minutes and MCA filings", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Secretarial Assistant, Compliance Executive, CS Trainee and Legal and Secretarial Executive roles. Practising CS firms, listed and unlisted companies and compliance service firms hire freshers; ICSI training stints count as experience.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Explain company types and the CS team's role", "Prepare board meeting notices, agendas and minutes", "Run AGM and EGM paperwork and voting results",
               "Keep a compliance calendar and file MCA forms on time", "Maintain statutory registers and share records", "Support directors' and listed company compliance"],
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
QS["s1"] = ("csbasic", [
    Q("e", "Which law mainly governs companies in India today?", "The Companies Act, 2013",
      ["The Companies Act, 1956, which is still fully in force", "The Indian Partnership Act, 1932", "The Limited Liability Partnership Act, 2008"],
      "The Companies Act, 2013 replaced most of the 1956 Act."),
    Q("e", "What does ROC stand for?", "Registrar of Companies",
      ["Record of Corporate filings", "Register of Owners and Clients", "Regulator of Commerce"], "The ROC registers companies and receives filings under MCA."),
    Q("e", "What is a DIN?", "Director Identification Number",
      ["Document Index Number for filings", "Digital Invoice Number for GST", "Deposit Interest Number for banks"], "A DIN is needed to be appointed as a director."),
    Q("e", "Which body runs the Company Secretary course in India?", "ICSI (Institute of Company Secretaries of India)",
      ["ICAI (Institute of Chartered Accountants of India)", "SEBI (Securities and Exchange Board of India)", "The Bar Council of India"], "ICSI regulates the CS profession."),
    Q("m", "What is the minimum number of members for a private company (other than an OPC)?", "2",
      ["7", "1", "3"], "A private company needs at least 2 members; a public company 7; an OPC 1."),
    Q("m", "What is the minimum number of directors for a public company?", "3",
      ["2", "1", "7"], "Public: 3; private: 2; OPC: 1."),
    Q("m", "A client asks which form number to use for a filing you rarely see. What should you do?", "Check the current MCA forms page and rules before answering",
      ["Answer from memory to look confident, and correct it later if the ROC objects", "Use last year's form saved on your laptop", "Ask the client to search the internet"], "Forms and fees change; check the source."),
    Q("m", "Who counts as key managerial personnel (KMP) for a company with such posts?", "The CEO or MD, whole-time director, company secretary and CFO",
      ["Every senior employee who signs documents for the company", "The company's auditors and lawyers", "All shareholders above 5%"], "KMP are defined in the Act."),
    Q("h", "A private company has 180 members and wants to add 25 more. What is the issue?", "A private company can have at most 200 members (with stated exclusions)",
      ["There is no limit, because only public companies have a cap on the number of members", "Private companies need at least 250 members", "Members above 100 need SEBI approval"], "180 + 25 = 205 crosses the 200 limit."),
    Q("h", "Company A holds 62% of Company B's equity shares. What is B to A?", "A subsidiary",
      ["A holding company", "An associate only", "An unrelated company"], "Control of more than half the voting power makes B a subsidiary."),
])
QS["s2"] = ("csinc", [
    Q("e", "What does the memorandum of association (MoA) mainly set out?", "The company's name, registered office state, objects, liability and capital",
      ["The day-to-day internal rules for staff leave, salaries and office timings in detail", "The list of customers and suppliers", "The annual budget of the company"],
      "The MoA is the company's charter."),
    Q("e", "What do the articles of association (AoA) contain?", "Rules for the company's internal management",
      ["The company's bank statements and yearly budget", "The government's tax rates", "The company's product prices"], "AoA cover meetings, directors, shares and more."),
    Q("e", "What is a digital signature certificate (DSC) used for in secretarial work?", "Signing forms filed online on the MCA portal",
      ["Signing cheques and bank transfers at the company's bank", "Locking the office Wi-Fi with a password", "Logging attendance in the office"], "MCA forms are signed with DSCs."),
    Q("e", "What proves a company legally exists after incorporation?", "The certificate of incorporation",
      ["The company's visiting card", "A rental agreement for the office", "A GST invoice"], "It is issued by the Registrar."),
    Q("m", "A company wants to start a business not covered in its MoA objects. What is needed?", "Alter the objects clause by special resolution and file it with the ROC",
      ["Nothing, because a company may carry on any lawful business it likes without changes", "Only a board meeting with no filing", "Approval from the auditor"], "Object changes need shareholder approval and a filing."),
    Q("m", "Why check trademarks before proposing a company name?", "A name too close to a registered trademark can be refused or challenged",
      ["Trademark checks are needed only for listed companies with many shareholders", "It is needed only for listed companies", "Names never matter legally"], "Name checks avoid refusal and disputes."),
    Q("m", "A director's DSC expired last week and a form is due tomorrow. What should you do?", "Get the DSC renewed or use another authorised signatory's valid DSC as allowed",
      ["File with the expired DSC", "Skip the signature", "Use any colleague's valid DSC, since the portal only checks that the certificate is valid"], "Only a valid DSC of an authorised person can sign."),
    Q("m", "Where should the registered office be?", "At an address where the company can receive notices, with proof kept on record",
      ["Anywhere the directors like, even a virtual address that receives no post", "Only in Mumbai or Delhi", "At the auditor's home"], "The registered office receives official communication."),
    Q("h", "Authorised capital is ₹10,00,000 divided into shares of ₹10 each. How many shares can the company issue at most without increasing it?", "1,00,000 shares",
      ["10,000 shares", "10,00,000 shares", "1,000 shares"], "10,00,000 / 10 = 1,00,000.", chk="F(1000000, 10)"),
    Q("h", "The company wants to move its registered office from Pune to Bengaluru. Why is this more than a simple address change?", "It is a change of state, which needs approvals under the Act, not just a board decision",
      ["It is the same as moving within the city, so a board resolution and an address update are enough", "Only the GST address changes", "No one needs to be told"], "Shifting between states alters the MoA and needs approval."),
])
QS["s3"] = ("csboard", [
    Q("e", "How many board meetings must a company (other than certain exempt ones) hold each year?", "At least four",
      ["At least one", "At least twelve", "Exactly two"], "Section 173 requires at least four, with a gap rule."),
    Q("e", "What is the minimum notice for a board meeting under the Act?", "At least 7 days, in writing to every director",
      ["1 hour by phone, if the chairman agrees", "21 clear days", "30 days by post"], "Shorter notice is possible only for urgent business with conditions."),
    Q("e", "Which Secretarial Standard deals with board meetings?", "SS-1",
      ["SS-2", "AS-1", "Ind AS 1"], "SS-1 is for board meetings; SS-2 for general meetings."),
    Q("e", "What should minutes mainly record?", "Decisions taken and key points of the discussion, accurately",
      ["Every remark made by each director, word for word, in the order spoken", "Only the date and time", "The secretary's personal views"], "Minutes are the official record."),
    Q("m", "A board has 9 directors. What is the quorum (one-third or 2, whichever is higher)?", "3",
      ["2", "4", "5"], "9 / 3 = 3, higher than 2.", chk="max(2, -(-9 // 3))"),
    Q("m", "A board has 10 directors. What is the quorum, rounding any fraction up?", "4",
      ["3", "5", "2"], "10 / 3 = 3.33, rounded up to 4.", chk="max(2, -(-10 // 3))"),
    Q("m", "What is a resolution by circulation?", "A resolution passed by directors approving a circulated draft, without a meeting",
      ["A shareholder resolution sent by post for voting at the next AGM", "A resolution that never needs approval", "A shareholder vote at an AGM"], "Some matters cannot be passed by circulation."),
    Q("m", "Within how many days of a meeting should the minutes be prepared and signed?", "30 days",
      ["7 days", "90 days", "1 year"], "Minutes are to be prepared and signed within 30 days."),
    Q("h", "The last board meeting was on 15 January 2026. The gap between two meetings cannot exceed 120 days. What is the latest date for the next meeting?", "15 May 2026",
      ["15 April 2026", "14 June 2026", "31 March 2026"], "15 January + 120 days = 15 May 2026.", chk="(date(2026, 1, 15) + timedelta(days=120)).day"),
    Q("h", "A director has an interest in a contract on the agenda. What should happen at the meeting?", "The director discloses the interest and does not take part in that item, as the rules require",
      ["The director votes first and then leaves, so the others know their view", "The item is kept secret from the board", "The director chairs that item"], "Interested directors must disclose and stay out as required."),
])
QS["s4"] = ("csgm", [
    Q("e", "What is an AGM?", "The company's yearly meeting of members to adopt accounts and transact ordinary business",
      ["A weekly staff meeting", "A meeting of the board and senior staff to plan the next year's budget and targets", "A meeting with the bank"], "AGMs are required every year."),
    Q("e", "What is the minimum notice for a general meeting under the Act?", "At least 21 clear days",
      ["At least 7 days", "At least 2 days", "At least 60 days"], "Shorter notice needs members' consent as per the Act."),
    Q("e", "Which Secretarial Standard covers general meetings?", "SS-2",
      ["SS-1", "AS-2", "Ind AS 2"], "SS-2 covers general meetings."),
    Q("e", "What is a proxy at a general meeting?", "A person appointed by a member to attend and vote on their behalf",
      ["A company director who attends on behalf of all the members", "The auditor of the company", "A government observer"], "Proxy rules are in the Act and AoA."),
    Q("m", "When is an ordinary resolution passed?", "When votes in favour exceed votes against",
      ["When votes in favour are at least three times the votes cast against it", "When every member votes for it", "When the chairman likes it"], "A simple majority of votes cast."),
    Q("m", "A special resolution got 330 votes for and 110 against. Is it passed?", "Yes, votes for are exactly three times votes against",
      ["No, a special resolution needs at least four times as many votes for as against", "No, it needs 100% votes", "Yes, but only as an ordinary resolution"], "330 = 3 x 110; a special resolution needs votes for at least three times votes against."),
    Q("m", "Another special resolution got 300 for and 110 against. What is the result?", "Not passed; 300 is less than 3 x 110 = 330",
      ["Passed, because a clear majority of the votes cast were in favour", "Passed, as 300 is a round number", "Passed if the chairman agrees"], "Votes for must be at least three times the votes against."),
    Q("m", "The financial year ends on 31 March 2026. By when must the AGM generally be held (within six months)?", "30 September 2026",
      ["31 December 2026", "31 March 2027", "30 June 2026"], "Six months from 31 March is 30 September."),
    Q("h", "An AGM is on 26 September 2026. Notice needs 21 clear days, excluding the day of sending and the day of the meeting. What is the latest date to send it?", "4 September 2026",
      ["5 September 2026", "6 September 2026", "3 September 2026"], "Clear days 5-25 September = 21 days, so send by 4 September.", chk="(date(2026, 9, 26) - timedelta(days=22)).day"),
    Q("h", "In an e-voting result, who usually checks the votes and reports to the chair?", "A scrutiniser appointed by the board",
      ["The largest shareholder", "The largest shareholder present at the meeting", "The company's customers"], "The scrutiniser ensures fair counting."),
])
QS["s5"] = ("csfiling", [
    Q("e", "Where are company forms filed online in India?", "On the MCA portal",
      ["On the income tax portal", "On the GST portal", "On the eCourts portal"], "MCA runs the company filing system."),
    Q("e", "Which MCA form is used to file the annual return of most companies?", "MGT-7 (MGT-7A for small companies and OPCs)",
      ["AOC-4", "DIR-12", "INC-22"], "AOC-4 is for financial statements."),
    Q("e", "Which MCA form is used to file financial statements?", "AOC-4",
      ["MGT-7", "PAS-3", "ADT-1"], "AOC-4 files the financial statements."),
    Q("e", "Why keep a compliance calendar?", "To track every due date, owner and status so nothing is filed late",
      ["To plan staff birthdays, holidays and office events for the year", "To book office holidays", "To list GST rates"], "Late filings cost fees and penalties."),
    Q("m", "The AGM was held on 25 September 2026. Financial statements are due within 30 days of the AGM. What is the last date?", "25 October 2026",
      ["24 October 2026", "25 November 2026", "30 September 2026"], "25 September + 30 days = 25 October.", chk="(date(2026, 9, 25) + timedelta(days=30)).day"),
    Q("m", "With the same AGM date, the annual return is due within 60 days. What is the last date?", "24 November 2026",
      ["25 November 2026", "25 October 2026", "31 December 2026"], "25 September + 60 days = 24 November.", chk="(date(2026, 9, 25) + timedelta(days=60)).day"),
    Q("m", "A director is appointed on 1 March. Which form records the appointment with the ROC?", "DIR-12",
      ["DIR-3 KYC", "MGT-14", "INC-20A"], "DIR-12 records appointment or change of directors."),
    Q("m", "After filing, what should you save in the company's folder?", "The filed form, the challan with SRN and any attachments",
      ["Nothing; MCA keeps it", "Only a screenshot of the portal's home page showing you were logged in", "Only the payment SMS"], "Proof of filing is needed later."),
    Q("h", "A CS firm handles 12 companies. Each needs 2 annual filings, 1 director KYC per director (3 directors each) and 4 board meeting minutes a year. How many items are on the yearly calendar?", "108",
      ["72", "96", "84"], "12 x (2 + 3 + 4) = 108.", chk="12 * (2 + 3 + 4)"),
    Q("h", "A form was filed with the wrong date of a resolution. What is the right approach?", "Tell your senior, check if the form allows a resubmission or rectification, and fix it through the proper process",
      ["Change the minutes to match the form so that the records and the filing agree", "Ignore it, since the form is already filed and the ROC has accepted the fees paid", "File the same form again with no note"], "Correct errors through proper routes, never by changing records."),
])
QS["s6"] = ("csreg", [
    Q("e", "What does the register of members record?", "Each member's name, address and shares held, with changes",
      ["Each employee's salary, designation and date of joining", "Each customer's orders", "Each supplier's bank details"], "It is a key statutory register."),
    Q("e", "What is authorised capital?", "The maximum share capital a company may issue as stated in its MoA",
      ["The money in the company's bank account on the last day of the year", "The company's yearly profit", "The value of its building"], "It caps how much capital can be issued."),
    Q("e", "What is a share transfer?", "Sale or gift of shares by a member to another person",
      ["Passing shares to heirs after a member's death", "A dividend payment", "A board meeting"], "Transmission is the passing of shares by law, such as on death."),
    Q("e", "What is a charge in company law?", "A security interest, such as a mortgage, created on company assets for a loan",
      ["A fee paid to the auditor for the yearly audit of accounts", "An electricity bill", "A penalty from SEBI"], "Charges must be registered with the ROC."),
    Q("m", "A company has 50,000 shares. Mr Rao holds 12,500. What percentage does he hold?", "25%",
      ["12.5%", "40%", "20%"], "12,500 / 50,000 = 25%.", chk="F(12500, 50000) * 100"),
    Q("m", "The company allots 10,000 new shares to Ms Iyer, making the total 60,000. Mr Rao still holds 12,500. What is his holding now?", "About 20.8%",
      ["25%", "16.7%", "22.5%"], "12,500 / 60,000 = 20.83%.", chk="F(12500, 60000) * 100"),
    Q("m", "A member has died and the heirs ask for the shares. What is this process called?", "Transmission",
      ["Transfer", "Allotment", "Forfeiture"], "Transmission happens by operation of law."),
    Q("m", "A dividend of ₹2.50 per share is declared. A member holds 4,000 shares. What is the gross dividend?", "₹10,000",
      ["₹1,600", "₹16,000", "₹2,500"], "4,000 x 2.50 = 10,000.", chk="4000 * F(5, 2)"),
    Q("h", "Paid-up capital is ₹5,00,000 in ₹10 shares. A bonus issue of 1 share for every 4 held is made. How many shares are there after the bonus?", "62,500",
      ["50,000", "12,500", "70,000"], "50,000 + 50,000 / 4 = 62,500.", chk="50000 + F(50000, 4)"),
    Q("h", "The register of members shows 48,000 shares but the latest annual return shows 50,000. What should you do?",
      "Trace every allotment and transfer from the source documents and fix the wrong record through the proper process",
      ["Change the register to 50,000 straight away, since the filed annual return is the official figure", "Change the return to 48,000", "Leave it; small gaps are normal"], "Reconcile from source documents."),
])
QS["s7"] = ("csdir", [
    Q("e", "What must a person have before being appointed as a director?", "A DIN, unless the rules allow an exception",
      ["A CA degree", "Ten years of experience", "A minimum shareholding of 10%"], "A DIN identifies directors."),
    Q("e", "Why does each director file a KYC with MCA?", "To keep the director's details current and the DIN active",
      ["To get a monthly salary and fees for attending board meetings", "To book board meeting rooms", "To pay the company's taxes"], "Missed KYC can deactivate a DIN."),
    Q("e", "What is a related party transaction?", "A deal between the company and a person or entity closely connected to it",
      ["Any sale made to a customer who has never bought from the company before", "A payment of salary to staff", "A bank deposit"], "These need approvals as per the Act."),
    Q("e", "What should you collect from a new director before appointment?", "Consent to act and declarations required under the rules",
      ["Their school marksheets and a reference letter from their employer", "Their family photos", "Their social media passwords"], "Consent and declarations go on record."),
    Q("m", "A director wants to resign. What should the company do after receiving the resignation?", "Record it, inform the board and make the required ROC filing within the time allowed",
      ["Refuse to accept it until a replacement director is found and appointed", "Refuse to accept it", "Ask the director to stay for a year"], "Resignations need records and filings."),
    Q("m", "A company plans to buy goods from a firm owned by a director's spouse. What should you do?", "Flag it as a possible related party transaction and check the approvals needed",
      ["Proceed, since family-owned firms are trusted and give better prices to the company", "Hide it from the board", "Ask the auditor to approve it alone"], "Related party rules apply."),
    Q("m", "At the start of each financial year, what do directors usually disclose to the board?", "Their interests in other companies, firms and bodies",
      ["Their monthly personal expenses and travel plans", "Their exam results", "Their travel plans"], "Disclosures of interest are taken every year and on change."),
    Q("m", "A board has 8 directors and the company must have at least one-third independent directors. What is the minimum number of independent directors?", "3",
      ["2", "4", "1"], "8 / 3 = 2.67, rounded up to 3.", chk="-(-8 // 3)"),
    Q("h", "A company's net profit for 3 years was ₹6 crore, ₹8 crore and ₹10 crore. If a CSR spend is 2% of the 3-year average (as given), what is the spend?", "₹16 lakh",
      ["₹48 lakh", "₹20 lakh", "₹12 lakh"], "Average 8 crore x 2% = 16 lakh.", chk="F(6 + 8 + 10, 3) * F(2, 100) * 100"),
    Q("h", "A director's DIN is shown as deactivated on the MCA portal. What is the first thing to check?", "Whether the annual director KYC was missed, and get it filed as the rules require",
      ["Whether the director changed their phone number or email address recently", "Whether the company paid GST", "Whether the auditor resigned"], "A missed KYC is the common cause."),
])
QS["s8"] = ("cslisted", [
    Q("e", "Which body regulates listed companies' disclosures and insider trading in India?", "SEBI",
      ["RBI", "IRDAI", "TRAI"], "SEBI makes listing and insider trading regulations."),
    Q("e", "What is the trading window under insider trading rules?", "A period when designated persons may trade, closed around price-sensitive events like results",
      ["The stock exchange's working hours each day, when any investor may trade shares", "A window at the bank for share payments", "The time to file the annual return"], "The window is closed when unpublished price-sensitive information exists."),
    Q("e", "Where do listed companies publish disclosures for investors?", "On the stock exchange portals such as BSE and NSE",
      ["Only on the company's notice board and in a letter to the largest shareholders", "In private emails to friends", "On the GST portal"], "Exchanges make disclosures public."),
    Q("e", "What is unpublished price sensitive information (UPSI)?", "Non-public information that could affect the share price, such as results before release",
      ["The company's registered address, which is printed in the annual report", "The colour of the logo", "Last year's published annual report"], "Sharing UPSI improperly is a serious breach."),
    Q("m", "A friend asks you about your company's quarterly results before they are released. What should you do?", "Decline; it is UPSI and must not be shared",
      ["Give only a small hint, since a hint is not the same as sharing the actual figures", "Share if they promise not to trade", "Share after office hours"], "No sharing, no hints."),
    Q("m", "What does a secretarial audit check?", "Whether the company has complied with company law, securities law and other applicable laws",
      ["The company's cash balance and bank statements for the year", "The canteen's hygiene", "Staff attendance"], "It is done by a practising company secretary."),
    Q("m", "What is an RTA's role for a listed company?", "Maintains shareholder records and handles transfers, demat requests and investor queries",
      ["Audits the company's accounts and signs the financial statements each year", "Sets the share price", "Approves board meetings"], "Registrars and transfer agents handle share records."),
    Q("m", "Promoters hold 3,60,00,000 of 6,00,00,000 shares. What is the promoter holding?", "60%",
      ["36%", "40%", "66.7%"], "3.6 crore / 6 crore = 60%.", chk="F(36000000, 60000000) * 100"),
    Q("h", "An Indian company receives foreign investment. Which law's reporting rules must the CS team check besides company law?", "FEMA, through the RBI's reporting system",
      ["The Bharatiya Nyaya Sanhita", "The Consumer Protection Act", "The Motor Vehicles Act"], "Foreign investment reporting falls under FEMA."),
    Q("h", "A listed company's board approves results at 4:15 PM. What is the CS team's job right after?", "Upload the approved outcome and results to the exchanges within the time set by SEBI rules",
      ["Wait until the next board meeting to approve the wording again before uploading", "Send results to a few investors first", "Post them on social media only"], "Prompt, equal disclosure to all investors."),
])
QS["s9"] = ("csproj", [
    Q("e", "What makes a compliance calendar project convincing?", "Every due date linked to its rule, with owner, status and proof column",
      ["Many colours and charts, with dates added later when filings come up", "A list copied from a blog", "Dates without any company names"], "Show a usable working tool."),
    Q("m", "Which line about your board meeting pack is strongest?", "Drafted notice, agenda, 5 resolutions and minutes for a made-up board meeting approving accounts",
      ["Did a detailed company secretarial project during my CS executive training", "Know company law", "Interested in compliance"], "Specific details make it believable."),
    Q("e", "What data should your registers project use?", "Made-up company, members and directors, with a note saying so",
      ["Real DINs and director names taken from public records on the MCA site", "A friend's company records", "No data at all"], "Never use real personal data."),
    Q("m", "How should you present your AGM kit in an interview?", "Event -> rule -> approvals -> documents -> filing -> record",
      ["Read the notice aloud from start to end so the interviewer sees all of it", "Show only the cover page", "Talk about the CS exam syllabus"], "A clear structure shows clear thinking."),
    Q("h", "The interviewer asks how your 3-company calendar would work for 150 companies. What is the best answer?",
      "Move to compliance software or a database with alerts and roles, keeping the same rule-linked fields",
      ["Make 50 copies of the same sheet and give one to each assistant in the firm", "Say large firms do not need calendars", "Say it would work the same"], "Show you know how tools scale."),
])

TASKS = {
    "s1": ["Make a one-page comparison of private, public, OPC and small companies: members, directors and key features, using the Act from India Code.",
           "Look up a well-known listed company on the MCA or exchange site and note its CIN, registered office and directors from public data."],
    "s2": ["Write an incorporation checklist for a made-up private company with documents, approvals and who provides each.",
           "Read a sample MoA and AoA and list 5 clauses you would check before the company starts a new business line."],
    "s3": ["Draft a board meeting notice, agenda and 3 resolutions (approve accounts, appoint auditor, open a bank account) for a made-up company.",
           "Write minutes for a mock board meeting of 30 minutes, recording decisions, attendance and quorum."],
    "s4": ["Make a backward AGM timeline in Excel from a chosen AGM date, with notice, dispatch, meeting and post-meeting filings.",
           "Build a voting result sheet that tells whether an ordinary or special resolution has passed from the votes entered."],
    "s5": ["Build a compliance calendar for 2 made-up companies with annual and event-based filings, owners, due dates and status.",
           "From the MCA site, list 10 commonly used company forms and what each is for, with the link to the official page."],
    "s6": ["Create a register of members for a made-up company and update it for one allotment, one transfer and one transmission.",
           "Build a cap table in Excel that shows each member's holding before and after a bonus issue."],
    "s7": ["Make a director appointment checklist: DIN, consent, declarations, board approval, filing and register update.",
           "Write a short note on how you would spot and flag a related party transaction for the board."],
    "s8": ["Read 5 recent disclosures of one listed company on BSE or NSE and write what each is about and when it was filed.",
           "Draft a trading window closure notice and an insider list template for a made-up listed company."],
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
