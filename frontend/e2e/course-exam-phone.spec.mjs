// PR L3: the course exam page (start screen, a running try with a wide practical table, the pass with its certificate)
// and a grand assignment page on a phone (390 x 800) never scroll sideways: wide tables and queries scroll inside their
// own box. `npm run test:e2e` (dev server, signed in as the preview's sample student). The dev server has no API, so
// the exam comes from a fake server through lib/lessons/exam's test hook (the same module the pages use). Fake data only.
import { expect, test } from '@playwright/test';

test.use({ viewport: { width: 390, height: 800 } });

const NOW = Date.now();
const WIDE = { name: 'very_long_table_name_for_orders', columns: [['id', 'INTEGER'], ['customer_full_name', 'TEXT'], ['amount_in_rupees', 'INTEGER'], ['payment_status_text', 'TEXT'], ['phone_number_saved', 'TEXT']],
  rows: [[1, 'Lakshmi Narayanan Subramaniam', 250, 'unpaid', '98480 11111'], [2, 'Farhan', 120, 'unpaid', null]] };
const STARTER = 'SELECT id, customer_full_name, amount_in_rupees, payment_status_text FROM very_long_table_name_for_orders WHERE phone_number_saved IS NULL;';
const PAPER = { n: 1, startedAt: NOW, deadline: NOW + 3600e3, serverNow: NOW, answers: {}, questions: [
  { id: 'm1', type: 'mcq', chapter: 'sql-ch1', q: 'Which keyword picks the columns a query returns, in a question long enough to wrap?', options: ['FROM', 'SELECT', 'WHERE', 'ORDER BY, with an option long enough to wrap on a phone screen'] },
  { id: 'p1', type: 'practical', chapter: 'sql-ch2', engine: 'sql', prompt: 'Return every order that needs a call.', starter: STARTER, checks: ['Returns two columns: id and customer', 'Finds a missing phone with IS NULL'], tables: [WIDE] },
] };
const LAST = { n: 1, percent: 62.5, passed: false, earned: 15, total: 24, auto: true, revise: ['sql-ch3', 'sql-ch2'] };
const summary = (o) => ({ course: 'sql', title: 'SQL, step by step', minutes: 60, count: 20, practicalMarks: 2, passMark: 85, tries: 3, used: 1, left: 2, canStart: false, why: 'wait',
  nextAt: NOW + 86400e3, waitHours: 24, passed: false, best: 62.5, last: LAST, results: [LAST], certificate: null, paper: null, ...o });
const STATES = {
  before: summary({}),
  paper: summary({ why: 'open', last: null, results: [], paper: PAPER }),
  pass: summary({ why: 'passed', passed: true, last: { ...LAST, percent: 95.8, passed: true, earned: 23, revise: [] }, certificate: { code: 'NMC-ABCD-EFGH', verifyUrl: 'https://nm7.example/verify/NMC-ABCD-EFGH', percent: 95.8 } }),
};
const GRAND = { chapter: 'sql-ch2', course: 'sql', title: 'Orders that need a call', prompt: 'Return the orders to call.', engine: 'sql', starter: STARTER, tables: [WIDE], checks: PAPER.questions[1].checks, points: 10, mine: { passed: false, tries: 0 } };

async function open(page, url, state, testid) {
  await page.evaluate(async ({ s, g }) => {
    const m = await import('/src/lib/lessons/exam/index.js');
    m._setExamApiForTests((path) => (path.startsWith('/api/me/grand-assignments/') ? g : s));
  }, { s: STATES[state], g: GRAND });
  const go = (u) => page.evaluate((x) => { history.pushState({}, '', x); dispatchEvent(new PopStateEvent('popstate')); }, u);
  await go('/me/courses'); // away first, so the page loads its state again
  await go(url);
  await expect(page.getByTestId(testid)).toBeVisible({ timeout: 30_000 });
}
async function noSidewaysScroll(page) {
  const { scroll, view } = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, view: window.innerWidth }));
  expect(scroll).toBeLessThanOrEqual(view);
}

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    if (!localStorage.getItem('asuraa-session-v1')) localStorage.setItem('asuraa-session-v1', JSON.stringify({ userId: 'u-sai', at: Date.now() }));
  });
  await page.goto('/me/courses');
  await expect(page.locator('.app-shell')).toBeVisible({ timeout: 30_000 });
});

test('course exam and grand assignment at 390px: no sideways scroll', async ({ page }) => {
  await open(page, '/me/courses/sql/exam', 'before', 'ex-rules');
  await expect(page.getByTestId('ex-revise')).toBeVisible();
  await noSidewaysScroll(page);
  await open(page, '/me/courses/sql/exam', 'paper', 'ex-q-2');
  await expect(page.getByTestId('ex-clock')).toBeVisible();
  await noSidewaysScroll(page);
  await open(page, '/me/courses/sql/exam', 'pass', 'ex-cert');
  await noSidewaysScroll(page);
  await open(page, '/me/courses/sql/grand/sql-ch2', 'before', 'ga-page');
  await noSidewaysScroll(page);
});
