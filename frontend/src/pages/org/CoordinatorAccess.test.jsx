// @vitest-environment happy-dom
// Department coordinators (PR D): the Team page adds a coordinator by name, email and department(s) with the five
// permission switches (sent to the server as typed), shows each person's departments and switches, and edits them;
// the side menu of a department coordinator keeps only the department-aware pages; the read-only plan and seats card.
// Fake data only.
import { act, createElement, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return { ...real, API_BASE: '', http: (path, opts = {}) => { calls.push([path, opts.method || 'GET', opts.body]); return Promise.resolve(answer(path, opts)); } };
});

const TEAM = [
  { id: 's0', email: 'tpo@example.com', name: 'Lakshmi Devi', role: 'owner', groupIds: null, departments: null, perms: null, status: 'active', acceptedAt: 1760000000000 },
  { id: 's1', email: 'ravi@example.com', name: 'Ravi Kumar', role: 'coordinator', groupIds: null, departments: ['ECE'], perms: { readiness: true, plans: true, tests: false, drives: false, billing: false }, status: 'active', acceptedAt: 1760000000000 },
];
function answer(path, opts) {
  if (path.endsWith('/team/departments')) return { departments: ['CSE', 'ECE'] };
  if (path.endsWith('/team') && opts.method === 'POST') return { id: 's9', emailSent: true, inviteUrl: '' };
  if (path.endsWith('/team')) return TEAM;
  if (path.endsWith('/coordinators/billing')) return { orgName: 'JNTU Anantapur', summary: { planName: 'Campus', endsOn: '2027-06-30', usage: { members: 120, groups: 2, coordinators: 3, kiosks: 0, recruiters: 0 }, limits: { members: 3000, groups: null, coordinators: 10, kiosks: 10, recruiters: null } } };
  return {};
}

const { AccessFields, AccessChips, allowedPage, accessReady, PlanSeats } = await import('./CoordinatorAccess');
const { default: Team } = await import('./Team');
const { CO_STRINGS, PERM_DEFAULTS } = await import('./coordStrings');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let host;
let root;
beforeEach(() => { calls.length = 0; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};
const render = async (el) => { await act(async () => { root.render(el); }); };
const click = async (el) => { await act(async () => { el.click(); }); };
const type = async (el, v) => {
  const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  await act(async () => { set.call(el, v); el.dispatchEvent(new Event('input', { bubbles: true })); });
};
const byText = (sel, text) => [...host.querySelectorAll(sel)].find((e) => e.textContent.includes(text));

describe('AccessFields', () => {
  function Harness({ role = 'coordinator', onValue }) {
    const [v, setV] = useState({ departments: null, perms: PERM_DEFAULTS });
    onValue(v);
    return createElement(AccessFields, { value: v, onChange: setV, options: ['CSE', 'ECE'], role, idPrefix: 't' });
  }

  it('picks some departments, adds a typed one and sets the switches', async () => {
    let v;
    await render(createElement(Harness, { onValue: (x) => { v = x; } }));
    expect(v.departments).toBe(null);
    await click(host.querySelector('[data-testid="t-some"]'));
    expect(v.departments).toEqual([]);
    expect(accessReady(v)).toBe(false);
    expect(host.textContent).toContain(CO_STRINGS.en['co.noDepts']);
    await click(byText('label', 'ECE').querySelector('input'));
    await type(host.querySelector('#t-dept'), '  Civil   Engg ');
    await click(byText('button', 'Add'));
    expect(v.departments).toEqual(['ECE', 'Civil Engg']);
    await type(host.querySelector('#t-dept'), 'ece');
    await click(byText('button', 'Add'));
    expect(v.departments).toEqual(['ECE', 'Civil Engg']); // any case: already there
    expect(accessReady(v)).toBe(true);
    // the switches: three on, drives and billing off for a new coordinator
    expect(host.querySelector('[data-testid="t-p-drives"]').checked).toBe(false);
    expect(host.querySelector('[data-testid="t-p-billing"]').checked).toBe(false);
    await click(host.querySelector('[data-testid="t-p-drives"]'));
    expect(v.perms).toEqual({ ...PERM_DEFAULTS, drives: true });
    for (const k of ['readiness', 'plans', 'tests', 'drives', 'billing']) expect(host.textContent).toContain(CO_STRINGS.en[`co.p.${k}`]);
  });

  it('a viewer gets departments only, no switches', async () => {
    await render(createElement(Harness, { role: 'viewer', onValue: () => {} }));
    expect(host.querySelector('[data-testid="t-p-readiness"]')).toBe(null);
  });
});

describe('AccessChips and the side menu', () => {
  it('shows departments and how many switches are on', async () => {
    await render(createElement('div', null, createElement(AccessChips, { s: TEAM[1] })));
    expect(host.textContent).toContain('ECE');
    expect(host.textContent).toContain('2 of 5 switches on');
    await render(createElement('div', null, createElement(AccessChips, { s: { departments: null, perms: null } })));
    expect(host.textContent).toBe('');
  });

  it('a department coordinator keeps only the department-aware pages', () => {
    const dept = { departments: ['ECE'], perms: { readiness: true, plans: true, tests: true, drives: false, billing: true } };
    expect(['', '/dashboard', '/resumes', '/test-hall', '/drives', '/billing', '/activity', '/kiosks'].filter((p) => allowedPage(dept, p))).toEqual(['/dashboard', '/test-hall', '/billing']);
    const everyone = { departments: null, perms: { readiness: true, plans: true, tests: true, drives: true, billing: false } };
    expect(allowedPage(everyone, '/resumes')).toBe(true);
    expect(allowedPage(everyone, '/billing')).toBe(false);
    expect(allowedPage({ isOwner: true, departments: null, perms: {} }, '/billing')).toBe(true);
  });
});

describe('Team page', () => {
  it('adds a coordinator by name, email and department with the switches, and edits access', async () => {
    await render(createElement(Team, { orgId: 'o1', groups: [] }));
    await ready('.ot-person');
    expect(host.textContent).toContain('Ravi Kumar');
    expect(host.textContent).toContain('2 of 5 switches on');
    await type(host.querySelector('#tm-n'), 'Asha Rao');
    await type(host.querySelector('#tm-e'), 'asha@example.com');
    await click(host.querySelector('[data-testid="tm-some"]'));
    await ready('.ot-invite .ot-pick');
    await click(byText('.ot-invite label', 'CSE').querySelector('input'));
    await act(async () => { host.querySelector('form.ot-invite').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    const post = calls.find(([p, m]) => p === '/api/org/o1/team' && m === 'POST');
    expect(post[2]).toMatchObject({ email: 'asha@example.com', name: 'Asha Rao', role: 'coordinator', departments: ['CSE'], perms: PERM_DEFAULTS });
    // Edit access on Ravi: add CSE and send a PATCH
    await click(byText('.ot-person button', CO_STRINGS.en['co.edit']));
    await ready('[data-testid="co-editor"]');
    await click(byText('[data-testid="co-editor"] label', 'CSE').querySelector('input'));
    await act(async () => { host.querySelector('[data-testid="co-editor"]').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    const patch = calls.find(([p, m]) => p === '/api/org/o1/team/s1' && m === 'PATCH');
    expect(patch[2].departments).toEqual(['ECE', 'CSE']);
    expect(patch[2].perms.tests).toBe(false);
  });
});

describe('PlanSeats', () => {
  it('shows the plan and seats, read only', async () => {
    await render(createElement(PlanSeats, { orgId: 'o1' }));
    await ready('[data-testid="co-plan"]');
    expect(host.textContent).toContain('Campus');
    expect(host.textContent).toContain('3,000');
    expect(host.querySelector('button')).toBe(null);
  });
});
