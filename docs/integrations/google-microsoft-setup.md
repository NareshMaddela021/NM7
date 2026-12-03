# Gmail, Outlook and calendars: what Naresh sets up (Integrations step E1)

This turns on four connections on nm7.si/me/integrations:

| Connection | What Nm7 asks for | What it is used for |
| --- | --- | --- |
| Gmail | `gmail.readonly` | Read job mail only (company job sites, hiring systems, companies the person applied to). Read-only. |
| Google Calendar | `calendar.events` | Add an interview event when the person taps "Add to calendar". |
| Outlook mail | `Mail.Read`, `offline_access` | The same as Gmail. Read-only. |
| Outlook calendar | `Calendars.ReadWrite`, `offline_access` | The same as Google Calendar. |

All four also ask for `openid email`, only to show which account is connected.

Nothing changes for anyone until you do both of these:

1. Put the keys below on Render (without them the cards say "Coming soon" even when the switch is on).
2. Turn the switch on in Admin -> Settings -> Integrations ("Gmail and Google Calendar for everyone", "Outlook mail and
   calendar for everyone"). Each provider has its own switch, both OFF by default. While a switch is off, only the
   emails in "Testers while it is off" see that card. Test with your own account as a tester first.

## Plain warning first: Gmail needs Google's security assessment (CASA)

`gmail.readonly` is a **restricted** scope. Before more than 100 people outside your own Google Workspace can connect
Gmail, Google requires:

- **OAuth app verification** (brand, privacy policy, a demo video of the flow, why each scope is needed). Usually 1 to 4
  weeks, with back-and-forth emails.
- **A CASA security assessment** (Cloud Application Security Assessment) by a Google-approved assessor, **every year**.
  - Tier 2 (the usual for a small app): roughly **USD 500 to 1,500** a year with a low-cost lab (for example TAC
    Security, which Google lists), more with larger labs. It takes about **2 to 6 weeks**, longer if the scan finds
    issues to fix.
  - Google may ask for Tier 3 (a fuller audit, several thousand USD) for some apps.
  - Prices and tiers change; check the current list at https://appdefensealliance.dev/casa before paying.
- Until verification is done, Gmail works only for **test users** you add on the OAuth consent screen (up to 100), and
  those users see an "unverified app" warning. Their refresh tokens also expire after 7 days while the app is in
  "Testing" mode, so they would need to reconnect weekly.

`calendar.events` is a **sensitive** (not restricted) scope: it needs app verification but **no CASA**. If you want to
launch something sooner, you can turn on Microsoft first, or verify the Google app with only `calendar.events` and add
`gmail.readonly` after CASA (that is a code change in `SCOPES` in `backend/app/integrations/oauth.py`; ask for it).

Microsoft has no equivalent of CASA. Publisher verification (below) is free and takes days, not weeks.

## Part 1: Google Cloud

1. Go to https://console.cloud.google.com and create a project, for example `nm7-integrations` (you can also reuse the
   project that has the "Continue with Google" sign-in client).
2. APIs & Services -> Library: enable **Gmail API** and **Google Calendar API**.
3. APIs & Services -> OAuth consent screen (Google Auth Platform -> Branding / Audience / Data access):
   - User type: **External**.
   - App name: `Nm7`. Support email: `info@nm7.si`. Logo: the Nm7 logo.
   - App domain: home page `https://nm7.si`, privacy policy `https://nm7.si/privacy`, terms `https://nm7.si/terms`.
   - Authorized domains: `nm7.si` and the domain of the API (`onrender.com` today, or `nm7.si` once the API is on
     `api.nm7.si`).
   - Developer contact: `info@nm7.si`.
   - Data access (scopes): add `openid`, `.../auth/userinfo.email`, `https://www.googleapis.com/auth/gmail.readonly`,
     `https://www.googleapis.com/auth/calendar.events`.
   - Scope justifications (paste these):
     - gmail.readonly: "Nm7 is a job-search assistant. With the user's consent it reads new mail read-only, keeps only
       mails from company job sites, hiring systems and companies the user applied to, and uses them to update the
       user's own application tracker and show interview invitations. All other mail is skipped and not stored. Nm7
       never sends, deletes or changes mail."
     - calendar.events: "When the user taps Add to calendar on an interview, Nm7 creates one event in the user's
       calendar with the time, company, a preparation link and reminders. Nm7 does not read or change other events."
   - Audience: while testing, add your own Gmail and any testers as **Test users**.
4. APIs & Services -> Credentials -> Create credentials -> **OAuth client ID**:
   - Application type: **Web application**. Name: `Nm7 integrations`.
   - Authorized redirect URIs (exactly, no trailing slash):
     - `https://nm7-api.onrender.com/api/public/integrations/oauth/google/callback`
     - and, if the API gets its own domain later, also `https://api.nm7.si/api/public/integrations/oauth/google/callback`
   - The redirect URI is always `API_PUBLIC_URL` + `/api/public/integrations/oauth/google/callback`. `API_PUBLIC_URL`
     on Render must match the one you register.
   - Copy the **Client ID** and **Client secret**.
5. When you are ready for everyone: OAuth consent screen -> **Publish app** -> submit for verification. Google will ask
   for a YouTube (unlisted) demo video showing: signing in to nm7.si, Integrations, ticking the consent box, Google's
   consent page with the scopes, the job mails and the tracker card moving, "Add to calendar", and Disconnect. Then
   Google emails you about the CASA assessment for gmail.readonly.
6. The privacy policy at nm7.si/privacy already has the section Google checks for ("Gmail, Outlook and your calendar
   (Integrations)"), including the Limited Use sentence: "Nm7's use and transfer of information received from Google
   APIs follows the Google API Services User Data Policy, including the Limited Use requirements."

## Part 2: Microsoft Entra (Azure)

1. Go to https://entra.microsoft.com -> Identity -> Applications -> **App registrations** -> New registration.
   - Name: `Nm7`.
   - Supported account types: **Accounts in any organizational directory and personal Microsoft accounts** (so
     outlook.com / hotmail.com and work accounts both work).
   - Redirect URI: platform **Web**, `https://nm7-api.onrender.com/api/public/integrations/oauth/microsoft/callback`
     (add `https://api.nm7.si/...` too if the API moves).
2. Certificates & secrets -> New client secret. Expiry: 24 months (put a reminder in your calendar to renew it). Copy
   the secret **Value** (shown once).
3. API permissions -> Add a permission -> Microsoft Graph -> **Delegated**: `Mail.Read`, `Calendars.ReadWrite`,
   `offline_access`, `openid`, `email`. Do not click "Grant admin consent" (each person consents for themselves).
4. Branding & properties: name `Nm7`, logo, home page `https://nm7.si`, terms `https://nm7.si/terms`, privacy
   `https://nm7.si/privacy`.
5. **Publisher verification** (removes the "unverified" warning and lets work accounts consent): you need a Microsoft
   AI Cloud Partner Program (formerly MPN) account for AsuraaX AI Private Limited (free), with a verified domain email
   (`info@nm7.si`). Then App registration -> Branding & properties -> "Add MPN ID to verify publisher". Usually a few
   days. Without it, personal accounts still work but see an "unverified" warning, and many companies block unverified
   apps for work accounts.
6. Copy the **Application (client) ID** from Overview.
7. Note: Microsoft has no endpoint for an app to cancel its own access. When someone disconnects, Nm7 deletes the
   tokens and shows them the link to remove Nm7 from their account (https://account.live.com/consent/Manage for
   personal accounts; https://myapps.microsoft.com for work accounts).

## Part 3: Render (the API service)

Add these environment variables (Environment -> Add Environment Variable), then deploy:

| Name | Value |
| --- | --- |
| `INT_GOOGLE_CLIENT_ID` | The Google OAuth client ID (ends with `.apps.googleusercontent.com`) |
| `INT_GOOGLE_CLIENT_SECRET` | The Google client secret |
| `INT_MICROSOFT_CLIENT_ID` | The Entra Application (client) ID |
| `INT_MICROSOFT_CLIENT_SECRET` | The Entra client secret **Value** |
| `INT_MICROSOFT_TENANT` | `common` (leave it as the default unless you only want one company's accounts) |
| `API_PUBLIC_URL` | Already set? It must be exactly the API origin you registered, e.g. `https://nm7-api.onrender.com` |
| `ENCRYPTION_KEY` | Already set? Tokens are encrypted with it (falls back to `SECRET_KEY`). Never change it once people have connected: their tokens could no longer be read and they would have to reconnect. |

Never paste these into chat, code or GitHub.

## Part 4: check it on nm7.si

1. Admin -> Settings -> Integrations: add your own email under "Testers while it is off", save.
2. nm7.si/me/integrations: the "Gmail and Google Calendar" card shows Connect buttons with the consent text.
3. Tick, Connect Gmail, approve on Google, you come back to the page with "Connected".
4. Tap "Sync now". The card shows "N job mails kept, M other mails skipped". Only job mails appear; check that nothing
   personal shows anywhere.
5. Apply to a job outside Nm7 (or add one in My applications with the company name), then wait for its "application
   received" mail: the tracker card moves (Control centre -> settings "Update my application tracker" must be on; it
   turns on by default with the first mailbox).
6. Connect Google Calendar. An interview mail shows under "Interviews from your mail"; tap "Add to Google Calendar" and
   check the event (time, prep link, reminders).
7. Control centre: download the activity log (CSV and JSON), tap Disconnect, then check https://myaccount.google.com/
   permissions: Nm7 should no longer be listed.
8. Try "Delete all integration data" with a test account.

## How it works (for reference)

- Code: `backend/app/integrations/oauth.py` (OAuth, PKCE, the read-only allowed list), `connect.py` (connections,
  consent purposes, retention, delete all), `mailbox.py` (job-sender rules, reading), `appsync.py` (tracker cards),
  `calendar.py` (events), `control.py` (API). Frontend: `frontend/src/pages/me/IntegrationsConnect.jsx`.
- Mail is synced when the person taps "Sync now" and by the automation pass every 3 hours (20 mailboxes a pass).
- Job mails are deleted after 180 days (Admin can shorten it in the retention settings), on disconnect, on "Delete
  all" and when the account is deleted. The activity log is kept 1 year.
- The job-sender list (known hiring systems and job sites) is `ATS_DOMAINS` / `BOARD_DOMAINS` in `mailbox.py`. Mail
  from a recruiter's personal Gmail / Outlook address is skipped on purpose (we can't tell it is job mail).
