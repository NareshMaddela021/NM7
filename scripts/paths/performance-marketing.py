#!/usr/bin/env python3
"""Performance Marketing (Google / Meta Ads): writes the roadmap and quiz JSON.

python3 scripts/paths/performance-marketing.py            write both files
python3 scripts/paths/performance-marketing.py --verify   also re-check every number question with Python (exact fractions)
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


ROLE = "performance-marketing"
TITLE = "Performance Marketing (Google / Meta Ads)"

SKILLSHOP = web("Google Skillshop (free Google Ads certifications)", "https://skillshop.withgoogle.com/")
GADS = web("Google Ads Help", "https://support.google.com/google-ads/")
BLUEPRINT = web("Meta Blueprint (free courses)", "https://www.facebook.com/business/learn")
METAHELP = web("Meta Business Help Centre", "https://www.facebook.com/business/help")
SURFSIDE = yt("Surfside PPC", "SurfsidePPC")
AARON = yt("Aaron Young (Google Ads)", "AaronYoungGoogleAds")

S = []
S.append(step(1, "Paid media foundations and unit economics", "2 weeks",
    [("Core", ["How performance marketing differs from brand marketing", "The paid funnel: awareness to conversion", "Key metrics: CPM, CPC, CTR, CVR, CPA, ROAS",
               "How ad auctions work", "Business models: e-commerce, lead generation, apps", "Unit economics: AOV, margin, break-even ROAS",
               "Channels: Google, Meta, LinkedIn, Amazon"]),
     ("Advanced", ["LTV and payback period", "Incrementality basics", "Media planning and budget split", "Agency vs in-house roles", "Ad policies and restricted categories"])],
    tips(["Learn the client's margin before you set any target.", "Do every metric by hand once in a spreadsheet."],
         ["Judging campaigns by clicks or likes.", "Setting a ROAS target without knowing break-even."],
         ["Working out the highest CPA a business can afford", "Explaining why a high ROAS can still lose money"]),
    [SKILLSHOP, BLUEPRINT, GADS, SURFSIDE, AARON],
    note="Performance marketing is judged by money: cost per result and return on ad spend. Get comfortable with the maths first."))
S.append(step(2, "Google Ads: Search campaigns", "3 weeks",
    [("Core", ["Account structure: campaigns, ad groups, keywords", "Keyword match types", "Negative keywords", "Responsive search ads",
               "Assets: sitelinks, callouts, calls", "Quality Score", "Ad Rank and actual CPC"]),
     ("Advanced", ["Mining the search terms report", "Bidding: Manual CPC, Maximise conversions, tCPA, tROAS", "Location and ad schedule targeting",
                   "Brand and competitor campaigns", "Google Ads Editor"])],
    tips(["Check the search terms report every few days in a new account.", "Write ads that repeat the searcher's words and give a clear reason to click."],
         ["Broad match with no negatives and no conversion tracking.", "One ad group with 200 unrelated keywords."],
         ["Lifting Quality Score by tightening ad groups and landing pages", "A brand campaign that protects your name cheaply"]),
    [GADS, SKILLSHOP, SURFSIDE, AARON],
    milestone="PPC Executive, Google Ads Executive"))
S.append(step(3, "Google Ads beyond Search", "2 weeks",
    [("Core", ["Performance Max", "Shopping ads and Merchant Center", "Display campaigns", "YouTube video campaigns", "Demand Gen campaigns", "App campaigns",
               "Audience signals and segments"]),
     ("Advanced", ["Product feed optimisation", "Asset groups and creative assets", "Brand exclusions and placement controls", "Customer Match lists",
                   "Microsoft Advertising basics"])],
    tips(["Fix the product feed before you blame the campaign.", "Give Performance Max strong assets and real conversion data."],
         ["Letting PMax spend mostly on your own brand searches.", "Display campaigns with no placement checks."],
         ["Splitting products by margin into different campaigns", "A YouTube ad that works with the sound off"]),
    [web("Google Merchant Center help", "https://support.google.com/merchants/"), GADS, web("Think with Google", "https://www.thinkwithgoogle.com/"), SURFSIDE]))
S.append(step(4, "Meta Ads (Facebook and Instagram)", "3 weeks",
    [("Core", ["Campaign, ad set and ad structure", "Campaign objectives", "Audiences: broad, interest, custom, lookalike", "Placements and Advantage+ placements",
               "Campaign budget vs ad set budget", "The learning phase", "Instant lead forms"]),
     ("Advanced", ["Advantage+ campaigns", "Catalogue and dynamic product ads", "Attribution settings", "Account structure for scale", "Click-to-WhatsApp ads"])],
    tips(["Keep the account simple: fewer ad sets with more conversions each.", "Let creative do the targeting; test angles, not tiny audiences."],
         ["Editing ad sets every day so they never leave learning.", "Judging a campaign after one day."],
         ["Click-to-WhatsApp ads for a local business", "Feeding lead quality from the CRM back to Meta"]),
    [BLUEPRINT, METAHELP, web("Meta Ad Library", "https://www.facebook.com/ads/library/"), yt("Digital Deepak", "DigitalDeepak", "Hindi")],
    milestone="Paid Social Executive, Performance Marketing Executive"))
S.append(step(5, "Creatives, offers and landing pages", "2 weeks",
    [("Core", ["Creative testing frameworks", "Hooks and angles", "Static, video and UGC ads", "Ad copy for performance", "Landing page basics", "Offer and pricing tests",
               "Mobile page speed"]),
     ("Advanced", ["Creative fatigue and refresh", "Briefing designers and creators", "CRO and A/B testing", "Lead quality vs lead volume", "Ad compliance: ASCI and platform policies"])],
    tips(["Test new angles every week; creative is the biggest lever you have.", "Make the landing page match the ad's promise exactly."],
         ["Calling a test winner on a handful of conversions.", "Claims like 'lowest price in India' without proof."],
         ["A UGC ad that beats polished studio ads", "Doubling conversion rate with one landing page change"]),
    [web("Meta Ad Library", "https://www.facebook.com/ads/library/"), web("Google Ads Transparency Center", "https://adstransparency.google.com/"),
     web("PageSpeed Insights", "https://pagespeed.web.dev/"), web("ASCI: advertising code and guidelines", "https://www.ascionline.in/")]))
S.append(step(6, "Tracking, attribution and analytics", "3 weeks",
    [("Core", ["UTM parameters", "Google Tag Manager", "GA4 events and key events", "Google Ads conversion tracking", "Meta Pixel and Conversions API",
               "Enhanced conversions", "Offline conversions from the CRM"]),
     ("Advanced", ["Attribution models", "Consent and privacy basics (DPDP Act)", "Server-side tagging basics", "Looker Studio dashboards", "Debugging tracking"])],
    tips(["Set up and test tracking before you spend a single rupee.", "Pick one source of truth for reporting and explain gaps with the others."],
         ["Counting the same purchase twice from Pixel and Conversions API.", "Uploading customer lists without consent."],
         ["Sending CRM sales back to Google and Meta", "Explaining why Google Ads and GA4 numbers differ"]),
    [web("Google Tag Manager help", "https://support.google.com/tagmanager/"), web("Google Analytics 4 help centre", "https://support.google.com/analytics/"),
     web("Meta Conversions API (developer docs)", "https://developers.facebook.com/docs/marketing-api/conversions-api/"), yt("Measureschool", "MeasureSchool")]))
S.append(step(7, "Optimisation and scaling", "2-3 weeks",
    [("Core", ["Reading the account every day", "Diagnosing a rising CPA", "Budget pacing", "Changing bid strategies", "Cleaning search terms and placements",
               "Refreshing audiences and creatives", "Scaling budgets safely"]),
     ("Advanced", ["Channel budget allocation", "Seasonality: Diwali and sale days", "Experiments and lift tests", "Automated rules and scripts", "Profit-based bidding"])],
    tips(["Change one big thing at a time so you know what worked.", "Plan festive budgets and creatives weeks ahead."],
         ["Doubling budgets overnight.", "Panicking over one bad day."],
         ["Finding the campaign, device or audience behind a CPA jump", "Moving budget by marginal CPA, not average"]),
    [GADS, METAHELP, web("Think with Google", "https://www.thinkwithgoogle.com/"), SURFSIDE]))
S.append(step(8, "More channels, reporting and leadership", "2 weeks",
    [("Core", ["LinkedIn Ads for B2B", "Amazon Ads basics", "Marketplace and quick commerce ads", "Programmatic basics", "Weekly and monthly reports",
               "Explaining results to clients", "Budget forecasting"]),
     ("Advanced", ["Media plans for launches", "Retention channels: email, WhatsApp, push", "Managing agency clients", "Leading a performance team", "AI in ad platforms"])],
    tips(["Lead every report with spend, results and cost per result against target.", "Forecast with ranges, not a single promise."],
         ["Reporting each platform's own ROAS added together.", "Blaming 'the algorithm' instead of diagnosing."],
         ["Showing blended return across all channels", "A media plan for a D2C launch the founder signs off"]),
    [web("LinkedIn Marketing Labs (free)", "https://training.marketing.linkedin.com/"), web("Amazon Ads", "https://advertising.amazon.com/"),
     web("Looker Studio help", "https://support.google.com/looker-studio/"), yt("Measureschool", "MeasureSchool")],
    milestone="Performance Marketing Manager, Senior PPC Specialist"))

PROJECTS = [
    {"id": "s9-google-search-campaign", "title": "Google Search campaign",
     "brief": "Build a full Search campaign for a local business (with permission, small budget) or as a complete draft: keywords, negatives, ads, assets and tracking, with a results or plan summary."},
    {"id": "s9-meta-creative-test", "title": "Meta ads creative test",
     "brief": "Run a ₹3,000-5,000 Meta test (your own page or a local business with permission) with 3 creative angles, and report cost per result and what you'd scale."},
    {"id": "s9-tracking-setup", "title": "Tracking setup",
     "brief": "On a site of your own, set up Google Tag Manager, GA4 key events, UTM links and the Meta Pixel, and document how you tested each one."},
    {"id": "s9-performance-dashboard-and-media-plan", "title": "Performance dashboard and media plan",
     "brief": "Build a Looker Studio dashboard from sample ad data with spend, CPA and ROAS by channel, plus a one-month media plan for a made-up D2C launch."},
]
S.append({"n": 9, "title": "Projects", "time": "4-6 weeks", "milestone": "Performance Marketing Executive",
          "note": "A project ticks only when you add its report link and a screenshots or dashboard link.", "demoLabel": "Screenshots or dashboard link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Even a small real spend teaches more than any course.", "Show what you changed and why, not just the final numbers."],
                       ["Spending a client's money without written permission.", "Screenshots with the client's private data visible."],
                       ["A before-and-after CPA from one optimisation", "A dashboard a founder can read in a minute"]),
          "resources": [web("Looker Studio help", "https://support.google.com/looker-studio/"), SKILLSHOP], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1-2 weeks",
          "framework": "Goal -> Unit economics -> Tracking -> Launch -> Test -> Optimise -> Scale -> Report",
          "groups": groups(10, [("Rounds", ["Metrics and maths round", "Google Ads questions", "Meta Ads questions", "Account audit case",
                                            "Tracking and attribution questions", "Explaining your own campaigns"])]),
          "tips": tips(["Practise CPA, ROAS and break-even maths without a calculator.", "Explain each campaign with the framework in 3 minutes."],
                       ["Talking only about clicks and impressions.", "Claiming big budgets you never managed."],
                       ["Diagnosing a CPA spike live in a case round", "Asking about the company's margins and current tracking"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

LINE = "Run paid ads on Google and Meta that bring sales: unit economics, Google Search and Performance Max, Meta Ads, creatives and landing pages, tracking and attribution, optimisation, scaling and reporting. 10 steps, {topics} topics, practice questions in every step."
MOTTO = "Every rupee should earn its place. Track it, test it, then scale it."
LEVELS = [
    {"id": "fresher", "label": "Fresher", "who": "Graduate who knows digital marketing basics", "time": "4-6 months"},
    {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in digital marketing, SEO or social media", "time": "2-3 months", "quick": ["s1", "s2"]},
    {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already runs paid campaigns", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
]
TIP = "Tip for freshers: few companies hire freshers straight into performance marketing. Start as a Digital Marketing Executive, PPC Executive or Paid Social Executive at an agency, earn the free Google Ads certifications and run small campaigns of your own."
FINISH = ["Work out CPA, ROAS and break-even targets from a business's numbers", "Build and optimise Google Search, Shopping and Performance Max campaigns",
          "Run Meta campaigns with clear structure and creative tests", "Set up tracking with GTM, GA4, Pixel and Conversions API",
          "Diagnose problems and scale budgets safely", "Report results and plan budgets clients trust"]

QS = {}
QS["s1"] = ("pmbasics", [
    Q("easy", "How is performance marketing mainly judged?", "By measurable results like leads or sales, against the cost of each result", ["By the number of likes", "By how creative and memorable the ads look, judged by awards and audience surveys", "By the agency's size"], "Every rupee is tied to a result."),
    Q("easy", "An ad had 1,20,000 impressions and 2,400 clicks. What is its CTR?", "2%", ["20%", "0.2%", "5%"], "2,400 / 1,20,000 = 2%.", chk="pct(F(2400, 120000))"),
    Q("easy", "You spent ₹36,000 and the ads brought ₹1,44,000 in revenue. What is the ROAS (revenue / spend)?", "4", ["0.25", "40", "25"], "1,44,000 / 36,000 = 4, often written 4x or 400%.", chk="F(144000, 36000)"),
    Q("medium", "A store's gross margin is 40%. What ROAS does it need just to break even on ad spend?", "2.5", ["0.4", "4", "1.4 (1 plus the 40% margin)"], "Break-even ROAS = 1 / margin = 1 / 0.4.", chk="float(1 / F(40, 100))"),
    Q("medium", "Average order value is ₹1,500 and the margin is 40%. What is the highest cost per order before you lose money?", "₹600", ["₹1,500", "₹400", "₹900"], "Profit per order before ads is 40% of ₹1,500.", chk="rs(1500 * F(40, 100))"),
    Q("easy", "You spent ₹9,000 for 75,000 impressions. What is the CPM?", "₹120", ["₹12", "₹1,200", "₹83"], "Cost per 1,000 impressions: 9,000 / 75.", chk="rs(F(9000, 75000) * 1000)"),
    Q("medium", "A ₹500-a-month subscription keeps customers 10 months on average at a 60% margin. What is the gross profit per customer over their lifetime?", "₹3,000", ["₹5,000", "₹300", "₹6,000"], "500 x 10 x 60% = 3,000.", chk="rs(500 * 10 * F(60, 100))"),
    Q("easy", "Which is a lead generation business?", "An edtech company collecting demo class bookings", ["A shop selling shoes through checkout", "A mobile game wanting installs", "A news site selling banner space to advertisers by impressions"], "Lead gen collects enquiries that a sales team then converts."),
    Q("hard", "A brand-name Search campaign shows a ROAS of 20. Why might that overstate its real value?", "Many of those buyers would likely have bought anyway via the organic result", ["Brand campaigns never get clicks", "Google doesn't count brand sales", "ROAS above 10 is impossible on Google, so the campaign's tracking must be broken"], "Ask how many sales the ads truly added (incrementality)."),
    Q("hard", "Campaign A: 500 leads at ₹200 each, 5% become customers. Campaign B: 200 leads at ₹450 each, 15% become customers. Which has the lower cost per customer?", "B (₹3,000 vs ₹4,000 per customer)", ["A (₹4,000 vs ₹3,000 per customer)", "Both are the same", "A, because its cost per lead is lower"], "A: ₹1,00,000 / 25 = ₹4,000. B: ₹90,000 / 30 = ₹3,000.", chk="'B (' + rs(F(200 * 450, 30)) + ' vs ' + rs(F(500 * 200, 25)) + ' per customer)'"),
])
QS["s2"] = ("gsearch", [
    Q("easy", "How is a Google Ads account organised?", "Account, then campaigns, then ad groups holding keywords and ads", ["Keywords at the top, then the account, then ads grouped under each keyword", "Ads, then campaigns, then account", "Only one big list of keywords"], "Budgets and settings sit at campaign level; keywords and ads in ad groups."),
    Q("easy", "Which is an exact match keyword in Google Ads?", "[running shoes]", ["\"running shoes\" (in quote marks)", "running shoes", "-running shoes"], "Square brackets mean exact match; quotes mean phrase match."),
    Q("medium", "A paid MBA college adds 'free' as a negative keyword. What does that do?", "Stops its ads showing for searches like 'free online MBA'", ["Makes its clicks free", "Shows its ads only to users who have used free courses before, at a lower cost", "Lowers the daily budget"], "Negatives cut irrelevant, wasteful searches."),
    Q("medium", "What makes up Google Ads Quality Score?", "Expected CTR, ad relevance and landing page experience", ["Budget, bid and account age", "The number of keywords, ads and campaigns in your account", "Followers, likes and shares"], "It is rated 1 to 10 for each keyword."),
    Q("easy", "How many headlines can one responsive search ad have?", "Up to 15", ["Exactly 1", "Up to 3", "Up to 50"], "Up to 15 headlines (30 characters each) and 4 descriptions (90 characters each)."),
    Q("medium", "What are sitelink assets?", "Extra links under your ad to pages like Fees or Admissions", ["Links bought from other websites that point to your landing page to raise Quality Score", "Links in your site's footer", "Links in emails"], "They make ads bigger and more useful."),
    Q("easy", "What does the search terms report show?", "The actual searches that triggered your ads", ["Your competitors' bids", "Your Quality Score history for each keyword", "Your website's speed"], "Use it to add negatives and new keywords."),
    Q("medium", "How does Target CPA bidding work?", "Google sets bids to get the most conversions at or near your target cost", ["You set every bid by hand", "It always spends double the daily budget so that it can reach the target faster", "It aims for the most impressions"], "It needs reliable conversion tracking."),
    Q("hard", "A campaign has a ₹1,000 daily budget. What is the most Google Ads can charge for it in a month?", "₹30,400", ["₹30,000", "₹31,000", "₹60,000"], "Daily spend can go up to 2x on a busy day, but the monthly charge is capped at 30.4 times the daily budget.", chk="rs(F(304, 10) * 1000)"),
    Q("hard", "You bid ₹50 with a Quality Score of 4. A competitor bids ₹30 with a Quality Score of 9. Who is likely to rank higher?", "The competitor, because Ad Rank weighs ad quality, not just bid", ["You, because Google always shows the highest bid first, whatever the Quality Score", "Always a tie", "Neither ad will show"], "Better ads can win higher positions for less money."),
])
QS["s3"] = ("gbeyond", [
    Q("easy", "What is Performance Max?", "One campaign across Google's channels, like Search, YouTube and Display, built from your assets", ["A Search-only campaign that shows text ads at the top of results with maximum bids", "A report in GA4", "A Meta ad format"], "Google's automation picks where to show ads."),
    Q("easy", "What do Shopping ads need?", "A product feed in Google Merchant Center linked to Google Ads", ["Only a list of keywords and text ads, like a normal Search campaign", "A YouTube channel", "A LinkedIn page"], "Shopping ads are built from the feed, not from keywords."),
    Q("medium", "How do you improve a product feed?", "Clear titles with brand, type and key attributes, correct prices and good images", ["Shorter titles with no details, so products match as many different searches as possible", "One image for every product", "Prices left blank"], "The feed decides which searches products match."),
    Q("medium", "With CPV bidding on YouTube skippable in-stream ads, when do you usually pay?", "When the viewer watches 30 seconds (or the full ad if shorter) or interacts", ["Every time the ad starts playing, whether or not the viewer skips it after 5 seconds", "Only when someone buys", "Once a month, fixed"], "Skips before that point are free."),
    Q("easy", "What are Display campaigns often used for?", "Reaching people on websites and apps with image ads, often for remarketing", ["Only Search results, where image ads replace text ads for the top positions", "Only email inboxes", "Printing banners"], "Watch placements closely."),
    Q("medium", "What are audience signals in Performance Max?", "Hints, like customer lists, that help Google find similar people faster", ["Strict limits on who can see the ads, so no one outside the lists is ever shown them", "A type of keyword", "A budget setting"], "Signals guide the automation; they don't restrict it."),
    Q("easy", "What is the goal of a Google App campaign?", "App installs or in-app actions across Google's network", ["Shop visits only", "Ads in newspapers and magazines that show a QR code to download", "Email sign-ups only"], "Google builds the ads from your text, images and videos."),
    Q("medium", "Where do Demand Gen campaigns show ads?", "On visual surfaces such as YouTube (including Shorts), Discover and Gmail", ["Only on Google Search text results, above the organic listings for broad keywords", "Only on Amazon", "Only in Google Maps"], "Built for visual, scroll-stopping ads."),
    Q("hard", "A Performance Max campaign spends a lot on searches for your own brand name. What should you do?", "Add brand exclusions to PMax and run brand terms in a Search campaign", ["Nothing, because brand searches have a great ROAS, so PMax is doing exactly the right thing", "Pause all Search campaigns", "Double the PMax budget"], "Otherwise PMax takes credit for buyers who were already looking for you."),
    Q("hard", "In Shopping, one product earns a ROAS of 1.2 but needs 2.5 to break even. What is best?", "Lower its bids or give it a stricter target, and exclude it if it can't break even", ["Raise its bid so it sells more, since higher volume will lift ROAS above break-even", "Leave it; sales are sales", "Delete the whole feed"], "Products with different margins need different targets."),
])
QS["s4"] = ("metaads", [
    Q("easy", "How is a Meta ad campaign structured?", "Campaign (objective), then ad sets (audience, budget), then ads (creative)", ["Ads, then pages, then groups", "One level only", "Ad set first, then the ad account, then campaigns grouped by creative format and size"], "Each level controls different settings."),
    Q("easy", "Which source usually makes the strongest lookalike audience?", "A list of your past purchasers", ["Everyone who saw any ad once", "Your employees' friends and family", "A bought contact list"], "Meta finds people similar to your best customers."),
    Q("medium", "What is the learning phase in Meta Ads?", "When an ad set needs about 50 optimisation events a week to stabilise", ["A free trial of Ads Manager where new advertisers can run ads without being charged", "A training course", "A time when ads are paused"], "Avoid frequent big changes."),
    Q("medium", "What does Advantage campaign budget do?", "Meta spreads one campaign budget across ad sets towards the best results", ["Splits the budget equally across all ad sets forever, whatever results each one gets", "Adds free money", "Stops all ad sets"], "Formerly called campaign budget optimisation (CBO)."),
    Q("easy", "What are Meta instant forms?", "Lead forms that open inside Facebook or Instagram, prefilled with user details", ["Forms on paper", "Google Forms links that Meta adds to your ads automatically to collect enquiries", "Payment pages"], "Fast for users, but lead quality needs watching."),
    Q("medium", "What are click-to-WhatsApp ads?", "Ads that open a WhatsApp chat with the business", ["Ads shown only inside WhatsApp Status updates, between friends' photos and videos", "Ads that send bulk SMS", "Ads that call the user"], "Conversations can turn into orders quickly."),
    Q("easy", "What do Advantage+ placements do?", "Let Meta place ads across its apps and networks where results are best", ["Show ads only on Facebook", "Show your Meta ads on Google Search and YouTube too, at no extra cost to you", "Turn off Instagram"], "More placements usually means cheaper results."),
    Q("medium", "What do catalogue (dynamic product) ads do?", "Show people products from your catalogue they viewed, or similar items", ["Show the same single product ad to everyone in the audience, whatever they viewed", "Print catalogues", "Show only text ads"], "Great for retargeting in e-commerce."),
    Q("hard", "An ad set with ₹500 a day optimising for purchases gets about 10 purchases a week and stays 'Learning limited'. What is the best fix?", "Combine ad sets or optimise for a more frequent event, like add to cart", ["Edit it daily", "Narrow the audience further so Meta finds the few people most likely to buy", "Create ten more ad sets"], "It needs more optimisation events per ad set."),
    Q("hard", "Instant form leads cost only ₹40, but the sales team says most are junk. What should you do?", "Use the higher-intent form, add qualifying questions and send CRM quality back", ["Lower the budget only", "Remove all the questions from the form so more people finish it and the CPL drops further", "Ask sales to call faster and change nothing else"], "Optimise for quality leads, not the cheapest ones."),
])
QS["s5"] = ("creatives", [
    Q("easy", "What is the hook in a video ad?", "The first two or three seconds that stop the scroll", ["The final call to action and offer at the end of the ad", "The logo at the end", "The ad's budget"], "Most viewers decide in seconds."),
    Q("easy", "What is a UGC-style ad?", "An ad that looks like a real customer talking about the product", ["A TV commercial", "A print ad", "A banner with only a logo and a big discount, shown on news sites and apps"], "It feels native in social feeds."),
    Q("medium", "Which signs show creative fatigue?", "Frequency rising, CTR falling and CPA rising on the same ad", ["CTR rising and CPA falling as the same ad keeps running for several weeks", "New ads getting approved", "Budget unchanged"], "Time to refresh the creative."),
    Q("medium", "What does testing angles mean?", "Testing different reasons to buy, like price or social proof, in separate ads", ["Testing camera angles only, such as top shots versus close-ups of the same product", "Testing different budgets", "Testing different ad accounts"], "Angles often matter more than design."),
    Q("easy", "What is message match on a landing page?", "The page's headline and offer match what the ad promised", ["The page uses the same colours and fonts as the Google Ads logo", "The page has no headline", "The page changes every hour"], "Mismatch makes visitors leave."),
    Q("medium", "A landing page had 2,400 visits and 72 sign-ups. What is its conversion rate?", "3%", ["30%", "0.3%", "7.2%"], "72 / 2,400 = 3%.", chk="pct(F(72, 2400))"),
    Q("easy", "Why does mobile page speed matter so much for paid traffic in India?", "Most paid traffic is on mobile, and slow pages lose visitors", ["Desktop users don't click ads", "Google and Meta charge more per click when your landing page loads in under a second", "Speed only matters for SEO"], "Every lost visitor is a wasted click."),
    Q("medium", "A client wants the ad line 'Lowest price in India'. What do you need?", "Proof that backs the claim, since ASCI expects claims to be substantiated", ["Nothing", "A bigger font", "A celebrity saying it in the ad, since a famous face makes the claim believable"], "Unproven claims can be challenged and pulled."),
    Q("hard", "In an A/B test, version A converts 6 of 200 visitors and version B converts 8 of 200. Should you declare B the winner?", "Not yet; the sample is too small, so keep the test running", ["Yes, B is clearly better, since 4% is a third more than A's 3% conversion rate", "Yes, A is better", "Stop all testing"], "Small numbers swing by chance."),
    Q("hard", "What should a brief to a designer for a Meta ad include?", "Audience, angle, hook, offer, sizes like 4:5 and 9:16, and brand rules", ["Just 'make it pop', with the logo and a few product photos, so the designer can be free", "Only the budget", "Only the logo file"], "Clear briefs make testable creatives."),
])
QS["s6"] = ("tracking", [
    Q("easy", "Which three UTM parameters should you always set?", "utm_source, utm_medium and utm_campaign", ["utm_colour, utm_size and utm_price", "utm_id, utm_page_title and utm_date", "utm_user, utm_phone and utm_city"], "They tell GA4 where the visit came from."),
    Q("easy", "What does Google Tag Manager do?", "Lets you add and manage tracking tags without editing site code each time", ["Builds landing pages for your ads from templates, with tracking added automatically", "Runs ads", "Writes ad copy"], "Marketers can deploy tags with less developer time."),
    Q("medium", "What are key events in GA4?", "Events you mark as important, like purchase or generate_lead", ["Every page view on the site, which GA4 counts as a conversion by default", "Only errors", "Only bot traffic"], "GA4 renamed conversions to key events in 2024."),
    Q("medium", "What does the Meta Conversions API do?", "Sends events from your server to Meta, so tracking relies less on browsers", ["Creates ads", "Pays invoices", "Replaces Ads Manager, so campaigns can be built and run from your own website"], "Use it alongside the Pixel."),
    Q("easy", "Why set up tracking before spending on ads?", "Without it you can't tell which ads bring results", ["Ads won't be approved or shown at all on Google or Meta without tracking installed", "It makes ads cheaper by law", "It isn't needed"], "Smart bidding also needs conversion data."),
    Q("medium", "What do Google Ads enhanced conversions do?", "Send hashed first-party data, like email, with conversions to improve measurement", ["Make ads bigger", "Raise your bids automatically whenever a returning customer searches for your brand", "Remove tracking"], "They help recover conversions lost to cookie limits."),
    Q("easy", "What is offline conversion import?", "Uploading which leads became customers from your CRM into the ad platform", ["Printing reports", "Running ads offline on TV and radio, then importing their reach into Google Ads", "Turning off tracking"], "Then bidding can aim for real sales."),
    Q("medium", "The Pixel and the Conversions API both send the same purchase. How do you avoid counting it twice?", "Send the same event ID from both so Meta deduplicates them", ["Turn off the website", "Count only on weekends", "Delete the Pixel and keep only the Conversions API"], "Deduplication needs matching event names and IDs."),
    Q("hard", "Google Ads shows 120 conversions for a campaign but GA4 shows 80. What is the most likely reason?", "They use different attribution models, windows and counting rules", ["One of them is broken for sure", "GA4 always shows about double the real number, so Google Ads must be under-reporting", "The campaign is fake"], "Gaps between tools are normal; unexplained gaps need checking."),
    Q("hard", "You collect phone numbers in a lead form and want to upload them to Customer Match. What must you do?", "Get clear consent, follow the DPDP Act and platform rules, and limit use to the stated purpose", ["Upload any list you can buy", "Nothing special, since phone numbers are public information and the platform hashes them anyway", "Share the list with other clients"], "Personal data needs consent and care."),
])
QS["s7"] = ("optimise", [
    Q("easy", "What should you check in an account every day?", "Spend vs budget, CPA or ROAS vs target, and sudden changes", ["Only the number of impressions, since more impressions mean the campaign is healthy", "Nothing until month end", "Only competitors' ads"], "Catch problems before they cost much."),
    Q("medium", "The monthly budget is ₹3,00,000. On day 10 of 30 you have spent ₹1,20,000. How far ahead of even pacing are you?", "₹20,000 over", ["₹20,000 under", "On pace", "₹1,20,000 over"], "Even pacing is ₹1,00,000 by day 10.", chk="rs(120000 - F(300000, 30) * 10) + ' over'"),
    Q("medium", "CPA rose 40% this week. What is the first step?", "Find where it changed: campaign, device, audience or creative, and check tracking", ["Pause every campaign", "Double the budget so the algorithm has more data and the CPA settles back down", "Wait a month"], "Narrow down before acting."),
    Q("easy", "How do you scale a winning campaign safely?", "Raise the budget gradually and watch CPA", ["Multiply the budget by ten at once, since a winning campaign will keep winning at scale", "Change everything while scaling", "Stop tracking"], "Big jumps can reset learning and spike costs."),
    Q("easy", "What does placement cleanup in a Display campaign mean?", "Excluding sites and apps that spend but never convert", ["Moving the office", "Deleting all ads", "Adding more keywords to the Display campaign"], "Cut waste regularly."),
    Q("medium", "How should you prepare for a big festive sale like Diwali?", "Raise budgets and prepare creatives ahead of high-demand days", ["Pause all ads during festivals, since costs per click go up and people are busy", "Use last year's ads unchanged", "Start planning on the sale day"], "Demand and competition both rise."),
    Q("easy", "What does a Google Ads experiment do?", "Splits traffic between the original and a changed campaign", ["Deletes the campaign", "Runs ads for free", "Copies a competitor's campaign settings so you can test them in your own account"], "A fair test shows if the change really helps."),
    Q("medium", "Which is a sensible automated rule?", "Pause an ad if it spends ₹2,000 with no conversions", ["Pause every ad at noon daily and restart at midnight", "Double all budgets every hour", "Delete ads with any conversions"], "Rules protect budget while you're away."),
    Q("hard", "A campaign with a 400% target ROAS keeps spending well under its budget. What is the likely cause and fix?", "The target is too strict and holds bids back; lower it a little", ["The budget is too low for a 400% target, so raise the budget and keep the same target", "Add more negatives", "Pause the campaign"], "Tight targets limit how much Google can bid."),
    Q("hard", "Google gives a ₹500 CPA at current spend. Meta gives ₹350 but its CPA rises as spend grows. How should you split extra budget?", "Shift budget until the next rupee buys similar results on both (marginal CPA)", ["Put all extra budget on Meta for good, since its average CPA is lower than Google's", "Split 50-50 always", "Put all budget on Google"], "Average CPA hides how costs rise with more spend."),
])
QS["s8"] = ("pmreport", [
    Q("easy", "A SaaS company sells HR software to firms with 200+ employees. Which paid channel targets those buyers most precisely?", "LinkedIn Ads", ["Instagram Reels boosts", "YouTube Shorts organic", "SMS blasts"], "LinkedIn targets by job title, company size and industry."),
    Q("easy", "What are Amazon Sponsored Products ads?", "Ads for single products in Amazon search results and product pages", ["TV ads", "Google Search ads that send shoppers to your product listing on Amazon's website", "Email newsletters"], "They capture shoppers already on Amazon."),
    Q("medium", "What should a weekly performance report cover?", "Spend, results, CPA or ROAS vs target, what changed and next actions", ["Only impressions", "Only screenshots", "Every keyword's raw data in a large export, so the client can analyse it themselves"], "Insight and actions, not just numbers."),
    Q("medium", "CPA is steady at ₹400 and the client wants 500 sales next month. What budget does that suggest, if CPA holds?", "₹2,00,000", ["₹20,000 (500 x ₹40)", "₹50,000", "₹4,00,000"], "500 x ₹400. Note CPA often rises with scale.", chk="rs(500 * 400)"),
    Q("easy", "What is programmatic advertising?", "Automated buying of ad space across many sites and apps", ["Buying newspaper and magazine space by phone through a media agency", "Posting on your own page", "Sending SMS"], "Bidding happens in real time."),
    Q("medium", "A client asks why leads dropped this month. What is the best answer?", "Show what changed (budget, CPCs, tracking, season), the cause and the fix", ["Blame the algorithm", "Say it's normal and move on", "Promise double the leads next month so the client stays calm while you investigate"], "Data-backed answers build trust."),
    Q("easy", "Why do retention channels like email, WhatsApp and push matter to performance teams?", "They bring back existing customers at a low cost per order", ["They replace all ads", "They are always free to run at any scale, so no budget is needed", "They only work for B2B"], "Repeat orders lift overall return."),
    Q("medium", "What goes into a media plan for a product launch?", "Goals, audiences, channels, budget split, timeline, creatives and KPIs", ["Only a total budget and the launch date, so the platforms can decide everything else", "Only ad designs", "Only a list of keywords"], "It aligns everyone before money is spent."),
    Q("hard", "With heavy automation like Performance Max and Advantage+, what is the marketer's main job?", "Feed good inputs: accurate conversion data, strong creatives and clear goals", ["Nothing much; the platform does it all, so the marketer mainly approves the invoices", "Only approve invoices", "Set very narrow audiences"], "Automation is only as good as its inputs."),
    Q("hard", "Meta reports ROAS 3 and Google reports ROAS 5, yet total revenue stayed flat while ad spend doubled. What is going on?", "Platforms may be claiming the same sales; check blended business numbers", ["Both platforms are perfect", "Revenue reports from the finance team are always wrong, so trust the platform reports", "Spend more to fix it"], "Each platform credits itself; the business total is the truth."),
])
QS["s9"] = ("pmproj", [
    Q("easy", "What makes a performance marketing project convincing?", "A real campaign, even a small one, with setup, results and what you optimised", ["A list of courses", "A certificate alone", "Screenshots of another agency's big campaign results that you studied and explained"], "Show your decisions and their effect."),
    Q("medium", "Which paid ads project line is strongest?", "Ran ₹5,000 of Meta ads for a bakery with permission; cost per chat fell from ₹42 to ₹18", ["Did Facebook and Google ads for many businesses and know all the main tools very well, with good results", "Know Google Ads", "Interested in marketing"], "Real spend, a test and a measured result."),
    Q("easy", "You have no budget yet. How can you still practise?", "Build complete campaign drafts and practise with the free GA4 demo account", ["Use a past client's ad account without asking, since you only change draft campaigns", "Copy screenshots from YouTube", "Skip practice"], "Drafts and demo data still build real skill."),
    Q("medium", "The interviewer asks about a campaign that failed. What is the best answer?", "Give the numbers, your diagnosis and what you changed next", ["Say none of your campaigns failed, since you always optimised them in time", "Blame the client", "Change the subject"], "Diagnosis is the core skill."),
    Q("hard", "You're given ₹1 lakh for a D2C product launch. What do you do first?", "Clarify goal, margin and break-even CPA, set up tracking, then test", ["Spend it all on day one across every platform, to learn which one works the fastest", "Put it all into one boosted post", "Buy followers first"], "Economics and tracking come before spending."),
])

TASKS = {
    "s1": ["Build a spreadsheet that calculates CTR, CPC, CVR, CPA, ROAS and break-even ROAS from spend, impressions, clicks, conversions, revenue and margin.",
           "Pick 3 Indian D2C brands, find their ads in the Meta Ad Library and note the offer, angle and landing page for each."],
    "s2": ["Build a Search campaign draft for a local coaching centre: 3 ad groups, 15 keywords each with match types, 30 negatives and 2 responsive search ads.",
           "Complete the free Google Ads Search certification on Skillshop."],
    "s3": ["Write a sample product feed in Google Sheets for 20 products with optimised titles, descriptions, prices and attributes.",
           "Plan a Performance Max campaign: goals, asset group with headlines, images and videos, audience signals and brand exclusions."],
    "s4": ["Draft a Meta campaign in Ads Manager (no need to publish) with an objective, broad and lookalike ad sets, Advantage+ placements and 3 creatives.",
           "Write 5 qualifying questions for a Meta instant form for a home loan or edtech lead campaign and explain how each filters junk leads."],
    "s5": ["Write 3 angles (price, convenience, social proof) for one product with a hook, script and caption for each.",
           "Audit a real landing page of a brand you like for message match, speed and form friction, and list 5 improvements."],
    "s6": ["Set up GTM and GA4 on a free site of your own, create a sign-up key event and test it in DebugView.",
           "Make a UTM naming guide and build 10 tagged links for one campaign across Google, Meta, email and WhatsApp."],
    "s7": ["From a made-up 4-week campaign table, find why CPA rose and write a one-page diagnosis with 3 actions.",
           "Write a festive season plan for a D2C brand: budget by week, creatives needed, bid and target changes, and what you'll watch daily."],
    "s8": ["Build a Looker Studio report from sample data showing spend, CPA and ROAS by channel and a blended total.",
           "Write a one-month media plan for a ₹2,00,000 launch with channel split, KPIs and the reason for each choice."],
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
