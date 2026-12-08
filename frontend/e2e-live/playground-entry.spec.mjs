// The code playground's entry points: "For students" in the header and the footer link to /playground, and every
// kind of signed-in account (admin, expert, job seeker, student, college staff, company) opens all four playground
// pages without a "Different account needed" block. Personal accounts (job seeker, student, college staff: role
// "customer") are sent to the same page inside their dashboard, /me/playground/..., with the side menu's "Code
// playground" highlighted; the others stay on the public /playground/... Who is signed in is set by answering
// /api/auth/me in the browser (as data-safety.spec.mjs does), so no accounts are seeded.
import { expect, test } from '@playwright/test';

const PAGES = ['/playground', '/playground/project', '/playground/notebook', '/playground/sql'];
const person = (id, role, extra = {}) => ({ id, role, name: `Playground ${id}`, email: `${id}@example.com`, verified: true, createdAt: new Date().toISOString(), ...extra });
const ACCOUNTS = [
  ['admin', person('pg-admin', 'admin', { adminRole: 'owner' })],
  ['expert', person('pg-expert', 'expert', { expertStatus: 'approved' })],
  ['job seeker', person('pg-seeker', 'customer', { roles: ['jobseeker'], activeRole: 'jobseeker' })],
  ['student', person('pg-student', 'customer', { roles: ['student'], activeRole: 'student' })],
  ['college staff', person('pg-college', 'customer', { roles: ['jobseeker'], activeRole: 'jobseeker' })],
  ['company', null], // a company account: the recruiter sign-in kept in this browser, no Nm7 personal account
];

test('header "For students" and the footer link the code playground', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto('/');
  const nav = page.getByRole('navigation', { name: 'Main' });
  await nav.getByRole('button', { name: 'For students' }).click();
  const link = nav.getByRole('link', { name: 'Code playground', exact: true });
  await expect(link).toHaveAttribute('href', '/playground');
  await expect(page.getByRole('navigation', { name: 'Site links' }).getByRole('link', { name: 'Code playground' })).toHaveAttribute('href', '/playground');
  await link.click();
  await expect(page).toHaveURL(/\/playground$/);
  await expect(page.getByTestId('pg-modes')).toBeVisible({ timeout: 30_000 });
});

test('phones: the open Menu has Code playground under For students', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 800 });
  await page.goto('/');
  await page.getByRole('button', { name: 'Menu' }).click();
  const nav = page.getByRole('navigation', { name: 'Main' });
  await nav.getByRole('button', { name: 'For students' }).click();
  await expect(nav.getByRole('link', { name: 'Code playground', exact: true })).toHaveAttribute('href', '/playground');
});

for (const [label, user] of ACCOUNTS) {
  test(`signed in as ${label}: every playground page opens, no account block`, async ({ page }) => {
    await page.route('**/api/auth/me', (route) => (user
      ? route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(user) })
      : route.fulfill({ status: 401, contentType: 'application/json', body: JSON.stringify({ error: { code: 'unauthorized', message: 'Sign in' } }) })));
    if (!user) await page.addInitScript(() => { try { localStorage.setItem('nm7-recruiter-account', 'pg-company-session'); } catch { /* blocked */ } });
    const customer = user?.role === 'customer';
    for (const path of PAGES) {
      await page.goto(path);
      if (customer) {
        // the dashboard copy (replace navigation); the dashboard's own data is not seeded here, so only the frame is checked
        await expect(page).toHaveURL(new RegExp(`/me${path}$`), { timeout: 30_000 });
        const side = page.getByRole('navigation', { name: 'My dashboard', exact: true });
        await expect(side.getByRole('link', { name: 'Code playground' })).toHaveAttribute('aria-current', 'page');
      } else {
        await expect(page.getByTestId('pg-modes')).toBeVisible({ timeout: 30_000 });
        await expect(page).toHaveURL(new RegExp(`(?<!/me)${path}$`));
      }
      await expect(page.getByText('Different account needed')).toHaveCount(0);
      await expect(page.getByText('This page is for')).toHaveCount(0);
    }
  });
}
