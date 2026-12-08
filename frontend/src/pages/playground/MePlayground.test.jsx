// @vitest-environment happy-dom
// The code playground inside the customer dashboard: /me/playground/* renders the same playground in MeLayout (side
// menu stays, "Code playground" highlighted, every tab and link under /me/playground); a signed-in customer who opens
// the public /playground/... is sent there with the same sub-path, query and #part (replace); signed-out visitors,
// other account types and a bot or the prerender (no session) keep the public page; /me/playground is noindex; the
// header account menu's "My dashboard" opens /me.
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes, useLocation, useNavigate } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const auth = { ready: true, user: null, tab: '' };
vi.mock('../../services/http', async (real) => ({ ...(await real()), http: vi.fn(async () => { throw Object.assign(new Error('offline'), { status: 0 }); }) }));
vi.mock('../../lib/auth', async (orig) => ({
  ...(await orig()),
  useAuth: () => ({ ready: auth.ready, user: auth.user, session: auth.user ? { userId: auth.user.id } : null }),
  tabRole: () => auth.tab,
}));
vi.mock('./CodeEditor', () => ({ default: () => <div data-testid="pg-editor" /> })); // Monaco loads in the browser only

const { default: MeLayout, ME_NAV } = await import('../me/MeLayout');
const { default: Entry, meTarget, publicRedirect } = await import('./Entry');
const { inMePath } = await import('./pgBase');
const { metaFor, robotsFor, canonicalUrl } = await import('../../lib/meta');
const { navMeta } = await import('../../lib/navTitle');
const { default: AccountPanel } = await import('../../components/AccountRoles');

const CUSTOMER = { id: 'c1', role: 'customer', name: 'Asha', email: 'asha@example.com', roles: ['student'], activeRole: 'student' };

let where = '';
let go = null;
function Probe() { const l = useLocation(); go = useNavigate(); where = `${l.pathname}${l.search}${l.hash}`; return null; }

/** The app's two playground routes (App.jsx), rendered in the page until the lazy chunks have loaded. */
async function open(url, done, { back = false } = {}) {
  const entries = Array.isArray(url) ? url : [url];
  const div = document.createElement('div');
  document.body.appendChild(div);
  const root = createRoot(div);
  await act(async () => root.render(
    <MemoryRouter initialEntries={entries} initialIndex={entries.length - 1}>
      <Probe />
      <Routes>
        <Route path="/playground/*" element={<Entry />} />
        <Route path="/me" element={<MeLayout />}><Route path="playground/*" element={<Entry />} /></Route>
      </Routes>
    </MemoryRouter>,
  ));
  for (let i = 0; i < 50 && !done(div.innerHTML); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 10)); });
  if (back) await act(async () => { go(-1); await new Promise((r) => setTimeout(r, 10)); });
  const h = div.innerHTML;
  act(() => root.unmount());
  div.remove();
  return h;
}
const hasModes = (h) => h.includes('data-testid="pg-modes"');
const current = (h, href) => new RegExp(`<a[^>]*aria-current="page"[^>]*href="${href}"|<a[^>]*href="${href}"[^>]*aria-current="page"`).test(h);

afterEach(() => { auth.ready = true; auth.user = null; auth.tab = ''; where = ''; });

describe('/me/playground inside the dashboard', () => {
  it('the menu item links /me/playground', () => {
    expect(ME_NAV.find(([k]) => k === 'playground')[1]).toBe('/me/playground');
  });

  it('renders the playground in MeLayout with Code playground highlighted and every tab under /me/playground', async () => {
    auth.user = CUSTOMER;
    const h = await open('/me/playground', hasModes);
    expect(where).toBe('/me/playground');
    expect(h).toContain('aria-label="My dashboard"'); // the side menu
    expect(current(h, '/me/playground')).toBe(true);
    expect(h).toContain('data-testid="playground"');
    expect(h).toContain('data-testid="pg-editor"');
    for (const sub of ['/project', '/notebook', '/sql', '/debug', '/challenges']) {
      expect(h).toContain(`href="/me/playground${sub}"`);
      expect(h).not.toContain(`href="/playground${sub}"`);
    }
    expect(h).toContain('href="/me/playground/interview"'); // the mock interview link stays in the dashboard
    expect(h.match(/class="site-header"/g)).toHaveLength(1); // the dashboard's header only, not a second one
    expect(h.match(/<main\b/g)).toHaveLength(1); // AppShell's main; the playground is a div inside it
    expect(h).toContain('pg-in-me');
    expect(h).not.toContain('data-testid="pg-about"'); // the public page's About text is not in the dashboard
  });

  it('a mode page (the SQL lab) also keeps the menu item highlighted', async () => {
    auth.user = CUSTOMER;
    const h = await open('/me/playground/sql', (x) => x.includes('data-testid="playground-sql"'));
    expect(where).toBe('/me/playground/sql');
    expect(h).toContain('data-testid="playground-sql"');
    expect(current(h, '/me/playground')).toBe(true);
    expect(current(h, '/me/playground/sql')).toBe(true);
  });

  it('is noindex, like the other /me pages, and its tab title is the menu name', () => {
    for (const p of ['/me/playground', '/me/playground/sql', '/me/playground/s/abc']) {
      expect(metaFor(p).noindex, p).toBe(true);
      expect(robotsFor(metaFor(p))).toBe('noindex, nofollow');
    }
    expect(navMeta('/me/playground', ME_NAV, { home: '/me', generic: 'My dashboard' }).title).toBe('Code playground');
    // the public page keeps its own title, is indexed and its canonical stays /playground
    expect(metaFor('/playground').noindex).toBe(false);
    expect(canonicalUrl('/playground')).toBe('https://nm7.si/playground');
  });
});

describe('signed-in visitors of /playground go to /me/playground', () => {
  it('keeps the sub-path, the query and the #part', () => {
    expect(meTarget('/playground', '', '')).toBe('/me/playground');
    expect(meTarget('/playground/sql', '?id=7', '#out')).toBe('/me/playground/sql?id=7#out');
    const ready = { ready: true, user: CUSTOMER };
    expect(publicRedirect({ pathname: '/playground/s/tok', search: '?a=1', hash: '#h' }, ready)).toBe('/me/playground/s/tok?a=1#h');
    expect(publicRedirect({ pathname: '/playground/round/r1', search: '', hash: '' }, ready)).toBe('/me/playground/round/r1');
    expect(publicRedirect({ pathname: '/me/playground/sql', search: '', hash: '' }, ready)).toBe(null); // already there
    expect(inMePath('/me/playground')).toBe(true);
    expect(inMePath('/me/playgroundx')).toBe(false);
  });

  it('a signed-in customer opening /playground/notebook?id=n1#c2 lands on /me/playground/notebook?id=n1#c2 in the dashboard', async () => {
    auth.user = CUSTOMER;
    const h = await open('/playground/notebook?id=n1#c2', (x) => x.includes('data-testid="playground-notebook"'));
    expect(where).toBe('/me/playground/notebook?id=n1#c2');
    expect(h).toContain('aria-label="My dashboard"');
    expect(current(h, '/me/playground')).toBe(true);
  });

  it('uses replace navigation: Back goes to the page before, not to /playground (no loop)', async () => {
    auth.user = CUSTOMER;
    await open(['/me/learn', '/playground/sql'], () => where === '/me/playground/sql', { back: true });
    expect(where).toBe('/me/learn');
  });

  it('waits (renders nothing) while the server says who is signed in, if this tab was signed in as a customer', () => {
    const loc = { pathname: '/playground', search: '', hash: '' };
    expect(publicRedirect(loc, { ready: false, user: null }, 'customer')).toBe('wait');
    expect(publicRedirect(loc, { ready: false, user: null }, '')).toBe(null); // a bot or the prerender: the public page at once
  });
});

describe('no redirect when not signed in as a customer', () => {
  it('signed out: the public page with its own header, main and About text', async () => {
    const h = await open('/playground', hasModes);
    expect(where).toBe('/playground');
    expect(h).toContain('class="site-header"');
    expect(h).toMatch(/<main id="main" class="pg-page"/);
    expect(h).not.toContain('aria-label="My dashboard"');
    expect(h).toContain('href="/playground/project"');
    expect(h).toContain('data-testid="pg-about"');
  });

  it('signed out, a sub-path: stays on /playground/sql', async () => {
    const h = await open('/playground/sql?x=1', (x) => x.includes('data-testid="playground-sql"'));
    expect(where).toBe('/playground/sql?x=1');
    expect(h).toContain('data-testid="playground-sql"');
  });

  it('experts, admins and anyone not yet known stay on the public page', () => {
    const loc = { pathname: '/playground', search: '', hash: '' };
    expect(publicRedirect(loc, { ready: true, user: null })).toBe(null);
    expect(publicRedirect(loc, { ready: true, user: { id: 'e1', role: 'expert' } })).toBe(null);
    expect(publicRedirect(loc, { ready: true, user: { id: 'a1', role: 'admin' } })).toBe(null);
  });
});

describe('header account menu', () => {
  const menu = (user) => renderToStaticMarkup(<MemoryRouter><AccountPanel user={user} onClose={() => {}} /></MemoryRouter>);
  const dashHref = (h) => h.match(/<a[^>]*href="([^"]*)"[^>]*>My dashboard<\/a>/)?.[1];
  it('"My dashboard" opens /me (Home) for students and job seekers', () => {
    expect(dashHref(menu(CUSTOMER))).toBe('/me');
    expect(dashHref(menu({ ...CUSTOMER, roles: ['jobseeker'], activeRole: 'jobseeker' }))).toBe('/me');
  });
});
