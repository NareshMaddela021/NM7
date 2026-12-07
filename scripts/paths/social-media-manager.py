#!/usr/bin/env python3
"""Social Media Manager: writes the roadmap and quiz JSON.

python3 scripts/paths/social-media-manager.py            write both files
python3 scripts/paths/social-media-manager.py --verify   also re-check every number question with Python (exact fractions)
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


ROLE = "social-media-manager"
TITLE = "Social Media Manager"

BLUEPRINT = web("Meta Blueprint (free courses)", "https://www.facebook.com/business/learn")
LILABS = web("LinkedIn Marketing Labs (free)", "https://training.marketing.linkedin.com/")
YTCREATORS = web("YouTube Creators (official)", "https://www.youtube.com/creators/")
IGCREATORS = web("Instagram for Creators (official)", "https://creators.instagram.com/")
METAHELP = web("Meta Business Help Centre", "https://www.facebook.com/business/help")
ASCI = web("ASCI: advertising code and influencer guidelines", "https://www.ascionline.in/")

S = []
S.append(step(1, "Social media basics and platforms", "1-2 weeks",
    [("Core", ["How the main platforms differ (Instagram, YouTube, LinkedIn, Facebook, X, WhatsApp)", "Business and creator accounts", "Organic vs paid social",
               "Audiences and personas", "Brand voice on social", "How feed algorithms work", "Social media roles in brands and agencies"]),
     ("Advanced", ["Regional platforms and languages (ShareChat, Moj, Josh)", "Social commerce", "Community guidelines and platform policies", "Social for B2B vs B2C",
                   "Career path to social media manager"])],
    tips(["Follow 10 brands you admire on each platform and note what they post and why it works.", "Switch your own Instagram to a professional account to see insights."],
         ["Treating every platform the same.", "Chasing followers instead of the brand's goals."],
         ["Explaining why one brand does well on LinkedIn but not on Instagram", "Spotting a regional audience your competitors ignore"]),
    [BLUEPRINT, LILABS, YTCREATORS, yt("Think Media", "ThinkMediaTV"), yt("Digital Deepak", "DigitalDeepak", "Hindi")],
    note="Run a page of your own from week one (a hobby, your city's food, study tips). Real posts and real numbers teach faster than any course."))
S.append(step(2, "Content strategy and planning", "2 weeks",
    [("Core", ["Social media goals and KPIs", "Content pillars", "Content calendars", "Formats: Reels, carousels, Stories, Shorts, posts", "Spotting trends",
               "Moment marketing: festivals and cricket", "Captions and hooks"]),
     ("Advanced", ["Campaign planning", "Repurposing across platforms", "Hashtag and keyword strategy", "Series and recurring formats", "Competitor benchmarking"])],
    tips(["Plan a month ahead but keep slots free for trends.", "Write the hook first; if it isn't strong, the post won't be seen."],
         ["Posting daily with no plan or pillars.", "Jumping on sensitive news for marketing."],
         ["A recurring series followers wait for", "A festive campaign planned and approved weeks early"]),
    [web("HubSpot Academy (free social media courses)", "https://academy.hubspot.com/"), web("Hootsuite Academy", "https://education.hootsuite.com/"),
     yt("HubSpot", "HubSpot"), yt("GaryVee", "garyvee")],
    milestone="Social Media Intern, Social Media Executive Trainee"))
S.append(step(3, "Creating content", "3 weeks",
    [("Core", ["Canva basics", "Shooting short videos on a phone", "Editing short videos on a phone", "Thumbnails and covers", "Design basics: layout, colour, fonts",
               "Writing carousels", "Audio and trending sounds"]),
     ("Advanced", ["Brand kits and templates", "Subtitles and accessibility", "Briefing designers and video editors", "AI tools for content", "Copyright and music licensing"])],
    tips(["Shoot in natural light with clean audio; that beats an expensive camera.", "Build templates so posts look like one brand."],
         ["Slow intros and logos in the first seconds of a video.", "Using film songs in brand posts without a licence."],
         ["A Reel that keeps most viewers past three seconds", "A carousel people save and share"]),
    [web("Canva Design School", "https://www.canva.com/designschool/"), IGCREATORS, yt("Think Media", "ThinkMediaTV"), yt("Created by Koko", "createdbykoko")]))
S.append(step(4, "Platform deep dives", "2-3 weeks",
    [("Core", ["Instagram growth: Reels, Stories, collabs", "LinkedIn for brands and founders", "YouTube channels and Shorts", "Facebook pages and groups",
               "WhatsApp Business and Channels", "X for news and customer care", "Best posting times from your own data"]),
     ("Advanced", ["LinkedIn newsletters and company pages", "YouTube search and playlists", "Instagram broadcast channels", "Pinterest for niches",
                   "Sizes and specs for each platform"])],
    tips(["Make content native to each platform instead of cross-posting the same file.", "Use each platform's own analytics to find your best days and times."],
         ["Horizontal videos in vertical feeds.", "Ignoring LinkedIn for B2B brands."],
         ["A founder's LinkedIn that brings inbound leads", "A WhatsApp channel that drives repeat orders"]),
    [IGCREATORS, LILABS, YTCREATORS, web("WhatsApp Business", "https://business.whatsapp.com/"), yt("Think Media", "ThinkMediaTV")],
    milestone="Social Media Executive"))
S.append(step(5, "Community management and social listening", "1-2 weeks",
    [("Core", ["Replying to comments and DMs", "Response time and tone", "Handling complaints in public", "Crisis communication basics", "Social listening",
               "Moderation and spam", "User-generated content"]),
     ("Advanced", ["Escalation workflows", "Brand safety", "Dealing with trolls", "Social customer support tools", "Building communities: groups and channels"])],
    tips(["Reply in the brand's voice, fast and kind, even to tough comments.", "Agree a crisis plan and contacts before you need them."],
         ["Arguing with customers in public.", "Deleting genuine complaints."],
         ["Turning an angry customer into a fan in public", "Catching a problem early through listening"]),
    [METAHELP, web("HubSpot Academy: customer service (free)", "https://academy.hubspot.com/courses/customer-service"), yt("HubSpot", "HubSpot")]))
S.append(step(6, "Influencer and creator marketing", "2 weeks",
    [("Core", ["Types of influencers: nano to mega", "Finding and vetting creators", "Briefs for creators", "Pricing and barter deals", "ASCI disclosure rules",
               "Contracts and usage rights", "Measuring influencer results"]),
     ("Advanced", ["Spotting fake followers", "Long-term ambassador programmes", "UGC creators vs influencers", "Regional language creators", "Employee advocacy"])],
    tips(["Pick creators by audience fit and engagement, not follower count.", "Put disclosure and usage rights in every agreement."],
         ["Paying for reach without checking audience quality.", "Scripting creators so tightly their content feels fake."],
         ["A regional creator campaign that beats a celebrity post", "Reusing creator content as ads with proper rights"]),
    [ASCI, web("Department of Consumer Affairs (endorsement guidelines)", "https://consumeraffairs.nic.in/"), yt("Digital Deepak", "DigitalDeepak", "Hindi")],
    note="In India, paid or gifted promotions must be clearly disclosed. Learn the ASCI influencer guidelines before running any creator campaign."))
S.append(step(7, "Paid social basics", "2 weeks",
    [("Core", ["Boosting vs Ads Manager", "Campaign objectives", "Audiences: custom, lookalike, interest", "Budgets and bidding basics", "Ad creatives for social",
               "Meta Pixel basics", "Reading ad results"]),
     ("Advanced", ["LinkedIn Ads basics", "YouTube ads basics", "A/B testing creatives", "Retargeting people who engaged", "Working with performance marketers"])],
    tips(["Start with a small daily budget and one clear objective.", "Test creatives before you scale the budget."],
         ["Boosting every post with no goal.", "Showing the same ad to a tiny audience again and again."],
         ["Turning your best organic post into a winning ad", "Retargeting Reel viewers with an offer"]),
    [BLUEPRINT, METAHELP, LILABS, yt("Surfside PPC", "SurfsidePPC")]))
S.append(step(8, "Analytics, reporting and leadership", "2 weeks",
    [("Core", ["Native analytics: Meta Business Suite, YouTube Studio, LinkedIn", "Reach, impressions and engagement rate", "Follower growth vs quality",
               "UTM links and website traffic", "Monthly social media reports", "Scheduling tools", "Social media budgets"]),
     ("Advanced", ["Social ROI and conversions", "Looker Studio dashboards", "Managing clients in an agency", "Leading a content team", "Social media policy for employees"])],
    tips(["Report on the goal first, then the supporting numbers.", "Explain why a post did well or badly, not just the numbers."],
         ["Reporting only followers and likes.", "Links without UTM tags."],
         ["Showing sales that came from social", "A monthly report a busy founder reads in two minutes"]),
    [web("YouTube Help (YouTube Studio analytics)", "https://support.google.com/youtube/"), web("Google Analytics 4 help centre", "https://support.google.com/analytics/"),
     web("Looker Studio help", "https://support.google.com/looker-studio/"), yt("Measureschool", "MeasureSchool")],
    milestone="Social Media Manager, Senior Social Media Executive"))

PROJECTS = [
    {"id": "s9-social-audit-and-strategy", "title": "Social media audit and strategy",
     "brief": "Audit a local brand's social pages (posts, formats, engagement, competitors) and write a 3-month strategy with goals, pillars and KPIs."},
    {"id": "s9-30-day-content-calendar", "title": "30-day content calendar",
     "brief": "Plan 30 days of content for a made-up D2C brand across Instagram and LinkedIn, and create 12 of the posts (Reels, carousels, Stories) yourself."},
    {"id": "s9-grow-your-own-page", "title": "Grow your own page",
     "brief": "Run a niche page for 60 days with 3 or more posts a week, and show follower, reach and engagement charts with what you learned."},
    {"id": "s9-creator-campaign-plan", "title": "Creator campaign plan",
     "brief": "Plan a creator campaign for a made-up brand: goal, a shortlist of 10 creators with reasons, a brief, budget in rupees, disclosure and how you'll measure it."},
]
S.append({"n": 9, "title": "Projects", "time": "6-8 weeks", "milestone": "Social Media Executive (fresher)",
          "note": "A project ticks only when you add its document link and a live page or posts link.", "demoLabel": "Live page or posts link",
          "projects": PROJECTS, "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in PROJECTS]}],
          "tips": tips(["Start the 60-day page project early so the numbers have time to grow.", "Show analytics screenshots with dates."],
                       ["Bought followers or engagement pods.", "Using real brands' logos as if they were your clients."],
                       ["A post that went far beyond your usual reach, explained", "A local business owner's feedback on your work"]),
          "resources": [web("Canva Design School", "https://www.canva.com/designschool/"), BLUEPRINT], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "1 week",
          "framework": "Goal -> Audience -> Pillars -> Create -> Publish -> Engage -> Measure",
          "groups": groups(10, [("Rounds", ["Brand and platform knowledge", "Content ideas task", "Caption and copy test", "Crisis and community scenarios",
                                            "Analytics and reporting questions", "Explaining your own projects"])]),
          "tips": tips(["Study the company's pages before the interview and bring three content ideas.", "Explain each project with the framework and real numbers."],
                       ["Talking only about followers.", "Criticising the company's current posts harshly."],
                       ["Pitching a moment-marketing idea for the next festival", "Explaining a post that flopped and what you changed"]),
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

LINE = "Run a brand's Instagram, LinkedIn, YouTube and other pages: platforms, content strategy, creating content, community management, creator marketing, paid social and analytics. 10 steps, {topics} topics, practice questions in every step."
MOTTO = "Post with a purpose, reply like a human, and let the numbers guide you."
LEVELS = [
    {"id": "fresher", "label": "Fresher", "who": "Any graduate (BMM, BJMC, BBA, BA) or student who enjoys social media", "time": "4-5 months"},
    {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already posts for a brand, college club or own page", "time": "2-3 months", "quick": ["s1", "s2"]},
    {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already handles social media for brands or clients", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
]
TIP = "Tip for freshers: also apply for Social Media Executive, Content Creator, Community Manager and Digital Marketing Executive roles. A page you grew yourself, with real numbers, is the strongest proof."
FINISH = ["Choose the right platforms and formats for a brand", "Plan content with pillars and calendars", "Create Reels, carousels and posts that stop the scroll",
          "Manage comments, DMs and crises calmly", "Run creator campaigns with proper disclosure", "Measure results and report on business goals"]

QS = {}
QS["s1"] = ("smbasics", [
    Q("easy", "A company wants to share news and hiring posts with working professionals. Which platform should it focus on first?", "LinkedIn", ["Pinterest", "Snapchat", "Moj"], "LinkedIn's audience is professionals and companies."),
    Q("easy", "What does switching to an Instagram professional account give a brand?", "Insights, contact buttons and the option to run ads", ["Unlimited free followers", "A blue verified badge automatically, once you switch the account type", "No more community guidelines"], "Insights are the base of every report."),
    Q("easy", "What is the difference between organic and paid social?", "Organic is unpaid posting; paid is ads shown to audiences you choose", ["Organic means posting only on weekdays, while paid means boosting posts at the weekend", "Paid posts get no comments", "There is no difference"], "Most brands use both together."),
    Q("medium", "How do feed algorithms decide what to show?", "They show posts people are likely to engage with, using signals like watch time", ["Strictly by time posted", "By the number of hashtags used, so posts with 30 hashtags are shown to the most people", "Randomly"], "Good content that holds attention gets shown more."),
    Q("medium", "A brand wants to reach Hindi-speaking audiences in small towns of Uttar Pradesh. What is a smart approach?", "Make Hindi content and test regional apps like ShareChat or Moj too", ["Post only in English on LinkedIn", "Avoid video", "Use the same urban English captions as the metro campaign, so the brand stays consistent"], "Language and platform should match where the audience is."),
    Q("easy", "What can happen if a brand breaks a platform's community guidelines?", "Posts can be removed, reach limited or the account restricted", ["It gets more reach", "Nothing happens unless the brand is reported by over 100 people", "It gets free ads"], "Know each platform's rules."),
    Q("medium", "What is social commerce?", "Selling through social platforms, with product tags, shops or catalogues", ["Buying followers", "Selling social media accounts with ready-made followers to new brands and creators", "Running TV ads"], "It shortens the path from post to purchase."),
    Q("easy", "What is the core job of a social media manager?", "Plan, create, publish and measure content, and manage the community", ["Mainly designing logos, posters and brochures for the brand's offline marketing", "Only reply to emails", "Only buy ads"], "Strategy, content, community and numbers."),
    Q("hard", "A B2B software company insists on dance-trend Reels to get leads. What do you advise?", "Use formats its buyers use, like LinkedIn posts, founder content and case studies", ["Post daily dance Reels anyway, since trends get the most reach and reach brings leads", "Stop all social media", "Buy followers to look popular"], "Match content to the buyer, not the trend."),
    Q("hard", "The brand voice is formal, but its new Gen Z audience prefers casual, meme-style posts. What is best?", "Adapt the tone within brand guidelines, test, and agree changes", ["Switch fully to memes overnight, since the new audience matters more than the old voice", "Ignore the new audience", "Copy a competitor's voice"], "Evolve the voice with data and approval, not on impulse."),
])
QS["s2"] = ("smstrategy", [
    Q("easy", "What are content pillars?", "Three to five recurring themes a brand posts about, like tips or customer stories", ["The brand's office pillars", "Paid ads only", "A fixed list of hashtags the brand adds to every post, so all posts are grouped together"], "Pillars keep content varied but on-brand."),
    Q("easy", "Which is the best social media goal?", "Grow Instagram engagement rate from 2% to 3% in three months", ["Go viral", "Post more", "Become famous on social media and get lots of followers this year"], "Specific, measurable and time-bound."),
    Q("medium", "Which is an example of moment marketing?", "A quick, on-brand post right after India wins a cricket match", ["A post planned months ahead for a random day with no special event", "A yearly report", "A product manual"], "Speed and relevance make it work."),
    Q("medium", "You published a 12-minute YouTube video. What is the best way to repurpose it?", "Cut it into Shorts and Reels, a carousel of key points and a LinkedIn post", ["Repost the full 12-minute video on every platform so the same message reaches everyone", "Delete it after a week", "Upload it again with a new title"], "One idea, many native formats."),
    Q("easy", "What should a caption's first line or a video's first two seconds do?", "Make people stop scrolling with a clear promise or question", ["Show the brand logo for five seconds so people remember who posted it", "Thank everyone for watching", "List all hashtags"], "If the hook fails, nothing else is seen."),
    Q("medium", "How should a brand use hashtags today?", "A few relevant ones; they help discovery but don't replace good content", ["Thirty popular hashtags on every post, even unrelated ones, to reach the widest audience", "None ever", "Only the brand name repeated"], "Relevance beats volume."),
    Q("easy", "Which content works best as a carousel?", "Step-by-step tips or lists people swipe through and save", ["A single quote", "A live event", "A 20-minute talk from a company event, cut into slides"], "Carousels reward useful, structured content."),
    Q("medium", "What does competitor benchmarking show you?", "How your rhythm, formats and engagement compare with similar brands", ["Their private DMs and ad budgets, which you can see in their public business profile", "Their salaries", "Their private DMs"], "Learn from others' public results."),
    Q("hard", "When should you start planning a Diwali campaign?", "Weeks ahead, so shoots and approvals are done before the peak", ["On Diwali morning", "The week after Diwali", "Only once a competitor starts posting, so you know what is working this year"], "Festive slots are crowded; ready content wins."),
    Q("hard", "A trend is built around a sensitive news event, like a disaster, and the brand wants to join. What is best?", "Skip it; it can look insensitive and cause backlash", ["Join it fast before other brands do, since early posts on a trend get the most reach", "Join with a discount code", "Join and delete later"], "Not every trend is a marketing opportunity."),
])
QS["s3"] = ("smcreate", [
    Q("easy", "What aspect ratio should Instagram Reels and YouTube Shorts use?", "9:16 vertical", ["16:9 horizontal", "1:1 square", "4:3"], "Vertical video fills the phone screen."),
    Q("easy", "What does a Canva Brand Kit do?", "Saves the brand's logos, colours and fonts so designs stay consistent", ["Schedules posts automatically across Instagram, LinkedIn and Facebook at the best times", "Buys ads", "Writes captions"], "Consistency makes a brand recognisable."),
    Q("medium", "Why add subtitles to social videos?", "Many people watch with sound off, and captions make videos accessible", ["Subtitles add followers automatically", "Platforms require subtitles on every video, and videos without them are not shown", "They make files smaller"], "Captions keep silent viewers watching."),
    Q("medium", "Which design approach works best for a social post?", "One clear message, plenty of space, readable fonts and brand colours", ["As much text as fits, so people get all the details in one single post", "Five fonts and ten colours", "Tiny text on a busy photo"], "People decide in a second whether to read."),
    Q("easy", "What makes a good YouTube thumbnail?", "A clear image, often a face, with a few big words that match the title", ["A full paragraph of text explaining the video, so viewers know exactly what's inside", "A blurry screenshot", "Only the channel logo"], "Thumbnails are the first thing viewers judge."),
    Q("medium", "A brand's business account wants to use a hit film song in a Reel. What is the issue?", "Business accounts usually can't use commercial music without a licence", ["No issue; all music is free", "Only the length matters", "Songs are allowed for brands as long as you credit the singer and the film in the caption"], "Music rights apply to brands."),
    Q("easy", "What helps most when shooting a video on a phone?", "Natural light facing you, clean audio and a steady phone", ["Zooming in fully", "Shooting against a bright window so the background looks clean and airy", "Using the front flash"], "Light and sound matter more than the camera."),
    Q("medium", "How should a brand use AI image tools for social posts?", "For ideas and drafts, checking errors, brand fit and rights", ["Post whatever comes out", "To create realistic customer photos and reviews, so ads look like real people's posts", "Never check the output"], "AI saves time but needs a human check."),
    Q("hard", "A Reel loses 70% of viewers in the first three seconds. What is the best fix?", "Open with the payoff or a strong hook and cut slow intros", ["Make it longer, so the algorithm sees more total watch time and pushes it to more people", "Add more hashtags", "Post it again unchanged"], "The first seconds decide whether people stay."),
    Q("hard", "What should a brief to a freelance video editor include?", "Goal, audience, length, format, key message, references, assets and deadline", ["Just 'make it viral'", "Only the deadline", "The raw files and a note to 'make it viral like the last one', so they can be creative"], "Clear briefs mean fewer revisions."),
])
QS["s4"] = ("platforms", [
    Q("easy", "What is an Instagram Collab post?", "One post shown on two accounts' profiles, sharing reach and engagement", ["A paid ad that two brands run together, with the cost split equally between them", "A private message", "A deleted post"], "Great for creator and brand partnerships."),
    Q("easy", "Which WhatsApp Business app features help a small shop?", "Catalogue, quick replies, labels and an away message", ["Unlimited free ads to every WhatsApp user in your city", "Group video ads", "Follower buying"], "They save time and make ordering easy."),
    Q("medium", "Why do many B2B brands push founder posts on LinkedIn?", "Posts from people often reach more viewers than company page posts", ["Company pages are banned", "LinkedIn deletes company page posts after a week, but founders' posts stay up for good", "Founders' posts are free ads"], "People connect with people."),
    Q("medium", "How do YouTube Shorts and long videos work together?", "Shorts help people discover the channel; long videos build deeper trust", ["Shorts have replaced long videos completely, so channels should stop making long ones", "Long videos are never watched", "They can't be on the same channel"], "Use both for reach and depth."),
    Q("easy", "How do you find the best time to post for a brand?", "Check your own analytics for when followers are active, then test", ["Always post at 3 am", "Copy the posting times from a popular global blog post on social media", "Post once a month"], "Every audience is different."),
    Q("medium", "What are Facebook Groups useful for?", "Building a community around a shared interest, like a parents' group", ["Hiding posts from customers while still showing them to staff and partners", "Running only ads", "Storing files"], "Groups create two-way conversation."),
    Q("easy", "What do many Indian brands use X (Twitter) for?", "News, quick updates and customer support", ["Long video courses and webinars", "Photo albums only", "Job applications only"], "Many customers tag brands there with complaints."),
    Q("medium", "What is an Instagram broadcast channel?", "A one-to-many chat where a brand shares updates with followers who join", ["A paid TV channel", "A group video call", "A private DM thread with one follower at a time, which the brand can't see as a group"], "Good for loyal fans and launches."),
    Q("hard", "A brand posts the same horizontal video and caption on every platform and results are poor. What should change?", "Adapt to each platform: vertical video, a professional angle on LinkedIn, native captions", ["Post the same video more often, at different times of day, until the algorithm picks it up", "Add more hashtags", "Stop posting"], "Native content performs better on each platform."),
    Q("hard", "A YouTube channel gets views but very few subscribers. What helps most?", "Give reasons to subscribe, build series and playlists, use end screens", ["Ask for subscribers in the very first second of every video, before any content at all", "Buy subscribers", "Turn off comments"], "Viewers subscribe when they expect more of what they liked."),
])
QS["s5"] = ("community", [
    Q("easy", "How fast should a brand reply to comments and DMs?", "As fast as possible in working hours, against a set target", ["Once a month", "Only if the comment is positive, so negative ones don't get more attention", "Never"], "Quick replies show the brand is listening."),
    Q("easy", "A customer posts their order problem in the comments. What is best?", "Reply publicly with care, then move to DM for order details", ["Ask for their phone number and order ID publicly so other staff can see and help faster", "Delete the comment", "Ignore it"], "Show you care in public; handle details in private."),
    Q("medium", "What would a social listening tool show a brand manager?", "Mentions of the brand, rivals and keywords across the web, with sentiment", ["Only the brand's own posts", "Competitors' private data, like their ad spend, DMs and follower details, in one place", "Employee salaries"], "Listening finds problems and ideas early."),
    Q("medium", "A troll keeps posting abusive comments. What is best?", "Don't argue; hide or delete them per your policy, and block if needed", ["Reply with insults", "Delete all comments on the page for a week so the troll loses interest and leaves", "Close the account"], "Protect the community calmly."),
    Q("easy", "A customer posts a great photo with your product. What should you do before reposting it?", "Ask their permission and credit them", ["Repost without asking", "Edit out their name", "Use it in an ad straight away, since they tagged your brand"], "UGC still belongs to the person who made it."),
    Q("medium", "A video of a product defect is going viral. What is the first step?", "Acknowledge quickly, say you're checking, pause scheduled posts, agree a reply", ["Stay silent and hope it passes, since any reply will only spread the video further", "Delete all comments", "Post a joke"], "Speed and honesty limit the damage."),
    Q("easy", "What is an escalation workflow?", "A set path for who handles what, like legal threats to management", ["A way to get more followers", "A posting schedule that shows which posts go up first on busy campaign days", "An ad budget"], "Everyone knows who acts on serious issues."),
    Q("medium", "Fake accounts are posting scam links in your comments. What should you do?", "Use filters and moderation tools to hide spam and warn followers", ["Leave them up", "Reply to every scam link asking the fake account to stop posting on your page", "Turn off the account"], "Protect followers from fraud."),
    Q("hard", "An angry customer's post gets the price wrong and many people are reacting. What is the best reply?", "Reply calmly with correct facts and offer help in DM", ["Call them a liar", "Delete their post and block them, so the wrong price stops spreading to other people", "Stay silent"], "Calm facts correct the record without a fight."),
    Q("hard", "After a price rise, negative mentions jump from 5% to 20%. What should you do?", "Share it with product and leadership, prepare clear replies, keep tracking", ["Hide all the negative comments so new followers only see the positive ones for now", "Ignore it; it will pass", "Post more memes"], "Listening data should reach decision makers."),
])
QS["s6"] = ("influencer", [
    Q("easy", "A cafe in Kochi has ₹20,000 for creator marketing. What is the best choice?", "A few local food micro-creators with engaged followers in Kochi", ["One national celebrity's single Story, since a big name brings more reach", "Buying followers", "A creator from another country"], "Local fit and engagement beat reach."),
    Q("easy", "What do the ASCI influencer guidelines ask for in a paid or gifted post?", "A clear label like #ad or #collab, placed where people will see it", ["Nothing", "A label hidden among the last hashtags, so the post still feels natural to followers", "Only a DM to the brand"], "Followers must know it's an ad."),
    Q("medium", "What should a creator brief include?", "Goal, key message, do's and don'ts, deliverables, deadlines, disclosure and rights", ["A word-for-word script the creator must read exactly, so the brand message never changes", "Just the payment amount", "Nothing; let them guess"], "Clear but not stifling."),
    Q("medium", "Which signs suggest a creator has fake followers?", "Sudden follower jumps, very low engagement and generic comments", ["Steady growth, real conversations in the comments and replies from the creator", "Replies to comments", "A clear niche"], "Check before you pay."),
    Q("easy", "What is a barter collaboration?", "The creator gets free products instead of money; disclosure still applies", ["A cash-only deal", "A collaboration with no posts, where the creator only gives private feedback on products", "A swap of accounts"], "Gifts are still material connections."),
    Q("medium", "A creator charges ₹30,000 and the video gets 3,00,000 views. What is the cost per 1,000 views?", "₹100", ["₹10", "₹1,000", "₹300"], "30,000 / 300 thousands of views = 100.", chk="rs(F(30000, 300000) * 1000)"),
    Q("easy", "What are usage rights in a creator deal?", "Permission for the brand to reuse the creator's content for an agreed period", ["The creator's right to use your logo anywhere they like, for as long as they want", "The right to post at any time", "A tax form"], "Agree them in writing upfront."),
    Q("medium", "How do you measure an influencer campaign's results?", "Track views, engagement, unique codes or UTM links and sales", ["Count the creator's followers before and after the campaign only", "Ask the creator if it went well", "Count the likes on your own posts"], "Tie results to the campaign goal."),
    Q("hard", "A creator posts a paid video without disclosure and refuses to add it. What should the brand do?", "Insist on disclosure as ASCI and the contract require, or drop the content", ["Leave it as it is, since undisclosed posts feel more natural and usually get more reach", "Pay extra to keep quiet", "Report the followers"], "Undisclosed ads put the brand at risk too."),
    Q("hard", "Creator A has 5 lakh followers and 0.5% engagement; creator B has 50,000 followers and 6% engagement. Which gets more engagements per post?", "B (about 3,000 vs 2,500)", ["A (about 2,500 vs 3,000)", "Both get the same", "A, because more followers always wins"], "5,00,000 x 0.5% = 2,500; 50,000 x 6% = 3,000.", chk="'B (about 3,000 vs 2,500)' if 50000 * F(6, 100) == 3000 and 500000 * F(5, 1000) == 2500 else 'other'"),
])
QS["s7"] = ("paidsocial", [
    Q("easy", "Why use Meta Ads Manager instead of the Boost button?", "It gives more control over objective, audience, placements and testing", ["It's always free", "It needs no budget", "It guarantees sales because Meta only charges when someone actually buys"], "Boosting is quick; Ads Manager is precise."),
    Q("easy", "Which Meta campaign objective fits collecting enquiries through a form?", "Leads", ["Awareness", "Engagement", "App promotion"], "Lead objectives use instant forms or website forms."),
    Q("medium", "Which is a custom audience?", "People who engaged with your Instagram in the last 90 days", ["All women in India", "People in India who are interested in cricket and follow sports pages", "Everyone aged 18-65"], "Custom audiences come from your own data or engagement."),
    Q("medium", "Your ₹50,000 monthly ad budget is split 60% Meta and 40% LinkedIn. How much goes to Meta?", "₹30,000", ["₹20,000", "₹25,000", "₹35,000"], "60% of 50,000.", chk="rs(50000 * F(60, 100))"),
    Q("easy", "What does the Meta Pixel do?", "Tracks website actions, like purchases, to measure and improve ads", ["Edits your photos", "Schedules posts and ads to go live at the times your followers are most active", "Counts followers"], "Without tracking, you can't see which ads bring results."),
    Q("medium", "How should you test ad creatives?", "Run three or four creatives with the same audience and budget", ["Change the audience and creative together in each ad set so you find a winner faster", "Run one ad forever", "Pick the one you like best without data"], "Change one thing at a time."),
    Q("easy", "You spent ₹15,000 and got 300 leads. What is the cost per lead?", "₹50", ["₹500", "₹5", "₹300"], "15,000 / 300 = 50.", chk="rs(F(15000, 300))"),
    Q("medium", "What is LinkedIn Ads' main targeting strength?", "Job title, company, industry and seniority", ["Favourite food", "Film tastes", "The phone model and app usage of each member"], "Ideal for reaching B2B decision makers."),
    Q("hard", "A campaign has a high click-through rate but few leads. Where is the problem most likely?", "The landing page or form: slow, confusing or not matching the ad", ["The ad image", "The audience size, because high CTR means the audience is too small to give leads", "The posting time"], "People clicked, so the ad works; they dropped after the click."),
    Q("hard", "A retargeting audience of 800 people sees your ad 12 times a week and comments say 'stop'. What should you do?", "Cut frequency: widen the audience, lower budget, refresh creatives", ["Double the budget so the ad reaches them faster and they make a decision sooner", "Turn off comments", "Keep the same ad"], "Too much repetition annoys people and wastes money."),
])
QS["s8"] = ("smanalytics", [
    Q("easy", "What is the difference between reach and impressions?", "Reach counts unique accounts; impressions count every view, including repeats", ["They are the same", "Reach counts the likes and comments on a post, while impressions count new followers gained", "Impressions count followers"], "One person can create many impressions."),
    Q("easy", "A post got 600 engagements from a reach of 20,000. What is its engagement rate by reach?", "3%", ["30%", "0.3%", "6%"], "600 / 20,000 = 3%.", chk="pct(F(600, 20000))"),
    Q("medium", "Followers grew from 12,000 to 13,500 this quarter. What is the growth rate?", "12.5%", ["15%", "11.1%", "1,500 followers (1.5%)"], "1,500 / 12,000 = 12.5%.", chk="pct(F(13500 - 12000, 12000))"),
    Q("medium", "Why add UTM tags to the link in your Instagram bio?", "To see in GA4 how many visitors and sign-ups came from Instagram", ["To get more followers", "To make the link shorter and neater, so more people tap it in the bio", "To hide the link"], "Tagged links connect social activity to website results."),
    Q("easy", "What is a scheduling tool used for?", "Planning and publishing posts in advance across platforms", ["Editing videos and adding music before they are posted", "Buying followers", "Designing logos"], "It keeps posting regular even on busy days."),
    Q("medium", "What should a monthly social media report include?", "Goals vs results, top and weak posts with reasons, and next month's plan", ["Every post's raw numbers in a big table, so the client can find what they need", "Only follower count", "Screenshots with no comments"], "Insight, not just data."),
    Q("easy", "Which is a vanity metric?", "Follower count with no link to the brand's goals", ["Sales that came from tracked links in social posts", "Leads from a form", "Cost per lead"], "It looks good but may not mean business results."),
    Q("medium", "Why do saves and shares matter on Instagram?", "They show content is useful enough to keep or pass on", ["They cost money", "They reduce reach", "They are hidden from the brand but count double for the creator's profile rank"], "They often matter more than likes."),
    Q("hard", "A client says, 'We got 2 million views but no sales.' What should you analyse?", "Whether viewers matched the buyer, and whether posts had a clear next step and tracked links", ["Nothing more, since 2 million views is a great result and sales will follow over time", "Only the posting time", "Only the hashtags"], "Views without the right audience or a next step rarely sell."),
    Q("hard", "You spent ₹1,00,000 on content and ads. Tracked sales were ₹3,50,000 at a 40% profit margin. What is the return on the spend (profit after spend / spend)?", "40%", ["250%", "350%", "140%"], "Profit on sales is ₹1,40,000; minus ₹1,00,000 spend is ₹40,000, which is 40% of the spend.", chk="pct(F(350000 * F(40, 100) - 100000, 100000))"),
])
QS["s9"] = ("smproj", [
    Q("easy", "What makes a social media project stand out in an interview?", "Real posts you created, with dated analytics and what you learned", ["A list of apps you use", "Followers bought for the page", "Screenshots of famous brands' best posts that you liked and saved on your phone"], "Your own work and numbers are proof."),
    Q("medium", "Which social media project line is strongest?", "Grew a Hyderabad food page to 2,400 followers in 60 days; best Reel reached 85,000 accounts", ["Managed social media for many brands and am very good at Instagram, with a creative and positive attitude", "Good at Instagram", "Creative person"], "Specific, measured and easy to check."),
    Q("easy", "You run a local shop's page as practice. What must you do?", "Get the owner's approval for posts and access, and share results only with consent", ["Post anything you like, since it's only practice and the owner won't really mind", "Change their logo", "Share their customer list"], "Treat it like a real client."),
    Q("medium", "The interviewer asks about a post that flopped. What is the best answer?", "Share the numbers, your view on why, and what you tested next", ["Say every post did well", "Blame the algorithm, since even good posts sometimes get no reach at all", "Change the topic"], "Learning from data is the job."),
    Q("hard", "You're asked for a 30-day plan for a brand in 20 minutes. How do you approach it?", "Goal and audience first, then pillars, formats, a weekly rhythm and measures", ["List 30 random post ideas as fast as you can, since more ideas show more creativity", "Start designing posts at once", "Ask for more time and do nothing"], "A clear structure shows strategic thinking under time pressure."),
])

TASKS = {
    "s1": ["Switch a personal or new niche Instagram account to a professional account and note what each section of Insights shows.",
           "Compare one brand's posts on Instagram, LinkedIn and YouTube and write how the content changes for each platform."],
    "s2": ["Write a one-page social strategy for a local business: goal, audience, 4 content pillars and KPIs.",
           "Build a 4-week content calendar in Google Sheets with dates, platform, format, pillar, hook and caption for each post."],
    "s3": ["Make 5 posts in Canva with a brand kit: 2 carousels, 2 single posts and 1 Story set, all consistent.",
           "Shoot and edit 3 Reels on your phone with a hook in the first 2 seconds, subtitles and licensed or original audio."],
    "s4": ["Post 3 times a week for 3 weeks on a page of your own, using a different format each week, and compare reach and engagement.",
           "Turn one idea into native versions for Instagram, LinkedIn and YouTube Shorts and note how each performs."],
    "s5": ["Write 15 reply templates for common comments and DMs (praise, complaint, price question, spam, troll) in a brand voice.",
           "Write a one-page crisis plan for a made-up brand: who decides, first reply within an hour, holding statement and escalation contacts."],
    "s6": ["Shortlist 10 micro-creators for a made-up local brand with followers, engagement rate, audience fit and a reason for each.",
           "Write a creator brief and a simple agreement covering deliverables, deadlines, payment, ASCI disclosure and usage rights."],
    "s7": ["Set up a Meta Ads Manager campaign draft (no need to publish) with an objective, custom audience, budget and 3 creatives to test.",
           "Work out the cost per lead, CTR and cost per click from a made-up results table of 3 ads and pick which to scale."],
    "s8": ["Write a one-page monthly report for your own page: goal vs result, best and worst post with reasons, and next month's plan.",
           "Build a simple Looker Studio or Google Sheets dashboard of reach, engagement rate, followers and link clicks over 8 weeks."],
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
