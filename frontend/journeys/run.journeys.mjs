// The user journeys (playwright.journeys.config.mjs): one test per sampled test user. Each signs in with a fresh
// one-time link from Admin > Settings > Test users, at a desktop size and then a 390 px phone, and walks every journey
// in flows.mjs in its own tab. A journey that fails is written down (steps, problems, a screenshot) and the next one
// runs; the report (report.mjs) is made from the files written here. The test itself only fails when the run must
// stop: a signed-in account is not the test user asked for (refused), or the setup is broken.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { request, test } from '@playwright/test';
import { scan } from '../e2e-smoke/journeys-common.mjs';
import { JOURNEYS } from './flows.mjs';
import { hide, notTestUserAccount, settings, testUserId } from './lib.mjs';
import { ADMIN_STATE, RESULTS, SAMPLE_FILE, SHOTS } from './paths.mjs';

const SIZES = [
  ['desktop', { viewport: { width: 1280, height: 900 } }],
  ['phone', { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }],
];
const JOURNEY_MS = 150_000;

// Writes the browser may send (method + path); every other POST / PUT / PATCH / DELETE is stopped before it leaves
// the browser and listed in the report. So no apply, send, approve-all, payment, email, erase or sign-out can happen.
const ALLOW = [
  /^POST \/api\/public\/demo-student$/, // the one-time sign-in
  /^POST \/api\/public\/events$/, // page-view counts
  /^(POST|PATCH|DELETE) \/api\/me\/resumes(\/[^/]+)?$/,
  /^PATCH \/api\/me\/profile$/,
  /^(PUT|POST) \/api\/me\/setup(\/[a-z-]+)*$/,
  /^(PUT|PATCH) \/api\/me\/job-profile$/,
  /^POST \/api\/me\/ats-checks$/,
  /^(POST|PATCH) \/api\/me\/applications(\/[^/]+)?$/, // the tracker's own rows (never /withdraw)
  /^POST \/api\/first-pick$/, // makes the pick and its kit (never /send)
  /^PUT \/api\/me\/auto-apply\/v2\/rules$/,
  /^POST \/api\/me\/auto-apply\/v2\/(consent|tracker\/seen|inbox\/read)$/,
];
const allowed = (m, p, approve) => ALLOW.some((r) => r.test(`${m} ${p}`))
  || (m === 'POST' && approve.has(p.match(/^\/api\/me\/auto-apply\/v2\/approve\/([^/]+)$/)?.[1]));

const IGNORE_CONSOLE = [/favicon/i, /google-analytics|googletagmanager|gtag/i, /^Failed to load resource:/i, /accounts\.google\.com/i, /ERR_BLOCKED_BY_CLIENT/];
const safe = (s) => s.replace(/[^a-z0-9-]+/gi, '_');
const plain = (s) => hide(String(s).replace(new RegExp(`${String.fromCharCode(27)}\\[[0-9;]*m`, 'g'), '')); // no colour codes, no tokens

class Skip extends Error {}
class StepFailed extends Error {}
class Refused extends Error {}

const cfg = settings();

for (let i = 0; i < cfg.size; i += 1) {
  test(`sample user ${i + 1}`, async ({ browser }) => {
    test.setTimeout(60 * 60_000);
    const sample = JSON.parse(readFileSync(SAMPLE_FILE, 'utf8'));
    const user = sample.users[i];
    test.skip(!user, 'fewer test users than the sample size');
    const { site, api } = sample;
    mkdirSync(RESULTS, { recursive: true });
    mkdirSync(SHOTS, { recursive: true });
    const out = { user: { n: user.n, kind: user.kind, years: user.years, resume: user.resume, role: user.role, city: user.city }, sizes: {} };
    const save = () => writeFileSync(join(RESULTS, `user-${String(user.n).padStart(3, '0')}.json`), JSON.stringify(out, null, 2));
    const call = (page, path) => page.evaluate(async ([base, p]) => {
      const r = await fetch(`${base}${p}`, { credentials: 'include' });
      const t = await r.text(); let b = t; try { b = JSON.parse(t); } catch { /* text */ }
      return { status: r.status, body: b };
    }, [api, path]);

    try {
      for (const [size, use] of SIZES) {
        const res = { signIn: null, journeys: [], blocked: [] };
        out.sizes[size] = res;
        const ctx = await browser.newContext({ ...use, baseURL: site, reducedMotion: 'reduce' });
        const approve = new Set();
        let current = null; // the journey running now (blocked writes are noted on it)
        await ctx.route((u) => u.href.startsWith(api) || u.pathname.startsWith('/api/'), async (route) => {
          const r = route.request();
          const m = r.method();
          if (m === 'GET' || m === 'HEAD' || m === 'OPTIONS') return route.continue();
          const p = new URL(r.url()).pathname;
          if (allowed(m, p, approve)) return route.continue();
          const line = `${m} ${p}`;
          res.blocked.push(line);
          current?.notes.push(`Stopped a write the journey does not need: ${line}`);
          return route.abort('blockedbyclient');
        });
        try {
          res.signIn = await signIn(ctx, user, { api, site, call });
          if (!res.signIn.ok) {
            for (const def of JOURNEYS) res.journeys.push({ id: def.id, name: def.name, status: 'failed', steps: [], problems: [`could not sign in: ${res.signIn.error}`], notes: [], screenshot: null, ms: 0 });
            continue;
          }
          for (const def of JOURNEYS) {
            if (sample.local && def.localSetup) await def.localSetup(user);
            const r = await runJourney(ctx, def, { user, size, api, call, approve, setCurrent: (x) => { current = x; } });
            res.journeys.push(r);
            save();
          }
        } finally {
          save();
          await ctx.close();
        }
      }
    } catch (e) {
      out.refused = e instanceof Refused ? hide(e.message) : undefined;
      out.error = hide(e.message);
      save();
      throw new Error(hide(e.message));
    }
  });
}

/** Signs this browser in as test user n with a fresh one-time link (5 minutes) from Admin. The link's token is
 * never printed: errors are passed through hide(). */
async function signIn(ctx, user, { api, site, call }) {
  const admin = await request.newContext({ baseURL: api, storageState: ADMIN_STATE, extraHTTPHeaders: { Origin: site } });
  let path;
  try {
    const r = await admin.post(`/api/admin/test-users/${user.n}/open`);
    if (!r.ok()) return { ok: false, error: `Admin could not make the sign-in link (${r.status()})` };
    const body = await r.json();
    if (body.user !== testUserId(user.n)) throw new Refused(`Refusing: the sign-in link is not for test user ${user.n}`);
    path = String(body.path || '');
    if (!/^\/demo-student#t=/.test(path)) return { ok: false, error: 'unexpected sign-in link' };
  } finally {
    await admin.dispose();
  }
  const page = await ctx.newPage();
  try {
    try {
      await page.goto(path, { waitUntil: 'domcontentloaded', timeout: 60_000 });
      await page.waitForURL((u) => u.pathname.startsWith('/me'), { timeout: 60_000 });
    } catch (e) {
      const why = await page.getByRole('alert').innerText({ timeout: 1000 }).catch(() => '');
      return { ok: false, error: hide(`${why || e.message.split('\n')[0]}`) };
    }
    const me = await call(page, '/api/auth/me');
    const why = notTestUserAccount(me.body, user.n);
    if (why) throw new Refused(`Refusing to go on: the signed-in account is not test user ${user.n} (${why})`);
    return { ok: true };
  } finally {
    await page.close();
  }
}

async function runJourney(ctx, def, { user, size, api, call, approve, setCurrent }) {
  const r = { id: def.id, name: def.name, status: 'passed', steps: [], problems: [], notes: [], screenshot: null, ms: 0 };
  setCurrent(r);
  const t0 = Date.now();
  const page = await ctx.newPage();
  page.on('dialog', (d) => { r.notes.push(`A browser dialog was dismissed: ${d.message().slice(0, 120)}`); d.dismiss().catch(() => {}); });
  page.on('console', (m) => { if (m.type() === 'error' && !IGNORE_CONSOLE.some((x) => x.test(m.text()))) r.problems.push(`console error: ${hide(m.text()).slice(0, 240)}`); });
  page.on('pageerror', (e) => r.problems.push(`page error: ${hide(e.message.split('\n')[0]).slice(0, 240)}`));
  page.on('requestfailed', (q) => {
    const t = q.failure()?.errorText || '';
    if ((q.url().startsWith(api) || q.url().includes('/api/')) && !/aborted|blockedbyclient|ERR_BLOCKED_BY_CLIENT/i.test(t)) r.problems.push(`API failed: ${q.method()} ${new URL(q.url()).pathname} ${t}`);
  });
  page.on('response', (q) => {
    if (!q.url().startsWith(api) || q.status() < 400) return;
    const line = `API ${q.status()}: ${q.request().method()} ${new URL(q.url()).pathname}`;
    if (q.status() >= 500) r.problems.push(line); else r.notes.push(line);
  });
  const j = {
    page, user, size,
    note: (s) => r.notes.push(s),
    skip: (why) => { throw new Skip(why); },
    allowApprove: (id) => approve.add(id),
    api: (path) => call(page, path),
    open: async (path, { notFoundOk = false } = {}) => {
      const res = await page.goto(path, { waitUntil: 'domcontentloaded', timeout: 60_000 });
      await page.waitForLoadState('networkidle', { timeout: 15_000 }).catch(() => {});
      if (notFoundOk) return;
      if (res && res.status() >= 400) throw new Error(`${path}: document ${res.status()}`);
      if (/Page not found/i.test(await page.title()) || await page.getByRole('heading', { name: /^(Page not found|404)/i }).count()) throw new Error(`${path} shows "Page not found"`);
    },
    step: async (name, fn) => {
      try {
        const v = await fn();
        r.steps.push({ name, ok: true });
        return v;
      } catch (e) {
        if (e instanceof Skip) throw e;
        r.steps.push({ name, ok: false, detail: plain(e.message.split('\n').filter(Boolean).slice(0, 12).join(' ')).slice(0, 1200) });
        throw new StepFailed(name);
      }
    },
  };
  let timer;
  try {
    const run = def.run(j);
    run.catch(() => {}); // after a time-out the journey may still be running in the closed tab
    await Promise.race([run, new Promise((_, no) => { timer = setTimeout(() => no(new Error(`timed out after ${(def.timeout || JOURNEY_MS) / 1000} s`)), def.timeout || JOURNEY_MS); })]);
  } catch (e) {
    if (e instanceof Skip) { r.status = 'skipped'; r.notes.unshift(e.message); } else {
      r.status = 'failed';
      if (!(e instanceof StepFailed)) r.problems.push(hide(e.message.split('\n')[0]).slice(0, 300));
    }
  } finally {
    clearTimeout(timer);
  }
  if (r.status !== 'skipped') {
    const s = await scan(page).catch(() => null);
    if (s?.overflow) r.problems.push(`scrolls sideways: ${s.overflow.scrollWidth}px wide in a ${s.overflow.clientWidth}px window (${s.overflow.wide.slice(0, 2).join(' | ')})`);
    if (s?.emoji?.length) r.notes.push(`icon or emoji characters in the text: ${s.emoji.slice(0, 3).map((e) => `${e.code} "${e.text}"`).join(' | ')}`);
    if (r.problems.length && r.status === 'passed') r.status = 'failed';
  }
  const file = `user-${String(user.n).padStart(3, '0')}-${size}-${safe(def.id)}.jpg`;
  if (await page.screenshot({ path: join(SHOTS, file), type: 'jpeg', quality: 55, timeout: 15_000 }).then(() => true, () => false)) r.screenshot = `shots/${file}`;
  r.ms = Date.now() - t0;
  r.url = (() => { try { return new URL(page.url()).pathname; } catch { return ''; } })();
  setCurrent(null);
  await page.close().catch(() => {});
  return r;
}
