// User journeys for the 100 test users (frontend/journeys, README there): a sample of N test users signs in with
// Admin's one-time link and walks onboarding, the resume builder, ATS check, jobs, a job page, "Your first pick",
// Auto Apply 2.0 (demo jobs only), the tracker, skill checks, the code playground and settings, desktop + 390 px.
//   Live site:  JOURNEYS_URL=https://nm7.si JOURNEYS_ADMIN_EMAIL=… JOURNEYS_ADMIN_PASSWORD=… JOURNEYS_ADMIN_TOTP=… \
//               npx playwright test -c playwright.journeys.config.mjs ; node journeys/report.mjs
//   Local copy: JOURNEYS_LOCAL=1 npx playwright test -c playwright.journeys.config.mjs   (the real API on a throwaway
//               database and the site, like playwright.live.config.mjs; needs MongoDB and uv)
// Options: JOURNEYS_SAMPLE (default 10), JOURNEYS_USERS ("3,17": exactly these), JOURNEYS_SEED, JOURNEYS_API,
// JOURNEYS_WORKERS (default 3).
import { defineConfig } from '@playwright/test';
import { settings } from './journeys/lib.mjs';

const cfg = settings();
export default defineConfig({
  testDir: 'journeys',
  testMatch: /\.journeys\.mjs$/,
  timeout: 60 * 60_000,
  retries: 0, // each journey's result is written down; a re-run would sign in again
  workers: Number(process.env.JOURNEYS_WORKERS || 3),
  fullyParallel: true,
  reporter: [['list']],
  outputDir: 'test-results-journeys',
  globalSetup: './journeys/global-setup.mjs',
  globalTeardown: './journeys/global-teardown.mjs',
  use: { baseURL: cfg.site, trace: 'off', screenshot: 'off', video: 'off', launchOptions: process.env.PW_CHROMIUM ? { executablePath: process.env.PW_CHROMIUM } : {} },
  webServer: cfg.local ? [
    { command: 'sh e2e-live/api.sh', url: 'http://localhost:8001/health', reuseExistingServer: false, timeout: 120_000 },
    { command: 'npx vite --port 5182 --strictPort', env: { VITE_API_BASE: 'http://localhost:8001' }, url: 'http://localhost:5182', reuseExistingServer: false, timeout: 60_000 },
  ] : undefined,
});
