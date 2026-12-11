// @vitest-environment happy-dom
// The college invite join page (PR IV): branch and year of passing come filled in from the college's student list,
// the student can change them, and the join sends them only when changed. Made-up college and student only.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
const INFO = {
  orgName: 'Test College', city: 'Testpur', logoUrl: '', groupName: 'CSE 2027', email: 'de***@example.com', expiresAt: Date.now() + 86400000,
  customFields: [{ key: 'roll', label: 'Roll number', type: 'text', required: true }], prefill: { roll: 'DEMO001' },
  branch: 'Computer Science (CSE)', year: 2027, branches: ['Computer Science (CSE)', 'Mechanical', 'Other'], years: [2026, 2027, 2028],
  requireApproval: false, shareWithRecruiters: false, consentText: 'I agree to share my resume with Test College.', consentNote: 'You choose what to share.', stopped: false,
};

vi.mock('../../services/http', async (orig) => ({
  ...(await orig()),
  LIVE: true,
  http: (path, opts = {}) => {
    calls.push([opts.method || 'GET', path, opts.body]);
    if (path.startsWith('/api/public/college-invites/')) return Promise.resolve(INFO);
    if (path === '/api/me/resumes') return Promise.resolve([{ id: 'r1', name: 'Main', updated: 1 }]);
    return Promise.resolve({ id: 'm1' });
  },
}));
vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), LIVE: true, useAuth: () => ({ ready: true, user: { role: 'customer', name: 'Demo Student' } }) }));
vi.mock('../../lib/meLive', async (orig) => ({ ...(await orig()), flush: () => Promise.resolve() }));
vi.mock('../../lib/customerStore', async (orig) => ({ ...(await orig()), reloadMe: () => {} }));
vi.mock('../../components/Header', () => ({ default: () => null }));
vi.mock('../../components/SiteFooter', () => ({ default: () => null }));
vi.mock('../../components/ui', async (orig) => ({ ...(await orig()), useToast: () => () => {} }));

const { default: CollegeInviteJoin } = await import('./CollegeInviteJoin');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let host;
let root;

async function render() {
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  await act(async () => {
    root.render(<MemoryRouter initialEntries={['/college-invite/tok123']}><Routes><Route path="/college-invite/:token" element={<CollegeInviteJoin />} /><Route path="/me/groups" element={<p>groups</p>} /></Routes></MemoryRouter>);
  });
  await act(async () => { await Promise.resolve(); });
}

const pick = async (el, value) => {
  await act(async () => {
    const set = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, 'value').set;
    set.call(el, String(value));
    el.dispatchEvent(new Event('change', { bubbles: true }));
  });
};

async function join() {
  await act(async () => { host.querySelector('[data-testid="ci-consent"]').click(); });
  await act(async () => { host.querySelector('form[aria-label="Join your college"]').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
  await act(async () => { await Promise.resolve(); });
  return calls.find((c) => c[0] === 'POST' && c[1].endsWith('/join'));
}

beforeEach(() => { calls.length = 0; });
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('College invite join: branch and year from the student list', () => {
  it('shows them filled in, and joins without sending them when unchanged', async () => {
    await render();
    const box = host.querySelector('[data-testid="ci-branch-year"]');
    expect(box).toBeTruthy();
    expect(host.querySelector('#ci-by-b').value).toBe('Computer Science (CSE)');
    expect(host.querySelector('#ci-by-y').value).toBe('2027');
    expect(box.textContent).toContain('Filled in from your college’s student list');
    const post = await join();
    expect(post[2]).toMatchObject({ consent: true, resumeId: 'r1', fields: { roll: 'DEMO001' } });
    expect(post[2]).not.toHaveProperty('branch');
    expect(post[2]).not.toHaveProperty('year');
  });

  it('sends what the student changed', async () => {
    await render();
    await pick(host.querySelector('#ci-by-b'), 'Mechanical');
    await pick(host.querySelector('#ci-by-y'), 2028);
    const post = await join();
    expect(post[2]).toMatchObject({ branch: 'Mechanical', branchOther: null, year: 2028 });
  });
});
