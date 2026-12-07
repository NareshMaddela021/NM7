#!/usr/bin/env python3
"""Content Creator / YouTuber: writes the roadmap and quiz JSON.

python3 scripts/paths/content-creator-youtuber.py            write both files
python3 scripts/paths/content-creator-youtuber.py --verify   also re-check every number question with Python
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

ROLE = "content-creator-youtuber"
TITLE = "Content Creator / YouTuber"

YTC = web("YouTube Creators (official tips and courses)", "https://www.youtube.com/creators/")
YTHELP = web("YouTube Help Centre", "https://support.google.com/youtube/")
YTPOL = web("How YouTube works: policies and guidelines", "https://www.youtube.com/howyoutubeworks/policies/community-guidelines/")
YTCOPY = web("How YouTube works: copyright", "https://www.youtube.com/howyoutubeworks/policies/copyright/")
IGC = web("Instagram for Creators", "https://creators.instagram.com/")
ASCI = web("ASCI: advertising code and influencer guidelines", "https://www.ascionline.in/")
RESOLVE = web("DaVinci Resolve free training (Blackmagic Design)", "https://www.blackmagicdesign.com/products/davinciresolve/training")
CANVA = web("Canva Design School", "https://www.canva.com/designschool/")

S = []
S.append(step(1, "Niche, audience and creator mindset", "2-3 weeks",
    [("Core", ["Choosing a niche you can sustain", "Who your viewer is: age, language, city", "Hindi, regional or English channel", "Studying 10 channels in your niche",
               "Content pillars", "Channel name, banner and about section", "Consistency over perfection"]),
     ("Advanced", ["Faceless vs face-on channels", "Personal brand and voice", "Content-market fit", "Burnout and a sustainable schedule", "Working as a creator in a media company"])],
    tips(["Write one sentence: 'I help <viewer> do <thing> in <language>'. Every video should fit it.", "Study the top videos in your niche and note what they all do in the first 30 seconds."],
         ["Copying a big creator's format without your own angle.", "Changing niche every month because one video flopped."],
         ["A Telugu tech channel that explains phones for first-time buyers", "A niche small enough to own but big enough to grow"]),
    [YTC, YTHELP, yt("YouTube Creators", "YouTubeCreators"), yt("Think Media", "ThinkMediaTV")],
    note="Creators in India work on their own channels and in media, edtech and brand teams that run YouTube and Instagram. This path covers both."))
S.append(step(2, "Ideas, research and scripting", "2-3 weeks",
    [("Core", ["Finding video ideas viewers search for", "The hook: first 30 seconds", "Script structure: hook, promise, payoff", "Writing for the ear, not the eye",
               "Fact-checking what you say", "Storytelling basics", "Calls to action that feel natural"]),
     ("Advanced", ["Open loops and pattern interrupts", "Bullet-point scripts vs full scripts", "Explainer and listicle formats", "Interview and podcast formats",
                   "Writing Hinglish and regional scripts"])],
    tips(["Read your script aloud; cut any line you trip over.", "Keep an idea bank and add 5 ideas every week from comments and searches."],
         ["Long intros ('Hi guys, welcome back...') before the value.", "Stating rumours or health and money claims without a source."],
         ["A hook that makes a promise the video fully keeps", "Turning a comment question into a full video"]),
    [YTC, web("Google Trends", "https://trends.google.com/"), yt("Paddy Galloway", "PaddyGalloway"), yt("Film Booth", "FilmBooth"), yt("Ali Abdaal", "aliabdaal")]))
S.append(step(3, "Shooting: camera, light and sound", "2-3 weeks",
    [("Core", ["Shooting on a phone: settings that matter", "Framing and the rule of thirds", "Natural light and a cheap key light", "Clean audio with a lav or USB mic",
               "Shooting vertical and horizontal", "Talking to the camera with confidence", "B-roll that shows, not tells"]),
     ("Advanced", ["Frame rates and resolution", "Three-point lighting", "Shooting outdoors in Indian cities: noise and crowds", "Screen recording for tutorials",
                   "Permissions when filming people and places"])],
    tips(["Fix audio first: viewers forgive average video, not bad sound.", "Record a 10-second test and play it back before every shoot."],
         ["Shooting with a bright window behind you.", "Filming strangers or private places without asking."],
         ["A clean talking-head shot in a small room for under ₹3,000 of gear", "Recording usable audio on a busy street"]),
    [YTC, yt("Peter McKinnon", "PeterMcKinnon"), yt("Think Media", "ThinkMediaTV")],
    milestone="Content Creator Intern, Junior Video Creator"))
S.append(step(4, "Editing for retention", "3 weeks",
    [("Core", ["Editing software basics: DaVinci Resolve and phone editors", "Cutting dead air and filler", "J-cuts and L-cuts", "Captions and on-screen text",
               "Music and sound effects", "Pacing that holds attention", "Exporting for YouTube and Instagram"]),
     ("Advanced", ["Colour correction basics", "Audio clean-up and levels", "Templates to edit faster", "Working with an editor: briefs and feedback", "Subtitles in Hindi and regional languages"])],
    tips(["Watch your edit at 1x without stopping; wherever you get bored, cut.", "Add captions: many people watch on mute."],
         ["Music you don't have the rights to use.", "Effects on every cut that distract from the message."],
         ["Cutting a 20-minute raw talk to a tight 8-minute video", "Captions in two languages on one video"]),
    [RESOLVE, YTHELP, yt("Justin Odisho", "JustinOdisho"), yt("Casey Faris", "CaseyFaris")]))
S.append(step(5, "Thumbnails, titles and YouTube SEO", "2 weeks",
    [("Core", ["How YouTube recommends videos", "Click-through rate (CTR)", "Title and thumbnail as one idea", "Thumbnail basics: face, contrast, few words",
               "Descriptions, chapters and tags", "Search vs browse traffic", "Honest titles, no clickbait"]),
     ("Advanced", ["A/B testing thumbnails", "Playlists and end screens", "Search terms in Hindi and regional scripts", "Packaging a video before filming it", "Updating titles on older videos"])],
    tips(["Make 3 thumbnail options and test which reads best at phone size.", "Decide the title and thumbnail before you script; it sharpens the video."],
         ["Thumbnails that promise something the video doesn't show.", "Stuffing tags and descriptions with unrelated keywords."],
         ["A thumbnail readable at the size of a thumbnail on a phone", "Reviving an old video by changing only its packaging"]),
    [YTC, YTHELP, CANVA, yt("Creator Insider", "CreatorInsider"), yt("Paddy Galloway", "PaddyGalloway")],
    milestone="Content Creator, YouTube Producer"))
S.append(step(6, "Shorts, Reels and other platforms", "2 weeks",
    [("Core", ["YouTube Shorts basics", "Instagram Reels basics", "Hooks in the first 2 seconds", "Repurposing long videos into short clips",
               "Trends and audio: when to use them", "Posting rhythm", "Captions and hashtags that help"]),
     ("Advanced", ["Short-form to long-form funnel", "Live streams and premieres", "Community posts and Stories", "Podcasts and audio-only versions", "Platform-native edits, not copies"])],
    tips(["Cut 3 Shorts from every long video.", "Watch 30 minutes of Shorts in your niche and note how each one starts."],
         ["Reposting the same clip with another platform's watermark.", "Chasing every trend even when it doesn't fit your channel."],
         ["A Short that sends viewers to the full video", "A live Q&A that brings back old viewers"]),
    [IGC, YTC, yt("Instagram", "instagram"), yt("Think Media", "ThinkMediaTV")]))
S.append(step(7, "Analytics and growth", "2 weeks",
    [("Core", ["YouTube Studio analytics tour", "Views, watch time and average view duration", "Audience retention graph", "Impressions and CTR",
               "Returning vs new viewers", "Comments and community", "Learning from your best and worst videos"]),
     ("Advanced", ["Traffic sources", "Audience: when they watch, where they come from", "Revenue metrics: RPM and CPM", "Collaborations with other creators", "Building a team: editor, thumbnail designer"])],
    tips(["Review every video at 48 hours and 28 days; write one lesson each time.", "Reply to early comments; it builds a community."],
         ["Judging a video only by views.", "Buying subscribers or views."],
         ["Finding the exact second viewers leave and fixing it next time", "A collab that brings a new audience that stays"]),
    [YTHELP, YTC, yt("Creator Insider", "CreatorInsider"), yt("Film Booth", "FilmBooth")]))
S.append(step(8, "Monetisation, brand deals and the rules", "2 weeks",
    [("Core", ["YouTube Partner Program: how it works", "Brand deals and sponsorships", "Disclosing paid partnerships", "Copyright basics: your work and others'",
               "Fair use as a concept", "Community Guidelines and strikes", "Rate cards and media kits"]),
     ("Advanced", ["Affiliate links", "Memberships and Super Thanks", "Contracts: deliverables, usage, payment terms", "Invoices, GST and taxes: when to ask a CA", "Protecting your account: 2-step verification"])],
    tips(["Put deliverables, dates, usage rights and payment terms in writing before any brand shoot.", "Use music and clips you have rights to, such as the YouTube Audio Library."],
         ["Hiding that a video is paid.", "Promoting products you haven't used or that make false claims."],
         ["Saying no to a deal that doesn't fit your audience", "Turning a one-off sponsor into a long-term partner"]),
    [ASCI, YTCOPY, YTPOL, YTHELP, yt("Ankur Warikoo", "warikoo", "Hindi")],
    milestone="Content Creator, Senior Creator, Channel Manager"))
S.append(projects_step("4-6 weeks", "Content Creator (fresher)",
    "A project ticks only when you add its link and a published or live link.", "Published video link",
    [("Channel launch with 5 videos", "Start a channel in one niche and publish 5 videos on a schedule, each with a planned title, thumbnail and chapters; share a one-page note of what you learned."),
     ("Retention fix on an old video", "Take one of your videos, study its retention graph, re-edit it to fix the drop-off points and compare the two versions' average view duration."),
     ("Shorts series from one long video", "Cut 5 Shorts or Reels from one long video, each with its own hook and captions, and track which one sent viewers to the full video."),
     ("Brand pitch and media kit", "Make a media kit (audience, best videos, rates) and a mock sponsored video for a made-up Indian brand, with clear paid-partnership disclosure.")],
    tips(["Show your analytics screenshots with each project.", "Publish on a schedule you can keep."],
         ["Projects that use music or clips you don't have rights to.", "Real brand logos used as if they paid you."],
         ["A video that grew mostly through browse and suggested", "A media kit with honest, current numbers"]),
    [YTC, YTHELP]))
S.append(interview_step("Idea -> Hook -> Script -> Shoot -> Edit -> Package -> Publish -> Analyse",
    ["Walkthrough of your channel or videos", "Ideas and scripting task", "Thumbnail and title critique", "Analytics questions", "Editing or shoot test", "Brand and policy questions"],
    tips(["Explain one video's numbers: CTR, average view duration, what you changed.", "Bring 5 fresh video ideas for the company's channel."],
         ["Talking only about subscribers.", "Ideas that ignore the channel's audience or language."],
         ["Pointing out a retention drop in their video and how you'd fix it", "Pitching a Shorts plan for their long videos"])))

LINE = "Make videos and posts people love to watch: niche and audience, ideas and scripting, shooting, editing for retention, thumbnails and titles, Shorts and Reels, analytics, and brand deals done right. 10 steps, {topics} topics, practice questions in every step."
MOTTO = "Earn the click with honest packaging, then earn every minute after it."
LEVELS = [
    {"id": "fresher", "label": "Fresher", "who": "Any graduate or student (Mass Comm, BA, B.Com, B.Tech) with a phone and an idea", "time": "5-6 months"},
    {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already posts videos or Reels, or works in a creator or social team", "time": "2-3 months", "quick": ["s1", "s2"]},
    {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already runs a channel or produces video for a brand or media company", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
]
TIP = "Tip for freshers: also apply for Video Content Creator, YouTube Scriptwriter, Social Video Producer, Content Creator Intern and Junior Video Editor roles at media, edtech and D2C brands. A channel with a few strong videos matters more than your degree."
FINISH = ["Pick a niche and write for a clear viewer", "Script videos with strong hooks and honest promises", "Shoot clean video and audio on a phone",
          "Edit for retention and add captions", "Package videos with titles and thumbnails that earn clicks", "Read analytics and work with brands within the rules"]

QS = {}
QS["s1"] = ("niche", [
    Q("easy", "Which niche statement is the clearest for a new channel?", "Budget phone reviews in Telugu for first-time smartphone buyers", ["Videos about technology, lifestyle, food and travel for everyone", "Whatever is trending this week on YouTube in India", "Entertainment content for a general audience of all ages"], "A clear viewer, topic and language make every later choice easier."),
    Q("easy", "In channel planning, what are content pillars?", "The 3-5 repeat topics your channel always covers", ["The fixed number of videos you promise to post each week, every week", "The colours used in all your thumbnails", "The sponsors you work with each year"], "Pillars keep a channel focused and help viewers know what to expect."),
    Q("medium", "Your Hindi finance channel gets most views from Uttar Pradesh and Bihar, viewers aged 18-24. What should guide your next video?", "Money topics that matter to students and first jobbers there", ["Advice on luxury real estate in South Mumbai", "Retirement planning for people over 60", "Whatever topics your favourite big English-language finance creator covered last week"], "Make videos for the audience you actually have."),
    Q("easy", "Why study 10 channels in your niche before you start?", "To see what formats work and find gaps you can fill", ["To copy their best-performing videos shot by shot, so the algorithm trusts you", "To find which creators to criticise", "To decide whether to post at all"], "Learn the patterns, then add your own angle."),
    Q("medium", "Which is the main benefit of a faceless channel (voice-over, screen or animation)?", "You can make videos without being on camera", ["It always gets more views than face-on channels", "Viewers trust faceless channels more", "You never need to write a script"], "Faceless works, but connection and trust can take longer to build."),
    Q("medium", "Your first five videos got 40-120 views each. What is the best next step?", "Keep posting on schedule and improve one thing each video", ["Delete the channel and start a new one", "Switch to a totally new niche immediately, since the first one clearly has no audience", "Buy views so the channel looks popular"], "Early numbers are small for everyone; steady practice is how creators improve."),
    Q("medium", "A media company hires you as a 'Content Creator' for its Hindi news-explainer channel. How is this different from running your own channel?", "You follow their editorial rules, brand voice and deadlines", ["You choose any topic you want each week", "Nobody reviews your scripts, because creators are hired to work fully independently", "You keep all the ad revenue from the videos"], "In-house creators work inside a brand's voice and review process."),
    Q("easy", "What should a channel's About section do?", "Tell a new viewer what they'll get and how often", ["List every gadget you own", "Repeat your channel name ten times", "Explain in detail why other channels in the niche are worse than yours"], "It answers 'why should I subscribe?'."),
    Q("hard", "Two niches: (A) 'cricket news', crowded with big channels; (B) 'cricket coaching drills for school players in Tamil'. Which is the smarter start for a new creator, and why?", "B: a specific audience and language with fewer strong competitors", ["A: far more people search for cricket news, so a new channel will grow faster there", "A: big channels make the topic proven and easy", "B: niche channels never need to post regularly"], "A narrow, under-served niche is easier to win and grow out of."),
    Q("hard", "You post three times a week and feel exhausted after two months. What is the best long-term fix?", "Move to a schedule you can keep and batch-shoot several videos at once", ["Keep going at the same pace no matter what", "Stop for six months without telling viewers", "Lower the quality a lot and post daily instead, so the algorithm keeps pushing you"], "Consistency you can sustain beats a pace that burns you out."),
])
QS["s2"] = ("script", [
    Q("easy", "What is the job of a video's first 30 seconds?", "Confirm the viewer clicked the right video and give a reason to stay", ["Thank every sponsor, list all your social links and remind viewers to like and subscribe", "Explain your full life story", "Show the channel intro animation"], "Most viewers decide quickly; the hook keeps them."),
    Q("easy", "Which opening line is the strongest hook for a video titled 'I tried living on ₹500 a week'?", "Day one, and I've already spent ₹180 on one auto ride.", ["Hi guys, welcome back to my channel, please subscribe.", "Before we start, let me tell you about today's sponsor.", "So today's video is a very interesting video for all of you."], "It drops the viewer straight into the story and the stakes."),
    Q("medium", "What does 'writing for the ear' mean in a script?", "Short sentences and everyday words that sound natural when spoken", ["Long, formal, carefully balanced sentences, like the ones in a printed annual report", "Using as many technical terms as possible", "Writing everything in passive voice"], "Viewers hear the script once; it must be easy to follow."),
    Q("medium", "Your script says a new phone 'has the best camera in India'. What should you do before filming?", "Rephrase it as your opinion or back it with a fair test and source", ["Keep it as it is; viewers on YouTube expect big claims and don't take them literally", "Add 'trust me' to make it believable", "Put the claim only in the thumbnail"], "Unproven 'best' claims can mislead viewers and hurt trust."),
    Q("easy", "Which is a good place for a call to subscribe?", "After you've delivered a useful moment", ["In the first five seconds, before any value", "Only in the description, never in the video", "Every 30 seconds through the video"], "Ask once viewers have a reason to say yes."),
    Q("medium", "What is an 'open loop' in a script?", "Teasing something you'll reveal later so viewers keep watching", ["A video that ends suddenly without any conclusion, so viewers come back for part two", "A script with no planned structure", "Playing the same clip twice in a row"], "It creates curiosity, but you must close the loop."),
    Q("medium", "A comment asks, 'Which is better for a student: a tablet or a laptop?' What is the best way to use it?", "Turn it into a video that answers it with clear criteria", ["Ignore it; comments come from a few loud viewers and rarely make good video ideas", "Reply 'search Google' and move on", "Pin it without answering"], "Viewer questions are proven demand."),
    Q("easy", "Which script structure fits most explainer videos?", "Hook, promise, main points, payoff, next step", ["Sponsor, intro, outro, hook", "Conclusion first, then the question, then the hook, then the sponsor message", "Random points in any order"], "The viewer always knows why to keep watching."),
    Q("hard", "Your audience mixes Hindi and English speakers in Delhi and Pune. Which scripting choice is most likely to work?", "Natural Hinglish with on-screen text for key terms", ["Formal shuddh Hindi with no English words", "Formal English with academic vocabulary", "Switching between Hindi and English at random in every sentence, to sound casual"], "Speak the way your viewers talk, and help with text on screen."),
    Q("hard", "You need a 10-minute video on a topic you know well but tend to ramble on. Which approach suits you best?", "A bullet-point outline per section, practised aloud before recording", ["No preparation; just press record and talk", "Write a full script and read it word for word from a screen, without ever looking up", "Record 40 minutes and hope the edit fixes it"], "An outline keeps structure while sounding natural."),
])
QS["s3"] = ("shoot", [
    Q("easy", "Which problem do viewers forgive the least?", "Bad, noisy or echoing audio", ["Slightly soft focus", "A plain background", "A phone camera instead of a DSLR"], "Poor sound makes people leave faster than average video."),
    Q("easy", "Where should the main light usually be when you film yourself at home?", "In front of you, slightly to one side", ["Directly behind you", "Directly above you only", "Pointing at the camera lens"], "Light from the front and side lights your face and adds shape."),
    Q("easy", "What does the rule of thirds suggest for a talking-head shot?", "Place your eyes near the top third line of the frame", ["Put your face right at the very bottom of the frame, with lots of empty space above", "Always centre your chin in the middle", "Fill the frame with only your forehead"], "It gives a balanced, natural frame."),
    Q("medium", "What is B-roll?", "Extra footage that shows what you are talking about", ["A backup copy of your main recording, saved on a second card in case the first fails", "The second take of every line", "Background music under your voice"], "B-roll shows, not just tells, and hides cuts."),
    Q("medium", "You record a tutorial in a room with bare walls and get echo. What is the cheapest good fix?", "Add soft things (curtains, a rug, cushions) and move the mic closer", ["Turn the volume up in editing", "Record from further away", "Add loud background music to hide it"], "Soft surfaces absorb sound; a close mic picks up more voice than room."),
    Q("medium", "You want one shoot to work for a YouTube video and an Instagram Reel. What should you plan?", "Frame with space so you can crop to vertical, or shoot both", ["Shoot only vertical and stretch it for YouTube", "Tilt the phone halfway between the two", "Shoot only horizontal and add black bars above and below when you post the Reel"], "Planning framing for both saves a reshoot."),
    Q("easy", "Why record a 10-second test before a shoot?", "To check focus, light and audio before wasting a full take", ["To warm up the phone battery", "Because YouTube asks creators to upload a short test file before each real video", "To make the file size smaller"], "Catching a dead mic early saves an hour."),
    Q("medium", "You are filming a street-food vlog in a busy market. What should you do about people who appear clearly in your shot?", "Ask permission for close-ups and avoid filming people who object", ["Film anyone freely; in public places nobody can expect any say over how they appear", "Blur the whole video to be safe", "Only film at night so faces don't show"], "Respect and consent build trust and avoid trouble."),
    Q("hard", "Your phone can record 4K 60fps but your edits lag and files are huge. You make talking-head videos. What setting is most sensible?", "1080p or 4K at 24-30fps, matching your edit and upload needs", ["Always 4K at 60fps, because the highest setting on the phone always gives the best result", "720p 15fps to save space", "Slow-motion mode for every shot"], "Talking heads don't need 60fps; pick a setting your workflow handles."),
    Q("hard", "Your lav mic audio is clean, but the wind outdoors ruins some takes. Which fix addresses the cause?", "A foam or fur windscreen and shooting with your back to the wind", ["Raising the gain to maximum", "Adding a noise-reduction filter at 100% strength in editing to remove the wind completely", "Holding the phone closer to your face"], "Block wind at the mic; editing can't fully remove it."),
])
QS["s4"] = ("edit", [
    Q("easy", "What should you usually cut first in a talking-head edit?", "Long pauses, repeats and filler like 'umm'", ["Every sentence that has a joke or a personal story, because viewers only want the facts", "The main point of the video", "All B-roll"], "Removing dead air tightens pace without losing content."),
    Q("easy", "Why add captions to your videos?", "Many people watch on mute and captions help understanding", ["YouTube lowers the reach of any video that is uploaded without burned-in captions", "Captions double your subscribers", "They make the file smaller"], "Captions help silent viewers, accessibility and non-native speakers."),
    Q("medium", "What is a J-cut?", "The next clip's audio starts before its video appears", ["A transition where the picture wipes across the screen in the shape of the letter J", "Cutting from wide shot to close-up", "Removing the final frame of a clip"], "J-cuts and L-cuts make transitions feel smooth."),
    Q("medium", "You found a popular Bollywood song that fits your vlog perfectly. What is the safe choice?", "Use licensed or royalty-free music you have rights to", ["Use it; short clips of songs are always fine", "Speed it up so it isn't detected", "Credit the singer, composer and music label in the description and then use the song"], "Credit is not permission; unlicensed music can bring claims."),
    Q("easy", "What does 'pacing' mean in editing?", "How fast or slow the video moves from point to point", ["The frame rate of your camera", "The file format you export", "The length of your channel name"], "Good pacing holds attention."),
    Q("medium", "You watch your edit and get bored at 3:40. What should you do?", "Cut or tighten that section, or add B-roll or a visual change", ["Leave it; viewers are more patient than the creator and will happily wait for the next point", "Add a loud sound effect every second", "Speed the whole video to 1.5x"], "If you get bored, so will viewers."),
    Q("hard", "Your edit has a voice at -6 dB peaks and music at the same level. Viewers say it's hard to hear you. What is the fix?", "Lower the music well below the voice so speech stays clear", ["Raise both tracks to 0 dB", "Remove the voice track", "Raise the music above the voice"], "Speech should sit clearly above background music."),
    Q("medium", "You hire a freelance editor. What helps them most?", "A brief with goal, style references, timestamps and deadline", ["Just the raw files and 'make it viral'", "No instructions, so they can be creative", "A request to match a famous creator's style exactly, with no other notes on your goal"], "Clear briefs save rounds of changes."),
    Q("easy", "Your phone is your only editor. Which is the most important skill to learn first?", "Clean cuts, captions and audio levels", ["3D titles, particle effects and animated transitions between every single shot", "Green-screen compositing", "Film-grain colour grading"], "The basics make the biggest difference to viewers."),
    Q("hard", "A Telugu video's retention drops at every slide-like explanation. What editing change helps most?", "Break long explanations with visuals, examples and quicker cuts", ["Make each slide stay on screen longer, so viewers have more time to read every word", "Remove captions from those parts", "Move all explanations to the end"], "Visual variety keeps attention through dense parts."),
])
QS["s5"] = ("package", [
    Q("easy", "What does click-through rate (CTR) measure?", "Out of people shown your thumbnail, the share who clicked", ["How long people watched", "How many of the people who watched then went on to subscribe to the channel", "How many people liked the video"], "CTR = clicks / impressions."),
    Q("easy", "A video had 40,000 impressions and 2,400 views from impressions. What is its impressions CTR?", "6%", ["2.4%", "16.7%", "60%"], "2,400 / 40,000 = 0.06 = 6%.", chk="pct(F(2400, 40000))"),
    Q("easy", "Which thumbnail is most likely to work on a phone screen?", "One clear face or object, strong contrast, three words or fewer", ["A full paragraph of small text", "Ten small images in a grid", "A dark, moody photo with a full sentence of thin white text across the bottom"], "Thumbnails are tiny; they must read in a glance."),
    Q("medium", "Title: 'I Quit My Job'. Thumbnail: the same words in big text. What is the problem?", "They repeat each other instead of adding to one idea", ["The title is too short to rank", "Thumbnails should never have any text on them, because YouTube reads only the title", "Titles must include the year"], "Title and thumbnail should work together, each adding something."),
    Q("medium", "What are chapters in a YouTube description?", "Timestamps that split the video into labelled sections", ["Links to your other social accounts", "A list of tags in the description", "Subtitles in other languages"], "Chapters help viewers jump and can show in search."),
    Q("medium", "Most of a tutorial's views come from YouTube search. What should you focus on when packaging similar videos?", "Titles that match what people type, with a clear promise", ["Shocking thumbnails that grab attention even if they are unrelated to the actual topic", "Very vague titles to create mystery", "Titles in all caps with many emojis"], "Search traffic rewards clear, matching titles."),
    Q("easy", "Which title is honest and still clickable?", "I Used Only UPI for 30 Days: Here's What Broke", ["You Won't BELIEVE What Happened When I Tried UPI (Shocking)", "UPI Is Banned From Tomorrow!!!", "Video 23"], "It is specific, curious and true to the video."),
    Q("medium", "Why decide the title and thumbnail before you script?", "It forces a clear promise that the whole video must deliver", ["YouTube needs a final title and thumbnail before it will let the upload start at all", "It makes editing unnecessary", "Scripts are not needed after that"], "Packaging-first planning makes stronger videos."),
    Q("hard", "Video A: CTR 9%, average view duration 1:10 of 10:00. Video B: CTR 4.5%, 6:30 of 10:00. What does A most likely suggest?", "The packaging overpromised or the opening didn't deliver", ["A is the better video in every way", "B's thumbnail was misleading", "A should have a longer title"], "High clicks with fast drop-off often means a mismatch."),
    Q("hard", "A year-old video still gets search views but its CTR fell from 7% to 3%. What is a reasonable test?", "Try a fresher thumbnail and title and compare CTR over the next weeks", ["Delete it and re-upload the same file, so YouTube treats it as a brand-new video", "Make it private for a month", "Add 50 more tags"], "Updating packaging is a low-cost test on older videos."),
])
QS["s6"] = ("shorts", [
    Q("easy", "In a Short or Reel, when must the hook land?", "In the first one or two seconds", ["After a 10-second intro", "Only at the end", "In the caption, not the video"], "Viewers swipe in an instant."),
    Q("easy", "What is repurposing?", "Turning one piece of content into several formats", ["Deleting old videos", "Uploading someone else's video", "Changing your channel name"], "One long video can feed many Shorts, Reels and posts."),
    Q("medium", "Why avoid uploading a clip with another app's watermark to Instagram Reels?", "Platforms prefer original, native content and may show it to fewer people", ["Watermarks are illegal in India", "Reels can't play videos with a watermark, so the upload fails or shows a black screen", "It makes the file too large"], "Upload a clean, platform-native version."),
    Q("medium", "A trending audio is popular, but it has nothing to do with your finance channel. What is the best move?", "Skip it, or use it only if you can tie it to your topic", ["Use it anyway on every post this week", "Stop making finance content", "Copy another creator's popular video with it, since a proven idea is safer"], "Trends help only when they fit your audience."),
    Q("easy", "How can a Short help a long video?", "It can tease a moment and link viewers to the full video", ["It replaces the need for long videos", "It lowers the long video's views", "It has no link to long videos"], "Shorts can be a doorway to your main content."),
    Q("medium", "Which is a good reason to do a YouTube live stream?", "Answer viewer questions in real time and build community", ["To avoid any planning", "Because live videos never need a topic or plan, so they are faster than editing a video", "To show a blank screen for an hour"], "Live works best with a clear purpose and active chat."),
    Q("hard", "Your Reels get many views but few followers. What is a likely cause?", "The Reels entertain but don't show what your account is about", ["Reels can never bring followers", "Your profile picture is too bright", "You post too few hashtags"], "Make the account's value clear so viewers want more."),
    Q("medium", "You turn a 12-minute video into Shorts. Which clip is the best pick?", "A self-contained moment with a clear payoff in under a minute", ["The first minute, including the intro", "A random middle section that needs the earlier context, so viewers go and watch the rest", "The end screen and outro"], "Each Short must make sense alone."),
    Q("easy", "Why add on-screen captions to Shorts and Reels?", "Many people scroll with sound off", ["They are required to upload", "They change the video's aspect ratio", "They hide the watermark"], "Text keeps silent viewers watching."),
    Q("hard", "You post the same video on YouTube Shorts and Instagram Reels. What is the most sensible approach?", "Export clean versions and adapt captions and cover to each platform", ["Screen-record one platform and post it on the other", "Post only on one platform, because YouTube and Instagram don't allow the same video on both", "Use different videos with no link between them"], "Native, clean uploads fit each platform's audience."),
])
QS["s7"] = ("analytics", [
    Q("easy", "What does average view duration tell you?", "How long, on average, people watched the video", ["How many people clicked", "How many people subscribed", "How many comments you got"], "It shows whether the content holds attention."),
    Q("easy", "A video got 12,000 views and 1,800 hours of watch time. What is its average view duration?", "9 minutes", ["6 minutes", "15 minutes", "1.5 minutes"], "1,800 x 60 / 12,000 = 9 minutes.", chk="str(F(1800 * 60, 12000)) + ' minutes'"),
    Q("medium", "Your retention graph shows a big drop at 0:45, right after a long sponsor read. What should you test next time?", "A shorter sponsor segment placed after the first key point", ["Removing all chapters", "Making the intro longer", "Posting at a different time only"], "Retention graphs show exactly where viewers leave."),
    Q("easy", "Which is the most useful single lesson to record after a video?", "One specific thing to repeat or change next time", ["The number of likes only", "Which competitor did better", "Nothing yet; analytics only become useful once a channel has more than a lakh subscribers"], "Small lessons compound into growth."),
    Q("medium", "Most of your views come from 'Browse features' and 'Suggested videos'. What does that mean?", "YouTube is recommending your videos to viewers", ["Most views come from Google search", "Viewers are typing your channel name", "Your videos are embedded on other websites and blogs, and people watch them there"], "Recommendation traffic depends on CTR and satisfaction."),
    Q("medium", "Your channel earned ₹9,000 from 2,25,000 views last month. What was your RPM (revenue per 1,000 views)?", "₹40", ["₹25", "₹4", "₹400"], "9,000 / 225 = ₹40 per 1,000 views.", chk="rs(F(9000 * 1000, 225000))"),
    Q("hard", "What is the difference between CPM and RPM for a creator?", "CPM is what advertisers pay per 1,000 ad impressions; RPM is what you earn per 1,000 views", ["They are the same number with different names", "RPM is what advertisers pay per 1,000 ad impressions; CPM is what you earn per 1,000 views", "CPM counts likes; RPM counts comments"], "RPM is after YouTube's share and counts all views."),
    Q("medium", "Someone offers '10,000 subscribers for ₹2,000'. What is the right response?", "Refuse: fake subscribers break the rules and hurt your reach", ["Accept; bigger subscriber numbers help you get brand deals, and nobody can really tell", "Accept only half of them", "Ask for 20,000 at the same price"], "Fake engagement violates policies and ruins analytics."),
    Q("easy", "Why reply to comments in the first hours after publishing?", "It builds community and encourages more viewers to engage", ["YouTube pays per comment reply", "It hides negative comments", "Each reply directly adds to your subscriber count and raises your channel's ranking"], "Engaged viewers return."),
    Q("hard", "A collaboration video got many views, but the new viewers didn't return. What should you change in future collabs?", "Pick partners whose audience matches your niche and language", ["Stop doing collaborations completely", "Only collaborate with the biggest channel you can find, whatever their niche or language", "Ask partners for their passwords to post"], "Audience fit matters more than the partner's size."),
])
QS["s8"] = ("brand", [
    Q("easy", "A brand pays you to feature its earphones. What should you do?", "Disclose the paid partnership clearly at the start", ["Mention it only if a viewer asks", "Hide it in tags", "Say it's your own honest pick with no mention of payment"], "Viewers must know when content is paid; ASCI guidelines expect clear disclosure."),
    Q("easy", "What is a media kit?", "A short document with your audience, best work and rates for brands", ["Your editing software settings", "A box of free products", "A list of your passwords"], "It helps brands decide quickly."),
    Q("medium", "Is 'fair use' a guaranteed right to use any clip if you credit the owner?", "No: it is a limited, case-by-case idea, and credit alone does not make use fair", ["Yes, credit always makes it fair", "Yes, as long as the clip is under 10 seconds and the owner is named in the video description", "Yes, if your channel isn't monetised"], "Fair use (fair dealing in India) depends on purpose and amount; credit is not permission. Ask an expert for real cases."),
    Q("medium", "Which should be in writing before a brand shoot?", "Deliverables, dates, usage rights, approval rounds and payment terms", ["Only the brand's logo", "Just a phone call promise from the brand manager, since written terms slow down deals", "Your favourite colour"], "Written terms prevent disputes."),
    Q("easy", "What can happen if a video breaks YouTube's Community Guidelines?", "It can be removed and the channel can get a warning or strike", ["Nothing much; the guidelines are only advice, and YouTube steps in only for court orders", "YouTube pays a fine to the creator", "The video gets more reach"], "Repeated strikes can lead to channel termination."),
    Q("medium", "A skin-care brand wants you to say its cream 'cures acne in 3 days'. What should you do?", "Refuse the false claim and talk only about your honest experience", ["Say it as written; the brand wrote the line, so the brand alone takes all responsibility", "Say it in small text on screen", "Say it without disclosure"], "Misleading claims harm viewers and creators; health claims need extra care."),
    Q("medium", "What is an affiliate link?", "A tracked link that pays you a commission on sales", ["A link to your own channel", "A free product you keep", "A link that blocks ads"], "Disclose affiliate links too."),
    Q("hard", "A brand offers ₹20,000 for one video and wants to use it in its own ads for a year. What should you negotiate?", "A separate fee for ad usage rights and their duration", ["Charge less, since ads give you exposure", "Nothing extra; ask them to share your channel link in their ads, which is fair payment", "Accept any term to keep the deal"], "Usage rights have value; price them separately."),
    Q("easy", "Why turn on 2-step verification on your channel's Google account?", "It protects the channel from being hacked and stolen", ["It increases ad revenue", "YouTube shows it as a badge", "It makes uploads faster"], "Hacked channels are a common, serious loss."),
    Q("hard", "Brand deals start paying more than your salary. A friend says you 'don't need to worry about GST or tax'. What is the sensible step?", "Speak to a chartered accountant about your income and GST", ["Ignore it until a notice arrives, since creators' income is usually treated as a hobby", "Ask your viewers in a poll", "Stop all brand deals"], "Tax rules depend on your situation; get professional advice."),
])
QS["s9"] = ("creatorproj", [
    Q("easy", "Which set of work is strongest to show a media company hiring a creator?", "Three to five published videos with their analytics and what you learned", ["Every video you ever made, including deleted and private ones, to show how much work you did", "Only a list of channels you like watching", "Unpublished raw footage with no edit"], "Fewer, better, explained videos win."),
    Q("medium", "How should you describe your channel in an interview?", "'Telugu tech channel, 18 videos; my best got 9% CTR and 52% retention'", ["'I have a YouTube channel and I'm very passionate about making videos for my audience'", "'I make good videos that people like a lot'", "'My channel will go viral soon, I'm sure'"], "Specific numbers are easy to trust and discuss."),
    Q("medium", "You re-edited an old video to fix its retention. What makes this project convincing?", "Before and after retention graphs with the changes you made", ["Saying the new version 'feels much better' and that friends who watched it agreed", "Only the new video with no comparison", "A screenshot of the like count"], "Evidence of the fix shows real skill."),
    Q("easy", "Your mock sponsored video is for a made-up brand. What should it include?", "A clear paid-partnership disclosure, as a real one would", ["A real brand's logo as if they paid", "No disclosure, since it isn't a real paid deal and a label would confuse the viewer", "Claims the product cures problems"], "Show you know the rules, even in samples."),
    Q("hard", "An interviewer says your videos have low views. What is the best answer?", "Explain what the numbers taught you and what you'd change for their channel", ["Explain that the algorithm favours big channels, so views say nothing about your skill", "Say views don't matter at all", "Promise you'll buy views next time"], "Thinking from data matters more than raw views."),
])

TASKS = {
    "s1": ["Write a one-line channel statement (viewer, topic, language) and list 3 content pillars with 5 video ideas each.",
           "Study 10 channels in your niche: note their best video, its title, thumbnail and first 30 seconds, and one gap you could fill."],
    "s2": ["Write a full script for a 6-minute explainer with a hook, promise, three points and a payoff, then read it aloud and cut 15% of it.",
           "Write 5 different hooks for the same video and record each; pick the best with a friend who hasn't seen the script."],
    "s3": ["Shoot the same 1-minute talking-head clip in three light setups (window, room light, lamp) and compare them side by side.",
           "Record a short tutorial with screen recording and a voice-over, checking audio on headphones before and after."],
    "s4": ["Edit a 10-minute raw recording down to 5 minutes with captions, B-roll and music at the right level.",
           "Write a one-page editing brief (goal, style, references, timestamps) that a freelance editor could follow."],
    "s5": ["Design 3 thumbnails and 3 titles for one video and test them at phone size with 5 people.",
           "Add chapters, a clear description and end screens to two of your videos and note any CTR change after two weeks."],
    "s6": ["Cut 3 Shorts or Reels from one long video, each with a 2-second hook and captions.",
           "Run a 20-minute live Q&A for your audience (or friends) with planned topics and note what worked."],
    "s7": ["Review your last 5 videos at 28 days: CTR, average view duration, retention drop points and one lesson each.",
           "Find the video with the best retention and write down three things to repeat."],
    "s8": ["Make a one-page media kit and rate card for your channel with honest numbers.",
           "Write a simple brand-deal checklist: deliverables, dates, usage rights, disclosure, revisions and payment terms."],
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
