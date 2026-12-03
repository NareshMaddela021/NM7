// Chrome Web Store screenshots for the Nm7 Apply helper (docs/extension/<version>/), 1280 x 800, device scale 1.
// The helper's real popup and welcome pages are served from extension/ by a small local server and drawn with
// Playwright's Chromium; chrome.* is a stub with made-up data (a demo company and the review account's made-up
// person), so nothing is sent anywhere. Run from frontend/:  node scripts/extension-screenshots.mjs
import { createServer } from 'node:http';
import { mkdirSync, readFileSync } from 'node:fs';
import { dirname, extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const EXT = join(ROOT, 'extension');
const VERSION = JSON.parse(readFileSync(join(EXT, 'manifest.json'), 'utf8')).version;
const OUT = join(ROOT, 'docs', 'extension', VERSION.split('.').slice(0, 2).join('.'));
const URL_WD = 'https://acme-demo.wd3.myworkdayjobs.com/en-US/careers/login';
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png' };

// a made-up company's "Create account" page, with the real popup in a frame where Chrome draws it
const stage = (state, filled) => `<!doctype html><html><head><meta charset="utf-8"><style>
  body { margin: 0; font: 15px/1.45 system-ui, sans-serif; background: #e5e7eb; color: #111827; }
  .bar { height: 56px; background: #f3f4f6; border-bottom: 1px solid #d1d5db; display: flex; align-items: center; padding: 0 16px; gap: 12px; }
  .url { flex: 1; background: #fff; border: 1px solid #d1d5db; border-radius: 20px; padding: 8px 16px; color: #374151; }
  .ext { width: 28px; height: 28px; border-radius: 6px; background: #111827; color: #fff; font-weight: 700; display: grid; place-items: center; font-size: 12px; }
  .page { position: absolute; top: 57px; left: 0; right: 0; bottom: 0; background: #fff; }
  .card { width: 440px; margin: 56px 0 0 120px; border: 1px solid #e5e7eb; border-radius: 12px; padding: 28px; box-shadow: 0 1px 3px rgba(0,0,0,.06); }
  h1 { font-size: 22px; margin: 0 0 4px; } p { margin: 0 0 18px; color: #4b5563; }
  label { display: block; font-size: 14px; margin: 12px 0 4px; } input[type=text], input[type=password] { width: 100%; box-sizing: border-box; padding: 10px 12px; border: 1px solid #9ca3af; border-radius: 6px; font: inherit; }
  .tick { display: flex; gap: 8px; align-items: center; margin-top: 14px; font-size: 14px; } button.go { margin-top: 18px; padding: 10px 18px; border: 0; border-radius: 6px; background: #1f2937; color: #fff; font: inherit; }
  .pop { position: absolute; top: 52px; right: 16px; width: 380px; height: 660px; border: 0; border-radius: 10px; box-shadow: 0 10px 30px rgba(0,0,0,.25); background: #fff; }
</style><script>window.__STATE = ${JSON.stringify(state)};</script></head><body>
<div class="bar"><span class="url">${URL_WD.replace('https://', '')}</span><span class="ext">Nm7</span></div>
<div class="page"><div class="card">
  <h1>Acme Demo Careers</h1><p>Create an account to apply. (A made-up company.)</p>
  <label for="email">Email Address</label><input id="email" type="text" value="${filled ? 'priya.k3m9@apply.nm7.si' : ''}">
  <label for="pw">Password</label><input id="pw" type="password" value="${filled ? 'Kp7xQ2mvR9tW4zA8' : ''}">
  <label for="pw2">Verify New Password</label><input id="pw2" type="password" value="${filled ? 'Kp7xQ2mvR9tW4zA8' : ''}">
  <div class="tick"><input type="checkbox" id="terms"><label for="terms" style="margin:0">I agree to the terms</label></div>
  <button class="go" type="button">Create Account</button>
</div></div>
<iframe class="pop" src="/popup.html" title="Nm7 Apply helper"></iframe></body></html>`;

const STUB = () => {
  if (window === window.top || !window.top.__STATE) return;
  const S = window.top.__STATE;
  window.chrome = {
    runtime: { lastError: null, sendMessage: (m, cb) => setTimeout(() => cb(S.replies[m.type] || {}), 0) },
    tabs: { query: async () => [{ id: 1, url: S.url }], create() {} },
    scripting: { executeScript: async (o) => (o.func ? (S.results || []).map((result) => ({ result })) : []) },
    permissions: { contains: async () => false, request: async () => false },
  };
};

const me = { firstName: 'Priya', missReports: false, sitePassword: true };
const base = { status: { paired: true, me }, kits: { items: [] }, 'tab-state': { state: null } };
const SHOTS = [
  { name: '1-account-page', state: { url: URL_WD, replies: base } },
  { name: '2-filled', click: 'Fill email and password', filled: true, state: { url: URL_WD, results: [{ host: 'acme-demo.wd3.myworkdayjobs.com', system: 'workday', email: 1, password: 2, kept: 0, fields: 3 }],
    replies: { ...base, 'site-password': { address: 'priya.k3m9@apply.nm7.si', password: 'Kp7xQ2mvR9tW4zA8' }, 'site-used': { ok: true } } } },
  { name: '3-locked', click: 'Fill email and password', state: { url: URL_WD,
    replies: { ...base, 'site-password': { error: 'Unlock your saved password on nm7.si first (Integrations, then Saved password). It stays unlocked for 5 minutes.' } } } },
  { name: '4-pairing', state: { url: URL_WD, replies: { status: { paired: false } } } },
];

const server = createServer((req, res) => {
  const path = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (path.startsWith('/stage/')) { res.setHeader('Content-Type', 'text/html'); return res.end(server.pages[path.slice(7)] || ''); }
  const file = normalize(join(EXT, path));
  if (!file.startsWith(EXT)) { res.statusCode = 403; return res.end(); }
  try { res.setHeader('Content-Type', TYPES[extname(file)] || 'application/octet-stream'); res.end(readFileSync(file)); } catch { res.statusCode = 404; res.end(); }
});
server.pages = {};
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const origin = `http://127.0.0.1:${server.address().port}`;
mkdirSync(OUT, { recursive: true });
// CHROMIUM_PATH: an installed Chromium when Playwright's own download is a different build
const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, colorScheme: 'light' });
await ctx.addInitScript(STUB);
const page = await ctx.newPage();
for (const s of SHOTS) {
  server.pages[s.name] = stage(s.state, s.filled);
  await page.goto(`${origin}/stage/${s.name}`);
  const pop = page.frameLocator('iframe.pop');
  await pop.locator('#app button, #app input').first().waitFor();
  if (s.click) { await pop.getByRole('button', { name: s.click }).click(); await page.waitForTimeout(150); }
  await page.screenshot({ path: join(OUT, `${s.name}.png`) });
}
await page.goto(`${origin}/welcome.html`);
await page.screenshot({ path: join(OUT, '5-welcome.png') });
await browser.close();
server.close();
console.log(`screenshots in ${OUT}`);
