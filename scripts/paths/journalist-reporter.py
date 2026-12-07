#!/usr/bin/env python3
"""Journalist / Reporter: writes the roadmap and quiz JSON.

python3 scripts/paths/journalist-reporter.py            write both files
python3 scripts/paths/journalist-reporter.py --verify   also re-check every number question with Python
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

ROLE = "journalist-reporter"
TITLE = "Journalist / Reporter"

PCI = web("Press Council of India: norms of journalistic conduct", "https://presscouncil.nic.in/")
GNI = web("Google News Initiative training (free)", "https://newsinitiative.withgoogle.com/")
KNIGHT = web("Knight Center for Journalism: free online courses", "https://journalismcourses.org/")
POYNTER = web("Poynter (journalism training and ethics)", "https://www.poynter.org/")
REUTERSI = web("Reuters Institute for the Study of Journalism", "https://reutersinstitute.politics.ox.ac.uk/")
DATAJ = web("DataJournalism.com (free courses and guides)", "https://datajournalism.com/")
RTI = web("RTI Online (Government of India)", "https://rtionline.gov.in/")
OGD = web("Open Government Data Platform India", "https://data.gov.in/")
PIB = web("Press Information Bureau", "https://pib.gov.in/")
OWL = web("Purdue Online Writing Lab: journalism and news writing", "https://owl.purdue.edu/")

S = []
S.append(step(1, "News sense and the Indian media landscape", "2-3 weeks",
    [("Core", ["What makes news: impact, timeliness, proximity, conflict, human interest", "Print, TV, digital, radio and wire agencies", "Reporter, sub-editor, editor: who does what",
               "Beats: city, crime, courts, business, politics, education", "Reading three newspapers a day", "Hindi, English and regional-language newsrooms", "The news cycle and deadlines"]),
     ("Advanced", ["Public interest vs what the public is interested in", "Hard news vs features", "Business models: ads, subscriptions, grants", "Trust in news and why it matters", "Local journalism"])],
    tips(["Read one English and one Hindi or regional paper daily and compare how they cover the same story.", "Keep a notebook of story ideas you spot in your own area."],
         ["Treating social media posts as news without checking.", "Reading only outlets that agree with you."],
         ["Spotting a local story before the big outlets do", "Explaining why a story matters to your readers in one line"]),
    [REUTERSI, POYNTER, PIB, yt("BBC News Hindi", "BBCNewsHindi", "Hindi"), yt("Reuters", "Reuters")],
    note="Reporters work in newspapers, TV channels, digital news sites, wire agencies and fact-checking teams, in English, Hindi and regional languages. Many start as trainee reporters or sub-editors."))
S.append(step(2, "Reporting: sources, interviews and the field", "3 weeks",
    [("Core", ["Finding and building sources", "Official vs unofficial sources", "Preparing for an interview", "Open and follow-up questions",
               "Taking accurate notes and recordings", "On record, background and off the record", "Covering press conferences and events"]),
     ("Advanced", ["Interviewing people in grief or trauma", "Reporting from courts and police stations", "Reporting in villages and small towns", "Protecting confidential sources", "Personal safety in the field"])],
    tips(["Agree the terms (on record or not) before the interview, not after.", "Ask 'how do you know that?' to every claim."],
         ["Relying on one source for a serious claim.", "Promising confidentiality you can't keep."],
         ["A source who calls you first when something happens", "Getting the quote nobody else asked for"]),
    [KNIGHT, POYNTER, GNI, yt("Reuters", "Reuters")],
    milestone="Trainee Reporter, Reporting Intern"))
S.append(step(3, "News writing and editing", "3 weeks",
    [("Core", ["The inverted pyramid", "Writing a lede: who, what, when, where, why, how", "Attribution: said, according to", "Using quotes well",
               "Headlines and standfirsts", "House style and stylebooks", "Tight, plain sentences"]),
     ("Advanced", ["Feature writing and narrative", "Sub-editing someone else's copy", "Writing in Hindi and regional languages", "Correcting errors openly", "Writing for print, web and TV scripts"])],
    tips(["Put the most important fact in the first sentence.", "Read your copy as the subject of the story would; check every name and number."],
         ["Burying the news in the fifth paragraph.", "Opinion words like 'shocking' in a news report."],
         ["A 40-word lede that tells the whole story", "Cutting a 600-word story to 300 for print without losing facts"]),
    [OWL, web("AP Stylebook", "https://www.apstylebook.com/"), POYNTER, yt("BBC News", "BBCNews")]))
S.append(step(4, "Verification and fact-checking", "2-3 weeks",
    [("Core", ["Verify before you publish", "Primary vs secondary sources", "Reverse image search", "Checking videos: date, place, source",
               "Spotting misinformation and deepfakes", "Checking numbers and statistics", "Fact-checking a claim step by step"]),
     ("Advanced", ["Open-source investigation basics", "Geolocation from landmarks and signs", "WhatsApp forwards and viral claims", "Fact-checking in regional languages", "Ratings and how to publish a fact-check"])],
    tips(["Ask: who made this, when, where, and how do they know?", "Find the earliest version of an image or video before you trust it."],
         ["Publishing a viral video because everyone else did.", "Treating a screenshot as proof."],
         ["Tracing a 'new' flood photo to an older event", "Debunking a claim without spreading it further"]),
    [GNI, web("International Fact-Checking Network (Poynter)", "https://www.poynter.org/ifcn/"), web("Google Fact Check Explorer", "https://toolbox.google.com/factcheck/explorer"), yt("Google News Initiative", "GoogleNewsInitiative")],
    milestone="Reporter, Fact-Checker"))
S.append(step(5, "Ethics and the law as concepts", "2 weeks",
    [("Core", ["Accuracy, fairness and independence", "Press Council of India norms", "Right of reply", "Conflict of interest and gifts",
               "Privacy and public interest", "Protecting identities of victims and minors", "Defamation as a concept"]),
     ("Advanced", ["Contempt of court as a concept", "Reporting on communal tension responsibly", "Suicide and mental health reporting guidelines", "Paid news and why it is wrong", "Copyright and fair dealing in news"])],
    tips(["Before publishing an allegation, give the accused a fair chance to respond.", "When in doubt about the law, ask your editor and the legal desk."],
         ["Naming or showing a survivor of sexual assault or a child in conflict with the law.", "Accepting gifts from people you cover."],
         ["Reporting a sensitive story without identifying anyone at risk", "A correction that rebuilds trust"]),
    [PCI, POYNTER, web("WHO: preventing suicide (resources for media professionals)", "https://www.who.int/"), yt("Reuters", "Reuters")]))
S.append(step(6, "Digital, video and mobile journalism", "3 weeks",
    [("Core", ["Mobile journalism (MoJo) basics", "Shooting news video on a phone", "Piece to camera", "Writing for web and SEO for news",
               "Live blogs and breaking news updates", "Social media for reporters", "Podcasts and audio stories"]),
     ("Advanced", ["Short news videos for YouTube and Instagram", "Explainers", "Newsletters", "Audience analytics without chasing clicks", "Editing news video"])],
    tips(["Shoot 10 seconds of every scene: wide, medium, close.", "Write the web headline for search and the social post for people."],
         ["Clickbait headlines on news.", "Posting unverified updates during breaking news."],
         ["A one-minute vertical explainer on a budget story", "A live blog that stays accurate for hours"]),
    [GNI, KNIGHT, web("Google Search Central: news publishers", "https://developers.google.com/search/docs/appearance/google-news"), yt("Google News Initiative", "GoogleNewsInitiative")]))
S.append(step(7, "Data journalism and RTI", "2-3 weeks",
    [("Core", ["Percentages, percentage points and per capita", "Spreadsheets for reporters", "Finding government data", "Reading a budget or annual report",
               "Simple charts that don't mislead", "RTI: how a request works", "Checking a press release's numbers"]),
     ("Advanced", ["Cleaning messy data", "Comparing districts and states fairly", "Census and survey data", "Following up on RTI replies and appeals", "Data stories in regional languages"])],
    tips(["Always ask: compared with what? Per how many people?", "File RTIs with precise questions about records that exist."],
         ["Mixing up percent and percentage points.", "Charts with axes that exaggerate a small change."],
         ["An RTI reply that becomes a front-page story", "Turning a dense report into three clear numbers"]),
    [DATAJ, OGD, RTI, web("Census of India", "https://censusindia.gov.in/"), yt("freeCodeCamp.org", "freecodecamp")],
    milestone="Reporter, Data Reporter"))
S.append(step(8, "Beats, desk work and building a career", "2 weeks",
    [("Core", ["Choosing and learning a beat", "Desk work: sub-editing, headlines, page making", "Working with photographers and video teams", "Pitching stories to editors",
               "Freelancing and stringer work", "Building a body of clips", "Managing stress and deadlines"]),
     ("Advanced", ["Investigative projects", "TV anchoring and live reporting", "Covering elections", "Digital safety: passwords, devices, phishing", "Moving into editing or specialised beats"])],
    tips(["Pitch with a headline, two lines of why now, and who you will talk to.", "Learn one beat deeply; know its key documents and people."],
         ["Pitching vague topics instead of stories.", "Ignoring your own digital security."],
         ["A beat source network that gives you exclusives", "A freelance pitch accepted by a national outlet"]),
    [POYNTER, REUTERSI, KNIGHT, yt("BBC News Hindi", "BBCNewsHindi", "Hindi")],
    milestone="Reporter, Senior Reporter, Correspondent"))
S.append(projects_step("4-6 weeks", "Reporter (fresher)",
    "A project ticks only when you add its link and a published or live link.", "Published story link",
    [("Local news story with three sources", "Report a real story from your area (a road, a school, a market) with at least three on-record sources and documents, written in news style and published on a blog or student outlet."),
     ("Fact-check of a viral claim", "Pick a viral claim from social media, verify it step by step with primary sources and tools, and publish a short fact-check with your method."),
     ("Data story from public data", "Use government data (data.gov.in, budget documents or an RTI reply) to write a 700-word data story with one clear chart and a note on method."),
     ("Mobile video or audio report", "Shoot and edit a 2-minute mobile video or audio report on a local issue, with interviews, a piece to camera or narration, and captions.")],
    tips(["Publish your work; a link to a published story matters more than a draft.", "Show your notes and method for every project."],
         ["Anonymous sources with no reason given.", "Using others' photos or footage without permission."],
         ["A story that local officials respond to", "A fact-check other outlets cite"]),
    [GNI, DATAJ]))
S.append(interview_step("Tip -> Verify -> Report -> Write -> Edit -> Publish -> Follow up",
    ["Clips walkthrough", "Current affairs and general knowledge", "Writing test: news story from notes", "Editing and headline test", "Ethics scenarios", "Story pitch for their outlet"],
    tips(["Read the outlet's last week of coverage before the interview.", "Bring three story pitches that fit their audience."],
         ["Opinions on politics instead of reporting skills.", "Not knowing the day's top stories."],
         ["Pitching a story they haven't covered", "Spotting an error in a test story and fixing it"])))

LINE = "Find and tell news stories in print, TV or online: news sense, sources and interviews, news writing, verification, ethics and law as concepts, mobile and digital journalism, data and RTI, and beats and desk work. 10 steps, {topics} topics, practice questions in every step."
MOTTO = "Get it first, but first get it right."
LEVELS = [
    {"id": "fresher", "label": "Fresher", "who": "Any graduate (BJMC, Mass Comm, BA, B.Sc) curious about people and events", "time": "6-8 months"},
    {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already reports, writes or sub-edits for a newsroom or student outlet", "time": "3-4 months", "quick": ["s1", "s2"]},
    {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already a reporter or editor in print, TV or digital", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
]
TIP = "Tip for freshers: also apply for Trainee Reporter, Sub-Editor, Content Producer (news), Fact-Checker, Stringer and Copy Editor roles in English, Hindi and regional outlets. Published clips matter more than your degree."
FINISH = ["Spot news and pitch stories that matter", "Find sources and interview people fairly", "Write clear news reports with strong ledes",
          "Verify images, videos, claims and numbers", "Report ethically and know the legal limits as concepts", "Tell stories with mobile video, data and RTI"]

QS = {}
QS["s1"] = ("news", [
    Q("easy", "Which of these is the strongest local news story for a Visakhapatnam paper?", "A new bus route cuts commute time for 40,000 daily riders in the city", ["A celebrity in Mumbai posted a new photo on social media today", "A general essay on why public transport is important for every Indian city and its future", "A press release saying a company is happy with its quarter"], "Impact and proximity make it news for local readers."),
    Q("easy", "What does a wire agency like PTI mainly do?", "Supplies news reports to many newspapers, channels and sites", ["Prints a single daily newspaper for one city only", "Makes advertisements for news channels", "Decides which stories every newsroom in the country must publish on its front page each day"], "Wire agencies feed news to many outlets."),
    Q("easy", "What does a sub-editor do in a newsroom?", "Checks, trims and headlines reporters' copy", ["Goes out to report every story in person", "Sells advertising space", "Hires and pays all reporters in the newsroom"], "The desk polishes and fact-checks copy."),
    Q("medium", "What is a 'beat'?", "An area a reporter covers regularly, like courts or education", ["The time a story is due", "The rhythm of a news anchor's voice", "A type of short, punchy headline used only for sports and entertainment stories"], "Beats let reporters build expertise and sources."),
    Q("medium", "What is the difference between hard news and a feature?", "Hard news reports events fast; features explore people and issues in depth", ["Hard news is longer and features are shorter", "Features are only about films", "Hard news is the reporter's opinion on events, while features stick only to verified facts"], "Both are journalism with different aims."),
    Q("medium", "Public interest vs what interests the public: which story is clearly in the public interest?", "A report that a hospital is reusing single-use syringes", ["An actor's new haircut", "Gossip about which film stars and politicians attended a famous cricketer's wedding", "A viral video of a cat in a market"], "Public interest is about what people need to know."),
    Q("easy", "Why read more than one newspaper, including a Hindi or regional one?", "To see different angles, sources and local stories", ["To copy their stories", "Because one paper is never accurate", "To count how many ads each one carries every day and judge which paper is more popular"], "Comparing coverage sharpens news sense."),
    Q("medium", "A WhatsApp group says a bridge has collapsed in your city. What should you do first?", "Confirm with officials, emergency services or by going there", ["Publish at once with 'reports say'", "Share the forward on the outlet's social pages", "Wait for a national TV channel to report it, then copy their details and add 'as reported'"], "Unverified forwards are tips, not news."),
    Q("hard", "Why does trust in a news outlet matter for its business, not just its reputation?", "Readers and subscribers stay with, and pay for, outlets they trust", ["Trust has no link to money in journalism", "Advertisers usually prefer outlets that readers distrust, because those outlets are cheaper", "Trust matters only for TV, not digital"], "Credibility keeps the audience that funds the newsroom."),
    Q("hard", "Your editor asks for a story on a new state policy. Which angle best shows local relevance for a Nagpur edition?", "How many families in Nagpur district it affects and how", ["The full history of policy-making in India", "What foreign media think about the state", "A neat summary of the state government's press release on the policy, with its key lines quoted"], "Local readers want to know what changes for them."),
])
QS["s2"] = ("sources", [
    Q("easy", "What does 'on the record' mean?", "You can quote the person by name", ["The interview is being recorded on video", "The source is a government official", "You can only use the information later"], "Agree the terms before the interview."),
    Q("easy", "Which question is open and likely to get a useful answer?", "What happened when the water supply stopped?", ["Did the water supply stop?", "Was it bad?", "Do you agree that the officials were careless and should be suspended at once?"], "Open questions let people tell their story."),
    Q("medium", "A source agrees to talk 'on background'. What does that usually mean?", "You can use the information but not name them; agree how to describe them", ["You can name them but not quote them", "You can't use anything they say", "You must publish their photo and job title instead of a name, so readers know they are real"], "Terms like background differ by newsroom; agree them clearly."),
    Q("medium", "A local leader makes a serious claim about corruption. What is the minimum you should do before reporting it?", "Seek documents or other sources and ask the accused for a response", ["Report it as fact, because a public leader is responsible for what he says on record anyway", "Report it only on social media", "Ask your friends if it sounds true"], "Serious claims need corroboration and right of reply."),
    Q("easy", "Why record interviews (with permission) as well as taking notes?", "To check exact quotes later", ["To post the full audio online every time", "Because notes are not allowed", "To sell the recording to other outlets"], "Accurate quotes protect you and the source."),
    Q("medium", "At a press conference, what is the best way to get a story others miss?", "Ask a sharp follow-up based on your own research", ["Copy the press release word for word", "Leave before questions start", "Ask a long question that is mostly your own opinion"], "Preparation makes your questions count."),
    Q("hard", "You interview a mother whose son died in a road accident. Which approach is right?", "Introduce yourself, explain the story, let her decide and go at her pace", ["Push for an emotional quote quickly before other reporters", "Record without telling her to get a natural reaction", "Ask how she feels again and again until she cries on camera"], "Trauma-aware interviewing respects people's dignity and choice."),
    Q("medium", "Why ask a source 'how do you know that?'", "To learn whether they saw it, were told, or are guessing", ["To make them feel uncomfortable", "Because it is a legal requirement", "To fill time in the interview"], "It tells you how much weight a claim can carry."),
    Q("easy", "What is the safest way to keep a confidential source's identity protected?", "Share their name only with your editor as agreed, and secure your notes and devices", ["Mention their job, office and street in the story, so readers believe the source really exists", "Save their name in a shared public document", "Tell other reporters so someone else knows"], "Small details can identify a source; protect them carefully."),
    Q("hard", "You are covering a protest that turns tense. What should come first?", "Your safety and staying in contact with your desk", ["Getting closer to the clash for better video, since the best footage comes from the front line", "Arguing with police to get access", "Taking sides to get better quotes"], "No story is worth serious harm; plan exits and check in."),
])
QS["s3"] = ("newswrite", [
    Q("easy", "In a news report, what does the inverted pyramid mean?", "The most important facts come first, details follow", ["The story builds slowly to a surprise end", "The headline is placed at the bottom", "Paragraphs start short and get longer as the story goes on, ending with the main news"], "Readers and editors can cut from the bottom."),
    Q("easy", "Which is the best news lede?", "Heavy rain flooded 30 streets in Hyderabad's old city on Monday, stranding hundreds.", ["It was a rainy Monday, and the clouds were dark.", "Rain is a natural phenomenon that has existed for millions of years, and Monday was no different in the city.", "Many people have different views about rain in Hyderabad."], "It answers what, where, when and impact at once."),
    Q("easy", "Which attribution word is the most neutral in a news report?", "said", ["admitted", "claimed", "confessed"], "'Said' doesn't suggest guilt or doubt."),
    Q("medium", "When should you use a direct quote?", "When the exact words add emotion, authority or something only that person can say", ["For every fact, to be safe", "Never; always paraphrase", "Only for government officials and police, since ordinary people's words can't be checked properly"], "Quotes should earn their place."),
    Q("medium", "Which sentence breaks news-writing style?", "The shocking and shameful decision angered everyone in the city.", ["The council voted 7-3 on Tuesday to raise property tax by 5% from April next year.", "Shopkeepers said they would protest on Friday.", "The mayor said the money would fund new drains."], "Judgement words like 'shocking' and 'shameful' are opinion."),
    Q("medium", "What is a house style?", "An outlet's own rules for spelling, numbers, names and titles", ["The design of the newsroom office", "The editor's personal opinions", "The order in which stories, photos and ads are placed on the front page every day"], "House style keeps copy consistent."),
    Q("easy", "You misspelled a minister's name in a published story. What should you do?", "Correct it and add a note saying what was fixed", ["Quietly change it and hope nobody saw", "Leave it; small errors don't matter", "Delete the whole story without a note, so the wrong spelling stops spreading online"], "Open corrections maintain trust."),
    Q("hard", "You must cut a 600-word court story to 300 words for print. Which part should go first?", "Background details at the end that the reader doesn't need to understand the ruling", ["The ruling itself in the first paragraph", "The names of the judges and parties", "The response quote from the side that lost, since readers mainly care about the ruling itself"], "Cut from the bottom, keep the news and fairness."),
    Q("medium", "What is a standfirst?", "A short line under the headline that adds context", ["The last sentence of a story", "A reporter's byline", "A photo caption"], "It pulls readers into the story."),
    Q("hard", "A Hindi edition wants your English story. The editor asks you to rewrite rather than translate. Why?", "Hindi readers need natural phrasing, local terms and sometimes different context", ["Translation is banned in newsrooms", "Hindi stories must always be about twice as long as English ones, so a direct translation won't fit", "English facts are not valid in Hindi papers"], "Good regional copy is written for its readers, not translated word for word."),
])
QS["s4"] = ("verify", [
    Q("easy", "What is a primary source?", "Someone or something with direct knowledge, like an eyewitness or an official document", ["A TV channel reporting what officials told other reporters at a press conference earlier", "A viral tweet with many shares", "A blog summarising other blogs"], "Go as close to the origin as you can."),
    Q("easy", "What can a reverse image search help you find?", "Earlier copies of an image online, which can show it is old or from elsewhere", ["The phone number and home address of the person who first uploaded the photo", "Whether the photo has been liked", "The exact camera settings used"], "Old images often go viral as 'new'."),
    Q("medium", "A video claims to show a fire in Kolkata today. What clue best helps check the place?", "Signs, shop names, landmarks and language visible in the frame", ["The number of views it has", "How angry the comments are", "The music added to the video"], "Visual clues can confirm or disprove a location."),
    Q("medium", "A post says 'crime rose 200% in the city'. What should you check first?", "The original data source, the time period and the actual numbers behind the percent", ["How many times it was shared", "Whether the account that posted it has a blue tick and a large number of followers", "Whether the post was in English"], "A percent without its base and source can mislead."),
    Q("easy", "Is a screenshot of a news headline proof that the outlet published it?", "No; check the outlet's site or archives for the original", ["Yes, screenshots can't be faked", "Yes, if it has a logo", "Yes, if a friend sent it"], "Screenshots are easy to fake."),
    Q("medium", "Which is a common sign that a video may be a deepfake?", "Odd lip-sync, blurry edges around the face or unnatural blinking", ["The video is in Hindi", "The video is longer than a minute and has been shared across many WhatsApp groups", "The video has subtitles"], "Look for visual glitches and confirm with the original source."),
    Q("hard", "You debunk a false viral claim. How should you write the headline?", "Lead with the fact, not the false claim, so you don't spread it further", ["Repeat the false claim in big letters first", "Use the false claim as the headline with a question mark, so readers decide for themselves", "Avoid any headline and post only the image"], "Repeating falsehoods can reinforce them."),
    Q("medium", "Why find the earliest upload of a viral image?", "It often shows the real date, place and who took it", ["The earliest copy always has the most likes and shares, so it shows how far the claim spread", "Later copies are illegal", "It gives you the uploader's password"], "The origin tells the real story."),
    Q("easy", "A claim in Telugu is going viral. You don't read Telugu well. What should you do?", "Work with a native-speaker colleague to translate and check it", ["Use the first auto-translation from an online tool and publish, since speed matters most", "Ignore it because it isn't in English", "Guess the meaning from the photos"], "Language skills matter in verification."),
    Q("hard", "A government press release says '100% of villages electrified'. Field reports show some homes without power. How should you report it?", "Explain what the official definition counts and what you found on the ground", ["Call the release a lie in the headline, because your field reports clearly prove it false", "Report only the release", "Ignore both and report nothing"], "Definitions behind official claims matter; report both fairly."),
])
QS["s5"] = ("ethics", [
    Q("easy", "Before publishing an allegation against a person, what should you do?", "Give them a fair chance to respond", ["Only ask the person's rivals", "Check only police records", "Publish first and add their side later if they call the newsroom to complain"], "The right of reply is a basic fairness norm."),
    Q("easy", "A company sends you an expensive phone as a 'gift' before you review its product. What is the ethical choice?", "Decline or follow your outlet's policy and disclose it", ["Keep it and write a fair review anyway, since a gift doesn't change what you think", "Keep it quietly", "Sell it and keep the money"], "Gifts create a conflict of interest."),
    Q("medium", "Why shouldn't you reveal the identity of a survivor of sexual assault?", "It can cause serious harm, and Indian law and press norms protect their identity", ["Because readers aren't interested", "Only because survivors' names make stories too long and editors prefer short copy", "Because survivors are always minors"], "Protecting identity is both an ethical and a legal duty."),
    Q("medium", "What is defamation, as a concept?", "Publishing false statements that harm someone's reputation", ["Publishing any criticism at all of a public figure, even when it is true and fair", "Reporting true facts from court records", "Writing an opinion column"], "Truth, fairness and public interest matter; ask the legal desk on real cases."),
    Q("medium", "What is 'paid news'?", "Content presented as news when someone paid for it", ["News on a paid subscription website that readers must pay for before they can read it", "Salaries paid to reporters", "Ads clearly marked as ads"], "Disguised paid content betrays readers."),
    Q("easy", "Your cousin owns a company you are asked to report on. What should you do?", "Tell your editor and step away from the story", ["Report it anyway, but be extra strict with the company so nobody can say you were biased", "Write only good things", "Ask your cousin to edit it"], "Declare conflicts of interest."),
    Q("hard", "Communal tension follows a clash in a town. What is responsible reporting?", "Report verified facts and avoid inflammatory details, rumours and unverified identities", ["Name the communities involved in the headline, so readers immediately understand what happened", "Share unverified videos to show it fast", "Quote only the angriest people"], "Careless reporting can worsen violence."),
    Q("medium", "Why do guidelines advise against describing suicide methods in news?", "Detailed reporting can lead to copycat harm in vulnerable people", ["It makes stories too long", "Readers find it boring", "Police don't allow any suicide stories to be published until their investigation is fully closed"], "Responsible reporting includes help resources, not methods."),
    Q("easy", "When is it reasonable to intrude on someone's privacy in a story?", "When there is a clear public interest that outweighs the intrusion", ["Whenever it gets more clicks", "Whenever the person is famous", "Whenever a rival outlet has already done it, since the information is then public anyway"], "Public interest is the test, not curiosity."),
    Q("hard", "Can you freely republish a rival outlet's exclusive photo because it is 'news'?", "No; you usually need permission or a licence, even for news photos", ["Yes, news photos have no copyright", "Yes, if you add your watermark", "Yes, as long as you credit the rival outlet clearly and it is less than a day old"], "News reporting doesn't remove copyright; ask about fair dealing with your desk."),
])
QS["s6"] = ("mojo", [
    Q("easy", "What is MoJo?", "Mobile journalism: reporting, shooting and editing with a smartphone", ["A news channel's mascot", "A wire agency in Mumbai", "A type of printed newspaper insert with short news for mobile readers"], "Phones let one reporter produce video fast."),
    Q("easy", "What is a piece to camera?", "A reporter speaking directly to the camera at the scene", ["A camera's battery", "A still photo for print", "A caption under a video"], "It shows you are there and explains the story."),
    Q("medium", "Why shoot wide, medium and close shots of each scene?", "So the editor can build a clear sequence", ["To fill the phone's memory", "Because broadcast rules in India require exactly three shots for every scene", "To make the video longer"], "Variety of shots makes editing possible."),
    Q("medium", "How should a news web headline differ from a print headline?", "It should include the clear terms people search for", ["It should hide the main fact", "It should leave out all names", "It should always be a clever pun or wordplay, so it stands out on social feeds"], "Online, clarity helps people find the story."),
    Q("easy", "During breaking news on a live blog, what should each update include?", "Only verified information, with time and source", ["Every rumour you hear", "Your personal opinion", "The highest casualty number you have heard so far, updated as rumours come in"], "Speed must not beat accuracy."),
    Q("medium", "A one-minute vertical explainer on the Union Budget should focus on...", "Two or three changes that affect ordinary people, with clear numbers on screen", ["Every line item in the budget", "Only the finance minister's outfit", "The full history of Union Budgets since 1947 and how this one compares with each"], "Short formats need tight focus."),
    Q("hard", "Your story's page views are low, but readers spend six minutes on it. What does this suggest?", "The story is valuable to those who read it; packaging or distribution may need work", ["The story failed with readers and should be deleted or rewritten from scratch", "Readers left immediately", "Time on page doesn't matter"], "Engagement and reach are different measures."),
    Q("medium", "Why add captions to short news videos?", "Many people watch on mute in public", ["Captions replace reporting", "Captions are only for TV", "They hide errors in audio"], "Captions keep silent viewers informed."),
    Q("easy", "Which social post is right for a reporter's professional account?", "A link to your verified story with a clear summary", ["A rumour you heard but haven't checked", "An insult aimed at a politician", "A strong personal opinion about a politician, since your account is your own space"], "Your posts reflect on your outlet's credibility."),
    Q("hard", "You record a podcast interview in a noisy office. Which fix matters most?", "Move to a quiet room and keep the mic close to the speaker", ["Add music to hide the hum", "Record from across the room", "Raise the volume in editing and add a noise filter, since that removes office noise well"], "Fix sound at the source; editing can't rescue it fully."),
])
QS["s7"] = ("data", [
    Q("easy", "Reported thefts in a district rose from 1,250 to 1,400. What is the percentage increase?", "12%", ["15%", "10.7%", "150%"], "(1,400 - 1,250) / 1,250 = 0.12 = 12%.", chk="pct(F(1400 - 1250, 1250))"),
    Q("medium", "Voter turnout went from 60% to 66%. Which description is correct?", "A rise of 6 percentage points, which is a 10% increase", ["A rise of 6%, which is 6 percentage points", "A rise of 10 percentage points", "A rise of 66%"], "66 - 60 = 6 points; 6 / 60 = 10%.", chk="'A rise of ' + str(66 - 60) + ' percentage points, which is a ' + pct(F(66 - 60, 60)) + ' increase'"),
    Q("medium", "District A has 300 cases and 20 lakh people; District B has 200 cases and 8 lakh people. Which has the higher rate per lakh?", "District B (25 per lakh)", ["District A (15 per lakh)", "District A (30 per lakh)", "Both are the same"], "300/20 = 15; 200/8 = 25 per lakh.", chk="'District B (' + str(F(200, 8)) + ' per lakh)' if F(200, 8) > F(300, 20) else 'A'"),
    Q("easy", "What is RTI used for by reporters?", "Asking public authorities for information and records they hold", ["Getting police to arrest someone", "Reading private company emails", "Getting a press card and accreditation from the government for covering official events"], "RTI requests apply to public authorities."),
    Q("easy", "Where can you find official open datasets from Indian government bodies?", "The Open Government Data Platform (data.gov.in)", ["A random WhatsApp group", "A political party's official social media page, which posts government numbers every day", "An anonymous blog"], "Use official sources for official data."),
    Q("medium", "A chart's y-axis starts at 98 instead of 0, making a rise from 98 to 100 look huge. What is the problem?", "It exaggerates a small change and can mislead readers", ["Nothing; charts can start anywhere without context", "It makes the chart too small", "It hides the title"], "Axis choices should not distort the size of change."),
    Q("medium", "Which RTI question is most likely to get a useful reply?", "Copies of the tender documents for the Ward 12 drain work awarded in 2025", ["Why is the government so bad at drains?", "Tell me everything about drains", "What do you think about the drain contractor, and why was the work so poor?"], "Ask for specific records, not opinions."),
    Q("easy", "A press release says '50% more students enrolled'. What should you ask first?", "50% more than what, and over what period?", ["Which agency designed and wrote the press release for the department?", "Is the press release in colour?", "How many pages long is it?"], "A percentage needs a base and time frame."),
    Q("hard", "State X spent ₹600 crore on schools and State Y ₹900 crore. Y has three times X's students. Who spent more per student?", "State X", ["State Y", "Both spent the same", "It can't be compared"], "Y spent 1.5x the money for 3x the students, so less per student.", chk="'State X' if F(600, 1) > F(900, 3) else 'State Y'"),
    Q("hard", "An RTI reply comes back incomplete after the time limit. What is a reasonable next step?", "Use the appeal process described in the RTI framework and keep records of dates", ["Publish that the officer is corrupt", "Give up on the story", "File the same request 20 times on the same day, so the office can't ignore it again"], "Appeals exist for incomplete or late replies."),
])
QS["s8"] = ("beat", [
    Q("easy", "What is the best way to pitch a story to an editor?", "A headline, why it matters now, and who you will talk to", ["A long email about your passion for journalism", "Just the topic in one word", "A finished 3,000-word story sent without asking first, so the editor can see your full effort"], "Short, specific pitches get answers."),
    Q("easy", "What is a stringer?", "A part-time reporter paid per story, often in a smaller town", ["The newsroom's chief editor", "A press photographer's tripod", "A TV studio's lighting technician who sets up equipment before live broadcasts"], "Stringers bring local news to outlets."),
    Q("medium", "You are new on the education beat. What should you learn first?", "The key bodies, documents, calendar and people of the beat", ["Every celebrity's school", "Only exam results days", "The full history of education in India and Europe since independence"], "Knowing the beat's structure helps you spot stories."),
    Q("medium", "What does page making on a newspaper desk involve?", "Placing stories, photos and headlines to fit the page layout", ["Selling ad space to local shops", "Printing the paper by hand", "Writing every story on the page yourself so it all fits"], "Desks shape what readers see."),
    Q("easy", "A phishing email pretends to be from your editor, asking for your password. What should you do?", "Don't click; confirm with the editor another way and report it", ["Reply with the password quickly", "Forward it to all colleagues", "Click the link to check if it's real, then change your password only if something looks wrong"], "Reporters are targets; protect accounts."),
    Q("medium", "During live TV reporting, you don't know the answer to the anchor's question. What is best?", "Say what is confirmed and that you are checking the rest", ["Change the subject to the weather", "Pretend the line has dropped", "Guess an answer that sounds likely, so you sound confident and the broadcast keeps flowing"], "Honesty on air protects credibility."),
    Q("hard", "You cover elections in a district. Which story idea is strongest?", "How promises made five years ago in the district were or weren't kept, with records", ["Which candidate wore the best outfit", "A rewrite of party press releases", "Social media fights between supporters of the main candidates, with the most viral posts"], "Accountability reporting serves voters."),
    Q("medium", "What should your collection of published clips show an editor?", "Your best few stories with range and solid reporting", ["Only stories that went viral on social media", "Only stories you didn't write", "Every single thing you ever wrote, so they can see how much you have produced"], "Quality and range matter."),
    Q("easy", "Why use 2-step verification on your work email and social accounts?", "It makes your accounts harder to hack", ["It increases story views", "It is needed for a press card", "It speeds up your phone"], "Account security protects you and sources."),
    Q("hard", "You have worked 14-hour days covering floods for a week and feel numb. What is the professional step?", "Tell your editor, take rest and use support available; trauma affects reporters too", ["Keep working without telling anyone", "Quit journalism immediately", "Hide it and keep going, so the editor doesn't move you off the biggest story of the year"], "Looking after your mental health is part of sustainable reporting."),
])
QS["s9"] = ("newsproj", [
    Q("easy", "What makes a local news project strongest?", "Several on-record sources, documents and clear news writing", ["One friend's opinion", "A rewrite of a press release", "A long, well-written essay about your own views on the issue and who is to blame"], "Reporting depth shows skill."),
    Q("medium", "How should you present your fact-check project?", "Show the claim, each step of verification and the evidence", ["Only the verdict word", "A screenshot of the viral post", "Your opinion about the people and groups sharing it, and why they are spreading it"], "Method makes a fact-check credible."),
    Q("medium", "Your data story uses an RTI reply. What should the method note include?", "What you asked, when, what came back and how you analysed it", ["Nothing; data speaks for itself", "Only the chart", "The names of officers who delayed the reply, so readers can see who was responsible"], "Transparency about method builds trust."),
    Q("easy", "Can you use a photo from a friend's Instagram in your published story?", "Only with their permission and a credit", ["Yes, anything public is free", "Yes, if you crop it", "Yes, if you add a filter"], "Public does not mean free to use."),
    Q("hard", "An editor asks, 'What story would you do for us in your first week?' What is the best answer?", "A specific, local pitch with sources and why it fits their readers", ["Anything you assign me", "A big national investigation into corruption, which you'd plan once you join the team", "An opinion column on politics"], "Specific pitches show news sense and readiness."),
])

TASKS = {
    "s1": ["Read one English and one regional paper for a week and write a short note each day comparing how they covered one story.",
           "List 10 local story ideas from your area with one line each on why readers would care."],
    "s2": ["Interview one local official or shopkeeper on record and write down five open and five follow-up questions beforehand.",
           "Attend a public event or press conference and write the story within two hours."],
    "s3": ["Write five ledes of under 40 words each from five different news events this week.",
           "Take a 600-word news story and cut it to 300 words, keeping all key facts and attribution."],
    "s4": ["Verify three viral images or videos using reverse image search and visual clues; note each step.",
           "Fact-check one numerical claim from a speech or press release against the original data."],
    "s5": ["Read the Press Council of India norms and write one-line summaries of ten of them.",
           "Take two real past news stories and list every ethical choice the reporter made (names withheld, reply sought, and so on)."],
    "s6": ["Shoot and edit a 90-second mobile news video with wide, medium and close shots and captions.",
           "Write a web headline and a social post for the same story and explain the difference."],
    "s7": ["Download one dataset from data.gov.in and write three accurate sentences with percentages and per-capita figures.",
           "Draft an RTI application with three precise questions about records for a local issue (no need to file)."],
    "s8": ["Write three story pitches for an outlet you'd like to work for, each with a headline, why now and sources.",
           "Map your chosen beat: 10 key bodies, 10 key documents and the yearly calendar of events."],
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
