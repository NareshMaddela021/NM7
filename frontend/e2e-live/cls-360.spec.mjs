// P2 speed: on a 360 px phone the page does not jump when the web fonts arrive. The site fonts are held back for
// 800 ms (like a phone on 4G), so the page first draws in the fallback faces and then swaps; the shared header must
// stay on one row (it used to wrap to two once Manrope arrived, moving every page down by ~0.34 CLS), and the
// layout shift of the whole load stays well under Google's 0.1 "good" line. 390 px and wider are unchanged.
import { expect, test } from '@playwright/test';

test.use({ viewport: { width: 360, height: 780 }, hasTouch: true, isMobile: true });

const slowFonts = async (page) => {
  await page.route(/\/fonts\/.+\.woff2$/, async (route) => { await new Promise((r) => { setTimeout(r, 800); }); await route.continue(); });
  await page.addInitScript(() => {
    window.__cls = 0;
    new PerformanceObserver((l) => l.getEntries().forEach((e) => { if (!e.hadRecentInput) window.__cls += e.value; })).observe({ type: 'layout-shift', buffered: true });
  });
};

for (const [name, path] of [['home', '/'], ['jobs', '/jobs']]) {
  test(`${name} at 360 px: one-row header and no jump when the fonts load`, async ({ page }) => {
    await slowFonts(page);
    await page.goto(path);
    await expect(page.locator('.site-header .bar')).toBeVisible();
    await page.waitForFunction(() => document.fonts.status === 'loaded' && [...document.fonts].some((f) => f.family.replace(/"/g, '') === 'Manrope' && f.status === 'loaded'), null, { timeout: 15_000 });
    await page.waitForTimeout(800);
    const bar = await page.locator('.site-header .bar').boundingBox();
    expect(bar.height).toBeLessThan(70); // one row (two rows were ~108 px)
    const cls = await page.evaluate(() => window.__cls);
    expect(cls, `CLS at 360 px: ${cls}`).toBeLessThan(0.05);
  });
}
