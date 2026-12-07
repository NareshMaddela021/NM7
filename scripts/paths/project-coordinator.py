#!/usr/bin/env python3
"""Project Coordinator: writes the roadmap and quiz JSON.

python3 scripts/paths/project-coordinator.py            write both files
python3 scripts/paths/project-coordinator.py --verify   also check every number question by running it
"""

import json
import re
import sqlite3
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "project-coordinator"
TITLE = "Project Coordinator"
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
GPM = web("Google Project Management Certificate (Coursera, free to audit)", "https://www.coursera.org/professional-certificates/google-project-management")
PMI = web("PMI: project management standards and certifications", "https://www.pmi.org/")
JIRA = web("Atlassian Jira guides", "https://www.atlassian.com/software/jira/guides")

S = []
S.append(step(1, "Project management basics", "2 weeks",
    [("Core", ["What a project coordinator does", "Projects vs operations", "Project life cycle: initiate, plan, execute, monitor, close",
               "Roles: sponsor, project manager, team, stakeholders", "Triple constraint: scope, time, cost", "Project charter",
               "Types of projects: IT, construction, events, marketing"]),
     ("Advanced", ["PMI and the PMBOK Guide overview", "Waterfall, Agile and hybrid", "The PMO and its role", "Project governance",
                   "Certifications: CAPM, PMP, PRINCE2"])],
    tips(["Read one real project plan (a college fest, a site job, an app launch) and spot the phases.", "Keep every project file in one shared folder with clear names."],
         ["Thinking coordination is only booking meetings.", "Taking decisions that belong to the project manager or sponsor."],
         ["Explaining the triple constraint with a real example", "A one-page charter that gets signed in one meeting"]),
    [GPM, PMI, yt("Google Career Certificates", "googlecareercertificates"), yt("Simplilearn", "SimplilearnOfficial")],
    note="A coordinator keeps the plan, the people and the paperwork in sync. Being organised and following up are the core skills."))
S.append(step(2, "Communication and documentation", "2 weeks",
    [("Core", ["Meeting agendas", "Minutes of meeting (MoM)", "Action item tracking", "Status reports", "Professional emails", "Stakeholder register",
               "Communication plan"]),
     ("Advanced", ["RACI matrix", "Document version control", "Presenting updates", "Difficult conversations", "Working across time zones"])],
    tips(["Send MoM within a few hours: decisions, actions, owners, dates.", "Use RAG status honestly; amber early is better than red late."],
         ["Status reports that hide bad news.", "Emails with vague subjects like 'Update'."],
         ["A status report a sponsor reads in one minute", "An action tracker with nothing overdue"]),
    [GPM, web("Atlassian team playbook", "https://www.atlassian.com/team-playbook"), yt("Atlassian", "Atlassian"),
     yt("Ankur Warikoo", "warikoo", "Hindi")]))
S.append(step(3, "Planning: scope, WBS and schedule", "3 weeks",
    [("Core", ["Scope statement", "Work breakdown structure (WBS)", "Task dependencies", "Estimating durations", "Gantt charts", "Milestones",
               "Critical path"]),
     ("Advanced", ["Resource planning", "Float (slack)", "Baselines", "Scheduling tools: MS Project and GanttProject", "PERT three-point estimates"])],
    tips(["Break work down until each task has one owner and takes days, not months.", "Mark the critical path and watch those tasks daily."],
         ["Plans with no dependencies, so delays surprise everyone.", "Changing the baseline every week."],
         ["Finding the critical path by hand on a small network", "A Gantt chart that matches reality after 4 weeks"]),
    [GPM, web("GanttProject (free scheduling tool)", "https://www.ganttproject.biz/"), XL, yt("Google Career Certificates", "googlecareercertificates")],
    milestone="Project Coordinator (fresher), PMO Executive"))
S.append(step(4, "Tools: Jira, Trello, Asana and Excel", "2 weeks",
    [("Core", ["Kanban boards in Trello", "Jira issues, boards and workflows", "Asana basics", "Excel task trackers", "Google Sheets and Drive",
               "Shared calendars", "Dashboards and filters"]),
     ("Advanced", ["Jira reports: burndown and velocity", "Automation rules", "Confluence or Notion for project docs", "Templates for repeat projects",
                   "Timesheets"])],
    tips(["Keep one source of truth for tasks; export from it for reports.", "Use the same labels and statuses across projects."],
         ["Keeping three trackers by hand that never match.", "Boards nobody updates after week 2."],
         ["A Jira filter that shows every overdue item in one click", "A reusable project template that saves a day of set-up"]),
    [JIRA, web("Trello guide", "https://trello.com/guide"), web("Asana guide", "https://asana.com/guide"), XL, yt("Atlassian", "Atlassian")]))
S.append(step(5, "Agile and Scrum", "2 weeks",
    [("Core", ["Agile values and principles", "Scrum roles", "Scrum events", "Product and sprint backlogs", "User stories and story points",
               "Burndown charts", "Definition of done"]),
     ("Advanced", ["Kanban and WIP limits", "Scaled agile awareness (SAFe)", "Supporting a Scrum Master", "Retrospective formats", "Hybrid projects"])],
    tips(["Read the Scrum Guide twice; it is short.", "Keep the board updated daily so the burndown tells the truth."],
         ["Adding work in the middle of a sprint without the Product Owner.", "Turning the Daily Scrum into a long status meeting."],
         ["Spotting a stuck sprint on day 3 from the burndown", "A retrospective that leads to one real change"]),
    [SCRUM, web("Atlassian Agile Coach", "https://www.atlassian.com/agile"), JIRA, yt("Atlassian", "Atlassian")]))
S.append(step(6, "Risks, issues and changes", "2 weeks",
    [("Core", ["Risks vs issues", "Risk register", "Probability and impact", "Risk responses: avoid, reduce, transfer, accept", "Issue log", "Change requests",
               "RAID log"]),
     ("Advanced", ["Escalation paths", "Dependency tracking", "Lessons learned during the project", "Contingency reserves", "Decision log"])],
    tips(["Review the risk register every week, not only at kick-off.", "Every change request needs its impact on time, cost and scope written down."],
         ["Logging risks with no owner or response.", "Accepting scope changes in a hallway chat."],
         ["Catching a vendor delay before it hits the critical path", "A RAID log the sponsor actually reads"]),
    [PMI, GPM, XL, yt("Simplilearn", "SimplilearnOfficial")]))
S.append(step(7, "Budget, resources and vendors", "2 weeks",
    [("Core", ["Project budget basics", "Tracking actual vs planned cost", "Resource allocation", "Purchase orders and invoices", "Vendor coordination",
               "Timesheets and billing", "Earned value basics: PV, EV, AC"]),
     ("Advanced", ["CPI and SPI", "Forecasting the final cost", "Contract types: fixed price and time and material", "Procurement process",
                   "Handling cost overruns"])],
    tips(["Update actual costs every week from invoices and timesheets.", "Compare vendor quotes on scope and terms, not price alone."],
         ["Waiting for month-end to find the budget is gone.", "Approving vendor invoices without checking delivery."],
         ["Explaining CPI and SPI to a sponsor in two lines", "Spotting a cost overrun a month early"]),
    [GPM, XL, PMI, yt("Google Career Certificates", "googlecareercertificates")],
    milestone="Project Coordinator, Project Analyst"))
S.append(step(8, "Quality, closure and growth", "2 weeks",
    [("Core", ["Quality planning", "Checklists and reviews", "UAT and sign-off", "Handover to operations", "Project closure report", "Lessons learned workshop",
               "Archiving documents"]),
     ("Advanced", ["Customer satisfaction surveys", "Continuous improvement", "Portfolio awareness", "From coordinator to project manager",
                   "CAPM study plan"])],
    tips(["Collect lessons learned while memories are fresh, not months later.", "Get written sign-off for every deliverable."],
         ["Closing a project with open items nobody owns.", "Archiving files with names only you understand."],
         ["A clean handover that needs no follow-up calls", "A closure report the next project uses"]),
    [web("PMI: Certified Associate in Project Management (CAPM)", "https://www.pmi.org/certifications/certified-associate-capm"), GPM, PMI,
     yt("Simplilearn", "SimplilearnOfficial")],
    milestone="Project Coordinator, Associate Project Manager"))

PROJECTS = [
    {"id": "s9-project-plan-for-a-college-fest", "title": "Project plan for a college fest",
     "brief": "A charter, WBS, Gantt chart with critical path, budget and risk register for a 2-day fest for 1,500 people."},
    {"id": "s9-jira-or-trello-sprint-board", "title": "Jira or Trello sprint board",
     "brief": "A board for a small software or website project with 20 stories, 2 sprints, a burndown chart and a sprint report."},
    {"id": "s9-weekly-status-reporting-pack", "title": "Weekly status reporting pack",
     "brief": "RAG status reports, a RAID log and MoM for 3 mock meetings of a made-up office move project."},
    {"id": "s9-budget-and-earned-value-tracker", "title": "Budget and earned value tracker",
     "brief": "An Excel tracker with PV, EV, AC, CPI and SPI for a made-up 12-week website project, with a short note on what the numbers mean."},
]
S.append({"n": 9, "title": "Projects", "time": "3-4 weeks", "milestone": "Project Coordinator (fresher)",
          "note": "A project ticks only when you add its file or board link and a short video or screenshots link.", "demoLabel": "Video or screenshots link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Run at least one project for real (a club event or a group assignment) and track it.", "Show how the plan changed and how you handled it."],
                       ["Perfect-looking plans with no tracking over time.", "Sharing real phone numbers or vendor bank details."],
                       ["A 2-minute video of your board and reports", "A lessons-learned page at the end"]),
          "resources": [web("GanttProject (free scheduling tool)", "https://www.ganttproject.biz/"), web("Trello guide", "https://trello.com/guide")],
          "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1-2 weeks",
          "framework": "Goal -> Plan -> Track -> Communicate -> Risks -> Close",
          "groups": groups(10, [("Rounds", ["HR and communication round", "Tools test: Excel, Jira or Trello", "Planning and scheduling questions",
                                            "Risk and issue scenarios", "Agile and Scrum basics", "Explaining your own projects"])]),
          "tips": tips(["Prepare 3 stories (a delay, a conflict, a change) with the framework.", "Be ready to draw a small Gantt chart or find a critical path on paper."],
                       ["Saying 'I am very organised' with no example.", "Claiming PMP-level knowledge you cannot explain."],
                       ["Showing a live board or tracker you kept", "Explaining CPI and SPI with your own numbers"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Keep projects on track: plans, meetings and follow-ups. Learn charters, WBS and Gantt charts, status reports, Jira and Trello, Scrum, risk logs, budgets and project closure. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Plan it, track it, close it.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate or diploma holder", "time": "3-4 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in admin, operations or support roles", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already coordinates projects or a team", "time": "6-8 weeks", "known": ["s1", "s2"]},
    ],
    "freshersTip": "Tip for freshers: also apply for PMO Executive, Project Assistant, Operations Coordinator and Project Trainee roles. IT services, construction and event companies hire coordinators who are organised and write clearly.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Write charters, WBS and Gantt charts", "Run meetings and send clear MoM and status reports", "Track work in Jira, Trello and Excel",
               "Support Scrum teams through sprints", "Keep risk, issue and change logs up to date", "Track budgets with earned value and close projects cleanly"],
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
QS["s1"] = ("pcbase", [
    Q("e", "Which of these best describes a project?", "Temporary work with a clear start, end and goal that creates something unique",
      ["Daily repeated work with no end", "A department", "A permanent team"], "Projects end; operations continue."),
    Q("e", "What is the triple constraint?", "Scope, time and cost", ["People, places and things", "Sales, marketing and HR", "Plan, do and check"],
      "Change one and the others are affected."),
    Q("e", "Who usually funds a project and approves major decisions?", "The sponsor", ["The coordinator", "The newest team member", "The vendor's driver"],
      "The sponsor owns the business case."),
    Q("e", "Which phase comes first in the project life cycle?", "Initiation", ["Closing", "Monitoring", "Execution"],
      "Initiate, plan, execute, monitor, close."),
    Q("m", "What does a project charter mainly do?", "Authorises the project and states its goal, scope, sponsor and high-level budget",
      ["Lists every task by the hour", "Acts as the final invoice", "Shows the team's leave plan"], "It gives the project official approval."),
    Q("m", "Which of these is operations, not a project?", "Processing payroll every month",
      ["Building a new mobile app", "Organising a one-time product launch", "Moving the office to a new city"], "Payroll repeats forever."),
    Q("m", "The client adds 3 features but keeps the same deadline and budget. What is most likely?",
      "Quality or the plan will suffer unless time or money is added, or other scope is cut",
      ["Nothing changes", "The project gets cheaper", "The deadline moves earlier"], "The triple constraint at work."),
    Q("m", "A PMO (project management office) mainly...", "Sets standards, templates and reporting for projects across the company",
      ["Writes all the code", "Hires every employee", "Sells products to customers"], "Many coordinators start in a PMO."),
    Q("h", "Which PMI certification suits someone with no project management experience yet?", "CAPM", ["PMP", "PgMP", "PMI-ACP"],
      "CAPM is the entry-level PMI certification; PMP and the others need experience."),
    Q("h", "Your project manager is on leave and the sponsor asks you for a scope decision. What do you do?",
      "Collect the facts and options with their impact, and set up a quick call with the PM or the right decision owner",
      ["Decide yourself and tell no one", "Ignore the sponsor", "Agree to whatever the sponsor wants"], "Support the decision; do not take it alone."),
])
QS["s2"] = ("pccomm", [
    Q("e", "What should MoM (minutes of meeting) record?", "Decisions, action items, owners and due dates",
      ["Everything said, word for word", "Only the attendees' names", "The snacks served"], "Actions with owners are what matter."),
    Q("e", "When should a meeting agenda be shared?", "Before the meeting, with topics, time for each and expected outcomes", ["After the meeting", "Never", "Only with the manager"],
      "People come prepared."),
    Q("e", "A stakeholder register lists...", "Stakeholders, their roles, interests, influence and contact details",
      ["Company shares and prices", "Daily attendance", "Office assets"], "It helps you plan who to inform and how."),
    Q("e", "A RAG status uses...", "Red, Amber and Green to show whether the project is on track", ["Revenue, Assets, Growth", "Risks, Actions, Goals", "Read, Approve, Go"],
      "A quick visual health check."),
    Q("m", "What should a status report start with?", "Overall status, key progress, top risks and decisions needed",
      ["A long history of the project", "Only the task list", "Jokes to warm up"], "Lead with what readers need."),
    Q("m", "An action item from last week's meeting is overdue. What should you do?", "Follow up with the owner, ask for a new date and any blockers, and update the tracker",
      ["Remove it from the list", "Wait until next month", "Complain to the whole team"], "Polite, quick follow-up is the core of the job."),
    Q("m", "A communication plan answers...", "Who needs which information, how often and through which channel",
      ["Which phone to buy", "How to write code", "What the budget is"], "It stops people being missed or flooded."),
    Q("m", "Which email subject line is best?", "'Office move: approval needed on vendor quote by Friday'", ["'Hi'", "'Urgent!!!'", "'Update'"],
      "Say the topic, the ask and the deadline."),
    Q("h", "Your project is behind schedule and the client asks if all is well. What should the status report show?",
      "Amber or Red, with the reason, the recovery plan and the help needed",
      ["Green, to avoid worry", "No status this week", "Green with a note in small text"], "Honest status lets people help in time."),
    Q("h", "A Bengaluru team and a London client (4.5 to 5.5 hours behind India) need a daily call. Which time works best?",
      "Early afternoon India time, which is morning in London", ["9 AM India time", "11 PM India time", "7 AM India time"],
      "2 PM in India is about 8:30 or 9:30 AM in London."),
])
QS["s3"] = ("pcplan", [
    Q("e", "What is a WBS (work breakdown structure)?", "A breakdown of the project into smaller pieces of work",
      ["A list of employee salaries", "A building plan", "A bank account"], "Smaller pieces are easier to estimate and assign."),
    Q("e", "A Gantt chart shows...", "Tasks as bars on a timeline, with start, end and dependencies", ["Profit by month", "The org chart", "Stock levels"],
      "It is the most common schedule view."),
    Q("e", "In a schedule, a milestone is...", "An important point or event with zero duration", ["A long task", "A distance marker on the road", "A team member"],
      "Milestones mark key moments like 'design approved'."),
    Q("e", "A finish-to-start dependency means...", "Task B can start only after task A finishes",
      ["Both tasks start at once", "Task B finishes before A starts", "The tasks are unrelated"], "The most common dependency type."),
    Q("m", "A (3 days) comes first. B (5 days) and C (2 days) both follow A. D (4 days) starts after both B and C finish. What is the shortest project duration?",
      "12 days", ["9 days", "14 days", "10 days"], "Critical path A-B-D: 3 + 5 + 4 = 12.", chk="3 + max(5, 2) + 4"),
    Q("m", "In the same network (A 3, B 5, C 2, D 4 days), how much float does task C have?", "3 days", ["0 days", "2 days", "5 days"],
      "C can slip 5 - 2 = 3 days before it delays D.", chk="5 - 2"),
    Q("m", "What is a schedule baseline?", "The approved original schedule you compare progress against", ["The first task", "The lowest cost", "The final report"],
      "Without a baseline you cannot measure slippage."),
    Q("m", "A task has optimistic 4, most likely 6 and pessimistic 14 days. What is the PERT estimate, (O + 4M + P) / 6?", "7 days",
      ["6 days", "8 days", "24 days"], "(4 + 24 + 14) / 6 = 7.", chk="F(4 + 4 * 6 + 14, 6)"),
    Q("h", "A task on the critical path slips by 2 days and nothing else changes. What happens to the end date?", "It moves out by 2 days",
      ["It does not change", "It moves out by 1 day", "It moves earlier"], "Critical path tasks have zero float."),
    Q("h", "Which is a correct rule for a WBS?", "The lowest-level work adds up to 100% of the scope, with no overlaps",
      ["Include only the tasks you like", "Add tasks for work outside scope", "Each level must have exactly 3 items"], "The 100% rule keeps scope complete."),
])
QS["s4"] = ("pctool", [
    Q("e", "How does Trello organise work?", "With boards, lists and cards", ["With ledgers and vouchers", "With tables and joins", "With slides and notes"],
      "Cards move across lists as work progresses."),
    Q("e", "In Jira, a bug, story or task is called a...", "Work item (issue)", ["Invoice", "Index", "Image"], "Each issue has a type, status and owner."),
    Q("e", "How does a shared calendar help a coordinator?", "It shows people's availability so meetings can be booked without long email chains",
      ["It tracks stock", "It calculates GST", "It writes code"], "It saves time and back-and-forth."),
    Q("e", "In Google Drive, 'Commenter' access lets a person...", "Add comments but not edit the content",
      ["Edit everything", "Delete the file", "Change sharing settings"], "Good for reviewers."),
    Q("m", "A burndown chart shows...", "Work remaining in a sprint over time", ["Money spent on ads", "Server temperature", "Staff attrition"],
      "The line should trend down to zero by the sprint's end."),
    Q("m", "A board has To do, In progress, Review and Done. Nine cards are stuck in Review. What does this suggest?",
      "Review is a bottleneck; reviewers need help or a work-in-progress limit",
      ["The team is very fast", "Nothing; ignore it", "Delete the Review column"], "Piles show where flow is blocked."),
    Q("m", "Which Jira feature can move an issue to the next status on its own when a condition is met?", "Automation rules",
      ["Filters", "Dashboards", "Labels"], "Automation saves manual updates."),
    Q("m", "Due date is in C2 and status in D2. Which formula flags an overdue task?", "=IF(AND(C2<TODAY(),D2<>\"Done\"),\"Overdue\",\"\")",
      ["=IF(C2>TODAY(),\"Overdue\",\"\")", "=SUM(C2:D2)", "=COUNT(C2,\"Overdue\")"], "Overdue means past the due date and not done."),
    Q("h", "Velocity in the last 3 sprints was 21, 25 and 23 points. The backlog has 115 points left. About how many sprints remain?", "5",
      ["4", "6", "23"], "Average velocity 23; 115 / 23 = 5.", chk="F(115) / F(21 + 25 + 23, 3)"),
    Q("h", "The team works in Trello, the client prefers email and the PM wants an Excel report weekly. What is the best set-up?",
      "Keep the board as the single source of truth and turn a weekly export into the Excel report and a summary email",
      ["Keep three separate trackers by hand", "Stop updating the board", "Ask the client to learn Trello today"], "One source, many views."),
])
QS["s5"] = ("pcagile", [
    Q("e", "Which is one of the four values in the Agile Manifesto?", "Working software over comprehensive documentation",
      ["Processes and tools over individuals", "Contract negotiation over customer collaboration", "Following a plan over responding to change"],
      "The Manifesto values the left side of each pair more."),
    Q("e", "In Scrum, who helps the team remove blockers (impediments)?", "The Scrum Master", ["The Product Owner", "The client", "HR"],
      "The Scrum Master serves the team and removes obstacles."),
    Q("e", "What is the sprint retrospective for?", "The team inspects how it worked and plans improvements",
      ["Showing the product to customers", "Planning the budget", "Writing the contract"], "Continuous improvement of the way of working."),
    Q("e", "A definition of done is...", "A shared checklist that work must meet to be called done", ["The project end date", "A list of bugs", "The manager's opinion"],
      "It keeps quality consistent."),
    Q("m", "In which Scrum event does the team show the increment to stakeholders for feedback?", "Sprint Review", ["Daily Scrum", "Sprint Retrospective", "Sprint Planning"],
      "Review looks at the product; retrospective looks at the process."),
    Q("m", "Halfway through a 2-week sprint, a stakeholder wants an urgent new story added. What usually happens?",
      "The Product Owner decides; the sprint goal is protected and the story usually goes to the backlog for the next sprint",
      ["The coordinator adds it directly", "Developers must work overtime", "The sprint is always cancelled"], "Sprints protect focus."),
    Q("m", "What is the maximum length of a sprint in Scrum?", "One month", ["One week", "Three months", "Six months"], "Sprints are one month or less."),
    Q("m", "A Kanban WIP limit of 3 on 'In progress' means...", "No more than 3 items can be in progress at once",
      ["Only 3 people can work", "3 items must be finished daily", "3 sprints a year"], "Limits keep work flowing."),
    Q("h", "On a 10-day sprint, the burndown line stays flat for the first 5 days. What should the coordinator do?",
      "Raise it at the Daily Scrum: check for blockers, stories that are too big, or a board that is not being updated",
      ["Wait for the last day", "Redraw the chart to look better", "Add more stories"], "A flat line is an early warning."),
    Q("h", "A project has fixed contract deliverables and dates, but the software team works in sprints. What is this approach called?", "Hybrid",
      ["Pure Waterfall", "Pure Scrum", "No method"], "Many Indian IT projects mix both."),
])
QS["s6"] = ("pcrisk", [
    Q("e", "What is the difference between a risk and an issue?", "A risk may happen in future; an issue has already happened",
      ["They mean the same", "An issue may happen; a risk already happened", "Risks are always good"], "Risks are managed; issues are resolved."),
    Q("e", "A risk register records...", "Each risk, its probability, impact, owner and response", ["Visitors to the office", "Company assets", "Bank balances"],
      "It is reviewed throughout the project."),
    Q("e", "Buying insurance for costly equipment is which risk response?", "Transfer", ["Avoid", "Accept", "Exploit"],
      "Transfer shifts the impact to a third party."),
    Q("e", "A RAID log tracks...", "Risks, assumptions, issues and dependencies",
      ["Revenue, accounts, invoices and deposits", "Roles, attendance, interviews and documents", "Reports, agendas, ideas and decisions"], "One log for four things."),
    Q("m", "Risk score = probability x impact (each 1 to 5). Risk A is 4 x 2 and risk B is 2 x 5. Which scores higher?", "Risk B (10 vs 8)",
      ["Risk A (8 vs 10)", "They are equal", "Risk A (6 vs 7)"], "A = 8, B = 10.", chk="2 * 5"),
    Q("m", "Monsoon may delay outdoor work on a Mumbai site in July. Which is a reduce (mitigate) response?",
      "Plan outdoor work before July and keep covered storage for materials", ["Ignore it", "Cancel the whole project", "Hope it does not rain"],
      "Mitigation lowers probability or impact."),
    Q("m", "A key developer resigns with 30 days' notice. What is it now, and what next?", "An issue: plan knowledge transfer, find a replacement and update the schedule",
      ["Not a problem", "A risk to note for next year", "Only HR's concern"], "It has happened, so it is an issue."),
    Q("m", "What should a change request include?", "What changes, why, and its impact on scope, time, cost and quality",
      ["Only the requester's name", "Just 'please do this'", "The team's lunch preferences"], "Decision makers need the impact."),
    Q("h", "A risk has a 20% chance of happening and would cost ₹5,00,000. What is its expected monetary value (EMV)?", "₹1,00,000",
      ["₹5,00,000", "₹20,000", "₹4,00,000"], "EMV = 0.2 x 5,00,000 = ₹1,00,000.", chk="F(20, 100) * 500000"),
    Q("h", "A vendor says hardware on the critical path will arrive 2 weeks late. What do you do first?",
      "Log the issue, assess the schedule impact, list options (another vendor, re-sequencing) and inform the PM and sponsor",
      ["Wait and see", "Change the plan without telling anyone", "Cancel the vendor contract immediately"], "Assess, find options, communicate."),
])
QS["s7"] = ("pcbudget", [
    Q("e", "Planned value (PV) is...", "The budgeted cost of the work scheduled to be done by now", ["Money in the bank", "The final profit", "The vendor's price list"],
      "PV is where you planned to be."),
    Q("e", "Actual cost (AC) is...", "What has really been spent on the work done so far", ["The estimated cost", "The original budget", "The price charged to the client"],
      "AC comes from invoices and timesheets."),
    Q("e", "A fixed-price contract means...", "The vendor delivers the agreed scope for an agreed total price",
      ["The client pays for hours worked", "The price changes daily", "There is no contract"], "The vendor carries the cost risk."),
    Q("e", "Timesheets help a project...", "Track hours by task for billing, cost and planning", ["Track stock", "Track courier status", "File GST"],
      "Hours are usually the biggest project cost."),
    Q("m", "EV is ₹4,00,000 and AC is ₹5,00,000. What is the CPI?", "0.8", ["1.25", "0.2", "1"], "CPI = EV / AC = 4 / 5.", chk="F(400000, 500000)"),
    Q("m", "EV is ₹4,00,000 and PV is ₹3,20,000. What is the SPI?", "1.25", ["0.8", "1.0", "0.25"], "SPI = EV / PV = 4,00,000 / 3,20,000.",
      chk="F(400000, 320000)"),
    Q("m", "CPI is 0.8. What does it mean?", "Over budget: you get ₹0.80 of work for every ₹1 spent", ["Under budget", "Ahead of schedule", "Exactly on budget"],
      "CPI below 1 means over budget."),
    Q("m", "A time and material (T&M) contract suits...", "Work where scope is not clear yet, paid for hours and materials used",
      ["Only fully defined work", "Projects with no client", "Only government tenders"], "The client carries more cost risk."),
    Q("h", "Budget at completion is ₹20,00,000 and CPI is 0.8. If performance stays the same, what is the estimate at completion (BAC / CPI)?", "₹25,00,000",
      ["₹16,00,000", "₹20,00,000", "₹24,00,000"], "20,00,000 / 0.8 = ₹25,00,000.", chk="F(2000000 * 10, 8)"),
    Q("h", "A 3-month project with evenly planned work is 50% done after 2 months and has spent 60% of its budget. Which is true?",
      "It is both behind schedule and over budget", ["It is on track", "It is ahead of schedule and under budget", "It is behind schedule but under budget"],
      "PV is about 67% and AC 60% against EV 50%, so SPI and CPI are both below 1."),
])
QS["s8"] = ("pcclose", [
    Q("e", "What does project closure include?", "Getting sign-off, handing over, releasing resources and recording lessons learned",
      ["Starting the next project at once", "Deleting all documents", "Only throwing a party"], "Closing properly prevents loose ends."),
    Q("e", "Lessons learned are...", "What went well and what to improve, recorded for future projects",
      ["Training videos for new hires", "School lessons", "Rules from the HR manual"], "They make the next project better."),
    Q("e", "What is a quality checklist used for?", "Making sure each deliverable meets agreed standards before hand-off",
      ["Tracking attendance", "Paying vendors", "Booking meeting rooms"], "Checklists catch misses cheaply."),
    Q("e", "Sign-off on a deliverable means...", "The client or sponsor formally accepts it",
      ["The team logs off for the day", "The project is cancelled", "The coordinator signs the attendance register"], "Keep sign-offs in writing."),
    Q("m", "What should a handover to operations include?", "Documents, access, open items, support contacts and training",
      ["Only an email saying 'done'", "Nothing; operations will learn", "Just the invoice"], "Operations must run it without you."),
    Q("m", "A project closure report summarises...", "Goals vs results, time and cost vs plan, open items and lessons",
      ["Only the final invoice", "Employee birthdays", "Next year's budget"], "It is the project's final record."),
    Q("m", "The client satisfaction survey after a project scores 3.2 out of 5. What should you do?",
      "Read the comments, find the main themes and add actions to the lessons learned",
      ["Ignore it", "Ask the client to change the score", "Delete the survey"], "Feedback is data for the next project."),
    Q("m", "Which path usually helps a coordinator grow into a project manager?", "Owning small projects end to end and earning CAPM, then PMP once eligible",
      ["Avoiding responsibility", "Only learning new tools", "Changing jobs every 3 months"], "Experience plus certification builds the case."),
    Q("h", "UAT found 4 minor defects and 1 critical defect a day before go-live. What should you recommend?",
      "Fix and retest the critical defect before go-live; agree with the sponsor whether the minor ones can follow",
      ["Go live with all defects", "Delay go-live for the minor ones only", "Hide the critical defect"], "Critical defects block go-live."),
    Q("h", "Why archive project documents in a fixed folder structure at closure?", "So future teams and auditors can quickly find decisions, contracts and lessons",
      ["To use more storage", "Because tools require it", "So nobody can read them"], "Good archives save time later."),
])
QS["s9"] = ("pcproj", [
    Q("e", "What makes a project coordination portfolio piece stand out?", "Real planning documents, tracking over time and how you handled a change or risk",
      ["Only a nice Gantt chart picture", "A list of tools", "A copied template"], "Show the work while it was live."),
    Q("m", "Which line about a coordination project is strongest?",
      "Planned a 2-day college fest for 1,500 people: 60-task Gantt chart, ₹3 lakh budget tracked weekly, 12 risks logged, finished 4% under budget",
      ["Organised an event", "Know Jira", "Good at planning"], "Specific numbers show real ownership."),
    Q("e", "Which is fine to share publicly from your project?", "Plans and reports with made-up or approved details",
      ["Vendors' bank details", "Team members' phone numbers", "Client contracts"], "Protect people's and vendors' data."),
    Q("m", "How should you explain your planning project in an interview?", "Goal -> plan -> tracking -> communication -> risks -> closure and lessons",
      ["Read the Gantt chart line by line", "Only name the software", "Say everything went perfectly"], "Tell it as a story with structure."),
    Q("h", "The interviewer asks how you handled a slip in your project. What is the best answer?", "Explain what slipped, how you found out, the options you raised and the result",
      ["Say nothing ever slipped", "Blame a teammate", "Change the subject"], "Handling slips is the job."),
])

TASKS = {
    "s1": ["Write a one-page project charter for a made-up project: moving a 50-person office in Hyderabad to a new floor in 6 weeks.",
           "List 10 stakeholders for that project and note each one's interest, influence and how you will keep them informed."],
    "s2": ["Run a mock 20-minute meeting with friends on a project of your choice and write the agenda and MoM with action items, owners and dates.",
           "Write a one-page weekly status report with RAG status, progress, next steps, top 3 risks and decisions needed."],
    "s3": ["Build a WBS and a Gantt chart in Excel or GanttProject for a college fest with 25 tasks, dependencies and 5 milestones.",
           "Find the critical path of your fest plan, mark it in red and write which 3 tasks you would watch most closely."],
    "s4": ["Set up a free Trello or Jira board for your fest project with lists, labels, due dates and checklists, and move cards for a week.",
           "Build an Excel tracker with owner, due date, status, an overdue flag and a summary by status using COUNTIFS."],
    "s5": ["Run a mock 1-week sprint for a small group project (a club website or an event): planning, daily stand-ups, review and retrospective, with notes for each.",
           "Draw the burndown chart for your mock sprint from the daily remaining points and write what it shows."],
    "s6": ["Make a RAID log for the office move project with 10 risks (probability, impact, score, owner, response), 5 assumptions, 3 issues and 5 dependencies.",
           "Write a change request for a made-up client asking to add a cafeteria set-up to the office move, with the impact on time and cost."],
    "s7": ["Build an earned value tracker in Excel for a made-up 12-week website project: PV, EV and AC per week, CPI, SPI and a line chart.",
           "Compare quotes from 3 made-up vendors for event sound and lights (price, inclusions, payment terms) and write a recommendation."],
    "s8": ["Write a closure report for your fest or mock project: goals vs results, schedule and budget, open items and 5 lessons learned.",
           "Make a handover checklist for a finished office move (assets, access cards, vendor contacts, warranties) and fill it in."],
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
