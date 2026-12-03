// G3: the bot-ready first HTML of the report pages: answer first, tables, methodology, CSV link, month links, JSON-LD,
// and every value escaped.
import { describe, expect, it } from 'vitest';
import d from './fixtures/fresher-report-2026-11.json';
import { reportPage, reportsIndexPage } from './reportPage';

describe('report page (bot-ready HTML)', () => {
  const p = reportPage(d);
  it('has the real title, description and canonical', () => {
    expect(p.status).toBe(200);
    expect(p.meta.title).toBe('Fresher hiring in India, November 2026: Nm7 report · Nm7');
    expect(p.meta.canonical).toBe('https://nm7.si/reports/fresher-hiring/2026-11');
    expect(p.meta.noindex).toBe(false);
    expect(p.meta.description.length).toBeLessThanOrEqual(160);
  });
  it('puts the key findings first, then the CSV, the tables and the methodology', () => {
    const order = ['<h1>', 'Key findings', 'Download the data (CSV)', 'Top cities', 'Salary where stated', 'Methodology', 'Previous: October 2026'].map((s) => p.body.indexOf(s));
    expect(order.every((i) => i >= 0)).toBe(true);
    expect([...order].sort((a, b) => a - b)).toEqual(order);
    expect(p.body).toContain('href="/reports/fresher-hiring/2026-11.csv"');
    expect(p.body).toContain('By Nm7 Research');
    expect(p.body).toContain(d.summary[0].replace('–', '–'));
    expect(p.body).toContain('<th scope="row">Chennai</th>');
    expect(p.body).not.toContain('Next:');
  });
  it('carries Article and Dataset JSON-LD', () => {
    expect(p.jsonLd.map((x) => x['@type'])).toEqual(['Article', 'Dataset', 'BreadcrumbList']);
  });
  it('escapes everything from the API', () => {
    const bad = { ...d, title: '<script>alert(1)</script>', summary: ['<img src=x onerror=alert(1)>'], tables: [{ ...d.tables[1], rows: [['<b>x</b>', 9, 30, null, null]] }] };
    const html = reportPage(bad).body;
    expect(html).not.toContain('<script>');
    expect(html).not.toContain('<img');
    expect(html).not.toContain('<b>x');
    expect(html).toContain('&lt;script&gt;');
  });
});

describe('reports index (bot-ready HTML)', () => {
  it('lists the published reports and is indexed', () => {
    const p = reportsIndexPage({ items: [{ month: '2026-11', path: '/reports/fresher-hiring/2026-11', title: d.title, summary: d.summary[0] }] });
    expect(p.meta.noindex).toBe(false);
    expect(p.meta.canonical).toBe('https://nm7.si/reports');
    expect(p.body).toContain('href="/reports/fresher-hiring/2026-11"');
  });
  it('is not indexed while there are none', () => {
    const p = reportsIndexPage({ items: [] });
    expect(p.meta.noindex).toBe(true);
    expect(p.body).toContain('The first report is on its way.');
  });
});
