// PR L1 (and PR L6-SQL: the Intro step, the intro card and the topic intro): the 6-step SQL lesson on a phone (390 x 700) never scrolls sideways, on the page, in full screen and in focus
// mode: every open step (Understand, Cheat sheet, Quiz, Practise, Assignment) is checked. PR L7: the parts are rows of
// the lesson playlist, which slides in over the lesson on a phone (the Lessons button); open, it never scrolls sideways. `npm run test:e2e` (dev
// server, signed in as the preview's sample student; no API, so step progress stays in this browser). Fake data only.
import { expect, test } from '@playwright/test';

test.use({ viewport: { width: 390, height: 700 } });

const STEPS = ['intro', 'watch', 'understand', 'cheatsheet', 'quiz', 'practise', 'assignment'];

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    if (!localStorage.getItem('asuraa-session-v1')) localStorage.setItem('asuraa-session-v1', JSON.stringify({ userId: 'u-sai', at: Date.now() }));
  });
  await page.goto('/me/courses/sql/sql-3-2');
  await expect(page.getByTestId('ls-pl-toggle')).toBeVisible({ timeout: 45_000 });
});

/** Opens the playlist's slide-in (a phone) and picks a part row: picking closes it. */
async function openPart(page, k) {
  await page.getByTestId('ls-pl-toggle').click();
  await expect(page.getByTestId('ls-playlist')).toHaveAttribute('data-open', 'true');
  const b = page.getByTestId(`cx-part-${k}`);
  await expect(b).toBeVisible();
  await b.click();
  await expect(page.getByTestId('ls-playlist')).toHaveAttribute('data-open', 'false');
}

async function noSidewaysScroll(page, where) {
  const { scroll, view } = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, view: window.innerWidth }));
  expect(scroll, where).toBeLessThanOrEqual(view);
}

test('6-step lesson at 390px: no sideways scroll on any step, in full screen or in focus mode', async ({ page }) => {
  await page.getByTestId('ls-pl-toggle').click();
  await expect(page.getByTestId('ls-playlist')).toHaveAttribute('data-open', 'true');
  await page.waitForTimeout(350);
  await noSidewaysScroll(page, 'the playlist slid in');
  const open = [];
  for (const k of STEPS) if (await page.getByTestId(`cx-part-${k}`).count()) open.push(k); // only the parts it has
  await page.getByTestId('ls-pl-close').click();
  for (const k of open) {
    await openPart(page, k);
    await page.waitForTimeout(300);
    await noSidewaysScroll(page, `page, ${k}`);
  }
  expect(open).toEqual(['intro', 'understand', 'cheatsheet', 'quiz', 'practise', 'assignment']);
  await expect(page.getByTestId('cx-part-assignment')).toHaveAttribute('aria-current', 'step');
  await expect(page.getByTestId('ls-asg')).toBeVisible({ timeout: 30_000 });

  await page.getByTestId('cx-focus').first().click();
  await noSidewaysScroll(page, 'focus mode');
  await page.getByTestId('cx-focus').first().click();

  await page.getByTestId('cx-full').first().click();
  await expect(page.getByTestId('cx-fs2-seg')).toBeVisible({ timeout: 15_000 });
  for (const k of open) {
    await page.getByTestId(`cx-seg-${k}`).click();
    await page.waitForTimeout(300);
    await noSidewaysScroll(page, `full screen, ${k}`);
  }
});

// PR L6-SQL: the intro card above the lesson part and the chapter's topic intro page, on a phone
test('intro card and topic intro at 390px: no sideways scroll', async ({ page }) => {
  await expect(page.getByTestId('ix-card')).toBeVisible({ timeout: 30_000 });
  await noSidewaysScroll(page, 'intro card');
  await page.goto('/me/courses/sql/topic/sql-ch3');
  await expect(page.getByTestId('ix-topic-page')).toBeVisible({ timeout: 45_000 });
  await noSidewaysScroll(page, 'topic intro page');
  await page.goto('/me/courses/sql/sql-1-1');
  await expect(page.getByTestId('ls-pl-toggle')).toBeVisible({ timeout: 45_000 });
  await openPart(page, 'topic');
  await expect(page.getByTestId('ix-topic-part')).toBeVisible({ timeout: 30_000 });
  await noSidewaysScroll(page, 'topic step');
});
