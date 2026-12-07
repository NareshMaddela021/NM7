#!/usr/bin/env python3
"""Graphic Designer: writes the roadmap and quiz JSON.

python3 scripts/paths/graphic-designer.py            write both files
python3 scripts/paths/graphic-designer.py --verify   also recompute every number question (exact fractions where money or percent is involved)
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

ROLE = "graphic-designer"

# ---------------------------------------------------------------- roadmap

PS = web("Adobe Photoshop user guide", "https://helpx.adobe.com/photoshop/user-guide.html")
AI = web("Adobe Illustrator user guide", "https://helpx.adobe.com/illustrator/user-guide.html")
ID = web("Adobe InDesign user guide", "https://helpx.adobe.com/indesign/user-guide.html")
CANVA = web("Canva Design School (free)", "https://www.canva.com/designschool/")
CALARTS = web("Graphic Design Specialization by CalArts (Coursera, free to audit)", "https://www.coursera.org/specializations/graphic-design")

S = []
S.append(step(1, "Design basics and visual thinking", "2-3 weeks",
    [("Core", ["Elements of design (line, shape, colour, texture)", "Principles of design (balance, contrast, alignment, repetition)", "Colour theory and the colour wheel",
               "Typography basics", "Composition and the rule of thirds", "Gestalt principles", "Visual hierarchy"]),
     ("Advanced", ["Sketching ideas on paper", "Moodboards", "Indian visual culture as a reference", "Design history basics"])],
    tips(["Sketch 10 thumbnails before you open any software.", "Save designs you like (posters, packaging, hoardings) and write one line on why each works."],
         ["Starting with effects and filters instead of a clear idea.", "Copying a design from Pinterest and calling it yours."],
         ["Using truck art, rangoli or block-print patterns in a modern way", "Explaining a layout with the principle behind it"]),
    [CALARTS, web("Google Fonts Knowledge", "https://fonts.google.com/knowledge"), yt("The Futur", "thefutur"), yt("Satori Graphics", "SatoriGraphics"),
     yt("Gareth David Studio", "GarethDavidStudio")],
    note="You don't need to be great at drawing. Clear thinking, good taste and the right tools matter more, and all three grow with practice."))
S.append(step(2, "Adobe Photoshop", "3 weeks",
    [("Core", ["Layers and layer masks", "Selections and cut-outs", "Adjustment layers", "Retouching basics", "Smart objects", "Image size, resolution and PPI",
               "Exporting for web and print"]),
     ("Advanced", ["Blend modes", "Photo compositing", "Generative fill and AI tools (used with care)", "Actions and batch editing"])],
    tips(["Work non-destructively: masks, adjustment layers and smart objects instead of erasing.", "Keep the layered PSD and export copies; never overwrite the original photo."],
         ["Over-smoothing skin until faces look plastic.", "Exporting a 15 MB JPEG for an Instagram post."],
         ["A believable composite with matched light and shadows", "Batch-processing 200 product photos in minutes"]),
    [PS, web("GIMP documentation (free photo editor)", "https://docs.gimp.org/"), yt("Envato Tuts+", "envatotuts"), yt("Satori Graphics", "SatoriGraphics")]))
S.append(step(3, "Adobe Illustrator and vector design", "3 weeks",
    [("Core", ["Vector vs raster", "Pen tool and curves", "Shapes and Pathfinder", "Artboards", "Type on a path and outlines", "Swatches and global colours",
               "Icons and flat illustrations"]),
     ("Advanced", ["Image Trace", "Gradients and patterns", "Symbols and repeat elements", "Free alternatives (Inkscape, Affinity Designer)"])],
    tips(["Practise the Pen tool for 15 minutes a day by tracing logos and letters.", "Use as few anchor points as possible; smooth curves need fewer points."],
         ["Image Trace on a blurry logo and calling it done.", "Sending files with live text to a printer who doesn't have the font."],
         ["Drawing a full icon set on a shared grid", "A pattern made from local motifs that repeats without seams"]),
    [AI, web("Inkscape: learn", "https://inkscape.org/learn/"), yt("Will Paterson", "WillPaterson"), yt("Envato Tuts+", "envatotuts")],
    milestone="Junior Graphic Designer, DTP Operator"))
S.append(step(4, "Typography and layout", "2 weeks",
    [("Core", ["Typeface classes (serif, sans serif, script, display)", "Kerning, tracking and leading", "Type hierarchy", "Font pairing", "Grids and margins",
               "InDesign basics", "Brochures, menus and magazines"]),
     ("Advanced", ["Paragraph and character styles", "Devanagari and other Indian scripts", "Font licensing", "Parent pages for long documents"])],
    tips(["Limit a layout to two typefaces; use size and weight for hierarchy.", "Set body text first, then headings around it."],
         ["Stretching or squashing letters to fit a space.", "Justified text with big gaps between words."],
         ["A bilingual English and Hindi brochure that looks balanced", "A 16-page booklet built entirely with styles"]),
    [ID, web("Google Fonts Knowledge: choosing type", "https://fonts.google.com/knowledge/choosing_type"), yt("Gareth David Studio", "GarethDavidStudio"),
     yt("The Futur", "thefutur")]))
S.append(step(5, "Branding and logo design", "3 weeks",
    [("Core", ["Brand basics and positioning", "Logo types (wordmark, lettermark, symbol, combination)", "Logo design process", "Brand colour palettes", "Brand guidelines",
               "Visiting cards and stationery", "Mockups"]),
     ("Advanced", ["Rebranding case studies", "Taglines with copywriters", "Logo files for every use", "Checking trademarks before you finalise"])],
    tips(["Start from the brand's audience and personality, not from a cool shape.", "Test the logo tiny (a favicon), in one colour and on a busy photo."],
         ["Following logo trends that will look dated in a year.", "Sending 20 logo options; it shows you couldn't choose."],
         ["A full identity for a local bakery or chai brand", "Guidelines a printer and a social media intern can both follow"]),
    [AI, web("IP India: trademark public search", "https://ipindia.gov.in/"), yt("Will Paterson", "WillPaterson"), yt("The Futur", "thefutur"), yt("Satori Graphics", "SatoriGraphics")],
    milestone="Graphic Designer"))
S.append(step(6, "Print production", "2 weeks",
    [("Core", ["CMYK vs RGB", "Bleed, trim and safe area", "Paper sizes and GSM", "Print-ready PDF", "Spot colours and Pantone", "Flex banners and hoardings", "Packaging basics"]),
     ("Advanced", ["Preflight checks", "Dielines", "Working with print vendors", "Proofs and colour checks"])],
    tips(["Visit a local printer once; ask to see how files, paper and finishing work.", "Always ask the printer for their bleed, colour and file specs before you start."],
         ["Designing in RGB and being surprised when bright colours print dull.", "Text right at the edge, where the cutter may slice it."],
         ["A box dieline that folds correctly first time", "Matching one brand colour across paper, flex and fabric"]),
    [ID, yt("Gareth David Studio", "GarethDavidStudio"),
     yt("Envato Tuts+", "envatotuts")]))
S.append(step(7, "Social media and digital design", "2-3 weeks",
    [("Core", ["Social post sizes", "Carousels and stories", "Canva for quick work", "Designing ads", "YouTube thumbnails", "Web and email banners",
               "Festival creatives and content calendars"]),
     ("Advanced", ["Templates for teams", "Simple GIFs and motion posts", "Platform ad rules", "AI image tools and usage rights"])],
    tips(["Design for a phone screen first; check every post at the size people will see it.", "Build templates so a 30-post month takes days, not weeks."],
         ["Paragraphs of text on a post.", "Using a font or photo on social media without checking its licence."],
         ["A Diwali campaign that looks consistent across 15 posts", "Thumbnails that lift a channel's click rate"]),
    [CANVA, web("YouTube Help: add video thumbnails", "https://support.google.com/youtube/answer/72431"), PS, yt("Satori Graphics", "SatoriGraphics"),
     yt("Kevin Stratvert", "KevinStratvert")]))
S.append(step(8, "Working with clients and teams", "2 weeks",
    [("Core", ["Reading a design brief", "Asking the right questions", "Presenting concepts", "Handling feedback and revisions", "File naming and organisation",
               "Quotes and invoices in rupees", "Deadlines and time management"]),
     ("Advanced", ["Copyright and image licensing", "Freelance contracts", "Working in an agency or in-house team", "Giving and taking design critique"])],
    tips(["Repeat the brief back to the client in your own words before you start.", "Agree on revision rounds and payment terms in writing."],
         ["Starting work on a WhatsApp voice note with no written brief.", "Taking feedback personally; it is about the work, not you."],
         ["Turning vague feedback into clear changes", "A simple contract and invoice template you reuse"]),
    [web("Copyright Office, Government of India", "https://copyright.gov.in/"), CALARTS, yt("The Futur", "thefutur")],
    milestone="Graphic Designer, Visualiser"))

PROJECTS = [
    P("brand-identity", "Brand identity for a local business",
      "Logo, palette, type, visiting card, signboard and a short guidelines PDF for a made-up chai stall, bakery or salon, shown in mockups."),
    P("festival-campaign", "Festival social media campaign",
      "A Diwali sale campaign for a made-up saree store: 6 feed posts, 3 stories, 1 carousel and 1 YouTube thumbnail in one consistent style."),
    P("print-brochure", "Print-ready brochure or menu",
      "An A4 tri-fold for a coaching institute or restaurant menu, in CMYK with bleed, styles and a preflighted PDF."),
    P("packaging-label", "Packaging label with dieline",
      "A label or box for a made-up pickle or masala brand: dieline, front and back panels with space for required details, and a 3D mockup."),
]
S.append(projects_step("3-4 weeks", "Graphic Designer (fresher), Junior Visualiser",
    "A project ticks only when you add its source file link (Drive or Figma) and a Behance or case study link.", "Behance or case study link", PROJECTS,
    tips(["Show the brief, early sketches, the final design and mockups for each project.", "Use made-up brands with realistic Indian details: rupees, cities, festivals."],
         ["Projects copied from tutorials with only the name changed.", "Showing 30 small pieces instead of 4 strong ones."],
         ["A short video flipping through the brochure or box mockup", "A note on what the client (or a friend acting as one) changed and why"]),
    [web("Behance (graphic design gallery)", "https://www.behance.net/galleries/graphic-design"), CANVA]))
S.append(interview_step("1-2 weeks", "Brief -> Research -> Concepts -> Design -> Feedback -> Final files",
    ["Portfolio review", "Timed design test", "Software skills test (Photoshop, Illustrator)", "Print and file preparation questions", "Brief and client scenarios",
     "Explaining your design choices"],
    tips(["Practise a 60-minute design test: a social post and a flyer from a short brief.", "Explain each portfolio piece with the framework in 2 minutes."],
         ["Saying 'I just liked it' when asked why.", "Claiming software skills you can't show in a live test."],
         ["Explaining how you handled a difficult client change", "Showing the print-ready version and the social version of one design"])))

TOPICS = sum(len(g["topics"]) for s in S for g in s["groups"])
road = {
    "id": ROLE, "title": "Graphic Designer",
    "line": f"Make posters, logos, brochures, packaging and social media designs: design basics, Photoshop, Illustrator, typography and layout, branding, print and digital work, and clients. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Clear idea first, software second.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "Any student or graduate; fine arts, BFA, B.Des, B.Sc Multimedia or none", "time": "5-6 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already makes designs in Canva, Photoshop or for a DTP shop", "time": "3-4 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already designs for clients in Photoshop and Illustrator", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Junior Visualiser, DTP Operator, Social Media Designer and Canva Designer roles. Your portfolio matters more than your degree.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Use design principles to explain every layout choice", "Edit and composite photos in Photoshop", "Draw clean logos and icons in Illustrator",
               "Set type and multi-page layouts in InDesign", "Build a brand identity with guidelines", "Prepare print-ready and social-ready files without mistakes"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("gdbase", [
    Q("easy", "Which pair of colours is complementary on the colour wheel?", "Blue and orange", ["Blue and green", "Red and pink", "Yellow and lime"],
      "Complementary colours sit opposite each other and give strong contrast."),
    Q("easy", "A poster shows the headline, date and venue all in the same size and weight. What is missing?", "Hierarchy", ["Repetition", "Texture", "Rhythm"],
      "Size, weight and colour tell people what to read first."),
    Q("easy", "Lining up text and images along a shared edge is called...", "alignment", ["contrast", "texture", "movement"], "Alignment makes a layout look ordered."),
    Q("easy", "What is a moodboard used for?", "Agreeing on the look and feel with images, colours and type before designing",
      ["Printing the final design", "Tracking invoices", "Storing fonts"], "It saves rework by aligning everyone early."),
    Q("medium", "A big photo on the left is balanced by several small text blocks on the right. This is...", "asymmetrical balance",
      ["symmetrical balance", "radial balance", "no balance at all"], "Different elements can still balance in visual weight."),
    Q("medium", "Yellow, yellow-orange and orange used together form...", "an analogous colour scheme", ["a complementary scheme", "a triadic scheme",
      "a split-complementary scheme"], "Analogous colours sit next to each other on the wheel."),
    Q("medium", "Why does a luxury jewellery ad often use lots of empty space?", "It feels calm and premium and keeps the focus on the product",
      ["Printers charge less for white", "The designer ran out of time", "Empty space is required by law"], "White space signals quality and focus."),
    Q("medium", "The rule of thirds suggests placing key elements...", "along the lines that split the frame into thirds, or where they cross",
      ["always exactly in the centre", "only at the very edges", "in the bottom corner every time"], "It gives a more dynamic composition."),
    Q("hard", "A Diwali poster has bright red text on a bright green background. What is the main problem?",
      "Red and green of similar brightness vibrate and are hard to read, and colour-blind viewers may lose the text", ["Red is not a festive colour",
      "Green backgrounds can't be printed", "There is no problem; complementary colours always work for text"], "Text needs value contrast, not just hue contrast."),
    Q("hard", "A logo looks great in full colour, but it will also appear in a one-colour newspaper ad. What should you check?",
      "That it still works in one colour, in black and white, and reversed out of a dark background", ["That the gradients are smooth", "That it has a drop shadow",
      "Nothing; newspapers print colour logos exactly"], "Strong logos survive in a single colour."),
])
QS["s2"] = ("gdps", [
    Q("easy", "Which Photoshop feature hides part of a layer without deleting any pixels?", "A layer mask", ["The Eraser tool", "The Crop tool", "Flatten Image"],
      "Masks can be edited or undone at any time."),
    Q("easy", "Why use adjustment layers for colour changes?", "They change colour or tone without permanently changing the pixels underneath",
      ["They make the file smaller", "They convert the image to vector", "They add text automatically"], "You can tweak or delete them later."),
    Q("easy", "Which format keeps a transparent background for a logo on a website?", "PNG", ["JPEG", "MP4", "RAW"], "JPEG has no transparency."),
    Q("easy", "Which command quickly selects the person in a photo so you can remove the background?", "Select Subject", ["Gaussian Blur", "Gradient tool", "Free Transform"],
      "Refine the edge afterwards with Select and Mask."),
    Q("medium", "Why convert a logo layer to a Smart Object before scaling it up and down?", "It keeps the original data, so repeated scaling doesn't lose quality",
      ["It turns the logo into CMYK", "It locks the layer forever", "It makes the logo animated"], "Normal layers lose detail every time you shrink and enlarge them."),
    Q("medium", "A photo lab needs a 4 x 6 inch print at 300 PPI. What pixel size should the image be?", "1200 x 1800 px", ["400 x 600 px", "2400 x 3600 px", "300 x 300 px"],
      "4 x 300 = 1200 and 6 x 300 = 1800.", chk=("6 * 300", "1800")),
    Q("medium", "Which blend mode drops the white paper from a scanned ink drawing so only the dark lines show?", "Multiply", ["Screen", "Difference", "Luminosity"],
      "Multiply makes white invisible and keeps darker tones."),
    Q("medium", "You must resize 200 product photos to 1000 x 1000 px for an online store. What saves the most time?",
      "Record an Action and run it with File > Automate > Batch", ["Resize each photo by hand", "Use the Brush tool", "Take new photos"],
      "Actions repeat the same steps on many files."),
    Q("hard", "A client sends an 800 x 600 px logo from WhatsApp for a 6 ft flex banner. What do you tell them?",
      "It is far too small and will print blurry; ask for the original vector file, or redraw the logo", ["Change the PPI to 300 in Image Size and it will be sharp",
      "Add a sharpen filter and print", "Print it smaller in one corner"], "Raising PPI or sharpening can't invent missing detail."),
    Q("hard", "You extend a photo with Generative Fill for a client's ad. What should you check before delivery?",
      "That no odd details (extra fingers, warped text) appear and that the client knows the image is AI-edited", ["Nothing, AI output is always correct",
      "Only the file size", "That the image is in RGB"], "Inspect AI edits closely and be open about them."),
])
QS["s3"] = ("gdai", [
    Q("easy", "Why are logos usually drawn as vectors?", "Vectors scale to any size without losing sharpness", ["Vectors have more colours",
      "Vectors are always smaller than JPEGs", "Printers accept only vectors"], "One vector logo works on a pen and on a hoarding."),
    Q("easy", "Which Illustrator tool draws precise curves with anchor points and handles?", "Pen tool", ["Blob Brush tool", "Eyedropper tool", "Width tool"],
      "The Pen tool is the core skill for clean vector work."),
    Q("easy", "Which panel joins or cuts shapes with options like Unite and Minus Front?", "Pathfinder", ["Layers", "Swatches", "Character"],
      "Pathfinder builds complex shapes from simple ones."),
    Q("easy", "Several pages or sizes inside one Illustrator file are called...", "artboards", ["layers", "slices", "frames"],
      "Use artboards for a logo's versions or a set of social sizes."),
    Q("medium", "Why use global swatches for brand colours?", "Editing the swatch updates every object that uses it", ["They print brighter", "They are free Pantone colours",
      "They make the file read-only"], "One change keeps the whole file consistent."),
    Q("medium", "Before sending a logo file to a printer who may not have your font, you should...", "convert the text to outlines and keep an editable copy",
      ["rename the font", "lower the resolution", "send a screenshot"], "Outlined text looks the same on any computer."),
    Q("medium", "Image Trace on a low-quality, blurry logo usually gives...", "rough, uneven paths that need cleaning or redrawing by hand",
      ["a perfect vector every time", "a CMYK PDF", "an animated logo"], "Redraw important logos with the Pen tool."),
    Q("medium", "Which is a free, open-source vector design app?", "Inkscape", ["Lightroom", "Premiere Pro", "Audition"], "Affinity Designer is another lower-cost option."),
    Q("hard", "A logo uses a 0.25 pt hairline stroke and will be printed tiny on pens and huge on hoardings. What is the risk?",
      "Very thin lines can break up or vanish in small prints; thicken them, expand strokes and test at the smallest size", ["Hairlines print thicker on large sizes only",
      "There is no risk with vectors", "Pens can only print raster images"], "Vectors scale, but printing processes have minimum line widths."),
    Q("hard", "You scale a logo down by 50% and the strokes stay the same thickness, so it looks heavy. Which setting controls this?", "Scale Strokes and Effects",
      ["Snap to Pixel", "Overprint Fill", "Isolation Mode"], "Turn it on (or expand strokes) so strokes scale with the shape."),
])
QS["s4"] = ("gdtype", [
    Q("easy", "The space between lines of text is called...", "leading", ["kerning", "tracking", "the baseline"], "Comfortable body leading is usually about 120-150% of the font size."),
    Q("easy", "Adjusting the space between two specific letters, like A and V, is...", "kerning", ["leading", "tracking", "hyphenation"],
      "Tracking changes spacing across a whole word or line."),
    Q("easy", "Which typeface class has small strokes at the ends of letters, like Times New Roman?", "Serif", ["Sans serif", "Script", "Monospace"],
      "Sans serif means 'without serifs', like Arial."),
    Q("easy", "Which Adobe app is made for multi-page layouts like brochures and magazines?", "InDesign", ["Premiere Pro", "Lightroom", "Audition"],
      "InDesign handles pages, styles, text flow and print output."),
    Q("medium", "Why use paragraph styles in a 40-page booklet?", "One edit to a style updates every heading or paragraph that uses it",
      ["Styles make the PDF smaller", "Styles add colour automatically", "Printers require them"], "Styles save hours and keep text consistent."),
    Q("medium", "Which is a safe font pairing approach?", "A distinctive serif or display font for headings with a simple sans serif for body text",
      ["Two different script fonts", "Five fonts for variety", "A display font for all body text"], "Contrast in role, harmony in feel."),
    Q("medium", "Parent (master) pages in InDesign are used for...", "items repeated on many pages, like page numbers, headers and margins",
      ["storing images", "exporting to JPEG", "spell checking"], "Change the parent page and every linked page updates."),
    Q("medium", "Designing a Hindi poster, what matters most when choosing the font?", "A proper Devanagari font that shows conjunct letters and matras correctly",
      ["Any English font with a Hindi name", "The thinnest font available", "Typing Hindi using English letters only"], "Broken conjuncts look unprofessional and can change meaning."),
    Q("hard", "You found a 'free' font for a client's packaging. What must you check before using it?", "That its licence allows commercial use, including print and packaging",
      ["Only that it looks good", "That it is installed on your laptop", "That it has a bold weight"], "Free for personal use often means not free for clients."),
    Q("hard", "Body text in a full-width A4 brochure runs about 160 characters per line and readers lose their place. What fixes it?",
      "Split the text into two or three columns so lines are about 45-75 characters", ["Make the font smaller", "Use all caps", "Remove the paragraph breaks"],
      "Moderate line length is easier to read."),
])
QS["s5"] = ("gdbrand", [
    Q("easy", "A logo made only of the brand name in styled letters, like Google's, is a...", "wordmark", ["pictorial mark", "emblem", "mascot"],
      "A lettermark uses initials; a combination mark joins a symbol and a name."),
    Q("easy", "Brand guidelines usually cover...", "logo use, colours, typography, spacing and do's and don'ts", ["the company's salary policy", "only the logo file",
      "office addresses"], "Guidelines keep every designer and vendor consistent."),
    Q("easy", "Before sketching logo ideas, you should first...", "understand the business, audience and competitors", ["pick a trendy gradient",
      "choose a font you like", "send 20 random ideas"], "Good logos come from good briefs and research."),
    Q("easy", "Why show logos in mockups?", "So the client sees how it will look in real life, like on a bag, cup or signboard",
      ["Mockups are needed for printing", "To hide mistakes", "Mockups make files vector"], "Context helps clients judge the design."),
    Q("medium", "The 'clear space' rule in brand guidelines means...", "a minimum empty area around the logo that nothing may enter",
      ["the logo must always sit on white", "the logo must be centred on every page", "the logo has no colour"], "Clear space keeps the logo readable."),
    Q("medium", "A chai brand wants to feel warm, traditional and local. Which direction fits best?",
      "Warm earthy colours, friendly hand-drawn or serif type and a local motif", ["Cold neon colours and a tech font", "A plain black square",
      "A stock icon of a coffee cup"], "Every visual choice should match the brand's personality."),
    Q("medium", "Which logo file set should you hand over?", "Vector (AI, SVG, PDF) and PNG files, in colour, black, white and reversed, in horizontal and stacked versions",
      ["One JPEG", "A screenshot of the logo", "Only the Illustrator file"], "Clients need the right file for every use."),
    Q("medium", "A logo made from a company's initials, like 'HP', is a...", "lettermark", ["wordmark", "mascot", "abstract mark"], "Lettermarks suit long names."),
    Q("hard", "Your new logo looks very similar to a well-known brand's logo. What should you do?",
      "Rework it, and advise the client to search the trademark register (IP India's public search) before finalising", ["Ship it; small changes are fine",
      "Change only the colour", "Add a tagline to make it different"], "Similar marks can lead to legal trouble and weak recall."),
    Q("hard", "A logo has 6 colours and fine gradients, but it must be embroidered on uniforms and made into a rubber stamp. What is your advice?",
      "Make a simplified flat version with few colours and no gradients for these uses", ["Use the full logo everywhere", "Print the logo on paper and stitch it",
      "Drop the logo from uniforms"], "Responsive logo versions handle hard production methods."),
])
QS["s6"] = ("gdprint", [
    Q("easy", "Which colour mode is used for offset printing?", "CMYK", ["RGB", "Indexed colour", "Grayscale only"], "Screens use RGB; printing presses use CMYK inks."),
    Q("easy", "Bleed is...", "extra artwork beyond the trim line so no white edge shows after cutting", ["a printing error", "a paper type", "the space between columns"],
      "Common bleed is 3 mm per side; ask your printer."),
    Q("easy", "Paper weight in Indian print shops is usually given in...", "GSM (grams per square metre)", ["DPI", "Points", "Pixels"],
      "Office paper is often 70-80 GSM; visiting cards are much heavier."),
    Q("easy", "Which file is the safest to send a printer?", "A print-ready PDF (for example PDF/X) with fonts embedded and bleed included",
      ["A PNG screenshot", "A Word file", "A WhatsApp image"], "Always follow the printer's own spec too."),
    Q("medium", "A visiting card is 3.5 x 2 inches. At 300 DPI, what pixel size is it without bleed?", "1050 x 600 px", ["350 x 200 px", "700 x 400 px", "2100 x 1200 px"],
      "3.5 x 300 = 1050 and 2 x 300 = 600.", chk=("F(7, 2) * 300", "1050")),
    Q("medium", "An A4 flyer is 210 x 297 mm. With 3 mm bleed on every side, what size is the document?", "216 x 303 mm", ["213 x 300 mm", "210 x 297 mm", "222 x 309 mm"],
      "Add 3 mm on both sides: 210 + 6 and 297 + 6.", chk=("297 + 2 * 3", "303")),
    Q("medium", "A brand's orange must match on cards, banners and T-shirts. What helps most?", "Specify a Pantone spot colour with its CMYK and RGB equivalents",
      ["Tell each vendor 'bright orange'", "Use a different orange for each", "Send only the hex code"], "Spot colours give the most consistent match."),
    Q("medium", "A 10 ft x 4 ft flex banner is printed at ₹12 per square foot. What does it cost?", "₹480", ["₹120", "₹168", "₹4,800"],
      "10 x 4 = 40 sq ft, and 40 x ₹12 = ₹480.", chk=("10 * 4 * 12", "480")),
    Q("hard", "Large black areas printed with only 100% K look greyish. What do printers often suggest?", "Rich black: K with some C, M and Y, mixed as the printer specifies",
      ["RGB black (0, 0, 0)", "Printing the area twice", "Using 100% of all four inks"], "Too much total ink causes smudging, so follow the printer's recipe."),
    Q("hard", "How should a dieline be set up in a packaging file?", "On its own layer in a named spot colour, so it guides cutting but doesn't print on the box",
      ["Merged into the artwork as black", "As a JPEG under the design", "Left out; printers draw their own"], "Clear dielines prevent costly cutting errors."),
])
QS["s7"] = ("gdsocial", [
    Q("easy", "What size is a standard YouTube thumbnail?", "1280 x 720 px", ["1080 x 1080 px", "720 x 1280 px", "600 x 600 px"], "It is 16:9, like the video."),
    Q("easy", "A portrait Instagram feed post is 4:5. At 1080 px wide, how tall is it?", "1350 px", ["1080 px", "1920 px", "1440 px"],
      "1080 x 5 / 4 = 1350.", chk=("F(1080 * 5, 4)", "1350")),
    Q("easy", "Which tool do many social teams use for quick templates and resizing?", "Canva", ["AutoCAD", "Tally", "Blender"], "Pro designers still use it for speed."),
    Q("easy", "Stories and Reels are designed in which aspect ratio?", "9:16", ["16:9", "1:1", "4:3"], "1080 x 1920 px is the usual size."),
    Q("medium", "Why keep key text away from the top and bottom of a story design?", "App buttons, profile name and captions cover those areas",
      ["Those areas print badly", "Text is blurred there", "Stories cut off the middle"], "Keep a safe zone for text and logos."),
    Q("medium", "A thumbnail must work on a small phone screen. What helps most?", "One clear subject, 3-4 bold words and strong contrast",
      ["A full sentence of small text", "Ten small images", "Light grey text on white"], "Thumbnails are seen at tiny sizes."),
    Q("medium", "In August, a brand's content calendar for October and November should already plan...", "festival creatives like Navratri, Dussehra and Diwali",
      ["Only Christmas posts", "No posts, as people are busy", "Random posts made the same day"], "Festival campaigns need approvals and ads booked early."),
    Q("medium", "A marketing team needs 30 posts a month in one style. What should you build first?", "Editable templates with brand colours, fonts and layout locked",
      ["30 unrelated designs", "A new logo", "One poster to repeat 30 times"], "Templates keep quality and speed up work."),
    Q("hard", "A 5-slide carousel must swipe as one seamless image, with each slide 1080 x 1350 px. What size is the full canvas?", "5400 x 1350 px",
      ["1080 x 6750 px", "5400 x 6750 px", "1080 x 1350 px"], "Five slides side by side: 5 x 1080 = 5400 wide.", chk=("5 * 1080", "5400")),
    Q("hard", "An AI image tool made a model photo for a client's ad. What should you think about?",
      "The tool's terms for commercial use, avoiding real people's likeness or logos, and telling the client it is AI-made", ["Nothing; AI images are free of all rules",
      "Only the image's colours", "Adding a watermark of the AI tool's name"], "Usage rights and honesty still apply."),
])
QS["s8"] = ("gdclient", [
    Q("easy", "A design brief should tell you...", "the goal, audience, message, sizes, deadline and budget", ["only the client's favourite colour",
      "your salary", "nothing; you decide everything"], "A clear brief prevents rework."),
    Q("easy", "When presenting logo ideas, a good practice is to...", "show 2-3 strong options with the thinking behind each, in mockups",
      ["show 25 options", "send files without context", "show only one idea in black on white"], "Fewer, explained options lead to better decisions."),
    Q("easy", "Which file name is the most useful?", "chaiwala-logo_v03_2026-11-12.ai", ["final_final_new.ai", "untitled1.ai", "logo(2) copy.ai"],
      "Clear names with versions and dates save hours later."),
    Q("easy", "A client says 'I don't like it'. What should you ask?", "What exactly doesn't feel right, and what the design should achieve",
      ["Nothing; start again", "Why they hired you", "Whether they want a refund"], "Turn feelings into specific changes."),
    Q("medium", "To avoid endless changes, your quote should state...", "how many revision rounds are included and the charge for extra rounds",
      ["only the final price", "your favourite fonts", "nothing about revisions"], "Clear scope protects both sides."),
    Q("medium", "You quote ₹15,000 for a logo and the client agrees to add GST at 18%. What is the invoice total?", "₹17,700", ["₹15,018", "₹16,800", "₹18,000"],
      "₹15,000 x 1.18 = ₹17,700.", chk=("15000 * F(118, 100)", "17700")),
    Q("medium", "Can you use any picture from a Google image search in a client's ad?", "No; use licensed stock, images with a licence that allows it, or your own",
      ["Yes, if you change the colours", "Yes, if it is on Google", "Yes, if you credit 'Google'"], "Most images online are copyrighted."),
    Q("medium", "Your rate is ₹600 an hour. A brochure takes 14 hours and stock images cost ₹1,200. What do you quote before tax?", "₹9,600", ["₹8,400", "₹7,200", "₹10,200"],
      "14 x ₹600 = ₹8,400, plus ₹1,200 = ₹9,600.", chk=("14 * 600 + 1200", "9600")),
    Q("hard", "A client who paid only for final PNGs now asks for the editable source files. What is the professional approach?",
      "Explain what the agreement covers, and offer source files and wider rights for an added fee, in writing", ["Refuse to reply", "Send everything free without asking",
      "Delete the source files"], "Put deliverables and rights in the contract from the start."),
    Q("hard", "Two managers give opposite feedback on the same poster. What should you do?", "Ask for one agreed decision, linked to the brief's goal, before you revise",
      ["Make two versions and send both every time", "Follow whoever spoke last", "Ignore both"], "One clear decision-maker avoids endless loops."),
])

TASKS = {
    "s1": ["Collect 20 posters, ads or packages you like into a moodboard and write one line for each naming the principle that makes it work.",
           "Design 3 versions of the same event poster (symmetrical, asymmetrical and grid-based) and compare them with a friend."],
    "s2": ["Cut out a person from a photo with a clean mask and place them in a new background with matched light and shadow.",
           "Record an Action that resizes and watermarks photos, and run it on 30 images with Batch."],
    "s3": ["Redraw 3 famous logos with the Pen tool as clean vectors using as few anchor points as possible.",
           "Design a set of 12 line icons for a made-up food delivery app on a 24 px grid."],
    "s4": ["Lay out a 4-page newsletter in InDesign with a grid, parent pages and paragraph styles.",
           "Design a bilingual (English and Hindi or your regional language) event invitation with correct script rendering."],
    "s5": ["Create 3 logo concepts for a made-up local business, pick one with reasons and test it at favicon size, in one colour and on a photo.",
           "Write a 4-page brand guidelines PDF for your logo: clear space, colours, type, and do's and don'ts."],
    "s6": ["Design a visiting card front and back in CMYK with 3 mm bleed and export a print-ready PDF; get it printed at a local shop.",
           "Visit or call a local printer and list their file specs: bleed, colour mode, file type and paper options with GSM."],
    "s7": ["Make a festival campaign for a made-up store: 3 posts, 2 stories and 1 carousel, all from your own templates.",
           "Design 3 YouTube thumbnails for the same video and ask 10 people which one they would click and why."],
    "s8": ["Write a sample brief, quote (with revision rounds) and invoice in rupees for a logo project.",
           "Ask a friend to act as a client, give feedback on one of your designs, and turn it into a written list of changes before you revise."],
}

QS["s9"] = ("gdproj", [
    Q("easy", "What makes a graphic design portfolio piece strong?", "The brief, early sketches, the final design and real-life mockups, with short reasons",
      ["Only the final image", "A list of software", "Lots of filters"], "Show your process and thinking."),
    Q("medium", "Which portfolio caption is the strongest?", "Brand identity for a Pune bakery: logo, palette, packaging and signboard, with guidelines used by the printer",
      ["Made a logo", "Did some designs", "Know Photoshop"], "Specific and complete beats vague."),
    Q("easy", "What should you use in portfolio projects for made-up brands?", "Made-up names and details, with licensed fonts and images",
      ["Real company logos changed slightly", "Images copied from other designers", "A client's private files"], "Respect copyright and client privacy."),
    Q("medium", "How many projects should a fresher's portfolio focus on?", "About 4-6 strong, varied projects", ["50 small pieces", "Only one poster", "Every class assignment"],
      "Quality and variety beat quantity."),
    Q("hard", "In an interview you're asked why you chose a serif font for your bakery brand. What is the best answer?",
      "The brand wanted to feel traditional and warm, and the serif tested as more trustworthy with 5 customers than a modern sans", ["It was the default font",
      "I like serif fonts", "My friend told me to"], "Tie choices to the brief and to evidence."),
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
