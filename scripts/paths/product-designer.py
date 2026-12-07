#!/usr/bin/env python3
"""Product Designer: writes the roadmap and quiz JSON.

python3 scripts/paths/product-designer.py            write both files
python3 scripts/paths/product-designer.py --verify   also recompute every number question (exact fractions where money or percent is involved)
"""

import json
import re
import sys
from fractions import Fraction as F  # noqa: F401 - used inside the chk expressions
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "src" / "content"
SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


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


def projects_step(time, milestone, note, demo_label, projects, tp, resources):
    return {"n": 9, "title": "Projects", "time": time, "milestone": milestone, "note": note, "demoLabel": demo_label,
            "projects": projects, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
            "tips": tp, "resources": resources, "id": "s9"}


def interview_step(time, framework, rounds, tp):
    return {"n": 10, "title": "Interview preparation on Nm7", "time": time, "framework": framework,
            "groups": groups(10, [("Rounds", rounds)]), "tips": tp,
            "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                          nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
            "id": "s10", "milestone": "", "note": ""}


def P(pid, title, brief):
    return {"id": f"s9-{pid}", "title": title, "brief": brief}


# Q(level, question, correct, [3 wrong], why, chk=(python expression, expected text in the correct option))
def Q(level, q, correct, wrong, why, chk=None):
    if q.endswith("..."):
        q = q[:-3] + "…"
    return dict(level=level, q=q, correct=correct, wrong=wrong, why=why, chk=chk)

ROLE = "product-designer"

# ---------------------------------------------------------------- roadmap

NNG = web("Nielsen Norman Group articles (free)", "https://www.nngroup.com/articles/")
FIGMA_HELP = web("Figma Learn: help centre and courses", "https://help.figma.com/hc/en-us")
SHAPEUP = web("Shape Up by Basecamp (free book)", "https://basecamp.com/shapeup")

S = []
S.append(step(1, "Product thinking and problem framing", "2-3 weeks",
    [("Core", ["What a product designer does", "Problem statements", "Jobs to be done", "User needs vs business goals", "Product metrics (activation, retention, conversion)",
               "Assumptions and hypotheses", "Prioritisation (impact vs effort, RICE)"]),
     ("Advanced", ["Reading a PRD and writing a design brief", "Opportunity solution trees", "How Indian consumer apps make money", "Market and competitor landscape"])],
    tips(["Before any screen, write one line: who has the problem, what it is and how you'll know it's solved.", "Learn how your product makes money; good design decisions need it."],
         ["Jumping to screens when the problem is still fuzzy.", "Treating every stakeholder request as a requirement."],
         ["Turning a vague request ('make it engaging') into a measurable goal", "An opportunity tree linking one outcome to three ideas you can test"]),
    [SHAPEUP, NNG, yt("Lenny's Podcast", "LennysPodcast"), yt("AJ&Smart", "AJSmart")],
    note="Product designers own a problem end to end: framing, research, flows, UI and impact. Most roles expect 1-3 years of UI/UX work first."))
S.append(step(2, "Research and discovery", "3 weeks",
    [("Core", ["Discovery research plan", "Interviewing users and stakeholders", "Usability testing at scale", "Survey design and sampling", "Synthesising insights",
               "Mining support tickets and app reviews", "Research repository"]),
     ("Advanced", ["Diary studies", "Recruiting panels and research ops", "Mixing research with analytics", "Data privacy basics (DPDP Act, 2023)"])],
    tips(["Pair every analytics drop-off with five conversations that explain the 'why'.", "Write insights as 'users do X because Y, which means Z for us'."],
         ["Research reports nobody reads; share short clips and one-page summaries.", "Collecting personal data you don't need."],
         ["A weekly 30-minute customer call habit for the whole trio", "A research repository the PMs actually search"]),
    [NNG, web("Google UX Design Certificate (Coursera, free to audit)", "https://www.coursera.org/professional-certificates/google-ux-design"),
     web("MeitY (Digital Personal Data Protection Act, 2023)", "https://www.meity.gov.in/"), yt("NNgroup", "NNgroup")]))
S.append(step(3, "Interaction and UX design", "3 weeks",
    [("Core", ["End-to-end user flows", "Interaction patterns for mobile and web", "Information architecture for complex products", "Onboarding design",
               "Forms, checkout and payment flows", "Notifications and permissions", "Edge cases and error recovery"]),
     ("Advanced", ["Service blueprints", "Designing for trust: UPI, KYC and money", "Multi-channel journeys (app, web, WhatsApp)", "Designing AI features"])],
    tips(["Map the whole journey, including what happens off screen (SMS, calls, delivery, refunds).", "Design the unhappy paths as carefully as the happy one."],
         ["Asking for every permission on the first screen.", "Flows that dead-end when a payment or OTP fails."],
         ["A KYC flow that users can pause and finish later", "A service blueprint that shows ops and support changes, not just screens"]),
    [NNG, web("People + AI Guidebook (Google PAIR)", "https://pair.withgoogle.com/guidebook/"), web("Material Design 3", "https://m3.material.io/"),
     yt("Figma", "Figma"), yt("NNgroup", "NNgroup")]))
S.append(step(4, "Visual and UI craft", "2-3 weeks",
    [("Core", ["Advanced Figma (variables, components, prototyping)", "Layout and visual hierarchy craft", "Type scales and colour systems", "Motion and micro-interactions",
               "Platform guidelines (Material, HIG)", "Responsive and adaptive layouts", "Accessibility in visual design"]),
     ("Advanced", ["Data visualisation in products", "Illustration and brand expression", "High-fidelity prototypes for testing"])],
    tips(["Keep raising your craft bar: redo one screen a week until it feels effortless.", "Use real data, real Indian names and real rupee amounts in every mock."],
         ["Pixel polish before the flow is agreed.", "Motion that slows users down."],
         ["A colour system with tested contrast at every step", "A prototype good enough that test users think it is the real app"]),
    [FIGMA_HELP, web("Apple Human Interface Guidelines", "https://developer.apple.com/design/human-interface-guidelines/"), web("Material Design 3 (see Styles: motion)", "https://m3.material.io/"),
     yt("Mizko", "Mizko"), yt("DesignCourse", "DesignCourse")],
    milestone="UI/UX Designer, Associate Product Designer"))
S.append(step(5, "Design systems", "2-3 weeks",
    [("Core", ["Tokens and theming", "Component architecture", "Documentation and usage guidelines", "Governance and contribution", "Design and code parity",
               "Versioning and releasing changes"]),
     ("Advanced", ["Multi-brand systems", "Accessibility built into the system", "Measuring system adoption", "Storybook basics"])],
    tips(["Treat the system as a product: its users are designers and developers.", "Start from components the product uses most, not a full library."],
         ["Building 80 components no team asked for.", "Changing a core component without telling teams."],
         ["Rebranding a product line by swapping one token set", "An adoption dashboard that shows which screens use the system"]),
    [web("Design systems repository (designsystems.com)", "https://www.designsystems.com/"), web("Atlassian Design System", "https://atlassian.design/"),
     web("Storybook docs", "https://storybook.js.org/docs"), yt("Figma", "Figma")]))
S.append(step(6, "Data, experiments and metrics", "2-3 weeks",
    [("Core", ["Funnels and drop-off", "Cohorts and retention", "A/B testing and significance basics", "North star metric", "Guardrail metrics",
               "Analytics tools (Mixpanel, Amplitude, GA4)", "Combining qualitative and quantitative data"]),
     ("Advanced", ["Event tracking plans", "HEART framework", "Experiment pitfalls (novelty effect, peeking)"])],
    tips(["Agree success and guardrail metrics before the design is built.", "Learn enough analytics to answer your own questions without waiting for an analyst."],
         ["Calling a test early because the first day looks good.", "Celebrating clicks while orders or retention fall."],
         ["Finding the biggest funnel leak and fixing it with one change", "An experiment write-up that leadership trusts"]),
    [web("Mixpanel docs", "https://docs.mixpanel.com/"), web("Google Skillshop (Google Analytics, free)", "https://skillshop.withgoogle.com/"), NNG, yt("Lenny's Podcast", "LennysPodcast")]))
S.append(step(7, "Collaboration, delivery and influence", "2 weeks",
    [("Core", ["Working in a product trio", "Design critiques", "Presenting to leadership", "Writing design rationale", "Scoping MVPs and phasing", "Handoff and design QA",
               "Agile delivery and shipping rhythm"]),
     ("Advanced", ["Workshops and design sprints", "Negotiating trade-offs", "Mentoring junior designers"])],
    tips(["Bring engineers into discovery; they spot cheaper solutions.", "Write a one-page rationale for every big decision: problem, options, choice, evidence."],
         ["Throwing finished designs over the wall.", "Defending pixels instead of outcomes."],
         ["Cutting scope by half while keeping the core value", "Running a 5-day sprint that ends in a tested prototype"]),
    [web("GV design sprint", "https://www.gv.com/sprint/"), SHAPEUP, yt("AJ&Smart", "AJSmart"), yt("Lenny's Podcast", "LennysPodcast")],
    milestone="Product Designer"))
S.append(step(8, "Strategy, AI and growth", "2 weeks",
    [("Core", ["Product vision and design strategy", "Designing AI features (trust, errors, feedback)", "Growth design (activation, referrals)", "Monetisation and pricing pages",
               "Ethical design and dark patterns", "Localisation for Bharat users"]),
     ("Advanced", ["Measuring design impact", "IC and manager career paths", "AI tools in your design workflow"])],
    tips(["Tie every design goal to a company goal and a user outcome.", "Design for India beyond metros: languages, low-end phones, cash and UPI habits."],
         ["Growth hacks that trick users; they hurt trust and may break consumer rules.", "Shipping AI features with no way to correct a wrong answer."],
         ["A vision prototype that aligns leadership for a year", "An AI feature with clear limits, sources and feedback"]),
    [web("People + AI Guidebook (Google PAIR)", "https://pair.withgoogle.com/guidebook/"), web("Department of Consumer Affairs (dark patterns guidelines)", "https://consumeraffairs.nic.in/"),
     NNG, yt("Google Design", "GoogleDesign")],
    milestone="Senior Product Designer"))

PROJECTS = [
    P("end-to-end-feature", "End-to-end feature case study",
      "Design 'split a bill' for a UPI app: problem framing, interviews, metrics, flows with edge cases, UI, a usability test and a launch and measurement plan."),
    P("growth-experiment", "Onboarding growth experiment",
      "Find the biggest drop-off in an app's sign-up funnel (public or made-up data), design two variants and write the A/B test plan with success and guardrail metrics."),
    P("design-system", "Design system with documentation",
      "Tokens, 15 components with variants and states, multi-brand theming and usage docs, plus a page on how teams contribute."),
    P("ai-feature", "AI feature design",
      "Design an AI feature (for example, automatic expense categories in a budgeting app) with confidence cues, error recovery, user feedback and privacy notes."),
]
S.append(projects_step("4-6 weeks", "Product Designer, Associate Product Designer",
    "A project ticks only when you add its Figma file link and a case study link.", "Case study link", PROJECTS,
    tips(["Lead each case study with context, your role, the problem and the impact; then the process.", "Show trade-offs you made and what you'd change next."],
         ["Case studies that are only pretty screens.", "Hiding who else worked on a team project."],
         ["Real or realistic metrics with clear assumptions", "A 5-minute version of each story for interviews"]),
    [web("Behance (UI/UX gallery)", "https://www.behance.net/galleries/ui-ux"), FIGMA_HELP]))
S.append(interview_step("2 weeks", "Context -> Problem -> Research -> Options and trade-offs -> Solution -> Impact",
    ["Portfolio presentation", "Product design challenge (whiteboard)", "App critique and product sense", "Metrics and experiments discussion", "Craft review in Figma",
     "Collaboration and behavioural round"],
    tips(["Present one case study in 15 minutes with the framework and leave time for questions.", "In a whiteboard challenge, clarify the user, goal and constraints before sketching."],
         ["Taking credit for team decisions.", "Answering metrics questions with only 'engagement'."],
         ["Explaining a project that failed and what you learnt", "Handling a disagreement with a PM using evidence"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": "Product Designer",
    "line": f"Design whole apps and features, from the problem to the screens and the results: product thinking, discovery research, interaction design, UI craft, design systems, metrics and experiments, collaboration and strategy. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Own the problem, not just the pixels.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Graduate who already knows UI/UX basics and Figma", "time": "7-8 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already works as a UI/UX or visual designer", "time": "4-5 months", "quick": ["s3", "s4"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already ships product features as a designer", "time": "2-3 months", "known": ["s3", "s4"]},
    ],
    "freshersTip": "Tip: few companies hire Product Designers straight from college. Start as a UI/UX Designer or design intern and grow into this role within 1-3 years.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Frame problems with clear goals and metrics", "Run discovery research and turn it into decisions", "Design complete flows, including every edge case",
               "Build and govern a design system", "Plan and read A/B tests and funnels", "Present and defend design decisions to leadership"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("pdframe", [
    Q("easy", "A good problem statement...", "describes the user, their need and why it matters, without naming a solution", ["names the exact screen to build",
      "lists the colours to use", "is decided by the most senior person"], "Solutions come after the problem is clear."),
    Q("easy", "Which is a retention metric?", "Share of new users who are still active in week 4", ["Number of screens designed", "Size of the Figma file",
      "Number of app store screenshots"], "Retention measures whether people keep coming back."),
    Q("easy", "In a RICE prioritisation score, the E stands for...", "Effort", ["Engagement", "Experience", "Estimate"],
      "RICE = Reach x Impact x Confidence / Effort."),
    Q("easy", "Jobs to be done asks...", "what progress a user is trying to make in a particular situation", ["what job title the user has",
      "which tasks the design team must finish", "how many jobs the product creates"], "It focuses on motivation, not demographics."),
    Q("medium", "RICE: reach 2,000 users, impact 2, confidence 80%, effort 4 person-weeks. What is the score?", "800", ["1,600", "400", "3,200"],
      "2,000 x 2 x 0.8 / 4 = 800.", chk=("2000 * 2 * F(8, 10) / 4", "800")),
    Q("medium", "For a food delivery app, activation is best defined as...", "a new user placing their first order", ["downloading the app",
      "opening the app once", "seeing the home screen"], "Activation is the first moment of real value."),
    Q("medium", "A PM asks for a feature 'because a competitor has it'. What do you do first?", "Ask what user problem or goal it serves and look for evidence before prioritising",
      ["Start designing right away", "Refuse to discuss it", "Copy the competitor's screens"], "Competitor parity is not a user need by itself."),
    Q("medium", "Which is a testable hypothesis?", "If we show delivery time on each restaurant card, more users will place an order within 2 minutes",
      ["Users will love the new design", "The app should feel modern", "Engagement will be better"], "A hypothesis names a change, a behaviour and a measure."),
    Q("hard", "Sales wants more ads in the feed, but users already complain about clutter. What is the best approach?",
      "State both goals, design options and test them with guardrail metrics like retention and session length", ["Add the ads; revenue always wins",
      "Refuse all ads", "Ask users in a poll whether they like ads"], "Balance business and user goals with evidence."),
    Q("hard", "A platform earns 20% commission on a ₹500 order and pays a ₹40 delivery subsidy. What does it keep per order before other costs?", "₹60",
      ["₹100", "₹140", "₹40"], "20% of ₹500 is ₹100, minus ₹40 = ₹60.", chk=("500 * F(20, 100) - 40", "60")),
])
QS["s2"] = ("pdresearch", [
    Q("easy", "Discovery research is done...", "before a solution is chosen, to understand the problem and the users", ["only after launch",
      "only by the marketing team", "to test the final colours"], "Discovery reduces the risk of building the wrong thing."),
    Q("easy", "Why read app store reviews and support tickets?", "They show real problems in users' own words, at scale", ["They replace all other research",
      "They are always positive", "They show the app's code"], "Great for spotting patterns to dig into."),
    Q("easy", "A research repository is...", "a shared, searchable home for past research findings", ["a folder of design files", "a Git repository of code",
      "a list of job applicants"], "It stops teams repeating research."),
    Q("easy", "Stakeholder interviews help you understand...", "business goals, constraints and history from people inside the company",
      ["only end users' habits", "the code architecture", "the office layout"], "They reveal what success means to the business."),
    Q("medium", "In a diary study, participants...", "record their experiences over several days or weeks", ["write a diary of the designer's work",
      "test one prototype for 5 minutes", "fill one survey"], "Good for habits like weekly grocery orders."),
    Q("medium", "You survey users only through an in-app pop-up. Which bias is likely?", "Only active users answer, so people who stopped using the app are missing",
      ["No bias at all", "Only new users answer", "Only developers answer"], "Reach churned users by email or calls too."),
    Q("medium", "Which combination gives the strongest evidence about a problem?", "Analytics showing a drop-off plus interviews explaining why",
      ["One stakeholder's opinion", "A competitor's press release", "A single survey question"], "What and why together."),
    Q("medium", "Why does India's Digital Personal Data Protection Act, 2023 matter in research work?", "Personal data needs a clear purpose, notice and consent, and should be minimal and kept safe",
      ["It bans all user research", "It applies only to banks", "It only covers printed forms"], "Collect only what you need and protect it."),
    Q("hard", "In 10 interviews, 3 people describe a pain point strongly. How should you report it?",
      "As a signal from 3 of 10 participants, with quotes, and suggest sizing it with data or a survey", ["As '30% of all users have this problem'",
      "Ignore it because it's under half", "As a confirmed top priority"], "Small samples show what exists, not how common it is."),
    Q("hard", "A survey of 400 users finds 52% prefer option A, with a margin of error of about 5 percentage points. What should you conclude?",
      "It is too close to call; this is not clear evidence for A", ["A clearly wins", "B clearly wins", "The survey is useless"],
      "52% plus or minus 5 includes 50%, so the two options are roughly tied."),
])
QS["s3"] = ("pdux", [
    Q("easy", "A service blueprint shows...", "the user's journey alongside the people, systems and processes behind the scenes",
      ["only the app's colour palette", "the server's code", "a single screen"], "It reveals off-screen causes of bad experiences."),
    Q("easy", "When should an app ask for location permission?", "When a feature needs it, with a clear reason", ["On the very first screen with no reason",
      "Never", "After every tap"], "Context raises acceptance and trust."),
    Q("easy", "Good onboarding...", "gets users to their first success quickly, asking only what's needed", ["shows 10 tutorial screens first",
      "asks for every detail up front", "hides the skip button"], "Value first, details later."),
    Q("easy", "Edge cases are...", "unusual but possible situations, like no network, very long names or failed payments", ["the corners of the screen",
      "features for power users only", "bugs in Figma"], "Design them before developers find them."),
    Q("medium", "Many users drop off at the KYC step where PAN and Aadhaar details are asked. What helps most?",
      "Explain why it's needed, show progress, let users save and continue later, and make errors specific", ["Ask for more documents at once", "Remove all instructions",
      "Add a countdown timer"], "Trust and clarity reduce drop-off in sensitive steps."),
    Q("medium", "Push notifications should be...", "relevant, timely and easy to control, with sensible frequency limits", ["sent as often as possible",
      "the same for every user", "impossible to turn off"], "Spammy notifications lead to uninstalls."),
    Q("medium", "At checkout users pick a slot, address and payment. What reduces mistakes?", "A clear summary before paying, with each part editable in place",
      ["Hiding the address", "Auto-paying when they open the cart", "Making them start over to change anything"], "Let users review and fix easily."),
    Q("medium", "Designing an AI chat feature, what must the design handle?", "Wrong or unsure answers: show limits, sources where possible, and easy ways to correct or report",
      ["Nothing; AI is always right", "Only the loading animation", "Only the chat bubble colours"], "Plan for AI errors from the start."),
    Q("hard", "A UPI payment stays 'pending' for 2 minutes. What should the screen do?",
      "Say it is processing, that money won't be taken twice, what happens next, and avoid a second Pay button", ["Show 'Failed' and ask to pay again",
      "Show a blank screen", "Close the app"], "Pending states need reassurance and no duplicate payments."),
    Q("hard", "A user starts a booking on WhatsApp and finishes it in the app. What matters most?", "Shared state and the same terms, so the booking continues where they left off",
      ["A different design on each channel", "Asking the user to start again", "Only supporting the app"], "Journeys cross channels; data and language must too."),
])
QS["s4"] = ("pdcraft", [
    Q("easy", "Why use motion in a product's UI?", "To explain changes, give feedback and guide attention", ["To make every screen busier", "To slow users down on purpose",
      "Because the app store requires it"], "Motion should have a job."),
    Q("easy", "Why follow Material Design or Apple's HIG on those platforms?", "Users expect platform patterns, so they learn the app faster", ["They are legally required",
      "They make the app download faster", "They remove the need for testing"], "Break conventions only for a reason."),
    Q("easy", "Adaptive layouts...", "change their structure for different screen sizes, instead of just stretching", ["only work on desktop", "use fixed pixel widths",
      "hide all content on phones"], "A tablet may show list and detail side by side."),
    Q("easy", "Using real data in mock-ups helps because...", "long names, big amounts and empty fields show up problems early", ["it makes files smaller",
      "lorem ipsum is banned", "clients like random names"], "Design for reality, not ideal content."),
    Q("medium", "A type scale starts at 16 px with a ratio of 1.25. What is the next size up?", "20 px", ["18 px", "24 px", "32 px"],
      "16 x 1.25 = 20.", chk=("16 * F(5, 4)", "20")),
    Q("medium", "Most UI transitions should last about...", "100-500 milliseconds", ["2-3 seconds", "5 seconds", "1 minute"],
      "Long transitions feel slow; very short ones feel abrupt."),
    Q("medium", "A dashboard compares this month's sales across 5 cities. Which chart is clearest?", "A sorted bar chart", ["A 3D pie chart", "A radar chart", "A scatter plot"],
      "Bars make comparisons easy to read."),
    Q("medium", "Why test a new visual direction with a high-fidelity prototype?", "Visual details affect trust and understanding, which grey wireframes can't show",
      ["Low-fidelity prototypes are banned", "High fidelity is always faster to make", "Users can't click wireframes"], "Match fidelity to the question you're testing."),
    Q("hard", "You need a primary blue that passes 4.5:1 on white plus hover and pressed states. What is the best approach?",
      "Build a tonal scale (for example 50-900) and choose steps tested for contrast", ["Pick any blue that looks nice", "Use opacity changes only",
      "Let developers pick the shades"], "Tonal scales make states and themes predictable."),
    Q("hard", "A user turns on 'reduce motion' in their phone settings. What should your app do?", "Replace large movement animations with simple fades or none",
      ["Ignore it", "Make animations faster", "Turn off all colours"], "Big motion can cause discomfort for some people."),
])
QS["s5"] = ("pdsystem", [
    Q("easy", "Component documentation should include...", "when to use it, variants, states, do's and don'ts, and accessibility notes",
      ["only a screenshot", "the designer's name", "the Figma file size"], "Docs prevent misuse."),
    Q("easy", "A contribution model in a design system explains...", "how teams propose, review and add new components", ["how to pay designers",
      "which fonts are free", "how to delete the system"], "Clear contribution keeps the system alive."),
    Q("easy", "Design and code parity means...", "Figma components match the coded components in names, options and behaviour",
      ["designers write all the code", "code is copied from Figma automatically", "designs are printed for developers"], "Parity cuts handoff confusion."),
    Q("easy", "In a design system team, what is Storybook mainly used for?", "build, view and document UI components in code, one at a time", ["write user stories for PMs", "store design files",
      "run usability tests"], "Many teams link Storybook from their system docs."),
    Q("medium", "Why are semantic token names like 'color-text-danger' better than raw names like 'red-500' in components?",
      "They describe purpose, so themes can change the value without renaming", ["They are shorter", "Figma requires them", "They load faster"],
      "Raw values sit underneath; components use the semantic layer."),
    Q("medium", "Why version a design system?", "So teams know what changed, can plan upgrades and avoid surprise breaks", ["To make it look bigger",
      "Because Figma charges per version", "To stop teams using it"], "Release notes build trust."),
    Q("medium", "Three teams built their own date pickers. As the system owner, what do you do?",
      "Audit them, agree on shared needs, build one component and help teams move to it", ["Pick one at random", "Leave all three", "Ban date pickers"],
      "Consolidate with the teams, not against them."),
    Q("medium", "One product line needs a different brand colour but the same components. How?", "A multi-brand token layer: same components, different brand token values",
      ["Copy the whole library and recolour", "Use a plugin to tint screenshots", "Tell developers to hard-code colours"], "Tokens make theming cheap."),
    Q("hard", "How can you measure design system adoption?", "Track the share of screens or code using system components (library analytics, code scans) and survey teams",
      ["Count Slack messages", "Count the components you built", "Ask only the system team"], "Adoption and satisfaction show real value."),
    Q("hard", "A team wants to detach and change a core button for one campaign. What is the best response?",
      "Understand the need; if it's real and repeatable, add a supported variant, otherwise keep the standard", ["Always allow detaching", "Never discuss it",
      "Delete the button from the system"], "Variants handle real needs without breaking consistency."),
])
QS["s6"] = ("pdmetrics", [
    Q("easy", "A funnel chart shows...", "how many users move through each step and where they drop off", ["the colours used per screen",
      "how much each designer worked", "server speed"], "Funnels find the biggest leaks."),
    Q("easy", "A cohort is...", "a group of users who share a start date or trait, followed over time", ["a type of chart", "a design component",
      "a team of designers"], "Cohorts show if retention is improving."),
    Q("easy", "A guardrail metric is...", "a metric you watch so a win in one place doesn't cause harm, like cancellations or crashes",
      ["the main goal metric", "a CSS property", "a security password"], "It protects against harmful wins."),
    Q("easy", "Which tools are used for product analytics events?", "Mixpanel or Amplitude", ["Photoshop or Illustrator", "Premiere Pro", "Tally"],
      "GA4 is also common, especially for web."),
    Q("medium", "Sign-up funnel: 10,000 start, 6,000 enter a phone number, 4,500 verify the OTP and 3,600 finish. What share of starters finish?", "36%",
      ["60%", "45%", "80%"], "3,600 / 10,000 = 36%.", chk=("F(3600, 10000) * 100", "36")),
    Q("medium", "In the funnel 10,000 -> 6,000 -> 4,500 -> 3,600, which step loses the most users?", "Start to phone number (4,000 lost)",
      ["Phone to OTP (1,500 lost)", "OTP to finish (900 lost)", "All steps lose the same"], "Fix the biggest leak first.", chk=("10000 - 6000", "4000")),
    Q("medium", "The HEART framework stands for...", "Happiness, Engagement, Adoption, Retention, Task success", ["Health, Effort, Action, Reach, Time",
      "Habit, Ease, Access, Revenue, Trust", "Hours, Errors, Apps, Reviews, Tests"], "It was developed at Google for UX metrics."),
    Q("medium", "A good north star metric...", "captures the core value users get, like weekly orders delivered on time", ["counts app downloads only",
      "changes every week", "measures designer output"], "It aligns teams on value."),
    Q("hard", "You check an A/B test every day and stop it the first day B looks significant. What is the problem?",
      "Repeated peeking raises false positives; set the sample size and duration in advance", ["Nothing; early wins are real", "The test needed more colours",
      "A/B tests must always run a full year"], "Decide the stopping rule before starting."),
    Q("hard", "A redesign lifts clicks 15% in week 1, but the lift fades to zero by week 4. What is the likely cause?", "A novelty effect",
      ["A permanent improvement", "A bug in the analytics tool always", "Seasonality can never cause this"], "Run tests long enough to see past the novelty."),
])
QS["s7"] = ("pdcollab", [
    Q("easy", "The 'product trio' usually means...", "the product manager, designer and engineering lead working together", ["three designers on one screen",
      "three versions of a design", "the CEO, CFO and CTO"], "Trios share discovery and delivery decisions."),
    Q("easy", "In a design critique, useful feedback...", "links comments to the goal and the user, not personal taste", ["is only about colours",
      "is given after launch", "is 'I don't like it'"], "Critique the work against its goal."),
    Q("easy", "An MVP is...", "the smallest version that tests whether the idea works for users", ["the most valuable person", "the final, complete product",
      "a marketing video"], "Learn fast, then invest more."),
    Q("easy", "Design rationale is...", "a short written explanation of why you chose a design, with evidence and trade-offs", ["the Figma version history",
      "a list of fonts", "the price of the project"], "It helps others understand and support your decision."),
    Q("medium", "Engineering estimates your design at 6 weeks; the deadline is 3. What do you do?", "Work with them on a phased version that solves the core problem in 3 weeks",
      ["Insist on the full design", "Let engineering cut whatever they want", "Move the deadline yourself"], "Phase scope; keep the core value."),
    Q("medium", "When presenting to leadership, start with...", "the problem, the impact and your recommendation, then the details", ["every screen in order",
      "your design tools", "the history of the project"], "Leaders need the decision first."),
    Q("medium", "A design sprint is...", "a time-boxed process (often 5 days) that goes from a problem to a tested prototype", ["a race to finish all screens",
      "a weekly team lunch", "a coding marathon"], "Useful for big, risky questions."),
    Q("medium", "A junior designer's work has problems. What is good mentoring?", "Ask questions that help them see the issue, give specific feedback and pair on fixes",
      ["Redo it yourself silently", "Criticise in public", "Ignore it"], "Grow people, not just designs."),
    Q("hard", "The PM and engineer disagree on a scope cut that affects users. What is your role?",
      "Bring user evidence and options with trade-offs so the trio can decide together", ["Stay out of it", "Side with whoever is senior",
      "Escalate to the CEO immediately"], "Designers represent users in trade-offs."),
    Q("hard", "After launch, the built feature differs from the design in several places. What prevents this next time?",
      "Design QA before release, clear specs and early check-ins with developers", ["Blame the developers", "Bigger mock-ups", "Stop reviewing builds"],
      "Quality is a shared process."),
])
QS["s8"] = ("pdstrategy", [
    Q("easy", "A dark pattern is...", "a design that tricks users into actions they didn't intend, like hidden costs or sneaky subscriptions",
      ["a dark mode theme", "a black colour palette", "a night-time notification"], "Dark patterns damage trust."),
    Q("easy", "In 2023, India's Central Consumer Protection Authority issued guidelines on...", "preventing dark patterns on online platforms",
      ["app icon sizes", "font licensing", "screen resolutions"], "They list practices such as false urgency and basket sneaking."),
    Q("easy", "Designing for Bharat users usually means...", "supporting Indian languages, simple flows, low-end phones and local payment habits",
      ["English-only screens", "heavy animations everywhere", "designing only for metros"], "Most new internet users are outside big cities."),
    Q("easy", "Design strategy connects...", "user needs and design work to the company's goals over time", ["fonts to colours", "designers to printers",
      "files to folders"], "Strategy guides many decisions, not one screen."),
    Q("medium", "An AI feature sometimes gives wrong answers. Which design choice builds trust?", "Show confidence or sources, let users edit or undo, and ask for feedback",
      ["Hide that it is AI", "Remove the feedback button", "Show answers in bold to look sure"], "Honest limits build lasting trust."),
    Q("medium", "Which referral design usually works best?", "A clear reward, a one-tap share (like WhatsApp) and tracking from invite to sign-up",
      ["A long form before sharing", "A hidden referral page", "Rewards with unclear rules"], "Lower friction, clear value."),
    Q("medium", "How can you show the impact of your design work?", "Before-and-after metrics tied to goals, plus user quotes", ["Number of screens made",
      "Hours spent in Figma", "Likes on Dribbble"], "Impact is what changed for users and the business."),
    Q("medium", "A pricing page should...", "show plans and full prices clearly, compare features simply and highlight the most chosen plan",
      ["hide the total until payment", "list 40 features per plan", "show prices only after sign-up"], "Clarity converts better and builds trust."),
    Q("hard", "Leadership asks you to pre-tick 'Add insurance ₹49' at checkout to raise revenue. What do you say?",
      "It's a dark pattern (adding an item without clear choice), hurts trust and can breach consumer guidelines; propose a clear opt-in", ["Agree; small amounts don't matter",
      "Agree but make the text smaller", "Hide the add-on in the final total only"], "Offer an honest alternative that still meets the goal."),
    Q("hard", "Senior designers often choose between IC and manager paths. Which statement is true?",
      "Both can be senior; ICs lead through craft and influence, managers through people and process", ["Only managers can be senior",
      "ICs stop growing after 3 years", "Managers no longer need design judgement"], "Pick the path that fits your strengths."),
])

TASKS = {
    "s1": ["Pick a feature in an Indian app you use and write a one-page brief: problem, users, success metric, guardrail and three assumptions.",
           "Score 6 feature ideas for a made-up app with RICE and explain the top two to a friend."],
    "s2": ["Read 100 app store reviews of an app, tag them into themes and pick the top 3 problems with quotes.",
           "Write a discovery plan (questions, methods, participants, timeline) and run 3 interviews."],
    "s3": ["Draw a service blueprint for ordering medicine or groceries online, including delivery, refunds and support.",
           "Design all states for a payment flow: success, pending, failed, timeout, and refund."],
    "s4": ["Build a tonal colour scale and type scale in Figma variables and check contrast at every step.",
           "Redesign one dense screen (a statement or a dashboard) for both phone and tablet."],
    "s5": ["Audit 3 apps' buttons and inputs, then write documentation for one component with variants, states and do's and don'ts.",
           "Set up primitive and semantic tokens with two brand themes and switch between them on 3 screens."],
    "s6": ["Make a tracking plan (event names, properties, when they fire) for a 4-step onboarding.",
           "Write an A/B test plan: hypothesis, variants, primary and guardrail metrics, sample size estimate and duration."],
    "s7": ["Write a one-page design rationale for a past project: problem, options, decision, evidence and trade-offs.",
           "Run a 45-minute design critique with 2 friends using a clear goal and feedback rules, and note what you changed."],
    "s8": ["List 5 dark patterns you've seen in apps and redesign each one honestly while keeping the business goal.",
           "Design the error, feedback and undo states for an AI feature of your choice."],
}

QS["s9"] = ("pdproj", [
    Q("easy", "How should a product design case study begin?", "With context, your role, the problem and the impact", ["With the final screens only",
      "With a list of tools", "With your life story"], "Hiring managers scan the top first."),
    Q("medium", "Which case study headline is the strongest?", "Redesigned bill splitting in a UPI app; completed splits rose from 41% to 63% in a 2-week test",
      ["Designed a payments feature", "Worked on an app", "Made screens in Figma"], "Specific outcome, clear scope."),
    Q("medium", "In a team project, how should you describe your contribution?", "Clearly say what you did and what others did", ["Claim all the work",
      "Leave out your role", "Name only the tools"], "Honesty builds trust in interviews."),
    Q("easy", "What data can you show in a case study from a past job?", "Only what your employer allows, with sensitive numbers hidden or shown as percentages",
      ["All internal dashboards", "Customer phone numbers", "Salary sheets"], "Protect confidential data."),
    Q("hard", "An interviewer asks what you would do differently on your project. What is the best answer?",
      "Name a real trade-off or miss, what you learnt and how you'd test it earlier next time", ["Nothing; it was perfect",
      "Blame the PM", "Say you'd use a different font"], "Reflection shows seniority."),
])


def build_quiz():
    out = {"passPct": 70, "steps": {}}
    for k in range(1, 10):
        sid = f"s{k}"
        key, qs = QS[sid]
        if k < 9:
            assert len(qs) == 10 and sum(x["level"] == "hard" for x in qs) == 2, sid
        items = []
        for i, x in enumerate(qs):
            slot = SLOTS[(i + k) % len(SLOTS)]
            opts = list(x["wrong"])
            assert len(opts) == 3, (sid, i)
            opts.insert(slot, x["correct"])
            items.append({"id": f"{key}-{i + 1}", "level": x["level"], "q": x["q"], "code": "", "options": opts, "answer": slot, "why": x["why"]})
        out["steps"][sid] = {"key": key, "questions": items, "tasks": TASKS.get(sid, [])}
    return out


def fmt(v):
    if isinstance(v, F) and v.denominator == 1:
        v = int(v)
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, F):
        v = float(v)
    if isinstance(v, float):
        v = round(v, 2)
    return str(v)


def verify():
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            if not x["chk"]:
                continue
            expr, want = x["chk"]
            got = fmt(eval(expr))  # noqa: S307 - our own constant expressions
            ok = got == want and want.replace(",", "") in x["correct"].replace(",", "")
            bad += not ok
            print(f"{'OK ' if ok else 'BAD'} {key}-{i + 1}: got {got} want {want}")
    return bad


if __name__ == "__main__":
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(build_quiz(), indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", TOPICS)
    if "--verify" in sys.argv:
        sys.exit(1 if verify() else 0)
