// Bot-ready first HTML for the pages whose words come from the API: a job (/jobs/<slug>), a company
// (/companies/<slug>) and the salary guide (/salaries, /salaries/<role>). The blog and the static pages are
// already real HTML files made at build time (scripts/prerender-blog.mjs, prerender-static.mjs).
//
// The Vercel function api/page.js calls handle() for EVERY request to those paths (people and robots get the same
// answer: no user-agent check, so no cloaking). It reads the job (or company, or salary guide) from the public API,
// the way a signed-out visitor sees it, and puts into the built app shell (dist/app-shell.html):
//   - the real <title>, description, robots, canonical and OpenGraph tags;
//   - the page's words (the full job text) inside <div id="root">, in a wrapper that only shows when scripts are off
//     (robots that do not run scripts read the HTML; people get the app, which replaces it on its first render, so
//     nothing flashes and nothing moves);
//   - Google JobPosting JSON-LD for an open job (src/lib/seo/jobPosting.js, the same object the app adds).
// A closed or expired job answers 410 Gone with "This job has closed" and noindex; a missing one 404.
// If the API is slow or down, the plain app shell goes out (as before this change) with a short cache.
//
// Search landing pages (kind=landing, landingPage below) are made the same way.
// To make another kind of page bot-ready: add a builder below that returns
// { status, meta, body, jsonLd }, add its route to KINDS, and add a vercel.json rewrite to /api/page?kind=...
// The builders only escape and never trust the API's text: every value goes through esc() or jsonForScript().
import { esc } from '../blog/richtext.js';
import { page } from './page.js';
import { ORIGIN, descriptionHtml, jobIsOpen, jobPostingJsonLd } from './jobPosting.js';
import { jobTitle } from '../jobTitle.js';
import { isLandingSlug, landingDescription, landingIntro, landingJsonLd, landingTitle } from './landing.js';
import { JOBS_ALT, jobImagePath, ogUrl } from './ogMeta.js';

export const API_DEFAULT = 'https://nm7-api.onrender.com';
export const SHELL_PATH = '/app-shell.html';
const API_TIMEOUT_MS = 4000;
const SHELL_TIMEOUT_MS = 3000;

// how long Vercel's CDN keeps each answer (browsers always ask again: max-age=0). A new deploy empties the CDN.
export const CACHE = {
  ok: 'public, max-age=0, s-maxage=600, stale-while-revalidate=86400',
  gone: 'public, max-age=0, s-maxage=3600, stale-while-revalidate=86400',
  missing: 'public, max-age=0, s-maxage=300, stale-while-revalidate=3600',
  fallback: 'public, max-age=0, s-maxage=30',
};

// shown only when scripts are off (robots that read the HTML see it; the app replaces it for everyone else)
const HIDE = '<style>.nm7-ssr{display:none}@media (scripting:none){.nm7-ssr{display:block}}</style>';
const wrap = (inner) => `<div class="nm7-ssr"><main id="main" class="container">${inner}</main></div>`;

export const EXPERIENCE = { internship: 'Internship', fresher: 'Fresher', '0_1': '0–1 years', '1_3': '1–3 years', '3_5': '3–5 years', '5_8': '5–8 years', '8_12': '8–12 years', '12_15': '12–15 years', '15_plus': '15+ years', '3_plus': '3+ years' };
export const JOB_TYPES = { full_time: 'Full-time', internship: 'Internship', contract: 'Contract', part_time: 'Part-time' };
const clip = (s, n) => { const t = String(s ?? '').replace(/\s+/g, ' ').trim(); return t.length <= n ? t : `${t.slice(0, n - 1).trimEnd()}…`; };
const day = (ms) => new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'Asia/Kolkata' });
const rupees = (n) => `₹${Math.round(n).toLocaleString('en-IN')}`;
// the share image: an open job has its own card (api/og.js draws it); every other page here the /jobs card
const JOBS_IMAGE = { image: ogUrl('jobs'), imageAlt: JOBS_ALT };
const meta = (title, description, path, noindex = false, type = 'website', img = JOBS_IMAGE) => ({ title, description: clip(description, 160), canonical: `${ORIGIN}${path}`, noindex, type, ...img });
/** A job's own share card and its alt text. */
export const jobImage = (j) => ({ image: `${ORIGIN}${jobImagePath(j.slug)}`, imageAlt: clip(`${jobTitle(j)}${j.company?.name ? ` at ${j.company.name}` : ''}. Apply on Nm7`, 200) });

function salaryText(s) {
  if (!s || (s.min == null && s.max == null)) return '';
  const per = s.period === 'monthly' ? 'a month' : 'a year';
  if (s.min != null && s.max != null && s.min !== s.max) return `${rupees(s.min)}–${rupees(s.max)} ${per}`;
  return `${rupees(s.min ?? s.max)} ${per}`;
}

function whereText(j) {
  const cities = (j.locations || []).join(', ');
  if (!j.remote) return cities;
  return cities ? `Remote · ${cities}` : 'Remote';
}

/* ---------- the pages ---------- */

/** A job page: 200 with the full text and JobPosting while open; 410 with "This job has closed" once it is not. */
export function jobPage(j, now = Date.now()) {
  const title = jobTitle(j);
  const company = j.company?.name || '';
  const path = `/jobs/${j.slug}`;
  const open = jobIsOpen(j, now);
  const facts = [whereText(j), EXPERIENCE[j.experience], JOB_TYPES[j.jobType]].filter(Boolean);
  const crumbs = `<nav aria-label="Breadcrumb"><a href="/jobs">Jobs</a> / <span>${esc(title)}</span></nav>`;
  const head = `<h1>${esc(title)}</h1><p>${esc(company)}${facts.length ? ` · ${esc(facts.join(' · '))}` : ''}</p>`;
  if (!open) {
    const body = `${crumbs}<article>${head}<p role="status">This job has closed and no longer takes applications.</p><p><a href="/jobs">See open jobs on Nm7</a></p></article>`;
    return { status: 410, meta: meta(`Closed: ${title} · ${company} · Nm7`, `This job has closed: ${title} at ${company}. See open jobs on Nm7.`, path, true), body: wrap(body), jsonLd: [] };
  }
  const pay = salaryText(j.salary);
  const dates = [j.postedAt && `Posted ${day(j.postedAt)}`, j.closesAt && `Apply by ${day(j.closesAt)}`].filter(Boolean).join(' · ');
  const skills = (j.skills || []).length ? `<h2>Skills</h2><ul>${j.skills.map((s) => `<li>${esc(s)}</li>`).join('')}</ul>` : '';
  const edu = j.education ? `<p>Education: ${esc(j.education)}</p>` : '';
  const body = `${crumbs}<article>${head}${dates ? `<p>${esc(dates)}</p>` : ''}${pay ? `<p>Salary: ${esc(pay)}</p>` : ''}<h2>About the job</h2>${descriptionHtml(j.description)}${skills}${edu}<p><a href="${esc(path)}?apply=1">Apply on Nm7</a></p></article>`;
  const where = (j.locations || []).length ? `, ${j.locations.join(', ')}` : '';
  const description = `${title} at ${company}${where}. ${String(j.description || '').replace(/\s+/g, ' ').slice(0, 120)}`;
  return { status: 200, meta: meta(`${title} · ${company} · Nm7`, description, path, false, 'website', jobImage(j)), body: wrap(body), jsonLd: [jobPostingJsonLd(j, ORIGIN, now)].filter(Boolean) };
}

/** A company's public page: its name, about and open jobs, with Organization JSON-LD. */
export function companyPage(c) {
  const path = `/companies/${c.slug}`;
  const jobs = (c.jobs || []).map((j) => `<li><a href="/jobs/${esc(j.slug)}">${esc(jobTitle(j))}</a>${whereText(j) ? ` · ${esc(whereText(j))}` : ''}</li>`).join('');
  const facts = [c.industry, c.kind === 'individual' ? 'Individual employer' : ''].filter(Boolean).join(' · ');
  const site = /^https:\/\/[^\s"<>]+$/i.test(c.website || '') ? c.website : '';
  const body = `<nav aria-label="Breadcrumb"><a href="/jobs">Jobs</a></nav><h1>${esc(c.name)}</h1>${facts ? `<p>${esc(facts)}</p>` : ''}${c.about ? `<p>${esc(c.about)}</p>` : ''}${site ? `<p><a href="${esc(site)}" rel="noopener noreferrer nofollow">${esc(site.replace(/^https:\/\//, ''))}</a></p>` : ''}<h2>Open jobs</h2>${jobs ? `<ul>${jobs}</ul>` : '<p>No open jobs right now.</p>'}`;
  const org = { '@context': 'https://schema.org/', '@type': 'Organization', name: c.name, url: `${ORIGIN}${path}` };
  if (site) org.sameAs = site;
  if (/^https:\/\//i.test(c.logo || '')) org.logo = c.logo;
  else if (/^\/co-logo\/[a-z0-9-]+\.webp(\?v=\d+)?$/.test(c.logo || '')) org.logo = `${ORIGIN}${c.logo}`; // a careers-page company's logo
  return { status: 200, meta: meta(`Jobs at ${c.name} · Nm7`, c.about || `Open jobs at ${c.name} on Nm7, for freshers and experienced candidates.`, path), body: wrap(body), jsonLd: [org] };
}

const LEVELS = [['start', 'Starting (fresher, internship, 0–1 year)'], ['1_3', '1–3 years'], ['3_5', '3–5 years'], ['5_8', '5–8 years'], ['8_plus', '8+ years']];
const payText = (r) => (r ? `${rupees(r.min)}–${rupees(r.max)} a month ${r.city ? `in ${r.city}` : 'across India'} · based on ${r.jobs} jobs in the last ${r.days} days` : 'Not enough data yet');

/** The salary guide (all roles, or one role). The guide is indexed while it is shown; a role with enough data also
 * while only the guide is waiting for more roles (rolesOpen). */
export function salaryPage(d, role = '') {
  const one = role ? (d.roles || []).find((r) => r.id === role) : null;
  if (role && !one) return null;
  const rows = one ? [one] : d.roles || [];
  const path = role ? `/salaries/${one.id}` : '/salaries';
  const noindex = one ? !(one.ready && (d.visible || d.rolesOpen)) : !d.visible; // as src/lib/salaries.js indexable
  const list = rows.map((r) => `<li><strong>${role ? esc(r.title) : `<a href="/salaries/${esc(r.id)}">${esc(r.title)}</a>`}</strong> · ${esc(r.domain || '')}<ul>${LEVELS.map(([k, label]) => `<li>${esc(label)}: ${esc(payText(r.levels?.[k]))}</li>`).join('')}</ul></li>`).join('');
  const intro = `What jobs on Nm7 pay, by role and experience. A range shows only when at least ${Number(d.minJobs) || 20} real jobs (live, or from the last ${Number(d.days) || 90} days) have a salary; it is the middle half of their pay, in rupees a month.`;
  const body = `<h1>${one ? esc(`${one.title} salary`) : 'Salary guide'}</h1><p>${esc(intro)}</p>${role ? '<p><a href="/salaries">All roles</a></p>' : ''}<ul>${list}</ul><p>From job posts on Nm7 only. Nothing is guessed: with too few jobs we say so.</p>`;
  const title = one ? `${one.title} salary for freshers in India · Nm7` : 'Salary guide for freshers and experienced job seekers · Nm7';
  return { status: 200, meta: meta(title, one ? `Starting salaries for ${one.title} by experience, from real jobs on Nm7 only.` : 'Starting salaries by role, city and experience, from real jobs on Nm7 only.', path, noindex), body: wrap(body), jsonLd: [] };
}

/** A search landing page (/jobs/in/<city>, /jobs/<role>-in-<city>, /jobs/<level>-in-<city>, /jobs/<role>): the
 * live count, the intro from the real numbers (src/lib/seo/landing.js), the newest jobs, related pages, and
 * BreadcrumbList + ItemList. An old spelling of a city answers 301 to the one URL ({ redirect } from the API). */
export function landingPage(d) {
  if (d.redirect) return /^\/jobs\/[a-z0-9/-]{1,120}$/.test(d.redirect) ? { status: 301, location: d.redirect } : null;
  const crumbs = `<nav aria-label="Breadcrumb">${(d.breadcrumbs || []).slice(0, -1).map((c) => `<a href="${esc(c.path)}">${esc(c.name)}</a> / `).join('')}<span>${esc(d.title)}</span></nav>`;
  const intro = landingIntro(d).map((s) => `<p>${esc(s)}</p>`).join('');
  const jobs = (d.jobs || []).map((j) => `<li><a href="/jobs/${esc(j.slug)}">${esc(jobTitle(j))}</a> · ${esc(j.company?.name || '')}${whereText(j) ? ` · ${esc(whereText(j))}` : ''}${salaryText(j.salary) ? ` · ${esc(salaryText(j.salary))}` : ''}</li>`).join('');
  const more = d.count > (d.jobs || []).length ? `<p><a href="${esc(d.searchUrl || '/jobs')}">See all ${esc(d.count.toLocaleString('en-IN'))} on the job search</a></p>` : '';
  const rel = (d.related || []).map((x) => `<li><a href="${esc(x.path)}">${esc(x.title)}</a> (${esc(String(x.count))})</li>`).join('');
  const body = `${crumbs}<h1>${esc(d.title)}</h1>${intro}<h2>Newest jobs</h2><ul>${jobs}</ul>${more}${rel ? `<h2>Related searches</h2><ul>${rel}</ul>` : ''}`;
  return { status: 200, meta: meta(landingTitle(d), landingDescription(d), d.path), body: wrap(body), jsonLd: landingJsonLd(d, ORIGIN) };
}

const gone = (path, title, text) => ({ status: 404, meta: meta(`${title} · Nm7`, text, path, true), body: wrap(`<h1>${esc(title)}</h1><p><a href="/jobs">See open jobs on Nm7</a></p>`), jsonLd: [] });

/* ---------- routes ---------- */

const SLUG = /^[a-z0-9][a-z0-9-]{0,119}$/i;
const ROLE = /^[a-z0-9][a-z0-9_-]{0,59}$/i;
/** kind -> { check the slug, the API path, the page builder, the not-found page, the plain route meta }. */
export const KINDS = {
  job: { ok: (s) => SLUG.test(s), api: (s) => `/api/jobs/${encodeURIComponent(s)}`, build: (d, s, now) => jobPage(d, now), path: (s) => `/jobs/${s}`, missing: (p) => gone(p, 'This job isn’t on Nm7 any more', 'See the newest real jobs on Nm7.'), plain: ['Job', 'A job on the Nm7 job board.'] },
  company: { ok: (s) => SLUG.test(s) && s.length <= 80, api: (s) => `/api/companies/${encodeURIComponent(s)}`, build: (d) => companyPage(d), path: (s) => `/companies/${s}`, missing: (p) => gone(p, 'This company isn’t on Nm7', 'See open jobs on Nm7.'), plain: ['Company', 'A company hiring on Nm7.'] },
  landing: { ok: (s) => isLandingSlug(s.toLowerCase()), api: (s) => `/api/public/landing?slug=${encodeURIComponent(s)}`, build: (d) => landingPage(d), path: (s) => `/jobs/${s.toLowerCase()}`, missing: (p) => gone(p, 'Not enough jobs for this page right now', 'See the newest real jobs on Nm7.'), plain: ['Jobs', 'Real jobs on Nm7, for freshers and experienced job seekers.'] },
  salaries: { ok: (s) => !s || ROLE.test(s), api: () => '/api/public/salaries', build: (d, s) => salaryPage(d, s), path: (s) => (s ? `/salaries/${s}` : '/salaries'), missing: (p) => gone(p, 'We don’t have a salary guide for this role', 'See the salary guide on Nm7.'), plain: ['Salary guide for freshers in India', 'Starting salaries by role, city and experience, from real jobs on Nm7 only.'] },
};

/* ---------- the request ---------- */

let shellCache = null; // the app shell of this deploy, kept while this function instance lives

async function withTimeout(fetchImpl, url, ms, init = {}) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), ms);
  try {
    return await fetchImpl(url, { ...init, signal: ctl.signal });
  } finally {
    clearTimeout(timer);
  }
}

/** The built app shell (dist/app-shell.html, written by vite.config.js): index.html without the home page's preload. */
export async function loadShell(origin, { fetchImpl = fetch, env = {} } = {}) {
  if (shellCache) return shellCache;
  const headers = env.VERCEL_AUTOMATION_BYPASS_SECRET ? { 'x-vercel-protection-bypass': env.VERCEL_AUTOMATION_BYPASS_SECRET } : {};
  const res = await withTimeout(fetchImpl, `${origin}${SHELL_PATH}`, SHELL_TIMEOUT_MS, { headers });
  const html = res.ok ? await res.text() : '';
  if (!html.includes('<div id="root"></div>')) throw new Error(`app shell: HTTP ${res.status}`);
  shellCache = html;
  return html;
}
export const resetShellCache = () => { shellCache = null; };

const respond = (html, status, cache, noindex) => new Response(html, {
  status,
  headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': cache, ...(noindex ? { 'X-Robots-Tag': 'noindex, follow' } : {}) },
});

/**
 * One request to /api/page?kind=job|company|salaries&slug=... -> the page's first HTML.
 * env: NM7_API_BASE (else VITE_API_BASE, else the Render API), BOT_READY_PAGES=off (the off switch: plain shell).
 */
export async function handle(request, { fetchImpl = fetch, env = {}, now = Date.now() } = {}) {
  const url = new URL(request.url);
  const kind = KINDS[url.searchParams.get('kind')] ? url.searchParams.get('kind') : 'job';
  const slug = String(url.searchParams.get('slug') || '').trim();
  const K = KINDS[kind];
  const path = K.ok(slug) ? K.path(slug) : '/jobs';
  let shell;
  try {
    shell = await loadShell(url.origin, { fetchImpl, env });
  } catch {
    // no shell (should not happen on nm7.si): a tiny page that tries again, never cached
    return respond(`<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Nm7</title><meta http-equiv="refresh" content="2"></head><body><p>Loading Nm7… <a href="${esc(path)}">Open the page</a></p></body></html>`, 503, 'no-store', true);
  }
  // a salary or landing page whose numbers can't be read now is not indexed (its words would be the plain ones)
  const thin = kind === 'salaries' || kind === 'landing';
  const plain = () => respond(page(shell, meta(`${K.plain[0]} · Nm7`, K.plain[1], path, thin), ''), 200, CACHE.fallback, thin);
  if (String(env.BOT_READY_PAGES || '').toLowerCase() === 'off') return plain();
  if (!K.ok(slug)) {
    const p = K.missing(path);
    return respond(page(shell, p.meta, p.body, { head: HIDE }), 404, CACHE.missing, true);
  }
  const api = String(env.NM7_API_BASE || env.VITE_API_BASE || API_DEFAULT).replace(/\/+$/, '');
  let data;
  try {
    // signed out on purpose: no cookie, no token, so only what anyone may see comes back
    const res = await withTimeout(fetchImpl, `${api}${K.api(slug)}`, API_TIMEOUT_MS, { headers: { Accept: 'application/json' } });
    if (res.status === 404) {
      const p = K.missing(path);
      return respond(page(shell, p.meta, p.body, { head: HIDE }), 404, CACHE.missing, true);
    }
    if (!res.ok) return plain();
    data = await res.json();
  } catch {
    return plain(); // the API is asleep or slow: the app reads it in the browser, as before
  }
  let p;
  try {
    p = K.build(data, slug, now) || K.missing(path);
  } catch {
    return plain();
  }
  if (p.status === 301) {
    return new Response(null, { status: 301, headers: { Location: `${url.origin}${p.location}`, 'Cache-Control': CACHE.ok } });
  }
  const cache = p.status === 410 ? CACHE.gone : p.status === 404 ? CACHE.missing : CACHE.ok;
  const html = page(shell, p.meta, p.body, { jsonLd: p.jsonLd, jsonLdMark: kind === 'job' ? 'jobposting' : '', head: HIDE });
  return respond(html, p.status, cache, p.meta.noindex);
}
