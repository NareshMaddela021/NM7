#!/usr/bin/env python3
"""Instructional Designer: writes the roadmap and quiz JSON.

python3 scripts/paths/instructional-designer.py            write both files
python3 scripts/paths/instructional-designer.py --verify   also check every number question by computing it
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


ROLE = "instructional-designer"
TITLE = "Instructional Designer"

# ---------------------------------------------------------------- roadmap

ARTI = web("Articulate E-Learning Heroes community and tutorials", "https://community.articulate.com/")
ARTIBLOG = web("The Rapid E-Learning Blog (Articulate)", "https://blog.articulate.com/")
CAPTIVATE = web("Adobe Captivate", "https://www.adobe.com/products/captivate.html")
ADL = web("ADL Initiative: SCORM, xAPI and cmi5", "https://adlnet.gov/")
XAPI = web("xAPI explained (Rustici Software)", "https://xapi.com/")
SCORM = web("SCORM explained (Rustici Software)", "https://scorm.com/")
MOODLE = web("Moodle documentation", "https://docs.moodle.org/")
WCAG = web("WCAG overview (W3C Web Accessibility Initiative)", "https://www.w3.org/WAI/standards-guidelines/wcag/")
ATD = web("ATD (Association for Talent Development)", "https://www.td.org/")
H5P = web("H5P: free interactive content", "https://h5p.org/")
CANVA = web("Canva Design School (free)", "https://www.canva.com/designschool/")
IDCOURSE = web("Instructional design courses on Coursera (free to audit)", "https://www.coursera.org/search?query=instructional%20design")

S = []
S.append(step(1, "Instructional design foundations and learning science", "3 weeks",
    [("Core", ["What an instructional designer does", "Where IDs work: e-learning firms, corporate L&D, edtech, universities", "Adult learning principles (andragogy)",
               "Behaviourism, cognitivism and constructivism", "Cognitive load theory", "Mayer's multimedia principles", "Gagne's nine events of instruction"]),
     ("Advanced", ["Merrill's first principles of instruction", "Memory, retrieval and spacing", "Motivation: Keller's ARCS model", "Learning myths to avoid (learning styles)",
                   "Microlearning and performance support", "Reading research and evidence"])],
    tips(["Take one short course you like and list which learning principles it uses and which it breaks.",
          "Learn the vocabulary (ADDIE, SME, storyboard, LMS, SCORM) used in Indian e-learning companies; interviews use it a lot."],
         ["Designing for 'learning styles'; evidence does not support matching teaching to them.", "Thinking an ID only makes slides look nice."],
         ["Explaining why a screen with narration plus the same text on screen can hurt learning", "Mapping a lesson to Gagne's nine events in five minutes"]),
    [IDCOURSE, ATD, ARTIBLOG, yt("Devlin Peck", "DevlinPeck")],
    note="Instructional design is about changing what people can do, not about pages of content. Start from the learner and the job."))
S.append(step(2, "Analysis: needs, audience and tasks", "2-3 weeks",
    [("Core", ["ADDIE overview", "Training needs analysis", "Performance gap: is training the answer?", "Audience analysis", "Task analysis",
               "Working with subject matter experts (SMEs)", "Stakeholder goals and business metrics"]),
     ("Advanced", ["Action Mapping (Cathy Moore)", "Root cause analysis for performance problems", "Learner personas", "Context: devices, time and language",
                   "SME interview questions", "Analysis report and project scope"])],
    tips(["Ask 'what should people do differently on the job?' before 'what content do we have?'.",
          "Interview two or three real learners, not just the SME and the manager."],
         ["Accepting a 200-slide deck as the course without analysis.", "Building training for a problem caused by a broken process or tool."],
         ["Showing a client that a job aid will fix the problem faster than a course", "A one-page analysis that the client signs off in one meeting"]),
    [ATD, web("Cathy Moore: Action Mapping", "https://blog.cathy-moore.com/"), IDCOURSE, yt("Devlin Peck", "DevlinPeck")]))
S.append(step(3, "Design: objectives, assessments and storyboards", "3 weeks",
    [("Core", ["Writing learning objectives (ABCD)", "Bloom's taxonomy for objectives", "Aligning objectives, activities and assessments", "Course outline and structure",
               "Design document", "Storyboarding", "Writing good quiz questions"]),
     ("Advanced", ["Scenario-based learning", "Branching scenarios", "Feedback that teaches", "Gamification with purpose", "Blended learning design",
                   "Instructor-led and virtual classroom design"])],
    tips(["Write the assessment right after the objective; it keeps the course honest.", "Use a storyboard template with on-screen text, audio, visuals and interactions in columns."],
         ["Objectives with 'understand' or 'know'; they cannot be measured.", "Quiz questions that only test recall of a line on a slide."],
         ["A branching scenario that mirrors a real job decision", "A design document the SME and client approve without rework"]),
    [IDCOURSE, ARTIBLOG, ARTI, yt("Devlin Peck", "DevlinPeck")],
    milestone="Associate Instructional Designer, Content Developer (e-learning)"))
S.append(step(4, "Writing, visual design and accessibility", "2-3 weeks",
    [("Core", ["Writing for e-learning: short and active", "Voice-over scripts", "Visual hierarchy and layout", "Colour, fonts and templates",
               "Images and icons with licences", "Accessibility basics: WCAG", "Captions and transcripts"]),
     ("Advanced", ["Plain language for Indian and global audiences", "Localisation and translation-ready design", "Colour contrast and keyboard access",
                   "Designing for mobile screens", "Infographics and job aids", "Style guides"])],
    tips(["Read every screen aloud; if it sounds stiff, rewrite it.", "Check colour contrast and caption every video before review."],
         ["Walls of bullet points copied from the SME's slides.", "Using images from Google search without a licence."],
         ["A clean template that the whole team reuses", "A course that works with a screen reader and keyboard only"]),
    [WCAG, CANVA, web("Plain language guidelines (US government, free)", "https://www.plainlanguage.gov/"), yt("Canva", "canva")]))
S.append(step(5, "Authoring tools and development", "4 weeks",
    [("Core", ["Articulate Storyline basics", "Triggers, states and layers", "Variables in Storyline", "Articulate Rise for responsive courses", "Adobe Captivate overview",
               "Quizzes and result slides", "Publishing and previewing"]),
     ("Advanced", ["iSpring Suite for PowerPoint-based courses", "Video lessons with Camtasia", "Animated explainer videos", "H5P interactive content",
                   "Software simulations", "Using AI tools for drafts, with checks"])],
    tips(["Rebuild one interaction a week from the E-Learning Heroes challenges to learn Storyline fast.", "Name triggers, layers and variables clearly; the next developer will thank you."],
         ["Click-next courses with no meaningful interaction.", "Adding animation to everything."],
         ["A drag-and-drop or branching interaction built with variables", "A Rise microlearning module built in a day"]),
    [ARTI, CAPTIVATE, H5P, web("iSpring Suite", "https://www.ispringsolutions.com/ispring-suite"), yt("Devlin Peck", "DevlinPeck")]))
S.append(step(6, "LMS, SCORM and xAPI", "2 weeks",
    [("Core", ["What an LMS does", "Moodle basics", "SCORM 1.2 and SCORM 2004 concepts", "Completion and success status", "Packaging and uploading a course",
               "Testing a SCORM package", "LMS reports"]),
     ("Advanced", ["xAPI statements: actor, verb, object", "Learning Record Store (LRS)", "cmi5 basics", "Tracking settings in authoring tools",
                   "Common SCORM problems and fixes", "Corporate LMS platforms: Cornerstone, SAP SuccessFactors, Docebo"])],
    tips(["Test every package on a test LMS or SCORM Cloud before sending it to the client.", "Agree tracking rules (complete on view, or pass the quiz) in the design document."],
         ["Sending a package without testing bookmarking, completion and score.", "Changing tracking settings late without telling the LMS team."],
         ["Fixing a 'course not completing' issue by reading the SCORM settings", "Explaining SCORM vs xAPI to a client in two minutes"]),
    [ADL, SCORM, XAPI, MOODLE, yt("Devlin Peck", "DevlinPeck")],
    milestone="Instructional Designer, E-learning Developer"))
S.append(step(7, "Evaluation, testing and iteration", "2 weeks",
    [("Core", ["Kirkpatrick's four levels", "Reaction surveys that help", "Measuring learning with assessments", "Measuring behaviour change on the job",
               "Alpha, beta and gold reviews", "Quality checklists", "Pilot testing with learners"]),
     ("Advanced", ["SAM: Successive Approximation Model", "Phillips ROI", "Learning analytics and dashboards", "Item analysis of quiz questions",
                   "A/B testing course versions", "Continuous improvement after launch"])],
    tips(["Plan evaluation in the design phase, with a business metric agreed with the client.", "Pilot with five real learners; watch where they get stuck."],
         ["Judging success only by 'happy sheet' scores.", "Skipping QA because the deadline is close."],
         ["A pilot that cuts course time by 20% with no loss in scores", "Showing the client a link from training to a business number"]),
    [ATD, web("Kirkpatrick Partners: the four levels", "https://www.kirkpatrickpartners.com/"), IDCOURSE, yt("Devlin Peck", "DevlinPeck")]))
S.append(step(8, "Project management, SMEs and clients", "2 weeks",
    [("Core", ["Project plan and milestones", "Estimating effort", "Review cycles and feedback", "Managing SMEs' time", "Version control of files",
               "Client communication", "Handling scope changes"]),
     ("Advanced", ["Working in Indian e-learning companies with global clients", "Localising courses into Indian languages", "Templates and reusable assets",
                   "Leading a small ID team", "Building a sample showcase", "Ethics: copyright and data in courses"])],
    tips(["Limit reviews to two rounds per stage and consolidate feedback in one sheet.", "Write down every scope change with its impact on time and cost."],
         ["Taking verbal feedback from five people with no single decision owner.", "Starting development before the storyboard is signed off."],
         ["A project delivered on time with one review round saved", "A showcase of three samples that wins interviews"]),
    [ATD, ARTI, web("Trello guide (free project boards)", "https://trello.com/guide"), yt("Devlin Peck", "DevlinPeck")],
    milestone="Senior Instructional Designer, Learning Experience Designer"))

S.append(projects_step([
    ("Design document and storyboard", "Pick a workplace skill, such as handling customer complaints at a bank branch. Write an analysis, objectives (ABCD), assessment plan and a 15-screen storyboard."),
    ("Branching scenario in Storyline", "Build a 6-decision branching scenario in Articulate Storyline (free trial) or an open tool, with states, layers, variables and feedback."),
    ("Microlearning module as SCORM", "Build a 10-minute microlearning module in Rise or H5P, publish it as SCORM, upload it to a free Moodle site and test completion and score."),
    ("Evaluation plan and job aid", "For the same skill, write a Kirkpatrick evaluation plan with metrics for all four levels and design a one-page job aid."),
], "4-5 weeks", "Instructional Designer, E-learning Developer",
    tips(["Show the process: analysis, design and the final build, not only the course.", "Host samples where interviewers can click through them."],
         ["Real client content or logos in shared samples.", "Samples that are only slides with narration."],
         ["A scenario sample where learners make real job decisions", "A short video walking through your design choices"]),
    [ARTI, MOODLE]))
S.append(interview_step("Business goal -> Learner and task -> Objectives -> Assessment -> Activities -> Build -> Evaluate",
    ["Writing test or storyboard test", "Tool test in Storyline or Rise", "Instructional design concepts round", "Sample walkthrough",
     "Client and SME situation questions", "Explaining your own projects"],
    tips(["Walk through each sample with the framework in three minutes.", "Practise a timed storyboard test: one objective, three screens, one quiz question."],
         ["Showing samples without explaining the learner and the goal.", "Claiming tools you have only watched videos about."],
         ["Rewriting a weak objective into a measurable one on the spot", "Explaining how you would measure behaviour change"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": TITLE,
    "line": f"Plan and build online courses and training that change what people do: learning science, analysis, objectives and storyboards, writing and accessibility, Storyline and Rise, LMS and SCORM, evaluation and projects. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Start from what people must do, not from the content you have.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Graduate with teaching, training, writing or B.Ed background", "time": "6-7 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already a teacher, trainer, content writer or e-learning developer", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already designs training or e-learning", "time": "6-8 weeks", "known": ["s1", "s2"]},
    ],
    "freshersTip": "Tip: few companies hire Instructional Designers straight from college. Teachers, trainers and content writers move in most often; also apply for Content Developer, E-learning Developer and Associate Instructional Designer roles at e-learning and edtech companies.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Analyse a training need and the learners", "Write measurable objectives and aligned assessments", "Storyboard courses with scenarios and feedback",
               "Build courses in Storyline and Rise", "Publish and test SCORM packages on an LMS", "Evaluate training with Kirkpatrick's levels"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("idfound", [
    Q("e", "What is the main goal of instructional design?", "Help people learn to do something they need to do",
      ["Turn every document into as many slides as possible", "Make courses look modern with lots of animation and music",
       "Replace trainers so that no live classes are needed"], "ID aims at real performance, not content volume."),
    Q("e", "Andragogy is the study of how...", "Adults learn", ["Children learn to read", "Animals learn tricks", "Machines learn from data"],
      "Malcolm Knowles popularised andragogy for adult learning."),
    Q("e", "In cognitive load theory, load caused by poor design, such as clutter, is called...", "Extraneous load",
      ["Intrinsic load", "Germane load", "Essential load of the content"], "Good design cuts extraneous load."),
    Q("e", "What is the first of Gagne's nine events of instruction?", "Gain attention",
      ["Assess performance", "Provide feedback", "Enhance retention and transfer to the job"], "The events start with gaining attention and informing objectives."),
    Q("m", "Mayer's redundancy principle says people usually learn better from...", "Graphics with narration than graphics with narration and the same text on screen",
      ["Long on-screen text and a full narration together than from short narration with a simple graphic", "Narration alone, with no graphics", "Background music during every lesson"],
      "Repeating narration as on-screen text overloads the visual channel."),
    Q("m", "Which statement about 'learning styles' (visual, auditory, kinaesthetic) is supported by research?",
      "Matching teaching to a learner's preferred style has not been shown to improve learning",
      ["Every course must offer separate paths for each style", "Visual learners cannot learn from audio", "Testing each learner's style first and then matching the content to it reliably improves test scores"],
      "Use the best mode for the content, not a learner's claimed style."),
    Q("m", "Which is closest to a constructivist activity?", "Learners solve a realistic case and build their own approach",
      ["Learners read a policy and click Next", "Learners memorise a list of terms", "Learners watch a long talking-head video and then answer recall questions on it"],
      "Constructivism stresses active building of understanding."),
    Q("m", "In Keller's ARCS model, the four parts are...", "Attention, Relevance, Confidence, Satisfaction",
      ["Analysis, Review, Coding, Support", "Audience, Results, Content, Style", "Assess, Repeat, Check, Score"],
      "ARCS is a model for learner motivation."),
    Q("h", "A 30-minute module is cut into microlearning lessons of 6 minutes each. How many lessons is that?", "5 lessons",
      ["6 lessons", "4 lessons", "3 lessons"], "30 / 6 = 5.", chk="F(30, 6)"),
    Q("h", "Merrill's first principles say learning is promoted when learners...", "Solve real problems, activate prior knowledge, see demonstrations, apply and integrate",
      ["Watch content first and take one final test", "Study alone without examples or feedback", "Pick their own learning style first"],
      "Problem-centred, with activation, demonstration, application and integration."),
])
QS["s2"] = ("idanal", [
    Q("e", "What do the letters of ADDIE stand for?", "Analysis, Design, Development, Implementation, Evaluation",
      ["Assess, Draft, Deliver, Improve, End", "Audience, Design, Delivery, Interaction, Evaluation", "Analysis, Drafting, Deployment, Iteration, Editing and Review"],
      "ADDIE is the classic ID process model."),
    Q("e", "An SME in instructional design is...", "A subject matter expert who provides and checks content",
      ["A software tool for e-learning", "A small or medium enterprise client who pays for the course", "A standard for course packaging"],
      "SMEs know the content; IDs shape it for learning."),
    Q("e", "What does task analysis do?", "Breaks a job into the steps and decisions people must perform",
      ["Lists all the tasks the ID team must finish this month, with owners and due dates", "Checks the LMS for broken links", "Counts the number of slides"],
      "It tells you exactly what to teach."),
    Q("e", "Audience analysis looks at...", "Learners' roles, prior knowledge, devices, language and constraints",
      ["Only the number of learners", "Only the client's budget", "Only the colours, fonts and logos set out in the client's brand guide"], "Design depends on who the learners are."),
    Q("m", "Call-centre staff know the refund rules but still get them wrong because the CRM screen is confusing. What is the best fix?",
      "Fix the screen or add a job aid; more training will not solve a tool problem",
      ["A one-hour e-learning course on refund rules, with a quiz and a certificate at the end", "A quiz on refund rules every week", "A longer induction programme"],
      "Not every performance gap is a training gap."),
    Q("m", "In Cathy Moore's Action Mapping, what do you identify right after the business goal?", "What people need to do on the job to reach it",
      ["The information and policies they need to know", "The authoring tool to use", "The quiz questions"],
      "Actions come before content."),
    Q("m", "Which SME question gives the most useful detail?", "'What mistakes do new staff make most often, and what does it cost?'",
      ["'Can you send me all your slides?'", "'Is everything in the manual important?'", "'Do you like e-learning?'"],
      "Focus on real mistakes and impact."),
    Q("m", "Most learners in a rural bank rollout use phones on slow data. Which design choice fits best?",
      "Short, mobile-friendly modules with light media and offline-friendly job aids",
      ["Long HD videos with heavy animations", "Desktop-only courses with Flash content", "A three-day classroom programme in Mumbai with printed manuals for every learner"],
      "Fit the design to devices and connectivity."),
    Q("h", "A client wants a 2-hour course. Analysis shows learners do only 3 key tasks and the rest is reference. What should you propose?",
      "A shorter course on the 3 tasks plus a searchable job aid for reference",
      ["The full 2-hour course as asked, since the client knows the learners best", "A 4-hour course to be safe", "No training at all"],
      "Focus training on performance; move reference content to job aids."),
    Q("h", "Errors cost a company ₹500 each and happen 1,200 times a month. If training cuts errors by 40%, what is the monthly saving?", "₹2,40,000",
      ["₹6,00,000", "₹48,000", "₹3,60,000"], "1,200 x 40% = 480 fewer errors x ₹500 = ₹2,40,000.", chk="1200 * F(40, 100) * 500"),
])
QS["s3"] = ("iddesign", [
    Q("e", "In the ABCD method for objectives, the B stands for...", "Behaviour", ["Budget", "Background", "Benchmark"],
      "Audience, Behaviour, Condition, Degree."),
    Q("e", "Which objective is measurable?", "Given a customer complaint, the agent will choose the correct refund option with 90% accuracy",
      ["The agent will understand and fully appreciate the company's refund policies and complaint process", "The agent will know about complaints", "The agent will appreciate customer service"],
      "It has an observable behaviour, condition and degree."),
    Q("e", "A storyboard usually shows, for each screen...", "On-screen text, audio script, visuals and interactions",
      ["Only the font name", "The LMS login details and server settings for each learner", "The project's invoice"], "It is the blueprint for development."),
    Q("e", "What does 'alignment' mean in course design?", "Objectives, activities and assessments all match the same skills",
      ["All text is left-aligned", "All modules have the same length, layout, colours and number of screens", "Every screen has the same colours"], "Alignment keeps the course on target."),
    Q("m", "An objective says learners will 'evaluate loan applications'. Which assessment fits best?", "A case where learners review an application and decide with reasons",
      ["A true or false question on the loan policy", "A matching question on loan terms", "A fill-in-the-blank question on interest rates, loan types and processing fees"],
      "Assess at the same level as the objective."),
    Q("m", "What makes feedback in a quiz most useful?", "It explains why the choice is right or wrong and what to do instead",
      ["It only says 'Correct' or 'Incorrect'", "It shows a confetti animation", "It shows the final score only at the end, with a pass or fail message"],
      "Explanatory feedback teaches."),
    Q("m", "In a branching scenario, what should each choice lead to?", "A realistic consequence that shows the result of the decision",
      ["The same next screen whatever the choice, so every learner sees all content", "A random quiz question", "A list of policy pages"],
      "Consequences make decisions meaningful."),
    Q("m", "A good distractor (wrong option) in an MCQ is...", "A plausible mistake real learners make",
      ["An obviously silly answer", "'All of the above' or 'None of the above'", "A joke option"], "Plausible distractors test real understanding."),
    Q("h", "A course has 4 objectives. You plan 3 practice questions per objective and 2 final test questions per objective. How many questions in total?", "20",
      ["12", "8", "24"], "4 x (3 + 2) = 20.", chk="4 * (3 + 2)"),
    Q("h", "A client asks for 'gamification' with points and badges on a compliance course. What is the best response?",
      "Use game elements only where they support the objectives, such as a scenario with consequences",
      ["Add points and badges to every screen", "Refuse any game elements", "Replace the content with a quiz show and a leaderboard of all learners by name"],
      "Game mechanics should serve learning, not decorate it."),
])
QS["s4"] = ("idwrite", [
    Q("e", "Which line reads best on an e-learning screen?", "Check the customer's ID before you open the account.",
      ["Verification of customer identity documentation must be undertaken prior to account opening.",
       "It is to be noted that ID checking is required before accounts.", "IDs: check (before account) - mandatory!!"],
      "Short, active, plain language."),
    Q("e", "In an e-learning module, what is the main reason to caption every narrated video?", "So learners who are deaf or in noisy places can follow", ["To fill empty space on screen", "To raise file size", "Because the LMS will not upload a video without a caption file"],
      "Captions support accessibility and learning."),
    Q("e", "WCAG is a set of guidelines for...", "Making web content accessible", ["Writing SCORM code", "Pricing and selling e-learning courses", "Designing logos"],
      "Web Content Accessibility Guidelines from the W3C."),
    Q("e", "Before using an image from the internet in a course, you must...", "Check its licence allows that use",
      ["Make sure it is in high resolution", "Add a filter", "Crop out the watermark"], "Respect copyright."),
    Q("m", "Under WCAG level AA, what is the minimum contrast ratio for normal body text?", "4.5:1", ["2:1", "3:1", "7:1"],
      "AA needs 4.5:1 for normal text (3:1 for large text); 7:1 is AAA."),
    Q("m", "A voice-over script for e-learning should be...", "Conversational, short sentences, and written to be heard",
      ["A copy of the on-screen bullet points", "Formal, complete and full of passive voice, like a policy manual", "As long as possible to cover everything"],
      "Write for the ear."),
    Q("m", "A course will be translated into Hindi and Tamil. What should you do in the design?", "Leave room for text expansion and keep text out of images",
      ["Put all text inside images", "Use idioms and wordplay", "Fix every text box to the exact English length so screens stay neat"], "Design translation-ready from the start."),
    Q("m", "Which design choice helps learners using only a keyboard?", "A logical tab order and visible focus on buttons",
      ["Drag-and-drop as the only interaction", "Hover-only menus that open when the mouse moves", "Tiny click targets"], "Keyboard access is a core accessibility need."),
    Q("h", "English text expands by about 30% in a translation. A 200-character on-screen box will need room for about how many characters?", "260",
      ["230", "300", "600"], "200 x 1.3 = 260.", chk="200 * F(130, 100)"),
    Q("h", "A narrated screen has a diagram and the full narration repeated as text. Learners report overload. What is the best fix?",
      "Keep the diagram and narration, and cut the text to a few labels",
      ["Add soft background music to calm learners and keep everything else", "Make the text smaller", "Add another diagram"], "Applies the redundancy and coherence principles."),
])
QS["s5"] = ("idauthor", [
    Q("e", "In Articulate Storyline, what does a trigger do?", "Makes something happen when an event occurs, such as a click",
      ["Publishes the course to the LMS", "Changes the project's file name", "Records the voice-over and syncs it with the slide timeline"], "Triggers drive interactivity."),
    Q("e", "What is a 'state' in Storyline?", "A different look of an object, such as normal, hover or visited",
      ["A government rule for how courses must look", "A type of quiz", "A publishing format"], "States change an object's appearance."),
    Q("e", "Articulate Rise is best for...", "Quick, responsive courses built from blocks", ["Complex software simulations with variables", "Video editing", "Running an LMS"],
      "Rise courses adapt to phones and desktops."),
    Q("e", "iSpring Suite mainly works as...", "An add-in that turns PowerPoint into e-learning", ["An LMS only", "A video camera app", "A graphic design tool for making course templates"],
      "iSpring builds courses from PowerPoint."),
    Q("m", "In Storyline, what is a layer used for?", "Showing extra content on top of a slide, such as feedback or a pop-up",
      ["Storing learner names in the LMS", "Adding a new course to the project", "Changing the course player's colour and fonts for every slide at once"], "Layers keep content on one slide."),
    Q("m", "You want a 'Next' button to work only after learners visit all 4 tabs. What do you use?", "Variables or visited states with a condition on the button",
      ["A longer timeline", "A bigger button", "A second slide master with a locked Next button on every slide"], "Conditions check that all tabs are visited."),
    Q("m", "Which tool is best for recording and editing a software demo video?", "Camtasia", ["Rise", "Moodle", "Excel"],
      "Camtasia records the screen and edits video."),
    Q("m", "An AI tool drafts quiz questions for your module. What should you do before using them?", "Check accuracy with the SME, align to objectives and fix weak distractors",
      ["Use them as they are", "Use only the longest ones", "Ask the AI to grade its own questions and use those it marks as correct"], "AI drafts need expert review."),
    Q("h", "A Storyline variable Score starts at 0. Learners get +10 for each of 6 correct answers and -5 for each of 2 wrong answers. What is Score at the end?", "50",
      ["60", "70", "40"], "6 x 10 - 2 x 5 = 50.", chk="6 * 10 - 2 * 5"),
    Q("h", "A course has 12 screens. Each needs 25 minutes to build and 10 minutes to test. How many hours of work is that?", "7 hours",
      ["5 hours", "6 hours", "8 hours"], "12 x 35 = 420 minutes = 7 hours.", chk="F(12 * (25 + 10), 60)"),
])
QS["s6"] = ("idlms", [
    Q("e", "What is an LMS?", "A system to host courses, enrol learners and track progress",
      ["A tool to draw storyboards", "A video editing app", "A file format for storing course images and videos"], "Moodle, Cornerstone and SuccessFactors are examples."),
    Q("e", "SCORM is...", "A standard that lets e-learning packages talk to an LMS", ["An authoring tool", "A video codec", "A learning theory"],
      "Sharable Content Object Reference Model."),
    Q("e", "In xAPI, a statement is made of...", "Actor, verb and object", ["Title, slide and score", "Page, link and image", "Login, password and email"],
      "For example: 'Asha completed Fire Safety'."),
    Q("e", "Where are xAPI statements stored?", "In a Learning Record Store (LRS)", ["In the course's font file", "In the LMS login page", "In the browser history"],
      "An LRS receives and stores statements."),
    Q("m", "Which file must be at the root of a SCORM package?", "imsmanifest.xml", ["index.css", "package.json", "readme.txt"],
      "The manifest describes the package to the LMS."),
    Q("m", "How does SCORM 2004 differ from SCORM 1.2 in tracking status?", "It tracks completion and success (pass or fail) separately",
      ["It cannot track scores", "It works only offline", "It needs no LMS at all, because packages run on their own in a browser"], "SCORM 2004 splits completion_status and success_status."),
    Q("m", "A course shows 'incomplete' in the LMS even after learners finish. What should you check first?", "The tracking and completion settings in the published output",
      ["The colour of the final slide", "The learners' browser history", "The size of the course logo and the speed of the learners' internet"],
      "Most completion issues come from tracking settings."),
    Q("m", "What can xAPI track that SCORM usually cannot?", "Learning outside the LMS, such as simulations, apps or on-the-job tasks",
      ["Quiz scores inside the LMS", "Course completion", "Learner names and email IDs"], "xAPI can record experiences anywhere."),
    Q("h", "An LMS report shows 340 of 400 enrolled learners completed a course. What is the completion rate?", "85%",
      ["80%", "60%", "34%"], "340 / 400 = 85%.", chk="F(340, 400) * 100"),
    Q("h", "What is cmi5?", "An xAPI profile that defines how an LMS launches and tracks courses",
      ["A newer version of Moodle", "A video format for e-learning", "An accessibility standard that replaces WCAG for e-learning"], "cmi5 combines xAPI with LMS launch rules."),
])
QS["s7"] = ("ideval", [
    Q("e", "What are Kirkpatrick's four levels, in order?", "Reaction, Learning, Behaviour, Results",
      ["Learning, Reaction, Results, Behaviour", "Design, Build, Test, Launch", "Attention, Relevance, Confidence, Satisfaction"], "Level 1 to Level 4."),
    Q("e", "In SAM, what is the 'Savvy Start'?", "A short kickoff where the team and stakeholders brainstorm and sketch prototypes",
      ["The final launch party", "A test for learners", "The first upload of the finished course to the client's LMS for everyone"], "SAM begins with a collaborative Savvy Start."),
    Q("e", "An 'alpha' version of a course is...", "The first complete build, reviewed for content and design issues",
      ["The final approved version", "The storyboard", "The invoice for the project's first payment milestone"], "Alpha, then beta, then gold."),
    Q("e", "What does a pilot test do?", "Tries the course with a small group of real learners before launch", ["Uploads the course to all learners in the company at the same time", "Checks the invoice", "Writes the objectives"],
      "Pilots find problems early."),
    Q("m", "Which measure fits Kirkpatrick Level 3?", "Supervisors' checklists showing staff use the new process on the job",
      ["Learners' happiness score", "Quiz scores at the end of the course compared with a pre-test", "Number of enrolments"], "Level 3 is behaviour on the job."),
    Q("m", "How is SAM mainly different from a strict ADDIE approach?", "It uses quick prototypes and repeated small cycles of design and review",
      ["It skips evaluation completely", "It needs no stakeholders", "It builds the full course before any review, then tests everything at the very end"],
      "SAM is iterative and agile-like."),
    Q("m", "Item analysis shows 95% of learners get a question right, including low scorers. What does that suggest?", "The question may be too easy or give away the answer",
      ["The question is perfect", "The LMS is broken", "Learners must have shared the answers with each other before the test"], "Questions everyone gets right tell you little."),
    Q("m", "Phillips adds which level to Kirkpatrick's model?", "Return on investment (ROI)", ["Reaction", "Attendance", "Accessibility"],
      "Phillips Level 5 compares benefits with costs."),
    Q("h", "A programme costs ₹4,00,000 and brings benefits of ₹10,00,000. What is the ROI using (benefits - costs) / costs?", "150%",
      ["250%", "60%", "40%"], "(10 - 4) / 4 = 150%.", chk="F(1000000 - 400000, 400000) * 100"),
    Q("h", "Average test scores rose from 58% before training to 79% after. What is the gain in percentage points?", "21 points",
      ["36 points", "79 points", "12 points"], "79 - 58 = 21.", chk="79 - 58"),
])
QS["s8"] = ("idpm", [
    Q("e", "Why get the storyboard signed off before development?", "Changes are cheap on paper and costly after building",
      ["The LMS needs a signature", "It makes the project longer", "Developers prefer to work without a storyboard so they can be creative"], "Lock content early to avoid rework."),
    Q("e", "What is scope creep?", "Uncontrolled growth in the project's requirements", ["A new authoring tool", "A slow LMS that cannot handle many learners at once", "A learning theory"],
      "Track changes and their impact."),
    Q("e", "Which is a good habit for review feedback?", "Collect all comments in one sheet with one decision owner",
      ["Accept feedback by phone from anyone", "Make every change as it arrives", "Ignore all feedback after alpha so that the deadline is safe"], "Consolidated feedback avoids conflicts."),
    Q("e", "Why use version numbers on files (v1, v2...)?", "To know which file is current and avoid losing changes",
      ["To make file names longer", "Because LMSs need it", "To hide old files from the client and the SME"], "Version control prevents mistakes."),
    Q("m", "A client adds 3 new modules after storyboard sign-off. What should you do?", "Log the change, estimate the time and cost impact and agree it before building",
      ["Add them quietly to keep the client happy", "Refuse without discussion", "Drop two other modules without telling anyone so the deadline still holds"],
      "Scope changes need an impact estimate and approval."),
    Q("m", "Your SME has only 30 minutes a week. What helps most?", "Send focused questions and draft content for them to correct, not blank pages",
      ["Ask them to write the whole course in a Word file first", "Wait until they are free", "Skip SME review"], "Make SME time count."),
    Q("m", "If your team estimates 100 hours of work per finished hour of a course, how many hours does a 45-minute course need?", "75 hours",
      ["45 hours", "100 hours", "145 hours"], "0.75 x 100 = 75 hours.", chk="F(45, 60) * 100"),
    Q("m", "Which is the right way to use real client data in a sample showcase?", "Don't; rebuild the sample with made-up content",
      ["Use it with the logo blurred", "Use it if the project ended more than a year ago and the client is no longer active", "Use it only in interviews"], "Client work is usually confidential."),
    Q("h", "A project has 3 IDs. Each can build 2 finished minutes per day. How many working days to build 60 finished minutes?", "10 days",
      ["20 days", "30 days", "15 days"], "3 x 2 = 6 minutes a day; 60 / 6 = 10.", chk="F(60, 3 * 2)"),
    Q("h", "Two senior reviewers give opposite feedback on the same screen. What is the best move?",
      "Share both views with the agreed decision owner and record the decision",
      ["Do both versions", "Pick the one you prefer", "Ignore both"], "One owner decides; record it."),
])
QS["s9"] = ("idproj", [
    Q("e", "What makes an ID sample stand out in an interview?", "A clear learner, goal and design choices you can explain",
      ["The most animation", "The longest course", "The most tools listed"], "Show your thinking."),
    Q("m", "Which line best describes a branching scenario sample?", "6-decision complaint-handling scenario in Storyline with variables and consequence-based feedback",
      ["Made a Storyline course", "Know branching", "Did an e-learning sample"], "Specific and clear."),
    Q("e", "What content belongs in a public ID sample?", "Made-up or openly licensed content only",
      ["A past client's course", "Your company's internal training", "Screenshots of a client LMS"], "Respect confidentiality."),
    Q("m", "How should you walk an interviewer through a sample?", "Goal -> learner -> objectives -> design choices -> build -> how you would measure it",
      ["Start with the colour scheme", "List tools only", "Play it silently"], "Follow the framework."),
    Q("h", "An interviewer asks what you would change in your sample. What is the best answer?",
      "Name one real gap, such as weak feedback, and how you would fix it",
      ["Nothing, it is perfect", "Blame the tool", "Talk about another project"], "Honest reflection."),
])

TASKS = {
    "s1": ["Take a free short online course and write a one-page review: which learning principles it uses well and which it breaks.",
           "Map a 20-minute lesson of your choice to Gagne's nine events in a table."],
    "s2": ["Interview a friend about a task they do at work and write a task analysis with steps, decisions and common mistakes.",
           "Write a one-page analysis for a made-up training request: business goal, performance gap, causes and whether training fits."],
    "s3": ["Write 5 ABCD objectives for a workplace skill and one aligned assessment question for each.",
           "Storyboard 10 screens of a module with on-screen text, audio, visuals and interactions."],
    "s4": ["Rewrite 5 dense policy paragraphs into short, active e-learning text and a voice-over script.",
           "Check one of your screens with a contrast checker, add captions to a short video and test keyboard-only navigation."],
    "s5": ["Build a tabs interaction in Storyline (or an open tool) where Next unlocks only after all tabs are visited.",
           "Build a 10-minute Rise or H5P module with a knowledge check and feedback."],
    "s6": ["Set up a free Moodle test site, upload a SCORM package and test completion, score and bookmarking.",
           "Write 5 example xAPI statements (actor, verb, object) for a simulation and explain where they would be stored."],
    "s7": ["Write a Kirkpatrick evaluation plan with one metric for each level for a customer service course.",
           "Run a pilot of your module with 3 people, note where they got stuck and list the changes you would make."],
    "s8": ["Make a project plan for a 30-minute course: phases, review rounds, estimates and risks.",
           "Write a change request for a scope change with its impact on time and cost."],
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
