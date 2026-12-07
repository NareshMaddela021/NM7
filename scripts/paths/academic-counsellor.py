#!/usr/bin/env python3
"""Academic Counsellor: writes the roadmap and quiz JSON.

python3 scripts/paths/academic-counsellor.py            write both files
python3 scripts/paths/academic-counsellor.py --verify   also check every number question by computing it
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


def projects_step(projects, time, milestone, tp, resources):
    ps = [{"id": f"s9-{sl(t)}", "title": t, "brief": b} for t, b in projects]
    return {"n": 9, "title": "Projects", "time": time, "milestone": milestone,
            "note": "A project ticks only when you add its document link and a short video or slides link.", "demoLabel": "Video or slides link",
            "projects": ps, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in ps]}],
            "tips": tp, "resources": resources, "id": "s9"}


def interview_step(framework, rounds, tp):
    return {"n": 10, "title": "Interview preparation on Nm7", "time": "2 weeks", "framework": framework,
            "groups": groups(10, [("Rounds", rounds)]), "tips": tp,
            "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                          nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
            "id": "s10", "milestone": "", "note": ""}


# Q(level, question, correct, [3 wrong], why, chk=None)
# chk: a Python expression whose value must equal the first number in the correct option.
LV = {"e": "easy", "m": "medium", "h": "hard"}
SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, chk=None):
    q = q.replace("...", "…")
    return dict(level=LV[level], q=q, correct=correct, wrong=wrong, why=why, chk=chk, code="")


ROLE = "academic-counsellor"
TITLE = "Academic Counsellor"

# ---------------------------------------------------------------- roadmap

UGC = web("UGC: recognised universities and online degree rules", "https://www.ugc.gov.in/")
DEB = web("UGC Distance Education Bureau: approved online and distance programmes", "https://deb.ugc.ac.in/")
AICTE = web("AICTE: approved technical institutions", "https://www.aicte.gov.in/")
NIRF = web("NIRF rankings (Ministry of Education)", "https://www.nirfindia.org/")
NTA = web("National Testing Agency: JEE Main, NEET-UG, CUET", "https://nta.ac.in/")
JOSAA = web("JoSAA: seat allocation for IITs, NITs, IIITs", "https://josaa.nic.in/")
MCC = web("Medical Counselling Committee (MCC)", "https://mcc.nic.in/")
NCS = web("National Career Service portal", "https://www.ncs.gov.in/")
HUBSPOT = web("HubSpot Academy: free sales and CRM courses", "https://academy.hubspot.com/")
TRAIL = web("Salesforce Trailhead (free CRM learning)", "https://trailhead.salesforce.com/")

S = []
S.append(step(1, "The counsellor's role and India's education system", "1-2 weeks",
    [("Core", ["What an academic counsellor does", "Kinds of counsellors: edtech, admissions, school career counsellor", "School boards and streams after Class 10",
               "Undergraduate and postgraduate degrees", "Regulators: UGC, AICTE, NMC and others", "Accreditation and rankings: NAAC and NIRF",
               "Online, distance and regular degrees"]),
     ("Advanced", ["NEP 2020 changes for higher education", "Four-year undergraduate programmes and multiple entry and exit", "Skill and certificate courses",
                   "Study abroad basics", "Professional courses: CA, CS, CMA", "How edtech companies sell courses"])],
    tips(["Make your own one-page map of courses after Class 10, Class 12 and graduation, with entrance exams for each.",
          "Learn how to check if a university and programme is recognised before you recommend it."],
         ["Recommending a course without checking its approval or recognition.", "Using jargon that students and parents do not understand."],
         ["Answering 'is this degree valid?' with the right regulator and where to check", "Explaining the difference between online, distance and regular degrees in two minutes"]),
    [UGC, DEB, AICTE, NIRF, yt("Josh Talks", "JoshTalksHindi", "Hindi")],
    note="A counsellor helps a student make a good decision. Trust comes from accurate information and honest advice."))
S.append(step(2, "Courses, entrance exams and career paths", "3 weeks",
    [("Core", ["Engineering entrance: JEE Main and JEE Advanced", "Medical entrance: NEET-UG", "CUET for central universities", "Law entrance: CLAT",
               "MBA entrance: CAT and others", "Career paths for commerce, arts and science", "Courses your company sells, in detail"]),
     ("Advanced", ["GATE and postgraduate options", "JoSAA and MCC counselling basics", "Government job exams overview", "Scholarships and education loans basics",
                   "New-age careers: data, design, digital marketing", "Comparing course fees, duration and outcomes"])],
    tips(["Keep an updated sheet of exams: conducting body, eligibility, month and official site; check dates only on official sites.",
          "Know every course you sell: syllabus, faculty, schedule, fee, refund policy and what students actually achieve."],
         ["Quoting exam dates or cut-offs from memory or social media.", "Pushing your course when another path clearly fits the student better."],
         ["A clear comparison of three paths for a confused Class 12 student", "Explaining JoSAA rounds to a worried parent in simple words"]),
    [NTA, JOSAA, MCC, NCS, yt("Josh Talks", "JoshTalksHindi", "Hindi")]))
S.append(step(3, "Counselling and communication skills", "3 weeks",
    [("Core", ["Active listening", "Open and closed questions", "Need analysis: goals, background, constraints", "Empathy and rapport",
               "Paraphrasing and summarising", "Speaking with parents and students together", "Clear phone and video call manners"]),
     ("Advanced", ["Career interest models: Holland RIASEC", "Aptitude and interest assessments", "Handling anxious or upset callers",
                   "Counselling in Hindi, English and regional languages", "Knowing when to refer to a mental health professional", "Cultural and family expectations"])],
    tips(["Let the student talk for most of the first call; your job is to understand, not to pitch.",
          "End every call by summarising what you heard and the agreed next step."],
         ["Interrupting with a course pitch in the first two minutes.", "Taking sides between a parent and a student."],
         ["Finding the real goal behind 'I want a good job'", "Calming a stressed parent and agreeing a plan"]),
    [web("Career guidance (National Career Service)", "https://www.ncs.gov.in/"), web("SWAYAM: free counselling and psychology courses", "https://swayam.gov.in/"),
     yt("Josh Talks", "JoshTalksHindi", "Hindi"), yt("TED", "TED")],
    milestone="Counselling trainee, Admissions executive"))
S.append(step(4, "Leads, CRM and follow-ups", "2 weeks",
    [("Core", ["Where leads come from: ads, website, walk-ins, referrals", "Lead stages in a CRM", "Calling a new lead: the first 30 seconds",
               "Writing clear CRM notes", "Follow-up schedule", "WhatsApp and email follow-ups", "Daily call plan"]),
     ("Advanced", ["CRM tools: LeadSquared, Salesforce, Zoho CRM", "Lead scoring basics", "Re-engaging cold leads", "Respecting do-not-disturb and call-time norms",
                   "Data privacy for student details", "Using call recordings to improve"])],
    tips(["Call new leads quickly; interest fades within hours.", "Write CRM notes so another counsellor could continue the conversation without asking again."],
         ["Calling the same lead many times a day.", "Copying student details into personal phones or sheets."],
         ["A follow-up plan that brings back cold leads", "Clean CRM notes your manager can read in 20 seconds"]),
    [HUBSPOT, TRAIL, web("Zoho CRM help", "https://help.zoho.com/portal/en/kb/crm"), yt("HubSpot", "HubSpot")]))
S.append(step(5, "Counselling sessions and course presentations", "2 weeks",
    [("Core", ["Structure of a counselling session", "Matching a course to the student's goal", "Explaining the curriculum and schedule",
               "Explaining fees, instalments and EMIs clearly", "Scholarships and discounts", "Demo classes and webinars", "Answering questions honestly"]),
     ("Advanced", ["Comparing your course with alternatives fairly", "Using student outcomes and reviews carefully", "Video counselling sessions",
                   "Group sessions and school seminars", "Career roadmaps for students", "Presenting to working professionals"])],
    tips(["Link each course feature to something the student told you they need.", "Show the full fee, payment plan and refund policy in writing."],
         ["Hiding extra costs until after payment.", "Using fake urgency like 'only 2 seats left' when it is not true."],
         ["A session where the parent says 'now I understand everything'", "A written summary sent within an hour of the call"]),
    [HUBSPOT, UGC, yt("HubSpot", "HubSpot"), yt("Josh Talks", "JoshTalksHindi", "Hindi")]))
S.append(step(6, "Objections and ethical closing", "2 weeks",
    [("Core", ["Common objections: fee, time, trust, value", "'I will discuss with my parents'", "Listening before answering an objection",
               "Ethical closing: a clear next step", "Never promising jobs or ranks", "Explaining the refund and cancellation policy", "Following up without pressure"]),
     ("Advanced", ["Loan and EMI questions: what to explain and what to leave to the lender", "Comparing with a competitor honestly", "Handling price negotiation within policy",
                   "Saying no when the course does not fit", "Handling complaints after enrolment", "Avoiding mis-selling"])],
    tips(["Repeat the objection in your own words before answering; it shows you listened.", "If the course does not fit, say so; trust brings referrals."],
         ["Promising placement, ranks or salary that the company does not guarantee in writing.", "Pressuring a student to pay today."],
         ["Turning 'it is too costly' into a discussion of value and payment options", "A student who did not join but refers two friends later"]),
    [HUBSPOT, TRAIL, yt("HubSpot", "HubSpot"), yt("Josh Talks", "JoshTalksHindi", "Hindi")],
    milestone="Academic Counsellor, Admissions Counsellor"))
S.append(step(7, "Admissions process and documentation", "2 weeks",
    [("Core", ["Eligibility checks before applying", "Application forms step by step", "Documents: mark sheets, ID, certificates", "Document verification basics",
               "Fee payment and receipts", "Onboarding after enrolment", "Deadlines and reminders"]),
     ("Advanced", ["Reserved category and quota basics", "Lateral entry and credit transfer basics", "Admissions for international students",
                   "Handling admission rejections", "Keeping student files confidential", "Working with the admissions office and finance team"])],
    tips(["Make a checklist for each programme and tick it with the student before submitting.", "Always share official receipts and keep a copy in the CRM."],
         ["Filling forms on behalf of students without their review.", "Accepting payments to personal accounts."],
         ["A complete, error-free application on the first attempt", "Onboarding that gets the student into the first class with no confusion"]),
    [UGC, JOSAA, MCC, NTA]))
S.append(step(8, "Targets, metrics and growing in the role", "2 weeks",
    [("Core", ["The admissions funnel", "Connect rate and talk time", "Conversion rate", "Revenue and targets", "Pipeline and forecasting",
               "Weekly reports to the manager", "Managing your own day"]),
     ("Advanced", ["Improving conversion with call reviews", "Referral programmes", "Handling target pressure and stress", "Coaching new counsellors",
                   "Moving to team lead or admissions manager", "Ethics under target pressure"])],
    tips(["Track your own funnel every day: leads, connects, sessions, admissions.", "Review two of your recorded calls a week and pick one thing to improve."],
         ["Chasing numbers by mis-selling; refunds and complaints cost more later.", "Ignoring old leads in the pipeline."],
         ["Raising conversion by fixing one step of your funnel", "Hitting target month after month with low refunds"]),
    [HUBSPOT, TRAIL, web("Excel help and learning (Microsoft)", "https://support.microsoft.com/en-us/excel"), yt("Leila Gharani", "LeilaGharani")],
    milestone="Senior Academic Counsellor, Team Lead (admissions)"))

S.append(projects_step([
    ("Course and career comparison guide", "For a made-up Class 12 science student, compare three paths (for example B.Tech, B.Sc and a design degree): entrance exam, regulator, duration, fee range in ₹ and careers. Use only official sources."),
    ("Counselling call script and objection handbook", "Write a call script for a new lead, a need-analysis question list and honest answers to 10 common objections, with a role-play recording."),
    ("Lead pipeline and funnel tracker", "Build a Google Sheets tracker for 100 made-up leads with stages, follow-up dates and a funnel chart showing connect, session and conversion rates."),
    ("Career guidance session plan", "Plan a 45-minute career guidance session for a Class 10 group: interest activity (RIASEC), stream choices, exam map and a one-page take-home."),
], "3-4 weeks", "Academic Counsellor, Admissions Counsellor",
    tips(["Use made-up students and leads only.", "Show your reasoning and sources, not just the final sheet."],
         ["Real student phone numbers or names in shared files.", "Copying a company's sales script word for word."],
         ["A role-play video where you handle a fee objection calmly", "A funnel chart that shows where leads drop"]),
    [NTA, HUBSPOT]))
S.append(interview_step("Listen -> Understand the goal -> Match the course -> Explain clearly -> Handle concerns -> Agree next step",
    ["Communication and language round", "Role-play counselling call", "Course and education knowledge questions", "Objection handling round",
     "Target and situation questions", "Explaining your own projects"],
    tips(["Practise a 5-minute role-play call with a friend acting as a worried parent.", "Know the company's main courses, fees and audience before the interview."],
         ["Treating the role-play as a hard sell.", "Guessing facts about exams or degrees you are unsure of."],
         ["Asking two sharp need-analysis questions in the role-play", "Showing a funnel sheet and explaining what you would improve"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Help students choose and join the right course: education system, exams and careers, counselling skills, CRM and follow-ups, honest course sessions, objections, admissions and targets. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Listen first, advise honestly, follow up well.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate (BA, B.Com, BBA, B.Sc) with good spoken English or Hindi", "time": "2-3 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in tele-calling, sales, customer support or admissions", "time": "5-6 weeks", "quick": ["s1", "s3"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already counsels students or runs admissions", "time": "3-4 weeks", "known": ["s1", "s3", "s4"]},
    ],
    "freshersTip": "Tip for freshers: edtech companies, colleges, universities with online programmes, coaching institutes and study-abroad firms hire counsellors in large numbers. Also apply for Admissions Executive, Career Advisor and Student Success roles.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Explain India's courses, exams and regulators accurately", "Run need-analysis calls with students and parents", "Manage leads and follow-ups in a CRM",
               "Present courses, fees and policies honestly", "Handle objections without pressure or false promises", "Guide applications and track your funnel"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("acsys", [
    Q("e", "What is the main job of an academic counsellor at an edtech company?", "Understand a student's goals and guide them to a suitable course",
      ["Teach the live classes for every course the company sells", "Design the course syllabus and set the final exams",
       "Fix students' login and technical problems with the learning app on every device"], "Counsellors advise and help students enrol in the right programme."),
    Q("e", "Which body approves technical programmes like B.Tech and MBA in India?", "AICTE", ["NCERT", "CBSE", "NTA"],
      "The All India Council for Technical Education approves technical institutions and programmes."),
    Q("e", "NIRF is...", "A national ranking of higher education institutions",
      ["An exam for entry to national institutes", "A scholarship for rural students", "A government loan scheme for students who want to study abroad"],
      "The National Institutional Ranking Framework is run by the Ministry of Education."),
    Q("e", "NAAC mainly...", "Assesses and accredits colleges and universities",
      ["Conducts the NEET-UG medical entrance exam", "Sets the syllabus for school boards", "Gives education loans to students of recognised colleges"],
      "NAAC grades institutions on quality."),
    Q("m", "A student asks if an online MBA from a university is valid. Where should you check first?", "The UGC and its Distance Education Bureau lists of approved programmes",
      ["The university's social media pages, ads and online student reviews and ratings", "A friend who studied there last year", "The number of ads the university runs"],
      "Online and distance programmes must be approved; UGC DEB lists them."),
    Q("m", "Under NEP 2020, multiple entry and exit in a 4-year undergraduate programme means a student can...", "Leave with a certificate, diploma or degree depending on years completed",
      ["Join any year of any course at any university without meeting its eligibility rules", "Skip the final exams and still get a degree",
       "Change university every semester without credits"], "Exit points give a certificate, diploma or degree based on credits earned."),
    Q("m", "A parent asks the difference between a regular and an online degree. What is the best answer?",
      "Both can be valid if approved; they differ in mode of study, schedule and campus experience",
      ["Online degrees are never valid for any job", "Regular degrees are only for students under 20",
       "Online degrees are the same thing as short certificates and carry no credits, so employers never accept them"], "Validity depends on approval; mode and experience differ."),
    Q("m", "Which regulator sets standards for medical education such as MBBS?", "National Medical Commission (NMC)",
      ["AICTE", "Bar Council of India", "UGC Distance Education Bureau (DEB)"], "NMC regulates medical education in India."),
    Q("h", "Your company sells a certificate course, but a student says it is a 'degree'. What should you do?",
      "Correct it gently: explain it is a certificate, what it is useful for and what it is not",
      ["Let it pass since the student is happy and ready to pay", "Agree, because certificates and degrees are the same",
       "Tell them it will be converted into a full degree later once they finish a few extra modules"], "Never let a student enrol under a false belief."),
    Q("h", "A student wants to become a doctor but has PCM, not biology, in Class 12. What is the honest guidance?",
      "Explain that NEET-UG requires biology, and discuss realistic options such as adding biology or other health careers",
      ["Tell them to apply for NEET-UG anyway", "Sell an MBBS coaching course right away", "Say it is impossible to work in health at all"],
      "Give accurate eligibility and real alternatives."),
])
QS["s2"] = ("acexam", [
    Q("e", "Which agency conducts NEET-UG?", "National Testing Agency (NTA)", ["Medical Counselling Committee", "AIIMS New Delhi", "National Medical Commission"],
      "NTA conducts NEET-UG; MCC runs all-India quota counselling after results."),
    Q("e", "CUET-UG is mainly used for admission to...", "Central and many other universities for undergraduate courses",
      ["IITs for B.Tech programmes, in place of JEE Advanced scores", "Medical colleges for MBBS and BDS", "IIMs for MBA programmes"], "CUET-UG is used by central and many state and private universities."),
    Q("e", "CLAT is the entrance exam for...", "National Law Universities", ["Chartered accountancy", "Engineering colleges", "Hotel management institutes"],
      "The Consortium of NLUs conducts CLAT."),
    Q("e", "CAT scores are used mainly for admission to...", "IIMs and other MBA programmes", ["IITs for B.Tech", "NITs for M.Tech", "Medical colleges and dental colleges"],
      "CAT is conducted by the IIMs for MBA admissions."),
    Q("m", "JoSAA handles seat allocation for which institutes?", "IITs, NITs, IIITs and other government-funded technical institutes",
      ["All private engineering colleges in India", "Medical colleges under the all-India quota", "Central universities for BA and B.Sc programmes, and all private colleges"],
      "JoSAA runs joint seat allocation for IITs, NITs, IIITs and GFTIs."),
    Q("m", "Where should you check the latest exam dates and eligibility before telling a student?", "The official website of the conducting body",
      ["A popular coaching institute's Instagram page", "A WhatsApp forward from a parent group", "Last year's notes from a senior colleague"],
      "Dates and rules change; use official sources."),
    Q("m", "A commerce student with no maths in Class 12 asks about careers. Which is a fair statement?",
      "Many options exist, such as B.Com, CA, law and management; some courses need maths, so check each one's eligibility",
      ["Only arts careers are open now", "Commerce students cannot study further", "Every course will accept them without checks, because Class 12 commerce is enough for all of them, including engineering"],
      "Give options and stress checking eligibility."),
    Q("m", "Which exam is mainly for admission to M.Tech and for some public sector jobs?", "GATE", ["CAT", "CLAT", "CUET-UG"],
      "GATE scores are used for postgraduate engineering admission and by some PSUs."),
    Q("h", "Course A costs ₹1,20,000 for 12 months; Course B costs ₹90,000 for 6 months. What is the cost per month of each?", "A ₹10,000, B ₹15,000",
      ["A ₹12,000, B ₹9,000", "A ₹11,000, B ₹15,000", "A ₹15,000, B ₹10,000"], "120000 / 12 = 10,000; 90000 / 6 = 15,000.", chk="F(120000, 12)"),
    Q("h", "A student asks which of two courses gives a 'guaranteed job'. Neither company guarantees jobs in writing. What do you say?",
      "Explain that there is no guarantee, and share what support each offers and real outcome data if published",
      ["Say your course guarantees a job to win the sale", "Say both guarantee a job so the student is calm",
       "Avoid the question politely and move the talk to fees, start dates and the scholarship test"], "Honest answers protect the student and your credibility."),
])
QS["s3"] = ("acskill", [
    Q("e", "Which is an open question?", "'What do you hope to do after this course?'",
      ["'Do you want to join this course?'", "'Is your budget under one lakh rupees for the course?'", "'Are you in Class 12?'"],
      "Open questions invite the student to explain."),
    Q("e", "What is active listening?", "Paying full attention, checking understanding and responding to what was said",
      ["Waiting quietly for your turn to speak while you plan your course pitch in your head", "Taking notes while doing other work", "Talking fast so the call is short"],
      "It shows respect and gets you the real need."),
    Q("e", "What does paraphrasing mean in a counselling call?", "Repeating the caller's point in your own words to check you understood",
      ["Reading the course brochure aloud", "Changing the topic smoothly to the course you want them to join", "Translating the call into English"], "It confirms understanding."),
    Q("e", "In Holland's RIASEC model, the 'I' stands for...", "Investigative", ["Independent", "Intelligent", "Innovative thinker"],
      "Realistic, Investigative, Artistic, Social, Enterprising, Conventional."),
    Q("m", "A student says, 'I want a good job.' What is the best next question?", "'What kind of work do you enjoy, and what does a good job mean to you?'",
      ["'Shall I share the fee details now?'", "'Can you pay a registration fee today?'", "'Which of our courses do you want to buy, and when can you start?'"],
      "Find the real goal before suggesting anything."),
    Q("m", "A parent wants engineering but the student wants design. What should you do?",
      "Listen to both, share facts about each path and help them agree on a decision",
      ["Side with the parent because they pay the fee", "Side with the student and ignore the parent",
       "Push a third course that both might accept, just to end the disagreement quickly"], "Stay neutral, give facts and help the family decide."),
    Q("m", "A caller is very anxious about exam results and says they cannot sleep. What is the right response?",
      "Listen with care and suggest they talk to family and a qualified counsellor or doctor; do not give medical advice",
      ["Tell them to stop worrying because it does not help", "Suggest a sleep medicine you have heard of",
       "Ignore it and start the course pitch"], "Academic counsellors refer wellbeing concerns to qualified professionals."),
    Q("m", "Which is the best way to end a counselling call?", "Summarise the student's goal, the options discussed and the agreed next step",
      ["Hang up once the fee is shared", "Ask them to call back if they are interested", "Send a long brochure and price list by email with no message"],
      "A clear summary and next step build trust."),
    Q("h", "In a 20-minute first call, you want the student talking at least 60% of the time. How many minutes should you speak at most?", "8 minutes",
      ["12 minutes", "6 minutes", "10 minutes"], "40% of 20 = 8 minutes.", chk="F(40, 100) * 20"),
    Q("h", "An interest test suggests 'Social' and 'Artistic' for a student who chose a coding course because friends did. What is the best approach?",
      "Discuss the result as one input, explore careers that fit both interests and skills, and let the student decide",
      ["Ignore the test since coding pays more", "Tell the student the test proves coding is wrong",
       "Cancel the session until the student retakes the test"], "Assessments inform, they do not decide."),
])
QS["s4"] = ("aclead", [
    Q("e", "What is a lead in counselling and admissions?", "A person who has shown interest in a course and can be contacted",
      ["A student who has already paid the full fee and joined the batch", "A senior counsellor who leads a team", "A list of all colleges in a city"],
      "Leads come from forms, ads, walk-ins and referrals."),
    Q("e", "Why write clear notes in the CRM after every call?", "So anyone can continue the conversation without asking the student again",
      ["Because managers like long notes", "To make the call seem longer", "To store the student's passwords"], "Good notes save time and build trust."),
    Q("e", "Which is a good CRM note?", "Class 12 PCB, wants nursing or allied health, budget ₹2 lakh, call Sat 11 am with parents",
      ["Interested, call later", "Talked about courses, good lead", "Student busy, will see"], "Specific notes lead to useful follow-ups."),
    Q("e", "When should you call a new lead from an online form?", "As soon as possible, ideally within minutes or hours",
      ["After two weeks so they can think", "Only at month end", "Only if they call you first"], "Interest is highest right after the enquiry."),
    Q("m", "A lead did not answer three calls over two days. What is the best next step?", "Send a short WhatsApp or SMS with your name and a time slot, then try again later",
      ["Call ten more times the same evening from different numbers until they pick up", "Mark the lead closed forever", "Ask a friend to call from another number"],
      "Respectful follow-up across channels without harassment."),
    Q("m", "Which CRM stage order makes sense?", "New -> Contacted -> Counselled -> Applied -> Enrolled",
      ["Enrolled -> Applied -> New -> Contacted", "Contacted -> Enrolled -> New -> Applied", "Applied -> New -> Counselled -> Contacted"],
      "Stages follow the student's journey."),
    Q("m", "You have 120 leads and connect with 45 of them. What is your connect rate?", "37.5%",
      ["45%", "35%", "75%"], "45 / 120 = 37.5%.", chk="F(45, 120) * 100"),
    Q("m", "A student asks you to stop calling. What should you do?", "Respect it, mark the lead as do-not-contact and stop calling",
      ["Call once more the next day to try again", "Ask a colleague to call instead, since the request was only about you", "Keep messaging on WhatsApp"],
      "Respect consent and company policy."),
    Q("h", "Your manager asks you to copy all leads into your personal Google Sheet to work from home. What is the right response?",
      "Use only the company CRM or approved tools, as student data must stay protected",
      ["Copy them since your manager asked", "Copy them, but delete the sheet after a month once the target is met", "Share them with friends who also counsel"],
      "Student personal data must be handled only in approved systems."),
    Q("h", "You plan 80 calls a day. If 30% connect and each connected call takes 12 minutes, how much talk time is that?", "288 minutes",
      ["960 minutes", "240 minutes", "300 minutes"], "80 x 0.3 = 24 calls; 24 x 12 = 288 minutes.", chk="80 * F(30, 100) * 12"),
])
QS["s5"] = ("acsession", [
    Q("e", "What should come first in a counselling session?", "Understanding the student's goals and background",
      ["Sharing the fee and discount", "Playing the course promo video and success stories", "Asking for documents"], "Need analysis comes before the pitch."),
    Q("e", "A course feature is useful in a session only when...", "You link it to a need the student has shared",
      ["It is the newest feature", "It is listed first in the brochure and on the website", "It sounds technical and impressive"], "Features matter when they solve the student's problem."),
    Q("e", "Before a student pays, what should they have in writing?", "Fee, payment plan, refund policy and what the course includes",
      ["Only the account number to pay and the counsellor's name", "Only the start date", "Only the counsellor's phone number"], "Clear terms prevent disputes."),
    Q("e", "A demo class or webinar helps a student...", "See the teaching style and content before deciding",
      ["Get the full course for free", "Skip the application", "Get a guaranteed job offer at the end of the course"], "It lets them judge the course themselves."),
    Q("m", "A course fee is ₹60,000. With a 15% scholarship, what does the student pay?", "₹51,000",
      ["₹45,000", "₹9,000", "₹57,000"], "60,000 - 15% (9,000) = ₹51,000.", chk="60000 * F(85, 100)"),
    Q("m", "A ₹54,000 course is paid in 6 equal monthly instalments with no extra charge. What is each instalment?", "₹9,000",
      ["₹6,000", "₹10,800", "₹8,000"], "54,000 / 6 = ₹9,000.", chk="F(54000, 6)"),
    Q("m", "Which line is ethical in a session?", "'Our placement team helps with interviews; here is last batch's published outcome report.'",
      ["'Everyone who joins gets a job within 3 months, guaranteed.'", "'Only 2 seats are left in today's batch, so please pay now,' when many seats are open.", "'Other courses are all fake, only ours works.'"],
      "Share real support and data; avoid false promises and urgency."),
    Q("m", "A parent asks how your course compares with a rival. What is the best answer?",
      "Compare fairly on facts like syllabus, schedule, support and fee, and let them decide",
      ["Say the rival is a fraud", "Refuse to talk about any other course", "Say yours is cheaper and better without checking the rival's fee or syllabus"],
      "Fair comparisons build trust."),
    Q("h", "A 'no-cost EMI' on a ₹48,000 course comes with a ₹1,200 processing fee. What is the student's total payment?", "₹49,200",
      ["₹48,000", "₹46,800", "₹50,400"], "48,000 + 1,200 = ₹49,200. Always mention extra charges.", chk="48000 + 1200"),
    Q("h", "In a session, you realise the course does not match the student's goal. What should you do?",
      "Tell the student honestly and suggest a better-fitting option, even if it is not yours",
      ["Enrol them anyway and hope it works", "Offer a bigger discount so the student joins anyway and the sale closes today", "Say nothing and move to payment"],
      "Honesty prevents refunds and brings referrals."),
])
QS["s6"] = ("acobj", [
    Q("e", "What should you do first when a student raises an objection?", "Listen fully and repeat it back to check you understood",
      ["Interrupt with a discount offer", "Ignore it and continue the pitch so the call stays on track", "End the call politely"], "Understanding the real concern comes first."),
    Q("e", "A student says, 'I will discuss with my parents.' What is a good response?", "Offer a joint call with the parents at a time that suits them",
      ["Tell them to decide alone today", "Say the offer ends in one hour", "Stop following up, since 'discuss with parents' usually means no"], "Include decision-makers instead of pushing."),
    Q("e", "Which promise must a counsellor never make unless it is in writing from the company?", "A guaranteed job, rank or salary",
      ["A follow-up call at the agreed time", "Sharing the course brochure", "Sending the fee details by email"], "False guarantees are mis-selling."),
    Q("e", "What does mis-selling mean?", "Selling a course using false, misleading or incomplete information",
      ["Selling a course at a discount", "Selling to a student from another city", "Selling more than one course to the same student in a single month"], "It harms students and the company."),
    Q("m", "A student says, 'The fee is too high.' What is the best approach?", "Ask what they compare it with, explain value, then show payment options or scholarships if eligible",
      ["Cut the fee yourself without approval", "Tell them cheaper courses are useless", "Agree and end the call"],
      "Understand the concern, then address value and options within policy."),
    Q("m", "A working professional says, 'I have no time.' What helps most?", "Show the weekly hours, class timings, recordings and a sample weekly plan",
      ["Say the course takes no time at all", "Tell them to quit their job", "Say everyone finds time somehow"], "Make the time commitment concrete and honest."),
    Q("m", "Your policy allows a full refund within 7 days of enrolment. A student enrolled on 3 March asks on 12 March. What do you do?",
      "Explain the 7-day window has passed and share what the policy allows now, escalating if there is a special case",
      ["Promise a full refund to keep them happy", "Ignore the request", "Tell them refunds are never possible once a payment is made, whatever the reason"],
      "Apply the written policy honestly and escalate exceptions."),
    Q("m", "A student asks about an education loan. What is your role?", "Explain the options and connect them to the lender, who explains terms and interest",
      ["Approve the loan yourself", "Tell them the interest rate is zero for all students and they need not read the loan terms", "Ask for their bank PIN to apply"],
      "The lender explains loan terms; counsellors do not give financial advice."),
    Q("h", "You closed 18 admissions this month, but 4 asked for refunds within the window. What is the net admissions count?", "14",
      ["22", "18", "4"], "18 - 4 = 14.", chk="18 - 4"),
    Q("h", "Your team lead tells you to say 'only 5 seats left' to all leads, though the batch has 40 open seats. What is the right action?",
      "Do not say it; raise the concern politely with your lead or manager",
      ["Say it since your lead told you", "Say it only to undecided students", "Say 'very few seats are left' instead, since it is vaguer and so not really false"],
      "False urgency is misleading, whoever asks for it."),
])
QS["s7"] = ("acadmit", [
    Q("e", "What should you check before a student applies to a programme?", "Eligibility: marks, subjects, age or work experience as required",
      ["Only whether the fee is paid", "Only the student's city", "Only the student's hobbies"], "Ineligible applications waste time and money."),
    Q("e", "Which documents are usually needed for undergraduate admission?", "Class 10 and 12 mark sheets, ID proof and photos",
      ["Only a bank statement", "Only a passport", "A driving licence, a rent agreement and an electricity bill"], "Mark sheets and ID are standard."),
    Q("e", "Where should fees be paid?", "Only through the institution's official payment channel, with a receipt",
      ["To the counsellor's personal UPI ID", "In cash to anyone at the office", "To a friend's account for speed"], "Official channels protect the student."),
    Q("e", "What is onboarding after enrolment?", "Helping the student start: login, schedule, orientation and first class",
      ["Collecting a second fee", "Selling another course", "Closing the student's file"], "Good onboarding reduces drop-outs."),
    Q("m", "A student's Class 12 mark sheet name spelling differs from the ID proof. What should you do?", "Flag it early and ask the admissions office what document is needed",
      ["Change the spelling on the form to match the ID proof so the mismatch is not noticed", "Ignore it since it is small", "Ask the student to edit the scan"],
      "Mismatches can stop admission; never alter documents."),
    Q("m", "An application deadline is 30 June. Documents take 5 working days to verify. What should you do?", "Help the student submit well before the deadline, allowing verification time",
      ["Submit on 30 June at midnight", "Wait for the deadline to be extended, since it usually is, and submit after that", "Skip verification"], "Plan backwards from the deadline."),
    Q("m", "A programme needs 50% aggregate in Class 12. A student scored 238 out of 500. Is the student eligible?", "No, the aggregate is 47.6%",
      ["Yes, the aggregate is 52.4%", "Yes, the aggregate is 50%", "No, the aggregate is 23.8%"], "238 / 500 = 47.6%, below 50%.", chk="F(238, 500) * 100"),
    Q("m", "Who should have access to a student's admission documents?", "Only staff who need them for the admission process",
      ["Any counsellor in the company", "Other students who apply", "Anyone in the company who asks politely for them"], "Keep personal documents confidential."),
    Q("h", "A student was rejected because a document was missing. What is the best response?", "Explain why, check if they can reapply or appeal, and help fix the document",
      ["Blame the admissions office", "Tell the student to give up", "Offer to arrange the missing document quickly through a contact who can make one"], "Help honestly within the rules."),
    Q("h", "Of 60 students who applied through you, 48 were admitted. What is the admit rate?", "80%",
      ["48%", "75%", "60%"], "48 / 60 = 80%.", chk="F(48, 60) * 100"),
])
QS["s8"] = ("acmetric", [
    Q("e", "What is the admissions funnel?", "The stages from lead to enrolled student, with numbers at each",
      ["A list of courses sorted by fee", "The company's office layout", "A fee calculator"], "It shows where students drop off."),
    Q("e", "Conversion rate in counselling usually means...", "Enrolments divided by leads or sessions",
      ["Calls made divided by the hours worked in a shift", "Fees divided by number of courses", "Refunds divided by calls"], "It measures how many interested people enrol."),
    Q("e", "Talk time is...", "Total minutes spent in connected calls", ["Minutes spent in team meetings", "Time spent on lunch breaks", "Minutes spent waiting for calls to connect, including ringing time"],
      "A common productivity metric in counselling teams."),
    Q("e", "Why review your own recorded calls?", "To find one thing to improve in how you listen or explain",
      ["To count how many calls you made and how long each one lasted", "To share them on social media", "To prove the student was wrong"], "Self-review builds skill."),
    Q("m", "You had 200 leads, 60 counselling sessions and 15 enrolments. What is the session-to-enrolment rate?", "25%",
      ["7.5%", "30%", "15%"], "15 / 60 = 25%.", chk="F(15, 60) * 100"),
    Q("m", "Your monthly target is ₹6,00,000 in revenue. The average course is ₹40,000. How many enrolments do you need?", "15",
      ["12", "20", "24"], "6,00,000 / 40,000 = 15.", chk="F(600000, 40000)"),
    Q("m", "Your connect rate is fine but very few connected leads book a session. Which step should you improve?", "The first call: need analysis and the reason to book a session",
      ["The fee payment page", "The onboarding email", "The number of leads only, by asking marketing for more leads"], "Fix the step where most people drop."),
    Q("m", "Under target pressure, which approach is right?", "Improve follow-ups and call quality, never mislead students",
      ["Promise jobs to close faster", "Offer unapproved discounts", "Pressure students to pay today before the month's target closes"], "Ethics come before targets."),
    Q("h", "Last month you enrolled 12 of 80 leads. This month 18 of 90. By how many percentage points did your conversion change?", "Up 5 points (15% to 20%)",
      ["Up 6 points (12% to 18%)", "Up 8 points (12% to 20%)", "Down 5 points (20% to 15%)"], "12 / 80 = 15%; 18 / 90 = 20%.", chk="F(18, 90) * 100 - F(12, 80) * 100"),
    Q("h", "You are at 9 of 15 enrolments with 10 working days left. How many enrolments per day do you need on average?", "0.6 per day",
      ["1.5 per day", "0.9 per day", "1 per day"], "(15 - 9) / 10 = 0.6.", chk="F(15 - 9, 10)"),
])
QS["s9"] = ("acproj", [
    Q("e", "What makes a counselling project strong in an interview?", "Accurate facts from official sources, clear structure and real reasoning",
      ["A long list of courses and colleges copied from many websites and brochures", "Bright colours on every page", "Only a funnel chart"], "Accuracy and reasoning matter most."),
    Q("m", "Which line best describes the funnel tracker project?", "Tracked 100 leads through 5 stages and found most drop-off between first call and session",
      ["Made a lead sheet", "Know CRM well", "Did a funnel project"], "Specific and insight-driven."),
    Q("e", "Which lead data is safe to use in a shared counselling project?", "Made-up leads only, never real students' details",
      ["Real leads from an internship", "Friends' phone numbers", "A list bought online"], "Protect personal data."),
    Q("m", "How should you present your objection handbook?", "Show the objection, the question you ask back and an honest answer",
      ["Read every line quickly", "Show only the cover", "Say it works on everyone"], "Show your thinking."),
    Q("h", "An interviewer asks what you would change in your role-play call. What is the best answer?",
      "Name one real gap, such as pitching too early, and how you would fix it",
      ["Nothing, it was perfect", "Blame the friend who acted", "Talk about another project"], "Honest reflection shows growth."),
])

TASKS = {
    "s1": ["Make a one-page map of courses after Class 10, Class 12 and graduation, with the regulator for each type of course.",
           "Pick two online degree programmes and check whether they appear on the UGC DEB list; note what you found and where."],
    "s2": ["Build an exam sheet for JEE Main, NEET-UG, CUET-UG, CLAT, CAT and GATE: conducting body, who it is for and official site.",
           "Write a career path note for one stream (science, commerce or arts) with five careers and the courses that lead to each."],
    "s3": ["Write 12 need-analysis questions (open questions first) for a Class 12 student and their parent.",
           "Role-play a 10-minute call with a friend; record it and note how often you paraphrased and how long you spoke."],
    "s4": ["Set up a free CRM (HubSpot or Zoho) or a sheet with lead stages, and add 20 made-up leads with notes and follow-up dates.",
           "Write a first-call opening (30 seconds), a WhatsApp follow-up and an email follow-up for a new lead."],
    "s5": ["Write a 20-minute counselling session plan for a made-up course: need analysis, course match, fee and policy, next step.",
           "Make a one-page fee sheet in ₹ with full fee, instalments, scholarships and the refund policy in plain words."],
    "s6": ["Write honest answers to 10 objections (fee, time, trust, parents, competitor) and role-play three of them.",
           "List five things you will never say to close a sale and what you will say instead."],
    "s7": ["Make an admission checklist for one programme: eligibility, documents, steps, deadlines and receipts.",
           "Write an onboarding message and a first-week checklist for a newly enrolled student."],
    "s8": ["Build a funnel sheet with a month of made-up numbers: leads, connects, sessions, enrolments, refunds and revenue, with rates.",
           "Review a recorded role-play call and write three things that went well and one to improve."],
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


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            c = x["chk"]
            if not c:
                continue
            qid = f"{key}-{i + 1}"
            got = F(eval(c, {"F": F}))  # noqa: S307 - our own constant expressions
            want, dp = first_num(x["correct"])
            tol = F(1, 2 * 10 ** dp) + F(1, 10 ** 9)
            ok = want is not None and abs(got - want) <= tol
            for w in x["wrong"]:
                wn, _ = first_num(w)
                same_unit = re.sub(r"[\d.,]+", "#", w) == re.sub(r"[\d.,]+", "#", x["correct"])
                if wn is not None and wn == want and same_unit:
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
