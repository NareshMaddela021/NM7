// @vitest-environment happy-dom
// The quick start's end screen for a job seeker shows "Your first pick" (components/FirstPick.jsx, lazy): made at
// once (auto), hidden while the Auto Apply 2.0 switch is off or once the person has an apply kit, and no match is said
// plainly. Students and experts don't get it.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let who = { id: 'u1', role: 'customer', roles: ['customer'] };
vi.mock('../../lib/auth', () => ({ useAuth: () => ({ user: who }), homeFor: () => '/me', LIVE: false, currentUser: () => who, updateUser: () => {}, onSignOut: () => {} }));
vi.mock('./Understood', () => ({ default: () => null }));
vi.mock('../../components/JobActions', () => ({ default: () => null }));
vi.mock('../../lib/jobBoard', async (real) => ({ ...(await real()), searchJobs: vi.fn(async () => ({ items: [] })) }));
vi.mock('../../lib/quickStart', async (real) => ({ ...(await real()), getAllSetup: vi.fn(async () => ({})) }));
const calls = [];
let status = {};
let made = {};
vi.mock('../../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    LIVE: false,
    http: vi.fn(async (url, opts = {}) => {
      calls.push({ url, ...opts });
      if (url === '/api/first-pick' && !opts.method) return status;
      if (url === '/api/first-pick') return made;
      return {};
    }),
  };
});

const { default: Results } = await import('./Results');

const VERSION = { id: 'c1', source: 'rules', resume: { summary: 'Data analyst.' }, coverNote: [], answers: [], changes: [], truth: { blocked: false, problems: [] } };
const PICK = { id: 'i1', channel: 'internal', state: 'waiting_approval', closed: false, score: 81, ats: 77, reasons: [], version: VERSION, sendText: 'Send it.',
  job: { id: 'j1', title: 'Junior Data Analyst', company: 'Acme', slug: 'jda-acme', place: 'Hyderabad' } };
let host; let root;
const q = (sel) => host.querySelector(sel);
const posts = () => calls.filter((c) => c.url === '/api/first-pick' && c.method === 'POST');
async function show(role = 'jobseeker') {
  await act(async () => { root.render(<MemoryRouter><Results role={role} answers={{ job: 'Data analyst' }} user={who} /></MemoryRouter>); });
  // the lazy chunk, then its GET (and with auto, its POST)
  for (let i = 0; i < 40 && !calls.some((c) => c.url === '/api/first-pick'); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  for (let i = 0; i < 5; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
}

describe('Your first pick on the quick start end screen', () => {
  beforeEach(() => {
    calls.length = 0; who = { id: 'u1', role: 'customer', roles: ['customer'] };
    status = { on: true, hasKit: false, pick: null }; made = {};
    host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  });
  afterEach(() => { act(() => root.unmount()); host.remove(); });

  it('makes the pick at once and shows it', async () => {
    made = { on: true, hasKit: true, pick: PICK };
    await show();
    expect(posts()).toHaveLength(1);
    expect(q('[data-testid="first-pick"]')).not.toBeNull();
    expect(q('[data-testid="fp-job"]').textContent).toBe('Junior Data Analyst');
    expect(q('[data-testid="qs-results"]').textContent).toContain('Your first pick');
  });

  it('is hidden while the 2.0 switch is off, and once the person has a kit', async () => {
    status = { on: false };
    await show();
    expect(q('[data-testid="first-pick"]')).toBeNull();
    expect(posts()).toHaveLength(0);
    act(() => root.unmount()); root = createRoot(host);
    status = { on: true, hasKit: true, pick: null };
    await show();
    expect(q('[data-testid="first-pick"]')).toBeNull();
    expect(posts()).toHaveLength(0);
  });

  it('no match is said plainly, with a link to Jobs', async () => {
    made = { on: true, hasKit: false, pick: null, none: true, jobsPath: '/jobs' };
    await show();
    expect(q('[data-testid="fp-none"]').textContent).toContain('No open job matches your resume');
    expect(q('[data-testid="fp-jobs"]').getAttribute('href')).toBe('/jobs');
  });

  it('students and experts do not get it', async () => {
    await show('student');
    await act(async () => { await new Promise((r) => setTimeout(r, 50)); });
    expect(q('[data-testid="first-pick"]')).toBeNull();
    expect(calls.filter((c) => c.url.startsWith('/api/first-pick'))).toHaveLength(0);
  });
});
