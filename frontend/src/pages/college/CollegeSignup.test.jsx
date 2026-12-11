// @vitest-environment happy-dom
// /college/signup (PR CL): step 1 checks (role select, mobile pattern, password length and match, the account tick),
// the email code step (send, wrong code, resend after the wait), step 3's required terms box (never ticked for the
// person), the existing-account sign-in, and creating the college through the existing Start free API, then the
// first group, then the done screen. Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
const auth = { signUp: [], verify: [], resend: [], signIn: [] };
const USER = { id: 'u1', name: 'Priya Rao', email: 'tpo@cse.svec.ac.in', role: 'customer' };
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return {
    ...real,
    http: (path, opts = {}) => {
      if (path.startsWith('/api/public/')) return Promise.resolve({}); // the footer's own requests
      calls.push([opts.method || 'GET', path, opts.body]);
      if (path === '/api/me/orgs') return Promise.resolve({ orgId: 'org1', academicDomain: 'svec.ac.in' });
      return Promise.resolve({ id: 'g1', name: opts.body?.name, code: 'SVEC27' });
    },
  };
});
vi.mock('../../lib/auth', async () => {
  const real = await vi.importActual('../../lib/auth');
  return {
    ...real,
    useAuth: () => ({ user: null, ready: true }),
    signUp: vi.fn(async (body) => { auth.signUp.push(body); return { email: body.email, codeSent: true }; }),
    verifyEmail: vi.fn(async (email, code) => {
      auth.verify.push(code);
      if (code !== '246810') throw Object.assign(new Error('That code is wrong or expired.'), { code: 'invalid_code' });
      return USER;
    }),
    resendCode: vi.fn(async (email) => { auth.resend.push(email); return { ok: true }; }),
    signIn: vi.fn(async (email, pw) => { auth.signIn.push([email, pw]); return USER; }),
  };
});

const { default: CollegeSignup } = await import('./CollegeSignup');
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

let root; let box;
const $ = (s) => box.querySelector(s);
const flush = () => act(async () => { for (let i = 0; i < 5; i++) await Promise.resolve(); });
function set(el, value) {
  Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set.call(el, value);
  el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true }));
}
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
const button = (text) => [...box.querySelectorAll('button')].find((b) => b.textContent.trim().startsWith(text));
const errors = () => [...box.querySelectorAll('.error')].map((e) => e.textContent);

async function mount() {
  box = document.createElement('div'); document.body.appendChild(box);
  root = createRoot(box);
  await act(async () => { root.render(createElement(MemoryRouter, { initialEntries: ['/college/signup'] }, createElement(CollegeSignup))); });
}
async function fillAccount(over = {}) {
  const v = { name: 'Priya Rao', email: 'tpo@cse.svec.ac.in', role: 'tpo', mobile: '98765 43210', pw: 'Placement2027', pw2: 'Placement2027', ...over };
  await act(async () => {
    set($('#cs-n'), v.name); set($('#cs-e'), v.email); set($('#cs-r'), v.role); set($('#cs-m'), v.mobile);
    set($('#cs-pw'), v.pw); set($('#cs-pw2'), v.pw2);
  });
}

beforeEach(() => { calls.length = 0; Object.values(auth).forEach((a) => { a.length = 0; }); });
afterEach(() => { vi.useRealTimers(); act(() => root.unmount()); box.remove(); });

describe('/college/signup', () => {
  it('shows the four steps in the progress list, step 1 first', async () => {
    await mount();
    const steps = [...box.querySelectorAll('.cl-steps li')].map((li) => li.textContent);
    expect(steps).toEqual(['1Your account', '2Confirm your email', '3Your college', '4First group']);
    expect($('.cl-steps li[aria-current="step"]').textContent).toContain('Your account');
    const role = [...$('#cs-r').options].map((o) => o.textContent);
    expect(role).toEqual(['Choose your role', 'Training and placement officer', 'Principal / director', 'Department head', 'Faculty coordinator', 'Other']);
  });

  it('step 1 checks: role, mobile, password length and match, the account tick', async () => {
    await mount();
    await click(button('Continue'));
    expect(errors()).toEqual(expect.arrayContaining(['Enter your full name', 'Choose your role', 'At least 8 characters', 'Type your password again', 'Please tick the box to continue']));
    await fillAccount({ mobile: '51234 56789', pw: 'Short1', pw2: 'Short2' });
    await click(button('Continue'));
    expect(errors()).toEqual(expect.arrayContaining(['Enter a 10-digit mobile number starting with 6, 7, 8 or 9', 'At least 8 characters', 'Passwords don’t match', 'Please tick the box to continue']));
    expect(auth.signUp).toEqual([]);
    expect(box.querySelectorAll('input[type="checkbox"]:checked')).toHaveLength(0); // never ticked for them
  });

  it('the whole flow: code (wrong, resend), college with the terms box, first group, done', async () => {
    await mount();
    await fillAccount();
    await click($('#cs-n').closest('form').querySelector('input[type="checkbox"]'));
    vi.useFakeTimers();
    await click(button('Continue'));
    expect(auth.signUp).toEqual([expect.objectContaining({ email: 'tpo@cse.svec.ac.in', agree: true, forCollege: true })]);
    expect(auth.signUp[0]).not.toHaveProperty('phone'); // the mobile goes with the college, not the account
    // step 2: the emailed code
    expect($('.cl-steps li[aria-current="step"]').textContent).toContain('Confirm your email');
    expect($('[data-testid="academic-note"]').textContent).toContain('Verified college badge');
    set($('#cl-code'), '111111');
    await click(button('Confirm email'));
    expect($('[role="alert"]').textContent).toBe('That code is wrong or expired.');
    expect(button('Send the code again').disabled).toBe(true);
    for (let i = 0; i < 61; i++) await act(async () => { vi.advanceTimersByTime(1000); });
    vi.useRealTimers();
    await click(button('Send the code again'));
    expect(auth.resend).toEqual(['tpo@cse.svec.ac.in']);
    expect($('[role="status"]').textContent).toContain('A new code is on its way');
    set($('#cl-code'), '246810');
    await click(button('Confirm email'));
    // step 3: the college; the terms box is required and starts unticked
    expect($('h1').textContent).toBe('Your college');
    expect($('[data-testid="college-terms"]').checked).toBe(false);
    await act(async () => { set($('#cs-cn'), 'Sri Venkateswara Engineering College'); set($('#cs-cc'), 'Tirupati'); set($('#cs-cb'), '500_3000'); });
    await click(button('Continue'));
    expect(errors()).toContain('Please agree to the Terms for companies and colleges');
    expect($('a[href="/company-terms"]')).not.toBeNull();
    await click($('[data-testid="college-terms"]'));
    await click(button('Continue'));
    // step 4: the first group, then the existing APIs
    expect($('h1').textContent).toBe('First group');
    set($('#cs-g'), 'Final year 2027');
    await click(button('Create my college'));
    expect(calls).toEqual([
      ['POST', '/api/me/orgs', { name: 'Sri Venkateswara Engineering College', type: 'college', city: 'Tirupati',
        college: { roleTitle: 'tpo', mobile: '+919876543210', finalYearBand: '500_3000', termsAccepted: true } }],
      ['POST', '/api/org/org1/groups', { name: 'Final year 2027' }],
    ]);
    const done = $('[data-testid="college-ready"]');
    expect(done.textContent).toContain('Sri Venkateswara Engineering College is ready');
    expect($('[data-testid="join-code"]').textContent).toBe('SVEC27');
    expect(done.textContent).toContain('Free plan');
    expect(done.textContent).toContain('svec.ac.in');
    expect(done.querySelector('a[href="/org/org1/dashboard"]').textContent).toBe('Go to my college dashboard');
    expect(done.querySelector('a[href="/org/org1/invite-students"]').textContent).toBe('Invite students by email');
  });

  it('an email that already has an account: sign in with its password, no second account', async () => {
    await mount();
    await fillAccount({ email: 'head@college.example' });
    await click($('#cs-n').closest('form').querySelector('input[type="checkbox"]'));
    await click(button('Continue'));
    await click(button('Sign in to add your college'));
    set($('#cs-ex-p'), 'MyOldPassword1');
    await click([...$('[data-testid="existing-signin"]').querySelectorAll('button')].find((b) => b.textContent.includes('Sign in')));
    expect(auth.signIn).toEqual([['head@college.example', 'MyOldPassword1']]);
    expect(auth.signUp).toHaveLength(1);
    expect($('h1').textContent).toBe('Your college');
  });
});
