// The blog must not jump while it loads: layout shift (CLS) under 0.1 on /blog, a category, page 2 and a post, on a
// phone (Lighthouse's 412 px) and a wide screen. The production build with the sample blog pre-rendered (70 posts:
// the list is read from /blog/data.json), served like Vercel; a slow network and CPU, covers that arrive late, the
// blog's data held back and the live Hygraph list arriving after the page is drawn.
// Run: npm run test:e2e:blogcls (playwright.blogcls.config.mjs; tests.yml runs it on every change).
import { expect, test } from '@playwright/test';
import { answer } from './hygraph-mock.mjs';
import { SAMPLE_POSTS } from './blog-sample.mjs';

test.skip(!process.env.BLOG_CLS, 'needs the production build with the sample blog (npm run test:e2e:blogcls)');

const COVER = '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630"><rect width="1200" height="630" fill="#c9b8ff"/></svg>';
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

/** Opens `path` like a phone on a slow line and returns every layout shift (not caused by input) until it settles. */
async function shifts(page, path, { slowData = 0 } = {}) {
  await page.addInitScript(() => {
    window.__shifts = [];
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) {
        if (e.hadRecentInput) continue;
        window.__shifts.push({ value: e.value, at: Math.round(e.startTime), what: e.sources.map((s) => (s.node?.nodeType === 1 ? `${s.node.tagName.toLowerCase()}.${s.node.className}` : s.node?.nodeName || '?')) });
      }
    }).observe({ type: 'layout-shift', buffered: true });
  });
  // covers come in late (the cards and the post must keep their space); the live Hygraph list arrives after the page
  await page.route('https://ap-south-1.graphassets.com/**', async (route) => { await wait(1500); await route.fulfill({ body: COVER, contentType: 'image/svg+xml' }); });
  await page.route('http://localhost:5199/**', async (route) => { await wait(800); await route.fulfill({ json: answer(route.request().postDataJSON() || { query: '' }, { posts: SAMPLE_POSTS }) }); });
  if (slowData) await page.route('**/blog/data.json', async (route) => { await wait(slowData); await route.continue(); });
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Network.enable');
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: (1.6 * 1024 * 1024) / 8, uploadThroughput: (750 * 1024) / 8 });
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  await page.goto(path, { waitUntil: 'load' });
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(2500);
  return page.evaluate(() => window.__shifts);
}
const cls = (list) => list.reduce((sum, e) => sum + e.value, 0);

const PAGES = [
  ['/blog', '.blog-card'],
  ['/blog/category/ats', '.blog-card'],
  ['/blog/page/2', '.blog-card'],
  ['/blog/ats-friendly-resume', '.blog-article h1'],
];

for (const [name, viewport] of [['phone', { width: 412, height: 823 }], ['wide', { width: 1350, height: 940 }]]) {
  test.describe(`${name} screen`, () => {
    test.use({ viewport, isMobile: name === 'phone', hasTouch: name === 'phone' });
    for (const [path, ready] of PAGES) {
      test(`${path}: nothing moves while it loads (CLS under 0.1)`, async ({ page }) => {
        const list = await shifts(page, path);
        await expect(page.locator(`main ${ready}`).first()).toBeVisible();
        // the sum of every shift (stricter than CLS's worst 5-second window)
        expect(cls(list), JSON.stringify(list)).toBeLessThan(0.1);
      });
    }
  });
}

test('/blog with its data slow to arrive: the pre-rendered page stays put (no "Loading" screen, nothing moves)', async ({ page }) => {
  await page.setViewportSize({ width: 412, height: 823 });
  const list = await shifts(page, '/blog', { slowData: 3000 });
  expect(cls(list), JSON.stringify(list)).toBeLessThan(0.1);
  await expect(page.locator('main .blog-card')).toHaveCount(12);
  await expect(page.getByRole('navigation', { name: 'Categories' })).toBeVisible();
  await expect(page.locator('.site-footer')).toBeVisible();
});

test('the app takes over the pre-rendered page: links and search work, the header is the app\'s', async ({ page }) => {
  await page.goto('/blog');
  await page.getByRole('searchbox', { name: 'Search articles' }).fill('longer guide');
  await page.getByRole('button', { name: 'Search' }).click();
  await expect(page).toHaveURL(/\?q=longer\+guide/);
  await expect(page.getByRole('status').filter({ hasText: 'articles found' })).toBeVisible();
  await page.getByRole('link', { name: 'Clear' }).click();
  await page.locator('main .blog-card a').first().click();
  await expect(page.locator('main .blog-article h1')).toBeVisible();
  await expect(page.getByRole('link', { name: 'Create free account' })).toBeVisible();
});
