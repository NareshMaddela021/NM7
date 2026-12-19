// @vitest-environment happy-dom
// The dashboard top bar's menu button (Plan L): on a computer it folds the side menu to icons and opens it again, the
// same one state as the menu's own Collapse menu button (each follows the other, remembered in this browser); on a
// phone it opens the More menu.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../../services/http', async (real) => ({
  ...(await real()),
  http: vi.fn(async (path) => {
    if (String(path).startsWith('/api/me/simple')) return { on: false, menu: {}, menuDefault: {}, today: '2026-12-08' };
    throw Object.assign(new Error('offline'), { status: 0 });
  }),
}));
vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), useAuth: () => ({ ready: true, user: { id: 'c1', role: 'customer', name: 'Asha' } }) }));

const { default: MeLayout, MeHead } = await import('./MeLayout');

let root; let host; let phone; let narrow;
beforeEach(() => {
  phone = false; narrow = false;
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: (m.includes('max-width: 899px') && phone) || (m.includes('max-width: 1447px') && narrow), media: m, addEventListener() {}, removeEventListener() {} });
});
afterEach(() => { act(() => root.unmount()); host.remove(); document.body.innerHTML = ''; });
async function mount(path = '/me/resumes') {
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes><Route path="/me" element={<MeLayout />}><Route path="resumes" element={<MeHead title="My resumes" />} /><Route path="courses/sql/*" element={<p>course</p>} /></Route></Routes>
      </MemoryRouter>,
    );
  });
  await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
}
const btn = () => host.querySelector('[data-testid="me-menu-btn"]');
const shell = () => host.querySelector('.app-shell');
const click = async (el) => { await act(async () => { el.click(); }); };

describe('the top bar menu button', () => {
  it('sits before the logo and folds the side menu, in step with the menu’s own Collapse menu button', async () => {
    await mount();
    const b = btn();
    expect(b.nextElementSibling.classList.contains('logo')).toBe(true);
    expect(b.getAttribute('aria-label')).toBe('Collapse menu');
    expect(b.getAttribute('aria-expanded')).toBe('true');
    expect(b.getAttribute('aria-controls')).toBe('main-side');
    expect(host.querySelector('#main-side')).toBeTruthy();
    expect(shell().hasAttribute('data-collapsed')).toBe(false);
    await click(b);
    expect(shell().getAttribute('data-collapsed')).toBe('true');
    expect(btn().getAttribute('aria-expanded')).toBe('false');
    expect(btn().getAttribute('aria-label')).toBe('Expand menu');
    expect(host.querySelector('.app-collapse').textContent).toContain('Expand menu');
    expect(localStorage.getItem('nm7-me-side')).toBe('1');
    await click(host.querySelector('.app-collapse')); // the menu's own button opens it again: the top button follows
    expect(shell().hasAttribute('data-collapsed')).toBe(false);
    expect(btn().getAttribute('aria-expanded')).toBe('true');
    expect(localStorage.getItem('nm7-me-side')).toBe('0');
  });

  it('keeps a folded menu folded on the next visit', async () => {
    localStorage.setItem('nm7-me-side', '1');
    await mount();
    expect(shell().getAttribute('data-collapsed')).toBe('true');
    expect(btn().getAttribute('aria-expanded')).toBe('false');
  });

  it('opens the More menu on a phone', async () => {
    phone = true;
    await mount();
    const b = btn();
    expect(b.getAttribute('aria-label')).toBe('Open the menu');
    expect(b.getAttribute('aria-expanded')).toBe('false');
    expect(b.getAttribute('aria-controls')).toBe('me-more-sheet');
    await click(b);
    expect(btn().getAttribute('aria-expanded')).toBe('true');
    expect(document.getElementById('me-more-sheet')).toBeTruthy();
    expect(shell().hasAttribute('data-collapsed')).toBe(false); // the computer's fold is left alone
  });

  it('the SQL course mode on a phone: the same button opens the whole dashboard menu (no tabs there); none on a computer', async () => {
    phone = true;
    await mount('/me/courses/sql/sql-3-2');
    expect(host.querySelector('.site-header').hasAttribute('data-minimal')).toBe(true);
    expect(host.querySelector('.me-tabs')).toBe(null);
    const b = btn();
    expect(b.getAttribute('aria-label')).toBe('Open the menu');
    expect(b.nextElementSibling.classList.contains('logo')).toBe(true);
    await click(b);
    const sheet = document.getElementById('me-more-sheet');
    expect(sheet).toBeTruthy();
    // the pages the bottom tabs hold elsewhere are in the sheet here (Home among them)
    expect([...sheet.querySelectorAll('a')].map((a) => a.getAttribute('href'))).toContain('/me');
    act(() => root.unmount()); host.remove();
    phone = false;
    await mount('/me/courses/sql/sql-3-2');
    expect(btn()).toBe(null); // a computer keeps the side menu
  });

  it('SCF-2: the SQL course mode in a narrow computer window folds the menu to icons by itself; opened there it stays open; the saved choice is kept', async () => {
    narrow = true;
    await mount('/me/courses/sql/sql-3-2');
    expect(shell().getAttribute('data-collapsed')).toBe('true');
    await click(host.querySelector('.app-collapse'));
    expect(shell().hasAttribute('data-collapsed')).toBe(false);
    expect(localStorage.getItem('nm7-me-side')).toBe(null); // the saved choice is not touched
    act(() => root.unmount()); host.remove();
    await mount('/me/resumes'); // other pages: the saved choice, narrow or not
    expect(shell().hasAttribute('data-collapsed')).toBe(false);
    act(() => root.unmount()); host.remove();
    localStorage.setItem('nm7-me-side', '0');
    narrow = false;
    await mount('/me/courses/sql/sql-3-2'); // a wide window: the saved choice
    expect(shell().hasAttribute('data-collapsed')).toBe(false);
    // the same window width as the course menu's (lib/courseFit.js)
    const { NARROW_QUERY } = await import('../../lib/courseFit');
    const { readFileSync } = await import('node:fs');
    expect(readFileSync(`${import.meta.dirname}/MeLayout.jsx`, 'utf8')).toContain(`useMedia('${NARROW_QUERY}')`);
  });
});
