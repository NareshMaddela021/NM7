// @vitest-environment happy-dom
// PR G: a signed-in student stays inside the /me dashboard. Every dashboard menu item, the top bar's "Open builder"
// button and the nm7 logo open a page that keeps the dashboard layout (the left menu and the dashboard top bar),
// rendered under the app's own router (App.jsx); no menu link points outside /me; and the old public addresses
// (/jobs, /jobs?sort=match, /jobs?saved=1, /builder) bring a signed-in customer into the dashboard with the same
// query, while visitors keep the public pages.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const auth = { user: { id: 'c1', role: 'customer', activeRole: 'student', name: 'Asha' } };
vi.mock('../../services/http', async (real) => ({
  ...(await real()),
  http: vi.fn(async () => { throw Object.assign(new Error('offline'), { status: 0 }); }),
}));
vi.mock('../../lib/auth', async (orig) => ({
  ...(await orig()),
  useAuth: () => ({ ready: true, user: auth.user, session: auth.user ? { userId: auth.user.id } : null }),
  tabRole: () => '',
}));

const { default: App } = await import('../../App');
const { ThemeProvider } = await import('../../lib/theme');
const { FlowProvider } = await import('../../lib/flow');
const { ToastProvider } = await import('../../components/ui');
const { ME_NAV, OFF_MENU } = await import('./MeLayout');
const { dashLink, dashRedirect, ME_BUILDER, ME_JOBS } = await import('../../lib/dashPaths');
const { mergeMenu, toSaved } = await import('../../lib/meMenu');
const { meGroups } = await import('./MeLayout');
const { navEntry } = await import('./menuNav');

// browser APIs happy-dom lacks, which some dashboard pages use
beforeAll(() => {
  window.scrollTo = () => {};
  if (!window.matchMedia) window.matchMedia = () => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
  if (!window.IntersectionObserver) window.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} };
  if (!window.ResizeObserver) window.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
});

let root; let host; let at = null;
function Where() { const l = useLocation(); at = `${l.pathname}${l.search}`; return null; }
afterEach(() => { act(() => root?.unmount()); host?.remove(); document.body.innerHTML = ''; root = null; });
async function open(url) {
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  await act(async () => { root.render(
    <MemoryRouter initialEntries={[url]}>
      <ThemeProvider><FlowProvider><ToastProvider><App /><Where /></ToastProvider></FlowProvider></ThemeProvider>
    </MemoryRouter>,
  ); });
  // the lazy page chunks load, then the page settles
  const tick = () => act(async () => { await new Promise((r) => setTimeout(r, 25)); });
  for (let i = 0, seen = 0; i < 200 && seen < 4; i += 1) { await tick(); seen = dashboardShown() ? seen + 1 : 0; }
  await tick();
}
const dashboardShown = () => !!host.querySelector('nav[aria-label="My dashboard"], [aria-label="My dashboard"]') && !!host.querySelector('[data-testid="me-menu-btn"]');

const MENU = ME_NAV.filter(([k]) => !OFF_MENU.includes(k));

describe('dashboard menu links stay inside /me', () => {
  it('no menu item points outside /me', () => {
    const outside = MENU.filter(([, to]) => !(to === '/me' || to.startsWith('/me/') || to.startsWith('/me?') || to.startsWith('/me#')));
    expect(outside).toEqual([]);
  });

  it('the jobs items point at the job search inside the dashboard', () => {
    const to = Object.fromEntries(ME_NAV.map(([k, p]) => [k, p]));
    expect(to.findjobs).toBe(ME_JOBS);
    expect(to.matches).toBe(`${ME_JOBS}?sort=match`);
    expect(to.savedjobs).toBe(`${ME_JOBS}?saved=1`);
  });

  it('a student menu saved before keeps its hiding; its old jobs items are tabs of Jobs, inside the dashboard', () => {
    // PR D1: Jobs for you and Saved jobs are tabs of Jobs (findjobs); a menu saved with them takes the new layout
    const own = { groups: [['Manual apply', ['savedjobs', 'findjobs', 'jobs']]], hidden: ['matches', 'hire'], tabs: ['home', 'savedjobs'] };
    const menu = mergeMenu(meGroups(true), own, null, { defaultTabs: ['home'] });
    expect(menu.hidden).toEqual(['hire']);
    expect(toSaved(menu).groups.find(([g]) => g === 'Manual apply')[1]).toEqual(['findjobs', 'jobs', 'hire']);
    expect(menu.tabs).toEqual(['home', 'findjobs']);
    expect(navEntry(menu, ME_NAV, 'savedjobs').to).toBe(`${ME_JOBS}?saved=1`);
    expect(navEntry(menu, ME_NAV, 'findjobs').to).toBe(ME_JOBS);
  });

  it('an Admin shortcut to a public jobs page opens its copy inside the dashboard', () => {
    const admin = { items: [{ key: 'x_fresh01', name: 'Fresher jobs', icon: 'search', to: '/jobs?experience=fresher', external: false, section: 'Manual apply' }] };
    const menu = mergeMenu(meGroups(true), null, admin, {});
    expect(navEntry(menu, ME_NAV, 'x_fresh01').to).toBe(`${ME_JOBS}?experience=fresher`);
  });
});

describe('every menu item and the top bar keep the dashboard layout (app router, signed-in student)', () => {
  const extra = [[`${ME_JOBS}/some-job-slug`, 'a job page from the dashboard'], [ME_BUILDER, 'the builder (Open builder)']];
  it.each([...MENU.map(([k, to]) => [to, k]), ...extra])('%s (%s)', async (to) => {
    await open(to);
    expect(at.startsWith('/me')).toBe(true);
    expect(dashboardShown()).toBe(true);
    expect(host.querySelectorAll('header.site-header').length).toBe(1); // the dashboard top bar only, no second site header
  }, 20000);

  it('the builder opens inside the dashboard, with the left menu', async () => {
    await open(ME_BUILDER);
    expect(host.querySelector('.bld-steps')).not.toBeNull();
    expect(host.querySelector('[data-testid="edit-menu"]')).not.toBeNull(); // the left menu is there (folded to icons)
    expect(host.querySelector('.app-shell').getAttribute('data-collapsed')).toBe('true');
  }, 20000);

  it('the top bar: the logo goes to /me and Open builder to /me/builder', async () => {
    await open('/me/find-jobs');
    expect(host.querySelector('[data-testid="logo"]').getAttribute('href')).toBe('/me');
    expect(host.querySelector('[data-testid="open-builder"]').getAttribute('href')).toBe(ME_BUILDER);
  }, 20000);

  it('the job search inside the dashboard is the public page (the same component), with no site footer', async () => {
    await open(`${ME_JOBS}?sort=match`);
    expect(host.querySelector('[data-testid="jobs-page"]')).not.toBeNull();
    expect(host.querySelector('footer')).toBeNull();
    expect([...host.querySelectorAll('a[aria-current="page"]')].map((a) => a.textContent)).toEqual(expect.arrayContaining(['Jobs', 'For you'])); // PR D1: the Jobs item, and its For you tab
  }, 20000);
});

describe('the old public addresses', () => {
  it.each([
    ['/jobs', ME_JOBS], ['/jobs?sort=match', `${ME_JOBS}?sort=match`], ['/jobs?saved=1', `${ME_JOBS}?saved=1`],
    ['/builder', ME_BUILDER], ['/builder?start=photos', `${ME_BUILDER}?start=photos`],
  ])('%s brings a signed-in customer to %s', async (from, to) => {
    await open(from);
    expect(at).toBe(to);
    expect(dashboardShown()).toBe(true);
  }, 20000);

  it('visitors keep the public job search', async () => {
    const was = auth.user;
    auth.user = null;
    try {
      await open('/jobs?saved=1');
      await act(async () => { await new Promise((r) => setTimeout(r, 100)); });
      expect(at).toBe('/jobs?saved=1');
      expect(host.querySelector('[data-testid="jobs-page"]')).not.toBeNull();
      expect(host.querySelector('[data-testid="me-menu-btn"]')).toBeNull();
    } finally { auth.user = was; }
  }, 20000);

  it('dashRedirect and dashLink', () => {
    const cust = { ready: true, user: { role: 'customer' } };
    expect(dashRedirect({ pathname: '/jobs', search: '?q=sql&city=Pune', hash: '' }, cust)).toBe('/me/find-jobs?q=sql&city=Pune');
    expect(dashRedirect({ pathname: '/builder', search: '', hash: '#x' }, cust)).toBe('/me/builder#x');
    expect(dashRedirect({ pathname: '/jobs' }, { ready: true, user: null })).toBeNull();
    expect(dashRedirect({ pathname: '/jobs' }, { ready: true, user: { role: 'expert' } })).toBeNull();
    expect(dashRedirect({ pathname: '/jobs' }, { ready: false, user: null }, 'customer')).toBe('wait');
    expect(dashRedirect({ pathname: '/jobs' }, { ready: false, user: null }, '')).toBeNull();
    expect(dashLink('/jobs/acme-analyst')).toBe('/me/find-jobs/acme-analyst');
    expect(dashLink('/jobs/in/pune')).toBe('/jobs/in/pune'); // search landing pages stay public
    expect(dashLink('/me/jobs')).toBe('/me/jobs');
    expect(dashLink('/jobsx')).toBe('/jobsx');
  });
});
