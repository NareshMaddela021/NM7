// Search Console fix (Dec 1): old addresses that answered 404 and where each one goes now. vercel.json "redirects"
// carries the same rules as 301s (src/lib/seo/redirects.test.js keeps the two in step), and the blog build points
// links inside articles straight at the new address, so no internal link goes through a redirect or a 404.
// To add more after the Search Console export: docs/seo/gsc-404-fix.md (scripts/gsc-404-map.mjs suggests them).

/** [old path, new path]. Only paths with a clear new home; anything else keeps its real 404. */
export const REDIRECTS = [
  // the old About Asuraa articles, rewritten for Nm7 under new slugs (backend/app/blog/rebrand.py RENAMED_SLUGS)
  ['/blog/what-is-asuraa', '/blog/what-is-nm7'],
  ['/blog/how-to-use-asuraa-to-find-jobs', '/blog/how-to-use-nm7-to-find-jobs'],
  ['/blog/is-asuraa-free-and-how-we-verify-jobs', '/blog/is-nm7-free-and-how-we-verify-jobs'],
  // older articles merged into the site post that owns their search query (docs/seo/blog-updates, RENAMED_SLUGS)
  ['/blog/how-to-list-projects-on-a-resume', '/blog/projects-on-resume'],
  ['/blog/what-is-a-good-ats-score', '/blog/ats-score-explained'],
  // the same page under a second address (duplicate canonical)
  ['/index.html', '/'],
  ['/home', '/'],
  // old sign-up path (now the one sign-up page)
  ['/expert/join', '/signup?role=expert'],
  // common names of pages that live elsewhere on Nm7
  ['/resume-builder', '/builder'],
  ['/resume-templates', '/templates'],
  ['/ats-checker', '/pricing#scan'],
  ['/ats-score', '/pricing#scan'],
  ['/job-search', '/jobs'],
  ['/blog/tag/:tag', '/blog'],
  ['/blog/author/:name', '/blog'],
  ['/feed', '/blog'],
  ['/sitemap_index.xml', '/sitemap.xml'],
  ['/sitemap-index.xml', '/sitemap.xml'],
];

const toRe = (src) => new RegExp(`^${src.replace(/:[a-z]+/g, '[^/]+')}$`);
/** Where a path on nm7.si goes now (no query or hash), or null when it has no redirect. */
export function redirectFor(path) {
  const p = String(path || '').split(/[?#]/)[0].replace(/(.)\/+$/, '$1');
  const hit = REDIRECTS.find(([from]) => toRe(from).test(p));
  return hit ? hit[1] : null;
}
