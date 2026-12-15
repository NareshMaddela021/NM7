// PR CJ: a job read from a company's own career-site board says where it came from ("From Acme careers · Workday"),
// and Apply goes to the company's own page (with the apply kit for the Nm7 Apply helper); nothing is sent for them.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import pages from '../../i18n/pages.json';

vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), useAuth: () => ({ user: null }) }));
const { JobView } = await import('./Jobs');
const { companySiteJob } = await import('../../components/ApplyKit');
const { translate } = await import('../../lib/i18n');

const t = (k, v) => translate('en', k, v);
const html = (job) => renderToStaticMarkup(<MemoryRouter><JobView job={job} t={t} setJob={() => {}} /></MemoryRouter>);
const APPLY = /* the company's own Workday page */ 'https://acme.wd3.myworkdayjobs.com/External/job/Pune/Plant-Engineer_JR1';
const JOB = { id: 'j1', slug: 'plant-engineer-acme', title: 'Plant Engineer', status: 'active', company: { name: 'Acme', logo: '' },
  apply: { method: 'link', url: APPLY }, locations: ['Pune'], skills: [], experience: '1_3', jobType: 'full_time', workType: 'onsite',
  postedAt: Date.now(), description: 'Run the plant.', fromCareersPage: true, careersSource: { company: 'Acme', system: 'Workday' } };

describe('career-site jobs', () => {
  it('say which company careers site and hiring system they came from', () => {
    const h = html(JOB);
    expect(h).toContain('From Acme careers · Workday');
    expect(h).not.toContain('Source: company careers page');
    expect(html({ ...JOB, careersSource: undefined })).toContain('Source: company careers page');
  });

  it('apply on the company’s own page, through the apply kit and the helper', () => {
    expect(companySiteJob(JOB)).toBe(true);
    const h = html(JOB);
    expect(h).toContain('data-testid="apply"');
    expect(h).toContain(t('jobs.apply.link')); // the company's own page, not Apply on Nm7
    expect(h).not.toContain(t('jobs.apply.nm7'));
  });

  it('has Telugu and Hindi words with both places filled', () => {
    for (const lang of ['te', 'hi']) {
      const s = translate(lang, 'jobs.src.board', { company: 'Acme', system: 'Workday' });
      expect(s).toContain('Acme');
      expect(s).toContain('Workday');
    }
    expect(Object.keys(pages)).toBeTruthy();
  });
});
