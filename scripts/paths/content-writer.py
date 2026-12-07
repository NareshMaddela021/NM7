#!/usr/bin/env python3
"""Content Writer: writes the roadmap and quiz JSON.

python3 scripts/paths/content-writer.py            write both files
python3 scripts/paths/content-writer.py --verify   also re-check every number and character-count question with Python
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


ROLE = "content-writer"
TITLE = "Content Writer"

OWL = web("Purdue Online Writing Lab (free)", "https://owl.purdue.edu/")
GSTYLE = web("Google developer documentation style guide", "https://developers.google.com/style")
HELPFUL = web("Creating helpful, reliable, people-first content (Google Search Central)", "https://developers.google.com/search/docs/fundamentals/creating-helpful-content")
SEOSTART = web("Google Search Central: SEO starter guide", "https://developers.google.com/search/docs/fundamentals/seo-starter-guide")
HUBSPOT = web("HubSpot Academy (free content and email courses)", "https://academy.hubspot.com/")

S = []
S.append(step(1, "Writing foundations: grammar and clarity", "3-4 weeks",
    [("Core", ["Grammar essentials: tenses, articles, prepositions", "Sentence structure and clarity", "Punctuation that helps the reader", "Active and passive voice",
               "Paragraphs that flow", "Common errors in Indian English", "Reading widely every day"]),
     ("Advanced", ["British vs American spelling", "Using a style guide", "Editing your own work", "Tone and register", "Writing directly in English, not translating"])],
    tips(["Write 300 words every day and edit them the next morning.", "Read good writing daily: a newspaper editorial, a long-form article, a well-written blog."],
         ["Long sentences full of 'with regard to' and 'in order to'.", "Phrases like 'do the needful' and 'revert back' in client work."],
         ["Cutting a 1,000-word draft to 700 without losing meaning", "Switching between British and American spelling on request"]),
    [OWL, web("BBC Learning English (free)", "https://www.bbc.co.uk/learningenglish/"), GSTYLE, yt("BBC Learning English", "bbclearningenglish"),
     yt("Spoken English Guru", "SpokenEnglishGuru", "Hindi")],
    note="Clear, correct English is the base of every writing job. Most writing tests check grammar and editing before anything else."))
S.append(step(2, "Writing for the web", "2 weeks",
    [("Core", ["How people read online (scanning)", "Honest headlines that earn clicks", "Short paragraphs, headings and lists", "Introductions that hook",
               "Calls to action", "Readability", "Writing for mobile screens"]),
     ("Advanced", ["The inverted pyramid", "Accessible writing and alt text", "Microcopy basics", "Content formats: how-to, listicle, guide, comparison",
                   "Following brand voice guidelines"])],
    tips(["Put the answer to the reader's question in the first few lines.", "Read your draft on a phone before you send it."],
         ["Clickbait headlines the article doesn't deliver on.", "Walls of text with no headings."],
         ["A headline that is both clear and curious", "Writing one piece in two brand voices"]),
    [GSTYLE, web("Good with Words: Writing and Editing (University of Michigan, Coursera, free to audit)", "https://www.coursera.org/specializations/good-with-words"),
     web("Hemingway Editor", "https://hemingwayapp.com/"), HUBSPOT, yt("HubSpot", "HubSpot")],
    milestone="Content Writer Intern, Junior Content Writer"))
S.append(step(3, "Research, fact-checking and originality", "2 weeks",
    [("Core", ["Reading and questioning the brief", "Finding reliable sources", "Notes and outlines", "Fact-checking numbers and claims", "Citing and linking sources",
               "Plagiarism and how to avoid it", "Interviewing experts"]),
     ("Advanced", ["Reading reports and data", "Copyright basics in India", "Extra care on health and money topics", "Adding original insight, not rewriting",
                   "Government and official data sources"])],
    tips(["Go to the original source for every number you use.", "Make an outline before writing; it saves hours of rewriting."],
         ["Copying sentences and changing a few words.", "Using images from Google Images without rights."],
         ["Finding a fresh angle on a topic everyone has covered", "A quote from a real expert that no competitor has"]),
    [OWL, web("Google Scholar", "https://scholar.google.com/"), web("Copyright Office, Government of India", "https://copyright.gov.in/"),
     web("Press Information Bureau (official government news)", "https://pib.gov.in/"), yt("TED", "TED")]))
S.append(step(4, "SEO writing", "2-3 weeks",
    [("Core", ["How search works for writers", "Keyword research basics", "Search intent", "Title tags and meta descriptions", "Headings and keyword placement",
               "Internal and external links", "Helpful content and E-E-A-T"]),
     ("Advanced", ["Topic clusters and pillar pages", "Featured snippets and FAQ sections", "Refreshing old content", "Writing for AI answers in search",
                   "Image alt text and file names"])],
    tips(["Search your keyword and read the top 5 results before you outline.", "Write for the reader first; place keywords where they read naturally."],
         ["Keyword stuffing.", "Writing 3,000 words when the question needs 800."],
         ["Winning a featured snippet with a 50-word answer", "Lifting an old post's ranking with a refresh"]),
    [SEOSTART, HELPFUL, web("Semrush Academy (free courses)", "https://www.semrush.com/academy/"), yt("Ahrefs", "AhrefsCom"), yt("Google Search Central", "GoogleSearchCentral")],
    milestone="Content Writer, SEO Content Writer"))
S.append(step(5, "Copywriting and marketing content", "2-3 weeks",
    [("Core", ["AIDA and PAS formulas", "Turning features into benefits", "Landing page copy", "Email newsletters and subject lines", "Social media captions",
               "E-commerce product descriptions", "Ad copy basics"]),
     ("Advanced", ["Case studies", "Press releases", "Video scripts for Reels and YouTube", "A/B testing copy", "Hinglish and regional audiences"])],
    tips(["Write 10 headlines for every piece and pick the best.", "Keep a swipe file of ads and emails you like and note why they work."],
         ["Claims you can't prove, like 'guaranteed results'.", "Writing about the brand instead of the customer."],
         ["Copy that works within a 30-character ad headline", "An email subject line that lifts open rate in an A/B test"]),
    [HUBSPOT, web("ASCI: advertising code and guidelines", "https://www.ascionline.in/"), yt("Neil Patel", "neilpatel"), yt("Think Media", "ThinkMediaTV")]))
S.append(step(6, "Formats and niches", "2 weeks",
    [("Core", ["Blog posts and articles", "Website pages: home, about, services", "How-to and technical content", "B2B and SaaS content", "Ghostwriting LinkedIn posts",
               "Newsletters", "Choosing a niche"]),
     ("Advanced", ["UX writing", "White papers and e-books", "Scriptwriting basics", "Long-form guides", "Finance and fintech writing"])],
    tips(["Pick one or two niches you can grow into and write samples there.", "Study how the best companies in your niche write."],
         ["Calling yourself a writer for 'all niches'.", "Promising returns or results in finance content."],
         ["A white paper that brings B2B leads", "An error message that tells users exactly what to fix"]),
    [web("Technical Writing courses (Google, free)", "https://developers.google.com/tech-writing"),
     web("Microsoft Writing Style Guide", "https://learn.microsoft.com/en-us/style-guide/welcome/"), GSTYLE, yt("HubSpot", "HubSpot")]))
S.append(step(7, "Tools, AI and workflow", "1-2 weeks",
    [("Core", ["Google Docs: comments and suggesting mode", "WordPress basics", "Grammar and readability tools", "Plagiarism checkers", "AI for research and outlines",
               "Editing AI drafts", "Content calendars"]),
     ("Advanced", ["SEO plugins (Yoast, Rank Math)", "Canva for simple visuals", "Prompting for writers", "AI use rules and disclosure", "Managing drafts and versions"])],
    tips(["Use AI to speed up research and outlines; the final words and facts are your job.", "Learn to publish and format a post in WordPress yourself."],
         ["Submitting AI text without checking facts.", "Ignoring a client's rules on AI use."],
         ["A prompt that gives a strong outline first time", "Formatting a post so it reads well on phones"]),
    [web("Learn WordPress (free courses)", "https://learn.wordpress.org"), web("Google Docs help", "https://support.google.com/docs/"),
     web("Canva Design School", "https://www.canva.com/designschool/"), yt("WPBeginner", "wpbeginner"), yt("Kevin Stratvert", "KevinStratvert")]))
S.append(step(8, "Working with clients and freelancing", "1-2 weeks",
    [("Core", ["Understanding client briefs", "Rates: per word, per piece, retainer", "Writing samples and pitches", "Handling feedback and revisions",
               "Deadlines and time management", "Invoices and getting paid", "Scope and simple contracts"]),
     ("Advanced", ["Finding clients: LinkedIn, agencies, startups", "Retainers and long-term clients", "Measuring content results", "Building authority in a niche",
                   "Growing into editor or content strategist"])],
    tips(["Agree scope, revisions, rate and deadline in writing before you start.", "Ask how the client will judge the content: traffic, leads, sign-ups."],
         ["Unlimited free revisions.", "Taking work at a rate so low you can't do it well."],
         ["Turning a one-off client into a monthly retainer", "Showing a client the traffic your posts brought"]),
    [web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/"), HUBSPOT, yt("Ankur Warikoo", "warikoo", "Hindi"), yt("TED", "TED")],
    milestone="Content Writer, Senior Content Writer, Freelance Writer"))

PROJECTS = [
    {"id": "s9-niche-blog-with-5-posts", "title": "Niche blog with 5 posts",
     "brief": "Start a free WordPress or Medium blog in one niche (say personal finance for students) and publish 5 researched posts with sources and images you have rights to."},
    {"id": "s9-seo-article-from-brief", "title": "SEO article from a brief",
     "brief": "Write your own brief (keyword, intent, audience, outline), then a 1,500-word article that beats the current top results on usefulness; show the brief and the article."},
    {"id": "s9-website-copy-rewrite", "title": "Website copy rewrite",
     "brief": "Rewrite the home page of a local business you know (a clinic, cafe or coaching centre) and show before and after with a note on why each change helps."},
    {"id": "s9-email-and-social-copy-pack", "title": "Email and social copy pack",
     "brief": "For a made-up D2C brand, write a 5-email welcome sequence, 10 social captions and 3 ad headlines under 30 characters."},
]
S.append({"n": 9, "title": "Projects", "time": "3-4 weeks", "milestone": "Content Writer (fresher)",
          "note": "A project ticks only when you add its document link and a published or live link.", "demoLabel": "Published or live link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Publish your samples; a live link is easier to share than a file.", "Keep all samples in one niche or two."],
                       ["Samples full of unchecked AI text.", "Using real brands' logos as if they were your clients."],
                       ["A sample that ranks on Google", "A before-and-after note that explains your choices"]),
          "resources": [web("Learn WordPress (free courses)", "https://learn.wordpress.org"), HELPFUL], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Brief -> Audience -> Research -> Outline -> Draft -> Edit -> Optimise",
          "groups": groups(10, [("Rounds", ["Timed writing test", "Editing and proofreading test", "Grammar and language questions",
                                            "SEO and content questions", "Brief-to-outline task", "Explaining your own samples"])]),
          "tips": tips(["Practise a 45-minute writing test: outline, write, then edit.", "Explain each sample with the framework in 2 minutes."],
                       ["Sharing samples you can't explain.", "Skipping the edit in a timed test."],
                       ["Showing a sample's traffic or results", "Asking about the team's style guide and editing process"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

LINE = "Write blogs, website pages and social posts people want to read: grammar and clarity, writing for the web, research, SEO writing, copywriting, formats and niches, AI tools and working with clients. 10 steps, {topics} topics, practice questions in every step."
MOTTO = "Clear beats clever. Write for the reader, then edit for them too."
LEVELS = [
    {"id": "fresher", "label": "Fresher", "who": "Any graduate (BA English, Mass Comm, B.Com, B.Tech) or student who likes writing", "time": "4-5 months"},
    {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already writes blogs, posts or college magazine pieces", "time": "2-3 months", "quick": ["s1", "s2"]},
    {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already writes content for clients or a company", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
]
TIP = "Tip for freshers: also apply for Content Writer Intern, SEO Content Writer, Copywriter Trainee, Social Media Content Writer and Technical Writer Trainee roles. Strong published samples matter more than your degree."
FINISH = ["Write clear, correct English for the web", "Research and fact-check every claim", "Write SEO articles that answer search intent",
          "Write copy for emails, ads, landing pages and social", "Use AI tools and WordPress without losing quality", "Work with clients on briefs, feedback, rates and deadlines"]

QS = {}
QS["s1"] = ("grammar", [
    Q("easy", "Which sentence about the writers is grammatically correct?", "Each of the writers has submitted a draft.", ["Each of the writers have submitted a draft.", "Each of the writers have submitting a draft.", "Each writers has submitted a draft."], "'Each' is singular, so it takes 'has'."),
    Q("easy", "Which sentence is in the active voice?", "Our team updated the pricing page.", ["The pricing page was updated by our team.", "The pricing page has been updated.", "Updates were made to the pricing page."], "In active voice the doer (our team) comes first and does the action."),
    Q("easy", "Choose the right word: 'The new policy will ___ all employees.'", "affect", ["effect", "effecting", "affection"], "'Affect' is usually the verb; 'effect' is usually the noun."),
    Q("medium", "Which sentence avoids a common Indian English error?", "Please reply by Friday.", ["Kindly revert back by Friday.", "Please discuss about it by Friday.", "Do the needful by Friday."], "'Revert back', 'discuss about' and 'do the needful' read as errors to many global clients."),
    Q("easy", "Which sentence uses the apostrophe correctly?", "The company's new office is in Noida.", ["The companys' new office is in Noida.", "The companies new office is in Noida.", "The company is new office is in Noida."], "One company owns the office: company's."),
    Q("medium", "Which sentence uses the comma correctly?", "After the meeting ended, we started writing.", ["After the meeting, ended we started writing.", "After, the meeting ended we started writing.", "After the meeting ended we, started writing."], "The comma separates the opening clause from the main clause."),
    Q("medium", "A US client's style guide asks for American spelling. Which word fits?", "color", ["colour", "organisation", "centre"], "American: color, organization, center. British: colour, organisation, centre."),
    Q("medium", "Which sentence is the most concise?", "We will decide next week.", ["We will take a decision with regard to this matter in the coming week.", "A decision regarding this will be taken by us next week.", "In the coming week, we will be taking a decision on this."], "Same meaning in five words."),
    Q("hard", "Which sentence has a dangling modifier?", "Walking into the office, the new AC was noticed at once.", ["Walking into the office, Priya noticed the new AC at once.", "Priya noticed the new AC as she walked into the office.", "The new AC was the first thing Priya noticed."], "The AC wasn't walking; the person doing the action is missing."),
    Q("hard", "Which sentence uses 'fewer' and 'less' correctly?", "Fewer readers clicked the link this month, so we had less traffic.", ["Less readers clicked the link this month, so we had fewer traffic.", "Fewer readers clicked the link this month, so we had fewer traffic.", "Less readers clicked the link this month, so we had less traffic."], "'Fewer' for things you count (readers), 'less' for amounts (traffic)."),
])
QS["s2"] = ("webwrite", [
    Q("easy", "How do most people read a web page?", "They scan headings, bold text and first lines before reading", ["They read every word from top to bottom, the way they would read a book", "They read only the last paragraph", "They print it first"], "Write so a scanner still gets the main points."),
    Q("easy", "Which headline is best for a budgeting guide?", "How to Plan Your Monthly Budget on a ₹30,000 Salary", ["You Won't BELIEVE This Money Trick!!!", "Budget", "A Few Thoughts I Had About Money, Savings and Life Recently"], "Specific, honest and clear about what the reader gets."),
    Q("medium", "What does the inverted pyramid mean?", "Most important information first, then details, then background", ["Background first, conclusion last", "Equal space to every point", "Questions first, with the answers held back for the next article in the series"], "Readers who stop early still get the key point."),
    Q("easy", "Which call to action is best on a coaching institute's page?", "Book a free demo class", ["Click here", "Submit", "Learn more about everything"], "It says exactly what happens and what the reader gets."),
    Q("medium", "How long should most paragraphs be for mobile readers?", "Two to four short sentences", ["Ten to twelve sentences, so each idea is fully covered", "One word", "A full page"], "Short paragraphs are easier to read on small screens."),
    Q("medium", "Which is the best alt text for a product photo of a steel water bottle?", "Blue 1-litre steel water bottle with a bamboo lid", ["image123.jpg", "bottle steel bottle buy bottle online cheap water bottle India", "Click to see"], "Alt text describes the image for screen readers and when images don't load."),
    Q("easy", "What do brand voice guidelines tell a writer?", "How the brand sounds: words to use and avoid, tone and formality", ["Which fonts, colours and logo sizes the writer must install before starting work", "The office address", "Salary bands for writers"], "Consistent voice makes many writers sound like one brand."),
    Q("medium", "What is microcopy?", "The short text on buttons, form fields and error messages", ["A very short blog post of under 200 words, written for mobile readers", "Tiny font size in footers", "A tweet thread"], "Small words that guide users through a product."),
    Q("hard", "An article opens with three paragraphs of history before answering the reader's question, and analytics show most readers leave within 10 seconds. What is the best fix?", "Answer the reader's question in the first few lines, then go deeper", ["Add more history and background so the article looks more expert and complete", "Make the font bigger", "Add more images at the top"], "Readers leave when the page doesn't show quickly that it has their answer."),
    Q("hard", "A guide for general readers has an average sentence length of 38 words. What should you do?", "Split long sentences; aim for roughly 15 to 20 words on average", ["Leave it as it is, since long sentences sound more expert and well researched", "Remove all headings", "Use more passive voice"], "Shorter sentences are easier to read, especially on phones."),
])
QS["s3"] = ("research", [
    Q("easy", "What is the first thing to do with a new writing brief?", "Read it fully, note audience, goal, keyword, length and deadline, and ask questions", ["Start writing straight away so you have more time for edits, and read the brief later", "Ask an AI tool to write it", "Change the topic to one you like"], "Questions at the start save rewrites later."),
    Q("easy", "Where should you check the current RBI repo rate for an article?", "The RBI's official website", ["A forwarded WhatsApp message", "A random blog's comment section", "A two-year-old news article"], "Use the official source for official numbers."),
    Q("medium", "You find a striking statistic on a blog with no source. What do you do?", "Trace it to the original source; if you can't, don't use it", ["Use it; it sounds right", "Round it to look cleaner", "Credit the blog as the source and move on, since the blog is responsible for it"], "Unsourced numbers spread errors and hurt trust."),
    Q("easy", "Which of these is plagiarism?", "Copying sentences or ideas without credit, even with a few words changed", ["Quoting a line with credit and a link", "Writing from your own experience", "Using common phrases like 'for example' or 'on the other hand' that others also use"], "Light rewording is still copying."),
    Q("medium", "Can you use any picture from Google Images in a client's blog?", "No; use images you have rights to, like licensed stock or your own", ["Yes, as long as you resize or crop it, because then it counts as a new image", "Yes, if you resize it", "Yes, if you add a filter"], "Images are protected by copyright like text."),
    Q("medium", "Why make an outline before writing?", "It fixes structure and flow before you spend time on sentences", ["It makes the article longer, which clients and search engines always prefer", "Clients never read the draft", "It replaces editing"], "Moving headings is quicker than rewriting paragraphs."),
    Q("easy", "You interviewed a CA for an article. What should you do before publishing the quote?", "Check the quote with them and use their name and title as agreed", ["Change the words so the quote sounds better, since the meaning stays the same", "Publish without telling them", "Make up a second quote to match"], "Accurate, approved quotes protect you and the source."),
    Q("medium", "You are writing a hospital's blog post on a health topic. What is the right practice?", "Use reliable medical sources and have a qualified doctor review it", ["Copy advice from a forum", "Add common home remedies your readers trust, so the post feels more personal and helpful", "Skip sources to keep it short"], "Health content needs expert review; the writer's job is clarity, not advice."),
    Q("hard", "Two websites give different numbers for UPI transactions in the same month. What is best?", "Use the figure NPCI publishes and say which month it refers to", ["Use the bigger number", "Average the two figures, since the truth is probably somewhere between them", "Leave out the month so no one can check"], "NPCI runs UPI and publishes its official statistics."),
    Q("hard", "A client asks you to 'rewrite this competitor's article so it doesn't look copied'. What is the best response?", "Offer to write an original piece with your own research and examples", ["Run it through a paraphrasing tool so no plagiarism checker can flag the copied text", "Translate it to Hindi and back", "Change every fifth word"], "Disguised copying is still plagiarism and can hurt the client's site."),
])
QS["s4"] = ("seowrite", [
    Q("easy", "What is the search intent behind 'best phone under 20000'?", "Commercial: the searcher is comparing options before buying", ["Navigational: looking for one brand's home page", "Informational: wants to learn how phones work and their history", "Local: wants a shop's address"], "A comparison or buying guide fits this intent best."),
    Q("easy", "Where should the main keyword usually appear?", "In the title, the first paragraph and a heading, where it reads naturally", ["Only in the footer", "In every sentence of the article, so Google is sure what the page is about", "Only in the image file name"], "Clear placement tells readers and search engines what the page is about."),
    Q("medium", "What is the main job of a meta description?", "To summarise the page and make searchers want to click", ["To push the page to number one by itself, since it is the strongest ranking factor", "To hide keywords from readers", "To list every keyword you target"], "It helps clicks; it is not a direct ranking lever."),
    Q("easy", "Which is an internal link?", "A link from your 'GST basics' post to another post on your own site", ["A link from a news site to your blog", "A link from your post to the official GST portal so readers can file their returns", "A link shared on WhatsApp"], "Internal links connect pages on your own site."),
    Q("medium", "What does E-E-A-T stand for in Google's quality guidelines?", "Experience, Expertise, Authoritativeness, Trustworthiness", ["Engagement, Exposure, Ads, Traffic", "Editing, Extra keywords, Articles, Tags", "Experience, Engagement, Authority and Traffic from search engines"], "Show real experience and reliable sources."),
    Q("medium", "What is a pillar page?", "A broad guide on a topic that links to detailed articles on subtopics", ["A page with only images", "The site's contact page", "A paid ad landing page built for one campaign and hidden from the site's menus"], "Pillar plus cluster pages build depth on a topic."),
    Q("easy", "Which is keyword stuffing?", "Repeating 'cheap flats in Pune' in almost every sentence", ["Using the main keyword once in the title and once in the first paragraph", "Writing a clear FAQ section", "Using related words naturally"], "Stuffing reads badly and breaks Google's spam policies."),
    Q("medium", "How do you give a page a better chance at the featured snippet for 'what is a SIP'?", "Answer it directly in 40 to 60 words, right under a heading that asks it", ["Hide the answer at the end", "Repeat the exact question 20 times on the page so Google sees it matches the search", "Make the answer an image only"], "Short, direct answers under a matching heading are easy to pull out."),
    Q("hard", "A post ranked third last year and is now eleventh. Its examples and data are from 2023. What is the best first step?", "Refresh it: update facts and examples, fill gaps, and keep the same URL", ["Delete it and publish the same content at a fresh URL so Google treats it as new", "Add the keyword 30 more times", "Change only the publish date"], "A real refresh keeps the page's history and makes it useful again."),
    Q("hard", "Which title tag is best for the keyword 'home loan eligibility calculator'?", "Home Loan Eligibility Calculator: Check How Much You Can Borrow", ["Welcome to Our Website", "Home Loan Home Loan Eligibility Calculator Home Loan Calculator Free", "Click Here For Something Amazing About Loans You Need To Know Today"], "Keyword near the start, a clear benefit and no stuffing."),
])
QS["s5"] = ("copy", [
    Q("easy", "In a PAS ad for a GST filing app, which line is the 'Agitate' part?", "Miss one deadline and late fees pile up while you're still sorting bills.", ["Try our app free for 14 days.", "Our app was founded in 2019.", "GST filing is a regular monthly or quarterly task for most registered businesses."], "Agitate makes the pain of the problem felt before the solution."),
    Q("easy", "Which product description line for a pressure cooker leads with a benefit?", "Cooks dal in about 10 minutes, so dinner is ready faster", ["3-litre capacity with an induction base and a five-year warranty", "Made of aluminium", "Model number PC-300"], "Benefits say what the feature does for the buyer."),
    Q("easy", "Which email subject line is best for a festive sale?", "Diwali sale: 30% off kurtas till Sunday", ["Our Monthly Newsletter #45: News, Updates and More from Our Team", "OPEN NOW!!! URGENT!!!", "Hello"], "Clear offer, clear deadline, no spammy caps."),
    Q("medium", "What makes a good landing page?", "One clear goal and one main call to action, with benefits and proof", ["Links to every page on the site so visitors can explore everything you offer", "Five different offers", "Only a logo and a form"], "Every extra choice lowers conversions."),
    Q("medium", "A Google search ad headline can be at most 30 characters. Which headline fits?", "Free Demo Class This Week", ["Book Your Free Demo Class For Class 10 Maths Today", "India's Most Trusted Coaching Institute For Every Exam", "Join Thousands Of Happy Students In Our Classes"], "Only this one is 30 characters or fewer; it has 25.", chk="next(s for s in ['Book Your Free Demo Class For Class 10 Maths Today', 'Free Demo Class This Week', \"India's Most Trusted Coaching Institute For Every Exam\", 'Join Thousands Of Happy Students In Our Classes'] if len(s) <= 30)"),
    Q("medium", "How should you A/B test copy?", "Change one element, like the headline, and compare on enough traffic", ["Change the headline, image and offer all at once so you find a winner faster", "Test for one hour only", "Ask one friend which is better"], "One change at a time tells you what made the difference."),
    Q("easy", "Which structure suits a customer case study?", "Client, problem, solution, results in numbers and a client quote", ["Your company's history, awards and team, followed by a contact form", "A list of features", "A price list"], "Results with numbers make case studies believable."),
    Q("medium", "When is Hinglish copy a good choice?", "When the audience and brand voice are casual and Hinglish-speaking", ["Always, for every brand, because most Indians mix Hindi and English when they speak", "Never, under any condition", "Only in legal documents"], "Match the audience's language and the brand's voice."),
    Q("hard", "A coaching client wants the ad line 'Guaranteed 100% marks'. What is the problem?", "It is misleading; ASCI expects ad claims to be truthful and backed by proof", ["It is too short", "It needs an emoji", "It should say 99% instead, so the claim sounds more believable to students and parents"], "Suggest a provable claim, like real results with proof."),
    Q("hard", "What must the first paragraph of a press release do?", "Answer who, what, when, where and why in two or three sentences", ["Tell the company's full history, so journalists understand the background first", "List the CEO's hobbies", "Save the news for the last paragraph"], "Journalists decide in the first lines whether to read on."),
])
QS["s6"] = ("niche", [
    Q("easy", "What is the main job of a website home page?", "Tell visitors quickly what you offer, for whom, and what to do next", ["Tell the company's full history, from the founding year to its latest awards", "List every product spec", "Show the team's photos only"], "Visitors decide in seconds whether to stay."),
    Q("easy", "What does ghostwriting LinkedIn posts for a founder mean?", "Writing posts in the founder's voice, published under their name", ["Writing anonymous negative posts", "Copying popular posts from other founders and posting them as your founder's own", "Posting from fake accounts"], "Ghostwriting is common and fine when the person approves."),
    Q("medium", "What do readers of a B2B SaaS blog usually want?", "Practical help with work problems, with examples and next steps", ["Celebrity news", "Long jokes", "Mostly product price lists and feature tables, so they can compare tools quickly"], "Useful content builds trust before a sales talk."),
    Q("easy", "Which structure suits a how-to article?", "What you need first, then numbered steps in order, then the result", ["Random tips in any order, so readers can jump to whatever looks interesting", "One long paragraph", "Only a video link"], "Numbered steps are easy to follow and to come back to."),
    Q("medium", "Which is the better error message in an app's signup form?", "Enter a 10-digit mobile number", ["Invalid input", "Error 422", "Something went wrong. Please try again later"], "Good UX writing tells users exactly how to fix the problem."),
    Q("medium", "How is a white paper different from a blog post?", "It is longer, deeper and research-based, often used to collect B2B leads", ["It is always shorter than a blog post and written only for social media sharing", "It has no data", "It is only for social media"], "White papers support big buying decisions."),
    Q("easy", "Why choose a niche as a new writer?", "Clients pay more for writers who know their industry", ["Niches are banned by clients", "It means you can never change", "It removes the need to research, since you already know everything about the topic"], "Depth beats spreading thin."),
    Q("medium", "What matters most when writing for a fintech brand?", "Explain terms simply, add required risk notes and never promise returns", ["Promise high returns in headlines, since that is what attracts most new readers", "Use as much jargon as possible", "Skip compliance review"], "Money content must be accurate and careful."),
    Q("hard", "An About Us page draft is all company history from 1998. What is the best change?", "Lead with whom you serve and why, then add brief history and proof", ["Add more years of history and every milestone so readers see how established you are", "Delete the page", "Replace it with a stock photo"], "Even About pages should start with what matters to the reader."),
    Q("hard", "What structure works for a 60-second Instagram Reel script?", "A hook in the first 2-3 seconds, one idea and a clear call to action", ["A long intro about yourself and your channel, so viewers know who is talking first", "Five unrelated ideas", "The call to action first and nothing else"], "Viewers decide in the first seconds whether to keep watching."),
])
QS["s7"] = ("wtools", [
    Q("easy", "What does Suggesting mode in Google Docs do?", "Shows your edits as suggestions the author can accept or reject", ["Deletes the document", "Locks the document so that only the owner can edit or comment on it", "Translates the document"], "Editors suggest; owners decide."),
    Q("easy", "How does a tool like Hemingway Editor help?", "It highlights long, hard-to-read sentences and passive voice", ["It writes the full article for you from a title, in your brand's voice", "It ranks your page on Google", "It finds images"], "It points out problems; you decide the fix."),
    Q("medium", "You used AI to make a first draft. What must you do before submitting?", "Check every fact, add your own insight and edit it into the brand voice", ["Submit it as is", "Only run spell check", "Change the title and first paragraph so it no longer looks like AI wrote it"], "The writer is responsible for every word and fact."),
    Q("easy", "In WordPress, what is the difference between Save Draft and Publish?", "Save Draft keeps it private; Publish makes it live on the site", ["There is no difference", "Publish deletes the draft", "Save Draft emails the post to all subscribers for comments before publishing"], "Preview before you publish."),
    Q("medium", "A client's contract says 'no AI-generated content'. What do you do?", "Follow it: write it yourself and ask in writing what tools are allowed", ["Use AI anyway and edit lightly, since clients can't really tell the difference", "Ignore the clause", "Use AI only for the last half"], "Contract terms are part of the job."),
    Q("medium", "What is an SEO plugin like Yoast or Rank Math used for in WordPress?", "Setting the SEO title and meta description and checking basics", ["Hosting the website", "Writing the article", "Buying backlinks from other WordPress sites to raise the post's rankings"], "It helps with on-page settings, not with the writing itself."),
    Q("easy", "What is a content calendar?", "A schedule of what will be published, where, when and by whom", ["A list of public holidays", "A writer's attendance sheet showing hours worked and leave taken each month", "A billing record"], "It keeps publishing regular and planned."),
    Q("medium", "A plagiarism checker shows an 18% match, mostly common phrases and one credited quote. What should you do?", "Review each match, rewrite any copied sentences, keep the credited quote", ["Panic and rewrite the whole article from scratch, since any match counts as plagiarism", "Ignore the report", "Delete the quote's credit"], "Not every match is plagiarism; check what matched."),
    Q("hard", "Which prompt is most likely to give a useful outline?", "Act as a fintech editor. Outline a 1,500-word SIP guide for first-time salaried investors: H2s, key points, reader questions. No invented statistics.", ["Write a very good, long and detailed article about SIP that will rank first on Google and get lots of traffic and leads for my client very quickly please", "Give me content", "SIP blog 1500 words fast"], "Role, audience, length, format and limits give the model what it needs."),
    Q("hard", "Two editors worked on the same Google Doc and a good paragraph disappeared. What is the best fix?", "Open Version history and restore the earlier paragraph", ["Rewrite it from memory", "Ask the client to resend their original brief and rewrite the paragraph from it", "Accept it's lost"], "Docs keeps earlier versions automatically."),
])
QS["s8"] = ("freelance", [
    Q("easy", "Your rate is ₹1.50 per word. What do you charge for a 1,200-word article?", "₹1,800", ["₹1,200", "₹1,500", "₹2,400"], "1,200 x 1.5 = 1,800.", chk="rs(F(3, 2) * 1200)"),
    Q("easy", "What is a retainer?", "A fixed monthly fee for an agreed amount of work", ["A one-time advance paid before a single project starts", "A fee for revisions only", "A late payment fine"], "Retainers give steady income and steady work."),
    Q("medium", "A client asks for a fourth round of major changes, but the agreement allows two revisions. What is best?", "Politely point to the agreed scope and quote a fee for the extra round", ["Do it free and say nothing, because keeping the client happy matters most", "Stop replying", "Refuse rudely"], "Clear scope protects both sides."),
    Q("medium", "A ₹24,000 monthly retainer covers 8 articles of 1,000 words each. What is the rate per word?", "₹3", ["₹2", "₹24", "₹4"], "24,000 / 8,000 words = ₹3.", chk="rs(F(24000, 8 * 1000))"),
    Q("easy", "What makes a good pitch to a new client?", "A short note on their needs, two relevant samples and a clear offer", ["A long life story", "Every sample you have ever written, so they can see your full range of work", "Only your rate card"], "Make it about them and easy to say yes to."),
    Q("medium", "You will miss a deadline. What should you do?", "Tell the client early, explain briefly and give a new realistic date", ["Stay silent and submit late", "Submit half-done work on time and quietly finish the rest over the next few days", "Blame the client's brief"], "Early warning keeps trust."),
    Q("easy", "What should a freelance invoice include?", "Your and the client's details, invoice number, date, work, amount, terms and bank or UPI details", ["Only the amount and your phone number, since the client already knows what work was done for them", "Only your phone number", "Only the article title"], "A complete invoice gets paid faster."),
    Q("medium", "How can you show a client your content worked?", "Track traffic, rankings and leads or sign-ups from the content", ["Count the words", "Count your hours", "Ask friends and family whether they liked reading it and share their comments"], "Results in the client's terms win renewals."),
    Q("hard", "A client pays for a ₹40,000 project after deducting 10% TDS. How much reaches your account?", "₹36,000", ["₹40,000", "₹4,000", "₹30,000"], "₹4,000 is deducted as tax on your behalf; it shows against your PAN and counts toward your income tax.", chk="rs(40000 * F(90, 100))"),
    Q("hard", "One article pays ₹3,000 and takes 5 hours. Another pays ₹1,500 and takes 2 hours. Which pays more per hour?", "The ₹1,500 article (₹750 an hour)", ["The ₹3,000 article (₹600 an hour)", "Both pay the same per hour", "The ₹3,000 article (₹1,500 an hour)"], "3,000 / 5 = 600; 1,500 / 2 = 750.", chk="('The ₹1,500 article (' + rs(F(1500, 2)) + ' an hour)') if F(1500, 2) > F(3000, 5) else 'other'"),
])
QS["s9"] = ("writeproj", [
    Q("easy", "Which writing samples should you share with an employer?", "Three to five published pieces in your target niche, with links", ["Every assignment you wrote in college, to show how much you have written", "Unpublished drafts only", "Samples written fully by AI"], "Fewer, better, relevant samples win."),
    Q("medium", "Which writing project description is strongest?", "Published 5 finance posts on my WordPress blog; one ranks on page 1 for 'budget planner for students'", ["Wrote many blogs on different topics and have very good writing skills with a strong passion for content", "Good writing skills", "Passionate about content"], "Specific work with a result is easy to verify."),
    Q("easy", "You rewrote a local business's home page as a sample. How should you present it?", "Show before and after, and explain why each change helps", ["Show only your version with their logo as if they hired you", "Send only the old version", "Hide which business it was for and why"], "Your thinking is as important as the words."),
    Q("medium", "How should you use 45 minutes in a timed writing test?", "Outline for a few minutes, write, then keep time to edit", ["Write non-stop till the end so you finish, and skip editing to save time", "Spend 40 minutes on the title", "Copy an article from memory"], "Editing time catches the errors testers look for."),
    Q("hard", "The interviewer asks, 'How do I know you didn't just use AI for these samples?' What is the best answer?", "Explain your process, show drafts or version history, offer a live task", ["Get angry", "Say no one can really tell AI writing apart these days, so it doesn't matter", "Admit nothing and change the topic"], "Evidence and a live test settle the doubt."),
])

TASKS = {
    "s1": ["Write 300 words every day for 2 weeks on topics you choose, edit each the next day and keep a list of your repeated mistakes.",
           "Take a 600-word article from a newspaper's website, cut it to 400 words without losing any key point, and compare the two versions."],
    "s2": ["Rewrite a long, dense web page you find into a scannable version with a clear headline, short paragraphs, headings, a list and one call to action.",
           "Write 10 headlines for the same article (how-to, number, question, benefit) and ask 5 people which they'd click and why."],
    "s3": ["Write a 1,000-word explainer on a current topic using only official or original sources, with every number linked to its source.",
           "Interview one professional (a CA, teacher or shop owner) for 15 minutes and turn it into a 600-word article with approved quotes."],
    "s4": ["Pick a keyword, study the top 5 results and write a brief: intent, audience, outline, questions to answer and internal links.",
           "Write a 1,200-word SEO article from your brief with a title tag, meta description, a 50-word snippet answer and alt text for every image."],
    "s5": ["Write a landing page for a made-up product with headline, benefits, proof, FAQs and one call to action, then write a second version of the headline to A/B test.",
           "Write a 3-email welcome sequence and 5 product descriptions for a made-up D2C brand selling home products."],
    "s6": ["Write a home page, an about page and a services page for a made-up local business in your city.",
           "Write a 500-word how-to guide and 5 app error messages for the same made-up app, with clear fixes in each message."],
    "s7": ["Publish one of your articles on a free WordPress site with headings, images, an SEO title and meta description set in an SEO plugin.",
           "Make an AI draft of a short article, then edit it fully: check every fact, add two original examples and track every change in Suggesting mode."],
    "s8": ["Write a one-page rate card (per word, per piece and monthly retainer) and a short scope agreement with revisions, deadlines and payment terms.",
           "Write 3 short pitches to real kinds of companies in your niche (no need to send), each with two relevant samples and a specific idea for them."],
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
