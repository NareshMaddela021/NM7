// @vitest-environment happy-dom
// /college/login (PR CL): the card and its links, then where sign-in goes: one college -> its dashboard, several ->
// the picker (the choice is remembered), none -> "This account is not part of a college yet". Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useParams } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

let orgs = [];
const calls = [];
const USER = { id: 'u1', name: 'Priya Rao', email: 'tpo@college.example', role: 'customer' };
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return { ...real, http: (path, opts = {}) => { if (path.startsWith('/api/public/')) return Promise.resolve({}); calls.push([opts.method || 'GET', path]); return Promise.resolve(orgs); } };
});
vi.mock('../../lib/auth', async () => {
  const real = await vi.importActual('../../lib/auth');
  return {
    ...real,
    useAuth: () => ({ user: null, ready: true }),
    signIn: vi.fn(async (email, password) => {
      if (password !== 'Placement2027') throw Object.assign(new Error('Email or password is wrong.'), { code: 'invalid_credentials' });
      return USER;
    }),
  };
});

const { default: CollegeLogin } = await import('./CollegeLogin');
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

function Dash() { return createElement('p', { 'data-testid': 'dash' }, `dashboard ${useParams().orgId}`); }

let root; let box;
async function mount() {
  box = document.createElement('div'); document.body.appendChild(box);
  root = createRoot(box);
  await act(async () => {
    root.render(createElement(MemoryRouter, { initialEntries: ['/college/login'] }, createElement(Routes, null,
      createElement(Route, { path: '/college/login', element: createElement(CollegeLogin) }),
      createElement(Route, { path: '/org/:orgId/dashboard', element: createElement(Dash) }))));
  });
}
const flush = () => act(async () => { for (let i = 0; i < 5; i++) await Promise.resolve(); });
function type(el, value) {
  Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set.call(el, value);
  el.dispatchEvent(new Event('input', { bubbles: true }));
}
async function signInWith(password = 'Placement2027') {
  type(box.querySelector('#cl-e'), 'tpo@college.example');
  type(box.querySelector('#cl-p'), password);
  await act(async () => { box.querySelector('form button[type="submit"]').click(); });
  await flush();
}

beforeEach(() => { orgs = []; calls.length = 0; localStorage.clear(); });
afterEach(() => { act(() => root.unmount()); box.remove(); });

describe('/college/login', () => {
  it('shows the college card, the role hints and its links', async () => {
    await mount();
    const text = box.textContent;
    expect(text).toContain('Your placement office, in one place');
    for (const w of ['Readiness dashboard', 'Test hall', 'Hiring drives', 'Reports', 'College sign in', 'Sign in to your college dashboard',
      'Owner', 'whole college', 'Coordinator', 'own departments', 'Viewer', 'view and print', 'Got an invite email? Open its link to join']) expect(text).toContain(w);
    expect(box.querySelector('a[href="/college/signup"]').textContent).toBe('Start free');
    expect(box.querySelector('[data-testid="student-signin"]').getAttribute('href')).toBe('/login');
    expect(box.querySelector('a[href^="/forgot-password"]').textContent).toBe('Forgot password?');
    expect(box.querySelector('[data-testid="google-button"]')).toBeNull(); // preview build: no Google (the live /login rule)
  });

  it('a wrong password shows the server message and stays on the card', async () => {
    await mount();
    await signInWith('nope');
    expect(box.querySelector('[role="alert"]').textContent).toContain('Email or password is wrong.');
    expect(calls).toEqual([]);
  });

  it('one college: straight to its dashboard', async () => {
    orgs = [{ orgId: 'a1', orgName: 'Alpha College', role: 'owner', allGroups: true }];
    await mount();
    await signInWith();
    expect(calls).toEqual([['GET', '/api/me/orgs']]);
    expect(box.querySelector('[data-testid="dash"]').textContent).toBe('dashboard a1');
  });

  it('several colleges: the picker once, then the remembered college', async () => {
    orgs = [{ orgId: 'a1', orgName: 'Alpha College', role: 'owner' }, { orgId: 'b2', orgName: 'Beta College', role: 'viewer' }];
    await mount();
    await signInWith();
    const picker = box.querySelector('[data-testid="college-picker"]');
    expect(picker.textContent).toContain('Alpha College');
    expect(picker.textContent).toContain('Viewer');
    await act(async () => { [...picker.querySelectorAll('button')].find((b) => b.textContent.includes('Beta')).click(); });
    expect(box.querySelector('[data-testid="dash"]').textContent).toBe('dashboard b2');
    act(() => root.unmount()); box.remove();
    await mount();
    await signInWith();
    expect(box.querySelector('[data-testid="college-picker"]')).toBeNull();
    expect(box.querySelector('[data-testid="dash"]').textContent).toBe('dashboard b2');
  });

  it('no college: the message with Start free and student sign in', async () => {
    await mount();
    await signInWith();
    const none = box.querySelector('[data-testid="no-college"]');
    expect(none.textContent).toContain('This account is not part of a college yet');
    expect(none.querySelector('a[href="/college/signup"]')).not.toBeNull();
    expect(none.querySelector('a[href="/login"]')).not.toBeNull();
  });
});
