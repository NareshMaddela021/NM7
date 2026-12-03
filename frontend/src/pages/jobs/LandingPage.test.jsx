// @vitest-environment happy-dom
// P5: the app's landing page shows the API's real count, the intro from those numbers, the jobs and related links;
// an old city spelling moves to the one URL; a page below the threshold says so (and is not indexed).
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let answer;
const asked = [];
vi.mock('../../components/Header', () => ({ default: () => null }));
vi.mock('../../components/SiteFooter', () => ({ default: () => null }));
vi.mock('./Jobs', () => ({ JobCard: ({ job }) => <article data-testid="job-card">{job.title}</article> }));
vi.mock('../../services/http', () => ({ http: (path) => { asked.push(path); return typeof answer === 'function' ? answer(path) : Promise.resolve(answer); } }));
const { default: LandingPage } = await import('./LandingPage');

const PAGE = {
  path: '/jobs/fresher-in-hyderabad', kind: 'level_city', title: 'Fresher jobs in Hyderabad', role: null, level: { slug: 'fresher', label: 'Fresher' },
  city: { slug: 'hyderabad', name: 'Hyderabad' }, count: 42, companyCount: 9, companies: [{ name: 'Acme', count: 7 }], salary: null,
  experience: [{ band: 'fresher', label: 'Fresher', count: 30 }, { band: '0_1', label: '0–1 years', count: 12 }], remote: 0, updatedAt: Date.parse('2026-11-30T10:00:00Z'),
  jobs: [{ id: 'a', slug: 'a-abcdef', title: 'Support Associate' }, { id: 'b', slug: 'b-abcdef', title: 'Data Entry Operator' }],
  related: [{ path: '/jobs/in/hyderabad', title: 'Jobs in Hyderabad', count: 300 }],
  breadcrumbs: [{ name: 'Jobs', path: '/jobs' }, { name: 'Jobs in Hyderabad', path: '/jobs/in/hyderabad' }, { name: 'Fresher jobs in Hyderabad', path: '/jobs/fresher-in-hyderabad' }],
  searchUrl: '/jobs?city=Hyderabad&experience=fresher',
};

let root;
let where = '';
function Where() { where = useLocation().pathname; return null; }
async function open(path) {
  const el = document.createElement('div');
  document.body.appendChild(el);
  root = createRoot(el);
  await act(async () => {
    root.render(<MemoryRouter initialEntries={[path]}><Where /><Routes><Route path="/jobs/in/:city" element={<LandingPage />} /><Route path="/jobs/:slug" element={<LandingPage />} /></Routes></MemoryRouter>);
  });
  await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
  return el;
}
afterEach(() => { act(() => root?.unmount()); document.body.innerHTML = ''; asked.length = 0; });

describe('LandingPage', () => {
  it('shows the real count, the intro, the jobs, "see all" and related links', async () => {
    answer = PAGE;
    const el = await open('/jobs/fresher-in-hyderabad');
    expect(asked).toEqual(['/api/public/landing?slug=fresher-in-hyderabad']);
    expect(el.querySelector('h1').textContent).toBe('Fresher jobs in Hyderabad');
    expect(el.textContent).toContain('There are 42 open fresher jobs in Hyderabad on Nm7 right now, from 9 companies.');
    expect(el.textContent).toContain('Last updated 30 November 2026.');
    expect(el.querySelectorAll('[data-testid="job-card"]')).toHaveLength(2);
    expect(el.querySelector('a[href="/jobs?city=Hyderabad&experience=fresher"]').textContent).toBe('See all 42 on the job search');
    expect(el.querySelector('a[href="/jobs/in/hyderabad"]')).toBeTruthy();
    expect(document.title).toBe('Fresher jobs in Hyderabad · 42 open · Nm7');
  });

  it('an old city spelling moves to the one URL', async () => {
    answer = (p) => Promise.resolve(p.includes('bangalore') ? { redirect: '/jobs/in/bengaluru' } : { ...PAGE, title: 'Jobs in Bengaluru' });
    await open('/jobs/in/bangalore');
    expect(where).toBe('/jobs/in/bengaluru');
  });

  it('below the threshold: says so, links to all jobs, and is not indexed', async () => {
    answer = () => Promise.reject(Object.assign(new Error('nf'), { status: 404 }));
    const el = await open('/jobs/electrician-in-shimla');
    expect(el.textContent).toContain('Not enough jobs for this page right now');
    expect(el.querySelector('a[href="/jobs"]')).toBeTruthy();
    expect(document.querySelector('meta[name="robots"]')?.getAttribute('content')).toMatch(/noindex/);
  });
});
