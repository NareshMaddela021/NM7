#!/usr/bin/env python3
"""School Teacher: writes the roadmap and quiz JSON.

python3 scripts/paths/school-teacher.py            write both files
python3 scripts/paths/school-teacher.py --verify   also check every number question by computing it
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


ROLE = "school-teacher"
TITLE = "School Teacher"

# ---------------------------------------------------------------- roadmap

NCERT = web("NCERT: textbooks, NCF documents and teacher resources", "https://ncert.nic.in/")
CBSE = web("CBSE: circulars, curriculum and sample papers", "https://www.cbse.gov.in/")
DIKSHA = web("DIKSHA: free teacher courses and e-content (Government of India)", "https://diksha.gov.in/")
NEP = web("National Education Policy 2020 (Ministry of Education)", "https://www.education.gov.in/")
CTET = web("CTET official site (CBSE)", "https://ctet.nic.in/")
SWAYAM = web("SWAYAM: free teacher education courses", "https://swayam.gov.in/")

S = []
S.append(step(1, "Teaching as a career and the Indian school system", "2 weeks",
    [("Core", ["What a school teacher does in a day", "School stages: pre-primary to senior secondary", "Boards: CBSE, ICSE and state boards",
               "Government, aided and private schools", "Teacher posts: PRT, TGT and PGT", "Qualifications: D.El.Ed and B.Ed",
               "Teacher eligibility tests: CTET and state TETs"]),
     ("Advanced", ["NEP 2020 key ideas for teachers", "The 5+3+3+4 school structure", "NCF for school education basics",
                   "Right to Education Act basics", "Foundational literacy and numeracy (NIPUN Bharat)", "Professional ethics for teachers"])],
    tips(["Read the NEP 2020 school chapters once; interview panels often ask what it changes for a classroom teacher.",
          "Visit or volunteer in one school and note how the day is split: classes, duties, corrections and meetings."],
         ["Thinking teaching is only about knowing the subject well.", "Ignoring which board and posts (PRT, TGT, PGT) your degree fits."],
         ["Explaining the 5+3+3+4 structure with an example from your own subject", "Knowing which TET and posts you are eligible for today"]),
    [NEP, NCERT, CTET, yt("Edutopia", "edutopia")],
    note="Most schools hire for a subject and a level. Know your subject, the board's syllabus and the posts your degree allows."))
S.append(step(2, "Child development and pedagogy", "3-4 weeks",
    [("Core", ["Growth and development stages", "Piaget's stages of cognitive development", "Vygotsky and the zone of proximal development",
               "Scaffolding", "Constructivism and learning by doing", "Motivation: intrinsic and extrinsic", "Individual differences among learners"]),
     ("Advanced", ["Kohlberg's stages of moral development", "Gardner's multiple intelligences", "Bruner and the spiral curriculum",
                   "Gender and social context in learning", "Language and thought", "Child-centred and progressive education"])],
    tips(["Link each theory to one classroom move, for example ZPD -> give a hint, not the answer.",
          "Child development and pedagogy is a full section of CTET and most TETs; practise it with real classroom cases."],
         ["Memorising theorist names and years without knowing what they mean for teaching.", "Labelling children as weak or slow in front of others."],
         ["Planning a hint ladder for a hard sum so each child gets just enough help", "Spotting why a child is bored and changing the task, not blaming the child"]),
    [DIKSHA, SWAYAM, web("Learning How to Learn (Coursera, free to audit)", "https://www.coursera.org/learn/learning-how-to-learn"),
     yt("Edutopia", "edutopia"), yt("TED-Ed", "TEDEd")]))
S.append(step(3, "Curriculum and lesson planning", "3 weeks",
    [("Core", ["Reading the syllabus and NCERT textbooks", "Learning outcomes for each chapter", "Bloom's taxonomy for objectives",
               "Writing a lesson plan", "The 5E lesson model", "Year plan and monthly pacing", "Teaching-learning material (TLM)"]),
     ("Advanced", ["Backward design: outcome first", "Activity-based and experiential learning", "Art-integrated and toy-based learning",
                   "Linking topics across subjects", "Planning for mixed-ability classes", "Unit plans and chapter planning"])],
    tips(["Start every plan from what children should be able to do by the end, then pick the activity.",
          "Keep a simple plan template: outcome, warm-up, teach, practise, check, homework."],
         ["Plans that only list textbook pages to cover.", "Spending 40 minutes talking with no time for children to practise."],
         ["A 35-minute lesson where every child speaks or writes at least once", "A year plan that leaves time for revision before exams"]),
    [NCERT, web("NCERT learning outcomes and e-textbooks (ePathshala)", "https://epathshala.nic.in/"), DIKSHA, yt("Edutopia", "edutopia")],
    milestone="Trainee Teacher, Assistant Teacher (with the required degree)"))
S.append(step(4, "Classroom teaching and management", "3 weeks",
    [("Core", ["Starting a class well", "Explaining with examples and stories", "Questioning and wait time", "Group work and pair work",
               "Classroom routines and rules", "Positive discipline", "Managing time in a period"]),
     ("Advanced", ["Large classes and multigrade teaching", "Handling disruptive behaviour calmly", "Using the blackboard well",
                   "Voice, body language and movement", "Peer learning and student leaders", "Reflective teaching journal"])],
    tips(["Set two or three routines in the first week (entry, materials, hand-raising) and practise them daily.",
          "After asking a question, wait three to five seconds before taking an answer."],
         ["Shouting or using punishment; corporal punishment is banned and harms children.", "Asking only the front-bench students to answer."],
         ["A class of 45 that settles in under two minutes", "A group task where every child has a clear role"]),
    [DIKSHA, web("Microsoft Learn Educator Center (free courses)", "https://learn.microsoft.com/en-us/training/educator-center/"),
     yt("Edutopia", "edutopia"), yt("TED-Ed", "TEDEd")]))
S.append(step(5, "Assessment and evaluation", "3 weeks",
    [("Core", ["Formative and summative assessment", "Questioning and exit tickets", "Making a question paper blueprint",
               "MCQs, short and long answer questions", "Competency-based questions", "Rubrics for projects and writing", "Marking fairly and giving feedback"]),
     ("Advanced", ["Holistic progress card ideas (NEP and PARAKH)", "Analysing results to find gaps", "Remedial teaching plans",
                   "Self and peer assessment", "Portfolios of student work", "Board exam pattern and sample papers"])],
    tips(["Use a two-minute exit ticket at the end of each class to see who needs help tomorrow.",
          "Write feedback that says what is right, what to fix and how, not just a mark."],
         ["Tests that only check memory of textbook lines.", "Returning papers weeks later when the class has moved on."],
         ["A blueprint that balances chapters, marks and difficulty", "A remedial group plan built from one test's results"]),
    [CBSE, NCERT, DIKSHA, yt("Edutopia", "edutopia")],
    milestone="Primary Teacher (PRT), Subject Teacher"))
S.append(step(6, "Digital tools in the classroom", "2-3 weeks",
    [("Core", ["Smart boards and projectors", "Google Classroom basics", "Google Forms quizzes", "Making slides that teach",
               "DIKSHA and QR-coded textbooks", "Educational videos: choosing and using them", "Cyber safety for students"]),
     ("Advanced", ["Canva for worksheets and charts", "Microsoft Teams and OneNote for teachers", "Using AI tools carefully for planning",
                   "Simple simulations and virtual labs", "Recording short lesson videos", "School ERP and attendance apps"])],
    tips(["Use one tool well rather than five tools badly; Google Classroom plus Forms covers most needs.",
          "Check every video fully before showing it in class."],
         ["Reading slides aloud word for word.", "Sharing children's photos or marks in public groups."],
         ["A self-marking Forms quiz with instant feedback", "A flipped lesson with a 5-minute video watched at home"]),
    [web("Google for Education: Teacher Center (free training)", "https://edu.google.com/"), DIKSHA,
     web("Microsoft Learn Educator Center (free courses)", "https://learn.microsoft.com/en-us/training/educator-center/"),
     yt("Google for Education", "GoogleforEducation"), yt("Kevin Stratvert", "KevinStratvert")]))
S.append(step(7, "Inclusive classrooms, wellbeing and child safety", "2-3 weeks",
    [("Core", ["Inclusive education basics", "Children with special needs (CWSN) in class", "Signs a child may need extra support",
               "Working with special educators and counsellors", "Bullying: prevention and response", "Child protection policy and reporting",
               "Social-emotional learning"]),
     ("Advanced", ["Learning disabilities awareness: dyslexia, dyscalculia, dysgraphia", "Universal Design for Learning", "Gender-fair and respectful classrooms",
                   "Exam stress and wellbeing", "Online safety and cyberbullying", "Keeping student records confidential"])],
    tips(["Notice and record patterns (for example a child who avoids reading aloud) and share them with the school counsellor or special educator.",
          "Know your school's child protection policy and who the designated person is before you need it."],
         ["Diagnosing a child yourself; teachers observe and refer, specialists assess.", "Handling a child safety concern alone or keeping it secret."],
         ["Adapting one worksheet three ways for different needs", "Responding to a bullying report the same day, by the policy"]),
    [DIKSHA, NCERT, SWAYAM, yt("Edutopia", "edutopia")],
    note="Teachers observe, support and refer. Medical or psychological assessment is done by qualified professionals."))
S.append(step(8, "Parents, school work and growing as a teacher", "2 weeks",
    [("Core", ["Parent-teacher meetings", "Writing report card remarks", "Class teacher duties and records", "Communicating with parents on apps",
               "Co-curricular activities and events", "Working with the principal and colleagues", "Preparing for CTET or state TET"]),
     ("Advanced", ["Continuous professional development (50 hours a year)", "Demo lessons for interviews", "Mentoring new teachers",
                   "Action research in the classroom", "Handling parent complaints", "Planning school exams and invigilation"])],
    tips(["Start every parent meeting with one real strength of the child, then one thing to work on together.",
          "Keep a running record of each child's work so report remarks are specific."],
         ["Comparing a child with siblings or classmates in front of parents.", "Promising marks or results you cannot control."],
         ["A PTM where parents leave with two clear things to do at home", "A demo lesson that wins the interview panel in 15 minutes"]),
    [CTET, NEP, DIKSHA, yt("Edutopia", "edutopia")],
    milestone="Trained Graduate Teacher (TGT), Class Teacher"))

S.append(projects_step([
    ("Unit plan with five lesson plans", "Pick one chapter from an NCERT textbook for your subject and class. Write learning outcomes, a 5-lesson unit plan with 5E lessons, TLM and homework."),
    ("Question paper with blueprint and rubric", "Make a 40-mark chapter test with a blueprint (chapters, marks, Bloom levels), a marking scheme and a rubric for one long answer."),
    ("Recorded demo lesson", "Record a 15-minute demo lesson with a warm-up, explanation, questions and an exit ticket, and write a one-page reflection on what to improve."),
    ("Remedial plan from test data", "Use made-up marks for a class of 30 in a sheet, find the three weakest skills, group the children and write a two-week remedial plan."),
], "4 weeks", "School Teacher (PRT or TGT), Subject Teacher",
    tips(["Use made-up student names and marks; never real children's data.", "Show the plan, the material and the reasoning, not only a nice file."],
         ["Copying lesson plans from the internet without changing them.", "Real photos or videos of children in shared links."],
         ["A demo video that shows children's thinking, not just your talk", "A remedial plan backed by clear numbers"]),
    [NCERT, DIKSHA]))
S.append(interview_step("Learning outcome -> Activity -> Questions -> Check understanding -> Feedback -> Reflection",
    ["Subject knowledge test", "Pedagogy and child development questions", "Demo lesson", "Classroom situation questions",
     "Principal or management interview", "Explaining your own projects"],
    tips(["Practise a 10-minute demo lesson in front of a friend and time it.", "Answer situation questions with what you do first, then how you follow up."],
         ["Lecturing for the whole demo with no questions to the class.", "Saying you will punish or shame students in situation questions."],
         ["Turning a panel question into a mini activity on the spot", "Linking your answer to NEP 2020 ideas naturally"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Teach children well in an Indian school: child development, lesson planning, classroom management, assessment, digital tools, inclusion and child safety, parents and TET preparation. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Every child can learn; plan so that each one does.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.Ed or D.El.Ed student or graduate, or a graduate planning to teach", "time": "4-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already teaching, tutoring or working as an assistant teacher", "time": "2-3 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already a full-time school teacher", "time": "6-8 weeks", "known": ["s1", "s2"]},
    ],
    "freshersTip": "Tip for freshers: most schools need a B.Ed (or D.El.Ed for primary) and a TET pass for regular posts. While you study, take substitute, assistant teacher, tutoring or edtech teaching work to build classroom practice.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Plan lessons and units from learning outcomes", "Manage a class with routines and positive discipline", "Build fair tests, rubrics and remedial plans",
               "Use Google Classroom, Forms and DIKSHA in teaching", "Support every child and follow child safety policy", "Run parent meetings and prepare for TET and demo lessons"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("tchsys", [
    Q("e", "Under NEP 2020, what does the 5+3+3+4 structure replace?", "The old 10+2 school structure",
      ["The three-language formula", "The board exam marking scheme", "The B.Ed course duration"], "NEP 2020 replaces 10+2 with stages of 5, 3, 3 and 4 years."),
    Q("e", "In schools, a TGT usually teaches which classes?", "Classes 6 to 10",
      ["Classes 1 to 5 only", "Classes 11 and 12 only", "Pre-primary classes only"], "PRT teaches primary, TGT teaches middle and secondary, PGT teaches senior secondary."),
    Q("e", "Which body conducts the Central Teacher Eligibility Test (CTET)?", "CBSE", ["NCERT", "UGC", "NTA"],
      "CTET is conducted by the Central Board of Secondary Education."),
    Q("e", "CTET Paper I is for people who want to teach which classes?", "Classes 1 to 5", ["Classes 6 to 8", "Classes 9 and 10", "Classes 11 and 12"],
      "Paper I is for classes 1-5 and Paper II is for classes 6-8."),
    Q("m", "Which classes make up the Preparatory stage in the NEP 2020 structure?", "Classes 3 to 5",
      ["Classes 1 and 2", "Classes 6 to 8", "Classes 9 to 12"], "Foundational covers 3 years of pre-school plus classes 1-2; Preparatory is classes 3-5."),
    Q("m", "The Right to Education Act, 2009 gives free and compulsory education to children of which age group?", "6 to 14 years",
      ["3 to 8 years", "5 to 16 years", "6 to 18 years"], "The RTE Act covers children aged 6 to 14."),
    Q("m", "NEP 2020 recommends the home language or mother tongue as the medium of teaching at least up to...", "Grade 5",
      ["Grade 2", "Grade 10", "Grade 12"], "The policy says at least till Grade 5, and preferably till Grade 8 and beyond."),
    Q("m", "What is the main goal of the NIPUN Bharat mission?", "Every child gets foundational reading and maths skills by the end of Grade 3",
      ["Every school gets a smart board in each classroom by Grade 3", "Every teacher clears the CTET within three years of joining",
       "Every child in a government school gets a free laptop before writing the Grade 10 board exam"], "NIPUN Bharat targets foundational literacy and numeracy by Grade 3."),
    Q("h", "A primary school has 210 children in classes 1 to 5. At the RTE norm of 30 pupils per teacher, how many teachers does it need at minimum?", "7 teachers",
      ["6 teachers", "5 teachers", "8 teachers"], "210 / 30 = 7.", chk="F(210, 30)"),
    Q("h", "A parent offers you a costly gift before the term exam and asks you to 'take care' of their child's marks. What should you do?",
      "Politely refuse, mark fairly and tell your senior if the request is repeated",
      ["Accept the gift but still mark the paper fairly", "Accept it and add a few marks quietly",
       "Accept the gift politely since refusing may hurt the parent, but still mark the paper as usual"], "Professional ethics: no gifts for favours, fair marking and keep the school informed."),
])
QS["s2"] = ("tchped", [
    Q("e", "According to Piaget, a child who can think logically about real objects but struggles with abstract ideas is in which stage?", "Concrete operational",
      ["Sensorimotor", "Pre-operational", "Formal operational"], "Concrete operational (about 7-11 years) handles logic with real, concrete things."),
    Q("e", "Vygotsky's zone of proximal development is the gap between...", "What a child can do alone and what they can do with help",
      ["What a child learns at home and what they learn in school", "A child's age and the class they are placed in",
       "The marks a child expects and the marks they get"], "Teaching works best inside this zone, with support that is slowly removed."),
    Q("e", "Giving support at first and slowly removing it as the learner improves is called...", "Scaffolding",
      ["Rote learning", "Streaming", "Conditioning"], "Scaffolding is linked to Vygotsky's ideas."),
    Q("e", "A child solves extra maths puzzles just because she enjoys them. This is...", "Intrinsic motivation",
      ["Extrinsic motivation", "Negative reinforcement", "Peer pressure"], "Intrinsic motivation comes from interest in the task itself."),
    Q("m", "Which idea is closest to constructivism?", "Learners build understanding by doing, exploring and linking to what they know",
      ["Learners take in facts best by copying notes from the board", "Learners should be quiet listeners while the teacher talks",
       "Learners absorb facts best when they copy the teacher's notes word for word and repeat them aloud"], "Constructivism sees the learner as active, not a passive receiver."),
    Q("m", "Bruner's spiral curriculum means...", "Key ideas come back again and again at higher levels of depth",
      ["Each topic is taught once in full detail and never repeated in later classes", "Topics are taught in a random order each year",
       "Only the brightest students move to the next topic"], "Ideas are revisited with more depth as children grow."),
    Q("m", "Gardner's theory of multiple intelligences suggests a teacher should...", "Offer different ways to learn and show learning, such as drawing, music and movement",
      ["Test only language and maths because other abilities do not count", "Sort children into fixed groups by a single intelligence score",
       "Use the same worksheet for every child to keep things fair"], "Children have different strengths; varied activities reach more of them."),
    Q("m", "In Kohlberg's theory, a child who follows rules only to avoid punishment is at which level?", "Pre-conventional",
      ["Conventional", "Post-conventional", "Formal operational"], "Pre-conventional morality is driven by punishment and reward."),
    Q("h", "A Class 4 child keeps getting carry-over addition wrong. Which move best fits Vygotsky's ideas?",
      "Work one sum together with hints, then let her try the next one with less help",
      ["Give her the answers so she can copy the method", "Show her the full worked method three times on the board and then ask her to copy it neatly",
       "Ask her to repeat the same sum alone twenty times"], "Guided practice inside the ZPD, with help faded over time."),
    Q("h", "A teacher says, 'Rural children cannot learn English well.' What is wrong with this view?",
      "It is a stereotype; learning depends on exposure and support, not on where a child lives",
      ["Nothing, because it is proven true for every rural child", "It is wrong only for children who go to private schools",
       "It is wrong only because English is not a school subject"], "Teachers must avoid bias; context changes exposure, not the ability to learn."),
])
QS["s3"] = ("tchplan", [
    Q("e", "Which is the best-written learning outcome?", "Students will be able to compare the properties of metals and non-metals",
      ["Students will understand and appreciate the full chapter on metals and non-metals properly", "The teacher will cover pages 45 to 52 of the textbook today",
       "Students will enjoy the lesson on metals and non-metals"], "Good outcomes use an observable action verb and a clear focus."),
    Q("e", "In the revised Bloom's taxonomy, which level is the highest?", "Create", ["Evaluate", "Analyse", "Apply"],
      "Remember, Understand, Apply, Analyse, Evaluate, Create."),
    Q("e", "What are the five phases of the 5E lesson model?", "Engage, Explore, Explain, Elaborate, Evaluate",
      ["Enter, Explain, Exercise, Examine, End", "Engage, Explain, Exercise, Extend, Exit", "Explore, Express, Explain, Enrich, Examine again"],
      "5E moves from curiosity to exploration, explanation, application and checking."),
    Q("e", "TLM in lesson planning stands for...", "Teaching-learning material", ["Teacher-led learning method", "Teacher log manual", "Topic-level marks"],
      "TLM means charts, models, objects and other material used in the lesson."),
    Q("m", "'Students will design an experiment to test which soil holds the most water.' Which Bloom level does this target?", "Create",
      ["Remember", "Understand", "Apply"], "Designing something new sits at the Create level."),
    Q("m", "What does backward design ask you to decide first?", "The outcome and how you will check it, before choosing activities",
      ["The activities children like most, before thinking about outcomes", "The textbook pages, before looking at the syllabus",
       "The homework, before planning anything that happens in class"], "Start from the goal and the evidence, then plan the learning."),
    Q("m", "Your 40-minute period plan has 30 minutes of you explaining. What is the best fix?", "Cut talk to short bursts and add practice, questions and a quick check",
      ["Speak faster so you can explain more in the same time", "Move the practice to homework and keep the talk",
       "Skip the warm-up so the explanation can run even longer"], "Children learn by doing; balance teacher talk with student activity."),
    Q("m", "A school year has 200 working days, and your subject has 1 period a day. If 30 days go to exams and events, how many periods are left for teaching?", "170 periods",
      ["200 periods", "230 periods", "140 periods"], "200 - 30 = 170.", chk="200 - 30"),
    Q("h", "Your syllabus has 34 topics that need about 5 periods each, but you have only 150 teaching periods. What should you do?",
      "Find the core outcomes, merge or shorten some topics and plan by priority",
      ["Teach every topic at double speed so that the whole textbook is finished before the exams", "Skip the last chapters without telling anyone",
       "Ask parents to teach the remaining chapters at home"], "34 x 5 = 170 periods needed vs 150 available; plan by priority, not by pages."),
    Q("h", "In a mixed-ability class, which plan works best for a word-problem lesson?",
      "One common task with three levels of support: hints, worked example and a challenge question",
      ["Give everyone the hardest problems so the class moves fast", "Let the top students teach while the others watch quietly",
       "Give weaker students only colouring work during the period"], "Differentiated support lets every child work on the same outcome."),
])
QS["s4"] = ("tchclass", [
    Q("e", "What is 'wait time' in questioning?", "Pausing a few seconds after a question before taking an answer",
      ["The time a student waits outside the classroom before the teacher allows entry", "The time between two periods in a school day",
       "The minutes given to finish a test"], "Wait time lets more children think and raises answer quality."),
    Q("e", "Which is an example of positive discipline?", "Agreeing class rules together and praising the behaviour you want",
      ["Making a child stand outside the class for the period", "Writing a child's name on the board as a warning to all",
       "Taking away the child's break time for a whole week"], "Positive discipline teaches behaviour without fear or humiliation."),
    Q("e", "Corporal punishment of children in schools in India is...", "Banned under the RTE Act",
      ["Allowed only with the principal's written approval", "Allowed in private schools if parents agree", "Allowed only for students above Class 8"],
      "The RTE Act prohibits physical punishment and mental harassment of children."),
    Q("e", "A 'think-pair-share' activity means students...", "Think alone, discuss with a partner, then share with the class",
      ["Read the chapter silently, then think about it and write the answer in their notebooks alone", "Listen to the teacher and copy the notes from the board",
       "Work alone on a test and then swap papers for marking"], "It gets every child thinking and talking, not just a few."),
    Q("m", "Only the same five students answer every question. What is the best change?", "Use no-hands questioning, name sticks or mini whiteboards",
      ["Ask only those five so the lesson keeps moving quickly", "Stop asking questions and just explain the lesson",
       "Give extra marks to whoever raises a hand first"], "Random or all-student response gets everyone involved."),
    Q("m", "Two students start arguing loudly during group work. What should you do first?", "Calmly separate them, settle the class and talk to them privately later",
      ["Shout at both of them in front of the whole class", "Send both of them straight to the principal's office and continue the lesson as if nothing happened",
       "Ignore it and hope that they stop on their own"], "De-escalate first; deal with causes privately."),
    Q("m", "Why set routines in the first week of school?", "They save time and make expectations clear, so less time goes on behaviour",
      ["They let the teacher avoid planning lessons later on", "They are required only for primary classes",
       "They replace the need for any teaching activities"], "Routines (entry, materials, hand-raising) make classes run smoothly."),
    Q("m", "A 40-minute period has 5 minutes of settling and 5 minutes of wrap-up. You want two equal practice blocks after a 10-minute explanation. How long is each block?", "10 minutes",
      ["15 minutes", "20 minutes", "5 minutes"], "40 - 5 - 5 - 10 = 20 minutes, split into two blocks of 10.", chk="F(40 - 5 - 5 - 10, 2)"),
    Q("h", "You teach a multigrade class of Classes 3 and 4 together. Which plan works best?",
      "A shared warm-up, then separate grade tasks while you rotate, then a shared wrap-up",
      ["Teach Class 4 the full period while Class 3 sits idle", "Teach both classes only Class 3 content all year",
       "Teach Class 4 for the full period while Class 3 copies notes, and swap the classes the next day"], "Multigrade teaching uses common and grade-wise tasks with rotation."),
    Q("h", "A usually cheerful child has become quiet and sits alone for two weeks. What is the right action?",
      "Talk gently to the child, note what you see and inform the class teacher or counsellor",
      ["Tell the class to include the child and say no more about it", "Call the parents and say the child has a problem",
       "Wait until the term ends to see if the child changes"], "Notice, record and refer through the school's support system."),
])
QS["s5"] = ("tchassess", [
    Q("e", "Which is an example of formative assessment?", "A quick exit ticket at the end of class to check understanding",
      ["The final board exam at the end of Class 10, which decides the student's stream", "The annual exam that decides promotion", "A term-end exam in March"],
      "Formative assessment happens during learning to guide teaching."),
    Q("e", "What is a question paper blueprint?", "A table that plans marks by chapter, question type and difficulty",
      ["A list of expected answers that is given to students a week before the exam", "The seating plan for the exam hall", "The answer key used after the exam"],
      "A blueprint keeps the paper balanced and fair."),
    Q("e", "A rubric is most useful for marking...", "Projects, essays and presentations", ["One-word fill in the blanks and matching", "True or false questions", "Spelling dictation"],
      "Rubrics describe levels of quality for open tasks."),
    Q("e", "Which feedback helps a student most?", "'Your steps are correct; check the units in step 3 and redo Q4.'",
      ["'Good work overall, keep it up, and try a little harder next time, okay?'", "'Poor work. Only 12 out of 25 marks this time.'", "'See me after class about this paper.'"],
      "Useful feedback is specific and says what to do next."),
    Q("m", "What makes a question competency-based rather than recall-based?", "It asks students to apply ideas to a new real-life situation",
      ["It copies a line straight from the textbook", "It has more marks than other questions on the paper", "It has a fixed one-word answer"],
      "Competency questions check application, not memory."),
    Q("m", "A test has 20 marks for theory and 30 marks for practical. A student scores 15 and 24. What is the overall percentage?", "78%",
      ["75%", "80%", "39%"], "(15 + 24) / 50 = 39 / 50 = 78%.", chk="F(15 + 24, 50) * 100"),
    Q("m", "Marks of 5 students in a 20-mark test are 12, 15, 9, 18 and 16. What is the class average?", "14",
      ["15", "16", "12"], "(12 + 15 + 9 + 18 + 16) / 5 = 70 / 5 = 14.", chk="F(12 + 15 + 9 + 18 + 16, 5)"),
    Q("m", "Most of the class got the same fraction question wrong. What does this tell you first?", "The topic may need reteaching in a different way",
      ["The students did not study, so give them a harder test", "The question should be removed from all future tests",
       "Nothing, because one question does not matter"], "Class-wide errors usually point to a teaching gap."),
    Q("h", "In a 40-mark paper you want 20% recall, 50% application and 30% higher-order questions. How many marks go to application?", "20 marks",
      ["16 marks", "12 marks", "8 marks"], "50% of 40 = 20.", chk="F(50, 100) * 40"),
    Q("h", "What is the main idea of the holistic progress card suggested under NEP 2020?",
      "Report a child's growth in many areas, with self, peer and teacher views, not only marks",
      ["Replace all classroom tests with one exam at the end of the year", "Show only rank in class so parents can compare",
       "Publish every child's marks on the school website"], "It is a 360-degree view of progress, including skills and attitudes."),
])
QS["s6"] = ("tchdigi", [
    Q("e", "Google Classroom is mainly used to...", "Share assignments, collect work and give feedback online",
      ["Take children's biometric attendance at the school gate each morning", "Run the school's fee accounts", "Book school bus routes"],
      "It is a free class management tool for teachers and students."),
    Q("e", "What happens when a student scans the QR code in many NCERT and state textbooks?", "It opens related e-content on DIKSHA",
      ["It marks the child present in school", "It pays the textbook fee online", "It downloads the next year's exam paper"],
      "Energised textbooks link to DIKSHA content."),
    Q("e", "A Google Forms quiz can be set to...", "Mark answers automatically and show feedback",
      ["Print answer sheets on its own", "Grade handwritten notebooks by scanning them with the phone camera", "Make attendance compulsory"],
      "Forms has a quiz mode with answer keys and feedback."),
    Q("e", "What is the best rule for slides used in class?", "Few words, clear pictures, one idea per slide",
      ["As much text as fits so students can copy it", "Bright animation on every line", "Small fonts so more content fits"],
      "Simple slides support your talk; they do not replace it."),
    Q("m", "Before showing a YouTube video in class, you should...", "Watch it fully, check accuracy and ads, and plan questions for it",
      ["Play it straight away since all popular videos are accurate", "Show it with the sound off to avoid issues",
       "Only check the title and the number of views"], "Preview everything; plan how the video links to your outcome."),
    Q("m", "What is a flipped classroom?", "Students watch or read the input at home and use class time for practice and discussion",
      ["The teacher and students swap seats during the lesson", "Classes are held only on weekends online",
       "Students set the exam paper for the teacher"], "Class time goes to doing, not listening."),
    Q("m", "You use an AI chatbot to draft a worksheet. What must you do before using it?", "Check every fact and answer, fit it to your syllabus and class level",
      ["Nothing, because AI tools never make mistakes", "Print it straight away to save preparation time",
       "Add the chatbot's name as the author of the sheet"], "AI drafts can contain errors; the teacher is responsible for the content."),
    Q("m", "Which is a safe practice for a class WhatsApp or app group?", "Share only school information, never children's photos, marks or personal details",
      ["Post each child's test marks so parents can compare", "Add students' friends from other schools",
       "Share children's photos and marks freely, since only parents are members of the group"], "Protect children's privacy online."),
    Q("h", "A Forms quiz shows 28 of 40 students got Q5 right. What percentage got it wrong?", "30%",
      ["70%", "12%", "28%"], "12 of 40 got it wrong = 30%.", chk="F(40 - 28, 40) * 100"),
    Q("h", "A student reports that classmates are posting mean memes about him in an online group. What should you do?",
      "Take it seriously, save what he shows you and report it through the school's anti-bullying process",
      ["Tell him to delete his account and ignore it", "Say it is outside school so you cannot help",
       "Post a warning in the group naming the bullies"], "Cyberbullying is handled through the school's policy and the right people."),
])
QS["s7"] = ("tchincl", [
    Q("e", "What does inclusive education mean?", "All children, including those with disabilities, learn together with the support they need",
      ["Children with disabilities study in separate special schools so that they get full attention", "All children get the same work with no changes at all",
       "Only high scorers are included in class activities"], "Inclusion adapts teaching so every child can take part."),
    Q("e", "CWSN in Indian school documents stands for...", "Children with special needs", ["Class work and school notes", "Central welfare scheme for nutrition", "Child welfare safety notice"],
      "The term is used widely in Samagra Shiksha and school records."),
    Q("e", "Dyscalculia is a learning difficulty mainly related to...", "Numbers and maths", ["Reading words", "Handwriting", "Hearing"],
      "Dyslexia relates to reading, dysgraphia to writing and dyscalculia to maths."),
    Q("e", "If you suspect a child is being harmed, what is the right first step?", "Report it to the school's designated person as the child protection policy says",
      ["Investigate it yourself first by visiting and questioning the family, so you are sure before anyone is told", "Keep quiet until you are completely sure", "Discuss it with other parents first"],
      "Follow the policy and report; do not investigate on your own."),
    Q("m", "A child struggles to read aloud and mixes up letters. What should a teacher do?",
      "Note what you observe, support the child in class and suggest an assessment through the counsellor or special educator",
      ["Tell the parents the child has dyslexia", "Make the child read aloud more often in front of the class",
       "Move the child to the last bench so it is less visible"], "Teachers observe and refer; specialists assess."),
    Q("m", "Which is an example of Universal Design for Learning?", "Giving the same content as text, audio and a diagram so all can access it",
      ["Making one special worksheet for a child only after that child fails a unit test", "Using only the textbook so everyone gets the same", "Letting only fast readers do the activity"],
      "UDL plans flexible ways to learn from the start."),
    Q("m", "A student is teased daily for his accent. What is the best response?", "Stop it immediately, support the student and follow the anti-bullying steps",
      ["Tell the student to change his accent", "Ignore it because it is only teasing", "Punish the whole class by cancelling games period so that the teasing stops for everyone"],
      "Bullying needs a quick response and follow-up under policy."),
    Q("m", "During exam season many students say they are anxious. Which classroom step helps?",
      "Teach a revision plan, short breaks and calm breathing, and share how to reach the counsellor",
      ["Tell them anxiety is a sign of weakness", "Give extra tests to build stamina", "Tell them marks decide their whole life"],
      "Support wellbeing and connect students to the counsellor."),
    Q("h", "A child tells you something worrying about an adult at home and asks you to promise to keep it secret. What should you say?",
      "That you care and must share it with the right person at school to keep the child safe",
      ["That you promise to keep it secret forever", "That the child should first tell their parents", "That you promise to keep it secret as long as the child keeps you updated"],
      "Never promise secrecy on a safety concern; follow the reporting policy."),
    Q("h", "In a class of 40, the special educator says 3 children need extra time in tests. What share of the class is that?", "7.5%",
      ["3%", "13%", "12.5%"], "3 / 40 = 7.5%.", chk="F(3, 40) * 100"),
])
QS["s8"] = ("tchparent", [
    Q("e", "What is a good way to start a parent-teacher meeting?", "Share one real strength of the child before discussing concerns",
      ["Read out the child's marks in each subject along with the class rank", "Compare the child with the class topper", "List every mistake the child made this term"],
      "Starting with strengths builds trust for the harder points."),
    Q("e", "Which report card remark is most useful?", "'Reads fluently; needs practice in writing full answers with reasons.'",
      ["'Good child, keep it up and work harder.'", "'Average student this term; can do much better with more effort and focus.'", "'Should be more serious about studies.'"],
      "Specific remarks tell parents what to do next."),
    Q("e", "How many hours of professional development a year does NEP 2020 expect from each teacher?", "At least 50 hours",
      ["At least 10 hours", "At least 100 hours", "At least 200 hours"], "NEP 2020 says teachers should take part in at least 50 hours of CPD each year."),
    Q("e", "A class teacher usually keeps which record?", "Attendance register and student details for the class",
      ["The school's salary register", "The bus fuel account", "The canteen stock list"], "Class teachers manage attendance and class records."),
    Q("m", "A parent angrily says you marked their child unfairly. What should you do first?", "Listen calmly, show the paper and marking scheme and explain",
      ["Raise your voice to show you are in charge, then end the meeting quickly", "Change the marks to end the argument", "Refuse to discuss and walk away"],
      "Stay calm, use evidence and escalate to the coordinator if needed."),
    Q("m", "CTET has 150 questions of 1 mark each. To get 60%, how many marks do you need?", "90 marks",
      ["60 marks", "100 marks", "75 marks"], "60% of 150 = 90.", chk="F(60, 100) * 150"),
    Q("m", "What is classroom action research?", "Trying a change, collecting evidence and checking if learning improved",
      ["Writing a long thesis for a PhD", "Reading research papers without trying anything", "Checking other teachers' notebooks"],
      "Small, planned experiments in your own class."),
    Q("m", "For a demo lesson in an interview, what matters most to the panel?", "Clear outcome, student interaction and checking understanding",
      ["Reading the whole lesson from notes", "Covering as many topics as possible in the time, with lots of slides", "Using the most slides"],
      "Panels look for how you engage and check learning."),
    Q("h", "Of 36 parents in your class, 27 attended the PTM. What was the attendance rate?", "75%", ["27%", "64%", "80%"],
      "27 / 36 = 75%.", chk="F(27, 36) * 100"),
    Q("h", "A parent asks you to give private tuition to their child, who is in your own class, for a fee. What is the professional response?",
      "Decline and follow school rules; many schools and states bar teachers from tutoring their own students",
      ["Agree, since extra classes at home will help the child get better marks in your subject", "Agree but ask for payment only by UPI",
       "Agree only if the child is failing your subject"], "It creates a conflict of interest; follow the school's service rules."),
])
QS["s9"] = ("tchproj", [
    Q("e", "What makes a teaching project strong in an interview?", "Clear outcomes, real materials, evidence of learning and a reflection",
      ["Many pages copied from guides", "Only a colourful cover page", "A long list of tools used"], "Show planning, evidence and growth."),
    Q("m", "Which line best describes a remedial plan project?", "Grouped 30 students by 3 weak skills from test data and planned 2 weeks of targeted lessons",
      ["Made a remedial plan for some weak students", "Did remedial teaching work", "Know how to teach weak students"],
      "Specific and backed by data."),
    Q("e", "Which student data is safe to put in a shared project file?", "Made-up names and marks, never real children's details",
      ["Real marks from your school internship, with the children's names removed later", "Photos of your students", "Parents' phone numbers"], "Protect children's privacy."),
    Q("m", "How should you walk a panel through your unit plan?", "Outcomes -> activities -> assessment -> differentiation -> reflection",
      ["Start with the colour scheme of the file", "List the books you referred only", "Read every page aloud"], "A clear structure shows clear thinking."),
    Q("h", "A panel asks what you would change in your demo lesson. What is the best answer?",
      "Name one real gap, such as too much teacher talk, and how you would fix it",
      ["Nothing, the lesson was perfect", "Blame the students for being quiet", "Change the topic to another lesson"], "Honest reflection shows growth."),
])

TASKS = {
    "s1": ["Write a one-page note on your target post (PRT, TGT or PGT), board and subject: eligibility, TET needed and three schools in your city that hire for it.",
           "Read the school education part of NEP 2020 and list five changes that affect a classroom teacher, with one classroom example for each."],
    "s2": ["For each of Piaget, Vygotsky, Bruner and Gardner, write one classroom move you would make in your subject.",
           "Observe a child (a relative or a tuition student) solving a task and write how you would scaffold it step by step."],
    "s3": ["Write learning outcomes for one NCERT chapter using Bloom's verbs at three levels.",
           "Write a full 5E lesson plan for one period of 40 minutes with timings, TLM and an exit ticket."],
    "s4": ["Write your first-week routines (entry, materials, hand-raising, group work) and a positive discipline plan for a class of 45.",
           "Teach a 10-minute mini lesson to friends or family, use wait time and think-pair-share, and write a short reflection."],
    "s5": ["Make a blueprint and a 25-mark test for one chapter, with a marking scheme and one competency-based question.",
           "Create a rubric with four levels for a science project or a story-writing task."],
    "s6": ["Set up a free Google Classroom, post one assignment and a self-marking Google Forms quiz with feedback.",
           "Make a 5-minute lesson video or slide deck for a flipped lesson and plan the in-class activity that follows it."],
    "s7": ["Adapt one worksheet in three ways (extra support, standard, challenge) and add an audio or picture version for access.",
           "Write a one-page note on your school's (or a sample) child protection and anti-bullying steps: who to tell, what to record, what not to do."],
    "s8": ["Write report card remarks for five made-up students that each name a strength and a next step.",
           "Plan a 10-minute PTM conversation for a child who is falling behind: opening, evidence, two home actions and follow-up."],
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
