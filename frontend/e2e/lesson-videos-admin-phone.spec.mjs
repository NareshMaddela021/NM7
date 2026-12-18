// Plan AV: Admin -> Courses -> SQL -> Lesson videos on a phone (390 x 700) and on a laptop (1440 x 900): the 64 lesson
// rows never make the page scroll sideways, with storage set up (Upload, Replace, Remove, the preview player) and
// without it ("Video storage not set up", no upload controls). `npm run test:e2e` (dev server, the preview's sample
// owner; the API is a stand-in answered here). Fake data only.
import { expect, test } from '@playwright/test';

const LIST = (configured) => ({
  configured,
  message: configured ? null : 'Video storage not set up.',
  maxBytes: 500 * 1024 * 1024,
  types: ['video/mp4', 'video/webm'],
  videos: {
    'sql-3-2': { lessonId: 'sql-3-2', url: 'https://pub-fake.r2.dev/courses/sql/sql-3-2/1797584017000.mp4', key: 'courses/sql/sql-3-2/1797584017000.mp4', sizeBytes: 12 * 1024 * 1024, durationS: 312.4, uploadedAt: '2026-12-15T10:00:00Z' },
  },
});

async function noSidewaysScroll(page, where) {
  const { scroll, view } = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, view: window.innerWidth }));
  expect(scroll, where).toBeLessThanOrEqual(view);
}

for (const [w, h] of [[390, 700], [1440, 900]]) {
  for (const configured of [true, false]) {
    test(`lesson videos admin at ${w}px, storage ${configured ? 'set up' : 'not set up'}: no sideways scroll`, async ({ page }) => {
      await page.setViewportSize({ width: w, height: h });
      await page.addInitScript(() => localStorage.setItem('asuraa-session-v1', JSON.stringify({ userId: 'u-admin', at: Date.now(), twoStep: true })));
      await page.route('**/api/admin/course-videos/sql', (route) => route.fulfill({ json: LIST(configured) }));
      await page.route('https://pub-fake.r2.dev/**', (route) => route.fulfill({ status: 404, body: '' }));
      await page.goto('/admin/practice-courses/sql/videos');
      await expect(page.getByTestId('av-list')).toBeVisible({ timeout: 45_000 });
      await expect(page.locator('[data-testid^="av-row-"]')).toHaveCount(64);
      if (configured) {
        await expect(page.getByTestId('av-upload-sql-3-2')).toHaveText('Replace');
        await expect(page.getByTestId('av-preview-sql-3-2')).toBeVisible();
      } else {
        await expect(page.getByTestId('av-not-configured')).toBeVisible();
        await expect(page.locator('[data-testid^="av-upload-"]')).toHaveCount(0);
      }
      await page.waitForTimeout(300);
      await noSidewaysScroll(page, `${w}px`);
      await page.screenshot({ path: `test-results/lesson-videos-${w}-${configured ? 'on' : 'off'}.png` });
    });
  }
}
