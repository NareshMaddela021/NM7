// @vitest-environment happy-dom
// PR MS: the /me menu's sections. Off really means off (Admin's Off sections and items show nowhere: side menu, More
// sheet, bottom bar; no "Hidden" list, also for a person's own hidden items), Admin's Off also wins over a person's own
// saved menu, the phone bottom bar drops Off items (Home stays first), and every section but Overview is a drop-down
// that opens on a click, stays open until clicked again, can be open with others, is remembered per device (saved
// prefs, with this browser's copy as the fallback), starts as Admin chose on a first visit, and opens for the page the
// person is on. The new Learning items (Contests, Prompt challenges) are in the menu and lit on their pages. Fake data.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const state = { simple: null };
vi.mock('../../services/http', async (real) => ({
  ...(await real()),
  http: vi.fn(async (path) => {
    if (String(path).startsWith('/api/me/simple')) return state.simple;
    throw Object.assign(new Error('offline'), { status: 0 });
  }),
}));
vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), useAuth: () => ({ ready: true, user: { id: 'c1', role: 'customer', name: 'Test Person' } }) }));

const { http } = await import('../../services/http');
const { default: MeLayout, MeHead } = await import('./MeLayout');
const { OPEN_KEY } = await import('../../lib/menuOpen');

// Admin: Jobs automation Off (with everything in it), Cover letters and Resumes Off, Learning starts closed, More open
const ADMIN = {
  groups: [], hidden: ['covers', 'resumes'], tabs: ['home', 'resumes', 'auto', 'practice'],
  offGroups: ['Jobs automation'], closed: ['Learning'],
};
const simple = (extra = {}) => ({ on: false, menu: {}, menuDefault: { seeker: ADMIN, student: null }, menuOpen: {}, today: '2026-12-08', ...extra });

let root; let host; let phone;
beforeEach(() => {
  phone = false;
  state.simple = simple();
  http.mockClear();
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('max-width: 899px') && phone, media: m, addEventListener() {}, removeEventListener() {} });
});
afterEach(() => { act(() => root.unmount()); host.remove(); document.body.innerHTML = ''; vi.useRealTimers(); });
async function mount(url = '/me/messages') { // PR D1: an Overview page, so no drop-down opens for it
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[url]}>
        <Routes><Route path="/me" element={<MeLayout />}>
          <Route path="orders" element={<MeHead title="Payments & orders" />} />
          <Route path="messages" element={<MeHead title="Messages" />} />
          <Route path="practice" element={<MeHead title="Practice" />} />
          <Route path="practice/contests" element={<MeHead title="Contests" />} />
          <Route path="practice/prompt-challenges" element={<MeHead title="Prompt challenges" />} />
          <Route path="covers" element={<MeHead title="Cover letters" />} />
          <Route path="courses/sql/*" element={<MeHead title="SQL course" />} />
        </Route></Routes>
      </MemoryRouter>,
    );
  });
  await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
}
const side = () => host.querySelector('[aria-label="My dashboard"]');
const click = async (el) => { await act(async () => { el.dispatchEvent(new MouseEvent('click', { bubbles: true })); }); };
const btn = (device, g) => document.querySelector(`[data-testid="me-sec-btn-${device}-${g}"]`);
const body = (device, g) => document.getElementById(btn(device, g).getAttribute('aria-controls'));
const tabs = () => [...host.querySelectorAll('.me-tabs [data-tab]')].map((t) => t.dataset.tab);
const puts = () => http.mock.calls.filter(([p, o]) => p === '/api/me/simple/prefs' && o?.method === 'PUT').map(([, o]) => o.body);

describe('Off really means off', () => {
  it('Admin’s Off section and items show nowhere: side menu, More sheet, bottom bar; no Hidden list', async () => {
    phone = true;
    await mount();
    const text = side().textContent;
    expect(text).not.toContain('Jobs automation');
    expect(text).not.toContain('Auto Apply');
    expect(text).not.toContain('Cover letters');
    expect(text).not.toContain('My resumes');
    expect(host.querySelector('[data-testid="me-hidden"]')).toBeNull();
    expect(text).not.toMatch(/Hidden/);
    expect(tabs()).toEqual(['home', 'practice']); // Resumes and Auto Apply are Off: Home stays first and fills the gap
    await click(host.querySelector('[data-testid="me-menu-btn"]'));
    const sheet = document.getElementById('me-more-sheet').textContent;
    expect(sheet).not.toContain('Cover letters');
    expect(sheet).not.toContain('Integrations');
    expect(sheet).not.toMatch(/Hidden/);
  });

  it('an Off page still opens from a direct link', async () => {
    await mount('/me/covers');
    expect(host.querySelector('h1').textContent).toBe('Cover letters');
    expect(side().textContent).not.toContain('Cover letters');
  });

  it('Admin’s Off wins over a person’s own saved menu; their own hidden items are not listed either', async () => {
    state.simple = simple({ menu: { seeker: {
      groups: [['Jobs automation', ['integrations', 'auto', 'courses']], ['More', ['covers', 'share', 'settings', 'help']]],
      hidden: ['share', 'playground'], tabs: ['home', 'covers', 'integrations', 'courses'],
    } } });
    await mount();
    const text = side().textContent;
    expect(text).not.toContain('Jobs automation');
    expect(text).not.toContain('Integrations');
    expect(text).not.toContain('Cover letters'); // they listed it; Admin switched it Off
    expect(text).not.toContain('Share link'); // hidden by them: not in a Hidden list any more
    expect(text).not.toContain('Code playground');
    // Courses, which they had moved into the Off section, goes back to its own section
    expect(body('desk', 'Learning').textContent).toContain('Courses');
    expect(tabs()).toEqual(['home', 'courses']);
  });
});

describe('drop-down sections', () => {
  it('Overview is not a drop-down; the others are, with an arrow, as Admin chose on a first visit', async () => {
    await mount();
    expect(btn('desk', 'Overview')).toBeNull();
    expect(side().querySelector('[role="group"][aria-label="Overview"]').textContent).toContain('Home');
    expect(btn('desk', 'Learning').getAttribute('aria-expanded')).toBe('false'); // Admin: starts closed
    expect(body('desk', 'Learning').hidden).toBe(true);
    expect(btn('desk', 'More').getAttribute('aria-expanded')).toBe('true'); // Admin: More starts open
    expect(btn('desk', 'Manual apply').getAttribute('aria-expanded')).toBe('true');
    expect(btn('desk', 'Learning').querySelector('svg.me-sec-arrow')).not.toBeNull();
  });

  it('a click opens a section, it stays open until clicked again, and several can be open at once', async () => {
    await mount();
    await click(btn('desk', 'Learning'));
    expect(btn('desk', 'Learning').getAttribute('aria-expanded')).toBe('true');
    expect(body('desk', 'Learning').hidden).toBe(false);
    expect(btn('desk', 'More').getAttribute('aria-expanded')).toBe('true'); // still open
    await click(btn('desk', 'Manual apply'));
    expect(btn('desk', 'Manual apply').getAttribute('aria-expanded')).toBe('false');
    expect(btn('desk', 'Learning').getAttribute('aria-expanded')).toBe('true');
    await click(btn('desk', 'Learning'));
    expect(btn('desk', 'Learning').getAttribute('aria-expanded')).toBe('false');
  });

  it('remembers open and closed per person: saved prefs a moment later, and this browser’s copy at once', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
    await act(async () => { mount(); await vi.advanceTimersByTimeAsync(10); });
    await click(btn('desk', 'Learning'));
    await click(btn('desk', 'More'));
    expect(JSON.parse(localStorage.getItem(OPEN_KEY)).seeker.desk).toEqual({ Learning: true, More: false });
    expect(puts()).toEqual([]); // a few quick clicks are one save
    await act(async () => { await vi.advanceTimersByTimeAsync(900); });
    expect(puts()).toEqual([{ menuOpen: { role: 'seeker', device: 'desk', open: { Learning: true, More: false } } }]);
  });

  it('a reload uses the saved prefs first, then this browser’s copy', async () => {
    localStorage.setItem(OPEN_KEY, JSON.stringify({ seeker: { desk: { 'Manual apply': false } } }));
    state.simple = simple({ menuOpen: { seeker: { desk: { Learning: true, More: false } } } });
    await mount();
    expect(btn('desk', 'Learning').getAttribute('aria-expanded')).toBe('true');
    expect(btn('desk', 'More').getAttribute('aria-expanded')).toBe('false');
    expect(btn('desk', 'Manual apply').getAttribute('aria-expanded')).toBe('true'); // the account's copy wins
    act(() => root.unmount()); host.remove();
    state.simple = simple(); // nothing saved on the account (yet): this browser's copy
    await mount();
    expect(btn('desk', 'Manual apply').getAttribute('aria-expanded')).toBe('false');
  });

  it('computer and phone are remembered separately', async () => {
    state.simple = simple({ menuOpen: { seeker: { desk: { More: false }, phone: { More: true, Learning: true } } } });
    phone = true;
    await mount();
    await click(host.querySelector('[data-testid="me-menu-btn"]'));
    expect(btn('phone', 'Learning').getAttribute('aria-expanded')).toBe('true');
    expect(btn('desk', 'More').getAttribute('aria-expanded')).toBe('false');
    await click(btn('phone', 'Learning'));
    expect(btn('phone', 'Learning').getAttribute('aria-expanded')).toBe('false');
    expect(JSON.parse(localStorage.getItem(OPEN_KEY)).seeker.phone.Learning).toBe(false);
    expect(JSON.parse(localStorage.getItem(OPEN_KEY)).seeker.desk).toBeUndefined();
  });

  it('the section of the page the person is on opens; on Contests (a Practice card now) Practice is lit', async () => {
    await mount('/me/practice/contests');
    expect(btn('desk', 'Learning').getAttribute('aria-expanded')).toBe('true'); // Admin: starts closed
    const lit = [...side().querySelectorAll('a[aria-current="page"]')].map((a) => a.textContent);
    expect(lit).toEqual(['Practice']);
    expect(body('desk', 'Learning').textContent).not.toContain('Prompt challenges');
  });

  it('on a page that became a tab, its page is lit and its section opens', async () => {
    await mount('/me/orders?tab=payments');
    expect(btn('desk', 'More').getAttribute('aria-expanded')).toBe('true');
    expect([...side().querySelectorAll('a[aria-current="page"]')].map((a) => a.textContent)).toEqual(['Payments & orders']);
  });

  it('works when this browser’s storage is blocked', async () => {
    const get = Storage.prototype.getItem; const set = Storage.prototype.setItem;
    Storage.prototype.getItem = () => { throw new Error('blocked'); };
    Storage.prototype.setItem = () => { throw new Error('blocked'); };
    try {
      await mount();
      await click(btn('desk', 'Learning'));
      expect(btn('desk', 'Learning').getAttribute('aria-expanded')).toBe('true');
    } finally { Storage.prototype.getItem = get; Storage.prototype.setItem = set; }
  });
});

describe('the SQL course mode (PR CM1)', () => {
  it('only Learning is open, straight under Overview; clicks there never change the saved open sections', async () => {
    const saved = { seeker: { desk: { Learning: false, 'Manual apply': true, More: true } } };
    localStorage.setItem(OPEN_KEY, JSON.stringify(saved));
    await mount('/me/courses/sql/start/syllabus');
    await act(async () => { await new Promise((r) => setTimeout(r, 900)); });
    const secs = [...side().querySelectorAll('[data-testid^="me-sec-desk-"]')].map((el) => el.getAttribute('data-testid').slice('me-sec-desk-'.length));
    expect(secs[0]).toBe('Learning');
    expect(btn('desk', 'Learning').getAttribute('aria-expanded')).toBe('true');
    expect(body('desk', 'Learning').querySelector('[aria-current="page"]').textContent).toContain('Courses');
    for (const g of secs.slice(1)) expect(btn('desk', g).getAttribute('aria-expanded'), g).toBe('false');
    expect([...side().querySelectorAll('.admin-link, .me-group')].at(-1).getAttribute('data-testid')).toBe('edit-menu');
    await click(btn('desk', 'Manual apply'));
    expect(btn('desk', 'Manual apply').getAttribute('aria-expanded')).toBe('true');
    await click(btn('desk', 'Learning'));
    expect(btn('desk', 'Learning').getAttribute('aria-expanded')).toBe('false');
    await act(async () => { await new Promise((r) => setTimeout(r, 900)); });
    expect(JSON.parse(localStorage.getItem(OPEN_KEY))).toEqual(saved);
    expect(puts()).toEqual([]);
  });
});
