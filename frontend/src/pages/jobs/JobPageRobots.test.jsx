// @vitest-environment happy-dom
// Search Console showed thousands of open jobs as "Excluded by 'noindex' tag": the job page said noindex while the job
// was still loading (or the API was slow), and Googlebot rendered it then. Only a missing or closed job is noindex.
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let getJobImpl;
vi.mock('../../lib/jobBoard', async (orig) => ({ ...(await orig()), getJob: (...a) => getJobImpl(...a), loadSaved: () => {} }));
vi.mock('../../components/Header', () => ({ default: () => null }));
vi.mock('../../components/SiteFooter', () => ({ default: () => null }));
vi.mock('./JobLayout', () => ({ JobLayout: ({ children }) => <div>{children}</div>, JobsBelow: () => null }));
vi.mock('../../lib/auth', () => ({ useAuth: () => ({ user: null }) }));
const { JobPage } = await import('./Jobs');

let root;
async function open() {
  const el = document.createElement('div');
  document.body.appendChild(el);
  root = createRoot(el);
  await act(async () => {
    root.render(<MemoryRouter initialEntries={['/jobs/data-analyst-acme-abc123']}><Routes><Route path="/jobs/:slug" element={<JobPage />} /></Routes></MemoryRouter>);
  });
  return el;
}
const robots = () => document.querySelector('meta[name="robots"]')?.getAttribute('content');
afterEach(() => { act(() => root?.unmount()); document.body.innerHTML = ''; document.head.innerHTML = ''; });

describe('job page robots tag', () => {
  it('stays indexable while the job is loading', async () => {
    getJobImpl = () => new Promise(() => {}); // never answers (a slow API)
    await open();
    expect(robots() ?? 'index, follow').toBe('index, follow');
  });

  it('stays indexable when the API fails (not a 404)', async () => {
    getJobImpl = () => Promise.reject(Object.assign(new Error('down'), { status: 503 }));
    await open();
    await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
    expect(robots() ?? 'index, follow').toBe('index, follow');
  });

  it('is noindex when the job is missing', async () => {
    getJobImpl = () => Promise.reject(Object.assign(new Error('gone'), { status: 404 }));
    await open();
    await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
    expect(robots()).toMatch(/noindex/);
  });
});
