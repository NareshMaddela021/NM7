#!/usr/bin/env bash
# Starts a throwaway Nm7 on the CI runner for checking the load test itself (never the live site):
# the real API (same uvicorn flags as backend/start.sh) on a throwaway database nm7_e2e with the 100 test users and a
# few jobs, and the production build of the site (vite preview). Needs MongoDB (.github/scripts/start-mongo.sh), uv
# and npm. Prints nothing secret: LOADTEST_KEY here is a made-up CI value.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
export APP_ENV=dev MONGODB_DB=nm7_e2e SECRET_KEY=loadtest-ci-only ENCRYPTION_KEY= CORS_ORIGINS=http://127.0.0.1:4173 \
  COOKIE_SAMESITE=lax EMAIL_PROVIDER=resend RESEND_API_KEY= RAZORPAY_KEY_ID= RAZORPAY_KEY_SECRET= \
  RAZORPAY_WEBHOOK_SECRET=loadtest-ci-only ADMIN_SETUP_TOKEN= ANTHROPIC_API_KEY= HYGRAPH_TOKEN=
export MONGODB_URI="${TEST_MONGODB_URI:-mongodb://127.0.0.1:27017/?replicaSet=rs0}"
export LOADTEST_KEY="${LOADTEST_KEY:?set LOADTEST_KEY (any 32+ characters in CI)}"

cd "$root/backend"
uv run python -m tests.e2e_seed reset
uv run python -m tests.e2e_seed test-users
for i in 1 2 3 4 5 6; do
  uv run python -m tests.e2e_seed job "{\"title\": \"Data Analyst $i\", \"description\": \"Build weekly dashboards with SQL and Power BI for the sales team.\", \"company\": {\"name\": \"Load Co $i\", \"website\": \"https://load.example\"}, \"applyMethod\": \"link\", \"applyUrl\": \"https://load.example/jobs/$i\", \"locations\": [\"Hyderabad\"], \"skills\": [\"SQL\"]}" >/dev/null
done
nohup uv run uvicorn app.main:app --host 127.0.0.1 --port 8001 --limit-concurrency 64 --timeout-keep-alive 15 \
  > "$root/loadtest/out/api.log" 2>&1 &

cd "$root/frontend"
VITE_API_BASE=http://127.0.0.1:8001 npm run -s build >/dev/null
nohup npx vite preview --host 127.0.0.1 --port 4173 --strictPort > "$root/loadtest/out/site.log" 2>&1 &

for i in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:8001/health >/dev/null 2>&1 && curl -fsS http://127.0.0.1:4173/ >/dev/null 2>&1; then
    echo "CI stack ready: site http://127.0.0.1:4173, API http://127.0.0.1:8001"
    exit 0
  fi
  sleep 2
done
echo "::error::The CI stack did not start"; tail -n 50 "$root/loadtest/out/api.log" || true; exit 1
