// globalSetup of playwright.journeys.config.mjs: signs in to Admin with the secrets (or, on the local CI copy, a
// local owner admin made here), reads Admin > Settings > Test users, checks every row really is a test user, picks
// the sample and saves it with the admin's browser state for the journeys (journeys/.state, never uploaded).
// Local copy only (JOURNEYS_LOCAL=1, localhost): makes the admin, a few board jobs, the 100 test users and two Auto
// Apply 2.0 items on the made-up demo company's demo jobs for each sampled test user.
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { request } from '@playwright/test';
import { totp } from '../e2e-smoke/common.mjs';
import { ADMIN_STATE, REPORT, SAMPLE_FILE, STATE } from './paths.mjs';
import { hide, isLocal, notTestUserRow, pickSample, settings } from './lib.mjs';

async function ok(r, what) {
  if (r.ok()) return r.json();
  throw new Error(hide(`${what}: ${r.status()} ${(await r.text()).slice(0, 200)}`));
}

export default async function globalSetup() {
  const cfg = settings();
  rmSync(STATE, { recursive: true, force: true });
  rmSync(REPORT, { recursive: true, force: true });
  mkdirSync(STATE, { recursive: true });
  mkdirSync(REPORT, { recursive: true });

  let admin = cfg.admin;
  if (cfg.local) {
    if (!isLocal(cfg.site) || !isLocal(cfg.api)) throw new Error('JOURNEYS_LOCAL=1 only works on localhost');
    const { PASSWORD, seed } = await import('../e2e-live/helpers.mjs');
    const mail = `owner-journeys-${Date.now()}@nm7.si`;
    const { secret } = seed('admin', mail, 'owner', PASSWORD);
    admin = { email: mail, password: PASSWORD, totp: secret };
    seed('site-autoapply', 'on'); // Auto Apply's global switch (approving needs it on)
    const DESC = 'Build weekly dashboards in SQL and Power BI for our retail stores. Freshers are welcome; training is given.';
    const tag = Date.now().toString(36);
    for (const extra of [{ applyMethod: 'link', applyUrl: `https://jobs${tag}.example/apply` }, { applyMethod: 'email', applyEmail: `hr@jobs${tag}.example` }, { applyMethod: 'link', applyUrl: `https://jobs${tag}.example/2`, experience: '1_3' }]) {
      seed('job', JSON.stringify({ title: `Data Analyst ${extra.applyMethod} ${tag}`, company: { name: `Journeyco ${tag}` }, description: DESC, locations: ['Hyderabad'], experience: 'fresher', skills: ['SQL', 'Power BI', 'Excel'], ...extra }));
    }
  }
  if (!admin.email || !admin.password || !admin.totp) {
    throw new Error('Set JOURNEYS_ADMIN_EMAIL, JOURNEYS_ADMIN_PASSWORD and JOURNEYS_ADMIN_TOTP (an admin who may open Settings)');
  }

  const api = await request.newContext({ baseURL: cfg.api, extraHTTPHeaders: { Origin: cfg.site } });
  try {
    const first = await ok(await api.post('/api/auth/admin/login', { data: { email: admin.email, password: admin.password } }), 'admin sign-in');
    if (first.status !== 'signed_in') await ok(await api.post('/api/auth/admin/verify', { data: { code: totp(admin.totp), trust: false } }), 'admin 2-step code');
    await api.storageState({ path: ADMIN_STATE });

    let list = await ok(await api.get('/api/admin/test-users'), 'Admin > Settings > Test users');
    if (!list.count && cfg.local) {
      await ok(await api.post('/api/admin/test-users'), 'create the test users');
      list = await ok(await api.get('/api/admin/test-users'), 'Admin > Settings > Test users');
    }
    if (!list.count) throw new Error('No test users yet: create them in Admin > Settings > Test users first');
    const bad = list.users.map((u) => [u, notTestUserRow(u)]).filter(([, why]) => why);
    if (bad.length) throw new Error(`Refusing to run: ${bad.length} row(s) are not test users (${bad.slice(0, 3).map(([u, why]) => `#${u?.n}: ${why}`).join('; ')})`);

    const sample = pickSample(list.users, cfg.size, { seed: cfg.seed, only: cfg.only });
    if (cfg.local) {
      const { seed } = await import('../e2e-live/helpers.mjs');
      seed('journey-approvals', ...sample.map((u) => u.id));
    }
    writeFileSync(SAMPLE_FILE, JSON.stringify({ site: cfg.site, api: cfg.api, seed: cfg.seed, local: cfg.local, users: sample, startedAt: new Date().toISOString() }, null, 2));
    console.log(`Journeys: ${sample.length} test users (${sample.map((u) => `#${u.n} ${u.kind}/${u.resume}`).join(', ')}) on ${cfg.site}`);
  } finally {
    await api.dispose();
  }
}
