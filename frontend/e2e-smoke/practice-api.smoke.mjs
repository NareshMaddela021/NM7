// The practice API on the LIVE site (Courses, "How the web works and APIs"; backend app/practice_api): project
// "practice-api", which can run alone (--project=practice-api; it runs setup first). It checks that the request
// tester's send route only answers from a student's sandbox of made-up data and is rate limited:
//   - signed out, POST /api/practice-api/send is refused (401/403);
//   - as the demo student, GET https://practice.nm7.si/api/jobs answers 200 with exactly the sandbox's starting fake
//     jobs (small whole-number ids, the made-up companies, "Server: nm7-practice"), never real nm7 jobs; Reset works;
//   - any other address (the real nm7 API included) is refused with "unknown host", so it cannot reach real data;
//   - the limit of 30 requests a minute answers 429 within 31 requests.
// Read-only for real data: the only writes are inside the demo student's own sandbox (a made-up job, then Reset).
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { test, expect } from '@playwright/test';
import { API, STATE } from './common.mjs';

const PRACTICE = 'https://practice.nm7.si';
const PER_MINUTE = 30; // app/practice_api/router.py RATE
// the jobs every sandbox starts with (app/practice_api/sandbox.py SEED): made-up companies, ids 1 to 6
const SEED_JOBS = { 1: 'Brightleaf Analytics', 2: 'Pixelnest Labs', 3: 'Cloudkettle', 4: 'Testwise', 5: 'Helpdeskly', 6: 'Numera' };
const JOB_KEYS = ['city', 'company', 'id', 'salaryLpa', 'skills', 'title', 'type'];

const info = () => { try { return JSON.parse(readFileSync(join(STATE, 'info.json'), 'utf8')); } catch { return { demos: {} }; } };

/** POST to the nm7 API from inside the page (the way the site calls it: the browser's own cookies and origin). */
const call = (page, path, body) => page.evaluate(async ([base, p, b]) => {
  const r = await fetch(`${base}${p}`, { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) });
  const t = await r.text(); let j = t; try { j = JSON.parse(t); } catch { /* text */ }
  return { status: r.status, body: j };
}, [API, path, body]);

async function home(page) {
  await page.goto('/', { waitUntil: 'domcontentloaded', timeout: 45_000 });
  await page.waitForLoadState('networkidle', { timeout: 20_000 }).catch(() => {});
}

test.describe('Practice API', () => {
  test('signed out: the send route is refused', async ({ browser }) => {
    const ctx = await browser.newContext(); // no cookies at all
    const page = await ctx.newPage();
    try {
      await home(page);
      const r = await call(page, '/api/practice-api/send', { method: 'GET', url: `${PRACTICE}/api/jobs`, headers: [], body: '' });
      expect([401, 403], `signed-out send answered ${r.status}`).toContain(r.status);
      expect(JSON.stringify(r.body)).not.toContain('Brightleaf');
    } finally { await ctx.close(); }
  });

  test('demo student: only sandbox data, unknown hosts refused, rate limited', async ({ browser }) => {
    test.setTimeout(180_000);
    const i = info(); const d = i.demos?.student;
    test.skip(!d?.ok, i.adminError ? `admin sign-in failed: ${i.adminError}` : d?.error ? `demo not opened: ${d.error}` : 'no live admin secrets');
    const ctx = await browser.newContext({ storageState: join(STATE, 'student.json') });
    const page = await ctx.newPage();
    let sent = 0; // every send counts toward the per-minute limit ("unknown host" ones too; a 429 itself is not counted)
    const send = (method, url, body = '') => { sent += 1; return call(page, '/api/practice-api/send', { method, url, headers: body ? [{ name: 'Content-Type', value: 'application/json' }] : [], body }); };
    const jobs = () => send('GET', `${PRACTICE}/api/jobs`);
    try {
      await home(page);
      // the limit counts this account's last minute: a retry, or a run less than a minute ago, may have used it up,
      // so wait one whole minute (the Retry-After of a 429) before counting from zero. Not a guess: the window is fixed.
      const minute = () => page.waitForTimeout(61_000);
      if (test.info().retry > 0) await minute();
      expect((await call(page, '/api/practice-api/reset', {})).status, 'Reset answers 200').toBe(200); // Reset is not rate limited
      const first = await jobs();
      if (first.status === 429) { await minute(); sent = 0; }

      await test.step('GET /api/jobs answers only the sandbox\'s made-up jobs', async () => {
        const r = await jobs();
        expect(r.status).toBe(200);
        expect(r.body.ok, JSON.stringify(r.body).slice(0, 300)).toBe(true);
        expect(r.body.response.status).toBe(200);
        expect(r.body.response.headers.Server).toBe('nm7-practice');
        const list = r.body.response.json;
        expect(Array.isArray(list)).toBe(true);
        for (const job of list) {
          expect(Object.keys(job).filter((k) => !JOB_KEYS.includes(k)), `job ${job.id} has only sandbox fields`).toEqual([]);
          expect(Number.isInteger(job.id) && job.id >= 1 && job.id <= 1000, `job id ${job.id} is a small sandbox id`).toBe(true);
          expect(JSON.stringify(job)).not.toMatch(/[0-9a-f]{24}/i); // a real nm7 record id (Mongo ObjectId)
        }
        // straight after Reset: exactly the starting fake jobs
        expect(Object.fromEntries(list.map((j) => [j.id, j.company]))).toEqual(SEED_JOBS);
      });

      await test.step('Reset puts the sandbox back', async () => {
        const made = await send('POST', `${PRACTICE}/api/jobs`, JSON.stringify({ title: 'Smoke check job', company: 'Smoke Test Co', city: 'Remote' }));
        expect(made.body.response?.status, JSON.stringify(made.body).slice(0, 300)).toBe(201);
        expect(made.body.response.json.id).toBe(7);
        expect((await jobs()).body.response.json.map((j) => j.id)).toContain(7);
        expect((await call(page, '/api/practice-api/reset', {})).status).toBe(200);
        const after = (await jobs()).body.response.json;
        expect(Object.fromEntries(after.map((j) => [j.id, j.company]))).toEqual(SEED_JOBS);
      });

      await test.step('any other address is refused ("unknown host")', async () => {
        for (const url of ['https://nm7.si/api/me', `${API}/api/me`, 'https://nm7.si/api/jobs']) {
          const r = await send('GET', url);
          expect(r.status, url).toBe(200);
          expect(r.body.ok, url).toBe(false);
          expect(r.body.error, url).toBe('unknown_host');
          expect(r.body.response, url).toBeUndefined();
        }
      });

      await test.step(`the limit of ${PER_MINUTE} a minute answers 429 within ${PER_MINUTE + 1} requests`, async () => {
        let limited = null;
        while (sent < PER_MINUTE + 1) {
          const r = await send('GET', `${PRACTICE}/api`);
          if (r.status === 429) { limited = r; break; }
          expect(r.status, `request ${sent}`).toBe(200);
        }
        expect(limited, `no 429 after ${sent} requests in a minute`).not.toBeNull();
        expect(JSON.stringify(limited.body)).toMatch(/rate_limited|a lot of requests/);
      });
    } finally {
      await call(page, '/api/practice-api/reset', {}).catch(() => {}); // leave the demo's sandbox as it started
      await ctx.close();
    }
  });
});
