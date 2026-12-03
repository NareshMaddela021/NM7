# Nm7 load test (k6)

Checks how nm7.si and the API hold up with many people at once. Started by hand only:
**Actions → loadtest → Run workflow**.

## What one virtual user does

Each virtual user (VU) repeats one visit, waiting about 2 s between pages (1 to 3 s):

| Step | Request | Signed in |
| --- | --- | --- |
| home | `GET <site>/` | no |
| search | `GET <api>/api/jobs?q=…&city=…` (a few common searches) | no |
| job | `GET <api>/api/jobs/<slug>` (one of the first 10 live jobs) | no |
| me | `GET <api>/api/me/state` (what the `/me` dashboard loads) | test user |
| resume save | `GET <api>/api/me/resumes`, then `PATCH <api>/api/me/resumes/<its own key>` with the same content | test user |

The plan: 0 to `max VUs` (default 200) over `duration` (default 10 min), 1 min at the top, then down.
For each step the report gives p50, p95, the error rate, and pass or fail.

## Hard stop

k6 thresholds with `abortOnFail` stop the **whole run at once** (after the first 20 s) when, overall or for any one
step:

- the error rate is over 5 % (any answer that is not 2xx/3xx, a timeout, a refused connection), or
- p95 is over 3 s.

The report says where it stopped (seconds run and about how many VUs were running).

## Safety

- **Test users only.** The signed-in steps use the made-up test users (Admin → Settings → "Test users", however many
  Admin made; addresses on `@test.nm7.invalid`, marked demo, never emailed). Setup signs in test users 1, 2, 3 ... until
  there is no next one or there is one with a resume per virtual user. Each signed-in account is checked with
  `/api/auth/me`: its id must be test user n's fixed id (computed in `test-users.js` exactly like
  `backend/app/core/testusers.py`; `backend/tests/test_loadtest.py` checks they agree) and its address must end in
  `@test.nm7.invalid`. If not, nothing runs.
- **A short list of requests.** Every request goes through one function that refuses anything else (and stops the
  run): no payments, orders, emails, AI, applications, admin pages or anyone else's data.
- **The only change** is saving a test user's own resume with the content it already has (only its "last saved"
  time changes).
- **Only Nm7's hosts.** The workflow refuses any site other than nm7.si / Nm7's Vercel addresses, and any API other
  than nm7-api / nm7-api-staging on Render or api.nm7.si.
- One run at a time (workflow concurrency).

## How test users sign in

Admin's "Open" button makes a one-time link, but it needs an admin with two-step login, which a GitHub Action can't
have. So the API has the same link behind a key: `POST /api/public/loadtest/sign-in-link` with the header
`X-Loadtest-Key` (`backend/app/admin/loadtest.py`). It:

- is **off** (404) unless `LOADTEST_KEY` is set in Render (at least 32 characters);
- signs in **only** test users (the fixed ids in `app/core/testusers.py`, up to its cap), and only while they are
  still marked demo and test user with an address on `@test.nm7.invalid`;
- answers 404 to a wrong key, and stops an address after 10 wrong keys in an hour;
- gives at most 500 links an hour (a run uses one per test user it checks: up to the number of test users, so about
  two full runs an hour);
- writes every link to the audit log (`loadtest_sign_in_link`, actor `loadtest`).

The load test then opens the link at `POST /api/public/demo-student`, exactly like a browser.

## Rate limits (checked 1 Dec)

- The API has **no per-address limit** on the pages this test uses (`/api/jobs`, `/api/jobs/<slug>`, `/api/me/state`,
  `/api/me/resumes`). Its rate limits (`app/core/rate_limit.py`) are on sign-in, codes, emails, support messages and
  similar, none of which this test calls. **So no allowlist is needed** and none was added.
- The one limit that matters is `uvicorn --limit-concurrency 64` in `backend/start.sh`: past 64 requests in flight
  the API answers **503 at once**. Those count as errors, so a run that overloads the server stops itself.
- The new sign-in link is limited as above (only test users, with the owner's key).
- All requests come from one GitHub runner address. Vercel or Render may slow or challenge a very busy single address
  (their own DDoS protection; not configurable here). If the home step fails with 403/429 while the API steps pass,
  that is Vercel, not Nm7.

## What Naresh must set up (live runs)

1. Make a key: any random text of 32+ characters, e.g. `openssl rand -hex 32`.
2. **Render** → nm7-api → Environment: add `LOADTEST_KEY` = that key. (Remove it after the run to switch the sign-in
   link off again.)
3. **GitHub** → Settings → Secrets and variables → Actions → New repository secret: `LOADTEST_KEY` = the same key.
4. **Admin → Settings → Test users**: create the test users if they don't exist (with 200 VUs, more test users means
   fewer VUs sharing one account; VUs share accounts when there are fewer test users than VUs).
5. Run **Actions → loadtest → Run workflow** (base URL `https://nm7.si`, API `https://nm7-api.onrender.com`, max VUs
   200, duration 10m). Best at a quiet hour: real visitors share the same server.
6. Afterwards: Admin → Settings → Test users → remove or create again (erases what the run made), and remove
   `LOADTEST_KEY` from Render.

## Checking the test itself (no live site)

`base_url` = `ci` runs everything against a throwaway Nm7 started on the runner (`ci-stack.sh`: the real API with the
same uvicorn flags, a throwaway database with the test users and 6 jobs, the production site build). From a branch:

    gh workflow run e2e.yml --ref <branch> -f loadtest_smoke=1   # 10 VUs, 1 min ramp

## Run it on your own computer

    k6 run -e BASE_URL=https://nm7.si -e API_URL=https://nm7-api.onrender.com -e LOADTEST_KEY=... \
      -e MAX_VUS=200 -e RAMP=10m loadtest/nm7.js

Report: `loadtest/out/summary.md` and `summary.json` (create `loadtest/out` first).
