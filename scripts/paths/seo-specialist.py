#!/usr/bin/env python3
"""SEO Specialist: writes the roadmap and quiz JSON.

python3 scripts/paths/seo-specialist.py            write both files
python3 scripts/paths/seo-specialist.py --verify   also re-check every number question with Python (exact fractions)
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


ROLE = "seo-specialist"
TITLE = "SEO Specialist"

SEOSTART = web("Google Search Central: SEO starter guide", "https://developers.google.com/search/docs/fundamentals/seo-starter-guide")
ESSENTIALS = web("Google Search Essentials", "https://developers.google.com/search/docs/essentials")
GSC = web("Google Search Console help", "https://support.google.com/webmasters/")
SPAM = web("Google Search spam policies", "https://developers.google.com/search/docs/essentials/spam-policies")
GSCYT = yt("Google Search Central", "GoogleSearchCentral")
AHREFS = yt("Ahrefs", "AhrefsCom")

S = []
S.append(step(1, "How search works", "2 weeks",
    [("Core", ["How Google crawls, indexes and ranks", "Search results page features", "Organic vs paid results", "Google Search Essentials and spam policies",
               "Types of SEO: on-page, off-page, technical, local", "Search intent", "Setting up Google Search Console"]),
     ("Advanced", ["Bing Webmaster Tools", "AI Overviews and AI search", "Core updates and how to respond", "E-E-A-T and the quality rater guidelines", "SEO KPIs that matter"])],
    tips(["Read Google's own Search Central docs before any SEO blog.", "Set up Search Console on a small site of your own in week one."],
         ["Believing 'guaranteed number one ranking' offers.", "Chasing every rumour about the algorithm."],
         ["Explaining crawling vs indexing to a client in one minute", "Reading a core update's effect page by page, not site-wide"]),
    [ESSENTIALS, SEOSTART, GSC, GSCYT, AHREFS, yt("Digital Deepak", "DigitalDeepak", "Hindi")],
    note="SEO is learned by doing. Start a small WordPress site now so you have real Search Console data by the time you reach the projects."))
S.append(step(2, "Keyword research", "2 weeks",
    [("Core", ["Seed keywords and brainstorming", "Google Keyword Planner", "Search volume and keyword difficulty", "Long-tail keywords", "Mapping keywords to intent and pages",
               "Competitor keyword gaps", "Google Trends and seasonality"]),
     ("Advanced", ["Keyword clustering", "Regional, Hindi and Hinglish keywords", "Mining People Also Ask and autocomplete", "Keyword cannibalisation",
                   "Prioritising by business value"])],
    tips(["Search every target keyword yourself and look at what ranks.", "Start a new site with long-tail, high-intent keywords."],
         ["Picking keywords only by search volume.", "Two pages chasing the same keyword."],
         ["Finding Hinglish searches your competitors ignore", "A keyword plan tied to the client's revenue"]),
    [web("Google Keyword Planner", "https://ads.google.com/home/tools/keyword-planner/"), web("Google Trends", "https://trends.google.com/"),
     web("Semrush Academy (free courses)", "https://www.semrush.com/academy/"), AHREFS],
    milestone="SEO Intern, SEO Executive Trainee"))
S.append(step(3, "On-page SEO", "2 weeks",
    [("Core", ["Title tags", "Meta descriptions", "Heading structure", "URL structure", "Internal linking", "Image optimisation and alt text", "Content quality and depth"]),
     ("Advanced", ["Structured data (schema)", "Featured snippets", "Content refresh and pruning", "Anchor text", "Duplicate content and canonical tags"])],
    tips(["Fix titles and internal links first; they are quick wins.", "Use JSON-LD for structured data and test it."],
         ["Same title on many pages.", "Hundreds of thin tag and archive pages left indexable."],
         ["Lifting CTR by rewriting titles of pages with many impressions", "Merging three weak posts into one strong guide"]),
    [SEOSTART, web("Intro to structured data (Google Search Central)", "https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data"),
     web("Moz: Beginner's Guide to SEO", "https://moz.com/beginners-guide-to-seo"), yt("Neil Patel", "neilpatel")]))
S.append(step(4, "Technical SEO", "3 weeks",
    [("Core", ["Crawling and robots.txt", "XML sitemaps", "Indexing and noindex", "HTTP status codes: 301, 302, 404, 410, 5xx", "Canonical URLs", "Mobile-first indexing", "HTTPS"]),
     ("Advanced", ["Core Web Vitals: LCP, INP, CLS", "JavaScript SEO basics", "Hreflang for languages and regions", "Site migrations", "Crawl budget and log files"])],
    tips(["Learn to read a page's HTML source and response headers.", "Test every robots.txt change before it goes live."],
         ["Blocking a page in robots.txt when you wanted it out of the index.", "A migration with no redirect map."],
         ["Planning a domain move with zero traffic loss", "Finding why Google picked a different canonical"]),
    [web("Intro to robots.txt (Google Search Central)", "https://developers.google.com/search/docs/crawling-indexing/robots/intro"),
     web("Web Vitals (web.dev)", "https://web.dev/articles/vitals"),
     web("Localized versions of your pages: hreflang (Google)", "https://developers.google.com/search/docs/specialty/international/localized-versions"),
     GSCYT, yt("Chrome for Developers", "ChromeDevs")],
    milestone="SEO Executive, SEO Analyst"))
S.append(step(5, "SEO tools and audits", "2 weeks",
    [("Core", ["Search Console reports", "GA4 for SEO", "Crawling a site with Screaming Frog", "PageSpeed Insights", "Ahrefs or Semrush basics", "Running an SEO audit",
               "Rank tracking"]),
     ("Advanced", ["Looker Studio SEO dashboards", "Regex filters in Search Console", "Spreadsheets for SEO: lookups and pivots", "Chrome DevTools basics",
                   "Prioritising audit fixes"])],
    tips(["Use free tools first: Search Console, PageSpeed Insights and the free Screaming Frog crawl.", "Turn every audit into a short, ranked fix list."],
         ["100-page audits nobody reads.", "Trusting a third-party 'authority score' over real Search Console data."],
         ["A Looker Studio dashboard the client opens every week", "Finding pages with high impressions but low CTR in one filter"]),
    [GSC, web("PageSpeed Insights", "https://pagespeed.web.dev/"), web("Screaming Frog SEO Spider", "https://www.screamingfrog.co.uk/seo-spider/"),
     web("Looker Studio help", "https://support.google.com/looker-studio/"), yt("Measureschool", "MeasureSchool")]))
S.append(step(6, "Off-page SEO and link building", "2 weeks",
    [("Core", ["What backlinks do", "Link quality over quantity", "Digital PR", "Guest posting done right", "Broken link building", "Unlinked brand mentions",
               "Spammy links and link schemes"]),
     ("Advanced", ["Link gap analysis", "Expert quotes for journalists", "Anchor text profile", "nofollow, sponsored and ugc links", "Building linkable assets"])],
    tips(["Earn links with things worth citing: data, tools, guides.", "Write outreach emails that help the other site, not just you."],
         ["Buying bulk backlinks.", "Exact-match anchor text on every link."],
         ["An original survey that gets cited by news sites", "Turning brand mentions into links with one polite email"]),
    [SPAM, web("Ahrefs Academy (free courses)", "https://ahrefs.com/academy"), AHREFS, yt("Neil Patel", "neilpatel")]))
S.append(step(7, "Local and e-commerce SEO", "2 weeks",
    [("Core", ["Google Business Profile", "NAP consistency", "Reviews and replies", "Local citations and directories", "Location pages", "E-commerce category pages",
               "Product page SEO"]),
     ("Advanced", ["Faceted navigation in online stores", "Product schema and Merchant Center basics", "Multi-location brands", "Marketplace listings (Amazon, Flipkart)",
                   "YouTube SEO basics"])],
    tips(["Keep the business name, address and phone exactly the same everywhere.", "Reply to every review, good or bad, within a few days."],
         ["Fake or bought reviews.", "Letting filter URLs create thousands of indexable pages."],
         ["Ranking a 20-branch brand in each city's map results", "Handling discontinued products without losing their links"]),
    [web("Google Business Profile help", "https://support.google.com/business/"), web("Google Merchant Center help", "https://support.google.com/merchants/"),
     web("Schema.org", "https://schema.org/"), yt("Digital Deepak", "DigitalDeepak", "Hindi")]))
S.append(step(8, "Strategy, reporting and AI search", "2 weeks",
    [("Core", ["SEO strategy and roadmap", "Content strategy with writers", "Reporting to clients and managers", "Forecasting traffic", "Working with developers",
               "SEO for startups vs large sites", "Setting expectations"]),
     ("Advanced", ["Optimising for AI answers (AEO, GEO)", "Programmatic SEO", "International SEO", "Using AI tools in SEO work", "Leading an SEO team or agency accounts"])],
    tips(["Report business results first: traffic, leads, sales.", "Write developer tickets with URLs, the fix and how to test it."],
         ["Promising rankings by a date.", "Mass-producing AI pages with no real value."],
         ["Getting your brand cited in AI answers for key questions", "A 6-month roadmap the client signs off in one meeting"]),
    [web("Google Search Quality Rater Guidelines (PDF)", "https://guidelines.raterhub.com/searchqualityevaluatorguidelines.pdf"), SPAM, GSC, AHREFS, yt("Neil Patel", "neilpatel")],
    milestone="SEO Specialist, Senior SEO Executive"))

PROJECTS = [
    {"id": "s9-full-seo-audit", "title": "Full SEO audit",
     "brief": "Audit a real small business website (with the owner's permission): crawl, indexing, on-page, speed and local checks, ending in a ranked list of 15 fixes."},
    {"id": "s9-keyword-research-and-content-plan", "title": "Keyword research and content plan",
     "brief": "For one niche, build a keyword list of 150 terms, cluster them by intent and map them to a 3-month content plan with briefs for 5 pages."},
    {"id": "s9-own-niche-site-with-search-console-data", "title": "Own niche site with Search Console data",
     "brief": "Run a small WordPress site for 2-3 months and show Search Console clicks, impressions and pages indexed, with what you changed along the way."},
    {"id": "s9-local-seo-for-a-local-business", "title": "Local SEO for a local business",
     "brief": "Help a local shop, clinic or cafe set up and improve its Google Business Profile, citations and reviews, and report calls and direction requests before and after."},
]
S.append({"n": 9, "title": "Projects", "time": "6-10 weeks", "milestone": "SEO Executive (fresher)",
          "note": "A project ticks only when you add its report link and the live site link.", "demoLabel": "Live site link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Start the niche site project early; SEO needs time to show results.", "Show real Search Console screenshots with dates."],
                       ["Auditing a business site without permission and sharing its data.", "Claiming traffic you can't show."],
                       ["A before-and-after chart for one page you improved", "A local business owner's quote about the calls they got"]),
          "resources": [GSC, web("Google Business Profile help", "https://support.google.com/business/")], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1-2 weeks",
          "framework": "Goal -> Research -> Audit -> Prioritise -> Fix -> Measure -> Report",
          "groups": groups(10, [("Rounds", ["SEO fundamentals questions", "Keyword research task", "Website audit task", "Technical SEO scenarios",
                                            "Reporting and metrics questions", "Explaining your own projects"])]),
          "tips": tips(["Practise auditing any site out loud in 10 minutes.", "Explain each project with the framework and real numbers."],
                       ["Talking only about tools, not results.", "Promising rankings in a timeline."],
                       ["Explaining a traffic drop you investigated", "Asking what success looks like for the team in 6 months"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

LINE = "Help websites show up higher on Google: how search works, keyword research, on-page and technical SEO, tools and audits, link building, local and e-commerce SEO, reporting and AI search. 10 steps, {topics} topics, practice questions in every step."
MOTTO = "Help the searcher first; rankings follow."
LEVELS = [
    {"id": "fresher", "label": "Fresher", "who": "Any graduate or student comfortable with computers and English", "time": "4-6 months"},
    {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in digital marketing or content writing", "time": "2-3 months", "quick": ["s1", "s2"]},
    {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already does SEO for sites or clients", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
]
TIP = "Tip for freshers: also apply for SEO Executive, SEO Analyst Trainee, Digital Marketing Executive and SEO Content Writer roles. A small site of your own with real Search Console data is the best proof."
FINISH = ["Explain how Google crawls, indexes and ranks pages", "Research and map keywords to the right pages", "Fix on-page and technical SEO issues",
          "Run audits with Search Console, GA4 and a crawler", "Earn links and grow local and e-commerce visibility", "Report results and plan SEO for AI search"]

QS = {}
QS["s1"] = ("searchbasics", [
    Q("easy", "In what order does Google handle a web page?", "Crawl, index, then rank and serve", ["Rank, crawl, then index", "Index the site first, then rank it, then crawl for changes", "Serve, crawl, then rank"], "Google must find (crawl) and store (index) a page before it can rank it."),
    Q("easy", "How are organic results different from paid results in Google?", "Organic results are earned; ads are labelled Sponsored and paid per click", ["Organic results always sit above the ads, and Google charges for them by impression", "Paid results never get clicks", "There is no difference"], "SEO works on organic results; paid search is a separate channel."),
    Q("easy", "Earning links from other websites is part of which type of SEO?", "Off-page SEO", ["On-page SEO", "Technical SEO", "Local SEO"], "Off-page work happens outside your site, like links and mentions."),
    Q("medium", "Someone searches 'nm7 login'. What is the search intent?", "Navigational", ["Informational", "Commercial investigation", "Transactional"], "They want to reach one specific site or page."),
    Q("medium", "What does Google Search Essentials cover?", "Technical requirements, spam policies and key best practices", ["How to buy ads", "Social media rules", "A full list of Google's ranking factors with the exact weight of each one"], "It's Google's own baseline for being eligible to show in Search."),
    Q("easy", "Which tool should you set up first for a new website's SEO?", "Google Search Console, with site ownership verified", ["A paid backlink package to give the site authority from day one", "A social media scheduler", "A video editor"], "Search Console shows how Google sees and indexes your site."),
    Q("medium", "Which 'E' did Google add to its quality rater guidelines in 2022, making E-A-T into E-E-A-T?", "Experience", ["Engagement", "Effectiveness", "Exposure"], "First-hand experience, like actually using a product, now counts."),
    Q("medium", "What are AI Overviews in Google Search?", "AI-written summaries at the top of some results, with links to sources", ["Paid ads written by Google's AI and shown above the normal search results", "A Search Console report", "A browser plugin"], "Being cited as a source there is a new SEO goal."),
    Q("hard", "After a Google core update, traffic falls 30% across many pages. What is the best first step?", "Compare which pages and queries fell, study who gained, and improve quality", ["Buy backlinks quickly to make up the lost authority before rankings fall any further", "Change every title tag tonight", "Delete half the site at once"], "Core updates reassess quality; quick hacks don't fix that."),
    Q("hard", "Which KPI best shows SEO's business value for an online store?", "Revenue or conversions from organic search", ["Number of keywords you track", "A third-party domain authority score from a paid SEO tool", "Average word count of blog posts"], "Tie SEO to the business outcome, not vanity numbers."),
])
QS["s2"] = ("keywords", [
    Q("easy", "Which is a long-tail keyword?", "laptop for engineering students under 50000", ["laptop", "laptops", "laptop price"], "Long-tail keywords are longer and more specific, with clearer intent."),
    Q("easy", "Which free Google tool gives search volume ranges for keywords?", "Google Keyword Planner", ["Google Docs", "Google Calendar Insights", "Google Keep"], "It's inside Google Ads and free to use."),
    Q("medium", "What does keyword difficulty mean?", "How hard it is to reach the top results, judged by the pages already ranking", ["How many letters the keyword has", "How hard it is to spell", "The cost of the keyword in Google Ads, shown as the average price per click"], "Tools estimate it mostly from the links of top pages."),
    Q("medium", "What is Google Trends most useful for in keyword research?", "Seeing seasonal interest, like 'rakhi gifts' rising before the festival", ["Getting exact monthly search volumes for every keyword, down to the last search", "Checking backlinks", "Finding broken pages"], "Plan and publish content before the peak."),
    Q("easy", "What does mapping keywords to intent mean?", "Matching each keyword to the page type that fits, like a guide or a product page", ["Putting all the important keywords on the home page so it ranks for everything at once", "Sorting keywords alphabetically", "Translating keywords"], "The right page type is what Google wants to show."),
    Q("medium", "What is keyword cannibalisation?", "Several of your own pages target the same keyword and compete", ["A competitor copying your keywords and content so that their pages rank above yours", "Using too few keywords", "Keywords that are banned"], "Merge or differentiate the pages."),
    Q("easy", "How does the People Also Ask box help keyword research?", "It shows real questions people ask that your content can answer", ["It shows your ad spend", "It lists your backlinks", "It shows your site's average rank in Google Maps for each city"], "Use those questions as headings or FAQs."),
    Q("medium", "Which keyword should a skin clinic in Kukatpally, Hyderabad target first?", "dermatologist in Kukatpally", ["skin", "what is skin", "history of dermatology in India"], "Local, high intent and close to what brings patients."),
    Q("hard", "A new site can target keyword A (10,000 searches, very hard, informational) or B (900 searches, easy, strong buying intent for its product). Which first?", "B, because it can rank sooner and is closer to sales", ["A, because a bigger search volume always brings more traffic and sales", "Neither; wait a year", "Both on the same page"], "New sites win long-tail, high-intent terms first."),
    Q("hard", "A keyword gets 12,000 searches a month. If you rank third and get about 10% of clicks, roughly how many visits a month is that?", "1200", ["120", "12000", "3600"], "12,000 x 10% = 1,200.", chk="12000 * F(10, 100)"),
])
QS["s3"] = ("onpage", [
    Q("easy", "Where is the title tag, and where does it usually show?", "In the page's <title> element; it often shows as the headline in results", ["In the footer", "Only in the URL", "In the image alt text of the main image, where it shows when the image fails to load"], "A clear title helps both ranking and clicks."),
    Q("easy", "What is the common best practice for H1 headings?", "One clear H1 that describes the main topic of the page", ["No headings at all", "Every line as an H1, so Google treats all of it as important", "The H1 only in the footer"], "One main heading makes the page structure clear."),
    Q("easy", "Which URL is the most SEO-friendly?", "/blog/gst-registration-process", ["/p?id=8823&x=1", "/blog/post/2026/12/06/untitled-1", "/BLOG/GST_REGISTRATION_Process_FINAL"], "Short, readable, lowercase words with hyphens."),
    Q("medium", "What does a canonical tag tell Google?", "Which URL is the preferred one among duplicate or similar pages", ["Which page was published most recently, so that Google crawls it before older ones", "Which page has ads", "Which page to delete"], "Google treats it as a strong hint, not a rule."),
    Q("medium", "Which structured data format does Google recommend?", "JSON-LD", ["Meta keywords", "RSS", "CSV"], "JSON-LD sits in a script block and is easy to maintain."),
    Q("medium", "Which anchor text is most helpful for an internal link?", "GST registration checklist", ["click here to read more", "this", "read more"], "Descriptive anchors tell users and Google what the linked page is about."),
    Q("easy", "What does image optimisation include?", "Compressing images and using descriptive file names and alt text", ["Using the largest, highest-quality file possible so images look sharp on every screen", "Putting text only inside images", "Removing all images"], "Faster pages and better image search visibility."),
    Q("medium", "A blog has 200 tag pages, each with one post and no unique text. What should you do?", "Noindex or remove them and keep only useful tag pages", ["Create 200 more", "Add the same intro paragraph to each so none of them look thin", "Submit them all for indexing"], "Thin pages waste crawling and add little value."),
    Q("hard", "You added FAQ schema to a SaaS company's blog posts, but no FAQ rich results appear. What is the likely reason?", "Since 2023, Google shows FAQ rich results mainly for authoritative government and health sites", ["JSON-LD doesn't support FAQ markup, so the schema must be rewritten as Microdata first", "FAQs must be in the footer", "Schema only works on home pages"], "Valid markup doesn't guarantee a rich result."),
    Q("hard", "A store has separate red and blue pages for one shirt with identical text. What is the best fix?", "Use one product page with colour options, or canonical the variants to it", ["Noindex all three pages", "Copy the text to more colour pages", "Block both colour pages in robots.txt so Google only crawls the main category page"], "Consolidate signals on one URL."),
])
QS["s4"] = ("techseo", [
    Q("easy", "What does robots.txt do?", "Tells crawlers which paths on the site they may crawl", ["Removes pages from Google's index instantly when you add them to it", "Speeds up the site", "Adds pages to the sitemap"], "It controls crawling, not indexing."),
    Q("easy", "What does a 301 status code mean?", "A permanent redirect", ["Page not found", "The server is temporarily overloaded", "A temporary redirect"], "301 passes users and signals to the new URL."),
    Q("easy", "What is an XML sitemap?", "A file listing the URLs you want search engines to find", ["A map of your office", "A list of all the backlinks pointing to your site from other domains", "A design file"], "Submit it in Search Console."),
    Q("medium", "How do you keep a page out of Google's index?", "Add a noindex tag and let Google crawl the page so it sees it", ["Block it in robots.txt, which stops Google from ever showing it in search results", "Remove it from the sitemap only", "Make the font smaller"], "If crawling is blocked, Google never sees the noindex."),
    Q("medium", "What does mobile-first indexing mean?", "Google mainly uses the mobile version of pages for indexing and ranking", ["Only mobile apps are indexed", "Desktop sites are banned", "Mobile-friendly pages always rank above desktop pages, whatever their content"], "Make sure the mobile page has the full content."),
    Q("medium", "What does INP, a Core Web Vital, measure?", "How quickly the page responds to taps, clicks and key presses", ["How many images a page has", "How long the URL is", "How many internal and external links point to the page from across the web"], "INP replaced FID in March 2024."),
    Q("easy", "What is a good Largest Contentful Paint (LCP) time?", "2.5 seconds or less", ["10 seconds or less", "30 seconds or less", "Exactly 5 seconds on a 4G connection"], "LCP measures how fast the main content loads."),
    Q("medium", "What is hreflang used for?", "Telling Google which language or regional version to show, like en-IN or hi-IN", ["Speeding up pages for visitors in other countries by serving them from a nearer server", "Marking paid links", "Blocking crawlers"], "Each version should link to the others, with return links."),
    Q("hard", "A URL blocked in robots.txt still shows in Google with 'No information is available for this page'. Why, and what is the fix?", "Google indexed the URL from links without crawling it; allow crawling and add noindex", ["It's a bug; wait a week", "Add more Disallow lines for that URL and its folders, and wait for Google to drop it", "Delete the sitemap"], "robots.txt blocks crawling, not indexing."),
    Q("hard", "What is the single most important step in moving a site to a new domain?", "Map every old URL to its new one with 301 redirects, then monitor", ["Redirect every old URL to the new home page so no visitor ever sees an error page", "Launch first and fix redirects later", "Use 302 redirects for all pages"], "A one-to-one redirect map keeps rankings and links."),
])
QS["s5"] = ("seotools", [
    Q("easy", "A page got 450 clicks from 15,000 impressions in Search Console. What is its CTR?", "3%", ["30%", "0.3%", "33%"], "CTR = clicks / impressions = 450 / 15,000.", chk="pct(F(450, 15000))"),
    Q("easy", "What does the Search Console Performance report show?", "Queries, clicks, impressions, CTR and average position from Google", ["Your Google Ads spend, cost per click and conversions for each campaign", "Social media followers", "Server electricity use"], "It is real Google data for your site."),
    Q("medium", "What is a crawler like Screaming Frog used for?", "Crawling a site like a search engine to find broken links, redirects and more", ["Buying and building backlinks automatically from other sites in your niche", "Writing articles", "Running ads"], "It shows site-wide issues in one crawl."),
    Q("medium", "What can the URL Inspection tool in Search Console do?", "Show how Google indexed a URL and request indexing after a fix", ["Guarantee a ranking", "Delete competitors' pages", "Change the title Google shows for your page in results directly and instantly"], "Useful after fixing or publishing important pages."),
    Q("easy", "What does PageSpeed Insights show for a URL?", "Core Web Vitals field data and lab performance suggestions", ["Backlink counts and referring domains for the URL", "Keyword volumes", "Ad costs"], "It's free from Google."),
    Q("medium", "Organic sessions grew from 8,000 to 10,000 a month. What is the growth?", "25%", ["20%", "2%", "80%"], "(10,000 - 8,000) / 8,000 = 25%.", chk="pct(F(10000 - 8000, 8000))"),
    Q("medium", "In the Page indexing report, what does 'Discovered - currently not indexed' mean?", "Google knows the URL but hasn't crawled it yet", ["The page is penalised", "The page is indexed and ranking, but gets no clicks", "The page is blocked by a password"], "Improve internal links and page value so Google prioritises it."),
    Q("easy", "What does GA4 add to SEO work?", "What organic visitors do on the site, like engagement and conversions", ["Keyword difficulty scores and search volumes for the queries you target", "Backlink lists", "Crawl errors"], "Search Console shows the search side; GA4 shows on-site behaviour."),
    Q("hard", "Your audit finds 40 issues and the developer has two days. How do you prioritise?", "By impact and effort: high-impact, low-effort fixes on key pages first", ["Alphabetically", "Fix the easiest 40 issues in order, whatever their impact, so the list gets shorter", "Send all 40 at once with no order"], "A ranked list gets the most value from limited time."),
    Q("hard", "A store gets 20,000 organic sessions a month, converts 1.5% and has a ₹2,000 average order. What monthly revenue comes from organic search?", "₹6,00,000", ["₹60,000", "₹30,000", "₹4,00,000"], "20,000 x 1.5% = 300 orders; 300 x ₹2,000.", chk="rs(20000 * F(15, 1000) * 2000)"),
])
QS["s6"] = ("links", [
    Q("easy", "Why do backlinks matter for SEO?", "Links from trusted, relevant sites act like votes for a page's importance", ["They change how your site looks and loads, which improves the user experience", "They lower hosting costs", "They replace content"], "Quality and relevance matter more than count."),
    Q("easy", "Which is more valuable?", "One link from a respected industry news site", ["100 links from spammy directories", "50 links from unrelated foreign blogs", "Links in your own site's footer pointing to every page"], "One relevant, trusted link beats many weak ones."),
    Q("medium", "A blogger is paid to link to your site. How should the link be marked?", "rel=\"sponsored\" (or nofollow)", ["rel=\"canonical\"", "No marking is needed if the content is good", "rel=\"alternate\""], "Paid links that pass ranking signals break Google's spam policies."),
    Q("medium", "What is broken link building?", "Finding broken links on other sites and offering your page instead", ["Breaking competitors' links", "Removing your own links", "Linking to 404 pages on purpose so Google sees you are helping clean up the web"], "You help the site owner and earn a link."),
    Q("easy", "An article names your brand but doesn't link to you. What can you do?", "Politely ask the author to add a link to the relevant page", ["Ask them to delete the article", "Report the article as spam so Google gives your brand the credit", "Ignore it forever"], "Unlinked mentions are easy link wins."),
    Q("medium", "Which is a digital PR idea that earns links?", "Publishing original data, like a survey of 1,000 freelancers, that journalists cite", ["Buying a press release package that places your link on 500 news sites at once", "Commenting your link on blogs", "Swapping links with every site you know"], "Newsworthy data gets natural coverage."),
    Q("easy", "What is a linkable asset?", "A resource people want to cite, like a free tool or original research", ["A paid link placed on a popular blog that points to your product page", "A hidden page", "A company's logo file"], "Useful assets attract links over time."),
    Q("medium", "When is Google's disavow tool usually needed?", "Rarely; mainly for spammy links you can't remove, especially after a manual action", ["Every week for every site, so that Google ignores any links you didn't build yourself", "To remove your own pages", "To improve page speed"], "Most sites never need it."),
    Q("hard", "An agency offers 500 backlinks for ₹5,000. What is the main risk?", "They are likely spammy link-scheme links that can bring a manual action", ["None at all; more links always help, and Google can't tell where links come from", "The site will load faster", "Google will rank you first"], "Cheap bulk links are a classic link scheme."),
    Q("hard", "What is link gap analysis?", "Finding sites that link to several competitors but not to you", ["Measuring the space between links on a page so that users don't tap the wrong one", "Counting your internal links", "Checking broken images"], "These sites already link to your topic."),
])
QS["s7"] = ("localseo", [
    Q("easy", "A bakery in Indore wants to appear in Google Maps results. What matters most to start?", "A verified Google Business Profile with correct details and category", ["A long blog about the history of baking, to show Google the bakery is an expert", "Buying backlinks", "A new logo"], "The profile powers the map results."),
    Q("easy", "In local SEO, what does NAP stand for?", "Name, Address, Phone number", ["Name, Area, Pincode and Landmark", "Number, Ads, Price", "Network, Address, Page"], "Keep it identical on your site and all listings."),
    Q("medium", "How should a business reply to a negative Google review?", "Politely, with an apology and an offer to fix it offline", ["Argue in public", "Ask friends to post good reviews so the bad one gets pushed down the list quickly", "Ignore all reviews"], "Others read the reply more than the review."),
    Q("medium", "A brand has 20 stores in different cities. What is the right setup?", "One Business Profile per store and a unique page for each location", ["One profile for all 20 stores, with every store's address listed in the description", "No website pages", "The same text copied on 20 pages"], "Each location ranks on its own."),
    Q("easy", "What helps a product page rank?", "A unique description, clear title, good images, reviews and schema", ["The maker's official description copied exactly, since it is the most accurate one", "No price shown", "Only a video"], "Unique, useful product pages beat copied ones."),
    Q("medium", "Why can faceted navigation in an online store hurt SEO?", "Filter combinations create thousands of near-duplicate URLs", ["Filters slow typing", "Filters remove products", "Google can't read prices or sizes inside filters, so products drop out of results"], "Control which filter pages can be indexed."),
    Q("easy", "Why should a business avoid fake reviews?", "They break Google's policies and can get the profile restricted", ["They are too expensive", "Google requires at least 1,000 real reviews first, and fake ones reset the count to zero", "They lower page speed"], "Ask real customers instead."),
    Q("medium", "What is Google Merchant Center used for?", "Uploading a product feed so products can show in Google Shopping", ["Writing blog posts", "Tracking backlinks", "Running email campaigns to past customers with products from your online store"], "Feeds need correct prices, stock and images."),
    Q("hard", "A business moved, but the old address still shows on JustDial and other directories. Why fix it?", "Mixed NAP details confuse customers and weaken local trust signals", ["Directories don't matter at all", "Google ignores addresses on directories, but customers may complain if they are wrong", "Only the phone number matters"], "Consistency across the web supports local rankings."),
    Q("hard", "A product is discontinued for good, but its page has strong backlinks. What is the best action?", "301 redirect it to the closest relevant product or category", ["Return a 404 and do nothing, since Google will move the links to other pages", "Keep it live with 'out of stock' forever with no options", "Redirect it to the home page"], "A relevant redirect keeps users and link value."),
])
QS["s8"] = ("seostrategy", [
    Q("easy", "What should an SEO report to a client lead with?", "Business results like organic leads or sales, what changed and next steps", ["A full list of every tool used and every task done, with hours spent on each", "Raw crawl data", "Your working hours"], "Clients care about outcomes."),
    Q("easy", "How quickly does SEO usually show results?", "Usually over months, so set expectations and show progress along the way", ["Always within 24 to 48 hours, once Google has crawled the changes on the site", "Never", "Only after paying Google"], "Honest timelines build trust."),
    Q("medium", "How should you hand an SEO fix to a developer?", "A clear ticket with the issue, affected URLs, the fix and how to test it", ["A one-line WhatsApp message", "A 100-page audit with every issue found, so they can decide what to fix first", "A screenshot with no notes"], "Clear tickets get done faster."),
    Q("medium", "What is programmatic SEO?", "Building many pages from a template and data, only where each is genuinely useful", ["Buying links automatically with code and scripts, so the site grows authority faster", "Hiding text from users", "Running ads automatically"], "Without unique value it becomes thin, scaled content."),
    Q("easy", "What should an SEO give a writer?", "A brief with keyword, intent, outline, questions and internal links", ["Only the keyword", "A competitor's top-ranking article to copy and reword, so the structure is proven", "A word count and nothing else"], "Good briefs mean fewer rewrites."),
    Q("medium", "How can a brand improve its chances of being cited in AI answers?", "Clear, factual answers, strong E-E-A-T and mentions on trusted sites", ["Hiding extra text that only AI bots can read, so they quote the brand more often", "Stuffing keywords", "Blocking all crawlers"], "The same quality signals help in AI search."),
    Q("easy", "What is an SEO roadmap?", "A prioritised plan of tasks over months, with owners and expected impact", ["A map of the office", "A list of competitors and their rankings for every keyword", "A logo guide"], "It turns an audit into action."),
    Q("medium", "A site gets 5,000 visits a month and grows 8% each month. About how many visits after two months?", "5832", ["5800", "5400", "6000"], "5,000 x 1.08 x 1.08 = 5,832 (growth compounds).", chk="5000 * F(108, 100) ** 2"),
    Q("hard", "A new online shoe store wants to rank first for 'shoes' within a month. What is the best response?", "Explain it's unrealistic and propose long-tail targets with a timeline", ["Promise it to win the client, then buy links to get as close as possible in a month", "Buy links to try", "Refuse the client"], "Honest plans keep clients; broken promises lose them."),
    Q("hard", "A client wants to publish 1,000 AI-written blog posts in one week. What is the main risk?", "Low-value mass pages can break Google's scaled content abuse policy", ["None; more pages always rank better, and Google can't detect content written by AI", "The site will become faster", "AI text can't be indexed"], "Google judges value, not who or what wrote it."),
])
QS["s9"] = ("seoproj", [
    Q("easy", "What makes an SEO project convincing in an interview?", "A real site with dated Search Console data before and after", ["A list of tools you have heard of", "Screenshots of a tool's authority score rising, with a list of tools you have used", "A certificate alone"], "Real data and actions are proof."),
    Q("medium", "Which SEO project line is strongest?", "Audited a local clinic's site with permission; monthly clicks rose from 120 to 310 in 3 months", ["Did complete SEO for many websites and know all the main tools like Ahrefs, Semrush and Search Console", "Know Ahrefs and Semrush", "Passionate about Google"], "Specific actions and measured results."),
    Q("easy", "What should you do before auditing a business's site for a project you will share?", "Get the owner's permission and don't share their private data", ["Nothing; websites are public", "Log in to their analytics with a shared password to get the most accurate data", "Post their data online"], "Respect clients' data, even in practice work."),
    Q("medium", "The interviewer asks why your site's traffic grew. What is the best answer?", "Show which pages and queries grew and link them to specific changes", ["Say SEO is magic", "Say you don't know", "Credit it to luck and Google updates, since SEO results can't really be explained"], "Clear cause and effect, honestly stated."),
    Q("hard", "Your test site got almost no traffic after two months. How should you present it?", "Honestly: what you did, what the data showed and what you'd change", ["Hide the project", "Make up numbers", "Blame Google's latest update, since new sites are held back for the first few months"], "Showing how you learn from data is valuable in SEO."),
])

TASKS = {
    "s1": ["Set up a free WordPress or Blogger site, verify it in Google Search Console and submit a sitemap.",
           "Search 10 queries of different intents and note the results page features (ads, AI Overview, map pack, People Also Ask, videos) for each."],
    "s2": ["Build a 100-keyword list for a local business using Keyword Planner, autocomplete and People Also Ask, with volume, intent and target page.",
           "Group your keywords into 8-10 clusters and choose one page to target for each cluster."],
    "s3": ["Rewrite titles, meta descriptions and headings for 10 pages of your site or a sample site, and add internal links between related pages.",
           "Add JSON-LD structured data (Article or LocalBusiness) to one page and test it with Google's Rich Results Test."],
    "s4": ["Write a robots.txt and check your sitemap, then find and fix every 404 and redirect chain on your site.",
           "Test 5 pages in PageSpeed Insights, note LCP, INP and CLS, and fix at least one issue (image size, layout shift)."],
    "s5": ["Crawl a site with the free Screaming Frog crawl and list missing titles, duplicate titles, broken links and redirect chains.",
           "Build a Looker Studio dashboard from Search Console showing clicks, impressions, CTR and top pages by month."],
    "s6": ["Find 20 link opportunities for a niche (resource pages, unlinked mentions, broken links) and write a personalised outreach email for 3 of them.",
           "Plan one linkable asset for a niche (a calculator, checklist or small survey) with the angle you'd pitch to journalists."],
    "s7": ["Help a local business (with permission) improve its Google Business Profile: categories, hours, photos, services and replies to recent reviews.",
           "Audit an online store's category and product pages for unique text, titles, schema and filter URLs, and write 10 fixes."],
    "s8": ["Write a 6-month SEO roadmap for a made-up business with tasks, owners, effort and expected impact.",
           "Write a one-page monthly SEO report for your own site: results, what changed, what you learned and next month's plan."],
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
