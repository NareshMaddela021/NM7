// Build step (after the blog): writes a real HTML file for each public static route (/builder, /contact, the legal
// pages) with that route's own <title>, description, canonical URL and OpenGraph tags, so search engines and link
// previews (WhatsApp, LinkedIn) see the right text instead of the home page's. The file is the app shell: the app
// takes over as usual once its script runs. vercel.json rewrites each route to its file.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { metaFor } from '../src/lib/meta.js';
import { page, STATIC_PAGES } from './prerender-blog.mjs';
import { PAGES } from '../src/content/featurePages.js';
import { ogUrl } from '../src/lib/seo/ogMeta.js';
import { loadStatic } from './og-images.mjs';

const ORIGIN = 'https://nm7.si';

// the official pages about Nm7 (/about, the feature pages, /pricing, /playground) get their words and JSON-LD too:
// scripts/prerender-features.mjs writes them
const FEATURE_PATHS = new Set(Object.values(PAGES).map((p) => p.path));

/** Public pages that get their own file but are not in the sitemap. The code playground is listed here, but it is now
 * an official page about Nm7 (in the sitemap, written by scripts/prerender-features.mjs), so the filter below leaves
 * it out of this step. */
export const UNLISTED_ROUTES = ['/playground'];

/** The routes that get their own file: every static page except the home page (index.html itself), the blog and the
 * official pages about Nm7, then the unlisted ones (again without the official pages). */
export const STATIC_ROUTES = [...STATIC_PAGES.map(([p]) => p).filter((p) => p !== '/' && p !== '/blog'), ...UNLISTED_ROUTES].filter((p) => !FEATURE_PATHS.has(p));

/** The head meta for one route, in the shape `page()` takes. img: { image, imageAlt } (src/lib/seo/ogStatic.js
 * staticImage(): /jobs, /for-companies and /for-orgs have their own share image, the rest the home one). */
export function staticMeta(path, img = { image: ogUrl('home'), imageAlt: 'Nm7' }) {
  const m = metaFor(path);
  return { title: `${m.title} · Nm7`, description: m.description, noindex: m.noindex, canonical: `${ORIGIN}${path}`, type: 'website', ...img };
}

/** Writes dist/<route>/index.html for each static route. Returns the routes written. */
export async function prerenderStatic({ dist, log = console } = {}) {
  const template = readFileSync(join(dist, 'index.html'), 'utf8');
  const { staticImage, imageKeyFor } = await loadStatic();
  for (const route of STATIC_ROUTES) {
    const file = join(dist, route, 'index.html');
    mkdirSync(join(file, '..'), { recursive: true });
    writeFileSync(file, page(template, staticMeta(route, staticImage(imageKeyFor(route))), ''));
  }
  log.info?.(`[static] pre-rendered ${STATIC_ROUTES.length} pages with their own meta: ${STATIC_ROUTES.join(' ')}`);
  return STATIC_ROUTES;
}
