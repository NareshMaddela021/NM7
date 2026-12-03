// Company logos + About the company (step 4): a careers-page company's own logo on the card (only from our own
// address, lazy, the letter tile otherwise), "About the company" under "About the job" (2-3 lines, facts, website,
// all its jobs; nothing when there is nothing to say), and the logo and website in the job's Google data.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { jobPostingJsonLd } from '../../lib/seo/jobPosting';
import { companyPage } from '../../lib/seo/botReady';
import pages from '../../i18n/pages.json';

vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), useAuth: () => ({ user: null }) }));
const { JobCard, AboutCompany, Logo } = await import('./Jobs');
const { translate } = await import('../../lib/i18n');

const t = (k, v) => translate('en', k, v);
const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
const LOGO = '/co-logo/cargill-india.webp?v=1764650000';
const ABOUT = { slug: 'cargill-india', name: 'Cargill India', logo: LOGO, website: 'https://cargill.co.in', jobs: 24,
  about: 'Cargill is a food and agriculture company. In India it works in edible oils, animal feed and grain.',
  facts: { industry: 'Agriculture & food', size: '10,000+', hq: 'Gurugram', founded: 1865 } };
const JOB = { id: 'j1', slug: 'j1', title: 'Plant Engineer', status: 'active', company: { name: 'Cargill India', logo: LOGO }, apply: { method: 'link', url: 'https://x.example' }, locations: ['Pune'], skills: [], experience: '1_3', jobType: 'full_time', workType: 'onsite', postedAt: Date.now(), description: 'Run the plant.', fromCareersPage: true, aboutCompany: ABOUT };

describe('company logo', () => {
  it('shows the kept logo on the card, small and loaded only when it scrolls into view', () => {
    const out = html(<JobCard job={JOB} t={t} />);
    expect(out).toContain(`src="${LOGO.replace('&', '&amp;')}"`);
    expect(out).toContain('loading="lazy"');
    expect(out).toContain('width="44" height="44"'); // no layout shift
    expect(out).not.toContain('>C</span>');
  });
  it('falls back to the letter tile with no logo, or a logo that is not ours', () => {
    expect(html(<JobCard job={{ ...JOB, company: { name: 'Cargill India', logo: '' } }} t={t} />)).toContain('>C</span>');
    for (const src of ['https://logo.example.com/c.png', 'data:image/png;base64,AAAA', '/co-logo/../x.webp']) {
      expect(html(<Logo name="Cargill" src={src} />)).not.toContain('<img');
    }
  });
});

describe('About the company', () => {
  it('shows the logo, website, 2-3 lines, facts and all the company’s jobs', () => {
    const out = html(<AboutCompany job={JOB} t={t} />);
    expect(out).toContain('About the company');
    expect(out).toContain('Cargill is a food and agriculture company.');
    expect(out).toContain('href="https://cargill.co.in"');
    expect(out).toContain('>cargill.co.in<');
    for (const chip of ['Agriculture &amp; food', '10,000+ employees', 'Based in Gurugram', 'Founded 1865']) expect(out).toContain(chip);
    expect(out).toContain('Written by Nm7 from the company’s own website.');
    expect(out).toContain('href="/companies/cargill-india"');
    expect(out).toContain('See all 24 jobs at Cargill India');
  });
  it('leaves out what is missing, and shows nothing when there is nothing to say', () => {
    const bare = html(<AboutCompany job={{ ...JOB, aboutCompany: { ...ABOUT, about: '', facts: { industry: 'Banking' }, jobs: 1 } }} t={t} />);
    expect(bare).toContain('Banking');
    expect(bare).not.toContain('employees');
    expect(bare).not.toContain('Written by Nm7');
    expect(bare).toContain('See Cargill India on Nm7');
    expect(html(<AboutCompany job={{ ...JOB, aboutCompany: { ...ABOUT, about: '', facts: {}, website: '' } }} t={t} />)).toBe('');
    expect(html(<AboutCompany job={{ ...JOB, aboutCompany: undefined }} t={t} />)).toBe('');
  });
  it('has Telugu and Hindi drafts', () => {
    for (const lang of ['te', 'hi']) for (const k of ['jobs.co.title', 'jobs.co.seeAll', 'jobs.co.from']) expect(pages[lang][k]).toBeTruthy();
  });
});

describe('Google data', () => {
  it('puts the logo (full address) and the company’s website in hiringOrganization', () => {
    const ld = jobPostingJsonLd(JOB, 'https://nm7.si');
    expect(ld.hiringOrganization).toEqual({ '@type': 'Organization', name: 'Cargill India', sameAs: 'https://cargill.co.in', logo: `https://nm7.si${LOGO}` });
    expect(jobPostingJsonLd({ ...JOB, company: { name: 'X', logo: 'data:image/png;base64,AAAA' }, aboutCompany: undefined }).hiringOrganization).toEqual({ '@type': 'Organization', name: 'X' });
  });
  it('the company page for bots carries the logo too', () => {
    const page = companyPage({ slug: 'cargill-india', name: 'Cargill India', logo: LOGO, website: 'https://cargill.co.in', about: ABOUT.about, jobs: [] });
    expect(page.jsonLd[0].logo).toBe(`https://nm7.si${LOGO}`);
  });
});
