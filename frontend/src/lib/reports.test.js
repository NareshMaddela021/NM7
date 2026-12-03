// G3: the Fresher Hiring Report's shared words and JSON-LD (Article + Dataset with the CSV, temporalCoverage, creator).
import { describe, expect, it } from 'vitest';
import d from './seo/fixtures/fresher-report-2026-11.json';
import { cell, csvPath, header, methodology, monthLabel, monthOk, reportJsonLd, reportMeta, reportPath } from './reports';

describe('report JSON-LD', () => {
  const [article, dataset, crumbs] = reportJsonLd(d);
  it('is an Article by Nm7 Research, published by Nm7 (AsuraaX AI Private Limited)', () => {
    expect(article['@context']).toBe('https://schema.org');
    expect(article['@type']).toBe('Article');
    expect(article.headline).toBe('Nm7 Fresher Hiring Report: November 2026');
    expect(article.author).toEqual({ '@type': 'Organization', name: 'Nm7 Research', url: 'https://nm7.si/reports' });
    expect(article.publisher.name).toBe('Nm7');
    expect(article.publisher.parentOrganization).toEqual({ '@type': 'Organization', name: 'AsuraaX AI Private Limited' });
    expect(article.publisher.logo.url).toMatch(/^https:\/\/nm7\.si\//);
    expect(article.datePublished).toBe(d.publishedAt);
    expect(article.mainEntityOfPage['@id']).toBe('https://nm7.si/reports/fresher-hiring/2026-11');
    expect(article.description).toBe(d.summary.join(' '));
  });
  it('is a Dataset with the CSV as its distribution, its month as temporalCoverage and Nm7 as creator', () => {
    expect(dataset['@type']).toBe('Dataset');
    expect(dataset.name).toBe(d.title);
    expect(dataset.url).toBe('https://nm7.si/reports/fresher-hiring/2026-11');
    expect(dataset.temporalCoverage).toBe('2026-11-01/2026-11-30');
    expect(dataset.distribution).toEqual([{ '@type': 'DataDownload', encodingFormat: 'text/csv', contentUrl: 'https://nm7.si/reports/fresher-hiring/2026-11.csv', name: `${d.title} (CSV)` }]);
    expect(dataset.creator[0]).toMatchObject({ '@type': 'Organization', name: 'Nm7', parentOrganization: { name: 'AsuraaX AI Private Limited' } });
    expect(dataset.creator[1].name).toBe('Nm7 Research');
    expect(dataset.description.length).toBeGreaterThan(50);
    expect(dataset.isAccessibleForFree).toBe(true);
  });
  it('has breadcrumbs Home > Reports > the month', () => {
    expect(crumbs['@type']).toBe('BreadcrumbList');
    expect(crumbs.itemListElement.map((i) => i.name)).toEqual(['Home', 'Reports', 'November 2026']);
  });
  it('is valid JSON with no undefined values', () => {
    const text = JSON.stringify(reportJsonLd(d));
    expect(text).not.toContain('undefined');
    expect(JSON.parse(text)).toHaveLength(3);
  });
});

describe('report words', () => {
  it('formats cells: a dash when not shown, percents, rupees, signed change', () => {
    expect(cell(null, 'Last month')).toBe('–');
    expect(cell(1234, 'Fresher jobs')).toBe('1,234');
    expect(cell(40, 'Share of fresher jobs (%)')).toBe('40%');
    expect(cell(-3.2, 'Change (%)')).toBe('-3.2%');
    expect(cell(12.5, 'Change (%)')).toBe('+12.5%');
    expect(cell(125000, 'Median (₹ a month)')).toBe('₹1,25,000');
    expect(cell('Chennai', 'City')).toBe('Chennai');
    expect(header('Change (%)')).toBe('Change');
    expect(header('Median (₹ a month)')).toBe('Median');
  });
  it('months, paths and meta', () => {
    expect(monthOk('2026-11')).toBe(true);
    expect(monthOk('2026-13')).toBe(false);
    expect(monthOk('../x')).toBe(false);
    expect(monthLabel('2026-11')).toBe('November 2026');
    expect(reportPath('2026-11')).toBe('/reports/fresher-hiring/2026-11');
    expect(csvPath('2026-11')).toBe('/reports/fresher-hiring/2026-11.csv');
    expect(reportMeta(d).title).toBe('Fresher hiring in India, November 2026: Nm7 report');
    expect(reportMeta(d).description).toBe(d.summary[0]);
  });
  it('the methodology says the source, what counts, exclusions, dedupe and limits with the real numbers', () => {
    const m = Object.fromEntries(methodology(d));
    expect(Object.keys(m)).toEqual(['Source', 'What counts as a fresher job', 'What is left out', 'Duplicates', 'Small groups', 'Salaries', 'Month over month', 'Limits']);
    expect(m.Source).toContain('2026-11-01 to 2026-11-30');
    expect(m['What counts as a fresher job']).toContain('2 or less');
    expect(m.Duplicates).toContain(`${d.totals.duplicate} copies`);
    expect(m['Small groups']).toContain(`at least ${d.rules.minRow} fresher jobs`);
    expect(m.Salaries).toContain(`${d.totals.salaryStated} of ${d.totals.fresher}`);
    expect(m['Month over month']).toContain('frozen numbers');
  });
});
