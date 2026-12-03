// Nm7 load test (k6). Read loadtest/README.md before running it. Safe by design:
// - public read pages, plus test users only (the made-up accounts on @test.nm7.invalid that Admin creates);
// - the only change it makes is saving a test user's OWN resume with the same content it already has;
// - never payments, emails, AI calls, applications or a real person's account: every request goes through `call`,
//   which refuses anything not on the short list below, and the run stops before it starts if any signed-in account
//   is not a test user;
// - hard stop: k6 aborts the whole run once the error rate is over 5 % or p95 is over 3 s (thresholds, abortOnFail).
//
// Settings (environment variables):
//   BASE_URL      the site, e.g. https://nm7.si (home page)
//   API_URL       the API, e.g. https://nm7-api.onrender.com
//   LOADTEST_KEY  the key set as LOADTEST_KEY in Render (signs test users in; without it only public pages run)
//   MAX_VUS       virtual users at the top of the ramp (default 200)
//   RAMP          time to reach MAX_VUS (default 10m)
//   HOLD          time at MAX_VUS before ramping down (default 1m)
//   THINK         seconds a user waits between pages, average (default 2)
import http from 'k6/http';
import exec from 'k6/execution';
import { check, sleep, fail } from 'k6';
import { Counter } from 'k6/metrics';
import { KNOWN, isTestUser, uidOf } from './test-users.js';

const BASE = (__ENV.BASE_URL || 'https://nm7.si').replace(/\/+$/, '');
const API = (__ENV.API_URL || 'https://nm7-api.onrender.com').replace(/\/+$/, '');
const KEY = __ENV.LOADTEST_KEY || '';
const MAX_VUS = Math.max(1, parseInt(__ENV.MAX_VUS || '200', 10));
const RAMP = __ENV.RAMP || '10m';
const HOLD = __ENV.HOLD || '1m';
const THINK = Math.max(0, parseFloat(__ENV.THINK || '2'));
const ORIGIN = BASE.match(/^https?:\/\/[^/]+/)[0]; // the site: the API's origin check accepts changes from it only
const WANT = MAX_VUS; // signed-in test users wanted (with a resume): one per virtual user, or all there are

export const ENDPOINTS = ['home', 'search', 'job', 'me', 'resume_save'];
const LIMIT_P95 = 3000; // ms
const LIMIT_ERRORS = 0.05;

const refused = new Counter('safety_refused');

const stop = (t) => ({ threshold: t, abortOnFail: true, delayAbortEval: '20s' });
const thresholds = {
  'http_req_failed{phase:run}': [stop(`rate<${LIMIT_ERRORS}`)],
  'http_req_duration{phase:run}': [stop(`p(95)<${LIMIT_P95}`)],
  safety_refused: [{ threshold: 'count<1', abortOnFail: true }],
};
for (const ep of ENDPOINTS) {
  thresholds[`http_req_failed{ep:${ep}}`] = [stop(`rate<${LIMIT_ERRORS}`)];
  thresholds[`http_req_duration{ep:${ep}}`] = [stop(`p(95)<${LIMIT_P95}`)];
}

export const options = {
  scenarios: {
    ramp: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: RAMP, target: MAX_VUS },
        { duration: HOLD, target: MAX_VUS },
        { duration: '20s', target: 0 },
      ],
      gracefulRampDown: '10s',
      gracefulStop: '10s',
    },
  },
  thresholds,
  setupTimeout: '180s',
  summaryTrendStats: ['med', 'p(95)', 'avg', 'max', 'count'],
  userAgent: 'nm7-loadtest/1 (k6; test users only)',
  discardResponseBodies: false,
};

// ---------- the only requests this test may make ----------
const ALLOWED = [
  ['GET', BASE, /^\/$/],
  ['GET', API, /^\/api\/jobs(\?.*)?$/],
  ['GET', API, /^\/api\/jobs\/[A-Za-z0-9_-]+$/],
  ['GET', API, /^\/api\/auth\/me$/],
  ['GET', API, /^\/api\/me\/state$/],
  ['GET', API, /^\/api\/me\/resumes$/],
  ['PATCH', API, /^\/api\/me\/resumes\/[A-Za-z0-9_-]+$/], // the test user's own resume, same content
  ['POST', API, /^\/api\/public\/loadtest\/sign-in-link$/], // setup only: a test user's one-time link
  ['POST', API, /^\/api\/public\/demo-student$/], // setup only: opening that link
];

export function allowed(method, url) {
  return ALLOWED.some(([m, host, path]) => m === method && url.startsWith(host + '/') && path.test(url.slice(host.length)));
}

function call(method, url, body, params) {
  if (!allowed(method, url)) {
    refused.add(1);
    exec.test.abort(`Refused: ${method} ${url} is not on the load test's list`);
  }
  // a fresh, empty cookie jar for every request: a session is only ever sent on purpose (the Cookie header), and
  // setup's sign-ins never leak one test user's session into the next request
  return http.request(method, url, body, { ...params, jar: new http.CookieJar() });
}

const jsonHeaders = (extra) => ({ 'Content-Type': 'application/json', ...extra });

// ---------- setup: sign test users in and prove every account is a test user ----------
const setupTags = { ep: 'setup', phase: 'setup' };

function refuse(why) {
  refused.add(1);
  exec.test.abort(`Refused: ${why}. Nothing was changed.`);
}

// test user n, signed in; null when there is no test user n (the last one was n - 1)
function signIn(n) {
  const link = call('POST', `${API}/api/public/loadtest/sign-in-link`, JSON.stringify({ n }), {
    headers: jsonHeaders({ 'X-Loadtest-Key': KEY }),
    tags: setupTags,
  });
  const code = link.status === 404 || link.status === 422 ? (link.json('error.code') || '') : '';
  if (link.status === 422 || code === 'no_test_user') return null;
  if (link.status !== 200) fail(`Test user ${n}: no sign-in link (HTTP ${link.status}). Is LOADTEST_KEY set in Render?`);
  const { token, user } = link.json();
  if (user !== uidOf(n)) refuse(`the API offered account ${user} for test user ${n}, which is not that test user`);
  const res = call('POST', `${API}/api/public/demo-student`, JSON.stringify({ token }), {
    headers: jsonHeaders(),
    tags: setupTags,
    redirects: 0,
  });
  const cookie = (res.cookies.nm7_session || [])[0];
  if (res.status !== 200 || !cookie) fail(`Test user ${n}: sign-in failed (HTTP ${res.status})`);
  const session = `nm7_session=${cookie.value}`;
  const me = call('GET', `${API}/api/auth/me`, null, { headers: { Cookie: session }, tags: setupTags });
  const who = me.status === 200 ? me.json() : {};
  // the safety lock: only a made-up test user (its fixed id and a @test.nm7.invalid address), never a real person
  if (!isTestUser(n, who)) refuse(`a signed-in account is not a test user (${who.id || 'unknown'})`);
  const resumes = call('GET', `${API}/api/me/resumes`, null, { headers: { Cookie: session }, tags: setupTags });
  const hasResume = resumes.status === 200 && (resumes.json() || []).length > 0;
  return { n, id: who.id, session, hasResume };
}

export function setup() {
  // one job to open on the job page, from the public search
  const s = call('GET', `${API}/api/jobs`, null, { tags: { ep: 'setup', phase: 'setup' } });
  if (s.status !== 200) fail(`The API did not answer the job search (HTTP ${s.status}) at ${API}`);
  const slugs = (s.json().items || []).map((j) => j.slug).filter(Boolean).slice(0, 10);
  if (!slugs.length) fail('No live jobs found: the job page cannot be tested');
  if (!KEY) fail('LOADTEST_KEY is not set: the signed-in steps (/me, resume save) need it. See loadtest/README.md');
  // the id check itself first: test-users.js must make the same ids as the backend
  for (const [n, id] of Object.entries(KNOWN)) if (uidOf(Number(n)) !== id) refuse(`test user id check is broken (${n})`);
  // test users 1, 2, 3 ... until there is no next one, or enough with a resume were found (however many Admin made)
  const users = [];
  for (let n = 1; users.length < WANT; n += 1) {
    const u = signIn(n);
    if (!u) break;
    if (u.hasResume) users.push(u);
  }
  if (!users.length) fail('No test users with a resume: create the test users in Admin first (Admin → Settings → Test users)');
  console.log(`Signed in ${users.length} test users with a resume (shared by up to ${MAX_VUS} virtual users)`);
  return { slugs, users };
}

// ---------- one visit ----------
const QUERIES = ['', 'data analyst', 'java developer', 'sales', 'fresher', 'customer support', 'python'];
const CITIES = ['', 'Hyderabad', 'Bengaluru', 'Chennai', 'Pune', 'remote'];
const pick = (xs) => xs[Math.floor(Math.random() * xs.length)];
const pause = () => sleep(THINK * (0.5 + Math.random()));
const ok = (res, ep) => check(res, { [`${ep} 2xx`]: (r) => r.status >= 200 && r.status < 300 });

export default function (data) {
  const tags = (ep) => ({ ep, phase: 'run' });
  const user = data.users[(exec.vu.idInTest - 1) % data.users.length];
  const auth = { Cookie: user.session };

  ok(call('GET', `${BASE}/`, null, { tags: tags('home') }), 'home');
  pause();

  const q = pick(QUERIES);
  const city = pick(CITIES);
  const params = [q && `q=${encodeURIComponent(q)}`, city && `city=${encodeURIComponent(city)}`].filter(Boolean).join('&');
  ok(call('GET', `${API}/api/jobs${params ? `?${params}` : ''}`, null, { tags: tags('search') }), 'search');
  pause();

  ok(call('GET', `${API}/api/jobs/${pick(data.slugs)}`, null, { tags: tags('job') }), 'job');
  pause();

  ok(call('GET', `${API}/api/me/state`, null, { headers: auth, tags: tags('me') }), 'me');
  pause();

  // resume save: the test user's own active resume, saved with the content it already has (nothing changes)
  const list = call('GET', `${API}/api/me/resumes`, null, { headers: auth, tags: { ep: 'resume_list', phase: 'run' } });
  const resumes = list.status === 200 ? list.json() : [];
  const r = resumes.find((x) => x.active) || resumes[0];
  if (r) {
    const saved = call('PATCH', `${API}/api/me/resumes/${encodeURIComponent(r.id)}`, JSON.stringify({ data: r.data }), {
      headers: jsonHeaders({ ...auth, Origin: ORIGIN }),
      tags: tags('resume_save'),
    });
    ok(saved, 'resume_save');
  }
  pause();
}

// ---------- the plain report (summary.md, summary.json) ----------
function ms(v) {
  return v === undefined || v === null ? '-' : `${Math.round(v)} ms`;
}

function plannedSeconds() {
  const sec = (d) => {
    const m = String(d).match(/^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$/);
    return m ? (+m[1] || 0) * 3600 + (+m[2] || 0) * 60 + (+m[3] || 0) : 0;
  };
  return { ramp: sec(RAMP), total: sec(RAMP) + sec(HOLD) + 20 };
}

export function report(data) {
  const m = data.metrics || {};
  const rows = ENDPOINTS.map((ep) => {
    const d = (m[`http_req_duration{ep:${ep}}`] || {}).values || {};
    const f = (m[`http_req_failed{ep:${ep}}`] || {}).values || {};
    const errors = f.rate === undefined ? null : f.rate;
    const pass = d['p(95)'] !== undefined && d['p(95)'] < LIMIT_P95 && errors !== null && errors < LIMIT_ERRORS;
    const requests = d.count || 0;
    return requests ? { ep, requests, p50: d.med, p95: d['p(95)'], errors, pass } : { ep, requests, p50: null, p95: null, errors: null, pass: false };
  });
  const failed = [];
  for (const [name, metric] of Object.entries(m)) {
    for (const [expr, t] of Object.entries(metric.thresholds || {})) if (!t.ok) failed.push(`${name} ${expr}`);
  }
  const refusedN = ((m.safety_refused || {}).values || {}).count || 0;
  const ran = Math.round(((data.state || {}).testRunDurationMs || 0) / 1000);
  const plan = plannedSeconds();
  const vusAtStop = plan.ramp ? Math.min(MAX_VUS, Math.round((Math.min(ran, plan.ramp) / plan.ramp) * MAX_VUS)) : MAX_VUS;
  const anyRequests = rows.some((r) => r.requests > 0);
  const pass = anyRequests && failed.length === 0 && refusedN === 0;
  const stoppedEarly = ran + 15 < plan.total;
  const where = !anyRequests
    ? 'Stopped before the first visit (setup failed or was refused: see the k6 log).'
    : stoppedEarly
      ? `Stopped early after ${ran} s of ${plan.total} s planned, at about ${vusAtStop} of ${MAX_VUS} virtual users.`
      : `Ran the whole plan (${ran} s), up to ${MAX_VUS} virtual users.`;
  const lines = [
    `# Nm7 load test: ${pass ? 'PASS' : 'FAIL'}`,
    '',
    `- Site: ${BASE}`,
    `- API: ${API}`,
    `- Plan: 0 to ${MAX_VUS} virtual users over ${RAMP}, then ${HOLD} at ${MAX_VUS}`,
    `- ${where}`,
    `- Limits: p95 under ${LIMIT_P95} ms and errors under ${LIMIT_ERRORS * 100} % (the run stops at once when crossed)`,
    '',
    '| Endpoint | Requests | p50 | p95 | Errors | Result |',
    '| --- | ---: | ---: | ---: | ---: | --- |',
    ...rows.map((r) => `| ${r.ep} | ${r.requests} | ${ms(r.p50)} | ${ms(r.p95)} | ${r.errors === null ? '-' : `${(r.errors * 100).toFixed(2)} %`} | ${r.requests ? (r.pass ? 'pass' : 'FAIL') : 'not run'} |`),
    '',
  ];
  if (refusedN) lines.push(`Safety lock: ${refusedN} request(s) refused (not a test user, or not on the list). The run was stopped.`, '');
  if (failed.length) lines.push('Limits crossed:', ...failed.map((f) => `- ${f}`), '');
  return { md: lines.join('\n'), json: { pass, where, ranSeconds: ran, plannedSeconds: plan.total, maxVus: MAX_VUS, vusAtStop, rows, failed, refused: refusedN } };
}

export function handleSummary(data) {
  const out = report(data);
  return {
    stdout: `\n${out.md}\n`,
    'loadtest/out/summary.md': out.md,
    'loadtest/out/summary.json': JSON.stringify(out.json, null, 2),
  };
}
