// Nm7 load test (k6). Read loadtest/README.md before running it. Safe by design:
// - public read pages, plus test users only (the 100 made-up accounts on @test.nm7.invalid);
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
import { TEST_DOMAIN, TEST_USER_IDS, WITH_RESUME } from './test-users.js';

const BASE = (__ENV.BASE_URL || 'https://nm7.si').replace(/\/+$/, '');
const API = (__ENV.API_URL || 'https://nm7-api.onrender.com').replace(/\/+$/, '');
const KEY = __ENV.LOADTEST_KEY || '';
const MAX_VUS = Math.max(1, parseInt(__ENV.MAX_VUS || '200', 10));
const RAMP = __ENV.RAMP || '10m';
const HOLD = __ENV.HOLD || '1m';
const THINK = Math.max(0, parseFloat(__ENV.THINK || '2'));
const ORIGIN = BASE.match(/^https?:\/\/[^/]+/)[0]; // the site: the API's origin check accepts changes from it only
const SIGN_IN = Math.min(MAX_VUS, WITH_RESUME.length); // test users with a resume, shared by the virtual users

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
function signIn(n) {
  const link = call('POST', `${API}/api/public/loadtest/sign-in-link`, JSON.stringify({ n }), {
    headers: jsonHeaders({ 'X-Loadtest-Key': KEY }),
    tags: { ep: 'setup', phase: 'setup' },
  });
  if (link.status !== 200) fail(`Test user ${n}: no sign-in link (HTTP ${link.status}). Is LOADTEST_KEY set in Render and are the test users created?`);
  const { token, user } = link.json();
  if (!TEST_USER_IDS.includes(user)) {
    refused.add(1);
    exec.test.abort(`Refused: the API offered account ${user}, which is not a test user`);
  }
  const res = call('POST', `${API}/api/public/demo-student`, JSON.stringify({ token }), {
    headers: jsonHeaders(),
    tags: { ep: 'setup', phase: 'setup' },
    redirects: 0,
  });
  const cookie = (res.cookies.nm7_session || [])[0];
  if (res.status !== 200 || !cookie) fail(`Test user ${n}: sign-in failed (HTTP ${res.status})`);
  const session = `nm7_session=${cookie.value}`;
  const me = call('GET', `${API}/api/auth/me`, null, { headers: { Cookie: session }, tags: { ep: 'setup', phase: 'setup' } });
  const who = me.status === 200 ? me.json() : {};
  // the safety lock: only a made-up test user, never a real person
  if (!TEST_USER_IDS.includes(who.id) || !String(who.email || '').toLowerCase().endsWith(TEST_DOMAIN) || who.role !== 'customer') {
    refused.add(1);
    exec.test.abort(`Refused: a signed-in account is not a test user (${who.id || 'unknown'}). Nothing was changed.`);
  }
  return { n, id: who.id, session };
}

export function setup() {
  // one job to open on the job page, from the public search
  const s = call('GET', `${API}/api/jobs`, null, { tags: { ep: 'setup', phase: 'setup' } });
  if (s.status !== 200) fail(`The API did not answer the job search (HTTP ${s.status}) at ${API}`);
  const slugs = (s.json().items || []).map((j) => j.slug).filter(Boolean).slice(0, 10);
  if (!slugs.length) fail('No live jobs found: the job page cannot be tested');
  if (!KEY) fail('LOADTEST_KEY is not set: the signed-in steps (/me, resume save) need it. See loadtest/README.md');
  const users = WITH_RESUME.slice(0, SIGN_IN).map(signIn);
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
