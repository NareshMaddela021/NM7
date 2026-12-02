import { describe, expect, it } from 'vitest';
import { clsText, groupChecks, isBad, secs, trendText } from './psiText';

const limits = { perfMin: 85, clsMax: 0.1 };

describe('PageSpeed words', () => {
  it('flags performance below 85 and CLS above 0.1', () => {
    expect(isBad('perf', 84, limits)).toBe(true);
    expect(isBad('perf', 85, limits)).toBe(false);
    expect(isBad('cls', 0.1, limits)).toBe(false);
    expect(isBad('cls', 0.446, limits)).toBe(true);
    expect(isBad('perf', null, limits)).toBe(false);
    expect(isBad('seo', 50, limits)).toBe(false);
  });
  it('formats numbers', () => {
    expect(secs(3712)).toBe('3.7 s');
    expect(secs(null)).toBe('-');
    expect(clsText(0.44612)).toBe('0.446');
    expect(clsText(0)).toBe('0');
  });
  it('says the trend in words', () => {
    expect(trendText([{ perf: 90 }, { perf: null }, { perf: 75 }])).toBe('Performance over 2 runs: 90, 75.');
    expect(trendText([])).toBe('Performance: no runs yet.');
  });
  it('groups checks into site-wide and per page', () => {
    const checks = [{ key: 'robots', ok: true }, { key: 'sitemap_index', ok: false }, { key: 'title_job', ok: false }, { key: 'canonical_job', ok: true }];
    const g = groupChecks(checks, [{ key: 'job', label: 'A live job', url: 'https://nm7.si/jobs/a' }, { key: 'post', label: 'A blog post', url: null }]);
    expect(g.site.map((c) => c.key)).toEqual(['robots', 'sitemap_index']);
    expect(g.rows).toHaveLength(1);
    expect(g.rows[0].title.ok).toBe(false);
    expect(g.rows[0].canonical.ok).toBe(true);
  });
});
