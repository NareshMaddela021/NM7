import { describe, expect, it } from 'vitest';
import { DEFAULT_AUTHOR, byline, bylineHtml } from './byline';
import { postJsonLd } from './seo';

describe('blog byline', () => {
  it('names the author, the published date and a later updated date', () => {
    const p = { author: { name: 'Nm7 Team' }, publishedAt: '2026-11-12T13:21:20Z', updatedAt: '2026-12-01T06:00:00Z', minutes: 7 };
    expect(bylineHtml(p)).toBe('By Nm7 Team · Published <time datetime="2026-11-12T13:21:20Z">12 Nov 2026</time> · Updated <time datetime="2026-12-01T06:00:00Z">1 Dec 2026</time> · 7 min read');
  });
  it('no author (the older articles): the site author, shown and marked up the same way', () => {
    expect(byline({ publishedAt: '2026-11-12T13:21:20Z' }).author).toBe(DEFAULT_AUTHOR);
    expect(DEFAULT_AUTHOR).toBe('Nm7 Team');
    expect(postJsonLd({ slug: 's', title: 'T', publishedAt: '2026-11-12T13:21:20Z' })[0].author).toEqual({ '@type': 'Organization', name: 'Nm7 Team' });
  });
  it('no "Updated" for a same-day save or an older updatedAt', () => {
    expect(byline({ publishedAt: '2026-11-12T13:21:20Z', updatedAt: '2026-11-12T13:21:19Z' }).updated).toBeNull();
    expect(byline({ publishedAt: '2026-11-12T05:00:00Z', updatedAt: '2026-11-12T09:00:00Z' }).updated).toBeNull();
    expect(bylineHtml({ publishedAt: '2026-11-12T05:00:00Z', minutes: 2 })).not.toContain('Updated');
  });
  it('escapes the author name', () => {
    expect(bylineHtml({ author: { name: '<b>x</b>' }, publishedAt: '2026-11-12T05:00:00Z' })).toContain('By &lt;b&gt;x&lt;/b&gt;');
  });
});
