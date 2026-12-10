// @vitest-environment happy-dom
// PR F item 12: on a practice problem page the dashboard's side menu folds to icons by itself so the editor gets the
// width. The top bar's menu button opens it again for that visit only; the person's saved Collapse menu choice for
// other pages (Plan L, #525) is never changed by a problem page.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useNavigate } from 'react-router-dom';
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

const { default: MeLayout } = await import('./MeLayout');

let root; let host; let go;
function Nav() { go = useNavigate(); return <span>page</span>; }
beforeEach(() => {
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: false, media: m, addEventListener() {}, removeEventListener() {} });
});
afterEach(() => { act(() => root.unmount()); host.remove(); document.body.innerHTML = ''; });
async function mount(at) {
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[at]}>
        <Routes><Route path="/me" element={<MeLayout />}><Route path="*" element={<Nav />} /></Route></Routes>
      </MemoryRouter>,
    );
  });
  await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
}
const btn = () => host.querySelector('[data-testid="me-menu-btn"]');
const folded = () => host.querySelector('.app-shell').getAttribute('data-collapsed') === 'true';
const nav = async (to) => { await act(async () => { go(to); }); };

describe('the side menu on practice problem pages', () => {
  it('folds by itself on a coding problem; the menu button reopens it for this visit; the saved choice stays open', async () => {
    await mount('/me/practice/coding/arrays-m1');
    expect(folded()).toBe(true);
    expect(btn().getAttribute('aria-label')).toBe('Expand menu');
    await act(async () => { btn().click(); });
    expect(folded()).toBe(false);
    expect(localStorage.getItem('nm7-me-side')).toBeNull(); // nothing saved from a problem page
    await nav('/me/practice/coding/arrays-m2'); // the next problem keeps the visit's choice
    expect(folded()).toBe(false);
    await nav('/me/resumes');
    expect(folded()).toBe(false); // the saved choice (open)
    await nav('/me/practice/sql/sql-select-e1');
    expect(folded()).toBe(true); // a new visit to a problem folds again
  });

  it('keeps a saved folded menu folded elsewhere and does not change it when opened on a problem page', async () => {
    localStorage.setItem('nm7-me-side', '1');
    await mount('/me/practice/basics/basics-e1');
    expect(folded()).toBe(true);
    await act(async () => { btn().click(); });
    expect(folded()).toBe(false);
    await nav('/me/practice');
    expect(folded()).toBe(true);
    expect(localStorage.getItem('nm7-me-side')).toBe('1');
  });

  it('leaves list pages alone (topic lists, checkpoints)', async () => {
    await mount('/me/practice/coding');
    expect(folded()).toBe(false);
    await nav('/me/practice/basics/checkpoint/loops');
    expect(folded()).toBe(false);
  });
});
