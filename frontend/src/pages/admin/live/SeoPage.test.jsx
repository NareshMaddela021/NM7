// Admin -> SEO: the share table and the weekly AI referral table render from the API's data.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { Shares, VisitsTable } from './SeoPage';

const e = (logged, cited, share, change = null) => ({ logged, cited, share, change });

describe('SEO page', () => {
  it('shows the share cited per engine with the change from last month', () => {
    const d = {
      month: '2026-12',
      engines: [{ key: 'chatgpt', label: 'ChatGPT' }, { key: 'perplexity', label: 'Perplexity' }, { key: 'google_aio', label: 'Google AI Overview' }],
      trend: [
        { month: '2026-11', engines: { chatgpt: e(0, 0, null), perplexity: e(4, 1, 25), google_aio: e(0, 0, null) } },
        { month: '2026-12', engines: { chatgpt: e(2, 1, 50), perplexity: e(4, 3, 75, 50), google_aio: e(0, 0, null) } },
      ],
    };
    const html = renderToStaticMarkup(<Shares d={d} />);
    expect(html).toContain('3 of 4 (75%)');
    expect(html).toContain('+50 pts');
    expect(html).toContain('Nothing logged');
    expect(html).toContain('Google AI Overview');
  });
  it('lists visits per week and source with landing pages', () => {
    const d = {
      on: true, retentionDays: 395,
      sources: [{ key: 'chatgpt', label: 'ChatGPT' }, { key: 'claude', label: 'Claude' }, { key: 'perplexity', label: 'Perplexity' }],
      weeks: [{ week: '2026-11-30', total: 5, bySource: { chatgpt: 4, perplexity: 1 }, byVia: { referrer: 4, utm: 1 }, pages: [{ path: '/jobs', n: 3 }] }],
    };
    const html = renderToStaticMarkup(<VisitsTable d={d} />);
    expect(html).toContain('<th scope="col">ChatGPT</th><th scope="col">Perplexity</th>');
    expect(html).not.toContain('>Claude<');
    expect(html).toContain('<td>5</td><td>4</td><td>1</td><td>1</td>');
    expect(html).toContain('/jobs</span>: 3');
  });
  it('says when counting is off', () => {
    expect(renderToStaticMarkup(<VisitsTable d={{ on: false, sources: [], weeks: [] }} />)).toContain('Counting is off');
  });
});
