# User journeys for the test users

A Playwright script that signs in as a sample of the 100 test users (Admin > Settings > Test users) and walks the
main customer journeys on a desktop and a 390 px phone, then writes a plain report of what passed and failed.

## What it does

1. Signs in to Admin (API: `/api/auth/admin/login`, then the 2-step code) and reads `GET /api/admin/test-users`.
2. Checks every row really is a test user (the fixed test-user id for its number, a name ending in "(test)"; the
   list itself only holds demo-flagged accounts) and picks N of them, a mix of student / fresher / experienced /
   senior and full / started / no resume (`JOURNEYS_SAMPLE`, default 10; `JOURNEYS_USERS=3,17` picks exactly those).
3. For each test user and each screen size: asks Admin for a fresh one-time sign-in link
   (`POST /api/admin/test-users/{n}/open`, the same as the "Open" button: a 5-minute token, only its hash is stored)
   and opens `/demo-student#t=...`, which signs the browser in (`POST /api/public/demo-student`) and opens `/me`.
   It then checks `GET /api/auth/me` is that test user on `@test.nm7.invalid` and refuses to go on otherwise.
4. Walks each journey in its own tab (see `flows.mjs`): onboarding, resume builder (edit and save), ATS check, jobs
   search and filters, a job page, "Your first pick", Auto Apply 2.0 approve (demo jobs only), the tracker, skill
   checks, the code playground (Web and Python; "not available" while `/playground` is not on the site) and settings.
   A failed journey is written down with its steps, problems (console and page errors, API 5xx, sideways scrolling)
   and a screenshot, and the next journey runs.
5. `node journeys/report.mjs` writes `journeys-report/report.md`, `journeys-report/index.html` and the screenshots.

## Safety

- Only test users: every target is checked before and after sign-in; anything else stops the run ("Refusing").
- The browser blocks every write a journey does not need (`ALLOW` in `run.journeys.mjs`): no apply, no "Send it",
  no Approve all, no payment, no email, no erase, no sign-out. Blocked writes are listed in the report.
- Auto Apply: only an item on the made-up demo company's demo jobs (`demo-...` job ids, marked demo) is approved, one
  at a time. Jobs on the board are opened, never applied to.
- Test users have no inbox (`.invalid`), and the backend never emails that domain or lets them apply to a company.
- Sign-in tokens are never printed: errors pass through `hide()`, and the token leaves the address bar at once.
- The admin's browser state stays in `journeys/.state` (never uploaded) and is signed out at the end.

## Run it

GitHub: Actions > journeys > Run workflow, with `base_url` (https://nm7.si, or `local` for a throwaway copy started
in CI) and `sample_size`. The report is the artifact `journeys-report` (open `index.html`).

Secrets for a live site (Settings > Secrets and variables > Actions > New repository secret), an admin who may open
Admin > Settings:

| Secret | Value |
|---|---|
| `JOURNEYS_ADMIN_EMAIL` | the admin's work email |
| `JOURNEYS_ADMIN_PASSWORD` | the admin's password |
| `JOURNEYS_ADMIN_TOTP` | the admin's 2-step secret (base32, the text behind the authenticator QR code) |

Without them the smoke check's `SMOKE_ADMIN_EMAIL` / `SMOKE_ADMIN_PASSWORD` / `SMOKE_ADMIN_TOTP` are used. For a
site other than nm7.si, set the repository variable `JOURNEYS_API_URL` to its API address.

On a computer (in `frontend/`):

```sh
JOURNEYS_URL=https://nm7.si JOURNEYS_ADMIN_EMAIL=... JOURNEYS_ADMIN_PASSWORD=... JOURNEYS_ADMIN_TOTP=... \
  npx playwright test -c playwright.journeys.config.mjs; node journeys/report.mjs
JOURNEYS_LOCAL=1 npx playwright test -c playwright.journeys.config.mjs   # a local copy (MongoDB + uv)
```

The local copy (`JOURNEYS_LOCAL=1`, localhost only) makes its own admin, a few board jobs, the 100 test users and two
Auto Apply items on the demo company's demo jobs for each sampled test user (`tests/e2e_seed.py journey-approvals`).
