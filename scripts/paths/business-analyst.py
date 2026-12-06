#!/usr/bin/env python3
"""Business Analyst: writes the roadmap and quiz JSON.

python3 scripts/paths/business-analyst.py            write both files
python3 scripts/paths/business-analyst.py --verify   also check every number and SQL question by running it
"""

import json
import re
import sqlite3
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "business-analyst"
TITLE = "Business Analyst"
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

XL = web("Excel help and learning (Microsoft)", "https://support.microsoft.com/en-us/excel")
SCRUM = web("The Scrum Guide (free)", "https://scrumguides.org/scrum-guide.html")
IIBA = web("IIBA: business analysis standards and certifications (ECBA, CCBA, CBAP)", "https://www.iiba.org/")

S = []
S.append(step(1, "Business and BA fundamentals", "2-3 weeks",
    [("Core", ["What a business analyst does", "How a company works: sales, operations, finance, HR", "Stakeholders and their goals",
               "Project life cycle: Waterfall and Agile", "BA deliverables overview", "Business emails and meeting notes", "Asking good questions"]),
     ("Advanced", ["Domain basics: banking, insurance, retail, healthcare", "IT services vs product companies", "BABOK knowledge areas overview",
                   "SWOT and PESTLE", "Business case and cost-benefit"])],
    tips(["Pick one domain (banking, retail or insurance) and read how money and work flow in it.", "Write a short summary after every meeting you attend, even college ones."],
         ["Jumping to a solution before you understand the problem.", "Using jargon the business team does not use."],
         ["Explaining a company's business model in 60 seconds", "A one-page business case with payback period"]),
    [IIBA, web("Wharton Business Foundations (Coursera, free to audit)", "https://www.coursera.org/specializations/wharton-business-foundations"),
     yt("Alex The Analyst", "AlexTheAnalyst"), yt("Ankur Warikoo", "warikoo", "Hindi")],
    note="A BA sits between business people and the tech team. Clear thinking and clear writing matter more than any tool."))
S.append(step(2, "Requirements elicitation", "3 weeks",
    [("Core", ["Stakeholder analysis and RACI", "Interviews", "Workshops and brainstorming", "Observation and job shadowing", "Surveys and questionnaires",
               "Document analysis", "Functional vs non-functional requirements"]),
     ("Advanced", ["Prototyping to draw out needs", "Handling conflicting requirements", "Prioritisation with MoSCoW", "Elicitation notes and follow-up",
                   "Assumptions, constraints and dependencies"])],
    tips(["Ask open questions: 'walk me through how you do this today'.", "Send notes within 24 hours and ask people to correct them."],
         ["Writing down vague words like 'fast' or 'user-friendly' without numbers.", "Talking only to managers and never to the people who do the work."],
         ["Turning a messy workshop into 10 clear requirements the same day", "Spotting a hidden stakeholder before go-live"]),
    [IIBA, web("Atlassian Agile Coach: requirements and user stories", "https://www.atlassian.com/agile"),
     yt("Alex The Analyst", "AlexTheAnalyst"), yt("Simplilearn", "SimplilearnOfficial")]))
S.append(step(3, "Requirements documentation", "3 weeks",
    [("Core", ["BRD (business requirements document)", "FRS and SRS", "User stories", "Acceptance criteria (Given-When-Then)", "Use cases",
               "Requirements traceability matrix", "Change requests"]),
     ("Advanced", ["INVEST checklist for stories", "Business rules", "Data dictionary", "Versioning and sign-off", "Writing clear, testable requirements"])],
    tips(["Every requirement should be testable: a tester can say pass or fail.", "Keep one version of the truth with a change log on top."],
         ["Copying a BRD template and filling it with generic lines.", "Accepting changes after sign-off without a change request."],
         ["Splitting a big epic into thin stories that each deliver value", "A traceability matrix that shows test coverage at a glance"]),
    [web("Atlassian: user stories with examples", "https://www.atlassian.com/agile/project-management/user-stories"),
     web("Atlassian Jira guides", "https://www.atlassian.com/software/jira/guides"), IIBA, yt("Atlassian", "Atlassian")],
    milestone="Junior Business Analyst, BA trainee"))
S.append(step(4, "Process modelling and diagrams", "2 weeks",
    [("Core", ["Process flowcharts", "BPMN basics", "Swimlane diagrams", "As-is and to-be processes", "Use case diagrams", "Wireframes and mockups",
               "draw.io and Visio basics"]),
     ("Advanced", ["Gap analysis", "Root cause analysis: 5 Whys and fishbone", "Value stream mapping basics", "ER diagrams basics", "Activity and sequence diagrams"])],
    tips(["Draw the as-is process with the people who do the work, not from a policy document.", "Mark time and hand-offs on each step; delays hide in hand-offs."],
         ["Diagrams with 60 boxes that nobody can read.", "Designing the to-be before you agree the as-is."],
         ["A to-be process that shows minutes saved per customer", "A clickable wireframe that settles a debate in one meeting"]),
    [web("BPMN (Object Management Group)", "https://www.bpmn.org/"), web("draw.io (free diagram tool)", "https://www.drawio.com/"),
     web("Figma learn", "https://help.figma.com/hc/en-us"), yt("Kevin Stratvert", "KevinStratvert")]))
S.append(step(5, "Excel for analysis", "3 weeks",
    [("Core", ["IF, SUMIFS and COUNTIFS", "XLOOKUP and VLOOKUP", "Pivot tables", "Charts that answer one question", "Data cleaning in Excel",
               "Conditional formatting", "Growth, share and percent change"]),
     ("Advanced", ["What-if analysis and Goal Seek", "Power Query basics", "One-page Excel dashboards", "Dynamic arrays (FILTER, UNIQUE)", "Scenario analysis"])],
    tips(["Check one or two numbers by hand before you trust a formula.", "Keep raw data, calculations and the summary on separate sheets."],
         ["Hard-coding numbers inside formulas.", "Charts with no title or unit."],
         ["A what-if sheet that shows profit at three price points", "Cleaning a 10,000-row export in minutes with Power Query"]),
    [XL, web("Power Query documentation (Microsoft)", "https://learn.microsoft.com/en-us/power-query/"), yt("Leila Gharani", "LeilaGharani"),
     yt("Chandoo", "chandoo_"), yt("Deepak EduWorld", "DeepakEduWorld", "Hindi")]))
S.append(step(6, "SQL for business analysts", "3 weeks",
    [("Core", ["SELECT, WHERE and ORDER BY", "GROUP BY and aggregates", "JOINs", "HAVING", "CASE WHEN", "Handling NULLs", "Filtering by dates"]),
     ("Advanced", ["Subqueries and CTEs", "Window functions: ROW_NUMBER and running totals", "Checking data quality with SQL", "SQL checks for UAT",
                   "Reading a database schema"])],
    tips(["Practise on a local SQLite file with made-up orders and customers.", "Before trusting a JOIN, compare row counts before and after."],
         ["Running UPDATE or DELETE on a shared database.", "SELECT * on huge tables at work."],
         ["Answering a manager's question with one query instead of three Excel files", "Using SQL to prove a bug during UAT"]),
    [web("SQL Tutorial (Mode)", "https://mode.com/sql-tutorial/"), web("Intro to SQL (Khan Academy, free)", "https://www.khanacademy.org/computing/computer-programming/sql"),
     yt("Alex The Analyst", "AlexTheAnalyst"), yt("freeCodeCamp", "freecodecamp")],
    milestone="Business Analyst (fresher), Data and Business Analyst"))
S.append(step(7, "Power BI and data storytelling", "3 weeks",
    [("Core", ["Power BI Desktop basics", "Loading and shaping data", "Data model and relationships", "DAX basics", "Choosing the right visual",
               "KPIs and business metrics", "Storytelling with data"]),
     ("Advanced", ["Time intelligence (MTD, YTD, last year)", "Row-level security basics", "Publishing and sharing reports", "Funnels and conversion",
                   "A/B test basics"])],
    tips(["Start every report from the three questions the manager asks most.", "Put the insight in the title: 'Pune sales fell 12% in May'."],
         ["Ten visuals on one page with no story.", "Showing numbers without a target or comparison."],
         ["A dashboard a regional head reads in 30 seconds", "A one-page memo that turns a chart into a decision"]),
    [web("Power BI training (Microsoft Learn)", "https://learn.microsoft.com/en-us/training/powerplatform/power-bi"),
     web("Google Data Analytics Certificate (Coursera, free to audit)", "https://www.coursera.org/professional-certificates/google-data-analytics"),
     yt("Guy in a Cube", "GuyInACube"), yt("Alex The Analyst", "AlexTheAnalyst")]))
S.append(step(8, "Agile delivery, tools and UAT", "2-3 weeks",
    [("Core", ["Scrum roles and events", "Product backlog and refinement", "Jira basics", "Confluence documentation", "Story points and sprint planning",
               "User acceptance testing (UAT)", "Presenting to stakeholders"]),
     ("Advanced", ["Kanban", "Defect triage with QA", "Release notes and user training", "Change management and adoption",
                   "IIBA certifications: ECBA, CCBA, CBAP"])],
    tips(["Join backlog refinement prepared: stories ready, questions listed.", "Write UAT scenarios from real user journeys, not from screens."],
         ["Treating sign-off as the end of your job.", "Saying yes to every last-minute request before go-live."],
         ["Running UAT with branch staff and closing every defect before go-live", "Training users with a 5-minute video instead of a 40-page manual"]),
    [SCRUM, web("Atlassian Jira guides", "https://www.atlassian.com/software/jira/guides"), IIBA, yt("Atlassian", "Atlassian")],
    milestone="Business Analyst, IT Business Analyst"))

PROJECTS = [
    {"id": "s9-brd-and-user-stories-for-an-app-feature", "title": "BRD and user stories for an app feature",
     "brief": "Pick a feature such as UPI refund tracking in a food-delivery app. Write a BRD, 10 user stories with acceptance criteria and a traceability matrix."},
    {"id": "s9-as-is-and-to-be-process-redesign", "title": "As-is and to-be process redesign",
     "brief": "Map the loan application process of a made-up NBFC in BPMN, find 3 delays with data, and design a to-be process with the time saved per customer."},
    {"id": "s9-sales-analysis-with-sql-and-power-bi", "title": "Sales analysis with SQL and Power BI",
     "brief": "Answer 10 business questions with SQL on made-up sales data for a retail chain in 5 cities, build a Power BI dashboard and write a one-page insight memo."},
    {"id": "s9-business-case-for-an-automation", "title": "Business case for an automation",
     "brief": "Build a cost-benefit sheet (cost, savings, ROI, payback) for automating invoice entry at a distributor and present it in 6 slides."},
]
S.append({"n": 9, "title": "Projects", "time": "4-5 weeks", "milestone": "Business Analyst (fresher), Associate Business Analyst",
          "note": "A project ticks only when you add its document link and a short video or slides link.", "demoLabel": "Video or slides link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Use made-up but realistic Indian business data: rupees, cities, GST, UPI.", "Show the documents and the reasoning, not only the final dashboard."],
                       ["Real company or customer data in shared files.", "Templates filled with generic lines."],
                       ["A short video walking through your BRD and process diagram", "A recommendation backed by one clear number"]),
          "resources": [web("draw.io (free diagram tool)", "https://www.drawio.com/"), web("Power BI training (Microsoft Learn)", "https://learn.microsoft.com/en-us/training/powerplatform/power-bi")],
          "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "2 weeks",
          "framework": "Business problem -> Stakeholders -> Requirements -> Process -> Data -> Solution -> Measure",
          "groups": groups(10, [("Rounds", ["Aptitude and Excel test", "SQL round", "Requirements and user story case", "Process and case study round",
                                            "Domain and situational questions", "Explaining your own projects"])]),
          "tips": tips(["Explain each project with the framework, out loud, in 3 minutes.", "Practise writing 3 user stories with acceptance criteria in 10 minutes."],
                       ["Claiming tools you have only watched videos about.", "Answering a case question with a solution before asking about the problem."],
                       ["Turning a vague case into measurable requirements on the spot", "Showing how you would check the result after go-live"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Understand business needs and turn them into clear plans: requirements, user stories, process diagrams, Excel, SQL, Power BI and Agile delivery. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Understand the problem before you build the solution.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate (BBA, B.Com, B.Tech, B.Sc) or MBA student", "time": "5-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in operations, support, testing or MIS", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already writes requirements or works with IT teams", "time": "2 months", "known": ["s1", "s2"]},
    ],
    "freshersTip": "Tip for freshers: few companies hire a Business Analyst straight from college. Also apply for BA Trainee, Associate Analyst, MIS Analyst and Operations Analyst roles; IT services companies often move good analysts into BA work.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Run interviews and workshops to collect requirements", "Write BRDs, user stories and acceptance criteria", "Draw as-is and to-be processes in BPMN",
               "Analyse data with Excel and SQL", "Build Power BI dashboards that lead to decisions", "Work in Agile teams and run UAT"],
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


ORD_SQL = ("CREATE TABLE orders(id INTEGER, customer_id INTEGER, city TEXT, amount INTEGER, status TEXT);"
           "INSERT INTO orders VALUES (1,1,'Pune',1200,'Delivered'),(2,2,'Delhi',800,'Cancelled'),(3,1,'Pune',500,'Delivered'),"
           "(4,3,'Chennai',1500,'Delivered'),(5,2,'Delhi',700,'Delivered'),(6,4,'Pune',300,'Returned');"
           "CREATE TABLE customers(id INTEGER, name TEXT, segment TEXT);"
           "INSERT INTO customers VALUES (1,'Asha','Retail'),(2,'Ravi','Retail'),(3,'Meena','Business'),(4,'Imran','Business'),(5,'Kiran','Retail');")
ORD = ("Table orders (id, customer_id, city, amount, status): (1, 1, Pune, 1200, Delivered), (2, 2, Delhi, 800, Cancelled), (3, 1, Pune, 500, Delivered), "
       "(4, 3, Chennai, 1500, Delivered), (5, 2, Delhi, 700, Delivered), (6, 4, Pune, 300, Returned).")
CUS = "Table customers (id, name, segment): (1, Asha, Retail), (2, Ravi, Retail), (3, Meena, Business), (4, Imran, Business), (5, Kiran, Retail)."

QS = {}
QS["s1"] = ("bafund", [
    Q("e", "What is the main job of a business analyst?", "Understand business needs and turn them into clear requirements and solutions",
      ["Write all the production code", "Approve the company budget", "Hire the development team"],
      "A BA connects the business problem to what gets built."),
    Q("e", "Who counts as a stakeholder in a project?", "Anyone who affects or is affected by the project",
      ["Only the person who pays for it", "Only the development team", "Only the company's shareholders"],
      "Users, managers, IT, compliance and customers can all be stakeholders."),
    Q("e", "In a SWOT analysis for a coaching centre, a big new competitor opening on the same street is a...", "Threat",
      ["Strength", "Weakness", "Opportunity"], "Threats are outside factors that can hurt the business."),
    Q("e", "A bank says: 'Cut home loan approval time from 7 days to 2 days.' What kind of statement is this?", "A business goal",
      ["A technical design", "A test case", "A database table"], "It states the outcome the business wants, not how to build it."),
    Q("m", "Which statement about Waterfall and Agile is right?", "Agile delivers in short cycles and expects change; Waterfall fixes requirements up front",
      ["Waterfall uses sprints; Agile uses long phases", "Agile needs no documentation at all", "Waterfall can only be used for small projects"],
      "Agile plans in small increments; Waterfall moves phase by phase."),
    Q("m", "India's Digital Personal Data Protection Act, 2023 changes how your app must handle customer data. In PESTLE, this is mainly a...", "Legal factor",
      ["Economic factor", "Social factor", "Technological factor"], "Laws and regulations fall under Legal."),
    Q("m", "A project costs ₹10,00,000 and is expected to save ₹4,00,000 a year. What is the simple payback period?", "2.5 years",
      ["4 years", "0.4 years", "1.5 years"], "Payback = cost / yearly saving = 10 / 4 = 2.5 years.", chk="F(1000000, 400000)"),
    Q("m", "A manager says, 'We need a new CRM.' What should a BA do first?", "Ask what problem the CRM should solve and how success will be measured",
      ["Start comparing CRM prices", "Ask developers to build one", "Agree and write the BRD the same day"],
      "Understand the problem and the goal before choosing a solution."),
    Q("h", "An automation costs ₹5,00,000 and brings benefits of ₹6,50,000 in the first year. What is the first-year ROI?", "30%",
      ["130%", "77%", "15%"], "ROI = (benefit - cost) / cost = 1,50,000 / 5,00,000 = 30%.", chk="F(650000 - 500000, 500000) * 100"),
    Q("h", "Two senior stakeholders want opposite things on the same screen. What is the best move?",
      "Bring both together with the business goal and data, record the trade-off and let the sponsor decide",
      ["Quietly pick the more senior person's version", "Build both versions", "Leave it to the developers"],
      "Conflicts are settled openly against the goal, with a clear decision owner."),
])
QS["s2"] = ("elicit", [
    Q("e", "Which technique best shows how staff really use a billing screen?", "Observation (job shadowing)",
      ["A survey of 1,000 customers", "Reading the annual report", "A SWOT analysis"], "Watching people work shows the steps they forget to mention."),
    Q("e", "'The system must let users reset their password with an OTP' is a...", "Functional requirement",
      ["Non-functional requirement", "Project risk", "Constraint"], "It describes something the system must do."),
    Q("e", "'Pages must load within 2 seconds for 5,000 users at a time' is a...", "Non-functional requirement",
      ["Functional requirement", "User story", "Use case"], "It describes how well the system works (performance), not what it does."),
    Q("e", "In MoSCoW prioritisation, what does the W stand for?", "Won't have (this time)", ["Wish list", "Weekly", "Workaround"],
      "Must, Should, Could, Won't have this time."),
    Q("m", "In a RACI chart, who is Accountable?", "The one person who owns the outcome and gives final approval",
      ["Everyone who does the work", "People who are only kept informed", "The person who writes the code"],
      "R does the work; A owns the result. There should be one A per task."),
    Q("m", "You need opinions from 400 branch managers across India within a week. Which technique fits best?", "An online survey or questionnaire",
      ["One-to-one interviews with each manager", "Job shadowing each manager", "One workshop in Mumbai"], "Surveys reach many people quickly."),
    Q("m", "Which interview question usually gets the most useful detail?", "'Walk me through how you approve a refund today.'",
      ["'You want a faster system, right?'", "'Is the current system bad, yes or no?'", "'Can we finish this in 5 minutes?'"],
      "Open questions get stories and steps; leading or yes/no questions do not."),
    Q("m", "A stakeholder has high power but low interest in your small HR tool (for example, the CFO). What is the usual approach?",
      "Keep them satisfied: short updates and involve them at key decisions",
      ["Manage them closely every day", "Ignore them", "Tell them only after go-live"], "High power, low interest: keep satisfied."),
    Q("h", "A stakeholder says the report should be 'user-friendly'. What should you do?",
      "Ask follow-up questions and turn it into measurable criteria, such as finding a customer in under 3 clicks",
      ["Write 'user-friendly' in the BRD as it is", "Let the designer decide later", "Delete it because it is vague"],
      "Vague words become testable only when you agree what they mean."),
    Q("h", "In workshops you find two departments use different meanings for 'active customer'. What is the best step?",
      "Agree one definition with both, record it in the glossary or data dictionary and get sign-off",
      ["Use whichever meaning the IT team prefers", "Use both meanings on different screens without telling anyone", "Ignore it until testing"],
      "One agreed definition prevents wrong reports and arguments later."),
])
QS["s3"] = ("badocs", [
    Q("e", "Which is the usual user story format?", "As a <type of user>, I want <goal>, so that <benefit>",
      ["The system shall <function>", "Given <context>, when <action>, then <result>", "If <condition> then <result>"],
      "A story names the user, the need and the value."),
    Q("e", "Given-When-Then is mainly used to write...", "Acceptance criteria", ["Database queries", "Project budgets", "Org charts"],
      "It describes a scenario that can be tested."),
    Q("e", "What does a requirements traceability matrix (RTM) link?", "Each requirement to its design, test cases and status",
      ["Employees to their salaries", "Invoices to payments", "Servers to IP addresses"], "It shows every requirement is built and tested."),
    Q("e", "A BRD mainly describes...", "What the business needs and why, in business language",
      ["Database table design in detail", "The code to be written", "The test team's leave plan"], "Technical detail comes later in FRS or design documents."),
    Q("m", "In the INVEST checklist for user stories, what does T mean?", "Testable", ["Timely", "Technical", "Tracked"],
      "Independent, Negotiable, Valuable, Estimable, Small, Testable."),
    Q("m", "Which requirement is the most testable?", "An OTP must expire 5 minutes after it is sent",
      ["The OTP should be secure", "The OTP must work well", "The OTP should be fast enough"], "It has a clear number a tester can check."),
    Q("m", "After sign-off, the client asks for a new field on a form. What should happen?", "Raise a change request, check the impact on time and cost, and get approval",
      ["Add it quietly", "Refuse every change after sign-off", "Ask a developer to add it tonight"], "Change control keeps scope, cost and dates honest."),
    Q("m", "'Customers with annual purchases above ₹5 lakh get a 2% discount' is best recorded as a...", "Business rule",
      ["Non-functional requirement", "Wireframe", "Test log"], "Business rules are policies the system must follow."),
    Q("h", "A story says: 'As a user I want the app to be good.' What is the main problem?", "It is vague and untestable: no specific user, goal or benefit",
      ["It is too long", "It uses the word 'I'", "It should have been written as Given-When-Then"], "Good stories are specific and testable."),
    Q("h", "The epic 'Online loan application' is too big for one sprint. What should you do?",
      "Split it into smaller stories that each deliver value, such as 'enter PAN details' and 'upload salary slips'",
      ["Make the sprint 3 months long", "Keep it as one story and hope", "Split it by layer: a database story, a screen story and a testing story"],
      "Slice stories by user value, not by technical layer."),
])
QS["s4"] = ("baproc", [
    Q("e", "In BPMN, what does a diamond shape stand for?", "A gateway (decision or split point)", ["A task", "A start event", "A data store"],
      "Gateways split or merge the flow."),
    Q("e", "Swimlanes in a process diagram show...", "Who (which role or team) does each step", ["How much each step costs", "The colour theme", "Database tables"],
      "Each lane is one role, team or system."),
    Q("e", "What does an 'as-is' process mean?", "How the work is done today", ["How it should work after the change", "A process used only for testing", "A finished process"],
      "As-is is the current state; to-be is the future state."),
    Q("e", "Which free tool is often used to draw flowcharts and BPMN diagrams?", "draw.io (diagrams.net)", ["Tally", "Power Query", "Notepad"],
      "draw.io runs in the browser and is free."),
    Q("m", "Gap analysis compares...", "The current state with the desired future state and lists what must change",
      ["Two vendors' prices", "Last year's and this year's holiday lists", "Test cases with bug counts"], "The gap is what you must build or change."),
    Q("m", "'Orders ship late' -> 'packing waits' -> 'labels print late' -> 'one label printer is shared by 3 teams'. Which method is this?", "5 Whys",
      ["MoSCoW", "RACI", "SWOT"], "Asking why again and again leads to a root cause."),
    Q("m", "A fishbone (Ishikawa) diagram is used to...", "Group possible causes of a problem into categories such as people, process, machines and materials",
      ["Show the project timeline", "Rank stakeholders by power", "Plan sprint capacity"], "It organises causes before you test them."),
    Q("m", "What is a wireframe?", "A simple layout sketch of a screen without final colours or design",
      ["The final coded screen", "A network cable diagram", "A financial model"], "Wireframes let people agree on layout cheaply."),
    Q("h", "A KYC check has 4 steps of 10, 25, 15 and 30 minutes done one after another. The new process removes the 25-minute step and runs the 15 and 30-minute steps at the same time. What is the new total time?",
      "40 minutes", ["55 minutes", "80 minutes", "45 minutes"], "10 + max(15, 30) = 40 minutes; parallel steps take as long as the longest one.",
      chk="10 + max(15, 30)"),
    Q("h", "In an ER diagram, one customer can place many orders and each order belongs to exactly one customer. What is the relationship?", "One-to-many",
      ["One-to-one", "Many-to-many", "No relationship"], "One customer row links to many order rows."),
])
QS["s5"] = ("baxl", [
    Q("e", "Sales were ₹80,000 last month and ₹1,00,000 this month. What is the growth?", "25%", ["20%", "80%", "125%"],
      "(1,00,000 - 80,000) / 80,000 = 25%. Always divide by the old value.", chk="F(100000 - 80000, 80000) * 100"),
    Q("e", "Which Excel feature summarises 10,000 sales rows by city and month in a few clicks?", "PivotTable", ["Freeze panes", "Spell check", "Page layout"],
      "PivotTables group and total data without formulas."),
    Q("e", "Which function adds sales only for Pune in March?", "SUMIFS", ["COUNT", "CONCAT", "TODAY"], "SUMIFS adds values that meet several conditions."),
    Q("e", "XLOOKUP is used to...", "Find a value in one column and return the matching value from another column",
      ["Sort a column", "Draw a chart", "Protect a sheet"], "It replaces VLOOKUP and HLOOKUP in new Excel versions."),
    Q("m", "A2:A5 has Pune, Delhi, Pune, Chennai and B2:B5 has 400, 300, 200, 100. What does =SUMIF(A2:A5,\"Pune\",B2:B5) return?", "600",
      ["1000", "400", "2"], "It adds B where A is Pune: 400 + 200.", chk="400 + 200"),
    Q("m", "When do you use Goal Seek?", "When you know the result you want and need the input that gives it",
      ["When you want to sort data", "When you need to remove duplicates", "When you want to share a file"], "Example: what price gives ₹1 lakh profit?"),
    Q("m", "Revenue is ₹2,50,000 and total cost is ₹2,00,000. What is the profit margin as a percent of revenue?", "20%", ["25%", "50%", "80%"],
      "Profit 50,000 / revenue 2,50,000 = 20%. 25% would be profit on cost.", chk="F(250000 - 200000, 250000) * 100"),
    Q("m", "Which chart best shows a monthly sales trend over 12 months?", "Line chart", ["Pie chart", "Donut chart", "Radar chart"],
      "Line charts show change over time."),
    Q("h", "An app had 12,000 visits, 1,800 add-to-cart actions and 540 orders. What percent of add-to-cart users placed an order?", "30%",
      ["4.5%", "15%", "45%"], "540 / 1,800 = 30%. 4.5% is orders per visit.", chk="F(540, 1800) * 100"),
    Q("h", "A product's price rose 10% in April and then fell 10% in May. Compared with March, the May price is...", "1% lower",
      ["The same", "1% higher", "10% lower"], "1.10 x 0.90 = 0.99, so it is 1% lower.", chk="(1 - F(110, 100) * F(90, 100)) * 100"),
])
QS["s6"] = ("basql", [
    Q("e", ORD + " Which query lists only delivered orders?", "SELECT * FROM orders WHERE status = 'Delivered';",
      ["SELECT * FROM orders HAVING 'Delivered';", "SELECT Delivered FROM orders;", "SELECT * WHERE status = 'Delivered' FROM orders;"],
      "WHERE filters rows; FROM comes before WHERE."),
    Q("e", ORD + " What does this query return?", "3", ["2", "6", "2000"], "Orders 1, 3 and 6 are in Pune.",
      chk=("sql", ORD_SQL, "SELECT COUNT(*) FROM orders WHERE city = 'Pune';"), code="SELECT COUNT(*) FROM orders WHERE city = 'Pune';"),
    Q("e", "Which clause sorts results from the highest amount to the lowest?", "ORDER BY amount DESC", ["ORDER BY amount ASC", "GROUP BY amount", "SORT amount DOWN"],
      "DESC means descending."),
    Q("e", ORD + " What does this query return?", "3900", ["5000", "3100", "4"], "1200 + 500 + 1500 + 700 = 3900.",
      chk=("sql", ORD_SQL, "SELECT SUM(amount) FROM orders WHERE status = 'Delivered';"), code="SELECT SUM(amount) FROM orders WHERE status = 'Delivered';"),
    Q("m", ORD + " What does this query return?", "Pune 2000", ["Chennai 1500", "Delhi 1500", "Pune 1700"],
      "Pune 1200 + 500 + 300 = 2000 is the highest city total.",
      chk=("sql", ORD_SQL, "SELECT city, SUM(amount) FROM orders GROUP BY city ORDER BY SUM(amount) DESC LIMIT 1;"),
      code="SELECT city, SUM(amount) FROM orders GROUP BY city ORDER BY SUM(amount) DESC LIMIT 1;"),
    Q("m", "Which statement about WHERE and HAVING is right?", "WHERE filters rows before grouping; HAVING filters groups after GROUP BY",
      ["HAVING filters rows before grouping; WHERE filters groups", "They are the same and can always be swapped", "HAVING can only be used without GROUP BY"],
      "Use HAVING for conditions on totals such as SUM or COUNT."),
    Q("m", ORD + " " + CUS + " What does this query return?", "1", ["0", "5", "6"], "Only Kiran (id 5) has no orders.",
      chk=("sql", ORD_SQL, "SELECT COUNT(*) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL;"),
      code="SELECT COUNT(*) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL;"),
    Q("m", ORD + " What does this query return?", "Delhi 2, Pune 3", ["Pune 3", "Chennai 1, Delhi 2, Pune 3", "Delhi 2"],
      "Chennai has only 1 order, so HAVING removes it.",
      chk=("sql", ORD_SQL, "SELECT city, COUNT(*) FROM orders GROUP BY city HAVING COUNT(*) >= 2 ORDER BY city;"),
      code="SELECT city, COUNT(*) FROM orders GROUP BY city HAVING COUNT(*) >= 2 ORDER BY city;"),
    Q("h", ORD + " What does this query return?", "840", ["833", "1000", "700"], "(1200 + 500 + 1500 + 700 + 300) / 5 = 840.",
      chk=("sql", ORD_SQL, "SELECT ROUND(AVG(amount), 0) FROM orders WHERE status <> 'Cancelled';"),
      code="SELECT ROUND(AVG(amount), 0) FROM orders WHERE status <> 'Cancelled';"),
    Q("h", ORD + " " + CUS + " What does this query return?", "Business 1500, Retail 2400",
      ["Business 1800, Retail 3200", "Retail 2400", "Business 1500, Retail 1700"],
      "Retail: Asha 1200 + 500 and Ravi 700. Business: only Meena's 1500 is delivered.",
      chk=("sql", ORD_SQL, "SELECT c.segment, SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.customer_id WHERE o.status = 'Delivered' GROUP BY c.segment ORDER BY c.segment;"),
      code="SELECT c.segment, SUM(o.amount)\nFROM orders o JOIN customers c ON c.id = o.customer_id\nWHERE o.status = 'Delivered'\nGROUP BY c.segment ORDER BY c.segment;"),
])
QS["s7"] = ("babi", [
    Q("e", "In Power BI, where do you clean and shape data before loading it?", "Power Query Editor", ["Report view only", "Windows Notepad", "Paint"],
      "Power Query handles cleaning, merging and reshaping."),
    Q("e", "What should a single KPI card on a management dashboard show?", "One key number, ideally with its target or trend",
      ["Every column in the table", "A long paragraph", "Raw transaction IDs"], "Cards answer one question at a glance."),
    Q("e", "What does a star schema look like?", "A fact table in the middle joined to dimension tables such as Date, Product and Customer",
      ["One huge table with everything", "Tables with no relationships", "Five fact tables joined in a circle"], "Facts hold numbers; dimensions describe them."),
    Q("e", "Which visual is best to compare sales across 6 regions?", "Bar or column chart", ["A single KPI card", "A gauge", "A table of raw invoices"],
      "Bars make it easy to compare sizes."),
    Q("m", "Which DAX measure gives total sales?", "Total Sales = SUM(Sales[Amount])",
      ["Total Sales = Sales[Amount] + 1", "Total Sales = COUNT(Sales)", "Total Sales = FILTER(Sales)"], "SUM over the amount column, filtered by the visual."),
    Q("m", "A funnel has 10,000 visitors, 2,000 sign-ups and 500 paid customers. What is the visitor-to-paid conversion?", "5%",
      ["25%", "20%", "2.5%"], "500 / 10,000 = 5%. 25% is sign-up to paid.", chk="F(500, 10000) * 100"),
    Q("m", "Your dashboard shows sales fell 15% in Hyderabad. What makes a good insight slide?", "The change, the likely cause backed by data, and a recommended action",
      ["Ten charts so people can decide for themselves", "Only the number in red", "Nothing until next month"], "Insight = what happened, why, and what to do."),
    Q("m", "What is average order value (AOV)?", "Total revenue divided by the number of orders",
      ["Number of orders divided by revenue", "The highest order amount", "Revenue minus cost"], "AOV tells you how much a typical order is worth."),
    Q("h", "Sales were ₹40 lakh last year and ₹46 lakh this year. The target was 12% growth. Did the team beat it?",
      "Yes, by 3 percentage points (15% vs 12%)", ["No, it missed by 3 percentage points", "Yes, by 15 percentage points", "No, growth was only 6%"],
      "Growth = 6 / 40 = 15%, which is 3 points above 12%.", chk="F(46 - 40, 40) * 100 - 12"),
    Q("h", "In an A/B test, version A converts 200 of 4,000 visitors and version B converts 260 of 4,000. What is B's relative lift over A?", "30%",
      ["1.5%", "6.5%", "60%"], "A = 5%, B = 6.5%. (6.5 - 5) / 5 = 30%. 1.5 is the difference in points.", chk="(F(260, 4000) / F(200, 4000) - 1) * 100"),
])
QS["s8"] = ("baagile", [
    Q("e", "In Scrum, who orders the product backlog?", "The Product Owner", ["The Scrum Master", "The newest developer", "The client's finance team"],
      "The Product Owner is accountable for the backlog."),
    Q("e", "How long is the Daily Scrum?", "15 minutes", ["1 hour", "5 minutes", "Half a day"], "The Scrum Guide time-boxes it to 15 minutes."),
    Q("e", "What does UAT stand for?", "User acceptance testing", ["Unit automated testing", "User analysis template", "Universal application test"],
      "Business users check the system meets their needs before go-live."),
    Q("e", "Jira is mainly used to...", "Track stories, tasks and bugs through a workflow", ["File GST returns", "Design logos", "Host websites"],
      "Most Indian IT teams track work in Jira or a similar tool."),
    Q("m", "What is backlog refinement?", "Adding detail, estimates and order to upcoming backlog items",
      ["Deleting the backlog after each sprint", "A meeting to find who is to blame", "Final testing before release"], "It keeps the next sprints ready to plan."),
    Q("m", "A team's velocity was 30, 34 and 26 story points in the last 3 sprints. About how much should they plan for the next sprint?", "30 points",
      ["40 points", "90 points", "20 points"], "The average, (30 + 34 + 26) / 3 = 30, is a fair starting point.", chk="F(30 + 34 + 26, 3)"),
    Q("m", "During UAT a user reports that the GST amount on an invoice is wrong. What is the first step?",
      "Log it with steps, expected and actual results and screenshots, then triage it with QA and the product owner",
      ["Fix the database yourself", "Tell the user it is fine", "Delay go-live without telling anyone"], "A clear defect report gets the right fix fast."),
    Q("m", "How is Kanban mainly different from Scrum?", "It uses continuous flow with work-in-progress limits instead of fixed sprints",
      ["It has no board", "It needs a Scrum Master and 4-week sprints", "It never allows priorities to change"], "Kanban limits work in progress to keep flow smooth."),
    Q("h", "Which IIBA certification is meant for people with little or no business analysis work experience?", "ECBA", ["CBAP", "CCBA", "CPA"],
      "ECBA is the entry level; CCBA and CBAP need BA work experience."),
    Q("h", "Go-live is in 2 days and a regional head sends a new 'must-have' request. What is the best way to handle it?",
      "Check the impact with the team and product owner; usually plan it for the next release unless the sponsor accepts a delay",
      ["Squeeze it in without testing", "Reject it without discussion", "Move go-live by a month on your own"],
      "Late changes need an impact check and a decision by the right owner."),
])
QS["s9"] = ("baproj", [
    Q("e", "What makes a business analysis project stand out in an interview?",
      "A clear business problem, the documents you made, the data behind your advice and the result",
      ["A long list of tools", "Only a nice dashboard theme", "A copied BRD template"], "Show your thinking from problem to result."),
    Q("m", "Which line best describes a business analysis project?",
      "Mapped a 9-step loan process, found 3 delays and designed a to-be flow that cuts approval from 6 days to 2 (estimated)",
      ["Did process mapping", "Know BPMN", "Worked on a loan project"], "Specific, measured and easy to check."),
    Q("e", "Which data should you use in shared project files?", "Made-up or public data, never a real company's customer data",
      ["Customer data from your internship", "Friends' bank statements", "Any data you can download at work"], "Never share real customer data."),
    Q("m", "How should you walk an interviewer through your project?", "Problem -> stakeholders -> requirements -> process -> data -> solution -> result",
      ["List software names only", "Start with the colour theme", "Say the team did everything"], "A clear structure shows clear thinking."),
    Q("h", "The interviewer asks what you would do differently in your project. What is the best answer?",
      "Name one real gap, such as not testing with real users, and how you would fix it next time",
      ["Nothing, it was perfect", "Blame your teammates", "Change the topic to another project"], "Honest reflection shows you learn from work."),
])

TASKS = {
    "s1": ["Pick one company you use (a bank app, a food-delivery app or a telecom operator) and write a one-page note: its customers, main teams, how it makes money and 3 problems a BA could help solve.",
           "Do a SWOT and a PESTLE for a local business in your city, such as a pharmacy chain or a coaching centre, and list 3 project ideas that come out of it."],
    "s2": ["Interview two people (a shopkeeper and someone who uses UPI every day) about a problem they face; write your questions, notes and 5 requirements you found.",
           "Make a stakeholder map and a RACI chart for a made-up project: moving a coaching institute's fee collection from cash to UPI and an app."],
    "s3": ["Write a BRD (goals, scope, stakeholders, requirements, assumptions) for a 'book a doctor's appointment on WhatsApp' feature for a clinic chain.",
           "Write 10 user stories with Given-When-Then acceptance criteria for the same feature, check each against INVEST and build a traceability matrix in Excel."],
    "s4": ["Draw the as-is process of getting a new SIM card or opening a bank account in BPMN with swimlanes using draw.io, and mark the slowest step.",
           "Design the to-be process, list the gaps between as-is and to-be, and estimate the minutes saved per customer."],
    "s5": ["Build a 1,000-row made-up sales sheet (date, city, product, units, price in ₹) and answer 10 business questions with SUMIFS, XLOOKUP and a PivotTable.",
           "Make a one-page Excel dashboard with month-on-month growth, top 5 products and a city slicer, and write 3 insights under it."],
    "s6": ["Load a made-up orders and customers dataset into SQLite (DB Browser for SQLite) and write 15 queries that answer manager questions: top cities, repeat customers, cancellation rate.",
           "Write 5 SQL checks you would run during UAT (row counts, totals, missing values, duplicates) and record expected and actual results."],
    "s7": ["Build a Power BI report from your sales data with a star schema, 4 DAX measures (sales, orders, AOV, growth %) and a city slicer.",
           "Write a one-page insight memo from the dashboard for a regional manager: 3 findings, the evidence and one action for each."],
    "s8": ["Set up a free Jira board for a made-up project, write 15 stories with story points, plan 2 sprints and run a mock sprint review with friends.",
           "Write a UAT plan with 10 scenarios for the WhatsApp appointment feature, run them on a clickable prototype and log the defects."],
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
                got = F(eval(c, {"F": F, "date": date, "workday": workday}))  # noqa: S307 - our own constant expressions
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
