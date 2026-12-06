#!/usr/bin/env python3
"""Talent Acquisition (IT Recruiter): writes the roadmap and quiz JSON.

python3 scripts/paths/talent-acquisition.py            write both files
python3 scripts/paths/talent-acquisition.py --verify   also check every number question by running it
"""

import json
import re
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "talent-acquisition"
TITLE = "Talent Acquisition (IT Recruiter)"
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
LTB = web("LinkedIn Talent Blog", "https://www.linkedin.com/business/talent/blog")
RHO = web("Recruiting, Hiring, and Onboarding Employees (Coursera, free to audit)", "https://www.coursera.org/learn/recruiting-hiring-onboarding-employees")
GSEARCH = web("Refine Google searches (Google Search help)", "https://support.google.com/websearch/answer/2466433")
SHRM = web("SHRM: HR tools and samples", "https://www.shrm.org/topics-tools")
AIHR = yt("AIHR (Academy to Innovate HR)", "AIHR")

S = []
S.append(step(1, "Recruitment basics and the IT industry", "1-2 weeks",
    [("Core", ["What an IT recruiter does", "Types of IT companies: services, product, GCCs, startups", "The recruitment life cycle",
               "In-house TA, agencies and RPO", "Common IT job titles", "Business email and calling etiquette", "Recruitment metrics basics"]),
     ("Advanced", ["IT hiring seasons and campus cycles", "Permanent, contract and contract-to-hire roles", "Working with hiring managers",
                   "Employer branding basics", "Ethics and candidate privacy"])],
    tips(["Learn how your company makes money and which teams hire most; it makes every call with candidates easier.",
          "Track every candidate and every call in one tracker from day one."],
         ["Promising candidates a role, salary or timeline you have not confirmed.", "Sharing candidate details with anyone outside the hiring process."],
         ["A weekly update that hiring managers look forward to", "Candidates who refer friends after you rejected them politely"]),
    [RHO, LTB, AIHR, yt("Leila Gharani", "LeilaGharani")],
    note="IT recruiting rewards people who are curious about technology, organised, persuasive and honest with candidates."))
S.append(step(2, "Understanding tech roles and skills", "2-3 weeks",
    [("Core", ["How software is built: the SDLC", "Frontend, backend and full stack", "Java, Python, .NET and JavaScript stacks", "Testing and QA roles",
               "Cloud and DevOps roles", "Data and AI roles", "Reading a tech job description"]),
     ("Advanced", ["Seniority levels and years of experience", "Must-have versus good-to-have skills", "Tech words: APIs, microservices, CI/CD",
                   "ERP roles: SAP and Salesforce", "Cyber security roles"])],
    tips(["Ask a developer friend to explain their project in 10 minutes; note every word you did not know and look it up.",
          "Keep a skills cheat-sheet: role, core skills, tools, related titles."],
         ["Matching keywords without understanding them (Java and JavaScript are different).", "Pretending to understand a hiring manager; ask instead."],
         ["Telling a weak profile from a strong one in a 5-minute call", "Spotting that a 'React developer' role also needs Node.js"]),
    [web("MDN: Learn web development", "https://developer.mozilla.org/en-US/docs/Learn"), web("Microsoft Learn", "https://learn.microsoft.com/en-us/training/"),
     yt("freeCodeCamp", "freecodecamp"), yt("ByteByteGo", "ByteByteGo"), yt("Apna College", "ApnaCollegeOfficial", "Hindi")],
    milestone="Recruitment Trainee, Sourcing Executive"))
S.append(step(3, "Sourcing candidates", "2-3 weeks",
    [("Core", ["Job portals: Naukri, LinkedIn, Indeed, foundit", "Boolean search", "LinkedIn search and InMails", "Writing job posts", "Employee referrals",
               "Building a talent pool", "Active and passive candidates"]),
     ("Advanced", ["X-ray search with Google", "Sourcing on GitHub and tech communities", "Diversity sourcing", "Campus and off-campus drives",
                   "Sourcing for niche skills"])],
    tips(["Save your best Boolean strings in a document and improve them every week.", "Write outreach that mentions something specific from the person's profile."],
         ["Mass copy-paste messages to hundreds of people.", "Contacting candidates who asked not to be contacted."],
         ["A Boolean string that finds 50 good profiles for a rare skill", "A referral drive that fills three roles"]),
    [GSEARCH, LTB, web("Naukri Recruiter help", "https://recruit.naukri.com/"), AIHR]))
S.append(step(4, "Screening and assessing candidates", "2 weeks",
    [("Core", ["Screening applications against the JD", "Phone screening calls", "Checking notice period and current CTC", "Red flags in candidate profiles",
               "Technical screening with hiring managers", "Coordinating coding tests and assignments", "Shortlisting and submission notes"]),
     ("Advanced", ["Behavioural questions", "Structured interviews and scorecards", "Avoiding bias", "Fake experience and proxy interviews", "Assessing communication"])],
    tips(["Use the same 6-8 screening questions for every candidate for one role.", "Write a 4-line submission note: skills, experience, notice, CTC and why this person fits."],
         ["Sending a profile to the manager without speaking to the candidate.", "Judging candidates by college name, accent or gender."],
         ["Submissions with a high interview rate", "Catching a proxy interview before an offer"]),
    [RHO, SHRM, AIHR, web("Google re:Work: structured interviewing", "https://rework.withgoogle.com/")]))
S.append(step(5, "Interview coordination and candidate experience", "2 weeks",
    [("Core", ["Scheduling interviews", "Panel coordination", "Setting up video interviews", "Collecting feedback", "Candidate follow-ups",
               "Keeping candidates warm", "Rejection messages"]),
     ("Advanced", ["Hiring drives and walk-ins", "Reducing interview no-shows", "Candidate NPS", "Hiring manager intake meetings", "Tracking stages in an ATS"])],
    tips(["Send the invite, the interviewer's name, the round and the link in one message, and confirm on the day.",
          "Chase feedback within 24 hours of every round."],
         ["Leaving candidates without an update for a week.", "Rescheduling a round three times without an apology."],
         ["A hiring drive that interviews 100 people in a day", "Candidate experience scores that rise quarter on quarter"]),
    [web("Google Calendar help", "https://support.google.com/calendar/"), web("Microsoft Teams help", "https://support.microsoft.com/en-us/teams"), LTB, AIHR],
    milestone="IT Recruiter, Talent Acquisition Executive"))
S.append(step(6, "Offers, negotiation and joining", "2 weeks",
    [("Core", ["CTC structure for IT roles", "Fixed and variable pay", "Negotiating the salary hike", "Offer approvals", "Offer letters",
               "Notice period and buyout", "Background verification"]),
     ("Advanced", ["Counter-offers", "Offer dropout risk", "Joining bonus and relocation", "Pre-joining engagement", "Handing over to onboarding"])],
    tips(["Know the approved budget before the salary talk, and ask for the candidate's expectation first.", "Keep in touch every week during the notice period."],
         ["Agreeing a number you have no approval for.", "Hiding variable pay inside the CTC without explaining it."],
         ["Closing a candidate with a counter-offer in hand", "Bringing joining rates above 85%"]),
    [RHO, SHRM, yt("CA Rachana Ranade", "CARachanaRanade", "Hindi"), AIHR]))
S.append(step(7, "ATS, trackers and recruitment tools", "1-2 weeks",
    [("Core", ["Applicant tracking systems", "Job requisitions in an ATS", "Pipeline stages", "Excel trackers for recruitment", "LinkedIn Recruiter basics",
               "Email templates", "Calendar and scheduling tools"]),
     ("Advanced", ["AI tools in sourcing, used with care", "Recruitment CRM and nurture campaigns", "Data privacy: DPDP Act basics", "ATS reports",
                   "Automation with forms and sheets"])],
    tips(["Update the ATS the same day after every call.", "Keep templates short and personal: one line about the person, one about the role."],
         ["Pasting candidate data into AI tools without checking company policy.", "Keeping candidates in your personal phone instead of the ATS."],
         ["A pipeline view that shows every stuck candidate", "A nurture list that fills a role in a week"]),
    [web("Zoho Recruit help", "https://www.zoho.com/recruit/help/"), XL, SHEETS, LTB]))
S.append(step(8, "Recruitment metrics and stakeholder management", "1-2 weeks",
    [("Core", ["Time to fill", "Time to hire", "Offer acceptance rate", "Submission-to-interview ratio", "Source of hire", "Cost per hire", "Weekly hiring report"]),
     ("Advanced", ["Quality of hire", "Funnel conversion analysis", "Hiring forecast", "Managing recruitment agencies", "Business reviews with hiring managers"])],
    tips(["Show the funnel (sourced, screened, submitted, interviewed, offered, joined) for every role each week.", "Bring data to the hiring manager when you push back."],
         ["Reporting only the number of calls made.", "Blaming the market without numbers."],
         ["Proving that one source gives the best joiners", "A forecast that tells the team how many recruiters a quarter needs"]),
    [XL, web("Looker Studio help", "https://support.google.com/looker-studio/"), yt("Chandoo", "chandoo_"), AIHR],
    milestone="Talent Acquisition Specialist, Senior IT Recruiter"))

PROJECTS = [
    proj("Boolean search playbook for 5 IT roles",
         "Boolean and X-ray strings for Java backend, React frontend, QA automation, DevOps and data analyst roles, with what each string finds and how you improved it."),
    proj("Recruitment tracker with funnel dashboard",
         "A Google Sheets tracker for 4 made-up IT openings and 80 candidates with stages, sources and dates, plus a dashboard of funnel, time to fill and source of hire."),
    proj("Candidate screening kit",
         "For one role (for example a Python developer in Bengaluru): a clear JD, 8 screening questions, a scorecard and two sample submission notes."),
    proj("Hiring drive plan for 50 freshers",
         "Plan a campus or walk-in drive: colleges, timeline, rounds, panel needs, budget in rupees, candidate messages and the reports you would share."),
]
S.append(projects_step("2-3 weeks", "IT Recruiter (fresher)", PROJECTS,
    tips(["Use made-up candidates, but real job types and realistic Indian salaries and cities.", "Explain the numbers your tracker shows, not just the layout."],
         ["Real candidate data or contact details in shared files.", "Boolean strings copied without testing them."],
         ["A 2-minute video of your dashboard updating", "Screenshots of your Boolean strings finding results"]),
    [SHEETS, GSEARCH]))
S.append(interview_step("1 week", "Requirement -> Sourcing plan -> Screening -> Closing -> Result",
    ["HR and self-introduction", "Tech awareness round", "Live sourcing test with Boolean search", "Role-play: screening call", "Role-play: offer negotiation",
     "Explaining your own projects"],
    tips(["Practise a 5-minute screening call for a Java developer, out loud.", "Prepare one story of convincing a hesitant candidate using the framework."],
         ["Saying 'I like talking to people' with no example.", "Mixing up basic tech terms in the tech awareness round."],
         ["Writing a Boolean string live and explaining it", "Showing your funnel dashboard and what it tells you"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Find and hire people for IT and tech jobs: tech roles and skills, sourcing and Boolean search, screening, interviews, offers and joining, ATS tools and hiring metrics. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Right person, right role, right time.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate (BBA, BA, B.Com, B.Sc, B.Tech) or MBA HR student", "time": "3-4 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in recruitment, staffing or HR", "time": "2 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already hires for IT roles end to end", "time": "5-6 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Recruitment Trainee, Sourcing Executive, HR Executive and US IT Recruiter roles. IT staffing firms and recruitment agencies in Bengaluru, Hyderabad, Pune, Chennai and Noida hire many freshers.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Understand IT roles and read tech job descriptions", "Source candidates with Boolean and X-ray search", "Screen candidates fairly and write submission notes",
               "Run interviews and keep candidates engaged", "Close offers and reduce dropouts", "Report funnel, time to fill and source of hire"],
    "steps": S,
}


# ---------------------------------------------------------------- quiz

QS["s1"] = ("tacbasic", [
    Q("e", "What is the main job of an IT recruiter?", "Finding and hiring the right people for tech roles",
      ["Writing and testing code for the company's clients", "Running payroll and PF for all IT staff", "Selling software licences to clients"],
      "Recruiters source, screen and close candidates."),
    Q("e", "What does RPO stand for in recruitment?", "Recruitment process outsourcing",
      ["Regional placement office", "Recruiter performance objective", "Resource planning order"], "An RPO firm runs some or all hiring for a client."),
    Q("e", "A GCC in Indian IT hiring usually means...", "A global capability centre: an in-house tech centre of a foreign company",
      ["A government computer course", "A group of campus colleges that run joint placement drives each year", "A general contract clause"], "Many GCCs in Bengaluru and Hyderabad hire tech talent."),
    Q("e", "In a contract-to-hire role, the person...", "Starts on contract and may later become permanent",
      ["Is permanent from the first day, with all benefits", "Works only on weekends", "Is never paid a salary"],
      "C2H lets both sides try before a permanent offer."),
    Q("m", "A hiring manager says, 'I need someone yesterday.' What is your best first step?", "Hold a short intake call to agree must-haves, budget and timeline",
      ["Send 50 profiles within the hour so the manager can pick quickly", "Post the job and wait for applications", "Ask HR to cancel the role"],
      "A clear brief saves time later."),
    Q("m", "A candidate asks about salary in the first call. What is the best reply?", "Share the approved range honestly and ask their expectation",
      ["Promise a 100% hike to keep them interested, and fix the number later", "Refuse to talk about money", "Say there is no budget at all"],
      "Honesty early prevents dropouts later."),
    Q("m", "Which is a service-based IT company model?", "Building and running software for client companies on projects",
      ["Selling only its own app to consumers through app stores and ads", "Running a chain of retail shops", "Making laptops in a factory"],
      "Service firms bill clients for project work."),
    Q("m", "Why must candidate details be kept private?", "They are personal data, shared only for the hiring purpose",
      ["Because candidates pay recruiters a fee to keep their details private", "To stop managers from seeing them", "There is no reason to"],
      "Privacy protects candidates and the company."),
    Q("h", "You had 120 profiles sourced, 30 submitted, 12 interviewed and 3 offered. What is the submission-to-offer ratio?", "10:1",
      ["4:1", "40:1", "2.5:1"], "30 submissions / 3 offers = 10.", chk="F(30, 3)"),
    Q("h", "Campus hiring in Indian IT mostly happens...", "Months before graduation, with joining after the final exams",
      ["Only after final graduation results are declared by the university", "Only in the month of joining", "Only for experienced people"],
      "Campus drives usually run in the final year."),
])
QS["s2"] = ("tactech", [
    Q("e", "What does a frontend developer mainly build?", "The part of an app users see and click",
      ["The database servers in the data centre", "The company's tax returns", "Network cables"],
      "Frontend is the user interface."),
    Q("e", "Java and JavaScript are...", "Two different languages used for different work",
      ["The same language, renamed when it moved from desktop to web", "Both only database tools", "Both testing tools"], "A classic keyword trap for recruiters."),
    Q("e", "SDLC stands for...", "Software development life cycle", ["System data log centre", "Software design license code", "Server deployment load check"],
      "The stages of building software."),
    Q("e", "A QA automation engineer usually works with...", "Selenium or Playwright and a programming language",
      ["Photoshop and Illustrator for app screen designs and banners", "Tally and GST returns", "AutoCAD"], "Automation testers write test code."),
    Q("m", "A JD says 'Spring Boot, microservices, Kafka'. Which stack is this?", "Java backend",
      ["Frontend with React", "Data analysis with Excel", "Mobile apps with Swift"], "Spring Boot is a Java framework."),
    Q("m", "Which skills fit a DevOps engineer role?", "CI/CD pipelines, Docker, Kubernetes and a cloud",
      ["Recruiting, onboarding and payroll", "Logo design and video editing", "Selling and cold calling"],
      "DevOps automates building, testing and deploying."),
    Q("m", "A candidate has 'React, Redux, TypeScript'. Which role fits best?", "Frontend developer",
      ["Database administrator for Oracle systems", "Network engineer", "SAP FICO consultant"], "These are frontend tools."),
    Q("m", "What is an API, in simple words?", "A defined way for one program to ask another for data or actions",
      ["A type of laptop", "A kind of recruitment agency that supplies contract developers on demand", "A salary component"], "APIs connect software systems."),
    Q("h", "A JD lists 'must-have: Python, SQL; good-to-have: Airflow'. A candidate has Python and Airflow but no SQL. What should you do?",
      "Treat them as not meeting the must-have unless the manager agrees",
      ["Submit them, since two skills match out of three", "Reject the role", "Change the JD"], "Must-haves are must-haves."),
    Q("h", "Which title is usually more senior?", "Staff engineer", ["Associate engineer", "Trainee engineer", "Junior developer"],
      "Staff engineer is above senior in many product firms."),
])
QS["s3"] = ("tacsrc", [
    Q("e", "In Boolean search, what does AND do?", "Finds profiles with all the words",
      ["Finds profiles with any one of the words", "Removes a word from results", "Finds an exact phrase"], "AND narrows results."),
    Q("e", "What does OR do in a Boolean string?", "Finds profiles with any of the words",
      ["Finds profiles with every one of the listed words", "Removes words", "Sorts results"], "OR widens results."),
    Q("e", "How do you search for an exact phrase such as data engineer?", "Put it in double quotes: \"data engineer\"",
      ["Write it in capital letters so the portal treats it as one term", "Add a star after it", "Use a minus sign"], "Quotes keep words together."),
    Q("e", "A passive candidate is someone who...", "Is not job hunting but may move for the right role",
      ["Is actively applying to many jobs this week", "Has no skills", "Has been rejected twice"], "Passive talent needs good outreach."),
    Q("m", "Which string finds Java developers with Spring, but not interns?", "Java AND Spring NOT intern",
      ["Java OR Spring OR intern", "\"Java Spring intern\"", "Java NOT Spring AND intern"], "NOT excludes intern."),
    Q("m", "What does site:linkedin.com/in do in a Google search?", "Limits results to public LinkedIn profile pages",
      ["Opens LinkedIn Recruiter for free and shows private contact details", "Sends InMails", "Deletes old profiles"], "This is called X-ray search."),
    Q("m", "Which outreach message is best for a passive candidate?", "A short note on their work, the role and one reason it fits them",
      ["'Urgent opening!! Send profile ASAP!!' sent to all", "A long company history with no role details", "Only a JD attachment"],
      "Personal, short messages get replies."),
    Q("m", "Which string finds React or Angular developers in Pune?", "(React OR Angular) AND Pune",
      ["React AND Angular AND NOT Pune", "React OR Angular OR Pune", "\"React Angular Pune\""], "Brackets group the OR part."),
    Q("h", "A string returns 15,000 profiles. What is the best way to narrow it?", "Add must-have skills with AND and exclude wrong titles with NOT",
      ["Add more OR terms for every related skill and title you can think of", "Remove all the skills", "Use only the company name"], "AND and NOT narrow results."),
    Q("h", "Referrals made 20 hires at ₹25,000 bonus each; a portal plan of ₹6,00,000 made 30 hires. Which costs less per hire?",
      "Portal: ₹20,000 per hire", ["Referrals: ₹20,000 per hire", "Portal: ₹25,000 per hire", "Both cost ₹25,000 per hire"],
      "6,00,000 / 30 = ₹20,000 vs ₹25,000 for referrals.", chk="F(600000, 30)"),
])
QS["s4"] = ("tacscr", [
    Q("e", "Why ask for the notice period in a screening call?", "To know when the candidate can join",
      ["To decide the salary hike for their next appraisal", "To check their age", "To find their hometown"], "Joining dates shape the plan."),
    Q("e", "A submission note to a hiring manager should have...", "Key skills, experience, notice, CTC and why the person fits",
      ["Only the candidate's photo", "The candidate's family details", "Your opinion of their looks, accent and the way they dress"], "Managers decide faster with a clear note."),
    Q("e", "What is a proxy interview?", "Someone else attends the interview in the candidate's place",
      ["An interview held in the office cafeteria at lunch time", "A second round", "An HR round"], "Proxy interviews are fraud."),
    Q("e", "Why use the same screening questions for every candidate?", "So candidates can be compared fairly",
      ["So that the calls finish in under two minutes each", "So candidates can cheat", "So you need no notes"], "Consistency reduces bias."),
    Q("m", "A candidate has 'Python' listed but cannot name one project where they used it. What should you do?", "Ask specific follow-ups and note the doubt for the manager",
      ["Submit them; the keyword matches", "End the call rudely", "Add some Python projects to their profile yourself before sending it on"],
      "Probe claims before submitting."),
    Q("m", "Which is a red flag in a candidate profile?", "Two jobs with overlapping full-time dates and no explanation",
      ["A short gap after a layoff in 2023", "A move from an IT services company to a product company after 3 years", "A degree from a small college"],
      "Overlaps need clarifying; gaps alone are not red flags."),
    Q("m", "Which behavioural question fits a team lead role?", "'Tell me about a time you resolved a conflict in your team.'",
      ["'What is your father's job?'", "'Are you married, and do you plan to have children in the next few years?'", "'Which caste are you from?'"], "Personal questions are off limits."),
    Q("m", "During a video round, the candidate's lips do not match the audio and someone seems to prompt them. What should you do?",
      "Flag it, ask for a camera-on follow-up round and verify identity",
      ["Ignore it if the answers are good, since the skills are what really matter", "Reject without a word", "Make an offer quickly"], "Verify before going further."),
    Q("h", "You submitted 25 profiles and 10 got interviews. What is the submission-to-interview rate?", "40%", ["25%", "10%", "60%"],
      "10 / 25 = 40%.", chk="F(10, 25) * 100"),
    Q("h", "A strong candidate's current CTC is ₹9 lakh and the role's budget tops out at ₹11 lakh. They expect a 40% hike. What is the gap?", "₹1.6 lakh",
      ["₹2 lakh", "₹3.6 lakh", "₹0.4 lakh"], "Expectation = 9 x 1.4 = 12.6 lakh; 12.6 - 11 = 1.6 lakh.", chk="F(9) * F(14, 10) - 11"),
])
QS["s5"] = ("tacint", [
    Q("e", "A good interview invite includes...", "Date, time, round, interviewer, link or address and a contact",
      ["Only 'Interview tomorrow, be ready'", "The salary of the interviewer", "The names and current salaries of the other candidates in the same round"], "Complete invites cut no-shows."),
    Q("e", "When should you collect interview feedback?", "Within a day of each round", ["At the end of the month", "Only if the candidate asks", "Never"],
      "Fast feedback keeps candidates interested."),
    Q("e", "Candidate NPS measures...", "How likely candidates are to recommend your hiring process",
      ["How many candidates joined the company this year", "How fast the internet was during calls and whether video stayed on", "Interviewer salaries"],
      "It tracks candidate experience."),
    Q("e", "An intake meeting with a hiring manager is held...", "At the start, to agree the role, must-haves and process",
      ["After the candidate has joined and finished probation", "Only when a candidate rejects an offer", "At year end"], "Align before sourcing."),
    Q("m", "A candidate was rejected after the final round. How should you tell them?", "Call or write promptly, thank them and give brief, useful feedback",
      ["Stop replying to their calls and messages", "Tell them the manager disliked them personally, so they do not apply again", "Post it on social media"],
      "Respectful rejections protect the brand."),
    Q("m", "Interview no-shows are high for a walk-in drive. What helps most?", "Confirm a day before and on the morning, with clear directions",
      ["Invite twice as many people and hope enough turn up", "Cancel the drive", "Blame candidates"], "Reminders reduce no-shows."),
    Q("m", "A panel member cancels 30 minutes before a round. What should you do?", "Find a backup interviewer or reschedule and apologise to the candidate",
      ["Let the candidate wait without a word", "Take the technical round yourself using questions found online", "Cancel the role"], "Respect the candidate's time."),
    Q("m", "Feedback from two panellists conflicts. What is the best step?", "Ask both for specific evidence and help the manager decide",
      ["Pick the senior panellist's view without asking anything", "Reject the candidate", "Ignore both and offer"],
      "Decisions should rest on evidence."),
    Q("h", "A drive has 6 panels; each round takes 45 minutes and runs from 10:00 to 17:30 with a 45-minute lunch. How many interviews can run?", "54",
      ["60", "48", "36"], "6.75 hours / 0.75 = 9 per panel; 9 x 6 = 54.", chk="F(7 * 60 + 30 - 45, 45) * 6"),
    Q("h", "40 candidates rated the process: 18 promoters, 14 passives and 8 detractors. What is candidate NPS?", "25",
      ["45", "20", "35"], "45% - 20% = 25.", chk="F(18 - 8, 40) * 100"),
])
QS["s6"] = ("tacoff", [
    Q("e", "In an IT offer, variable pay is...", "Pay linked to company or personal performance",
      ["Fixed pay paid every month without any condition", "The joining bonus", "The PF share"], "It can vary year to year."),
    Q("e", "A notice period buyout means...", "Someone pays to shorten the candidate's notice period",
      ["The candidate buys shares in the new company", "The candidate leaves the old job without telling anyone or serving notice", "The salary is cut"],
      "The new employer or candidate pays the old employer for unserved notice."),
    Q("e", "What is a counter-offer?", "The current employer offers more to keep the candidate",
      ["A second interview round with a new hiring panel", "A reduced offer", "An offer for a different role"], "Counter-offers cause many dropouts."),
    Q("e", "Background verification for IT hires usually checks...", "Past employment, education and identity",
      ["Social media followers", "Favourite programming language", "Their hobbies, sports and the clubs they belong to"], "It confirms the claims made."),
    Q("m", "Current CTC is ₹8,00,000 and the agreed hike is 30%. What is the offered CTC?", "₹10,40,000",
      ["₹10,00,000", "₹11,40,000", "₹8,30,000"], "8,00,000 x 1.3 = ₹10,40,000.", chk="800000 * F(13, 10)"),
    Q("m", "A candidate with an offer from you gets a counter-offer. What is the best move?", "Talk about why they wanted to move and what your role offers",
      ["Match any number they ask without checking approval", "Withdraw your offer immediately", "Threaten them"],
      "Revisit their reasons, not just money."),
    Q("m", "An offer CTC is ₹12,00,000 with 15% variable. What is the fixed CTC?", "₹10,20,000",
      ["₹10,43,478", "₹13,80,000", "₹1,80,000"], "12,00,000 - 1,80,000 = ₹10,20,000.", chk="1200000 * F(85, 100)"),
    Q("m", "During a 90-day notice period, what helps keep a selected candidate?", "Regular check-ins and early meetings with the team",
      ["No contact until joining day, to give them space", "Asking them to resign earlier", "Reducing the offer"], "Engagement reduces dropouts."),
    Q("h", "Of 50 offers made, 36 were accepted and 30 joined. What is the joining rate on offers made?", "60%", ["72%", "83%", "50%"],
      "30 / 50 = 60%.", chk="F(30, 50) * 100"),
    Q("h", "A candidate asks for ₹14 lakh; budget is ₹13 lakh and they have a ₹13.5 lakh competing offer. What is a sound approach?",
      "Seek approval for up to ₹13.5 lakh, or offer a joining bonus within policy",
      ["Agree to ₹14 lakh without asking anyone", "Tell them to accept the other offer", "Say the budget is only ₹12 lakh so they lower the ask to ₹13 lakh"],
      "Stay within approvals and policy."),
])
QS["s7"] = ("tacats", [
    Q("e", "What is an ATS?", "An applicant tracking system that stores candidates and hiring stages",
      ["A testing tool that developers use to check their code before release", "A payroll system", "A tax portal"], "ATS tools run the hiring pipeline."),
    Q("e", "Why update the ATS on the same day?", "So the pipeline and reports stay accurate",
      ["Because the ATS deletes notes after one day", "To make calls longer", "To hide candidates"], "Stale data misleads everyone."),
    Q("e", "A recruitment email template should be...", "Short, clear and personalised for each candidate",
      ["The same long text with no names, sent to everyone", "Written in all capitals", "Sent at midnight"], "Personal messages get replies."),
    Q("e", "Pipeline stages in an ATS show...", "Where each candidate is: sourced, screened, interviewed, offered",
      ["Candidates' home addresses", "The company's revenue", "Interviewers' names, salaries and the hours they spend on hiring each week"], "Stages show progress and blockages."),
    Q("m", "You want to paste candidate data into an AI tool to write summaries. What should you check first?", "Company policy and data privacy rules",
      ["Nothing; AI tools are always private and safe", "The candidate's horoscope", "The tool's colour theme"],
      "Personal data needs care."),
    Q("m", "Which Google Sheets feature counts candidates by stage?", "COUNTIF or a pivot table", ["SPLIT", "UPPER", "NOW"], "Both summarise by category."),
    Q("m", "In a recruitment tracker, B2:B9 has Screened, Interview, Offer, Interview, Screened, Joined, Interview, Offer. What does =COUNTIF(B2:B9,\"Interview\") return?", "3",
      ["2", "4", "8"], "Interview appears three times.", chk="['Screened','Interview','Offer','Interview','Screened','Joined','Interview','Offer'].count('Interview')"),
    Q("m", "What is a nurture campaign?", "Regular, useful messages to keep a talent pool interested",
      ["A training programme for new interviewers", "A monthly fee paid to agencies for keeping candidates on their lists", "A gardening event"], "It warms candidates for future roles."),
    Q("h", "Under the DPDP Act's idea of data minimisation, which practice fits?", "Collecting only the data needed for hiring",
      ["Collecting every detail in case it helps", "Keeping data forever", "Sharing with any vendor"], "Collect only what you need."),
    Q("h", "Your ATS shows 40 candidates 'stuck' in the interview stage for 14+ days. What is the best action?",
      "Chase panels for slots and feedback, and update or close each record",
      ["Delete them from the ATS", "Ignore them", "Move them all to 'offer' so the pipeline looks healthy in the weekly report"], "Clear blockers and keep data true."),
])
QS["s8"] = ("tacmet", [
    Q("e", "Time to fill usually counts days from...", "Requisition approval to offer acceptance",
      ["The candidate's graduation to joining", "Interview to payroll", "Joining to the first appraisal"], "It measures how long a role stays open."),
    Q("e", "Source of hire shows...", "Which channel each hire came from",
      ["Which city each candidate lives in", "Which college the manager studied at", "Which laptop was given"], "It tells you where to invest."),
    Q("e", "Quality of hire looks at...", "How well hires perform and stay after joining",
      ["How many calls a recruiter makes", "How fast offers are sent", "How many emails are sent"], "Good hiring is about outcomes, not activity."),
    Q("e", "A weekly hiring report should show...", "Open roles, funnel numbers, risks and next steps",
      ["Only the number of calls made", "Candidates' personal phone numbers", "Recruiter lunch breaks"], "Managers need progress and risks."),
    Q("m", "Total recruitment spend was ₹9,00,000 for 36 hires. What is the cost per hire?", "₹25,000",
      ["₹2,500", "₹32,400", "₹36,000"], "9,00,000 / 36 = ₹25,000.", chk="F(900000, 36)"),
    Q("m", "Of 60 offers, 48 were accepted. What is the offer acceptance rate?", "80%", ["60%", "48%", "75%"], "48 / 60 = 80%.", chk="F(48, 60) * 100"),
    Q("m", "Referrals gave 10 hires and 9 were still there after a year; portals gave 20 hires and 12 stayed. Which source had better one-year retention?",
      "Referrals: 90% vs 60%", ["Portals: 60% vs 45%", "Equal: both 75%", "Portals: 12 vs 9 hires"], "9/10 = 90%; 12/20 = 60%.", chk="F(9, 10) * 100"),
    Q("m", "A manager rejects every profile. What is the best way to push back?", "Share the funnel data and rejection reasons, then re-agree the must-haves",
      ["Stop sending profiles", "Complain to the CEO that the manager is too picky and slowing hiring", "Send the same profiles again"], "Use data to fix the brief."),
    Q("h", "To make 6 hires you need about 5 interviews per offer and 1.5 offers per hire. How many interviews should you plan?", "45",
      ["30", "36", "60"], "6 x 1.5 x 5 = 45.", chk="6 * F(15, 10) * 5"),
    Q("h", "A role approved on 10 January had its offer accepted on 24 February 2026. What is the time to fill?", "45 days",
      ["44 days", "46 days", "42 days"], "21 days left in January plus 24 in February = 45.", chk="(date(2026, 2, 24) - date(2026, 1, 10)).days"),
])
QS["s9"] = ("tacproj", [
    Q("e", "What makes a recruiting project convincing in an interview?", "Tested strings, real funnel numbers and what you learnt",
      ["A long list of all the job portals you have heard of", "Only a certificate", "A copied template"], "Show working results."),
    Q("m", "Which line about your Boolean playbook is strongest?", "5 tested strings; the DevOps one cut 9,000 results to 120 good profiles",
      ["Know Boolean search well", "Made a document on sourcing", "Interested in sourcing work"], "Specific, tested results are believable."),
    Q("e", "What candidate data should your tracker project use?", "Made-up candidates, clearly marked",
      ["Real candidates copied from a job portal account", "Your classmates' phone numbers", "A friend's company data"], "Never share real personal data."),
    Q("m", "How should you explain your hiring drive plan?", "Requirement, sourcing plan, screening, closing and expected result",
      ["Read every row of the plan aloud to the panel", "Talk only about the budget", "Show only the logo"], "Use a clear structure."),
    Q("h", "The interviewer asks how your drive plan changes for 500 hires instead of 50. What is the best answer?",
      "More colleges and panels, online tests to screen and a bigger team",
      ["Nothing changes; just run the same plan ten times over the next year", "Hire the first 500 who apply", "Skip interviews to save time"], "Show how scale changes the plan."),
])

TASKS = {
    "s1": ["Make a one-page map of the recruitment life cycle for an IT services company, with the owner of each step.",
           "Write a polite first-call script for a candidate: introduction, role pitch, three questions and next steps."],
    "s2": ["Build a skills cheat-sheet for 8 IT roles: core skills, tools, related titles and common confusions.",
           "Take 3 real job posts from company career pages and mark the must-have and good-to-have skills in each."],
    "s3": ["Write Boolean strings for a Java backend developer and a QA automation engineer in Bengaluru, test them on a job portal or Google and note the results.",
           "Write 3 outreach messages for passive candidates, each under 80 words and personalised."],
    "s4": ["Write 8 screening questions and a 1-5 scorecard for a Python developer role.",
           "Write two submission notes for made-up candidates with skills, experience, notice, CTC and fit."],
    "s5": ["Write templates for an interview invite, a reminder, a reschedule apology and a rejection message.",
           "Plan the schedule for a one-day walk-in drive with 4 panels and 60 candidates."],
    "s6": ["Make a CTC breakup for a ₹10 lakh IT offer with fixed, variable and employer costs, and write how you would explain it to the candidate.",
           "Write a pre-joining engagement plan for a 90-day notice period: weekly touchpoints and who owns each."],
    "s7": ["Build a recruitment tracker in Google Sheets with stage drop-downs, dates and a COUNTIFS summary by stage and source.",
           "Write a short policy note on what candidate data your team may and may not paste into AI tools."],
    "s8": ["Build a hiring dashboard from 80 made-up candidates: funnel, time to fill, offer acceptance and source of hire.",
           "Write a weekly hiring update for a manager: progress, risks and two asks."],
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
