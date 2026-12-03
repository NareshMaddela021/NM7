// The line under a post's title: who wrote it, when it was published and, when it changed later, when it was last
// updated. The same escaped HTML in the pre-rendered page and in the app, so nothing moves when React takes over.
import { fmtDate } from './hygraph.js';
import { esc } from './richtext.js';

/** Shown (and marked up as an Organization) when a post has no author: the older articles and unsigned posts. */
export const DEFAULT_AUTHOR = 'Nm7 Team';

const day = (iso) => (iso ? fmtDate(iso) : '');

/** { author, published, updated } — `updated` only when it falls on a later day (in India) than `published`. */
export function byline(p) {
  const author = String(p?.author?.name || '').trim() || DEFAULT_AUTHOR;
  const published = p?.publishedAt || null;
  const updated = p?.updatedAt && published && day(p.updatedAt) !== day(published) && p.updatedAt > published ? p.updatedAt : null;
  return { author, published, updated };
}

const time = (iso) => `<time datetime="${esc(iso)}">${esc(day(iso))}</time>`;

/** The byline's inner HTML (every text escaped). */
export function bylineHtml(p) {
  const b = byline(p);
  const parts = [`By ${esc(b.author)}`];
  if (b.published) parts.push(`Published ${time(b.published)}`);
  if (b.updated) parts.push(`Updated ${time(b.updated)}`);
  if (p?.minutes) parts.push(`${Number(p.minutes) | 0} min read`);
  return parts.join(' · ');
}
