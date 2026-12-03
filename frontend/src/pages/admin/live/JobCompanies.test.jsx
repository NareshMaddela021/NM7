// Admin > Jobs > Companies: each careers-page company with its open jobs, the other ways its name is written, and its
// website: checked (from its apply links or set here), "to check" (the jobs link to a site that may not be its own), or
// none yet.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { CompanyRow } from './JobCompanies';

const c = (over = {}) => ({ key: 'gsk', slug: 'gsk', name: 'GSK', aliases: ['GSK'], mergedInto: null, jobs: 91, website: 'https://gsk.com', websiteFrom: 'apply', websiteSuggested: '', logo: '', logoFrom: '', logoOff: false, logoError: '', about: '', facts: {}, aboutFrom: '', aboutOff: false, aboutError: '', aboutSources: [], ...over });
const row = (over) => renderToStaticMarkup(<CompanyRow c={c(over)} onSaved={() => {}} />);

describe('Admin > Jobs > Companies', () => {
  it('shows the company, its open jobs and a checked website', () => {
    const out = row();
    expect(out).toContain('GSK');
    expect(out).toContain('91 open jobs');
    expect(out).toContain('gsk.com</a> (from its apply links)');
    expect(out).toContain('Save website');
    expect(out).toContain('Clear');
  });
  it('lists other spellings, and a website to check is never shown as the company’s own', () => {
    const out = row({ key: 'blue-dart', name: 'Blue Dart', aliases: ['Blue Dart', 'BLUE DART LTD'], jobs: 1, website: '', websiteFrom: '', websiteSuggested: 'https://dhl.com' });
    expect(out).toContain('1 open job<');
    expect(out).toContain('Also written: BLUE DART LTD');
    expect(out).toContain('To check: its jobs link to <strong>dhl.com</strong>');
    expect(out).toContain('Confirm website');
    expect(out).not.toContain('Clear');
  });
  it('says when there is no website yet', () => {
    expect(row({ website: '', websiteFrom: '', websiteSuggested: '' })).toContain('No website yet (its jobs are on a hiring system)');
  });
  it('shows the logo and where it came from, or why there is none', () => {
    const got = row({ logo: '/co-logo/gsk.webp?v=7', logoFrom: 'site' });
    expect(got).toContain('src="/co-logo/gsk.webp?v=7"');
    expect(got).toContain('Logo: from its website');
    expect(got).toContain('Remove logo');
    expect(row({ logoOff: true })).toContain('Logo: removed here (stays off)');
    expect(row({ logoError: 'the site answered 403' })).toContain('Logo: not found (the site answered 403)');
    const none = row();
    expect(none).toContain('Logo: none yet');
    expect(none).toContain('Replace logo');
    expect(none).not.toContain('Remove logo');
  });
  it('shows the About text, its facts and sources, or why there is none', () => {
    const got = row({ about: 'GSK makes medicines and vaccines.', aboutFrom: 'ai', facts: { industry: 'Pharmaceuticals', size: '10,000+', hq: 'London', founded: 2000 }, aboutSources: ['https://gsk.com/about'] });
    expect(got).toContain('About: written by AI from its website');
    expect(got).toContain('GSK makes medicines and vaccines.');
    expect(got).toContain('Industry: Pharmaceuticals · Employees: 10,000+ · Headquarters: London · Founded: 2000');
    expect(got).toContain('gsk.com/about');
    expect(got).toContain('Edit About');
    expect(got).toContain('Remove About');
    expect(row({ about: 'Ours.', aboutFrom: 'admin' })).toContain('About: written here');
    expect(row({ aboutOff: true })).toContain('About: removed here (stays off)');
    expect(row({ aboutError: 'no readable About or home page' })).toContain('About: not written (no readable About or home page)');
    expect(row()).toContain('Write About');
  });
});
