// Draws a share card (src/lib/seo/ogCard.js) as a 1200 × 630 PNG, and answers the Edge Function api/og.js:
//   /og/job/<slug>.png   a job's own card (company, title, city, experience, work type, "Apply on Nm7")
//   /og/blog/<slug>.png  a blog post's card ("Nm7 Blog" and the post title)
// vercel.json rewrites those paths to /api/og?kind=job|blog&slug=<slug>.png. The job is read from the public API
// signed out (like any visitor); the post from the pre-rendered /blog/<slug>/post.json of this deploy. A missing,
// closed or expired job, an unknown post, a slow API or any drawing problem answers the plain default image instead
// (the /jobs card for a job, the blog card for a post), never an error, so a link preview always has a picture.
// Off switch: OG_CARDS=off (every per-page card is then the default image).
import { ImageResponse } from '@vercel/og';
import { OG_FILES, OG_FONTS, OG_HEIGHT, OG_TYPE, OG_WIDTH, blogCard, jobCard } from './ogCard.js';
import { API_DEFAULT, EXPERIENCE, JOB_TYPES } from './botReady.js';
import { jobIsOpen } from './jobPosting.js';
import { jobTitle } from '../jobTitle.js';

const API_TIMEOUT_MS = 4000;
const FONT_TIMEOUT_MS = 3000;
export const OG_CACHE = {
  card: 'public, max-age=3600, s-maxage=86400, stale-while-revalidate=604800',
  fallback: 'public, max-age=300, s-maxage=600, stale-while-revalidate=3600',
};

/** Draws a card. fonts: [{ name, weight, data: ArrayBuffer }]. Returns the PNG bytes (Uint8Array). */
export async function renderPng(element, fonts) {
  const res = new ImageResponse(element, {
    width: OG_WIDTH,
    height: OG_HEIGHT,
    fonts: fonts.map(({ name, weight, data }) => ({ name, weight, data, style: 'normal' })),
  });
  return new Uint8Array(await res.arrayBuffer());
}

async function withTimeout(fetchImpl, url, ms, init = {}) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), ms);
  try {
    return await fetchImpl(url, { ...init, signal: ctl.signal });
  } finally {
    clearTimeout(timer);
  }
}

let fontCache = null; // this deploy's fonts, kept while this function instance lives
export const resetFontCache = () => { fontCache = null; };
const bypass = (env) => (env.VERCEL_AUTOMATION_BYPASS_SECRET ? { 'x-vercel-protection-bypass': env.VERCEL_AUTOMATION_BYPASS_SECRET } : {});

/** The card fonts, read from this deploy (public/fonts/og/). */
export async function loadFonts(origin, { fetchImpl = fetch, env = {} } = {}) {
  if (fontCache) return fontCache;
  fontCache = await Promise.all(OG_FONTS.map(async (f) => {
    const res = await withTimeout(fetchImpl, `${origin}${f.file}`, FONT_TIMEOUT_MS, { headers: bypass(env) });
    if (!res.ok) throw new Error(`font ${f.file}: HTTP ${res.status}`);
    return { ...f, data: await res.arrayBuffer() };
  })).catch((e) => { fontCache = null; throw e; });
  return fontCache;
}

const SLUG = /^[a-z0-9][a-z0-9-]{0,119}$/i;
/** "python-developer-acme.png" -> "python-developer-acme" ('' if it isn't a slug). */
export const slugOf = (s) => { const t = String(s || '').replace(/\.png$/i, ''); return SLUG.test(t) ? t : ''; };

/** What a job's card says, from the public job (null for a missing or closed one: the default image is used). */
export function jobCardData(j, now = Date.now()) {
  if (!j || !jobIsOpen(j, now)) return null;
  const city = (j.locations || [])[0] || (j.remote ? 'Remote' : '');
  const workType = j.remote && (j.locations || []).length ? 'Remote' : JOB_TYPES[j.jobType] || '';
  return { title: jobTitle(j), company: j.company?.name || '', city, experience: EXPERIENCE[j.experience] || '', workType };
}

const png = (body, cache, extra = {}) => new Response(body, { status: 200, headers: { 'Content-Type': OG_TYPE, 'Cache-Control': cache, ...extra } });

/** The default image's bytes from this deploy; if even that fails, a redirect to it. */
async function fallback(origin, file, { fetchImpl, env }) {
  try {
    const res = await withTimeout(fetchImpl, `${origin}${file}`, FONT_TIMEOUT_MS, { headers: bypass(env) });
    if (res.ok) return png(await res.arrayBuffer(), OG_CACHE.fallback, { 'X-Nm7-Og': 'default' });
  } catch { /* the redirect below */ }
  return new Response(null, { status: 302, headers: { Location: `${origin}${file}`, 'Cache-Control': 'public, max-age=60' } });
}

/**
 * One request to /api/og?kind=job|blog&slug=<slug>.png -> a PNG.
 * env: NM7_API_BASE (else VITE_API_BASE, else the Render API), OG_CARDS=off.
 */
export async function handleOg(request, { fetchImpl = fetch, env = {}, now = Date.now(), render = renderPng } = {}) {
  const url = new URL(request.url);
  const kind = url.searchParams.get('kind') === 'blog' ? 'blog' : 'job';
  const slug = slugOf(url.searchParams.get('slug'));
  const deflt = kind === 'blog' ? OG_FILES.blog : OG_FILES.jobs;
  const ctx = { fetchImpl, env };
  if (!slug || String(env.OG_CARDS || '').toLowerCase() === 'off') return fallback(url.origin, deflt, ctx);
  let element;
  try {
    if (kind === 'job') {
      const api = String(env.NM7_API_BASE || env.VITE_API_BASE || API_DEFAULT).replace(/\/+$/, '');
      // signed out on purpose: only what anyone may see
      const res = await withTimeout(fetchImpl, `${api}/api/jobs/${encodeURIComponent(slug)}`, API_TIMEOUT_MS, { headers: { Accept: 'application/json' } });
      const data = res.ok ? jobCardData(await res.json(), now) : null;
      if (!data) return fallback(url.origin, deflt, ctx);
      element = jobCard(data);
    } else {
      const res = await withTimeout(fetchImpl, `${url.origin}/blog/${slug}/post.json`, API_TIMEOUT_MS, { headers: bypass(env) });
      const p = res.ok ? await res.json() : null;
      if (!p?.title) return fallback(url.origin, deflt, ctx);
      element = blogCard({ title: p.title, category: p.category?.name || '' });
    }
    const fonts = await loadFonts(url.origin, ctx);
    return png(await render(element, fonts), OG_CACHE.card);
  } catch {
    return fallback(url.origin, deflt, ctx);
  }
}
