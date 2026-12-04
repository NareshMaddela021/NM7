#!/bin/sh
# Starts the real API for the browser tests on a throwaway database (nm7_e2e, or E2E_DB: in CI each of the 5 shards has
# its own, e.g. nm7_s3_e2e), with emails written to the log.
set -e
cd "$(dirname "$0")/../../backend"
E2E_DB="${E2E_DB:-nm7_e2e}"
case "$E2E_DB" in *_e2e) ;; *) echo "E2E_DB must end with _e2e (got $E2E_DB)" >&2; exit 1 ;; esac
export APP_ENV=dev MONGODB_DB="$E2E_DB" SECRET_KEY=e2e-only-secret ENCRYPTION_KEY= CORS_ORIGINS=http://localhost:5182 COOKIE_SAMESITE=lax \
  EMAIL_PROVIDER=resend RESEND_API_KEY= RAZORPAY_KEY_ID= RAZORPAY_KEY_SECRET= RAZORPAY_WEBHOOK_SECRET=e2e-webhook-secret ADMIN_SETUP_TOKEN=
export MONGODB_URI="${TEST_MONGODB_URI:-mongodb://127.0.0.1:27017/?replicaSet=rs0}"
# The blog's older articles: the Hygraph stand-in started by e2e-live/build-with-blog.mjs, with a made-up token (the
# stand-in accepts anything; the real read-only token is set only in Render).
export HYGRAPH_ENDPOINT=http://localhost:5199/legacy HYGRAPH_TOKEN=e2e-made-up-token
uv run python -m tests.e2e_seed reset
# Free for now: a fresh site hides prices (Admin > Settings > Pricing visible). The browser tests of the paid flows
# start with prices shown; the hidden mode is covered by the unit tests (backend/tests/test_pricing_switch.py).
uv run python -m tests.e2e_seed site-pricing on
# "Sign in with Google" test tokens: a key made now (the Google test signs with it); the client ID is accepted but kept
# out of the site flags, so no other test sees a Google button. Both are ignored when APP_ENV is prod.
export GOOGLE_TEST_CLIENT_ID=e2e-test.apps.googleusercontent.com
GOOGLE_TEST_JWKS="$(uv run python -m tests.e2e_google_key ../frontend/e2e-live/.google-key.json)"
export GOOGLE_TEST_JWKS
exec uv run uvicorn app.main:app --port 8001 > ../frontend/e2e-live/.api.log 2>&1
