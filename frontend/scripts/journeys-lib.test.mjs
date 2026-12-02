// The user journeys' safety checks, sample picker, token hider and report (frontend/journeys).
import { describe, expect, it } from 'vitest';
import { apiFor, hide, notTestUserAccount, notTestUserRow, pickSample, settings, testUserEmail, testUserId, uuid5 } from '../journeys/lib.mjs';
import { isDemoItem } from '../journeys/flows.mjs';
import { build } from '../journeys/report.mjs';

const KINDS = ['student', 'fresher', 'experienced', 'senior'];
const STAGES = ['none', 'started', 'full', 'full', 'full'];
// the 100 rows GET /api/admin/test-users returns (backend/app/admin/test_users.py person / _row)
const ROWS = Array.from({ length: 100 }, (_, i) => ({ n: i + 1, id: testUserId(i + 1), name: `Asha Rao (test)`, kind: KINDS[i % 4], resume: STAGES[i % 5], opened: false }));

describe('test-user ids and addresses', () => {
  it('match the backend (uuid5 of the fixed URL)', () => {
    expect(uuid5('https://nm7.si/test-user/001')).toBe('f23adb95-6149-5877-a97b-5862e7c656ca');
    expect(testUserId(37)).toBe('4a37ea5a-4a98-561b-bc69-b29d4ae93f45');
    expect(testUserId(100)).toBe('5213f8c7-f819-5fd3-8de6-9ef745ce79d6');
    expect(testUserEmail(7)).toBe('user007@test.nm7.invalid');
  });
});

describe('refuses anyone who is not a test user', () => {
  it('admin list rows', () => {
    expect(notTestUserRow(ROWS[0])).toBeNull();
    expect(notTestUserRow({ ...ROWS[0], id: testUserId(2) })).toMatch(/id/);
    expect(notTestUserRow({ ...ROWS[0], id: '9b2f4d1c-0000-4000-8000-000000000000' })).toMatch(/id/);
    expect(notTestUserRow({ ...ROWS[0], name: 'Asha Rao' })).toMatch(/test/);
    expect(notTestUserRow({ ...ROWS[0], n: 101 })).toMatch(/1-100/);
    expect(notTestUserRow(null)).not.toBeNull();
  });
  it('the signed-in account', () => {
    const me = { id: testUserId(5), email: 'user005@test.nm7.invalid', role: 'customer', view: null };
    expect(notTestUserAccount(me, 5)).toBeNull();
    expect(notTestUserAccount({ ...me, email: 'asha@gmail.com' }, 5)).toMatch(/test\.nm7\.invalid/);
    expect(notTestUserAccount({ ...me, email: 'user005@test.nm7.invalid.evil.com' }, 5)).toMatch(/test\.nm7\.invalid/);
    expect(notTestUserAccount({ ...me, email: 'user006@test.nm7.invalid' }, 5)).toMatch(/different/);
    expect(notTestUserAccount({ ...me, id: testUserId(6) }, 5)).toMatch(/id/);
    expect(notTestUserAccount({ ...me, role: 'admin' }, 5)).toMatch(/customer/);
    expect(notTestUserAccount({ ...me, view: { mode: 'as' } }, 5)).toMatch(/view/);
    expect(notTestUserAccount(undefined, 5)).not.toBeNull();
  });
});

describe('the sample', () => {
  it('mixes every kind and resume stage, no one twice', () => {
    const s = pickSample(ROWS, 10, { seed: 42 });
    expect(s).toHaveLength(10);
    expect(new Set(s.map((u) => u.n)).size).toBe(10);
    expect(new Set(s.map((u) => u.kind))).toEqual(new Set(KINDS));
    expect(new Set(s.map((u) => u.resume))).toEqual(new Set(['full', 'started', 'none']));
    expect(s.slice(0, 4).map((u) => u.kind)).toEqual(KINDS);
    expect(pickSample(ROWS, 10, { seed: 42 })).toEqual(s); // the same seed, the same people
  });
  it('never more than there are; exact numbers when asked', () => {
    expect(pickSample(ROWS.slice(0, 3), 10)).toHaveLength(3);
    expect(pickSample(ROWS, 100, { seed: 1 })).toHaveLength(100);
    expect(pickSample(ROWS, 10, { only: [3, 17] }).map((u) => u.n)).toEqual([3, 17]);
    expect(() => pickSample(ROWS.slice(0, 5), 10, { only: [50] })).toThrow(/not in the list/);
  });
});

describe('settings come from the environment', () => {
  it('needs a site; knows the nm7.si API; checks the numbers', () => {
    expect(() => settings({})).toThrow(/JOURNEYS_URL/);
    const s = settings({ JOURNEYS_URL: 'https://nm7.si/', JOURNEYS_ADMIN_EMAIL: 'a@nm7.si' });
    expect(s).toMatchObject({ site: 'https://nm7.si', api: 'https://nm7-api.onrender.com', size: 10, local: false });
    expect(settings({ JOURNEYS_LOCAL: '1' })).toMatchObject({ site: 'http://localhost:5182', api: 'http://localhost:8001', local: true });
    expect(settings({ JOURNEYS_URL: 'https://nm7.si', JOURNEYS_USERS: '3, 17' })).toMatchObject({ size: 2, only: [3, 17] });
    expect(() => settings({ JOURNEYS_URL: 'https://nm7.si', JOURNEYS_SAMPLE: '0' })).toThrow(/1-100/);
    expect(() => settings({ JOURNEYS_URL: 'https://nm7.si', JOURNEYS_USERS: '101' })).toThrow(/1-100/);
    expect(() => apiFor('https://example.com')).toThrow(/JOURNEYS_API/);
    expect(apiFor('https://example.com', 'https://api.example.com/')).toBe('https://api.example.com');
  });
});

describe('sign-in tokens never show', () => {
  it('hides the link fragment and token fields', () => {
    const tok = 'AbCdEfGhIjKlMnOpQrStUvWxYz0123456789_-xyz';
    expect(hide(`page.goto: net::ERR at http://localhost:5182/demo-student#t=${tok} waiting`)).not.toContain(tok);
    expect(hide(`{"path":"/demo-student#t=${tok}"}`)).not.toContain(tok);
    expect(hide(`{"token": "${tok}"}`)).not.toContain(tok);
    expect(hide('nothing secret here')).toBe('nothing secret here');
  });
});

describe('Auto Apply: only demo jobs are approved', () => {
  it('needs the demo mark and a demo company job id', () => {
    expect(isDemoItem({ demo: true, job: { id: 'demo-tech-solutions-job-approve' } })).toBe(true);
    expect(isDemoItem({ demo: false, job: { id: 'demo-tech-solutions-job-approve' } })).toBe(false);
    expect(isDemoItem({ demo: true, job: { id: '665f1c2e9b1e8a0012345678' } })).toBe(false);
    expect(isDemoItem({ job: { id: 'demo-x' } })).toBe(false);
    expect(isDemoItem(null)).toBe(false);
  });
});

describe('the report', () => {
  const j = (id, status, extra = {}) => ({ id, name: id, status, steps: [{ name: 'open', ok: status !== 'failed', detail: 'boom' }], problems: [], notes: [], screenshot: `shots/${id}.jpg`, ms: 1000, ...extra });
  it('counts by journey, user type and size; a failure is listed with its screenshot', () => {
    const users = [
      { user: { n: 1, kind: 'student', resume: 'full' }, sizes: { desktop: { journeys: [j('jobs', 'passed'), j('playground', 'skipped', { notes: ['not available'] })] }, phone: { journeys: [j('jobs', 'failed'), j('playground', 'skipped', { notes: ['not available'] })] } } },
      { user: { n: 2, kind: 'senior', resume: 'none' }, sizes: { desktop: { journeys: [j('jobs', 'passed')] }, phone: { journeys: [j('jobs', 'passed')] } } },
    ];
    const r = build(users, { site: 'http://localhost:5182' });
    expect(r.status).toBe('failed 1');
    expect(r.total).toEqual({ passed: 3, failed: 1, skipped: 2 });
    expect(r.md).toContain('| jobs | 1 of 2 passed (1 failed) | - | - | 2 of 2 passed | 2 of 2 passed | 1 of 2 passed (1 failed) |');
    expect(r.md).toContain('| playground | skipped | - | - | - | skipped | skipped |');
    expect(r.md).toContain('step "open" failed: boom ([screenshot](shots/jobs.jpg))');
    expect(r.md).toContain('- playground: not available');
    expect(r.html).toContain('<img src="shots/jobs.jpg"');
    expect(build([users[1]]).status).toBe('passed');
  });
  it('a refused run is a failure', () => {
    expect(build([{ user: { n: 3, kind: 'student', resume: 'full' }, sizes: {}, refused: 'not a test user', error: 'x' }]).status).toBe('failed 1');
  });
});
