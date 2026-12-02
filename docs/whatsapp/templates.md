# WhatsApp updates: templates to submit to Meta

Drafts for WhatsApp Manager (Meta Business Suite > WhatsApp Manager > Message templates > Create template), for the
job seeker channel "WhatsApp updates" (backend/app/autoapply/wa.py). The texts here are the same as
backend/app/autoapply/wa_texts.py (a test checks that every body below matches the code exactly).

How to use this page:

- Create each template once per language with the **name**, **category** and **language** shown. Paste the body as
  it is; Meta turns `{{1}}`, `{{2}}` ... into variables and asks for a sample value for each (use the samples below).
- Add the buttons as **Quick reply** buttons in the order shown (the app sends a payload for each, in that order).
- Footer (optional, same for every utility template): the line under "Footer".
- Hindi and Telugu are drafts: have a native speaker check them before submitting.
- Keep Admin > Auto Apply > WhatsApp updates **OFF** until every template shows **Approved** in WhatsApp Manager.
  The switch is the only thing that turns sending on.
- Every utility template is about the person's own Auto Apply 2.0 jobs, which they asked for (opt-in with a code
  and the consent "WhatsApp updates"). No offers, no promotions, nothing about payments.

Webhook: the app already has one (the calling agent's): `/api/public/trust/agent/whatsapp`, signed with
`X-Hub-Signature-256` (the app secret). Taps on these templates' buttons arrive there.

Footer:

- English (en): Nm7 · Reply STOP to stop these updates
- Hindi (hi): Nm7 · ये अपडेट बंद करने के लिए STOP लिखें
- Telugu (te): Nm7 · ఈ అప్‌డేట్‌లు ఆపడానికి STOP పంపండి

## nm7_verify

- Category: **AUTHENTICATION**
- Languages: English (en), Hindi (hi), Telugu (te)
- Note: Meta's own authentication text; the button is a copy-code button (the code is its parameter). Expires in 10 minutes.

| Variable | Meaning | Sample value |
| --- | --- | --- |
| `{{1}}` | code | 482913 |

**English (en)**

```
{{1}} is your verification code. For your security, do not share this code.
```

Buttons: `Copy code`

**Hindi (hi)**

```
{{1}} आपका सत्यापन कोड है। अपनी सुरक्षा के लिए यह कोड किसी को न बताएँ।
```

Buttons: `कोड कॉपी करें`

**Telugu (te)**

```
{{1}} మీ ధృవీకరణ కోడ్. మీ భద్రత కోసం ఈ కోడ్‌ను ఎవరికీ చెప్పకండి.
```

Buttons: `కోడ్ కాపీ చేయండి`

## nm7_jobs_today

- Category: **UTILITY**
- Languages: English (en), Hindi (hi), Telugu (te)

| Variable | Meaning | Sample value |
| --- | --- | --- |
| `{{1}}` | first name | Asha |
| `{{2}}` | number of jobs | 3 |
| `{{3}}` | top job title | Junior Data Analyst |
| `{{4}}` | its company | Acme Labs |

**English (en)**

```
Hi {{1}}, {{2}} new jobs fit your Auto Apply rules on Nm7 today. The best match: {{3}} at {{4}}. Tap Show jobs to approve or skip each one here. Nothing is sent until you approve it.
```

Buttons: `Show jobs`, `Stop`

**Hindi (hi)**

```
नमस्ते {{1}}, आज Nm7 पर {{2}} नई नौकरियाँ आपके Auto Apply नियमों से मेल खाती हैं। सबसे अच्छा मेल: {{4}} में {{3}}। हर एक को यहीं मंज़ूर करने या छोड़ने के लिए Show jobs दबाएँ। आपकी मंज़ूरी के बिना कुछ नहीं भेजा जाता।
```

Buttons: `Show jobs`, `Stop`

**Telugu (te)**

```
నమస్తే {{1}}, ఈరోజు Nm7లో {{2}} కొత్త ఉద్యోగాలు మీ Auto Apply నియమాలకు సరిపోతున్నాయి. అత్యుత్తమ మ్యాచ్: {{4}}లో {{3}}. ఒక్కొక్కటి ఇక్కడే ఆమోదించడానికి లేదా వదిలేయడానికి Show jobs నొక్కండి. మీరు ఆమోదించే వరకు ఏదీ పంపం.
```

Buttons: `Show jobs`, `Stop`

Button payloads (set by the app when sending, in order): `nm7u:show`, `nm7u:stop`

## nm7_question

- Category: **UTILITY**
- Languages: English (en), Hindi (hi), Telugu (te)

| Variable | Meaning | Sample value |
| --- | --- | --- |
| `{{1}}` | first name | Asha |
| `{{2}}` | job title | Junior Data Analyst |
| `{{3}}` | company | Acme Labs |

**English (en)**

```
Hi {{1}}, one question needs you before Nm7 can apply for {{2}} at {{3}}. Answer it once on Nm7 and it is saved for next time: nm7.si/me/auto-apply/v2?tab=waiting
```

Buttons: `Stop`

**Hindi (hi)**

```
नमस्ते {{1}}, {{3}} में {{2}} के लिए आवेदन से पहले एक सवाल का जवाब आपसे चाहिए। Nm7 पर एक बार जवाब दें, अगली बार के लिए सहेज लिया जाएगा: nm7.si/me/auto-apply/v2?tab=waiting
```

Buttons: `Stop`

**Telugu (te)**

```
నమస్తే {{1}}, {{3}}లో {{2}}కి అప్లై చేసే ముందు ఒక ప్రశ్నకు మీ సమాధానం కావాలి. Nm7లో ఒక్కసారి సమాధానం ఇవ్వండి, తర్వాతి సారి కోసం సేవ్ అవుతుంది: nm7.si/me/auto-apply/v2?tab=waiting
```

Buttons: `Stop`

Button payloads (set by the app when sending, in order): `nm7u:stop`

## nm7_reply

- Category: **UTILITY**
- Languages: English (en), Hindi (hi), Telugu (te)

| Variable | Meaning | Sample value |
| --- | --- | --- |
| `{{1}}` | first name | Asha |
| `{{2}}` | company | Acme Labs |
| `{{3}}` | job title | Junior Data Analyst |

**English (en)**

```
Hi {{1}}, {{2}} replied about your application for {{3}}. Read it in your Nm7 replies: nm7.si/me/auto-apply/v2?tab=replies
```

Buttons: `Stop`

**Hindi (hi)**

```
नमस्ते {{1}}, {{2}} ने {{3}} के आपके आवेदन पर जवाब दिया है। इसे Nm7 के जवाबों में पढ़ें: nm7.si/me/auto-apply/v2?tab=replies
```

Buttons: `Stop`

**Telugu (te)**

```
నమస్తే {{1}}, {{3}} కోసం మీ అప్లికేషన్‌పై {{2}} సమాధానం ఇచ్చింది. Nm7 రిప్లైస్‌లో చదవండి: nm7.si/me/auto-apply/v2?tab=replies
```

Buttons: `Stop`

Button payloads (set by the app when sending, in order): `nm7u:stop`

## nm7_week

- Category: **UTILITY**
- Languages: English (en), Hindi (hi), Telugu (te)

| Variable | Meaning | Sample value |
| --- | --- | --- |
| `{{1}}` | first name | Asha |
| `{{2}}` | applications sent | 6 |
| `{{3}}` | replies | 2 |
| `{{4}}` | interviews | 1 |
| `{{5}}` | jobs waiting for approval | 4 |

**English (en)**

```
Hi {{1}}, your Auto Apply week on Nm7: {{2}} applications sent, {{3}} replies, {{4}} interviews. {{5}} jobs are waiting for your approval. See your week: nm7.si/me/auto-apply/v2?tab=week
```

Buttons: `Stop`

**Hindi (hi)**

```
नमस्ते {{1}}, Nm7 पर आपका Auto Apply हफ़्ता: {{2}} आवेदन भेजे, {{3}} जवाब, {{4}} इंटरव्यू। {{5}} नौकरियाँ आपकी मंज़ूरी का इंतज़ार कर रही हैं। अपना हफ़्ता देखें: nm7.si/me/auto-apply/v2?tab=week
```

Buttons: `Stop`

**Telugu (te)**

```
నమస్తే {{1}}, Nm7లో మీ Auto Apply వారం: {{2}} అప్లికేషన్లు పంపాం, {{3}} రిప్లైలు, {{4}} ఇంటర్వ్యూలు. {{5}} ఉద్యోగాలు మీ ఆమోదం కోసం ఎదురుచూస్తున్నాయి. మీ వారం చూడండి: nm7.si/me/auto-apply/v2?tab=week
```

Buttons: `Stop`

Button payloads (set by the app when sending, in order): `nm7u:stop`

## Messages inside the 24-hour window (no template needed)

After the person taps Show jobs, the app answers with ordinary text messages: one per job (up to 5) with two links,
Approve and Skip. Each is a one-tap signed link (app/autoapply/approvelink.py, the same links as the emails): for that
one person, that one item and that one action, good for 48 hours and only once. Opening it shows the job and what will
be sent; nothing happens until the person taps Confirm on that page (so WhatsApp's link preview never acts). Confirm
goes through the same code as the buttons on Nm7. The message log keeps the card without the links. An Approve or
Skip reply button on an older card (payloads `nm7u:a:<item>` / `nm7u:s:<item>`) acts on nothing: it only sends that
job's card again with fresh links. These need no approval from Meta, only an open window.
