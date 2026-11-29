// The job page's layout: the job, the sidebar (an <aside> with Apply, Save, Share, the match, the company and pay)
// and related jobs below; one heading level 1; head, sidebar, body in that reading order (so Apply comes right after
// the title on a phone); a job is listed once (under its company, not also under "Similar jobs").
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';

let who = null;
vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), useAuth: () => ({ user: who }) }));

const { JobLayout, JobsBelow } = await import('./JobLayout');
const { JobView } = await import('./Jobs');
const { translate } = await import('../../lib/i18n');

const t = (k, v) => translate('en', k, v);
const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
const card = (id, title, company = 'Acme') => ({ id, slug: `${id}-slug`, title, status: 'active', company: { name: company }, apply: { method: 'link', url: 'https://x.example' }, locations: [], skills: [], experience: 'fresher', jobType: 'full_time', workType: 'onsite', postedAt: Date.now() });
const JOB = {
  ...card('j1', 'Data Analyst'),
  company: { name: 'Acme', website: 'https://acme.example/' },
  apply: { method: 'link', url: 'https://acme.example/jobs/1' },
  description: 'Build dashboards with SQL.',
  skills: ['SQL', 'Power BI'],
  salary: { min: 300000, max: 450000, period: 'yearly' },
  similar: [card('s1', 'Reporting Analyst', 'Bluepeak'), card('m1', 'BI Developer')],
  moreFromCompany: [card('m1', 'BI Developer'), card('m2', 'Sales Associate')],
};
const order = (out, ...marks) => marks.map((m) => out.indexOf(m)).every((n, i, all) => n >= 0 && (i === 0 || n > all[i - 1]));

describe('JobLayout', () => {
  it('places head, sidebar and body in reading order, the sidebar as a labelled <aside>, then what is below', () => {
    const out = html(<JobLayout head={<h1>T</h1>} side={<button type="button">Apply</button>} body={<p>About</p>} below={<section>More</section>} sideLabel="Apply and company details" />);
    expect(out).toMatch(/<article class="job-layout" data-testid="job-detail">/);
    expect(out).toMatch(/<aside class="job-layout-side[^"]*" aria-label="Apply and company details" data-testid="job-side">/);
    expect(order(out, 'job-layout-head', '<h1>T</h1>', '<aside', 'Apply', 'job-layout-body', 'About', '</article>', 'More')).toBe(true);
  });

  it('a related-jobs section only when it has jobs', () => {
    expect(html(<JobsBelow id="x" title="Similar jobs" testid="similar-jobs">{[]}</JobsBelow>)).toBe('');
    const out = html(<JobsBelow id="x" title="Similar jobs" testid="similar-jobs">{[<p key="a">A</p>]}</JobsBelow>);
    expect(out).toContain('aria-labelledby="x"');
    expect(out).toContain('<h2 id="x" class="job-h2">Similar jobs</h2>');
  });
});

describe('JobView (the job page)', () => {
  beforeEach(() => { who = null; });

  it('the job on the left, Apply, Save, Share, the company and pay in the sidebar, related jobs below', () => {
    const out = html(<JobView job={JOB} t={t} setJob={() => {}} />);
    const side = out.slice(out.indexOf('<aside'), out.indexOf('</aside>'));
    for (const id of ['data-testid="apply"', 'Save: Data Analyst', 'data-testid="share-job"', 'data-testid="job-company-card"', 'data-testid="job-salary"']) expect(side).toContain(id);
    expect(side).toContain('Apply on company site');
    expect(side).toContain('acme.example</a>'); // the company's site, without https:// and the last slash
    expect(side).toContain('₹3,00,000 – ₹4,50,000 a year');
    expect(side.indexOf('data-testid="apply"')).toBeLessThan(side.indexOf('job-company-card'));
    const body = out.slice(out.indexOf('job-layout-body'), out.indexOf('</article>'));
    expect(order(body, 'job-facts-grid', '>Skills<', '>About the job<', 'Build dashboards with SQL.')).toBe(true);
    expect(out.match(/<h1/g)).toHaveLength(1);
    expect(order(out, '<h1', '<aside', 'job-layout-body', 'data-testid="similar-jobs"', 'data-testid="more-from-company"')).toBe(true);
    expect(out).toContain('Jobs at Acme');
  });

  it('a job of the same company is listed once, under the company; no match box when signed out', () => {
    const out = html(<JobView job={JOB} t={t} setJob={() => {}} />);
    const similar = out.slice(out.indexOf('data-testid="similar-jobs"'), out.indexOf('data-testid="more-from-company"'));
    expect(similar).toContain('Reporting Analyst');
    expect(similar).not.toContain('BI Developer');
    expect(out.match(/>BI Developer</g)).toHaveLength(1);
    expect(out).not.toContain('data-testid="job-match"');
    const none = html(<JobView job={{ ...JOB, similar: [], moreFromCompany: [] }} t={t} setJob={() => {}} />);
    expect(none).not.toContain('similar-jobs');
    expect(none).not.toContain('more-from-company');
  });

  it('signed in: the match and why in the sidebar; no resume yet: how to add one', () => {
    who = { id: 'u1', role: 'customer' };
    const match = { score: 80, found: ['SQL'], missing: ['Power BI'], skills: { found: 1, total: 2 }, experience: 'ok' };
    const out = html(<JobView job={{ ...JOB, match, matchState: 'on' }} t={t} setJob={() => {}} />);
    const side = out.slice(out.indexOf('<aside'), out.indexOf('</aside>'));
    expect(side).toContain('data-testid="job-match"');
    expect(side).toContain('80% match');
    expect(side).toContain('Missing: Power BI');
    const noResume = html(<JobView job={{ ...JOB, matchState: 'no_resume' }} t={t} setJob={() => {}} />);
    expect(noResume).toContain('data-testid="match-prompt"');
  });

  it('a closed job: the note instead of Apply, the trust card when the API sends one', () => {
    const trust = { level: 'verified', score: 90, slug: 'acme', parts: [] };
    const out = html(<JobView job={{ ...JOB, status: 'closed', companyTrust: trust }} t={t} setJob={() => {}} />);
    expect(out).toContain('data-testid="job-closed-note"');
    expect(out).not.toContain('data-testid="apply"');
    expect(out).toContain('data-testid="job-trust"');
    expect(out).toContain('href="/companies/acme"');
  });
});
