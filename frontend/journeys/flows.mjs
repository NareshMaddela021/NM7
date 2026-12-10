// The journeys, in the order they run for each test user and screen size. Each gets a fresh tab in the signed-in
// browser and a helper `j`:
//   j.page                the tab                     j.step(name, fn)   one step (a failure ends this journey)
//   j.open(path)          open a page of the site     j.api(path)        GET the API as this test user
//   j.note(text)          a line for the report       j.skip(reason)     "not available" (not a failure)
//   j.allowApprove(id)    let the tab approve this one Auto Apply item (it must be on a demo job)
//   j.user, j.size        the test user ({n, kind, resume, ...}) and 'desktop' / 'phone'
// Rules kept by every journey: nothing is applied to a real company's job (the browser blocks every apply, send,
// approve-all, payment, email and sign-out call: see BLOCKED / ALLOW in run.journeys.mjs), only Auto Apply items on the
// made-up demo company's demo jobs are approved, and only the test user's own data changes.
import { expect } from '@playwright/test';
import { testUserEmail } from './lib.mjs';

const T = 20_000;
const JD = 'We are hiring a Data Analyst in Hyderabad. Must have SQL, Excel and Power BI. Python is a plus. '
  + 'You will build weekly dashboards, clean sales data and present findings to store managers. Freshers welcome.';

/** An Auto Apply item we may approve: marked demo and on one of the demo company's jobs (ids "demo-..."). */
export const isDemoItem = (it) => !!it && it.demo === true && /^demo-/.test(String(it.job?.id || ''));

export const JOURNEYS = [
  {
    id: 'onboarding',
    name: 'Onboarding',
    async run(j) {
      const { page } = j;
      await j.step('open the quick start', async () => {
        await j.open('/start/jobseeker?all=1');
        await expect(page.getByRole('heading', { level: 1, name: 'Tell us about the job you want' })).toBeVisible({ timeout: T });
      });
      await j.step('five questions, each says why it is asked', () => expect(page.getByTestId('onb-why')).toHaveCount(5));
      await j.step('add a LinkedIn link and finish', async () => {
        await page.getByLabel('LinkedIn profile link').fill(`linkedin.com/in/nm7-test-user-${j.user.n}`);
        await page.getByTestId('onb-finish').click();
        await page.waitForURL('**/start/jobseeker/results', { timeout: 30_000 });
      });
      await j.step('"Jobs matched for you" opens', () => expect(page.getByRole('heading', { level: 1, name: 'Jobs matched for you' })).toBeVisible({ timeout: T }));
      await j.step('the dashboard shows the setup checklist', async () => {
        await j.open('/me');
        await expect(page.getByTestId('sc-card')).toBeVisible({ timeout: T });
      });
    },
  },
  {
    id: 'builder',
    name: 'Resume builder (edit and save)',
    async run(j) {
      const { page } = j;
      const status = page.getByTestId('save-status');
      const headline = page.locator('#personal-headline');
      let before = '';
      await j.step('open the builder', async () => {
        await j.open('/builder');
        await page.evaluate(() => window.history.replaceState({ usr: { open: 'build' }, key: 'journeys' }, ''));
        await page.reload();
        await expect(status).toHaveText('All changes saved', { timeout: T });
      });
      const mark = `Journey check ${Date.now().toString(36)}`;
      await j.step('edit the headline', async () => {
        before = await headline.inputValue({ timeout: T });
        await headline.fill(mark);
        await expect(status).toHaveText('All changes saved', { timeout: T });
      });
      await j.step('saved on the server', () => expect.poll(async () => ((await j.api('/api/me/resumes')).body || []).some((r) => r.data?.personal?.headline === mark), { timeout: T }).toBe(true));
      await j.step('still there after a reload', async () => {
        await page.reload();
        await expect(headline).toHaveValue(mark, { timeout: T });
      });
      await j.step('put the headline back', async () => {
        await headline.fill(before);
        await expect(status).toHaveText('All changes saved', { timeout: T });
      });
    },
  },
  {
    id: 'ats',
    name: 'ATS check',
    async run(j) {
      const { page } = j;
      await j.step('open ATS check', async () => {
        await j.open('/me/ats?tab=ats');
        await expect(page.getByRole('tab', { name: 'ATS check' })).toHaveAttribute('aria-selected', 'true', { timeout: T });
        await expect(page.getByText(/\d+ of \d+ checks passed/)).toBeVisible({ timeout: T });
      });
      await j.step('paste a job post: keywords found / missing', async () => {
        await page.getByLabel('Job description · optional').fill(JD);
        await expect(page.getByText(/Job keywords · \d+ of \d+ found/)).toBeVisible({ timeout: T });
      });
      await j.step('save the check to the history', async () => {
        await page.getByRole('button', { name: 'Save this check' }).click();
        await expect(page.getByText('Saved to your history')).toBeVisible({ timeout: T });
      });
    },
  },
  {
    id: 'jobs',
    name: 'Jobs search and filters',
    async run(j) {
      const { page } = j;
      await j.step('search "analyst"', async () => {
        await j.open('/jobs');
        const box = page.getByRole('combobox', { name: 'Role, skill or company' });
        await box.fill('analyst');
        await box.press('Enter');
        await expect(page).toHaveURL(/[?&]q=analyst/i, { timeout: T });
        await expect(page.getByTestId('jobs-count')).toBeVisible({ timeout: T });
        await page.waitForTimeout(800);
        if (await page.getByTestId('job-suggest').isVisible()) { // seen in CI: late suggestions open again after Enter
          j.note('The search suggestions were still open after pressing Enter (closed with Escape).');
          await box.press('Escape');
          await expect(page.getByTestId('job-suggest')).toBeHidden({ timeout: 5_000 });
        }
      });
      await j.step('tick an experience filter', async () => {
        const toggle = page.locator('.js-filters-toggle');
        if (await toggle.isVisible()) await toggle.click();
        const box = page.getByTestId('facet-experience').getByRole('checkbox').first();
        await expect(box).toBeVisible({ timeout: T });
        await page.waitForLoadState('networkidle', { timeout: 10_000 }).catch(() => {});
        await box.click({ timeout: T }); // the list reloads at once, so the box is not re-read here
        await expect(page).toHaveURL(/experience=/, { timeout: T });
      });
      await j.step('results, nearby jobs or a plain "no jobs" show', () => expect(page.getByTestId('jobs-list').or(page.getByTestId('jobs-nearby-note')).or(page.getByTestId('jobs-empty')).first()).toBeVisible({ timeout: T }));
    },
  },
  {
    id: 'job-page',
    name: 'A job page',
    async run(j) {
      const { page } = j;
      let href = '';
      await j.step('find a job on the board', async () => {
        await j.open('/jobs');
        const link = page.getByTestId('job-card').first().locator('h2 a');
        await expect(link).toBeVisible({ timeout: T });
        href = await link.getAttribute('href');
        expect(href).toMatch(/^(\/me\/find-jobs|\/jobs)\/[^/?#]+/); // signed in: the job search inside the dashboard (PR G)
      });
      await j.step('open the job page', async () => {
        await j.open(href);
        await expect(page.getByRole('heading', { level: 1 })).toBeVisible({ timeout: T });
      });
      j.note('The apply button is not pressed (no applications to real jobs).');
    },
  },
  {
    id: 'first-pick',
    name: 'Your first pick',
    async run(j) {
      const { page } = j;
      const card = page.getByTestId('first-pick');
      let s = null;
      await j.step('open the dashboard', async () => {
        await j.open('/me');
        s = (await j.api('/api/first-pick')).body;
        expect(s?.on, '"Your first pick" is switched on for this account').toBe(true);
        await card.waitFor({ timeout: T }).catch(() => {});
      });
      if (!(await card.isVisible())) {
        if (s?.hasKit && !s?.pick) { j.note('Already has an apply kit, so "Your first pick" is not shown (as designed).'); return; }
        await j.step('"Your first pick" shows', () => expect(card).toBeVisible({ timeout: 5_000 }));
      }
      if (await card.getByTestId('fp-find').isVisible()) {
        await j.step('tap "Find my best job"', async () => {
          await card.getByTestId('fp-find').click();
          await expect(card.getByTestId('fp-pick').or(card.getByTestId('fp-none')).first()).toBeVisible({ timeout: 100_000 });
        });
      }
      if (await card.getByTestId('fp-none').isVisible()) { j.note('No open job matched this test user well enough (said plainly, with a link to Jobs).'); return; }
      await j.step('the pick shows the job, match and tailored resume', () => expect(card.getByTestId('fp-job')).toBeVisible({ timeout: T }));
      const apply = card.getByTestId('fp-apply');
      if (await apply.isVisible() && (await apply.evaluate((el) => el.tagName)) === 'BUTTON') {
        await j.step('"Apply now" asks first; answered "Not now" (nothing sent)', async () => {
          await apply.click();
          await expect(card.getByTestId('fp-confirm')).toBeVisible({ timeout: T });
          await card.getByTestId('fp-no').click();
          await expect(card.getByTestId('fp-confirm')).toHaveCount(0);
        });
      } else j.note('The pick applies on the company\'s own site: not opened.');
    },
  },
  {
    id: 'auto-apply',
    name: 'Auto Apply 2.0 approve (demo jobs only)',
    timeout: 180_000,
    // the local CI copy only: two items on the demo company's demo jobs, made just before (the API's automation pass
    // expires waiting items whose job is not on the board, and demo jobs never are)
    async localSetup(user) {
      const { seed } = await import('../e2e-live/helpers.mjs');
      seed('journey-approvals', user.id);
    },
    async run(j) {
      const { page } = j;
      await j.step('open Auto Apply 2.0', async () => {
        await j.open('/me/auto-apply/v2');
        await expect(page.getByTestId('aa2-missing')).toHaveCount(0);
        await expect(page.getByTestId('aa2-tab-approve')).toBeVisible({ timeout: T });
      });
      const st = (await j.api('/api/me/auto-apply/v2')).body || {};
      let gated = '';
      if (!st.consent?.at) {
        await j.step('rules: "Approve each" is the default; save', async () => {
          await page.getByTestId('aa2-tab-rules').click();
          const form = page.getByTestId('aa2-rules');
          const roles = form.getByLabel('Roles or skills (comma between)');
          if (!(await roles.inputValue({ timeout: T }))) await roles.fill('Data Analyst');
          await expect(form.getByTestId('aa2-modes').getByRole('radio', { name: /Approve each/ })).toBeChecked();
          await page.getByTestId('aa2-save').click();
          await expect(page.getByText('Rules saved')).toBeVisible({ timeout: T });
        });
        await j.step('opt in (explicit consent)', async () => {
          await page.getByTestId('aa2-agree').check();
          const answer = page.waitForResponse((r) => r.url().endsWith('/api/me/auto-apply/v2/consent'), { timeout: T });
          await page.getByTestId('aa2-turn-on').click();
          const r = await answer;
          if (r.status() === 409) { gated = (await r.json().catch(() => null))?.error?.message || 'the resume check'; return; }
          expect(r.status(), 'opt-in answer').toBe(200);
          await expect(page.getByTestId('aa2-state')).toHaveText('Auto Apply 2.0 is on', { timeout: T });
        });
        if (gated) j.note(`Opt-in refused until the resume is better, as designed: ${gated}`);
      } else j.note('Already opted in to Auto Apply 2.0.');
      let items = [];
      await j.step('open the approval list', async () => {
        await page.getByTestId('aa2-tab-approve').click();
        await expect(page.getByTestId('aa2-approvals')).toBeVisible({ timeout: T });
        items = (await j.api('/api/me/auto-apply/v2/approvals')).body?.items || [];
        await expect(page.getByTestId('aa2-approval')).toHaveCount(items.length, { timeout: T });
      });
      const demo = items.find(isDemoItem);
      if (demo && gated) {
        j.note(`A demo job is waiting ("${demo.job.title}") but was not approved: Auto Apply 2.0 is not on for this test user.`);
      } else if (!demo) {
        j.note(`Nothing from a demo job is waiting for approval (${items.length} other item(s) left alone), so nothing was approved.`);
      } else {
        const others = items.filter((x) => !isDemoItem(x)).length;
        if (others) j.note(`${others} item(s) on non-demo jobs were left alone.`);
        await j.step(`approve one demo job ("${demo.job.title}")`, async () => {
          j.allowApprove(demo.id);
          const row = page.getByTestId('aa2-approval').nth(items.findIndex((x) => x.id === demo.id));
          await expect(row).toContainText(demo.job.title);
          await row.getByTestId('aa2-approve').click();
          await expect.poll(async () => ((await j.api('/api/me/auto-apply/v2/approvals')).body?.items || []).some((x) => x.id === demo.id), { timeout: T }).toBe(false);
        });
      }
      await j.step('the Auto Apply tracker opens', async () => {
        await page.getByTestId('aa2-tab-tracker').click();
        await expect(page.getByTestId('aa2-tracker')).toBeVisible({ timeout: T });
      });
    },
  },
  {
    id: 'tracker',
    name: 'Tracker',
    async run(j) {
      const { page } = j;
      const company = `Journey check ${Date.now().toString(36)} (made-up)`;
      await j.step('open Applications', async () => {
        await j.open('/me/jobs');
        await expect(page.getByRole('button', { name: 'Add application' })).toBeVisible({ timeout: T });
      });
      await j.step('add an application from elsewhere', async () => {
        await page.getByRole('button', { name: 'Add application' }).click();
        await page.locator('#ap-c').fill(company);
        await page.getByLabel('Role', { exact: false }).first().fill('Data Analyst');
        await page.getByRole('button', { name: 'Save', exact: true }).click();
        await expect(page.getByText(company).first()).toBeVisible({ timeout: T });
      });
      await j.step('still there after a reload', async () => {
        await page.waitForTimeout(800);
        await page.reload();
        await expect(page.getByText(company).first()).toBeVisible({ timeout: T });
      });
    },
  },
  {
    id: 'skill-check',
    name: 'Skill check',
    async run(j) {
      const { page } = j;
      const list = page.getByTestId('sk-list');
      await j.step('open skill checks', async () => {
        await j.open('/me/skill-checks');
        await expect(list).toBeVisible({ timeout: T });
      });
      await j.step('find the SQL check', async () => {
        const search = page.getByTestId('vt-search');
        if (await search.isVisible()) await search.fill('SQL');
        await expect(list).toContainText('SQL', { timeout: T });
      });
      j.note('No test is started (each check can be taken once in 30 days).');
    },
  },
  {
    id: 'playground',
    name: 'Code playground (Web and Python)',
    timeout: 360_000,
    async run(j) {
      const { page } = j;
      const pg = page.getByTestId('playground');
      await j.open('/playground', { notFoundOk: true });
      await pg.or(page.getByRole('heading', { name: /^(Page not found|404)/i })).first().waitFor({ timeout: T }).catch(() => {});
      if (!(await pg.isVisible())) { j.skip('not available: /playground is not on this site yet'); return; }
      await j.step('the editor is ready', () => expect(page.getByTestId('pg-editor')).toHaveAttribute('data-state', 'ready', { timeout: 90_000 }));
      await j.step('Web: run the starter page', async () => {
        await page.getByTestId('pg-language').selectOption('web');
        await page.getByTestId('pg-run').click();
        await expect(page.getByTestId('pg-frame')).toBeAttached({ timeout: T });
        await expect(page.getByTestId('pg-status')).toBeVisible({ timeout: 60_000 });
      });
      await j.step('Python: run the starter with an input', async () => {
        await page.getByTestId('pg-language').selectOption('python');
        await page.getByTestId('pg-stdin').fill('Asha');
        await page.getByTestId('pg-run').click();
        await expect(page.getByTestId('pg-out')).toContainText('Hello, Asha!', { timeout: 240_000 });
      });
    },
  },
  {
    id: 'settings',
    name: 'Settings',
    async run(j) {
      const { page } = j;
      await j.step('open settings: the test address, read-only', async () => {
        await j.open('/me/settings');
        const mail = page.getByLabel('Email', { exact: true });
        await expect(mail).toHaveValue(testUserEmail(j.user.n), { timeout: T });
        await expect(mail).toHaveAttribute('readonly', '');
      });
      await j.step('save', async () => {
        await page.getByRole('form', { name: 'Profile' }).getByRole('button', { name: 'Save', exact: true }).click();
        await expect(page.getByText('Saved', { exact: true })).toBeVisible({ timeout: T });
      });
    },
  },
];
