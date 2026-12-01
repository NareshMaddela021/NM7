// Pure helpers of the user journeys (no browser): the settings read from the environment, the test-user safety
// checks, the sample picker and the token hider. Tested in scripts/journeys-lib.test.mjs.
import { createHash } from 'node:crypto';

export const TEST_DOMAIN = 'test.nm7.invalid'; // backend/app/core/testusers.py DOMAIN
export const TEST_COUNT = 100; // backend/app/core/testusers.py COUNT
const NAMESPACE_URL = '6ba7b811-9dad-11d1-80b4-00c04fd430c8';

/** Python's uuid.uuid5(namespace, name). */
export function uuid5(name, namespace = NAMESPACE_URL) {
  const ns = Buffer.from(namespace.replace(/-/g, ''), 'hex');
  const h = createHash('sha1').update(Buffer.concat([ns, Buffer.from(name, 'utf8')])).digest().subarray(0, 16);
  h[6] = (h[6] & 0x0f) | 0x50;
  h[8] = (h[8] & 0x3f) | 0x80;
  const x = h.toString('hex');
  return `${x.slice(0, 8)}-${x.slice(8, 12)}-${x.slice(12, 16)}-${x.slice(16, 20)}-${x.slice(20)}`;
}

/** Test user n's fixed id (backend/app/core/testusers.py uid_of). */
export const testUserId = (n) => uuid5(`https://nm7.si/test-user/${String(n).padStart(3, '0')}`);
/** Test user n's address (backend/app/admin/test_users.py person). */
export const testUserEmail = (n) => `user${String(n).padStart(3, '0')}@${TEST_DOMAIN}`;

/**
 * Why a row from GET /api/admin/test-users is NOT a test user we may sign in as (null = it is one). The list itself
 * only holds demo-flagged accounts with the fixed test-user ids; this checks it again on our side.
 */
export function notTestUserRow(u) {
  if (!u || !Number.isInteger(u.n) || u.n < 1 || u.n > TEST_COUNT) return 'number outside 1-100';
  if (u.id !== testUserId(u.n)) return 'id is not a test-user id';
  if (!/\(test\)$/.test(String(u.name || ''))) return 'name does not end in "(test)"';
  return null;
}

/** Why the signed-in account (GET /api/auth/me) is NOT the test user we asked for (null = it is). */
export function notTestUserAccount(me, n) {
  if (!me || typeof me !== 'object') return 'no account';
  const mail = String(me.email || '').toLowerCase();
  if (!mail.endsWith(`@${TEST_DOMAIN}`)) return 'address is not on @test.nm7.invalid';
  if (mail !== testUserEmail(n)) return 'a different test user';
  if (me.id !== testUserId(n)) return 'id is not this test user';
  if (me.role !== 'customer') return 'not a customer account';
  if (me.view) return 'an admin view, not the test user';
  return null;
}

/** A small seeded random (mulberry32), so a run can be repeated with the same JOURNEYS_SEED. */
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const KINDS = ['student', 'fresher', 'experienced', 'senior'];
const STAGES = ['full', 'started', 'none'];

/**
 * N test users, a mix of the kinds (student, fresher, experienced, senior) and resume stages (full, started, none):
 * one from each kind with a full resume first, then started, then none, then round again. `only` (numbers) picks
 * exactly those instead.
 */
export function pickSample(users, size, { seed = 1, only = [] } = {}) {
  if (only.length) {
    const byN = new Map(users.map((u) => [u.n, u]));
    return only.map((n) => { const u = byN.get(n); if (!u) throw new Error(`test user ${n} is not in the list (create the test users first)`); return u; });
  }
  const rand = rng(seed);
  const groups = [];
  for (const stage of STAGES) for (const kind of KINDS) groups.push(users.filter((u) => u.kind === kind && u.resume === stage));
  for (const g of groups) for (let i = g.length - 1; i > 0; i -= 1) { const j = Math.floor(rand() * (i + 1)); [g[i], g[j]] = [g[j], g[i]]; }
  const out = [];
  while (out.length < Math.min(size, users.length)) {
    let took = false;
    for (const g of groups) {
      if (out.length >= size) break;
      const u = g.shift();
      if (u) { out.push(u); took = true; }
    }
    if (!took) break;
  }
  return out;
}

/** Hides one-time sign-in tokens in any text (a URL fragment "#t=…" or a "token" field). */
export const hide = (s) => String(s ?? '')
  .replace(/#t=[^\s'"&)]+/g, '#t=<hidden>')
  .replace(/("?token"?\s*[:=]\s*"?)[A-Za-z0-9_-]{16,}/gi, '$1<hidden>');

/** The API that serves a site: JOURNEYS_API, else the known one for nm7.si / the local stack. */
export function apiFor(site, explicit = '') {
  if (explicit) return explicit.replace(/\/$/, '');
  const u = new URL(site);
  if (u.hostname === 'nm7.si' || u.hostname === 'www.nm7.si') return 'https://nm7-api.onrender.com';
  if (u.hostname === 'localhost' && u.port === '5182') return 'http://localhost:8001';
  throw new Error(`Set JOURNEYS_API: the API address for ${site} is not known`);
}

export const isLocal = (site) => ['localhost', '127.0.0.1'].includes(new URL(site).hostname);

/** The settings, from environment variables (never from the code). */
export function settings(env = process.env) {
  const local = env.JOURNEYS_LOCAL === '1';
  const site = (local ? 'http://localhost:5182' : env.JOURNEYS_URL || '').replace(/\/$/, '');
  if (!site) throw new Error('Set JOURNEYS_URL (the site to test, e.g. https://nm7.si) or JOURNEYS_LOCAL=1');
  const size = Number(env.JOURNEYS_SAMPLE || 10);
  if (!Number.isInteger(size) || size < 1 || size > TEST_COUNT) throw new Error('JOURNEYS_SAMPLE must be 1-100');
  const only = String(env.JOURNEYS_USERS || '').split(/[\s,]+/).filter(Boolean).map(Number);
  if (only.some((n) => !Number.isInteger(n) || n < 1 || n > TEST_COUNT)) throw new Error('JOURNEYS_USERS: test user numbers 1-100');
  return {
    local,
    site,
    api: apiFor(site, env.JOURNEYS_API || ''),
    size: only.length || size,
    only,
    seed: Number(env.JOURNEYS_SEED || Date.now() % 1e9),
    admin: { email: env.JOURNEYS_ADMIN_EMAIL || '', password: env.JOURNEYS_ADMIN_PASSWORD || '', totp: env.JOURNEYS_ADMIN_TOTP || '' },
  };
}
