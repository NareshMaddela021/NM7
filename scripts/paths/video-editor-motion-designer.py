#!/usr/bin/env python3
"""Video Editor / Motion Designer: writes the roadmap and quiz JSON.

python3 scripts/paths/video-editor-motion-designer.py            write both files
python3 scripts/paths/video-editor-motion-designer.py --verify   also recompute every number question (exact fractions where money or percent is involved)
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

ROLE = "video-editor-motion-designer"

# ---------------------------------------------------------------- roadmap

PR = web("Adobe Premiere Pro user guide", "https://helpx.adobe.com/premiere-pro/user-guide.html")
AE = web("Adobe After Effects user guide", "https://helpx.adobe.com/after-effects/user-guide.html")
RESOLVE = web("DaVinci Resolve free training (Blackmagic Design)", "https://www.blackmagicdesign.com/products/davinciresolve/training")
FRAMEIO = web("Frame.io Insider (editing and post articles)", "https://blog.frame.io/")

S = []
S.append(step(1, "Editing basics and storytelling", "2-3 weeks",
    [("Core", ["How editing tells a story", "Shot types and camera angles", "Continuity and the 180-degree rule", "Cuts: hard, jump, match, J and L",
               "Pacing and rhythm", "Cutting to music", "Story structure: hook, middle, payoff", "Frame rates and resolution basics"]),
     ("Advanced", ["B-roll and cutaways", "Montage", "Studying edits in films and ads"])],
    tips(["Watch a scene you love with the sound off and count the cuts; then with sound only.", "Edit the same footage twice in two styles, a calm one and a fast one."],
         ["Adding transitions and effects to hide a weak story.", "Keeping every good shot; cutting is choosing."],
         ["A one-minute story with no dialogue", "Using a J-cut so a scene change feels smooth"]),
    [RESOLVE, FRAMEIO, yt("Film Riot", "filmriot"), yt("Premiere Gal", "PremiereGal")],
    note="Start with free software (DaVinci Resolve) and a phone. Story and timing matter more than an expensive laptop on day one."))
S.append(step(2, "Premiere Pro or DaVinci Resolve", "3-4 weeks",
    [("Core", ["Project and sequence settings", "Importing and organising media in bins", "Timeline tools: ripple, roll, slip and slide", "Keyboard shortcuts for speed",
               "Transitions and when not to use them", "Titles and lower thirds", "Speed changes, ramps and slow motion"]),
     ("Advanced", ["Multicam editing", "Nested sequences and compound clips", "Proxy workflow", "Moving between Premiere Pro and Resolve"])],
    tips(["Pick one editor and learn its shortcuts for cut, ripple delete and zoom on day one.", "Name bins and clips before you edit; future you will thank you."],
         ["Editing straight from a phone gallery with no folder structure.", "Cutting with the mouse only; it is three times slower."],
         ["Editing a 3-camera podcast with multicam in one pass", "Smooth speed ramps for a sports or dance clip"]),
    [PR, RESOLVE, yt("Premiere Gal", "PremiereGal"), yt("Justin Odisho", "JustinOdisho"), yt("Casey Faris", "CaseyFaris")],
    milestone="Video Editor intern"))
S.append(step(3, "Audio for video", "2 weeks",
    [("Core", ["Audio levels and meters (dBFS)", "Cleaning dialogue and noise reduction", "Music and sound effects", "Ducking music under voice", "Loudness (LUFS) for platforms",
               "Recording a clean voiceover", "Syncing audio and video"]),
     ("Advanced", ["EQ and compression basics", "Royalty-free music and licences", "Room tone and audio fades"])],
    tips(["Edit with headphones and check the final mix on phone speakers too.", "Fix sound first: viewers forgive average video, not bad audio."],
         ["Using trending film songs in client or YouTube videos without a licence.", "Music louder than the voice."],
         ["A clean voiceover recorded in a quiet cupboard full of clothes", "A sound design pass that makes a plain clip feel cinematic"]),
    [web("YouTube Help: Audio Library", "https://support.google.com/youtube/answer/3376882"), web("EBU R 128 loudness recommendation", "https://tech.ebu.ch/publications/r128"),
     PR, yt("Casey Faris", "CaseyFaris"), yt("Film Riot", "filmriot")]))
S.append(step(4, "Colour correction and grading", "2-3 weeks",
    [("Core", ["Correction vs grading", "Exposure and white balance", "Scopes: waveform, vectorscope, histogram", "Skin tones", "Matching shots", "LUTs",
               "Log footage and Rec.709"]),
     ("Advanced", ["DaVinci Resolve nodes", "Secondary corrections and masks", "Creative looks for films and ads"])],
    tips(["Trust the scopes, not your laptop screen, which may show colours wrong.", "Correct every shot to neutral first, then add the look."],
         ["Pushing saturation until skin turns orange.", "Slapping a LUT on every clip without correcting first."],
         ["Matching footage from a phone and a mirrorless camera", "A consistent look across a whole wedding film"]),
    [RESOLVE, web("DaVinci Resolve (official page and downloads)", "https://www.blackmagicdesign.com/products/davinciresolve"), yt("Casey Faris", "CaseyFaris"), yt("Justin Odisho", "JustinOdisho")]))
S.append(step(5, "Motion graphics with After Effects", "3-4 weeks",
    [("Core", ["Compositions and layers", "Keyframes and interpolation", "Easing and the graph editor", "Shape layers", "Masks and track mattes", "Text animation",
               "Logo animation"]),
     ("Advanced", ["Expression basics (wiggle, loopOut)", "Parenting and null objects", "Motion Graphics templates (MOGRT)", "Lottie animations for apps"])],
    tips(["Learn the graph editor early; good easing is most of what makes motion look professional.", "Recreate one ad animation you like each week."],
         ["Using default linear keyframes everywhere.", "Downloading huge template packs instead of learning the basics."],
         ["A logo reveal that matches the brand's personality", "Editable title templates editors can reuse in Premiere"]),
    [AE, web("Lottie (official docs)", "https://airbnb.io/lottie/"), yt("Ben Marriott", "BenMarriott"), yt("School of Motion", "schoolofmotion"), yt("Jake In Motion", "JakeInMotion")],
    milestone="Motion Graphics Designer (junior)"))
S.append(step(6, "Animation principles and VFX basics", "2-3 weeks",
    [("Core", ["12 principles of animation for motion design", "Timing and spacing", "Kinetic typography", "2D explainer animation", "Green screen keying",
               "Motion tracking", "Rotoscoping basics"]),
     ("Advanced", ["3D layers and cameras in After Effects", "Particle effects basics", "Stabilising and cleaning up shots"])],
    tips(["Animate a bouncing ball and a pendulum before any big project; they teach timing.", "Plan VFX on set: even green screen lighting saves hours later."],
         ["Over-using flashy effects that distract from the message.", "Keying footage with uneven, wrinkled green cloth."],
         ["A 30-second kinetic type video to a voiceover", "Replacing a sign in a handheld shot with a clean track"]),
    [AE, yt("Video Copilot", "videocopilot"), yt("Alan Becker Tutorials", "AlanBeckerTutorials"), yt("School of Motion", "schoolofmotion")]))
S.append(step(7, "Formats, export and platforms", "2 weeks",
    [("Core", ["Codecs and containers (H.264, H.265, ProRes)", "Bitrate and file size", "Aspect ratios for YouTube, Reels and Shorts", "Export settings for each platform",
               "Subtitles and captions (SRT)", "Thumbnails and the first 3 seconds", "Archiving and backups"]),
     ("Advanced", ["Broadcast and OTT delivery specs", "Frame rate conversion", "Editing hardware: storage, RAM and GPU"])],
    tips(["Keep export presets for each platform so every delivery is right first time.", "Watch every export start to end before you send it."],
         ["Exporting a 4 GB file to share a draft on WhatsApp.", "Keeping projects on one drive with no backup."],
         ["One master edit cut down into 16:9, 1:1 and 9:16 versions", "Captions in Hindi and English for the same video"]),
    [web("YouTube Help: recommended upload encoding settings", "https://support.google.com/youtube/answer/1722171"), PR, RESOLVE, yt("Premiere Gal", "PremiereGal")]))
S.append(step(8, "Client work, workflow and AI tools", "2 weeks",
    [("Core", ["Reading a brief and script", "Rough cut, fine cut and final", "Feedback with timecodes", "Version names and folder structure", "Quotes and timelines in rupees",
               "Music and footage rights"]),
     ("Advanced", ["AI tools: auto captions, text-based editing, voice clean-up", "Working with directors and YouTubers", "Wedding and event video workflows",
                   "Handing over and archiving projects"])],
    tips(["Agree on length, style, references, revision rounds and deadline before you open the editor.", "Send drafts with burnt-in timecode so notes are exact."],
         ["Unlimited free revisions.", "Using AI voice or face tools on real people without their permission."],
         ["Turning a 3-hour event into a 3-minute highlight the client shares everywhere", "A folder template you reuse on every project"]),
    [FRAMEIO, PR, web("YouTube Creators", "https://www.youtube.com/creators/"), yt("Film Riot", "filmriot")],
    milestone="Video Editor, Motion Designer"))

PROJECTS = [
    P("youtube-edit", "YouTube video edit",
      "Edit an 8-10 minute talking-head video with B-roll, captions, music, colour correction, chapters and a thumbnail."),
    P("reels-pack", "Reels and Shorts pack",
      "Five vertical videos for a made-up cafe or clothing brand: strong 3-second hooks, captions, beat-synced cuts and a consistent style."),
    P("motion-explainer", "Motion graphics explainer",
      "A 60-second animated explainer (for example, how UPI AutoPay works) with voiceover, kinetic type, icons and sound effects."),
    P("graded-short", "Short film or ad with colour grade",
      "A 1-2 minute story or ad with sound design and a graded look, plus a before-and-after grade comparison."),
]
S.append(projects_step("4-6 weeks", "Video Editor (fresher), Junior Motion Designer",
    "A project ticks only when you add its project files link and a video link.", "Video link (YouTube, Vimeo or Drive)", PROJECTS,
    tips(["Cut a 60-90 second showreel from your best moments; put the strongest shot first.", "Use footage you shot or have rights to, or free stock with a clear licence."],
         ["Reels made of copyrighted film clips and songs.", "Long showreels that start with your logo for 10 seconds."],
         ["A breakdown video showing layers behind one motion shot", "Before and after for audio clean-up and colour"]),
    [web("Pexels free stock videos", "https://www.pexels.com/videos/"), web("YouTube Help: Audio Library", "https://support.google.com/youtube/answer/3376882")]))
S.append(interview_step("1-2 weeks", "Brief -> Story -> Rough cut -> Fine cut -> Sound and colour -> Delivery",
    ["Showreel review", "Editing test from raw footage", "Software skills test", "Motion graphics task", "Technical questions: codecs, audio and colour",
     "Client and feedback scenarios"],
    tips(["Practise a timed edit: 20 minutes of raw footage into a 60-second cut in 2 hours.", "Explain one project with the framework, including what you cut and why."],
         ["Blaming the footage in an editing test.", "Claiming After Effects skills when you have only used templates."],
         ["Explaining how you fixed bad audio or mismatched cameras", "Showing the same story cut for YouTube and for Reels"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": "Video Editor / Motion Designer",
    "line": f"Edit videos and make moving graphics for YouTube, Reels, ads and films: storytelling, Premiere Pro or DaVinci Resolve, audio, colour, After Effects, animation and VFX basics, and delivery. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Story first, effects last.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any student or graduate; mass comm, multimedia or none", "time": "5-7 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already edits Reels, YouTube or event videos", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already edits for clients in Premiere Pro or Resolve", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Reels Editor, YouTube Editor, Assistant Editor and Junior Motion Graphics roles. A strong 60-second showreel matters more than your degree.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Cut footage into a clear, well-paced story", "Edit fast in Premiere Pro or DaVinci Resolve", "Mix clean, platform-ready audio",
               "Correct and grade colour using scopes", "Animate titles, logos and explainers in After Effects", "Export the right file for every platform"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("vedbase", [
    Q("easy", "The sound of the next shot starts before its picture appears. Which cut is this?", "J-cut", ["L-cut", "Jump cut", "Match cut"],
      "In an L-cut the sound of the previous shot carries on over the next picture."),
    Q("easy", "Two shots of the same person from almost the same angle, with a visible jump between them, make a...", "jump cut", ["match cut", "cutaway", "J-cut"],
      "Jump cuts are common in vlogs; in films they are used on purpose."),
    Q("easy", "B-roll is...", "extra footage that supports the main shot, like hands typing while someone talks about work",
      ["the second camera's audio", "footage that was deleted", "a type of transition"], "B-roll adds visuals and hides cuts in interviews."),
    Q("easy", "What is the main job of the first 3 seconds of a Reel?", "Hook viewers so they keep watching", ["Show the brand logo for 3 seconds",
      "Play silence", "Show the credits"], "Most viewers decide to stay or swipe almost at once."),
    Q("medium", "The 180-degree rule says...", "keep the camera on one side of an imaginary line between two people so their screen direction stays consistent",
      ["never use more than 180 shots", "rotate the camera 180 degrees between cuts", "always shoot from behind the subject"], "Crossing the line confuses who is looking where."),
    Q("medium", "Cutting from a spinning wheel to a spinning ceiling fan to link two scenes is a...", "match cut", ["jump cut", "L-cut", "freeze frame"],
      "Match cuts link scenes through shape, motion or sound."),
    Q("medium", "At 25 fps, how many frames are in a 10-second clip?", "250", ["25", "100", "300"], "25 x 10 = 250.", chk=("25 * 10", "250")),
    Q("medium", "Video made for Indian TV (a PAL region) is usually shot and edited at...", "25 fps (or 50)", ["29.97 fps", "12 fps", "23.976 fps only"],
      "PAL regions use 25 and 50; NTSC regions use 29.97 and 59.94."),
    Q("hard", "An interview edit feels slow. Which change usually helps most without losing meaning?", "Trim pauses, repeats and filler words, and cover the cuts with B-roll",
      ["Add a slow fade between every sentence", "Speed up the whole video to 1.5x", "Add louder background music"], "Tight edits keep meaning and lose waiting."),
    Q("hard", "In a wedding highlight, the music has a strong beat but your cuts feel random. What fixes it?",
      "Mark the beats and cut on or just before them, matching shot length to the music's energy", ["Use a cross-dissolve on every cut",
      "Mute the music", "Make every shot exactly 5 seconds"], "Rhythm comes from cutting with the music."),
])
QS["s2"] = ("vednle", [
    Q("easy", "Before you start editing, footage should be organised into...", "bins (folders) by type, scene or day, with clear names",
      ["one big folder called 'New'", "the desktop", "the recycle bin"], "Organised media makes editing faster."),
    Q("easy", "Which edit trims a clip and closes the gap so later clips shift left?", "Ripple edit", ["Rolling edit", "Slip edit", "Rate stretch"],
      "Ripple keeps the timeline gap-free."),
    Q("easy", "Lower thirds are...", "titles in the lower part of the frame showing a person's name or role", ["the bottom third of the audio track",
      "black bars on the screen", "a type of camera lens"], "Keep them short and readable."),
    Q("easy", "Which free editor is used for professional editing and colour grading?", "DaVinci Resolve", ["Photoshop", "Illustrator", "Lightroom"],
      "Resolve's free version covers most freelance work."),
    Q("medium", "A slip edit...", "changes which part of a clip is used without moving it on the timeline",
      ["moves the clip to a new track", "deletes the clip's audio", "joins two clips into one"], "The clip's position and length stay the same."),
    Q("medium", "Your laptop stutters when playing 4K footage. What is the standard fix?", "Create proxies (smaller copies) and edit with them",
      ["Export the footage to GIF", "Edit with the screen off", "Delete half the footage"], "Proxies relink to the full files at export."),
    Q("medium", "A podcast was recorded on 3 cameras. Which feature lets you switch angles while they stay in sync?", "Multicam editing",
      ["Nested titles", "Track matte", "Audio ducking"], "Sync by audio or timecode, then cut live between angles."),
    Q("medium", "A 6-second clip is slowed to 50% speed. How long does it now play?", "12 seconds", ["3 seconds", "6 seconds", "9 seconds"],
      "Half the speed means double the time.", chk=("6 / F(1, 2)", "12")),
    Q("hard", "Footage shot at 100 fps is played back on a 25 fps timeline, showing every frame. How many times slower is it?", "4 times", ["2 times", "25 times", "100 times"],
      "100 / 25 = 4, so 2 seconds of action plays for 8 seconds.", chk=("F(100, 25)", "4")),
    Q("hard", "Your YouTube sequence is 1920 x 1080 and a client sends vertical phone clips. What should you do?",
      "Reframe or place the clip over a blurred or designed background instead of stretching it", ["Stretch it to fill the frame",
      "Rotate it 90 degrees", "Refuse the clips"], "Never distort people's faces by stretching."),
])
QS["s3"] = ("vedaudio", [
    Q("easy", "On a digital audio meter, what happens if the level hits 0 dBFS?", "The audio clips and distorts", ["It becomes silent", "It gets clearer",
      "It turns into stereo"], "Digital audio can't go above 0 dBFS."),
    Q("easy", "Lowering music automatically whenever someone speaks is called...", "ducking", ["panning", "clipping", "keying"], "Ducking keeps speech clear."),
    Q("easy", "Where can YouTubers find free music and sound effects they are allowed to use in their videos?", "The YouTube Audio Library",
      ["Any song on a streaming app", "Film songs from the radio", "Music from another creator's video"], "Check each track's licence terms."),
    Q("easy", "What is the best way to record a clean voiceover at home?", "A quiet, soft-furnished room, the mic close to the mouth and a test recording first",
      ["A large empty hall", "Next to a ceiling fan", "With the mic across the room"], "Soft things absorb echo."),
    Q("medium", "Dialogue in an online video usually peaks around...", "-12 to -6 dBFS", ["0 to +6 dBFS", "-40 dBFS", "-60 dBFS"],
      "That leaves headroom and keeps speech clear."),
    Q("medium", "YouTube turns down videos louder than its reference level. That reference is commonly given as about...", "-14 LUFS", ["0 LUFS", "-30 LUFS", "+6 LUFS"],
      "Mixing much louder doesn't help; it is turned down."),
    Q("medium", "Room tone is used to...", "fill gaps between dialogue edits so the background sound doesn't suddenly drop out",
      ["tune the voice", "add echo to music", "measure the room's size"], "Record 30 seconds of silence on every location."),
    Q("medium", "A clap at the start of a take helps you...", "sync sound from a separate recorder with the video", ["test the lights", "wake up the actors",
      "measure loudness"], "The sharp spike lines up with the frame where the hands meet."),
    Q("hard", "The broadcast loudness recommendation EBU R 128 sets an integrated loudness target of...", "-23 LUFS", ["-14 LUFS", "-6 LUFS", "0 LUFS"],
      "Streaming platforms often use louder targets than broadcast."),
    Q("hard", "A client wants a trending film song in their paid YouTube ad because 'everyone uses it on Instagram'. What do you say?",
      "It needs a licence for commercial use; without one the ad risks copyright claims or takedowns", ["It's fine if the song plays for under 30 seconds",
      "It's fine if you credit the singer", "It's fine because it's trending"], "Use licensed or royalty-free music."),
])
QS["s4"] = ("vedcolour", [
    Q("easy", "What is the difference between colour correction and colour grading?", "Correction fixes exposure and white balance; grading creates a mood or look",
      ["They are the same thing", "Grading is only for photos", "Correction adds film grain"], "Correct first, then grade."),
    Q("easy", "Which scope shows brightness across the frame from left to right?", "Waveform", ["Vectorscope", "Audio meter", "Timecode window"],
      "The vectorscope shows hue and saturation."),
    Q("easy", "A LUT is...", "a lookup table that maps colours to new values, often to convert log footage or add a look",
      ["a type of microphone", "a lens filter", "a video codec"], "Apply LUTs after basic correction."),
    Q("easy", "Footage looks orange because it was shot under warm bulbs with a daylight white balance. What do you adjust?", "White balance (temperature) towards blue",
      ["Saturation up", "Sharpness up", "Frame rate"], "Neutralise the colour cast first."),
    Q("medium", "On a vectorscope, skin tones of every complexion usually sit near...", "the skin tone line between red and yellow", ["the blue corner",
      "the exact centre", "the green edge"], "Brightness differs between people, but the hue stays close to that line."),
    Q("medium", "Log footage looks flat and grey straight from the camera because...", "it keeps more dynamic range for grading and needs converting, for example to Rec.709",
      ["the camera is broken", "it was shot at night", "it has no colour data"], "Convert with a LUT or colour space transform."),
    Q("medium", "Making two shots of the same scene from different cameras look the same is called...", "shot matching", ["keying", "rendering", "proxying"],
      "Match exposure, white balance and contrast using scopes."),
    Q("medium", "In DaVinci Resolve's Color page, adjustments are stacked in...", "nodes", ["bins", "markers", "audio tracks"], "Each node does one job, like exposure or a mask."),
    Q("hard", "A bright sky sits flat at 100% on the waveform. What does that mean?", "Highlight detail is clipped and mostly lost, so you can only soften it, mask it or reshoot",
      ["The sky is perfectly exposed", "The footage is in log", "The audio is too loud"], "Expose for highlights when you shoot."),
    Q("hard", "A client wants their brand red to look the same in every shot of an ad. What helps most?",
      "Isolate the red with a qualifier (secondary correction) and check it on the vectorscope in each shot", ["Raise saturation on the whole image",
      "Apply a random LUT", "Turn every shot black and white except the logo"], "Secondaries change one colour without touching the rest."),
])
QS["s5"] = ("vedae", [
    Q("easy", "In After Effects, a container with its own size, frame rate and length is a...", "composition", ["bin", "sequence marker", "preset"],
      "Comps can be nested inside other comps."),
    Q("easy", "Keyframes mark...", "a property's value at a point in time, and After Effects fills in the frames between",
      ["the start of the audio", "only the first frame of a video", "colour labels"], "Two keyframes are enough to animate."),
    Q("easy", "Easy Ease makes an animation...", "slow in and slow out, so it looks more natural", ["play backwards", "loop forever", "lose its keyframes"],
      "Real objects speed up and slow down."),
    Q("easy", "Which layer type lets you draw vector shapes directly in After Effects?", "Shape layer", ["Adjustment layer", "Null object", "Camera layer"],
      "Shape layers stay sharp at any size."),
    Q("medium", "A track matte is used to...", "show one layer only through the shape or brightness of another layer", ["track camera movement",
      "sync audio", "speed up rendering"], "Common for text reveals."),
    Q("medium", "The expression wiggle(2, 30) on Position makes a layer...", "shake randomly about 2 times a second by up to 30 pixels",
      ["move 2 pixels every 30 frames", "rotate 30 degrees twice", "fade in over 2 seconds"], "First value is frequency, second is amount."),
    Q("medium", "To move a group of layers together, a common trick is to...", "parent them to a null object and animate the null",
      ["merge all layers into one image", "copy the keyframes to each layer by hand", "render them separately"], "Nulls are invisible controllers."),
    Q("medium", "What does loopOut() do on an animated property?", "Repeats its keyframes after the last one", ["Deletes the keyframes", "Plays the layer backwards once",
      "Exports a GIF"], "Handy for spinning icons and loaders."),
    Q("hard", "Editors in your team need to change title text in Premiere Pro without opening After Effects. What do you build?",
      "Motion Graphics templates (MOGRTs) with editable fields, made in the Essential Graphics panel", ["A new After Effects project for each title",
      "PNG images of every title", "A LUT"], "Templates let editors reuse your animation safely."),
    Q("hard", "An app team wants your animated icon inside their Android and iOS app at a tiny file size. What format is commonly used?",
      "Lottie (a JSON animation, exported with the Bodymovin plugin)", ["Uncompressed AVI", "A 4K ProRes file", "A PSD file"], "Lottie plays vector animation in apps."),
])
QS["s6"] = ("vedvfx", [
    Q("easy", "In the 12 principles of animation, 'anticipation' means...", "a small opposite move before the main action, like crouching before a jump",
      ["guessing what the client wants", "adding music early", "rendering ahead of time"], "It prepares the viewer for the action."),
    Q("easy", "Kinetic typography is...", "animated text that moves in time with a voiceover or music", ["a font licence", "handwritten subtitles", "a printing method"],
      "Common in explainers and lyric videos."),
    Q("easy", "Removing a green background from footage is called...", "chroma keying", ["colour grading", "rotoscoping", "stabilising"],
      "Keylight and Ultra Key are common keyers."),
    Q("easy", "Motion tracking lets you...", "stick text or graphics to a moving object in the footage", ["track how many people watched", "find lost files",
      "follow the editor's mouse"], "Use point or planar tracking depending on the shot."),
    Q("medium", "Why light a green screen evenly and keep the subject a few feet in front of it?", "Even colour keys cleanly, and distance reduces green spill on the subject",
      ["It makes the camera record faster", "It is needed for the audio", "It changes the frame rate"], "Good keys start on set."),
    Q("medium", "Rotoscoping means...", "outlining an object frame by frame (or with tools like Roto Brush) to cut it out", ["recording a voiceover",
      "rotating the camera", "exporting a rough cut"], "Used when there is no green screen."),
    Q("medium", "In animation, timing is how many frames an action takes. Spacing is...", "how far the object moves between those frames",
      ["the gap between two videos", "the space between letters", "the pause before export"], "Close spacing looks slow; wide spacing looks fast."),
    Q("medium", "Your 2D explainer animation looks stiff and robotic. Which principles help most?", "Slow in and slow out, with follow-through and overlapping action",
      ["Adding more colours", "Making every move linear", "Speeding the whole video up"], "Natural motion eases and overlaps."),
    Q("hard", "A handheld shot of a shop needs its signboard replaced. What is the right order?",
      "Planar-track the sign, attach the new sign to the track, then match blur, grain and colour", ["Paste the new sign on one frame and export",
      "Colour grade first, then track only the first second", "Stabilise the whole shot until it is static"], "Matching motion and image quality sells the effect."),
    Q("hard", "The actor wears a green kurta in front of a green screen. What happens and what should you do?",
      "Parts of the kurta will key out too; change the costume or use a blue screen", ["Nothing; keyers ignore clothes", "Add more green light",
      "Increase the frame rate"], "Never match costume colour to the screen."),
])
QS["s7"] = ("vedexport", [
    Q("easy", "Which codec is the most common for uploads to YouTube and social media?", "H.264", ["ProRes 4444", "Uncompressed AVI", "GIF"],
      "H.264 in an MP4 file balances size and quality."),
    Q("easy", "Reels and Shorts are usually made at...", "1080 x 1920 px (9:16)", ["1920 x 1080 px (16:9)", "1080 x 1080 px (1:1)", "640 x 480 px (4:3)"],
      "Vertical, full-screen on a phone."),
    Q("easy", "SRT files contain...", "subtitles with timings", ["the video's colour grade", "audio stems", "project backups"], "Most platforms accept SRT captions."),
    Q("easy", "Why keep project backups on two separate drives?", "Drives fail, and a second copy saves the project", ["It makes rendering faster",
      "Clients need two drives", "Editing software requires it"], "Many editors follow a 3-2-1 backup rule."),
    Q("medium", "A 2-minute video is exported at 10 Mbps. Roughly how big is the video file?", "150 MB", ["20 MB", "1.2 GB", "600 MB"],
      "10 megabits x 120 seconds = 1,200 megabits, divided by 8 = 150 megabytes.", chk=("F(10 * 120, 8)", "150")),
    Q("medium", "Why do editors use ProRes or DNxHR for intermediate files?", "They are easy to edit and keep quality, though the files are large",
      ["They are the smallest files possible", "Only phones can play them", "They remove the need for audio"], "Edit-friendly codecs ease playback."),
    Q("medium", "4K UHD resolution is...", "3840 x 2160", ["4096 x 4096", "2560 x 1440", "1920 x 1080"], "DCI 4K for cinema is 4096 x 2160."),
    Q("medium", "Why add captions to social videos?", "Many people watch with sound off, and captions help deaf and hard-of-hearing viewers",
      ["Captions make the file smaller", "Platforms delete videos without them", "They improve colour"], "Captions raise watch time and reach."),
    Q("hard", "Compared with H.264 at the same quality, H.265 (HEVC) usually gives...", "smaller files, but it needs more processing power to encode and play",
      ["bigger files and faster exports", "no difference at all", "lower quality only"], "Check that the target device or platform supports it."),
    Q("hard", "A 25 fps edit must be delivered to a platform that asks for 30 fps. What is the safest approach?",
      "Confirm whether 25 fps is accepted; if not, convert properly (frame blending or optical flow) and check the motion", ["Rename the file to 30 fps",
      "Speed the video up by 20%", "Delete every fifth frame by hand"], "Bad conversions cause judder; check before you send."),
])
QS["s8"] = ("vedclient", [
    Q("easy", "A rough cut is...", "the first full assembly of the story, before fine trimming, colour and sound polish", ["the final export",
      "a cut with mistakes left in on purpose", "only the music track"], "Get story approval before polishing."),
    Q("easy", "Client feedback is clearest when it is...", "tied to timecodes, like '01:24 remove this line'", ["one voice note saying 'make it better'",
      "a list of emojis", "given only after export"], "Frame.io or timecoded Drive comments work well."),
    Q("easy", "Which file name is the clearest?", "brandx_ad_30s_v04_2026-11-20.mp4", ["final.mp4", "final_new_FINAL2.mp4", "video(1).mp4"],
      "Name, length, version and date avoid mix-ups."),
    Q("easy", "Before editing a creator's YouTube video, ask for...", "reference videos, target length, style and deadline", ["their bank password",
      "nothing; start right away", "only the thumbnail"], "Clear expectations save revisions."),
    Q("medium", "You charge ₹2,500 per finished minute and add 20% for a 24-hour rush. What does a 6-minute rush video cost?", "₹18,000",
      ["₹15,000", "₹17,500", "₹20,000"], "6 x ₹2,500 = ₹15,000, plus 20% = ₹18,000.", chk=("6 * 2500 * F(120, 100)", "18000")),
    Q("medium", "Text-based editing in Premiere Pro or Resolve lets you...", "cut video by deleting words in the transcript", ["write the script with AI only",
      "edit without any footage", "translate the video automatically into images"], "It speeds up interview and podcast edits; always review the result."),
    Q("medium", "Stock footage is marked 'editorial use only'. Can it go in a paid ad?", "No; editorial-only footage can't be used in commercial ads",
      ["Yes, if it is short", "Yes, if you blur the logo", "Yes, with a credit line"], "Check the licence of every clip."),
    Q("medium", "A client asks for 'one small change' after the 2 agreed revision rounds. What do you do?", "Politely point to the agreement and quote for the extra round",
      ["Ignore the message", "Do unlimited changes for free", "Delete the project"], "Clear terms protect the relationship."),
    Q("hard", "A wedding client also wants all 8 hours of raw footage along with the film. What should have been settled at the start?",
      "Deliverables, formats, the storage drive and any extra charge, in the written agreement", ["Nothing; raw footage is always free",
      "Only the song list", "The editor's travel plans"], "Raw footage takes time and storage to prepare."),
    Q("hard", "A YouTuber's audience retention drops sharply at 0:40 in most videos. What should you try?",
      "Check what happens at 0:40 (a long intro or slow section), tighten it and bring the payoff earlier", ["Add a longer intro",
      "Make the thumbnail brighter only", "Upload at a different time"], "Retention graphs show exactly where viewers leave."),
])

TASKS = {
    "s1": ["Pick a 2-minute scene from a film you like and list every cut with its type (hard, J, L, match, cutaway) and why it works.",
           "Shoot 2 minutes of footage on your phone (making tea or a market visit) and edit it into a 30-second story with a hook."],
    "s2": ["Edit a 3-minute vlog in Premiere Pro or Resolve using only keyboard shortcuts for cutting, and note your time.",
           "Build a multicam edit from two phones recording the same conversation, synced by audio."],
    "s3": ["Record a 1-minute voiceover at home, clean it with noise reduction and EQ, and duck music under it.",
           "Mix one video to about -14 LUFS for YouTube and check it on headphones and phone speakers."],
    "s4": ["Correct 5 badly lit clips using only scopes, then match them to one hero shot.",
           "Create two different looks (warm wedding and cool thriller) for the same clip and explain each."],
    "s5": ["Animate a logo reveal in After Effects using shape layers, a track matte and graph editor easing.",
           "Make a lower-third template and export it as a MOGRT that works in Premiere Pro."],
    "s6": ["Animate a bouncing ball with squash and stretch, then a 20-second kinetic typography piece to a voiceover.",
           "Shoot a simple green screen clip, key it, and track a new background or sign into a moving shot."],
    "s7": ["Export one edit as a 16:9 YouTube master, a 1:1 feed post and a 9:16 Reel with platform-correct settings, and compare file sizes.",
           "Create English and Hindi (or your regional language) SRT captions for a 2-minute video."],
    "s8": ["Write a quote in rupees for a 5-minute YouTube edit: rate, revision rounds, delivery formats and deadline.",
           "Share a draft with a friend using timecoded comments, then deliver v2 with a change log."],
}

QS["s9"] = ("vedproj", [
    Q("easy", "What should come first in a 60-second showreel?", "Your strongest, most eye-catching shot", ["Your logo for 10 seconds", "A long title card",
      "Your oldest project"], "Recruiters may watch only the first few seconds."),
    Q("medium", "Which showreel note is the strongest?", "60-second explainer for a made-up fintech: script, voiceover, After Effects animation and sound design",
      ["Edited some videos", "Know Premiere", "Did projects"], "Say what you did, with which tools."),
    Q("easy", "What footage and music should portfolio projects use?", "Your own footage, or stock and music with licences that allow it",
      ["Clips from films and trending songs", "Another editor's reel", "Any YouTube video"], "Copyrighted reels can be taken down."),
    Q("medium", "Why add a before-and-after or breakdown to a project?", "It shows what you actually contributed: the raw footage, layers and final",
      ["It makes the video longer", "Clients ask for raw files only", "It hides mistakes"], "Breakdowns prove your skill."),
    Q("hard", "An interviewer asks why your Reel cuts so fast in the first 5 seconds. What is the best answer?",
      "The brief was to stop the scroll; quick cuts on the beat hooked viewers, and the test version kept more people past 3 seconds", ["Fast looks cool",
      "Everyone does it", "The software did it automatically"], "Link choices to the goal and results."),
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
