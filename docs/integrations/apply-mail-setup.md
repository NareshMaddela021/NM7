# Nm7 application address: mail setup (for Naresh)

The Nm7 application address (Integrations, card 1) is an address like `sai.x7k2@apply.nm7.si` that a job seeker
turns on at nm7.si/me/integrations and types on company job sites. Mails sent to it come to Nm7, are checked for spam,
labelled, shown on the Integrations page and in the Replies inbox, and forwarded to the person's own email.

## Which provider, and why

**Resend.** Resend can receive email for a domain: you add an MX record, Resend accepts the mail, stores it and calls
a webhook (`email.received`). Nm7 already uses exactly this for Auto Apply 2.0 replies on `apply.nm7.si`
(`POST /api/webhooks/resend`, signed with Svix, checked with `RESEND_INBOUND_SECRET`). The Nm7 application address
reuses the same domain, the same webhook and the same reply code. So there is **no new provider, no new key and no
new webhook**. If `apply.nm7.si` is already set up for Auto Apply 2.0 (see `docs/autoapply/apply-nm7-si-dns.md`),
you only need step 5 below (turning the switch on).

## 1. DNS record in Hostinger (only if apply.nm7.si does not receive mail yet)

In Resend: **Domains → apply.nm7.si → Receiving (Inbound) → Enable**. Resend then shows one MX record. Add it in
Hostinger: **hPanel → Domains → nm7.si → DNS / Nameservers → DNS records → Add record**.

| Type | Name (host) | Points to (value) | Priority | TTL |
|---|---|---|---|---|
| `MX` | `apply` | the inbound server Resend shows, copied exactly (for example `inbound-smtp.us-east-1.amazonaws.com`) | `10` (it must be the lowest number for `apply`; there should be no other MX on `apply`) | `3600` |

Notes:
- Hostinger adds `.nm7.si` to the name by itself, so type only `apply`.
- Resend makes the value per domain and region, so copy it from Resend. The example above only shows what it looks
  like.
- This record is only for `apply.nm7.si`. Do **not** change the MX records of `nm7.si` itself (info@nm7.si keeps
  working).
- Receiving needs only this MX record. The sending records for `apply.nm7.si` (SPF, DKIM, DMARC, in
  `docs/autoapply/apply-nm7-si-dns.md`) are for Auto Apply 2.0's email applications. The forwarded copies go to the
  person from Nm7's normal sending address, which already works today.

Back in Resend press **Verify**. Receiving works once the MX record shows **Verified** (minutes, up to a day).

## 2. Resend dashboard

1. **Webhooks → the endpoint `https://nm7-api.onrender.com/api/webhooks/resend`** (it exists if Auto Apply 2.0 mail
   is set up; else **Add endpoint** with that URL).
2. Events: **email.received** must be ticked (with email.bounced and email.complained for Auto Apply).
3. Copy the **signing secret** (`whsec_…`) if this is a new endpoint. Never paste it in chat or code.
4. Domains → apply.nm7.si: open tracking and click tracking **off**.

## 3. Environment variables on Render (API service)

| Variable | Value | Already set? |
|---|---|---|
| `RESEND_API_KEY` | the Resend API key (full access, or sending + receiving for apply.nm7.si) | yes, if email works today |
| `RESEND_INBOUND_SECRET` | the webhook's `whsec_…` signing secret | yes, if Auto Apply 2.0 email is on |
| `AUTOAPPLY_EMAIL_DOMAIN` | `apply.nm7.si` (the default: set only to change it) | not needed |

Without `RESEND_API_KEY` or `RESEND_INBOUND_SECRET` the address card says "Coming soon" for everyone, and the webhook
answers 404. Nothing breaks.

## 4. Test it (switch still OFF)

1. Admin → Settings → **Integrations**: leave "for everyone" unticked, put your own Nm7 account email under
   **Testers**, Save.
2. Sign in with that account, open nm7.si/me/integrations, tick the box on "Nm7 application address", press
   **Turn on**, press **Copy**.
3. From another mailbox (Gmail is fine) send a mail to that address. Within a minute it should show on the card under
   the address, labelled (for example "Conversation"), and arrive in your own inbox as "Mail from …".
4. Send one with the subject "Please verify your email" and a https link in the text: the card shows
   **Open this link to verify** with that link. Nm7 itself never opens it.
5. Press **Turn off**, then send another mail: it is refused, and nothing shows.

## 5. Turn it on for everyone

Admin → Settings → Integrations → tick **Nm7 application address for everyone** → Save (written to the audit log).

## Limits built in (change in `backend/app/integrations/address.py` if needed)

- 30 mails an hour and 150 a day per address; 3,000 a day for the whole site. More are refused, not stored.
- Refused, not stored: Resend/SES spam or virus verdict FAIL, DMARC fail, SPF and DKIM both failing, obvious spam
  phrases (lottery, "pay a registration fee to get the job", ...), more than 40 links, more than 10 attachments or
  10 MB of attachments, more than 200,000 characters of text.
- Attachments are never stored. Each mail's text is kept up to 20,000 characters.
- Mails are deleted after 180 days by the daily retention job (Admin → Skill checks → Vetting Trust → Retention lists
  "Mail to your Nm7 application address"), at once when the person turns the address off, and with the account.
