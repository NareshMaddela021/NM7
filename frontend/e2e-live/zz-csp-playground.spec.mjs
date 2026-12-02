// Code playground STEP A in a real browser, against the production build served with the vercel.json headers
// (npm run test:e2e:csp): the engines work under their Content-Security-Policies, and the sandbox holds.
//   - the preview frame can't read nm7.si's cookies, localStorage or the page around it, and can't connect anywhere
//   - the JS / TS worker has no network, IndexedDB, BroadcastChannel or script loading, and is killed on an endless loop
//   - messages that don't come from the preview frame are ignored
import { expect, test } from '@playwright/test';

test.skip(!process.env.CSP_CHECK, 'needs the production build with headers (npm run test:e2e:csp)');
test.setTimeout(120_000);

/** Puts `code` into the open editor tab (Monaco), replacing what is there. */
async function setCode(page, code) {
  const ed = page.locator('.pg-editor-box .monaco-editor');
  await expect(ed).toBeVisible({ timeout: 60_000 });
  await ed.locator('.view-lines').click();
  await page.keyboard.press('Control+A');
  await page.keyboard.press('Delete');
  await page.keyboard.insertText(code);
}

async function open(page) {
  await page.addInitScript(() => { window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(`${e.violatedDirective} ${e.blockedURI}`)); });
  await page.goto('/playground');
  await page.evaluate(() => { document.cookie = 'nm7secret=cookie-value; path=/'; localStorage.setItem('nm7-secret', 'storage-value'); });
  await expect(page.getByTestId('pg-editor')).toHaveAttribute('data-state', 'ready', { timeout: 60_000 });
}

test('web preview: sandboxed, no cookies / storage / parent / network, console relayed', async ({ page }) => {
  await open(page);
  await page.getByRole('tab', { name: 'script.js' }).click();
  await setCode(page, [
    "const t = (name, f) => { try { console.log(name + ': ' + JSON.stringify(f())); } catch (e) { console.log(name + ': blocked'); } };",
    "t('cookie', () => document.cookie);",
    "t('storage', () => localStorage.getItem('nm7-secret'));",
    "t('parent', () => parent.document.title);",
    "t('top', () => top.location.href);",
    "fetch('/robots.txt').then(() => console.log('fetch: worked'), () => console.log('fetch: blocked'));",
    "console.log('origin: ' + self.origin);",
  ].join('\n'));
  await page.getByTestId('pg-run').click();
  const out = page.getByTestId('pg-out');
  await expect(out).toContainText('fetch: blocked', { timeout: 20_000 });
  const text = await out.innerText();
  expect(text).toContain('cookie: blocked');
  expect(text).toContain('storage: blocked');
  expect(text).toContain('parent: blocked');
  expect(text).toContain('top: blocked');
  expect(text).toContain('origin: null');
  expect(text).not.toContain('cookie-value');
  expect(text).not.toContain('storage-value');
  await expect(page.getByTestId('pg-frame')).toHaveAttribute('sandbox', 'allow-scripts');
  expect(await page.evaluate(() => window.__csp)).toEqual([]); // nothing on the playground page itself was blocked
});

test('messages that are not from the preview frame are ignored', async ({ page }) => {
  await open(page);
  await page.getByTestId('pg-run').click(); // the web starter: a frame exists now
  await expect(page.getByTestId('pg-status')).toBeVisible({ timeout: 20_000 });
  await page.evaluate(() => {
    window.postMessage({ type: 'nm7-console', level: 'log', text: 'FORGED-SELF' }, '*'); // this page itself
    const f = document.createElement('iframe'); // another sandboxed frame (also origin "null"), not ours
    f.setAttribute('sandbox', 'allow-scripts');
    f.srcdoc = "<script>parent.postMessage({ type: 'nm7-console', level: 'log', text: 'FORGED-FRAME' }, '*');</" + 'script>';
    document.body.appendChild(f);
  });
  await page.waitForTimeout(1500);
  const text = await page.getByTestId('pg-out').innerText();
  expect(text).not.toContain('FORGED');
});

test('JavaScript worker: locked down, input box, and killed on an endless loop', async ({ page }) => {
  await open(page);
  await page.getByTestId('pg-language').selectOption('javascript');
  await expect(page.getByTestId('pg-editor')).toHaveAttribute('data-state', 'ready');
  await setCode(page, [
    "console.log('kinds', typeof fetch, typeof XMLHttpRequest, typeof WebSocket, typeof indexedDB, typeof caches, typeof BroadcastChannel, typeof importScripts, typeof Worker);",
    "console.log('name', prompt());",
    "console.log('sum', [1, 2, 3].reduce((a, b) => a + b, 0));",
  ].join('\n'));
  await page.getByTestId('pg-stdin').fill('Ravi');
  await page.getByTestId('pg-run').click();
  const out = page.getByTestId('pg-out');
  await expect(out).toContainText('sum 6', { timeout: 20_000 });
  const text = await out.innerText();
  expect(text).toContain('kinds undefined undefined undefined undefined undefined undefined undefined undefined');
  expect(text).toContain('name Ravi');
  await expect(page.getByTestId('pg-status')).toContainText('Ran in');

  await setCode(page, 'while (true) {}');
  const t0 = Date.now();
  await page.getByTestId('pg-run').click();
  await expect(page.getByTestId('pg-status')).toContainText('Stopped after 10 seconds', { timeout: 20_000 });
  expect(Date.now() - t0).toBeLessThan(15_000);
  await expect(page.getByTestId('pg-run')).toBeVisible(); // the page still works
  expect(await page.evaluate(() => window.__csp)).toEqual([]);
});

test('TypeScript and React run', async ({ page }) => {
  await open(page);
  await page.getByTestId('pg-language').selectOption('typescript');
  await page.getByTestId('pg-run').click();
  await expect(page.getByTestId('pg-out')).toContainText("Asha's average: 85.0", { timeout: 30_000 });
  await page.getByTestId('pg-language').selectOption('react');
  await page.getByTestId('pg-run').click();
  const frame = page.frameLocator('[data-testid="pg-frame"]');
  await expect(frame.getByRole('heading', { name: 'Hello, React' })).toBeVisible({ timeout: 30_000 });
  await frame.getByRole('button', { name: 'Clicked 0 times' }).click();
  await expect(frame.getByRole('button', { name: 'Clicked 1 times' })).toBeVisible();
  expect(await page.evaluate(() => window.__csp)).toEqual([]);
});

test('Python (Pyodide, self-hosted): input, pandas, a Matplotlib picture, locked down, killed on an endless loop', async ({ page }) => {
  test.setTimeout(240_000);
  await open(page);
  await page.getByTestId('pg-language').selectOption('python');
  await page.getByTestId('pg-stdin').fill('Priya');
  await page.getByTestId('pg-run').click();
  const out = page.getByTestId('pg-out');
  await expect(out).toContainText('Hello, Priya!', { timeout: 180_000 });
  await expect(page.getByTestId('pg-status')).toBeVisible({ timeout: 120_000 });
  await expect(out).toContainText('Average: 85.33');
  await expect(out.locator('img.pg-img')).toHaveCount(1);
  expect(await out.locator('img.pg-img').getAttribute('src')).toMatch(/^data:image\/png;base64,/);
  await setCode(page, 'import js\nprint("fetch", js.fetch, "idb", js.indexedDB)\nimport sklearn, numpy\nprint("sklearn", sklearn.__version__)');
  await page.getByTestId('pg-run').click();
  await expect(out).toContainText('sklearn 1.', { timeout: 180_000 });
  expect(await out.innerText()).toContain('fetch None idb None');
  await setCode(page, 'while True:\n    pass');
  await page.getByTestId('pg-run').click();
  await expect(page.getByTestId('pg-status')).toContainText('Stopped after 10 seconds', { timeout: 120_000 });
  expect(await page.evaluate(() => window.__csp)).toEqual([]);
});

test('SQL: SQLite and PostgreSQL run on the sample tables', async ({ page }) => {
  test.setTimeout(180_000);
  await open(page);
  await page.getByTestId('pg-language').selectOption('sqlite');
  await page.getByTestId('pg-run').click();
  const out = page.getByTestId('pg-out');
  await expect(out.locator('table.pg-table')).toHaveCount(2, { timeout: 60_000 });
  await expect(out).toContainText('Hyderabad');
  await page.getByTestId('pg-language').selectOption('postgres');
  await page.getByTestId('pg-run').click();
  await expect(out.locator('table.pg-table')).toHaveCount(2, { timeout: 120_000 });
  await expect(out).toContainText('Seq Scan on students');
  await expect(out).toContainText('Flipkart');
  await setCode(page, 'WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r) SELECT count(*) FROM r;');
  await page.getByTestId('pg-run').click();
  await expect(page.getByTestId('pg-status')).toContainText('Stopped after 10 seconds', { timeout: 60_000 });
  expect(await page.evaluate(() => window.__csp)).toEqual([]);
});
