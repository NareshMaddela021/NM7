# Nm7 Apply helper 1.2.0: Chrome Web Store update pack

Everything for submitting version **1.2.0** as an update to the existing listing. Nothing here is published by the
PR: Naresh uploads it. The 1.1 pack ([`../store-listing.md`](../store-listing.md)) stays valid for everything not
listed here (category, icons, distribution, test instructions).

Checked against the code on 30 Nov 2026: `extension/manifest.json` version **1.2.0**. The manifest differs from 1.1.0
only in the version number: the same required permissions (`activeTab`, `scripting`, `storage`), the same host
permission (`https://nm7-api.onrender.com/*`), the same optional `https://*/*`, no content scripts. So Chrome does not
disable anyone's helper on update, and the permission justifications do not change. The saved password is fetched
through the same Nm7 API the helper already talks to, with the same pairing token.

## What is new in 1.2

On the sign-up or sign-in page of a company's hiring system (Workday, Greenhouse, Lever, Ashby, SuccessFactors, iCIMS,
Taleo), the person taps **Fill email and password**. The helper types their Nm7 application address and their saved
password for company job sites (made on nm7.si, Integrations, Saved password), then stops. It never presses Sign in,
Create account or any other button, never ticks a box, never types a code, never solves a robot check and never moves
to another page. The password comes from Nm7 only while the person unlocked it on nm7.si in the last 5 minutes, is
held in memory for that one fill and never stored by the extension. The site's name (host only) is sent to Nm7 for the
person's "Sites where you used it" list.

## The zip

Built with the 1.1 command (no build step; `manifest.json` at the top of the zip):

```sh
cd extension
zip -r ../docs/extension/1.2/nm7-apply-helper-1.2.0.zip . -x '.*'
```

The zip is committed at [`nm7-apply-helper-1.2.0.zip`](nm7-apply-helper-1.2.0.zip). If anything in `extension/`
changes before you upload, delete it and run the command again. Check:
`unzip -p docs/extension/1.2/nm7-apply-helper-1.2.0.zip manifest.json | grep version` says 1.2.0.

## Store listing tab

**Summary** (unchanged, 117 characters, the same as the manifest)

```
Fills a company's job application form from your Nm7 apply kit, step by step. You check it and press Submit yourself.
```

**Description** (paste; the 1.1 text with the new part and the changed "You stay in control" line)

```
Applying on a company's own careers page means typing the same details again and again. The Nm7 Apply helper fills them in for you from your Nm7 apply kit: your name, email, phone, city, links, work and education, notice period, a cover note and ready answers. It attaches your tailored resume PDF where the page allows it.

It knows the forms of the common hiring systems companies use in India: drop-down lists, radio buttons, dates, type-to-search lists like city and college, and repeating work and education sections. On a form with several pages it remembers your job for that tab: press the page's Next yourself, then tap Fill this step.

Colours show what happened: green is filled, yellow please check, red is left for you. A small bar on the page counts them ("9 filled, 2 to check, 1 for you"); tap it to jump to the next one. Undo puts the page back as it was.

Smart answers: for a question your kit doesn't answer, tap Draft answers. Nm7 drafts one from your own profile only, never for personal questions. You use, edit or discard each draft yourself.

New in 1.2: company sign-up pages. Many companies ask you to make an account before you apply. If you made a saved password for company job sites on Nm7, unlock it there, then tap Fill email and password: the helper types your Nm7 application address and that password, and stops. You press Create account yourself. It is not your Naukri, LinkedIn or email password, and the helper keeps it only for that one fill.

You stay in control:
- It fills a page only when you open the helper and tap Fill.
- It never presses Submit, Next, Sign in, Create account or any other button. You check everything and press it yourself.
- It never signs in or creates accounts for you, and it never asks for your passwords for other sites.
- It never types a one-time code, never ticks a box for you and never touches "I'm not a robot" checks.
- It leaves personal questions (like gender or date of birth) for you.
- It does nothing on job boards.

After you press Submit, tap "Mark as applied on Nm7" and your Nm7 tracker moves the job to Applied.

Your privacy:
- It works only on the page you are on, when you tap Fill. It never reads your other tabs or your browsing history.
- If a form is inside a box from another site, Chrome asks you first, for that one site only.
- It keeps only a sign-in token and small settings on your device. Your saved password is never stored by the helper.
- It talks only to Nm7. No analytics, no ads, no code from the internet. With each fill it sends only counts (how many fields it filled), and after filling a sign-up page the site's name.
- "Help improve the helper" is off unless you switch it on: it then sends only the labels of fields it couldn't fill, never what you typed.
- "Sign this browser out" removes the token.

You need an Nm7 account with Auto Apply 2.0. Connect the helper with a short code from nm7.si: no password.

Works in Chrome on a computer. On Android it works only in browsers that allow extensions; the normal Chrome app on phones doesn't allow extensions.

Privacy policy: https://nm7.si/privacy#extension
Help: info@nm7.si
```

### Screenshots (1280 x 800 PNG, in this folder)

Made with `node scripts/extension-screenshots.mjs` from `frontend/` (Playwright's Chromium; set `CHROMIUM_PATH` to an
installed Chromium if Playwright's own download is missing). They draw the real popup and welcome page of 1.2.0 with
made-up data: a made-up company ("Acme Demo Careers") and a made-up person.

1. [`1-account-page.png`](1-account-page.png): a company's Create account page with the helper open and
   "Fill email and password".
2. [`2-filled.png`](2-filled.png): after the tap: the address and the password typed in, the terms box not ticked,
   Create Account not pressed, the helper's "press the site's own button yourself".
3. [`3-locked.png`](3-locked.png): the password is still locked on Nm7: what to do.
4. [`4-pairing.png`](4-pairing.png): connecting the helper with a code.
5. [`5-welcome.png`](5-welcome.png): the first-run guide, with the new step.

Upload them after the 1.1 screenshots of filling a form (or instead of 4, which 1.1 already has).

## Privacy practices tab (what changes)

**Single purpose** (paste; one clause added)

```
Fill a job application form, or a company's account sign-up form, on a company's website with the user's own details from Nm7 (their apply kit, their Nm7 application address and their saved password for company job sites), only when the user taps Fill, and let the user mark that job as applied on Nm7.
```

**Permission justifications:** unchanged from 1.1 (the manifest's permissions did not change). Optionally add to the
`activeTab` line: "...and, on a company's account sign-up or sign-in page, type the user's Nm7 application address and
saved password into its email and password boxes."

**Data usage**

| Data type | Tick? | What and why (changed rows only) |
| --- | --- | --- |
| Authentication information | Yes | The Nm7 pairing token (expires after 30 days), kept in `chrome.storage.local`. New in 1.2: the user's saved password for company job sites (made on Nm7 for that purpose, not their email or job-board password) passes through the helper only when the user taps Fill email and password, only while they unlocked it on Nm7; it is held in memory for that one fill, typed into the page's password box and never stored. |
| Website content | Yes | As in 1.1, plus: the host name of the hiring-system page where the saved password was filled (for the user's own "Sites where you used it" list on Nm7). |

The three certifications and the privacy policy URL are unchanged. The privacy policy section (nm7.si/privacy#extension)
describes the saved password fill (this PR) and must be live before you submit.

## For Naresh to check before submitting

- The Integrations switch "Saved password for company job sites" can stay OFF while the store reviews 1.2: the popup
  shows Fill email and password only for people who have a saved password, so the reviewer sees 1.1's flow unless the
  review account is a tester with a saved password (add `chrome-review@nm7.si` to the Integrations testers and make one
  for it if Google asks to see the feature).
- People who paired with 1.1 need to sign the browser out and connect again for the new button to work (their token
  has no permission for the saved password). The helper tells them so.
