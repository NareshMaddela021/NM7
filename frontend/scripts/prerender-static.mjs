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

/** Public pages that get their own file (own title, description and canonical) but are not in the sitemap, and are
 * "noindex, follow" (src/lib/meta.js): /reports while no report is published (HIDDEN_UNTIL_READY; the API's
 * sitemap-reports.xml lists it once one is) and /status, an ops page that is not for search (NOT_FOR_SEARCH). */
export const UNLISTED_ROUTES = ['/reports', '/status'];

// the official pages about Nm7 that only scripts/prerender-features.mjs writes (/about and the feature pages, with their
// words and JSON-LD). /pricing and /playground keep their file from this step too; prerender-features.mjs, which runs
// after it, then writes them again with their words.
const FEATURE_ONLY = new Set(Object.values(PAGES).map((p) => p.path).filter((p) => p !== '/pricing' && p !== '/playground'));

/** The routes that get their own file: every static page except the home page (index.html itself), the blog and the
 * official pages only prerender-features.mjs writes, then the unlisted ones. */
export const STATIC_ROUTES = [...STATIC_PAGES.map(([p]) => p).filter((p) => p !== '/' && p !== '/blog' && !FEATURE_ONLY.has(p)), ...UNLISTED_ROUTES];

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
