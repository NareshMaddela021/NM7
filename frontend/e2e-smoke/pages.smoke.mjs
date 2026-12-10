// Every page of the live site, by area, desktop + 390 px (the projects in playwright.smoke.config.mjs). One test per
// page, so the report counts pages. Signed-in areas reuse the browser state saved by setup.smoke.mjs and are skipped
// when there are no live admin secrets. The test names start with the area: public, seeker, student, company,
// college, admin.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from '@playwright/test';
import { STATE, checkPage } from './common.mjs';

const PUBLIC = ['/', '/jobs', '/salaries', '/templates', '/builder', '/linkedin', '/for-companies', '/for-orgs', '/pricing', '/grievance', '/login', '/signup',
  '/forgot-password', '/admin/login', '/terms', '/privacy', '/refund-policy', '/delivery-policy', '/expert-terms', '/company-terms', '/contact', '/blog', '/status',
  '/accessibility', '/partners', '/partner', '/recruiter', '/new-home', '/old-home'];
// a detail page of each kind, found from its list page: [list, link pattern]
const DETAILS = [['/jobs', /^\/jobs\/[^/?#]+$/], ['/salaries', /^\/salaries\/[^/?#]+$/], ['/blog', /^\/blog\/(?!category\/)[^/?#]+\/?$/], ['/jobs', /^\/companies\/[^/?#]+$/]];
const ME = ['', 'orders', 'messages', 'profile', 'certificates', 'resumes', 'ats', 'covers', 'jobs', 'auto-apply', 'hire', 'skill-checks', 'roles', 'learn',
  'practice', 'offer-check', 'feedback', 'programs', 'guidance', 'progress', 'share', 'groups', 'launch', 'payments', 'upgrade', 'settings', 'help', 'drive', 'alumni'];
const STUDENT = ['/me', '/me/auto-apply/v2', '/me/progress', '/me/jobs', '/me/groups', '/me/resumes'];
const COMPANY_TABS = ['Overview', 'Jobs', 'Applicants', 'Hire now', 'Internships & projects', 'Talent pool', 'Team', 'Company page', 'Settings', 'Security', 'Activity'];
const COLLEGE = ['', '/dashboard', '/resumes', '/drives', '/offers', '/kiosks', '/recruiters', '/branding', '/billing', '/team', '/alumni', '/reviewers', '/activity'];
const ADMIN = ['', 'orders', 'experts', 'refunds', 'payments', 'customers', 'quality', 'reports', 'settings', 'automation', 'team', 'orgs', 'shared-resumes',
  'plans', 'billing-settings', 'org-invoices', 'partners', 'codes', 'courses', 'college-groups', 'stories', 'jobs', 'companies',
  'auto-apply', 'skill-tests', 'learn-paths', 'programs', 'joining-reports'];

const info = () => { try { return JSON.parse(readFileSync(join(STATE, 'info.json'), 'utf8')); } catch { return { demos: {} }; } };
const state = (name) => join(STATE, `${name}.json`);
/** A signed-in area: skipped (with the reason) when its demo couldn't be opened. */
function area(name, who, list, toPath = (p) => p, extra = {}) {
  test.describe(name, () => {
    test.use({ storageState: state(who) }); // setup.smoke.mjs always writes this file (empty when the demo didn't open)
    for (const p of list) {
      test(`${name} › ${typeof p === 'string' ? p || '(home)' : p.title}`, async ({ page }) => {
        const i = info();
        const d = who === 'admin' ? { ok: i.admin } : i.demos[who];
        test.skip(!d?.ok, i.adminError ? `admin sign-in failed: ${i.adminError}` : d?.error ? `demo not opened: ${d.error}` : 'no live admin secrets');
        if (typeof p === 'string') await checkPage(page, toPath(p, d), { signedIn: true, ...extra });
        else await p.run(page, d);
      });
    }
  });
}

test.describe('public', () => {
  for (const p of PUBLIC) test(`public › ${p}`, async ({ page }) => { await checkPage(page, p); });
  for (const [list, re] of DETAILS) {
    test(`public › a ${re.source.split('\\/')[1]} detail page`, async ({ page }) => {
      await page.goto(list); await page.waitForLoadState('networkidle', { timeout: 20_000 }).catch(() => {});
      const href = await page.evaluate((src) => [...document.querySelectorAll('a[href]')].map((a) => a.getAttribute('href')).find((h) => new RegExp(src).test(h)), re.source);
      test.skip(!href, `no link on ${list} matched (nothing published yet)`);
      await checkPage(page, href);
    });
  }
  test('public › every link in the header and footer menus', async ({ page }) => {
    const links = new Set(await checkPage(page, '/'));
    for (const p of ['/jobs', '/for-companies', '/for-orgs']) (await checkPage(page, p)).forEach((l) => links.add(l));
    const todo = [...links].map((l) => l.split('#')[0]).filter((l) => l && !PUBLIC.includes(l) && !/^\/(api|me|admin(?!\/login)|company|org\/|expert)/.test(l));
    const bad = [];
    for (const l of [...new Set(todo)]) { try { await checkPage(page, l); } catch (e) { bad.push(`${l}: ${e.message.split('\n').find((x) => x.includes('"')) || 'failed'}`); } }
    if (bad.length) throw new Error(`menu links that fail:\n${bad.join('\n')}`);
  });
});

// The live API (Render): healthy, and the vetting and Daily report endpoints exist (signed out they answer 401/403,
// never 404).
const API = process.env.SMOKE_API || 'https://nm7-api.onrender.com';
test('public › API health and the vetting endpoints', async ({ request }) => {
  const { expect } = await import('@playwright/test');
  expect((await request.get(`${API}/health`, { timeout: 60_000 })).status()).toBe(200);
  for (const p of ['/api/admin/vetting/stats', '/api/admin/vetting/queue', '/api/me/skill-checks', '/api/me/skill-checks/access']) {
    const r = await request.get(`${API}${p}`, { timeout: 30_000 });
    expect([401, 403], `${p} answered ${r.status()}`).toContain(r.status());
  }
  // Admin → Daily report (read, Refresh now) and the job collector's run report (needs the collector's key)
  for (const [m, p] of [['get', '/api/admin/daily-report'], ['post', '/api/admin/daily-report/refresh'], ['post', '/api/jobs/collector/run-report']]) {
    const r = await request[m](`${API}${p}`, { timeout: 30_000, ...(m === 'post' ? { data: {} } : {}) });
    expect([401, 403], `${m.toUpperCase()} ${p} answered ${r.status()}`).toContain(r.status());
  }
});

// No WhatsApp payments anywhere (WhatsApp is for support chat and sharing only). With payments off (no Razorpay keys
// on the live API yet) /pricing says "Payments coming soon"; once the keys are added it must not.
test('public › no WhatsApp payment text and pay buttons say Payments coming soon (or no prices while hidden)', async ({ page, request }) => {
  test.setTimeout(180_000);
  const { expect } = await import('@playwright/test');
  const WA_PAY = /pay (on|via|through) whatsapp|buy on whatsapp|whatsapp pay/i;
  for (const p of ['/', '/pricing', '/builder', '/linkedin', '/for-orgs', '/for-companies']) {
    await page.goto(p);
    await page.waitForLoadState('networkidle', { timeout: 20_000 }).catch(() => {});
    const text = await page.locator('body').innerText();
    expect(text, `${p} mentions WhatsApp payments`).not.toMatch(WA_PAY);
    const payLinks = await page.locator('a[href*="wa.me"]').evaluateAll((as) => as.map((a) => a.textContent || '').filter((x) => /pay|buy/i.test(x)));
    expect(payLinks, `${p} has a wa.me link to pay or buy`).toEqual([]);
  }
  const r = await request.get(`${API}/api/public/payment-mode`, { timeout: 60_000 });
  expect(r.ok()).toBe(true);
  const { mode } = await r.json();
  const prices = await (await request.get(`${API}/api/public/prices`, { timeout: 60_000 })).json();
  await page.goto('/pricing');
  await page.waitForLoadState('networkidle', { timeout: 20_000 }).catch(() => {});
  if (prices.visible === false) { // free for now (Admin > Settings > Pricing visible is off): no prices at all
    await expect(page.getByTestId('pricing-free')).toBeVisible({ timeout: 20_000 });
    for (const p of ['/pricing', '/linkedin', '/for-orgs']) { // pages that showed prices (job cards elsewhere show salaries)
      await page.goto(p);
      await page.waitForLoadState('networkidle', { timeout: 20_000 }).catch(() => {});
      expect(await page.locator('main').innerText(), `${p} shows a price while prices are hidden`).not.toMatch(/₹\s?\d/);
    }
    return;
  }
  const soon = page.getByText('Payments coming soon', { exact: true });
  if (mode === 'off') await expect(soon.first()).toBeVisible({ timeout: 20_000 });
  else await expect(soon).toHaveCount(0);
});

area('seeker', 'seeker', ME.map((s) => `/me${s ? `/${s}` : ''}`).concat(['/builder']), (p) => p, { allow: ['/api/me/offer', '/api/me/drive'] });
area('student', 'student', STUDENT);
area('student', 'easy', ['/me/simple']);
// Courses, Try it: the code editor is visible and over 150 px tall on a SQL and a DSA lesson (it once collapsed to
// 5 px on every lesson, hiding the starter query). Step through is marked done in this browser only so Try it opens.
area('student', 'student', ['sql/sql-1-1', 'dsa/dsa-1-1'].map((l) => ({
  title: `/me/courses/${l}: Try it editor is visible`,
  run: async (page) => {
    const { expect } = await import('@playwright/test');
    await checkPage(page, `/me/courses/${l}`, { signedIn: true });
    await page.evaluate((id) => { try { const k = 'nm7-lesson-steps-v1'; const m = JSON.parse(localStorage.getItem(k) || '{}'); m[id] = { ...m[id], watched: true }; localStorage.setItem(k, JSON.stringify(m)); } catch { /* blocked */ } }, l.split('/')[1]);
    await page.reload();
    await page.getByTestId('cx-part-try').click({ timeout: 30_000 });
    const box = page.locator('.cx-try .pg-editor-box');
    await expect(page.locator('.cx-try .pg-editor[data-state="ready"]')).toHaveCount(1, { timeout: 60_000 });
    expect((await box.boundingBox())?.height || 0, `${l} Try it editor height`).toBeGreaterThan(150);
  },
})));
area('company', 'company', ['/company', ...COMPANY_TABS.map((t) => ({
  title: `/company tab ${t}`,
  run: async (page) => {
    await checkPage(page, '/company', { signedIn: true });
    const { expect } = await import('@playwright/test');
    const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('response', (r) => { if (r.url().includes('/api/') && r.status() >= 500) errs.push(`API ${r.status()} ${r.url()}`); });
    await page.getByRole('tab', { name: t, exact: true }).click({ timeout: 15_000 });
    await page.waitForLoadState('networkidle', { timeout: 20_000 }).catch(() => {});
    await page.waitForTimeout(500);
    expect(errs, `tab ${t}`).toEqual([]);
    expect((await page.locator('main').innerText()).trim().length, `tab ${t} is not blank`).toBeGreaterThan(40);
  },
}))]);
area('college', 'college', COLLEGE, (p, d) => `${d?.base || '/org'}${p}`);
area('admin', 'admin', ADMIN.map((s) => `/admin${s ? `/${s}` : ''}`));
// Vetting V2 on the live site: Admin → Skill checks lists the 50 roles, every one with its question bank loaded, and
// the Launch switch says whether the new skill checks are hidden (the default) or live for everyone.
area('admin', 'admin', [{
  title: '/admin/skill-tests: 50 roles with banks, Launch state',
  run: async (page) => {
    const { expect } = await import('@playwright/test');
    await checkPage(page, '/admin/skill-tests', { signedIn: true });
    const roles = page.getByTestId('st-skills').locator('optgroup[label="The 50 roles"] option');
    await expect(roles).toHaveCount(50, { timeout: 30_000 });
    await expect.poll(async () => (await roles.allInnerTexts()).filter((x) => / questions · /.test(x)).length, { timeout: 60_000 }).toBe(50);
    if (await page.getByTestId('vl-card').count()) await expect(page.getByTestId('vl-state')).toContainText(/Hidden|Live for everyone/); // owners only
  },
}]);
