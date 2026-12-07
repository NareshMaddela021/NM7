#!/usr/bin/env python3
"""Technical Writer: writes the roadmap and quiz JSON.

python3 scripts/paths/technical-writer.py            write both files
python3 scripts/paths/technical-writer.py --verify   also re-check every number question with Python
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


def projects_step(time, milestone, note, demo, projects, tp, resources):
    ps = [{"id": f"s9-{sl(t)}", "title": t, "brief": b} for t, b in projects]
    return {"n": 9, "title": "Projects", "time": time, "milestone": milestone, "note": note, "demoLabel": demo,
            "projects": ps, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in ps]}],
            "tips": tp, "resources": resources, "id": "s9"}


def interview_step(framework, rounds, tp):
    return {"n": 10, "title": "Interview preparation on Nm7", "time": "1 week", "framework": framework,
            "groups": groups(10, [("Rounds", rounds)]), "tips": tp,
            "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                          nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
            "id": "s10", "milestone": "", "note": ""}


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

ROLE = "technical-writer"
TITLE = "Technical Writer"

GTW = web("Technical Writing courses (Google, free)", "https://developers.google.com/tech-writing")
GSTYLE = web("Google developer documentation style guide", "https://developers.google.com/style")
MSSTYLE = web("Microsoft Writing Style Guide", "https://learn.microsoft.com/en-us/style-guide/welcome/")
WTD = web("Write the Docs: documentation guide", "https://www.writethedocs.org/guide/")
DOCSCODE = web("Write the Docs: docs as code", "https://www.writethedocs.org/guide/docs-as-code/")
DIATAXIS = web("Diataxis documentation framework", "https://diataxis.fr/")
MD = web("Markdown Guide", "https://www.markdownguide.org/")
GITBOOK = web("Pro Git book (free)", "https://git-scm.com/book/en/v2")
GHDOCS = web("GitHub Docs", "https://docs.github.com/")
MKDOCS = web("MkDocs documentation", "https://www.mkdocs.org/")
DOCUSAURUS = web("Docusaurus documentation", "https://docusaurus.io/")
OPENAPI = web("OpenAPI Initiative: learn OpenAPI", "https://learn.openapis.org/")
POSTMAN = web("Postman Learning Center", "https://learning.postman.com/")
MDN = web("MDN Web Docs: HTTP", "https://developer.mozilla.org/en-US/docs/Web/HTTP")
VALE = web("Vale prose linter", "https://vale.sh/")
IDRATHER = web("I'd Rather Be Writing (API documentation course)", "https://idratherbewriting.com/")

S = []
S.append(step(1, "Technical writing foundations", "3 weeks",
    [("Core", ["What technical writers do in product and IT services companies", "Know your audience: users, admins, developers", "Task-based writing", "Plain English and short sentences",
               "Active voice and second person", "Using a style guide", "Numbered steps and lists"]),
     ("Advanced", ["Global English for non-native readers", "Consistent terminology", "Writing UI text references", "Minimalism in documentation", "Indian English habits to avoid in docs"])],
    tips(["Write every procedure as 'do this, then this' and test it yourself.", "Pick one style guide (Google or Microsoft) and follow it for a month."],
         ["Long paragraphs where numbered steps would work.", "Calling the same thing by three different names."],
         ["A procedure a new user follows without asking anyone", "Cutting a 2-page explanation to half a page"]),
    [GTW, GSTYLE, MSSTYLE, yt("Kevin Stratvert", "KevinStratvert")],
    note="Technical writers write user guides, help pages, API docs and release notes for software and hardware. In India they work in product companies, SaaS startups, IT services firms and global capability centres."))
S.append(step(2, "Document types and information architecture", "2-3 weeks",
    [("Core", ["Tutorials, how-to guides, reference and explanation", "Getting started guides", "Release notes and changelogs", "FAQs and troubleshooting pages",
               "Knowledge base articles", "Headings and navigation", "Topic-based writing"]),
     ("Advanced", ["Content audits", "Information architecture and site maps", "Templates for each doc type", "Search-friendly titles", "Single source of truth"])],
    tips(["Decide the doc type before you write; don't mix a tutorial with reference.", "Make a template for each doc type your team writes often."],
         ["One giant page that tries to do everything.", "Release notes that only say 'bug fixes and improvements'."],
         ["A troubleshooting page that cuts support tickets", "Navigation that lets users find any page in three clicks"]),
    [DIATAXIS, WTD, GTW, yt("freeCodeCamp.org", "freecodecamp")],
    milestone="Technical Writer Intern, Junior Technical Writer"))
S.append(step(3, "Learning the product and the tech", "3 weeks",
    [("Core", ["How web and mobile apps work", "Client, server, database basics", "Command line basics", "Reading simple code samples",
               "Interviewing developers and SMEs", "Testing the product yourself", "Reading tickets, specs and pull requests"]),
     ("Advanced", ["Cloud basics", "JSON and YAML", "Installing and configuring software", "Writing for admins and DevOps", "Learning a domain: fintech, healthcare, SaaS"])],
    tips(["Install and use the product before you document it.", "Come to SME interviews with specific questions and a draft."],
         ["Copying developer notes without understanding them.", "Asking SMEs questions the spec already answers."],
         ["Finding a bug while testing your own steps", "Getting a busy developer to review in 15 minutes"]),
    [MDN, web("freeCodeCamp (free courses)", "https://www.freecodecamp.org/"), yt("freeCodeCamp.org", "freecodecamp"), yt("CodeWithHarry", "CodeWithHarry", "Hindi")]))
S.append(step(4, "Docs as code: Markdown, Git and static sites", "3 weeks",
    [("Core", ["Markdown syntax", "Git basics: clone, branch, commit, push", "Pull requests and reviews", "Static site generators: MkDocs, Docusaurus, Sphinx",
               "Previewing docs locally", "Publishing to GitHub Pages", "Folder structure for docs"]),
     ("Advanced", ["Prose linting with Vale", "Docs checks in CI", "Versioned docs", "reStructuredText basics", "Docs in the same repo as code"])],
    tips(["Make small commits with clear messages, like code.", "Review docs in pull requests alongside the code change."],
         ["Editing docs straight on the main branch.", "Broken links nobody checks."],
         ["A docs build that fails when a link breaks", "Docs released in the same pull request as the feature"]),
    [DOCSCODE, MD, GITBOOK, GHDOCS, MKDOCS, DOCUSAURUS, VALE, yt("CodeWithHarry", "CodeWithHarry", "Hindi")],
    milestone="Technical Writer, Documentation Engineer"))
S.append(step(5, "API documentation", "3 weeks",
    [("Core", ["What an API is", "REST basics: resources and endpoints", "HTTP methods: GET, POST, PUT, DELETE", "Status codes",
               "Requests, responses and JSON", "Authentication: API keys and tokens", "Writing code samples"]),
     ("Advanced", ["OpenAPI specifications", "Trying APIs in Postman", "SDK docs", "Rate limits and errors", "Webhooks"])],
    tips(["Make a real call to every endpoint you document.", "Every endpoint needs a purpose, parameters, a sample request, a sample response and errors."],
         ["Sample code that was never run.", "Real API keys in screenshots or samples."],
         ["A quickstart that gets a developer to a first successful call in 5 minutes", "An error table that tells developers how to fix each error"]),
    [OPENAPI, POSTMAN, MDN, IDRATHER, yt("Postman", "postman")]))
S.append(step(6, "Visuals, structure and localisation", "2 weeks",
    [("Core", ["Screenshots that help", "Simple diagrams", "Tables vs lists", "Alt text and accessible docs",
               "Structured authoring and DITA as a concept", "Reuse and single-sourcing", "Writing for translation"]),
     ("Advanced", ["Short video walkthroughs", "Diagrams as code", "Localisation for Indian languages", "Content management systems for docs", "Updating screenshots after UI changes"])],
    tips(["Crop screenshots to the part that matters and highlight the control.", "Write short, literal sentences so translation is easy."],
         ["Screenshots with personal or customer data visible.", "Idioms and jokes in docs that will be translated."],
         ["A diagram that replaces three paragraphs", "Docs translated into Hindi without rework"]),
    [GSTYLE, MSSTYLE, web("Mermaid diagrams", "https://mermaid.js.org/"), web("W3C Web Accessibility Initiative", "https://www.w3.org/WAI/")]))
S.append(step(7, "Reviews, testing and doc quality", "2 weeks",
    [("Core", ["Self-editing checklist", "Peer review", "SME technical review", "Testing your docs step by step",
               "Feedback widgets and support tickets", "Docs metrics: page views, search, tickets", "Keeping docs up to date"]),
     ("Advanced", ["Docs style audits", "Search analytics: failed searches", "User research for docs", "Deprecating old content", "Docs quality scores"])],
    tips(["Give reviewers a deadline and specific questions.", "Read failed searches every month; they show missing docs."],
         ["Publishing without testing the steps.", "Treating page views as the only success measure."],
         ["A doc update that drops support tickets on a topic", "Finding a gap from failed search terms"]),
    [WTD, GTW, VALE, yt("freeCodeCamp.org", "freecodecamp")]))
S.append(step(8, "Working in a team, AI tools and career", "2 weeks",
    [("Core", ["Agile teams, sprints and Jira", "Docs in the release cycle", "Estimating doc work", "Working with product, engineering and support",
               "AI tools for drafts and edits", "Checking AI output for accuracy", "Building a writing portfolio"]),
     ("Advanced", ["Docs strategy and roadmaps", "Developer experience (DX)", "Documentation for IT services clients", "Mentoring junior writers", "Growing into docs lead or content designer"])],
    tips(["Join sprint planning so docs work is planned, not an afterthought.", "Use AI for first drafts and edits, then verify every step and fact."],
         ["Documenting features after they ship.", "Pasting confidential code or data into public AI tools."],
         ["Docs ready on release day", "A docs plan that product managers rely on"]),
    [WTD, GHDOCS, web("Atlassian Agile Coach", "https://www.atlassian.com/agile"), yt("Atlassian", "Atlassian")],
    milestone="Technical Writer, Senior Technical Writer, Documentation Lead"))
S.append(projects_step("4-6 weeks", "Technical Writer (fresher)",
    "A project ticks only when you add its repository or document link and a published or live link.", "Published docs link",
    [("Open-source docs contribution", "Find an open-source project with a docs issue, fix it in a pull request, respond to review comments and get it merged."),
     ("API reference with OpenAPI", "Pick a free public API, write an OpenAPI file for 3-4 endpoints, and a quickstart with tested requests and responses."),
     ("User guide for an app", "Write a getting-started guide and three how-to topics for a free app, with cropped screenshots and a troubleshooting page."),
     ("Docs site with MkDocs or Docusaurus", "Build a small docs site from Markdown in a Git repository, add a link check, and publish it on GitHub Pages.")],
    tips(["Show the pull request, the review comments and how you handled them.", "Test every step on a fresh setup before publishing."],
         ["Screenshots with personal data.", "Copying an existing project's docs as your own."],
         ["A merged pull request on a known open-source project", "A quickstart a friend finishes without help"]),
    [GHDOCS, MKDOCS]))
S.append(interview_step("Audience -> Task -> Research -> Draft -> Test -> Review -> Publish -> Maintain",
    ["Writing samples walkthrough", "Writing test: procedure from notes", "Editing test", "Technical questions: APIs, Git, Markdown", "SME interview role-play", "Docs process questions"],
    tips(["For each sample, explain the audience, the doc type and how you tested it.", "In a writing test, ask who the reader is before you write."],
         ["Samples with untested steps.", "Saying you 'just write what developers tell you'."],
         ["Improving their own docs page during the interview", "Explaining docs as code with your own repository"])))

LINE = "Write clear guides and help pages for software and products: foundations, document types, learning the tech, docs as code with Markdown and Git, API docs, visuals and localisation, reviews and testing, and teamwork. 10 steps, {topics} topics, practice questions in every step."
MOTTO = "If the reader can't follow it, it isn't done. Test every step."
LEVELS = [
    {"id": "fresher", "label": "Fresher", "who": "Any graduate (B.Tech, BCA, B.Sc, BA English, Mass Comm) who likes explaining how things work", "time": "6-7 months"},
    {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already writes content, support articles or docs", "time": "2-3 months", "quick": ["s1", "s2"]},
    {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already a technical writer or a developer moving into docs", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
]
TIP = "Tip for freshers: also apply for Documentation Intern, Associate Technical Writer, Knowledge Base Writer, Content Developer and UX Writer roles in product and IT services companies. A few tested, published docs samples matter more than your degree."
FINISH = ["Write task-based docs for a clear audience", "Choose the right doc type and structure", "Learn a product well enough to explain it",
          "Work with Markdown, Git and static site generators", "Document REST APIs with tested samples", "Review, test and maintain docs in a product team"]

QS = {}
QS["s1"] = ("twbasics", [
    Q("easy", "Which instruction follows good technical writing style?", "Click Save.", ["The Save button should then be clicked by the user.", "You may want to consider clicking on Save if you like.", "Saving can be done."], "Short, active, direct instructions are easiest to follow."),
    Q("easy", "What is task-based writing?", "Organising docs around what the user wants to do", ["Organising docs by the developer who built each feature", "Listing every menu item in the order it appears", "Writing only about tasks assigned in Jira"], "Users come to docs to get something done."),
    Q("easy", "Who is the audience for an installation guide for a server product?", "System administrators who will install it", ["The company's marketing team", "Anyone at all who might read the company blog or website", "Investors reading the annual report"], "Know who will use the doc and what they already know."),
    Q("medium", "Why use numbered lists for procedures?", "Steps must be done in order, and numbers show that order", ["Numbers make pages look longer, more complete and more professional to managers", "Style guides ban bullet points in docs", "Readers can skip any step they want"], "Numbered lists signal sequence."),
    Q("medium", "Which sentence is written in second person, active voice?", "You can export the report as a PDF.", ["The report can be exported as a PDF.", "The user is able to export the report as a PDF file.", "Exporting of the report as PDF is possible."], "'You' plus an active verb speaks directly to the reader."),
    Q("medium", "A doc calls the same thing 'workspace', 'project' and 'folder'. What is the problem?", "Readers think these are three different things", ["It shows a rich vocabulary", "Search engines prefer variety", "Nothing; readers will work out from context that all three words mean the same"], "Consistent terms prevent confusion."),
    Q("easy", "Which phrase is best avoided in global documentation?", "Kindly do the needful", ["Select the file", "Enter your password", "Restart the app"], "It is unclear to many readers outside India."),
    Q("medium", "Why follow a style guide like Google's or Microsoft's?", "It keeps docs consistent across writers and saves decisions", ["It makes docs rank higher on Google automatically, without any SEO work needed", "It is legally required for software companies", "It removes the need for any review"], "Style guides settle common questions once."),
    Q("hard", "A developer's note says: 'Config the env vars before init else it'll barf.' What is the best rewrite for users?", "Set the environment variables before you run the init command. Otherwise, setup fails.", ["Config env vars before init or it will barf.", "Environment variables configuration should be done prior to initialisation.", "Please kindly configure the env vars before init."], "Plain words, full terms and a clear result."),
    Q("hard", "Your users are developers in Japan, Brazil and India reading in English. Which habit helps them most?", "Short sentences, one idea each, with no idioms", ["Witty phrases to keep it engaging", "Long sentences that keep all the context together, so readers don't lose track", "Local slang from each country"], "Global English helps non-native readers and translation."),
])
QS["s2"] = ("doctypes", [
    Q("easy", "In the Diataxis framework, what is a tutorial for?", "Teaching a beginner by walking them through a lesson", ["Listing every option and parameter", "Explaining design history", "Solving one specific problem for an expert who already knows the product well"], "Tutorials are learning-oriented."),
    Q("easy", "Which doc type lists every parameter of a function or endpoint?", "Reference", ["Tutorial", "Explanation", "Release notes"], "Reference is information-oriented and complete."),
    Q("medium", "What makes a good release note entry?", "What changed and how it affects users, in plain words", ["'Bug fixes and improvements.'", "The developer's commit hash only", "A full copy of the source code diff, so users can see exactly what changed in the code"], "Users need to know what is different for them."),
    Q("medium", "What is the difference between a how-to guide and a tutorial?", "A how-to solves a specific task for someone who knows the basics", ["A how-to is longer and always has video", "They are the same thing with different names", "A tutorial is for experts who already know the product, and a how-to is for complete beginners"], "How-tos are goal-oriented; tutorials are learning-oriented."),
    Q("easy", "Which title is best for a troubleshooting article?", "Fix 'Payment failed' errors in UPI checkout", ["Payments", "Some information about errors", "Article 47"], "Titles should match the problem users search for."),
    Q("medium", "Why use a template for each doc type?", "Writers stay consistent and readers know where to find things", ["Templates make docs longer", "Templates replace most of the writing, since writers only fill in the blanks", "Search engines require templates"], "Templates speed up writing and reading."),
    Q("medium", "What is a content audit?", "Reviewing all existing docs to find outdated, duplicate or missing content", ["Counting how many words each writer wrote this year to plan the next year's workload", "Checking the docs site's server bill", "A legal review of every page"], "Audits keep a docs set healthy."),
    Q("easy", "What is topic-based writing?", "Writing small, self-contained topics that each cover one subject", ["Writing one long manual that readers go through from the first page to the last", "Writing only about trending topics", "Writing without headings"], "Topics can be reused and found easily."),
    Q("hard", "A 'Getting started' page has setup steps, every API parameter and the history of the product. Users complain. What is the best fix?", "Split it into a tutorial, a reference page and an explanation page, linked together", ["Add a detailed table of contents at the top and keep everything together as one long page", "Delete the history and keep the rest together", "Turn the whole page into a video"], "Mixing doc types confuses readers; separate them by purpose."),
    Q("hard", "The same installation steps are copied on five pages, and now they differ. What is the best long-term fix?", "Keep one source of the steps and reuse or link it everywhere", ["Move the steps into a PDF download", "Update all five pages by hand at every release and keep a checklist so none are missed", "Add a note saying 'some pages may be wrong'"], "A single source of truth prevents drift."),
])
QS["s3"] = ("product", [
    Q("easy", "Before documenting a new feature, what should you do first?", "Use the feature yourself in a test environment", ["Write the doc from the marketing page", "Ask support to write it", "Copy the competitor's doc for a similar feature"], "Hands-on use shows real steps and gaps."),
    Q("easy", "In a typical web app, what does the server do?", "Processes requests and sends back data or pages", ["Displays the buttons, menus and pages on the user's own screen", "Stores the user's browser history", "Prints documents for the user"], "The client shows; the server processes and responds."),
    Q("medium", "What is the best way to prepare for an interview with a busy developer (SME)?", "Read the spec, try the feature and bring specific questions and a draft", ["Record their screen without telling them", "Ask them to explain the whole feature from the start, since they know it best", "Send them a blank page to fill in"], "Preparation respects their time and gets better answers."),
    Q("medium", "What is JSON commonly used for?", "Sending structured data between systems, like API responses", ["Styling web pages", "Compressing images", "Writing database passwords and secrets in plain text for every app to read"], "Most APIs send and receive JSON."),
    Q("easy", "Why should a technical writer know basic command-line use?", "Many developer docs ask users to run commands, and you must test them", ["Command lines are faster to type", "Writers must be able to code full applications on their own before they document them", "Command lines replace documentation"], "Testing commands yourself prevents broken steps."),
    Q("medium", "What does YAML often hold in software projects?", "Configuration settings, such as a docs site's settings file", ["Compiled program code", "Video files", "User passwords and API keys in a public file that anyone can read"], "Tools like MkDocs read settings from YAML."),
    Q("medium", "A spec says a field is 'optional', but the app shows an error if it's empty. What should you do?", "Report it to the developer and document the actual behaviour once confirmed", ["Write 'optional' as the spec says, because the spec is the official source of truth for docs", "Leave the field out of the docs", "Tell users to guess"], "Docs must match reality; flag the mismatch."),
    Q("easy", "Where can you often learn what changed in a feature before release?", "Tickets, specs and pull request descriptions", ["The company's social media posts and its marketing newsletters", "News sites", "Job postings"], "These hold the details writers need."),
    Q("hard", "You document a fintech app's KYC flow for users in India. What extra care is needed?", "Accurate steps, no real customer data in examples, and clear notes on what documents are asked for", ["Use a real customer's PAN in screenshots for realism", "Skip error cases to keep it short", "Copy the bank's legal text without context"], "Sensitive domains need accuracy and privacy care."),
    Q("hard", "A developer says 'just tell users to set the flag'. Users are business analysts, not engineers. What should the doc include?", "Where the setting is, the exact steps to change it and what it does", ["A link to the developer's chat channel", "A link to the source code", "Only the flag name in code format, since analysts can search the codebase for it"], "Write for the audience's actual skill level."),
])
QS["s4"] = ("docscode", [
    Q("easy", "In Markdown, which line makes a second-level heading?", "## Install the app", ["# Install the app", "**Install the app**", "-- Install the app"], "Two hash signs make a level-2 heading; one makes level 1."),
    Q("easy", "What does 'docs as code' mean?", "Writing docs in plain text with the same tools developers use, like Git and reviews", ["Writing docs inside code comments only", "Generating all docs with AI from code", "Writing docs in a programming language such as Python, so they can run as tests"], "Docs live in version control and go through reviews."),
    Q("easy", "In Git, what does a commit do?", "Saves a snapshot of your changes with a message", ["Uploads your changes straight to the live site and notifies all reviewers", "Deletes the old version", "Sends an email to reviewers"], "Commits record changes; push sends them to the remote."),
    Q("medium", "Why create a branch before editing docs?", "To work on changes without affecting the main version until reviewed", ["Branches make files smaller", "Git requires a new branch for each file you change, or it refuses to save your work", "Branches publish changes faster"], "Branches keep main clean."),
    Q("medium", "What is a pull request?", "A request to review and merge your branch's changes", ["A command that downloads the latest copy of a repository to your laptop", "A request for a new laptop", "A list of all commits ever made"], "Reviews happen in pull requests."),
    Q("medium", "In Markdown, how do you write a link to the Nm7 site?", "[Nm7](https://nm7.si)", ["(Nm7)[https://nm7.si]", "<link>Nm7 https://nm7.si</link>", "{Nm7: https://nm7.si}"], "Text in square brackets, URL in round brackets."),
    Q("easy", "What does a static site generator like MkDocs do?", "Turns Markdown files into a website", ["Writes docs for you", "Hosts your database", "Checks your code for bugs before each release"], "It builds HTML pages from source files."),
    Q("medium", "What does a prose linter like Vale check?", "Style rules, such as banned words and passive voice", ["Server uptime and page speed", "How fast your laptop is", "Whether your code compiles and all unit tests pass"], "It applies a style guide automatically."),
    Q("hard", "Your docs site's build passes, but users report broken links after a page was renamed. What is the best fix for the future?", "Add an automatic link check to the build so broken links fail it", ["Ask users to report broken links by email and fix them as each report comes in", "Never rename pages again", "Check links by hand once a year"], "Automated checks catch problems before users do."),
    Q("hard", "Product version 2 and version 3 are both supported, with different steps. How should docs-as-code handle this?", "Keep versioned docs so users pick their version", ["Show only version 3 and remove version 2 docs, since old versions confuse readers", "Mix both sets of steps on one page", "Ask users to email support for version 2"], "Versioned docs serve all supported users."),
])
QS["s5"] = ("apidocs", [
    Q("easy", "Which HTTP method is normally used to fetch data without changing it?", "GET", ["POST", "DELETE", "PATCH"], "GET reads; POST creates; DELETE removes."),
    Q("easy", "What does HTTP status code 404 mean?", "The resource was not found", ["The page loaded slowly", "The request worked", "The server is down for maintenance"], "404 Not Found."),
    Q("medium", "What does HTTP status code 401 usually tell a developer?", "Authentication is missing or invalid", ["The request was too large", "The resource has moved to a new address", "The server is too busy"], "401 Unauthorized means bad or missing credentials."),
    Q("medium", "What is an OpenAPI file?", "A machine-readable description of an API's endpoints, parameters and responses", ["A free API anyone can use", "An API with no authentication", "A public list of developers who use the API, with their usage limits and keys"], "Tools can generate docs and tests from it."),
    Q("easy", "Which status code range means success?", "2xx", ["3xx", "4xx", "5xx"], "2xx codes, like 200 and 201, mean success."),
    Q("medium", "What should every endpoint reference include?", "Purpose, parameters, a sample request, a sample response and errors", ["Only the URL", "The developer's name and team, so readers know whom to contact with questions", "A marketing description"], "Developers need complete, tested details."),
    Q("medium", "Why must you never show a real API key in docs or screenshots?", "Anyone could use it to access the account", ["Keys are too long to fit neatly in screenshots and make them hard to read", "Keys change the page colours", "It slows down the page"], "Use placeholders like YOUR_API_KEY."),
    Q("easy", "What is Postman commonly used for by API writers?", "Sending test requests and seeing responses", ["Designing logos", "Writing release notes", "Hosting docs sites"], "Testing calls confirms docs are correct."),
    Q("hard", "A POST request to create a user returns 201. What should your docs say about it?", "201 means the user was created, and show the sample response body", ["201 is a warning that the user may already exist, so developers should check first", "201 means the request was redirected", "Ignore it; only 200 matters"], "201 Created confirms a new resource."),
    Q("hard", "An API allows 100 requests per minute per key. A developer's script sends 150. What should your error docs explain?", "The rate-limit error code they'll get and how to retry after waiting", ["That the API is broken", "That they need a new laptop", "Nothing; rate limits are internal details that developers don't need to know about"], "Good error docs tell developers how to recover."),
])
QS["s6"] = ("visuals", [
    Q("easy", "What makes a screenshot helpful in docs?", "It is cropped to the relevant part and highlights the control to use", ["It shows the whole desktop with all open apps, so readers see the full context", "It is as large as possible", "It includes real customer names for realism"], "Focused screenshots guide the eye."),
    Q("easy", "What is alt text for?", "Describing an image for people using screen readers", ["Making images load faster", "Adding a copyright notice", "Changing the image colour"], "Alt text makes images accessible."),
    Q("medium", "When is a table better than a list?", "When comparing several items across the same attributes", ["When steps must be done in order", "When there is one item only", "Always; tables look more professional than lists, even for simple ordered steps"], "Tables suit comparisons."),
    Q("medium", "What is single-sourcing?", "Writing content once and reusing it in many outputs", ["Using only one trusted source for research, such as the product spec", "Having one writer for all docs", "Publishing only one format"], "Reuse cuts duplication and errors."),
    Q("medium", "What is DITA, as a concept?", "An XML-based standard for structured, topic-based content and reuse", ["A screen recorder", "A video format", "A Markdown editor for writing docs in Git repositories"], "DITA structures content into reusable topics."),
    Q("easy", "Which sentence is easiest to translate?", "Click Save to keep your changes.", ["Hit the button and you're good to go.", "Saving is a piece of cake.", "Just do the thing with the button."], "Literal, plain sentences translate well."),
    Q("medium", "Why avoid text inside images where possible?", "It's hard to translate, search and read for screen-reader users", ["Images can't contain text", "Text inside images loads faster and keeps the exact design the writer intended", "It looks too modern"], "Real text is easier to localise and access."),
    Q("hard", "The UI changed and 40 screenshots are now out of date. What is the best long-term approach?", "Use fewer screenshots, only where they help, and plan updates into each release", ["Replace them with phone photos of the screen", "Delete all screenshots and add none", "Leave the old screenshots in place; users will understand that the UI has changed a little"], "Screenshots cost upkeep; use them wisely."),
    Q("easy", "What does a simple architecture diagram help readers do?", "See how parts of a system connect at a glance", ["Read code faster", "Fix their internet", "Log in to the system"], "A good diagram replaces paragraphs."),
    Q("hard", "Docs will be translated into Hindi and Telugu. Which writing habit causes the most rework?", "Building sentences from reusable fragments joined in code", ["Using the same term for the same thing on every page", "Short sentences", "Avoiding idioms"], "Fragments joined together often break grammar in other languages."),
])
QS["s7"] = ("review", [
    Q("easy", "What is the main goal of an SME technical review?", "Check that the content is technically accurate", ["Pick the page colours", "Choose fonts", "Fix commas, spelling and the formatting of headings"], "Experts check accuracy; editors check style."),
    Q("easy", "Why test your own procedure step by step?", "To find missing or wrong steps before users do", ["To make the doc longer", "To show your manager that the doc has been checked by someone", "Testing is only for developers"], "Untested docs often fail."),
    Q("medium", "How do you get a useful review from a busy developer?", "Ask specific questions with a clear deadline", ["Send the whole doc with a short note saying 'any comments when you get time?'", "Wait until they offer", "Ask them to rewrite it"], "Specific questions get specific answers."),
    Q("medium", "Search analytics show many failed searches for 'reset 2FA'. What does that suggest?", "A missing or hard-to-find doc on that task", ["Users don't need 2FA", "Users are searching for a feature that the product doesn't support", "Nobody uses search"], "Failed searches reveal content gaps."),
    Q("medium", "Which is a good sign a doc update worked?", "Fewer support tickets on that topic", ["More meetings about the page", "The page now has more words, images and links than before", "A longer page title"], "Docs should reduce user problems."),
    Q("easy", "What should a self-editing checklist include?", "Steps tested, terms consistent, links working, style followed", ["Your favourite quotes", "Every reviewer's birthday", "Font colours only"], "A checklist catches common errors."),
    Q("medium", "A page explains a feature that was removed last year. What should you do?", "Remove or archive it and redirect to the current page", ["Leave it; old pages help search ranking and some users may still find it useful", "Add a joke about it", "Rename it and keep the content"], "Outdated docs mislead users."),
    Q("hard", "Two reviewers give opposite feedback: product wants marketing language, engineering wants plain facts. What is the best approach?", "Follow the style guide and audience needs, and explain the choice to both", ["Use product's version, since product managers own the feature and rank higher", "Mix both styles in each sentence", "Ignore both reviews"], "Decide by audience and standards, then communicate."),
    Q("easy", "What does a 'Was this page helpful?' widget give you?", "Quick signals on which pages need work", ["Ad revenue", "The user's password", "Automatic rewrites"], "Feedback helps prioritise updates."),
    Q("hard", "A page has high page views but also a high 'not helpful' rate. What is the best next step?", "Read the comments, test the steps and fix the gaps first on this page", ["Turn off page analytics", "Delete the page", "Celebrate the high page views and leave the page as it is, since it is popular"], "Popular but unhelpful pages are the highest priority."),
])
QS["s8"] = ("teamwork", [
    Q("easy", "Why should a technical writer join sprint planning?", "To know upcoming features and plan docs with them", ["To write the code", "To approve budgets", "To help developers estimate how long their own code will take"], "Docs planned with features ship on time."),
    Q("easy", "When should docs for a new feature ideally be ready?", "On the day the feature is released", ["Six months after release", "Only if users complain", "Some weeks after release, once the feature has settled down"], "Docs and features should ship together."),
    Q("medium", "What is a safe way to use AI tools when writing docs?", "Draft and edit with them, then test every step and check facts", ["Paste confidential code into any public tool, since the output is checked later anyway", "Publish AI output without reading it", "Never use them under any condition"], "AI helps speed; accuracy and confidentiality are your job."),
    Q("medium", "A product manager asks how long docs for a feature will take. What helps you estimate?", "The number of new topics, updates, screenshots and review rounds", ["A random guess", "How long the code took", "The number of developers on the team and how many lines of code they wrote"], "Break the work down to estimate it."),
    Q("easy", "Which team often has the best data on where users get stuck?", "Customer support", ["Office admin", "Finance and accounts team", "Legal"], "Support tickets show real user problems."),
    Q("medium", "In an IT services company, docs are written for a client's product. What is different?", "You follow the client's style guide, tools and approval process", ["You can ignore style guides", "You publish without client review, because the services company owns the content", "You own the content"], "Client work follows client standards."),
    Q("medium", "What does 'developer experience' (DX) mean for docs?", "How easily developers can learn and use a product, helped by good docs", ["The number of years a developer has worked in the industry", "A developer's salary band", "A developer's laptop setup"], "Great docs are a big part of DX."),
    Q("easy", "What should a technical writer's portfolio include?", "A few tested samples of different doc types with context", ["Your typing speed", "A photo ID", "Every college assignment and certificate, to show how much you have done"], "Varied, real samples show range."),
    Q("hard", "A feature changes the day before release and your docs are now wrong. What is the best action?", "Update the critical steps first, flag the rest and agree a follow-up date", ["Publish the old docs as they are and quietly fix them in a few weeks when there is time", "Delay the release yourself", "Remove all docs for the feature"], "Prioritise accuracy where it matters most and communicate."),
    Q("hard", "You are the only writer for 4 product teams. What is the best way to cope?", "Prioritise by user impact, use templates and ask teams to draft for you to edit", ["Say yes to every request from all four teams and work weekends to keep up", "Document only one team's features", "Stop reviewing your own work"], "Prioritisation and templates scale a small docs team."),
])
QS["s9"] = ("twproj", [
    Q("easy", "Which docs sample is strongest to share with a hiring team?", "A merged open-source docs pull request with review comments", ["A long list of every docs tool and framework you have heard of or tried", "A copy of another company's docs", "An untested draft with no context"], "A real, reviewed contribution shows teamwork and skill."),
    Q("medium", "How should you describe your API project?", "'Wrote an OpenAPI file and quickstart for 4 endpoints; every sample tested in Postman'", ["'I know APIs very well'", "'I wrote some API stuff'", "'I'm good with APIs and can learn anything quickly'"], "Specific, verifiable detail."),
    Q("medium", "Your user guide uses screenshots from a free app. What should you check?", "No personal or private data appears in them", ["They have a dark theme", "They are as large as possible and show your full desktop", "They have no captions"], "Protect privacy in samples."),
    Q("easy", "Why publish your docs site on GitHub Pages?", "It gives a live link that others can open and review", ["It is the only way to write docs as code", "It makes your code faster", "It hides your work"], "Live links are easy to share in interviews."),
    Q("hard", "In an interview writing test, the notes are unclear. What is the best move?", "Ask who the reader is and clarify the unclear parts before writing", ["Guess and write fast", "Refuse the test", "Copy the notes as they are, since changing them could add errors"], "Clarifying audience and facts is part of the job."),
])

TASKS = {
    "s1": ["Rewrite a confusing procedure from any app's help page into short, numbered, active-voice steps and test them.",
           "Complete Google's Technical Writing One course and summarise 10 rules you will follow."],
    "s2": ["Take one product and plan a docs set: one tutorial, two how-tos, one reference and one explanation page with titles.",
           "Write release notes for three made-up changes, each saying what changed and how it affects users."],
    "s3": ["Install a free open-source tool and write down every step, error and fix as you go.",
           "Write 10 specific questions you would ask a developer about a new feature, after reading its spec or README."],
    "s4": ["Create a Git repository with three Markdown pages, make changes on a branch and open a pull request.",
           "Build an MkDocs or Docusaurus site from your pages and preview it locally."],
    "s5": ["Call a free public API in Postman and document one endpoint: purpose, parameters, sample request, response and errors.",
           "Write a short OpenAPI file for two endpoints and render it in a viewer."],
    "s6": ["Take five screenshots for a how-to topic: crop, highlight the control and write alt text for each.",
           "Rewrite a page so it is ready for translation: short literal sentences, no idioms, consistent terms."],
    "s7": ["Write a self-editing checklist of 12 items and use it on two of your docs.",
           "Ask a friend to follow your how-to without help and note every place they got stuck."],
    "s8": ["Write a docs plan for a made-up feature: topics, estimate, reviewers and release date.",
           "Draft a doc with an AI tool, then test and correct it, keeping a list of every error you found."],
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
