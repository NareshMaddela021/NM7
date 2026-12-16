import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { ROUTE_META, metaFor, robotsFor } from './meta';

describe('page titles', () => {
  it('every public page has its own title and description', () => {
    const titles = new Set(ROUTE_META.map(([, t]) => t));
    expect(titles.size).toBe(ROUTE_META.length);
    expect(metaFor('/privacy')).toMatchObject({ title: 'Privacy policy', noindex: false });
    expect(metaFor('/me/orders')).toMatchObject({ title: 'Payments & orders', noindex: true });
    expect(metaFor('/nope')).toMatchObject({ title: 'Page not found', noindex: true });
    expect(metaFor('/expert-terms')).toMatchObject({ title: 'Expert terms', noindex: false });
    expect(metaFor('/company-terms')).toMatchObject({ title: 'Terms for companies and colleges', noindex: false }); // not the private /company dashboard
    expect(metaFor('/me/messages').title).toBe('Messages');
    expect(metaFor('/admin').title).toBe('Dashboard · Admin');
    expect(metaFor('/admin/payments').title).toBe('Payments & invoices · Admin');
    expect(metaFor('/admin/team').title).toBe('Team and access · Admin');
    expect(metaFor('/me/launch').title).toBe('Career Launch');
    // organization pages are never "Page not found" (the portal's pages add the organization / group name)
    for (const [path, title] of [
      ['/org', 'My organization'], ['/org/abc', 'My organization'], ['/org/abc/resumes', 'My organization'],
      ['/org/abc/groups/g1', 'My organization'], ['/org/invite/tok', 'Organization invite'], ['/join/NTC26', 'Join a group'],
      ['/groups/stop', 'Reminders stopped'], ['/kiosk/tok', 'Kiosk'], ['/continue', 'Continue your resume'], ['/org/abc/kiosks', 'My organization'], ['/admin/orgs', 'Organizations · Admin'], ['/admin/shared-resumes', 'Shared resumes · Admin'],
    ]) expect(metaFor(path)).toMatchObject({ title, noindex: true });
    expect(metaFor('/me/upgrade').title).toBe('Upgrade & add-ons');
    expect(metaFor('/expert/orders')).toMatchObject({ title: 'Expert workspace', noindex: true });
    // the code playground had no entry, so its tab said "Page not found" although the page works
    expect(metaFor('/playground')).toMatchObject({ noindex: false });
    expect(metaFor('/playground').title).toMatch(/^Code playground/);
    expect(metaFor('/playground/s/abc123')).toMatchObject({ title: 'Shared code · Code playground', noindex: true }); // a person's shared code
    expect(metaFor('/playground/interview')).toMatchObject({ title: 'Mock coding interview · Code playground', noindex: false });
    expect(metaFor('/playground/round/65f0c0ffee')).toMatchObject({ title: 'Coding round · Code playground', noindex: true }); // a person's own round
  });

  it('every /playground route in the app has a title (none says "Page not found")', () => {
    const app = readFileSync(new URL('../App.jsx', import.meta.url), 'utf8');
    const paths = [...app.matchAll(/<Route\s+path="(\/playground[^"]*)"/g)].map((m) => m[1].replace(/:[^/]+/g, 'x'));
    expect(paths.length).toBeGreaterThanOrEqual(1); // /playground/* (one lazy chunk)
    for (const p of paths) expect(metaFor(p).title, p).not.toBe('Page not found');
    // and every page inside /playground/* (pages/playground/Entry.jsx)
    const entry = readFileSync(new URL('../pages/playground/Entry.jsx', import.meta.url), 'utf8');
    const inner = [...entry.matchAll(/<Route\s+(index|path="([^"]*)")/g)].map((m) => (m[1] === 'index' ? '/playground' : `/playground/${m[2].replace(/:[^/]+/g, 'x').replace('*', 'anything')}`));
    expect(inner).toEqual(expect.arrayContaining(['/playground', '/playground/s/x', '/playground/interview', '/playground/round/x']));
    for (const p of inner) expect(metaFor(p).title, p).not.toBe('Page not found');
  });
});

// Round D1: the salary guide starts hidden from search ("noindex, follow") until the page knows it may be indexed
describe('salary guide indexing', () => {
  it('starts as noindex, follow', () => {
    for (const p of ['/salaries', '/salaries/data-analyst']) {
      const m = metaFor(p);
      expect(m.noindex).toBe(true);
      expect(m.follow).toBe(true);
    }
  });
  it('writes the robots tag it is given', () => {
    expect(robotsFor(metaFor('/salaries'))).toBe('noindex, follow');
    expect(robotsFor({ noindex: false })).toBe('index, follow');
    expect(robotsFor(metaFor('/me/orders'))).toBe('noindex, nofollow');
  });
});
