#!/usr/bin/env python3
"""Inside Sales Executive: writes the roadmap and quiz JSON.

python3 scripts/paths/inside-sales-executive.py            write both files
python3 scripts/paths/inside-sales-executive.py --verify   also re-check every number question with Python (exact fractions)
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


ROLE = "inside-sales-executive"
TITLE = "Inside Sales Executive"

HUBSPOT = web("HubSpot Academy (free sales courses)", "https://academy.hubspot.com/")
TRAILHEAD = web("Trailhead (free Salesforce learning)", "https://trailhead.salesforce.com/")
NAV = web("LinkedIn Sales Navigator help", "https://www.linkedin.com/help/sales-navigator")

S = []
S.append(step(1, "Inside sales basics", "1 week",
    [("Core", ["What inside sales, SDR, BDR and telesales roles do", "Inbound vs outbound leads", "The inside sales funnel", "Industries that hire: SaaS, edtech, fintech, insurance",
               "Targets and incentives", "A day of calls, emails and demos", "Key numbers: dials, connects, meetings, sales"]),
     ("Advanced", ["Handing over from SDR to account executive", "Inside sales vs field sales", "Selling to US and UK clients from India", "Career path: SDR to AE to manager",
                   "Sales ethics and mis-selling"])],
    tips(["Ask in interviews how leads come in and how incentives are paid.", "Watch or listen to real sales calls on YouTube and note how the good ones open."],
         ["Thinking inside sales is only reading a script.", "Joining a team where incentives depend on mis-selling."],
         ["Explaining the SDR and AE split in a SaaS team", "Knowing which numbers your manager reviews every morning"]),
    [HUBSPOT, TRAILHEAD, yt("HubSpot", "HubSpot"), yt("Ankur Warikoo", "warikoo", "Hindi")],
    note="Inside sales jobs are open to most graduates and pay well with incentives. Clear speech, follow-up discipline and a thick skin matter most."))
S.append(step(2, "Phone and voice skills", "2 weeks",
    [("Core", ["Clear voice, pace and tone", "Call openings that earn 30 seconds", "Active listening on calls", "Asking questions on the phone", "Handling gatekeepers",
               "Voicemail and callback scripts", "Ending every call with a next step"]),
     ("Advanced", ["Calling in English, Hindi and regional languages", "Clarity on international calls", "Building rapport by voice", "Managing call stress",
                   "Reviewing your own call recordings"])],
    tips(["Stand up and smile while calling; it changes how you sound.", "Listen to two of your own calls every day."],
         ["Rushing through a memorised script.", "Ending calls with 'okay, I'll call you sometime'."],
         ["Getting past a receptionist politely", "Turning an angry 'who gave you my number?' into a calm, respectful close"]),
    [web("BBC Learning English (free)", "https://www.bbc.co.uk/learningenglish/"), yt("BBC Learning English", "bbclearningenglish"),
     yt("Spoken English Guru", "SpokenEnglishGuru", "Hindi"), yt("Call Centre Helper", "CallCentreHelper")]))
S.append(step(3, "Prospecting and outreach", "2 weeks",
    [("Core", ["ICP and buyer personas", "Building lead lists", "Cold calling", "Cold email writing", "LinkedIn outreach", "Multi-touch cadences", "Personalisation at scale"]),
     ("Advanced", ["Trigger events: funding, hiring, expansion", "Intent data basics", "Email deliverability basics", "Video messages in outreach", "A/B testing subject lines and openers"])],
    tips(["Mix calls, emails and LinkedIn in one planned cadence.", "Spend two minutes finding one real reason to contact each person."],
         ["Thousands of identical emails from a new domain.", "Pitching hard in a LinkedIn connection note."],
         ["Timing outreach to a prospect's funding or hiring news", "A cold email that gets a reply in one line"]),
    [NAV, HUBSPOT, web("Email sender guidelines (Gmail Help)", "https://support.google.com/mail/answer/81126"), yt("HubSpot", "HubSpot")],
    milestone="Sales Development Representative (SDR), Telesales Executive"))
S.append(step(4, "Qualification and discovery", "2 weeks",
    [("Core", ["BANT", "Discovery questions", "Pain, impact and urgency", "Finding the decision maker", "Qualifying out quickly", "Taking notes during calls",
               "Booking the next meeting on the call"]),
     ("Advanced", ["MEDDIC basics", "Multi-threading in an account", "Discovery for SaaS vs edtech", "Handling 'just browsing' leads", "Qualification scorecards"])],
    tips(["Ask why now: urgency tells you more than interest.", "Send the calendar invite before you hang up."],
         ["Booking meetings with people who can't buy.", "Pitching before you know the problem."],
         ["Getting the economic buyer into the second call", "Saying no to a bad-fit lead politely"]),
    [HUBSPOT, TRAILHEAD, yt("HubSpot", "HubSpot"), yt("TED", "TED")]))
S.append(step(5, "Demos, objections and closing over video", "2 weeks",
    [("Core", ["Running a video demo on Zoom, Meet or Teams", "Screen-sharing tips", "Tailoring the demo to pain points", "Common phone objections", "Pricing and plan conversations",
               "Closing on a call", "Sending proposals and payment links"]),
     ("Advanced", ["Turning free trials into paid plans", "'I need to ask my boss or family'", "Honest urgency", "EMI and financing offers", "Upgrades and renewals"])],
    tips(["Recap the prospect's problems in the first minute of every demo.", "Use only official payment links and confirm details before sending."],
         ["Showing every feature in a 45-minute tour.", "Fake deadlines to rush a decision."],
         ["A 15-minute demo that ends with a booked next step", "Converting a trial user by helping them get a first result"]),
    [web("Zoom support", "https://support.zoom.com/"), web("Google Meet help", "https://support.google.com/meet/"), HUBSPOT, yt("HubSpot", "HubSpot")],
    milestone="Inside Sales Executive, Admissions Counsellor, Inside Sales Representative"))
S.append(step(6, "CRM, dialers and sales tools", "1-2 weeks",
    [("Core", ["CRM basics: Salesforce, HubSpot, Zoho, LeadSquared", "Logging activities and call dispositions", "Lead stages and statuses", "Auto-dialers and click-to-call",
               "Email sequence tools", "Calendar booking links", "WhatsApp Business for follow-ups"]),
     ("Advanced", ["Call recording and conversation intelligence", "Sales engagement platforms", "LinkedIn Sales Navigator", "CRM reports and dashboards",
                   "AI assistants for call notes"])],
    tips(["Log every call with a disposition and next step before you dial the next one.", "Use a booking link to stop back-and-forth on meeting times."],
         ["Overdue callbacks piling up in the CRM.", "Messaging people on WhatsApp who never agreed to it."],
         ["A CRM view that shows your day's priority calls", "Using call recordings to coach yourself weekly"]),
    [web("Zoho CRM", "https://www.zoho.com/crm/"), TRAILHEAD, web("LeadSquared", "https://www.leadsquared.com/"), NAV, yt("Salesforce", "salesforce")]))
S.append(step(7, "Metrics, targets and compliance", "1-2 weeks",
    [("Core", ["Daily activity targets", "Connect rate and conversion rate", "Talk time and call quality", "Pipeline and forecast", "Speed to lead", "Incentive maths",
               "Weekly reviews with your manager"]),
     ("Advanced", ["SaaS numbers: MRR, ARR, churn", "Show rate for booked meetings", "Call quality audits and scoring", "DND, consent and telemarketing rules (TRAI)",
                   "Data privacy basics (DPDP Act)"])],
    tips(["Work backwards from your target to daily dials.", "Respect DND and opt-outs every single time."],
         ["Chasing call counts while conversions fall.", "Promotional calls from a personal mobile number."],
         ["Raising your connect rate by changing call times", "Explaining your funnel numbers in a weekly review"]),
    [web("TRAI (Telecom Regulatory Authority of India)", "https://trai.gov.in/"), HUBSPOT, web("Excel help and learning (Microsoft, free)", "https://support.microsoft.com/en-us/excel"),
     yt("Leila Gharani", "LeilaGharani")],
    note="In India, telemarketing is regulated: respect DND preferences, use registered numbers for promotional calls, and handle personal data with consent."))
S.append(step(8, "Growing in inside sales", "1-2 weeks",
    [("Core", ["Time blocking your day", "Handling rejection and staying motivated", "Learning from top performers", "Deep product knowledge", "Follow-up emails that get replies",
               "Working with marketing on lead quality", "Working with account executives"]),
     ("Advanced", ["Selling to US and UK prospects", "Account-based selling", "Coaching new SDRs", "Moving to AE or team lead", "Your professional brand on LinkedIn"])],
    tips(["Block your best calling hours and protect them.", "Copy one habit from the top performer on your team each month."],
         ["Measuring your day only by closed deals.", "Ignoring feedback from your call reviews."],
         ["Closing small deals yourself on the way to an AE role", "Coaching a new joiner through their first week"]),
    [HUBSPOT, NAV, yt("TED", "TED"), yt("Ankur Warikoo", "warikoo", "Hindi")],
    milestone="Senior Inside Sales Executive, Account Executive, Team Lead"))

PROJECTS = [
    {"id": "s9-mock-cold-call-recordings", "title": "Mock cold call recordings",
     "brief": "Record 10 mock cold calls with friends acting as prospects for a made-up SaaS or edtech product, and score each on a 10-point call checklist."},
    {"id": "s9-outbound-cadence", "title": "Outbound cadence",
     "brief": "Build a 2-week cadence for 30 target companies: call script, 3 emails, 2 LinkedIn messages and a voicemail, personalised for 5 of them."},
    {"id": "s9-crm-setup-and-dashboard", "title": "CRM setup and dashboard",
     "brief": "Set up a free HubSpot or Zoho CRM with stages, call dispositions and 40 made-up leads, and a dashboard of dials, connects, meetings and conversion."},
    {"id": "s9-video-demo-recording", "title": "Video demo recording",
     "brief": "Record a 15-minute mock video demo over Zoom or Meet: discovery recap, a tailored demo, two objections and a booked next step."},
]
S.append({"n": 9, "title": "Projects", "time": "2-3 weeks", "milestone": "Inside Sales Executive (fresher)",
          "note": "A project ticks only when you add its file link and a recording or video link.", "demoLabel": "Recording or video link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Use made-up prospects or friends playing them; never real customers' calls.", "Show progress: first call vs tenth call scores."],
                       ["Real phone numbers or emails in shared files.", "Scripted calls with no questions."],
                       ["A friend from a real business playing a tough prospect", "Numbers on every project: dials, connects, meetings"]),
          "resources": [HUBSPOT, web("Zoho CRM", "https://www.zoho.com/crm/")], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Research -> Open -> Discover -> Qualify -> Pitch -> Handle objections -> Book next step",
          "groups": groups(10, [("Rounds", ["Self-introduction and why inside sales", "Cold call role play", "Discovery and qualification questions",
                                            "Objection handling role play", "Metrics and CRM questions", "Explaining your own projects"])]),
          "tips": tips(["In a cold call role play, always ask for a specific next step.", "Know your numbers from practice: connect rate, meetings booked."],
                       ["Talking non-stop in role plays.", "Saying you're fine with any target without asking how it works."],
                       ["Handling a 'not interested' in the first five seconds", "Asking how the team splits SDR and AE work"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

LINE = "Sell over phone, email and video calls: voice skills, prospecting and cadences, qualification, video demos and objections, CRM and dialers, metrics and telemarketing rules, and growing into an AE role. 10 steps, {topics} topics, practice questions in every step."
MOTTO = "Every call ends with a next step."
LEVELS = [
    {"id": "fresher", "label": "Fresher", "who": "Any graduate or student with clear spoken English or Hindi", "time": "2-3 months"},
    {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in telecalling, BPO, retail or field sales", "time": "5-6 weeks", "quick": ["s1", "s2"]},
    {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already an SDR or inside sales rep", "time": "3-4 weeks", "known": ["s1", "s2", "s3"]},
]
TIP = "Tip for freshers: also apply for SDR, BDR, Telesales Executive, Admissions Counsellor and Inside Sales Associate roles in SaaS, edtech and fintech. Ask how much pay is fixed, how incentives work and whether the shift is Indian or international."
FINISH = ["Speak clearly and confidently on calls", "Prospect with calls, emails and LinkedIn in one cadence", "Qualify leads and run sharp discovery",
          "Demo over video and handle objections", "Use CRM and dialers with clean data", "Hit targets while following DND and data rules"]

QS = {}
QS["s1"] = ("isbasics", [
    Q("easy", "What is the main job of an SDR (sales development representative)?", "Finding and qualifying prospects and booking meetings for AEs", ["Delivering products to customers and collecting signatures on delivery notes", "Writing the company's code", "Handling payroll"], "SDRs fill the pipeline; AEs usually close."),
    Q("easy", "Which of these is an inbound lead?", "Someone who downloaded your e-book and asked for a callback", ["A company you found on LinkedIn and called", "A name from a bought list of HR managers in your city", "A competitor's customer you cold-emailed"], "Inbound leads come to you first."),
    Q("easy", "Which tools does an inside sales rep use most?", "Phone, email, video calls and a CRM", ["A car, product samples and a printed brochure kit", "A printing press", "A forklift"], "Inside sales is done remotely."),
    Q("medium", "Why can an inside sales rep usually handle more conversations a day than a field rep?", "No travel time, so more of the day goes into calls", ["Their customers never say no", "They don't need deep product knowledge, since demos are done by others", "They work fewer hours"], "Remote selling scales conversations."),
    Q("medium", "Which of these is mis-selling?", "Telling a parent a course guarantees a top rank", ["Explaining the batch timings", "Sharing honest past results with proof and the names of toppers", "Telling them the fee and refund policy"], "False promises lead to refunds, complaints and lost trust."),
    Q("easy", "In inside sales, what is a 'connect'?", "A call where you actually spoke to the right person", ["Any number you dialled, whether or not someone answered", "An email you sent", "A missed call"], "Dials are attempts; connects are conversations."),
    Q("medium", "You made 120 dials and had 30 connects. What is your connect rate?", "25%", ["30%", "4%", "40%"], "30 / 120 = 25%.", chk="pct(F(30, 120))"),
    Q("easy", "What should an SDR do before handing a meeting to an account executive?", "Record needs, budget, decision makers and timeline in the CRM", ["Nothing, because the AE will ask all the same questions again in the meeting anyway", "Send only the phone number", "Cancel if the AE is busy"], "A good handover saves the prospect from repeating themselves."),
    Q("hard", "You're joining a US SaaS company's SDR team in Bengaluru on a night shift. What should you prepare?", "US business norms, time zones, date formats and clear English", ["Only Hindi scripts", "Indian holidays only", "Nothing special, since calling US prospects works exactly the same as calling local ones"], "Small cultural details make calls smoother."),
    Q("hard", "Your incentive pays per meeting booked, whatever its quality. What is the risk?", "Booking unqualified meetings that waste AEs' time and hurt your name", ["No risk at all, since more meetings always mean more deals for the team in the end", "You will earn too little", "Prospects will thank you"], "Quality meetings build trust with AEs and managers."),
])
QS["s2"] = ("voice", [
    Q("easy", "Which cold call opening is best?", "Hi Rahul, Neha from Acme. You recently hired 10 sales reps; can I take 30 seconds to say why I called?", ["Hello sir, how are you, are you free to talk, I'm calling from Acme, we are a leading company in India", "Is this Rahul? I have an offer", "Sir, just two minutes, please don't cut"], "Name, a relevant reason and a small, respectful ask."),
    Q("easy", "Why do trainers say to smile while you talk on the phone?", "It makes your voice sound warmer and friendlier", ["The customer can see you", "It makes calls shorter", "It is a TRAI rule for every telemarketing call"], "Tone carries through the phone."),
    Q("medium", "A receptionist asks, 'What is this regarding?' What is best?", "Be brief and honest: 'It's about how your team handles X; who looks after that?'", ["Say it's a personal matter for the manager, so the receptionist puts you straight through", "Pretend you know the boss", "Hang up"], "Honesty and clarity get you routed to the right person."),
    Q("medium", "What makes a good voicemail?", "Short: your name, one relevant reason, your number, and that you'll email", ["A full three-minute product pitch, so they have all the details before calling back", "No name or number", "Asking them to call any time without a reason"], "Make it easy to call back."),
    Q("easy", "How should you end a sales call?", "Agree a clear next step with a date and time, then confirm it", ["Say 'okay, bye'", "Promise to call them back 'sometime next week' when they are less busy", "End without saying anything"], "No next step means the deal stalls."),
    Q("medium", "The prospect keeps saying 'sorry?' during your call. What is the likely fix?", "Slow down, pause after key points and check they're following", ["Speak louder and a little faster so the call finishes before the line gets worse", "Switch to reading the script", "End the call"], "Nerves make people rush."),
    Q("easy", "How do you show active listening on a phone call, where the other person can't see you?", "Short signals like 'I see' and summarising what they said", ["Typing loudly", "Staying completely silent so you never interrupt them", "Changing the topic often"], "Verbal cues replace nodding."),
    Q("medium", "What should you check when reviewing your own call recordings?", "Talk-listen balance, questions asked, objections and the next step", ["Only the call length", "Only background noise", "The customer's accent and background noise, so you know which calls to skip next time"], "Recordings show habits you can't notice live."),
    Q("hard", "Your recordings show you talk 80% of the time in discovery calls. What should you change?", "Ask more open questions and pause, so the prospect talks more", ["Talk even more so you can explain every feature clearly before they lose interest", "Make calls shorter", "Skip discovery"], "Discovery is for learning, not pitching."),
    Q("hard", "A prospect says angrily, 'Who gave you my number? Stop calling me.' What is the best response?", "Apologise, say honestly how you got the details, mark them do-not-call", ["Keep pitching", "Explain that calling them is fully legal, then continue with your pitch once they calm down", "Call back tomorrow from another number"], "Respect opt-outs every time."),
])
QS["s3"] = ("outreach", [
    Q("easy", "What is a sales cadence?", "A planned series of calls, emails and LinkedIn touches over days", ["A single cold call", "A product price list sent in one email to every lead, with discounts by plan", "A team lunch"], "Most replies come after several touches."),
    Q("easy", "Which cold email subject line is best?", "Question about your Pune hiring plans", ["BEST OFFER!!!", "Hi", "Partnership opportunity for you and your esteemed company"], "Short, specific and relevant to them."),
    Q("medium", "How long should a cold email usually be?", "Short, around 50 to 125 words, with one clear ask", ["At least 1,000 words, so the prospect gets every detail and doesn't need to reply", "Only an attachment", "Three different asks"], "Busy people read short emails."),
    Q("medium", "Which is a trigger event worth acting on?", "A company just raised funding and is hiring 20 sales reps", ["The company's office changed its logo and website colours", "It's a Monday", "You hit your target"], "Change creates new needs."),
    Q("easy", "What does personalising outreach mean?", "Mentioning something specific to them, like a recent post or launch", ["Adding their first name in the subject line, which is all that most tools allow", "Using a bigger font", "Sending the same email twice"], "Specific beats generic."),
    Q("medium", "Why can sending thousands of identical emails from a new domain hurt you?", "Mailbox providers may send them to spam; warm up and keep volumes sensible", ["It makes emails arrive faster, but some prospects may unsubscribe from the list", "Nothing happens", "It improves reply rates"], "Deliverability protects every future email."),
    Q("easy", "What is good LinkedIn outreach etiquette?", "Connect with a short personal note; don't pitch hard in the first message", ["Send your full price list and brochure as the connection request note to save time", "Send 10 follow-ups in a day", "Endorse them for random skills"], "Build a little trust first."),
    Q("medium", "How do you A/B test email openers?", "Send two versions to similar groups and compare reply rates", ["Send both versions to the same person and ask which they liked", "Guess which is better", "Change the whole cadence each day"], "Compare like with like."),
    Q("hard", "You need 8 meetings a week. Your connect rate is 25% and 20% of connects become meetings. How many dials a day is that over 5 working days?", "32", ["16", "40", "160"], "Meetings per dial = 0.25 x 0.20 = 5%, so 160 dials a week, or 32 a day.", chk="F(8, 5) / (F(25, 100) * F(20, 100))"),
    Q("hard", "Why do email authentication records like SPF, DKIM and DMARC matter for outreach?", "They prove your emails come from your domain, which Gmail needs for delivery", ["They make emails colourful", "They track exactly who opened and clicked each email, so you know whom to call first", "They write subject lines"], "Without them, more emails land in spam or get rejected."),
])
QS["s4"] = ("qualify", [
    Q("easy", "Which is a strong discovery question?", "What made you start looking for a solution now?", ["Do you want to buy today?", "Have you heard of us?", "Can I send you a brochure with all our plans?"], "It uncovers the trigger and urgency."),
    Q("easy", "Why is it good to qualify out a bad-fit lead early?", "It frees your time for leads who can actually buy", ["It lowers your call count", "It annoys the manager", "It is against most company rules to call the same lead twice"], "Time is a rep's scarcest resource."),
    Q("medium", "In MEDDIC, what does the 'E' stand for?", "Economic buyer", ["Email", "Engagement score", "Estimate"], "Metrics, Economic buyer, Decision criteria, Decision process, Identify pain, Champion."),
    Q("medium", "Which is an impact question?", "How many hours a week does your team lose to this?", ["What is your name?", "Which city are you in?", "Which tools does your team use at the moment?"], "Impact questions put a size on the pain."),
    Q("easy", "When should you take notes on a sales call?", "During or right after it, in the CRM: needs, budget, decision maker, next step", ["At the end of the month, when you have time to write up every call together", "Never; remember it", "Only for big deals"], "Fresh notes are accurate notes."),
    Q("medium", "A student's enquiry form says 'just browsing'. What is best?", "Ask about their goal and timeline, share useful info, set a follow-up", ["Push for payment today", "Delete the lead", "Call every day until they buy, since 'just browsing' usually means they need a push"], "Nurture, don't pressure."),
    Q("easy", "What is the best way to book the next meeting?", "Fix a time on the call and send the invite before you hang up", ["Say 'I'll email you some times', so they can check their calendar later at leisure", "Wait for them to call", "Book it without telling them"], "A booked slot beats a vague promise."),
    Q("medium", "What is multi-threading in an account?", "Building contacts with several people at the company", ["Calling on two phones at once", "Sending one email to many companies at the same time from a sequence tool", "Using two CRMs"], "Deals survive when one contact goes quiet."),
    Q("hard", "A prospect has real pain and budget, but says the CEO decides and won't join a call. What is best?", "Ask what the CEO cares about and help your contact present a short summary", ["Give up on the deal", "Email the CEO directly behind your contact's back, since the CEO is the real decision maker", "Offer a big discount"], "Equip your champion to sell internally."),
    Q("hard", "Lead A: budget yes, not the decision maker, high need, buying in 6 months. Lead B: budget yes, decision maker, medium need, buying this month. Which should get this week's AE slot?", "Lead B", ["Lead A", "Neither", "Both in the same slot"], "B can buy now and has authority; nurture A."),
])
QS["s5"] = ("demo", [
    Q("easy", "What should you do just before a video demo?", "Test audio, video and screen share, and silence notifications", ["Nothing; join late", "Share your whole desktop with chats open, so the prospect sees you are a real person", "Join from a noisy place"], "Small slips look unprofessional."),
    Q("easy", "The customer agrees to buy on the call. How should you take payment?", "Send the company's official secure payment link and confirm details", ["Ask for their card PIN", "Ask them to pay to your personal UPI ID now, and you'll pass it on to the company later", "Ask for their OTP"], "Never ask for PINs or OTPs."),
    Q("medium", "How should a tailored demo start?", "Recap their pain points, then show the features that solve them", ["Show the company history", "Show every feature in the product, so they see its full value before talking about needs", "Start with the price"], "Relevance keeps attention."),
    Q("medium", "A ₹60,000 course is offered on a 12-month no-cost EMI. What is the monthly payment?", "₹5,000", ["₹6,000", "₹4,500", "₹5,500"], "60,000 / 12.", chk="rs(F(60000, 12))"),
    Q("easy", "A prospect says, 'I need to discuss it with my spouse.' What is best?", "Offer a short call with both of them, or send a clear summary", ["Tell them they don't need to ask anyone, since the decision only affects them", "Push for payment now", "Stop following up"], "Help the real decision happen."),
    Q("medium", "How do you turn free trial users into paying customers?", "Check in during the trial, help them get a first result, discuss plans", ["Wait until it expires", "Email them only on the last day of the trial with a reminder to pay before it ends", "Disable features without notice"], "Users buy what they've seen work."),
    Q("easy", "Which is honest urgency?", "Pointing to a real deadline, like a batch start date", ["Saying 'only 2 seats left' even when there are 50, since it helps people decide", "Inventing a deadline", "Threatening to cancel their enquiry"], "Fake urgency destroys trust."),
    Q("medium", "In a video demo, the prospect's camera is off and they're quiet. What helps?", "Ask questions every few minutes to keep them involved", ["Talk non-stop for 40 minutes", "End the demo", "Ask them to turn on their camera again and again until they finally agree to it"], "Engagement shows you what to focus on."),
    Q("hard", "A prospect asks a technical question you can't answer during the demo. What should you do?", "Say you'll confirm with the product team and reply by a set time", ["Guess an answer", "Ignore the question", "Say the feature exists anyway, since the product team can probably build it later"], "Honesty builds credibility."),
    Q("hard", "A customer upgrades from ₹2,000 a month to ₹3,500 a month. By what percentage did their monthly revenue rise?", "75%", ["57%", "43%", "150%"], "₹1,500 more on ₹2,000.", chk="pct(F(3500 - 2000, 2000))"),
])
QS["s6"] = ("salestools", [
    Q("easy", "What is a call disposition in a CRM or dialer?", "A label for the call's outcome, like connected, callback or not interested", ["The call's audio file, saved with the date and the rep's name for quality checks", "The rep's salary", "The phone model"], "Dispositions drive follow-ups and reports."),
    Q("easy", "What does an auto-dialer do?", "Dials numbers automatically, so reps spend more time talking", ["Writes emails", "Closes deals by itself by playing a recorded pitch and taking payments on the call", "Sends invoices"], "It cuts dead time between calls."),
    Q("medium", "Why must you update lead status after every call?", "So follow-ups trigger correctly and managers see the true pipeline", ["To look busy", "Because CRMs automatically delete leads that aren't touched daily", "It doesn't matter"], "Stale statuses mean missed callbacks."),
    Q("medium", "What does a calendar booking link do?", "Lets prospects pick a free slot themselves", ["Books flights", "Shows your salary", "Cancels meetings automatically when the prospect doesn't confirm by email"], "Fewer steps, more booked meetings."),
    Q("easy", "When is a WhatsApp follow-up after a call appropriate?", "When the prospect agreed to it; send a short summary and next step", ["Always, to everyone in the list, since WhatsApp gets better replies than email", "Only at midnight", "Only with voice notes of 5 minutes"], "Consent first."),
    Q("medium", "What does a conversation intelligence tool do?", "Records and analyses calls to show talk ratio, topics and objections", ["Dials numbers faster and skips the ones that are likely to be busy or switched off", "Builds websites", "Pays incentives"], "Data from calls helps you improve."),
    Q("easy", "What does an email sequence tool do?", "Sends planned follow-up emails and stops when the prospect replies", ["Sends one email to everyone in the CRM every day, whether or not they replied", "Deletes replies", "Writes your CRM notes"], "Automation keeps follow-ups on time."),
    Q("medium", "How do inside sales reps use LinkedIn Sales Navigator?", "To find the right people by role and company, and track account changes", ["To post job ads and hire new SDRs, since it is LinkedIn's tool for recruiters", "To make phone calls", "To send invoices"], "It sharpens who you contact."),
    Q("hard", "Your CRM shows 40 leads in 'callback' status past their due date. What should you do?", "Sort by quality and age, call today, update statuses, fix reminders", ["Delete them all", "Mark them all 'not interested' so the CRM looks clean before the weekly review", "Wait for them to call"], "Overdue callbacks are lost money."),
    Q("hard", "You want to use an AI note-taker on client calls. What must you do?", "Tell participants it's recorded, follow policy, check notes before saving", ["Use it quietly without telling anyone, since the notes are only for your own use", "Paste notes into public tools", "Save notes without reading them"], "Consent and accuracy come first."),
])
QS["s7"] = ("ismetrics", [
    Q("easy", "What does speed to lead mean?", "Calling new inbound leads within minutes, while interest is high", ["Talking fast on calls", "Closing every deal within one day of the first call, before the prospect cools off", "Typing speed in the CRM"], "Leads cool off quickly."),
    Q("medium", "20 demos were booked and 14 people attended. What is the show rate?", "70%", ["14%", "30%", "60%"], "14 / 20 = 70%.", chk="pct(F(14, 20))"),
    Q("medium", "40 customers each pay ₹2,500 a month. What is the MRR?", "₹1,00,000", ["₹10,000", "₹25,000", "₹12,00,000"], "40 x 2,500.", chk="rs(40 * 2500)"),
    Q("medium", "MRR is ₹1,00,000. What is the ARR?", "₹12,00,000", ["₹1,20,000", "₹10,00,000", "₹1,00,00,000"], "Annual recurring revenue = MRR x 12.", chk="rs(100000 * 12)"),
    Q("easy", "What does call quality scoring usually check?", "Opening, discovery, product fit, objections, next step and compliance", ["Only call length", "Only the number of calls and total talk time, since more time means better calls", "The rep's handwriting"], "Quality scores drive coaching."),
    Q("medium", "A SaaS company starts the month with 200 customers and 10 cancel. What is the monthly churn rate?", "5%", ["10%", "2%", "20%"], "10 / 200 = 5%.", chk="pct(F(10, 200))"),
    Q("easy", "Which number do Indian mobile users call or SMS to register a Do Not Disturb (DND) preference?", "1909", ["100", "1800-180-1909", "112"], "1909 is TRAI's DND registration number."),
    Q("medium", "You earn ₹500 for each sale above 20 in a month. You made 32 sales. What is your incentive?", "₹6,000", ["₹16,000", "₹10,000", "₹600"], "12 sales above 20, x ₹500.", chk="rs((32 - 20) * 500)"),
    Q("hard", "A rep wants to make promotional sales calls from his personal mobile to save time. What is the problem?", "TRAI rules require registered telemarketing numbers for promotional calls", ["No problem at all", "Only the call length matters", "It is fine after 9 pm, when DND rules no longer apply to calls made from personal mobiles"], "Compliance protects the company and the rep."),
    Q("hard", "A lead asks you to delete their personal data. What should you do?", "Log it and follow the company's process to erase or stop using it", ["Ignore it", "Keep calling them", "Share the data with a partner company first, so the lead isn't lost, then delete your copy"], "Respect data rights and record what you did."),
])
QS["s8"] = ("isgrowth", [
    Q("easy", "What is time blocking for an inside sales rep?", "Fixed blocks for calls, emails and admin, with calls at peak pickup hours", ["Blocking prospects' numbers after two missed calls, so you don't waste time on them", "Taking long breaks", "Working without a plan"], "Protect your best calling hours."),
    Q("easy", "How can you learn quickly from top performers?", "Listen to their recorded calls and copy what works", ["Ask them to make your hardest calls for you", "Copy their CRM password", "Avoid them"], "Good habits are learnable."),
    Q("medium", "A prospect hasn't replied after three touches. What is a good next email?", "A short, polite note offering to close the file for now", ["An angry email", "Ten more emails in a day", "A fake urgent deadline saying the offer ends today, so they feel they must reply"], "Polite closure often gets a reply."),
    Q("medium", "How should inside sales work with marketing?", "Share feedback on lead quality and common questions", ["Never talk to them", "Blame them for every lost deal, since bad leads are the main reason targets are missed", "Ask them to make calls"], "Feedback improves the leads you get."),
    Q("easy", "What product knowledge should every rep have?", "Top use cases, pricing, competitors and answers to common questions", ["Only the company's founding year", "Only the logo colours", "Nothing in detail; read the website during calls, since prospects ask different things"], "Confidence comes from knowing the answers."),
    Q("medium", "What matters when emailing US prospects?", "Respect their time zone, be brief, and use US spelling and MM/DD/YYYY dates", ["Use Indian date format only", "Write long, formal emails with 'kindly' and 'revert', since US clients value politeness most", "Call at their midnight"], "Small details show professionalism."),
    Q("easy", "How can you stay motivated on hard days?", "Track small daily wins like good conversations, not only deals", ["Stop calling after one rejection", "Compare your numbers with the top performer's all day, so you stay pushed to catch up", "Skip your targets"], "Progress keeps energy up."),
    Q("medium", "What is account-based selling?", "Tailored outreach to several people at a chosen list of high-value accounts", ["Selling to any account that answers the phone, then growing the ones that buy something", "Selling only to existing accounts", "Opening bank accounts"], "Depth over volume for big deals."),
    Q("hard", "A new SDR you're coaching has a very low connect rate. What should you check first?", "Call times, list quality and whether the numbers are correct", ["Their typing speed", "Their email signature and LinkedIn photo, since prospects check these before picking up", "Their desk location"], "Connect rate is mostly about who and when you call."),
    Q("hard", "How do you show you're ready to move from SDR to account executive?", "Run discovery and demos well and close smaller deals, with numbers", ["Ask for the AE title based on tenure, since two years as an SDR is usually enough", "Book as many meetings as possible regardless of quality", "Stop prospecting"], "Show AE skills before you get the AE role."),
])
QS["s9"] = ("isproj", [
    Q("easy", "What makes an inside sales practice project convincing?", "Recorded mock calls and demos, a real cadence and a tracked CRM", ["A list of famous sales quotes and books, with notes on what each one taught you", "Certificates only", "A promise that you talk well"], "Show the work and the numbers."),
    Q("medium", "Which inside sales project line is strongest?", "Recorded 10 mock cold calls with a scorecard; role-play meetings booked rose from 1 to 4 in 10", ["Did lots of calling practice and have very good communication skills, so I can talk to anyone easily", "Good communication skills", "Can talk to anyone"], "Measured improvement stands out."),
    Q("easy", "Who should play the prospects in your recorded calls?", "Friends or mentors acting as prospects, never real customers", ["Real customers without telling them", "Random numbers from an online list, since it feels most realistic", "A previous employer's clients"], "Never record real people without consent."),
    Q("medium", "In a cold call role play at an interview, what should you aim to do?", "Open with a reason, ask questions, handle the objection, ask for a meeting", ["Read a long, polished script word for word so you don't miss any product detail", "Talk only about price", "End as fast as possible"], "Show the full flow in a few minutes."),
    Q("hard", "The interviewer notes your cadence emails got zero replies. What is the best answer?", "Explain what you'd test next, like subject lines and targeting, and why", ["Say cold email doesn't work in India any more, so you'd only use calls from now on", "Blame the prospects", "Say you didn't really send them"], "Turning results into tests is the job."),
])

TASKS = {
    "s1": ["Write a one-page note on how an SDR, an AE and a customer success person split the work in a SaaS company, with the numbers each is judged on.",
           "Map the inside sales funnel for an edtech company from enquiry to enrolment, with a rough conversion rate at each step."],
    "s2": ["Record a 30-second cold call opening every day for a week and rate it on clarity, pace and reason for calling.",
           "Write voicemail, gatekeeper and call-ending scripts, and practise each with a friend 5 times."],
    "s3": ["Build a list of 30 target companies with one trigger event or personal detail for each.",
           "Write a 2-week cadence (3 emails, 2 LinkedIn messages, 4 call attempts) and personalise the first email for 5 prospects."],
    "s4": ["Write 12 discovery questions covering pain, impact, urgency, budget and the decision process for a product you choose.",
           "Make a lead scorecard with 5 criteria and score 10 made-up leads, then decide which get an AE meeting."],
    "s5": ["Record a 15-minute mock video demo for a made-up app: recap, tailored demo, two objections and a booked next step.",
           "Write answers to 8 common phone objections, including 'send me details', 'too costly' and 'I need to ask my boss'."],
    "s6": ["Set up a free HubSpot CRM with deal stages, call dispositions and 30 made-up leads, and log 10 practice calls with next steps.",
           "Create a booking link with a free calendar tool and a 3-email follow-up sequence that stops when someone replies."],
    "s7": ["Work backwards from a monthly target of 20 sales to daily dials using your own connect and conversion rates, in a spreadsheet.",
           "Write a one-page compliance checklist for your calls: DND check, registered numbers, consent for WhatsApp, recording notice and data deletion requests."],
    "s8": ["Plan a week with time blocks for calls, emails, CRM updates and learning, then follow it and note what changed in your numbers.",
           "Listen to 5 sales calls (yours or from public examples), note 3 habits of the best one and practise them for a week."],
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
