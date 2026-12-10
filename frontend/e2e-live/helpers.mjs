// Helpers for the live tests: seed data through the backend, read emailed codes from the API log, TOTP codes.
import { execFileSync } from 'node:child_process';
import { createHmac } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { ME_BUILDER } from '../src/lib/dashPaths.js';

const here = dirname(fileURLToPath(import.meta.url));
const backend = join(here, '..', '..', 'backend');
export const API = 'http://localhost:8001';
export const PASSWORD = 'Strong-pass-123';
/**
 * CI splits the suite over 5 runners (e2e.yml "live", --shard=i/5). Each shard has its own database (E2E_DB, e.g.
 * nm7_s3_e2e; api.sh starts the API on the same one) and its own test emails (s3-...), so no two shards share data.
 * Locally neither is set: nm7_e2e and no prefix, as before.
 */
export const SHARD = process.env.E2E_SHARD || '';
export const DB = process.env.E2E_DB || 'nm7_e2e';
if (!DB.endsWith('_e2e')) throw new Error(`E2E_DB must end with _e2e (got ${DB})`);

export function seed(...args) {
  const out = execFileSync('uv', ['run', 'python', '-m', 'tests.e2e_seed', ...args], {
    cwd: backend,
    env: { ...process.env, MONGODB_DB: DB, SECRET_KEY: 'e2e-only-secret', ENCRYPTION_KEY: '', APP_ENV: 'dev', MONGODB_URI: process.env.TEST_MONGODB_URI || 'mongodb://127.0.0.1:27017/?replicaSet=rs0' },
  }).toString();
  return JSON.parse(out.trim().split('\n').pop());
}

/** Telugu and Hindi are hidden unless Admin shows them (item 41): specs about them turn them on, then off again. */
export function teluguHindi(test) {
  test.beforeAll(() => seed('site-langs', 'on'));
  test.afterAll(() => seed('site-langs', 'off'));
}

let n = 0;
/** A unique email per test run (and per shard in CI). */
export const email = (who) => `${who}-${SHARD ? `s${SHARD}-` : ''}${Date.now().toString(36)}-${(n += 1)}@example.com`;

/** The last 6-digit code emailed to `to` (dev mode prints emails into the API log). */
export function lastCode(to) {
  const log = readFileSync(join(here, '.api.log'), 'utf8');
  const parts = log.split('EMAIL to ').filter((p) => p.startsWith(to));
  const m = parts.length && parts[parts.length - 1].match(/\b(\d{6})\b/);
  if (!m) throw new Error(`no code for ${to}`);
  return m[1];
}
/** Every email sent to `to`, as text. */
export const emailsTo = (to) => readFileSync(join(here, '.api.log'), 'utf8').split('EMAIL to ').filter((p) => p.startsWith(to));

/** RFC 6238 code for a base32 secret (what an authenticator app shows). */
export function totp(secret, at = Date.now()) {
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  let bits = '';
  for (const c of secret.replace(/=+$/, '')) bits += alphabet.indexOf(c).toString(2).padStart(5, '0');
  const key = Buffer.from(bits.match(/.{8}/g).map((b) => parseInt(b, 2)));
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(at / 30000)));
  const h = createHmac('sha1', key).update(counter).digest();
  const o = h[h.length - 1] & 15;
  return String((h.readUInt32BE(o) & 0x7fffffff) % 1e6).padStart(6, '0');
}

/** Signs in through the page. */
export async function login(page, mail, password = PASSWORD) {
  await page.goto('/login');
  await page.getByLabel('Email').fill(mail);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Sign in' }).click();
}

/**
 * Opens the builder's editor (history state open: 'build', as the app's own Open builder does). A signed-in customer
 * is sent from /builder to the dashboard copy /me/builder (PR G, App.jsx DashRedirect) once the app knows who is signed
 * in; the state is set only after that, so the redirect cannot drop it. Visitors and other accounts stay on /builder.
 */
export async function openBuildEditor(page, { reload = true } = {}) {
  await page.goto('/builder');
  const role = await page.evaluate(async (base) => {
    try { const r = await fetch(`${base}/api/auth/me`, { credentials: 'include' }); return r.ok ? (await r.json()).role : ''; } catch { return ''; }
  }, API);
  if (role === 'customer') await page.waitForURL((u) => u.pathname === ME_BUILDER);
  await page.evaluate(() => window.history.replaceState({ usr: { open: 'build' }, key: 'x' }, ''));
  if (reload) await page.reload();
}

/** Admin two-step sign in. */
export async function adminLogin(page, mail, secret, password = PASSWORD) {
  await page.goto('/admin/login');
  await page.getByLabel('Work email').fill(mail);
  await page.getByLabel('Password').fill(password);
  await page.getByRole('button', { name: 'Continue' }).click();
  await page.getByLabel('Authenticator code').fill(totp(secret));
  await page.getByRole('button', { name: 'Verify & open admin' }).click();
  await page.waitForURL(/\/admin/);
}

/** A member made through the API: a verified account, one resume ("r1"), joined to the group with `code`. */
export async function apiMember(playwright, mail, name, code, fields = {}, data = null, joinExtra = {}) {
  seed('customer', mail, name, PASSWORD);
  const api = await playwright.request.newContext({ baseURL: API, extraHTTPHeaders: { Origin: 'http://localhost:5182' } });
  const ok = async (r) => { if (!r.ok()) throw new Error(`${r.url()} ${r.status()} ${await r.text()}`); return r.json(); };
  await ok(await api.post('/api/auth/login', { data: { email: mail, password: PASSWORD } }));
  const resume = data || { // the shape the builder saves (every section present)
    personal: { name, email: mail, phone: '+91 98765 43210', headline: 'ITI Electrician', location: 'Guntur', level: 'Fresher (0–1 yr)' },
    summary: '', edu: [{ institution: 'Govt ITI Guntur', degree: 'ITI Electrician', field: '', from: '', to: '', current: false, grade: '' }],
    skillGroups: [{ id: 'core', label: 'Skills', value: 'Wiring, Panel fitting' }],
    exp: [{ company: 'Shown Co', role: 'Apprentice', links: [] }, { company: 'Hidden Co', role: 'Helper', off: true, links: [] }],
    proj: [], certs: [], ach: [], custom: [], langs: [{ name: 'Telugu', level: 'Native' }], hobbies: '', strengths: '',
    pinfo: {}, links: {}, hidden: {}, titles: {}, showPhoto: false,
  };
  await ok(await api.post('/api/me/resumes', { data: { id: 'r1', name: 'Main', data: resume, active: true } }));
  const m = await ok(await api.post('/api/me/groups/join', { data: { code, consent: true, fields, resumeId: 'r1', ...joinExtra } }));
  return { api, membership: m };
}

/** All the text in a PDF (pdf.js), page by page. */
export async function pdfText(bytes) {
  const pdfjs = await import('pdfjs-dist/legacy/build/pdf.mjs');
  const doc = await (pdfjs.default || pdfjs).getDocument({ data: new Uint8Array(bytes), isEvalSupported: false, verbosity: 0 }).promise;
  const pages = [];
  for (let p = 1; p <= doc.numPages; p++) pages.push((await (await doc.getPage(p)).getTextContent()).items.map((i) => i.str).join(' '));
  return pages;
}

/**
 * A guest whose browser draft is a filled-in test person (same text as the sample resume, but none of the values
 * only the sample has, so it is the person's own data). The builder no longer starts from the sample, so tests that
 * need a full resume start from this one. Set before every page load, only while no draft exists yet.
 */
export const TEST_PERSON = JSON.parse(readFileSync(join(here, 'testPerson.json'), 'utf8'));
export async function asTestPerson(page, patch = {}) {
  await page.addInitScript(([d]) => {
    try {
      localStorage.setItem('nm7-sample-drafts-cleared', '1');
      if (!localStorage.getItem('asuraa-builder-draft-v6')) localStorage.setItem('asuraa-builder-draft-v6', JSON.stringify(d));
    } catch { /* storage blocked */ }
  }, [{ ...TEST_PERSON, ...patch }]);
}

/** A downloaded QR PNG: { width, height, text } (pngjs decodes the file, jsQR reads the code). */
export async function readQrPng(bytes) {
  const { PNG } = await import('pngjs');
  const jsQR = (await import('jsqr')).default;
  const png = PNG.sync.read(Buffer.from(bytes));
  const found = jsQR(new Uint8ClampedArray(png.data), png.width, png.height);
  return { width: png.width, height: png.height, text: found?.data || null, corner: [...png.data.subarray(0, 4)] };
}
/** Fails the page's fetch() of any data: URL (the site's CSP blocks those); returns a getter for what was tried. */
export async function watchDataFetches(page) {
  await page.addInitScript(() => {
    window.__dataFetches = [];
    const orig = window.fetch;
    window.fetch = (input, ...rest) => {
      const u = typeof input === 'string' ? input : input?.url || '';
      if (u.startsWith('data:')) { window.__dataFetches.push(u.slice(0, 30)); return Promise.reject(new TypeError('Failed to fetch (data: URL)')); }
      return orig(input, ...rest);
    };
  });
  return () => page.evaluate(() => window.__dataFetches || []);
}

/**
 * A resume / cover letter download: the click opens "Check before you download" (the print preview and checklist,
 * components/PrintCheck.jsx); this presses its Download button. Downloads that skip the check (a shared link, an
 * organization copy) go straight through. Returns [file] like Promise.all([waitForEvent('download'), click()]).
 */
export async function downloadThrough(page, click, opts = {}) {
  const dl = page.waitForEvent('download', { timeout: 30_000, ...opts });
  const btn = page.getByTestId('check-download');
  const pass = Promise.race([dl.then(() => 'file', () => 'file'), btn.waitFor({ state: 'visible', timeout: opts.timeout || 30_000 }).then(() => 'check', () => 'none')])
    .then((w) => (w === 'check' ? btn.click() : undefined));
  const [file] = await Promise.all([dl, click(), pass]);
  return [file];
}

/** A made-up network address for API calls that set up test data (e.g. company sign-ups), so the per-network daily
 * limits only count what a spec is actually testing. Our API reads the address the proxy passes on. */
let nets = 0;
export const ownNetwork = () => ({ 'x-forwarded-for': `10.250.${(nets += 1) % 250}.${(Date.now() % 250) + 1}` });
