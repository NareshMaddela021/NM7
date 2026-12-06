#!/usr/bin/env python3
"""Copywriter: writes the roadmap and quiz JSON.

python3 scripts/paths/copywriter.py            write both files
python3 scripts/paths/copywriter.py --verify   also re-check every number question with Python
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

ROLE = "copywriter"
TITLE = "Copywriter"

ASCI = web("ASCI: advertising code and guidelines", "https://www.ascionline.in/")
HUBSPOT = web("HubSpot Academy (free courses)", "https://academy.hubspot.com/")
SKILLSHOP = web("Google Skillshop (free Google Ads training)", "https://skillshop.withgoogle.com/")
BLUEPRINT = web("Meta Blueprint (free ads courses)", "https://www.facebook.com/business/learn")
NNG = web("Nielsen Norman Group articles (UX writing)", "https://www.nngroup.com/articles/")
MAILCHIMP = web("Mailchimp content style guide", "https://styleguide.mailchimp.com/")
AFAQS = web("afaqs! (Indian advertising news)", "https://www.afaqs.com/")
OWL = web("Purdue Online Writing Lab (free)", "https://owl.purdue.edu/")

S = []
S.append(step(1, "Copywriting foundations", "3 weeks",
    [("Core", ["What a copywriter does in an agency and in-house", "Copy vs content: the difference", "Know the reader: one person, one problem", "Features, benefits and the 'so what?' test",
               "Plain, specific words", "Reading copy aloud", "Building a daily writing habit"]),
     ("Advanced", ["Persuasion principles: proof, scarcity, reciprocity", "Emotional vs rational appeals", "Long copy vs short copy", "Studying classic and Indian ads", "Keeping a swipe file"])],
    tips(["Rewrite one ad you see every day and say why your version is better.", "Ask 'so what?' after every feature until you reach a real benefit."],
         ["Clever wordplay that hides the message.", "Writing about the brand instead of the reader."],
         ["A single line that sells a boring product", "Turning a spec sheet into three benefit lines"]),
    [OWL, HUBSPOT, AFAQS, yt("Alex Cattoni", "AlexCattoni"), yt("The Futur", "thefutur")],
    note="Copywriters write the words that make people act: ads, taglines, websites, emails and scripts. In India they work in ad agencies, digital agencies, D2C brands, fintech and edtech."))
S.append(step(2, "Headlines, taglines and big ideas", "2-3 weeks",
    [("Core", ["Headline types: news, how-to, question, benefit", "Writing 20 headlines to find one", "Taglines and brand lines", "Finding the insight behind an idea",
               "From brief to big idea", "Art director and copywriter teams", "Scripts for 30-second video ads"]),
     ("Advanced", ["Campaign thinking across media", "Topical and moment marketing", "Humour without offence", "Presenting ideas with a rationale", "Radio and audio scripts"])],
    tips(["Separate idea time from judging time: write 20, then pick.", "Write the insight in one sentence before writing any line."],
         ["Puns that need explaining.", "Topical posts on tragedies or sensitive news."],
         ["A tagline that still works in Hindi and Tamil", "A topical post out within an hour of the news"]),
    [AFAQS, web("exchange4media (Indian media and ad news)", "https://www.exchange4media.com/"), yt("The Futur", "thefutur"), yt("Alex Cattoni", "AlexCattoni")],
    milestone="Copywriter Intern, Trainee Copywriter"))
S.append(step(3, "Research, briefs and customer insight", "2 weeks",
    [("Core", ["Reading a creative brief", "Questions to ask the client or servicing team", "Voice of customer: reviews, comments, calls", "Competitor ad audit",
               "Personas without stereotypes", "Single-minded proposition", "Proof points and claims"]),
     ("Advanced", ["Customer interviews", "Jobs to be done", "Writing your own brief", "Mapping the buyer journey", "Reading research reports and surveys"])],
    tips(["Read 100 customer reviews; steal their words, not their names.", "If the brief has five messages, ask which one matters most."],
         ["Writing before you understand the product.", "Using a claim with no proof behind it."],
         ["Finding the line a customer wrote in a review that beats yours", "A brief with one clear proposition"]),
    [HUBSPOT, web("Google Trends", "https://trends.google.com/"), web("Think with Google", "https://www.thinkwithgoogle.com/"), yt("Alex Cattoni", "AlexCattoni")]))
S.append(step(4, "Digital ad copy", "2-3 weeks",
    [("Core", ["Search ad copy and character limits", "Social ad copy: hook, body, call to action", "Display and banner copy", "Matching copy to audience and stage",
               "Calls to action that are specific", "A/B testing ad copy", "Reading CTR and conversion rate"]),
     ("Advanced", ["Writing for performance marketing teams", "Creative fatigue and refresh", "Regional language ads", "Video ad scripts for Reels and YouTube", "Ad policies of platforms"])],
    tips(["Write each ad in three angles (pain, gain, proof) and let the test decide.", "Learn the basics of the ad platform so your copy fits its formats."],
         ["Changing five things at once in an A/B test.", "Promises the landing page doesn't keep."],
         ["A 30-character headline that beats the long version", "Refreshing tired ads without losing their winning idea"]),
    [SKILLSHOP, BLUEPRINT, web("Google Ads Help: responsive search ads", "https://support.google.com/google-ads/"), yt("Google Ads", "googleads")],
    milestone="Copywriter, Digital Copywriter"))
S.append(step(5, "Website, landing page and UX copy", "2-3 weeks",
    [("Core", ["Home page copy structure", "Landing pages: one page, one goal", "Value proposition above the fold", "Objections and FAQs",
               "Social proof: reviews, numbers, logos", "Microcopy: buttons, forms, errors", "Writing for mobile first"]),
     ("Advanced", ["Conversion rate basics", "Product pages for e-commerce", "Pricing page copy", "UX writing for apps", "Accessibility and plain language"])],
    tips(["Write the headline, subhead and button first; the rest supports them.", "Read every button out of context: does it say what happens next?"],
         ["Buttons that say 'Submit' or 'Click here'.", "Hiding the price or key terms."],
         ["An error message that tells the user exactly what to do", "A landing page that answers every objection before the form"]),
    [NNG, web("Google Material Design: writing", "https://m3.material.io/"), MAILCHIMP, yt("NNgroup", "NNgroup")]))
S.append(step(6, "Email, WhatsApp and CRM copy", "2 weeks",
    [("Core", ["Subject lines and preview text", "Welcome and onboarding emails", "Promotional vs transactional messages", "WhatsApp Business messages and templates",
               "SMS copy and short limits", "Push notification copy", "Personalisation that feels human"]),
     ("Advanced", ["Lifecycle journeys: abandoned cart, win-back", "Consent and opt-out", "Open, click and unsubscribe rates", "Writing in Hindi and regional scripts for CRM", "Frequency and fatigue"])],
    tips(["Write the subject line and the first line together; they work as a pair.", "Every CRM message should have one job."],
         ["Messaging people who never opted in.", "Fake urgency like 'last chance' every week."],
         ["A cart reminder that feels helpful, not pushy", "A push notification under 50 characters that people tap"]),
    [MAILCHIMP, HUBSPOT, web("WhatsApp Business help", "https://faq.whatsapp.com/"), yt("HubSpot", "HubSpot")]))
S.append(step(7, "Brand voice, transcreation and ethics", "2 weeks",
    [("Core", ["Brand voice and tone guides", "Writing in more than one voice", "Transcreation for Hindi and regional audiences", "Hinglish: when it works",
               "Honest claims and ASCI basics", "Copyright and trademarks as concepts", "Inclusive, respectful language"]),
     ("Advanced", ["Comparative advertising care", "Claims in health, finance and education ads", "Disclaimers that people can read", "Influencer and endorsement disclosures", "Working with legal review"])],
    tips(["Transcreate the idea, not the words: ask what a local would say.", "Keep a list of claims and the proof for each."],
         ["Literal translations of English puns.", "Stereotypes about regions, gender or caste in ads."],
         ["A festive campaign line that works in Telugu and Bengali", "A disclaimer that is short and still clear"]),
    [ASCI, web("Copyright Office, Government of India", "https://copyright.gov.in/"), MAILCHIMP, yt("The Futur", "thefutur")]))
S.append(step(8, "Agency life, freelancing and AI tools", "2 weeks",
    [("Core", ["How an ad agency works: servicing, creative, strategy", "Presenting copy with a rationale", "Taking feedback without losing the idea", "Rounds, versions and file naming",
               "Using AI for options, not final copy", "Freelance rates: per project and retainer", "Building a portfolio site"]),
     ("Advanced", ["Pitches and new business", "Working with designers and video teams", "Scope, contracts and payment terms", "Measuring the impact of your copy", "Growing into senior copywriter or creative lead"])],
    tips(["Present 3 routes with one line each on why it works.", "Use AI to widen options, then edit hard and check every claim."],
         ["Unlimited free revisions.", "Passing off AI copy as fully your own when the client asked."],
         ["Saving a good idea through three rounds of feedback", "A retainer client who comes back every festive season"]),
    [HUBSPOT, AFAQS, web("Canva Design School", "https://www.canva.com/designschool/"), yt("The Futur", "thefutur"), yt("Ankur Warikoo", "warikoo", "Hindi")],
    milestone="Copywriter, Senior Copywriter, Freelance Copywriter"))
S.append(projects_step("3-4 weeks", "Copywriter (fresher)",
    "A project ticks only when you add its link and a published or live link.", "Portfolio or live link",
    [("Spec ad campaign", "Pick a real kind of Indian product (a UPI app, a tea brand, a coaching institute), write the insight, a tagline, 3 print or social ads and a 30-second script; label it clearly as spec work."),
     ("Landing page rewrite", "Rewrite a weak landing page of a made-up or local business with a before and after, and a note on every change and why."),
     ("Email and WhatsApp journey", "Write a 4-email welcome series, 2 WhatsApp messages and 3 push notifications for a made-up D2C brand, with subject lines and goals for each."),
     ("Regional transcreation", "Take one English campaign you wrote and transcreate it for Hindi or another Indian language audience, explaining what changed and why.")],
    tips(["Label spec work as spec; never imply a brand hired you.", "Show your thinking: insight, routes, rationale."],
         ["Projects with unproven claims.", "Real brand logos used as if they were your clients."],
         ["A spec campaign with a clear, single insight", "A transcreation that a native speaker says sounds natural"]),
    [AFAQS, HUBSPOT]))
S.append(interview_step("Brief -> Insight -> Proposition -> Routes -> Lines -> Edit -> Rationale",
    ["Portfolio walkthrough", "Copy test: headlines and taglines", "Rewrite task", "Brief-to-idea task", "Language and grammar check", "Brand and ethics questions"],
    tips(["For each piece, explain the insight in one sentence.", "In a copy test, write many options first and polish the best three."],
         ["Showing work you can't explain.", "One option only when they asked for routes."],
         ["Rewriting their own homepage headline on the spot", "Giving the same idea in English and Hindi"])))

LINE = "Write words for ads, websites and brands that make people act: foundations, headlines and big ideas, research and briefs, digital ads, landing pages, email and WhatsApp, brand voice and transcreation, and agency life. 10 steps, {topics} topics, practice questions in every step."
MOTTO = "Find the insight, say it simply, and make the reader want to act."
LEVELS = [
    {"id": "fresher", "label": "Fresher", "who": "Any graduate (BA English, Mass Comm, BBA, B.Com, B.Tech) who loves words and ideas", "time": "5-6 months"},
    {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already writes social posts, content or ads", "time": "2-3 months", "quick": ["s1", "s2"]},
    {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already writes copy in an agency or brand team", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
]
TIP = "Tip for freshers: also apply for Trainee Copywriter, Creative Intern, Social Media Copywriter, Content Writer and Digital Copywriter roles at agencies and D2C brands. A portfolio of strong spec work matters more than your degree."
FINISH = ["Turn features into benefits a reader cares about", "Write headlines, taglines and ad ideas from a brief", "Write search, social and video ad copy and test it",
          "Write landing pages, UX copy, emails and WhatsApp messages", "Adapt copy for Hindi and regional audiences", "Present work, take feedback and keep claims honest"]

QS = {}
QS["s1"] = ("copybasics", [
    Q("easy", "What is the main difference between copy and content?", "Copy aims to get a specific action; content mainly informs or engages", ["Copy is always short; content is always long", "Copy is written only for print and outdoor ads, while content is written only for websites", "There is no real difference; agencies use the words interchangeably"], "Copy is judged by the action it drives."),
    Q("easy", "A water purifier has '7-stage RO filtration'. Which line turns this into a benefit?", "Safe, sweet water for your family from every glass", ["Features 7-stage RO filtration technology", "Seven stages of filtration inside one machine", "Made with advanced multi-stage RO filtration parts imported for better performance"], "A benefit says what the reader gets."),
    Q("medium", "What does the 'so what?' test do?", "Pushes a feature until it becomes a benefit the reader cares about", ["Checks that the grammar is right", "Removes every adjective from a line", "Counts how many times the brand name appears in the copy and flags lines without it"], "Ask 'so what?' until the answer matters to the customer."),
    Q("easy", "Who should you picture when you write a piece of copy?", "One specific reader with one problem", ["Everyone in India at once", "The client's managing director", "Other copywriters who will judge the work at award shows"], "Writing to one person makes copy feel personal."),
    Q("medium", "Which line is the most specific?", "Get your loan decision in 10 minutes", ["Fast and easy loans for everyone", "The best loan experience in India", "Loans made simple, quick and hassle-free for all your needs"], "Specific numbers are believable and clear."),
    Q("medium", "Which persuasion principle does 'Join 2 lakh teachers who use our app' use?", "Social proof", ["Scarcity", "Reciprocity", "Authority from a single famous expert"], "Showing that many others use it builds trust."),
    Q("easy", "Why read your copy aloud?", "You hear clunky rhythm and awkward words you miss on screen", ["Clients ask you to record it", "It makes copy longer", "It is the only way to count words"], "The ear catches what the eye skips."),
    Q("medium", "When is long copy usually the better choice?", "For a costly or complex decision where the reader needs more to decide", ["Never; people on phones don't read long copy anymore, so short always wins in every case", "Whenever the client pays per word", "For every outdoor hoarding on a highway"], "Length should match how much the reader needs to know."),
    Q("hard", "A tea brand ad says: 'Chai that's chai-mazing!'. What is the main weakness?", "The pun is clever but says nothing about why to choose this tea", ["It uses the word chai, which sounds too ordinary for a premium brand in Indian markets", "It is too long for any format", "It has a spelling error that legal will reject"], "Wordplay must carry a message, not replace it."),
    Q("hard", "An emotional ad for a term insurance plan talks only about family. Sales are low. What is a sensible change to test?", "Add a rational reason (price per month, claim process) next to the emotion", ["Remove all emotion and list every policy clause, exclusion and rider in full detail", "Make the ad funnier with a celebrity joke", "Double the ad spend and keep the same copy"], "Big decisions often need both heart and head."),
])
QS["s2"] = ("headline", [
    Q("easy", "Why write 20 or more headlines for one ad?", "The first few are usually obvious; better ideas come later", ["Clients always want 20 to pick from", "It shows how hard you work", "Headlines are paid per line, so more lines mean more money"], "Volume gets you past the obvious."),
    Q("easy", "What is a tagline?", "A short, lasting line that sums up a brand", ["The legal text at the bottom of an ad", "The first line of every email", "A hashtag that is used once for a single social media post"], "Taglines stay across many campaigns."),
    Q("medium", "What is an 'insight' in advertising?", "A true, often unspoken observation about people that an idea can build on", ["A statistic from the client's latest sales report that shows which product sells most", "The product's main feature", "A creative brief that the agency has already approved"], "Strong ideas start from a human truth."),
    Q("medium", "In a typical agency creative team, who usually works with the copywriter?", "An art director", ["A chartered accountant", "A server administrator", "A media buyer who places the ads and negotiates the rates"], "Copy and art teams build ideas together."),
    Q("easy", "Which is a how-to headline?", "How to file your ITR in 15 minutes", ["The ITR app everyone is talking about", "Is your ITR filed yet?", "New: a faster way to file your returns this year"], "How-to headlines promise a skill or result."),
    Q("medium", "A 30-second video ad script should usually...", "Have one clear idea, a strong first few seconds and a clear brand end", ["Cover every product feature in detail, so the client gets full value from the airtime", "Show the logo only in the last frame", "Use three different stories so it appeals to more people"], "One idea, told well, is remembered."),
    Q("hard", "A breaking news story is about a flood that has hurt many people. A brand wants a witty topical post. What is the right advice?", "Don't make a witty post; a respectful message or silence is safer", ["Post it fast before competitors do, since speed matters most in moment marketing", "Use the flood as a pun on 'flood of offers'", "Post it but delete it if people complain"], "Moment marketing must never make fun of tragedy."),
    Q("medium", "You present three campaign routes. What should come with each?", "A one-line rationale linking it to the brief and insight", ["A long story about how you came up with it", "Nothing; good ideas explain themselves", "A list of awards the client might win with this route"], "A short rationale helps clients choose."),
    Q("easy", "Which headline asks a question that targets a pain?", "Still paying late fees on your credit card?", ["Credit cards for smart people", "The card with more rewards", "Introducing a card with a special festive offer"], "A question can make the reader recognise their problem."),
    Q("hard", "A tagline 'Pay Kar, Relax Kar' works in Hindi markets. The brand is launching in Tamil Nadu. What is the best approach?", "Transcreate a new line in Tamil that keeps the idea, tested with native speakers", ["Use the Hindi line as it is; it is already famous and most people in Tamil Nadu understand it", "Translate it word for word into Tamil", "Drop the tagline completely in the south"], "Keep the idea; rebuild the words for the language."),
])
QS["s3"] = ("brief", [
    Q("easy", "What is a creative brief?", "A short document saying the goal, audience, message and constraints of a job", ["The final ad approved by the client, with all the copy and design locked for release", "A legal contract for the agency", "The invoice the agency sends after the campaign goes live"], "The brief guides the work."),
    Q("easy", "The brief lists six key messages for one 10-second ad. What should you do?", "Ask which single message matters most", ["Fit all six in small text", "Pick the one you like most without asking", "Make six versions of the ad and send all of them at once"], "One ad, one message."),
    Q("medium", "What is 'voice of customer' research?", "Collecting the real words customers use in reviews, calls and comments", ["Recording a celebrity voice-over", "Asking the CEO what customers think", "Writing sample reviews yourself to see how customers would probably describe the product"], "Customers' own words often make the best copy."),
    Q("medium", "What is a single-minded proposition?", "The one thing you want the audience to believe about the product", ["The client's full product list", "The ad's media budget", "A legal note that every ad must carry at the bottom, stating the offer and its conditions"], "It focuses the whole campaign."),
    Q("easy", "Why do a competitor ad audit?", "To see what others say so you can stand apart", ["To copy the best competitor ad", "To report competitors to ASCI", "To find out how much competitors spend on salaries"], "Knowing the category helps you avoid sounding like everyone else."),
    Q("medium", "Your persona says 'women aged 25-35 who love shopping'. What is wrong?", "It is a stereotype with no real need or behaviour behind it", ["It is too specific to use", "It should only list a city", "Personas must always describe men and women together, so one persona covers both"], "Good personas are built on needs and research."),
    Q("medium", "The client wants 'India's No. 1 mattress'. What should you ask for?", "Current, independent proof that supports the claim", ["Nothing; clients know best", "A bigger font for the claim", "Permission to say 'No. 1 in the world' instead, because a bigger claim gets more attention"], "Superlative claims need proof under advertising codes."),
    Q("easy", "Which is a good question to ask the servicing team about a new brief?", "What should the audience do after seeing this?", ["What is the client's favourite colour?", "Can we skip the brief?", "How many awards did our agency win last year?"], "Knowing the action shapes the copy."),
    Q("hard", "Reviews of a budget phone keep saying 'battery lasts two days even with YouTube'. How should you use this?", "Build a claim around real battery life, checked against the product's tested specs", ["Ignore it; reviews aren't official", "Quote the reviewer's name and photo without asking", "Claim 'battery lasts a full week' instead, because reviews usually understate real battery life"], "Customer insight plus verified proof makes strong, honest copy."),
    Q("hard", "In 'jobs to be done' thinking, what job does a ₹10 shampoo sachet do for a daily-wage worker?", "Lets them look and feel fresh today without spending a lot at once", ["Gives them the largest pack size possible", "Lets them try foreign luxury brands", "Gives them a long-term store of shampoo that lasts the whole family about a year"], "The job is the progress the customer wants, not the product itself."),
])
QS["s4"] = ("adcopy", [
    Q("easy", "Which headline fits a 30-character limit?", "Free Delivery Across Pune", ["Free Home Delivery Across All Of Pune Today", "Get Free Delivery On Every Order In Pune", "Free Delivery In Pune On All Orders Now"], "'Free Delivery Across Pune' is 25 characters.", chk="[h for h in ['Free Delivery Across Pune', 'Free Home Delivery Across All Of Pune Today', 'Get Free Delivery On Every Order In Pune', 'Free Delivery In Pune On All Orders Now'] if len(h) <= 30][0]"),
    Q("easy", "Which call to action is most specific?", "Book your free demo class", ["Click here", "Learn more", "Submit"], "It says exactly what happens next."),
    Q("medium", "An ad got 18,000 impressions and 540 clicks. What is its CTR?", "3%", ["5.4%", "0.3%", "33%"], "540 / 18,000 = 0.03 = 3%.", chk="pct(F(540, 18000))"),
    Q("medium", "Why change only one thing in an A/B test?", "So you know which change caused the difference", ["Ad platforms allow only one change per test, so testing more is not possible", "It saves money on every ad", "It makes the ad load faster on mobile phones"], "Change many things and you can't tell what worked."),
    Q("easy", "In a social ad, where should the hook go?", "In the first line or first seconds, before 'see more'", ["At the bottom, after the hashtags", "In the comments", "Only in the image's alt text where few people will look"], "Most people see only the start."),
    Q("medium", "A landing page got 2,000 visitors and 60 sign-ups. What is the conversion rate?", "3%", ["6%", "30%", "0.6%"], "60 / 2,000 = 0.03 = 3%.", chk="pct(F(60, 2000))"),
    Q("medium", "The same ad has run for two months and CTR keeps falling. What is this called?", "Creative fatigue", ["Brand loyalty", "Search intent", "Keyword stuffing in the ad's display URL"], "Audiences tire of seeing the same ad; refresh it."),
    Q("hard", "Version A: 'Learn coding online'. Version B: 'Get your first coding job in 6 months'. B gets more clicks but sign-ups fall. What is the likely problem?", "B makes a big promise the page and course can't back up", ["B is too short", "A has better grammar", "Ads should never mention a time period, because platforms reject ads with time limits"], "Overpromising raises clicks but loses trust and conversions."),
    Q("easy", "Which ad angle focuses on proof?", "Rated 4.6 by 1.2 lakh users on the Play Store", ["Tired of slow apps?", "Imagine finishing work early", "Our app is the best, fastest and most loved app for everyone in India"], "Proof angles use numbers, ratings or results."),
    Q("hard", "A Kannada-language ad beats the English one in Bengaluru for one product but not another. What is the best takeaway?", "Language choice depends on audience and product; keep testing per segment", ["Always use Kannada for every product in Karnataka, because the language won the first test", "Never use regional languages", "Stop testing because results don't agree"], "Test by audience and product instead of applying one rule."),
])
QS["s5"] = ("landing", [
    Q("easy", "A landing page should usually have how many main goals?", "One", ["Three", "As many as the client wants", "One for every product the brand sells"], "One page, one goal, one main button."),
    Q("easy", "What does 'above the fold' mean on a web page?", "What people see before they scroll", ["The footer of the page", "The page's code", "The section reserved for terms and conditions"], "The value proposition should be visible straight away."),
    Q("medium", "Which button label is clearest on a form to book a home test?", "Book my free home test", ["Submit", "Click", "Proceed with the next step in the process"], "Buttons should say what happens next."),
    Q("medium", "Why add an FAQ section to a landing page?", "To answer objections that stop people from signing up", ["To make the page longer for its own sake", "To hide the price", "To repeat the brand name more often for search engines"], "Objections answered on the page mean fewer drop-offs."),
    Q("easy", "Which is social proof on a website?", "Reviews and ratings from real customers", ["A large stock photo", "A long company history", "A list of every feature in the product with technical specs"], "Others' experience builds trust."),
    Q("medium", "Which error message is best when a phone number is too short?", "Enter a 10-digit mobile number", ["Error 422", "Invalid input", "Something went wrong with your request, please try again later"], "Good errors tell people exactly how to fix the problem."),
    Q("medium", "Most visitors to a D2C site come from phones. What should change first in the copy?", "Short paragraphs, a clear headline and a button visible without much scrolling", ["Longer paragraphs with more detail", "Smaller text so more fits", "A desktop-only layout with a note asking visitors to open the site on a laptop for the full experience"], "Mobile readers scan and scroll fast."),
    Q("easy", "In a website or app, what is microcopy?", "Small bits of text like buttons, labels and hints", ["Very small font sizes", "Copy written by interns", "The legal text in a contract that is signed at the end"], "Tiny words guide big actions."),
    Q("hard", "A pricing page hides the price behind 'Contact us'. Many visitors leave. What is the most likely copy fix to test?", "Show a starting price or price range with what's included", ["Remove the pricing page entirely", "Add more adjectives to the plan names", "Make the 'Contact us' button bigger, red and flashing so more visitors notice it and call"], "Hidden prices create doubt; clarity builds trust."),
    Q("hard", "An e-commerce product page lists 20 specs but sales are low. Which change best fits copywriting principles?", "Lead with three key benefits for the buyer, then keep specs below", ["Add 20 more specs to look complete", "Delete all specs to keep it clean", "Write the specs in all capital letters"], "Benefits first for persuasion; specs for those who want detail."),
])
QS["s6"] = ("crm", [
    Q("easy", "What is preview text in an email?", "The short line shown after the subject in the inbox", ["The footer address", "The email's HTML code", "The unsubscribe link that must appear at the very bottom"], "Subject and preview work as a pair."),
    Q("easy", "Which is a transactional message?", "Your order #4521 has been shipped", ["Mega sale: 50% off today", "New arrivals you'll love", "Refer a friend and you both get ₹200 off your next order"], "Transactional messages are about a user's own action or account."),
    Q("medium", "Why must you message only people who opted in?", "Consent is expected by law and platform rules, and it protects trust", ["It doesn't matter for small brands", "Opt-in lists are cheaper to buy", "Only Gmail and Outlook users need consent before you send them any marketing email"], "Messaging without consent risks complaints, blocks and rule breaches."),
    Q("medium", "A push notification should usually be...", "Short, specific and worth tapping", ["As long as an email", "Sent every hour", "Written in capital letters so it stands out on the lock screen"], "Push space is tiny and people are busy."),
    Q("easy", "Which subject line is clear and honest?", "Your free trial ends on Friday", ["URGENT!!! Read now", "Re: your request", "You've won a prize (open now to claim it before it expires)"], "No fake urgency, no fake replies."),
    Q("medium", "An email went to 20,000 people; 5,000 opened it and 400 clicked. What is the click rate based on emails delivered?", "2%", ["8%", "25%", "0.4%"], "400 / 20,000 = 2%.", chk="pct(F(400, 20000))"),
    Q("medium", "What is an abandoned cart message for?", "Reminding someone of items they left and helping them finish", ["Thanking someone after delivery", "Asking for a job referral", "Telling customers that the shop is closing down for good"], "It catches people who were close to buying."),
    Q("easy", "Why use the reader's name carefully in personalisation?", "Wrong or overused names feel robotic and can annoy", ["Names are illegal in emails", "Names make emails longer", "Names always double the open rate"], "Personal should still feel human."),
    Q("hard", "A brand sends 'Last chance!' offers every week. Unsubscribes are rising. What is the best fix?", "Use urgency only when it's true and lower the frequency", ["Send the same offer twice a week", "Remove the unsubscribe link", "Change 'Last chance' to 'FINAL last chance' so the message stands out from the old ones"], "Fake urgency wears out trust."),
    Q("hard", "A WhatsApp message for a Hindi-speaking audience in Lucknow is written in formal English. Replies are low. What is a sensible test?", "A simple Hindi or Hinglish version with one clear action", ["Make it longer with more English terms", "Send it at 2 a.m. when there is less competition", "Add five links so people have choices"], "Speak the audience's language, keep one action."),
])
QS["s7"] = ("voice", [
    Q("easy", "What does a brand voice guide do?", "Describes how a brand sounds, with words to use and avoid", ["Sets the media budget", "Lists the brand's employees", "Decides which fonts, colours and logo sizes the designers can use in every ad"], "It keeps many writers sounding like one brand."),
    Q("easy", "What is transcreation?", "Recreating a message for another culture so it has the same effect", ["Word-for-word translation", "Translating with a free app only", "Making the ad longer for the new market"], "It keeps the intent, not the exact words."),
    Q("medium", "Voice vs tone: which is true?", "Voice stays the same; tone changes with the situation", ["Tone stays the same; voice changes daily", "They mean exactly the same thing", "Voice is for print and tone is only for video and audio ads"], "A friendly brand is still gentler when handling a complaint."),
    Q("medium", "Is a slogan automatically protected just because your agency wrote it?", "Not always; protection depends on things like trademark registration and originality", ["Yes, every slogan an agency writes is protected worldwide forever, with no registration needed", "No, slogans can never be protected in any way", "Yes, but only if it rhymes"], "Treat protection as a question for the legal team; know the concept, not the advice."),
    Q("easy", "Which line is respectful and inclusive?", "Made for every kind of family", ["For housewives who only care about cooking", "Even your grandma can use it", "A phone so simple that even girls can figure it out"], "Avoid stereotypes about gender and age."),
    Q("medium", "A health drink ad wants to say 'makes children taller'. What should you check first?", "Whether there is solid proof that meets advertising rules for health claims", ["Only that the line sounds catchy", "Whether competitors say the same", "Whether the claim fits neatly on one line of the packaging and in the 10-second TV spot"], "Health claims need strong proof and extra care."),
    Q("medium", "Where should a disclaimer go so it is fair to readers?", "Close to the claim, in a size and time people can actually read", ["In tiny text that flashes for half a second", "Only on the website's last page", "Nowhere; disclaimers are optional for short ads"], "Disclaimers must be legible, not hidden."),
    Q("easy", "When does Hinglish copy work well?", "When the audience speaks that way and the brand voice is casual", ["Always, for every brand", "Never in India", "Only in legal and banking documents"], "Match the audience and the brand."),
    Q("hard", "An English line 'We've got your back' is translated literally into Hindi for a bank. Native speakers find it odd. What went wrong?", "The idiom doesn't carry over; it needed transcreation", ["Hindi has no proper words for banking ideas, so English lines must always be used", "The font was wrong", "The line was too short in Hindi"], "Idioms rarely translate word for word."),
    Q("hard", "A comparative ad says 'Brand X is useless, ours is better'. What is the main problem?", "Denigrating a competitor instead of making a fair, provable comparison", ["Comparative ads are always banned in India, whatever the facts behind the comparison", "It mentions the word 'better'", "It should name three competitors"], "Comparisons should be fair and factual, not insulting."),
])
QS["s8"] = ("agency", [
    Q("easy", "In an ad agency, what does the servicing (account) team mainly do?", "Manages the client, brings briefs and feedback, and keeps work on time", ["Writes all the headlines", "Edits the videos", "Buys the media space, negotiates rates with channels and writes all the campaign copy"], "Servicing is the bridge between client and creative."),
    Q("easy", "How should you present copy routes to a client?", "A few routes, each with a short rationale tied to the brief", ["Only your favourite, no explanation", "Twenty routes with no order", "Every draft you wrote, including the rejected and unfinished ones"], "Choice plus reasoning helps the client decide."),
    Q("medium", "The client says 'make it pop'. What is the best response?", "Ask questions to find what they feel is missing", ["Add exclamation marks everywhere", "Ignore the comment", "Rewrite the whole campaign from scratch in a different tone"], "Vague feedback needs clarifying questions."),
    Q("medium", "How should a copywriter use AI writing tools?", "To generate options and angles, then edit, fact-check and own the final copy", ["To write final copy without reading it", "Never, under any condition", "Only to translate final copy into regional languages, where no human checking is needed"], "AI widens options; judgement and accuracy are your job."),
    Q("easy", "Why name files like 'BrandX_Diwali_Banner_v3'?", "So everyone can find the latest version quickly", ["Clients pay more for long names", "It improves SEO", "Platforms reject files without version numbers"], "Clear versions avoid sending old copy."),
    Q("medium", "A freelance project pays ₹24,000 and takes 16 hours. What is your effective hourly rate?", "₹1,500", ["₹1,200", "₹2,400", "₹1,600"], "24,000 / 16 = 1,500.", chk="rs(F(24000, 16))"),
    Q("medium", "Before starting freelance work, what should be agreed in writing?", "Scope, number of revisions, deadline, fee and payment terms", ["Only the deadline", "Nothing; trust is enough", "Just the client's logo files, the brand colours and a rough idea of the deadline"], "Written scope prevents disputes."),
    Q("easy", "What should a copywriter's portfolio show?", "Best few pieces with the brief, idea and result where known", ["Every college assignment", "Only certificates", "A long list of all the brands you admire and follow"], "Quality and thinking beat volume."),
    Q("hard", "The client keeps adding new messages in round 4, far beyond the brief. What is the professional step?", "Point to the agreed scope and offer a revised estimate for the new work", ["Secretly reuse an old campaign", "Stop replying to the client", "Keep doing extra rounds free, since saying no could cost you the client for good"], "Scope creep should be handled openly."),
    Q("hard", "Your headline tested well, but the client wants to change it to a line that tested worse. What is the best approach?", "Share the test data calmly and offer a version that keeps what worked", ["Refuse to change anything", "Change it quietly without sharing the data, because the client always has the final word", "Complain about the client on social media"], "Data plus flexibility keeps the good idea alive."),
])
QS["s9"] = ("copyproj", [
    Q("easy", "Your spec campaign is for a real kind of product but not a real client. How should you show it?", "Label it clearly as spec work", ["Use the brand's logo as if they hired you", "Say it ran nationally", "Hide that it is spec and hope nobody asks about it"], "Honesty about spec work protects your reputation."),
    Q("medium", "Which portfolio note for a landing page rewrite is strongest?", "Before and after, with a note on each change and the reason", ["Only the final page with no context", "A line saying 'improved the page a lot'", "A screenshot of the old page alone with your comments on its colours"], "Showing reasoning shows skill."),
    Q("medium", "What makes a transcreation project convincing?", "A native speaker's feedback and a note on what changed and why", ["A word-for-word translation from an app", "Only the English version", "A longer version of the English copy with extra adjectives"], "Evidence that it sounds natural matters."),
    Q("easy", "In an interview copy test, what is a good use of the first minutes?", "Read the brief closely and write many quick options", ["Polish the first line you think of", "Ask for more time straight away", "Start designing the full layout of the ad yourself, so the copy fits the design later"], "Volume first, polish later."),
    Q("hard", "An interviewer says your campaign idea 'has been done before'. What is the best answer?", "Acknowledge it and show how your insight or execution makes it fresh", ["Insist that nobody has done it", "Say that all ideas are copies of older ideas anyway, so it doesn't really matter", "Drop the idea without saying anything"], "Calm reasoning beats defensiveness."),
])

TASKS = {
    "s1": ["Pick 10 product features from any Indian e-commerce site and turn each into a benefit using the 'so what?' test.",
           "Start a swipe file of 20 ads (print, digital, video) and write one line on why each works or fails."],
    "s2": ["Write 25 headlines for one product, then pick your best 3 and explain why.",
           "Write a 30-second video ad script with one idea, a strong opening and a clear brand end."],
    "s3": ["Read 100 customer reviews of one product and pull out 10 phrases you could use in copy.",
           "Write a one-page creative brief with goal, audience, single-minded proposition, proof and mandatories."],
    "s4": ["Write 5 search ads (headlines under 30 characters, descriptions under 90) for a coaching institute and check the counts.",
           "Write one social ad in three angles (pain, gain, proof) for the same product and plan an A/B test."],
    "s5": ["Write a full landing page for a made-up service: headline, subhead, benefits, proof, FAQs and one button.",
           "Rewrite 10 error messages and buttons from an app you use so they say exactly what to do."],
    "s6": ["Write a 4-email welcome series with subject line and preview text for each.",
           "Write 3 abandoned-cart messages (email, WhatsApp, push) for the same customer, each with one job."],
    "s7": ["Write a one-page brand voice guide with 3 traits, words to use and avoid, and examples.",
           "Transcreate one English ad into Hindi or your mother tongue and get feedback from a native speaker."],
    "s8": ["Present three routes for one brief to a friend in 5 minutes, with a one-line rationale each.",
           "Write a simple freelance scope note: deliverables, rounds, deadline, fee and payment terms."],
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
