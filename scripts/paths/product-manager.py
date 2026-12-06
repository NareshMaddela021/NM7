#!/usr/bin/env python3
"""Product Manager (Associate): writes the roadmap and quiz JSON.

python3 scripts/paths/product-manager.py            write both files
python3 scripts/paths/product-manager.py --verify   also check every number question by running it
"""

import json
import re
import sqlite3
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "product-manager"
TITLE = "Product Manager (Associate)"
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

SCRUM = web("The Scrum Guide (free)", "https://scrumguides.org/scrum-guide.html")
ATL_PM = web("Atlassian: product management guides", "https://www.atlassian.com/agile/product-management")
NNG = web("Nielsen Norman Group articles (UX research)", "https://www.nngroup.com/articles/")

S = []
S.append(step(1, "Product thinking and how tech products work", "2-3 weeks",
    [("Core", ["What a product manager does", "Product vs project vs program management", "How apps make money: ads, subscriptions, commissions",
               "Product life cycle", "Users, customers and personas", "Problem statements", "How software is built: frontend, backend, APIs, databases"]),
     ("Advanced", ["Product teams in Indian startups and big tech", "B2B vs B2C products", "Platforms and marketplaces", "Reading a product teardown",
                   "Product sense: why some products win"])],
    tips(["Use apps with a notebook: write who each screen is for and what job it does.", "Learn enough tech to ask good questions, not to write production code."],
         ["Thinking a PM is the 'CEO of the product' who gives orders.", "Falling in love with a solution before you understand the problem."],
         ["Explaining how a UPI payment travels from app to bank in simple words", "A crisp teardown of an app you use daily"]),
    [ATL_PM, web("Y Combinator Startup School (free)", "https://www.startupschool.org/"), yt("Y Combinator", "ycombinator"),
     yt("Lenny's Podcast", "LennysPodcast"), yt("Ankur Warikoo", "warikoo", "Hindi")],
    note="APM roles are few and competitive. Strong product sense, clear writing and real projects matter more than any certificate."))
S.append(step(2, "User research and discovery", "3 weeks",
    [("Core", ["User interviews", "Jobs to be done", "Personas and empathy maps", "Customer journey maps", "Surveys", "Usability testing",
               "Turning research into insights"]),
     ("Advanced", ["Opportunity solution tree", "Competitive analysis", "Designing for Bharat: languages, low-cost phones, patchy networks",
                   "Testing assumptions cheaply", "Market sizing: TAM, SAM, SOM"])],
    tips(["Ask about the last time something happened, not what people would do.", "Talk to at least 5 users before writing any spec."],
         ["Asking 'would you use this?' and trusting the yes.", "Only interviewing friends from your own city and background."],
         ["Finding a need users never said out loud", "Sizing a market with clear, defendable assumptions"]),
    [NNG, web("Google UX Design Certificate (Coursera, free to audit)", "https://www.coursera.org/professional-certificates/google-ux-design"),
     yt("Lenny's Podcast", "LennysPodcast"), yt("Y Combinator", "ycombinator")]))
S.append(step(3, "Strategy, prioritisation and roadmaps", "3 weeks",
    [("Core", ["Vision, strategy and goals", "OKRs", "North Star metric", "Prioritisation with RICE", "MoSCoW and the Kano model",
               "Roadmaps: now, next, later", "Saying no to requests"]),
     ("Advanced", ["Business model canvas", "Pricing basics", "Go-to-market basics", "Competitive moats", "Trade-offs: speed vs quality"])],
    tips(["Tie every roadmap item to a goal and a metric.", "Write down why you said no; it saves the same debate next month."],
         ["Roadmaps that are feature lists with dates two years out.", "Letting the loudest stakeholder set priorities."],
         ["A RICE sheet that changes a senior's mind with data", "One North Star metric the whole team understands"]),
    [ATL_PM, web("Atlassian: OKRs explained", "https://www.atlassian.com/agile/agile-at-scale/okr"), yt("Lenny's Podcast", "LennysPodcast"),
     yt("Y Combinator", "ycombinator")]))
S.append(step(4, "Specs and working with engineering", "3 weeks",
    [("Core", ["PRD (product requirements document)", "User stories and acceptance criteria", "Edge cases and error states", "Scrum and sprints",
               "Backlog management in Jira", "Working with designers", "Working with engineers"]),
     ("Advanced", ["APIs explained for PMs", "Technical debt", "Estimates and scope trade-offs", "Release planning and feature flags", "Writing release notes"])],
    tips(["Write the problem and success metric before any solution in a PRD.", "List edge cases (no network, payment pending, empty states) early."],
         ["Specs that say 'make it smooth' with no acceptance criteria.", "Changing scope in the middle of a sprint without talking to the team."],
         ["Cutting a 6-week feature to a 2-week version that still solves the core problem", "A PRD engineers can build from with no meeting"]),
    [SCRUM, web("Atlassian: user stories with examples", "https://www.atlassian.com/agile/project-management/user-stories"),
     web("Atlassian Jira guides", "https://www.atlassian.com/software/jira/guides"), yt("Atlassian", "Atlassian")],
    milestone="Product Analyst, Associate Product Manager (internal move)"))
S.append(step(5, "UX and design basics", "2 weeks",
    [("Core", ["UX principles", "Information architecture", "Wireframes in Figma", "Prototypes", "Design systems basics", "Accessibility basics",
               "Usability heuristics"]),
     ("Advanced", ["UX writing and microcopy", "Onboarding flows", "Mobile-first design", "Giving design feedback", "Dark patterns to avoid"])],
    tips(["Sketch on paper first, then make a clickable prototype to test.", "Judge designs against the user's goal, not your taste."],
         ["Telling designers which colour to use instead of what problem to solve.", "Shipping flows nobody tested with a real user."],
         ["A prototype test that saves a sprint of rework", "Clear error messages for failed payments"]),
    [web("Figma learn", "https://help.figma.com/hc/en-us"), NNG,
     web("Google UX Design Certificate (Coursera, free to audit)", "https://www.coursera.org/professional-certificates/google-ux-design"), yt("Figma", "Figma")]))
S.append(step(6, "Product metrics and analytics", "3 weeks",
    [("Core", ["AARRR: acquisition, activation, retention, revenue, referral", "DAU, MAU and stickiness", "Funnels and conversion", "Retention cohorts", "Churn",
               "Event tracking with Mixpanel or GA4", "SQL for product managers"]),
     ("Advanced", ["Unit economics: CAC and LTV", "Metric trees", "Product dashboards", "Diagnosing a metric drop", "Excel for product analysis"])],
    tips(["Define every metric in one line: what counts, over what period.", "When a metric moves, first check tracking and releases, then slice by segment."],
         ["Vanity metrics like total downloads with no retention.", "Reading a dashboard without knowing how the events are tracked."],
         ["Finding the one segment behind a metric drop", "Retention cohorts that change the roadmap"]),
    [web("Mixpanel docs", "https://docs.mixpanel.com/"), web("Google Analytics 4 help centre", "https://support.google.com/analytics/"),
     web("SQL Tutorial (Mode)", "https://mode.com/sql-tutorial/"), yt("Alex The Analyst", "AlexTheAnalyst")],
    milestone="Product Analyst"))
S.append(step(7, "Experiments and launches", "2-3 weeks",
    [("Core", ["Hypotheses", "A/B testing basics", "Sample size and significance (concepts)", "MVPs", "Beta and staged rollouts", "Launch checklists",
               "Measuring success after launch"]),
     ("Advanced", ["Guardrail metrics", "Novelty effect", "Feature adoption", "Post-launch reviews", "Removing a feature"])],
    tips(["Write the success metric and decision rule before the test starts.", "Roll out to a small share first and watch crashes and support tickets."],
         ["Stopping a test early because the numbers look good.", "Launching with no tracking, so nobody knows if it worked."],
         ["An MVP built in a weekend that answers a big question", "A post-launch review that kills a weak feature honestly"]),
    [ATL_PM, web("Google Analytics 4 help centre", "https://support.google.com/analytics/"), yt("Lenny's Podcast", "LennysPodcast"),
     yt("Y Combinator", "ycombinator")]))
S.append(step(8, "Stakeholders, communication and AI products", "2 weeks",
    [("Core", ["Stakeholder management", "Writing clear product updates", "Presenting a product review", "Product case interviews: design, improve, metrics",
               "Influence without authority", "Feedback loops with sales and support", "Managing your own time"]),
     ("Advanced", ["AI features in products: LLMs and recommendations", "Privacy and the DPDP Act basics", "Building on UPI and India Stack",
                   "Learning from product communities", "Career path: APM to PM"])],
    tips(["Send a short weekly update even when nothing big happened.", "In disagreements, bring data and user evidence, not opinions."],
         ["Surprising leadership with bad news at the last minute.", "Promising dates to sales before engineering agrees."],
         ["A product review that ends with a clear decision", "Shipping an AI feature with a human fallback"]),
    [web("AI for Everyone (Coursera, free to audit)", "https://www.coursera.org/learn/ai-for-everyone"), ATL_PM, yt("Lenny's Podcast", "LennysPodcast"),
     yt("Ankur Warikoo", "warikoo", "Hindi")],
    milestone="Associate Product Manager"))

PROJECTS = [
    {"id": "s9-teardown-of-an-indian-app", "title": "Teardown of an Indian app",
     "brief": "Pick an app such as a quick-commerce or UPI app. Map its user journey, revenue model and North Star metric, find 3 problems and suggest fixes with metrics."},
    {"id": "s9-prd-for-a-new-feature", "title": "PRD for a new feature",
     "brief": "Interview 5 users, then write a PRD with the problem, stories, edge cases and success metrics, plus Figma wireframes and a clickable prototype."},
    {"id": "s9-metrics-dashboard-and-drop-diagnosis", "title": "Metrics dashboard and drop diagnosis",
     "brief": "Use made-up event data for 1,000 users to build a funnel and retention cohorts in SQL or Excel, then explain a made-up 15% drop step by step."},
    {"id": "s9-no-code-mvp-launch", "title": "No-code MVP launch",
     "brief": "Build a small tool with Google Forms and Sheets or a no-code builder, get 20 or more real users, track 2 metrics and write what you learned."},
]
S.append({"n": 9, "title": "Projects", "time": "5-6 weeks", "milestone": "Associate Product Manager, Product Analyst",
          "note": "A project ticks only when you add its document link and a prototype or video link.", "demoLabel": "Prototype or video link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Show user evidence for every decision.", "Share real numbers from your MVP, even if they are small."],
                       ["Teardowns that are only opinions.", "PRDs with no success metric."],
                       ["A 3-minute video walking through your prototype", "A one-page learning note after your MVP"]),
          "resources": [web("Figma learn", "https://help.figma.com/hc/en-us"), web("Y Combinator Startup School (free)", "https://www.startupschool.org/")],
          "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "2-3 weeks",
          "framework": "User -> Problem -> Goal -> Solutions -> Prioritise -> Metrics -> Risks",
          "groups": groups(10, [("Rounds", ["Product sense and design case", "Metrics and analytical case", "Guesstimate round", "Prioritisation and strategy",
                                            "Technical understanding round", "Behavioural questions and your own projects"])]),
          "tips": tips(["Practise one product case a day out loud with the framework.", "Start every case by asking who the user is and what the goal is."],
                       ["Listing features before you pick a user and a problem.", "Guesstimates with no stated assumptions."],
                       ["Choosing one solution and defending the trade-off", "Naming the metric and guardrail for your solution"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Decide what to build next and why: user research, strategy and prioritisation, PRDs, UX basics, product metrics, experiments and launches. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Fall in love with the problem, not the solution.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Student or new graduate (B.Tech, MBA) aiming for APM", "time": "6-8 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in engineering, design, analytics or business roles", "time": "4-5 months", "quick": ["s1"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already works closely with product teams", "time": "2-3 months", "known": ["s1", "s4"]},
    ],
    "freshersTip": "Tip for freshers: APM roles straight from campus are few and very competitive. Also apply for Product Analyst, Business Analyst and startup generalist roles; many PMs move in after 1-3 years in another role.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Run user interviews and turn them into insights", "Prioritise with goals, OKRs and RICE", "Write PRDs engineers can build from",
               "Read funnels, retention and unit economics", "Run experiments and staged launches", "Solve product cases in interviews"],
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
QS["s1"] = ("pmbase", [
    Q("e", "What is a product manager mainly responsible for?", "Deciding what to build and why, so it solves user problems and meets business goals",
      ["Writing all the code", "Managing the office budget", "Approving leave for engineers"], "PMs own the what and why; engineers and designers own the how."),
    Q("e", "A food-delivery app earns a share of every order from restaurants. This revenue model is a...", "Commission", ["Subscription", "Advertising only", "One-time licence"],
      "A cut of each transaction is a commission or take rate."),
    Q("e", "What is a persona?", "A short profile of a typical user, with goals and pain points, based on research",
      ["The company's brand mascot", "A legal document", "An engineer's job title"], "Personas keep the team focused on real users."),
    Q("e", "Which is the best problem statement?", "Kirana owners spend a lot of time every day matching UPI payments to bills",
      ["We need an AI dashboard", "Build a better app", "Add more features than competitors"], "It names a user and a pain, not a solution."),
    Q("m", "Which statement about product and project managers is right?", "A product manager owns what and why; a project manager owns how and when a set project is delivered",
      ["They are always the same job", "A project manager decides the product vision", "A product manager only manages budgets"],
      "Product management is about value; project management is about delivery."),
    Q("m", "In a ride-hailing marketplace, who are the two sides?", "Riders and drivers", ["Engineers and designers", "Investors and founders", "Cities and states"],
      "A marketplace must grow and balance both sides."),
    Q("m", "When you open your order history in an app, what fetches and returns the data?", "The backend and its database, reached through APIs",
      ["Only the phone's screen", "The app icon", "The app store listing"], "The app calls an API; the backend reads the database."),
    Q("m", "Which of these is a B2B product?", "Payroll software sold to companies",
      ["A music streaming app for listeners", "A food-delivery app for families", "A mobile game for teenagers"], "B2B products are sold to businesses."),
    Q("h", "An app's free users love it but very few pay. Which question should a PM ask first?",
      "What value would make paying worth it for a clear group of users, and is that group big enough?",
      ["How can we add more free features?", "Which colour makes the pay button stand out?", "How do we remove the free plan tomorrow?"],
      "Start from the value for a paying segment, not from tactics."),
    Q("h", "A teardown of a quick-commerce app should mainly explain...", "Who the users are, what job the app does for them, how it makes money and where the journey breaks",
      ["The history of the app's logo", "Only the number of downloads", "The founders' salaries"], "A teardown connects users, value, business model and gaps."),
])
QS["s2"] = ("pmdisc", [
    Q("e", "Which interview question gives the best insight into real behaviour?", "'Tell me about the last time you recharged your phone. What happened?'",
      ["'Would you use a better recharge app?'", "'Do you like our idea?'", "'How much would you pay for a perfect app?'"],
      "Past behaviour is more reliable than guesses about the future."),
    Q("e", "What is usability testing?", "Watching real users try tasks on your product or prototype",
      ["Checking server speed", "Asking the CEO for feedback", "Reading app store ratings only"], "You see where people get stuck."),
    Q("e", "What does a customer journey map show?", "The steps, feelings and pain points of a user trying to reach a goal",
      ["The office floor plan", "The release calendar", "The database schema"], "It shows where the experience breaks."),
    Q("e", "Jobs to be done (JTBD) focuses on...", "The progress a user is trying to make in a situation",
      ["Job openings in your company", "Tasks engineers must finish", "Salary bands for PMs"], "People 'hire' a product to get a job done."),
    Q("m", "Assume 1 crore small shops, 20% of them use a smartphone for billing, and your app costs ₹1,200 a year. What is the yearly market among these shops?",
      "₹240 crore", ["₹24 crore", "₹1,200 crore", "₹2,400 crore"], "1 crore x 20% = 20 lakh shops; 20 lakh x ₹1,200 = ₹240 crore.",
      chk="F(10**7) * 20 / 100 * 1200 / 10**7"),
    Q("m", "After 8 user interviews, what should you do with the notes?", "Group observations into themes and turn them into insights and opportunities",
      ["Pick the quote you like best and build that", "Delete them after the meeting", "Only count how many people liked the idea"],
      "Synthesis turns raw notes into decisions."),
    Q("m", "In TAM, SAM and SOM, what is SOM?", "The share of the market you can realistically win soon",
      ["The total market in the world", "The market your product could serve in theory", "The money spent on marketing"], "SOM is the realistic, near-term slice."),
    Q("m", "Five users ask for a dark mode. What is the PM's best next step?", "Understand the underlying need (for example, eye strain at night) and how common it is before deciding",
      ["Ship dark mode tomorrow", "Ignore it because only 5 asked", "Add 5 themes to be safe"], "Requests point to needs; size the need first."),
    Q("h", "You are designing for first-time smartphone users in small towns. Which choice fits best?",
      "Simple flows in local languages, icons or voice where helpful, a small app size and offline tolerance",
      ["English-only screens with many menus", "A 300 MB app with heavy videos", "Email and password sign-up only"],
      "Match language, device and network realities of the users."),
    Q("h", "What does an opportunity solution tree connect?", "A desired outcome to opportunities (user needs), then to solutions and experiments",
      ["Managers to their reports", "Bugs to developers", "Servers to regions"], "It keeps solutions tied to needs and outcomes."),
])
QS["s3"] = ("pmprio", [
    Q("e", "OKR stands for...", "Objectives and Key Results", ["Orders and Key Revenue", "Operations Knowledge Report", "Outcome Key Ratings"],
      "Objectives say where to go; key results measure progress."),
    Q("e", "What is a North Star metric?", "One metric that best captures the value users get from the product",
      ["The CEO's salary", "The number of employees", "The app's star rating only"], "It aligns teams on user value."),
    Q("e", "A now-next-later roadmap shows...", "Problems or themes by time horizon, without exact dates for far-off items",
      ["Exact launch dates for 3 years", "Only bugs", "The team's leave plan"], "It stays honest about uncertainty."),
    Q("e", "In the Kano model, features users expect and get angry without (such as login working) are...", "Basic (must-be) features",
      ["Delighters", "Performance features", "Indifferent features"], "Basics do not delight, but missing them hurts."),
    Q("m", "RICE score = Reach x Impact x Confidence / Effort. A feature has reach 2,000, impact 2, confidence 80% and effort 4 person-months. What is its score?",
      "800", ["1,000", "3,200", "640"], "2,000 x 2 x 0.8 / 4 = 800.", chk="F(2000 * 2 * 80, 100 * 4)"),
    Q("m", "Which is a good key result for the objective 'Help new users succeed in week 1'?", "Raise week-1 retention from 35% to 45% by March",
      ["Launch 10 new features", "Hold 20 meetings", "Make the app nicer"], "A key result is measurable and about outcomes."),
    Q("m", "A sales head asks for a custom feature for one big client. What should the PM weigh?",
      "How many other customers need it, revenue impact, cost and fit with the strategy",
      ["Only how senior the sales head is", "Build it because the client is big", "Reject every client request"], "Weigh value, cost and strategy, not pressure."),
    Q("m", "Which could be a good North Star metric for a food-delivery app?", "Orders delivered on time per week",
      ["Number of app downloads", "Number of employees", "Total marketing spend"], "It reflects value delivered to users repeatedly."),
    Q("h", "Feature X: reach 5,000, impact 1, confidence 50%, effort 2. Feature Y: reach 1,000, impact 3, confidence 100%, effort 1. Which has the higher RICE score?",
      "Y (3,000 vs 1,250)", ["X (2,500 vs 1,000)", "They are equal", "X (1,250 vs 3,000)"], "X = 5,000 x 1 x 0.5 / 2 = 1,250; Y = 1,000 x 3 x 1 / 1 = 3,000.",
      chk="F(1000 * 3 * 1, 1)"),
    Q("h", "You can build only one: a feature many free users asked for, or one that cuts churn of paying users. This quarter's goal is revenue retention. Which do you choose?",
      "The churn feature, because it moves this quarter's goal; plan the other later with evidence",
      ["The free-user feature, because more people asked", "Both, by working weekends", "Neither, wait for more data forever"],
      "Priorities follow the current goal."),
])
QS["s4"] = ("pmspec", [
    Q("e", "What does a PRD usually contain?", "The problem, goals, user stories, scope, success metrics and open questions",
      ["Only the screen colours", "The office address", "The team's salaries"], "A PRD explains what and why so the team can build."),
    Q("e", "What are edge cases in a spec?", "Unusual situations, such as no network or a failed payment, that the product must handle",
      ["The first and last page of the document", "Bugs from last year", "Features for the next decade"], "Edge cases cause most bugs and support tickets."),
    Q("e", "In Scrum, a sprint is...", "A fixed time-box of one month or less in which the team delivers a usable increment",
      ["A race between teams", "A yearly plan", "A meeting with investors"], "Sprints give a steady rhythm of delivery."),
    Q("e", "What is an API, in simple terms?", "A defined way for one software system to ask another for data or actions",
      ["A type of database table", "A design tool", "A marketing campaign"], "Apps talk to backends and partners through APIs."),
    Q("m", "A UPI payment screen spec does not say what happens when the bank is slow to respond. What should the PM add?",
      "A pending state, a clear message, automatic status checks and what happens to the order meanwhile",
      ["Nothing; banks never fail", "A generic 'Error' popup", "A button to pay again immediately"],
      "Pending payments are common; paying twice is a serious risk."),
    Q("m", "What is a feature flag used for?", "Turning a feature on or off for some users without a new app release",
      ["Reporting bugs", "Showing a country flag", "Locking the code repository"], "Flags allow staged rollouts and quick rollback."),
    Q("m", "Engineers estimate 6 weeks for a feature, but the launch is in 3 weeks. What is the best PM response?",
      "Discuss scope and find the smallest version that solves the core problem in 3 weeks",
      ["Insist they work faster", "Move the launch without telling anyone", "Drop the feature without telling stakeholders"],
      "Scope is the lever a PM controls."),
    Q("m", "What is technical debt?", "The future cost of shortcuts in code or design that make later changes slower",
      ["Money the company owes a bank", "Unpaid salaries of engineers", "Unpaid cloud bills"], "Some debt is fine; too much slows every release."),
    Q("h", "A PRD says 'users can cancel an order'. Which acceptance criterion is most complete?",
      "Given an order not yet picked up, when the user taps Cancel, then the order is cancelled, the refund starts and the user sees the refund timeline",
      ["The cancel button works", "The user can cancel", "Cancellation should be smooth"], "It states the condition, action and every expected result."),
    Q("h", "Before sprint planning, a story still has open questions about payments. What should you do?",
      "Resolve the questions with engineering and design in refinement, or keep the story out of the sprint",
      ["Push it into the sprint and decide later", "Let engineers guess", "Mark it done to keep velocity"], "Only ready stories should enter a sprint."),
])
QS["s5"] = ("pmux", [
    Q("e", "How is a wireframe different from a prototype?", "A wireframe shows layout; a prototype lets people click through the flow",
      ["They are the same", "A prototype is the final app", "A wireframe has full colours and images"], "Both are cheap ways to test ideas before code."),
    Q("e", "Which tool do many product teams use for wireframes and prototypes?", "Figma", ["Tally", "Power Query", "Notepad"], "Figma has a free plan."),
    Q("e", "Accessibility in design means...", "Making the product usable by people with disabilities, for example with screen readers and good contrast",
      ["Making the app free", "Listing the app in every app store", "Allowing access only to admins"], "Accessible design helps everyone."),
    Q("e", "What is onboarding?", "The first experience that helps a new user reach value quickly",
      ["Hiring a new PM", "The last screen of the app", "Setting up servers"], "Good onboarding lifts activation and retention."),
    Q("m", "One usability heuristic is 'visibility of system status'. Which example shows it?", "A progress indicator while a payment is processing",
      ["A hidden menu", "A blank screen while loading", "A long terms page"], "Users should always know what is happening."),
    Q("m", "A sign-up flow has 7 screens and many users drop off. What is the best first move?",
      "Find where users drop, remove or delay non-essential steps, and test the shorter flow",
      ["Add screens that explain the app", "Make every field required", "Hide the skip button"], "Fewer steps usually means more completions."),
    Q("m", "What is a dark pattern?", "A design that tricks users into actions they did not intend, such as hidden charges",
      ["A dark colour theme", "A night mode", "A design for low-light screens"], "Dark patterns damage trust and can break consumer rules."),
    Q("m", "Which is the best message for a failed UPI payment?", "'Payment failed. No money was taken. Try again or choose another method.'",
      ["'Error 402'", "'Something went wrong'", "'Transaction exception at gateway'"], "Say what happened, reassure, and give the next step."),
    Q("h", "Most of your users have low-cost Android phones. Which design decision fits?", "Light screens, large tap targets, few heavy images and clear offline states",
      ["Animations on every screen", "Tiny text to fit more on screen", "Desktop-first layouts"], "Design for the devices and networks users really have."),
    Q("h", "In a usability test, users keep missing a new 'Save for later' button. What does this tell you?",
      "The design has a discoverability problem; change its placement or cues and test again",
      ["The users are wrong", "Remove all buttons", "Usability tests are not useful"], "If users miss it, the design must change."),
])
QS["s6"] = ("pmmetric", [
    Q("e", "DAU stands for...", "Daily active users", ["Data access units", "Daily app updates", "Direct ad users"], "Users active on a given day."),
    Q("e", "Churn rate is...", "The share of customers who stop using or paying in a period",
      ["The number of new sign-ups", "The speed of the app", "The share of users who pay"], "Lower churn means better retention."),
    Q("e", "In a funnel, the conversion rate between two steps is...", "Users who reached the next step divided by users at the current step",
      ["Total users divided by revenue", "Revenue divided by cost", "Downloads minus uninstalls"], "It shows where users drop."),
    Q("e", "Which tools track in-app events such as 'added to cart'?", "Mixpanel or Google Analytics 4", ["Tally", "Notepad", "Paint"],
      "Product analytics tools record events with properties."),
    Q("m", "DAU is 30,000 and MAU is 1,20,000. What is the stickiness (DAU / MAU)?", "25%", ["40%", "4%", "75%"],
      "30,000 / 1,20,000 = 25%: users come back about one day in four.", chk="F(30000, 120000) * 100"),
    Q("m", "2,000 users signed up in January and 700 of them were active in week 4. What is week-4 retention?", "35%", ["65%", "28.6%", "7%"],
      "700 / 2,000 = 35%.", chk="F(700, 2000) * 100"),
    Q("m", "Customer acquisition cost (CAC) is...", "Total sales and marketing spend divided by the number of new customers",
      ["Revenue per user", "The cost of one server", "The product's price"], "Compare CAC with lifetime value."),
    Q("m", "Sign-ups dropped 20% yesterday. What should you check first?", "Whether tracking or a release broke something, then split the drop by platform, channel and region",
      ["Blame the marketing team", "Wait a month", "Redesign the whole app"], "Rule out data problems, then find the segment."),
    Q("h", "A subscriber pays ₹300 a month, gross margin is 60% and average lifetime is 10 months. CAC is ₹600. What is the LTV : CAC ratio?",
      "3 : 1", ["5 : 1", "1.8 : 1", "0.33 : 1"], "LTV = 300 x 0.6 x 10 = ₹1,800; 1,800 / 600 = 3.", chk="F(300 * 60 * 10, 100 * 600)"),
    Q("h", "Monthly churn is 5%. You start with 10,000 paying users and add none. About how many remain after 2 months?", "9,025",
      ["9,000", "9,500", "9,975"], "10,000 x 0.95 x 0.95 = 9,025; churn compounds.", chk="F(10000) * F(95, 100) ** 2"),
])
QS["s7"] = ("pmexp", [
    Q("e", "What is an MVP?", "The smallest product that lets you learn whether users want it", ["The most valuable player", "The final full product", "A marketing video"],
      "Build to learn, then improve."),
    Q("e", "Which is a good hypothesis?", "'If we show delivery time on the menu, orders will rise 5% because users fear late food'",
      ["'Let's try stuff'", "'Users will love it'", "'The new design is better'"], "It has a change, an expected result and a reason."),
    Q("e", "A staged rollout means...", "Releasing to a small share of users first, then to more if metrics look healthy",
      ["Releasing to everyone at midnight", "Launching on a stage at an event", "Releasing only on iPhone"], "It limits damage if something breaks."),
    Q("e", "In an A/B test, the control group...", "Sees the current version", ["Sees the new version", "Is the testing team", "Gets a discount"],
      "Control is the baseline you compare against."),
    Q("m", "What is a guardrail metric in an experiment?", "A metric you watch to make sure you are not harming something important, such as cancellations or crashes",
      ["The main metric you want to improve", "A metric only for designers", "The test's budget"], "Wins that break something else are not wins."),
    Q("m", "A new feature's use jumps in week 1 and fades by week 4. What is this likely to be?", "A novelty effect",
      ["Seasonality ending", "A permanent win", "Certainly a tracking bug"], "People try new things once; look at sustained use."),
    Q("m", "Why decide the success metric before an experiment starts?", "To avoid picking whichever number looks good afterwards",
      ["Because tools need it to log in", "It is not needed", "To make the test longer"], "Pre-set metrics keep results honest."),
    Q("m", "50,000 users were active this month and 6,000 used the new 'reorder' button. What is the adoption rate?", "12%", ["8.3%", "6%", "1.2%"],
      "6,000 / 50,000 = 12%.", chk="F(6000, 50000) * 100"),
    Q("h", "An A/B test ran for 2 days and B looks 3% better on a small sample. What should you do?",
      "Keep it running to the planned sample size and duration (often full weeks) before deciding",
      ["Ship B now", "Stop and pick A", "Switch to a metric that shows a bigger win"], "Early results swing a lot; weekday patterns matter."),
    Q("h", "After launch, the main metric did not move. What is the best next step?",
      "Review data and user feedback in a post-launch review, decide to improve or remove it, and share the learnings",
      ["Declare success anyway", "Quietly forget about it", "Add five more features on top"], "Honest reviews make the next bet better."),
])
QS["s8"] = ("pmcomm", [
    Q("e", "Influence without authority means...", "Getting teams to act through clear goals, data and trust, not orders",
      ["Ordering engineers around", "Asking HR to force people", "Avoiding all disagreement"], "PMs rarely manage the people they work with."),
    Q("e", "A weekly product update should include...", "Progress against goals, what shipped, key metrics, risks and asks",
      ["Only good news", "Every chat message", "Personal opinions about teammates"], "Short, honest updates build trust."),
    Q("e", "Which is a product design interview question?", "'Design a product to help elderly people book doctor visits.'",
      ["'Reverse this linked list.'", "'What is 17 x 23?'", "'Write a SQL trigger.'"], "Design cases test user empathy and structure."),
    Q("e", "Why does India's Digital Personal Data Protection Act, 2023 matter to PMs?", "Products must collect and use personal data lawfully, with consent and care",
      ["It sets app store prices", "It controls UI colours", "It decides PM salaries"], "Privacy is part of product design."),
    Q("m", "A city has 25 lakh households; 40% order food online, 2 orders a week each. About how many orders a week?", "20 lakh",
      ["8 lakh", "2 crore", "50 lakh"], "25 lakh x 40% = 10 lakh households; x 2 = 20 lakh orders.", chk="F(2500000) * 40 / 100 * 2 / 100000"),
    Q("m", "Support tickets about refund delays doubled this week. What should the PM do?",
      "Read samples, size the issue, work with engineering on a fix and give support a clear script",
      ["Ask support to close tickets faster", "Ignore it as support's job", "Remove the refund option"], "Support data is user research."),
    Q("m", "An AI chatbot feature sometimes gives wrong answers. Which product choice lowers the risk?",
      "Show sources, allow easy hand-off to a human, and test on real questions before a wide release",
      ["Hide that it is AI", "Launch to all users at once", "Remove the feedback button"], "Design for errors when using AI."),
    Q("m", "Your engineering lead disagrees with your priority. What is the best approach?",
      "Listen to their reasons, share user and business data, and agree a decision or escalate together",
      ["Go over their head right away", "Drop the topic", "Tell the team to ignore the lead"], "Disagree openly, decide together."),
    Q("h", "In a product improvement case ('improve a train ticket booking app'), what should you do first?",
      "Clarify the goal and the user segment, then find their biggest pain points",
      ["List 20 features immediately", "Talk about the app's colours", "Suggest building a new train"], "Structure first: goal, user, pain, then ideas."),
    Q("h", "Leadership asks for a launch date you think is risky. What is the best response?",
      "Share the risks and options with trade-offs (scope, date, quality) and give a recommendation",
      ["Agree and hope", "Refuse without options", "Give a date without asking the team"], "Give choices, not just a no."),
])
QS["s9"] = ("pmproj", [
    Q("e", "What makes a product project convincing in an interview?", "User evidence, a clear decision you made, and what happened when real people used it",
      ["A long list of tools", "A nice logo", "A copied PRD template"], "Show judgement and learning, not decoration."),
    Q("m", "Which product project summary is strongest?", "Interviewed 8 kirana owners, built a Google Sheets MVP for UPI bill matching and got 25 weekly users in a month",
      ["Made a PRD", "Know Figma", "Interested in product"], "Specific, measured and real."),
    Q("e", "What should a product teardown avoid?", "Opinions with no user evidence or metrics",
      ["Clear user journeys", "Revenue model analysis", "Specific improvement ideas"], "Back each point with evidence."),
    Q("m", "How should you present your PRD project?", "User -> problem -> goal -> options -> choice -> metrics -> what you learned",
      ["Read the whole document aloud", "Show only the wireframes", "Talk only about tools"], "Walk through your reasoning."),
    Q("h", "Your MVP got only 5 users. How should you talk about it in an interview?", "Explain what you tested, what the low numbers taught you and what you would change",
      ["Hide the project", "Claim 5,000 users", "Blame the users"], "Learning from a weak result is a strong signal."),
])

TASKS = {
    "s1": ["Pick 3 Indian apps you use (payments, shopping, travel) and write for each: the user, the problem it solves, how it makes money and one thing you would change.",
           "Draw how one app works end to end for one action, such as placing an order (screen -> API -> database), and explain it to a non-tech friend."],
    "s2": ["Interview 5 people about how they pay household bills, write the notes and turn them into 3 insights and 3 opportunities.",
           "Run a usability test of a popular app with 3 people on one task (for example, booking a bus ticket), time each attempt and list where they got stuck."],
    "s3": ["Write a vision, 2 objectives and 3 key results each for a made-up app that helps students find part-time work in your city.",
           "List 10 feature ideas for that app, score them with RICE in a sheet and build a now-next-later roadmap from the result."],
    "s4": ["Write a 2-page PRD for 'split the bill with friends over UPI' in a food-delivery app: problem, goals, stories, edge cases, metrics and open questions.",
           "Ask an engineer friend to review your PRD, list every question they ask, and update the PRD so those questions are answered."],
    "s5": ["Wireframe the 'split the bill' flow in Figma (free plan), turn it into a clickable prototype and test it with 3 people.",
           "Review one app's sign-up flow against 5 usability heuristics and suggest 5 changes with before and after sketches."],
    "s6": ["Create made-up event data for 1,000 users (sign-up, first order, repeat order) and build a funnel and weekly retention cohorts in Excel or SQL.",
           "Write a one-page note on a made-up 15% fall in orders: how you would check the data, how you would slice the drop and what you found."],
    "s7": ["Write 3 hypotheses with metrics and guardrails for the 'split the bill' feature and design one A/B test: groups, split, duration and decision rule.",
           "Make a launch checklist (tracking, support FAQ, rollback plan, staged rollout, announcements) and a one-page post-launch review template."],
    "s8": ["Write a one-page weekly update for a made-up product (goals, shipped, metrics, risks, asks) and ask a friend which parts were unclear.",
           "Practise 3 product cases out loud (design, improve, metric drop) with the framework, record yourself and note where you jumped to solutions."],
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
