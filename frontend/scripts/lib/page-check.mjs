// One check for a page listed in a sitemap, shared by the unit test (scripts/sitemap-pages.test.mjs, on the built
// files) and the read-only live check (scripts/sitemap-smoke.mjs, on https://nm7.si): the page answers 200 itself
// (no redirect, never to /login), has its own <title> (not the home page's, except on /), exactly one canonical that
// is its own URL, and is not "noindex" (a page in a sitemap must be indexable). Plain JS, no imports.

const ENTITIES = { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'", '&#x27;': "'" };
const decode = (s) => String(s || '').replace(/&(amp|lt|gt|quot|#39|#x27);/g, (m) => ENTITIES[m]);

/** The page's <title> text ('' when there is none). */
export const titleOf = (html) => decode((String(html).match(/<title>([\s\S]*?)<\/title>/i) || [])[1]).trim();
/** Every canonical URL in the page. */
export const canonicalsOf = (html) => [...String(html).matchAll(/<link\s+rel="canonical"\s+href="([^"]*)"/gi)].map((m) => decode(m[1]));
/** The robots meta tag's content ('' when there is none). */
export const robotsOf = (html) => decode((String(html).match(/<meta\s+name="robots"\s+content="([^"]*)"/i) || [])[1]);

/** The <loc> URLs of a sitemap or sitemap index. */
export const locsOf = (xml) => [...String(xml).matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => decode(m[1]).trim());

/**
 * What is wrong with one page (empty: nothing).
 * loc: the URL as the sitemap lists it; status / location: the answer to a GET that does not follow redirects;
 * html: its body; homeTitle: the home page's <title> text.
 */
export function pageProblems({ loc, status, location = '', html = '', homeTitle = '' }) {
  const out = [];
  const path = new URL(loc).pathname;
  if (status >= 300 && status < 400) {
    const toLogin = /^(https?:\/\/[^/]+)?\/login(\/|\?|$)/.test(location);
    return [`redirects (${status}) to ${location || '(no location)'}${toLogin ? ': the sign-in page' : ''}`];
  }
  if (status !== 200) return [`HTTP ${status}`];
  const title = titleOf(html);
  if (!title) out.push('no <title>');
  else if (path !== '/' && homeTitle && title === homeTitle) out.push(`has the home page's title ("${title}")`);
  const canon = canonicalsOf(html);
  if (canon.length !== 1) out.push(`${canon.length} canonical tags`);
  if (canon.length && canon[0] !== loc) out.push(`canonical is ${canon[0]}, not its own URL ${loc}`);
  if (/noindex/i.test(robotsOf(html))) out.push('is "noindex" although the sitemap lists it');
  return out;
}
