// Runs only against a production build served with the vercel.json headers (CSP_CHECK=1): no CSP violations.
import { expect, test } from '@playwright/test';
import { PASSWORD, adminLogin, email, login, readQrPng, seed, downloadThrough, teluguHindi } from './helpers.mjs';

teluguHindi(test); // these tests are about Telugu / Hindi: shown for this file (item 41)

test.skip(!process.env.CSP_CHECK, 'needs the production build with headers (npm run test:e2e:csp)');

test('pages work under the Content-Security-Policy', async ({ page }) => {
  await page.addInitScript(() => { window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(`${e.violatedDirective} ${e.blockedURI}`)); });
  expect((await page.request.get('/nope')).status()).toBe(404); // unknown paths: real 404 (still shows the app)
  expect((await page.request.get('/robots.txt')).status()).toBe(200);
  expect((await page.request.get('/me/orders')).status()).toBe(200);
  // home: the language switch loads Noto Sans Telugu / Devanagari from Google Fonts; tap counters post to the API
  await page.goto('/old-home');
  await page.getByRole('group', { name: 'Language' }).getByRole('button', { name: 'తెలుగు' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toContainText('రెజ్యూమ్');
  await page.getByRole('group', { name: 'భాష' }).getByRole('button', { name: 'English' }).click();
  await page.waitForLoadState('networkidle');
  for (const path of ['/', '/pricing', '/privacy', '/contact', '/login', '/nope']) {
    await page.goto(path);
    await page.waitForLoadState('networkidle');
  }
  await expect(page.getByRole('heading', { name: 'This page doesn’t exist.' })).toBeVisible();
  const mail = email('csp');
  seed('customer', mail, 'Csp Check', PASSWORD);
  await login(page, mail);
  await page.waitForURL('**/me');
  await page.waitForLoadState('networkidle');
  await page.goto('/builder'); // downloads need an account
  await page.evaluate(() => window.history.replaceState({ usr: { open: 'build' }, key: 'x' }, ''));
  await page.reload();
  const [dl] = await downloadThrough(page, () => page.getByRole('button', { name: 'Download PDF' }).first().click());
  expect(dl.suggestedFilename()).toMatch(/\.pdf$/);
  const v = await page.evaluate(() => window.__csp);
  expect(v.filter((x) => !x.includes('eval'))).toEqual([]);
});

test('blog: pre-rendered static pages are served (not the app shell), real 404s, sitemap, and no CSP violations', async ({ page }) => {
  // the build pre-rendered the test posts (e2e-live/build-with-blog.mjs)
  const r = await page.request.get('/blog/ats-friendly-resume');
  expect(r.status()).toBe(200);
  const html = await r.text();
  expect(html).toContain('<title>How to make an ATS-friendly resume · Nm7</title>');
  expect(html).toContain('<link rel="canonical" href="https://nm7.si/blog/ats-friendly-resume" />');
  expect(html).toContain('ATS software reads your resume before a person does.');
  expect(html).toContain('"@type":"BlogPosting"');
  expect(r.headers()['content-security-policy']).toContain('https://*.graphassets.com');
  for (const p of ['/blog', '/blog/category/ats']) expect((await page.request.get(p)).status()).toBe(200);
  expect((await page.request.get('/blog/no-such-post')).status()).toBe(404);
  expect((await page.request.get('/blog/category/no-such-category')).status()).toBe(404);
  // /sitemap.xml is the sitemap index; the pages and articles are in /sitemap-pages.xml (Search Console fix)
  expect(await (await page.request.get('/sitemap.xml')).text()).toContain('<loc>https://nm7.si/sitemap-pages.xml</loc>');
  const sitemap = await (await page.request.get('/sitemap-pages.xml')).text();
  expect(sitemap).toContain('<loc>https://nm7.si/blog/ats-friendly-resume</loc><lastmod>2026-10-12T08:30:00.000Z</lastmod>');
  // the older articles (Team Nm7) came through the API, rebranded, merged without duplicates; no "asuraa.in" anywhere
  const older = await page.request.get('/blog/govt-job-resume');
  expect(older.status()).toBe(200);
  const olderHtml = await older.text();
  expect(olderHtml).toContain('<title>Resume for government jobs by Team Nm7 · Nm7</title>');
  expect(olderHtml).toContain('<link rel="canonical" href="https://nm7.si/blog/govt-job-resume" />');
  expect(olderHtml).toContain('<a href="https://nm7.si/blog/psu-interview-tips">our keyword guide</a>');
  expect(olderHtml).toContain('href="https://asuraa.ai"'); // the separate product: untouched
  expect(olderHtml).toContain('"@type":"FAQPage"');
  expect(sitemap).toContain('<loc>https://nm7.si/blog/govt-job-resume</loc>');
  expect(sitemap).not.toContain('ats-friendly-resume-guide'); // same title as an own post: merged away
  const data = await (await page.request.get('/blog/data.json')).text();
  expect(JSON.parse(data).posts).toHaveLength(5);
  for (const text of [olderHtml, sitemap, data, await (await page.request.get('/blog')).text(), await (await page.request.get('/blog/psu-interview-tips')).text()]) expect(text).not.toMatch(/asuraa\.in/i);
  expect(await (await page.request.get('/blog/ats-friendly-resume-guide')).text()).toContain('url=/blog/ats-friendly-resume');

  await page.addInitScript(() => { window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(`${e.violatedDirective} ${e.blockedURI}`)); });
  await page.goto('/blog');
  await expect(page.locator('main .blog-card')).toHaveCount(5);
  await page.getByRole('link', { name: /How to make an ATS-friendly resume/ }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'How to make an ATS-friendly resume' })).toBeVisible();
  await page.goto('/blog/ats-keywords'); // straight in: the app takes over the static page
  await expect(page.getByRole('complementary', { name: 'Free resume scan' })).toBeVisible();
  await page.goto('/blog/no-such-post');
  await expect(page.getByRole('heading', { name: 'This page doesn’t exist.' })).toBeVisible();
  await page.waitForLoadState('networkidle');
  expect((await page.evaluate(() => window.__csp)).filter((x) => !x.includes('eval'))).toEqual([]);
});

test('a group\'s "Download QR code (PNG)" works under the CSP (it once fetched a data: URL and did nothing)', async ({ page }) => {
  await page.addInitScript(() => { window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(`${e.violatedDirective} ${e.blockedURI}`)); });
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error' && /Failed to fetch|Content Security Policy/.test(m.text())) errors.push(m.text()); });
  const owner = email('csp-qr');
  const { secret } = seed('admin', owner, 'owner', PASSWORD);
  const code = `CQ${Date.now().toString(36).slice(-6).toUpperCase()}`;
  await adminLogin(page, owner, secret);
  await page.getByRole('navigation', { name: 'Admin sections' }).getByRole('link', { name: 'Organizations' }).click();
  const newOrg = page.getByRole('form', { name: 'New organization' });
  await newOrg.getByLabel('Organization name').fill('AsuraaX');
  await newOrg.getByRole('button', { name: 'Add organization' }).click();
  await page.getByRole('button', { name: 'New group' }).click();
  const form = page.getByRole('form', { name: 'New group' });
  await form.getByLabel('Group name').fill('Job Drive 2026');
  await form.getByLabel('Join code').fill(code);
  await form.getByRole('button', { name: 'Save group' }).click();
  const card = page.getByRole('region', { name: 'Group Job Drive 2026' });
  const [dl] = await Promise.all([page.waitForEvent('download', { timeout: 15_000 }), card.getByRole('button', { name: 'Download QR code (PNG)' }).click()]);
  expect(dl.suggestedFilename()).toBe('AsuraaX_Job_Drive_2026_QR.png');
  const qr = await readQrPng((await import('node:fs')).readFileSync(await dl.path()));
  expect(qr.text).toMatch(new RegExp(`/join/${code}$`));
  const [poster] = await Promise.all([page.waitForEvent('download', { timeout: 15_000 }), card.getByRole('button', { name: 'Download QR poster (PDF)' }).click()]);
  expect(poster.suggestedFilename()).toBe('AsuraaX_Job_Drive_2026_QR_poster.pdf');
  expect((await page.evaluate(() => window.__csp)).filter((x) => !x.includes('eval'))).toEqual([]);
  expect(errors).toEqual([]);
});

test('bot-ready job pages: the first HTML has the title, the job text and JobPosting; closed jobs 410; the app still takes over', async ({ page }) => {
  await page.addInitScript(() => { window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(`${e.violatedDirective} ${e.blockedURI}`)); });
  const tag = Date.now().toString(36);
  const body = (title, extra = {}) => JSON.stringify({ title, company: { name: `Botco ${tag}` }, description: `Build dashboards in SQL & Power BI for Botco ${tag}.\n\nFreshers welcome.`, locations: ['Hyderabad'], experience: 'fresher', skills: ['SQL'], applyMethod: 'link', applyUrl: `https://bot${tag}.example/jobs`, ...extra });
  const open = seed('job', body('Bot Data Analyst'));
  const r = await page.request.get(`/jobs/${open.slug}`);
  expect(r.status()).toBe(200);
  const html = await r.text();
  expect(html).toContain(`<title>Bot Data Analyst · Botco ${tag} · Nm7</title>`);
  expect(html).toContain(`<link rel="canonical" href="https://nm7.si/jobs/${open.slug}" />`);
  expect(html).toContain(`Build dashboards in SQL &amp; Power BI for Botco ${tag}.`); // the full job text, escaped
  expect(html).toContain('Freshers welcome.');
  const ld = JSON.parse(html.match(/<script type="application\/ld\+json" data-nm7="jobposting">([\s\S]*?)<\/script>/)[1]);
  expect(ld).toMatchObject({ '@type': 'JobPosting', title: 'Bot Data Analyst', directApply: false, hiringOrganization: { name: `Botco ${tag}` } });
  expect(ld.jobLocation.address).toMatchObject({ addressLocality: 'Hyderabad', addressRegion: 'Telangana', addressCountry: 'IN' });
  expect(r.headers()['content-security-policy']).toContain("script-src 'self'");
  // people get the app as before: it replaces the hidden first HTML and keeps one JobPosting block
  await page.goto(`/jobs/${open.slug}`);
  await expect(page.getByTestId('job-detail')).toContainText(`Botco ${tag}`);
  await expect(page.locator('.nm7-ssr')).toHaveCount(0);
  await expect(page.locator('script[type="application/ld+json"][data-nm7="jobposting"]')).toHaveCount(1);
  // a closed job: 410, noindex, "This job has closed"; the app still shows its own closed page
  const closed = seed('job', body('Old Data Analyst'), 'closed');
  const c = await page.request.get(`/jobs/${closed.slug}`);
  expect(c.status()).toBe(410);
  expect(c.headers()['x-robots-tag']).toBe('noindex, follow');
  const chtml = await c.text();
  expect(chtml).toContain('This job has closed');
  // no JobPosting for a closed job; only the sitewide Organization/WebSite blocks (index.html) stay
  expect(chtml).not.toContain('JobPosting');
  expect(chtml).not.toContain('data-nm7="jobposting"');
  expect(chtml.match(/<script type="application\/ld\+json"[^>]*>/g) || []).toEqual(Array(2).fill('<script type="application/ld+json" data-nm7-ld="site">'));
  await page.goto(`/jobs/${closed.slug}`);
  await expect(page.getByTestId('job-closed-note')).toBeVisible();
  // a job that does not exist: 404
  expect((await page.request.get(`/jobs/no-such-job-${tag}`)).status()).toBe(404);
  expect((await page.evaluate(() => window.__csp)).filter((x) => !x.includes('eval'))).toEqual([]);
});
