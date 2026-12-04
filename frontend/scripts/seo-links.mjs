// Build step (Search Console fix): links inside articles that point at a page on nm7.si which is gone or moved are
// pointed straight at where it went, so no internal link ends in a 404 or goes through a redirect:
//   /blog/<slug> that moved (an alias)        -> /blog/<new slug>
//   /blog/<slug> that isn't on the site       -> /blog
//   an old path with a redirect (seo/redirects.js) -> its new path
//   https://www.nm7.si/x/                     -> https://nm7.si/x (one address per page)
import { redirectFor } from '../src/lib/seo/redirects.js';

const SITE = /^(?:https?:)?\/\/(?:www\.)?nm7\.si(?=\/|$)/i;
const BLOG = /^\/blog\/([a-z0-9][a-z0-9-]*)$/i;

/** Where a link should point, or the link itself when it is fine (external links are never changed). */
export function fixHref(href, live, aliases = {}) {
  const h = String(href || '').trim();
  const abs = SITE.test(h);
  const local = abs ? h.replace(SITE, '') || '/' : h.startsWith('/') && !h.startsWith('//') ? h : null;
  if (local === null) return h;
  const to = target(local, live, aliases);
  if (!abs) return to;
  return to === '/' ? 'https://nm7.si' : `https://nm7.si${to}`; // a full address stays a full address (https, no www)
}

function target(local, live, aliases) {
  const [, path = '/', rest = ''] = local.match(/^([^?#]*)(.*)$/) || [];
  const clean = path.length > 1 ? path.replace(/\/+$/, '') : path;
  const moved = redirectFor(clean);
  if (moved) return moved;
  const m = clean.match(BLOG);
  if (m && !['category', 'page'].includes(m[1].toLowerCase())) {
    const slug = m[1].toLowerCase();
    if (live.has(slug)) return `/blog/${slug}${rest}`;
    if (aliases[slug] && live.has(aliases[slug])) return `/blog/${aliases[slug]}${rest}`;
    return '/blog';
  }
  return `${clean || '/'}${rest}`;
}

/** Fixes every link in the posts' rich text (in place). Returns [{ slug, from, to }] for the build log. */
export function fixLinks(posts, live, aliases = {}) {
  const changed = [];
  const walk = (n, slug) => {
    if (!n || typeof n !== 'object') return;
    if (n.type === 'link' && typeof n.href === 'string') {
      const to = fixHref(n.href, live, aliases);
      if (to !== n.href) { changed.push({ slug, from: n.href, to }); n.href = to; }
    }
    for (const c of Array.isArray(n.children) ? n.children : []) walk(c, slug);
  };
  for (const p of posts) walk(p.content, p.slug);
  return changed;
}
