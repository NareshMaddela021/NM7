// The Search Console 404 list -> suggested redirects (docs/seo/gsc-404-fix.md).
import { describe, expect, it } from 'vitest';
import { readGscCsv, suggest } from './gsc-404-map.mjs';

describe('gsc-404-map', () => {
  it('reads the URLs from the export (quoted or not, header skipped)', () => {
    const csv = '﻿URL,Last crawled\n"https://nm7.si/blog/old-post",2026-11-20\nhttps://nm7.si/jobs/x-acme-1a2b3c,2026-11-21\n\n';
    expect(readGscCsv(csv)).toEqual(['https://nm7.si/blog/old-post', 'https://nm7.si/jobs/x-acme-1a2b3c']);
  });

  it('suggests a redirect for each kind of URL', () => {
    const live = ['how-to-list-projects-on-a-resume', 'ai-in-talent-acquisition', 'what-is-nm7'];
    const got = Object.fromEntries(suggest([
      'https://nm7.si/blog/what-is-asuraa',
      'https://nm7.si/Jobs/',
      'https://nm7.si/jobs/python-developer-zensar-rpg-38deed',
      'https://nm7.si/blog/list-projects-on-a-resume',
      'https://nm7.si/blog/something-else-entirely',
      'https://nm7.si/wp-login.php',
    ], live).map((r) => [r.url, [r.action, r.to]]));
    expect(got['https://nm7.si/blog/what-is-asuraa']).toEqual(['redirected', '/blog/what-is-nm7']);
    expect(got['https://nm7.si/Jobs/']).toEqual(['fix-url', '/jobs']);
    expect(got['https://nm7.si/jobs/python-developer-zensar-rpg-38deed']).toEqual(['job', '/jobs?q=python%20developer%20zensar']);
    expect(got['https://nm7.si/blog/list-projects-on-a-resume']).toEqual(['blog-match', '/blog/how-to-list-projects-on-a-resume']);
    expect(got['https://nm7.si/blog/something-else-entirely']).toEqual(['blog-none', '/blog']);
    expect(got['https://nm7.si/wp-login.php']).toEqual(['check', '']);
  });
});
