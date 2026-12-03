// G3: the report page and the Admin preview list render the snapshot's own numbers.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import d from '../../lib/seo/fixtures/fresher-report-2026-11.json';
import { ReportBody, ReportTable } from './Reports';
import { ReportRow } from '../admin/live/HiringReports';

const wrap = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);

describe('Fresher Hiring Report page', () => {
  it('shows the findings first, the tables, the methodology, the CSV and the previous month', () => {
    const html = wrap(<ReportBody d={d} />);
    const order = ['Key findings', 'Download the data (CSV)', 'Top cities', 'Methodology', 'Previous: October 2026'].map((s) => html.indexOf(s));
    expect(order.every((i) => i >= 0)).toBe(true);
    expect([...order].sort((a, b) => a - b)).toEqual(order);
    expect(html).toContain('href="/reports/fresher-hiring/2026-11.csv"');
    expect(html).toContain('By Nm7 Research');
    expect(html).not.toContain('Next:');
  });
  it('a table shows dashes for hidden values and the note', () => {
    const t = d.tables.find((x) => x.id === 'salary');
    const html = renderToStaticMarkup(<ReportTable t={t} />);
    expect(html).toContain('–');
    expect(html).toContain('Only jobs that state a salary count');
    expect(renderToStaticMarkup(<ReportTable t={{ ...t, rows: [] }} />)).toContain('Too few jobs to show this table.');
  });
  it('the Admin preview downloads the draft CSV itself and has no month links', () => {
    const html = wrap(<ReportBody d={{ ...d, csv: 'a,b\n1,2\n' }} preview />);
    expect(html).toContain('href="data:text/csv;charset=utf-8,a%2Cb%0A1%2C2%0A"');
    expect(html).not.toContain('Previous:');
  });
});

describe('Admin: hiring reports', () => {
  const r = { month: '2026-11', label: 'November 2026', status: 'draft', fresherJobs: 30, generatedAt: '2026-12-01T02:00:00Z', publishedAt: null, canPublish: true };
  const row = (x) => renderToStaticMarkup(<ReportRow r={{ ...r, ...x }} open={() => {}} busy={false} onPublish={() => {}} onGenerate={() => {}} onWithdraw={() => {}} />);
  it('a draft can be previewed, made again and published', () => {
    const html = row({});
    for (const s of ['Draft (not public)', 'Preview', 'Make the draft again', 'Publish']) expect(html).toContain(s);
  });
  it('a draft with too few jobs cannot be published', () => {
    const html = row({ canPublish: false, fresherJobs: 4 });
    expect(html).toMatch(/disabled=""[^>]*data-testid="hr-publish"/);
    expect(html).toContain('Too few fresher jobs to publish.');
  });
  it('a published report is frozen: no making again, a link and Take down', () => {
    const html = row({ status: 'published', canPublish: false, publishedAt: '2026-12-02T05:30:00Z' });
    expect(html).not.toContain('Make the draft again');
    expect(html).not.toContain('data-testid="hr-publish"');
    expect(html).toContain('Open on nm7.si');
    expect(html).toContain('Take down');
  });
});
