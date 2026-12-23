// Profile setup P1: each role's quick start and first results page, on a desktop and a 390 px phone, against the real API:
//   - a new job seeker signs up -> "What would you like to do?" -> one screen, five questions (Batch P1a): a resume or
//     a LinkedIn link is needed to finish -> "Jobs matched for you" with a matching job; the next role (student) follows;
//   - a job seeker who only uploads a resume (read in the browser) finishes; the other questions are skipped;
//   - a student: college, course + year, looking for, the under-18 parent step (Vetting Trust tester) ->
//     "Internships and projects for you";
//   - an expert: expertise, years, services -> "Your expert application", pending approval;
//   - an existing user with data is not asked again (answered steps passed; everything answered -> the results);
//   - "Browse jobs" leaves the quick start at any step; nothing scrolls sideways; well under 5 minutes to results.
// Desktop and phone share one database: every test uses its own people, job titles and cities.
import { expect, test } from '@playwright/test';
import { PASSWORD, email, lastCode, login, seed } from './helpers.mjs';
import { SIZES, call, json, noSideScroll } from './college.mjs';
import { linkedinPdf } from './linkedinPdf.mjs';

const DESC = 'Build weekly dashboards in SQL and Power BI for our stores. Training is given; we answer every applicant.';
const yearsAgo = (n) => { const d = new Date(); d.setFullYear(d.getFullYear() - n); return d.toISOString().slice(0, 10); };
const step = (page) => page.getByTestId('qs-step');
async function atStep(page, key) {
  await expect(step(page)).toHaveAttribute('data-step', key);
  await expect(page.getByTestId('qs-reward')).toBeVisible(); // each screen says what it gives
  expect(await noSideScroll(page)).toBe(true);
}
const cont = (page) => step(page).getByTestId('qs-continue');
// the job seeker's one screen (Batch P1a)
async function onScreen(page) {
  await expect(page.getByTestId('onb')).toBeVisible();
  expect(await noSideScroll(page)).toBe(true);
}
const finish = (page) => page.getByTestId('onb-finish');

async function signUp(page, mail, name) {
  await page.goto('/signup');
  await page.getByLabel('Full name').fill(name);
  await page.getByLabel('Email').fill(mail);
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
  await page.getByLabel('Re-type password').fill(PASSWORD);
  await page.getByRole('checkbox', { name: /I agree/ }).check();
  await page.getByRole('button', { name: 'Create account' }).click();
  await expect(page.getByRole('heading', { name: 'Confirm your email' })).toBeVisible();
  await page.getByLabel('6-digit code').fill(lastCode(mail));
  await page.getByRole('button', { name: 'Confirm & continue' }).click();
  await page.waitForURL(/\/welcome/);
}
async function seeded(page, who, roles = []) {
  const mail = email(who);
  seed('customer', mail, 'Kiran Rao', PASSWORD);
  await login(page, mail);
  await page.waitForURL(/\/me$/);
  if (roles.length) {
    const r = await call(page, '/api/auth/roles', json('POST', { add: roles, active: roles[0], expertTerms: roles.includes('expert') }));
    expect(r.status).toBe(200);
  }
  return mail;
}

for (const [label, opts] of SIZES) {
  test.describe(label, () => {
    test.use(opts);

    test('new job seeker: picker -> one screen, five questions (resume or LinkedIn needed) -> Jobs matched for you -> next role', async ({ page }) => {
      const tag = `${label}${Date.now().toString(36)}`;
      const title = `Quickstart Analyst ${tag}`;
      seed('job', JSON.stringify({ title, description: DESC, experience: '1_3', applyMethod: 'link', applyUrl: 'https://qsco.example/jobs', company: { name: `Qsco ${tag}` }, locations: ['Visakhapatnam'], skills: ['SQL'] }));
      const t0 = Date.now();
      const mail = email(`qs-new-${label}`);
      await signUp(page, mail, 'Asha Quick');
      await page.getByRole('checkbox', { name: /Find a job/ }).check();
      await page.getByRole('checkbox', { name: /I’m a student/ }).check();
      await page.getByRole('button', { name: 'Continue' }).click();
      await page.waitForURL('**/start/jobseeker');

      // Batch P1a: one screen, five questions, each says why it is asked
      await onScreen(page);
      await expect(page.getByRole('heading', { level: 1, name: 'Tell us about the job you want' })).toBeVisible();
      await expect(page.getByTestId('onb-why')).toHaveCount(5);
      await expect(page.getByTestId('qs-browse')).toBeVisible();
      // a resume or a LinkedIn link is needed to finish
      await finish(page).click();
      await expect(page.getByTestId('onb-need')).toHaveText('Add your resume or LinkedIn link to finish.');
      await expect(page).toHaveURL(/\/start\/jobseeker$/);
      await page.getByLabel('LinkedIn profile link').fill('linkedin.com/in/asha-quick');
      await page.getByLabel('Type a role').fill(title);
      await page.getByTestId('onb-q-roles').getByRole('button', { name: 'Add', exact: true }).click();
      await expect(page.getByTestId('onb-roles')).toContainText(title);
      await page.getByRole('button', { name: 'Visakhapatnam' }).click();
      await expect(page.getByRole('button', { name: 'Visakhapatnam' })).toHaveAttribute('aria-pressed', 'true');
      await page.getByLabel('Expected pay', { exact: true }).fill('25000');
      await page.getByLabel('Notice period', { exact: true }).selectOption('30_days');
      await page.getByRole('button', { name: 'Hybrid' }).click();
      expect(await noSideScroll(page)).toBe(true);
      await finish(page).click();

      await page.waitForURL('**/start/jobseeker/results');
      await expect(page.getByRole('heading', { level: 1, name: 'Jobs matched for you' })).toBeVisible();
      await expect(page.getByTestId('qs-jobs').getByRole('link', { name: title, exact: true })).toBeVisible();
      // Batch C item 17: View / Apply / Save on each result, like every job card
      const card = page.getByTestId('qs-job').filter({ hasText: title }).first();
      await expect(card.getByTestId('card-view')).toBeVisible();
      await card.getByTestId('card-save').click();
      await expect(card.getByTestId('card-save')).toHaveAttribute('aria-pressed', 'true');
      expect(await noSideScroll(page)).toBe(true);
      expect(Date.now() - t0).toBeLessThan(5 * 60_000);
      const s = (await call(page, '/api/me/setup')).body.setup;
      expect(s.jobseeker).toMatchObject({ done: true, skipped: [] });
      expect(s.jobseeker.answers).toMatchObject({ roles: [title], cities: ['Visakhapatnam'], linkedin: 'https://linkedin.com/in/asha-quick', pay: { amount: 25000, unit: 'month' }, notice: '30_days', style: 'hybrid' });
      // the answers also fill the Job Profile and Ready to join, which stays off
      const jp = (await call(page, '/api/me/job-profile')).body.data;
      expect(jp.personal).toMatchObject({ headline: title, location: 'Visakhapatnam' });
      expect(jp.links.linkedin).toBe('https://linkedin.com/in/asha-quick');
      expect((await call(page, '/api/me/hire')).body).toMatchObject({ on: false, noticeDays: 30 });
      expect((await call(page, '/api/me/profile')).body).toMatchObject({ targetRole: title });

      // the other role picked: its own quick start, once
      await page.getByTestId('qs-next-role').click();
      await page.waitForURL('**/start/student');
      await atStep(page, 'college');
      // a reload of the finished one goes straight to its results
      await page.goto('/start/jobseeker');
      await page.waitForURL('**/start/jobseeker/results');
    });

    test('job seeker: a resume read in the browser is enough; the other questions are skipped', async ({ page }) => {
      await seeded(page, `qs-cv-${label}`);
      await page.goto('/start/jobseeker');
      await onScreen(page);
      await page.getByTestId('onb-file').setInputFiles({ name: 'resume.pdf', mimeType: 'application/pdf', buffer: await linkedinPdf({ name: 'Kiran Rao', headline: 'Data analyst' }) });
      await expect(page.getByTestId('onb-read')).toHaveText('Added to your Job Profile from resume.pdf.', { timeout: 30_000 });
      await expect(page.getByTestId('onb-need')).toHaveText('');
      await finish(page).click();
      await page.waitForURL('**/start/jobseeker/results');
      await expect(page.getByRole('heading', { level: 1, name: 'Jobs matched for you' })).toBeVisible();
      const s = (await call(page, '/api/me/setup/jobseeker')).body;
      expect(s).toMatchObject({ done: true, answers: { resume: 'uploaded' } });
      expect(s.skipped).toEqual(expect.arrayContaining(['pay', 'style']));
      expect(await noSideScroll(page)).toBe(true);
    });

    test('student: college, course, looking for, the under-18 parent step -> Internships and projects', async ({ page }) => {
      const mail = await seeded(page, `qs-stu-${label}`, ['student']);
      seed('trust-tester', mail);
      await page.goto('/start/student');
      await atStep(page, 'college');
      await expect(page.getByTestId('qs-progress')).toContainText('step 1 of 5');
      await page.getByLabel('College name').fill('Govt Junior College');
      await cont(page).click();
      await atStep(page, 'course');
      await page.getByRole('textbox', { name: 'Course' }).fill('Intermediate MPC');
      await cont(page).click();
      await atStep(page, 'looking');
      await page.getByRole('button', { name: 'An internship' }).click();
      await page.getByRole('button', { name: 'A live project' }).click();
      await cont(page).click();
      await atStep(page, 'age');
      await page.getByTestId('tc-dob').fill(yearsAgo(16));
      await page.getByTestId('tc-age-save').click();
      await expect(page.getByTestId('tc-parent-state')).toContainText('under 18');
      expect(await noSideScroll(page)).toBe(true);
      await page.getByTestId('tc-parent-email').fill(email(`qs-parent-${label}`));
      await page.getByTestId('tc-parent-send').click();
      await expect(page.getByTestId('tc-parent-state')).toContainText('We sent a link');
      await cont(page).click();
      await atStep(page, 'faster');
      await page.getByTestId('qs-skip').click();
      await page.waitForURL('**/start/student/results');
      await expect(page.getByRole('heading', { level: 1, name: 'Internships and projects for you' })).toBeVisible();
      await expect(page.getByTestId('qs-parent-wait')).toBeVisible();
      await expect(page.getByTestId('qs-tile-learn')).toBeVisible();
      expect(await noSideScroll(page)).toBe(true);
      const s = (await call(page, '/api/me/setup/student')).body;
      expect(s).toMatchObject({ done: true, answers: { college: 'Govt Junior College', course: 'Intermediate MPC', looking: ['internship', 'live_project'], age: 'parent_asked' } });
    });

    // skipped: the expert portal left on 23 Dec 2026
    test.skip('expert: expertise, years, services -> Your expert application, pending approval', async ({ page }) => {
      await seeded(page, `qs-exp-${label}`, ['expert']);
      await page.goto('/start/expert');
      await atStep(page, 'expertise');
      await page.getByRole('button', { name: 'Finance' }).click();
      await page.getByRole('button', { name: 'Sales' }).click();
      await cont(page).click();
      await atStep(page, 'years');
      await page.getByRole('button', { name: '8–12 years' }).click();
      await atStep(page, 'services');
      await expect(page.getByRole('button', { name: /L4/ })).toHaveCount(0); // the vetting engine is off for them
      await page.getByRole('button', { name: 'Mock interview' }).click();
      await cont(page).click();
      await atStep(page, 'faster');
      await expect(page.getByTestId('qs-expert-faster')).toBeVisible();
      await page.getByTestId('qs-skip').click();
      await page.waitForURL('**/start/expert/results');
      await expect(page.getByRole('heading', { level: 1, name: 'Your expert application' })).toBeVisible();
      await expect(page.getByTestId('qs-expert-status')).toHaveText('Pending approval');
      expect(await noSideScroll(page)).toBe(true);
      await page.getByTestId('qs-expert-continue').click();
      await page.waitForURL('**/expert/profile');
      const prof = (await call(page, '/api/expert/profile')).body;
      expect(prof).toMatchObject({ status: 'draft', expertise: { domains: ['Finance', 'Sales'] } });
    });

    test('an existing user is never asked again for what they have', async ({ page }) => {
      await seeded(page, `qs-old-${label}`);
      expect((await call(page, '/api/me/profile', json('PATCH', { targetRole: 'Store manager', cities: 'Nagpur', level: '5–8 years' }))).status).toBe(200);
      const cur = (await call(page, '/api/me/job-profile')).body;
      const data = { ...cur.data, exp: [{ company: 'Old Co', role: 'Store manager', from: '2018-01', to: '', current: true, pid: 'x1' }] };
      expect((await call(page, '/api/me/job-profile', json('PUT', { data, version: cur.version }))).status).toBe(200);
      await page.goto('/start/jobseeker');
      await onScreen(page);
      // the resume, role and city come from what they have: shown filled in, so they can finish at once
      await expect(page.getByTestId('onb-have')).toBeVisible();
      await expect(page.getByTestId('onb-roles')).toContainText('Store manager');
      await expect(page.getByRole('button', { name: 'Nagpur' })).toHaveAttribute('aria-pressed', 'true');
      await expect(page.getByTestId('onb-need')).toHaveText('');
      await finish(page).click();
      await page.waitForURL('**/start/jobseeker/results');
      await expect(page.getByRole('heading', { level: 1, name: 'Jobs matched for you' })).toBeVisible();
      // "Change my answers" opens the screen again, filled in
      await page.getByTestId('qs-change').click();
      await onScreen(page);
      await expect(page.getByTestId('onb-roles')).toContainText('Store manager');
      // the profile fields were never changed
      expect((await call(page, '/api/me/profile')).body).toMatchObject({ targetRole: 'Store manager', cities: 'Nagpur', level: '5–8 years' });
    });

    test('"Browse jobs" leaves the quick start', async ({ page }) => {
      await seeded(page, `qs-browse-${label}`);
      await page.goto('/start/jobseeker');
      await onScreen(page);
      await page.getByTestId('qs-browse').click();
      await page.waitForURL('**/jobs');
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
      expect(await noSideScroll(page)).toBe(true);
      // and back later: the same screen
      await page.goto('/start/jobseeker');
      await onScreen(page);
    });
  });
}
