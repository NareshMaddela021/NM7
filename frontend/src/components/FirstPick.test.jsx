// @vitest-environment happy-dom
// "Your first pick": hidden unless the API says on, and once the person has an apply kit; a tap (or `auto`) makes the
// pick; a job on Nm7 / by email is sent only after "Yes, send it"; a company-site job opens the company page and then
// says to tap Fill in the Nm7 Apply helper; no match is said plainly with a link to Jobs; Telugu and Hindi words.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let who = { id: 'u1', role: 'customer' };
let lang = 'en';
vi.mock('../lib/auth', () => ({ useAuth: () => ({ user: who }), LIVE: false }));
vi.mock('../lib/i18n', async (real) => {
  const mod = await real();
  return { ...mod, useLang: () => [(key, vars) => mod.translate(lang, key, vars), lang] };
});
const calls = [];
let status = {};
let made = {};
let sent = {};
vi.mock('../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    LIVE: false,
    http: vi.fn(async (url, opts = {}) => {
      calls.push({ url, ...opts });
      if (url === '/api/first-pick' && !opts.method) return status;
      if (url === '/api/first-pick') return made;
      return sent;
    }),
  };
});

const { default: FirstPick } = await import('./FirstPick');

const VERSION = { id: 'c1', source: 'rules', resume: { summary: 'Data analyst with SQL.' }, coverNote: ['Hello Acme.'], answers: [], changes: [], truth: { blocked: false, problems: [] } };
const base = { id: 'i1', job: { id: 'j1', title: 'Junior Data Analyst', company: 'Acme', slug: 'jda-acme', place: 'Hyderabad' }, score: 83, reasons: ['Your experience fits'], state: 'waiting_approval', closed: false, ats: 78, version: VERSION, aiNote: '', left: 9, limit: 10, readyPath: '/me/auto-apply/v2?tab=ready', jobsPath: '/jobs' };
const NM7 = { ...base, channel: 'internal', sendText: 'Send my application for Junior Data Analyst to Acme.' };
const SITE = { ...base, channel: 'one_tap', state: 'ready', kit: { id: 'i1', applyUrl: 'https://acme.in/careers/1', applyHost: 'acme.in', job: { id: 'j1' } }, paired: false, storeUrl: 'https://chromewebstore.google.com/detail/nm7-apply/abc' };
let host; let root;
const q = (sel) => document.querySelector(sel);
const show = async (el) => { await act(async () => { root.render(<MemoryRouter>{el}</MemoryRouter>); }); };
const click = async (sel) => { await act(async () => { q(sel).click(); }); };
const posts = () => calls.filter((c) => c.method === 'POST');

describe('Your first pick', () => {
  beforeEach(() => {
    calls.length = 0; who = { id: 'u1', role: 'customer' }; lang = 'en';
    status = { on: true, hasKit: false, pick: null };
    host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  });
  afterEach(() => { act(() => root.unmount()); host.remove(); });

  it('is hidden while the switch is off, once a kit exists and for other accounts', async () => {
    status = { on: false };
    await show(<FirstPick />);
    expect(q('[data-testid="first-pick"]')).toBeNull();
    status = { on: true, hasKit: true, pick: null };
    await show(<FirstPick key="b" />);
    expect(q('[data-testid="first-pick"]')).toBeNull();
    who = { id: 'e1', role: 'expert' };
    status = { on: true, hasKit: false, pick: null };
    calls.length = 0;
    await show(<FirstPick key="c" />);
    expect(q('[data-testid="first-pick"]')).toBeNull();
    expect(calls).toHaveLength(0);
  });

  it('a tap makes the pick; an Nm7 job is sent only after Yes, send it', async () => {
    made = { on: true, hasKit: true, pick: NM7 };
    await show(<FirstPick />);
    expect(posts()).toHaveLength(0); // on the dashboard nothing is made without a tap
    await click('[data-testid="fp-find"]');
    expect(posts()[0]).toMatchObject({ url: '/api/first-pick', method: 'POST' });
    expect(q('[data-testid="fp-job"]').textContent).toBe('Junior Data Analyst');
    expect(q('[data-testid="fp-ats"]').textContent).toBe('ATS score 78/100');
    expect(q('[data-testid="aa2-cover"]').textContent).toContain('Hello Acme.');
    await click('[data-testid="fp-apply"]');
    expect(posts()).toHaveLength(1); // Apply now only asks
    expect(q('[data-testid="fp-confirm"]').textContent).toContain('Send my application for Junior Data Analyst');
    sent = { state: 'applied', pick: { ...NM7, state: 'applied' } };
    await click('[data-testid="fp-yes"]');
    expect(posts()[1]).toMatchObject({ url: '/api/first-pick/i1/send', body: { agree: true } });
    expect(q('[data-testid="fp-sent"]').textContent).toContain('Sent');
    expect(q('[data-testid="fp-applied"]')).not.toBeNull();
    expect(q('[data-testid="fp-apply"]')).toBeNull();
  });

  it('Not now sends nothing', async () => {
    status = { on: true, hasKit: true, pick: NM7 };
    await show(<FirstPick />);
    await click('[data-testid="fp-apply"]');
    await click('[data-testid="fp-no"]');
    expect(posts()).toHaveLength(0);
    expect(q('[data-testid="fp-confirm"]')).toBeNull();
  });

  it('a company-site job opens the company page, then the helper step', async () => {
    status = { on: true, hasKit: true, pick: SITE };
    await show(<FirstPick />);
    const a = q('a[data-testid="fp-apply"]');
    expect(a.getAttribute('href')).toBe('https://acme.in/careers/1');
    expect(a.getAttribute('target')).toBe('_blank');
    a.addEventListener('click', (e) => e.preventDefault());
    await click('a[data-testid="fp-apply"]');
    expect(q('[data-testid="kit-done"]').textContent).toContain('tap Fill in the Nm7 Apply helper');
    expect(q('[data-testid="kit-store"]').getAttribute('href')).toContain('chromewebstore');
    expect(posts()).toHaveLength(0);
  });

  it('auto makes it at once; no match is said plainly with a link to Jobs, in Telugu too', async () => {
    made = { on: true, hasKit: false, pick: null, none: 'x', jobsPath: '/jobs' };
    await show(<FirstPick auto />);
    expect(posts()).toHaveLength(1);
    expect(q('[data-testid="fp-none"]').textContent).toContain('No open job matches');
    expect(q('[data-testid="fp-jobs"]').getAttribute('href')).toBe('/jobs');
    lang = 'te';
    await show(<FirstPick auto key="te" />);
    expect(q('[data-testid="first-pick"]').textContent).toContain('మీ మొదటి ఎంపిక');
    lang = 'hi';
    status = { on: true, hasKit: true, pick: NM7 };
    await show(<FirstPick key="hi" />);
    expect(q('[data-testid="fp-apply"]').textContent).toBe('अभी अप्लाई करें');
  });
});
