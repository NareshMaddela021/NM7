// PR PT: a company prep pack page on a phone (390 x 700) never scrolls sideways on any tab, and the Test pattern table
// is one stacked card per section there (section, questions and time on one line, topics under them, a full-width
// Practise button). `npm run test:e2e` (dev server, signed in as the preview's sample student). The dev server has no
// API, so the packs come from a fake set through lib/prep's test hook (the same module the page uses). Fake data only.
import { expect, test } from '@playwright/test';

test.use({ viewport: { width: 390, height: 700 } });

const topic = (id, name) => ({ id, name, link: `/me/practice/aptitude/${id}` });
const PACK = {
  id: 'tcs-nqt', name: 'TCS NQT', company: 'TCS', letter: 'T', role: 'Fresher software roles', sections: 3, questions: 48, totalMinutes: 140,
  progress: { pct: 0, done: 0, total: 24 },
  note: 'Not affiliated with these companies. Company names are used only to say which test a pack prepares for.',
  checkedLine: 'Pattern checked by the nm7 team in December 2026. Companies change their tests; always confirm with your placement office.',
  pattern: [
    { id: 'numerical', name: 'Numerical ability', questions: 20, minutes: 25, practice: '/me/practice/aptitude', inMock: true, hardOnly: false, sql: 0,
      topics: [topic('percentages', 'Percentages'), topic('pnc', 'Permutations, combinations and probability'), topic('di-tables', 'Data interpretation: tables')] },
    { id: 'advanced', name: 'Advanced quant and reasoning', questions: 15, minutes: 25, practice: '/me/practice/aptitude', inMock: true, hardOnly: true, sql: 0,
      topics: [topic('seating', 'Seating arrangement'), topic('syllogisms', 'Syllogisms')] },
    { id: 'coding', name: 'Advanced coding', questions: 3, minutes: 90, practice: '/me/practice/coding', sqlPractice: '/me/practice/sql', inMock: true, hardOnly: false, sql: 1,
      topics: [{ id: 'arrays', name: 'Arrays', link: null }, { id: 'dp', name: 'Dynamic programming 1d', link: null }] },
  ],
  rounds: ['Technical interview', 'HR interview'], notInMock: [], notes: [],
  plan: ['basics', 'speed', 'full', 'final'].map((key) => ({ key, title: key, tasks: [{ id: `${key}-1`, kind: 'topic', title: 'Practise Permutations, combinations and probability (20 questions)', link: '/me/practice/aptitude/pnc', minutes: 20, done: false }] })),
  mocks: { testId: 'pack:tcs-nqt', minutes: 140, notIncluded: [], full: [{ n: 1, done: false, attempt: null }, { n: 2, done: false, attempt: null }], running: null,
    sections: [{ id: 'numerical', testId: 'pack:tcs-nqt~numerical', name: 'Numerical ability', questions: 20, minutes: 25, done: false, best: null }] },
  interview: { technical: [{ id: 'q1', q: 'What is the difference between a process and a thread?', a: 'A process has its own memory; threads share the memory of their process.' }], sql: [], hr: [] },
  checklist: [{ key: 'portal', text: 'Register on the company careers portal', done: false, auto: false }, { key: 'ats', text: 'Resume ATS score 70 or more', done: false, auto: true, note: '' }],
};

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    if (!localStorage.getItem('asuraa-session-v1')) localStorage.setItem('asuraa-session-v1', JSON.stringify({ userId: 'u-sai', at: Date.now() }));
  });
  await page.goto('/me/prep');
  await expect(page.locator('.app-shell')).toBeVisible({ timeout: 30_000 });
  await page.evaluate(async (pack) => {
    const m = await import('/src/lib/prep.js');
    m._setPrepApiForTests(async () => JSON.parse(JSON.stringify(pack)));
  }, PACK);
});

async function openTab(page, tab) {
  await page.evaluate((u) => { history.pushState({}, '', u); dispatchEvent(new PopStateEvent('popstate')); }, `/me/prep/tcs-nqt?tab=${tab}`);
  await expect(page.getByTestId(`pp-${tab}`)).toBeVisible({ timeout: 30_000 });
}
async function noSidewaysScroll(page) {
  const { scroll, view } = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, view: window.innerWidth }));
  expect(scroll).toBeLessThanOrEqual(view);
}

test('pack page at 390px: no sideways scroll on any tab, the pattern is stacked cards', async ({ page }) => {
  for (const tab of ['pattern', 'plan', 'mocks', 'interview', 'checklist']) {
    await openTab(page, tab);
    await noSidewaysScroll(page);
  }
  await openTab(page, 'pattern');
  const row = page.getByTestId('pp-sec-numerical');
  expect(await row.evaluate((el) => getComputedStyle(el).display)).toBe('grid');
  const name = await row.locator('.pp-sec-name').boundingBox();
  const time = await row.locator('.pp-time').boundingBox();
  expect(Math.abs(name.y - time.y)).toBeLessThan(4); // name, questions and time on one line
  const btn = await page.getByTestId('pp-practise-numerical').boundingBox();
  const card = await row.boundingBox();
  expect(btn.width).toBeGreaterThan(card.width - 40); // Practise full width
  expect(card.x + card.width).toBeLessThanOrEqual(390);
});
