#!/usr/bin/env python3
"""UI/UX Designer: writes the roadmap and quiz JSON.

python3 scripts/paths/ui-ux-designer.py            write both files
python3 scripts/paths/ui-ux-designer.py --verify   also recompute every number question (exact fractions where money or percent is involved)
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

ROLE = "ui-ux-designer"

# ---------------------------------------------------------------- roadmap

FIGMA_HELP = web("Figma Learn: help centre and courses", "https://help.figma.com/hc/en-us")
NNG = web("Nielsen Norman Group articles (free)", "https://www.nngroup.com/articles/")
GOOGLE_UX = web("Google UX Design Certificate (Coursera, free to audit)", "https://www.coursera.org/professional-certificates/google-ux-design")
IDF = web("Interaction Design Foundation: free UX literature", "https://www.interaction-design.org/literature")

S = []
S.append(step(1, "Design foundations", "2-3 weeks",
    [("Core", ["What UI and UX mean", "The design process (double diamond)", "Visual hierarchy", "Typography basics", "Colour theory and palettes",
               "Spacing and the 8-point grid", "Layout grids and alignment", "Gestalt principles"]),
     ("Advanced", ["Laws of UX (Fitts, Hick, Jakob)", "F and Z reading patterns", "Icons and imagery basics", "UI teardown of apps you use daily"])],
    tips(["Pick 3 apps you use every day (UPI, food delivery, a bank) and write down why each screen works or doesn't.", "Copy great screens pixel by pixel in Figma once; you learn spacing and type fast."],
         ["Jumping into colours and gradients before you can explain hierarchy.", "Using five fonts and ten colours on one screen."],
         ["Explaining a design decision with a named principle", "Building a type scale and colour palette from scratch"]),
    [web("Laws of UX", "https://lawsofux.com/"), web("Google Fonts Knowledge (typography basics)", "https://fonts.google.com/knowledge"), IDF,
     yt("Flux Academy", "FluxAcademy"), yt("DesignCourse", "DesignCourse"), yt("Juxtopposed", "juxtopposed")],
    note="No drawing talent needed. UI/UX is about solving problems for people; good taste grows with practice."))
S.append(step(2, "Figma essentials", "3 weeks",
    [("Core", ["Frames, shapes and layers", "Auto layout", "Components and instances", "Variants and component properties", "Styles and variables",
               "Constraints and resizing", "Plugins and community files"]),
     ("Advanced", ["Interactive components", "Variable modes for light and dark", "Branching and version history", "Team libraries", "Figma shortcuts for speed"])],
    tips(["Use auto layout on every card, button and list from day one.", "Name layers and components as you go; developers and teammates read them."],
         ["Detaching instances to make quick changes; it breaks your system.", "Grouping everything instead of using frames and auto layout."],
         ["A button component with size, state and icon variants", "One file that switches light and dark with a variable mode"]),
    [FIGMA_HELP, yt("Figma", "Figma"), yt("Mizko", "Mizko"), yt("Kevin Stratvert", "KevinStratvert")],
    milestone="UI Design intern"))
S.append(step(3, "User research", "3 weeks",
    [("Core", ["Research goals and questions", "User interviews", "Surveys", "Competitive analysis", "Personas", "Empathy maps", "User journey maps", "Affinity mapping"]),
     ("Advanced", ["Jobs to be done", "Recruiting users and taking consent", "Research across Indian cities and languages", "Contextual inquiry"])],
    tips(["Ask about past behaviour ('tell me about the last time you booked a bus ticket'), not opinions about the future.", "Talk to at least 5 real users before you draw a single screen."],
         ["Leading questions like 'Wouldn't it be nice if...'.", "Personas made up at a desk with no research behind them."],
         ["Interviewing a user in Hindi or your regional language and translating the notes", "A journey map that shows where users drop off and why"]),
    [NNG, GOOGLE_UX, web("Which UX research methods to use (Nielsen Norman Group)", "https://www.nngroup.com/articles/which-ux-research-methods/"), yt("NNgroup", "NNgroup"), yt("AJ&Smart", "AJSmart")]))
S.append(step(4, "Information architecture and wireframes", "2-3 weeks",
    [("Core", ["Information architecture", "Card sorting", "Sitemaps", "User flows", "Low-fidelity wireframes", "Navigation patterns", "Content-first design"]),
     ("Advanced", ["Tree testing", "Mobile-first layouts", "Form design", "Empty, error and loading states"])],
    tips(["Sketch on paper first: 10 rough ideas in 10 minutes beat one polished idea.", "Draw the user flow before the screens so no step is missed."],
         ["Adding colour and images to wireframes; people then judge the look, not the flow.", "Forgetting what happens when there is no data, no internet or an error."],
         ["Designing the offline state for a user on patchy 4G", "A flow that handles a failed UPI payment calmly"]),
    [NNG, web("Card sorting (Nielsen Norman Group)", "https://www.nngroup.com/articles/card-sorting-definition/"), IDF, yt("AJ&Smart", "AJSmart"), yt("Flux Academy", "FluxAcademy")]))
S.append(step(5, "UI design and design systems", "3-4 weeks",
    [("Core", ["Material Design 3 basics", "Apple Human Interface Guidelines basics", "Responsive design and breakpoints", "Buttons, inputs and cards",
               "Lists, tables and data display", "Design tokens", "Building a small design system", "Dark mode"]),
     ("Advanced", ["Micro-interactions", "Illustrations and photos in UI", "Designing for low-end Android phones", "Multi-language UI (Hindi and regional scripts)"])],
    tips(["Follow the platform guidelines first; break them only with a reason.", "Design with real content: real Indian names, prices in rupees and long addresses."],
         ["Tiny grey text on white because it 'looks clean'.", "Designing only for the latest iPhone when most of your users are on budget Android phones."],
         ["A screen that still works when the text is in Tamil and 40% longer", "Tokens that let you rebrand a whole app by changing a few values"]),
    [web("Material Design 3", "https://m3.material.io/"), web("Apple Human Interface Guidelines", "https://developer.apple.com/design/human-interface-guidelines/"),
     web("Design systems repository (designsystems.com)", "https://www.designsystems.com/"), yt("DesignCourse", "DesignCourse"), yt("Mizko", "Mizko"),
     yt("Google Design", "GoogleDesign")],
    milestone="UI Designer, Junior UI/UX Designer"))
S.append(step(6, "Prototyping and usability testing", "2-3 weeks",
    [("Core", ["Clickable prototypes", "Smart animate and transitions", "Usability test plan", "Moderated testing", "Unmoderated testing", "Think-aloud method",
               "Nielsen's 10 usability heuristics", "Rating issues by severity"]),
     ("Advanced", ["System Usability Scale (SUS)", "A/B testing basics", "Iterating from findings", "Writing a test report"])],
    tips(["Give users a task, not a tour: 'Book a seat for Friday', then stay quiet and watch.", "Test early with rough prototypes; changes are cheap then."],
         ["Helping the user during a test; you lose the finding.", "Testing only with friends who are designers."],
         ["Finding 80% of big problems with 5 users in one afternoon", "Turning test notes into a ranked list of fixes the team agrees on"]),
    [NNG, FIGMA_HELP, GOOGLE_UX, yt("NNgroup", "NNgroup"), yt("Figma", "Figma")]))
S.append(step(7, "Accessibility and UX writing", "2 weeks",
    [("Core", ["WCAG 2.2 basics", "Colour contrast", "Touch target size", "Screen reader basics", "Focus order and keyboard use", "UX writing basics", "Error messages",
               "Microcopy and buttons"]),
     ("Advanced", ["Accessible forms", "Designing for first-time internet users", "Alt text and captions"])],
    tips(["Check contrast for every text style with a contrast checker, not by eye.", "Write button labels as verbs that say what happens: 'Pay ₹250', not 'Submit'."],
         ["Showing errors only with red colour.", "Jargon like 'Invalid input' or 'Error 4021' in messages users see."],
         ["Testing your app with TalkBack on an Android phone", "Rewriting a scary error message so users know exactly what to do next"]),
    [web("WCAG overview (W3C WAI)", "https://www.w3.org/WAI/standards-guidelines/wcag/"), web("WebAIM contrast checker", "https://webaim.org/resources/contrastchecker/"),
     web("Material Design 3 (see Foundations: accessibility)", "https://m3.material.io/"), NNG, yt("NNgroup", "NNgroup")]))
S.append(step(8, "Handoff and working with developers", "2 weeks",
    [("Core", ["HTML and CSS basics for designers", "Figma Dev Mode", "Specs, spacing and redlines", "Exporting assets (SVG, PNG, WebP)", "Naming layers and files",
               "Design QA", "Working in Agile sprints", "Presenting designs to stakeholders"]),
     ("Advanced", ["Running a design critique", "UX metrics (task success, time on task)", "Planning analytics events with the team", "AI tools in design work"])],
    tips(["Sit with a developer once and watch them build your screen; you will design differently after.", "Show the problem and the user before you show the screens in a review."],
         ["Handing off screens with no states, no edge cases and no notes.", "Saying 'make it pop' instead of giving clear feedback."],
         ["Building a simple landing page yourself in HTML and CSS", "A handoff file a developer can build without asking you a single question"]),
    [web("MDN: learn web development (HTML and CSS)", "https://developer.mozilla.org/en-US/docs/Learn_web_development"),
     web("Figma Dev Mode", "https://www.figma.com/dev-mode/"), yt("Kevin Powell", "KevinPowell"), yt("freeCodeCamp", "freecodecamp"),
     yt("The Futur", "thefutur")],
    milestone="UI/UX Designer"))

PROJECTS = [
    P("redesign-case-study", "Redesign case study: an app people use daily",
      "Pick an app many Indians use (bus tickets, a bank, a government service), test it with 5 users, fix the top 3 problems and show before and after with reasons."),
    P("kirana-ordering-app", "Mobile app from scratch: kirana ordering",
      "Interview 5 shop owners and buyers, map the flows, then design and prototype ordering, delivery tracking and a UPI payment with failure states."),
    P("responsive-website", "Responsive website for a coaching centre or NGO",
      "Desktop, tablet and mobile layouts with a clear sitemap, an enquiry form and a WCAG AA contrast and touch-target check."),
    P("mini-design-system", "Mini design system",
      "Colour, type and spacing tokens, 10 components with variants and states, light and dark modes, and a short usage page for developers."),
]
S.append(projects_step("4-6 weeks", "UI/UX Designer (fresher), Product Design intern",
    "A project ticks only when you add its Figma file link and a prototype or case study link.", "Prototype or case study link", PROJECTS,
    tips(["Write each case study as a story: problem, research, ideas, design, testing, result.", "Show messy early sketches too; interviewers want to see your thinking."],
         ["Dribbble-style screens with no problem, no users and no testing.", "Ten small projects instead of three deep ones."],
         ["A 2-minute walkthrough video of your prototype", "Numbers from testing, like 'task time fell from 90 to 40 seconds'"]),
    [web("Behance (UI/UX gallery)", "https://www.behance.net/galleries/ui-ux"), FIGMA_HELP]))
S.append(interview_step("1-2 weeks", "Problem -> Users and research -> Ideas -> Design -> Testing -> Result",
    ["Portfolio and case study walkthrough", "Design task (take-home or live)", "App critique round", "Figma skills test", "Research and testing questions",
     "Working with developers and teams"],
    tips(["Walk through one case study with the framework in 5 minutes, out loud.", "In a design task, ask questions about users and goals before you draw."],
         ["Talking only about colours and fonts when asked why.", "Claiming research or testing you didn't do."],
         ["Critiquing a popular Indian app fairly: what works, what you'd change and why", "Explaining what you'd do differently with more time"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": "UI/UX Designer",
    "line": f"Design apps and websites that are easy to use: design basics, Figma, user research, wireframes, UI and design systems, prototyping and testing, accessibility and handoff. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Design for people, test with people.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any graduate or student; design, arts, engineering or commerce", "time": "6-7 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already designs graphics, builds frontends or does basic UI work", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already designs app or web screens in Figma at work", "time": "6-8 weeks", "known": ["s1", "s2", "s4"]},
    ],
    "freshersTip": "Tip for freshers: also apply for UI Designer, Visual Designer, UX intern and Web Designer roles. A strong case study matters more than your degree.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Run user interviews and turn them into clear insights", "Design flows and wireframes that cover every state", "Build polished UI in Figma with auto layout and components",
               "Prototype and test designs with real users", "Design accessible screens that meet WCAG AA", "Hand off designs developers can build without guessing"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("uxbase", [
    Q("easy", "Which line best explains the difference between UI and UX?", "UI is how the screens look and respond; UX is the whole experience of using the product",
      ["UI is for apps and UX is for websites", "UX is only about colours and fonts", "They mean exactly the same thing"], "UI is one part of UX; UX also covers flows, content, speed and support."),
    Q("easy", "On a checkout screen, which element should stand out the most?", "The main action, such as 'Pay ₹499'",
      ["The company logo", "The terms and conditions link", "The app version number"], "Visual hierarchy guides the eye to the one thing the user came to do."),
    Q("easy", "Which set of spacing values fits an 8-point grid?", "8, 16, 24, 32", ["5, 10, 15, 20", "7, 14, 21, 28", "6, 12, 18, 30"],
      "An 8-point system uses multiples of 8 (sometimes 4 for small gaps) so spacing stays consistent."),
    Q("easy", "Which Gestalt principle makes people see items placed close together as one group?", "Proximity", ["Closure", "Continuity", "Figure-ground"],
      "Put related items close and leave more space between groups."),
    Q("medium", "A 'Book now' button is made larger and moved closer to the user's thumb, and people tap it faster. Which law explains this?", "Fitts's law",
      ["Hick's law", "Jakob's law", "Miller's law"], "Fitts's law: time to hit a target depends on its size and distance."),
    Q("medium", "A filter menu shows 25 options at once and people take long to choose. Which law warns about this?", "Hick's law",
      ["Fitts's law", "The Pareto principle", "Parkinson's law"], "Hick's law: more choices mean longer decision time; group or reduce them."),
    Q("medium", "Most shopping apps put the cart at the top right. Why should a new app usually do the same?",
      "Jakob's law: users expect your product to work like the ones they already use", ["The top right is the only place icons are allowed",
      "Developers cannot place icons anywhere else", "Carts must always be at the top for legal reasons"], "Familiar patterns cut learning time."),
    Q("medium", "Why do most interfaces stick to one or two typefaces?", "Fewer typefaces look consistent, read better and load faster",
      ["Figma allows only two fonts per file", "More fonts break screen readers", "Clients pay per font used"], "Use weight and size for hierarchy instead of new fonts."),
    Q("hard", "An order tracker shows 'Delivered' in red and 'Cancelled' in green, with no icons or text labels. What is the main problem?",
      "It breaks common colour meanings, and colour alone should never carry the status", ["Red and green cannot be used in apps",
      "Order status should never use colour", "Only Material Design allows green"], "Swap the colours and add an icon or text so colour-blind users understand too."),
    Q("hard", "A 'Delete account' button sits right next to 'Cancel' and looks exactly the same. What is the best fix?",
      "Give Delete a distinct destructive style, add a confirmation step and keep Cancel the safe default", ["Make both buttons bright blue",
      "Remove the Cancel button", "Move Delete to where users usually tap 'Next'"], "Prevent errors on actions that are hard to undo."),
])
QS["s2"] = ("uxfigma", [
    Q("easy", "In Figma, which feature makes a button grow automatically when its label gets longer?", "Auto layout", ["Constraints", "Boolean groups", "Masks"],
      "Auto layout adds padding and spacing that adapt to the content."),
    Q("easy", "You change the main button component and every copy across the file updates. The copies are called...", "instances",
      ["frames", "groups", "slices"], "Instances follow the main component; overrides change only what you choose."),
    Q("easy", "Which Figma feature lets one component switch between states like default, hover and disabled?", "Variants",
      ["Plugins", "Comments", "Version history"], "Variants group related versions of a component with properties."),
    Q("medium", "A header should stay pinned to the top and stretch when the frame gets wider. What do you set?", "Constraints: top, and left and right",
      ["Auto layout gap", "A drop shadow", "Layer blur"], "Constraints control how a layer behaves when its parent frame resizes."),
    Q("medium", "You want the whole app to switch between light and dark themes with one setting. What is the best Figma approach?",
      "Colour variables with a light mode and a dark mode", ["Duplicate every screen and recolour by hand", "Use a plugin to invert all colours",
      "Lower the opacity of every layer"], "Variable modes swap values everywhere at once."),
    Q("medium", "Two designers need to try different ideas on the same file without disturbing the main design. What helps?",
      "Branching, then review and merge", ["Deleting the main file", "Exporting PNGs and emailing them", "Working in separate fonts"],
      "Branches keep experiments apart until they are approved."),
    Q("easy", "Which is the cleanest way to share colours and text styles across many project files?", "Publish them in a team library",
      ["Copy-paste a screen into every file", "Send a screenshot of the palette", "Type hex codes by hand each time"], "A library keeps one source of truth."),
    Q("medium", "You detach an instance to make a quick change. What is the downside?", "It no longer updates when the main component changes",
      ["The file gets deleted", "It turns into an image", "Figma charges extra"], "Use overrides or a new variant instead of detaching."),
    Q("hard", "A card component has a title that may run to 1, 2 or 3 lines, and the cards sit in a row that must stay equal height. What setup works best?",
      "Auto layout cards with 'fill container' height inside an auto layout row", ["Fixed-height cards and smaller text for long titles",
      "Separate components for each title length", "Group the cards and scale them"], "Fill container lets siblings match the tallest card."),
    Q("hard", "A button needs sizes (small, large), states (default, disabled) and an optional icon. How do you keep the component set small?",
      "Use variant properties for size and state, and a boolean property for the icon", ["Make 8 separate components with different names",
      "Draw each button by hand on every screen", "Use one variant and hide layers manually each time"], "Component properties cover combinations without extra variants."),
])
QS["s3"] = ("uxresearch", [
    Q("easy", "Which interview question gives the most useful answer?", "Tell me about the last time you booked a bus ticket online.",
      ["Would you use an app that books tickets?", "Don't you think booking should be faster?", "How much would you pay for our app?"],
      "Ask about real past behaviour, not guesses about the future."),
    Q("easy", "A persona should be based on...", "patterns from real research with users", ["the designer's own habits", "the founder's opinion alone",
      "a random stock photo and a name"], "Personas summarise real users; made-up personas mislead the team."),
    Q("easy", "What does a user journey map show?", "The steps, feelings and pain points of a user while reaching a goal",
      ["The database tables of the app", "The colour palette", "The company's org chart"], "Journey maps show where to improve the experience."),
    Q("easy", "You have 60 sticky notes from interviews. Which method groups them into themes?", "Affinity mapping", ["Card sorting", "A/B testing", "Tree testing"],
      "Group similar notes, then name each group as an insight."),
    Q("medium", "When is a survey a better choice than interviews?", "When you need numbers from many people about something you already understand",
      ["When you don't know what the problems are yet", "When you want to watch people use the app", "When you have only two users"],
      "Interviews find the 'why'; surveys measure 'how many'."),
    Q("medium", "Before an interview, what should you always do?", "Explain the purpose, ask for consent to record and say how notes will be used",
      ["Record secretly so answers stay natural", "Promise the feature will be built", "Show your designs first"], "Consent and privacy come first."),
    Q("medium", "Your app is for farmers in Maharashtra. What is the best way to do research?", "Interview them in Marathi, in their setting, on their phones",
      ["Survey college friends in Bengaluru in English", "Copy a persona from a US article", "Ask the sales team what farmers want"],
      "Research the real users in their own language and context."),
    Q("medium", "In competitive analysis of three payment apps, what is most useful to record?", "How each one handles key tasks, where users struggle and what you can learn",
      ["Only their logo colours", "Their office locations", "Their share price"], "Study flows and patterns, not just looks."),
    Q("hard", "In 'jobs to be done' thinking, a person ordering a late-night snack on a food app is mainly 'hiring' it to...",
      "solve a need, like eating something quick without cooking or going out", ["browse the app's new colours", "compare restaurant logos",
      "test the app's speed"], "JTBD focuses on the progress the user wants, not the product's features."),
    Q("hard", "Six of eight interviewees say they 'love' a feature, but analytics show almost no one uses it. What do you trust more?",
      "The behaviour data, and dig deeper into why people say one thing and do another", ["The interviews, because people know what they want",
      "Neither; drop research entirely", "Only the opinion of the most senior person"], "What people do usually beats what they say; research the gap."),
])
QS["s4"] = ("uxia", [
    Q("easy", "What is information architecture about?", "Organising and labelling content so people can find things",
      ["Choosing the app's colours", "Writing the backend code", "Designing the logo"], "IA is the structure under the screens."),
    Q("easy", "Users sort topic cards into groups that make sense to them. This method is...", "card sorting", ["tree testing", "heat mapping", "A/B testing"],
      "Card sorting shows how users expect content to be grouped."),
    Q("easy", "Why are early wireframes usually grey boxes with no colour?", "So people focus on structure and flow, not looks",
      ["Figma can't show colour in wireframes", "Clients prefer grey", "Colour is decided by developers"], "Low fidelity keeps feedback on the right things."),
    Q("easy", "What does a user flow diagram show?", "The steps and decisions a user takes to finish a task", ["The font sizes", "The server setup", "The icon set"],
      "Flows make sure no step or branch is missed."),
    Q("medium", "Users can't find 'Download statement' in a banking app menu. Which test checks only the menu structure, without visual design?",
      "Tree testing", ["Colour contrast check", "Eye tracking on a poster", "Load testing"], "Tree testing gives users a text-only menu and a task."),
    Q("medium", "A mobile app has 4 main sections people switch between often. Which navigation pattern fits best?", "A bottom navigation bar",
      ["A hamburger menu hiding all 4", "A long scrolling footer", "A carousel"], "Bottom navigation keeps main sections one tap away."),
    Q("medium", "Why design mobile-first?", "It forces you to keep only what matters, and many Indian users mainly use phones",
      ["Desktop screens are being banned", "Mobile layouts never need testing", "It removes the need for research"], "Then expand the layout for bigger screens."),
    Q("medium", "An address form asks for 14 fields in one long page and many users quit. What helps most?",
      "Ask only what's needed, use PIN code to auto-fill city and state, and group fields clearly", ["Make the text smaller to fit more",
      "Remove all labels and keep placeholders only", "Add a timer to hurry people"], "Every extra field adds effort and drop-off."),
    Q("hard", "A new user opens the 'My orders' screen and has never ordered. What should the empty state do?",
      "Explain there are no orders yet and give a clear next step, like 'Browse shops'", ["Show a blank white screen",
      "Show a spinner forever", "Show an error code"], "Empty states guide users to the first useful action."),
    Q("hard", "A payment fails because the bank server times out. What should the flow show first?",
      "A calm message that no money was taken (or that a refund will happen), and a clear option to retry", ["A generic 'Something went wrong' and close the app",
      "Send the user back to the home screen silently", "Ask the user to call the bank's head office"], "Error states should explain what happened and what to do next."),
])
QS["s5"] = ("uxui", [
    Q("easy", "Which platform guidelines does Google publish for Android and web apps?", "Material Design", ["Human Interface Guidelines", "Fluent UI", "Bootstrap"],
      "Apple publishes the Human Interface Guidelines for its platforms."),
    Q("easy", "Design tokens are...", "named values like colour-primary or spacing-16 shared by design and code", ["paid Figma plugins", "photos used in a design",
      "passwords for the design file"], "Tokens keep design and code using the same values."),
    Q("easy", "A responsive layout means...", "the layout adapts to different screen sizes", ["the app answers user messages", "the app loads only on Wi-Fi",
      "the design is in black and white"], "Plan breakpoints for phones, tablets and desktops."),
    Q("medium", "What is a good reason to use a shared design system?", "Screens stay consistent and teams design and build faster",
      ["It removes the need for designers", "It makes every app look identical to Google's", "It stops all future changes"], "Reuse beats redrawing."),
    Q("medium", "Most of your users have budget Android phones on slow networks. What should you do?",
      "Keep screens light: fewer heavy images and animations, and test on a low-end phone", ["Add a video background", "Design only for the newest iPhone",
      "Use very thin fonts for elegance"], "Design for the devices your users actually own."),
    Q("medium", "An app adds Hindi and Tamil. What should the layouts allow for?", "Longer or taller text and scripts with different line heights",
      ["Fixed-width buttons sized for English", "Text inside images", "All caps everywhere"], "Leave room for text growth; never bake text into images."),
    Q("medium", "In dark mode, why avoid pure black backgrounds with pure white text?", "The very high contrast can cause glare and eye strain; softer dark greys work better",
      ["Pure black is not allowed in apps", "White text can't be read by screen readers", "It doubles the app size"], "Material suggests dark grey surfaces."),
    Q("easy", "A small animation when you tap 'Like' is called...", "a micro-interaction", ["a wireframe", "a sitemap", "a persona"],
      "Micro-interactions give feedback and make actions feel clear."),
    Q("hard", "Your primary button is blue on one screen, green on another and purple in a third. Developers built all three. What fixes this for good?",
      "Define one primary colour token and one button component, then use them everywhere", ["Pick the colour you like best per screen",
      "Ask developers to choose", "Add a note in the file and hope it is read"], "Systems prevent drift that one-off fixes can't."),
    Q("hard", "A long list of 500 transactions must be easy to scan on a phone. What works best?",
      "Group by date, show amount and payee clearly, align amounts, and add search and filters", ["Show all details of every transaction in tiny text",
      "Use a carousel of 500 cards", "Show only the latest transaction"], "Hierarchy and grouping make long lists scannable."),
])
QS["s6"] = ("uxtest", [
    Q("easy", "In a usability test, what should you give the participant?", "A realistic task, such as 'Book a seat for Friday's 7 pm show'",
      ["A guided tour of every button", "The answers in advance", "A survey about colours"], "Tasks reveal real problems; tours don't."),
    Q("easy", "What does the think-aloud method ask participants to do?", "Say what they are thinking while they use the design",
      ["Stay silent", "Write code", "Rate the logo"], "You hear their expectations and confusion live."),
    Q("easy", "A participant gets stuck. What should the moderator usually do?", "Stay neutral and ask what they expected, without giving the answer",
      ["Grab the mouse and show them", "Tell them they're doing it wrong", "End the test"], "Helping hides the problem you are there to find."),
    Q("easy", "Which of these is one of Nielsen's 10 usability heuristics?", "Visibility of system status", ["Use bright colours", "Add more features",
      "Always use carousels"], "Users should always know what is happening, e.g. a progress bar."),
    Q("medium", "Why test with about 5 users per round, then fix and test again?", "Small rounds find most big problems cheaply, and repeated rounds catch the rest",
      ["5 is the legal minimum", "Larger tests always give wrong results", "Figma limits prototypes to 5 viewers"], "Iterative small tests beat one large test."),
    Q("medium", "What is the main difference between moderated and unmoderated tests?", "Moderated has a facilitator present; unmoderated users test alone with recorded tasks",
      ["Unmoderated tests use no prototype", "Moderated tests never record anything", "There is no difference"], "Unmoderated is faster; moderated lets you ask why."),
    Q("medium", "You found 12 issues. How do you decide what to fix first?", "Rate each by severity (how often, how badly it blocks users) and fix the worst first",
      ["Fix them in the order you noticed", "Fix only the visual ones", "Fix the easiest ones only"], "Severity ratings focus the team."),
    Q("medium", "The System Usability Scale (SUS) is...", "a 10-question survey that gives a usability score from 0 to 100", ["a Figma plugin",
      "a colour contrast rule", "a type of wireframe"], "Many teams treat a score around 68 as average."),
    Q("hard", "SUS: odd items score (answer - 1), even items score (5 - answer), and the total is multiplied by 2.5. If the item scores add up to 30, what is the SUS score?",
      "75", ["30", "68", "60"], "30 x 2.5 = 75.", chk=("30 * F(5, 2)", "75")),
    Q("hard", "Version A of a sign-up page converts 120 of 2,000 visitors; version B converts 150 of 2,000. What are the conversion rates?", "A 6%, B 7.5%",
      ["A 12%, B 15%", "A 6%, B 15%", "A 0.6%, B 0.75%"], "120 / 2,000 = 6% and 150 / 2,000 = 7.5%; then check the result is statistically significant.",
      chk=("F(150, 2000) * 100", "7.5")),
])
QS["s7"] = ("uxa11y", [
    Q("easy", "Under WCAG 2.x level AA, normal body text needs a contrast ratio of at least...", "4.5:1", ["2:1", "3:1", "7:1"],
      "Large text and UI parts need 3:1; 7:1 is the stricter AAA level."),
    Q("easy", "Which is the best label for a payment button?", "Pay ₹250", ["Submit", "OK", "Click here"], "Say what will happen."),
    Q("easy", "TalkBack on Android and VoiceOver on iPhone are...", "screen readers", ["design plugins", "font families", "image editors"],
      "They read the screen aloud for blind and low-vision users."),
    Q("easy", "Which error message is the most helpful?", "Enter a 10-digit mobile number, for example 98XXXXXX10", ["Invalid input", "Error 4021", "Wrong!"],
      "Say what went wrong and how to fix it."),
    Q("medium", "Material Design recommends touch targets of at least...", "48 x 48 dp", ["16 x 16 dp", "24 x 24 dp", "100 x 100 dp"],
      "Apple's guideline is 44 x 44 points; WCAG 2.2 AA sets a 24 x 24 CSS pixel minimum."),
    Q("medium", "A form shows required fields only with a red border. What is the accessibility problem?", "Colour alone carries the meaning; add text or an icon",
      ["Red borders slow the app", "Screen readers can't read borders, so remove the field", "Red is banned by WCAG"], "Colour-blind users may miss colour-only cues."),
    Q("medium", "Why should a form field have a visible label instead of only placeholder text?", "The placeholder disappears when typing starts, so users forget what the field was",
      ["Labels make the app faster", "Placeholders are not allowed in Figma", "Labels add colour"], "Visible labels help memory and screen readers."),
    Q("medium", "Alt text for a product photo in a shopping app should...", "describe what matters, like 'Blue cotton kurta with white embroidery'",
      ["say 'image' or 'photo'", "repeat the file name IMG_2031.jpg", "be left empty for all images"], "Decorative images can have empty alt text; product photos can't."),
    Q("hard", "Large text gets a lower contrast minimum (3:1). Under WCAG, large text means at least...", "18 point regular or 14 point bold",
      ["10 point regular", "12 point bold", "Any heading"], "That is roughly 24 px regular or 18.66 px bold on screen."),
    Q("hard", "An app for first-time smartphone users in small towns has many icon-only buttons. What improves it most?",
      "Add short text labels (in the user's language) next to icons and test with real users", ["Use smaller icons to fit more",
      "Replace icons with English abbreviations", "Hide the buttons behind a menu"], "Icons alone are often unclear; labels make actions obvious."),
])
QS["s8"] = ("uxhandoff", [
    Q("easy", "Which file format is best for icons that must stay sharp at every size?", "SVG", ["JPEG", "BMP", "GIF"], "SVG is vector, so it scales without blur."),
    Q("easy", "What does Figma Dev Mode help developers do?", "Inspect sizes, spacing, colours and code snippets, and export assets",
      ["Edit the main design without permission", "Host the website", "Write the backend"], "It makes handoff clearer."),
    Q("easy", "Design QA means...", "checking the built screens against the design before release", ["writing quality tests in Java",
      "asking users to rate the logo", "printing the designs"], "Catch spacing, colour and state mistakes early."),
    Q("easy", "In an Agile team, designers usually...", "work a sprint or two ahead and stay involved while developers build",
      ["hand over everything once and leave", "only start after the app is released", "never talk to developers"], "Close collaboration avoids surprises."),
    Q("medium", "In CSS, what does 'padding' control?", "Space inside an element, between its border and its content",
      ["Space outside the element", "The font family", "The page title"], "Margin is the space outside the border."),
    Q("medium", "What must a handoff include besides the main screens?", "All states (hover, disabled, error, empty, loading), edge cases and notes",
      ["Only the happy path", "Just a PDF of the home screen", "Your Figma password"], "Developers guess when states are missing."),
    Q("medium", "In a design review, a manager says 'make it pop'. What is the best response?", "Ask what problem they see and what the user should notice first",
      ["Add more colours and shadows", "Ignore it", "Start again from scratch"], "Turn vague feedback into a clear goal."),
    Q("medium", "Which is a UX metric for a task?", "Task success rate", ["Number of colours used", "Size of the Figma file", "Number of designers"],
      "Task success, time on task and error rate measure usability."),
    Q("hard", "A designer uses 1x PNGs for a 3x phone screen. A 24 x 24 pt icon must be exported for 3x. What pixel size do you need?", "72 x 72 px",
      ["24 x 24 px", "48 x 48 px", "96 x 96 px"], "24 x 3 = 72; better still, export SVG.", chk=("24 * 3", "72")),
    Q("hard", "You want to know where users drop off in a new 4-step onboarding. What do you ask the developers to add before launch?",
      "Analytics events for each step (viewed and completed), named in a shared plan", ["A bigger logo on step 1", "More steps so data is richer",
      "Nothing; ask users later by email"], "Plan events with the team so you can measure the funnel."),
])

TASKS = {
    "s1": ["Pick 3 apps you use daily (a UPI app, a food app, a bank) and write a one-page teardown of each: hierarchy, colours, type and one principle it uses well.",
           "Build a type scale (6 sizes) and a colour palette (primary, neutrals, success, error) in Figma and use them on one sample screen."],
    "s2": ["Recreate the home screen of a popular app pixel for pixel in Figma using only auto layout and components.",
           "Build a button component with size, state and icon properties, and a card component that grows with its content."],
    "s3": ["Interview 5 people about how they pay their electricity or mobile bill; record (with consent), take notes and make an affinity map.",
           "Turn your findings into one persona and one journey map that shows the biggest pain point."],
    "s4": ["Run an open card sort with 5 people for a college website's 25 pages and draw the sitemap that results.",
           "Draw the user flow and low-fidelity wireframes for booking a doctor's appointment, including empty, error and loading states."],
    "s5": ["Design 5 high-fidelity screens for your step 4 wireframes using a token-based colour, type and spacing system, in light and dark.",
           "Redesign one screen of your choice so it still works with Hindi or another Indian language and with a 360 px wide budget phone."],
    "s6": ["Make a clickable prototype of your step 5 screens and run a usability test with 5 people using 3 tasks.",
           "Write a one-page test report: tasks, success rate, top 5 issues with severity, and what you changed."],
    "s7": ["Check every text and button in your project for contrast and touch-target size, fix what fails, and list the changes.",
           "Rewrite 10 error messages and button labels from real apps you use so they are clear, kind and specific."],
    "s8": ["Prepare a handoff file for one feature: all states, spacing notes, exported assets and a short note for developers.",
           "Build one of your screens in plain HTML and CSS (or ask a developer friend) and do a design QA pass with screenshots."],
}

QS["s9"] = ("uxproj", [
    Q("easy", "What makes a UI/UX case study strong?", "A clear problem, real research, design decisions with reasons, testing and the result",
      ["Only final high-fidelity screens", "A list of tools used", "Many colours and animations"], "Show your thinking, not just pixels."),
    Q("medium", "Which case study summary is the strongest?", "Redesigned bus ticket booking after testing with 5 users; task time fell from 90 to 40 seconds",
      ["Made an app design", "Learnt Figma", "Designed some screens for fun"], "Specific, measured and checkable."),
    Q("medium", "Should you include early sketches and failed ideas in a case study?", "Yes, briefly, to show how your thinking changed",
      ["No, only show perfect work", "Only if they are in colour", "Only if the client paid"], "Process is what interviewers look for."),
    Q("easy", "What data should a case study use?", "Made-up or permitted data, with no real users' personal details",
      ["Real customer phone numbers", "Screenshots of private chats", "A friend's bank statement"], "Protect privacy in every project."),
    Q("hard", "An interviewer asks why you chose a bottom navigation bar. What is the best answer?",
      "Testing showed users switch between 4 main sections often, and bottom tabs kept them one tap away", ["It looked modern",
      "My friend liked it", "Every app has it"], "Tie decisions to users and evidence."),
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
