// The blog must not jump while it loads (layout shift, CLS under 0.1): the production build with the sample blog
// pre-rendered (e2e-live/build-blog-sample.mjs), served like Vercel. `npm run test:e2e:blogcls` (run by tests.yml).
import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: 'e2e-live',
  testMatch: /blog-cls/,
  timeout: 90_000,
  retries: 1,
  workers: 1,
  use: { baseURL: 'http://localhost:5182', launchOptions: process.env.PW_CHROMIUM ? { executablePath: process.env.PW_CHROMIUM } : {} },
  webServer: { command: 'node e2e-live/build-blog-sample.mjs && node e2e-live/serve-dist.mjs dist', url: 'http://localhost:5182', reuseExistingServer: false, timeout: 240_000 },
});
