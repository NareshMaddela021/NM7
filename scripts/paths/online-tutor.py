#!/usr/bin/env python3
"""Online Tutor: writes the roadmap and quiz JSON.

python3 scripts/paths/online-tutor.py            write both files
python3 scripts/paths/online-tutor.py --verify   also check every number question by computing it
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


ROLE = "online-tutor"
TITLE = "Online Tutor"

# ---------------------------------------------------------------- roadmap

NCERT = web("NCERT: textbooks and exemplar problems", "https://ncert.nic.in/")
CBSE = web("CBSE: syllabus and sample papers", "https://www.cbse.gov.in/")
DIKSHA = web("DIKSHA: free e-content and teacher courses", "https://diksha.gov.in/")
ZOOM = web("Zoom Support: hosting and teaching guides", "https://support.zoom.com/")
MEET = web("Google Meet Help", "https://support.google.com/meet/")
GCLASS = web("Google Classroom Help", "https://support.google.com/edu/classroom/")
FORMS = web("Google Forms Help: make a quiz", "https://support.google.com/docs/answer/7032287")
KHAN = web("Khan Academy (free lessons and practice to recommend)", "https://www.khanacademy.org/")
LHTL = web("Learning How to Learn (Coursera, free to audit)", "https://www.coursera.org/learn/learning-how-to-learn")

S = []
S.append(step(1, "Online tutoring basics", "1-2 weeks",
    [("Core", ["What an online tutor does", "Kinds of tutoring: one-to-one, small group, doubt solving", "Working for an edtech company vs on your own",
               "Boards and exams students prepare for", "Choosing your subjects and classes", "Weekly schedule and available hours",
               "Professional conduct online"]),
     ("Advanced", ["Tutoring students abroad and time zones", "Tutoring adults and working professionals", "Spoken English and language tutoring",
                   "Exam coaching vs school support", "Rules and contracts of tutoring platforms", "Building a teaching niche"])],
    tips(["Pick two or three subjects and class ranges you can teach very well, and say so clearly.",
          "Teach two free trial classes to friends' children to see what works on video before you charge."],
         ["Saying yes to every subject and class level.", "Mixing personal and work chats on the same number without boundaries."],
         ["A clear one-line offer such as 'CBSE Class 9-10 Maths, one-to-one, evenings'", "Planning your week so you never cancel at the last minute"]),
    [KHAN, LHTL, yt("Khan Academy", "khanacademy"), yt("Edutopia", "edutopia")],
    note="Students and parents choose a tutor they trust. Reliability, clear teaching and steady progress matter more than fancy tools."))
S.append(step(2, "Subject mastery and diagnosing the learner", "3 weeks",
    [("Core", ["Knowing the syllabus of each board", "NCERT textbooks and exemplar problems", "Diagnostic test at the start",
               "Finding learning gaps and missing basics", "Common mistakes in your subject", "Setting goals with the student and parent",
               "Planning a course for one student"]),
     ("Advanced", ["Entrance exam patterns: JEE, NEET and others (overview)", "Olympiad and talent exam basics", "Learning profiles and pace",
                   "Prerequisite maps for a topic", "Revising your own subject regularly", "Keeping an error log for each student"])],
    tips(["Start every new student with a 20-minute diagnostic so you teach what they need, not what you assume.",
          "Solve the NCERT exemplar problems yourself before teaching a chapter."],
         ["Teaching Class 10 algebra to a student who still struggles with negative numbers.", "Promising a fixed score or rank."],
         ["A one-page gap map for a new student after the first session", "Explaining one idea three different ways"]),
    [NCERT, CBSE, web("National Testing Agency (JEE Main, NEET-UG, CUET)", "https://nta.ac.in/"), KHAN, yt("Khan Academy", "khanacademy")]))
S.append(step(3, "Tech setup and teaching tools", "1-2 weeks",
    [("Core", ["Laptop, headset and webcam basics", "Lighting and a quiet background", "Internet speed and a backup connection",
               "Zoom and Google Meet for teaching", "Screen sharing and annotation", "Digital whiteboards", "Graphics tablet for writing"]),
     ("Advanced", ["Recording sessions with consent", "OBS Studio basics", "Sharing notes as PDFs", "Google Classroom for homework",
                   "Keeping files organised in Google Drive", "Account security and meeting passwords"])],
    tips(["Test mic, camera, internet and whiteboard 10 minutes before every class.",
          "Keep a phone hotspot ready as a backup connection."],
         ["Writing with a mouse on a whiteboard; a cheap pen tablet is far clearer.", "Open meeting links anyone can join without a waiting room or password."],
         ["Switching to a backup connection in under a minute without losing the student", "A clean, readable whiteboard page for every session"]),
    [ZOOM, MEET, web("OBS Studio (free recording software)", "https://obsproject.com/"), web("Excalidraw (free online whiteboard)", "https://excalidraw.com/"),
     yt("Kevin Stratvert", "KevinStratvert")],
    milestone="Doubt-solving tutor, Trainee online tutor"))
S.append(step(4, "Planning online sessions", "2 weeks",
    [("Core", ["Session structure: warm-up, teach, practise, check", "Learning goal for every session", "Chunking a topic into small steps",
               "Worked examples then practice", "Homework that is short and useful", "Exit questions at the end", "Session notes after class"]),
     ("Advanced", ["Planning a 4-week course for a student", "Pacing for board exam timelines", "Revision and mock test plans",
                   "Group session plans for 5-10 students", "Making reusable slides and worksheets", "Bloom's levels in questions"])],
    tips(["Write one sentence before each class: 'By the end, the student can...'.", "Leave the last five minutes for a quick check and the next step."],
         ["Teaching for the full hour without the student solving anything.", "Giving 40 homework questions when 8 good ones are enough."],
         ["A 60-minute plan where the student solves more than half the time", "A 4-week plan the parent can follow week by week"]),
    [NCERT, DIKSHA, LHTL, yt("Edutopia", "edutopia")]))
S.append(step(5, "Engagement and online teaching methods", "3 weeks",
    [("Core", ["Keeping attention on video", "Asking good questions", "Retrieval practice", "Spaced repetition", "Getting the student to explain back",
               "Polls, chat and quick quizzes", "Encouragement and a growth mindset"]),
     ("Advanced", ["Breakout rooms for group classes", "Handling camera-off students", "Interleaving practice", "Gamified quizzes",
                   "Teaching shy or anxious students", "Fixing misconceptions"])],
    tips(["Ask the student to teach the idea back to you; gaps show up at once.", "Start each class with three quick questions from earlier topics."],
         ["Long monologues while the student stays silent.", "Saying 'this is easy'; it makes a struggling student feel worse."],
         ["A shy student who starts asking questions by week three", "A quick recall quiz that shows exactly what to revise"]),
    [LHTL, KHAN, yt("Edutopia", "edutopia"), yt("TED-Ed", "TEDEd")]))
S.append(step(6, "Assessment and progress tracking", "2 weeks",
    [("Core", ["Quick checks during a session", "Google Forms quizzes", "Chapter tests and mock papers", "Error analysis of a test",
               "Progress tracker sheet", "Monthly progress reports to parents", "Setting targets with the student"]),
     ("Advanced", ["Timed practice and exam strategy", "Question banks by topic and level", "Marks trends over time", "Reading board sample papers and marking schemes",
                   "Self-assessment by students", "Showing progress with simple charts"])],
    tips(["Sort every wrong answer into concept, calculation or careless errors; each needs a different fix.",
          "Send parents a short monthly report with marks, strengths and next steps."],
         ["Judging progress by how many chapters you covered.", "Only telling parents about marks when things go badly."],
         ["A tracker that shows a clear rise in chapter test scores", "Turning an error log into a revision plan"]),
    [FORMS, CBSE, web("Google Sheets Help", "https://support.google.com/docs/"), yt("Leila Gharani", "LeilaGharani")],
    milestone="Online Tutor, Subject Matter Expert (tutoring)"))
S.append(step(7, "Communication, boundaries and child safety", "1-2 weeks",
    [("Core", ["Talking to parents clearly", "Messaging etiquette on WhatsApp", "Session rules agreed at the start", "Professional boundaries with students",
               "Child safety rules for online classes", "Consent before recording", "Handling complaints and feedback"]),
     ("Advanced", ["Children's data and privacy basics (DPDP Act concepts)", "Platform safeguarding policies", "Cultural awareness with students abroad",
                   "Handling difficult conversations about progress", "Saying no politely", "Escalating a safety concern"])],
    tips(["Agree in writing on timings, fees, cancellation and recording before the first paid class.",
          "For a minor, keep a parent informed and keep all chats in channels the parent knows about."],
         ["Private social media chats with a child student.", "Recording or sharing sessions without consent."],
         ["A parent update that reassures and gives a clear next step", "Handling a complaint calmly and keeping the student"]),
    [web("Google Meet Help: safety and privacy", "https://support.google.com/meet/"), ZOOM, DIKSHA, yt("Edutopia", "edutopia")],
    note="Follow the platform's and parents' rules for minors. Report safety concerns to the parent or the platform as their policy says."))
S.append(step(8, "Running tutoring as a business", "2 weeks",
    [("Core", ["Setting your hourly rate", "Packages and monthly plans", "Free demo classes that convert", "Collecting fees by UPI and bank transfer",
               "Simple invoices and fee records", "Cancellation and reschedule policy", "Scheduling with Google Calendar"]),
     ("Advanced", ["Tutor profiles on marketplaces", "Getting reviews and referrals", "Simple tutor website or page", "Working with edtech companies as a tutor",
                   "Tracking income and hours", "Avoiding burnout"])],
    tips(["Price by value and market: check what tutors with your subject and experience charge in your city and online.",
          "Send a short written summary after every demo class with the plan and fee."],
         ["Under-pricing so much that you cannot give time to planning.", "Taking full-year fees in advance with no written refund terms."],
         ["A demo-to-paid conversion rate you track every month", "A waiting list from referrals alone"]),
    [web("Google Calendar Help", "https://support.google.com/calendar/"), web("Canva Design School (free)", "https://www.canva.com/designschool/"),
     yt("Ankur Warikoo", "warikoo", "Hindi"), yt("Khan Academy", "khanacademy")],
    milestone="Senior Online Tutor, Independent Tutor"))

S.append(projects_step([
    ("Recorded demo lesson", "Record a 15-minute online lesson on one topic with a warm-up, a worked example, practice on a digital whiteboard and an exit question. Write a short reflection."),
    ("Four-week course plan for one student", "For a made-up Class 9 student with a diagnostic score of 35%, write a 4-week plan: goals, weekly topics, homework, tests and the parent update format."),
    ("Topic question bank and quiz", "Build a 30-question bank on one chapter at three levels and a self-marking Google Forms quiz with feedback for each answer."),
    ("Tutor profile and fee sheet", "Write a tutor profile page, a fee and package sheet in ₹, a cancellation policy and a progress tracker template in Google Sheets."),
], "3-4 weeks", "Online Tutor, Subject Matter Expert (tutoring)",
    tips(["Use made-up students and marks only.", "Show the plan, the material and a short clip of you teaching."],
         ["Recording real children without written consent.", "Copying worksheets from paid books."],
         ["A demo clip that shows the student doing the thinking", "A fee sheet with clear terms parents can trust"]),
    [FORMS, web("OBS Studio (free recording software)", "https://obsproject.com/")]))
S.append(interview_step("Diagnose -> Goal -> Explain -> Practise -> Check -> Feedback -> Report",
    ["Subject knowledge test", "Live demo class", "Doubt-solving round", "Tech and setup check", "Parent or student situation questions", "Explaining your own projects"],
    tips(["Practise a 10-minute demo on a real video call and record it.", "Keep your camera, light and whiteboard ready for online interviews."],
         ["Talking for the whole demo without asking the student anything.", "Getting a basic subject question wrong because you did not revise."],
         ["Solving a doubt in two different ways when the first does not land", "Explaining how you track progress with a real sheet"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Teach students well over video calls: subject mastery, diagnosis, tech setup, planning, engagement, progress tracking, safe communication and running your tutoring work. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Find the gap, teach the step, check the progress.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Graduate or final-year student strong in a subject", "time": "3-4 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already gives home tuition or teaches in a school or coaching centre", "time": "6-8 weeks", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already tutors online for a platform or own students", "time": "4-5 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: start with doubt-solving and subject expert roles at edtech companies, or tutor a few younger students online, to build hours, reviews and confidence before you set your own rates.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Diagnose a student's gaps and plan a course", "Teach clearly on video with a whiteboard and good setup", "Keep students engaged with questions and practice",
               "Track progress and report to parents", "Keep online classes safe and professional", "Price, schedule and run your tutoring work"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("otbasic", [
    Q("e", "What is the main difference between one-to-one and group online tutoring?",
      "One-to-one fits one learner's pace; groups share a plan across students",
      ["One-to-one is only for adults, and groups are only for school children", "Groups never need a plan, while one-to-one always needs a written syllabus",
       "One-to-one is always recorded, while group sessions can never be recorded"], "Individual sessions adapt fully to one student."),
    Q("e", "A 'doubt-solving' tutor mainly...", "Answers specific questions students get stuck on",
      ["Teaches every chapter from the start for a full year", "Sets and marks the board exam papers", "Manages a school's timetable"],
      "Doubt solving is short, focused help on specific problems."),
    Q("e", "Which offer is clearest for a new tutor?", "CBSE Class 9-10 Maths, one-to-one, weekday evenings",
      ["All subjects, all classes, any board, online or offline, at any time", "Maths and more for anyone who wants it", "Best tuition, guaranteed results"],
      "A clear subject, level and format help parents decide."),
    Q("e", "Which habit matters most for keeping students?", "Starting every class on time, prepared",
      ["Using the newest and most costly webcam", "Teaching only on weekends", "Giving the most homework"],
      "Reliability builds trust faster than tools."),
    Q("m", "You tutor a student in Dubai, which is 1 hour 30 minutes behind India. A class at 7:00 pm in Dubai is what time in India?", "8:30 pm",
      ["5:30 pm", "8:00 pm", "9:00 pm"], "India (UTC+5:30) is 1.5 hours ahead of Dubai (UTC+4), so 7:00 pm + 1:30 = 8:30 pm."),
    Q("m", "A parent asks you to teach Physics, Chemistry, Maths and Biology for JEE and NEET together. You are strong only in Maths. What is best?",
      "Offer Maths and suggest they find a specialist for the other subjects",
      ["Take all four and learn the other subjects as you go along", "Take all four but charge a lower fee for the weaker ones",
       "Refuse to teach any subject at all, because you cannot cover every one of them well"], "Teach what you can teach well; be honest about the rest."),
    Q("m", "An edtech company offers you work as a part-time tutor. What should you check first?",
      "Pay per hour or session, schedule rules, payment timeline and the contract terms",
      ["How popular its app looks and how many ads it runs on TV and YouTube every month", "Whether it gives you a free laptop", "How many followers it has online"],
      "Know how and when you are paid and what you agree to."),
    Q("m", "Which professional rule should you set for online classes?", "Same start time, camera on for you, and a plan shared before class",
      ["Join from wherever you are, even while travelling", "Keep your phone on and reply to parents' messages during class so nobody waits", "Change timings each week as you like"],
      "A steady, focused routine shows professionalism."),
    Q("h", "You can teach 20 hours a week and want to keep 25% of that time for planning and marking. How many paid teaching hours can you offer?", "15 hours",
      ["16 hours", "5 hours", "18 hours"], "25% of 20 = 5 hours for planning, so 20 - 5 = 15.", chk="20 - F(25, 100) * 20"),
    Q("h", "A platform's rules say tutors must not take students off the platform. A student's parent asks to pay you directly. What do you do?",
      "Follow the agreement you signed and politely explain the platform's rule",
      ["Agree quietly, since direct payment saves the parent money and nobody needs to know", "Agree only if the parent pays the full year in advance",
       "Tell the parent the platform is unsafe so they move to you"], "Keep to the terms you agreed; it protects your reputation."),
])
QS["s2"] = ("otdiag", [
    Q("e", "Why give a diagnostic test to a new student?", "To find what they already know and where the gaps are",
      ["To decide how much to charge them", "To rank them against all your other students in the same class", "To fill the first session"], "Diagnosis tells you where to start."),
    Q("e", "NCERT exemplar books are useful because they...", "Give extra, deeper practice questions on NCERT chapters",
      ["Contain the actual board exam paper for the coming year", "Replace the NCERT textbook completely", "Are only for teachers, not students"],
      "Exemplars give higher-order practice aligned to NCERT."),
    Q("e", "Which agency conducts JEE Main and NEET-UG?", "National Testing Agency (NTA)", ["CBSE", "NCERT", "UGC"],
      "NTA conducts JEE Main, NEET-UG and CUET-UG."),
    Q("e", "What is a 'learning gap'?", "A skill from an earlier class the student never fully learnt",
      ["A break between two tuition sessions", "The gap between two board exams", "The time a student takes off for family holidays and festivals"],
      "Gaps in basics block later topics."),
    Q("m", "A Class 10 student can't solve quadratic equations. The diagnostic shows weak factorisation. What should you teach first?", "Factorisation practice, then quadratics",
      ["Quadratic formula only, and skip factorisation", "The next chapter to stay on schedule", "More quadratic problems of the same type"],
      "Fix the prerequisite before the target skill."),
    Q("m", "Which goal is best to agree with a student and parent?", "Raise chapter test scores from 40% to 65% in 8 weeks",
      ["Become the class topper this year and beat every classmate", "Study harder and be more serious", "Finish the book quickly"],
      "A specific, measurable, time-bound goal is easy to track."),
    Q("m", "A student's diagnostic shows 12 of 30 questions right. What is the score in percent?", "40%",
      ["36%", "12%", "60%"], "12 / 30 = 40%.", chk="F(12, 30) * 100"),
    Q("m", "What is an error log?", "A record of each mistake, its type and the fix, used for revision",
      ["A list of every time the internet failed during a class, for refunds", "The list of late fee payments", "A file of students who missed classes"],
      "Error logs make revision targeted."),
    Q("h", "A parent asks you to guarantee a 95% score in the board exam. What is the best reply?",
      "Explain your plan and how you will track progress, but do not promise a fixed score",
      ["Promise 95% so the parent signs up today, and adjust the plan later if needed", "Promise 90% to be safe and charge more", "Refuse to teach unless the child scores 80% now"],
      "Outcomes depend on many factors; promise effort and a clear plan."),
    Q("h", "A student's chapter test scores were 45, 52 and 61 over three weeks. What is the average weekly gain?", "8 marks",
      ["16 marks", "7 marks", "9 marks"], "(61 - 45) / 2 intervals = 8.", chk="F(61 - 45, 2)"),
])
QS["s3"] = ("ottech", [
    Q("e", "What improves how clearly a student hears you?", "A headset or a separate microphone",
      ["A brighter screen", "A bigger monitor", "A faster processor and a cooling fan"], "Audio quality matters most in online teaching."),
    Q("e", "Where should the main light be when you are on camera?", "In front of you, facing you", ["Directly behind you", "Above the camera, pointing up", "Off, to save power"],
      "Light behind you turns you into a silhouette."),
    Q("e", "What is a graphics tablet used for in online tutoring?", "Writing and drawing clearly on a digital whiteboard",
      ["Making video calls without a laptop", "Charging the laptop faster", "Recording sound"], "Pen input is far clearer than writing with a mouse."),
    Q("e", "Before a meeting link goes out, which setting keeps strangers out?", "Waiting room or a meeting passcode",
      ["Turning off your own camera", "Using a dark background", "Sharing the link on social media"], "Control who can join."),
    Q("m", "Your internet drops in the middle of a class. What is the best plan?", "Switch to a phone hotspot, rejoin and message the parent at once",
      ["End the class and charge for the full hour", "Wait silently until the internet returns, however long it takes",
       "Ask the student to restart their laptop since the problem must be theirs"], "Keep a backup ready and communicate."),
    Q("m", "Which setup is best for screen-sharing a worksheet?", "Share only the window with the worksheet, with notifications off",
      ["Share the whole desktop with all chats and email open so nothing is hidden", "Hold the paper up to the webcam", "Send a photo after the class ends"],
      "Share only what is needed; hide private messages."),
    Q("m", "Before recording a session with a minor, what do you need?", "The parent's clear permission, and the student told it is recorded",
      ["Nothing, since it is your own class", "Only the student's verbal OK", "Permission from your friends who tutor"],
      "Recording needs consent; for minors, from the parent."),
    Q("m", "A 1-hour class needs about 2 Mbps upload for HD video. Your connection gives 8 Mbps upload. How many such streams could it carry in theory?", "4 streams",
      ["2 streams", "6 streams", "16 streams"], "8 / 2 = 4.", chk="F(8, 2)"),
    Q("h", "Your student cannot see your whiteboard writing clearly. What is the best fix?",
      "Use a pen tablet, larger thicker strokes and a plain background",
      ["Write faster so you can fit more on each page", "Switch off video to save bandwidth for the board",
       "Ask the student to move closer to their screen and turn up its brightness"], "Readable writing matters more than speed."),
    Q("h", "Which is the safest way to store students' worksheets and reports?",
      "In a password-protected cloud drive with sharing limited to each student",
      ["On a shared drive link that anyone with the link can open", "In a public folder so parents can find them easily",
       "In the family WhatsApp group so that nothing gets lost and everyone can see"], "Limit access to the people who need each file."),
])
QS["s4"] = ("otplan", [
    Q("e", "Which session structure works best?", "Warm-up, teach, practise, check, homework",
      ["Teach for the whole hour, then give homework at the end", "Homework review for the whole hour", "Practice only, no explanation at all"],
      "A balanced flow keeps the student active."),
    Q("e", "What is a 'chunk' when planning a lesson?", "A small piece of the topic taught and practised before the next",
      ["A long block of theory taught all at once before any practice", "The fee for a group of classes", "The break between sessions"],
      "Small steps reduce overload."),
    Q("e", "What is the purpose of exit questions at the end of a session?", "To check what the student learnt today",
      ["To fill the remaining minutes", "To set the fee for next month", "To test topics from next year"], "They show what to fix next time."),
    Q("e", "Which homework is usually best?", "Eight well-chosen questions on today's topic",
      ["Forty questions from any chapter", "Copying the whole chapter into a notebook neatly", "No homework ever, in any session"],
      "Short, focused practice is more likely to be done well."),
    Q("m", "In 'worked example then practice', what should the student do after watching a worked example?", "Try a similar problem on their own",
      ["Watch three more examples before trying anything", "Copy the solution into their notebook", "Move to a different chapter"],
      "Practice right after an example builds the skill."),
    Q("m", "A 60-minute session: 5 min warm-up, 15 min teaching, 30 min practice, 10 min check and wrap-up. What share of the time is student practice?", "50%",
      ["30%", "25%", "60%"], "30 / 60 = 50%.", chk="F(30, 60) * 100"),
    Q("m", "The board exam is 12 weeks away, with 6 chapters left and 2 weeks for revision. How many weeks per chapter can you plan?", "About 1.7 weeks",
      ["About 2 weeks", "About 1.2 weeks", "About 2.4 weeks"], "(12 - 2) / 6 = 10 / 6, about 1.7 weeks.", chk="F(12 - 2, 6)"),
    Q("m", "What should session notes after class include?", "What was covered, what the student found hard and the next step",
      ["Only the date and fee received", "A copy of every slide used", "The student's marks from last year"],
      "Notes help you plan and update parents."),
    Q("h", "You teach a group of 8 students with mixed levels. Which plan works best?",
      "A short common explanation, then levelled practice sets with you checking in",
      ["Teach only at the level of the strongest student so the class moves fast", "Teach only at the level of the weakest student",
       "Let each student study alone with no explanation"], "Common input plus levelled practice serves the range."),
    Q("h", "Which learning goal for one session is best written?", "The student can solve two-step linear equations with no help",
      ["The student will know linear equations well enough", "Cover linear equations in today's session", "Do the linear equations chapter"],
      "An observable action and a clear standard."),
])
QS["s5"] = ("otengage", [
    Q("e", "What is retrieval practice?", "Recalling information from memory, for example a quick quiz",
      ["Reading the same notes again and again until they feel familiar", "Highlighting key lines in the book", "Watching the same video twice"],
      "Pulling information from memory strengthens it."),
    Q("e", "Spaced repetition means...", "Revising a topic at growing intervals over time",
      ["Revising everything in one long sitting the night before the exam", "Leaving space between lines in notes", "Studying one topic for six hours non-stop"],
      "Spacing beats cramming for long-term memory."),
    Q("e", "Which question best checks understanding?", "'Why did you take the LCM here?'",
      ["'Did you understand?'", "'Is that clear to everyone now?'", "'Shall we move on?'"],
      "Ask the student to explain; yes/no questions hide gaps."),
    Q("e", "What is a growth mindset message?", "'You can get better at this with practice and the right strategy.'",
      ["'Some people are just not maths people.'", "'You are so smart, you don't need to try.'", "'This is easy; everyone gets it.'"],
      "Praise effort and strategy, not fixed talent."),
    Q("m", "A student keeps the camera off and answers in one word. What should you try first?",
      "Ask short, easy questions in chat, use a poll and give specific praise",
      ["Insist the camera stays on or the class ends", "Complain to the parent after the first class",
       "Teach without asking anything at all, so the student feels comfortable and safe"], "Build comfort with low-pressure participation."),
    Q("m", "What is interleaving?", "Mixing different types of problems in one practice set",
      ["Doing one type of problem fifty times in a row before moving on", "Switching tutors every week", "Teaching two students at once"],
      "Mixing helps students choose the right method."),
    Q("m", "A student believes multiplying always makes a number bigger. What is the best way to fix this?",
      "Show a case that breaks it, like 6 x 0.5, then discuss why",
      ["Tell them they are wrong and move to the next topic", "Ask them to memorise the correct rule ten times",
       "Avoid decimals until the board exam is over"], "A counterexample makes the misconception visible."),
    Q("m", "In a group of 6, which tool helps every student answer at once?", "A poll or a quick quiz all students answer",
      ["Asking one student to read aloud", "A long explanation with no pause", "Sharing your screen only"],
      "Everyone responds, so you see who needs help."),
    Q("h", "A recall quiz at the start of class shows 3 of 5 answers wrong on last week's topic. What should you do?",
      "Spend part of today fixing those gaps before the new topic",
      ["Ignore it and teach the new topic as planned", "Give the same quiz again and again until all five answers come out right",
       "Tell the parent the student is not studying"], "Use the evidence to adjust the plan."),
    Q("h", "With spaced repetition, you revise a topic 1 day, 3 days, 7 days and 14 days after teaching it. On which day after teaching is the fourth revision?", "Day 14",
      ["Day 25", "Day 7", "Day 21"], "The fourth gap in the list is 14 days after teaching.", chk="14"),
])
QS["s6"] = ("otprog", [
    Q("e", "What is the main purpose of a progress tracker sheet?", "To see a student's scores and skills change over time",
      ["To record only fee payments", "To list every topic in the syllabus", "To store class recordings"], "Trends guide planning and parent updates."),
    Q("e", "In error analysis, a mistake like writing 7 x 8 = 54 is usually a...", "Calculation or careless error",
      ["Concept error", "Reading error", "Time-management error"], "The method is fine; the arithmetic slipped."),
    Q("e", "How often is a short progress report to parents useful?", "Monthly, plus a quick note when something changes",
      ["Only at the end of the year", "Only when the student fails", "Every hour during class"], "Regular, short updates build trust."),
    Q("e", "Which is a good use of Google Forms in tutoring?", "A self-marking quiz with feedback",
      ["Collecting the student's bank PIN", "Hosting the live video class", "Storing recorded videos"], "Forms quizzes give quick, automatic feedback."),
    Q("m", "A student scored 18/40, then 24/40, then 30/40 in three tests. What is the percentage rise from the first to the third test?", "30 percentage points",
      ["12 percentage points", "15 percentage points", "40 percentage points"], "45% to 75% is a rise of 30 points.", chk="F(30, 40) * 100 - F(18, 40) * 100"),
    Q("m", "A student loses marks by not finishing papers. What helps most?", "Timed practice and a plan for which questions to attempt first",
      ["More chapter reading at home", "Writing longer answers to every question so more marks are earned", "Skipping all mock tests"], "Exam strategy is a skill to practise."),
    Q("m", "Which monthly report line is most useful to a parent?", "Chapter test average rose from 52% to 68%; algebra word problems still need work",
      ["Your child is doing fine overall", "Classes are going on as planned", "Covered three chapters this month"],
      "Specific numbers and one next step."),
    Q("m", "Error analysis shows most mistakes are concept errors in one chapter. What is the next step?", "Reteach the concept a different way, then give fresh practice",
      ["Give a longer test on the same chapter", "Move ahead so the syllabus is finished", "Tell the student to read the chapter again alone"],
      "Concept errors need reteaching, not just more tests."),
    Q("h", "A student's last four test scores are 55, 60, 58 and 67 out of 100. What is the average?", "60",
      ["58", "62", "65"], "(55 + 60 + 58 + 67) / 4 = 240 / 4 = 60.", chk="F(55 + 60 + 58 + 67, 4)"),
    Q("h", "In a 25-question quiz, a student gets 4 concept errors, 3 careless errors and 1 unattempted. What is the score out of 25?", "17",
      ["21", "18", "24"], "25 - (4 + 3 + 1) = 17.", chk="25 - (4 + 3 + 1)"),
])
QS["s7"] = ("otsafe", [
    Q("e", "When tutoring a minor online, who should know about class timings and chats?", "The parent or guardian",
      ["Only the student", "Nobody else", "The student's classmates"], "Parents should be informed and involved."),
    Q("e", "Which messaging habit is professional?", "Replying in set hours with short, clear messages",
      ["Sending late-night voice notes", "Messaging the student on personal social media when it is more convenient", "Forwarding jokes and memes"],
      "Set clear communication hours."),
    Q("e", "What should be agreed in writing before the first paid class?", "Timings, fees, cancellation rules and recording consent",
      ["Only the student's favourite subject", "The student's past marks for all years", "Your personal social media handles"],
      "Clear terms prevent disputes."),
    Q("e", "If a student shares something that worries you about their safety, what should you do?",
      "Stay calm, listen and pass it to the parent or the platform's safeguarding contact as their policy says",
      ["Promise to keep it secret", "Post about it online", "Ignore it because it is not about studies"],
      "Follow the safeguarding process; never promise secrecy."),
    Q("m", "Under India's DPDP Act, 2023, what is generally needed before processing a child's personal data?", "Verifiable consent of a parent or guardian",
      ["Only the child's own consent", "No consent if the data is for tutoring", "Consent from the child's school principal"],
      "The Act requires verifiable parental consent for children's data."),
    Q("m", "A parent complains that their child is not improving. What should you do first?", "Listen, share the tracker and agree on a revised plan",
      ["Blame the child for not studying", "Offer a full refund immediately and stop the classes to avoid an argument", "Ignore the message until next month"],
      "Use evidence and a plan to rebuild trust."),
    Q("m", "A 16-year-old student sends you a friend request on a personal social media account. What do you do?",
      "Politely decline and keep contact on the agreed class channels",
      ["Accept it to build rapport", "Accept but keep the account private", "Accept only after the exams"],
      "Keep professional boundaries with students."),
    Q("m", "A student abroad celebrates a festival you don't know. What is the best approach?", "Show respect, ask politely and adjust the schedule if needed",
      ["Ignore it and keep the class as planned", "Tell them Indian festivals matter more and keep the class as usual", "Cancel the course"],
      "Cultural respect keeps students comfortable."),
    Q("h", "A parent asks you to share another student's progress report to compare. What should you do?",
      "Decline; each student's data is private and shared only with their own family",
      ["Share it without the name", "Share it since both are your students", "Share it if the parent pays extra"],
      "Never share one student's data with another family."),
    Q("h", "Your policy says cancellations with less than 12 hours' notice are charged at 50%. A ₹600 class is cancelled 4 hours before. What is charged?", "₹300",
      ["₹600", "₹150", "₹0"], "Less than 12 hours' notice, so 50% of ₹600 = ₹300.", chk="F(50, 100) * 600"),
])
QS["s8"] = ("otbiz", [
    Q("e", "What is a free demo class for?", "To let the student and parent see your teaching before they pay",
      ["To teach the full syllabus for free", "To test the student's internet only", "To collect advance fees"],
      "A good demo shows your method and builds trust."),
    Q("e", "Which payment method is common for tuition fees in India?", "UPI", ["Cheque by post only", "Foreign travel cards only", "Cash sent by courier"],
      "UPI is fast and easy to track."),
    Q("e", "What should a simple tuition invoice include?", "Student name, sessions, rate, total and payment details",
      ["Only the total amount", "The student's school marks", "Your personal ID card copy"], "Clear invoices avoid confusion."),
    Q("e", "Why have a written cancellation policy?", "So both sides know what happens when a class is missed",
      ["To charge parents for every holiday", "To avoid planning classes", "Because platforms require 24-hour classes"],
      "Clear rules reduce disputes."),
    Q("m", "You charge ₹500 an hour and teach 16 hours a week. What is your income in a 4-week month?", "₹32,000",
      ["₹8,000", "₹20,000", "₹64,000"], "500 x 16 x 4 = ₹32,000.", chk="500 * 16 * 4"),
    Q("m", "A monthly package is 12 classes for ₹5,400. What is the price per class?", "₹450",
      ["₹540", "₹400", "₹500"], "5,400 / 12 = ₹450.", chk="F(5400, 12)"),
    Q("m", "You gave 20 demo classes this month and 7 became paying students. What is the demo conversion rate?", "35%",
      ["20%", "7%", "13%"], "7 / 20 = 35%.", chk="F(7, 20) * 100"),
    Q("m", "Which tutor profile line is most convincing?", "Taught 40+ CBSE Class 10 students online since 2023; average rise of 18 marks",
      ["Very passionate and hardworking tutor", "Best tutor for all subjects", "Experienced and dedicated tutor in teaching and learning for all boards"],
      "Specific, checkable results stand out."),
    Q("h", "You raise your rate from ₹400 to ₹500 an hour and lose 2 of your 20 weekly hours. What is the change in weekly income?", "₹1,000 more",
      ["₹2,000 more", "₹200 less", "₹1,000 less"], "Before 400 x 20 = 8,000; after 500 x 18 = 9,000; +₹1,000.", chk="500 * 18 - 400 * 20"),
    Q("h", "You teach 30 hours a week and feel exhausted, and quality is slipping. What is the best move?",
      "Cut to a sustainable load, raise rates slightly and keep time for planning",
      ["Add more students to earn extra now, and plan to rest after the board exams", "Skip planning to save time", "Cancel classes at the last minute when tired"],
      "Protecting quality protects your reputation and income."),
])
QS["s9"] = ("otproj", [
    Q("e", "What makes a tutoring demo video strong?", "A clear goal, a worked example, student practice and a check at the end",
      ["Fancy transitions and music", "Talking for 15 minutes without pause", "Only slides read aloud"], "Show how you teach, not just how you talk."),
    Q("m", "Which line best describes a course plan project?", "4-week plan to lift a Class 9 student from 35% to 60% with weekly tests and parent updates",
      ["Made a course plan", "Plan for a student", "Know how to plan classes"], "Specific, measurable and easy to check."),
    Q("e", "What kind of student data belongs in your portfolio project files?", "Made-up students and marks only",
      ["Your real tuition students' marks", "Parents' phone numbers", "Recordings of real children"], "Protect privacy."),
    Q("m", "How should you present your question bank in an interview?", "Show levels, coverage of the chapter and how feedback helps learning",
      ["Say how many hours it took", "Only show the cover page", "Read all 30 questions aloud"], "Explain the design, not just the size."),
    Q("h", "An interviewer asks what you would improve in your demo lesson. What is the best answer?",
      "Name one real gap, such as too little student talk, and how you would fix it",
      ["Nothing, it was perfect", "Blame the internet", "Change the topic"], "Honest reflection shows growth."),
])

TASKS = {
    "s1": ["Write your one-line tutoring offer (subject, classes, board, format, hours) and a weekly schedule with fixed slots.",
           "List three edtech companies or tutoring platforms that hire for your subject and note their pay model and hours."],
    "s2": ["Make a 20-minute diagnostic test for one class and subject, with a marking key and a gap map template.",
           "Solve 15 NCERT exemplar problems from one chapter and keep an error log of your own mistakes."],
    "s3": ["Set up your teaching corner: test light, mic, camera and whiteboard, and record a 2-minute clip to check quality.",
           "Practise a full mock class on Zoom or Google Meet with a friend: waiting room, screen share, whiteboard and a backup hotspot."],
    "s4": ["Write a 60-minute session plan with a goal, timings, worked examples, practice and three exit questions.",
           "Write a 4-week plan for a made-up student with weekly goals, homework and a test."],
    "s5": ["Make a 5-question recall quiz for the start of class and a 3-question poll for a group session.",
           "List five common misconceptions in your subject and a counterexample or activity to fix each."],
    "s6": ["Build a progress tracker in Google Sheets with test scores, error types and a line chart.",
           "Write a monthly progress report for a made-up student: scores, strengths, gaps and the next month's plan."],
    "s7": ["Write your session rules and terms: timings, communication hours, cancellation, recording consent and safety rules for minors.",
           "Write how you would reply to a parent complaint about slow progress, using data from a tracker."],
    "s8": ["Make a fee sheet in ₹ with an hourly rate, two packages and a cancellation policy, and a simple invoice template.",
           "Write a tutor profile for a marketplace or your own page, and a follow-up message to send after a demo class."],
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
