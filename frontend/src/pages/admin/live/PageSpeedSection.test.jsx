// Admin > Daily report > PageSpeed and Search Console: the latest run's table (flagged cells marked), the checks, and
// the empty state.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import PageSpeedSection from './PageSpeedSection';

const when = () => '1 Dec, 6:00 am';
const page = (key, label, over = {}) => ({ key, label, url: `https://nm7.si/${key}`, error: null, perf: 93, lcpMs: 2100, cls: 0.02, tbtMs: 90, inpMs: null, seo: 100, a11y: 100, flags: [], ...over });
const p = {
  latest: {
    id: 'r1', by: 'weekly', startedAt: 1, doneAt: 2, failed: false,
    pages: [page('home', 'Home'), page('blog', 'Blog', { perf: 75, cls: 0.446, flags: ['a', 'b'] }), page('post', 'A blog post', { url: null, error: 'no page found to measure' })],
    checks: [
      { key: 'robots', label: 'robots.txt lets Googlebot fetch the key pages', ok: true, detail: '' },
      { key: 'sitemap_index', label: 'The sitemap index lists every sitemap in robots.txt', ok: false, detail: 'no sitemap index found' },
      { key: 'title_home', label: 'Home has a title', ok: true }, { key: 'canonical_home', label: 'Home canonical', ok: true },
      { key: 'title_blog', label: 'Blog has a title', ok: false }, { key: 'canonical_blog', label: 'Blog canonical', ok: true, detail: 'points to https://nm7.si/' },
    ],
  },
  running: false, trend: { home: [{ perf: 90 }, { perf: 93 }], blog: [{ perf: 80 }, { perf: 75 }], post: [] },
  limits: { perfMin: 85, clsMax: 0.1 }, keySet: false, weekly: true, nextAt: 3,
};

describe('PageSpeedSection', () => {
  it('shows the pages, marks flagged numbers and lists the checks', () => {
    const html = renderToStaticMarkup(<PageSpeedSection p={p} http={() => {}} toast={() => {}} when={when} />);
    expect(html).toContain('data-flagged="yes"');
    expect((html.match(/class="psi-bad"/g) || []).length).toBe(2); // blog perf 75 and CLS 0.446
    expect(html).toContain('0.446');
    expect(html).toContain('no page found to measure');
    expect(html).toContain('no sitemap index found');
    expect(html).toContain('points to https://nm7.si/');
    expect(html).toContain('No PAGESPEED_API_KEY set');
    expect(html).toContain('Performance over 2 runs: 80, 75.');
    expect(html).not.toMatch(/[\u{1F300}-\u{1FAFF}]/u);
  });
  it('says when nothing was measured yet', () => {
    const html = renderToStaticMarkup(<PageSpeedSection p={{ ...p, latest: null, keySet: true }} http={() => {}} toast={() => {}} when={when} />);
    expect(html).toContain('Not measured yet.');
    expect(html).not.toContain('psi-table');
    expect(renderToStaticMarkup(<PageSpeedSection p={null} http={() => {}} toast={() => {}} when={when} />)).toContain('No data yet.');
  });
});
