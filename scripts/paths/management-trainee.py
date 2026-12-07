#!/usr/bin/env python3
"""Management Trainee: writes the roadmap and quiz JSON.

python3 scripts/paths/management-trainee.py            write both files
python3 scripts/paths/management-trainee.py --verify   also check every number question by running it
"""

import json
import re
import sqlite3
import sys
from datetime import date, timedelta
from fractions import Fraction as F
from pathlib import Path

ROLE = "management-trainee"
TITLE = "Management Trainee"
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
WHARTON = web("Wharton Business Foundations (Coursera, free to audit)", "https://www.coursera.org/specializations/wharton-business-foundations")
NPTEL = web("NPTEL (free IIT and IIM courses; search management)", "https://nptel.ac.in/")

S = []
S.append(step(1, "How a business works", "2 weeks",
    [("Core", ["Company structure and functions", "How a company makes money", "Revenue, cost and profit", "The value chain", "Customers and competitors",
               "Indian business landscape: FMCG, BFSI, retail, manufacturing", "Reading business news"]),
     ("Advanced", ["Business models", "Unit economics basics", "Annual reports: what to read first", "Porter's five forces",
                   "Corporate structure: board, CXOs, business units"])],
    tips(["Read one business story a day and ask: how does this company make money?", "Pick 3 companies in your target industry and follow their results."],
         ["Memorising frameworks without applying them to real companies.", "Judging a business only by its brand or ads."],
         ["Explaining a listed company's business in 2 minutes", "Spotting why revenue grew but profit fell"]),
    [WHARTON, NPTEL, yt("Think School", "ThinkSchool"), yt("Ankur Warikoo", "warikoo", "Hindi")],
    note="MT programmes rotate you across sales, operations, finance and HR. Knowing how the whole business fits together is your edge."))
S.append(step(2, "Communication and professional skills", "2 weeks",
    [("Core", ["Business email writing", "Presentations", "Meeting etiquette", "Listening and questioning", "Writing a one-page summary", "Workplace etiquette",
               "Managing your manager"]),
     ("Advanced", ["Storytelling with numbers", "Giving and receiving feedback", "Negotiation basics", "Working across languages and hierarchy in India",
                   "Building a network inside the company"])],
    tips(["Put the main point in the first two lines of every email.", "Practise presentations out loud, timed, at least twice."],
         ["Long emails that hide the ask.", "Agreeing in meetings and complaining later."],
         ["A one-page note a senior reads and acts on", "Handling a tough question in a review calmly"]),
    [web("Microsoft Office training (free)", "https://support.microsoft.com/en-us/training"), yt("TED", "TED"), yt("BBC Learning English", "bbclearningenglish"),
     yt("Ankur Warikoo", "warikoo", "Hindi")]))
S.append(step(3, "Business numbers: finance and Excel", "3 weeks",
    [("Core", ["P&L basics", "Balance sheet basics", "Cash flow basics", "Gross margin and EBITDA", "Break-even analysis", "Budgets and variance",
               "Excel: SUMIFS, lookups and pivots"]),
     ("Advanced", ["Working capital", "ROI and payback", "GST basics for business decisions", "Pricing and discount maths", "Financial ratios"])],
    tips(["Learn to read a P&L the way a manager does: revenue, margin, costs, profit.", "Check every percentage: always ask 'percent of what?'"],
         ["Confusing profit with cash.", "Quoting margins without saying gross or net."],
         ["A break-even sheet that settles a pricing debate", "Explaining working capital with a kirana shop example"]),
    [XL, WHARTON, yt("CA Rachana Ranade", "CARachanaRanade", "Hindi"), yt("Leila Gharani", "LeilaGharani")],
    milestone="Graduate Trainee, Business Trainee"))
S.append(step(4, "Sales and marketing rotation", "2-3 weeks",
    [("Core", ["The sales funnel", "Distribution in India: distributor, wholesaler, retailer", "Trade marketing and schemes", "Market visits and beat plans",
               "Marketing mix (4Ps)", "Customer segments", "Sales targets and incentives"]),
     ("Advanced", ["Key account management", "Digital and quick-commerce channels", "Market share and numeric distribution", "Brand basics", "Tracking competitors"])],
    tips(["Spend days in the market with salespeople; listen to retailers.", "Write down every retailer complaint; patterns become projects."],
         ["Promising schemes or margins you are not allowed to give.", "Judging the market only from head office reports."],
         ["Finding a distribution gap from a 2-day market visit", "A scheme idea backed by retailer feedback and numbers"]),
    [web("HubSpot Academy (free courses)", "https://academy.hubspot.com/"),
     web("Google Digital Garage: Fundamentals of Digital Marketing", "https://learndigital.withgoogle.com/digitalgarage/course/digital-marketing"),
     yt("Think School", "ThinkSchool"), yt("Digital Deepak", "DigitalDeepak", "Hindi")],
    milestone="Sales Trainee, Area Sales Officer trainee"))
S.append(step(5, "Operations and supply chain rotation", "2 weeks",
    [("Core", ["Procurement basics", "Production and capacity", "Inventory and stock-outs", "Logistics and distribution", "Quality basics", "Lean and 5S",
               "Safety at work"]),
     ("Advanced", ["Process mapping", "Cost reduction projects", "Vendor management", "Plant and warehouse KPIs", "Root cause analysis"])],
    tips(["Walk the shop floor or warehouse at the start of every day of the rotation.", "Measure a process before suggesting a fix."],
         ["Suggesting changes before understanding why things are done that way.", "Ignoring safety rules on the floor."],
         ["A small cost-saving idea with a rupee number", "Earning the trust of supervisors in your first week"]),
    [web("Wharton: Introduction to Operations Management (Coursera, free to audit)", "https://www.coursera.org/learn/wharton-operations"),
     web("ASQ quality resources (lean, PDCA, root cause)", "https://asq.org/quality-resources"), yt("Gemba Academy", "GembaAcademy")]))
S.append(step(6, "HR and people rotation", "2 weeks",
    [("Core", ["Hiring process", "Onboarding", "Performance management", "Employee engagement", "Compensation basics: CTC and in-hand pay",
               "HR policies and compliance awareness", "Attrition"]),
     ("Advanced", ["Training and development", "Labour codes awareness", "Diversity and inclusion", "HR analytics basics", "Handling grievances"])],
    tips(["Learn from official sources and your HR team; do not guess on law.", "Treat every employee record as confidential."],
         ["Giving legal opinions to employees.", "Discussing one employee's issue with others."],
         ["An onboarding plan that cuts early exits", "An attrition analysis that finds the real reason"]),
    [web("Ministry of Labour and Employment", "https://labour.gov.in/"), web("Microsoft Office training (free)", "https://support.microsoft.com/en-us/training"),
     yt("Labour Law Advisor", "LabourLawAdvisor", "Hindi")]))
S.append(step(7, "Problem solving and projects", "2-3 weeks",
    [("Core", ["Structured problem solving", "Issue trees and MECE", "Hypothesis-driven work", "Collecting and analysing data", "Root cause vs symptom",
               "Recommendations with numbers", "Planning your MT project"]),
     ("Advanced", ["Frameworks: SWOT, 4Cs and 80/20", "Guesstimates", "Presenting to senior leaders", "Getting stakeholder buy-in", "Measuring impact after the project"])],
    tips(["Write your answer first as a hypothesis, then test it with data.", "Agree the project goal and success measure with your mentor in week 1."],
         ["Collecting data with no question in mind.", "Final decks with 40 slides and no clear recommendation."],
         ["An issue tree that makes a messy problem simple", "A recommendation that gets implemented"]),
    [WHARTON, NPTEL, XL, yt("Think School", "ThinkSchool")],
    milestone="Management Trainee"))
S.append(step(8, "Leadership and career growth", "2 weeks",
    [("Core", ["Leading without authority", "Leading a small team", "Time and priority management", "Decision making", "Ownership and accountability",
               "Ethics and integrity at work", "Building relationships across teams"]),
     ("Advanced", ["Managing conflict", "Change management", "Personal development plan", "Mentors and sponsors", "From MT to your first manager role"])],
    tips(["Ask for feedback at the end of every rotation, in writing if you can.", "Keep a weekly log of what you did, learned and delivered."],
         ["Bending rules to hit a target.", "Treating rotations as sightseeing instead of real work."],
         ["Being asked back by a team after your rotation", "A development plan your manager signs off"]),
    [web("Microsoft Office training (free)", "https://support.microsoft.com/en-us/training"), yt("TED", "TED"), yt("Think School", "ThinkSchool"),
     yt("Ankur Warikoo", "warikoo", "Hindi")],
    milestone="Management Trainee, Assistant Manager"))

PROJECTS = [
    {"id": "s9-business-teardown-of-an-indian-company", "title": "Business teardown of an Indian company",
     "brief": "Read a listed Indian company's annual report and explain how it makes money, its segments, margins, growth and 3 key risks."},
    {"id": "s9-market-visit-and-distribution-study", "title": "Market visit and distribution study",
     "brief": "Visit 15 or more shops in your area, record which brands of one category are stocked, prices and schemes, work out numeric distribution and recommend actions."},
    {"id": "s9-cost-or-process-improvement-project", "title": "Cost or process improvement project",
     "brief": "Pick a real process (hostel mess, college office, a family shop), measure it, find the root cause and propose a fix with savings in rupees or time."},
    {"id": "s9-mt-style-final-presentation", "title": "MT-style final presentation",
     "brief": "A 10-slide recommendation deck on a business problem: situation, analysis, options with numbers, recommendation, impact and next steps."},
]
S.append({"n": 9, "title": "Projects", "time": "3-4 weeks", "milestone": "Management Trainee (campus or off-campus)",
          "note": "A project ticks only when you add its document link and a short video or slides link.", "demoLabel": "Video or slides link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Do real field work: shops, people, processes. It shows in interviews.", "Put a rupee number on every recommendation."],
                       ["Desk-only projects copied from the internet.", "Sharing people's personal details from field work."],
                       ["A 3-minute video presenting your recommendation", "Photos and notes from your market visits"]),
          "resources": [WHARTON, XL], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "2 weeks",
          "framework": "Situation -> Problem -> Analysis -> Options -> Recommendation -> Impact -> Next steps",
          "groups": groups(10, [("Rounds", ["Aptitude and online test", "Group discussion", "Case study or guesstimate", "Functional interview: sales, operations, HR or finance",
                                            "HR and leadership round", "Explaining your own projects"])]),
          "tips": tips(["Prepare 5 leadership stories (STAR) from college, internships or work.", "Know the company's business, brands and latest results before the interview."],
                       ["Generic answers like 'I am a team player' with no example.", "Saying you want any function; show a reasoned preference."],
                       ["Linking your project to the company's real problems", "A sharp question for the panel about the MT programme"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Learn how a company works by working across teams: business basics, communication, finance and Excel, sales, operations and HR rotations, problem solving and leadership. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Learn every part of the business, own every task you get.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "MBA, BBA, B.Com or engineering graduate", "time": "4-5 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in sales, operations or another function", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Moving into a leadership track", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: MT programmes in FMCG, banks, retail, manufacturing and large groups hire mostly through campus drives, with a few off-campus drives each year. Also apply for Graduate Trainee, Sales Trainee, Operations Trainee and Business Development Associate roles.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Explain how a company makes money and where it spends", "Write and present clearly to senior managers", "Read a P&L and do break-even and margin maths",
               "Work in sales, operations and HR rotations with confidence", "Solve business problems with issue trees and data", "Lead small teams and projects with integrity"],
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
QS["s1"] = ("mtbiz", [
    Q("e", "Profit is...", "Revenue minus costs", ["Revenue plus costs", "Costs minus revenue", "Revenue times costs"], "What is left after paying all costs."),
    Q("e", "Which department mainly finds and keeps customers?", "Sales and marketing", ["Finance", "Legal", "IT support"], "They own demand and customer relationships."),
    Q("e", "FMCG stands for...", "Fast-moving consumer goods", ["Fixed manufacturing cost goods", "Foreign market commercial goods", "Fresh meat and cold goods"],
      "Soaps, biscuits and tea are FMCG products."),
    Q("e", "A value chain shows...", "The activities a company does to create and deliver value, from sourcing to after-sales",
      ["The share price chart", "The office floor plan", "Employee salary grades"], "It shows where value and cost are added."),
    Q("m", "A company sells 10,000 units at ₹50 each. Variable cost is ₹30 a unit and fixed costs are ₹1,20,000. What is the profit?", "₹80,000",
      ["₹2,00,000", "₹3,80,000", "₹1,20,000"], "Contribution 10,000 x ₹20 = ₹2,00,000, minus ₹1,20,000 fixed.", chk="10000 * (50 - 30) - 120000"),
    Q("m", "In Porter's five forces, many small suppliers that are easy to replace means...", "Low supplier power",
      ["High supplier power", "High threat of substitutes", "High rivalry"], "Easy switching weakens suppliers."),
    Q("m", "In an annual report, where should you look first to see how the business performed?", "The management discussion and analysis and the financial highlights",
      ["The cover photo", "The auditor's office address", "The list of shareholder names"], "They summarise performance and outlook."),
    Q("m", "A company's revenue grew 20% but profit fell. What should you check first?", "Whether costs rose faster than revenue, for example raw material or discounts",
      ["Whether revenue was counted twice", "Nothing; profit always falls when revenue grows", "Whether taxes stopped"], "Margins can shrink while sales grow."),
    Q("h", "An online order brings ₹400 revenue. Product cost is ₹260, delivery ₹70, payment fees ₹8 and packaging ₹12. What is the contribution per order?", "₹50",
      ["₹140", "₹70", "₹62"], "400 - 260 - 70 - 8 - 12 = ₹50.", chk="400 - 260 - 70 - 8 - 12"),
    Q("h", "A business group has five units. Why might it sell one that is profitable?", "It may not fit the group's strategy, and the money could earn more in a core business",
      ["Profitable units are always sold", "To have more employees", "Because profit is not allowed"], "Strategy decides where capital goes."),
])
QS["s2"] = ("mtcomm", [
    Q("e", "How should a good business email start?", "With a clear subject and the main point or request in the first lines",
      ["With a long story", "With no subject", "With only an attachment"], "Busy readers decide from the top lines."),
    Q("e", "In a presentation to seniors, each slide should...", "Make one point, stated in its title",
      ["Carry 300 words", "Have 6 charts", "Use 5 different fonts"], "One slide, one message."),
    Q("e", "In a meeting with your rotation head, what does active listening look like?", "Paying full attention, asking questions and summarising what you heard",
      ["Waiting for your turn to speak", "Typing while others talk", "Agreeing with everything"], "It shows respect and avoids mistakes."),
    Q("e", "'Managing your manager' means...", "Understanding their priorities, updating them early and making their decisions easier",
      ["Avoiding them", "Telling them only good news", "Doing their work secretly"], "It builds trust and gets you support."),
    Q("m", "Your rotation head says your report was too long. What is the best response?", "Thank them, ask what a good version looks like, and send a shorter one",
      ["Defend every page", "Ignore it", "Complain to HR"], "Feedback is a gift in an MT programme."),
    Q("m", "Which opening suits a one-page summary for a busy regional manager?",
      "'Recommendation: add 2 distributors in Nashik; this can raise sales by about ₹40 lakh a year. Details below.'",
      ["'This report has been prepared after a lot of hard work...'", "'As you know, the company was founded in...'", "'Please see the attached 40 slides.'"],
      "Answer first, details after."),
    Q("m", "In a group discussion, what earns the most credit?", "Adding new points with facts, building on others and helping the group summarise",
      ["Speaking the most and loudest", "Interrupting everyone", "Staying silent to avoid mistakes"], "Quality and teamwork beat volume."),
    Q("m", "A peer's data errors delayed your joint report. How should you give feedback?",
      "In private, describe the specific issue and its impact, and agree on a checking step together",
      ["Point it out in the team meeting", "Send an angry email to the boss", "Say nothing and redo it"], "Specific, private and forward-looking."),
    Q("h", "A plant manager with 20 years' experience disagrees with your data-based suggestion. What is the best approach?",
      "Listen to their reasons, check whether the data missed something, and run a small trial together",
      ["Insist that data is always right", "Drop the idea at once", "Escalate to the CEO"], "Experience and data together beat either alone."),
    Q("h", "In a negotiation with a distributor, which is your BATNA?", "Your best option if no deal is reached, such as another distributor ready to sign",
      ["The first price you quote", "The distributor's office address", "A discount scheme"], "A strong BATNA gives you room to negotiate."),
])
QS["s3"] = ("mtfin", [
    Q("e", "What does a P&L (profit and loss statement) show?", "Revenue, costs and profit over a period",
      ["What the company owns on one date", "Only cash in the bank", "Employee details"], "It covers a period, such as a quarter or year."),
    Q("e", "A balance sheet shows...", "Assets, liabilities and equity on a given date", ["Sales for the year only", "The marketing plan", "The org chart"],
      "It is a snapshot on one date."),
    Q("e", "Gross margin is...", "Revenue minus cost of goods sold, as a percentage of revenue", ["Net profit after tax", "Total assets", "Cash in hand"],
      "It shows how much each sale earns before overheads."),
    Q("e", "Budget variance is...", "The difference between budgeted and actual numbers", ["The tax rate", "The share price", "The CEO's bonus"],
      "Big variances need explanations."),
    Q("m", "Price is ₹200, variable cost is ₹120 and fixed costs are ₹4,00,000 a month. How many units a month are needed to break even?", "5,000",
      ["2,000", "3,333", "20,000"], "Contribution ₹80 a unit; 4,00,000 / 80 = 5,000.", chk="F(400000, 200 - 120)"),
    Q("m", "Revenue is ₹50 crore and cost of goods sold is ₹30 crore. What is the gross margin?", "40%", ["60%", "66.7%", "20%"],
      "(50 - 30) / 50 = 40%.", chk="F(50 - 30, 50) * 100"),
    Q("m", "Why can a profitable company still run out of cash?", "Customers pay late while suppliers and salaries must be paid on time",
      ["Profit always equals cash", "Cash is not needed", "Banks hold all the profit"], "Profit is not cash; timing matters."),
    Q("m", "A product's MRP is ₹100, including 18% GST. What is the price before GST, to the nearest paisa?", "₹84.75", ["₹82.00", "₹118.00", "₹81.25"],
      "100 / 1.18 = ₹84.75. Do not just subtract 18%.", chk="F(100) / F(118, 100)"),
    Q("h", "Inventory ₹6 crore, receivables ₹4 crore, cash ₹1 crore, payables ₹5 crore and short-term loans ₹2 crore. What is the working capital (current assets - current liabilities)?",
      "₹4 crore", ["₹11 crore", "₹7 crore", "₹18 crore"], "(6 + 4 + 1) - (5 + 2) = ₹4 crore.", chk="(6 + 4 + 1) - (5 + 2)"),
    Q("h", "A scheme offers 'buy 3, get 1 free' on a ₹60 pack. What is the effective discount?", "25%", ["33.3%", "20%", "15%"],
      "You pay for 3 and get 4: 1 / 4 = 25% off.", chk="F(1, 4) * 100"),
])
QS["s4"] = ("mtsales", [
    Q("e", "Which list gives the 4Ps of the marketing mix?", "Product, price, place and promotion",
      ["Plan, people, profit and process", "Price, payment, purchase and packing", "Product, plant, profit and power"], "The classic marketing mix."),
    Q("e", "A beat plan is...", "A fixed route and schedule of shops a salesperson visits", ["A music playlist", "A gym routine", "A production plan"],
      "Beat plans make coverage regular and measurable."),
    Q("e", "In Indian FMCG distribution, who usually supplies small kirana shops directly?", "Distributors (and wholesalers)",
      ["The factory's HR team", "The bank", "The advertising agency"], "Distributors carry stock and serve retailers on a beat."),
    Q("e", "A trade scheme is...", "An offer for retailers or distributors, such as extra margin or free goods on a target",
      ["A government tax", "A train timetable", "A salary deduction"], "Schemes push stock into the trade."),
    Q("m", "Your brand is stocked in 360 of 1,200 shops in a town. What is its numeric distribution?", "30%", ["3.3%", "70%", "36%"],
      "360 / 1,200 = 30%.", chk="F(360, 1200) * 100"),
    Q("m", "A salesperson's monthly target is ₹6,00,000 and achievement is ₹5,10,000. What is the achievement percentage?", "85%",
      ["15%", "117.6%", "90%"], "5,10,000 / 6,00,000 = 85%.", chk="F(510000, 600000) * 100"),
    Q("m", "On a market visit, a retailer says a competitor gives 2% more margin. What should an MT do?",
      "Note the details, check with other retailers and share it with the area manager with a suggestion",
      ["Promise 3% more margin on the spot", "Ignore it", "Argue with the retailer"], "Gather facts and escalate with a view."),
    Q("m", "Key account management is mostly about...", "Building long-term plans with a few large customers, such as modern trade chains",
      ["Managing passwords", "Opening bank accounts", "Selling to every small shop"], "Big accounts need dedicated plans."),
    Q("h", "The category grew from ₹40 crore to ₹50 crore in a state. Your brand grew from ₹6 crore to ₹7.5 crore. Did your market share go up?",
      "No, it stayed at 15%", ["Yes, from 15% to 18.75%", "Yes, by 25%", "No, it fell to 12%"], "6 / 40 = 15% and 7.5 / 50 = 15%.", chk="F(75, 500) * 100"),
    Q("h", "Quick-commerce apps are growing fast in metros. What should a brand MT look at first?",
      "Which SKUs sell there, availability by dark store, price parity with other channels and margins",
      ["Stop selling to kirana shops", "Ignore it as a fad", "List every SKU there without data"], "Channel decisions need SKU-level data."),
])
QS["s5"] = ("mtops", [
    Q("e", "A plant's capacity is...", "The maximum output it can produce in a given time",
      ["The number of chairs in the canteen", "The plant's land area", "The number of managers"], "Capacity sets how much you can sell."),
    Q("e", "A stock-out in retail means...", "The product is not on the shelf when a customer wants it", ["Too much stock", "A stock market crash", "Stock moved to another shop"],
      "Every stock-out is a lost sale."),
    Q("e", "Why do plants insist on safety rules and PPE?", "To prevent injuries; safety comes before output",
      ["Only to pass audits", "To slow work down", "Because of the uniform colour"], "No target is worth an injury."),
    Q("e", "5S is mainly about...", "Keeping the workplace organised, clean and standardised", ["Five sales targets", "Five suppliers", "Five shifts"],
      "Order makes problems visible."),
    Q("m", "A line makes 120 units an hour and runs 2 shifts of 8 hours, 25 days a month. What is the monthly capacity?", "48,000 units",
      ["24,000 units", "4,800 units", "3,000 units"], "120 x 16 x 25 = 48,000.", chk="120 * 16 * 25"),
    Q("m", "Capacity is 48,000 units a month and actual output is 36,000. What is the utilisation?", "75%", ["25%", "133%", "80%"],
      "36,000 / 48,000 = 75%.", chk="F(36000, 48000) * 100"),
    Q("m", "An idea saves ₹2 per unit on 30,000 units a month. What is the yearly saving?", "₹7,20,000", ["₹60,000", "₹72,000", "₹3,60,000"],
      "2 x 30,000 x 12 = ₹7,20,000.", chk="2 * 30000 * 12"),
    Q("m", "Your MT project is to cut packing material waste. What is the right first step?", "Measure current waste by line and reason over a few days",
      ["Buy new machines", "Tell workers to be careful", "Change the supplier immediately"], "Measure before you fix."),
    Q("h", "Rejections rose from 2% to 5% after a new raw material supplier started. What is the best approach?",
      "Check rejections by batch and supplier, test samples, and work with purchase and quality before deciding",
      ["Blame the operators", "Switch back without data", "Ignore it because 5% is small"], "Confirm the cause with data."),
    Q("h", "Which is the best KPI pair to judge a warehouse that serves retail stores?", "OTIF to stores, plus stock accuracy",
      ["Number of forklifts", "Office size", "Total electricity bill alone"], "Measure what stores experience."),
])
QS["s6"] = ("mthr", [
    Q("e", "CTC stands for...", "Cost to company", ["Cash to credit", "Company tax charge", "Current training cost"], "The total yearly cost of an employee."),
    Q("e", "Onboarding means...", "Helping new joiners settle in: documents, tools, training and introductions",
      ["Boarding a flight", "Firing employees", "The annual appraisal"], "Good onboarding reduces early exits."),
    Q("e", "Attrition is...", "The rate at which employees leave the company", ["The number of new hires", "Training hours", "Salary hikes"],
      "High attrition is costly."),
    Q("e", "A grievance is...", "A formal complaint by an employee about work or treatment", ["A bonus", "A promotion letter", "A training session"],
      "Grievances need a fair, documented process."),
    Q("m", "Why is monthly in-hand salary lower than CTC / 12?", "Deductions such as employee PF, professional tax and income tax (TDS), and some CTC parts are not paid monthly",
      ["HR keeps part of it", "In-hand is always higher", "CTC is paid only once a year"], "CTC includes items like employer PF and annual bonuses."),
    Q("m", "A team of 200 people had 30 leavers this year. What is the annual attrition, measured on 200?", "15%", ["30%", "6.7%", "1.5%"],
      "30 / 200 = 15%.", chk="F(30, 200) * 100"),
    Q("m", "Exit interviews show many people leave within 6 months. What should HR look at first?",
      "Hiring fit and onboarding: what new joiners were promised versus what they found",
      ["Senior leaders' bonuses", "The office paint colour", "Nothing; it is normal"], "Early exits usually point to hiring or onboarding."),
    Q("m", "India's labour codes replaced many older labour laws. What should an MT in HR do?",
      "Learn the basics from official sources and follow the company's HR and legal team on how they apply",
      ["Ignore them", "Give employees legal advice on their own", "Guess the rules"], "Compliance questions go to the experts."),
    Q("h", "An employee reports harassment by a senior. What should an MT in HR do?",
      "Take it seriously, follow the company's formal process (for sexual harassment, the Internal Committee under the POSH Act) and keep it confidential",
      ["Ask them to sort it out personally", "Share the details with the team", "Wait to see if it happens again"], "Use the formal, confidential process."),
    Q("h", "An engagement survey shows 70% of the sales team are unclear about incentives. What is the best action?",
      "Explain the scheme with simple examples, share a monthly incentive tracker and survey again after a quarter",
      ["Cut the incentive", "Ignore the survey", "Change targets every week"], "Clarity drives motivation."),
])
QS["s7"] = ("mtcase", [
    Q("e", "MECE in problem solving means...", "Mutually exclusive and collectively exhaustive: no overlaps and no gaps",
      ["Make every case easy", "Minimum effort, complete everything", "Measure each cost every day"], "Clean splits make analysis reliable."),
    Q("e", "An issue tree helps you...", "Break a big problem into smaller questions you can answer", ["Plant trees at the office", "Draw an org chart", "Write code"],
      "Each branch becomes a piece of analysis."),
    Q("e", "In a business project, a hypothesis is...", "A likely answer you test with data", ["A final fact", "A rumour", "The CEO's order"],
      "Hypotheses focus your data collection."),
    Q("e", "'Sales fell because the main distributor stopped ordering after payment disputes.' What is the root cause?", "The payment disputes",
      ["Sales fell", "The distributor exists", "The month"], "Fix the cause, not the symptom."),
    Q("m", "Profit fell. Which first split is MECE?", "Revenue and costs", ["Marketing and the North region", "Delhi and online", "Prices and the CEO"],
      "Profit = revenue - costs, with no overlap or gap."),
    Q("m", "A town has 5 lakh people, 4 people per household, and 60% of households buy one 250 g pack of packaged tea a month. How many packs a month?", "75,000",
      ["3,00,000", "1,25,000", "30,000"], "5,00,000 / 4 = 1,25,000 households; 60% = 75,000.", chk="F(500000, 4) * 60 / 100"),
    Q("m", "Of 400 customers, 80 give 78% of revenue. What should you do?", "Prioritise service and retention for those 80, while serving the rest efficiently",
      ["Drop the other 320 at once", "Treat all customers the same", "Ignore the analysis"], "The 80/20 rule guides focus, not abandonment."),
    Q("m", "What should your MT project recommendation include?", "The problem, analysis, options with numbers, your recommendation, impact and next steps",
      ["Only the data tables", "Only your opinion", "A list of meetings you attended"], "Leaders need a decision-ready story."),
    Q("h", "Option A costs ₹10 lakh and adds ₹4 lakh profit a year. Option B costs ₹6 lakh and adds ₹3 lakh a year. Which pays back faster?",
      "B (2 years vs 2.5 years)", ["A (2.5 years vs 2 years)", "Both pay back in 2 years", "A, because it earns more"], "A = 10 / 4 = 2.5 years; B = 6 / 3 = 2 years.",
      chk="F(6, 3)"),
    Q("h", "Leadership asks for your final recommendation in 2 minutes. How should you start?", "With the answer and its impact, then 2 or 3 reasons and what you need from them",
      ["With how you collected data", "With a history of the company", "With all the problems you faced"], "Lead with the answer."),
])
QS["s8"] = ("mtlead", [
    Q("e", "Ownership at work means...", "Taking responsibility for results, including problems, until they are solved",
      ["Owning company shares", "Doing only assigned tasks", "Blaming others when things fail"], "Owners finish things."),
    Q("e", "A personal development plan lists...", "Skills you want to build, how you will build them and by when",
      ["Your holiday plans", "Your salary history", "The company's budget"], "It turns growth into a plan."),
    Q("e", "Which is the ethical choice?", "Reporting a vendor who offers you a personal gift to approve their bill",
      ["Accepting the gift quietly", "Approving the bill faster because of the gift", "Asking for a bigger gift"], "Integrity is non-negotiable."),
    Q("e", "A mentor is...", "An experienced person who guides your growth", ["Your direct report", "A software tool", "A customer"],
      "Most MT programmes assign one."),
    Q("m", "You have a report due today for your boss, a new idea you like and a pile of emails. What comes first?", "The report due today",
      ["The new idea", "The emails", "Whatever is easiest"], "Urgent and important comes first."),
    Q("m", "You lead 4 sales trainees and one has missed targets for 2 months. What is the best step?",
      "Meet them one-on-one, find the cause and agree a plan with weekly check-ins",
      ["Warn them in public", "Ignore it", "Take over their accounts without telling them"], "Coach first, privately."),
    Q("m", "A new app replaces paper orders for 300 salespeople. What helps adoption most?",
      "Explain why, train in small groups, pick champions in each area and track usage weekly",
      ["Send one email and stop paper orders the next day", "Force it without training", "Let each person decide"], "Change needs a reason, skills and follow-up."),
    Q("m", "A peer takes credit for your analysis in a meeting. What is the best response?",
      "Talk to them privately and, from now on, share your work with your manager in writing",
      ["Confront them loudly in the meeting", "Stop sharing work with anyone", "Complain to everyone"], "Stay professional and protect your work."),
    Q("h", "Your area manager asks you to record sales as done before the customer confirms, to meet the month-end target. What do you do?",
      "Politely decline, explain the risk and suggest other ways to close genuine orders",
      ["Do it this once", "Do it and tell no one", "Ask a colleague to enter it instead"], "False records are never acceptable."),
    Q("h", "After your rotations, you are placed in a function you did not prefer. What is the best approach?",
      "Discuss your interests openly, understand why you were placed there, and agree the skills and timeline for a future move",
      ["Quit the same day", "Accept and complain to everyone", "Refuse to join"], "Be open, patient and plan the move."),
])
QS["s9"] = ("mtproj", [
    Q("e", "What makes an MT project stand out in an interview?", "A real business question, field or data work, and a recommendation with rupee impact",
      ["A long theory report", "Only photos from market visits", "A case copied from a book"], "Real work and clear impact."),
    Q("m", "Which line about a management trainee project is strongest?",
      "Visited 40 kirana shops in Indore, found the brand in 35% of them and proposed a scheme that could add about 60 outlets in a quarter",
      ["Did a market survey", "Worked on sales", "Learned about FMCG"], "Specific numbers show real field work."),
    Q("e", "Field data you collect from shops should be...", "Recorded honestly with dates and places, and shared without retailers' personal details",
      ["Made up to look better", "Posted online with retailers' phone numbers", "Collected only from friends"], "Honest data, protected privacy."),
    Q("m", "How should you explain your final project?", "Situation -> problem -> analysis -> options -> recommendation -> impact -> next steps",
      ["Read the slides word by word", "Talk only about the company's history", "Show only the conclusion with no numbers"], "A clear structure wins panels."),
    Q("h", "The panel challenges a number in your project. What is the best response?", "Explain the source and assumption, admit any limits and say how you would check it",
      ["Insist it is correct without reason", "Say you do not remember", "Change the number on the spot"], "Calm, honest defence builds trust."),
])

TASKS = {
    "s1": ["Pick one listed Indian company, read its latest annual report highlights and write one page: what it sells, to whom, how it makes money and its 3 biggest risks.",
           "Draw the value chain of a dairy or biscuit company from farmer or supplier to the shop shelf and mark where costs are highest."],
    "s2": ["Write a one-page summary email for a made-up regional manager recommending one change in your area, with the number that supports it.",
           "Make a 5-slide presentation on a business topic, present it to friends in 5 minutes and ask for 2 strengths and 2 improvements."],
    "s3": ["Take a listed company's P&L for two years and calculate revenue growth, gross margin and EBITDA margin; write 3 lines on what changed.",
           "Build a break-even sheet for a small cafe in your city (price, variable cost, rent, salaries) and find the cups per day needed to break even."],
    "s4": ["Visit 15 shops near you, check which brands of one category (biscuits, shampoo, tea) are present, note prices and schemes, and work out numeric distribution for each brand.",
           "Spend a day with a salesperson or interview one, and write their beat plan, targets, problems and 3 ideas to help them."],
    "s5": ["Visit a small manufacturing unit, bakery or printing press (or watch a factory tour video), draw the process and list 3 wastes you saw.",
           "Pick one process at college or home (laundry, canteen, library returns), measure it for a week and suggest one change with savings in time or rupees."],
    "s6": ["Make a 30-60-90 day onboarding plan for a new sales trainee: documents, tools, training, a buddy and check-ins.",
           "Using made-up data for 100 employees, calculate attrition by department and tenure, and write 3 likely reasons and actions."],
    "s7": ["Take a business problem (a local restaurant's falling weekday sales), build an issue tree, list hypotheses and the data you would collect for each.",
           "Solve 5 guesstimates on paper with clear assumptions (for example, daily UPI payments at a mall food court), then sanity-check each answer."],
    "s8": ["Write a personal development plan for your first year as an MT: 3 skills, how you will build each, and how you will measure progress.",
           "Write about one time you led a group (a fest, a club, a project) using Situation-Task-Action-Result, and what you would do differently now."],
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
