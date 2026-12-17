// PR CM1: the SQL course mode on a phone (390 x 700). Every screen (video, reading, cheat sheet, MCQ, coding, the
// Course exam) never scrolls sideways, the nm7 left menu is hidden, and the course sidebar slides in over the page
// (the button by the title) and closes when an item is picked. `npm run test:e2e` (dev server, signed in as the
// preview's sample student; no API, so progress stays in this browser). Fake data only.
import { expect, test } from '@playwright/test';

test.use({ viewport: { width: 390, height: 700 } });

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    if (!localStorage.getItem('asuraa-session-v1')) localStorage.setItem('asuraa-session-v1', JSON.stringify({ userId: 'u-sai', at: Date.now() }));
  });
});

async function noSidewaysScroll(page, where) {
  const { scroll, view } = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, view: window.innerWidth }));
  expect(scroll, where).toBeLessThanOrEqual(view);
}

const SCREENS = [
  ['/me/courses/sql', 'cm-video-screen'], // the first item: the Start here video (its address comes from the order)
  ['next', 'cm-real-life'], // Next unit: SQL in real life
  ['/me/courses/sql/sql-3-2?part=cheatsheet', 'cm-cheat'],
  ['/me/courses/sql/sql-3-2?part=quiz', 'cm-mcq'],
  ['/me/courses/sql/sql-3-2?part=practise', 'cm-coding-list|cm-q-soon'], // the question table once CM4's questions are in
  ['/me/courses/sql/exam', 'cm-title'],
];

test('SQL course mode at 390px: no sideways scroll on any screen, left menu hidden', async ({ page }) => {
  for (const [path, id] of SCREENS) {
    if (path === 'next') await page.getByTestId('cm-next').click(); else await page.goto(path);
    await expect(page.locator(id.split('|').map((x) => `[data-testid="${x}"]`).join(', ')).first()).toBeVisible({ timeout: 45_000 });
    await page.waitForTimeout(400);
    await noSidewaysScroll(page, path);
    await expect(page.locator('.app-side')).toBeHidden();
    await expect(page.getByTestId('cm-bottom')).toBeVisible();
    // Previous, Mark as complete and Next unit stay on one row
    const rows = await page.getByTestId('cm-bottom').evaluate((bar) => new Set([...bar.querySelectorAll('.cm-btn')].map((b) => Math.round(b.getBoundingClientRect().top / 8))).size);
    expect(rows, path).toBe(1);
  }
});

test('SQL course mode at 390px: the course sidebar slides in and closes on pick', async ({ page }) => {
  await page.goto('/me/courses/sql/sql-3-2?part=quiz');
  await expect(page.getByTestId('cm-mcq')).toBeVisible({ timeout: 45_000 });
  await page.getByTestId('cm-side-toggle').click();
  await expect(page.getByTestId('cm-sidebar')).toHaveAttribute('data-open', 'true');
  await page.waitForTimeout(350);
  await noSidewaysScroll(page, 'sidebar open');
  await page.getByTestId('cm-item-sql-3-2:cheatsheet').click();
  await expect(page.getByTestId('cm-sidebar')).toHaveAttribute('data-open', 'false');
  await expect(page).toHaveURL(/part=cheatsheet/);
});
