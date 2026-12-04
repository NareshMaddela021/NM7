// Build step (after prerender-static.mjs): the official pages about Nm7 (/about, /auto-apply, /chrome-helper,
// /skill-checks, /playground, /pricing) as real HTML files with their own <title>, description, canonical, OpenGraph,
// JSON-LD (WebPage or AboutPage, BreadcrumbList, FAQPage, and Organization on /about) and their words, plus
// /llms-full.txt and /pricing.md in plain Markdown. Everything comes from src/content/featurePages.js through
// src/lib/featurePages.js, the same code the app renders, so the files never drift from the pages.
//
// The live parts (which features are open, the open jobs and experience range, the prices, whether payments are on)
// are read from the API once per build (BLOG_API_BASE, else VITE_API_BASE: the same base the blog build reads). If
// the API can't be reached the build still succeeds: the files then list only the always-on features, leave out the
// numbers and send readers to the live pages. The page words are inside a wrapper that shows only when scripts are off
// (robots that do not run scripts read them; people get the app, which replaces them on its first render, so nothing
// flashes or moves). vercel.json rewrites each route to its file.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { PAGES, PAGE_ORDER, withPricing } from '../src/content/featurePages.js';
import { llmsFull, pageHtml, pageJsonLd, pricingMarkdown } from '../src/lib/featurePages.js';
import { olderBase, page } from './prerender-blog.mjs';
import { ogUrl } from '../src/lib/seo/ogMeta.js';
import { loadStatic } from './og-images.mjs';

const ORIGIN = 'https://nm7.si';
const TIMEOUT_MS = 20_000;
// the same "show only without scripts" wrapper the bot-ready pages use (round P1)
const HIDE = '<style>.nm7-ssr{display:none}@media (scripting:none){.nm7-ssr{display:block}}</style>';
const jsonForScript = (v) => JSON.stringify(v).replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');

export const FEATURE_ROUTES = PAGE_ORDER.map((k) => PAGES[k].path);

/** The head meta for one page, in the shape `page()` takes. img: { image, imageAlt } (src/lib/seo/ogStatic.js
 * staticImage(): /playground and /auto-apply have their own share image, the rest the home one). */
export const featureMeta = (p, img = { image: ogUrl('home'), imageAlt: 'Nm7' }) => ({ title: `${p.metaTitle} · Nm7`, description: p.description, noindex: false, canonical: `${ORIGIN}${p.path}`, type: 'website', ...img });

async function getJson(fetchImpl, url) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), TIMEOUT_MS);
  try {
    const r = await fetchImpl(url, { signal: ctl.signal, headers: { accept: 'application/json' } });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return await r.json();
  } finally {
    clearTimeout(timer);
  }
}

/** The live parts from the API: { live, stats, prices, payMode, readAt }. Never throws: a part it can't read is null. */
export async function readLive({ base = olderBase(), fetchImpl = globalThis.fetch, log = console, now = new Date() } = {}) {
  const ctx = { live: null, stats: null, prices: null, payMode: null, readAt: now.toISOString().slice(0, 10) };
  const b = String(base || '').replace(/\/+$/, '');
  if (!b || !fetchImpl) {
    log.warn?.('[features] no API base (BLOG_API_BASE / VITE_API_BASE): only the always-on features, no live numbers');
    return ctx;
  }
  const [about, prices, pay] = await Promise.allSettled([
    getJson(fetchImpl, `${b}/api/public/about`),
    getJson(fetchImpl, `${b}/api/public/prices`),
    getJson(fetchImpl, `${b}/api/public/payment-mode`),
  ]);
  if (about.status === 'fulfilled' && about.value && typeof about.value.live === 'object') {
    ctx.stats = about.value;
    ctx.live = about.value.live;
  } else log.warn?.(`[features] could not read /api/public/about (${about.reason?.message || 'bad answer'}): only the always-on features`);
  if (prices.status === 'fulfilled' && prices.value?.plans) ctx.prices = prices.value;
  else log.warn?.('[features] could not read /api/public/prices: /pricing.md points to the live page');
  if (pay.status === 'fulfilled' && pay.value?.mode) ctx.payMode = pay.value.mode;
  return ctx;
}

/** One page's HTML file. */
export function featureFile(template, p, ctx, img) {
  const blocks = pageJsonLd(p, ctx);
  const tags = blocks.map((j) => `<script type="application/ld+json" data-nm7="feature">${jsonForScript(j)}</script>`).join('\n    ');
  const body = `<div class="nm7-ssr"><main id="main" class="container">${pageHtml(p, ctx)}</main></div>`;
  const html = page(template, featureMeta(p, img), body);
  return html.replace('</head>', () => `    ${tags}\n    ${HIDE}\n  </head>`);
}

/** Writes dist/<route>/index.html for each page, dist/llms-full.txt and dist/pricing.md. Returns what it wrote. */
export async function prerenderFeatures({ dist, log = console, ctx = null, ...opts } = {}) {
  const live = ctx || (await readLive({ log, ...opts }));
  const template = readFileSync(join(dist, 'index.html'), 'utf8');
  const { staticImage, imageKeyFor } = await loadStatic();
  for (const k of PAGE_ORDER) {
    const p = withPricing(PAGES[k], live.prices?.visible);
    const file = join(dist, p.path, 'index.html');
    mkdirSync(join(file, '..'), { recursive: true });
    writeFileSync(file, featureFile(template, p, live, staticImage(imageKeyFor(p.path))));
  }
  writeFileSync(join(dist, 'llms-full.txt'), llmsFull(live));
  writeFileSync(join(dist, 'pricing.md'), pricingMarkdown(live));
  log.info?.(`[features] pre-rendered ${FEATURE_ROUTES.join(' ')}, /llms-full.txt and /pricing.md (${live.live ? 'live switches read' : 'live switches not read'})`);
  return { routes: FEATURE_ROUTES, ctx: live };
}
