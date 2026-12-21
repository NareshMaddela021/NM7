// The one coding layout and PR F item 12 and 10 in a real browser on a short laptop window (1366 x 650): a practice problem page fits the window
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
  for (const t of ['cl-debug', 'cl-run', 'cl-submit', 'cl-lang', 'cl-more']) await inView(page, t);
  const bar = await page.locator('.cl-bar').boundingBox();
  expect(bar.height).toBeLessThanOrEqual(60); // one row (two would be over 100)
  const editor = await page.getByTestId('cl-editor').boundingBox();
  expect(editor.height).toBeGreaterThanOrEqual(200);

  // More holds the tools; the panel stays inside the window
  await page.getByTestId('cl-more').click();
  const panel = page.getByTestId('cl-more-panel');
  await expect(panel).toBeVisible();
  const pb = await panel.boundingBox();
  expect(pb.y + pb.height).toBeLessThanOrEqual(650);
  for (const t of ['cl-format', 'cl-copy', 'cl-reset', 'cl-theme', 'cl-font', 'cl-tabsize', 'cl-full', 'cl-shortcuts']) await expect(page.getByTestId(t)).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(panel).toHaveCount(0);

  // the code / Testcase handle: keys move it, it is remembered after a reload, the page still fits
  const handle = page.getByTestId('cl-divider-y');
  const before = Number(await handle.getAttribute('aria-valuenow'));
  await handle.focus();
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('ArrowDown');
  await expect(handle).toHaveAttribute('aria-valuenow', String(before + 4));
  await page.reload();
  await expect(page.getByTestId('cl-divider-y')).toHaveAttribute('aria-valuenow', String(before + 4));
  await noPageScroll(page);
  await inView(page, 'cl-submit');

  // the top bar's menu button opens the menu again on this page
  await page.getByTestId('me-menu-btn').click();
  await expect(page.locator('.app-shell')).not.toHaveAttribute('data-collapsed', 'true');
  await noPageScroll(page);
  await inView(page, 'cl-submit');
});

test('course coding question and assignment: the same layout, Run and Submit in view, Previous / Next on top', async ({ page }) => {
  for (const url of ['/me/courses/dsa/dsa-1-3?part=practise&q=2.3.1', '/me/courses/dsa/dsa-1-3?part=assignment&q=2.3.a', '/me/courses/sql/sql-1-1?part=practise&q=1.1.1']) {
    await page.goto(url);
    await expect(page.getByTestId('cm-workspace')).toBeVisible({ timeout: 30_000 });
    await noPageScroll(page);
    for (const t of ['cl-debug', 'cl-run', 'cl-submit', 'cl-more']) await inView(page, t);
    await expect(page.locator('.cl-left [role="tab"]')).toHaveText(['Description', 'Tutorial', 'Hints', 'Discuss', 'My submissions']);
    await expect(page.getByTestId('cm-ws-prev')).toHaveText(/Previous/);
    await expect(page.getByTestId('cm-ws-next')).toHaveText(/Next/);
  }
});

test('Layouts and Focus mode beside Previous / Next on every coding page, Run and Submit still in view', async ({ page }) => {
  for (const [url, ws, next] of [['/me/practice/coding/arrays-m1', 'pp-workspace', 'px-next'], ['/me/courses/dsa/dsa-1-3?part=practise&q=2.3.1', 'cm-workspace', 'cm-ws-next'], ['/me/courses/dsa/dsa-1-3?part=assignment&q=2.3.a', 'cm-workspace', 'cm-ws-next'], ['/me/courses/sql/sql-1-1?part=practise&q=1.1.1', 'cm-workspace', 'cm-ws-next']]) {
    await page.goto(url);
    await expect(page.getByTestId(ws)).toBeVisible({ timeout: 30_000 });
    const top = await page.getByTestId(next).boundingBox();
    for (const t of ['pp-layouts', 'pp-focus']) {
      const b = await page.getByTestId(t).boundingBox();
      expect(Math.abs(b.y + b.height / 2 - (top.y + top.height / 2))).toBeLessThan(12); // the same row as Next
    }
    for (const l of ['side', 'notes', 'debug', 'default']) {
      await page.getByTestId('pp-layouts').click();
      await page.getByTestId(`pp-layout-${l}`).click();
      await expect(page.getByTestId(ws)).toHaveAttribute('data-layout', l);
      if (l === 'notes') await expect(page.getByTestId('pp-notes')).toBeVisible();
      if (l === 'debug') await expect(page.getByTestId('pp-debug')).toBeVisible();
      await noPageScroll(page);
      for (const t of ['cl-run', 'cl-submit']) await inView(page, t);
    }
    await page.getByTestId('pp-focus').click();
    await expect(page.getByTestId('cl-tab-desc')).toHaveCount(0);
    await inView(page, 'cl-submit');
    await page.getByTestId('pp-focus').click();
    await expect(page.getByTestId('cl-tab-desc')).toBeVisible();
  }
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
