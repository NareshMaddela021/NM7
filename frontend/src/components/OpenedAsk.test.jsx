// @vitest-environment happy-dom
// Apply on a company's own site: the site opens in a new tab and the job is saved as Opened (not Applied). When the
// person comes back to this tab, "Did you apply to <job>?": only "Yes, I applied" moves it to Applied (outside Nm7).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../lib/auth', () => ({ useAuth: () => ({ user: { id: 'u1', role: 'customer' } }), LIVE: false }));
const calls = [];
vi.mock('../services/http', async (real) => ({
  ...(await real()),
  LIVE: false,
  http: vi.fn(async (url, opts = {}) => {
    calls.push({ url, ...opts });
    if (url.endsWith('/apply')) return { method: 'link', created: true, url: 'https://acme.example/jobs/2', application: { id: 'jjob2', status: 'opened', channel: 'link' } };
    return { status: 'applied' };
  }),
}));

const { default: JobActions, appKey, jobName } = await import('./JobActions');
const { resetApplied, useApplied } = await import('../lib/jobBoard');

const job = { id: 'job-2', slug: 'analyst-acme-2', title: 'Data Analyst (Remote) - ACME', display_title: 'Data Analyst', status: 'active', company: { name: 'Acme' }, apply: { method: 'link', url: 'https://acme.example/jobs/2' } };
let host; let root; let seen;
function Status() { const a = useApplied(); seen = a.status(job.id); return null; }
const setVisible = (state) => {
  Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => state });
  document.dispatchEvent(new Event('visibilitychange'));
};
const q = (sel) => document.querySelector(sel);
async function openSite() {
  await act(async () => { root.render(<MemoryRouter><JobActions job={job} /><Status /></MemoryRouter>); });
  const link = q('[data-testid="card-apply"]');
  link.addEventListener('click', (e) => e.preventDefault()); // the test page doesn't follow the link
  await act(async () => { link.click(); });
  return link;
}

describe('Apply on the company site: "Did you apply?" back on this tab', () => {
  beforeEach(() => { calls.length = 0; resetApplied(); host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); setVisible('visible'); });
  afterEach(() => { act(() => root.unmount()); host.remove(); });

  it('names the job by its display title and keys it like the API', () => {
    expect(jobName(job)).toBe('Data Analyst');
    expect(jobName({ title: 'QA' })).toBe('QA');
    expect(jobName({ title: 'QA (Remote)', displayTitle: 'QA' })).toBe('QA');
    expect(appKey('ab-cd-ef')).toBe('jabcdef');
  });

  it('opening the site saves it as Opened (Apply stays, no Applied tick) and asks nothing until they come back', async () => {
    await openSite();
    expect(calls.map((c) => c.url).filter((u) => u !== '/api/apply-kit')).toEqual(['/api/jobs/job-2/apply']); // ApplyKit.jsx reads its status
    expect(seen).toBe('opened');
    expect(q('[data-testid="card-applied"]')).toBeNull();
    expect(q('[data-testid="card-apply"]')).not.toBeNull();
    expect(q('[data-testid="opened-ask"]')).toBeNull();
  });

  it('back on the tab: the question; "Yes, I applied" moves it to Applied', async () => {
    await openSite();
    await act(async () => { setVisible('hidden'); });
    expect(q('[data-testid="opened-ask"]')).toBeNull();
    await act(async () => { setVisible('visible'); });
    const dlg = q('[role="dialog"]');
    expect(dlg.getAttribute('aria-label')).toBe('Did you apply to Data Analyst?');
    expect(dlg.textContent).toContain('Yes, I applied');
    expect(dlg.textContent).toContain('Not yet');
    expect(dlg.contains(document.activeElement)).toBe(true); // focus moves into the question
    await act(async () => { q('[data-testid="opened-yes"]').click(); });
    const patch = calls.find((c) => c.method === 'PATCH');
    expect(patch.url).toBe('/api/me/applications/jjob2');
    expect(patch.body.status).toBe('applied');
    expect(seen).toBe('applied');
    expect(q('[data-testid="opened-ask"]')).toBeNull();
    expect(q('[data-testid="card-applied"]')).not.toBeNull();
  });

  it('"Not yet" keeps it Opened and asks no more on this visit; a window blur then focus also counts as coming back', async () => {
    await openSite();
    await act(async () => { window.dispatchEvent(new Event('blur')); });
    await act(async () => { window.dispatchEvent(new Event('focus')); });
    expect(q('[data-testid="opened-ask"]')).not.toBeNull();
    await act(async () => { q('[data-testid="opened-not-yet"]').click(); });
    expect(q('[data-testid="opened-ask"]')).toBeNull();
    expect(calls.some((c) => c.method === 'PATCH')).toBe(false);
    expect(seen).toBe('opened');
    await act(async () => { setVisible('hidden'); });
    await act(async () => { setVisible('visible'); });
    expect(q('[data-testid="opened-ask"]')).toBeNull(); // once per tap on Apply
  });
});
