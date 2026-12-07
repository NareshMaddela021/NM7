#!/usr/bin/env python3
"""Translator (Telugu / Hindi / English): writes the roadmap and quiz JSON.

python3 scripts/paths/translator.py            write both files
python3 scripts/paths/translator.py --verify   also re-check every number question with Python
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

ROLE = "translator"
TITLE = "Translator (Telugu / Hindi / English)"

BHASHINI = web("Bhashini (Government of India language platform)", "https://bhashini.gov.in/")
OMEGAT = web("OmegaT (free, open-source CAT tool)", "https://omegat.org/")
MATECAT = web("Matecat (free online CAT tool)", "https://www.matecat.com/")
TRADOS = web("Trados (CAT tool, free trial and training)", "https://www.trados.com/")
MEMOQ = web("memoQ (CAT tool, free trial and resources)", "https://www.memoq.com/")
MSSG = web("Microsoft localization style guides (Hindi, Telugu and more)", "https://learn.microsoft.com/en-us/globalization/reference/microsoft-style-guides")
UNICODE = web("Unicode Consortium", "https://home.unicode.org/")
CSTT = web("Commission for Scientific and Technical Terminology", "https://cstt.education.gov.in/")
CHD = web("Central Hindi Directorate", "https://chd.education.gov.in/")
NTM = web("National Translation Mission", "https://www.ntm.org.in/")
SHABD = web("Shabdkosh (English-Hindi and English-Telugu dictionary)", "https://www.shabdkosh.com/")
NPTEL = web("NPTEL (free courses, including language and linguistics)", "https://nptel.ac.in/")
W3I18N = web("W3C Internationalization", "https://www.w3.org/International/")

S = []
S.append(step(1, "Language foundations: English, Hindi and Telugu", "3-4 weeks",
    [("Core", ["Grammar of your source and target languages", "Register: formal, neutral, colloquial", "Reading widely in all three languages", "Spelling and punctuation norms",
               "Idioms and proverbs", "Numbers, dates and units in each language", "Building your own word lists"]),
     ("Advanced", ["Dialects: Telangana, Andhra, Rayalaseema Telugu", "Hindi vs Urdu-origin vocabulary", "Sanskrit-origin and everyday words", "Writing natural target-language prose", "Translating into your mother tongue first"])],
    tips(["Read one newspaper in each language daily and note 5 useful phrases.", "Translate mainly into the language you write most naturally."],
         ["Assuming you can translate well just because you speak both languages.", "Ignoring spelling and punctuation rules in Hindi or Telugu."],
         ["Rendering a formal government notice and a casual ad in the right register", "Knowing which Telugu word fits Hyderabad readers vs coastal Andhra readers"]),
    [SHABD, CHD, yt("BBC News Telugu", "BBCNewsTelugu", "Telugu"), yt("BBC News Hindi", "BBCNewsHindi", "Hindi"), yt("BBC Learning English", "bbclearningenglish")],
    note="Translators work for agencies, publishers, government departments, media, e-commerce and software companies, often as freelancers. Strong writing in the target language matters most."))
S.append(step(2, "Translation basics: meaning, culture and audience", "3 weeks",
    [("Core", ["Meaning over words", "Literal vs free translation", "Audience and purpose of the text", "Cultural references and how to handle them",
               "Idioms: equivalent, explain or drop", "Names, titles and forms of address", "Consistency in a long text"]),
     ("Advanced", ["Transcreation vs translation", "Back translation and why clients ask for it", "Translating humour and wordplay", "Gender and respect forms (aap, tum, meeru, nuvvu)", "Translation theory: equivalence and skopos, in simple terms"])],
    tips(["Read the whole text before translating the first line.", "Ask who will read the translation and why; it changes word choice."],
         ["Word-for-word translation that sounds foreign.", "Changing facts, numbers or meaning to make a line sound better."],
         ["An English idiom rendered naturally in Telugu", "A respectful form of address that fits the reader"]),
    [NTM, NPTEL, SHABD, yt("NPTEL", "nptelhrd")],
    milestone="Translator Intern, Junior Translator"))
S.append(step(3, "Typing, Unicode and everyday tools", "2 weeks",
    [("Core", ["Unicode and why it matters", "Indic keyboards: InScript and phonetic", "Typing Hindi and Telugu fast", "Unicode fonts vs legacy fonts",
               "Word processors and Google Docs for Indic text", "Transliteration vs translation", "Proofreading Indic text on screen"]),
     ("Advanced", ["Converting legacy-font files", "OCR for scanned Indic documents", "Spreadsheets for word lists", "File formats: DOCX, XLSX, PDF, SRT", "Backing up your work safely"])],
    tips(["Learn one Indic keyboard properly; speed pays.", "Always deliver Unicode text unless the client asks otherwise and confirms it."],
         ["Legacy fonts that turn into junk on another computer.", "Retyping a PDF when the client has the source file."],
         ["Converting an old legacy-font file to clean Unicode", "Typing 30 words a minute in Telugu"]),
    [UNICODE, BHASHINI, web("Google Docs help", "https://support.google.com/docs/"), yt("Kevin Stratvert", "KevinStratvert")]))
S.append(step(4, "CAT tools, translation memory and glossaries", "3 weeks",
    [("Core", ["What a CAT tool does", "Segments and source/target view", "Translation memory (TM)", "Exact, fuzzy and no matches",
               "Glossaries and termbases", "QA checks: numbers, tags, terms", "Exporting the final file"]),
     ("Advanced", ["OmegaT and Matecat hands-on", "Trados and memoQ basics", "Tags and placeholders", "Building a TM from old translations (alignment)", "Sharing TMs and confidentiality"])],
    tips(["Start with a free tool like OmegaT or Matecat and learn it end to end.", "Build a glossary for every client from day one."],
         ["Accepting fuzzy matches without reading them.", "Breaking tags, which breaks the client's file."],
         ["A glossary that keeps 50,000 words consistent", "Delivering a file that passes the client's QA check first time"]),
    [OMEGAT, MATECAT, TRADOS, MEMOQ],
    milestone="Translator, CAT Tool Translator"))
S.append(step(5, "Domain translation", "3 weeks",
    [("Core", ["Government and official documents", "Legal texts as a translator, not a lawyer", "Medical and pharma texts: accuracy only, no advice", "IT and software content",
               "Marketing and e-commerce content", "Financial and banking content", "Education and e-learning content"]),
     ("Advanced", ["Standard terminology from official sources (CSTT)", "Certified and sworn translation as concepts", "Patents and technical manuals", "Literary translation", "Choosing one or two specialisations"])],
    tips(["Use official terminology sources for government and scientific terms.", "When a source text is unclear, ask the client; never guess on legal or medical meaning."],
         ["Taking a medical or legal job without domain knowledge.", "Adding your own advice or opinion to a translation."],
         ["A bank form translated so customers understand every field", "A medicine leaflet where every dose and warning is exact"]),
    [CSTT, CHD, MSSG, NTM]))
S.append(step(6, "Localisation and subtitling", "2-3 weeks",
    [("Core", ["Localisation vs translation", "Software strings and placeholders", "Text length and UI space", "Number formats: lakh and crore",
               "Dates, currency and units", "Subtitles: timing and reading speed", "Line length and line breaks in subtitles"]),
     ("Advanced", ["Style guides for software (Microsoft, Google)", "Subtitle files: SRT basics", "Dubbing scripts and lip-sync", "Website and app localisation testing", "Localising for Telugu and Hindi users of apps"])],
    tips(["Never translate placeholders like {name} or %d.", "Check your subtitles on the video, not just in a file."],
         ["Long translated buttons that get cut off.", "Subtitles that flash too fast to read."],
         ["A Hindi app button that fits the same space as English", "Telugu subtitles that read naturally at speed"]),
    [MSSG, W3I18N, BHASHINI, web("Subtitle Edit (free subtitle editor)", "https://www.nikse.dk/subtitleedit")]))
S.append(step(7, "Editing, quality and machine translation", "2 weeks",
    [("Core", ["Self-revision checklist", "Revising another translator's work", "Error types: accuracy, terminology, language, style", "Client style guides",
               "Machine translation (MT) and its limits", "Post-editing MT output (MTPE)", "Confidentiality with online tools"]),
     ("Advanced", ["Language quality assessment (LQA) scoring", "Light vs full post-editing", "AI tools for drafts and terminology research", "Feedback loops with reviewers", "Consistency checks across files"])],
    tips(["Revise in two passes: meaning against the source, then reading the target alone.", "Read the client's rules on MT and AI before using them."],
         ["Pasting confidential client text into public online tools.", "Delivering MT output with light edits as full human translation."],
         ["Catching a number error that MT introduced", "A reviewer's report with zero major errors"]),
    [BHASHINI, MSSG, OMEGAT, yt("NPTEL", "nptelhrd")]))
S.append(step(8, "Freelancing, jobs and professional practice", "2 weeks",
    [("Core", ["Rates: per word, per page, per hour", "Working with translation agencies", "Translation tests", "Quotes, deadlines and capacity",
               "Invoices and getting paid", "Government translator jobs and exams", "Professional profile and samples"]),
     ("Advanced", ["Quality standards like ISO 17100 as a concept", "Copyright in translations as a concept", "Interpreting basics", "Direct clients vs agencies", "Growing into reviewer or project manager"])],
    tips(["Quote only for deadlines you can meet with time to revise.", "Keep a list of clients, rates, glossaries and deadlines in one sheet."],
         ["Accepting rates so low you can't revise your work.", "Taking language pairs or domains you're not good at."],
         ["A regular agency that sends you work every month", "Passing an agency test on the first try"]),
    [NTM, web("Staff Selection Commission (government recruitment)", "https://ssc.gov.in/"), web("GST portal: tutorials and FAQs", "https://tutorial.gst.gov.in/"), yt("Ankur Warikoo", "warikoo", "Hindi")],
    milestone="Translator, Senior Translator, Reviewer"))
S.append(projects_step("3-4 weeks", "Translator (fresher)",
    "A project ticks only when you add its document link and a published or live link.", "Sample or live link",
    [("Glossary and TM project", "Translate a 2,000-word public-domain or openly licensed text in OmegaT or Matecat, build a 50-term glossary and share the TM, glossary and final file."),
     ("Government-style document pair", "Translate a public government information leaflet (English to Telugu or Hindi) using official terminology, with a note on term choices."),
     ("App or website localisation", "Localise the strings of a small open-source app or a made-up app into Hindi or Telugu, keeping placeholders and checking text length."),
     ("Subtitles for a short video", "Create Telugu or Hindi subtitles for a 3-5 minute openly licensed video in Subtitle Edit, with good timing and line breaks.")],
    tips(["Use texts you have the right to translate and share.", "Show your glossary and notes, not just the final file."],
         ["Sharing a client's confidential text as a sample.", "Samples that were mostly machine translated."],
         ["A sample a native-speaker editor calls natural", "A localisation file that works when loaded in the app"]),
    [OMEGAT, MATECAT]))
S.append(interview_step("Read -> Research -> Terms -> Translate -> Revise -> QA -> Deliver",
    ["Translation test", "Editing or review test", "Grammar and language questions", "CAT tool questions", "Domain and terminology questions", "Rates, deadlines and process"],
    tips(["In a test, read the whole text first and mark difficult terms.", "Explain one of your term choices with the source you used."],
         ["Rushing the test without a revision pass.", "Claiming every language pair and domain."],
         ["Catching an error in the source text and flagging it politely", "Showing a glossary you built"])))

LINE = "Translate text between Telugu, Hindi and English: language foundations, meaning and culture, Indic typing and Unicode, CAT tools and glossaries, domain translation, localisation and subtitles, editing and machine translation, and freelancing. 10 steps, {topics} topics, practice questions in every step."
MOTTO = "Translate the meaning, keep every fact, and make it read as if it was written in that language."
LEVELS = [
    {"id": "fresher", "label": "Fresher", "who": "Any graduate (BA English, Hindi or Telugu, MA, Mass Comm) who writes well in two of these languages", "time": "6-7 months"},
    {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already translates documents, content or subtitles", "time": "2-3 months", "quick": ["s1", "s2"]},
    {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already a professional translator, reviewer or localiser", "time": "6-8 weeks", "known": ["s1", "s2", "s3"]},
]
TIP = "Tip for freshers: also apply for Junior Translator, Localisation Associate, Subtitler, Transcriptionist, Language Reviewer and Content Moderator (Telugu/Hindi) roles. Clean, tested samples and a glossary matter more than your degree."
FINISH = ["Write natural, correct Telugu, Hindi and English", "Translate meaning and culture, not just words", "Type and deliver clean Unicode text",
          "Use CAT tools, translation memory and glossaries", "Localise apps and subtitle videos", "Edit machine translation and work professionally with clients"]

QS = {}
QS["s1"] = ("lang", [
    Q("easy", "Which direction do most professional translators prefer to translate into?", "Into the language they write most naturally, usually their mother tongue", ["Into whichever language pays a little more for that particular job, since rates differ by pair", "Into English always, because clients everywhere can check English", "Into the language they studied most recently in college"], "Natural target writing is the hardest part to fake."),
    Q("easy", "What does 'register' mean in language?", "How formal or informal the language is", ["The number of words in a sentence or paragraph", "The script a language is written in, such as Devanagari", "A list of words that a translator has already used"], "A government notice and a WhatsApp ad need different registers."),
    Q("medium", "A Telugu translation for readers in Hyderabad uses words common only in one coastal district. What is the risk?", "Some readers may find it unfamiliar or odd", ["None; every Telugu reader knows every dialect word equally well", "The file will not open on computers in Hyderabad", "It will be counted as Hindi by the client's tools"], "Choose words your target readers use."),
    Q("easy", "In Indian English and Hindi texts, how is 25,00,000 usually read?", "25 lakh", ["2.5 crore", "250 thousand", "25 million"], "25,00,000 = 2.5 million = 25 lakh.", chk="str(2500000 // 100000) + ' lakh'"),
    Q("medium", "How many lakh make one crore?", "100", ["10", "1,000", "50"], "1 crore = 1,00,00,000 = 100 lakh.", chk="str(10000000 // 100000)"),
    Q("medium", "What is the best daily habit to grow as a translator?", "Read good writing in both languages and note natural phrases", ["Memorise one dictionary page a day without reading any real texts", "Translate only with machine tools so you learn their style", "Watch films only in English to improve every language at once"], "Reading real texts builds a feel for natural language."),
    Q("easy", "Why keep your own word lists for each subject?", "To reuse correct terms and stay consistent", ["Clients ask to see your notebook in every interview", "Word lists replace the need to read the source text", "They help you type faster on a phone keyboard"], "Personal glossaries save time and errors."),
    Q("medium", "A Hindi text uses many Urdu-origin words, and the client wants 'simple Hindi for rural readers'. What should you do?", "Use common everyday words the readers know, whatever their origin", ["Replace every word with a Sanskrit-origin word to sound pure", "Keep it exactly as written, since the client can't read Hindi anyway", "Write it in English so that every reader understands it"], "Simplicity is about what readers know, not word origin."),
    Q("hard", "You speak Telugu at home but have never written long texts in it. What is the right first step before taking Telugu jobs?", "Practise writing and get feedback from a skilled Telugu editor", ["Start taking paid jobs right away, since speaking is enough", "Use machine translation for all Telugu work and skip practice, since tools now handle writing", "Only accept jobs where nobody will read the Telugu output"], "Speaking and writing are different skills."),
    Q("hard", "An English source writes '03/04/2026'. The text is for a US company's Indian users. What should you check?", "Whether the date means 4 March or 3 April before writing it out", ["Nothing; all dates are written the same way in every country", "Only whether the year is correct, since days and months don't matter", "Whether the client prefers the year written in words"], "US dates are month/day; Indian dates are usually day/month."),
])
QS["s2"] = ("meaning", [
    Q("easy", "What is the main goal of a good translation?", "Carry the same meaning and effect for the new reader", ["Keep the exact same number of words as in the source text", "Translate every word in the same order as the source sentence", "Make the text sound as fancy and literary as possible"], "Meaning and effect matter more than word count."),
    Q("easy", "An English text says 'It's raining cats and dogs'. What should a Hindi translation do?", "Use a natural Hindi way to say it's raining very heavily", ["Translate cats and dogs literally so the reader sees the image", "Leave the English phrase as it is inside the Hindi sentence", "Remove the whole sentence because it has an idiom in it"], "Idioms need an equivalent, not a word-for-word copy."),
    Q("medium", "What is back translation?", "Translating a translation back into the source language to check meaning", ["Translating a text from the last page to the first page, so that the ending is checked first", "Translating only the back cover or summary of a book", "Using the same translation again for a new client"], "Clients use it to check sensitive texts like surveys or consent forms."),
    Q("medium", "Which form of 'you' fits a Hindi bank letter to customers?", "aap", ["tu", "tum", "the English word 'you' written in Devanagari"], "Formal letters use the respectful 'aap'."),
    Q("easy", "Before translating the first line, what should you do?", "Read the whole text and understand its purpose", ["Start right away to save time and read the rest later", "Count the words and quote a price without reading", "Run it through a machine tool and send the output"], "Context from the whole text guides word choices."),
    Q("medium", "In translation work, what is transcreation?", "Recreating a message, often marketing, so it works in another culture", ["Translating a text from a scanned image using OCR", "Writing a translation in the source language's script so readers can pronounce it easily", "A literal, word-for-word translation for legal use"], "Transcreation keeps the intent and effect."),
    Q("medium", "The source mentions 'Thanksgiving dinner' in a story for Telugu children. What is a reasonable approach?", "Keep it with a short explanation, or adapt it, depending on the client's brief", ["Always replace it with a Telugu festival like Sankranti, without asking, since children won't know it", "Leave the English word with no explanation at all", "Delete the whole paragraph since it is foreign"], "Cultural references depend on the purpose and the client's wishes."),
    Q("easy", "You find a factual error in the source (wrong year). What should you do?", "Translate it faithfully and flag the error to the client", ["Quietly fix it in the translation without telling anyone", "Refuse the job because the source has errors", "Remove the sentence so the error disappears"], "Flagging respects the client and keeps you accurate."),
    Q("hard", "A Telugu government circular uses very formal, Sanskrit-heavy terms. The English version is for an international donor. What register suits the English?", "Clear, formal English that keeps every fact without copying the Sanskrit flavour", ["Very casual English so the donor finds it friendly", "Word-for-word English that keeps the Telugu sentence order, so the donor sees the original structure", "A short summary instead of a full translation"], "Match the purpose: formal and clear for an official reader."),
    Q("hard", "A slogan has a pun in English that doesn't work in Hindi. The client asked for translation, not transcreation. What is best?", "Translate the meaning and tell the client the pun is lost, offering a transcreated option", ["Translate the words literally and say nothing", "Invent a new pun without telling the client", "Leave the slogan in English inside the Hindi text"], "Flag the limitation and let the client choose."),
])
QS["s3"] = ("unicode", [
    Q("easy", "Why should you deliver Hindi and Telugu text in Unicode?", "It displays correctly on almost any device and is searchable", ["Unicode files are always smaller than any other file type, so they upload and email faster", "Unicode is needed only for printing, not for screens", "Legacy fonts are not allowed in India by law"], "Unicode is the standard for text across systems."),
    Q("easy", "What is transliteration?", "Writing words of one language in another script without changing the language", ["Translating the meaning of words into another language while keeping the same script and layout", "Typing very fast using a phonetic keyboard", "Checking a translation against the source text"], "Writing 'namaste' in Latin letters is transliteration."),
    Q("medium", "What is the InScript keyboard?", "A standard keyboard layout for typing Indian scripts", ["A free CAT tool made for Indian languages", "A font that converts English typing into Hindi script automatically as you type", "A tool that reads printed pages aloud"], "InScript is a standard layout for Indic typing."),
    Q("medium", "A client sends a Hindi file that shows strange English letters when opened. What is the likely cause?", "It was typed in a legacy (non-Unicode) font that isn't installed", ["The file is in Telugu, not Hindi", "The file has too many words for the computer's memory, so the characters get mixed up", "Hindi files can only be opened on phones"], "Legacy fonts map Hindi shapes onto English letters."),
    Q("easy", "Why use the client's source file (DOCX) instead of retyping from a PDF?", "It keeps formatting and avoids typing errors", ["PDFs can't be read by translators at all", "Retyping is faster than using the source file", "DOCX files are always shorter than PDFs"], "Source files save time and keep layout."),
    Q("medium", "What does OCR do?", "Turns text in a scanned image into editable text", ["Translates text from one language to another, using a scanned copy of the source", "Checks a translation for grammar mistakes", "Counts words for a quote"], "OCR output for Indic scripts must always be proofread."),
    Q("medium", "Which file format is commonly used for subtitles?", "SRT", ["XLSX", "MP3", "PSD"], "SRT is a simple text format with timings and lines."),
    Q("easy", "What is the safest way to protect your translation work from loss?", "Keep regular backups in two places", ["Keep one copy on your laptop's desktop only", "Email the file to yourself once a year", "Print everything and delete the digital copies"], "Backups protect deadlines and client trust."),
    Q("hard", "You must convert a 100-page Hindi book from a legacy font to Unicode. What is a sensible approach?", "Use a font converter, then proofread carefully for conversion errors", ["Retype every page by hand without any tool", "Run machine translation to fix the font", "Change the font name in Word to a Unicode font and deliver, since that converts the text"], "Converters help, but matras and conjuncts often need checking."),
    Q("hard", "A Telugu text looks fine on your laptop but shows broken letters on the client's old system. What should you check first?", "Whether the client's system has a Unicode Telugu font and supports complex script rendering", ["Whether your translation has spelling errors", "Whether the file has too many pages", "Whether Telugu can be saved in DOCX"], "Display problems are often font or rendering issues, not translation errors."),
])
QS["s4"] = ("cat", [
    Q("easy", "What does a CAT tool do?", "Helps translators work with segments, translation memory and glossaries", ["Translates the whole file automatically with no human input, then emails it to the client", "Converts scanned images into text for translation", "Checks the translator's typing speed and accuracy"], "CAT means computer-assisted translation, not machine translation."),
    Q("easy", "What is a translation memory (TM)?", "A database of past source and target segments for reuse", ["A translator's ability to remember words", "A list of all clients and their payment dates", "A machine translation engine trained on news"], "TMs suggest earlier translations of similar sentences."),
    Q("medium", "What is a fuzzy match?", "A TM suggestion that is similar but not identical to the new segment", ["A segment that matches the TM exactly, word for word, including all numbers and tags", "A segment the CAT tool can't read at all", "A glossary term that has two meanings"], "Fuzzy matches must be read and edited carefully."),
    Q("medium", "What is a termbase or glossary used for in a CAT tool?", "Keeping approved terms consistent across a project", ["Storing the client's invoice details", "Translating whole sentences automatically", "Measuring how long each segment took"], "The tool shows approved terms as you translate."),
    Q("easy", "What does a CAT tool QA check look for?", "Things like mismatched numbers, missing tags and term errors", ["Whether the client liked the translation", "How many hours you worked on the project", "Which fonts the final file uses"], "QA catches mechanical errors humans miss."),
    Q("medium", "A job has 3,000 words at ₹1.20 per word. What is the fee?", "₹3,600", ["₹3,000", "₹4,200", "₹2,500"], "3,000 x 1.20 = 3,600.", chk="rs(3000 * F(120, 100))"),
    Q("medium", "Why must you keep tags (like <b> or {1}) in place in a CAT tool?", "Missing or broken tags can break the client's final file", ["Tags make the translation longer for billing", "Tags are a type of translation memory", "Tags tell the reader which words are most important, so translators can drop them safely"], "Tags carry formatting and code."),
    Q("hard", "A job has 2,000 new words at ₹1.50 per word and 1,000 fuzzy-match words paid at 50% of that rate. What is the total fee?", "₹3,750", ["₹4,500", "₹3,000", "₹3,500"], "2,000 x 1.50 = 3,000; 1,000 x 0.75 = 750; total 3,750.", chk="rs(2000 * F(3, 2) + 1000 * F(3, 2) / 2)"),
    Q("easy", "What is alignment in translation tools?", "Pairing old source and target documents to build a TM", ["Centring the text on the page", "Checking spelling in the target language", "Matching the font size to the source"], "Alignment turns past work into reusable memory."),
    Q("hard", "An agency shares a client TM with you. What is the professional rule about it?", "Use it only for that client's work and don't share or reuse it elsewhere", ["Delete half of it to save disk space", "Copy it into your own TM for all future clients, since the translations were partly yours", "Delete it before starting, since TMs cause errors"], "Client TMs are confidential assets."),
])
QS["s5"] = ("domain", [
    Q("easy", "Where should you look for standard Hindi scientific and technical terms?", "Official terminology sources like the Commission for Scientific and Technical Terminology", ["Any social media post that uses the term once", "The first result of an online image search", "A word you make up that sounds technical"], "Official sources keep terms standard."),
    Q("easy", "Translating a medicine leaflet, you are unsure of a dose line. What should you do?", "Ask the client to clarify; never guess", ["Guess the most likely dose and move on", "Remove the line to stay safe", "Add your own advice about the medicine"], "Medical accuracy is critical; translators don't give advice."),
    Q("medium", "In a legal translation, a term has no exact equivalent. What is a common approach?", "Use the closest accepted term and add a translator's note if the client allows", ["Invent a new word and use it without explanation", "Give your own legal opinion on what the term should mean in India and translate it that way", "Leave the sentence out of the translation"], "Translators render meaning faithfully; they don't advise."),
    Q("medium", "What does 'certified translation' generally mean, as a concept?", "A translation with a signed statement of accuracy from a qualified translator or agency", ["Any translation printed on letterhead", "A translation checked only by machine tools", "Any translation done in a professional CAT tool and delivered by a registered agency"], "Requirements vary by authority; check what the receiver needs."),
    Q("easy", "Which kind of text usually needs the most creative freedom?", "Marketing and advertising copy", ["A patent claim", "A bank's terms and conditions", "A medicine dosage table"], "Marketing needs effect; legal and medical need precision."),
    Q("medium", "Translating an e-commerce product page into Telugu, what matters most?", "Clear, natural Telugu that helps buyers decide, with accurate specs", ["Keeping every English word for a modern feel, since online buyers in India read English anyway", "Literal word order from English", "Removing prices to avoid errors"], "Persuasive yet accurate."),
    Q("easy", "Why choose one or two specialisations?", "Domain knowledge makes you faster, more accurate and better paid", ["Agencies only accept translators with one subject, and turn away anyone who lists more", "Specialising means you never need a dictionary", "It lets you ignore grammar in other domains"], "Depth builds quality and reputation."),
    Q("medium", "A bank form says 'Nominee'. Which approach is best for a Hindi version?", "Use the term the bank or official sources already use, and keep it consistent", ["Use a different word on each page for variety", "Leave it blank for the customer to fill", "Write a long explanation in place of the term each time, so that every customer fully understands"], "Consistency with established usage avoids confusion."),
    Q("hard", "A client asks you to 'improve' a contract's meaning in translation to favour their side. What should you do?", "Decline; translate faithfully and suggest they consult their legal adviser", ["Do it, since the client pays", "Make small changes they asked for, as long as the main meaning of the contract stays the same", "Translate it and add your own clauses"], "A translator must not change meaning, especially in legal texts."),
    Q("hard", "You get a literary short story in Hindi to translate into English. What is the main challenge compared with a manual?", "Keeping voice, rhythm and cultural flavour while staying faithful", ["Making it as short as possible", "Using only technical terms", "Removing all dialogue"], "Literary translation balances fidelity with style."),
])
QS["s6"] = ("l10n", [
    Q("easy", "What is localisation?", "Adapting a product or content for a locale: language, formats and culture", ["Translating only the product's name, logo and slogan for each new country", "Moving a company's office to a new city", "Converting a document into a PDF file"], "Localisation goes beyond words."),
    Q("easy", "A string reads 'Hello {name}, your order is ready'. What must you do with {name}?", "Keep it exactly as is", ["Translate the word 'name'", "Delete it", "Replace it with a Hindi name"], "Placeholders are filled in by the app."),
    Q("medium", "A Hindi button label is twice as long as the English and gets cut off. What should you do?", "Find a shorter natural label or tell the team about the space limit", ["Leave it cut off; users will guess", "Use English on the button instead", "Make the font tiny in the translation file, so the full label fits in the same space"], "Text length matters in UI."),
    Q("medium", "How is fifteen lakh rupees usually written in an Indian-locale app?", "₹15,00,000", ["₹1,500,000", "₹15.00.000", "₹150,0000"], "Indian grouping: last three digits, then pairs.", chk="rs(1500000)"),
    Q("easy", "Why check subtitles on the video, not just in the file?", "To see if timing, reading speed and line breaks work", ["Video players reject untested subtitles", "Files can't show the subtitle text", "It increases the video's views"], "What reads well in a file may flash too fast on screen."),
    Q("medium", "What makes a good subtitle line break?", "Breaking at natural phrase boundaries, not in the middle of a phrase", ["Breaking at exactly the same character count every time, whatever the words are", "Putting all text on one long line", "Breaking after every word"], "Natural breaks are easier to read."),
    Q("medium", "Which date format suits most Indian users in a localised app?", "Day, month, year", ["Month, day, year", "Year only", "Week number only"], "India generally uses day-month-year."),
    Q("easy", "What is the main difference between subtitling and dubbing?", "Subtitles are text on screen; dubbing replaces the voice", ["They are the same thing", "Dubbing is text, subtitles are audio", "Subtitles are only for songs"], "Dubbing scripts must also fit lip movement and timing."),
    Q("hard", "A string says '%d files deleted'. Hindi grammar needs a different form for 1 file vs many. What should you do?", "Tell the developers so the app supports plural forms, then translate each form", ["Pick the plural form and ignore 1", "Remove %d from the string", "Write the number in words inside the string, so the grammar is always correct for one or many"], "Plural handling needs support in the code."),
    Q("hard", "You localise a fintech app into Telugu. The English uses 'KYC' and 'UPI'. What is a good approach?", "Keep widely used terms like UPI as users know them, and follow the client's glossary for others", ["Remove the acronyms from every screen", "Spell them out in full English words", "Translate every acronym into new Telugu words, so the app feels fully local"], "Use the terms users actually see and recognise."),
])
QS["s7"] = ("qa", [
    Q("easy", "What is machine translation post-editing (MTPE)?", "A human editing machine translation output to the required quality", ["A machine checking a human translation for errors after the human has finished the work", "Translating a text after the deadline has passed", "Posting a translation online for public comments"], "MTPE quality levels are agreed with the client."),
    Q("easy", "Which is an accuracy error?", "The translation says 15 days when the source says 50 days", ["A comma placed slightly differently than in the source", "A synonym that fits equally well", "A sentence split into two for readability"], "Accuracy errors change meaning; they are the most serious."),
    Q("medium", "Why revise in two passes (against the source, then target alone)?", "First catches meaning errors; second catches unnatural language", ["Two passes double the bill for the client", "Clients ask for exactly two passes by law", "One pass is enough; the second is for show"], "Each pass catches different problems."),
    Q("medium", "Why shouldn't you paste a client's confidential text into a free public translation website?", "It may store or use the text, which can break your confidentiality agreement", ["Public sites can't translate Indian languages", "It makes the translation too accurate", "The text will be translated into the wrong language or dialect, which wastes your time"], "Follow the client's rules on tools and data."),
    Q("easy", "What does a client style guide tell you?", "Preferred terms, tone, formats and rules for that client", ["The translator's rates and payment schedule", "Which CAT tool is the cheapest", "The source text's word count"], "Following it avoids reviewer corrections."),
    Q("medium", "What is light post-editing usually for?", "Making MT output understandable and accurate, without polishing style", ["Producing publishable, fully polished text that reads as if a human translated it from scratch", "Translating from scratch without MT", "Checking only the formatting"], "Full post-editing aims for human-quality text."),
    Q("medium", "Machine translation gives a smooth Telugu sentence. What should you still check?", "That numbers, names, negatives and meaning match the source", ["Nothing; smooth output is always correct", "Only the font", "Only the length of the sentence"], "Fluent MT can still be wrong."),
    Q("easy", "A reviewer marks a term as wrong, but it matches the client glossary. What should you do?", "Politely point to the glossary entry", ["Change it anyway without comment", "Argue with the reviewer by email in anger", "Ignore the review completely"], "The glossary is the agreed reference."),
    Q("hard", "In an LQA, you have 2 major and 6 minor errors in 1,000 words. Major errors count 5 points and minor 1. What is the error score?", "16", ["8", "11", "26"], "2 x 5 + 6 x 1 = 16.", chk="str(2 * 5 + 6 * 1)"),
    Q("hard", "A client wants full human translation, but you used MT and lightly edited it. What is the right course?", "Be honest: either fully revise to human quality or tell the client how you worked", ["Deliver it as human translation and say nothing", "Charge extra for using MT", "Blame the MT tool if errors are found"], "Honesty about method matters; follow the agreed process."),
])
QS["s8"] = ("freelance", [
    Q("easy", "What should you agree with a client before starting a job?", "Scope, deadline, rate, file format and payment terms", ["Only the client's name", "Nothing; it's all decided after delivery", "Only the colour of the final document"], "Clear terms prevent disputes."),
    Q("easy", "Why do agencies give translation tests?", "To check quality in a language pair and domain before sending work", ["To get free translations from many people", "To check how fast you can type in English", "To decide your age and education"], "Tests are normal; keep them short and fair."),
    Q("medium", "You can translate about 2,500 words a day with revision. A client wants 15,000 words in 4 days. What should you do?", "Say it isn't possible at your quality and offer 6 days or a split job", ["Accept and skip revision", "Accept and use MT without telling them", "Accept and deliver late without warning"], "15,000 / 2,500 = 6 days of work.", chk=None),
    Q("medium", "A translator charges ₹1.50 per word. How much for a 4,800-word job?", "₹7,200", ["₹6,000", "₹4,800", "₹9,600"], "4,800 x 1.50 = 7,200.", chk="rs(4800 * F(3, 2))"),
    Q("easy", "What is ISO 17100, as a concept?", "An international standard for translation service processes", ["A CAT tool made in India", "A Hindi font", "A law for translators' tax"], "It covers processes like translation plus revision by a second person."),
    Q("medium", "Who usually owns the copyright in a translation you made for a client under contract?", "It depends on the agreement; read the contract or ask a lawyer", ["Always the government of India", "Always the printing company", "Always the translator, no matter what the contract says, because they wrote the words"], "Know the concept; get real advice for real contracts."),
    Q("medium", "What is a sensible minimum fee for tiny jobs?", "A fixed minimum charge that covers your time to set up and revise", ["Free, to win the client", "The per-word rate only, even for 10 words, since a fixed fee is unfair to clients", "Double the full-day rate"], "Small jobs still take setup time."),
    Q("easy", "How is interpreting different from translation?", "Interpreting is spoken in real time; translation is written", ["They are the same thing", "Interpreting is only for courts", "Translation is spoken in real time, while interpreting is written and researched carefully"], "Different skills: speed and listening vs writing and research."),
    Q("hard", "An agency hasn't paid a ₹12,000 invoice 60 days after the agreed 30-day term. What is a professional first step?", "Send a polite reminder with the invoice and agreed terms, and pause new work if needed", ["Post angry messages about them online", "Threaten them without checking the terms", "Keep working for them and say nothing"], "Polite, documented follow-up works best first."),
    Q("hard", "You're offered a medical job in a pair you're strong in, but you have no medical background. What is best?", "Decline or ask for a specialist reviewer, explaining honestly", ["Accept and use online forums for every term", "Accept and skip the hard parts", "Accept and add a disclaimer saying you're not responsible for any medical terms in the file"], "Take only work you can do accurately."),
])
QS["s9"] = ("transproj", [
    Q("easy", "Which sample is best to show an agency?", "A translation of an openly licensed text with your glossary and notes", ["A client's confidential document", "A machine translation with no edits", "A list of the languages you have heard spoken"], "Rights and evidence of process both matter."),
    Q("medium", "How should you describe your CAT project?", "'Translated 2,000 words in OmegaT with a 50-term glossary; QA check passed'", ["'I know CAT tools'", "'I translated something long'", "'I am a native speaker so I am perfect'"], "Specific and verifiable."),
    Q("medium", "For your localisation project, what proves the work is done properly?", "The app runs with your strings, placeholders intact and nothing cut off", ["A screenshot of the English version", "The word count only", "A note saying you liked the app"], "Working output is the best evidence."),
    Q("easy", "What makes a subtitle sample convincing?", "Good timing and readable lines shown on the actual video", ["Only the SRT file with no video", "As many words as possible per line", "Subtitles with as many words as possible on each line, so nothing from the audio is lost"], "Viewers judge subtitles on screen."),
    Q("hard", "An interviewer asks how you handle a term you can't find anywhere. What is the best answer?", "Research official and client sources, ask the client, and record the decision in the glossary", ["Guess and move on", "Leave it in English always", "Skip the sentence"], "A clear process shows professionalism."),
])

TASKS = {
    "s1": ["Read one Telugu and one Hindi newspaper article daily for two weeks and keep a list of 10 natural phrases from each.",
           "Write a 300-word piece directly in your target language (no translating) and get feedback from a skilled editor."],
    "s2": ["Translate a 500-word English news article into Hindi or Telugu, then ask a friend to back-translate it and compare.",
           "Collect 15 English idioms and write natural equivalents in Hindi or Telugu, with a note when none exists."],
    "s3": ["Set up an InScript or phonetic keyboard and practise until you can type 25 words a minute in Hindi or Telugu.",
           "Take an old legacy-font document, convert it to Unicode and list every conversion error you had to fix."],
    "s4": ["Install OmegaT (or use Matecat), create a project, translate 1,000 words and export the final file.",
           "Build a 50-term glossary for one domain from official sources and load it into your CAT tool."],
    "s5": ["Translate a 600-word public government information leaflet using CSTT or official terms, with notes on each term.",
           "Translate the same short product description in two domains' styles: e-commerce and a technical manual."],
    "s6": ["Localise 50 strings of an open-source app into Hindi or Telugu, keeping placeholders and checking length.",
           "Subtitle a 3-minute openly licensed video in Subtitle Edit and watch it back to fix timing."],
    "s7": ["Run a free machine translation on a 500-word text, post-edit it fully and list every error type you fixed.",
           "Review a friend's translation using accuracy, terminology, language and style categories and score it."],
    "s8": ["Make a one-page rate card (per word, minimum fee, rush fee) and a simple job agreement template.",
           "Draft a short professional profile for agencies with your language pairs, domains, tools and samples."],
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
