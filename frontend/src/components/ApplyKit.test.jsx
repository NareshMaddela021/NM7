// @vitest-environment happy-dom
// "Make an apply kit for this job" on company-site jobs (the job page and the job cards): hidden unless the API says
// the person may make kits; signed out it invites sign-in; signed in it makes the kit, then says what to do next
// (open the company page, tap Fill in the Nm7 Apply helper, Add to Chrome when the helper isn't paired); the limit and
// other refusals are shown in the API's plain words. Never on a job applied to on Nm7, never for other accounts.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let who = null;
let lang = 'en';
vi.mock('../lib/auth', () => ({ useAuth: () => ({ user: who }), LIVE: false }));
vi.mock('../lib/i18n', async (real) => {
  const mod = await real();
  return { ...mod, useLang: () => [(key, vars) => mod.translate(lang, key, vars), lang] };
});
const calls = [];
let status = {};
let made = {};
vi.mock('../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    LIVE: false,
    http: vi.fn(async (url, opts = {}) => {
      calls.push({ url, ...opts });
      if (url === '/api/apply-kit') return status;
      if (made instanceof Error) throw made;
      return made;
    }),
  };
});

const { default: ApplyKit, companySiteJob, _resetKitStatus } = await import('./ApplyKit');
const { default: JobActions } = await import('./JobActions');
const { ApiError } = await import('../services/http');

const ext = { id: 'j2', slug: 'analyst-zeta-2', title: 'Data Analyst', status: 'active', company: { name: 'Zeta' }, apply: { method: 'link', url: 'https://zeta.in/careers/2' } };
const nm7 = { ...ext, id: 'j1', slug: 'qa-acme-1', apply: { method: 'nm7', url: '' } };
const KIT = { kit: { id: 'k1', applyUrl: 'https://zeta.in/careers/2', applyHost: 'zeta.in', job: { id: 'j2' } }, reused: false, aiNote: '', left: 9, limit: 10, readyPath: '/me/auto-apply/v2?tab=ready', paired: false, storeUrl: 'https://chromewebstore.google.com/detail/nm7-apply/abc' };
let host; let root;
const q = (sel) => document.querySelector(sel);
const show = async (el) => { await act(async () => { root.render(<MemoryRouter>{el}</MemoryRouter>); }); };
const click = async (sel) => { await act(async () => { q(sel).click(); }); };

describe('Make an apply kit for this job', () => {
  beforeEach(() => {
    calls.length = 0; _resetKitStatus(); who = null; made = KIT;
    host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  });
  afterEach(() => { act(() => root.unmount()); host.remove(); });

  it('is only for open jobs on the company’s own site', () => {
    expect(companySiteJob(ext)).toBe(true);
    expect(companySiteJob(nm7)).toBe(false);
    expect(companySiteJob({ ...ext, status: 'closed' })).toBe(false);
    expect(companySiteJob({ ...ext, apply: { method: 'link', url: 'javascript:alert(1)' } })).toBe(false);
  });

  it('signed out: the button invites sign-in and comes back to the job', async () => {
    status = { on: true, signedIn: false };
    await show(<ApplyKit job={ext} />);
    expect(q('[data-testid="kit-make"]').textContent).toBe('Make an apply kit for this job');
    await click('[data-testid="kit-make"]');
    expect(q('[data-testid="kit-ask"]').textContent).toContain('Sign in to get a resume tailored to this job');
    const next = encodeURIComponent('/jobs/analyst-zeta-2');
    expect(q('[data-testid="kit-signin"]').getAttribute('href')).toBe(`/login?next=${next}`);
    expect(q('[data-testid="kit-signup"]').getAttribute('href')).toBe(`/signup?next=${next}`);
    expect(calls.filter((c) => c.method === 'POST')).toEqual([]);
  });

  it('hidden while the API says no (the launch switch), on a job on Nm7, and for other accounts', async () => {
    status = { on: false, signedIn: false };
    await show(<ApplyKit job={ext} />);
    expect(q('[data-testid="kit-make"]')).toBeNull();
    _resetKitStatus();
    status = { on: true, signedIn: true, left: 10, limit: 10 };
    who = { id: 'u1', role: 'customer' };
    await show(<ApplyKit job={nm7} />);
    expect(q('[data-testid="kit-make"]')).toBeNull();
    _resetKitStatus();
    who = { id: 'e1', role: 'expert' };
    await show(<ApplyKit job={ext} />);
    expect(q('[data-testid="kit-make"]')).toBeNull();
  });

  it('signed in: makes the kit, then says to open the company page and tap Fill in the helper, with Add to Chrome', async () => {
    status = { on: true, signedIn: true, left: 10, limit: 10, paired: false };
    who = { id: 'u1', role: 'customer' };
    await show(<JobActions job={ext} />); // on the job card, below View · Apply · Save
    await click('[data-testid="kit-make"]');
    const post = calls.find((c) => c.method === 'POST');
    expect(post.url).toBe('/api/apply-kit/j2');
    expect(post.timeout).toBeGreaterThan(40_000);
    const done = q('[data-testid="kit-done"]');
    expect(done.getAttribute('role')).toBe('status');
    expect(done.textContent).toContain('Your apply kit is ready. It’s in Jobs ready.');
    expect(done.textContent).toContain('open the company page and tap Fill in the Nm7 Apply helper');
    const site = q('[data-testid="kit-company"]');
    expect(site.getAttribute('href')).toBe('https://zeta.in/careers/2');
    expect(site.getAttribute('target')).toBe('_blank');
    expect(q('[data-testid="kit-ready"]').getAttribute('href')).toBe('/me/auto-apply/v2?tab=ready');
    expect(q('[data-testid="kit-store"]').getAttribute('href')).toBe(KIT.storeUrl);
    expect(q('[data-testid="kit-store"]').textContent).toContain('Add to Chrome');
    expect(done.textContent).toContain('9 more kits today.');
    expect(q('[data-testid="kit-make"]')).toBeNull();
  });

  it('an existing kit, a paired helper, no store link yet and the AI allowance note', async () => {
    status = { on: true, signedIn: true, left: 3, limit: 10, paired: true };
    who = { id: 'u1', role: 'customer' };
    made = { ...KIT, reused: true, paired: true, aiNote: 'Today’s AI tailoring is used up.' };
    await show(<ApplyKit job={ext} />);
    await click('[data-testid="kit-make"]');
    expect(q('[data-testid="kit-done"]').textContent).toContain('This job already has an apply kit.');
    expect(q('[data-testid="kit-ai-note"]').textContent).toBe('Today’s AI tailoring is used up.');
    expect(q('[data-testid="kit-helper"]')).toBeNull(); // paired: no Add to Chrome
    _resetKitStatus();
    made = { ...KIT, storeUrl: '' };
    await act(async () => { root.unmount(); });
    root = createRoot(host);
    await show(<ApplyKit job={ext} />);
    await click('[data-testid="kit-make"]');
    expect(q('[data-testid="kit-helper-soon"]').textContent).toContain('coming to the Chrome Web Store soon');
  });

  it('the daily limit (or any refusal): the API’s plain words, and the button stays', async () => {
    status = { on: true, signedIn: true, left: 0, limit: 10 };
    who = { id: 'u1', role: 'customer' };
    made = new ApiError(429, 'kit_limit', 'You’ve made 10 apply kits today, the most for one day. You can make more tomorrow.');
    await show(<ApplyKit job={ext} />);
    await click('[data-testid="kit-make"]');
    expect(q('[data-testid="kit-error"]').textContent).toContain('You can make more tomorrow.');
    expect(q('[data-testid="kit-error"]').getAttribute('role')).toBe('alert');
    expect(q('[data-testid="kit-make"]').disabled).toBe(false);
  });

  it('speaks Telugu and Hindi', async () => {
    status = { on: true, signedIn: false };
    for (const [code, text] of [['te', 'అప్లై కిట్'], ['hi', 'अप्लाई किट']]) {
      lang = code;
      _resetKitStatus();
      await show(<ApplyKit job={ext} />);
      expect(q('[data-testid="kit-make"]').textContent).toContain(text);
    }
    lang = 'en';
  });
});
