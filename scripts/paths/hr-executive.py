#!/usr/bin/env python3
"""HR Executive / Recruiter: writes the roadmap and quiz JSON.

python3 scripts/paths/hr-executive.py            write both files
python3 scripts/paths/hr-executive.py --verify   also check every number question by running it
"""

import json
import re
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "hr-executive"
TITLE = "HR Executive / Recruiter"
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

XL = web("Excel help and learning (Microsoft)", "https://support.microsoft.com/en-us/excel")
SHEETS = web("Google Sheets help", "https://support.google.com/docs/")
SHRM = web("SHRM: HR tools and samples", "https://www.shrm.org/topics-tools")
LABOUR = web("Ministry of Labour and Employment", "https://labour.gov.in/")
EPFO = web("EPFO (Employees' Provident Fund Organisation)", "https://www.epfindia.gov.in/")
ESIC = web("ESIC (Employees' State Insurance Corporation)", "https://www.esic.gov.in/")
UMN_HR = web("Human Resource Management: HR for People Managers (Coursera, free to audit)",
             "https://www.coursera.org/specializations/human-resource-management")
AIHR = yt("AIHR (Academy to Innovate HR)", "AIHR")
LLA = yt("Labour Law Advisor", "LabourLawAdvisor", "Hindi")

S = []
S.append(step(1, "HR basics and the employee lifecycle", "1-2 weeks",
    [("Core", ["What an HR executive does", "Employee lifecycle: hire to retire", "HR roles: recruiter, HRBP, HR ops, payroll", "Business email and phone etiquette",
               "Confidentiality of employee data", "HR policies and the employee handbook", "Excel and Google Sheets for HR"]),
     ("Advanced", ["Organisation structure and grades", "HR metrics basics", "HRMS tools: Zoho People, Keka, greytHR, Darwinbox", "Working with line managers",
                   "Ethics in HR"])],
    tips(["Learn how one employee moves from offer to exit in a company you know, and which HR task happens at each stage.",
          "Keep every employee detail private; share it only with people who need it for their work."],
         ["Discussing salaries or personal issues of employees with colleagues.", "Promising things to employees that the policy does not allow."],
         ["A one-page HR process map new joiners can follow", "An FAQ that answers the 10 most common employee questions"]),
    [UMN_HR, SHRM, AIHR, XL, yt("Leila Gharani", "LeilaGharani")],
    note="HR jobs reward people who are fair, organised, discreet and good with both people and spreadsheets."))
S.append(step(2, "Recruitment and selection", "2-3 weeks",
    [("Core", ["Manpower planning and requisitions", "Writing job descriptions", "Job portals and LinkedIn job posts", "Screening applications",
               "Phone screening calls", "Scheduling interviews", "Interview feedback forms"]),
     ("Advanced", ["Competency-based interviews", "Campus hiring", "Employee referral programmes", "Recruitment agencies and vendors", "Time to hire and cost per hire"])],
    tips(["Agree the must-have skills with the hiring manager before you post a job.", "Reply to every candidate, even with a short no; it protects the company name."],
         ["Copying a job description from the internet without checking the real role.", "Asking candidates about religion, caste, marriage plans or other personal matters."],
         ["A structured interview scorecard managers actually use", "Cutting time to hire with a weekly hiring huddle"]),
    [web("Recruiting, Hiring, and Onboarding Employees (Coursera, free to audit)", "https://www.coursera.org/learn/recruiting-hiring-onboarding-employees"),
     web("LinkedIn Talent Blog", "https://www.linkedin.com/business/talent/blog"), SHRM, AIHR],
    milestone="HR Trainee, Recruitment Executive"))
S.append(step(3, "Offers, onboarding and induction", "1-2 weeks",
    [("Core", ["CTC, gross and in-hand salary", "Salary negotiation basics", "Offer letters and appointment letters", "Background verification",
               "Joining formalities and documents", "Induction programme", "Buddy system"]),
     ("Advanced", ["Reducing offer dropouts", "Onboarding checklist in an HRMS", "Probation and confirmation", "30-60-90 day check-ins", "New joiner feedback"])],
    tips(["Explain CTC versus in-hand salary to every candidate before they accept; surprises cause dropouts.",
          "Have the laptop, email ID and ID card ready before day one."],
         ["Sending an offer letter without the approved salary and designation checked twice.", "An induction that is only slides and no people."],
         ["A first-week plan that makes joiners productive by Friday", "Keeping in touch with selected candidates during the notice period"]),
    [web("Recruiting, Hiring, and Onboarding Employees (Coursera, free to audit)", "https://www.coursera.org/learn/recruiting-hiring-onboarding-employees"),
     SHRM, AIHR, yt("CA Rachana Ranade", "CARachanaRanade", "Hindi")]))
S.append(step(4, "HR operations and employee records", "2 weeks",
    [("Core", ["Employee master data", "Attendance and leave management", "Leave types: CL, SL, EL", "Holiday calendar", "Personnel files",
               "HR letters: experience, relieving, address proof", "Exit process and full and final settlement"]),
     ("Advanced", ["Exit interviews and attrition reasons", "Shift and weekly off rules", "HR audit checklist", "Data privacy: DPDP Act basics", "Document retention"])],
    tips(["Keep one master employee sheet or HRMS record as the single source of truth.", "Close every exit with a checklist: assets, access, dues and letters."],
         ["Keeping copies of PAN and Aadhaar on shared drives anyone can open.", "Issuing a relieving letter before the exit checklist is complete."],
         ["An exit process that finishes full and final settlement on time", "A monthly HR audit that catches missing documents"]),
    [web("Zoho People help", "https://www.zoho.com/people/help/"), XL, SHEETS, AIHR]))
S.append(step(5, "Payroll and statutory basics for HR", "2 weeks",
    [("Core", ["Salary structure: basic, HRA and allowances", "Payroll inputs from HR", "Provident Fund (EPF) basics", "ESI basics", "Professional tax",
               "TDS on salary basics", "Payslips"]),
     ("Advanced", ["Gratuity basics", "Statutory bonus basics", "Labour codes awareness", "Statutory registers and returns", "Working with the payroll team"])],
    tips(["Send payroll inputs (joiners, exits, leave, changes) by a fixed date every month.", "Check every salary change has written approval before it goes to payroll."],
         ["Telling employees tax or PF rules from memory; point them to the official source or payroll.", "Last-minute changes after payroll is locked."],
         ["A payroll input checklist that ends month-end panic", "Explaining a payslip line by line to a new joiner"]),
    [EPFO, ESIC, web("Income Tax Department e-filing portal", "https://www.incometax.gov.in/iec/foportal/"), LLA, yt("CA Rachana Ranade", "CARachanaRanade", "Hindi")],
    milestone="HR Executive, HR Operations Executive"))
S.append(step(6, "Employee relations and labour law awareness", "2 weeks",
    [("Core", ["Grievance handling", "Code of conduct", "Disciplinary process", "Show cause notice", "POSH Act and the Internal Committee",
               "Maternity benefit basics", "Employee communication"]),
     ("Advanced", ["The four labour codes (awareness)", "Domestic enquiry basics", "Standing orders", "Working with unions and works committees",
                   "Fair and consistent action"])],
    tips(["Write down facts, dates and what each person said during any grievance or enquiry.", "Treat similar cases the same way; consistency is what makes HR trusted."],
         ["Taking sides before hearing everyone.", "Giving legal opinions; involve the HR head or legal adviser on legal questions."],
         ["A grievance closed with both sides agreeing to the outcome", "A POSH awareness session people found useful"]),
    [LABOUR, web("SHe-Box (Ministry of Women and Child Development)", "https://shebox.wcd.gov.in/"), LLA, AIHR]))
S.append(step(7, "Performance, learning and engagement", "2 weeks",
    [("Core", ["KRAs and KPIs", "SMART goals", "Appraisal cycle", "Giving feedback", "Training needs analysis", "Planning a training session",
               "Employee engagement activities"]),
     ("Advanced", ["OKRs", "360-degree feedback", "Bell curve and its problems", "Engagement surveys and eNPS", "Rewards and recognition"])],
    tips(["Set goals at the start of the year, not at appraisal time.", "Measure training with a before and after check, not just attendance."],
         ["Surprising employees with negative feedback only at appraisal.", "Engagement events with no link to what employees asked for."],
         ["A training calendar built from real skill gaps", "An engagement survey followed by visible actions"]),
    [UMN_HR, web("Google re:Work guides", "https://rework.withgoogle.com/"), AIHR, yt("TED", "TED")]))
S.append(step(8, "HR analytics and reporting", "1-2 weeks",
    [("Core", ["Headcount report", "Attrition rate", "Absenteeism rate", "Time to fill", "Offer acceptance rate", "Pivot tables for HR data", "HR dashboard"]),
     ("Advanced", ["Diversity metrics", "Training effectiveness", "Cost per hire", "Survey analysis", "Presenting HR data to managers"])],
    tips(["Use the same formula for attrition every month so trends mean something.", "Put three lines on top of every report: what changed, why, what next."],
         ["Sharing reports that show individual salaries or personal data.", "Dashboards full of numbers with no targets or actions."],
         ["Finding which team and tenure group drives attrition", "A monthly HR dashboard that refreshes in minutes"]),
    [XL, web("Looker Studio help", "https://support.google.com/looker-studio/"), yt("Chandoo", "chandoo_"), AIHR],
    milestone="HR Executive, HR Generalist"))

PROJECTS = [
    proj("Recruitment tracker and dashboard",
         "A Google Sheets tracker for 5 made-up openings and 60 candidates: stages, sources, interview dates, offers and a dashboard with time to fill and offer acceptance rate."),
    proj("Onboarding kit for a new joiner",
         "An offer letter template, joining document checklist, day-one plan, buddy guide and 30-60-90 day check-in form for a made-up Pune IT company."),
    proj("Leave policy and leave tracker",
         "Write a leave policy (CL, SL, EL, holidays) for a 50-person company and build a sheet that calculates each person's balance month by month."),
    proj("HR analytics report on attrition",
         "Use made-up data for 200 employees to find attrition by team, tenure and manager, and write a one-page note with three actions."),
]
S.append(projects_step("2-3 weeks", "HR Executive (fresher)", PROJECTS,
    tips(["Use made-up but realistic data: Indian names, cities, rupee salaries and real-looking dates.", "Write a short note for each project: the problem, what you built, what it shows."],
         ["Real employee or candidate data in shared files.", "Templates downloaded and submitted without changes."],
         ["A 2-minute video walking through your dashboard", "A policy reviewed by a working HR person, with their comments fixed"]),
    [XL, SHRM]))
S.append(interview_step("1 week", "Situation -> Policy or data -> Action -> Result -> What you learnt",
    ["HR and self-introduction", "HR basics and process questions", "Excel practical test", "Situation questions: grievance, exit, conflict",
     "Labour law and compliance awareness", "Explaining your own projects"],
    tips(["Prepare 3 short stories (a conflict, a deadline, a mistake you fixed) using the framework.", "Practise a 20-minute Excel test: COUNTIFS, XLOOKUP, a pivot and an attrition formula."],
         ["Saying 'I am a people person' with no example.", "Bad-mouthing a past employer or college."],
         ["Explaining how you would handle a candidate who rejects an offer on joining day", "Showing a tracker or policy you built"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Hire people and run everyday HR work: recruitment, offers and onboarding, HR operations, payroll and statutory basics, employee relations, performance and HR reports. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Fair to people, careful with records.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate (BBA, BA, B.Com) or MBA HR student", "time": "3-4 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in recruitment, HR operations or admin", "time": "2 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already handles HR work for a team or branch", "time": "5-6 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for HR Trainee, Recruitment Executive, HR Operations Executive and HR Intern roles. IT services companies, staffing firms, hospitals and manufacturing plants hire HR freshers in many cities.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Run hiring from job description to joining", "Onboard new joiners with a clear plan", "Keep employee records, leave and exits correct",
               "Send correct payroll inputs and explain payslips", "Handle grievances fairly and on record", "Report headcount, attrition and hiring numbers"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS["s1"] = ("hrxbasic", [
    Q("e", "Which task is a core part of an HR executive's job?", "Keeping employee records, leave and joining paperwork correct",
      ["Approving the company's yearly sales budget and pricing plans", "Fixing laptops and email problems for staff", "Deciding product prices with the sales team"],
      "HR looks after people processes and records."),
    Q("e", "What does 'hire to retire' describe?", "Every HR stage an employee goes through, from joining to exit",
      ["A policy that bans hiring people over 58", "A plan to hire only retired professionals as consultants on contract", "The notice period an employee must serve"],
      "It is the full employee lifecycle."),
    Q("e", "An employee handbook mainly tells staff...", "The company's rules, policies and benefits in one place",
      ["The private salary of every employee", "Today's lunch menu in the canteen", "Which clients the sales team is calling this week and what they buy"],
      "A handbook is the go-to policy guide."),
    Q("e", "What is an HRMS such as Keka, greytHR or Zoho People used for?", "Storing employee data and running leave, attendance and HR workflows",
      ["Designing posters for marketing campaigns", "Writing software code for client projects", "Filing the company's GST returns and tracking input tax credit each month"],
      "An HRMS is the system of record for HR."),
    Q("m", "A colleague asks you how much a teammate earns. What should you do?", "Politely decline; salary data is confidential",
      ["Tell them, since they are a colleague", "Share it only if they promise secrecy", "Send them the full salary sheet"],
      "HR must protect employee data."),
    Q("m", "A manager wants an employee's leave approved against policy 'just this once'. What is the best response?", "Explain the policy and route the exception to the approver it names",
      ["Approve it quietly to keep the manager happy", "Refuse and complain about the manager to everyone", "Approve it, then quietly cut the days from the employee's next salary"],
      "Exceptions go through the approval the policy defines, on record."),
    Q("m", "Which email to a candidate is most professional?", "A clear subject, greeting, the key details and a contact for questions",
      ["'hi pls come tmrw 10am ok' sent from a personal ID", "A long, friendly email with the date, time and address hidden in paragraph four", "An email with no subject and only an attachment"],
      "Clear, complete and polite emails reflect on the company."),
    Q("m", "What does an HRBP (HR business partner) mainly do?", "Works with one business unit's leaders on its people needs",
      ["Runs only the canteen and transport contracts", "Processes every salary in the company alone", "Handles only the company's legal cases in labour courts and tribunals"],
      "HRBPs link HR strategy to a business unit."),
    Q("h", "A company had 240 employees at the start of the year and 260 at the end. What is the average headcount for the year (simple average)?", "250",
      ["240", "260", "500"], "(240 + 260) / 2 = 250.", chk="F(240 + 260, 2)"),
    Q("h", "An employee shares a personal health problem with you in confidence and asks for flexible hours. What is the best approach?",
      "Keep it private, check the flexible-work policy and involve only the approvers who must know",
      ["Tell the whole team so they can support the employee", "Ask the employee to share full medical reports with their manager and team before anything is decided", "Refuse, since health is not an HR matter at all"],
      "Share only what is needed, with only those who need it."),
])
QS["s2"] = ("hrxhire", [
    Q("e", "What is a manpower requisition?", "A request from a manager, with approval, to fill a position",
      ["A list of employees going on leave", "A bill from a recruitment agency", "A report on how many training hours each employee completed last year"],
      "Hiring starts with an approved requisition."),
    Q("e", "A good job description includes...", "Role purpose, duties, must-have skills, location and reporting line",
      ["The salaries of everyone in the team", "The company's history, awards and a list of its biggest clients", "The personal details of the hiring manager"],
      "Candidates should know what the job really is."),
    Q("e", "What is an employee referral programme?", "Employees recommend people they know, often for a reward",
      ["Employees rate each other's work every month", "Managers refer employees to a doctor", "HR refers grievances to the police"],
      "Referrals are a fast, trusted source of hires."),
    Q("e", "Why use the same set of questions for every candidate for one role?", "It makes comparison fair and reduces bias",
      ["It makes interviews last much longer", "It lets the panel skip writing feedback", "It guarantees every candidate passes"],
      "Structured interviews give fairer, comparable results."),
    Q("m", "Which question should you NOT ask in an interview?", "'Are you planning to get married soon?'",
      ["'Tell me about a deadline you missed.'", "'Why do you want to leave your job?'", "'What is your notice period?'"],
      "Personal questions unrelated to the job invite bias and complaints."),
    Q("m", "You get 400 applications for one opening. What is the best first step?", "Screen them against the must-have criteria agreed with the manager",
      ["Call all 400 candidates one by one today, starting with the newest applications", "Pick the first 10 that arrived and stop", "Forward all 400 to the manager to read"],
      "Clear criteria make high-volume screening fast and fair."),
    Q("m", "In a competency-based interview, which question fits best?", "'Tell me about a time you handled an angry customer.'",
      ["'Where were you born?'", "'What is your favourite film?'", "'Which college did your parents study at, and what do they do?'"],
      "Past behaviour is a good guide to future behaviour."),
    Q("m", "Agency fees are 8.33% of the hire's annual CTC. For a ₹6,00,000 CTC hire, what is the fee, to the nearest rupee?", "₹49,980",
      ["₹50,000", "₹48,000", "₹4,998"], "6,00,000 x 8.33% = ₹49,980.", chk="F(600000) * F('8.33') / 100"),
    Q("h", "A role was approved on 1 March and the offer was accepted on 15 April. How many days did it take to fill?", "45 days",
      ["44 days", "46 days", "30 days"], "30 days left in March after the 1st, plus 15 in April = 45.", chk="(date(2026, 4, 15) - date(2026, 3, 1)).days"),
    Q("h", "A campus drive costs ₹1,20,000 and you hire 8 people. A referral bonus is ₹20,000 per hire. Which source costs less per hire, and by how much?",
      "Campus, by ₹5,000 per hire", ["Referrals, by ₹5,000 per hire", "They cost the same per hire", "Campus, by ₹20,000 per hire"],
      "Campus = 1,20,000 / 8 = ₹15,000 per hire; referral = ₹20,000 per hire.", chk="20000 - F(120000, 8)"),
])
QS["s3"] = ("hrxonb", [
    Q("e", "What is CTC?", "Cost to company: the total yearly cost of employing a person",
      ["The monthly amount paid into the bank", "The monthly in-hand salary after PF and tax are deducted", "The bonus paid only at Diwali"],
      "CTC includes the employer's contributions and benefits, not just take-home pay."),
    Q("e", "Background verification usually checks...", "Past employment, education and identity details",
      ["The candidate's social media likes", "The candidate's family income", "The candidate's favourite sports"],
      "It confirms what the candidate told you is true."),
    Q("e", "What is the main aim of an induction programme?", "Help new joiners understand the company, rules and their role",
      ["Test new joiners on job skills and drop those who score below the cut-off", "Collect fees from new joiners", "Decide the yearly bonus pool"],
      "A good induction speeds up settling in."),
    Q("e", "In a buddy system, the buddy is...", "A colleague who helps a new joiner settle in during the first weeks",
      ["The new joiner's reporting manager", "The senior manager who signs the new joiner's appraisal at year end", "The person who approves leave"],
      "A buddy gives informal, day-to-day help."),
    Q("m", "A candidate's monthly gross is ₹50,000 and deductions are ₹6,200. What is the in-hand salary?", "₹43,800",
      ["₹56,200", "₹44,800", "₹42,800"], "50,000 - 6,200 = ₹43,800.", chk="50000 - 6200"),
    Q("m", "A selected candidate stops replying during a 60-day notice period. What is the best step?", "Call them, ask openly about doubts and keep regular contact until joining",
      ["Withdraw the offer the same day", "Send a legal notice and inform their current employer about the offer", "Do nothing and hope they join"],
      "Regular contact cuts offer dropouts."),
    Q("m", "Which documents are usually collected at joining?", "ID and address proof, education certificates, relieving letter and bank details",
      ["Only a passport photo and a signature", "The candidate's property papers", "Medical history of the whole family and their parents' income proofs"],
      "Joining documents support records, payroll and verification."),
    Q("m", "What happens at the end of probation?", "The manager reviews performance and HR confirms, extends or ends it",
      ["The salary is cut by half automatically", "The employee must apply for the job again and attend a fresh interview with HR", "The employee is moved to another city"],
      "Confirmation is a formal review step."),
    Q("h", "An offer states CTC ₹7,20,000 including a 10% variable pay. What is the fixed pay per year?", "₹6,48,000",
      ["₹6,54,545", "₹7,92,000", "₹72,000"], "Variable = 10% of 7,20,000 = 72,000; fixed = 6,48,000.", chk="720000 - F(10, 100) * 720000"),
    Q("h", "Of 40 offers made last quarter, 30 were accepted and 6 of those did not join. What is the joining rate on offers made?", "60%",
      ["75%", "80%", "85%"], "Joined = 30 - 6 = 24; 24 / 40 = 60%.", chk="F(30 - 6, 40) * 100"),
])
QS["s4"] = ("hrxops", [
    Q("e", "In many Indian companies, CL, SL and EL stand for...", "Casual leave, sick leave and earned leave",
      ["Company leave, staff leave, extra leave", "Central leave, state leave, emergency leave", "Child leave, senior leave, early leave"],
      "These are the common leave types."),
    Q("e", "An experience letter states...", "The employee's role and period of work in the company",
      ["The employee's future salary at another job", "The employee's bank balance", "The employee's tax return details"],
      "It confirms employment history."),
    Q("e", "What is full and final settlement?", "Clearing all dues between employer and a leaving employee",
      ["The first salary paid to a new joiner", "A yearly bonus paid to every staff member who completes one full year of service", "A loan given to employees"],
      "It covers pending salary, leave encashment, recoveries and similar items."),
    Q("e", "Why hold an exit interview?", "To learn why people leave and what could improve",
      ["To stop the person from leaving by force", "To recover the employee's bonus", "To test the employee's skills again"],
      "Exit feedback shows patterns behind attrition."),
    Q("m", "An employee had 12 EL, took 5 and earned 1.5 more this month. What is the balance?", "8.5 days",
      ["6.5 days", "7 days", "18.5 days"], "12 - 5 + 1.5 = 8.5.", chk="F(12) - 5 + F('1.5')"),
    Q("m", "Where should copies of employees' Aadhaar and PAN be kept?", "In access-controlled HR records, shared only with those who need them",
      ["On a shared drive that the whole company can open", "In a WhatsApp group for HR and managers", "On the reception desk in a file"],
      "Personal data needs restricted access."),
    Q("m", "An employee asks for a relieving letter but has not returned the company laptop. What should you do?",
      "Explain the pending item from the exit checklist and help them close it",
      ["Issue the letter and forget the laptop", "Refuse to speak with the employee", "Deduct the full laptop price from the final salary without telling them first"],
      "Close checklist items openly and on record."),
    Q("m", "An HR audit finds 12 personnel files without signed offer copies. What is the best next step?",
      "List them, collect signed copies and add a joining checklist to stop repeats",
      ["Sign the copies on the employees' behalf", "Remove those employees from the HRMS until they come to HR and sign new copies", "Ignore it since they already joined"],
      "Fix the gap and fix the process that caused it."),
    Q("h", "A company has 22 working days in a month. An employee was absent without leave for 3 days. With pay based on 22 days, what share of the monthly salary is cut?", "About 13.6% (3/22)",
      ["About 10% (3/30)", "About 9.7% (3/31)", "About 11.5% (3/26)"], "3 / 22 = 13.6%.", chk="F(3, 22) * 100"),
    Q("h", "Under the Digital Personal Data Protection (DPDP) Act, which practice fits its idea of purpose limitation?",
      "Using a candidate's data only for the hiring purpose they gave it for",
      ["Selling candidate data to other companies", "Keeping every candidate's data forever, in case they apply again in later years", "Sharing data with any vendor who asks"],
      "Personal data should be used for the purpose it was collected for."),
])
QS["s5"] = ("hrxpay", [
    Q("e", "HRA in a salary structure stands for...", "House rent allowance", ["Health risk allowance", "Holiday reward amount", "Human resource advance"],
      "HRA is a common salary component."),
    Q("e", "What are payroll inputs from HR?", "Joiners, exits, leave without pay, salary changes and similar updates",
      ["The company's sales targets for the month", "Customer complaints from the support team and the sales team's monthly targets", "Vendor invoices for office supplies"],
      "Payroll can only be right if HR inputs are right."),
    Q("e", "A payslip shows...", "Earnings, deductions and net pay for a month",
      ["The company's profit for the year", "The employee's appraisal rating", "Only the employee's joining date"],
      "Payslips explain how pay was worked out."),
    Q("e", "Which body runs the Employees' Provident Fund?", "EPFO", ["SEBI", "RBI", "ESIC"], "EPFO administers PF."),
    Q("m", "Basic pay is ₹20,000 a month. If the employee PF rate is 12% of basic, what is the employee's monthly PF deduction?", "₹2,400",
      ["₹2,000", "₹1,200", "₹4,800"], "20,000 x 12% = ₹2,400.", chk="20000 * F(12, 100)"),
    Q("m", "An employee asks why their in-hand salary is lower than their CTC divided by 12. What is the best answer?",
      "CTC includes employer contributions and other items, and deductions come out of gross pay",
      ["HR made a mistake and will refund it", "In-hand pay is always exactly half of CTC, as fixed by labour law for all companies", "The bank takes a cut of every salary"],
      "CTC is not the same as take-home pay."),
    Q("m", "Professional tax in India is...", "A tax set by state governments, so it differs by state",
      ["A central tax at one rate for all states, collected along with income tax", "A tax only on doctors and lawyers", "A part of GST charged on salaries"],
      "Each state decides its own professional tax rules."),
    Q("m", "HR sends the leave-without-pay list after payroll is locked. What is the likely result?",
      "Salaries are paid wrong and must be recovered or adjusted next month",
      ["Nothing changes, because the payroll software finds and fixes leave errors on its own", "The employees get double pay", "The bank rejects all salaries"],
      "Late inputs cause errors and extra work."),
    Q("h", "Gross monthly wages are ₹18,000. If the employee ESI rate is 0.75%, what is the monthly employee ESI deduction?", "₹135",
      ["₹585", "₹180", "₹13.50"], "18,000 x 0.75% = ₹135.", chk="18000 * F('0.75') / 100"),
    Q("h", "Using the gratuity formula 15/26 x last monthly basic x completed years, what is the gratuity for ₹26,000 basic and 6 years?", "₹90,000",
      ["₹1,56,000", "₹78,000", "₹60,000"], "15 / 26 x 26,000 x 6 = ₹90,000.", chk="F(15, 26) * 26000 * 6"),
])
QS["s6"] = ("hrxer", [
    Q("e", "What is a grievance?", "A formal complaint by an employee about work or treatment",
      ["A reward for good performance", "A request for a laptop upgrade", "A type of leave"], "Grievances need a fair, recorded process."),
    Q("e", "A show cause notice asks an employee to...", "Explain in writing why action should not be taken for an alleged misconduct",
      ["Show their ID card at the gate", "Show proof of their degree again", "Present their work to the management with proof of good performance"],
      "It gives the employee a chance to respond."),
    Q("e", "Under the POSH Act, 2013, which workplaces must form an Internal Committee?", "Those with 10 or more employees",
      ["Only those with 500 or more employees", "Only government offices", "Only factories with night shifts"],
      "The Act requires an Internal Committee at workplaces with 10 or more employees."),
    Q("e", "A code of conduct sets out...", "Expected behaviour and what counts as misconduct",
      ["Each employee's salary band", "The company's product price list", "The canteen menu for the week"],
      "It tells everyone what is and is not acceptable."),
    Q("m", "Two employees give different stories about an argument. What should HR do first?", "Hear both separately, note facts and check with witnesses",
      ["Believe the senior employee", "Suspend both at once", "Ask them to settle it in the team chat"],
      "Gather facts fairly before deciding."),
    Q("m", "Two employees broke the same rule last month. One got a warning, one was let go. What is the main risk?",
      "Unfair, inconsistent action that can be challenged and hurts trust",
      ["None, managers can choose freely", "The warning was too strict", "Payroll errors in the next month"],
      "Consistent action is a basic fairness test."),
    Q("m", "An employee reports sexual harassment by a manager. What should HR do?",
      "Guide the complaint to the Internal Committee and protect confidentiality",
      ["Ask the manager to investigate the complaint himself and report back to HR", "Discuss it with the manager's team first", "Ask the employee to adjust and avoid the manager"],
      "POSH complaints go to the Internal Committee."),
    Q("m", "Under the Maternity Benefit Act, how many weeks of paid maternity leave do eligible women usually get for the first two children?", "26 weeks",
      ["12 weeks", "16 weeks", "52 weeks"], "The Act provides up to 26 weeks for the first two children."),
    Q("h", "India's four labour codes cover which areas?", "Wages, industrial relations, social security, and safety and working conditions",
      ["Wages, income tax, GST and customs", "Recruitment, training, appraisals, promotions and exits of permanent staff", "Banking, insurance, pensions and loans"],
      "The codes merge many older labour laws into four."),
    Q("h", "During a domestic enquiry, what does 'natural justice' require?", "The employee hears the charges and gets a fair chance to reply",
      ["The enquiry is finished in one hour", "The manager who raised the charge also acts as the judge and the main witness", "The employee is not told the charges"],
      "A fair hearing is the core of natural justice."),
])
QS["s7"] = ("hrxperf", [
    Q("e", "What does SMART stand for in goal setting?", "Specific, Measurable, Achievable, Relevant, Time-bound",
      ["Simple, Modern, Accurate, Real, Total", "Strong, Meaningful, Active, Rapid, Tested", "Shared, Managed, Approved, Rated and Tracked by HR"],
      "SMART goals are clear and checkable."),
    Q("e", "A KRA is...", "A key result area: a main part of a role a person is accountable for",
      ["A kind of leave", "A tax form", "A recruitment agency that the company pays for every hire it makes"], "KRAs define what a role must deliver."),
    Q("e", "What is a training needs analysis?", "Finding the skill gaps that training should close",
      ["Counting the chairs in a training room", "Paying trainers on time", "Booking trainers and hotels for the yearly offsite and team outing"],
      "Training should target real gaps."),
    Q("e", "360-degree feedback collects input from...", "Manager, peers, reportees and sometimes customers",
      ["Only the employee's manager", "Only the HR head", "Clients only, through a yearly survey sent by the sales team"], "Many viewpoints give a fuller picture."),
    Q("m", "Which of these goals for a support team passes the SMART test?", "Cut average ticket closure time from 48 to 36 hours by 30 June",
      ["Work harder this quarter", "Be better with customers and close more tickets than last year", "Improve quality soon"], "It is specific, measurable and time-bound."),
    Q("m", "What is a common complaint about forced bell-curve ratings?", "Good teams are forced to rate some people low",
      ["Every employee gets the top rating", "It takes too long to explain to managers and needs extra software", "It removes all paperwork"],
      "Forced distribution can be unfair to strong teams."),
    Q("m", "Feedback works best when it is...", "Specific, timely and about behaviour, not the person",
      ["Saved for the yearly appraisal so that it covers the whole year at once", "Given only in front of the team", "Short and vague to avoid hurt"],
      "Timely, specific feedback can be acted on."),
    Q("m", "eNPS asks employees how likely they are to recommend the company as a place to work on a 0-10 scale. Who counts as promoters?", "Those who answer 9 or 10",
      ["Those who answer 7 or 8", "Those who answer 5 or more", "Those who answer 0 to 6"], "Promoters are 9-10; detractors are 0-6."),
    Q("h", "Of 200 survey replies, 90 are promoters (9-10), 70 passives (7-8) and 40 detractors (0-6). What is the eNPS?", "25",
      ["45", "20", "65"], "eNPS = % promoters - % detractors = 45 - 20 = 25.", chk="F(90 - 40, 200) * 100"),
    Q("h", "Trainees scored 52% on a test before a course and 78% after. What is the relative improvement?", "50%",
      ["26%", "33%", "78%"], "(78 - 52) / 52 = 50%.", chk="F(78 - 52, 52) * 100"),
])
QS["s8"] = ("hrxdata", [
    Q("e", "Attrition rate measures...", "How many employees left, as a share of average headcount",
      ["How many people applied for jobs", "How many employees got promoted", "How many trainings were held and how many people attended each one"],
      "Attrition shows how many people are leaving."),
    Q("e", "Absenteeism rate is about...", "Days lost to unplanned absence compared with days scheduled",
      ["Leave taken on public holidays", "Time spent in meetings compared with time spent on actual work", "Days worked from home"], "It tracks unplanned absence."),
    Q("e", "Offer acceptance rate is...", "Offers accepted divided by offers made",
      ["Offers made divided by applications", "Joiners divided by employees", "Interviews divided by openings"], "It shows how attractive your offers are."),
    Q("e", "Which Excel feature quickly summarises headcount by department and location?", "A pivot table",
      ["Spell check", "Freeze panes", "Page layout view"], "Pivots group and count data fast."),
    Q("m", "18 people left this year. Average headcount was 150. What is the attrition rate?", "12%",
      ["18%", "8.3%", "15%"], "18 / 150 = 12%.", chk="F(18, 150) * 100"),
    Q("m", "A team scheduled 2,000 working days in a month and lost 60 to unplanned absence. What is the absenteeism rate?", "3%",
      ["6%", "0.3%", "30%"], "60 / 2,000 = 3%.", chk="F(60, 2000) * 100"),
    Q("m", "Attrition jumped in one team. What is the best next step?", "Check exits by manager, tenure and reason, then talk to the team",
      ["Raise salaries for the whole company by 10% to stop people from leaving", "Stop reporting attrition", "Blame the job market"],
      "Find where and why before acting."),
    Q("m", "Which belongs on a monthly HR dashboard for managers?", "Headcount, attrition, open positions and time to fill against targets",
      ["Each employee's bank account number", "Every employee's home address", "Each employee's salary, bank account number and home address"],
      "Dashboards show trends, not personal data."),
    Q("h", "Recruitment costs this quarter were ₹3,60,000 for 24 hires. What is the cost per hire?", "₹15,000",
      ["₹1,500", "₹14,400", "₹8,640"], "3,60,000 / 24 = ₹15,000.", chk="F(360000, 24)"),
    Q("h", "Women are 54 of 180 employees. After 20 new hires, 14 of them women, what is the share of women?", "34%",
      ["30%", "35%", "70%"], "(54 + 14) / 200 = 34%.", chk="F(54 + 14, 180 + 20) * 100"),
])
QS["s9"] = ("hrxproj", [
    Q("e", "What makes an HR project convincing in an interview?", "A real problem, the tool you built, and what the numbers show",
      ["A long essay on HR theory with quotes from famous management books", "A template downloaded and renamed", "Only a certificate from a course"],
      "Show the work and its result."),
    Q("m", "Which line about a recruitment tracker project is strongest?", "Tracked 60 candidates for 5 roles; time to fill shown by role",
      ["Made an Excel tracker for recruitment as part of my college HR project work", "Interested in recruitment work", "Good at managing many tasks"], "Specific numbers make it believable."),
    Q("e", "What data should your HR projects use?", "Made-up but realistic data, with a note saying so",
      ["Real employee data from a friend's company", "A real candidate list from a job portal", "Your college's student records"],
      "Never share real personal data."),
    Q("m", "How should you explain your attrition report?", "Situation, data, what you found, the actions and the result",
      ["Read every number on the sheet aloud", "Show only the chart colours and the fonts you chose for the report", "Talk only about the Excel version"],
      "A clear structure shows clear thinking."),
    Q("h", "The interviewer asks how your leave tracker would work for 5,000 employees. What is the best answer?",
      "Move it to an HRMS with approvals, auto accruals and reports",
      ["Email a copy of the sheet to each of the 5,000 employees", "Large companies do not track leave", "It would work the same with no change, since Excel can hold a million rows"],
      "Show how scale changes the tool."),
])

TASKS = {
    "s1": ["Draw the employee lifecycle for a made-up 200-person company and write which HR task happens at each stage.",
           "Write a polite email to a new joiner with their joining date, time, address, documents to bring and a contact person."],
    "s2": ["Write a job description for a Customer Support Executive in Hyderabad, with must-have and good-to-have skills.",
           "Make an interview scorecard with 5 competencies, a 1-5 scale and example questions for each."],
    "s3": ["Draft an offer letter template and a joining checklist for a made-up company.",
           "Plan a one-day induction for 10 new joiners: sessions, speakers, timings and a feedback form."],
    "s4": ["Build a leave tracker in Google Sheets for 20 employees with CL, SL and EL balances and a monthly summary.",
           "Write an exit checklist covering assets, access, dues, letters and an exit interview form."],
    "s5": ["Make a salary structure for a ₹4,80,000 CTC role with basic, HRA, allowances, employer PF and in-hand pay, with the rates you assumed written clearly.",
           "Create a monthly payroll input sheet with joiners, exits, leave without pay and salary changes for 30 made-up employees."],
    "s6": ["Write a grievance handling procedure with steps, timelines and who handles each level.",
           "Prepare a 10-slide POSH awareness session: what harassment is, the Internal Committee and how to complain."],
    "s7": ["Write SMART goals and 3 KPIs each for a recruiter, an HR operations executive and a payroll executive.",
           "Design a 10-question engagement survey and show how you would calculate eNPS from sample answers."],
    "s8": ["Build an HR dashboard in Excel from 200 made-up employee rows: headcount, attrition, absenteeism and open roles.",
           "Write a one-page note from the dashboard: 3 numbers that moved, why, and the actions."],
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
