#!/usr/bin/env python3
"""Sales / Business Development Executive: writes the roadmap and quiz JSON.

python3 scripts/paths/sales-executive.py            write both files
python3 scripts/paths/sales-executive.py --verify   also re-check every number question with Python (exact fractions)
"""

import json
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


def Q(level, q, correct, wrong, why, chk=None):
    """chk: a Python expression (Fraction is F) whose value, as a string, must equal `correct`."""
    if q.endswith("..."):
        q = q[:-3] + "…"
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, chk=chk)


def rs(x):
    """Rupee amount as Indian-style text, e.g. 125000 -> '₹1,25,000'."""
    x = F(x)
    assert x.denominator == 1, x
    s = str(abs(int(x)))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return "₹" + s


def pct(x):
    x = F(x) * 100
    return f"{int(x)}%" if x.denominator == 1 else f"{float(x):.1f}%"


SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


ROLE = "sales-executive"
TITLE = "Sales / Business Development Executive"

HUBSPOT = web("HubSpot Academy (free sales courses)", "https://academy.hubspot.com/")
TRAILHEAD = web("Trailhead (free Salesforce learning)", "https://trailhead.salesforce.com/")

S = []
S.append(step(1, "Sales basics and the Indian market", "1-2 weeks",
    [("Core", ["What sales and business development do", "B2B vs B2C selling", "Field sales vs inside sales", "Selling products vs services",
               "The sales funnel and its stages", "Targets, incentives and pay", "Key terms: lead, prospect, deal, pipeline"]),
     ("Advanced", ["Industries that hire (FMCG, BFSI, real estate, SaaS, edtech)", "Channel sales: distributor, dealer, retailer", "Primary, secondary and tertiary sales",
                   "Sales career path to manager", "Ethics in selling"])],
    tips(["Pick one industry you like and learn how its customers buy.", "Talk to two people who sell for a living and ask how their day looks."],
         ["Thinking sales is only talking; most of it is listening and follow-up.", "Joining a role without asking how targets and incentives work."],
         ["Explaining how money flows from company to distributor to shop", "Knowing which metrics your future manager checks every morning"]),
    [HUBSPOT, TRAILHEAD, yt("HubSpot", "HubSpot"), yt("TED", "TED"), yt("Ankur Warikoo", "warikoo", "Hindi")],
    note="Sales jobs are open to almost every graduate. Your attitude, communication and follow-up matter more than your degree."))
S.append(step(2, "Communication and confidence", "2 weeks",
    [("Core", ["Clear spoken English and your local language", "Active listening", "Asking open questions", "Body language in meetings",
               "Phone etiquette", "Professional email and WhatsApp messages", "A 30-second elevator pitch"]),
     ("Advanced", ["Storytelling in sales", "Handling rejection", "Presenting to a group", "Building rapport with different people", "Video calls and voice notes"])],
    tips(["Record your pitch on your phone every day and listen back.", "Ask one more question than feels natural before you start pitching."],
         ["Talking over the client.", "Sending 'pls check' or 'any update??' messages."],
         ["Switching smoothly between English and the client's language", "Getting a quiet stakeholder to speak on a group call"]),
    [web("BBC Learning English (free)", "https://www.bbc.co.uk/learningenglish/"), yt("BBC Learning English", "bbclearningenglish"), yt("TED", "TED"),
     yt("Spoken English Guru", "SpokenEnglishGuru", "Hindi")]))
S.append(step(3, "Prospecting and lead generation", "2 weeks",
    [("Core", ["Ideal customer profile (ICP)", "Lead sources: referrals, walk-ins, events, online", "Cold calling basics", "LinkedIn prospecting",
               "Researching a company before you call", "Lead qualification with BANT", "Territory and beat planning"]),
     ("Advanced", ["Trade fairs and exhibitions", "Referral programmes", "Account mapping: who decides, who influences", "Working with IndiaMART and JustDial enquiries",
                   "A personal brand on LinkedIn"])],
    tips(["Spend 10 minutes researching before every first call.", "Keep a daily target of new prospects, not just calls."],
         ["Calling a list top to bottom without sorting by fit.", "Generic copy-paste LinkedIn messages."],
         ["Finding the real decision maker in a family-run business", "Turning one happy customer into three introductions"]),
    [web("LinkedIn Sales Navigator help", "https://www.linkedin.com/help/sales-navigator"), HUBSPOT, yt("HubSpot", "HubSpot"), yt("Grant Cardone", "GrantCardone")],
    milestone="Business Development Associate, Sales Trainee"))
S.append(step(4, "The sales conversation", "2 weeks",
    [("Core", ["Opening a meeting", "Needs discovery", "SPIN questions", "Features vs benefits", "Product demos", "Talking about price", "Trial close"]),
     ("Advanced", ["Consultative selling", "Solution selling for B2B", "Selling to many stakeholders", "Comparing with competitors fairly", "Value and payback in rupees"])],
    tips(["Let the client talk for most of the first meeting.", "Link every feature you show to a problem the client told you."],
         ["Pitching before you understand the need.", "Running down a competitor."],
         ["Showing a CFO the payback period in months", "A demo that uses the client's own data or example"]),
    [HUBSPOT, yt("HubSpot", "HubSpot"), yt("Grant Cardone", "GrantCardone"), yt("TED", "TED")]))
S.append(step(5, "Objections, negotiation and closing", "2 weeks",
    [("Core", ["Common objections: price, timing, trust", "The feel-felt-found method", "Discount discipline", "Negotiation basics", "Closing techniques",
               "Getting the order in writing", "A follow-up rhythm"]),
     ("Advanced", ["BATNA and your walk-away point", "Negotiating payment terms", "Upselling and cross-selling", "Dealing with procurement teams", "Win-loss review"])],
    tips(["Treat an objection as a question that needs an answer.", "Never give a discount without getting something back."],
         ["Dropping the price at the first 'too costly'.", "Starting delivery on a verbal yes with no PO."],
         ["Trading a smaller discount for advance payment", "Learning from every lost deal with a 5-minute review"]),
    [web("Successful Negotiation (University of Michigan, Coursera, free to audit)", "https://www.coursera.org/learn/negotiation-skills"), yt("TED", "TED"),
     yt("Grant Cardone", "GrantCardone"), HUBSPOT],
    milestone="Sales Executive, Business Development Executive"))
S.append(step(6, "CRM, numbers and reporting", "2 weeks",
    [("Core", ["CRM basics (Zoho, Salesforce, HubSpot)", "Logging calls, meetings and next steps", "Pipeline stages", "Target vs achievement",
               "Conversion rates", "Daily and weekly sales reports", "Excel for salespeople"]),
     ("Advanced", ["Weighted pipeline forecast", "Commission and incentive maths", "Sales dashboards", "Activity metrics vs outcome metrics", "Keeping CRM data clean"])],
    tips(["Update the CRM right after each call, not at night.", "Know your own conversion rates; they tell you where to improve."],
         ["Keeping deals only in your head or WhatsApp.", "Inflating pipeline stages to look busy."],
         ["Forecasting the month within 10%", "Spotting the funnel stage where your deals get stuck"]),
    [web("Zoho CRM", "https://www.zoho.com/crm/"), TRAILHEAD, HUBSPOT, yt("Leila Gharani", "LeilaGharani"), yt("Deepak EduWorld", "DeepakEduWorld", "Hindi")]))
S.append(step(7, "Pricing, billing and collections", "1-2 weeks",
    [("Core", ["Price lists and margins", "Discounts and trade schemes", "GST on invoices (CGST, SGST, IGST)", "Quotations and proforma invoices",
               "Purchase orders", "Credit terms and payment follow-up", "UPI, NEFT and cheque payments"]),
     ("Advanced", ["E-way bill and e-invoice basics", "Ageing of receivables", "Contract basics", "Government tenders and GeM basics", "Returns and credit notes"])],
    tips(["A sale is complete only when the money is in the bank.", "Agree payment terms before delivery, in writing."],
         ["Promising credit terms your company doesn't allow.", "Ignoring overdue payments to keep the client happy."],
         ["Collecting a 90-day overdue amount without losing the client", "Quoting a price that protects your margin after GST and freight"]),
    [web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/"), web("Government e-Marketplace (GeM)", "https://gem.gov.in/"),
     web("E-way bill system (GST)", "https://ewaybillgst.gov.in/"), yt("Commerce Gurukul", "CommerceGurukul", "Hindi")],
    note="You don't need to be an accountant, but you must read an invoice, know when GST applies and follow up on payments."))
S.append(step(8, "Account management and growth", "1-2 weeks",
    [("Core", ["Key account management", "Customer onboarding", "Building long relationships", "Handling complaints", "Repeat orders and renewals",
               "Referrals from happy customers", "Time management for salespeople"]),
     ("Advanced", ["Account growth plans", "Quarterly business reviews", "Leading a small sales team", "AI tools for sales research and drafts",
                   "Moving into partnerships and BD"])],
    tips(["Call key accounts when nothing is wrong, not only when you want an order.", "Plan tomorrow's visits before you leave work today."],
         ["Chasing new clients while old ones quietly leave.", "Pasting confidential client data into AI tools."],
         ["Growing an account by finding a second department that needs you", "Running a review meeting the client finds useful"]),
    [web("HubSpot Academy: customer service (free)", "https://academy.hubspot.com/courses/customer-service"), TRAILHEAD, yt("HubSpot", "HubSpot"), yt("TED", "TED")],
    milestone="Senior Sales Executive, Key Account Executive"))

PROJECTS = [
    {"id": "s9-pitch-video-and-deck", "title": "Pitch video and deck",
     "brief": "Pick a real kind of product (say a billing app for kirana shops), make a 6-slide deck and record a 3-minute pitch with a friend acting as the buyer."},
    {"id": "s9-prospect-list-and-outreach-plan", "title": "Prospect list and outreach plan",
     "brief": "Build a list of 50 target companies in one city from public sources, write an ICP, and a 3-step call, email and LinkedIn sequence for them."},
    {"id": "s9-crm-pipeline-tracker", "title": "CRM pipeline tracker",
     "brief": "Set up a free CRM (HubSpot or Zoho) or a Google Sheet with 30 made-up deals across stages, conversion rates and a weighted forecast."},
    {"id": "s9-objection-handling-role-plays", "title": "Objection handling role plays",
     "brief": "Record 5 short role plays (price, timing, trust, competitor, 'send details') and a second attempt after feedback."},
]
S.append({"n": 9, "title": "Projects", "time": "2-3 weeks", "milestone": "Sales / Business Development Executive (fresher)",
          "note": "A project ticks only when you add its file link and a video or recording link.", "demoLabel": "Video or recording link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Use made-up buyers or public company info only.", "Show improvement: first recording vs the later one."],
                       ["Real people's phone numbers in shared files.", "Long, scripted pitches with no questions."],
                       ["A friend from a real business acting as the buyer", "Numbers in every project: prospects, meetings, conversion"]),
          "resources": [HUBSPOT, web("Zoho CRM", "https://www.zoho.com/crm/")], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Research -> Connect -> Discover -> Present -> Handle objections -> Close -> Follow up",
          "groups": groups(10, [("Rounds", ["Self-introduction and why sales", "'Sell me this' role play", "Objection handling role play",
                                            "Targets and sales numbers questions", "Field and customer situation questions", "Explaining your own projects"])]),
          "tips": tips(["Ask the interviewer a question before you sell them the pen.", "Know your numbers: calls, meetings, conversions, targets you hit."],
                       ["Saying 'I can sell anything' with no example.", "Getting defensive in a role play."],
                       ["Turning a college fest sponsorship or part-time job into a sales story", "Asking how targets and incentives work at the end"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

LINE = "Find customers and close deals: communication, prospecting, the sales conversation, objections and negotiation, CRM and sales numbers, GST billing and collections, and account growth. 10 steps, {topics} topics, practice questions in every step."
MOTTO = "Listen first, solve the problem, then ask for the order."
LEVELS = [
    {"id": "fresher", "label": "Fresher", "who": "Any graduate (BBA, B.Com, BA, B.Tech) or student", "time": "3-4 months"},
    {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in sales, retail, telecalling or customer support", "time": "6-8 weeks", "quick": ["s1", "s2"]},
    {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already selling with monthly targets", "time": "4-5 weeks", "known": ["s1", "s2", "s3"]},
]
TIP = "Tip for freshers: also apply for Business Development Associate, Sales Trainee, Sales Officer (FMCG), Relationship Executive and Inside Sales roles. Ask how much of the pay is fixed and how incentives are paid."
FINISH = ["Speak and write to clients with confidence", "Find and qualify good prospects", "Run discovery and pitch on value",
          "Handle objections and negotiate without giving margin away", "Track your pipeline and numbers in a CRM", "Bill correctly, collect payments and grow accounts"]

QS = {}
QS["s1"] = ("salesbasics", [
    Q("easy", "A company sells office printers to hospitals and schools. What kind of selling is this?", "B2B selling", ["B2C selling", "Only online retail", "Export selling"], "Business to business: the buyers are organisations, not individual consumers."),
    Q("easy", "What is the difference between a lead and a qualified prospect?", "A prospect is checked for need, budget and authority; a lead is not", ["A lead has already placed an order, while a prospect is still only an enquiry", "There is no difference", "A prospect is always an old customer"], "Qualification turns a name into someone worth your time."),
    Q("easy", "In FMCG, what are the company's sales to its distributors called?", "Primary sales", ["Secondary sales", "Tertiary sales", "Counter sales"], "Primary is company to distributor, secondary is distributor to retailer, tertiary is retailer to consumer."),
    Q("medium", "An FMCG sales officer is told to grow secondary sales. What should they focus on?", "Helping distributors sell their stock to more retailers on the beat", ["Billing extra stock to the distributor at month end", "Running TV and radio ads so consumers ask shops for the brand by name", "Changing the company's price list"], "Secondary sales move stock from distributor to retailer."),
    Q("easy", "Which sales job is mostly done in person, visiting shops, offices or sites?", "Field sales", ["Inside sales", "Email marketing", "Chat support"], "Field sales means meeting customers where they are."),
    Q("medium", "Your monthly target is ₹6,00,000 and you have closed ₹4,50,000 by the 20th. What is your achievement so far?", "75%", ["25%", "45%", "133%"], "Achievement = closed / target = 4.5 / 6.", chk="pct(F(450000, 600000))"),
    Q("medium", "Your pay is ₹20,000 fixed plus 5% of sales above a ₹5,00,000 target. This month you sold ₹7,00,000. What do you earn?", "₹30,000", ["₹55,000", "₹20,000", "₹35,000"], "5% of the ₹2,00,000 above target is ₹10,000, plus the fixed ₹20,000.", chk="rs(20000 + F(5, 100) * (700000 - 500000))"),
    Q("easy", "Which is an ethical way to win a deal?", "Explaining honestly what the product can and can't do", ["Promising a feature that doesn't exist yet", "Saying a competitor is about to shut down", "Offering the buyer's staff a personal gift for the order"], "Trust brings repeat orders and referrals; false promises bring returns and complaints."),
    Q("hard", "At month end your manager says 'bill extra stock to distributors so we hit the primary target'. What is the main risk?", "Stock piles up with distributors, so next month's orders fall and returns rise", ["No real risk, because the stock is billed and paid for, so the target is genuinely met", "Retailers get stock faster", "GST is not charged on month-end bills"], "Pushing stock only moves the problem to next month and can hurt the distributor relationship."),
    Q("hard", "Why do many SaaS companies pay a higher incentive on annual prepaid deals than on monthly plans?", "Cash comes in upfront and the customer is less likely to leave mid-year", ["Annual deals need no onboarding", "GST is charged at a lower rate on annual software plans than on monthly ones", "Monthly customers can't be renewed"], "Prepaid annual deals improve cash flow and lock in revenue."),
])
QS["s2"] = ("salescomm", [
    Q("easy", "Which question is open?", "What problems do you face with your current supplier?", ["Are you happy with the price and delivery from your current supplier?", "Do you order every month?", "Is ₹50,000 your budget?"], "Open questions can't be answered with yes or no, so the client talks more."),
    Q("easy", "What does active listening mean in a sales meeting?", "Letting the client finish, then summarising what you heard", ["Waiting quietly for your turn and then giving your full prepared pitch", "Writing down only the prices", "Nodding while you check your phone"], "A summary shows you understood and catches mistakes early."),
    Q("easy", "Which WhatsApp follow-up after a meeting is best?", "Thanks for your time today, Mr Rao. The quote for 20 units is attached; I'll call Thursday at 11 am.", ["Dear sir, as discussed, please find attached the quotation. Kindly revert back at the earliest with your confirmation. Regards.", "Sir any update??", "Sent quotation. Revert asap."], "Polite, specific and with a clear next step."),
    Q("medium", "A good elevator pitch should…", "Say who you help, the problem you solve and one proof, in about 30 seconds", ["List every product feature and model so the client sees your full range at once", "Start with the price", "Last at least five minutes"], "Short and clear makes people ask for more."),
    Q("medium", "A shop owner in Coimbatore is more comfortable in Tamil and you speak some Tamil. What is best?", "Greet in Tamil, ask which language they prefer and keep key terms clear", ["Insist on English, since it sounds more professional and avoids any misunderstanding", "Speak fast to finish quickly", "Send only a brochure"], "People buy from people they feel comfortable with."),
    Q("easy", "Which body language helps in a first meeting?", "Steady eye contact, an open posture and a short, warm greeting", ["Arms crossed and leaning back", "Checking your phone often", "Sitting down before you're offered a seat, to show confidence from the start"], "Open, calm body language builds trust."),
    Q("medium", "After 15 rejections in a day you feel low. What is the best move?", "Review two or three calls for what to change, take a short break, carry on", ["Stop calling for the week", "Tell your manager the product is the problem and ask for a different lead list", "Call the same people again at once"], "Rejection is normal; learning from it is the skill."),
    Q("medium", "Which story works best in a sales meeting?", "A short example of a similar customer, their problem and the result in numbers", ["Your college life story", "The full history of your company, from its founders to every award it has won so far", "A joke about the competitor"], "Relevant proof is more persuasive than claims."),
    Q("hard", "A client says 'Your price seems high' and goes quiet. What is the best next step?", "Ask what they are comparing it with, then listen", ["Offer 10% off immediately", "Repeat all the features faster", "Say the price is fixed, so there's no point discussing it, and end the call"], "You can't answer a price objection until you know what it is based on."),
    Q("hard", "On a video call with four people from the client side, only one person speaks. What should you do?", "Ask the quiet people by name about their area, like finance or daily use", ["Keep talking to the person who speaks, since they are clearly the one who decides", "End the call early", "Share the deck and leave"], "Silent stakeholders often block deals later."),
])
QS["s3"] = ("prospect", [
    Q("easy", "What is an ideal customer profile (ICP)?", "A description of the companies most likely to buy, such as size, industry and city", ["A list of current invoices", "Your personal monthly sales target broken down by product, region and customer type", "The company price list"], "An ICP tells you who to spend time on."),
    Q("easy", "What does BANT stand for in lead qualification?", "Budget, Authority, Need, Timeline", ["Brand, Ads, Network, Target", "Buyer, Agent, Negotiation, Terms", "Budget, Approval, Numbers, Taxation"], "It checks whether a lead can and will buy soon."),
    Q("medium", "Before cold calling a manufacturing company in Pune, what should you do?", "Check their website, products, recent news and who handles purchase", ["Call the main line and ask for the owner; research only slows you down", "Email the full price list first", "Send a LinkedIn request with no note"], "A few minutes of research makes the first call relevant."),
    Q("easy", "What is beat planning in field sales?", "Planning which outlets to visit on which day, covering each regularly with less travel", ["Beating competitor prices", "Planning the yearly budget for travel, samples, schemes and promotions in your territory", "Choosing a call script"], "A beat is a fixed route of outlets visited on a set day."),
    Q("medium", "You get 100 enquiries from IndiaMART. What should you do first?", "Sort them by fit and recency, then call the freshest good-fit ones first", ["Call them in alphabetical order", "Send all of them a bulk SMS", "Wait a week to see who calls back on their own, then call only those people"], "Fresh enquiries convert far better than old ones."),
    Q("medium", "Which LinkedIn connection note to a plant head is best?", "Hi Meera, saw your plant added a second line in Chakan. We help cut machine downtime; can I share a case study?", ["Hi Meera, I am a sales executive from a leading company in India. Please call me to buy our product at the best price.", "Connect with me", "I am a sales executive, call me"], "Personal, relevant and low pressure."),
    Q("easy", "Which of these is a warm lead?", "A visitor who filled your website form asking for a demo", ["A random number from a phone directory that matches your target city and area", "A company you have never contacted", "A competitor's employee"], "They have already shown interest."),
    Q("medium", "When does asking for referrals work best?", "When you ask a happy customer for one or two specific names", ["When you ask every customer on day one, before they have even used the product", "When you ask strangers on social media", "When you ask competitors"], "Specific asks to satisfied customers get real introductions."),
    Q("hard", "Your Hyderabad territory has 120 shops. You plan to visit the top 30 every week and the other 90 once every two weeks. How many visits a week does this need?", "75", ["120", "60", "90"], "30 weekly plus 90 / 2 = 45 a week.", chk="30 + 90 // 2"),
    Q("hard", "A purchase manager likes your offer but says the MD signs every order above ₹2 lakh. Your deal is ₹5 lakh. What is best?", "Keep the manager as your champion and ask them to help you meet the MD", ["Go straight to the MD behind the manager's back, since the MD is the one who signs", "Cut the deal below ₹2 lakh by removing what they need", "Wait for the MD to call you"], "Work with your champion to reach the real decision maker."),
])
QS["s4"] = ("pitch", [
    Q("easy", "For an inverter battery sold to a shop owner, which line is a benefit, not a feature?", "Your shop keeps its lights and billing running during power cuts", ["It has a tubular plate", "It weighs 60 kg", "It is rated 150Ah, with a tall tubular plate and a 36-month warranty"], "A benefit says what the feature does for the customer."),
    Q("easy", "What does SPIN stand for?", "Situation, Problem, Implication, Need-payoff", ["Sell, Push, Insist, Negotiate", "Speak, Present, Inform, Note", "Situation, Problem, Implementation, Negotiation"], "SPIN is a set of question types for discovery."),
    Q("medium", "Which is an implication question?", "If deliveries keep coming late, how does that affect your production line?", ["How many machines do you run, and how many shifts does each line work daily?", "Who is your current supplier?", "Would you like a demo?"], "Implication questions make the cost of the problem clear."),
    Q("easy", "When should needs discovery happen?", "Before you present, so the pitch fits real needs", ["After the order is closed, so you can plan the next sale", "Never; the product speaks for itself", "Only by email"], "You can't recommend well without knowing the problem."),
    Q("medium", "What should a product demo focus on?", "The two or three features linked to the problems the client told you", ["Every menu and setting, so the client sees the full power of the product", "Reading the slides aloud", "Holding all questions till the end"], "A focused demo is remembered; a full tour is not."),
    Q("medium", "Which line is a trial close?", "Based on what you've seen, would this fix the billing delay?", ["Sign here now", "Our price goes up from tomorrow, so it's best to sign the order today", "Thank you for your time"], "A trial close checks interest without pressure."),
    Q("easy", "A client asks how you compare with a competitor. What is best?", "Compare fairly on what matters to them, without running the rival down", ["Say the competitor is a fraud", "Refuse to discuss it", "Say the competitor is shutting down soon, so the client should avoid any risk"], "Fair comparisons build trust."),
    Q("medium", "What is consultative selling?", "Acting like an adviser: understand the client's business and recommend what fits", ["Always recommending the costliest plan, since it has the most features and best support", "Reading a fixed script", "Winning only on discounts"], "Advisers get repeat business and referrals."),
    Q("hard", "A software deal involves the IT head, the finance head and the daily users. Finance asks only about cost. How should you present to finance?", "Show cost against savings in rupees, such as hours saved, and the payback period", ["Walk through the technical features again in more detail so finance sees the value", "Offer a discount at once", "Skip finance and talk to IT"], "Each stakeholder needs the value in their own terms."),
    Q("hard", "Your machine costs ₹3,00,000 more than a rival's but saves ₹15,000 a month in power. After how many months has the extra cost paid back?", "20", ["15", "30", "10"], "3,00,000 / 15,000 = 20 months.", chk="300000 // 15000"),
])
QS["s5"] = ("close", [
    Q("easy", "Which line follows the feel-felt-found method?", "I understand how you feel; others felt the same and found setup took a day", ["You are wrong about that", "Everyone buys it, so you should too", "Let me first tell you about our history and the big brands that already use us"], "It shows empathy, then gives proof."),
    Q("easy", "A client says 'Send me the details, I'll think about it.' What is the best reply?", "Sure. Which part do you want to think over: price, fit or timing?", ["Okay sir, no problem at all. Take your time and call me whenever you are ready.", "Offer 20% off at once", "Ask why they are wasting your time"], "It uncovers the real objection politely."),
    Q("medium", "What does discount discipline mean?", "Giving a discount only in return for something, like a bigger order or faster payment", ["Give a discount whenever asked", "Offering your biggest discount in the first meeting so the client sees you are serious", "Never mention discounts at all"], "Every discount should buy you something."),
    Q("medium", "In negotiation, what is BATNA?", "Your best alternative if this deal doesn't happen", ["The lowest price on the price list that you are allowed to offer", "The buyer's budget", "A type of contract"], "Knowing your BATNA tells you when to walk away."),
    Q("easy", "The client gives a verbal yes. What is the next step?", "Confirm it in writing: a PO or order form with quantity, price, delivery and terms", ["Celebrate and wait", "Start delivery right away so the client sees speed, and do the paperwork next month", "Tell the client to call when ready"], "Written confirmation avoids disputes later."),
    Q("medium", "A product's price is ₹50,000 and you give an 8% discount. What is the selling price?", "₹46,000", ["₹42,000", "₹49,600", "₹46,800"], "8% of 50,000 is 4,000.", chk="rs(50000 * (1 - F(8, 100)))"),
    Q("medium", "Which is a cross-sell?", "Offering an annual maintenance contract with the printer they bought", ["Moving them up to the bigger, faster printer model in the same product range", "Giving a discount on the same printer", "Selling them the same printer again"], "Cross-selling adds a related product; upselling moves them to a bigger one."),
    Q("easy", "What is a good follow-up rhythm after sending a proposal?", "Agree a date in the meeting, then follow up then with something useful", ["Call every day until they reply, so the client knows you really want the order", "Never follow up", "Wait until month end"], "Agreed follow-ups feel helpful, not pushy."),
    Q("hard", "An order of ₹1,00,000 has a ₹20,000 profit (20% margin). If you give 5% off the selling price, by how much does your profit fall?", "25%", ["5%", "20%", "15%"], "Profit drops from ₹20,000 to ₹15,000, a quarter of it.", chk="pct(F(20000 - 15000, 20000))"),
    Q("hard", "Procurement asks for 12% off and says a rival quoted lower. What is the best response?", "Ask what the rival quote includes, then trade a smaller discount for advance payment", ["Match the full 12% immediately so the rival doesn't win, and make it up on the next order", "Refuse and leave the meeting", "Say the rival sells fakes"], "Compare like with like and trade, don't give."),
])
QS["s6"] = ("crm", [
    Q("easy", "Why should you log every call and meeting in the CRM?", "So the team can see each client's history and next step, even when you're away", ["To make your daily call count look higher in the weekly review with your manager", "Because GST rules require it", "Only because managers like typing"], "The CRM is the team's memory."),
    Q("easy", "What is a sales pipeline?", "All open deals and the stage each one is at", ["A list of invoices that have been paid this month", "A list of competitors", "The marketing budget"], "It shows what may close and when."),
    Q("medium", "Last month you had 200 leads, 50 meetings and 10 orders. What is your lead-to-order conversion?", "5%", ["20%", "25%", "10%"], "10 / 200 = 5%.", chk="pct(F(10, 200))"),
    Q("medium", "Same month: 50 meetings and 10 orders. What is your meeting-to-order conversion?", "20%", ["5%", "50%", "10%"], "10 / 50 = 20%.", chk="pct(F(10, 50))"),
    Q("easy", "Which of these is an outcome metric, not an activity metric?", "Revenue closed", ["Calls made in the month", "Meetings held", "Emails sent"], "Activities are what you do; outcomes are the results."),
    Q("medium", "Deal A is ₹10,00,000 at 40% probability and Deal B is ₹4,00,000 at 75%. What is the total weighted pipeline?", "₹7,00,000", ["₹14,00,000", "₹5,75,000", "₹4,00,000"], "10,00,000 x 0.4 + 4,00,000 x 0.75 = 4,00,000 + 3,00,000.", chk="rs(1000000 * F(40, 100) + 400000 * F(75, 100))"),
    Q("easy", "Which Excel function adds up only the sales rows where the region is West?", "SUMIF", ["COUNT", "CONCAT", "TODAY"], "SUMIF adds values that meet one condition."),
    Q("medium", "What does keeping CRM data clean involve?", "Merging duplicates and updating the stage and next step after every interaction", ["Deleting every lost deal and old contact so that the CRM only shows current work", "Entering everything at month end", "Keeping notes only on WhatsApp"], "Clean data means trustworthy forecasts."),
    Q("hard", "Incentive: nothing below 80% of target, 1% of sales from 80% to 100%, and 2% of all sales above 100%. Target ₹10,00,000, sales ₹11,00,000. What is the incentive?", "₹22,000", ["₹2,000", "₹11,000", "₹20,000"], "Above 100%, so 2% of the full ₹11,00,000.", chk="rs(1100000 * F(2, 100))"),
    Q("hard", "One rep makes 60 calls a day but has the lowest conversion in the team. What should the manager check first?", "Call quality and lead fit: listen to recordings and check which leads they call", ["Ask for 100 calls a day", "Give them bigger discounts to offer, since their prospects are clearly price sensitive", "Remove them from the CRM"], "More activity won't fix a quality or targeting problem."),
])
QS["s7"] = ("billing", [
    Q("easy", "What is the difference between a quotation and a tax invoice?", "A quotation offers a price before the sale; a tax invoice bills the agreed sale", ["They are the same document", "A quotation includes payment proof, while an invoice only lists the products offered", "An invoice is sent before talking to the client"], "Quote first, invoice after the order."),
    Q("medium", "A product costs ₹10,000 before GST and is taxed at 18%. What is the invoice total?", "₹11,800", ["₹10,180", "₹8,200", "₹12,800"], "18% of 10,000 is 1,800.", chk="rs(10000 * F(118, 100))"),
    Q("medium", "You bill from Maharashtra to a buyer in Karnataka. Which GST applies?", "IGST", ["CGST and SGST", "No GST", "Only cess"], "Inter-state supplies carry IGST; within a state it is CGST plus SGST."),
    Q("easy", "What is a purchase order (PO)?", "The buyer's official document confirming what they'll buy, quantity, price and terms", ["Your company's price list", "A payment receipt", "A delivery challan from the transporter confirming that the goods were loaded and sent"], "A PO is the buyer's commitment."),
    Q("medium", "What do 'Net 30' credit terms mean?", "Payment is due within 30 days of the invoice date", ["A 30% discount", "Payment 30 days before delivery, as an advance against the order", "30 units minimum order"], "Track the due date from the invoice date."),
    Q("easy", "Which instant payment method do most small Indian businesses accept by QR code?", "UPI", ["Demand draft", "Cheque", "Money order"], "UPI moves money instantly between bank accounts."),
    Q("medium", "What is an e-way bill used for?", "Recording the movement of goods above a set value under GST", ["Paying salaries", "Booking train tickets for sales trips", "Filing the yearly income tax return for the company's sales team"], "It is generated on the GST e-way bill portal."),
    Q("medium", "An item costs you ₹800 and sells for ₹1,000. What is the margin on the selling price?", "20%", ["25%", "80%", "8%"], "Profit 200 / price 1,000.", chk="pct(F(200, 1000))"),
    Q("hard", "An invoice dated 1 August has Net 45 terms. On 30 September, how many days overdue is it?", "15", ["30", "60", "45"], "Due date is 15 September (1 Aug + 45 days), so 30 September is 15 days late.", chk="(__import__('datetime').date(2026, 9, 30) - (__import__('datetime').date(2026, 8, 1) + __import__('datetime').timedelta(days=45))).days"),
    Q("hard", "A customer returns 5 damaged units after you have invoiced them. Which document should your company issue?", "A credit note against the original invoice", ["A fresh quotation", "Delete the original invoice", "A debit note to the customer for the value of the returned units"], "A credit note reduces the amount the customer owes, with GST adjusted."),
])
QS["s8"] = ("account", [
    Q("easy", "What is a key account?", "A customer that brings a large or strategic share of revenue", ["Any customer who called this week", "A customer with an overdue payment who needs regular follow-up calls", "A new lead from a website"], "Key accounts need a plan, not just orders."),
    Q("easy", "What is the main goal of onboarding a new customer?", "Making sure first delivery, setup and training go smoothly", ["Asking for the next, bigger order on day one while they are still excited", "Sending the invoice only", "Handing them over and never calling again"], "A smooth start prevents early churn."),
    Q("medium", "A customer complains that delivery is late. What do you do first?", "Listen, apologise, check facts with the warehouse and give a firm new date", ["Blame the transporter", "Promise delivery by tomorrow straight away, without checking, to calm them down", "Ignore it until they call again"], "Facts and a firm commitment rebuild trust."),
    Q("medium", "What does a quarterly business review with a client cover?", "Results so far, problems, plans for next quarter and any new needs", ["Only a new price list", "Your personal targets", "Mainly complaints about the client's late payments and how to fix them"], "It shows the value you brought and finds growth."),
    Q("easy", "A customer's annual contract renews in 60 days. What should you do?", "Start the renewal talk now with a review of their usage and results", ["Wait for them to remind you", "Send the renewal invoice early without talking, so it gets processed on time", "Offer a big discount without being asked"], "Early renewal talks avoid last-minute surprises."),
    Q("medium", "What does the 80/20 rule suggest for account management?", "A few accounts often bring most of the revenue, so plan time around them", ["Spend 80% of your time chasing new leads and only 20% on existing accounts", "Give 20% discount to all", "Visit each account 80 times a year"], "Time should follow value."),
    Q("easy", "Which habit helps a field salesperson manage time?", "Planning tomorrow's visits today and grouping nearby clients", ["Deciding which clients to visit each morning, based on who answers the phone", "Visiting clients in random order", "Spending the morning on social media"], "Good routes mean more meetings a day."),
    Q("medium", "An account bought ₹12 lakh last year and ₹9 lakh this year. By what percentage did it fall?", "25%", ["30%", "3%", "33%"], "The ₹3 lakh drop is a quarter of ₹12 lakh.", chk="pct(F(12 - 9, 12))"),
    Q("hard", "Your main contact at your biggest account joins a competitor company. What is the best move?", "Build ties with the new buyer and others there, and keep in touch with the old contact", ["Wait and hope the new buyer calls", "Offer a big discount at once", "Complain to the client's senior management that their new buyer is ignoring your company"], "Relying on one person is risky; spread relationships."),
    Q("hard", "You lead four new reps and one has missed target for three months. What is the best first step?", "Check their numbers stage by stage, join them on visits and agree a coaching plan", ["Raise their target for next quarter so the extra pressure pushes them to perform better", "Take away their best accounts", "Wait another quarter"], "Find where the funnel breaks, then coach that stage."),
])
QS["s9"] = ("salesproj", [
    Q("easy", "What makes a sales practice project convincing in an interview?", "A researched prospect list, recorded pitches and a tracked pipeline with numbers", ["A list of the sales books you have read, with a short summary of each one's main idea", "Certificates only", "A slide that says you are confident"], "Show the work and the numbers."),
    Q("medium", "Which sales project line is strongest?", "Listed 50 Pune manufacturers, ran 3-step outreach, booked 6 mock meetings and tracked them in a CRM", ["Did a detailed sales project on many different companies and learned a lot about selling to customers", "Good at convincing people", "Know CRM"], "Specific, measured and easy to ask about."),
    Q("easy", "What data should your shared project files contain?", "Public company information and made-up contacts only", ["Real customers' phone numbers", "A previous employer's client list", "Numbers copied from a WhatsApp group of local shop owners, to look realistic"], "Never share real personal or company data."),
    Q("medium", "The interviewer says 'Sell me this pen.' How should you start?", "Ask a few questions about how they use pens and what matters to them", ["List the pen's features one by one, starting with the smooth ink and the steel body", "Quote a price at once", "Say it's the best pen in the world"], "Discovery first, even in a role play."),
    Q("hard", "The interviewer says your recorded pitch sounds scripted. What is the best answer?", "Agree, explain what you changed after feedback and play the later version", ["Say the interviewer is wrong", "Explain that all good pitches are scripted, so sounding scripted shows preparation", "Offer to delete the recording"], "Owning feedback and showing improvement is exactly what managers want."),
])

TASKS = {
    "s1": ["Interview two salespeople (any industry) for 15 minutes each about their day, targets and incentives, and write one page on what you learned.",
           "Draw the path of one FMCG product from factory to your home (company, distributor, retailer, you) and mark where primary, secondary and tertiary sales happen."],
    "s2": ["Record a 30-second elevator pitch for a product you choose every day for a week and note one improvement each day.",
           "Write 5 follow-up messages (WhatsApp and email) for different meeting outcomes and have a friend rate them for clarity and tone."],
    "s3": ["Write an ICP for a product you choose and build a list of 30 matching companies in one city from public sources, with a reason for each.",
           "Write a cold-call opener, a LinkedIn note and a follow-up email for your top 5 prospects, each mentioning something specific about them."],
    "s4": ["Write 10 discovery questions using SPIN (at least 2 of each type) for a product you choose.",
           "Do a 5-minute mock demo with a friend: discover first, then show only 3 features that match what they said; record it and review."],
    "s5": ["Write answers to the 8 most common objections for your product using feel-felt-found or a question back.",
           "Role-play a price negotiation with a friend acting as procurement; trade every concession for something and note what you gave and got."],
    "s6": ["Set up a free HubSpot or Zoho CRM (or a Google Sheet) with 20 made-up deals, stages, probabilities, next steps and a weighted forecast.",
           "Build a one-page weekly sales report in Excel: target vs achievement, conversion rates by stage and top 5 deals to close."],
    "s7": ["Make a quotation, a proforma invoice and a tax invoice for a made-up order, with GST worked out correctly for an intra-state and an inter-state buyer.",
           "Build a receivables ageing sheet (0-30, 31-60, 61-90, 90+ days) for 15 made-up invoices and write a polite payment reminder for each bucket."],
    "s8": ["Write an account plan for a made-up key customer: contacts, what they buy, problems, growth ideas and a 90-day action list.",
           "Plan a week of field visits for 25 clients in your city on a map, grouped by area, and work out the travel saved against a random order."],
}


def build_road():
    topics = sum(len(g["topics"]) for s in S for g in s["groups"])
    road = {"id": ROLE, "title": TITLE, "line": LINE.format(topics=topics), "motto": MOTTO, "levels": LEVELS,
            "freshersTip": TIP, "practice": {"questions": 10, "minutes": 10, "ready": True}, "finish": FINISH, "steps": S}
    return road, topics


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
            items.append({"id": f"{key}-{i + 1}", "level": x["level"], "q": x["q"], "code": "", "options": opts, "answer": slot, "why": x["why"]})
        out["steps"][sid] = {"key": key, "questions": items, "tasks": TASKS.get(sid, [])}
    return out


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            if x["chk"]:
                got = str(eval(x["chk"]))  # noqa: S307 - our own constant expressions
                ok = got == x["correct"]
                bad += not ok
                print(f"{'OK ' if ok else 'BAD'} {key}-{i + 1}: got {got!r} want {x['correct']!r}")
    return bad


if __name__ == "__main__":
    road, topics = build_road()
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(build_quiz(), indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", topics)
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
