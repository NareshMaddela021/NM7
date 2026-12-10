// PR F item 12 and 10 in a real browser on a short laptop window (1366 x 650): a practice problem page fits the window
// (no page scroll, Run and Submit in view, a one-row toolbar, the editor taking most of the height with a remembered
// drag handle to Testcase, the side menu folded), the SQL problem page fits too, and "See how it works" on a topic
// page is a card in the page flow. `npm run test:e2e` (preview build data; signed in as the preview's sample student).
import { expect, test } from '@playwright/test';

test.use({ viewport: { width: 1366, height: 650 } });
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    if (!localStorage.getItem('asuraa-session-v1')) localStorage.setItem('asuraa-session-v1', JSON.stringify({ userId: 'u-sai', at: Date.now() }));
  });
});

/** The page itself never scrolls: the document is no taller than the window. */
async function noPageScroll(page) {
  const { scroll, view } = await page.evaluate(() => ({ scroll: document.scrollingElement.scrollHeight, view: window.innerHeight }));
  expect(scroll).toBeLessThanOrEqual(view);
}
async function inView(page, testid) {
  const el = page.getByTestId(testid);
  await expect(el).toBeVisible();
  const box = await el.boundingBox();
  expect(box.y).toBeGreaterThanOrEqual(0);
  expect(box.y + box.height).toBeLessThanOrEqual(650);
}

test('coding problem: fits the window, Run and Submit in view, one-row toolbar, menu folded, remembered split', async ({ page }) => {
  await page.goto('/me/practice/coding/arrays-m1');
  await expect(page.getByTestId('pp-workspace')).toBeVisible({ timeout: 30_000 });
  await expect(page.locator('.app-shell')).toHaveAttribute('data-collapsed', 'true');
  await noPageScroll(page);
  for (const t of ['pp-debug-btn', 'px-run', 'pp-submit', 'pp-lang', 'pp-more']) await inView(page, t);
  const bar = await page.locator('.pp-bar').boundingBox();
  expect(bar.height).toBeLessThanOrEqual(60); // one row (two would be over 100)
  const editor = await page.locator('.pp-editor').boundingBox();
  expect(editor.height).toBeGreaterThanOrEqual(220);

  // More holds the tools; the panel stays inside the window
  await page.getByTestId('pp-more').click();
  const panel = page.getByTestId('pp-more-panel');
  await expect(panel).toBeVisible();
  const pb = await panel.boundingBox();
  expect(pb.y + pb.height).toBeLessThanOrEqual(650);
  for (const t of ['pp-format', 'pp-dark', 'pp-font', 'pp-layout-side', 'pp-focus']) await expect(page.getByTestId(t)).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(panel).toHaveCount(0);

  // the code / Testcase handle: keys move it, it is remembered after a reload, the page still fits
  const handle = page.getByTestId('pp-divider-y');
  const before = Number(await handle.getAttribute('aria-valuenow'));
  await handle.focus();
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('ArrowDown');
  await expect(handle).toHaveAttribute('aria-valuenow', String(before + 4));
  await page.reload();
  await expect(page.getByTestId('pp-divider-y')).toHaveAttribute('aria-valuenow', String(before + 4));
  await noPageScroll(page);
  await inView(page, 'pp-submit');

  // the top bar's menu button opens the menu again on this page
  await page.getByTestId('me-menu-btn').click();
  await expect(page.locator('.app-shell')).not.toHaveAttribute('data-collapsed', 'true');
  await noPageScroll(page);
  await inView(page, 'pp-submit');
});

test('SQL problem: fits the window with Run and Submit in view and a one-row toolbar', async ({ page }) => {
  await page.goto('/me/practice/sql/sql-select-e1');
  await expect(page.getByTestId('sq-workspace')).toBeVisible({ timeout: 30_000 });
  await noPageScroll(page);
  for (const t of ['sq-run', 'sq-submit', 'sq-dialect', 'pp-more']) await inView(page, t);
  const bar = await page.locator('.sq-ws .pp-bar').boundingBox();
  expect(bar.height).toBeLessThanOrEqual(60);
});

test('See how it works: a card in the page flow, its heading clear of the top bar', async ({ page }) => {
  await page.goto('/me/practice/sql?topic=joins');
  const card = page.getByTestId('cx-topic-lessons');
  await expect(card).toBeVisible({ timeout: 30_000 });
  expect(await card.evaluate((el) => getComputedStyle(el).position)).not.toBe('absolute');
  expect(await page.locator('.cx-how-row').count()).toBeLessThanOrEqual(5);
  await card.locator('h3').evaluate((el) => el.scrollIntoView());
  const h = await card.locator('h3').boundingBox();
  expect(h.y).toBeGreaterThanOrEqual(64); // not under the fixed top bar
  await page.goto('/me/practice/coding?topic=arrays');
  await expect(page.getByTestId('cx-topic-lessons')).toBeVisible({ timeout: 30_000 });
});
