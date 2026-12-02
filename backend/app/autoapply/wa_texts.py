# ruff: noqa: E501, RUF001  (message texts in three languages)
"""What "WhatsApp updates" (the job seeker channel, app/autoapply/wa.py) says, in English, Hindi and Telugu: the
templates to submit to Meta for approval (docs/whatsapp/templates.md is the copy to paste into WhatsApp Manager) and
the replies inside the 24-hour window the person's tap opens.

Every template is category UTILITY (an update about the person's own Auto Apply 2.0 jobs, which they asked for with
an OTP), except the code itself, which Meta requires to be category AUTHENTICATION (Meta writes that text; we only pick
the language). Hindi and Telugu are AI drafts and need a native speaker's check before they are submitted.
Never anything about payments, and never a promise of a job (a test checks every text here).
"""

from app.trust.agent.texts import LANGS, fill

LINK = "nm7.si/me/auto-apply/v2"

# name → category, the body per language ({{n}} variables), the variables with a sample value (Meta asks for samples),
# and the quick-reply buttons per language (the payload of each button is in PAYLOADS, in the same order).
TEMPLATES: dict[str, dict] = {
    "nm7_verify": {
        "category": "AUTHENTICATION",
        "vars": [("code", "482913")],
        "body": {
            "en": "{{1}} is your verification code. For your security, do not share this code.",
            "hi": "{{1}} आपका सत्यापन कोड है। अपनी सुरक्षा के लिए यह कोड किसी को न बताएँ।",
            "te": "{{1}} మీ ధృవీకరణ కోడ్. మీ భద్రత కోసం ఈ కోడ్‌ను ఎవరికీ చెప్పకండి.",
        },
        "buttons": {"en": ["Copy code"], "hi": ["कोड कॉपी करें"], "te": ["కోడ్ కాపీ చేయండి"]},
        "note": "Meta's own authentication text; the button is a copy-code button (the code is its parameter). Expires in 10 minutes.",
    },
    "nm7_jobs_today": {
        "category": "UTILITY",
        "vars": [
            ("first name", "Asha"),
            ("number of jobs", "3"),
            ("top job title", "Junior Data Analyst"),
            ("its company", "Acme Labs"),
        ],
        "body": {
            "en": "Hi {{1}}, {{2}} new jobs fit your Auto Apply rules on Nm7 today. The best match: {{3}} at {{4}}. Tap Show jobs to approve or skip each one here. Nothing is sent until you approve it.",
            "hi": "नमस्ते {{1}}, आज Nm7 पर {{2}} नई नौकरियाँ आपके Auto Apply नियमों से मेल खाती हैं। सबसे अच्छा मेल: {{4}} में {{3}}। हर एक को यहीं मंज़ूर करने या छोड़ने के लिए Show jobs दबाएँ। आपकी मंज़ूरी के बिना कुछ नहीं भेजा जाता।",
            "te": "నమస్తే {{1}}, ఈరోజు Nm7లో {{2}} కొత్త ఉద్యోగాలు మీ Auto Apply నియమాలకు సరిపోతున్నాయి. అత్యుత్తమ మ్యాచ్: {{4}}లో {{3}}. ఒక్కొక్కటి ఇక్కడే ఆమోదించడానికి లేదా వదిలేయడానికి Show jobs నొక్కండి. మీరు ఆమోదించే వరకు ఏదీ పంపం.",
        },
        "buttons": {"en": ["Show jobs", "Stop"], "hi": ["Show jobs", "Stop"], "te": ["Show jobs", "Stop"]},
    },
    "nm7_question": {
        "category": "UTILITY",
        "vars": [("first name", "Asha"), ("job title", "Junior Data Analyst"), ("company", "Acme Labs")],
        "body": {
            "en": "Hi {{1}}, one question needs you before Nm7 can apply for {{2}} at {{3}}. Answer it once on Nm7 and it is saved for next time: "
            + LINK
            + "?tab=waiting",
            "hi": "नमस्ते {{1}}, {{3}} में {{2}} के लिए आवेदन से पहले एक सवाल का जवाब आपसे चाहिए। Nm7 पर एक बार जवाब दें, अगली बार के लिए सहेज लिया जाएगा: "
            + LINK
            + "?tab=waiting",
            "te": "నమస్తే {{1}}, {{3}}లో {{2}}కి అప్లై చేసే ముందు ఒక ప్రశ్నకు మీ సమాధానం కావాలి. Nm7లో ఒక్కసారి సమాధానం ఇవ్వండి, తర్వాతి సారి కోసం సేవ్ అవుతుంది: "
            + LINK
            + "?tab=waiting",
        },
        "buttons": {"en": ["Stop"], "hi": ["Stop"], "te": ["Stop"]},
    },
    "nm7_reply": {
        "category": "UTILITY",
        "vars": [("first name", "Asha"), ("company", "Acme Labs"), ("job title", "Junior Data Analyst")],
        "body": {
            "en": "Hi {{1}}, {{2}} replied about your application for {{3}}. Read it in your Nm7 replies: "
            + LINK
            + "?tab=replies",
            "hi": "नमस्ते {{1}}, {{2}} ने {{3}} के आपके आवेदन पर जवाब दिया है। इसे Nm7 के जवाबों में पढ़ें: " + LINK + "?tab=replies",
            "te": "నమస్తే {{1}}, {{3}} కోసం మీ అప్లికేషన్‌పై {{2}} సమాధానం ఇచ్చింది. Nm7 రిప్లైస్‌లో చదవండి: " + LINK + "?tab=replies",
        },
        "buttons": {"en": ["Stop"], "hi": ["Stop"], "te": ["Stop"]},
    },
    "nm7_week": {
        "category": "UTILITY",
        "vars": [
            ("first name", "Asha"),
            ("applications sent", "6"),
            ("replies", "2"),
            ("interviews", "1"),
            ("jobs waiting for approval", "4"),
        ],
        "body": {
            "en": "Hi {{1}}, your Auto Apply week on Nm7: {{2}} applications sent, {{3}} replies, {{4}} interviews. {{5}} jobs are waiting for your approval. See your week: "
            + LINK
            + "?tab=week",
            "hi": "नमस्ते {{1}}, Nm7 पर आपका Auto Apply हफ़्ता: {{2}} आवेदन भेजे, {{3}} जवाब, {{4}} इंटरव्यू। {{5}} नौकरियाँ आपकी मंज़ूरी का इंतज़ार कर रही हैं। अपना हफ़्ता देखें: "
            + LINK
            + "?tab=week",
            "te": "నమస్తే {{1}}, Nm7లో మీ Auto Apply వారం: {{2}} అప్లికేషన్లు పంపాం, {{3}} రిప్లైలు, {{4}} ఇంటర్వ్యూలు. {{5}} ఉద్యోగాలు మీ ఆమోదం కోసం ఎదురుచూస్తున్నాయి. మీ వారం చూడండి: "
            + LINK
            + "?tab=week",
        },
        "buttons": {"en": ["Stop"], "hi": ["Stop"], "te": ["Stop"]},
    },
}
FOOTER = {
    "en": "Nm7 · Reply STOP to stop these updates",
    "hi": "Nm7 · ये अपडेट बंद करने के लिए STOP लिखें",
    "te": "Nm7 · ఈ అప్‌డేట్‌లు ఆపడానికి STOP పంపండి",
}
PAYLOADS = {
    "nm7_jobs_today": ["nm7u:show", "nm7u:stop"],
    "nm7_question": ["nm7u:stop"],
    "nm7_reply": ["nm7u:stop"],
    "nm7_week": ["nm7u:stop"],
    "nm7_verify": [],
}

# Replies inside the 24-hour window (a tap opened it, so no template is needed). {x} placeholders.
MSG: dict[str, dict[str, str]] = {
    "en": {
        "card": "{title} at {company}{where} · match {score}\nApprove (sends this one application after you confirm): {approve}\nSkip (nothing is sent): {skip}\nEach link works once, for 48 hours.",
        "approved": "Sent: your application for {title} at {company}. It is in your Nm7 tracker.",
        "queued": "Approved: your application for {title} at {company} goes first thing tomorrow (today's limit is used).",
        "skipped": "Skipped: {title} at {company}. Nothing was sent.",
        "gone": "This job isn't waiting for you any more.",
        "not_now": "That didn't work right now: {why} Open Nm7 to try again: " + LINK + "?tab=approve",
        "none": "No jobs are waiting for your approval right now.",
        "more": "{n} more on Nm7: " + LINK + "?tab=approve",
        "stopped": "Done: you won't get WhatsApp updates from Nm7 any more. To turn them back on: Nm7 > Auto Apply 2.0 > Email.",
        "off": "WhatsApp updates are paused right now. Please use Nm7: " + LINK,
    },
    "hi": {
        "card": "{company} में {title}{where} · मेल {score}\nApprove (पुष्टि करने पर यह एक आवेदन भेजता है): {approve}\nSkip (कुछ नहीं भेजा जाता): {skip}\nहर लिंक एक बार, 48 घंटे तक चलता है।",
        "approved": "भेज दिया: {company} में {title} के लिए आपका आवेदन। यह आपके Nm7 ट्रैकर में है।",
        "queued": "मंज़ूर: {company} में {title} का आपका आवेदन कल सुबह सबसे पहले जाएगा (आज की सीमा पूरी हो गई)।",
        "skipped": "छोड़ दिया: {company} में {title}। कुछ नहीं भेजा गया।",
        "gone": "यह नौकरी अब आपका इंतज़ार नहीं कर रही।",
        "not_now": "अभी यह नहीं हो पाया: {why} फिर से कोशिश करने के लिए Nm7 खोलें: " + LINK + "?tab=approve",
        "none": "अभी कोई नौकरी आपकी मंज़ूरी का इंतज़ार नहीं कर रही।",
        "more": "Nm7 पर {n} और: " + LINK + "?tab=approve",
        "stopped": "हो गया: अब आपको Nm7 से WhatsApp अपडेट नहीं आएँगे। फिर से चालू करने के लिए: Nm7 > Auto Apply 2.0 > Email।",
        "off": "WhatsApp अपडेट अभी रुके हुए हैं। कृपया Nm7 इस्तेमाल करें: " + LINK,
    },
    "te": {
        "card": "{company}లో {title}{where} · మ్యాచ్ {score}\nApprove (మీరు నిర్ధారించాక ఈ ఒక్క అప్లికేషన్ పంపుతుంది): {approve}\nSkip (ఏదీ పంపం): {skip}\nప్రతి లింక్ ఒక్కసారి, 48 గంటల వరకు పనిచేస్తుంది.",
        "approved": "పంపాం: {company}లో {title} కోసం మీ అప్లికేషన్. ఇది మీ Nm7 ట్రాకర్‌లో ఉంది.",
        "queued": "ఆమోదించారు: {company}లో {title} కోసం మీ అప్లికేషన్ రేపు ఉదయం మొదట వెళ్తుంది (ఈరోజు పరిమితి అయిపోయింది).",
        "skipped": "వదిలేశాం: {company}లో {title}. ఏదీ పంపలేదు.",
        "gone": "ఈ ఉద్యోగం ఇప్పుడు మీ కోసం ఎదురుచూడటం లేదు.",
        "not_now": "ఇప్పుడు ఇది కాలేదు: {why} మళ్ళీ ప్రయత్నించడానికి Nm7 తెరవండి: " + LINK + "?tab=approve",
        "none": "ఇప్పుడు ఏ ఉద్యోగం మీ ఆమోదం కోసం ఎదురుచూడటం లేదు.",
        "more": "Nm7లో ఇంకా {n}: " + LINK + "?tab=approve",
        "stopped": "అయింది: ఇకపై Nm7 నుండి WhatsApp అప్‌డేట్‌లు రావు. మళ్ళీ ఆన్ చేయడానికి: Nm7 > Auto Apply 2.0 > Email.",
        "off": "WhatsApp అప్‌డేట్‌లు ఇప్పుడు ఆపివేయబడ్డాయి. దయచేసి Nm7 వాడండి: " + LINK,
    },
}
# the words for Approve / Skip (a job card now carries signed links, app/autoapply/approvelink.py, not reply buttons)
CARD_BUTTONS = {"en": ("Approve", "Skip"), "hi": ("मंज़ूर करें", "छोड़ें"), "te": ("ఆమోదించు", "వదిలేయి")}


def msg(lang: str, key: str, **kw: object) -> str:
    return fill((MSG.get(lang) or MSG["en"]).get(key) or MSG["en"][key], **kw)


def lang_of(lang: str | None) -> str:
    return lang if lang in LANGS else "en"


def template_text(name: str, lang: str, params: list[str]) -> str:
    """The template as the person sees it (kept in the message log; never the code of nm7_verify)."""
    body = TEMPLATES[name]["body"].get(lang) or TEMPLATES[name]["body"]["en"]
    for i, p in enumerate(params, 1):
        body = body.replace("{{" + str(i) + "}}", p)
    return body
