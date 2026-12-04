# Admin → Daily report

`/admin/daily-report` is the first item in the Admin side menu. It shows the whole business on one page and updates
every day. You need the **dashboard** permission to see it (Owner, Operations, Finance). It shows private business data.

- **One request** loads the whole page: `GET /api/admin/daily-report`.
- **Refresh now** (`POST /api/admin/daily-report/refresh`) recomputes today's numbers, yesterday's numbers and any
  missing days on the server, then sends back the same report. It is a "heavy job" (`app/core/heavy.py`): only one
  runs at a time. If another big job is running, the button answers "Another big job is running…" (429).
- **Every day at 6:30 AM IST** the automation pass takes the snapshot (`daily_if_due` in `app/admin/daily_report.py`).
  A marker in `settings` (`_id: "daily_report"`) makes sure it runs only once a day. If another heavy job is running,
  it waits for the next pass, about 10 minutes later.
- If nobody has opened the page or pressed Refresh today, the first visit computes today's snapshot live.

## Where the numbers are stored

`daily_reports` has one document per IST day (`_id: "YYYY-MM-DD"`). Each document has:

- `m`: the day's numbers, one key for each metric below;
- `collector`: the collector details (reasons, cities, experience bands, link check);
- `vetting`, `payments`, `ai`, `github`: the state at the time of the snapshot.

Each snapshot also does two more things:

- It **finalises yesterday** (`final: true`), so yesterday shows the whole day and not only the part up to 6:30 AM.
- It **backfills** any of the last 30 days that have no document yet (`backfilled: true`). A backfilled day only has
  numbers that can be counted from dates stored on the records (`created_at`, `paid_at`, …). "State" numbers, such as
  live jobs, the review queue or people per level, describe one moment, so they stay empty (—) on backfilled days.

Every metric has three parts:

- **today's value**;
- the **change vs yesterday**: ▲ / ▼, coloured green when the change is good. For numbers where lower is better
  (review queue, rejected, errors, fraud flags, refunds) a rise is red;
- a **30-day sparkline**. Its screen-reader label describes the trend in words, for example "rising from 2 to 9".

**Demo records are never counted.** The report skips anything with `demo: true`, and students who joined demo
colleges.

## Top of the page

- **Today in plain words**: five lines written by code from the numbers (no AI). They cover the collector, sign-ups,
  applications and orders (or "Payments coming soon"), the vetting engine with the ON/OFF switch, and health.
  Under them one more line: **"Shares yesterday: 12 (WhatsApp 7, Copy link 3, …)"** — taps on the Share button (job
  links, the resume link, Refer a friend) per channel, from `share_events` (a per-day counter per channel: no user id,
  no IP address, no link; `app/jobs/share.py`). The 8:00 email has "Shares: N" for the day.
- **Needs attention** (`attention()`):
  - No collector run arrived by 7:00 AM IST, or today's run failed (urgent).
  - The review queue has more than 20 jobs.
  - The database didn't answer (urgent), or took more than 1,000 ms (slow).
  - Fraud flags are open.
  - Razorpay keys are missing.
  - The site-wide AI allowance is used up.
  - The vetting switch being OFF is **not** an issue. It is shown as information only.

## a) Job collector

**Did today's run arrive?** The time it arrived and OK / Failed. The answer comes from the collector's run reports.
Before those arrive, the first upload logged today in the audit log (`job.collector`) counts as the run.

### Run reports

The collector sends `POST /api/jobs/collector/run-report` with the same authorization as `POST /api/jobs/collector`:

- `Authorization: Bearer <JOB_INGEST_KEY>`;
- a wrong or missing key gets 401;
- if the server key isn't set, the endpoint answers 503.

The body:

```json
{"runId": "2026-11-17-post", "kind": "post", "startedAt": "2026-11-17T00:40:00Z", "finishedAt": "2026-11-17T01:05:00Z",
 "ok": true, "error": "", "counts": {"sent": 50, "created": 20, "updated": 10, "review": 12, "rejected": 8, "closed": 0,
 "checked": 0, "dead": 0}, "reviewReasons": {"no_page_text": 9}, "rejectedReasons": {"job_board_or_form": 8},
 "source": "github-actions"}
```

- Use `kind: "links"` for the daily link check, with `checked`, `dead` and `closed` in `counts`.
- Reports are stored in `collector_runs` with `_id = runId`. Sending the same runId again replaces that report, so
  there is always one document per run.
- Limits: at most 50 reasons per map; a reason is up to 80 characters, with no `.` or `$`; `error` is up to
  500 characters.

### What the numbers mean

When a day has run reports, the numbers are the sums of that day's `post` runs. "Closed" also includes the jobs the
`links` runs closed.

Days without run reports use nm7.si's own records:

| Number | What it means | Where it comes from without run reports |
| --- | --- | --- |
| Jobs sent | Every job in the collector's uploads that day | The audit log `job.collector` entries, summed: created + updated + skipped + review + closed + rejected |
| New jobs created | New collector jobs | Jobs with `source: "collector"` and `created_at` on that day |
| Jobs updated | Collector jobs created earlier and changed that day | `updated_at` on that day, `created_at` before it, not closed. Approximate: only a job's latest change counts |
| Sent to review | New collector jobs waiting for review, with reasons | `created_at` on that day and `status: "review"`, grouped by `review.reasons` |
| Rejected | Jobs refused outright (never stored), with reasons | The audit log `rejected` and `rejectedBy` |
| Closed (link check) | Collector jobs closed that day | `status: "closed"` with `updated_at` on that day. The link check's own count is in the audit log `job.collector_close` |
| Live jobs on nm7.si | All jobs anyone can see (state) | The `live_filter()` of the job board |
| Review queue | Collector jobs waiting in Admin → Jobs → Collector review (state). The tile links there | `source: "collector"` and `status: "review"` |
| New jobs by city / by experience | Top 10 cities and the experience bands of the day's new collector jobs | `locations`, `experience` |
| Fresher and 0–2 year jobs added, by source | Per source (the company name the collector sent) and IST day, the last 7 days: the collector's new jobs with band Internship / Fresher / 0–1 / 1–3, or whose years asked start at 2 or less (demo left out); 60 busiest sources shown. Computed when the page loads (`freshBySource`), not stored | `company.name`, `experience`, `experience_min`, `created_at` |

## b) Site health

- **API**: "Up" when the page loaded. The database ping is timed live on every page load. Each snapshot also stores
  it (`apiMs`), which gives the sparkline.
- **Last deploy**: the commit of the running server, from `RENDER_GIT_COMMIT` or `GIT_COMMIT` (the same value as
  `/version`), and when this server process started. Vercel deploys are not shown.
- **Nightly and smoke-live tests**: the latest `e2e.yml` (the nightly run) and `smoke-live.yml` results from GitHub
  Actions. These only show when the optional `GITHUB_STATUS_TOKEN` (a read-only token) is set on the server. It is
  fetched during the snapshot. Without the token the tile says **Not connected**.
- **Server errors**: unexpected 500s that day (`ops_daily` `errors:<day>`, the same counter as the Dashboard's Today
  card).
- **AI calls used today**: every AI call on the site that day (`ai_usage` `<day>|all`). The daily allowance is 2,000.
- **Collector AI summaries**: summaries the collector wrote (`ai_usage` `<day>|collector`). Its own allowance is set in
  Admin → Settings.

## c) Users and business

| Number | Meaning |
| --- | --- |
| New sign-ups | Job seekers + companies + colleges |
| Job seekers | New customer accounts (`users`, `role: "customer"`) |
| Students joined colleges | New college memberships (`memberships.joined_at`). A student also has a customer account |
| Companies / Colleges | New `companies` / `organizations` |
| Active users | People (not admins) whose signed-in session was used that day (`sessions.last_seen_at`, refreshed at most hourly). For past days this is the highest of the snapshot's own count and a recount, because sessions move on |
| Applications | Job applications (`applications` with a `job_id`) |
| Auto Apply runs | People Auto Apply ran for that day (`auto_runs`). The note gives the applications Auto Apply sent |
| Jobs posted by companies | Jobs with `source: "company"` |
| Interviews booked | Interview slots booked that day (`hire_slots.booked_at`) |
| Paid orders | Orders with `paid_at` that day |
| Revenue | Captured payments that day (`payments.amount`, in paise; shown in ₹) |
| Refunds | Processed refunds that day, and how much was refunded |

When the Razorpay keys are missing (`razorpay_ready()` is false), "Paid orders" and "Revenue" are replaced by
**Payments coming soon**.

## d) Vetting engine

- **Skill checks started / passed / pass rate**: V2 skill checks (`skill_attempts`, `v: 2`).
  - Started: `started_at` that day.
  - Passed: submitted that day with a score of 70 or more.
  - Pass rate: passed ÷ submitted that day.
- **⚡ Ready now, people per level L0–L4, visible**: the same numbers as Admin → Skill checks → Overview
  (`/api/admin/vetting/overview`). These are state numbers.
- **AI interviews** (`vetting_interviews.started_at`) and **L4 checks requested** (`vetting_l4.requested_at`).
- **Appeals open / Fraud flags open**: open items in `vetting_queue`.
- **Success measures**: the same 7 measures and targets as the Vetting overview. Each shows **Met**, **Not met** or
  **No data yet**.
- **Vetting switch**: ON when the new skill checks are public (Admin → Skill checks → Launch). This is information
  only, never an issue.

## e) Auto Apply

Auto Apply 2.0 (phase A7, `app/autoapply/stats.py`). Only today's snapshot has it (it is a state section: backfilled
days leave it out). Counted with aggregations, never by loading collections; demo records are never counted. The same
numbers, counted at the moment, are on Admin → Auto Apply.

- **Per channel** (Nm7, Email, Partner, Company form, One tap), last 7 days:
  - **Sent**: 2.0 applications made (`applications`, `v2: true`, by `created_at`; the channel is the tracker row's).
    Email also counts the `auto_mail` first emails.
  - **Delivered**: Nm7 and One tap = sent. Email = sent − bounced. Partner = delivered to the hiring system. Company
    form = sent through the form.
  - **Failed**: Email = bounced. Partner = kept on Nm7 after the hiring system refused it. Company form = Nm7 tried
    the form and it didn't go through (the job went to one tap).
  - **Reply rate / interview rate**: replied (an email reply, or moved to shortlisted / interview / offer) and
    interviews (interview or offer, or an email reply read as an interview invite) ÷ sent.
- **Success measures**, each **Met**, **Not met** or **No data yet**:
  - Reply / interview rate, last 30 days: at least 10%.
  - Applications per active seeker (2.0 on, not paused, not demo), last 7 days: 10 to 25 a week.
  - Waiting questions answered within 24 hours (asked 1–30 days ago): at least 70%.
  - Email bounce rate, last 30 days: below 2%.
  - Email complaints, last 30 days: below 0.1%.
  - Company opt-outs and spam complaints, last 30 days: about 0 (met only at 0).
  - One tap kits on a morning list (1–30 days ago) that ended in "I applied": at least 50%.
  - Fully automatic applications (full auto, no tap) as a share of the last 7 days: met when it grew against the
    7 days before. With no week before it shows No data yet.
- **Auto Apply 2.0 switch**: "public" or "testers only". Information only.

## Plan goals

Worked out in today's snapshot (like the other sections; nothing is counted per page view). Each number has a
plain definition next to it (the "?" button). When the number it is divided by is under 5 the page says
**Not enough data** instead of a number. Demo, test and persona accounts, admins, deleted and disabled accounts are
never counted. Backend: `app/admin/plan_goals.py`.

- **Minutes from sign-up to first ready application**: median, for people who signed up in the last 7 days and have
  one (an Auto Apply application ready to send, waiting for approval, queued, sent or applied, or an application
  made on Nm7).
- **Onboarding finished**: of the last 7 days' sign-ups, the share who finished their quick start.
- **Active 3+ days a week**: people who used the site on 3 or more different days of the last 7. Recorded from the
  day this shipped (`users.active_days`: the last 7 dates only, erased with the account), so it says
  "Collecting since <day>" for the first week.
- **Applications per active user per week**: last 7 days' applications ÷ people active in the last 7 days.
- **Reply rate**: Auto Apply applications sent through Nm7 or by email in the last 30 days that got a reply.
- **Interviews from companies on Nm7 per week**: interview times booked in the last 7 days.
- **WhatsApp on**: active people with WhatsApp job messages on ÷ active people; 0 while the WhatsApp gateway is not
  connected.
- **Apply helper fill rate**: the Apply helper's own fill rate, last 7 days.
- **AI cost per application**: last 7 days' AI calls × ₹0.05 (the estimate the Apply helper and vetting pages use)
  ÷ last 7 days' applications.
- **Invites per active user**: Squad invites sent on WhatsApp in the last 7 days ÷ active people (0 while Squad
  invites are off). Under it, the squad funnel from `app/me/squad.funnel` (the same records as Admin → Squad invites):
  invited (and by how many people), joined (friends who signed up with an invite link), bought a plan (reward given,
  or waiting for a check when flagged) and rewards taken back after a refund in the window.

## PageSpeed and Search Console

Once a week the server (the same automation pass that writes the daily snapshot) measures 6 key pages with Google
PageSpeed Insights (API v5, mobile): home, `/jobs`, one live job (the newest job the public jobs list shows, so it is
never a 404), `/blog`, one blog post (the first article in `sitemap.xml`) and `/for-companies`. It runs in the
background, one page at a time (about 5 minutes), never twice at once. "Measure now" starts a run by hand (audit log:
`pagespeed.run`).

- Kept per page: performance, LCP, CLS, TBT (lab), INP (real users, only when Google has field data), SEO and
  accessibility. The table shows the latest run; the small line is the performance trend over the last 12 runs.
- Search Console checks (plain fetches of the raw HTML, no JavaScript): every sitemap in robots.txt answers and is
  valid XML with at least one URL; the sitemap index (`sitemap.xml` as an index, or `/sitemap-index.xml`) lists every
  sitemap in robots.txt; robots.txt lets Googlebot fetch the 6 pages (Google's longest-match rule); each page has a
  `<title>` and a canonical link (a canonical pointing somewhere else is shown, not failed).
- Flags: performance below 85, CLS above 0.1, a page PageSpeed could not measure, and every failed check go to
  "Needs attention", and the Owner admins get one email per run that has flags.
- Stored in `pagespeed_runs`, the last 26 runs (about half a year). Only public page URLs and scores: no personal data.
- Settings: `PAGESPEED_API_KEY` (optional; a Google Cloud API key with the PageSpeed Insights API enabled raises the
  free daily quota; without it Google's shared quota can run out and the run shows "daily quota used up").
  `PAGESPEED_WEEKLY=false` stops the weekly run. A run where every page failed is tried again a day later.
- Why the server and not a GitHub Action: the scheduler, the alert path and the storage already live there, so no new
  secret, workflow or ingest endpoint is needed.

## Not included

- Vercel deploy status.
- GitHub Actions results, until `GITHUB_STATUS_TOKEN` is set.
- Active users before this report existed. Session history is not kept, so backfilled days show only the people
  whose sessions were still used on that day.
