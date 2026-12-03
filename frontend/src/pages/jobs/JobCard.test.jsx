// p2d: a signed-in job seeker's job card: the match band (Best match 85+, Strong fit 70-84, Good fit 60-69, Worth a
// look below), one line of why built only from the score's own parts, and the company's type where the API knows it.
// A signed-out card (no match, no type) is as before. Also the "Exclude" filter's address values.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { companyTags, matchBand, whyLine } from './cardMatch';
import { searchStrings } from './searchStrings';
import { fromQuery, toQuery, filterCount } from '../../lib/jobSearch';

vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), useAuth: () => ({ user: null }) }));
const { JobCard } = await import('./Jobs');
const { translate } = await import('../../lib/i18n');

const t = (k, v) => translate('en', k, v);
const s = searchStrings(t, 'en');
const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
const JOB = { id: 'j1', slug: 'j1', title: 'Data Analyst', status: 'active', company: { name: 'Infosys' }, apply: { method: 'link', url: 'https://x.example' }, locations: ['Hyderabad'], skills: ['SQL', 'Power BI'], experience: '3_5', jobType: 'full_time', workType: 'onsite', postedAt: Date.now() };
const MATCH = { score: 88, found: ['SQL', 'Power BI', 'Excel'], missing: [], experience: 'ok', level: '3_5', years: 4, place: 'city', city: 'Hyderabad', education: '', educationNeed: '' };

describe('match band', () => {
  it('names each band at its edges', () => {
    expect([100, 85, 84, 70, 69, 60, 59, 0, undefined].map(matchBand)).toEqual(['best', 'best', 'strong', 'strong', 'good', 'good', 'look', 'look', 'look']);
    expect(['best', 'strong', 'good', 'look'].map((b) => s(`js.band.${b}`))).toEqual(['Best match', 'Strong fit', 'Good fit', 'Worth a look']);
    for (const lang of ['te', 'hi']) expect(searchStrings(t, lang)('js.band.best')).not.toBe('Best match');
  });
});

describe('why you match', () => {
  it('says only what the score found on the resume', () => {
    expect(whyLine(MATCH, s, t)).toBe('Your SQL and Power BI match; Hyderabad; 3–5 years');
    expect(whyLine({ ...MATCH, found: ['SQL'], place: 'remote', city: '' }, s, t)).toBe('Your SQL matches; Remote; 3–5 years');
    // nothing found, another city, a level the years don't fit: nothing is claimed
    expect(whyLine({ ...MATCH, found: [], place: 'other', city: '', experience: 'far' }, s, t)).toBe('');
    expect(whyLine({ ...MATCH, found: [], place: 'unknown', experience: 'unknown', level: 'not_stated' }, s, t)).toBe('');
    expect(whyLine(null, s, t)).toBe('');
  });
});

describe('the card', () => {
  it('signed in: band, why and the known company type', () => {
    const out = html(<JobCard job={{ ...JOB, match: MATCH, companyType: ['listed', 'mnc', 'guess'] }} t={t} />);
    expect(out).toContain('data-band="best"');
    expect(out).toContain('Best match');
    expect(out).toContain('Your SQL and Power BI match; Hyderabad; 3–5 years');
    expect(out).toMatch(/data-testid="company-type"[^>]*>.*MNC.*Listed company/);
    expect(out).not.toContain('guess');
    expect(html(<JobCard job={{ ...JOB, match: { ...MATCH, score: 72 } }} t={t} />)).toContain('Strong fit');
  });

  it('signed out: no band, no why, no type tag', () => {
    const out = html(<JobCard job={JOB} t={t} />);
    expect(out).not.toContain('match-band');
    expect(out).not.toContain('match-why');
    expect(out).not.toContain('company-type');
  });

  it('keeps tags in a fixed order and drops unknown ones', () => {
    expect(companyTags(['listed', 'staffing', 'x'])).toEqual(['staffing', 'listed']);
    expect(companyTags(undefined)).toEqual([]);
  });
});

describe('Exclude filter in the address', () => {
  it('reads and writes excludeStaffing and excludeCompany', () => {
    const st = fromQuery('excludeStaffing=true&excludeCompany=Acme,Bluepeak,Acme&excludeStaffing=nope');
    expect(st.excludeStaffing).toBe('true');
    expect(st.excludeCompany).toEqual(['Acme', 'Bluepeak']);
    expect(toQuery(st)).toBe('excludeStaffing=true&excludeCompany=Acme%2CBluepeak');
    expect(filterCount(st)).toBe(3);
    expect(fromQuery('excludeStaffing=1').excludeStaffing).toBeUndefined();
  });
});
