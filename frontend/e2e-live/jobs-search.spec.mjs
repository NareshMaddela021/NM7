// PR C: the /jobs search against the real API, on a desktop and a 390 px phone. Role families (customer support finds
// customer care and helpdesk jobs), a typo fixed and said, words read as filters, "No exact match" with nearby jobs
// and what was let go, the search box's suggestions (keyboard), a shared link opens the same search, and a saved
// search with its daily email (consent asked next to the switch). No sideways scrolling.
import { expect, test } from '@playwright/test';
import { PASSWORD, email, login, seed } from './helpers.mjs';
import { ME_JOBS } from '../src/lib/dashPaths.js';

const SIZES = [['desktop', { viewport: { width: 1280, height: 900 } }], ['phone', { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }]];
const DESC = 'Answer customer questions on calls and chat for an ecommerce brand.\nFreshers are welcome; training given.';

for (const [label, opts] of SIZES) {
  test.describe(label, () => {
    test.use(opts);

    test('families, typos, nearby jobs, suggestions, shared links and saved searches', async ({ page }) => {
      test.setTimeout(150_000);
      const tag = `${label}s${Date.now().toString(36)}`;
      const job = (body, ...rest) => seed('job', JSON.stringify({ description: DESC, company: { name: `Brightline ${tag}` }, applyMethod: 'link', locations: ['Hyderabad'], ...body }), ...rest);
      job({ title: `Customer Care Executive ${tag}`, experience: 'fresher', skills: ['Communication'], applyUrl: `https://bright.example/${tag}/1` });
      job({ title: `Helpdesk Executive ${tag}`, experience: '0_1', locations: ['Chennai'], skills: ['Ticketing'], applyUrl: `https://bright.example/${tag}/2` });
      job({ title: `Java Developer ${tag}`, experience: '1_3', skills: ['Java'], applyUrl: `https://bright.example/${tag}/3` });
      const cards = page.getByTestId('job-card');
      const wide = async () => expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(opts.viewport.width);

      // a role family: customer support finds customer care and helpdesk jobs, and says so
      await page.goto(`/jobs?q=${encodeURIComponent(`customer support ${tag}`)}`);
      await expect(cards).toHaveCount(2);
      await expect(page.getByTestId('search-understood')).toContainText('Also showing similar roles: Customer support.');
      await wide();

      // a typo is fixed and said
      await page.goto(`/jobs?q=${encodeURIComponent(`custmer support ${tag}`)}`);
      await expect(cards).toHaveCount(2);
      await expect(page.getByTestId('search-understood')).toContainText('Showing results for “customer”. You typed “custmer”.');

      // a city in the words is a filter
      await page.goto(`/jobs?q=${encodeURIComponent(`helpdesk ${tag} chennai`)}`);
      await expect(cards).toHaveCount(1);
      await expect(page.getByTestId('search-understood')).toContainText('From your search: Chennai.');

      // no exact match: said plainly, with nearby jobs and what was let go
      await page.goto(`/jobs?q=${tag}&experience=8_12`);
      await expect(page.getByTestId('jobs-nearby-note')).toContainText(`No exact match for “${tag}”. Showing nearby:`);
      await expect(page.getByTestId('jobs-nearby-note')).toContainText('any experience');
      await expect(page.getByTestId('job-card-nearby')).toHaveCount(3);
      await expect(cards).toHaveCount(0);
      await expect(page.getByTestId('jobs-empty')).toHaveCount(0);
      await wide();

      // a shared link opens the same search, filters ticked
      await page.goto(`/jobs?q=${tag}&city=Hyderabad,Chennai&experience=fresher,0_1`);
      await expect(cards).toHaveCount(2);
      if (label === 'phone') await page.getByRole('button', { name: 'Filters (4)' }).click();
      await expect(page.getByTestId('facet-city').getByRole('checkbox', { name: /^Chennai/ })).toBeChecked();
      await expect(page.getByTestId('facet-experience').getByRole('checkbox', { name: /^0–1 years/ })).toBeChecked();

      // the search box suggests roles as you type; the keyboard picks one
      await page.goto('/jobs');
      const box = page.getByRole('combobox', { name: 'Role, skill or company' });
      await box.fill('data an');
      const list = page.getByRole('listbox', { name: 'Suggestions' });
      await expect(list.getByRole('option', { name: /Data analyst/ })).toBeVisible();
      await expect(box).toHaveAttribute('aria-expanded', 'true');
      await box.press('ArrowDown');
      await expect(box).toHaveAttribute('aria-activedescendant', 'job-q-opt-0');
      await box.press('Enter');
      await expect(page).toHaveURL(/\/jobs\?q=Data(\+|%20)analyst/);
      await expect(box).toHaveAttribute('aria-expanded', 'false');

      // signed in: save a search with its daily email (the consent is asked next to the switch), then manage it
      const me = email('jsearch');
      seed('customer', me, 'Sai Varsha', PASSWORD);
      await login(page, me);
      await expect(page).not.toHaveURL(/\/login/);
      await page.goto(`/jobs?q=${encodeURIComponent(`customer support ${tag}`)}`);
      await page.getByTestId('save-search-open').click();
      const form = page.getByTestId('save-search');
      await form.getByLabel('Name').fill(`Support ${tag}`);
      await form.getByRole('checkbox', { name: /Email me new jobs/ }).check();
      await expect(page.getByTestId('search-consent')).toContainText('at most once a day');
      await form.getByRole('checkbox', { name: 'I agree' }).check();
      await form.getByRole('button', { name: 'Save' }).click();
      await expect(page.getByRole('status').filter({ hasText: 'Search saved.' })).toBeVisible();
      await page.getByRole('link', { name: 'Saved searches' }).click();
      await expect(page.getByRole('heading', { level: 1, name: 'Saved searches' })).toBeVisible();
      const rows = page.getByTestId('saved-searches');
      // signed in, the job search is the dashboard copy (PR G), so a saved search opens there
      await expect(rows.getByRole('link', { name: `Support ${tag}` })).toHaveAttribute('href', `${ME_JOBS}?q=customer+support+${tag}`);
      const alert = rows.getByRole('button', { name: `Daily email for Support ${tag}` });
      await expect(alert).toHaveAttribute('aria-pressed', 'true');
      await alert.click();
      await expect(alert).toHaveAttribute('aria-pressed', 'false');
      await wide();
      await rows.getByRole('link', { name: `Support ${tag}` }).click();
      await expect(cards).toHaveCount(2);
      await page.goto('/jobs?searches=1');
      await page.getByRole('button', { name: `Delete: Support ${tag}` }).click();
      await expect(page.getByTestId('saved-searches')).toContainText('No saved searches yet.');
    });
  });
}
